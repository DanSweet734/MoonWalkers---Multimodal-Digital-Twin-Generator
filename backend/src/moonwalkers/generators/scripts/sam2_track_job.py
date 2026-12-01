"""SAM 2 tracking the machine across a video's frames (decision 0043). Runs inside the
generator's own environment, which holds transformers' SAM 2 video model.

Called by ``moonwalkers.generators.sam2_track`` as::

    <generator python> sam2_track_job.py job.json result.json

This file must not import ``moonwalkers``: the generator environment does not have it. It
borrows the cut-out job's mask helpers from the same folder.

Steps:
1. Decode the video with ffmpeg (the path the backend found, decision 0042), upright and
   ``decode_width`` pixels wide, one frame at a time through a pipe, each named by its own
   timestamp (``pts``) from ``showinfo``.
2. Prompt SAM 2 on one frame, by its ``pts``: a box and points (decision 0029's fractions), or a
   mask. Track forward to the span's end, streaming; then, in a second session, from the
   prompted frame backward to the span's start, the earlier frames decoded in chunks and fed
   newest first.
3. For each frame: the share of the frame the mask covers, the edges it touches and the share
   of the frame's border it covers (``frames.json``). For the frames asked for (``keep``): the
   mask, full size, with ``min_piece`` applied as a cut-out's is, and its IoU against a mask
   given in ``compare``.
   A sheet of tiles at about ``sheet_every_s`` with the mask over the frame.
"""

from __future__ import annotations

import json
import platform
import re
import subprocess
import sys
import threading
import time
import traceback
from collections.abc import Iterator
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hunyuan3d_shape_job import iou, keep_large_pieces, mask_from_file

PACKAGES = ("torch", "transformers", "pillow", "numpy")
SHOWINFO = re.compile(r"\bn:\s*(\d+)\s+pts:\s*(-?\d+)\s+pts_time:(\S+)")
SEEK_BEFORE_S = 1.0  # seek this far before a wanted frame, as decision 0042's reader does
CHUNK_S = 2.0  # the backward pass decodes this much at a time [INFERENCE: ~120 frames, ~670 MB]
# What the model reads back (transformers' Sam2VideoModel, ``_gather_memory_frame_outputs``):
# memories from the last ``num_maskmem - 1`` frames and object pointers from the last
# ``max_object_pointers_in_encoder - 1``, besides the prompted frame; only the current frame's
# pixels. Older entries are dropped so a long clip does not fill the GPU.
EDGE_BAND = 0.01  # a mask "touches" an edge when it reaches within 1% of the frame's side
TILE_WIDTH = 270


def _version(dist: str) -> str | None:
    try:
        return version(dist)
    except PackageNotFoundError:
        return None


# ------------------------------------------------------------------------------ pure helpers
def prompt_pixels(prompt: dict[str, Any], size: tuple[int, int]) -> dict[str, Any]:
    """A box-and-points prompt in fractions of the upright frame (decision 0029) as transformers'
    nested lists, in pixels of a frame of ``size`` (w, h): the box, and each point with label 1
    to keep and 0 to leave out."""
    w, h = size
    out: dict[str, Any] = {}
    if prompt.get("box"):
        x0, y0, x1, y1 = prompt["box"]
        out["input_boxes"] = [[[x0 * w, y0 * h, x1 * w, y1 * h]]]
    points = prompt.get("points") or []
    if points:
        out["input_points"] = [[[[p["x"] * w, p["y"] * h] for p in points]]]
        out["input_labels"] = [[[1 if p["keep"] else 0 for p in points]]]
    if not out:
        raise ValueError("a box-and-points prompt needs a box or at least one point")
    return out


def backward_chunks(prompt_s: float, start_s: float, chunk_s: float = CHUNK_S) -> list[tuple]:
    """The spans (lo, hi) to decode before the prompted frame, newest first, ``chunk_s`` long,
    together covering ``start_s`` to ``prompt_s``. A frame belongs to the chunk with
    lo <= its time < hi."""
    if chunk_s <= 0:
        raise ValueError("chunk_s must be above 0")
    spans = []
    hi = prompt_s
    while hi > start_s + 1e-9:
        lo = max(start_s, hi - chunk_s)
        spans.append((lo, hi))
        hi = lo
    return spans


def coverage(mask: np.ndarray, band: float = EDGE_BAND) -> dict[str, Any]:
    """The share of the frame a boolean mask covers, which edges it reaches (within ``band`` of
    the side) and the share of that border it covers: a frame whose mask touches an edge does
    not hold the whole machine, and the border share says how much of it runs off the frame
    (decision 0043, 6(c))."""
    h, w = mask.shape
    by, bx = max(round(band * h), 1), max(round(band * w), 1)
    ring = np.ones_like(mask, dtype=bool)
    ring[by : h - by, bx : w - bx] = False
    edges = [
        name
        for name, part in (
            ("top", mask[:by]),
            ("bottom", mask[h - by :]),
            ("left", mask[:, :bx]),
            ("right", mask[:, w - bx :]),
        )
        if part.any()
    ]
    border = float(mask[ring].mean()) if ring.any() else 0.0
    return {"share": round(float(mask.mean()), 4), "edges": edges, "border": round(border, 4)}


def prune_session(session: Any, frame_idx: int, keep_back: int) -> None:
    """Drop what the model will not read again: every frame's pixels before ``frame_idx``, and
    tracked (not prompted) outputs more than ``keep_back`` frames back."""
    frames = session.processed_frames or {}
    for idx in [i for i in frames if i < frame_idx]:
        del frames[idx]
    for per_obj in session.output_dict_per_obj.values():
        tracked = per_obj["non_cond_frame_outputs"]
        for idx in [i for i in tracked if i < frame_idx - keep_back]:
            del tracked[idx]


# ------------------------------------------------------------------------------------ ffmpeg
def decode(
    ffmpeg: str, video: str, size: tuple[int, int], seek_s: float
) -> Iterator[tuple[int, float, np.ndarray]]:
    """Frames from ``seek_s`` on, upright, ``size`` (w, h) RGB, each with its pts and time. The
    caller stops reading when it has what it needs; ffmpeg is then stopped."""
    w, h = size
    args = [
        ffmpeg,
        "-nostdin",
        "-hide_banner",
        "-nostats",
        "-loglevel",
        "info",
        "-copyts",
        "-ss",
        f"{max(seek_s, 0.0):.6f}",
        "-i",
        video,
        "-vf",
        f"scale={w}:{h},showinfo",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stamps: list[tuple[int, float] | None] = []
    ready = threading.Condition()

    def read_log() -> None:
        assert proc.stderr is not None
        for raw in proc.stderr:
            line = raw.decode("utf-8", "replace")
            found = SHOWINFO.search(line) if "showinfo" in line else None
            if found:
                with ready:
                    stamps.append((int(found[2]), float(found[3])))
                    ready.notify_all()
        with ready:
            stamps.append(None)
            ready.notify_all()

    threading.Thread(target=read_log, daemon=True).start()
    frame_bytes = w * h * 3
    n = 0
    try:
        assert proc.stdout is not None
        while True:
            buffer = proc.stdout.read(frame_bytes)
            if len(buffer) < frame_bytes:
                break
            with ready:
                ready.wait_for(lambda count=n: len(stamps) > count)
                stamp = stamps[n]
            if stamp is None:
                raise RuntimeError("ffmpeg gave a frame without a timestamp")
            n += 1
            yield stamp[0], stamp[1], np.frombuffer(buffer, np.uint8).reshape(h, w, 3)
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()


# ----------------------------------------------------------------------------------- tracking
class Tracker:
    """One SAM 2 model; ``track`` runs one session over a sequence of frames."""

    def __init__(self, model_dir: str) -> None:
        import torch
        from transformers import Sam2VideoModel, Sam2VideoProcessor

        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.dtype = torch.bfloat16 if self.device == "cuda" else torch.float32
        self.processor = Sam2VideoProcessor.from_pretrained(model_dir)
        self.model = Sam2VideoModel.from_pretrained(model_dir).to(self.device, dtype=self.dtype)
        config = self.model.config
        self.keep_back = max(config.num_maskmem, config.max_object_pointers_in_encoder) + 1

    def track(
        self,
        frames: Iterator[tuple[int, float, np.ndarray]],
        prompt: dict[str, Any],
        on_mask: Any,
        prune: bool = True,
    ) -> int:
        """Feed ``frames`` in order; the first is the prompted one. ``on_mask(pts, time_s, rgb,
        logits)`` gets each frame's mask logits (1 x 1 x 256 x 256). Returns the frame count."""
        processor, model = self.processor, self.model
        session = processor.init_video_session(inference_device=self.device, dtype=self.dtype)
        n = 0
        for pts, time_s, rgb in frames:
            inputs = processor(images=rgb, device=self.device, return_tensors="pt")
            if n == 0:
                size = (rgb.shape[1], rgb.shape[0])
                given: dict[str, Any]
                if prompt.get("mask"):
                    mask = mask_from_file(prompt["mask"], size) > 127
                    given = {"input_masks": mask}
                else:
                    given = prompt_pixels(prompt, size)
                processor.add_inputs_to_inference_session(
                    session, frame_idx=0, obj_ids=1, original_size=(size[1], size[0]), **given
                )
            # The index is given: by default a streamed frame's index is the count of frames
            # held, which pruning keeps at one (measured, 2026-11-30: every frame differed).
            out = model(inference_session=session, frame_idx=n, frame=inputs.pixel_values[0])
            on_mask(pts, time_s, rgb, out.pred_masks)
            if prune:
                prune_session(session, n, self.keep_back)
            n += 1
        return n


def run(job: dict[str, Any]) -> dict[str, Any]:
    import torch
    from PIL import Image

    out_dir = Path(job["out_dir"])
    masks_dir = out_dir / "masks"
    masks_dir.mkdir(parents=True, exist_ok=True)
    full_w, full_h = job["size"]
    dw = int(job["decode_width"])
    dw -= dw % 2
    dh = max(2, round(dw * full_h / full_w / 2) * 2)
    prompt = job["prompt"]
    prompt_pts, prompt_s = int(prompt["pts"]), float(prompt["time_s"])
    start_s, end_s = job.get("start_s", 0.0), job.get("end_s")
    keep: dict[str, int] = {name: int(p) for name, p in job.get("keep", {}).items()}
    keep_by_pts = {p: name for name, p in keep.items()}
    compare = job.get("compare") or {}
    min_piece = float(job.get("min_piece", 0.02))
    every_s = float(job.get("sheet_every_s", 1.0))

    timings: dict[str, float] = {}
    began = time.perf_counter()
    tracker = Tracker(job["model_dir"])
    timings["load_model"] = time.perf_counter() - began
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    per_frame: dict[int, dict[str, Any]] = {}
    kept: dict[str, dict[str, Any]] = {}
    tiles: dict[int, Any] = {}

    def on_mask(pts: int, time_s: float, rgb: np.ndarray, logits: Any) -> None:
        low = (logits[0, 0] > 0).float()
        small = torch.nn.functional.interpolate(low[None, None], size=(dh, dw), mode="bilinear")
        mask = (small[0, 0] > 0.5).cpu().numpy()
        per_frame[pts] = {"pts": pts, "time_s": round(time_s, 6), **coverage(mask)}
        if pts in keep_by_pts:
            name = keep_by_pts[pts]
            full = tracker.processor.post_process_masks(
                [logits], original_sizes=[[full_h, full_w]], binarize=False
            )[0]
            alpha = np.where((full[0, 0] > 0).cpu().numpy(), 255, 0).astype(np.uint8)
            alpha, dropped = keep_large_pieces(alpha, min_piece)
            path = masks_dir / f"{name}.png"
            Image.fromarray(alpha).save(path)
            info = {
                "pts": pts,
                "time_s": round(time_s, 6),
                "mask": str(path),
                "kept_share": round(float((alpha > 127).mean()), 4),
                "pieces_dropped": dropped,
            }
            if name in compare:
                info["iou"] = round(iou(alpha, mask_from_file(compare[name], (full_w, full_h))), 4)
            kept[name] = info
        # One tile per ``every_s``; the prompted frame and the kept ones take their slot's place.
        bucket = round(time_s / every_s)
        if bucket not in tiles or pts == prompt_pts or pts in keep_by_pts:
            tiles[bucket] = (pts, time_s, _tile(rgb, mask, pts == prompt_pts))

    # Forward, from the prompted frame to the span's end.
    began = time.perf_counter()
    first: dict[str, Any] = {}

    def forward() -> Iterator[tuple[int, float, np.ndarray]]:
        for pts, time_s, rgb in decode(
            job["ffmpeg"], job["video"], (dw, dh), prompt_s - SEEK_BEFORE_S
        ):
            if pts < prompt_pts:
                continue
            if not first:
                if pts != prompt_pts:
                    raise ValueError(f"the video has no frame at pts {prompt_pts}")
                first["rgb"] = rgb.copy()
            if end_s is not None and time_s > end_s + 1e-6:
                return
            yield pts, time_s, rgb

    counted = tracker.track(forward(), prompt, on_mask, prune=job.get("prune", True))
    timings["forward"] = time.perf_counter() - began

    # Backward, in a second session: the prompted frame again, then earlier frames newest first.
    began = time.perf_counter()
    back = 0
    if start_s < prompt_s:

        def backward() -> Iterator[tuple[int, float, np.ndarray]]:
            yield prompt_pts, prompt_s, first["rgb"]
            for lo, hi in backward_chunks(prompt_s, start_s):
                chunk = []
                for pts, time_s, rgb in decode(
                    job["ffmpeg"], job["video"], (dw, dh), lo - SEEK_BEFORE_S
                ):
                    if time_s >= hi - 1e-9 or pts >= prompt_pts:
                        break
                    if time_s >= lo - 1e-9:
                        chunk.append((pts, time_s, rgb.copy()))
                yield from reversed(chunk)

        def on_back(pts: int, time_s: float, rgb: np.ndarray, logits: Any) -> None:
            if pts != prompt_pts:  # the prompted frame's mask came from the forward pass
                on_mask(pts, time_s, rgb, logits)

        back = tracker.track(backward(), prompt, on_back, prune=job.get("prune", True)) - 1
    timings["backward"] = time.perf_counter() - began

    missing = sorted(set(keep) - set(kept))
    if missing:
        raise ValueError(f"no frame was tracked for {missing}: outside the span, or no such pts")
    frames = [per_frame[p] for p in sorted(per_frame)]
    (out_dir / "frames.json").write_text(json.dumps(frames), encoding="utf-8")
    sheet = out_dir / "sheet.png"
    _sheet([tiles[b] for b in sorted(tiles) if tiles[b] is not None], sheet)
    cuda = torch.cuda.is_available()
    return {
        "status": "ok",
        "frames_tracked": counted + back,
        "forward_frames": counted,
        "backward_frames": back,
        "decode_size": [dw, dh],
        "kept": kept,
        "sheet": str(sheet),
        "frames": str(out_dir / "frames.json"),
        "timings_s": {k: round(v, 3) for k, v in timings.items()},
        "seconds": round(sum(timings.values()), 3),
        "peak_vram_allocated_gb": round(torch.cuda.max_memory_allocated() / 1e9, 3)
        if cuda
        else None,
        "device": torch.cuda.get_device_name(0) if cuda else "cpu",
        "versions": {name: _version(name) for name in PACKAGES} | {"cuda": torch.version.cuda},
        "python": platform.python_version(),
    }


def _tile(rgb: np.ndarray, mask: np.ndarray, prompted: bool) -> Any:
    """The frame shrunk to ``TILE_WIDTH``, dimmed where the mask is not, the mask's edge drawn."""
    from PIL import Image

    image = Image.fromarray(rgb)
    scale = TILE_WIDTH / image.width
    size = (TILE_WIDTH, max(round(image.height * scale), 1))
    shown = np.asarray(image.resize(size, Image.Resampling.BILINEAR)).astype(np.float32)
    m = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).resize(size)) > 127
    shown[~m] *= 0.35
    edge = m ^ np.roll(m, 1, 0) | m ^ np.roll(m, 1, 1)
    shown[edge] = (255, 200, 0) if prompted else (0, 200, 255)
    return Image.fromarray(shown.astype(np.uint8))


def _sheet(tiles: list[tuple[int, float, Any]], path: Path) -> None:
    from PIL import Image, ImageDraw

    if not tiles:
        return
    label = 16
    w = TILE_WIDTH
    h = max(t[2].height for t in tiles)
    cols = min(len(tiles), 10)
    rows = -(-len(tiles) // cols)
    sheet = Image.new("RGB", (cols * w, rows * (h + label)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (_pts, time_s, tile) in enumerate(tiles):
        x, y = (i % cols) * w, (i // cols) * (h + label)
        sheet.paste(tile, (x, y + label))
        draw.text((x + 4, y + 2), f"{time_s:.3f} s", fill="black")
    sheet.save(path)


def main(argv: list[str]) -> int:
    job_path, result_path = Path(argv[1]), Path(argv[2])
    try:
        result = run(json.loads(job_path.read_text(encoding="utf-8")))
    except Exception as exc:  # noqa: BLE001 - every failure must reach the result file
        traceback.print_exc()
        result = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
    result_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
