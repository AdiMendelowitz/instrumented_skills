# Status contract

Load in `init`, `plan` and `status`. The status block is the machine-readable part of `STATUS.md` (T2 and above) or of the Status section of `CHARTER.md` (T1). The morning Project Dashboard parses it and `close-session` Phase 0 quotes it, so its keys, their order and the value formats below are fixed. Prose goes under the Notes heading of `STATUS.md`, never inside the block. The rules adapt the dashboard blueprint imported on 2026-10-06 (its "Health and RAG rules" and "Overall health algorithm" sections); the five-working-day window in section 3 is a design choice.

## 1. The block

Exactly one fenced block (opened with three backticks and `yaml`) whose first line is `updated:`; the registry block at the top of `STATUS.md` is a separate block and stays. The block is parsed line by line, not as YAML: every line is `key: value`, top-level keys start in the first column, child keys are indented by exactly two spaces, there is no other nesting, no list items and no quotes around values. Every key is present in every write, in this order:

```yaml
updated:
position:
health:
  schedule:
  risk:
  decisions:
  outcome:
  overall:
next_milestone:
  id:
  baseline_date:
  current_target_date:
  forecast_date:
variance_working_days:
estimation_ratio:
  per_done_milestone:
  running_median:
decisions_pending:
oldest_needed_by:
changed_since_last:
risks_open:
blockers:
last_change_record:
unbased_estimates:
```

## 2. Value formats

- Dates are `YYYY-MM-DD`. `updated` is the date of the write.
- Each `health` child reads `<level> | <reason>`. The level is one of `green`, `amber`, `red`, `grey`. The reason quotes the value that decided it: a milestone id and status word, a RAID id, a decision id, a date.
- `grey` means the evidence is missing or not yet assessed. A reader never treats it as `green`.
- A key that does not apply reads `not applicable: <reason>`, never empty and never TBD.
- `forecast_date` follows section 5 of `references/milestones-and-timeline.md`, including its suffixes ` (forecast basis: none)` and ` (no remaining estimate)` (both may appear, basis first). At T1 the formula: start = the later of `date_baselined` and the latest DONE dependency's actual date; forecast = add_wd(max(start, today), remaining x uplift), else add_wd(start, M x uplift), at least the next working day; uplift is 1.0 with no history. With no start date, or with neither `remaining` nor an estimate M, the value is `not applicable: no start date or estimate`; the init block follows the same rule (section 6).
- `decisions_pending` is a whole number.
- One-line formats for the remaining keys: `position`: one sentence; `variance_working_days`: a signed whole number (`+3`, `0`, `-2`); `estimation_ratio` children: `per_done_milestone: M1 1.4, M2 0.9` or `none`, `running_median: 1.2` or `none`; `risks_open`: live ids only (status OPEN, WATCHING or TRIGGERED) with status, comma separated (`R1 WATCHING, A1 OPEN`), or `none`; CLOSED rows are not listed; `blockers`: one line or `none`; `last_change_record`: an id or `none`; `unbased_estimates`: milestone ids, comma separated, or `none`; `changed_since_last`: one line.

## 3. Dimension rules

Apply the rules of each dimension in the order listed; the first rule that matches decides the level. "Today" is the date of the write. Working days follow sections 4 and 7 of `references/milestones-and-timeline.md`.

schedule (every open milestone, meaning not DONE and not DROPPED; recompute each status word from the section 7 table of `references/milestones-and-timeline.md` using today's date, and never copy the `status` stored in PLAN, which may be stale). The level is the worst level over all open milestones (red above amber above green). The reason names every milestone id at that level with its word, comma separated, each with its short reason, for example `red | M2 LATE (target passed), M4 LATE (variance beyond tolerance)`:

1. No PLAN, or no open milestone: `grey | no open milestone`.
2. Any LATE: `red | <id> LATE (<reason in under 12 words>)` for each LATE milestone.
3. Otherwise any AT RISK: `amber | <id> AT RISK (<reason in under 12 words>)` for each AT RISK milestone.
4. Otherwise: `green | <id> <status word>` for each open milestone (ON TRACK or PLANNED).

`next_milestone` stays the open milestone with the earliest current target date. When no milestone is open, `next_milestone.id` reads `not applicable: no open milestone, next horizon unplanned`, its other children read `not applicable: no open milestone`, `blockers` names it, and the reply offers `plan` or `close`. `position` never records work as outside the plan. Once `CLOSURE.md` holds text the id reads `not applicable: no open milestone`.

risk (`RAID.md`, or the risks table of `CHARTER.md` at T1):

1. No register, or a register with no rows: `grey | no RAID register`.
2. Any entry TRIGGERED, or any type D entry whose need-by date is before today and whose status is not CLOSED: `red | <ids>`.
3. Any of the following: `amber | <reasons>`, reasons joined with `, `:
   - an OPEN or WATCHING entry whose review date is before today: `<id> past review date`;
   - a live entry (OPEN, WATCHING or TRIGGERED, not already red) with no review date: `<id> no review date`;
   - a type A entry not CLOSED whose expiry date is before today: `<id> expired <date>`.
4. Otherwise: `green | <n> live, none past review`.

decisions (`DECISIONS.md`, or the decisions table of `CHARTER.md` at T1):

1. No decisions file, or a file or table with no records: `grey | no decision record`.
2. Any PROPOSED record whose needed-by date is before today: `red | <id> needed by <date>`.
3. Any PROPOSED record with no needed-by date, or needed by within five working days of today: `amber | <id> <needed-by date or 'no needed-by date'>`.
4. Otherwise: `green | <n> pending`.

outcome (the brief's "Outcome and metric"; a result is a line `result: <number> on <date>` in `STATUS.md` Notes or `CLOSURE.md`, and the target is a BRIEF line `target: <op> <number>` with op one of `>=`, `<=`, `>`, `<`, `=`):

1. No brief: `grey | no brief`.
2. A brief whose Outcome section has no line naming a metric (the word "metric" must appear): `red | brief has no outcome metric`.
3. The baseline reads `unmeasured, measure by <date>` and that date is before today: `amber | baseline overdue since <date>`.
4. A result line is present and comparable with the target: met, `green | result <number> meets target <op> <number>`; missed, `red | result <number> misses target <op> <number>`.
5. A result line is present and not comparable with the target: `amber | result recorded, not comparable with target`.
6. No measurement date: `amber | no measurement date recorded`.
7. The measurement date is before today and no result line exists: `amber | measurement due <date>`.
8. Otherwise (no result line, and the measurement date is today or later): `grey | measurement due <date>`. Green comes from rule 4 alone, a result that meets its target.

A non-empty `CLOSURE.md` alone is not a result.

Integrity check: a DONE milestone whose `verified` field is empty, or `not applicable` without a reason, is reported as `CHECK: <id> DONE without verified date`; fix it before the block is written. `tools/status_check.py` exits with code 2 on any such line. When a registry entry names `BRIEF.md`, `PLAN.md`, `RAID.md` or `DECISIONS.md` and that file is not in the folder the checker reads, the text report adds `registry: <concept> names <path>; <file> is not in the project folder, so <concept> is graded as absent` (on stderr with `--write`); the exit code and the JSON output are unchanged, so run the checker on the folder that holds the files.

## 4. Overall

`overall` is `red` when any dimension is red; else `amber` when any is amber; else `grey` when any is grey; else `green`. Its reason names the dimensions at that level. Never compute a weighted average or a score. Overall reads green only while a milestone is open and a result already meets its target; before the first result the best overall level is grey.

The Project Dashboard shows every dimension as grey when `updated` is more than seven days old; the writer never anticipates this and writes the levels its rules give.

## 5. Decision and change fields

- `decisions_pending`: the number of PROPOSED records.
- `oldest_needed_by`: the earliest needed-by date among PROPOSED records; `not applicable: none pending` when there are none; `not applicable: no needed-by date` when no PROPOSED record has one.
- `changed_since_last`: one line naming what differs from the previous block (position, a level, the next milestone, a new change record), or `first status`.

## 6. Who writes the block

- `init`, turn 2: the block in `CHARTER.md` (T1) or `STATUS.md` (T2 and above), with every dimension and `overall` reading `grey | not yet assessed`, `changed_since_last: first status`, and the `next_milestone` fields taken from the draft plan. `forecast_date` in the init block holds what `tools/status_check.py` computes, never the target date. A draft plan has no DONE milestone, so unless the milestone's `uplift` field holds a number the uplift is 1.0 and the value carries ` (forecast basis: none)`. With a start date (`date_baselined`, or the forecast of an open dependency when that is later) and `remaining` unset: when the start is on or before today it reads `<the later of add_wd(start, M x 1.0) and the next working day> (forecast basis: none) (no remaining estimate)`; when the start is after today it reads `<add_wd(start, M x 1.0)> (forecast basis: none)` with no second suffix. With `remaining: <n>` set it reads `<add_wd(max(start, today), n x 1.0)> (forecast basis: none)`. Without a start date, or with neither `remaining` nor an estimate M, it reads `not applicable: no start date or estimate`, which is the usual value while `date_baselined` still reads `not applicable: status PROPOSED`. In check mode the checker treats this block as a valid first status: when every dimension and `overall` read `grey | not yet assessed`, `changed_since_last` reads `first status`, and no dimension the checker computes reads amber or red, the health lines are not compared and the run exits 0 with no CHECK line; once any computed dimension reads amber or red the exemption ends and each health line whose computed level is not grey shows as a DIFF; every other computed key, `forecast_date` included, is still compared, and `--write` still replaces the placeholders.
- `plan`, turn 2: the `next_milestone` fields, `updated` and `changed_since_last` only.
- `status`: every field, recomputed from the files read in the same turn. When an open milestone has started (start date today or earlier) and has no `remaining`, ask the owner for it in one question in the reply; never write it. When `STATUS.md` has no block yet (the heading-per-value layout of v0.5 and earlier), replace those heading sections with the block and move any prose they held under `## Notes`; keep the registry block.
- No other mode writes the block.

## 7. Output contract for plan and status

| Mode | Writes | Fields | Last line of the reply |
|---|---|---|---|
| `plan`, turn 1 | nothing | preview as for `init`, every file path in full | `Awaiting approval: preview; files to write: <paths>.` |
| `plan`, turn 2 | draft PLAN (or the plan section), `status: PROPOSED`; RAID entries (T2) or the risks section (T1) for every external dependency and every risk named at intake | milestone schema with proposed baseline dates, tolerance, buffer, activities for the next milestone only; each RAID entry has a trigger or test and a review date | `Awaiting approval: plan baseline <plan path>.` |
| `status` | STATUS; after an `APPROVE change <id>` turn, also the change record and new current target dates in PLAN; after the owner's explicit yes to a milestone's evidence line printed in full in the previous reply, that milestone's actual date, `verified`, `actual_effort_hours` and status DONE; after the owner's explicit yes to a RAID or DECISIONS edit printed in full in the previous reply (`references/raid-and-decisions.md` section 3 step 6), that edit | the status block per section 1: health per dimension and overall, next milestone with baseline, current and forecast dates, variance, estimation ratio, decisions pending, change since the last status, risks, blockers, last change record, unbased estimates | `Next: <next action>.` or, when tolerance is exceeded, `Awaiting approval: re-baseline proposed, APPROVE change <id>.`, or, when a milestone's evidence is complete and no re-baseline is proposed, `Awaiting yes: record <id> DONE.` |

In the `status` reply, name every open milestone with its status word (PLANNED, ON TRACK, AT RISK, LATE), and show the forecast working for each as `<start> + <M x uplift> working days = <date>` (with an owner-written `remaining`: `<later of start and today> + <remaining x uplift> working days = <date>`; the product is rounded half up to whole working days, so 5 x 1.27 = 6.35 gives 6 and 2.5 gives 3), where start is the actual date the rule uses, and when that date is not after today add `, not after today <today>, so forecast = <next working day>`. For the outcome dimension, quote the `result:` line and the `target:` line verbatim, each with the name of the file it was read from, name the file the result line cites as its evidence (else the file holding the line), and when the result misses the target say plainly that the stated outcome was missed. In `status`, when variance passes the tolerance, preview the change record and end the turn; leave every baseline date untouched until the approval sentence arrives. A tier requirement that is not met (`grilled: not grilled` at T3, no brief), a next milestone with `basis: NONE`, and a recorded deviation from the profile are listed with the date each was first recorded, on the line above `Next:` at every run and above the request in every reply that asks for an approval. When every term of an open milestone's completion condition is met, the reply prints `Evidence <id>: <date>, <path>, actual_effort_hours: <figure or not stated>` above its last line and, unless a re-baseline is proposed, ends `Awaiting yes: record <id> DONE.` In `plan` the preview turn carries the tier and nothing is written in it.
