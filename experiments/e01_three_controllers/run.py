"""E01: what a fleet solver loses on hidden events and how much three kinds of controller get back.

Protocol and hypotheses: REGISTRATION.md.  Run from the repository root:
    python3 -m experiments.e01_three_controllers.run dev|test
"""
from __future__ import annotations

import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from wvdm.events import closures_for, sample_events
from wvdm.startkit import Limits, run_episode

HERE = Path(__file__).parent
PROBLEM = "random.domain/random-example_400.json"
MAP = "random.domain/maps/random-64-64-10.map"
TICKS = 2000
EVENTS_PER_EPISODE = 6
LIMITS = Limits(plan_comm=200, action_move=20, initial_plan=1000, preprocess=5000)
SEEDS = {"dev": range(0, 8), "test": range(100, 140), "replication": range(100, 140)}   # replication: same seeds, closure fix of 2026-12-04
THRESHOLDS = (50, 100, 200, 400, 800)                       # oracle: close events at least this long
RULES = ((20, 50), (40, 50), (40, 200), (80, 200))           # telemetry rule: (T_stop, T_close)
PARALLEL = 4


def arms(split: str) -> list:
    """(name, kind, parameter).  On dev every setting is run; on test only the selected ones."""
    fixed = [("no_event", "no_event", None), ("telemetry_only", "none", None), ("detect_standard", "close", 0)]
    if split == "dev":
        return (fixed + [(f"oracle_{d}", "close", d) for d in THRESHOLDS]
                + [(f"rule_{a}_{b}", "rule", (a, b)) for a, b in RULES])
    chosen = json.loads((HERE / "selected.json").read_text())
    out = fixed + [("oracle", "close", chosen["oracle_threshold"])]
    if chosen["telemetry_rule"] is not None:
        out.append(("telemetry_rule", "rule", tuple(chosen["telemetry_rule"])))
    return out


def _job(args) -> dict:
    split, seed, name, kind, parameter = args
    events = sample_events(MAP, seed, EVENTS_PER_EPISODE, TICKS)
    keyword = {}
    if kind != "no_event":
        keyword["events"] = events
    if kind == "close":
        keyword["closures"] = closures_for(events, parameter)
    if kind == "rule":
        keyword["telemetry_rule"] = parameter
    try:
        row = run_episode(PROBLEM, TICKS, LIMITS, delay_seed=seed, tag=f"e01_{split}_{seed}_{name}", **keyword)
        row["failed"] = False
    except RuntimeError as error:                      # a crash of the solver is a result, not a gap
        row = {"failed": True, "error": str(error)[-300:], "tasks_finished": None}
    return {"split": split, "seed": seed, "arm": name, "kind": kind,
            "parameter": None if parameter is None or (isinstance(parameter, float) and math.isinf(parameter)) else parameter,
            "events": [(e["start"], e["end"]) for e in events], **row}


def main() -> None:
    split = sys.argv[1]
    started = time.time()
    jobs = [(split, seed, name, kind, parameter) for seed in SEEDS[split] for name, kind, parameter in arms(split)]
    with Pool(PARALLEL) as pool:
        rows = pool.map(_job, jobs, chunksize=1)
    (HERE / f"{split}_episodes.json").write_text(json.dumps(rows) + "\n")
    print(len(rows), "episodes,", sum(r["failed"] for r in rows), "failed,", round(time.time() - started), "s")


if __name__ == "__main__":
    main()
