"""E04 analysis.  Run from the repository root:
    python3 -m experiments.e04_detection_and_duration.analyze
Reads main_episodes.json and, if present, traffic_episodes.json and random_episodes.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent


def table(rows: list) -> tuple:
    """seeds present in every arm, and arm -> array of TR (percent of the no-event run, same seed)."""
    tasks: dict = {}
    for r in rows:
        if not r["failed"]:
            tasks.setdefault(r["arm"].split("@")[0], {})[r["seed"]] = r["tasks_finished"]
    base = tasks.pop("no_event")
    seeds = sorted(set(base).intersection(*(set(v) for v in tasks.values())))
    return seeds, {a: np.array([100.0 * v[s] / base[s] for s in seeds]) for a, v in tasks.items()}


def ci(values: np.ndarray, rng, n: int = 10000) -> list:
    pick = rng.integers(0, len(values), (n, len(values)))
    m = values[pick].mean(axis=1)
    return [float(values.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def ratio(num: np.ndarray, den: np.ndarray, rng, n: int = 10000) -> list:
    pick = rng.integers(0, len(num), (n, len(num)))
    r = num[pick].mean(axis=1) / den[pick].mean(axis=1)
    return [float(num.mean() / den.mean()), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]


def cross_fit(seeds: list, arm: dict, candidates: list) -> tuple:
    """Per seed, the TR of the candidate that is best on the seeds of the other parity."""
    parity = np.array([s % 2 for s in seeds])
    out = np.zeros(len(seeds))
    chosen = {}
    for half in (0, 1):
        other = parity != half
        best = max(candidates, key=lambda c: arm[c][other].mean())
        chosen[f"for_{'even' if half == 0 else 'odd'}_seeds"] = best
        out[parity == half] = arm[best][parity == half]
    return out, chosen


def load_summary(rows: list) -> dict:
    """Machine load around the episodes (review A2): the planner is anytime, so load changes plans."""
    ok = [r for r in rows if not r["failed"]]
    seconds = np.array([r["seconds"] for r in ok])
    before = np.array([r["load_before"] for r in ok])
    return {"seconds_median": float(np.median(seconds)), "seconds_p95": float(np.percentile(seconds, 95)),
            "load_before_median": float(np.median(before)), "load_before_max": float(before.max()),
            "episodes_started_above_14": int((before > 14).sum())}


def main() -> None:
    rng = np.random.default_rng(0)
    rows = json.loads((HERE / "main_episodes.json").read_text())
    seeds, arm = table(rows)
    none, detect = arm["telemetry_only"], arm["detect_standard"]
    oracle_cf, oracle_chosen = cross_fit(seeds, arm, ["detect_standard"] + [f"oracle_{d}" for d in (50, 100, 200, 400, 800)])
    fixed_cf, fixed_chosen = cross_fit(seeds, arm, [f"ideal_fixed_{t}" for t in (100, 200, 400, 800)])
    camera_gain = detect - none
    out = {
        "episodes": len(rows), "failed": sum(r["failed"] for r in rows), "paired_seeds": len(seeds),
        "retained_mean": {a: float(v.mean()) for a, v in sorted(arm.items())},
        "loss_of_telemetry_only": ci(100.0 - none, rng),
        "camera_gain_detect_standard": ci(camera_gain, rng),
        "ideal_end_gain": ci(arm["ideal_end"] - none, rng),
        "detect_minus_ideal_end": ci(detect - arm["ideal_end"], rng),
        "ideal_end_share_of_camera_gain": ratio(arm["ideal_end"] - none, camera_gain, rng),
        "ideal_fixed_cross_fitted_gain": ci(fixed_cf - none, rng), "ideal_fixed_chosen": fixed_chosen,
        "ideal_fixed_share_of_camera_gain": ratio(fixed_cf - none, camera_gain, rng),
        "oracle_cross_fitted_minus_detect": ci(oracle_cf - detect, rng), "oracle_chosen": oracle_chosen,
        "cost_close_no_event": ci(100.0 - arm["close_no_event"], rng),
        "cost_rebuild_only": ci(100.0 - arm["rebuild_only"], rng),
    }
    share = out["ideal_end_share_of_camera_gain"][0]
    diff = out["detect_minus_ideal_end"]
    h4 = out["oracle_cross_fitted_minus_detect"]
    out["hypotheses"] = {
        "H1_loss_at_least_2": out["loss_of_telemetry_only"][0] >= 2 and out["loss_of_telemetry_only"][1] > 0,
        "H2_camera_gain_at_least_1.5": out["camera_gain_detect_standard"][0] >= 1.5 and out["camera_gain_detect_standard"][1] > 0,
        "H3_early_detection": "holds" if share < 0.8 and diff[1] > 0 else "fails" if share >= 0.8 else "unclear",
        "H4_duration": "holds" if h4[0] >= 1 and h4[1] > 0 else "fails" if h4[2] < 1 else "unclear",
    }
    out["load"] = load_summary(rows)
    randomf = HERE / "random_episodes.json"
    if randomf.exists():
        rrows = json.loads(randomf.read_text())
        rseeds, rarm = table(rrows)
        r_cf, r_chosen = cross_fit(rseeds, rarm, ["detect_standard"] + [f"oracle_{d}" for d in (50, 100, 200, 400, 800)])
        rgain = rarm["detect_standard"] - rarm["telemetry_only"]
        out["random_map"] = {"episodes": len(rrows), "failed": sum(r["failed"] for r in rrows), "paired_seeds": len(rseeds),
                             "retained_mean": {a: float(v.mean()) for a, v in sorted(rarm.items())},
                             "loss_of_telemetry_only": ci(100.0 - rarm["telemetry_only"], rng),
                             "camera_gain_detect_standard": ci(rgain, rng),
                             "detect_minus_ideal_end": ci(rarm["detect_standard"] - rarm["ideal_end"], rng),
                             "ideal_end_share_of_camera_gain": ratio(rarm["ideal_end"] - rarm["telemetry_only"], rgain, rng),
                             "oracle_cross_fitted_minus_detect": ci(r_cf - rarm["detect_standard"], rng), "oracle_chosen": r_chosen,
                             "load": load_summary(rrows)}
    traffic = HERE / "traffic_episodes.json"
    if traffic.exists():
        trows = json.loads(traffic.read_text())
        tseeds, tarm = table(trows)
        t_cf, t_chosen = cross_fit(tseeds, tarm, ["detect_standard"] + [f"oracle_{d}" for d in (50, 100, 200, 400, 800)])
        best200 = max(["detect_standard"] + [f"oracle_{d}" for d in (50, 100, 200, 400, 800)], key=lambda c: arm[c].mean())
        best100 = max(["detect_standard"] + [f"oracle_{d}" for d in (50, 100, 200, 400, 800)], key=lambda c: tarm[c].mean())
        out["traffic_100"] = {"load": load_summary(trows), "episodes": len(trows), "failed": sum(r["failed"] for r in trows), "paired_seeds": len(tseeds),
                              "retained_mean": {a: float(v.mean()) for a, v in sorted(tarm.items())},
                              "loss_of_telemetry_only": ci(100.0 - tarm["telemetry_only"], rng),
                              "camera_gain_detect_standard": ci(tarm["detect_standard"] - tarm["telemetry_only"], rng),
                              "oracle_cross_fitted_minus_detect": ci(t_cf - tarm["detect_standard"], rng), "oracle_chosen": t_chosen}
        out["H6_best_rule"] = {"at_100": best100, "at_200": best200, "differs": best100 != best200}
    (HERE / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
