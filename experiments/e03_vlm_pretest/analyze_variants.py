"""E03b analysis: the registered checks of E03 for every condition (model x scenes x mode).
Run from the repository root:  python3 -m experiments.e03_vlm_pretest.analyze_variants
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent


def checks(rows: list) -> dict:
    def count(view, ambiguous=None):
        part = [r for r in rows if r["view"] == view and (ambiguous is None or r["ambiguous_in_one_frame"] == ambiguous)]
        return sum(r["action_correct"] for r in part)
    reads = count("1frame", False)
    gain = count("3frames", True) - count("1frame", True)
    overall3, overall1 = count("3frames"), count("1frame")
    verdict = ("continue" if reads >= 7 and gain >= 3 and overall3 >= 12
               else "against" if overall3 <= 8 or reads <= 5 else "unclear")
    # review B7: actions implied by the model's own event label, whatever action it named
    action_of = {"none": "no_action", "decoy": "no_action", "box": "close", "person_walking": "wait",
                 "person_working": "close", "robot_stuck": "dispatch_check"}
    truth = {sc["scene"]: sc for sc in json.loads((HERE / "scenes.json").read_text())}
    implied = {v: sum(action_of.get(r["event"]) == truth[r["scene"]]["action"] for r in rows if r["view"] == v)
               for v in ("1frame", "3frames")}
    return {"implied_action_1frame_of_18": implied["1frame"], "implied_action_3frames_of_18": implied["3frames"],
            "event_1frame_of_18": sum(r["event_correct"] for r in rows if r["view"] == "1frame"),
            "reads_unambiguous_1frame_of_9": reads, "temporal_gain_ambiguous_of_9": gain,
            "action_3frames_of_18": overall3, "action_1frame_of_18": overall1,
            "event_3frames_of_18": sum(r["event_correct"] for r in rows if r["view"] == "3frames"),
            "unanswered": sum(r["action"] is None for r in rows), "verdict": verdict}


def main() -> None:
    out = {}
    for path in sorted(HERE.glob("answers_*.json")):
        data = json.loads(path.read_text())
        out[path.stem.removeprefix("answers_")] = checks(data["rows"])
    verdicts = [v["verdict"] for v in out.values()]
    out["_overall"] = ("continue" if "continue" in verdicts else "against" if verdicts and all(v == "against" for v in verdicts)
                       else "unclear")
    (HERE / "results_variants.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
