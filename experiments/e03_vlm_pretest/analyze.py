"""E03 analysis.  Run from the repository root:  python3 -m experiments.e03_vlm_pretest.analyze"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent


def main() -> None:
    data = json.loads((HERE / "answers.json").read_text())
    rows = data["rows"]
    def count(view, field, ambiguous=None):
        part = [r for r in rows if r["view"] == view and (ambiguous is None or r["ambiguous_in_one_frame"] == ambiguous)]
        return sum(r[field] for r in part), len(part)
    out = {"model": data["model"], "unanswered": sum(r["action"] is None or r["event"] is None for r in rows)}
    for view in ("1frame", "3frames"):
        out[view] = {"action_all": count(view, "action_correct"), "event_all": count(view, "event_correct"),
                     "action_unambiguous": count(view, "action_correct", False),
                     "action_ambiguous": count(view, "action_correct", True),
                     "event_unambiguous": count(view, "event_correct", False),
                     "event_ambiguous": count(view, "event_correct", True)}
    # in answers.json "event" and "action" hold the model's answers; the true labels are in scenes.json
    truth = {sc["scene"]: sc for sc in json.loads((HERE / "scenes.json").read_text())}
    confusion = {}
    for r in rows:
        true_event = truth[r["scene"]]["event"]
        cell = confusion.setdefault(r["view"], {}).setdefault(true_event, {})
        key = f"{r['event']} -> {r['action']}"
        cell[key] = cell.get(key, 0) + 1
    out["answers_by_true_event"] = confusion
    reads = out["1frame"]["action_unambiguous"][0]
    gain = out["3frames"]["action_ambiguous"][0] - out["1frame"]["action_ambiguous"][0]
    overall3 = out["3frames"]["action_all"][0]
    overall1 = out["1frame"]["action_all"][0]
    out["checks"] = {"reads_scene_7_of_9": reads >= 7, "temporal_gain_at_least_3_of_9": gain >= 3,
                     "three_frame_action_at_least_12_of_18": overall3 >= 12,
                     "one_frame_within_1_of_three_frames": overall1 >= overall3 - 1}
    if reads >= 7 and gain >= 3 and overall3 >= 12:
        verdict = "continue"
    elif overall3 <= 8 or reads <= 5:
        verdict = "against"
    else:
        verdict = "unclear"
    out["verdict"] = verdict
    (HERE / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
