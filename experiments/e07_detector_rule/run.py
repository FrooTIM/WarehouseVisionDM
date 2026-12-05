"""E07: a detector + a hand-written rule on the E03 frames, against the off-the-shelf VLM (E03b
answers) and the trained CNN (E03c).  Protocol: REGISTRATION.md.  CPU only, about a minute.

Run from the repository root:  python -m experiments.e07_detector_rule.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.e03_vlm_pretest.classifier import H, PER_CLASS, W, fit, random_things
from experiments.e03_vlm_pretest.scenes import (ACTION, AMBIGUOUS_IN_ONE_FRAME, CELL, EVENTS, draw_frame,
                                                free_aisle_rows, read_map, scene_things)

HERE = Path(__file__).parent
E03 = HERE.parent / "e03_vlm_pretest"
OBJECTS = ["background", "robot", "box", "person", "shadow"]
POOL = 2   # the detector sees each cell as an 11 x 11 x 3 image (22 px cells, 2 x 2 mean pooling)


# ---------------------------------------------------------------- scenes, with the objects kept
def e03c_scenes(split: str, grid: list, aisles: list, rng) -> list:
    """The E03c scenes, drawn in the same order with the same random draws as classifier.dataset,
    so that with the same generator state the test part is the one the CNN was tested on."""
    out = []
    for event in EVENTS:
        for _ in range(PER_CLASS[split]):
            row = int(aisles[int(rng.integers(len(aisles)))])
            col = int(rng.integers(12, 28)) if split == "train" else int(rng.integers(30, 44))
            top = min(max(0, row - 4 + int(rng.integers(-2, 3))), len(grid) - H)
            left = min(max(0, col - 9 + int(rng.integers(-5, 6))), len(grid[0]) - W)
            frames = random_things(event, row, col, rng)
            out.append({"event": event, "top": top, "left": left, "h": H, "w": W, "frames": frames,
                        "images": [draw_frame(grid, top, left, H, W, things) for things in frames]})
    return out


def e03_scenes(grid: list) -> list:
    """The 18 scenes of E03 that Qwen saw (scenes.py, window 9 x 19 around the event)."""
    rng = np.random.default_rng(0)   # scene_things does not use it
    out = []
    for sc in json.loads((E03 / "scenes.json").read_text()):
        row, col, h, w = sc["row"], sc["col"], 9, 19
        top, left = min(max(0, row - 4), len(grid) - h), col - 9
        frames = [scene_things(sc["event"], row, col, t, rng) for t in range(3)]
        out.append({"scene": sc["scene"], "event": sc["event"], "top": top, "left": left, "h": h, "w": w,
                    "frames": frames, "images": [draw_frame(grid, top, left, h, w, th) for th in frames]})
    return out


# ---------------------------------------------------------------- detector
def truth_cells(scene: dict, t: int) -> dict:
    """(row, col) in the window -> object, for frame t.  Later objects are drawn on top."""
    cells = {}
    for kind, r, c in scene["frames"][t]:
        rr, cc = r - scene["top"], c - scene["left"]
        if 0 <= rr < scene["h"] and 0 <= cc < scene["w"]:
            cells[(rr, cc)] = kind
    return cells


def cell_features(img, h: int, w: int) -> np.ndarray:
    a = np.asarray(img, dtype=np.float32) / 255.0
    a = a.reshape(h, CELL, w, CELL, 3)[:, :CELL // POOL * POOL, :, :CELL // POOL * POOL]
    a = a.reshape(h, CELL // POOL, POOL, w, CELL // POOL, POOL, 3).mean(axis=(2, 5))
    return a.transpose(0, 2, 1, 3, 4).reshape(h * w, -1)


def train_detector(scenes: list):
    xs, ys = [], []
    for sc in scenes:
        for t in range(3):
            cells = truth_cells(sc, t)
            xs.append(cell_features(sc["images"][t], sc["h"], sc["w"]))
            ys.extend(OBJECTS.index(cells.get((r, c), "background")) for r in range(sc["h"]) for c in range(sc["w"]))
    x, y = np.concatenate(xs), np.array(ys)
    # background cells outnumber objects ~100:1; keep all objects and an equal share of background
    rng = np.random.default_rng(7)
    bg = np.flatnonzero(y == 0)
    keep = np.concatenate([np.flatnonzero(y != 0), rng.choice(bg, size=min(len(bg), 4 * int((y != 0).sum())), replace=False)])
    return fit(x[keep], y[keep], len(OBJECTS), steps=800)


def detect(predict, scene: dict, t: int) -> dict:
    labels = predict(cell_features(scene["images"][t], scene["h"], scene["w"]))
    return {divmod(k, scene["w"]): OBJECTS[v] for k, v in enumerate(labels) if v != 0}


# ---------------------------------------------------------------- the rule (fixed in REGISTRATION.md)
def rule(detections: list) -> str:
    """`detections`: one {(row, col): object} per frame, oldest first.  Returns the event."""
    last = detections[-1]
    if any(o == "box" for d in detections for o in d.values()):
        return "box"
    persons = [[rc for rc, o in d.items() if o == "person"] for d in detections]
    if any(persons):
        if len(detections) == 1:
            return "person_working"
        if all(persons):
            moved = min(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in persons[0] for b in persons[-1])
            return "person_working" if moved < 2 else "person_walking"
        return "person_walking"
    if len(detections) > 1:
        robots = [{rc for rc, o in d.items() if o == "robot"} for d in detections]
        if set.intersection(*robots):
            return "robot_stuck"
    if any(o == "shadow" for o in last.values()) or any(o == "shadow" for d in detections for o in d.values()):
        return "decoy"
    return "none"


def judge(scenes: list, predict) -> dict:
    out = {}
    for view, frames in (("1frame", [2]), ("3frames", [0, 1, 2])):
        for detector in ("trained", "perfect"):
            rows = []
            for sc in scenes:
                dets = [truth_cells(sc, t) if detector == "perfect" else detect(predict, sc, t) for t in frames]
                guess = rule(dets)
                rows.append((sc["event"], guess))
            amb = [(e, g) for e, g in rows if e in AMBIGUOUS_IN_ONE_FRAME]
            out[f"{detector}_{view}"] = {
                "action": round(float(np.mean([ACTION[e] == ACTION[g] for e, g in rows])), 3),
                "event": round(float(np.mean([e == g for e, g in rows])), 3),
                "action_ambiguous": round(float(np.mean([ACTION[e] == ACTION[g] for e, g in amb])), 3),
                "event_ambiguous": round(float(np.mean([e == g for e, g in amb])), 3),
                "action_correct_of": [int(sum(ACTION[e] == ACTION[g] for e, g in rows)), len(rows)],
                "per_class_event": {k: round(float(np.mean([g == k for e, g in rows if e == k])), 3) for k in EVENTS},
            }
    return out


def qwen_on_18() -> dict:
    """Action and event correct, of 18, per E03b condition and view (answers already in the repository)."""
    out = {}
    for path in sorted(E03.glob("answers_qwen*.json")):
        rows = json.loads(path.read_text())["rows"]
        cond = path.stem.removeprefix("answers_")
        for view in ("1frame", "3frames"):
            sel = [r for r in rows if r["view"] == view]
            amb = [r for r in sel if r["ambiguous_in_one_frame"]]
            out[f"{cond}_{view}"] = {"action_of_18": sum(r["action_correct"] for r in sel),
                                     "event_of_18": sum(r["event_correct"] for r in sel),
                                     "action_ambiguous_of_9": sum(r["action_correct"] for r in amb)}
    return out


def main() -> None:
    grid = read_map()
    aisles = free_aisle_rows(grid)
    rng = np.random.default_rng(20261205)            # as in classifier.py / classifier_cnn.py
    train = e03c_scenes("train", grid, aisles, rng)
    test = e03c_scenes("test", grid, aisles, rng)
    predict = train_detector(train)

    # detector quality on the test frames, per object (cells that hold an object, and background)
    conf = np.zeros((len(OBJECTS), len(OBJECTS)), dtype=int)
    for sc in test:
        for t in range(3):
            truth, det = truth_cells(sc, t), detect(predict, sc, t)
            for r in range(sc["h"]):
                for c in range(sc["w"]):
                    conf[OBJECTS.index(truth.get((r, c), "background")), OBJECTS.index(det.get((r, c), "background"))] += 1
    detector_recall = {o: round(float(conf[k, k] / conf[k].sum()), 4) for k, o in enumerate(OBJECTS)}

    cnn = json.loads((E03 / "results_classifier_cnn.json").read_text())
    qwen = qwen_on_18()
    a = judge(e03_scenes(grid), predict)
    b = judge(test, predict)

    best_qwen = max(qwen.items(), key=lambda kv: kv[1]["action_of_18"] if kv[0].endswith("3frames") else -1)
    rule_a = a["trained_3frames"]["action_correct_of"][0]
    vlm_verdict = ("VLM not worse than detector + rule" if best_qwen[1]["action_of_18"] >= rule_a - 1
                   else "VLM loses to detector + rule")
    cnn_amb = cnn["3frames"]["accuracy_ambiguous"]             # E03c measured events; action follows the event
    rule_amb = b["trained_3frames"]["event_ambiguous"]
    cnn_verdict = ("trained model has room over detector + rule" if cnn_amb - rule_amb >= 0.10
                   else "detector + rule is enough on these frames")
    out = {"detector": {"model": f"logistic regression on {CELL // POOL}x{CELL // POOL}x3 cell images",
                        "recall_per_object_test_frames": detector_recall,
                        "confusion_rows_truth_cols_detected": {"labels": OBJECTS, "matrix": conf.tolist()}},
           "A_18_scenes": {"detector_rule": a, "qwen": qwen,
                           "best_qwen_3frames": {"condition": best_qwen[0], **best_qwen[1]},
                           "verdict": vlm_verdict},
           "B_e03c_test_360": {"detector_rule": b,
                               "cnn_e03c": {v: {"event": cnn[v]["accuracy_all"], "event_ambiguous": cnn[v]["accuracy_ambiguous"]}
                                            for v in ("1frame", "3frames")},
                               "verdict": cnn_verdict}}
    (HERE / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"detector_recall": detector_recall,
                      "A": {k: v["action_correct_of"] for k, v in a.items()}, "best_qwen": out["A_18_scenes"]["best_qwen_3frames"],
                      "A_verdict": vlm_verdict,
                      "B": {k: {"action": v["action"], "event_amb": v["event_ambiguous"]} for k, v in b.items()},
                      "cnn": out["B_e03c_test_360"]["cnn_e03c"], "B_verdict": cnn_verdict}, indent=1))


if __name__ == "__main__":
    main()
