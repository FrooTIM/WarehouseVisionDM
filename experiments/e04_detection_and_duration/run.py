"""E04: event layer v2 (a robot whose move is refused drops its committed actions; partial planner
rebuild), tasks and starts varied per seed, machine load guarded.  Questions: does seeing an event
before a robot runs into it matter (cameras vs an ideal telemetry detector), does knowing its
duration matter (cross-fitted threshold vs always closing), what closing costs, whether the best
threshold moves with traffic, and whether the warehouse and the random map agree.

Protocol: REGISTRATION.md.  Run from the repository root:
    python3 -m experiments.e04_detection_and_duration.run main|traffic|random
"""
from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from wvdm.events import closures_for, read_map, sample_events
from wvdm.startkit import PROBLEMS, Limits, run_episode

HERE = Path(__file__).parent
TICKS = 2000
LIMITS = Limits(plan_comm=200, action_move=20, initial_plan=1000, preprocess=5000)
THRESHOLDS = (50, 100, 200, 400, 800)
FIXED = (100, 200, 400, 800)
PARALLEL = 4
MAX_LOAD = 14.0          # wait before an episode while the 1-minute load average is above this (10 cores)

SETUPS = {
    # split: (problem json, map, team, events per episode, margin, seeds)
    "main": ("warehouse_small.domain/warehouse_small_400.json", "warehouse_small.domain/maps/warehouse_small.map", 200, 4, 2, range(400, 460)),
    "traffic": ("warehouse_small.domain/warehouse_small_400.json", "warehouse_small.domain/maps/warehouse_small.map", 100, 4, 2, range(400, 460)),
    "random": ("random.domain/random-example_400.json", "random.domain/maps/random-64-64-10.map", 400, 6, 8, range(500, 540)),
}


def arms(split: str) -> list:
    base = ([("no_event", "no_event", None), ("telemetry_only", "none", None), ("detect_standard", "close", 0)]
            + [(f"oracle_{d}", "close", d) for d in THRESHOLDS])
    if split == "traffic":
        return base
    if split == "random":
        return base + [("ideal_end", "ideal", "end")]
    return (base + [("ideal_end", "ideal", "end")] + [(f"ideal_fixed_{t}", "ideal", f"fixed,{t}") for t in FIXED]
            + [("close_no_event", "close_no_event", 0), ("rebuild_only", "rebuild_only", None)])


def per_seed_files(split: str, seed: int, tag: str) -> dict:
    """Start cells and task order drawn from the seed (review B5: the same files on every seed
    left only delays and events to vary).  Starts: a random subset of the competition's start file
    (warehouse) or random free cells (random map); tasks: the competition's tasks, shuffled."""
    problem, map_file, team, *_ = SETUPS[split]
    source = PROBLEMS / problem
    config = json.loads(source.read_text())
    rng = np.random.default_rng([20261205, seed])
    def body(path):
        lines = [l for l in (source.parent / path).read_text().splitlines() if l.strip() and not l.startswith("#")]
        return lines[1:1 + int(lines[0])]
    if split == "random":
        rows, cols = read_map(map_file)
        free = [r * cols + c for r, line in enumerate(rows) for c, ch in enumerate(line) if ch not in "@T"]
        starts = [str(x) for x in rng.choice(free, team, replace=False)]
    else:
        starts = list(rng.choice(body(config["agentFile"]), team, replace=False))
    tasks = body(config["taskFile"])
    rng.shuffle(tasks)
    agent_file = f"agents/_wvdm_{tag}.agents"
    task_file = f"tasks/_wvdm_{tag}.tasks"
    (source.parent / agent_file).write_text(f"{team}\n" + "\n".join(starts) + "\n")
    (source.parent / task_file).write_text(f"{len(tasks)}\n" + "\n".join(tasks) + "\n")
    return {"agentFile": agent_file, "taskFile": task_file, "teamSize": team}


def walls(map_file: str) -> list:
    rows, cols = read_map(map_file)
    return [r * cols + c for r, line in enumerate(rows) for c, ch in enumerate(line) if ch in "@T"]


def _job(args) -> dict:
    split, seed, name, kind, parameter = args
    problem, map_file, team, n_events, margin, _ = SETUPS[split]
    events = sample_events(map_file, seed, n_events, TICKS, margin=margin)
    tag = f"e04_{split}_{seed}_{name}"
    overrides = per_seed_files(split, seed, tag)
    keyword = {"rebuild": "partial", "release": True, "overrides": overrides, "max_load": MAX_LOAD}
    if kind in ("none", "close", "ideal"):
        keyword["events"] = events
    if kind == "close":
        keyword["closures"] = closures_for(events, parameter)
    if kind == "close_no_event":
        keyword["closures"] = closures_for(events, 0)
    if kind == "rebuild_only":
        w = walls(map_file)
        keyword["closures"] = [{"cells": [w[k]], "from": e["start"], "to": e["end"]} for k, e in enumerate(events)]
    if kind == "ideal":
        keyword["telemetry_ideal"] = parameter
    try:
        row = run_episode(problem, TICKS, LIMITS, delay_seed=seed, tag=tag, **keyword)
        row["failed"] = False
    except RuntimeError as error:
        row = {"failed": True, "error": str(error)[-1500:], "tasks_finished": None}
    finally:
        for key in ("agentFile", "taskFile"):
            (PROBLEMS / problem).parent.joinpath(overrides[key]).unlink(missing_ok=True)
    return {"split": split, "seed": seed, "arm": name, "team": team, "kind": kind, "parameter": parameter,
            "events": [(e["start"], e["end"]) for e in events], **row}


def main() -> None:
    split = sys.argv[1]
    started = time.time()
    jobs = [(split, seed, n, k, p) for seed in SETUPS[split][5] for n, k, p in arms(split)]
    with Pool(PARALLEL) as pool:
        rows = pool.map(_job, jobs, chunksize=1)
    (HERE / f"{split}_episodes.json").write_text(json.dumps(rows) + "\n")
    print(len(rows), "episodes,", sum(r["failed"] for r in rows), "failed,", round(time.time() - started), "s")


if __name__ == "__main__":
    main()
