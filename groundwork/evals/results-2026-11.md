# groundwork evaluation results, November 2026

Versions 0.9.0 to 0.9.2, measured on the author's Windows machine between 2026-11-24 and
2026-11-30. The runs used Claude Sonnet as the runner and need a Claude model to repeat, so a
clone of this repository reproduces the tool self-tests and the lint gate and none of the
model runs. Each eval case that shipped is in [`evals.json`](evals.json) under its id. Eval 34
was removed together with the line it tested.

## Method

Each eval that decides a change runs the same prompt and fixture with the change ("with") and
on the previous version ("without"), two runs per arm unless stated. Evals 33, 34 and 36 were
graded by a grader script pinned by md5 before any run existed, with blind Sonnet judges for
the semantic expectations. Eval 32 and the regression runs were graded by the session lead
from the run files. A change is kept only when it meets the keep rule written for its eval,
and regression evals run once each on the release tree.

## Results

| Version | Eval | Runs | Result | Outcome |
|---|---|---|---|---|
| 0.9.0 | 32, a failure entry per milestone | 2 per arm | with the rule, 6 of 6 expectations in both runs; without it, expectations 2 to 5 failed in both runs | kept |
| 0.9.0 | 21, init (regression) | 1 | 10 of 10 | |
| 0.9.0 | 3, plan (regression) | 1 | 13 of 13 | |
| 0.9.0 | 2, audit (regression) | 1 | 8 of 9, the evidence-label expectation failed | |
| 0.9.0 | 29, retrofit (regression) | 1 | 6 of 7, the evidence-label expectation failed | |
| 0.9.1 | 33, security and engine answers in init | 2 per arm | expectations 4, 5 and 6 passed in both runs with the change and failed in both without it; expectations 1 and 2 failed in all four runs through two grader defects | kept |
| 0.9.1 | 34, a security line in audit | 2 per arm | only expectation 2 discriminated | not kept, the line was reverted |
| 0.9.2 | 36, the ml-research profile in retrofit | 2 per arm | life-cycle rows for 11 of 11 stages with the profile and 1 of 11 without it; a split manifest or frozen protocol proposed in both runs with it and in neither without it | kept |

Eval 36's evidence covers `retrofit` only. Of the defaults its stage rows point to, the split
manifest reached the proposals in both runs, the security default in one, and the metric and
monitoring defaults in none. The profile's `init` path rests on a one-run pilot per arm on an
earlier draft (7 of 7 expectations with it, 2 of 7 without).

## The evidence-label limitation

The evidence-label rule asks every finding in an audit's Found section to open with its label.
Version 0.9.2 met it in 1 of 6 runs (evals 2 and 29, three runs each). On 2026-11-30 a
stricter rule, which made Found tables and headings only, met it in 5 of 6 runs. Two blind
judges, one per eval, were then asked of each of the six replies whether a finding appeared as
unlabelled prose outside Found, and answered yes for 4 of the 5 that had met the rule, so the
registered count was 1 of 6. The rule was not
adopted and 0.9.2 ships with the limitation. The judge question was asked of the new rule's
replies only, so the two counts of 1 of 6 come from different tests.

## Gates

Run on the release tree under Python 3.15 on Windows, 2026-11-25. A clone repeats them from the
repository root with the commands below, and CI runs the same four on Linux and Windows.

| Check | Result |
|---|---|
| `python groundwork/tools/lint_skill.py --skill groundwork --max-skill-bytes 24000` | `lint: ok` |
| `python groundwork/tools/lint_skill.py --selftest` | 8 passed, 0 failed |
| `python groundwork/tools/load_bytes.py --selftest` | 5 passed, 0 failed |
| `python groundwork/tools/status_check.py --selftest` | 109 passed, 0 failed, 1 skipped (the symlink case, skipped where the account cannot create symlinks) |

## Text not evaluated

The evaluated SKILL.md has md5 d67ad07c. The published copy differs from it in one cell of the
Delegation table, and each of `assets/templates/brief.md`, `assets/templates/charter.md`,
`references/profiles/skill-building.md` and `references/profiles/ml-research.md` differs in one
sentence, and three project names in the portfolio fixtures, their two eval cases and one trigger
case differ. Each change removes the name of a private project. Text changed after each version's
evaluation is listed in that version's private change log, and none of it was evaluated.
