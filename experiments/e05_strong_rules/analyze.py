"""E05 analysis: the registered quantities (REGISTRATION.md) from <split>_episodes.jsonl.

    python -m experiments.e05_strong_rules.analyze main      # also reads traffic if present
Writes results_<split>.json and prints a short table.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from .run import RULES, THRESHOLDS, WAITS, FIXED

HERE = Path(__file__).parent
BOOT = 10000


def load(split: str) -> dict:
    """TR[arm][seed] in percent of the same seed without events; seeds with any failed episode
    are dropped for every arm (paired comparisons)."""
    rows = [json.loads(l) for l in (HERE / f"{split}_episodes.jsonl").read_text().splitlines()]
    tasks, bad = {}, set()
    for r in rows:
        if r["failed"]:
            bad.add(r["seed"])
        else:
            tasks.setdefault(r["arm"], {})[r["seed"]] = r["tasks_finished"]
    seeds = sorted(set(tasks["no_event"]) - bad)
    seeds = [s for s in seeds if all(s in v for v in tasks.values())]
    return {"seeds": seeds, "dropped": sorted(bad),
            "tr": {arm: np.array([100.0 * v[s] / tasks["no_event"][s] for s in seeds]) for arm, v in tasks.items()}}


def crossfit(tr: dict, seeds: list, family: list) -> tuple:
    """Per-seed TR of the arm chosen on the other parity of seeds, and the choices."""
    parity = np.array([s % 2 for s in seeds])
    out = np.empty(len(seeds))
    chosen = {}
    for p in (0, 1):
        other = parity != p
        best = max(family, key=lambda arm: tr[arm][other].mean())
        out[parity == p] = tr[best][parity == p]
        chosen["even" if p == 0 else "odd"] = best
    return out, chosen


def ci(values: np.ndarray, rng) -> list:
    idx = rng.integers(0, len(values), (BOOT, len(values)))
    m = values[idx].mean(axis=1)
    return [round(float(values.mean()), 2), round(float(np.percentile(m, 2.5)), 2), round(float(np.percentile(m, 97.5)), 2)]


def share(num: np.ndarray, den: np.ndarray, rng) -> list:
    """Ratio of means with a paired bootstrap interval."""
    idx = rng.integers(0, len(num), (BOOT, len(num)))
    r = num[idx].mean(axis=1) / np.where(np.abs(den[idx].mean(axis=1)) < 1e-9, np.nan, den[idx].mean(axis=1))
    return [round(float(num.mean() / den.mean()), 3) if abs(den.mean()) > 1e-9 else None,
            round(float(np.nanpercentile(r, 2.5)), 3), round(float(np.nanpercentile(r, 97.5)), 3)]


def analyse(split: str) -> dict:
    d = load(split)
    tr, seeds = d["tr"], d["seeds"]
    rng = np.random.default_rng(20261205)
    present = lambda names: [n for n in names if n in tr]   # noqa: E731
    oracle_family = present(["telemetry_only", "detect_standard"] + [f"oracle_{x}" for x in THRESHOLDS])
    look_family = present(["telemetry_only", "detect_standard"] + [f"look_wait_{w}" for w in WAITS])
    tel_family = present(["telemetry_only"] + [f"rule_{s}_{c}_{k}" for s, c, k in RULES])
    ideal_family = present(["telemetry_only", "ideal_end"] + [f"ideal_fixed_{t}" for t in FIXED])
    orc, orc_choice = crossfit(tr, seeds, oracle_family)
    look, look_choice = crossfit(tr, seeds, look_family)
    tel, tel_choice = crossfit(tr, seeds, tel_family)
    best_rule, best_choice = crossfit(tr, seeds, sorted(set(look_family) | set(tel_family)))
    nothing = tr["telemetry_only"]
    h_or = orc - nothing
    res = {"split": split, "seeds": len(seeds), "dropped_seeds": d["dropped"],
           "mean_TR": {arm: round(float(v.mean()), 2) for arm, v in sorted(tr.items())},
           "choices": {"oracle": orc_choice, "detector_rule": look_choice, "telemetry_rule": tel_choice, "best_rule": best_choice},
           "loss_telemetry_only": ci(100.0 - nothing, rng),
           "H_or": ci(h_or, rng),
           "G_oracle_minus_best_rule": ci(orc - best_rule, rng),
           "s_std": share(tr["detect_standard"] - nothing, h_or, rng),
           "s_pipe": share(look - nothing, h_or, rng),
           "best_threshold_mean_TR": {f"oracle_{x}": round(float(tr[f'oracle_{x}'].mean()), 2) for x in THRESHOLDS}}
    if len(tel_family) > 1:
        res["s_tel"] = share(tel - nothing, h_or, rng)
    if len(ideal_family) > 1:
        ideal, ideal_choice = crossfit(tr, seeds, ideal_family)
        res["choices"]["ideal_telemetry"] = ideal_choice
        res["s_tel_ideal"] = share(ideal - nothing, h_or, rng)
    if split == "main":
        g, h = res["G_oracle_minus_best_rule"], res["H_or"]
        s_tel, s_pipe = res.get("s_tel", [0, 0, 0])[0] or 0, res["s_pipe"][0] or 0
        if h[0] < 1.5 or s_tel >= 0.8:
            verdict = "STOP (premise): telemetry suffices or no headroom"
        elif s_pipe >= 0.9 or g[2] < 1.0:
            verdict = "NARROW to perception: a detector + rule takes the solver-side gain"
        elif h[0] >= 1.5 and h[1] > 0 and s_tel < 0.8 and s_pipe < 0.9 and g[0] >= 1.0 and g[1] > 0:
            verdict = "CONTINUE: knowing the event beats the strongest rule"
        else:
            verdict = "UNCLEAR: add seeds 460-519 and/or the random map"
        res["verdict"] = verdict
    return res


def main() -> None:
    split = sys.argv[1] if len(sys.argv) > 1 else "main"
    out = {split: analyse(split)}
    if split == "main" and (HERE / "traffic_episodes.jsonl").exists():
        out["traffic"] = analyse("traffic")
        out["M5_best_threshold"] = {"robots_200": out["main"]["choices"]["oracle"], "robots_100": out["traffic"]["choices"]["oracle"]}
    (HERE / f"results_{split}.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
