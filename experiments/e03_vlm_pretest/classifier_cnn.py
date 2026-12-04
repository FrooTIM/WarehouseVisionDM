"""E03c, amendment: the same scenes as classifier.py (window at a random offset from the event),
learned by a small convolutional network over the grid of cell colours.  Global max pooling makes
it indifferent to where in the frame the event is, which the linear model of classifier.py was not.

Run from the repository root:  .venv/bin/python -m experiments.e03_vlm_pretest.classifier_cnn
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

from .classifier import H, W, dataset
from .scenes import AMBIGUOUS_IN_ONE_FRAME, EVENTS, free_aisle_rows, read_map

HERE = Path(__file__).parent


def to_tensor(x: np.ndarray, frames: int) -> torch.Tensor:
    # features are, per frame, H x W cells x 3 colours, frames concatenated
    return torch.tensor(x.reshape(len(x), frames, H, W, 3).transpose(0, 1, 4, 2, 3).reshape(len(x), frames * 3, H, W),
                        dtype=torch.float32)


CHANNELS, LR, EPOCHS = 64, 1e-3, 150   # v2: chosen so that the network fits its training scenes (v1: 32, 3e-3, 80, no normalisation, did not)


def train_and_test(xtr, ytr, xte, yte, frames: int, seed: int = 0) -> np.ndarray:
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Conv2d(frames * 3, CHANNELS, 3, padding=1), nn.ReLU(),
                        nn.Conv2d(CHANNELS, CHANNELS, 3, padding=1), nn.ReLU(),
                        nn.AdaptiveMaxPool2d(1), nn.Flatten(), nn.Linear(CHANNELS, len(EVENTS)))
    opt = torch.optim.Adam(net.parameters(), lr=LR)
    a, b = to_tensor(xtr, frames), torch.tensor(ytr)
    mean, std = a.mean(dim=(0, 2, 3), keepdim=True), a.std(dim=(0, 2, 3), keepdim=True)   # training statistics only
    a = (a - mean) / std
    g = torch.Generator().manual_seed(seed)
    for _ in range(EPOCHS):
        order = torch.randperm(len(a), generator=g)
        for k in range(0, len(a), 64):
            idx = order[k:k + 64]
            opt.zero_grad()
            nn.functional.cross_entropy(net(a[idx]), b[idx]).backward()
            opt.step()
    with torch.no_grad():
        return net((to_tensor(xte, frames) - mean) / std).argmax(dim=1).numpy()


def main() -> None:
    grid = read_map()
    aisles = free_aisle_rows(grid)
    rng = np.random.default_rng(20261205)
    tr1, tr3, ytr = dataset("train", grid, aisles, rng)
    te1, te3, yte = dataset("test", grid, aisles, rng)
    ambiguous = np.isin(yte, [EVENTS.index(e) for e in AMBIGUOUS_IN_ONE_FRAME])
    out = {"model": f"2-layer CNN, {CHANNELS} channels, global max pooling, inputs normalised", "train_per_class": int((ytr == 0).sum()),
           "test_per_class": int((yte == 0).sum())}
    for name, (xtr, xte, frames) in {"1frame": (tr1, te1, 1), "3frames": (tr3, te3, 3)}.items():
        p = train_and_test(xtr, ytr, xte, yte, frames)
        out[name] = {"accuracy_all": float((p == yte).mean()),
                     "accuracy_ambiguous": float((p[ambiguous] == yte[ambiguous]).mean()),
                     "accuracy_unambiguous": float((p[~ambiguous] == yte[~ambiguous]).mean()),
                     "per_class": {e: float((p[yte == k] == k).mean()) for k, e in enumerate(EVENTS)}}
    a3, amb3, amb1 = out["3frames"]["accuracy_all"], out["3frames"]["accuracy_ambiguous"], out["1frame"]["accuracy_ambiguous"]
    out["verdict"] = "learnable" if a3 >= 0.9 and amb3 >= 0.85 else "not learnable" if a3 < 0.6 else "unclear"
    out["three_frames_needed"] = bool(amb3 - amb1 >= 0.25)
    (HERE / "results_classifier_cnn.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
