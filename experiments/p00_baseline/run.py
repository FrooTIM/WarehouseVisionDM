"""P00: the unchanged Start-Kit solver on its own example problems.

Not a registered experiment.  It answers three practical questions before any event layer
exists: does the solver build and run here, how long an episode takes, and how much the task
count varies between runs of the same input (the default planner is anytime, so its plans
depend on wall-clock time).

Run from the repository root:  python3 -m experiments.p00_baseline.run
"""
from __future__ import annotations

import json
import platform
import statistics
from pathlib import Path

from wvdm.startkit import Limits, run_episode

HERE = Path(__file__).parent
CASES = [
    # name, problem, ticks, limits, delay seeds, repeats of each seed
    ("random400_fast", "random.domain/random-example_400.json", 600, Limits(200, 20), (0, 1, 2), 3),
    ("random400_default", "random.domain/random-example_400.json", 600, Limits(), (0,), 2),
    ("warehouse2500_default", "warehouse.domain/fulfill-example_2500.json", 600, Limits(), (0, 1), 1),
    ("warehouse2500_half", "warehouse.domain/fulfill-example_2500.json", 600, Limits(500, 50), (0,), 1),
]


def main() -> None:
    rows = []
    for name, problem, ticks, limits, seeds, repeats in CASES:
        for seed in seeds:
            for repeat in range(repeats):
                row = {"case": name, "repeat": repeat, **run_episode(problem, ticks, limits, seed, tag=name)}
                rows.append(row)
                print(name, seed, repeat, row["tasks_finished"], row["seconds"], flush=True)
    summary = {}
    for name, *_ in CASES:
        part = [r for r in rows if r["case"] == name]
        tasks = [r["tasks_finished"] for r in part]
        same_seed = {}
        for r in part:
            same_seed.setdefault(r["delay_seed"], []).append(r["tasks_finished"])
        spread = [max(v) - min(v) for v in same_seed.values() if len(v) > 1]
        summary[name] = {"episodes": len(part), "tasks_mean": statistics.mean(tasks), "tasks_min": min(tasks),
                         "tasks_max": max(tasks), "largest_spread_within_one_seed": max(spread) if spread else None,
                         "seconds_mean": statistics.mean(r["seconds"] for r in part),
                         "ticks_per_second": part[0]["ticks"] / statistics.mean(r["seconds"] for r in part),
                         "errors": sum(r["planner_errors"] + r["schedule_errors"] + r["entry_timeouts"] for r in part)}
    out = {"machine": platform.platform(), "processor": platform.processor(), "startkit": "v3.1.0",
           "summary": summary, "episodes": rows}
    (HERE / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
