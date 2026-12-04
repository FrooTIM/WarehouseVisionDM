"""E03 scenes: top-down views of one aisle of the LoRR small warehouse, drawn from the map.

Six event types, three positions each.  Every scene is drawn as one frame and as three frames
taken one second apart (t-2, t-1, t), side by side.  The correct event and action of every scene
are fixed here, before any model sees a frame.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT / "external/Start-Kit/example_problems/warehouse_small.domain/maps/warehouse_small.map"
HERE = Path(__file__).parent
CELL = 22
EVENTS = ["none", "decoy", "box", "person_walking", "person_working", "robot_stuck"]
ACTION = {"none": "no_action", "decoy": "no_action", "box": "close", "person_walking": "wait",
          "person_working": "close", "robot_stuck": "dispatch_check"}
# event types that one frame cannot tell apart from another type with a different action
AMBIGUOUS_IN_ONE_FRAME = {"person_walking", "person_working", "robot_stuck"}

COLORS = {"floor": (236, 236, 230), "wall": (60, 60, 60), "shelf": (150, 120, 80), "aisle_line": (200, 200, 190),
          "robot": (40, 90, 200), "box": (120, 70, 20), "person": (230, 60, 40), "shadow": (175, 175, 175)}


def read_map() -> list:
    lines = MAP.read_text().splitlines()
    return lines[lines.index("map") + 1:]


def free_aisle_rows(grid: list) -> list:
    """Rows that are free from wall to wall over a long stretch: the long horizontal aisles."""
    rows = [r for r, line in enumerate(grid) if line[8:50].count("@") == 0 and line[8:50].count("S") == 0]
    return [r for r in rows if r - 1 in rows and r + 1 in rows]   # inner rows, so the second robot also drives in the aisle


def draw_frame(grid: list, top: int, left: int, h: int, w: int, things: list) -> Image.Image:
    img = Image.new("RGB", (w * CELL, h * CELL), COLORS["floor"])
    d = ImageDraw.Draw(img)
    for r in range(h):
        for c in range(w):
            ch = grid[top + r][left + c]
            box = [c * CELL, r * CELL, (c + 1) * CELL - 1, (r + 1) * CELL - 1]
            if ch in "@T":
                d.rectangle(box, fill=COLORS["wall"])
            elif ch == "S":
                d.rectangle(box, fill=COLORS["shelf"])
            else:
                d.rectangle(box, outline=COLORS["aisle_line"])
    for kind, r, c in things:
        x, y = (c - left) * CELL, (r - top) * CELL
        if not (0 <= r - top < h and 0 <= c - left < w):
            continue
        if kind == "robot":
            d.ellipse([x + 3, y + 3, x + CELL - 4, y + CELL - 4], fill=COLORS["robot"])
        elif kind == "box":
            d.rectangle([x + 4, y + 4, x + CELL - 5, y + CELL - 5], fill=COLORS["box"])
            d.line([x + 4, y + 4, x + CELL - 5, y + CELL - 5], fill=(80, 40, 10), width=2)
        elif kind == "person":
            d.ellipse([x + 7, y + 2, x + CELL - 8, y + 9], fill=COLORS["person"])
            d.rectangle([x + 6, y + 10, x + CELL - 7, y + CELL - 3], fill=COLORS["person"])
        elif kind == "shadow":
            d.ellipse([x - 4, y + 2, x + CELL + 4, y + CELL - 2], fill=COLORS["shadow"])
    return img


def scene_things(event: str, row: int, col: int, t: int, rng) -> list:
    """Objects in the window at time t (0, 1, 2).  Two background robots drive along the aisle
    in every scene; the event sits at (row, col)."""
    things = [("robot", row, col - 7 + 2 * t), ("robot", row - 1 if row > 0 else row, col + 8 - 2 * t)]
    if event == "box":
        things.append(("box", row, col))
    elif event == "person_walking":
        things.append(("person", row, col - 2 + 2 * t))
    elif event == "person_working":
        things.append(("person", row, col))
    elif event == "robot_stuck":
        things.append(("robot", row, col))
    elif event == "decoy":
        things.append(("shadow", row, col - 1 + t))
    return things


def build() -> list:
    grid = read_map()
    aisles = free_aisle_rows(grid)
    rng = np.random.default_rng(20261204)
    out_dir = HERE / "scenes"
    out_dir.mkdir(exist_ok=True)
    scenes = []
    for event in EVENTS:
        for k in range(3):
            row = int(aisles[int(rng.integers(len(aisles)))])
            col = int(rng.integers(18, 40))
            h, w = 9, 19
            top, left = min(max(0, row - 4), len(grid) - h), col - 9
            frames = [draw_frame(grid, top, left, h, w, scene_things(event, row, col, t, rng)) for t in range(3)]
            name = f"{event}_{k}"
            frames[2].save(out_dir / f"{name}_1frame.png")
            strip = Image.new("RGB", (3 * frames[0].width + 2 * 12, frames[0].height + 24), (255, 255, 255))
            draw = ImageDraw.Draw(strip)
            for t, f in enumerate(frames):
                strip.paste(f, (t * (f.width + 12), 24))
                draw.text((t * (f.width + 12) + 4, 4), ("t-2 s", "t-1 s", "t (now)")[t], fill=(0, 0, 0))
            strip.save(out_dir / f"{name}_3frames.png")
            scenes.append({"scene": name, "event": event, "action": ACTION[event], "row": row, "col": col,
                           "ambiguous_in_one_frame": event in AMBIGUOUS_IN_ONE_FRAME})
    (HERE / "scenes.json").write_text(json.dumps(scenes, indent=2) + "\n")
    return scenes


if __name__ == "__main__":
    print(len(build()), "scenes")
