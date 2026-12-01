"""A contact sheet of a video's frames, each labelled with its number, time and sharpness
(decision 0042, 3(a)).

The labels are drawn with a small bitmap font in numpy: the backend has no image library, and
ffmpeg's ``drawtext`` crashed on Daniel's machine without a fontconfig file (2026-11-30).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

# 5 x 7 glyphs, "#" on. Only what a label needs: "#12  10.05 s  84%  BLUR".
GLYPHS: dict[str, tuple[str, ...]] = {
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "%": ("##..#", "##..#", "...#.", "..#..", ".#...", "#..##", "#..##"),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    " ": (".....",) * 7,
}
GLYPH_W, GLYPH_H = 5, 7
SCALE = 2  # each font pixel drawn 2 x 2
GAP = 2  # pixels between tiles
LABEL_LINES = 2
PAD = 3
WHITE = np.array([255, 255, 255], np.uint8)
BLACK = np.array([0, 0, 0], np.uint8)
BLUR_RED = np.array([200, 30, 30], np.uint8)


@dataclass(frozen=True)
class Tile:
    image: np.ndarray  # H x W x 3 uint8
    lines: tuple[str, ...]  # at most two lines of label
    flagged: bool = False  # drawn with a red frame (a blurred frame)


def text_width(text: str) -> int:
    return len(text) * (GLYPH_W + 1) * SCALE


def draw_text(image: np.ndarray, text: str, x: int, y: int, colour: np.ndarray = BLACK) -> None:
    """Draw ``text`` on an H x W x 3 image with its top left at (x, y), clipped to the image."""
    for i, char in enumerate(text):
        glyph = GLYPHS.get(char)
        if glyph is None:
            raise ValueError(f"the sheet's font has no {char!r}")
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit != "#":
                    continue
                top = y + row * SCALE
                left = x + (i * (GLYPH_W + 1) + col) * SCALE
                image[max(top, 0) : max(top + SCALE, 0), max(left, 0) : max(left + SCALE, 0)] = (
                    colour
                )


def contact_sheet(tiles: Sequence[Tile], columns: int) -> np.ndarray:
    """The tiles in a grid, ``columns`` wide, each with its label below it on white."""
    if not tiles:
        raise ValueError("no frames to show")
    columns = max(1, min(columns, len(tiles)))
    tile_h, tile_w = tiles[0].image.shape[:2]
    if any(t.image.shape[:2] != (tile_h, tile_w) for t in tiles):
        raise ValueError("the sheet's frames must all be the same size")
    label_h = LABEL_LINES * (GLYPH_H + 2) * SCALE + 2 * PAD
    cell_w, cell_h = tile_w, tile_h + label_h
    rows = -(-len(tiles) // columns)
    sheet = np.full(
        (rows * cell_h + (rows + 1) * GAP, columns * cell_w + (columns + 1) * GAP, 3),
        255,
        np.uint8,
    )
    for n, tile in enumerate(tiles):
        r, c = divmod(n, columns)
        top, left = GAP + r * (cell_h + GAP), GAP + c * (cell_w + GAP)
        sheet[top : top + tile_h, left : left + tile_w] = tile.image
        if tile.flagged:
            border = max(2, tile_w // 60)
            for part in (
                (slice(top, top + border), slice(left, left + tile_w)),
                (slice(top + tile_h - border, top + tile_h), slice(left, left + tile_w)),
                (slice(top, top + tile_h), slice(left, left + border)),
                (slice(top, top + tile_h), slice(left + tile_w - border, left + tile_w)),
            ):
                sheet[part] = BLUR_RED
        for i, line in enumerate(tile.lines[:LABEL_LINES]):
            y = top + tile_h + PAD + i * (GLYPH_H + 2) * SCALE
            colour = BLUR_RED if tile.flagged and "BLUR" in line else BLACK
            draw_text(sheet[:, left : left + cell_w], line, PAD, y, colour)
    return sheet
