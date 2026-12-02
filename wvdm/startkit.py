"""Run the unchanged League of Robot Runners Start-Kit and read its summary."""
from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STARTKIT = ROOT / "external" / "Start-Kit"
BINARY = STARTKIT / "build" / "lifelong"
PROBLEMS = STARTKIT / "example_problems"


@dataclass(frozen=True)
class Limits:
    """Wall-clock limits of the Start-Kit in milliseconds.  The default planner is anytime, so
    these limits change the plans and the throughput; they are part of every result."""
    plan_comm: int = 1000
    action_move: int = 100
    initial_plan: int = 1000
    preprocess: int = 30000


def run_episode(problem: str, ticks: int, limits: Limits = Limits(), delay_seed: int | None = None,
                tag: str = "run") -> dict:
    """One episode of the unchanged solver.  `problem` is a path under example_problems, e.g.
    'random.domain/random-example_400.json'.  With `delay_seed` the seed of the Start-Kit's own
    delay generator is replaced; nothing else in the problem file changes."""
    source = PROBLEMS / problem
    config = json.loads(source.read_text())
    if delay_seed is not None:
        config["delayConfig"]["seed"] = delay_seed
    variant = source.with_name(f"_wvdm_{tag}_{source.name}")   # next to the original: its paths are relative
    output = source.with_name(f"_wvdm_{tag}_out.json")
    variant.write_text(json.dumps(config))
    command = [str(BINARY), "-i", str(variant), "-o", str(output), "-s", str(ticks), "-c", "3", "-d", "3",
               "-t", str(limits.plan_comm), "-a", str(limits.action_move), "-n", str(limits.initial_plan),
               "-p", str(limits.preprocess)]
    started = time.time()
    done = subprocess.run(command, cwd=STARTKIT, capture_output=True, text=True)
    seconds = time.time() - started
    if done.returncode != 0 or not output.exists():
        raise RuntimeError(f"Start-Kit failed ({done.returncode}): {done.stderr[-500:]}")
    summary = json.loads(output.read_text())
    variant.unlink()
    output.unlink()
    return {"problem": problem, "ticks": ticks, "delay_seed": config["delayConfig"]["seed"],
            "limits": limits.__dict__, "team_size": summary["teamSize"],
            "tasks_finished": summary["numTaskFinished"], "planner_errors": summary["numPlannerErrors"],
            "schedule_errors": summary["numScheduleErrors"], "entry_timeouts": summary["numEntryTimeouts"],
            "seconds": round(seconds, 2)}
