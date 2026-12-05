"""E06: a stronger telemetry rule.  E05's rule closed one cell for a fixed time; here it may also
close a run of E cells ahead (the event's extent is unknown) and close a cell again for B times
longer when it is reported again soon after reopening (it learns the duration on the way).
Same simulator setup as E05.  Protocol: REGISTRATION.md.

    python -m experiments.e06_telemetry_rule_plus.run smoke
    python -m experiments.e06_telemetry_rule_plus.run main [--parallel 12]
Episodes are appended to <split>_episodes.jsonl; a rerun skips finished ones.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from multiprocessing import Pool
from pathlib import Path

from experiments.e04_detection_and_duration.run import LIMITS, TICKS, per_seed_files
from experiments.e05_strong_rules.run import SETUPS as E05_SETUPS, look_wait_closures
from wvdm.events import closures_for, sample_events
from wvdm.startkit import PROBLEMS, run_episode

HERE = Path(__file__).parent
# telemetry rule "S,C,K,E,B,T".  T = 0: a robot stalled S ticks in front of a free cell reports it;
# K different robots -> close E cells ahead for C ticks.  T = 1: a robot whose forward move was refused
# reports the cell (its own obstacle sensor; S, K unused).  A cell reported again within one closure
# length after reopening is closed B times longer (cap 1600).  E = B = 1, T = 0 is E05's rule.
RULES = [(s, 100, k, e, b, 0) for s in (20, 40) for k in (1, 2) for e in (1, 3) for b in (1, 2)]
BUMPS = [(1, c, 1, e, b, 1) for c in (50, 100, 200) for e in (1, 3) for b in (1, 2)]
SETUPS = {"main": E05_SETUPS["main"], "smoke": E05_SETUPS["smoke"]}


def rule_name(p: tuple) -> str:
    s, c, k, e, b, t = p
    return f"bump_{c}_{e}_{b}" if t == 1 else f"rule_{s}_{c}_{k}_{e}_{b}"


def arms(split: str) -> list:
    base = [("no_event", "no_event", None), ("telemetry_only", "none", None), ("detect_standard", "close", 0),
            ("oracle_50", "close", 50), ("look_wait_25", "look_wait", 25), ("look_wait_100", "look_wait", 100),
            ("ideal_end", "ideal", "end")]
    full = base + [(rule_name(p), "rule", p) for p in RULES + BUMPS]
    if split == "smoke":
        keep = {"no_event", "telemetry_only", "detect_standard", "rule_20_100_1_1_1", "rule_40_100_2_3_2",
                "bump_100_1_1", "bump_50_3_2"}
        return [a for a in full if a[0] in keep]
    return full


def _job(args) -> dict:
    split, seed, name, kind, parameter, ticks, max_load = args
    problem, map_file, team, n_events, margin, _ = SETUPS[split]
    events = sample_events(map_file, seed, n_events, ticks, margin=margin)
    tag = f"e06_{split}_{seed}_{name}"
    overrides = per_seed_files("main", seed, tag)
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
    parser.add_argument("--parallel", type=int, default=max(1, min(12, cpus // 2)))
    parser.add_argument("--max-load", type=float, default=0.75 * cpus)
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
