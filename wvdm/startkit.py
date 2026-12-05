"""Run the unchanged League of Robot Runners Start-Kit and read its summary."""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STARTKIT = ROOT / "external" / "Start-Kit"
BINARY = STARTKIT / "build" / ("lifelong.exe" if os.name == "nt" else "lifelong")
PROBLEMS = STARTKIT / "example_problems"
# Windows: the Start-Kit is built with MSYS2 UCRT64 (scripts/setup_startkit_windows.ps1); its DLLs
# (boost, libstdc++, python) live there.  Override with WVDM_MSYS2_BIN if MSYS2 is elsewhere.
MSYS2_BIN = os.environ.get("WVDM_MSYS2_BIN", r"C:\msys64\ucrt64\bin")


def load_average() -> float:
    """1-minute load average on Unix.  Windows has none: the number of busy logical CPUs right now
    (CPU utilisation times the CPU count), which is on the same scale."""
    if hasattr(os, "getloadavg"):
        return os.getloadavg()[0]
    import psutil
    return psutil.cpu_percent(interval=1.0) / 100.0 * (os.cpu_count() or 1)


@dataclass(frozen=True)
class Limits:
    """Wall-clock limits of the Start-Kit in milliseconds.  The default planner is anytime, so
    these limits change the plans and the throughput; they are part of every result."""
    plan_comm: int = 1000
    action_move: int = 100
    initial_plan: int = 1000
    preprocess: int = 30000


def run_episode(problem: str, ticks: int, limits: Limits = Limits(), delay_seed: int | None = None,
                tag: str = "run", events: list | None = None, closures: list | None = None,
                telemetry_rule: tuple | None = None, rebuild: str = "full",
                telemetry_ideal: str | None = None, release: bool = False, overrides: dict | None = None,
                max_load: float | None = None) -> dict:
    """One episode of the unchanged solver.  `problem` is a path under example_problems, e.g.
    'random.domain/random-example_400.json'.  With `delay_seed` the seed of the Start-Kit's own
    delay generator is replaced; nothing else in the problem file changes."""
    source = PROBLEMS / problem
    config = json.loads(source.read_text())
    if delay_seed is not None:
        config["delayConfig"]["seed"] = delay_seed
    if overrides:
        config.update(overrides)      # e.g. per-seed agent and task files
    variant = source.with_name(f"_wvdm_{tag}_{source.name}")   # next to the original: its paths are relative
    output = source.with_name(f"_wvdm_{tag}_out.json")
    variant.write_text(json.dumps(config))
    command = [str(BINARY), "-i", str(variant), "-o", str(output), "-s", str(ticks), "-c", "3", "-d", "3",
               "-t", str(limits.plan_comm), "-a", str(limits.action_move), "-n", str(limits.initial_plan),
               "-p", str(limits.preprocess)]
    # Our event layer (patches/startkit_events.patch): hidden blocked cells in the simulator,
    # closures in the planner's copy of the map, and a telemetry-only closing rule.
    env = {k: v for k, v in os.environ.items() if not k.startswith("WVDM_")}
    if os.name == "nt":
        env["PATH"] = MSYS2_BIN + os.pathsep + env.get("PATH", "")
        for key in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):   # the embedded MSYS2 python must find its own stdlib
            env.pop(key, None)
    extra = []
    for name, value in (("WVDM_EVENTS", events), ("WVDM_CLOSURES", closures)):
        if value:
            path = source.with_name(f"_wvdm_{tag}_{name.lower()}.json")
            path.write_text(json.dumps(value))
            env[name] = str(path)
            extra.append(path)
    if telemetry_rule:
        env["WVDM_TELEMETRY_RULE"] = ",".join(str(x) for x in telemetry_rule)
    if rebuild != "full":
        env["WVDM_REBUILD"] = rebuild            # "partial": keep guide paths that avoid closed cells
    if telemetry_ideal:
        env["WVDM_TELEMETRY_IDEAL"] = telemetry_ideal   # "end" or "fixed,T"; needs events
    if release:
        env["WVDM_RELEASE"] = "1"     # a robot whose move was refused drops its committed actions
    if max_load is not None:
        # the default planner is anytime: other programs loading the machine change its plans
        waited = 0
        while load_average() > max_load and waited < 3600:
            time.sleep(10)
            waited += 10
    load_before = load_average()
    started = time.time()
    done = subprocess.run(command, cwd=STARTKIT, capture_output=True, text=True, env=env)
    for path in extra:
        path.unlink()
    seconds = time.time() - started
    if done.returncode != 0 or not output.exists():
        lines = [l for l in done.stderr.splitlines() if "blocked_moves" not in l or "planner" in l]
        tail_out = [l for l in done.stdout.splitlines() if "error" in l.lower()][-5:]
        raise RuntimeError(f"Start-Kit failed (return code {done.returncode}); stdout errors: {tail_out}; "
                           f"stderr: {' | '.join(lines[-8:])}")
    summary = json.loads(output.read_text())
    variant.unlink()
    output.unlink()
    return {"problem": problem, "ticks": ticks, "delay_seed": config["delayConfig"]["seed"],
            "limits": limits.__dict__, "team_size": summary["teamSize"],
            "tasks_finished": summary["numTaskFinished"], "planner_errors": summary["numPlannerErrors"],
            "schedule_errors": summary["numScheduleErrors"], "entry_timeouts": summary["numEntryTimeouts"],
            "blocked_moves": _counter(done.stderr, "blocked_moves"),
            "closures_made": _counter(done.stderr, "closures_made"), "rebuilds": _counter(done.stderr, "rebuilds"),
            "seconds": round(seconds, 2), "load_before": round(load_before, 1),
            "load_after": round(load_average(), 1), "provenance": provenance()}


def provenance() -> dict:
    """What produced a result: the event-layer patch and the simulator binary."""
    import hashlib
    patch = ROOT / "patches" / "startkit_events.patch"
    return {"patch_sha256": hashlib.sha256(patch.read_bytes()).hexdigest()[:16] if patch.exists() else None,
            "binary_sha256": hashlib.sha256(BINARY.read_bytes()).hexdigest()[:16] if BINARY.exists() else None}


def _counter(text: str, name: str):
    """Last value of a counter the event layer prints to stderr (blocked moves are reported every
    50th, so that one is a lower bound), or None when nothing was printed."""
    found = re.findall(rf"{name} (\d+)", text)
    return int(found[-1]) if found else None
