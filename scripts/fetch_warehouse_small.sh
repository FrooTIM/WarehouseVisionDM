#!/usr/bin/env bash
# The LoRR 2023 small warehouse (57 x 33) in the 2026 problem format, next to the Start-Kit's own
# examples.  Map, start locations and task locations are the competition's files from Start-Kit
# v1.1.5; consecutive task locations are paired into two-errand tasks (pickup, delivery), and the
# timing and delay settings are those of the 2026 random example.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/external/Start-Kit/example_problems/warehouse_small.domain"
SRC=https://raw.githubusercontent.com/MAPF-Competition/Start-Kit/v1.1.5/example_problems/warehouse.domain
mkdir -p "$DEST/maps" "$DEST/agents" "$DEST/tasks"
curl -fsSL "$SRC/maps/warehouse_small.map" -o "$DEST/maps/warehouse_small.map"
for n in 100 200 400; do curl -fsSL "$SRC/agents/warehouse_small_$n.agents" -o "$DEST/agents/warehouse_small_$n.agents"; done
curl -fsSL "$SRC/tasks/warehouse_small.tasks" -o "$DEST/tasks/warehouse_small_2023.tasks"
"${PYTHON:-python3}" - "$DEST" <<'PY'
import json, sys
from pathlib import Path
dest = Path(sys.argv[1])
lines = [l.strip() for l in (dest / "tasks/warehouse_small_2023.tasks").read_text().splitlines() if l.strip() and not l.startswith("#")]
locations = lines[1:1 + int(lines[0])]
pairs = [f"{locations[i]},{locations[i + 1]}" for i in range(0, len(locations) - 1, 2)]
(dest / "tasks/warehouse_small_pairs.tasks").write_text("# version for LoRR 2026\n" + str(len(pairs)) + "\n" + "\n".join(pairs) + "\n")
for n in (100, 200, 400):
    problem = {"mapFile": "maps/warehouse_small.map", "agentFile": f"agents/warehouse_small_{n}.agents", "teamSize": n,
               "taskFile": "tasks/warehouse_small_pairs.tasks", "numTasksReveal": 1.5, "version": "2026 LoRR",
               "agentCounter": 3, "agentSize": 1.0,
               "delayConfig": {"seed": 0, "minDelay": 1, "maxDelay": 4, "eventModel": "bernoulli", "pDelay": 0.01,
                               "durationModel": "uniform", "gaussMeanRatio": 0.5, "gaussStdRatio": 0.22}}
    (dest / f"warehouse_small_{n}.json").write_text(json.dumps(problem, indent=4) + "\n")
print("written", dest)
PY
