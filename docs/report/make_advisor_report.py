"""Status report for the advisor (English PDF).  All numbers are read from the experiments' result files.

Run from the repository root:
    .venv/bin/python docs/report/make_advisor_report.py OUTPUT.pdf
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"
FONTS = Path("/System/Library/Fonts/Supplemental")
pdfmetrics.registerFont(TTFont("Body", str(FONTS / "Georgia.ttf")))
pdfmetrics.registerFont(TTFont("Body-Bold", str(FONTS / "Georgia Bold.ttf")))
pdfmetrics.registerFont(TTFont("Body-Italic", str(FONTS / "Georgia Italic.ttf")))
pdfmetrics.registerFont(TTFont("Sans", str(FONTS / "Arial.ttf")))
pdfmetrics.registerFont(TTFont("Sans-Bold", str(FONTS / "Arial Bold.ttf")))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic", boldItalic="Body-Bold")
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans", boldItalic="Sans-Bold")

INK = colors.HexColor("#1f2328")
MUTED = colors.HexColor("#57606a")
RULE = colors.HexColor("#d0d7de")
SHADE = colors.HexColor("#f3f4f6")

body = ParagraphStyle("body", fontName="Body", fontSize=10.2, leading=14.6, textColor=INK, spaceAfter=6, alignment=TA_LEFT)
small = ParagraphStyle("small", parent=body, fontSize=8.8, leading=12, textColor=MUTED)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=12, bulletIndent=0, spaceAfter=3)
h1 = ParagraphStyle("h1", fontName="Sans-Bold", fontSize=19, leading=23, textColor=INK, spaceAfter=4)
sub = ParagraphStyle("sub", fontName="Sans", fontSize=10, leading=14, textColor=MUTED, spaceAfter=14)
h2 = ParagraphStyle("h2", fontName="Sans-Bold", fontSize=12.5, leading=16, textColor=INK, spaceBefore=12, spaceAfter=5)
cell = ParagraphStyle("cell", fontName="Sans", fontSize=8.6, leading=11, textColor=INK)
cellb = ParagraphStyle("cellb", parent=cell, fontName="Sans-Bold")


def load(path: str):
    p = EXP / path
    return json.loads(p.read_text()) if p.exists() else None


def ci(v, unit: str = "") -> str:
    """'10.6 [9.2, 12.0]' with a real minus sign."""
    f = lambda x: f"{x:.1f}".replace("-", "−")
    return f"{f(v[0])}{unit} [{f(v[1])}, {f(v[2])}]"


def P(text: str, style=body):
    return Paragraph(text, style)


def bullets(items):
    return [Paragraph(t, bullet, bulletText="•") for t in items]


def table(rows, widths, header=True):
    data = [[Paragraph(str(c), cellb if (header and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], hAlign="LEFT")
    style = [("LINEABOVE", (0, 0), (-1, 0), 0.6, INK), ("LINEBELOW", (0, -1), (-1, -1), 0.6, INK),
             ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
             ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), SHADE), ("LINEBELOW", (0, 0), (-1, 0), 0.4, RULE)]
    for i in range(1, len(rows)):
        style.append(("LINEBELOW", (0, i), (-1, i), 0.25, RULE))
    t.setStyle(TableStyle(style))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Sans", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(20 * mm, 12 * mm, "WarehouseVisionDM · status report · 5 December 2026")
    canvas.drawRightString(190 * mm, 12 * mm, str(doc.page))
    canvas.restoreState()


def build(out: Path) -> None:
    e01 = load("e01_three_controllers/test_results.json")
    e02 = load("e02_warehouse/test_results.json")
    e03 = load("e03_vlm_pretest/results.json")
    e03b = load("e03_vlm_pretest/results_variants.json")
    e03c = load("e03_vlm_pretest/results_classifier_cnn.json")
    e04 = load("e04_detection_and_duration/results.json")

    s = []
    s += [P("Hidden events in robot warehouses: where we are", h1),
          P("Pre-tests of the solver and of the perception, what broke, what we do next · Rodion Zamotaev · 5 December 2026", sub)]

    s += [P("In short", h2)]
    short = [
        f"The fleet solver really loses throughput on events it cannot see. Four to six small hidden blockages cost it "
        f"{e01['loss_of_telemetry_only_points'][0]:.1f}% of tasks on a random map and {e02['loss_of_telemetry_only_points'][0]:.1f}% on the LoRR warehouse.",
        "Our first numbers on what closing a segment gets back were wrong. An independent code review found that a robot stuck "
        "at a hidden event could not leave it until the event ended, whatever the controller did. We fixed it and are rerunning (E04).",
        "So the claim “knowing how long an event lasts is what matters” is open until the rerun is done. On the warehouse map it did not hold even before the fix.",
        f"An off-the-shelf vision model (Qwen2.5-VL 7B) does not understand our scenes: {e03['3frames']['action_all'][0]} of 18 right, worse than always closing. "
        f"A small network we trained on the same frames gets {e03c['3frames']['accuracy_all']*100:.0f}% from three frames.",
        "So perception has to be trained, as planned. There are no results of our method yet.",
    ]
    if e04:
        h = e04["hypotheses"]
        short[2] = (f"Rerun (E04): knowing the duration over always closing gives {ci(e04['oracle_cross_fitted_minus_detect'])} points; "
                    f"verdict on duration: {h['H4_duration']}. Seeing an event before a robot hits it: {h['H3_early_detection']}.")
    s += bullets(short)

    s += [P("What we are doing", h2),
          P("Robot warehouses run on lifelong path-finding solvers that read only telemetry. Some events never show up there: a box on the floor "
            "of an aisle no robot has entered yet, a person in a robot zone, a robot that is stuck but reports it is moving. The right reaction "
            "depends on what the event is and how long it will last. Our model sits on top of an unchanged solver, looks at a few camera views and "
            "changes the solver’s strategy: close a segment, wait, send someone to check. It should stay under 100M parameters. Target is the "
            "ICML 2027 main track, deadline 22 January.")]

    s += [P("Setup", h2)]
    s += bullets([
        "Solver: League of Robot Runners Start-Kit v3.1.0, default planner, scheduler and executor, not changed.",
        "Maps: the random 64×64 map with 400 robots from the 2026 Start-Kit, and the small LoRR 2023 warehouse (57×33) with 200 robots.",
        "Event layer (our patch over the Start-Kit): hidden events block cells physically and the planner is not told. A controller can close cells for the planner.",
        "Every experiment is registered: hypotheses and thresholds are committed before any test seed is run. Everything is in a private GitHub repository.",
        "The simulator runs in real time and the planner is anytime, so results depend on time limits and machine load. The same input differs by about 2% between runs.",
    ])

    s += [P("Solver pre-test (E01, E02)", h2),
          P("Three controllers on the same episodes. <i>Do nothing</i> is the unchanged solver. <i>Close always</i> knows exactly where and when each event is "
            "and closes its cells for the whole event. <i>Oracle</i> also knows the duration and closes only events longer than a threshold. "
            "Numbers are points of throughput relative to the same seed without events, mean and 95% interval over 40 seeds.")]
    s += [KeepTogether([table([
        ["", "Random map (E01)", "Warehouse (E02)"],
        ["Loss of the solver on hidden events", ci(e01["loss_of_telemetry_only_points"]), ci(e02["loss_of_telemetry_only_points"])],
        ["Close always: gain over doing nothing", ci(e01["detect_standard_gain_points"]), ci(e02["detect_standard_gain_points"])],
        ["Oracle: gain over doing nothing", ci(e01["oracle_headroom_points"]), ci(e02["oracle_headroom_points"])],
        ["Oracle minus close always", ci(e01["oracle_minus_detect_standard_points"]), ci(e02["oracle_minus_detect_standard_points"])],
    ], [78, 46, 46])]), Spacer(1, 6)]
    s += [P("<b>What went wrong.</b> We gave all code and result files to an independent reviewer. It found that a robot whose move was refused by a hidden "
            "event stayed committed to that cell until the event ended. The default executor only appends new plans after actions already taken, so "
            "closing the segment could not free that robot, and robots behind it queued up. That makes the “gain” rows above a ceiling set by the "
            "executor, not by control. E01 also ran on an older version with a closure bug, and part of its test ran while the machine was busy. "
            "The loss row still holds."),
          P("<b>What we changed.</b> A refused robot now drops its committed actions and gets a fresh plan from where it really is. We also fixed the "
            "distance computation under closures, made closing cheaper (keep guide paths that avoid closed cells) and wait for the machine to be idle before "
            "each episode. Starts and task order now change with the seed, and the threshold is chosen by cross-fitting on 60 seeds. A new baseline, "
            "<i>ideal telemetry</i>, notices an event exactly when the first robot bumps into it. Comparing it with the camera controller tests whether "
            "seeing an event early is worth anything.")]
    if e04:
        s += [table([
            ["E04, warehouse, 60 seeds", "Result"],
            ["Loss of the solver", ci(e04["loss_of_telemetry_only"])],
            ["Close always (camera): gain", ci(e04["camera_gain_detect_standard"])],
            ["Ideal telemetry: share of the camera gain", ci([x * 100 for x in e04["ideal_end_share_of_camera_gain"]], "%")],
            ["Oracle (cross-fitted) minus close always", ci(e04["oracle_cross_fitted_minus_detect"])],
            ["Cost of closing with no event", ci(e04["cost_close_no_event"])],
        ], [100, 70])]
    else:
        s += [P("<b>Status.</b> The rerun (E04) is registered and running; results will follow in a separate note.", body)]

    s += [P("Perception pre-test (E03, E03b, E03c)", h2),
          P("Eighteen top-down scenes of one aisle of the warehouse, drawn from the map: six event types, three places each. Each scene is shown as one "
            "frame and as three frames one second apart. Three types cannot be told apart in one frame on purpose: a walking and a working person look "
            "the same, and a stuck robot looks like any robot.")]
    s += [table([
        ["Event", "What the frames show", "Correct action"],
        ["none", "robots driving", "do nothing"],
        ["decoy", "a shadow on the floor", "do nothing"],
        ["box", "a box on the floor", "close"],
        ["person walking", "a person moving through", "wait"],
        ["person working", "a person standing in place", "close"],
        ["robot stuck", "one robot still while others drive", "send a check"],
    ], [34, 82, 54]), Spacer(1, 6)]
    qwen = {k: v for k, v in (e03b or {}).items() if k.startswith("qwen")}
    names = {"qwen2.5vl-7b_scenes_both": "as in E03 (repeat)", "qwen2.5vl-7b_scenes_event_only": "ask only for the event",
             "qwen2.5vl-7b_scenes_zoomed_both": "larger picture", "qwen2.5vl-7b_scenes_zoomed_event_only": "larger picture, event only",
             "qwen2.5vl-7b_scenes_zoomed_separate_event_only": "larger, event only, frames as separate images"}
    rows = [["Qwen2.5-VL 7B, no training", "Easy scenes read (of 9)", "Right action, 3 frames (of 18)", "Right action, 1 frame (of 18)"]]
    for k, label in names.items():
        if k in qwen:
            v = qwen[k]
            rows.append([label, v["reads_unambiguous_1frame_of_9"], v["action_3frames_of_18"], v["action_1frame_of_18"]])
    s += [P(f"<b>Off-the-shelf model.</b> Qwen2.5-VL 7B, run locally, temperature 0, legend of the symbols in the prompt. It got "
            f"{e03['3frames']['action_all'][0]} of 18 actions right; always closing gets 6. It calls people and shadows boxes and never notices the stuck robot. "
            "We then tried four more ways of asking:"), table(rows, [70, 32, 34, 34]), Spacer(1, 6),
          P("Asked only for the event, it recognises the easy scenes without a mistake. It never tells a walking person from a working one: asked "
            "only for the event, it calls every person working. It found the stuck robot only once the three frames were sent as separate images, "
            "and in that setting it got the easy scenes wrong more often, so three frames did not help overall in any setting. A repeated run gave "
            "exactly the same 36 answers. A second model (Gemma 12B) did not finish downloading and is still to run.")]
    s += [P(f"<b>Trained model.</b> A small convolutional network (two layers, 64 channels) trained on 900 random scenes in one part of the map and tested on 360 in "
            f"another. From one frame: {e03c['1frame']['accuracy_all']*100:.0f}% overall, {e03c['1frame']['accuracy_ambiguous']*100:.0f}% on the three "
            f"ambiguous types. From three frames: {e03c['3frames']['accuracy_all']*100:.0f}%. It took four versions to get there: the first leaked the "
            "answer through where the event sat in the frame, the next two were too weak. All versions are kept in the repository."),
          P("<b>What this means.</b> Ready-made models do not read our events and do not use several frames. A trained model does both. The ambiguity is "
            "built into these schematic scenes, so this shows the pipeline works, not that it will work on real cameras.", body)]

    s += [P("Closest work", h2), table([
        ["Work", "How it learns about the obstacle", "What it does", "Code"],
        ["Park et al., Sensors 2026", "robot range sensors, perfect within 10 m", "detours and time margins by obstacle type; replans only affected robots", "no"],
        ["No Need to Stop the Fleet, FMAS 2026", "announced from outside, no delay", "isolates a dead zone instead of stopping the fleet", "no"],
        ["Should I Replan?, arXiv 2026", "known to the simulator", "a network decides when to replan; robots wait", "no"],
        ["Online Guidance Graph Optimization, AAAI 2025", "no obstacles, traffic only", "learned guidance over an unchanged solver", "yes (MIT)"],
    ], [42, 44, 64, 20]), Spacer(1, 6),
        P("None of them models perception and none chooses the reaction by how long the obstacle lasts. Both points are open, and the FMAS paper lists "
          "detection delay as its own limitation. Each piece of our method exists somewhere, so novelty is borderline and depends on the experiments.")]

    s += [P("Reference paper", h2),
          P("HALO (ICML 2026, arXiv 2602.21157), a vision-language-action model with a clear structure. We copied its sections, their length and its test "
            "protocol: main table in an easy and a hard mode, ablations in two panels, qualitative examples, transfer. Two things do not copy: it takes "
            "baseline numbers from a public leaderboard, which our task does not have, and it has a real robot, which we do not.")]

    s += [P("Risks", h2)]
    s += bullets([
        "The duration argument may not survive the rerun. If closing always is as good as knowing the duration, our edge has to come from reading "
        "ambiguous events and from choosing where to look, or from richer strategies than closing.",
        "Training labels are expensive. The simulator runs in real time and cannot save its state, so cost-curve labels come to roughly 3–16 thousand "
        "CPU core-hours. The proposal assumed 160–1,600.",
        "We add the events ourselves. The main table has to stand on LoRR maps and tasks, with the events described as an extension of the benchmark.",
        "So far we only have schematic frames, no realistic render.",
    ])

    s += [KeepTogether([P("Next steps", h2), table([
        ["When", "What"],
        ["by 6 Dec", "E04 results; the second off-the-shelf model"],
        ["7–9 Dec", "strategies besides closing (reroute tasks, cap a zone, send a check) and where the event type changes the best one"],
        ["9–12 Dec", "realistic render (textures, light, occlusion) and a perception model trained on it"],
        ["12–15 Dec", "decisive experiment on one map: our model against detect-then-replan at the same camera budget; paper draft in the HALO structure"],
        ["now", "request GPU hours from the computing centre"],
    ], [24, 146])]), Spacer(1, 6)]

    s += [KeepTogether([P("Questions", h2)] + bullets([
        "Is it fine to put the main table on LoRR maps and tasks, with our events as an extension of the benchmark?",
        "If the rerun shows the duration does not matter, can we move the main claim to reading ambiguous events with a viewing budget?",
    ]))]

    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                            title="Hidden events in robot warehouses: status report", author="Rodion Zamotaev")
    doc.build(s, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
