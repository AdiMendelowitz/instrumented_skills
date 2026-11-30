# Profile: skill-building

status: provisional (one governed project; see Evidence)

## Applies to

Projects that build, evaluate and publish an LLM skill, prompt package or agent tool, where the claim is a measured effect. Examples: a cost-reduction skill evaluated against a no-skill arm; a review skill published with its eval table.

## Tier hints

- Exposure scores high once the result is to be published; say so at intake rather than waiting for the ratchet. (BRIEF.md:13, BRIEF.md:25)
- Coordination is low for a solo owner with AI executors, but each delegated executor is still a D row in RAID. (BRIEF.md:25, RAID.md:68, RAID.md:69)

## Milestone defaults

Propose in this order; each line is the milestone and its done-when test.

1. Baseline: the unmodified arms measured on the dev set; done when the baseline file exists and BRIEF cites it. (PLAN.md:42, BRIEF.md:48)
2. Pilot, then freeze: pilot runs give the inputs for power and run budget; done when the pre-registration is frozen with md5s. Do not freeze before the pilot measures. (PLAN.md:125, PLAN.md:126, DECISIONS.md:341, DECISIONS.md:342)
3. Pre-registered verdict: done when the verdict file exists, whatever the verdict; FAIL is a result, not a status. (BRIEF.md:46, PLAN.md:61, DECISIONS.md:136)
4. Publish by reproduction: a tagged release whose scripts, rerun from a fresh clone, reproduce every published number except those labelled external. (PLAN.md:79, DECISIONS.md:380)

Rules that go with them: the held-out set is touched once, in the final batch, and all iteration uses the dev set (RAID.md:60, PLAN.md:60); a decision rule applies only if approved before the first result it governs is read (PLAN.md:202, PLAN.md:203); steps only the owner can perform (launches, publish steps) are named as wait days inside the estimate (PLAN.md:37, PLAN.md:87).

## Risk and assumption seeds

Offer at the pre-mortem as candidates; the owner keeps or drops each.

- Rate card or pricing table expires, or lacks a model the runs use. (RAID.md:53, RAID.md:61, RAID.md:72)
- Tool, model or package version drifts during the evaluation. (RAID.md:54, RAID.md:57, DECISIONS.md:178)
- Skills synced from the account or bundled with the tool contaminate an arm under test. (RAID.md:51, DECISIONS.md:205, DECISIONS.md:218)
- Credentials appear in run logs or published artefacts. (RAID.md:56, RAID.md:65, DECISIONS.md:245)
- Private material reaches the public repo or post. (RAID.md:50, DECISIONS.md:419)
- The agent that runs the tasks also writes or grades the checks. (RAID.md:59, RAID.md:70, DECISIONS.md:367)
- Overfitting to the evaluation tasks, or task selection that favours the skill. (RAID.md:60, RAID.md:62)

## Estimate basis

- Reference class: session cadence. Estimates derive sessions per milestone from the owner's measured cadence (sessions per calendar day), with rework sessions and a voided-batch allowance added for M and P. (PLAN.md:37)
- Measured ratios on the governed project: 0.56 and 0.8, both milestones early against that basis. A new project with no history starts at uplift 1.0 and treats these as a hint only. (PLAN.md:70, PLAN.md:88)
- A requested earlier date is not evidence about duration; dates move only where the derivation moves them. (DECISIONS.md:149, PLAN.md:17)

## Done-when patterns

- Every frozen artefact is md5-pinned in the pre-registration and read back equal before the milestone is verified. (PLAN.md:43, PLAN.md:55, DECISIONS.md:341)
- The Verified field cites the verdict file md5, the analysis script md5 and a second agent's recomputation of the verdicts. (PLAN.md:55, PLAN.md:73)
- Every check ships with a pass fixture and a fail fixture, proved by two exit codes; a check that cannot fail is returned. (RAID.md:59, PLAN.md:124)
- Every run record passes an integrity gate (version assert, no flags, credential check) before it counts. (PLAN.md:73, RAID.md:56, RAID.md:57)
- A scrub record (term-list md5, original and published md5 per redacted file) is saved before publication. (PLAN.md:79, RAID.md:50)

## Recurring decision topics

Expect an ADR on each: pinned evaluation environment; credential handling for runs; who launches live runs and with which permissions; pricing verification before priced runs; freeze and change control of pinned artefacts; independent authorship of checks; the publication package and its result labels. (DECISIONS.md:178, :245, :272, :97, :341, :367, :380)

## Evidence

One project, a skill governed by groundwork from 2026-10-18 at T2 (8 change records, 25 ADRs). Line references are to its `notes/project/{BRIEF,PLAN,RAID,DECISIONS}.md` in the copies with md5 26c05b98, 2c693788, 57f33004 and f0aa1e42 (2026-11-14); later edits to those files move the lines. The records are private, so a public copy keeps the item list and cites them as "governed project records (private)". Items the kernel already states were dropped. Extracted by a Sonnet agent with grep-taken line numbers; 10 anchors spot-checked by the lead against the source lines.

## Eval

Eval 21 `uc1-skill-building-profile`, 2026-11-14, two Sonnet runs per arm, one blind Haiku grader, turn-1 expectations checked by the lead from the replies and manifests. Kernel 5/10 and 4/10; profile 9/10 and 9/10. Expectations 6, 7, 8 and 9 (publish by reproduction, held-out set, risk seeds, md5 pins) pass in both profile runs and fail in both kernel runs. Expectation 4 (pilot as its own milestone before the freeze) fails in all four runs: the profile puts pilot and freeze in one milestone, pilot first. The expectations were written from this file's own items, so the result shows the defaults transfer into a new project's files, not that the project goes better. A tier-scoring hint on irreversibility was removed after one profile run scored T2 where both kernel runs scored T3; one re-run of turn 1 without it scored T3.
