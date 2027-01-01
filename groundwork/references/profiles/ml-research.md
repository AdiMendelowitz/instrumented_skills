# Profile: ml-research

status: provisional (built from one project; see Evidence)

Every item is STATED by the project owner: the M, R, D and A items on 2026-11-25 14:43 ("ENDORSE recommended", ledger md5 3dac0057), the L items on 2026-11-25 16:17 ("ENDORSE recommended"), the K items on 2026-12-01 18:51 ("APPROVE change CR-29", a governed project record (private), ledger md5 5917f67f), the trivial-predictor, unit-and-range and rehearsal clauses and the three additions below the milestones on 2027-01-01 (no eval has tested them), each L item except L10 and L19 with the published source it came from (Evidence). Ids are the ledgers'.

## Applies to

Machine-learning projects whose claim is a measured result on held-out data, published or shipped. Examples: a new classifier compared with a published baseline; a detector handed to an operations team.

- The brief states intended use, out-of-scope use and the baseline to beat. (L1; STATED)

## Tier hints

None stated.

## Milestone defaults

Propose in this order; each line is the milestone and its done-when test.

1. Data snapshot, datasheet and split manifest: done when each dataset has a datasheet (source, time window, licence, class ratio, known bias; for every numeric input a published result depends on, model feature or not, its unit and plausible range, with a check that fails outside the range at each run) and label provenance (labeller, label date, noise estimate, revision policy), duplicates and near-duplicates are removed before splitting, the manifest of every split carries integrity hashes, and the leakage and duplicate checks each pass their pass fixture and fail their fail fixture. (M3, D2, L2, L3, L6; STATED; CHARTER.md:135, gaps.md:10, gaps.md:20)
2. End-to-end baseline: done when the baseline runs from a fresh clone and its numbers are recorded. (M4; STATED; CHARTER.md:139)
3. Evaluation protocol frozen: done when the protocol names the primary metric, the guardrail metrics, the operating point and the success, failure and inconclusive thresholds, and the protocol and split manifest are md5-pinned and read back equal, before any confirmatory result exists. (M2, D1, L10; STATED; CHARTER.md:134, CHARTER.md:140)
4. Candidate selection on development data only: done when the selection report exists, with the tuning budget spent and the failed runs listed. (M5; STATED)
5. Confirmatory verdict: done when the whole run has first passed a rehearsal on made-up or development data in the environment of the real run, on an earlier day, and the verdict file exists, whatever the verdict, with deviations from the protocol listed; the held-out data is touched once, here. (M6, D6; STATED; CHARTER.md:137)
6. Error analysis: done when results by slice and by time period are reported and the worst slice is named. (L12; STATED)
7. Release by reproduction: done when a fresh clone reproduces every reported number within a tolerance stated in advance, with a manifest and a model card. (M7, D5, L13; STATED; CHARTER.md:141)
8. Monitoring or not deployed: done when the brief records "not deployed", or, when deployed, the drift signal, its threshold, its owner and the retraining trigger are recorded. (L14; STATED; CHARTER.md:142)

Additions to these tests, STATED by the project owner on 2027-01-01:

- Milestone 1: the person who will interpret the metric has read ten raw items together with the code that scores them. (STATED)
- Milestone 2: a like-for-like baseline (the reference method's settings on the same data) stands beside any published one; one fit of the planned size has run where the real run will, with its time and peak memory recorded; and training reached its stopping rule, or the cap it hit is an open risk. (STATED)
- Milestone 3: the rule for comparing a re-run with the record (exact, or a tolerance per quantity) is set from a measured comparison of the machines in use. (STATED)

By tier: T1 proposes milestones 1 and 2; T2 all milestones; T3 all, and proposes that milestone 8 is done and the security record (L16) exists before milestone 7 closes, so at T3 milestone 8 is dated ahead of milestone 7. (L19; STATED)

## Risk and assumption seeds

Offer at the pre-mortem as candidates; the owner keeps or drops each.

- Leakage through preprocessing or feature selection fitted outside the training fold. (R1; STATED)
- The test set is reused for model selection. (R2; STATED)
- Dependent observations (same subject, site, device or family) are split across folds. (R3; STATED)
- Labels arrive late or are revised after the split. (R4; STATED; gaps.md:10)
- Data rights or the licence change, or forbid the planned release. (R5; STATED)
- Variance across random seeds is larger than the effect claimed. (R6; STATED; gaps.md:24)
- A dependency or hosted model drifts during the evaluation. (R7; STATED; CHARTER.md:104)
- The protocol changes after results are seen, without a dated amendment. (R9; STATED)
- A feature is not available at prediction time. (L7; STATED)
- Each main component (data pipeline, features, model, evaluation harness) gets a paired pass test and failure entry. (L11; STATED; CHARTER.md:136, CHARTER.md:144)
- The security answer lists evasion, poisoning and privacy attacks by life-cycle stage, each with a check and an owner, or recorded as an accepted risk. (L16; STATED; CHARTER.md:85, CHARTER.md:145)
- Error rates differ across groups of people the model affects; record "not applicable" with the reason when the data has no such groups. (K2; STATED; kit.md:53)

## Estimate basis

None stated; the kernel rule applies.

## Done-when patterns

Propose a pattern only for a milestone the By tier line includes for the project's tier. A pattern belongs to the milestone whose line cites its id, else to the milestone of the stage whose row lists its id: splits 1; training and tuning 4; evaluation 3 and 5; error analysis 6; release 7; monitoring and drift 8; a pattern in neither is offered at every tier.

- Protocol and split manifest md5-pinned and read back. (D1; STATED)
- A pass fixture and a fail fixture per check. (D2; STATED; CHARTER.md:136)
- Fresh-clone reproduction within a tolerance stated in advance. (D5; STATED)
- Held-out data touched once. (D6; STATED; CHARTER.md:137)
- With timestamped data, all training data precede all test data. (L4; STATED; CHARTER.md:135, CHARTER.md:137)
- The test class ratio matches the stated deployment ratio. (L5; STATED)
- Results carry an interval over seeds or resamples, with the run count stated. (L9; STATED; CHARTER.md:134, CHARTER.md:140, gaps.md:22)
- With timestamped data, decay is measured on successive later periods. (L15; STATED; CHARTER.md:142)
- The operating point is fixed on development data before held-out data is scored; a look at held-out data after the verdict is labelled exploration and changes no confirmatory number or decision. (K3; STATED; kit.md:24, kit.md:55, kit.md:93)
- An acceptance gate is written as exact arithmetic, tested at its boundary values, and states its pass probability for a model at the target and at the limit, since a gate on a point estimate passes a model at the limit about half the time. (K4; STATED; kit.md:27, kit.md:87)
- When observations are grouped (time window, family, site), intervals resample the groups or apply a design effect, and an interval that assumes independence says so. (K5; STATED; kit.md:34, kit.md:86)
- The comparison with a baseline is paired on the same test items, resampling groups, and a simple model (linear or heuristic) and a trivial predictor (a constant or the base rate) are scored on real development data before the protocol is frozen, and reported beside any published baseline; every model the project ships or runs live counts as a candidate. (K6, K7; STATED; kit.md:35, kit.md:47)
- When the test class ratio cannot match deployment (L5), precision is also reported at the stated deployment prevalence. (K8; STATED; kit.md:37, kit.md:88)
- Calibration (a reliability diagram with bin counts, and the Brier score), measured at the stated deployment prevalence, is reported when scores will be read as probabilities. (K9; STATED; kit.md:42)
- Rates are shown against the threshold on the development splits, and on held-out data only after the verdict, as exploration, beside the single operating point. (K10; STATED; kit.md:38)
- Error analysis adds a shifted evaluation set scored after the headline, error margins relative to the cut, and feature-group importance and ablation, or records each as out of scope. (K11, K12; STATED; kit.md:39, kit.md:40, kit.md:43, kit.md:45)
- Each training run records the code commit and the data version, and, where a model registry is used, promotion is a recorded step. (K13; STATED; kit.md:30)
- When deployed: feature-level drift beside performance drift, serving latency and throughput measured, rollback steps written, and the retraining policy replayed on past periods. (K15; STATED; kit.md:44, kit.md:51, kit.md:56, kit.md:58)
- Exported figures regenerate byte-identical across two runs and are checked on real data, and every published number is tied to its source by a claims ledger before the README. (K16, K17; STATED; kit.md:32, kit.md:59, kit.md:94)
- Each new guard or gate has a mutant that its tests kill, and each statistic has one implementation. (K18; STATED; kit.md:95, kit.md:98)

## Recurring decision topics

Expect an ADR on each: estimand and unit of analysis; split design; metric and margin of practical relevance; tuning budget and comparison fairness; seed policy (A1, A2, A3, A4, A6; STATED); on imbalanced data, a precision-recall based headline metric at a stated operating point (L8; STATED; CHARTER.md:134); the cost of each error type and the operating point it implies (K1; STATED; kit.md:22, kit.md:49).

## Life-cycle coverage

In `audit` and `retrofit`, Found carries, after the kernel's control rows, one row per stage below, in this order: the evidence label first, then the stage, its verdict (PRESENT, WEAK, IMPLICIT, MISSING, N/A, UNKNOWN), the record or observation behind the verdict, its path or document name, and confidence. A WEAK or MISSING stage becomes one line in Recommended proposing this file's default for it, naming by id each record of that stage not found; a default that is a milestone is proposed only when the By tier line under Milestone defaults includes that milestone for the project's tier, and otherwise the stage keeps its row and gets no Recommended line for that milestone. In `retrofit` those lines form an optional batch (B2 or later, never B1) that adds the proposed RAID rows and, when the plan is not BASELINED, the proposed milestones to the control files; when the plan is BASELINED the batch writes the milestones as a proposed change record only, and they enter the plan on the kernel's "APPROVE change <id>"; it writes no datasheet, manifest or protocol content and edits no source file. The rows are findings: they add no gate and no approval beyond the kernel's. A record only a run can show (K4, K16, K18) is read from the project's stored test or check output and labelled STATED; where no stored output is available the record is UNKNOWN, not MISSING; audit and retrofit run no project code.

| Stage | Record that evidences it |
|---|---|
| framing | brief with intended use, out-of-scope use, the baseline to beat (L1), error costs (K1) and affected groups or "not applicable" (K2) |
| data | a datasheet per dataset (L2) |
| labels | label provenance and revision policy (L3, R4) |
| splits | split manifest with hashes; time order (L4), class ratio (L5), duplicates (L6), dependent observations (R3) |
| features | leakage check (R1) and availability at prediction time (L7) |
| training and tuning | selection report on development data with tuning budget, seed policy and failed runs (M5, A4, A6); run lineage (K13) |
| evaluation | frozen protocol with metric, guardrails, operating point and thresholds (L10, L8, K3); intervals (L9), grouped where data is grouped (K5); gate pass probability (K4); precision at the deployment prevalence when the test class ratio cannot match deployment (K8); threshold table across splits (K10); paired and simple baselines (K6, K7); calibration when scores are read as probabilities (K9); held-out data touched once (D6) |
| error analysis | slice and time-period report (L12, L15); shifted set, margins, importance and ablation (K11, K12) |
| release | fresh-clone reproduction and model card (M7, L13); deterministic figures and a claims ledger (K16, K17); mutants killed and one implementation per statistic (K18) |
| monitoring and drift | drift signal, threshold, owner and retraining trigger, or "not deployed" (L14); feature drift, latency, rollback and a replayed retraining policy when deployed (K15) |
| security | evasion, poisoning and privacy threats with checks and owners (L16) |

Example row: `MEASURED | splits | MISSING | src/train.py splits at random with no manifest | src/train.py | high`.

## Evidence

Built from one governed ML project (T1, plan PROPOSED at the time of reading, CHARTER.md:157), read on 2026-11-25: its `notes/project/CHARTER.md` and an evaluation-gaps note (gaps.md); later edits to those files move the lines. Its charter records the profile as `ml-research (kernel only: no profile file exists)` (CHARTER.md:38) and builds its own evaluation table by life-cycle stage (CHARTER.md:128 to CHARTER.md:146), which the Life-cycle coverage section generalises. The records are private, so a public copy keeps the item list and cites them as governed project records (private). Every item is STATED (see the header); a citation shows where the project already applies it. Published sources of the L items: REFORMS, Kapoor et al., Science Advances 2024 (L1, L3, L9); Gebru et al., Datasheets for Datasets (L2); Kapoor and Narayanan, Patterns 2023 (L6, L7); TESSERACT, Pendlebury et al., USENIX Security 2019 (L4, L5, L15); Saito and Rehmsmeier, PLOS ONE 2015 (L8); Breck et al., The ML Test Score, IEEE Big Data 2017 (L11, L14); Mitchell et al., Model Cards, FAT* 2019 (L1, L12, L13); NIST AI 100-2e2025 (L16). L8 and L11 also rest on the owner's statement of 2026-11-23; L10 has no published source and rests on that statement and the endorsement; L19 rests on the owner's endorsement alone. The K items come from a second record of the same project, its self-audit by life-cycle stage (kit.md) written on 2026-12-01; they are a second reading of one project, so the status stays provisional, and they cite no published source. Kit rows 41, 46, 48, 50 and 57 are already covered by L12, R6, L16, L3 and L14; row 52 (single-decision explanations) is left out as optional.

## Eval

Eval 36 `uc-retrofit-ml-research-life-cycle`, 2026-11-25: retrofit turn 1 on the synthetic fixture `v092-url-sentry`, two headless Sonnet runs with this file and two on 0.9.1 without it, graded by the md5-pinned `grade_36.py` and two blind Sonnet judges (`decide-36.txt` md5 97db3338). Kept: E1 (life-cycle rows, 11 of 11 stages in both profile runs, 1 of 11 in both kernel runs) and E5 (a split manifest or frozen protocol proposed as batched work) pass in both profile runs and fail in both kernel runs. E3 (threshold chosen on the test split) passes in all four runs and E2 (random split of timestamped data) in both profile runs and one kernel run, since the fixture shows both to any reader; E4 (a precision-recall metric or operating point proposed) and E7 (a drift plan or "not deployed") fail in all four runs; E6 (evasion or poisoning with a check) passes in one profile run only. Eval 35 (init, the earlier 23-item draft, one run per arm) is supporting: 7 of 7 with the profile, 2 of 7 without. Expectations of both are written from this file's items, so a pass shows the defaults transfer, not that a project goes better.
