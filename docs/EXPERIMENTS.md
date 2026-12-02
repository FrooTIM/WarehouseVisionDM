# Experiments — WarehouseVisionDM: Seeing What a Fleet Solver Misses

Companion to `19_WarehouseVisionDM_proposal.md`. Numbers in \[X\] are to be measured. Thresholds are planned targets, not results.

## 0. Scope and main risk

**Setting.** A standard solver keeps routing the fleet, and a decision model above it sees what the solver cannot read. A solver that reads only telemetry cannot use camera evidence, and the right response depends on event type and duration. LoRR 2026 models delays only, as late moves that telemetry reports.

**Method.** The method follows Statement 2. A belief model tracks the type and remaining duration of a possible event per segment, a cost-curve model learned from solver rollouts prices each strategy for a given duration, the controller takes the Bayes choice, and views are bought by value of information (checks) or by a traffic-weighted patrol index (Statement 1). An end-to-end decision transformer on the same labels is a baseline (H4).

**Main risk.** A detector plus a rule also lets vision help the controller. The decisive baseline is therefore detect-then-replan with our encoder and camera budget, including the calibrated pipeline of Statement 2, which is a combination of our own ablations. The model must win where that pipeline is structurally short: events ambiguous in one frame, partial visibility, a tight budget. The gain must come from temporal evidence over chosen views and from value-of-information viewing. Otherwise the paper is a measurement.

**Benchmark fairness.** We inject the events, so the benchmark can look built for the method: the event config is published before any run, and a low-rate regime is reported. By NVIDIA’s requirements and our reading of the H200, Isaac Sim does not run on our server (section 9).

RQ1–RQ3 follow contributions 1–3. Hypotheses H1–H4 are in the proposal’s Core Question.

## 1. Measuring the problem before the method

No learned supervisor. Symbolic events first, then rendered views.

- **M1. Loss of the telemetry-only solver** per event type and rate, with the telemetry detection delay (time to the first stop or timeout): \[X\].
- **M2. Oracle headroom.** A supervisor that knows the events and applies the best rollout strategy: \[X\] points of TR.
- **M3. Detect-then-replan with a perfect symbolic detector,** round-robin or telemetry-triggered, k ∈ {1, 2, 4, 8, K}: headroom recovered and wrong interventions, \[X\]. If it takes ≥ 90% of M2 at k = 2, vision matters only through perception errors, and the plan is narrowed before training.
- **M4. Single-frame ambiguity.** Bayes accuracy of event type and of the wait-or-close action from one rendered frame vs. three frames: \[X\].
- **M5. Does the threshold move with traffic?** WAIT and CLOSE cost curves from solver rollouts per event type, at low and high traffic through the segment, and the crossing point D\*: \[X\]. If D\* moves by less than \[X: 20%\] between the two traffic levels for every event type, a per-class threshold suffices, the cost-curve model adds nothing, and the plan is narrowed before training.
- Regimes with headroom below 2 points go to the appendix as the region where the solver needs no help (H3). M1–M3 and M5 form Fig. 2 and Table 3.

## 2. Controlled settings with known answers

- **C1, corridor.** One aisle, one event, a synthetic observation channel with known ambiguity. The Bayes wait-or-close action is exact (Statement 2). Measure agreement of the belief-based choice with Bayes, the regret of a fixed rule, and the effect of the decision-focused term on regret (Fig. 3a).
- **C2, segment grid.** Poisson events with known ρ<sub>s</sub> and traffic-dependent w<sub>s</sub>. Compare the view frequencies of the patrol index with the square-root rule and round-robin (Statement 1, Fig. 3b). One-minute metric: cost ratio to C\*. This is the check of the patrol claim in Method, part 4.
- **C3, symbolic warehouse.** A perfect detector and no pixels, which separates decision errors from perception errors.

## 3–4. Benchmarks and baselines

The benchmarks, their roles, and the full list of baselines are in `19_WarehouseVisionDM_proposal.md`, section “Benchmarks and Baselines”. This file covers only how they are run and compared.

## 5. Metrics

- **Main:** throughput retained TR at k views per step, and headroom closed HC where the headroom is at least 2 points.
- **Secondary:** safety exposure against its budget, response latency (event onset to the first correct strategy), wrong interventions per 1,000 ticks, dispatches, stuck-robot minutes, views and GFLOPs per step, decision latency, and TR on event-free episodes (the cost of false alarms).
- **Diagnostics of the parts:** calibration error of the type posterior, CRPS of the duration belief, error of Ĵ<sub>ψ</sub> against rollouts on held-out seeds, and the excess cost bound of Statement 3 computed from them next to the measured regret.

## 6. Matched budget

- k views per step is a hard limit for every method with cameras. GFLOPs per step is the second axis of Fig. 5.
- Decision time per step on 1 H200 + 16 CPU threads, solver included. Detect-then-simulate runs at equal and at unlimited time.
- One solver for all methods. Learned baselines get the same episodes, rollout labels and 100M limit, and detectors share our encoder.
- The 7–8B VLM is a reference point, not compute-matched, shown with its GFLOPs and latency.

## 7. Ablations

- **Main text (Table 2, full model and 10 ablations):** single-frame belief (latest view through a detector), proper score without the decision term, fixed action per class, per-class threshold that ignores the fleet state, round-robin views, telemetry-triggered views, patrols without traffic weights, VOI from a point estimate instead of samples, no joint check, no on-policy rounds.
- **Appendix:** λ sweep, H, R and the duration grid of the labels, number of duration bins, M samples for VOI, model sizes 30/60/100M, number of candidates, event rates, camera count and height, renderer variants, no telemetry tokens, no text, close-or-wait strategies only, and a learned correction of VOI on VLDM’s view labels.

## 8. Statistics

- 3 training seeds per model, 5 for the comparison of our model with the best pipeline.
- Episodes of 5,000 ticks with \[X: about 10\] events, at least 200 evaluation episodes per condition, paired across methods by event, delay and task seeds.
- 95% intervals by cluster bootstrap over episodes (cluster: map × event seed), with training seeds as the outer level.
- **Disjointness.** The held-out map, event combinations and renderer never enter training. Rule thresholds are tuned on validation seeds.
- All numbers come from one final run, checked by a script across abstract, text and appendix.

## 9. Models and compute

- **Models.** S/M/L at 30/60/100M in total. Encoder \[X: 10–25M\], frozen text encoder ≤ 25M (template tokens in S), belief transformer 20–40M, cost-curve model 10–20M, sizes per variant chosen to fit the total. The end-to-end baseline gets the same totals.
- **Simulator.** LoRR Start-Kit v3.1.0 with runtime delays \[?: Python bindings, state cloning, build on the server\] and our event layer. Server CPU cores \[?\].
- **Renderer.** Scene states are logged and rendered later by a batched rasterizer (\[X: nvdiffrast or PyTorch3D, licence to check\]), shared with 08’s procedural camera view. Oblique ceiling cameras at \[X: 128–224 px\], textured boxes for shelves, robots, totes and people, spill decals, varied lighting, noise and camera faults. In evaluation only bought views are rendered.
- **Isaac Sim.** NVIDIA’s requirements page says “GPUs without RT Cores (A100, H100) are not supported”. The H200 is a Hopper GPU like the H100 (our inference, to confirm). Isaac Sim is only a held-out renderer on an RTX workstation, if the group has one \[?\]. Check that the server reaches the asset and checkpoint hosts \[?\].
- **Estimates** \[pre-pilot, measured in the pre-test\]:
  - Labels: 576M simulated ticks for 2,000 episodes (a grid of 4 durations and R = 2 seeds), about 160 core-hours at 10³ ticks/s per core or 1,600 at 10² \[X: measure\]. If the rate is near 10², the grid drops to 3 durations or the episodes to 1,000, and the end-to-end baseline uses the same reduced labels.
  - Frames: \[X: 20–50M\] in total. At an assumed 5,000 frames/s per GPU, 50M frames take under 3 GPU-hours.
  - GPU-hours: encoder pretraining ~80, belief model 3 sizes × 3 seeds × ~10 ≈ 90, cost-curve model ~20, on-policy rounds ~100, end-to-end baseline 3 sizes × 3 seeds × ~15 ≈ 135, other baselines and ablations ~200, VLM reference ~100 (capped). About 725, or 940 with a 30% margin, well inside the group’s GPU budget. CPU and the queue are the limits.
- **Fallbacks.** (1) Rasterizer not ready in time: top-down raster crops with occlusion masks, marked, as in 08. (2) Start-Kit not drivable from Python with clonable state in the pre-test: our own grid simulator with PIBT on LoRR maps and a re-implemented LoRR delay model, marked. (3) LSMART integration fails: it leaves the paper.

## 10. Decisive experiment

- **Pre-test before rendering (symbolic, CPU).** One LoRR warehouse map, M1–M3 and M5, plus a small telemetry-only supervisor cloned from the oracle without views.
  - H<sub>or</sub>: oracle headroom in TR points. s<sub>pipe</sub>: share of H<sub>or</sub> recovered by the perfect-detector pipeline at k = 2. s<sub>tel</sub>: share recovered by the telemetry-only supervisor.
  - STOP before rendering if H<sub>or</sub> \< 1.5 points or s<sub>tel</sub> ≥ 0.8. Then telemetry already suffices, and the premise fails in this simulator.
  - If s<sub>pipe</sub> ≥ 0.9, only the perception-ambiguity version can go on.
  - If M5 shows a threshold that does not move with traffic, the cost-curve model is replaced by per-class thresholds fitted on rollouts, and the paper rests on the belief model and the viewing rule.
- **Setup.** WarehouseVisionDM-S (30M): cost-curve model and belief model, training stages (a)–(c) without on-policy rounds, VOI checks and patrols, rendered views, one map, K = 16 cameras, k = 2, 3 seeds, 200 paired episodes.
- **Measurements** (TR points on the same episodes, 95% paired bootstrap intervals):
  - H<sub>or</sub>, as in the pre-test, on rendered episodes;
  - G<sub>pipe</sub> = ours − the best detect-then-replan pipeline at k = 2, the calibrated pipeline included;
  - G<sub>amb</sub> = the same difference on ambiguous events (M4 single-frame Bayes accuracy below 0.8);
  - s_model = ours as a share of H<sub>or</sub>;
  - safety: the share of episodes within the exposure budget;
  - speed: evaluation episodes per day on the server, rendering included;
  - reported, not in the decision rule: G<sub>dt</sub> = ours − the end-to-end decision transformer on the same labels, if it is trained by then.
- **Decision rule.**
  - **GO** if all hold: (A) H<sub>or</sub> ≥ 3, lower bound \> 0. (B) G<sub>amb</sub> ≥ 2 with lower bound \> 0, and G<sub>pipe</sub> ≥ 0. (C) s_model ≥ 0.5. (D) Safety budget met in ≥ 90% of episodes. (E) At least 50 evaluation episodes per day.
  - **STOP** if any holds: H<sub>or</sub> \< 1.5; G<sub>amb</sub> upper bound \< 1.5 (the pipeline matches on the events meant for the model); s_model \< 0.25; fewer than 50 evaluation episodes per day.
  - (A), (B), (C) and (E) each exclude one STOP condition, so GO and STOP never coincide.
  - **Intermediate:** everything else. Take the first matching case:
    1.  2)  fails at k = 2 but holds in a side run at k = 1: narrow the claim to tight camera budgets and rerun k ∈ {1, 2} on a second map.
    2.  (A), (B) or (C) between the STOP and GO thresholds: run the second map and 5 seeds, then decide.
    3.  Only (D) fails: raise the exposure penalty β and rerun.
  - **If STOP,** the options are: (1) if ours matches detect-then-simulate at ≥ 5× lower decision time, reframe as amortized supervisory control, weaker for ICML; (2) a measurement paper (M1–M4 and the calibrated pipeline) for a later venue; (3) freeze. Do not silently drop the pipeline row.
  - Thresholds are fixed before any run and do not move with pilot results.
- **False GO we avoid.** A weak pipeline: it gets our encoder, our frames, tuned thresholds and the calibrated variant. Events built for the model: the config is frozen and hashed before the first run, and a low-rate regime is reported. Telemetry leakage: the s<sub>tel</sub> check.

## 11. Order of work

1.  Start-Kit build, symbolic event layer, oracle supervisor, telemetry baselines, pre-test with M1–M3 and M5 cost curves, rasterizer v0. Full texts of Should I Replan?, Online GGO, DeepFleet, AESOP and 2607.07403, and a targeted search for decision-focused learning with value-of-information viewing over a solver.
2.  Cameras and occlusion, cost-curve labels and model, detector and calibrated pipeline, belief model of WarehouseVisionDM-S, VOI checks and patrols.
3.  Decisive experiment (section 10), Figs. 2–3, GO or STOP.
4.  Decision-focused term at full scale, on-policy rounds, floor notes, second map, the end-to-end decision transformer and the remaining baselines. Code freeze.
5.  Full runs with 3–5 seeds, Table 2, transfer, Isaac Sim check if an RTX machine exists. Figures, tables, text, appendix, Impact Statement, AI Disclosure, anonymous code and event config.
