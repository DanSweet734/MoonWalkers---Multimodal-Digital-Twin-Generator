"""Stand-in for the SAM 2 track job in tests (decision 0043): writes a mask per kept frame, a
sheet, frames.json and a result, as the real job does, without a GPU or weights. Runs with the
backend's own Python. A prompt at pts 666 simulates a failed track."""

import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    job = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    result_path = Path(argv[2])
    out = Path(job["out_dir"])
    if job["prompt"]["pts"] == 666:
        result_path.write_text(json.dumps({"status": "error", "error": "simulated"}))
        return 1
    masks = out / "masks"
    masks.mkdir(parents=True, exist_ok=True)
    kept = {}
    for name, pts in job["keep"].items():
        path = masks / f"{name}.png"
        path.write_bytes(f"mask {name}".encode())
        kept[name] = {
            "pts": pts,
            "time_s": 0.1,
            "mask": str(path),
            "kept_share": 0.5,
            "pieces_dropped": 0,
        }
        if name in job.get("compare", {}):
            kept[name]["iou"] = 0.9
    (out / "sheet.png").write_bytes(b"sheet")
    (out / "frames.json").write_text("[]")
    (out / "job_seen.json").write_text(json.dumps(job))
    result = {
        "status": "ok",
        "frames_tracked": 10,
        "forward_frames": 6,
        "backward_frames": 4,
        "decode_size": [48, 64],
        "kept": kept,
        "sheet": str(out / "sheet.png"),
        "frames": str(out / "frames.json"),
        "timings_s": {"load_model": 0.0, "forward": 0.0, "backward": 0.0},
        "seconds": 0.0,
        "peak_vram_allocated_gb": None,
        "device": "cpu",
        "versions": {"transformers": "fake"},
        "python": "fake",
    }
    result_path.write_text(json.dumps(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
