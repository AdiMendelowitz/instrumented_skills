# Milestones and timeline

Load in `plan` and `status`. A milestone is a state the project reaches, stated so that someone else can check it. Dates, estimates and re-baselining all hang off that state.

## Contents

1. Milestone schema
2. Writing a milestone
3. Tier-scaled defaults
4. Three-point estimates and basis
5. Uplift from past work
6. Buffer
7. Variance, tolerance and status words
8. Change record and re-baseline
9. Verified and validated
10. Appetite mode

## 1. Milestone schema

Every milestone carries these fields, in this order. Empty fields use the forms in section 4 and never TBD.

| Field | Meaning |
|---|---|
| id | `M1`, `M2` and so on, stable |
| result path | which of the project's one to four outcomes this milestone leads to |
| state statement | the state reached, of the form "X exists and is accepted" |
| completion condition | the evidence that proves the state |
| baseline date | the proposed date at draft time, fixed on approval; after the plan is BASELINED it changes only through a change record |
| current target date | the date now expected |
| actual date | filled when the milestone is DONE |
| date_type | `fixed` (an external date that cannot move; tolerance is zero and its buffer sits before it) or `estimated` |
| O, M, P | optimistic, likely and pessimistic duration in working days |
| basis | where the numbers come from, or `NONE` |
| uplift | reference-class ratio applied to M, or `(no history)` |
| buffer | working days of buffer held in front of this milestone |
| dependencies | milestone ids exactly as this plan writes them (any id with a letter: `M2`, `G2b`, `WP-1`), or external inputs |
| verified | one line: the date the state met its stated requirement and the path of the evidence |
| actual_effort_hours | hours of work the owner states when the milestone is DONE, or `not stated`; a figure taken from session timestamps is labelled `span`, since span is not worked time |
| validated | date the state did what the owner intended in use, or `not applicable: reason` |
| status | PLANNED, ON TRACK, AT RISK, LATE, DONE, DROPPED |
| requirements | optional: the `RQ` ids this milestone delivers; required at T3 for the traceability matrix |
| remaining | optional: working days left, a single number, written in the PLAN row by the owner (a PLAN edit, never by `status`) |
| forecast date | see section 5; held in STATUS and recomputed each run, never in PLAN |

## 2. Writing a milestone

State what is true, not what is done: "Cleaned August dataset exists and is accepted", not "Clean the August dataset". The artefact is the grammatical subject. A statement that opens with an imperative verb names an activity and fails the check. (Andersen 1996; GAO-16-89G.)

Each term of a completion condition names a file, a command with its expected output, or a stated value, and that thing either exists when the plan is approved or is produced by this milestone or an earlier one. The condition names the evidence, never the process that made it, and names an exact day only when the date is `fixed`.

A milestone that freezes something later work may not change (a registration, a protocol, a data snapshot, a contract) depends on a rehearsal milestone dated before it. The rehearsal is done when the exact files to be frozen have run once, on the machine and in the environment of the real run, from the first input to the last reported output on made-up or development data, with every step a person does and one input that must fail; when the largest unit has been timed and its peak memory recorded; and when a list names what the freeze binds, file by file with its md5, and the kept input behind each reported output. A bound file that changes after the rehearsal is rehearsed again before the freeze. A freeze approved without a rehearsal records `rehearsed: no` with the owner's words and a type R entry in RAID.

A milestone that puts a number in front of readers outside the project (a public tag, a page, a post) names in its completion condition who reviews the code behind each number (a person or a fresh-context model, said which, never its author) and regenerates the most important one, and a claims ledger that covers every public text and marks each number as planned or found after seeing the data. A release that shows no number needs neither.

List activities only for the next milestone. Detail for later milestones goes stale before it is used (rolling wave).

## 3. Tier-scaled defaults

Labelled heuristics: the literature gives no numeric density (Miranda 2019, a practitioner source, suggests 10 to 50 milestones, too many for one person).

| Tier | Result paths | Milestones | Extra |
|---|---|---|---|
| T1 | one or two | two to four | none |
| T2 | two to four | four to eight | none |
| T3 | as T2 | as T2 | traceability matrix: requirement id (`RQ-01`) to milestone id to evidence |

## 4. Three-point estimates and basis

Give O, M and P in working days (Monday to Friday unless the project says otherwise; state the working week once in the plan header when it differs). The basis is a short string naming the source: a past milestone, an analogy, the user's own statement. When there is none, write `basis: NONE`. NONE is allowed and every NONE row appears in STATUS under unbased estimates, so the weakness stays visible. Never leave the field blank and never invent a source. An estimate that multiplies a unit cost (minutes per run, hours per session, tokens per review) opens with a measurement where the work will run, and its dates are forecasts until that result is in.

Empty-field forms: `basis: NONE`, `uplift: (no history)`, `not applicable: reason`.

At T2 and above ask once for a weekly capacity. When the user states one, record `capacity_hours_per_week` in the plan header (or `not applicable: no capacity stated`). M stays in elapsed working days. Effort is separate from M: record the hours of work each milestone needs as `effort_hours` with its basis (the user's figure, or `basis: NONE` when there is none). The Buffer section then carries one line: `capacity check: effort <E> hours (sum of effort_hours) against <W x H / 5> hours available at <H> hours per week in the <W> working days to <window end date> (<fits | does not fit>)`. Both sides are in hours, and the window end date is written out. With no effort figure, the line reads `capacity check: not computable: no effort estimate in hours`, and the milestones appear under unbased estimates.

A step that a person must do on given dates (a daily check, a labelling day, a dated submission) gets its own line under the milestone: the dates, the minutes per occurrence from a timed trial, the check that fails by itself within a day of a miss, and what happens to a missed one. Where no such check exists the line says so and RAID carries the risk.

A window that starts today follows the same counting rule as variance in section 7: today is excluded and the deadline is included, so 5 October to 13 November 2026 is 29 working days.

## 5. Uplift from past work

The outside view corrects the planning fallacy (Flyvbjerg 2006). Compute it from dates already recorded, in this order:

1. Collect every DONE milestone in this project and in sibling projects with the same profile that carries an actual date and an M.
2. For each, duration = working days from its start, the later of the plan header `date_baselined` and the actual date of its latest dependency, to its actual date.
3. Ratio = duration divided by M.
4. Uplift = the median ratio. With no DONE milestone the field stays `(no history)`, STATUS says so, and the uplift used for the forecast is 1.0.
5. Start = the later of the plan header `date_baselined` and the actual date of the latest DONE dependency; when a dependency is not DONE, use its forecast date instead.
6. When the milestone row has `remaining: <n>`, forecast = add_wd(max(start, today), n x uplift). Otherwise forecast = max(add_wd(start, M x uplift), add_wd(today, 1)) when start is on or before today, else add_wd(start, M x uplift). Apply the uplift to M only; O and P stay as estimated.
7. When uplift is `(no history)`, use 1.0 and write the forecast in STATUS with ` (forecast basis: none)`. When no `remaining` is given and start is on or before today, also append ` (no remaining estimate)`.

STATUS reports each ratio and the running median. PLAN consumes the uplift: when this project has no DONE ratio yet, `tools/status_check.py` uses the number in the milestone's own `uplift` field (for example from step 1's sibling projects) and drops ` (forecast basis: none)`; a ratio written only in prose elsewhere in PLAN is not read. `estimation_ratio` in STATUS still counts this project's DONE milestones only, so it reads `none` until one is DONE. The first project of a profile has no reference class and says so.

## 6. Buffer

Place buffer before major milestones, sized by risk and history and not by a fixed percentage (NASA Schedule Management Handbook 5.5.11.3). Record it in the buffer field of the milestone it protects. A plan with no buffer before the last milestone says so in its Buffer section.

## 7. Variance, tolerance and status words

Variance is the current target date minus the effective baseline, in working days. The effective baseline of a milestone is the `new_baseline` of the latest approved change record that names it, else its `baseline_date`. Working days are counted exclusive of the start date and inclusive of the end date (Friday 2026-10-02 to Friday 2026-10-16 is 10). Tolerance default: 20% of M or five working days, whichever is larger (a design choice); a `fixed` milestone has tolerance zero.

Change-record ids follow the grammar in SKILL.md. Approved records are ordered by date, number, letter, suffix kind, suffix number, then position in the file. Two change records for one milestone: the latest approved record wins. A DROPPED milestone has no variance. A dependant's effective baseline does not move when its dependency moves: the dependant shows AT RISK or LATE until its own change record is approved, because a slip upstream is variance downstream.

| Status | Use when |
|---|---|
| PLANNED | not started |
| ON TRACK | current target is on or before the effective baseline and the forecast date does not pass it |
| AT RISK | current target is later than the effective baseline but within tolerance, or the forecast date passes the effective baseline |
| LATE | the target date has passed with no actual date, or variance exceeds tolerance |
| DONE | actual date recorded and `verified` filled (the CHECK rule is in `references/status-contract.md` section 3) |
| DROPPED | removed by an approved change record |

Within tolerance, update the current target date and the variance only. Beyond tolerance, write a change record.

## 8. Change record and re-baseline

A baseline date is never edited. A re-baseline is a change record with these fields: id (grammar in SKILL.md; an amendment is `CR-08-A1`, an erratum `CR-08-E1`), date, milestone, what changed, reason, documents affected (each file outside the control files whose sentences the change makes untrue, with `updated` or `due <date>`, or `none found, searched for: <terms>`), old baseline, new baseline (written `<milestone id> <date>`, one pair per milestone; the current target date the owner states, else the current target date in PLAN; the forecast is shown beside it, never used as the new baseline), approval (the exact `APPROVE change <id>` sentence with the record's own full id, quoted, followed by who approved it and when). A record dated 2026-12-14 or later counts as approved only when a field named exactly `approval` or `confirmation` has a value that, trimmed, is `"APPROVE change <own id>" (Name, YYYY-MM-DD)`: the quoted token with the record's own full id (closing quote required, so CR-1 never matches CR-12), then in brackets a name that starts with a letter and is not a placeholder such as `pending` or `owner`, a comma, and an ISO date that is neither in the future nor earlier than the record's date; text may follow the date inside the brackets. Only the first approved record of an id counts. Anything else is unapproved: `awaiting APPROVE change CR-03`, `not yet approved`, a token naming another id, the bare sentence without a name and date, the sentence in any other field. Records dated before 2026-12-14, or with no date, keep the earlier rule: a field whose key starts with `approval` or `confirmation` either begins with the quoted token for the own id or equals `APPROVE change <own id>` as the whole trimmed value. One layer of YAML single quotes around the whole value is removed before matching, so `'"APPROVE change CR-04" (Name, 2026-12-19 19:07)'` reads as the form inside it. A record dated before 2026-12-14 that holds `APPROVE change <id> (Name, date ...)` without the double quotes is rejected with the code `LEGACY_UNQUOTED`; to migrate it, put the token in double quotes and change nothing else in the value. Re-baseline at a milestone boundary (PRINCE2 reviews the plan at each stage boundary) or when tolerance is exceeded (NASA Schedule Management Handbook 7.3.4.6). GAO treats a re-baseline as formal change control, never as a way to erase variance. No source gives a fixed cadence.

Procedure in `status` mode:

1. Read PLAN in this turn. Compute variance for every milestone with a new date.
2. Compare with tolerance. Inside it, update the computed fields in STATUS and stop; no approval is needed for a refresh.
3. Outside it, compute the effect on each dependent milestone and on the buffer in front of it.
4. Refresh STATUS with both dates for the affected milestone and the line `re-baseline proposed, awaiting APPROVE change <id>`. Preview the change record under that id, say that `APPROVE change <id>` must be sent alone as the whole message, end the turn with the output-contract line naming that id, and leave every baseline date untouched. The change record is not written yet. Changes to files other than STATUS.md wait for approval.
5. In the turn after the approval (approval rules: SKILL.md, Gates), append the record to PLAN, set the new current target dates, and leave every `baseline_date` as it was. From then on the milestone's effective baseline is the record's `new_baseline`, so the next `status` run computes variance against it.

## 9. Verified and validated

Record two separate fields at milestone close. Verified: the state conforms to its stated requirement. Validated: it does what the owner intended in use. The distinction follows the NASA Systems Engineering Handbook. A milestone can be verified at once and validated only at a later readout; write `not applicable: reason` when validation happens at a later milestone.

## 10. Appetite mode

For discretionary projects, on request only: fix the time and vary the scope (Shape Up). Mark each milestone `cut first`, `cut later` or `core`. When time runs short, cut in that order. Record the appetite in the plan header. A missed appetite is a decision to stop or to bet again, never an automatic extension.
