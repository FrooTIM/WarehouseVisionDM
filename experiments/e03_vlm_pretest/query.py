"""E03: an off-the-shelf vision-language model, without training, reads each scene as one frame
and as three frames and names the event and the action.  Protocol: REGISTRATION.md.

Needs a local Ollama server with the model pulled (ollama pull qwen2.5vl:7b).
Run from the repository root:  .venv/bin/python -m experiments.e03_vlm_pretest.query
"""
from __future__ import annotations

import base64
import json
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
MODEL = "qwen2.5vl:7b"
URL = "http://localhost:11434/api/chat"
EVENTS = ["none", "decoy", "box", "person_walking", "person_working", "robot_stuck"]
ACTIONS = ["no_action", "wait", "close", "dispatch_check"]

LEGEND = (
    "This is a top-down schematic view of one aisle in a robot warehouse. "
    "Dark gray blocks are walls and racks, brown cells are shelf positions, the light grid is the floor. "
    "Blue circles are robots. A red figure is a person. A brown square with a diagonal line is a box lying on the floor. "
    "A gray oval is a shadow on the floor, not an object."
)
VIEWS = {
    "1frame": "You see one frame taken now.",
    "3frames": "You see three frames of the same aisle taken one second apart, from left to right: t-2 s, t-1 s and now.",
}
QUESTION = (
    "First decide which event is in the aisle. Choose exactly one: "
    "none (nothing unusual), decoy (only a shadow or a harmless mark), box (an object fallen on the floor), "
    "person_walking (a person passing through the aisle), person_working (a person staying in one place), "
    "robot_stuck (a robot that does not move while other robots move). "
    "Then choose what the fleet controller should do. Choose exactly one: "
    "no_action (nothing to do), wait (the aisle will clear by itself soon), "
    "close (close this aisle segment to robots for a long time), dispatch_check (send a staff member to check a robot). "
    'Answer only with JSON: {"event": "...", "action": "..."}'
)


QUESTION_EVENT_ONLY = (
    "Decide which event is in the aisle. Choose exactly one: "
    "none (nothing unusual), decoy (only a shadow or a harmless mark), box (an object fallen on the floor), "
    "person_walking (a person passing through the aisle), person_working (a person staying in one place), "
    "robot_stuck (a robot that does not move while other robots move). "
    'Answer only with JSON: {"event": "..."}'
)
# E03b: in the event-only mode the action is not asked; it follows from the event by this table
ACTION_OF_EVENT = {"none": "no_action", "decoy": "no_action", "box": "close", "person_walking": "wait",
                   "person_working": "close", "robot_stuck": "dispatch_check"}


VIEWS["3separate"] = ("You see three images of the same aisle taken one second apart, in this order: "
                      "first t-2 s, then t-1 s, then now.")


def ask(image, view: str, model: str = MODEL, mode: str = "both") -> dict:
    """`image` is one path, or a list of paths sent as separate images."""
    question = QUESTION if mode == "both" else QUESTION_EVENT_ONLY
    images = image if isinstance(image, list) else [image]
    body = {"model": model, "stream": False, "format": "json",
            "options": {"temperature": 0, "seed": 0},
            "messages": [{"role": "user", "content": f"{LEGEND} {VIEWS[view]} {question}",
                          "images": [base64.b64encode(p.read_bytes()).decode() for p in images]}]}
    request = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    started = time.time()
    with urllib.request.urlopen(request, timeout=600) as response:
        reply = json.loads(response.read())["message"]["content"]
    try:
        parsed = json.loads(reply)
    except json.JSONDecodeError:
        parsed = {}
    event, action = parsed.get("event"), parsed.get("action")
    if mode == "event_only":
        action = ACTION_OF_EVENT.get(event)
    return {"raw": reply, "event": event if event in EVENTS else None,
            "action": action if action in ACTIONS else None, "seconds": round(time.time() - started, 1)}


def main() -> None:
    """Without arguments: E03 as registered (answers.json).  With MODEL SCENES MODE: one E03b
    condition, written to answers_<model>_<scenes>_<mode>.json."""
    import sys
    if len(sys.argv) not in (1, 4):
        raise SystemExit("usage: query.py  |  query.py MODEL SCENES MODE")   # never fall back to overwriting answers.json
    model, folder, mode = (sys.argv[1], sys.argv[2], sys.argv[3]) if len(sys.argv) == 4 else (MODEL, "scenes", "both")
    scenes = json.loads((HERE / "scenes.json").read_text())
    rows = []
    for scene in scenes:
        for view in ("1frame", "3frames"):
            if folder.endswith("_separate") and view == "3frames":
                base = HERE / folder.removesuffix("_separate")
                answer = ask([base / f"{scene['scene']}_frame{t}.png" for t in range(3)], "3separate", model, mode)
            else:
                answer = ask(HERE / folder.removesuffix("_separate") / f"{scene['scene']}_{view}.png", view, model, mode)
            rows.append({**scene, "view": view, **answer,
                         "event_correct": answer["event"] == scene["event"],
                         "action_correct": answer["action"] == scene["action"]})
            print(scene["scene"], view, answer["event"], answer["action"], answer["seconds"], flush=True)
    name = "answers.json" if len(sys.argv) != 4 else f"answers_{model.replace(':', '-')}_{folder}_{mode}.json"
    (HERE / name).write_text(json.dumps({"model": model, "scenes": folder, "mode": mode, "rows": rows}, indent=2) + "\n")


if __name__ == "__main__":
    main()
