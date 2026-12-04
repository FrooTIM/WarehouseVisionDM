"""E02: E01 repeated on the LoRR 2023 small warehouse, with a corroborated telemetry rule, two
controls for the cost of closing and of rebuilding the planner, and a traffic comparison.

Protocol and hypotheses: REGISTRATION.md.  Run from the repository root:
    python3 -m experiments.e02_warehouse.run dev|test|traffic
"""
from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from wvdm.events import closures_for, read_map, sample_events
from wvdm.startkit import Limits, run_episode

HERE = Path(__file__).parent
MAP = "warehouse_small.domain/maps/warehouse_small.map"
TICKS = 2000
EVENTS_PER_EPISODE = 4
MARGIN = 2
LIMITS = Limits(plan_comm=200, action_move=20, initial_plan=1000, preprocess=5000)
SEEDS = {"dev": range(0, 8), "test": range(200, 240), "traffic": range(300, 320)}
THRESHOLDS = (50, 100, 200, 400, 800)
RULES = ((40, 200, 1), (40, 200, 2), (20, 200, 2), (80, 200, 2), (40, 50, 2))
TRAFFIC_THRESHOLDS = (100, 200, 400, 800)
PARALLEL = 4


def problem(team: int) -> str:
    return f"warehouse_small.domain/warehouse_small_{team}.json"


def obstacle_cells() -> list:
    rows, cols = read_map(MAP)
    return [r * cols + c for r, line in enumerate(rows) for c, ch in enumerate(line) if ch in "@T"]


def arms(split: str) -> list:
    """(name, team size, kind, parameter)."""
    if split == "dev":
        return ([("no_event", 200, "no_event", None), ("telemetry_only", 200, "none", None),
                 ("detect_standard", 200, "close", 0)]
                + [(f"oracle_{d}", 200, "close", d) for d in THRESHOLDS]
                + [("rule_" + "_".join(map(str, r)), 200, "rule", r) for r in RULES])
    if split == "traffic":
        return [(f"{name}@{team}", team, kind, parameter) for team in (100, 200)
                for name, kind, parameter in ([("no_event", "no_event", None), ("telemetry_only", "none", None),
                                               ("detect_standard", "close", 0)]
                                              + [(f"oracle_{d}", "close", d) for d in TRAFFIC_THRESHOLDS])]
    chosen = json.loads((HERE / "selected.json").read_text())
    out = [("no_event", 200, "no_event", None), ("telemetry_only", 200, "none", None),
           ("detect_standard", 200, "close", 0), ("oracle", 200, "close", chosen["oracle_threshold"]),
           ("close_no_event", 200, "close_no_event", 0), ("rebuild_only", 200, "rebuild_only", None)]
    if chosen["telemetry_rule"] is not None:
        out.append(("telemetry_rule", 200, "rule", tuple(chosen["telemetry_rule"])))
    return out


def _job(args) -> dict:
    split, seed, name, team, kind, parameter = args
    events = sample_events(MAP, seed, EVENTS_PER_EPISODE, TICKS, margin=MARGIN)
    keyword = {}
    if kind in ("none", "close", "rule"):
        keyword["events"] = events
    if kind == "close":
        keyword["closures"] = closures_for(events, parameter)
    if kind == "close_no_event":                       # the same closures, but nothing is blocked
        keyword["closures"] = closures_for(events, 0)
    if kind == "rebuild_only":                         # closing an obstacle changes nothing but rebuilds the planner
        walls = obstacle_cells()
        keyword["closures"] = [{"cells": [walls[k]], "from": e["start"], "to": e["end"]} for k, e in enumerate(events)]
    if kind == "rule":
        keyword["telemetry_rule"] = parameter
    try:
        row = run_episode(problem(team), TICKS, LIMITS, delay_seed=seed, tag=f"e02_{split}_{seed}_{name}", **keyword)
        row["failed"] = False
    except RuntimeError as error:
        row = {"failed": True, "error": str(error)[-300:], "tasks_finished": None}
    return {"split": split, "seed": seed, "arm": name, "team": team, "kind": kind,
            "parameter": list(parameter) if isinstance(parameter, tuple) else parameter,
            "events": [(e["start"], e["end"]) for e in events], **row}


def main() -> None:
    split = sys.argv[1]
    started = time.time()
    jobs = [(split, seed, name, team, kind, parameter)
            for seed in SEEDS[split] for name, team, kind, parameter in arms(split)]
    with Pool(PARALLEL) as pool:
        rows = pool.map(_job, jobs, chunksize=1)
    (HERE / f"{split}_episodes.json").write_text(json.dumps(rows) + "\n")
    print(len(rows), "episodes,", sum(r["failed"] for r in rows), "failed,", round(time.time() - started), "s")


if __name__ == "__main__":
    main()
