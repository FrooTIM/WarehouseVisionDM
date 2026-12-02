# WarehouseVisionDM: Vision and Language Decision Models with Adaptive Observation for Fleet Control in Robotic Warehouses

Target: ICML 2027 · Idea: Ovanes Petrosian

Alternative titles: “Hierarchical Vision and Language Decision Models above Standard Solvers for Robotic Warehouse Fleet Control” · “Look Where the Decision Is Close: Structured Visual Decision Models for Warehouse Fleet Control” (claim, only if H1 holds) · “When Should a Warehouse Fleet Controller Look, and What Should It Change?” (question).

*In this version the method follows from the structure of the warehouse decision (Statements 1 and 2), and an end-to-end decision transformer is a baseline. Section 0 of the experiments file states the scope and the main risk.*

## Abstract

Robot warehouses run hundreds of robots under lifelong path-finding and task-assignment solvers that read only telemetry. Some events never reach telemetry, or reach it without a cause: a robot that reports motion while stuck, a fallen box in an aisle no robot has entered, a person crossing a robot zone. The right response depends on what the event is and how long it will last, and the solver cannot judge either. We ask what a fleet controller must see, and when, to change the solver’s strategy in time. When strategy costs are affine in an event’s remaining duration, the best strategy depends on the camera evidence only through event-type probabilities and expected durations, and on the fleet state only through cost curves that the solver itself can produce. WarehouseVisionDM follows this structure. A belief model tracks a possible event in every aisle segment from telemetry, operator notes and a few camera views. A cost-curve model, trained on rollouts of the unchanged solver, prices each strategy for a given duration. The controller applies the strategy with the lowest expected cost and buys only views worth their price: patrols weighted by planned traffic, and checks where the decision is close. All learned parts together have at most 100 million parameters. On League of Robot Runners warehouse maps with injected events, it keeps \[X\]% more throughput than the telemetry-only solver and \[X\]% more than a detect-then-replan pipeline at the same camera budget.

*The pipeline comparison is hypothesis H1. If H1 fails in the decisive experiment, the measured fact replaces it or it is dropped.*

## Core Question

What must a fleet controller see, and when, to change a standard solver’s strategy for events that telemetry does not show? If the decision depends on the evidence only through a few numbers per segment, can a small model learn those numbers and buy only the views that can change the decision?

For segment s, the belief b<sub>s</sub> = (P(κ \| h), p(D \| κ, h)) covers the event type κ, “no event” included, and the remaining duration D. The solver gives cost curves J<sub>σ</sub>(D, κ \| x), the cost of strategy σ for an event of type κ and duration D in fleet state x. At each decision step t:

σ<sub>s</sub> = argmin<sub>σ∈Σs</sub> E<sub>bs</sub>\[Ĵ<sub>ψ</sub>(σ \| D, κ, x<sub>t</sub>)\] for every suspected segment s, v\* = argmax<sub>v∈𝒱</sub> \[Σ<sub>s covered by v</sub> Val<sub>s</sub>(b<sub>t</sub>, x<sub>t</sub>) − λ(b̂<sup>view</sup><sub>t</sub>)·c(v)\], bought while positive, at most k per step.

Val<sub>s</sub> is the value of information VOI<sub>s</sub> = min<sub>σ</sub> E<sub>bs</sub>\[Ĵ<sub>ψ</sub>\] − E<sub>o</sub>\[min<sub>σ</sub> E<sub>bs \| o</sub>\[Ĵ<sub>ψ</sub>\]\] for a suspected segment, and a patrol index from Statement 1 for the others. Σ<sub>s</sub> is the set of strategies that touch segment s, and b̂<sup>view</sup><sub>t</sub> the remaining viewing budget. Ĵ<sub>ψ</sub> is learned from rollouts of the solver 𝒮, and the belief from views, telemetry and text.

**H1 (main):** at equal views per step, the model keeps more throughput than the best detect-then-replan pipeline, mostly on events that one frame cannot disambiguate. **H2:** at a tight budget, traffic-weighted patrols and value-of-information checks beat round-robin and telemetry-triggered viewing, more so when traffic is uneven across segments (Statement 1). **H3 (boundary):** with perfect perception and unambiguous events, a rule pipeline matches the model. **H4:** at equal rollout labels and parameters, the structured model matches or beats an end-to-end decision transformer and transfers better to a held-out map. H4 is reported either way.

## Contributions

1.  **A measurement of what a telemetry-only fleet solver misses.** On League of Robot Runners maps we inject events that telemetry does not show, or shows without a cause. We measure the throughput the standard solver loses, the headroom of an oracle supervisor, how far the decision threshold moves with traffic, and how much detect-then-replan pipelines recover as the camera budget shrinks. *Evidence: Fig. 2, Table 3.*
2.  **A decision model derived from the structure of the warehouse decision.** Statement 2 reduces the choice between strategies to a belief over event type and duration per segment and to strategy cost curves that the solver itself produces. WarehouseVisionDM learns the two parts separately: a belief model over telemetry, text and bought views, trained with a decision-focused loss, and a cost-curve model trained on counterfactual rollouts of the unchanged solver. It acts only through the solver’s strategy interface and buys views by their value of information, with patrols that follow Statement 1. Statement 3 bounds the excess cost by the errors of the two parts. *Evidence: Fig. 3 (controlled settings), Fig. 4 (architecture), Fig. 5, Table 1.*
3.  **Where structure pays, and where it does not.** A factorial comparison varies single-frame ambiguity, visibility and camera budget against detect-then-replan pipelines and against an end-to-end decision transformer trained on the same labels. Ablations replace each part with a fixed alternative, so the calibrated pipeline of Statement 2 appears as a combination of ablations of our own model. Transfer runs on a held-out map, held-out event combinations and a held-out renderer. *Evidence: Fig. 6, Fig. 7, Table 2.*

## Related Work and How We Differ

Search of November 25 (8 searches, 14 pages opened), not exhaustive. *Unmarked:* abstract or official page opened on Nov 25. Items from the VLDM kit keep its markers. The inventory-routing works of the LogisticsDM kit leave with that scope. Group F comes from classical sources, not re-opened in this pass.

**A. Lifelong fleet solvers, which we keep as the lower level.**

- **League of Robot Runners (LoRR)**, the source of our maps, tasks, delay model and solver. Jiang et al. ([arXiv 2404.16162](https://arxiv.org/abs/2404.16162), SoCS 2024 by its DOI) describe the winning 2023 approach and name execution uncertainty as a gap to real deployments. The 2026 edition ([call](https://groups.google.com/g/ai-robotics/c/jRr-fuYxt0E)) adds delay probabilities (“Robots may fail to execute planned moves on time”), an execution track, and runtime delays in Start-Kit v3.1.0. Delays reach telemetry as late moves, and our events do not. The organizers’ paper (Chan et al., ICAPS 2024, [page](https://shchan13.github.io/publications/ChanICAPS24)) is a search result only (not verified).
- **RHCR** (Li et al., [arXiv 2005.07371](https://arxiv.org/abs/2005.07371), search result only, not verified) and **PIBT** (Okumura et al.), the planner behind many LoRR entries. Standard solvers without perception.
- **Online Guidance Graph Optimization** (Zang et al., [arXiv 2411.16506](https://arxiv.org/abs/2411.16506), AAAI 2025 by its DOI). A policy turns real-time traffic patterns into guidance for PIBT and beats static and human-designed guidance. The closest interface, a learned layer over a standard solver, with traffic as its only input.
- **RL-RH-PP** (Zheng et al., [arXiv 2603.23838](https://arxiv.org/abs/2603.23838), JAIR by its DOI). RL sets priorities for prioritized planning and reaches the highest throughput among its baselines. Fleet state only, no cameras or events.
- **LSMART** (Yan et al., [arXiv 2602.15721](https://arxiv.org/abs/2602.15721)). An open-source lifelong AGV fleet testbed with kinodynamics, communication delays and execution uncertainty. A candidate second simulator, with no events outside the robots.
- **Concurrent planning and execution in lifelong MAPF with delay probabilities** (AAAI 2025, [OJS](https://ojs.aaai.org/index.php/AAAI/article/view/34506), search result only, not verified).

**B. Learned fleet models and our decision-model family.**

- **DeepFleet** (Agaskar et al., [arXiv 2508.08574](https://arxiv.org/abs/2508.08574)). Models trained on the movement data of hundreds of thousands of robots in Amazon warehouses, one of them an autoregressive decision transformer over robot neighbourhoods. Prediction from telemetry, with no strategy changes and no camera input in the abstract.
- **MAPF-GPT** (Andreychuk et al., [arXiv 2409.00134](https://arxiv.org/abs/2409.00134)). A transformer imitates expert path-finding solutions and transfers zero-shot. It replaces the solver. We keep the solver and learn what to change in it.
- **Decision Transformer** and **CDT** (cost-to-go tokens) are cited as in kit 08. Here they form the end-to-end baseline. TrafficDM-Vision (08) and CDM (07) are concurrent ICML 2027 submissions with shared authors, so they count as prior work. Kit 08 runs one local policy per intersection with neighbour messages. Here one supervisor sits above a solver and buys views.

**C. Deciding when to replan or react.**

- **Should I Replan?** (Zahrádka et al., [arXiv 2604.25567](https://arxiv.org/abs/2604.25567)). A feed-forward network estimates the benefit of one replanning step from Action Dependency Graph features, trained on 12,000 labelled runs, and recovers up to 94.6% of the achievable delay reduction. The closest learned trigger: telemetry features, delays only, one action.
- **AESOP** (Sinha et al., RSS 2024, [arXiv 2407.08735](https://arxiv.org/abs/2407.08735)). A fast anomaly classifier in an LLM embedding space flags unusual observations, a slower LLM picks a fallback, and MPC keeps fallbacks feasible. Detect-then-react for one quadrotor or vehicle, with no viewing budget.
- Plan execution with an Action Dependency Graph (Hönig et al., 2019, not verified) keeps plans valid under delays that telemetry reports.

**D. Foundation models in warehouse and multi-robot control.**

- **Multi-Agent Robotic Control with Onboard VLMs** (Rachwał et al., [arXiv 2607.07403](https://arxiv.org/abs/2607.07403)). Agents with 3–20B VLMs run onboard one mobile manipulator in a simulated warehouse, for inspection, maintenance, search, package checks and human requests. One robot, no fleet control, no numbers in the abstract.
- **SwarmVLM** (Zafar et al., [arXiv 2508.07814](https://arxiv.org/abs/2508.07814)). A VLM finds obstacles in a top-down view, and retrieval picks impedance parameters for a drone leading a ground robot (92% success in 12 real trials). Two robots, one controller.
- **Foundation Models to the Rescue** (Garg et al., [arXiv 2404.06413](https://arxiv.org/abs/2404.06413)). An LLM or VLM resolves deadlocks of a robot team by naming a leader and waypoints for a GNN controller. Deadlocks only.

**E. Paying for observations (from the VLDM kit, markers kept).**

- **Don’t Learn When to Look** ([t9le4zM1h7](https://openreview.net/forum?id=t9le4zM1h7), abstract only, checked Nov 22). A post-hoc gate skips frames of a frozen visuomotor policy, and four gates trained in the loop lose to mixes of always-look and fixed rate. A direct risk to learned viewing, and our baseline.
- **ToolGate** ([arXiv 2606.03054](https://arxiv.org/abs/2606.03054), checked), **WATCH** ([Xxb5y6mX7Y](https://openreview.net/forum?id=Xxb5y6mX7Y), withdrawn, abstract only), **AwaRes** ([arXiv 2603.16932](https://arxiv.org/abs/2603.16932), checked) and **VAP-TAMP** ([arXiv 2604.26988](https://arxiv.org/abs/2604.26988), checked): a gate for a visual tool, buying views under a budget, crop penalties, and a prompted VLM choosing views during execution. Each serves one agent.

**F. Decisions that shape predictions (classical, not re-opened in this pass).**

- **Smart “Predict, then Optimize”** (SPO+, Elmachtoub and Grigas, Management Science 2022) and the decision-focused learning literature (survey: Mandi et al., JAIR 2024) train predictions by the regret of the decisions they induce, with known optimisation models. Our decision-focused term follows this idea, with the cost model itself learned from solver rollouts and the prediction made from images the controller chooses to buy.
- **Value of information** (Howard, 1966) and the square-root rule of periodic inspection give the two viewing rules. We use them as stated and do not claim them.

### Positioning

| Work | What it does | How we differ | Its limitation |
|:---|:---|:---|:---|
| DeepFleet | fleet models on Amazon telemetry, incl. a robot-centric decision transformer | strategy changes from camera views bought under a budget | telemetry only, prediction |
| Should I Replan? | estimates the benefit of replanning from ADG features | six strategy types, camera evidence, priced views | delays only, one action |
| Online GGO (AAAI 2025) | learned guidance for PIBT from traffic | same kind of solver interface, plus events traffic does not show | traffic patterns only |
| AESOP (RSS 2024) | LLM-embedding anomaly flag, LLM fallback inside MPC | fleet level, strategy costs from solver rollouts, viewing budget | one robot, zero-shot |
| Onboard VLMs (2607.07403) | 3–20B VLM agents on one mobile manipulator | central control of a fleet, ≤ 100M | one robot, no numbers |
| Don’t Learn When to Look | post-hoc frame gate for a frozen policy | which of many cameras, value of information from beliefs and cost curves | one policy, binary skip |
| SPO+ and decision-focused learning | predictions trained by decision regret | regret under cost curves learned from a solver, beliefs from bought views | known cost models, no perception or viewing |
| LoRR 2026 execution track | execution policies under delay probabilities | events without a telemetry signature | delays are visible |

### Novelty claim

As of our November 25 search, no work trains one small model (≤ 100M with its visual encoder) that sits above a standard lifelong fleet solver, buys camera views under a compute budget, and changes the solver’s strategy for events that telemetry does not show. None trains such a model on counterfactual rollouts of the solver itself. None compares it with detect-then-replan at an equal camera budget. The method adds a second claim: the controller is derived from the decision it serves. Beliefs over event type and duration, strategy cost curves from the solver’s own rollouts, and views chosen by value of information replace an end-to-end policy. Each ingredient exists on its own (decision-focused learning, value of information, the square-root inspection rule, rollout labels). We have not yet searched for them combined over a fleet solver with camera events \[TODO: targeted search\].

**Verdict: borderline, a little stronger than with an end-to-end model.** The method follows from the setting, which answers the objection that only the setting is new, and Statement 3 gives a bound a reviewer can check. The risks stay. We inject the events, so a reviewer can call the benchmark built for the method. The calibrated pipeline of Statement 2 is now a combination of ablations of our own model, so a win over it must come from two named mechanisms: temporal evidence from chosen views and value-of-information viewing. If neither beats the pipeline on events that one frame cannot disambiguate, what remains is a measurement paper with a principled baseline, too little for ICML.

### Prior work we build on and credit

Maps, tasks, delays and solver (LoRR Start-Kit, PIBT, RHCR), learned layers over a solver (Online GGO, RL-RH-PP), return and cost tokens for the end-to-end baseline (Decision Transformer, CDT, ESPER, QDT), on-policy relabelling (DAgger), decision-focused learning (SPO+, Mandi et al.), value of information (Howard), the square-root rule of periodic inspection, priced views and view labels (AwaRes, WATCH, the VLDM kit), replanning benefit (Should I Replan?), detect-then-react (AESOP), and the procedural camera view of kit 08. Each is cited where it appears (F14).

## Problem Setup

- **Warehouse and fleet.** A grid map G = (V, E) from LoRR, split into L segments s (aisle stretches between intersections) and zones z (groups of segments). N robots (\[X: 200–800\]) serve a stream of pick and drop tasks.
- **Standard solver 𝒮.** Task scheduler, lifelong path planner and execution policy from the LoRR Start-Kit, unchanged. It reads telemetry y<sub>t</sub> and a strategy σ<sub>t</sub> ∈ Σ(𝒮) and returns moves every simulator tick.
- **Telemetry y<sub>t</sub>.** Reported positions, task states, late moves (the LoRR delays) and safety-stop flags without a cause.
- **Events.** A hidden process injects events e = (type κ, segment, onset, remaining duration D). Persistent events end only when a dispatched check clears them.

| Event | Effect on the fleet | Telemetry shows | A camera shows |
|:---|:---|:---|:---|
| person walking in an aisle | safety stops within radius r, exposure | stops without a cause | person and heading |
| person working in place | the same, for longer | the same | posture, cart |
| fallen box or spill | blocked or slow cells until cleared | nothing until a robot arrives, then a stop | object on the floor |
| robot stuck while reporting motion | blocks its cell | positions on schedule until a timeout | robot not moving |
| cart left in a cross-aisle | blocked cell | nothing until a robot arrives | cart |
| decoy | none | none | shadow, person at an aisle end |

- **Decision steps.** The supervisor acts every m ticks (\[X: m = 5\]), and t counts decision steps.
- **Views.** K ceiling cameras (\[X: 16–32\] per map) with known poses cover overlapping segments, with occlusion by shelves. A view v = (camera, crop) costs c(v) in encoder GFLOPs, at most k views per step.
- **Language.** Templated operator directives (“keep segment 14 clear until 14:30”) and staff floor notes (“spill near dock 3”) with noisy location, delay and false reports. A frozen sentence encoder reads both.
- **Strategies Σ(𝒮).** A type (no-op, close or reopen a segment, cap or uncap a zone, re-assign a robot’s tasks, hold robots in a zone, dispatch a check) with a pointer to a segment, zone or robot. Each maps to a solver input: blocked cells, admission limits, scheduler priorities or waits. A dispatched check walks to the segment, so it is itself a person in an aisle. Σ<sub>s</sub> denotes the strategies that touch segment s, its zone, or robots planned through it.
- **Objective.** J = E\[Σ<sub>t</sub> (thr<sub>t</sub> − γ·int<sub>t</sub> − λ·Σ<sub>v bought at t</sub> c(v))\] subject to E\[exposure\] ≤ b<sup>safe</sup>, with tasks completed thr<sub>t</sub>, intervention cost int<sub>t</sub>, and robot–person proximity ticks as exposure.
- **Strategy cost curves.** J<sub>σ</sub>(D, κ \| x) is the expected cost over the next H ticks, lost tasks plus γ·interventions plus the exposure penalty, when strategy σ is applied in fleet state x and an event of type κ at its segment lasts D more ticks. The type “no event” has D = 0, so its curve is the price of an unneeded intervention.
- **Assumptions:**
  - A1: training has a simulator with privileged event state and clonable state.
  - A2: deployment has neither.
  - A3: 𝒮 is a black box behind Σ(𝒮), and its planned paths can be read.
  - A4: all learned parts together have at most 10⁸ parameters, visual and text encoders included. The solver is outside the limit. \[TODO: confirm.\]
  - A5: at most one event per segment at a time. Strategies chosen for different segments interact only through the joint check (Method, part 3).

## Method

The method follows Statement 2: the choice needs from the evidence only the type probabilities and expected durations of each segment, and from the fleet state only the cost curves. Costs that are not affine, such as a dispatched check that caps the duration at its travel time, need the duration distribution, which the belief keeps. WarehouseVisionDM therefore has four parts: a belief model, a cost-curve model, a Bayes choice and a viewing rule. Priced views and memory come from VLDM, simplified to segments so that no object association is needed.

**1. Belief model (perception).** One token per segment carries telemetry features (robots present, stops, late moves, residual between reported and expected progress) and the segment’s memory slot. Global tokens carry b̂<sup>safe</sup><sub>t</sub>, b̂<sup>view</sup><sub>t</sub>, time and the text. A ViT-S-level encoder E<sub>v</sub> (\[X: 10–25M\]) maps a frame or crop to per-segment features through the known camera geometry. A causal transformer (\[X: 20–40M\]) over the segment tokens and a window of past steps updates the slot m<sub>s</sub> = (κ<sub>s</sub>, d<sub>s</sub>, τ<sub>s</sub>): κ<sub>s</sub> is the posterior over event types with “no event”, d<sub>s</sub> a distribution over \[X: 8\] log-spaced duration bins for each type, and τ<sub>s</sub> the time of the last view. The update accumulates evidence from several views of the same segment over time. At each step without a view, the type posterior relaxes toward a hazard prior raised by telemetry anomalies and floor notes, κ<sub>s</sub> ← (1 − η)κ<sub>s</sub> + η·κ₀(y<sub>t</sub>, text<sub>t</sub>), and the duration bins shift by the elapsed time.

**2. Strategy cost curves from the solver (Algorithm 2).** At sampled steps we clone the simulator, keep or insert an event of type κ at segment s with remaining duration D from a grid 𝒟 (\[X: 4 values\]), apply each candidate σ ∈ Σ<sub>s</sub>, and run 𝒮 for H ticks with R seeds. Later arrivals are resampled. Inserted probe events at segments without events give curves for patrols. The label is

J<sub>σ</sub>(D, κ \| x<sub>t</sub>) = (1/R) Σ<sub>r</sub> Σ<sub>t′=t</sub><sup>t</sup>+H^ (γ·int<sub>t′</sub> − thr<sub>t′</sub>) + β·\[exposure − b<sup>safe</sup>\]₊,

which equals the lost tasks plus the intervention and exposure costs, up to a constant shared by all strategies.

A cost-curve model Ĵ<sub>ψ</sub>(σ \| D, κ, x) (\[X: 10–20M\], no pixels) amortises the rollouts, so deployment needs none. Its inputs are fleet features read from the solver: robots whose planned paths cross s within H ticks (the w<sub>s</sub> of Statement 1), detour lengths if s is closed (the C<sub>s</sub> of Statement 2), zone load and queue lengths. It is evaluated at the bin centres of the belief. The threshold D\*<sub>s</sub>(x) of Statement 2 is the crossing point of the WAIT and CLOSE curves and is plotted, not used separately.

**3. Bayes choice and joint check.** For every segment whose probability of “no event” is below 1 − ε<sub>s</sub>, the controller applies

σ<sub>s</sub> = argmin<sub>σ∈Σs</sub> Σ<sub>κ</sub> P(κ \| h) Σ<sub>D∈bins</sub> p(D \| κ, h)·Ĵ<sub>ψ</sub>(σ \| D, κ, x).

Strategies for different segments are applied together. A rule on the map graph then drops the closure with the smaller expected saving when two closures cut a zone off or exceed a closure cap. The check is a rule, not learned.

**4. Views by value of information.** A view’s value is the sum of Val<sub>s</sub> over the segments it covers.

- **Checks.** For a suspected segment, VOI<sub>s</sub> = min<sub>σ</sub> E<sub>bs</sub>\[Ĵ<sub>ψ</sub>\] − E<sub>o</sub>\[min<sub>σ</sub> E<sub>bs \| o</sub>\[Ĵ<sub>ψ</sub>\]\] ≥ 0. The expectation over the outcome o of the view uses M (\[X: 16\]) samples: draw (κ, D) from the belief, then draw the post-view belief from an observation head trained on recorded view updates. VOI is large where the expected costs of two strategies are close and a view can separate them, so the model looks where the decision is close.
- **Patrols.** For a segment without suspicion, the index is ρ̂<sub>s</sub>·ŵ<sub>s</sub>(x)·(t − τ<sub>s</sub>)²/2, the expected cost accrued by undetected events since the last view, with ρ̂<sub>s</sub> the event rate prior from training logs and ŵ<sub>s</sub>(x) read from the solver’s planned paths. Viewing a segment whenever its index reaches a common level gives intervals T<sub>s</sub> ∝ 1/√(ρ̂<sub>s</sub> ŵ<sub>s</sub>), the square-root rule of Statement 1. Controlled setting C2 measures how close the greedy rule under a per-step budget comes to it.
- Views are bought greedily while Σ<sub>s</sub> Val<sub>s</sub> exceeds λ(b̂<sup>view</sup><sub>t</sub>)·c(v), at most k per step, with Val<sub>s</sub> = VOI<sub>s</sub> for a suspected segment and μ·index for the others. VOI is in units of expected cost, and the weight μ that converts the patrol index is tuned on validation seeds. The weight λ rises as the budget is spent, so one model serves several budgets.

**5. Training.** (a) Cost-curve model: Huber regression on rollout labels, validated on held-out seeds. (b) Belief model: a proper score (cross-entropy over types and duration bins) on privileged event labels, plus a decision-focused term in the spirit of SPO+: the regret, under Ĵ<sub>ψ</sub> and the true type and duration, of the strategy chosen from the predicted belief, made differentiable by a softmin over Σ<sub>s</sub>. The term puts accuracy where errors change the decision, near the thresholds. (c) E<sub>v</sub> is pretrained on rendered frames with privileged segment labels, then fine-tuned with the belief model. (d) Every P iterations, rollouts of the deployed controller with its own views, and retraining on the visited steps (DAgger-style). Each stage is an ablation row.

**Fixed alternatives.** Belief → the latest single frame through a detector, or the proper score without the decision term. Cost curves → a fixed action per detected class, or a threshold fitted on rollouts per class that ignores the fleet state. Views → round-robin, telemetry-triggered (cameras over stopped robots), all cameras, or patrols without traffic weights. Joint check → none. Whole controller → the end-to-end decision transformer (Baselines).

**Statement 1 (chosen views beat round-robin when traffic is uneven).** An illustration of the mechanism, not a theoretical contribution.

- **Assumptions.** One view covers one segment. Telemetry-silent events arrive at segment s as a Poisson process with rate ρ<sub>s</sub> per step, with ρ<sub>s</sub> T<sub>s</sub> ≪ 1. An event persists until viewed and costs w<sub>s</sub> per step until then. w<sub>s</sub> is the throughput lost while the event is unhandled and grows with traffic through s. A view detects a present event. Segment s is viewed every T<sub>s</sub> steps, with Σ<sub>s</sub> 1/T<sub>s</sub> ≤ k.
- **Claim.** The expected cost per step is C(T) = ½ Σ<sub>s</sub> ρ<sub>s</sub> w<sub>s</sub> T<sub>s</sub>. With a<sub>s</sub> = √(ρ<sub>s</sub> w<sub>s</sub>), and ignoring T<sub>s</sub> ≥ 1, it is minimised by T<sub>s</sub>\* = (Σ<sub>i</sub> a<sub>i</sub>)/(k·a<sub>s</sub>), with C\* = (Σ<sub>s</sub> a<sub>s</sub>)²/(2k). Round-robin over L segments costs C<sub>rr</sub> = L Σ<sub>s</sub> a<sub>s</sub>²/(2k). The ratio C<sub>rr</sub>/C\* = L Σ<sub>s</sub> a<sub>s</sub>²/(Σ<sub>s</sub> a<sub>s</sub>)² is at least 1, with equality only if all ρ<sub>s</sub> w<sub>s</sub> are equal.
- **Proof idea.** The mean detection delay is T<sub>s</sub>/2. A Lagrange multiplier on the budget gives T<sub>s</sub> ∝ 1/a<sub>s</sub>, and Cauchy–Schwarz gives the ratio. This is the square-root rule of periodic inspection. Our point: w<sub>s</sub> depends on current traffic, so the best allocation moves with the fleet state. The patrol index takes ŵ<sub>s</sub>(x) from the solver’s planned paths. Telemetry-triggered viewing waits until a robot reaches the event, so its delay does not shrink as k grows. Views covering several segments give a covering problem (Appendix C).

**Statement 2 (what the choice between strategies needs).**

- **Setting.** One event at segment s of type κ with remaining duration D, evidence h and fleet state x. Strategy σ has expected cost J<sub>σ</sub>(D, κ \| x).
- **Claim (a).** If every J<sub>σ</sub> is affine in D for every type, J<sub>σ</sub>(D, κ \| x) = c⁰<sub>σ</sub>(κ, x) + c¹<sub>σ</sub>(κ, x)·D, the Bayes choice minimises Σ<sub>κ</sub> P(κ \| h)·\[c⁰<sub>σ</sub>(κ, x) + c¹<sub>σ</sub>(κ, x)·E\[D \| κ, h\]\]. The evidence enters only through P(κ \| h) and E\[D \| κ, h\], and the fleet state only through the coefficients.
- **Claim (b).** With one type and two strategies, WAIT costing w<sub>s</sub>(x)·D and CLOSE costing C<sub>s</sub>(x), the Bayes choice is CLOSE if and only if E\[D \| h\] \> D\*<sub>s</sub>(x) := C<sub>s</sub>(x)/w<sub>s</sub>(x). A pipeline that maps each detected class to a fixed action is Bayes-optimal only if, for every reachable x, all evidence it maps to one class gives E\[D \| h\] on the same side of D\*<sub>s</sub>(x). Otherwise its excess cost is E\[\|w<sub>s</sub>(x)·E\[D \| h\] − C<sub>s</sub>(x)\|·1{rule and Bayes choice differ}\].
- **Proof idea.** Linearity of expectation for (a). For (b), compare the two expected costs given h. A fixed rule takes the same action on both sides of the threshold.
- **Meaning.** The belief must supply type probabilities and conditional mean durations, and the fleet state must supply cost curves. This is why the model has two learned parts. A fair pipeline outputs a duration estimate and uses a state-dependent threshold, and it is a combination of our ablations. The model keeps two advantages over it: temporal evidence from views it chose, and value-of-information viewing.

**Statement 3 (error budget, standard, not a contribution).**

- **Claim.** Let J̄<sub>σ</sub> = E\[J<sub>σ</sub> \| h\] under the true belief and true cost curves, and Ĵ<sub>σ</sub> the model’s expected cost. If \|Ĵ<sub>σ</sub> − J̄<sub>σ</sub>\| ≤ ε for every σ ∈ Σ<sub>s</sub>, the chosen strategy σ̂ satisfies J̄<sub>σ</sub>̂ − min<sub>σ</sub> J̄<sub>σ</sub> ≤ 2ε.
- **Proof idea.** J̄<sub>σ</sub>̂ ≤ Ĵ<sub>σ</sub>̂ + ε ≤ Ĵ<sub>σ</sub>\* + ε ≤ J̄<sub>σ</sub>\* + 2ε.
- **Meaning.** ε splits into the error of Ĵ<sub>ψ</sub> against rollouts, measured on held-out seeds, and the belief error weighted by the slopes c¹<sub>σ</sub>. Duration errors matter in proportion to how steeply the strategy costs depend on D, and not at all where one strategy is best for every D. This is what the decision-focused term targets.

**What is heuristic.** The hazard-prior memory update, the patrol index outside the stationary setting, the sampled approximation of VOI, the softmin regret, the joint check and on-policy retraining have no guarantees. Statements 1 and 2 hold under their stated assumptions, and Statement 3 is standard. Ablations and controlled settings test each part.

    Algorithm 1  WarehouseVisionDM: one supervisory decision step (deployed)
    Input: telemetry y_t, directives and notes text_t, beliefs B = {b_s}, budgets b_safe, b_view,
           cameras and crops V, view cost c(.), views per step k, belief model F,
           cost-curve model J_hat, standard solver S
    1:  x <- FleetFeatures(y_t, S.planned_paths())      # traffic through each segment, detours, zone load
    2:  B <- F.update(B, y_t, text_t)                   # telemetry and notes, no pixels yet
    3:  for i = 1..k:                                   # buy at most k views
    4:      g(v) <- sum over s covered by v of Val_s(B, x, J_hat) - lambda(b_view) * c(v)  for v in V
    5:      v_star <- argmax over v of g(v)             # Val_s = VOI if s is suspected, else the patrol index
    6:      if g(v_star) <= 0: break
    7:      B <- F.update(B, E_v(Frame(v_star))), b_view <- b_view - c(v_star)
    8:  for each segment s with P_B(no event at s) < 1 - eps_s:
    9:      sigma_s <- argmin over sigma in Cand(s) of E_{b_s}[ J_hat(sigma | D, type, x) ]
    10: Sigma <- JointCheck({sigma_s}, map)              # drop the weaker closure if closures cut off a zone
    11: S.apply(Sigma); run S for m ticks; B <- Propagate(B, m); b_safe <- b_safe - exposure
    Algorithm 2  Cost-curve labels and training (offline)
    Input: map and event generators, solver S, behaviour controller, horizon H, seeds R,
           duration grid D_grid, sampled steps per episode n, retraining period P
    1:  for each training episode: run S with the event layer and the behaviour controller,
           log scene states, privileged event states and clonable simulator states
    2:      for t in SampleSteps(episode, n):           # event windows and random steps
    3:          for (s, type) in PresentOrProbeEvents(t):
    4:              for D in D_grid, sigma in Cand(s):
    5:                  J[t, s, type, D, sigma] <- mean over r of
                            Cost(Clone(t), set event (s, type, D), apply sigma, run S for H ticks, seed r)
    6:  fit J_hat on J, validate on held-out seeds
    7:  render frames of logged states once, pretrain E_v on privileged segment labels
    8:  train F: proper score on privileged type and duration, plus softmin regret under J_hat
    9:  every P iterations: roll out the deployed controller with its own views, add visited steps, retrain F

**Cost.**

- **Inference.** One belief update over a few hundred segment and global tokens per step, at most k encoder passes at \[X: GFLOPs per view\], the cost-curve model at \|Σ<sub>s</sub>\| × \[X: 8\] bins for suspected segments, M samples per VOI, plus the solver’s own time. A 7–8B VLM supervisor needs \[X: s\] per call.
- **Labels.** n = 20 steps × 6 candidates × 4 durations × R = 2 seeds × H = 300 ticks is 288k simulated ticks per episode, or 576M for 2,000 episodes, twice what an end-to-end model without the duration grid would need. This is CPU work, \[X: ticks/s per core\] measured in the pre-test.
- **Training.** About 940 GPU-h with a 30% margin, a pre-pilot estimate that still includes the end-to-end baseline (breakdown in the experiments file).

## Benchmarks and Baselines

**Benchmarks.**

| Benchmark | What it gives us | Where |
|:---|:---|:---|
| LoRR warehouse and sortation maps with the 2026 delay model and our event layer | public maps, tasks, delays and solver. Events, rates and cameras are ours, fixed in a published config before the first run \[?: map sizes, licence, Python bindings, state cloning\] | main text |
| The same, held-out map and held-out event combinations (person with spill, two stuck robots) | transfer | main text (Fig. 7) |
| The same, held-out renderer (other textures, lighting, camera heights) | perception shift | main text (Fig. 7) |
| Small Isaac Sim warehouse scene | photoreal check of the encoder. “GPUs without RT Cores (A100, H100) are not supported” ([requirements](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/requirements.html)). The H200 is a Hopper GPU like the H100 (our inference), so not on our server \[?: an RTX machine in the group\] | appendix, if available |
| LSMART with our event layer | kinodynamics and communication delays \[?: integration effort\] | appendix, if available |
| Corridor and segment grid with known answers | Statements 1 and 2, decision separated from perception | controlled (Fig. 3) |

**Baselines.**

- **Current practice:**
  - the telemetry-only LoRR solver (Start-Kit scheduler, planner and execution policy, plus the best open-sourced 2026 entries if released \[?\]);
  - telemetry rules: a robot stopped past T<sub>stop</sub> closes its segment and triggers a dispatch, a robot late past T<sub>late</sub> counts as stuck (thresholds tuned on validation).
- **Closest recent methods:**
  - detect-then-replan: a detector with our encoder and frames watches cameras round-robin or by telemetry trigger (the better of the two per budget), and a rule table maps classes to strategies;
  - detect-then-simulate: on a detection, the solver is rolled out under each candidate strategy and the best is applied, at equal and at unlimited decision time;
  - a Should-I-Replan-style trigger on telemetry features, extended to our strategies, and Online GGO guidance if code is public \[?\];
  - the post-hoc view gate of Don’t Learn When to Look over our model with all views, and a 7–8B open VLM supervisor with view and strategy tools as a reference point.
- **Strong own controls:**
  - the end-to-end decision transformer: a return- and budget-conditioned causal transformer over the same tokens with heads for views, strategy type and pointer, trained on the same rollouts with event-conditioned returns R̃<sub>t</sub> = Q(σ<sub>t</sub> \| x<sub>t</sub>) and VLDM’s view labels, under the same 100M limit (H4);
  - the calibrated pipeline of Statement 2: duration estimates from the detector on single frames, a state-dependent threshold from our cost-curve model, and round-robin or telemetry-triggered views;
  - our model with telemetry and text only, which tests whether vision is needed;
  - our model with privileged events (upper bound, headroom reference), and all cameras at every step.
- **Fixed alternative to each adaptive component:** listed in the Method.

**Main metric.** Throughput retained, TR = tasks completed with events / tasks completed on the same seeds without events, at k views per step. Headroom closed, HC = (J<sub>m</sub> − J<sub>tel</sub>)/(J<sub>orc</sub> − J<sub>tel</sub>), is reported where the oracle headroom is at least 2 points of TR.

**Budget.** k views per step is a hard limit for every method with cameras, GFLOPs per step the second axis. Decision time per step is equal for learned methods and detect-then-simulate (1 H200 + 16 CPU threads, solver included). All methods share the solver. Learned baselines get the same episodes, rollout labels and 100M limit.

**Models.** WarehouseVisionDM-S/M/L at 30/60/100M in total, and an open 7–8B Qwen-VL model without fine-tuning.

## Paper Outline (ICML 2027: 8 pages + Impact Statement + AI Disclosure + references + appendix)

Concurrent ICML submissions with shared authors count as prior work, so 07 and 08 are cited.

1.  **Introduction** (1.2 p). Opens with the question. \[AUTHOR VOICE: a standard solver cannot reason over modalities it does not read.\] Problem measurement before the method: the telemetry-only solver loses \[X\]% throughput under events, and detect-then-replan recovers part of it at a high camera cost (Fig. 2). Idea, formula, contributions, Fig. 1.
2.  **Fleet Control with Events the Solver Cannot See** (0.9 p). Setup, event table, strategy interface, cost curves, objective, metrics. Fig. 2.
3.  **What Does the Decision Need?** (0.8 p). Statements 1 and 2 and the controlled settings. Fig. 3.
4.  **WarehouseVisionDM** (1.5 p). Belief model, cost curves from the solver, Bayes choice, views by value of information, Statement 3, condensed Algorithm 1. Fig. 4.
5.  **Experiments** (2.5 p). 5.1 Setup. 5.2 Main result (Fig. 5, Table 1). 5.3 Where it beats detect-then-replan and the end-to-end model (Fig. 6, Table 3). 5.4 Ablations and transfer (Table 2, Fig. 7). 5.5 Cost.
6.  **Related Work** (0.5 p). Six groups, full table in Appendix A.
7.  **Conclusion** (0.3 p) with a **Limitations** subsection: simulated events and render, event rates set by us, one solver family, a simulator oracle, affine costs as the basis of the design, no real fleet. \[AUTHOR VOICE\].

Impact Statement: camera monitoring of workers and automation of warehouse labour. AI Disclosure: the VLM baseline, the templated text, and AI help with code and writing, reproducibly.

**Figures (7 in main text, 5 of them result plots).**

- **Fig. 1 (p. 1–2), overview.** A map with a spill and a walking person, the beliefs of two segments, the views the model buys, the strategy it sends, and an inset of throughput vs. views per step. Caption: **A small decision model above an unchanged fleet solver keeps a belief about every aisle, prices strategies with the solver’s own cost curves, and buys a camera view only where it can change the decision.**
- **Fig. 2 (p. 2–3), results.** (a) Throughput lost by the telemetry-only solver per event type. (b) Headroom recovered by detect-then-replan vs. views per step. (c) WAIT and CLOSE cost curves from solver rollouts at low and high traffic, with the threshold D\*. Caption: **A telemetry-only solver loses most on events with no telemetry signature, watching more cameras recovers it slowly, and the right threshold moves with traffic.**
- **Fig. 3 (p. 3–4), results.** (a) Regret of a fixed class-to-action rule against the Bayes wait-or-close choice. (b) Patrol view frequencies against the square-root rule and round-robin. Caption: **In settings with known answers, the controller follows the Bayes threshold and the square-root viewing rule.**
- **Fig. 4 (p. 4), 5 boxes.** Segment tokens and bought views, belief model, cost-curve model fed by the solver’s plans, Bayes choice with the joint check, solver, with a loop from value of information back to the cameras. Caption: **The model keeps a belief per segment, prices strategies with cost curves learned from the solver, and buys views where they can change the decision.**
- **Fig. 5 (p. 6), main result.** Throughput retained vs. views per step (1–16, log scale) and vs. GFLOPs, two maps. Caption: **At every camera budget the decision model keeps more throughput than detect-then-replan, most of all when the budget is tight.**
- **Fig. 6 (p. 6–7), results.** Gain over the calibrated pipeline and over the end-to-end model by single-frame ambiguity × visibility, and response latency by event type. Caption: **The gain over detect-then-replan comes from events that one frame cannot disambiguate.** A measured fact replaces it if H1 fails.
- **Fig. 7 (p. 7), results.** Throughput retained on the held-out map, combinations and renderer, and requested vs. achieved safety budgets. Caption: **The model transfers to a new map and renderer and keeps the safety budget it is given.**

**Tables (3 in main text).**

- **Table 1 (13 × 8).** Rows: telemetry-only solver, telemetry rules, detect-then-replan, detect-then-simulate, replan trigger, view gate, 7–8B VLM, calibrated pipeline, end-to-end decision transformer, ours with telemetry only, ours, ours with privileged events, all cameras. Columns: TR on two maps, HC, exposure, wrong interventions, views, GFLOPs, decision time.
- **Table 2 (11 × 5).** Full model and 10 ablations (experiments file, section 7) × TR, HC, exposure, views, wrong interventions.
- **Table 3 (6 × 6).** Event types × TR lost by the telemetry-only solver, the calibrated pipeline and ours, response latency, wrong interventions, views spent.

## Appendix Plan (25.5 pages, 13 tables, 16 in the whole paper)

- **A.** Positioning and the full related-work table (2 p, Table A1).
- **B.** Simulator, event layer, rates, cameras, renderer, throughput (3 p, Tables B1–B2).
- **C.** Proofs of Statements 1–3, views covering several segments, non-affine costs (2.5 p).
- **D.** Belief model, cost-curve model, decision-focused term, VOI sampling, Algorithm 2 in full (3.5 p, Tables D1–D2).
- **E.** Baselines: rule tables, detector, detect-then-simulate, the end-to-end decision transformer, VLM prompts (2.5 p, Table E1).
- **F.** Full results per map and event type (3 p, Tables F1–F3).
- **G.** Budgets: views, safety, λ sweep, model sizes (2 p, Table G1).
- **H.** Transfer: held-out map, combinations, renderer, Isaac Sim, LSMART (2.5 p, Table H1).
- **I.** Language: directives, floor notes, ablation (1.5 p, Table I1).
- **J.** Compute (1 p, Table J1).
- **K.** Three qualitative episodes and one failure (2 p).

## Reference Papers (same venue)

- **Sea², ICML 2026** ([arXiv HTML](https://arxiv.org/html/2602.23806), from the VLDM kit). A VLM learns camera poses for frozen perception. 7 figures and 4 tables (not re-checked), with Random, Heuristic and Shortest Path (oracle) rows in the main table. **We take** those rows (our round-robin, rule and privileged rows) and a reward-weight sensitivity plot. **We differ** by fleet control through a solver, ≤ 100M instead of 2B, and curves for the main result (F4).
- **URS, ICML 2026** (Zhou et al., [arXiv HTML](https://arxiv.org/html/2509.23413), from the LogisticsDM kit). One routing model for 110 VRP variants, 4 figures and 8 main-text tables, limitations in the conclusion on p. 9. **We take** that placement and time next to quality. **We differ** by keeping the solver, with 3 tables and 5 result plots.

## References

Links are given inline. Named without a link, not verified in this pass: PIBT (Okumura et al.), plan execution with an Action Dependency Graph (Hönig et al., 2019), Decision Transformer (Chen et al., NeurIPS 2021), CDT (Liu et al., ICML 2023), ESPER (Paster et al., “You Can’t Count on Luck”, NeurIPS 2022), QDT (Yamagata et al., ICML 2023), DAgger (Ross et al., 2011), Smart “Predict, then Optimize” (Elmachtoub and Grigas, Management Science 2022), decision-focused learning survey (Mandi et al., JAIR 2024), information value theory (Howard, IEEE Transactions on Systems Science and Cybernetics, 1966), the square-root rule of periodic inspection. \[TODO: full bibliographic entries.\]
