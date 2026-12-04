"""E02 analysis.  Run from the repository root:
    python3 -m experiments.e02_warehouse.analyze dev|test|traffic
On dev it also writes selected.json (oracle threshold and telemetry rule used on test).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent


def retained(rows: list, base_arm: str = "no_event") -> dict:
    """arm -> {seed: 100 * tasks of the arm / tasks without events on the same seed}."""
    tasks: dict = {}
    for r in rows:
        if not r["failed"]:
            tasks.setdefault(r["arm"], {})[r["seed"]] = r["tasks_finished"]
    base = tasks[base_arm]
    return {arm: {s: 100.0 * v / base[s] for s, v in by_seed.items() if s in base}
            for arm, by_seed in tasks.items() if arm != base_arm}


def interval(values: np.ndarray, rng, n: int = 10000) -> list:
    pick = rng.integers(0, len(values), (n, len(values)))
    means = values[pick].mean(axis=1)
    return [float(values.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def share(gain: np.ndarray, headroom: np.ndarray, rng, n: int = 10000) -> list:
    pick = rng.integers(0, len(gain), (n, len(gain)))
    ratios = gain[pick].mean(axis=1) / headroom[pick].mean(axis=1)
    return [float(gain.mean() / headroom.mean()), float(np.percentile(ratios, 2.5)), float(np.percentile(ratios, 97.5))]


def failures(rows: list) -> dict:
    out: dict = {}
    for r in rows:
        if r["failed"]:
            out[r["arm"]] = out.get(r["arm"], 0) + 1
    return out


def analyze_dev(rows: list) -> dict:
    tr = retained(rows)
    mean = {arm: float(np.mean(list(v.values()))) for arm, v in sorted(tr.items())}
    candidates = {a: m for a, m in mean.items() if a.startswith("oracle_") or a in ("detect_standard", "telemetry_only")}
    best = max(candidates, key=candidates.get)
    threshold = 0 if best == "detect_standard" else 10 ** 9 if best == "telemetry_only" else int(best.split("_")[1])
    rules = {a: m for a, m in mean.items() if a.startswith("rule_")}
    best_rule = max(rules, key=rules.get)
    rule = [int(x) for x in best_rule.split("_")[1:]] if rules[best_rule] > mean["telemetry_only"] else None
    closures = {a: float(np.mean([r["closures_made"] or 0 for r in rows if r["arm"] == a and not r["failed"]])) for a in rules}
    selected = {"oracle_threshold": threshold, "oracle_arm_on_dev": best,
                "telemetry_rule": rule, "telemetry_rule_arm_on_dev": best_rule}
    (HERE / "selected.json").write_text(json.dumps(selected, indent=2) + "\n")
    return {"retained_mean": mean, "rule_closures_per_episode": closures, "selected": selected}


def analyze_test(rows: list) -> dict:
    rng = np.random.default_rng(0)
    tr = retained(rows)
    seeds = sorted(set.intersection(*(set(v) for v in tr.values())))
    arm = {name: np.array([tr[name][s] for s in seeds]) for name in tr}
    none = arm["telemetry_only"]
    headroom = arm["oracle"] - none
    detect_gain = arm["detect_standard"] - none
    out = {"paired_episodes": len(seeds),
           "retained_mean": {a: float(v.mean()) for a, v in sorted(arm.items())},
           "loss_of_telemetry_only_points": interval(100.0 - none, rng),
           "oracle_headroom_points": interval(headroom, rng),
           "detect_standard_gain_points": interval(detect_gain, rng),
           "oracle_minus_detect_standard_points": interval(headroom - detect_gain, rng),
           "detect_standard_share_of_headroom": share(detect_gain, headroom, rng),
           "cost_of_closing_without_event_points": interval(100.0 - arm["close_no_event"], rng),
           "cost_of_rebuilding_only_points": interval(100.0 - arm["rebuild_only"], rng),
           "detect_standard_worse_than_nothing_episodes": int((detect_gain < 0).sum()),
           "oracle_worse_than_nothing_episodes": int((headroom < 0).sum())}
    if "telemetry_rule" in arm:
        rule_gain = arm["telemetry_rule"] - none
        out["telemetry_rule_gain_points"] = interval(rule_gain, rng)
        out["telemetry_rule_share_of_headroom"] = share(rule_gain, headroom, rng)
        out["telemetry_rule_closures_per_episode"] = float(np.mean(
            [r["closures_made"] or 0 for r in rows if r["arm"] == "telemetry_rule" and not r["failed"]]))
        best_share = max(0.0, out["telemetry_rule_share_of_headroom"][0])
    else:
        best_share = 0.0
    h = out["oracle_headroom_points"]
    d = out["detect_standard_share_of_headroom"][0]
    out["best_telemetry_share_of_headroom"] = best_share
    out["hypotheses"] = {
        "H1_loss_at_least_2_points": out["loss_of_telemetry_only_points"][0] >= 2.0 and out["loss_of_telemetry_only_points"][1] > 0.0,
        "H2_headroom_at_least_1.5_points": h[0] >= 1.5 and h[1] > 0.0,
        "H2_strong_headroom_at_least_3_points": h[0] >= 3.0 and h[1] > 0.0,
        "H3_telemetry_recovers_less_than_80_percent": best_share < 0.8,
        "H4_verdict": "continue" if d <= 0.75 else "against" if d >= 0.9 else "unclear",
    }
    return out


def analyze_traffic(rows: list) -> dict:
    rng = np.random.default_rng(0)
    out = {}
    for team in (100, 200):
        part = [dict(r, arm=r["arm"].split("@")[0]) for r in rows if r["team"] == team]
        tr = retained(part)
        seeds = sorted(set.intersection(*(set(v) for v in tr.values())))
        arm = {name: np.array([tr[name][s] for s in seeds]) for name in tr}
        curve = {name: interval(v, rng) for name, v in sorted(arm.items())}
        closing = {k: v for k, v in curve.items() if k != "telemetry_only"}
        best = max(closing, key=lambda k: closing[k][0])
        out[str(team)] = {"paired_episodes": len(seeds), "retained": curve, "best_closing_rule": best}
    out["H6_best_threshold_differs_between_traffic_levels"] = out["100"]["best_closing_rule"] != out["200"]["best_closing_rule"]
    return out


def main() -> None:
    split = sys.argv[1]
    rows = json.loads((HERE / f"{split}_episodes.json").read_text())
    result = {"split": split, "episodes": len(rows), "failed_episodes": failures(rows)}
    result.update({"dev": analyze_dev, "test": analyze_test, "traffic": analyze_traffic}[split](rows))
    (HERE / f"{split}_results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
