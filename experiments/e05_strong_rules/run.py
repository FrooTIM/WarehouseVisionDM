"""E05: strong rules against knowing the event.  How much of the oracle's headroom do a tuned
telemetry rule and a perfect detector with a look-wait-close rule take?  Same simulator setup as
E04 (event layer v2, refused robots released, partial rebuild, starts and tasks drawn per seed).

Protocol: REGISTRATION.md.  Run from the repository root:
    python -m experiments.e05_strong_rules.run smoke             # a few episodes, checks the build
    python -m experiments.e05_strong_rules.run main  [--parallel 6]
    python -m experiments.e05_strong_rules.run traffic [--parallel 6]
Episodes are appended to <split>_episodes.jsonl as they finish; a rerun skips finished ones.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from multiprocessing import Pool
from pathlib import Path

from experiments.e04_detection_and_duration.run import LIMITS, SETUPS as E04_SETUPS, TICKS, per_seed_files
from wvdm.events import closures_for, sample_events
from wvdm.startkit import PROBLEMS, run_episode

HERE = Path(__file__).parent
THRESHOLDS = (50, 100, 200, 400, 800)            # oracle: close events that last at least D ticks
WAITS = (25, 50, 100, 200)                       # detector rule: wait W ticks, close if still there
RULES = [(s, c, k) for s in (10, 20, 40) for c in (100, 400) for k in (1, 2)]   # telemetry rule grid
FIXED = (100, 200, 400, 800)                     # ideal telemetry: close for T ticks from the first refusal

SETUPS = {
    "main": E04_SETUPS["main"],
    "traffic": E04_SETUPS["traffic"],
    "smoke": E04_SETUPS["main"][:5] + (range(990, 992),),
}


def arms(split: str) -> list:
    """(name, kind, parameter)."""
    base = ([("no_event", "no_event", None), ("telemetry_only", "none", None), ("detect_standard", "close", 0)]
            + [(f"oracle_{d}", "close", d) for d in THRESHOLDS]
            + [(f"look_wait_{w}", "look_wait", w) for w in WAITS])
    if split == "traffic":
        return base
    full = (base + [(f"rule_{s}_{c}_{k}", "rule", (s, c, k)) for s, c, k in RULES]
            + [("ideal_end", "ideal", "end")] + [(f"ideal_fixed_{t}", "ideal", f"fixed,{t}") for t in FIXED])
    if split == "smoke":
        keep = {"no_event", "telemetry_only", "detect_standard", "oracle_200", "look_wait_50", "rule_20_400_2", "ideal_end"}
        return [a for a in full if a[0] in keep]
    return full


def look_wait_closures(events: list, wait: int) -> list:
    """A perfect detector that keeps looking: an event still present `wait` ticks after it began is
    closed from then until it ends.  Shorter events are never closed."""
    return [{"cells": e["cells"], "from": e["start"] + wait, "to": e["end"]}
            for e in events if e["end"] - e["start"] > wait]


def _job(args) -> dict:
    split, seed, name, kind, parameter, ticks, max_load = args
    problem, map_file, team, n_events, margin, _ = SETUPS[split]
    events = sample_events(map_file, seed, n_events, ticks, margin=margin)
    tag = f"e05_{split}_{seed}_{name}"
    overrides = per_seed_files(split if split != "smoke" else "main", seed, tag)
    keyword = {"rebuild": "partial", "release": True, "overrides": overrides, "max_load": max_load}
    if kind != "no_event":
        keyword["events"] = events
    if kind == "close":
        keyword["closures"] = closures_for(events, parameter)
    elif kind == "look_wait":
        keyword["closures"] = look_wait_closures(events, parameter)
    elif kind == "rule":
        keyword["telemetry_rule"] = parameter
    elif kind == "ideal":
        keyword["telemetry_ideal"] = parameter
    try:
        row = run_episode(problem, ticks, LIMITS, delay_seed=seed, tag=tag, **keyword)
        row["failed"] = False
    except RuntimeError as error:
        row = {"failed": True, "error": str(error)[-1500:], "tasks_finished": None}
    finally:
        for key in ("agentFile", "taskFile"):
            (PROBLEMS / problem).parent.joinpath(overrides[key]).unlink(missing_ok=True)
    return {"split": split, "seed": seed, "arm": name, "team": team, "kind": kind,
            "parameter": list(parameter) if isinstance(parameter, tuple) else parameter,
            "events": [(e["start"], e["end"]) for e in events], **row}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=sorted(SETUPS))
    cpus = os.cpu_count() or 4
    parser.add_argument("--parallel", type=int, default=max(1, min(6, cpus // 4)))
    parser.add_argument("--max-load", type=float, default=0.75 * cpus,
                        help="wait before an episode while this many logical CPUs are busy")
    a = parser.parse_args()
    ticks = 600 if a.split == "smoke" else TICKS
    out = HERE / f"{a.split}_episodes.jsonl"
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            if not r["failed"]:
                done.add((r["seed"], r["arm"]))
    jobs = [(a.split, seed, n, k, p, ticks, a.max_load) for seed in SETUPS[a.split][5] for n, k, p in arms(a.split)
            if (seed, n) not in done]
    print(f"{a.split}: {len(jobs)} episodes to run ({len(done)} already done), {a.parallel} in parallel", flush=True)
    started, finished, failed = time.time(), 0, 0
    with Pool(a.parallel) as pool, out.open("a") as sink:
        for row in pool.imap_unordered(_job, jobs, chunksize=1):
            sink.write(json.dumps(row) + "\n")
            sink.flush()
            finished += 1
            failed += row["failed"]
            if finished % 10 == 0 or finished == len(jobs) or row["failed"]:
                rate = (time.time() - started) / finished
                print(f"  {finished}/{len(jobs)} done, {failed} failed, ~{rate * (len(jobs) - finished) / 60:.0f} min left"
                      + (f"  LAST FAILED: {row['arm']} seed {row['seed']}: {row['error'][-300:]}" if row["failed"] else ""),
                      flush=True)
    print(f"{finished} episodes, {failed} failed, {round(time.time() - started)} s -> {out}")


if __name__ == "__main__":
    main()
