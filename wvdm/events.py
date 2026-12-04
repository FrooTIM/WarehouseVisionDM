"""Hidden events for the Start-Kit: where and when cells are blocked."""
from __future__ import annotations

from collections import deque

import numpy as np

from .startkit import PROBLEMS


def read_map(map_file: str) -> tuple:
    """Rows of the map as strings and its width.  '@' and 'T' are obstacles; every other
    character ('.', and 'E', 'S' on the LoRR warehouse maps) is a free cell, as in the Start-Kit."""
    lines = (PROBLEMS / map_file).read_text().splitlines()
    rows = lines[lines.index("map") + 1:]
    return rows, len(rows[0])


def connected_without(rows: list, cols: int, closed: set) -> bool:
    """True when the free cells outside `closed` are one connected region."""
    free = {r * cols + c for r, line in enumerate(rows) for c, ch in enumerate(line) if ch not in "@T"} - closed
    if not free:
        return False
    start = next(iter(free))
    seen, queue = {start}, deque([start])
    while queue:
        loc = queue.popleft()
        r, c = divmod(loc, cols)
        for n in ((loc - cols) if r > 0 else -1, (loc + cols) if r < len(rows) - 1 else -1,
                  (loc - 1) if c > 0 else -1, (loc + 1) if c < cols - 1 else -1):
            if n in free and n not in seen:
                seen.add(n)
                queue.append(n)
    return len(seen) == len(free)


def sample_events(map_file: str, seed: int, count: int, ticks: int, length: int = 3,
                  short: tuple = (20, 200), long: tuple = (200, 1200), margin: int = 8) -> list:
    """`count` events; each blocks a straight run of `length` free cells away from the border
    of the map.  Half of the events are short and half long in expectation.  An event is kept
    only if closing all events active at the same time leaves the map connected.  Depends on
    (map, seed, arguments) only."""
    rows, cols = read_map(map_file)
    rng = np.random.default_rng([20261202, seed])
    events = []
    attempts = 0
    while len(events) < count and attempts < 10000:
        attempts += 1
        r = int(rng.integers(margin, len(rows) - margin))
        c = int(rng.integers(margin, cols - margin))
        dr, dc = ((0, 1), (1, 0))[int(rng.integers(2))]
        cells = [(r + k * dr) * cols + (c + k * dc) for k in range(length)]
        if any(rows[x // cols][x % cols] in "@T" for x in cells):
            continue
        low, high = short if rng.random() < 0.5 else long
        duration = int(rng.integers(low, high + 1))
        start = int(rng.integers(100, ticks - 100 - duration)) if ticks - 100 - duration > 100 else 100
        event = {"cells": cells, "start": start, "end": start + duration}
        overlapping = set(cells)
        for other in events:
            if other["start"] < event["end"] and event["start"] < other["end"]:
                overlapping |= set(other["cells"])
        if set(cells) & set().union(*(set(e["cells"]) for e in events)) if events else False:
            continue
        if connected_without(rows, cols, overlapping):
            events.append(event)
    return sorted(events, key=lambda e: e["start"])


def closures_for(events: list, minimum_duration: float) -> list:
    """Closures that cover every event lasting at least `minimum_duration` ticks, from its first
    tick to its last.  0 closes every event; infinity closes none."""
    return [{"cells": e["cells"], "from": e["start"], "to": e["end"]}
            for e in events if e["end"] - e["start"] >= minimum_duration]
