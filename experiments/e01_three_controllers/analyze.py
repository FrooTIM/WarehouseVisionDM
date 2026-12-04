"""E01 analysis.  Run from the repository root:
    python3 -m experiments.e01_three_controllers.analyze dev|test
On dev it also writes selected.json (the oracle threshold and the telemetry rule used on test).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent


def retained(rows: list) -> dict:
    """arm -> {seed: tasks with the arm / tasks without events on the same seed, in percent}."""
    tasks: dict = {}
    for r in rows:
        if not r["failed"]:
            tasks.setdefault(r["arm"], {})[r["seed"]] = r["tasks_finished"]
    base = tasks["no_event"]
    return {arm: {s: 100.0 * v / base[s] for s, v in by_seed.items() if s in base}
            for arm, by_seed in tasks.items() if arm != "no_event"}


def interval(values: np.ndarray, rng, n: int = 10000) -> list:
    """Mean and a 95 % interval from resampling episodes."""
    pick = rng.integers(0, len(values), (n, len(values)))
    means = values[pick].mean(axis=1)
    return [float(values.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def share(gain: np.ndarray, headroom: np.ndarray, rng, n: int = 10000) -> list:
    """Share of the oracle's headroom recovered: ratio of mean gains, with a 95 % interval."""
    pick = rng.integers(0, len(gain), (n, len(gain)))
    ratios = gain[pick].mean(axis=1) / headroom[pick].mean(axis=1)
    return [float(gain.mean() / headroom.mean()), float(np.percentile(ratios, 2.5)), float(np.percentile(ratios, 97.5))]


def analyze(split: str) -> dict:
    rows = json.loads((HERE / f"{split}_episodes.json").read_text())
    tr = retained(rows)
    failures = {}
    for r in rows:
        if r["failed"]:
            failures[r["arm"]] = failures.get(r["arm"], 0) + 1
    out = {"split": split, "episodes": len(rows), "failed_episodes": failures,
           "retained_mean": {arm: float(np.mean(list(v.values()))) for arm, v in sorted(tr.items())},
           "episodes_per_arm": {arm: len(v) for arm, v in sorted(tr.items())}}
    if split == "dev":
        oracle = {arm: m for arm, m in out["retained_mean"].items()
                  if arm.startswith("oracle_") or arm in ("detect_standard", "telemetry_only")}
        best = max(oracle, key=oracle.get)
        threshold = 0 if best == "detect_standard" else None if best == "telemetry_only" else int(best.split("_")[1])
        rules = {arm: m for arm, m in out["retained_mean"].items() if arm.startswith("rule_")}
        best_rule = max(rules, key=rules.get)
        rule = [int(x) for x in best_rule.split("_")[1:]] if rules[best_rule] > out["retained_mean"]["telemetry_only"] else None
        # an oracle that never closes is the telemetry-only solver; keep the experiment defined
        out["selected"] = {"oracle_threshold": threshold if threshold is not None else 10 ** 9,
                           "oracle_arm_on_dev": best, "telemetry_rule": rule, "telemetry_rule_arm_on_dev": best_rule}
        (HERE / "selected.json").write_text(json.dumps(out["selected"], indent=2) + "\n")
    else:   # test and replication
        rng = np.random.default_rng(0)
        seeds = sorted(set.intersection(*(set(v) for v in tr.values())))
        arm = {name: np.array([tr[name][s] for s in seeds]) for name in tr}
        loss = 100.0 - arm["telemetry_only"]
        headroom = arm["oracle"] - arm["telemetry_only"]
        detect_gain = arm["detect_standard"] - arm["telemetry_only"]
        out["paired_episodes"] = len(seeds)
        out["loss_of_telemetry_only_points"] = interval(loss, rng)
        out["oracle_headroom_points"] = interval(headroom, rng)
        out["detect_standard_gain_points"] = interval(detect_gain, rng)
        out["oracle_minus_detect_standard_points"] = interval(headroom - detect_gain, rng)
        out["detect_standard_share_of_headroom"] = share(detect_gain, headroom, rng)
        if "telemetry_rule" in arm:
            rule_gain = arm["telemetry_rule"] - arm["telemetry_only"]
            out["telemetry_rule_gain_points"] = interval(rule_gain, rng)
            out["telemetry_rule_share_of_headroom"] = share(rule_gain, headroom, rng)
            telemetry_share = out["telemetry_rule_share_of_headroom"][0]
        else:
            telemetry_share = 0.0     # no rule beat doing nothing on dev: the best telemetry controller is the solver itself
        out["best_telemetry_share_of_headroom"] = max(0.0, telemetry_share)
        h = out["oracle_headroom_points"]
        d = out["detect_standard_share_of_headroom"][0]
        out["hypotheses"] = {
            "H1_loss_at_least_2_points": out["loss_of_telemetry_only_points"][0] >= 2.0 and out["loss_of_telemetry_only_points"][1] > 0.0,
            "H2_headroom_at_least_1.5_points": h[0] >= 1.5 and h[1] > 0.0,
            "H2_strong_headroom_at_least_3_points": h[0] >= 3.0 and h[1] > 0.0,
            "H3_telemetry_recovers_less_than_80_percent": out["best_telemetry_share_of_headroom"] < 0.8,
            "H4_verdict": "continue" if d <= 0.75 else "against" if d >= 0.9 else "unclear",
        }
    (HERE / f"{split}_results.json").write_text(json.dumps(out, indent=2) + "\n")
    return out


if __name__ == "__main__":
    print(json.dumps(analyze(sys.argv[1]), indent=2))
