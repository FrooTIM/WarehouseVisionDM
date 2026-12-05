"""E06 analysis: the registered quantities (REGISTRATION.md) from main_episodes.jsonl.

    python -m experiments.e06_telemetry_rule_plus.analyze
Writes results_main.json and prints it.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.e05_strong_rules.analyze import ci, crossfit, share

from .run import BUMPS, RULES, rule_name

HERE = Path(__file__).parent


def load() -> dict:
    rows = [json.loads(l) for l in (HERE / "main_episodes.jsonl").read_text().splitlines()]
    # a crashed episode that was rerun successfully counts as its rerun; a seed with an episode
    # that never finished is dropped for every arm (paired comparisons)
    tasks, failed = {}, set()
    for r in rows:
        if r["failed"]:
            failed.add((r["seed"], r["arm"]))
        else:
            tasks.setdefault(r["arm"], {})[r["seed"]] = r["tasks_finished"]
    bad = {s for s, a in failed if s not in tasks.get(a, {})}
    seeds = [s for s in sorted(set(tasks["no_event"]) - bad) if all(s in v for v in tasks.values())]
    return {"seeds": seeds, "dropped": sorted(bad), "rows": rows,
            "tr": {arm: np.array([100.0 * v[s] / tasks["no_event"][s] for s in seeds]) for arm, v in tasks.items()}}


def main() -> None:
    d = load()
    tr, seeds = d["tr"], d["seeds"]
    rng = np.random.default_rng(20261205)
    old = ["telemetry_only"] + [rule_name(p) for p in RULES if p[3] == 1 and p[4] == 1]
    stall = ["telemetry_only"] + [rule_name(p) for p in RULES]
    bump = ["telemetry_only"] + [rule_name(p) for p in BUMPS]
    plus = sorted(set(stall) | set(bump))
    oracle = ["telemetry_only", "detect_standard", "oracle_50"]
    detector = ["detect_standard", "look_wait_25", "look_wait_100"]
    nothing = tr["telemetry_only"]
    orc, c_orc = crossfit(tr, seeds, oracle)
    h_or = orc - nothing
    picks = {}
    gains = {}
    for name, fam in (("old_rule", old), ("stall_rule", stall), ("bump_rule", bump), ("telemetry_plus", plus),
                      ("detector_rule", detector)):
        v, c = crossfit(tr, seeds, fam)
        picks[name] = c
        gains[name] = v
    ideal = tr["ideal_end"]
    s_old = share(gains["old_rule"] - nothing, h_or, rng)
    s_plus = share(gains["telemetry_plus"] - nothing, h_or, rng)
    D = ci(gains["detector_rule"] - gains["telemetry_plus"], rng)
    if s_plus[0] is not None and s_plus[0] >= 0.8:
        verdict = "TELEMETRY ENOUGH: a strong telemetry rule takes the oracle's headroom (section 10 stop)"
    elif D[0] >= 1.0 and D[1] > 0:
        verdict = "DETECTOR ADDS: the strong telemetry rule falls short and a detector + rule beats it"
    else:
        verdict = "UNCLEAR: add seeds 460-519"
    load_before = [r["load_before"] for r in d["rows"] if not r["failed"]]
    res = {"seeds": len(seeds), "dropped_seeds": d["dropped"],
           "mean_TR": {arm: round(float(v.mean()), 2) for arm, v in sorted(tr.items())},
           "choices": {"oracle": c_orc, **picks},
           "loss_telemetry_only": ci(100.0 - nothing, rng),
           "H_or": ci(h_or, rng),
           "s_old": s_old, "s_stall_plus": share(gains["stall_rule"] - nothing, h_or, rng),
           "s_bump": share(gains["bump_rule"] - nothing, h_or, rng),
           "s_tel_plus": s_plus,
           "s_ideal_end": share(ideal - nothing, h_or, rng),
           "gain_from_strengthening_TR": ci(gains["telemetry_plus"] - gains["old_rule"], rng),
           "D_detector_minus_tel_plus": D,
           "ideal_end_minus_tel_plus": ci(ideal - gains["telemetry_plus"], rng),
           "verdict": verdict,
           "episodes": len(d["rows"]), "crashed_episodes": [[r["seed"], r["arm"]] for r in d["rows"] if r["failed"]],
           "planner_error_episodes": sum(1 for r in d["rows"] if not r["failed"] and r["planner_errors"] > 0),
           "load_before_mean_max": [round(float(np.mean(load_before)), 1), max(load_before)]}
    (HERE / "results_main.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
