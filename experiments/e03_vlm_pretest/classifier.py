"""E03c: can the events be recognised from our frames at all?  A small trained model (multinomial
logistic regression on the mean colour of each cell) learns the six event types from rendered
scenes, once from one frame and once from three.  Protocol: REGISTRATION_E03bc.md.

Run from the repository root:  .venv/bin/python -m experiments.e03_vlm_pretest.classifier
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .scenes import AMBIGUOUS_IN_ONE_FRAME, CELL, EVENTS, draw_frame, free_aisle_rows, read_map

HERE = Path(__file__).parent
H, W = 9, 19
PER_CLASS = {"train": 150, "test": 60}


def random_things(event: str, row: int, col: int, rng) -> list:
    """Objects in three frames.  One to three background robots drive along the aisle rows
    (2 cells per frame, random direction); the event sits at (row, col)."""
    robots = []
    for _ in range(int(rng.integers(1, 4))):
        r = row + int(rng.integers(-1, 2))
        c0 = col + int(rng.integers(-8, 9))
        step = int(rng.choice([-2, 2]))
        robots.append((r, c0, step))
    direction = int(rng.choice([-2, 2]))
    frames = []
    for t in range(3):
        things = [("robot", r, c0 + step * t) for r, c0, step in robots]
        if event == "box":
            things.append(("box", row, col))
        elif event == "person_walking":
            things.append(("person", row, col - direction + direction * t))
        elif event == "person_working":
            things.append(("person", row, col))
        elif event == "robot_stuck":
            things.append(("robot", row, col))
        elif event == "decoy":
            things.append(("shadow", row, col - 1 + t))
        frames.append(things)
    return frames


def features(img) -> np.ndarray:
    a = np.asarray(img, dtype=np.float32) / 255.0
    return a.reshape(H, CELL, W, CELL, 3).mean(axis=(1, 3)).ravel()


def dataset(split: str, grid: list, aisles: list, rng) -> tuple:
    x1, x3, y = [], [], []
    for label, event in enumerate(EVENTS):
        for _ in range(PER_CLASS[split]):
            row = int(aisles[int(rng.integers(len(aisles)))])
            # train and test use different stretches of the aisles
            col = int(rng.integers(12, 28)) if split == "train" else int(rng.integers(30, 44))
            # the window is placed at a random offset from the event, so that where the event sits in
            # the frame says nothing about its type (v1 centred the window on the event and the
            # one-frame model read the type off the position)
            top = min(max(0, row - 4 + int(rng.integers(-2, 3))), len(grid) - H)
            left = min(max(0, col - 9 + int(rng.integers(-5, 6))), len(grid[0]) - W)
            frames = [features(draw_frame(grid, top, left, H, W, things)) for things in random_things(event, row, col, rng)]
            x1.append(frames[2])
            x3.append(np.concatenate(frames))
            y.append(label)
    return np.array(x1), np.array(x3), np.array(y)


def fit(x: np.ndarray, y: np.ndarray, classes: int, steps: int = 600, lr: float = 0.5, l2: float = 1e-3):
    mu, sd = x.mean(axis=0), x.std(axis=0) + 1e-6
    z = (x - mu) / sd
    w = np.zeros((z.shape[1], classes))
    b = np.zeros(classes)
    onehot = np.eye(classes)[y]
    for _ in range(steps):
        logits = z @ w + b
        p = np.exp(logits - logits.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        g = (p - onehot) / len(y)
        w -= lr * (z.T @ g + l2 * w)
        b -= lr * g.sum(axis=0)
    return lambda xs: np.argmax(((xs - mu) / sd) @ w + b, axis=1)


def main() -> None:
    grid = read_map()
    aisles = free_aisle_rows(grid)
    rng = np.random.default_rng(20261205)
    tr1, tr3, ytr = dataset("train", grid, aisles, rng)
    te1, te3, yte = dataset("test", grid, aisles, rng)
    ambiguous = np.isin(yte, [EVENTS.index(e) for e in AMBIGUOUS_IN_ONE_FRAME])
    out = {"train_per_class": PER_CLASS["train"], "test_per_class": PER_CLASS["test"]}
    for name, (xtr, xte) in {"1frame": (tr1, te1), "3frames": (tr3, te3)}.items():
        predict = fit(xtr, ytr, len(EVENTS))
        p = predict(xte)
        out[name] = {"accuracy_all": float((p == yte).mean()),
                     "accuracy_ambiguous": float((p[ambiguous] == yte[ambiguous]).mean()),
                     "accuracy_unambiguous": float((p[~ambiguous] == yte[~ambiguous]).mean()),
                     "per_class": {e: float((p[yte == k] == k).mean()) for k, e in enumerate(EVENTS)}}
    a3, amb3, amb1 = out["3frames"]["accuracy_all"], out["3frames"]["accuracy_ambiguous"], out["1frame"]["accuracy_ambiguous"]
    out["verdict"] = ("learnable" if a3 >= 0.9 and amb3 >= 0.85 else
                      "not learnable" if a3 < 0.6 else "unclear")
    out["three_frames_needed"] = bool(amb3 - amb1 >= 0.25)
    (HERE / "results_classifier.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
