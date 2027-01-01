# Charter

_Tier T1 template, one file. Split into BRIEF, PLAN, RAID, DECISIONS and STATUS when the tier rises or when the owner asks for separate files; length alone does not split it. Each field has a one-line reason; keep the reason while the field is new, and drop a field only by writing `not applicable: reason`._

## Registry

_Why: names the one canonical file for each concept, so an existing file is reused and no second copy is created._

```yaml
registry:
  brief:
  requirements:
  plan:
  status:
  risks:
  decisions:
  aliases:
```

_An existing file found by audit replaces the empty entry. Entries that point inside this file use the section anchor._

## Brief

### Title

_Why: names the project once so every other file can point at it._

### Status

_Why: shows whether the brief is draft, approved or superseded._

### Profile

_Why: selects the profile file and the Definition of Done family._

### Tier

_Why: sets how many controls apply; it only ever rises within a project._

### Engine

_Why: records which software engine the project uses (GSD, Superpowers or neither) so no second engine starts._

_Four lines: `- Engine:` GSD, Superpowers or neither; `- Used for:` the milestone ids whose work runs through it; `- Entry command:` for GSD `/gsd-new-project` when the repository has no `.planning/` and `/gsd-discuss-phase <n>` when it has one, for Superpowers `superpowers:brainstorming`; `- Runs in:` Claude Code, since neither engine runs from Cowork or claude.ai. With neither, the last three lines read `not applicable: reason`._

### Problem (evidence)

_Why: states what is wrong today and the evidence for it, so the outcome has something to answer._

### Outcome and metric (baseline, target, measurement date)

_Why: turns the outcome into a number with a starting point and a date to read it. Lines: `- Metric:`, `- Baseline:`, `- target: <op> <number>`, `- Measurement date:`; results go in STATUS Notes as `result: <number> on <date>`._

### Options considered (including do nothing)

_Why: shows the choice was made against alternatives, with do-nothing as the reference._

_When the benefit is time saved (a script, an automation or a skill), give each option four figures: build hours, hours saved per week, upkeep hours per week, and payback in weeks, which is build hours divided by (hours saved per week minus upkeep hours per week)._

### Go/no-go

_Why: records the decision to proceed, with the date and the approval sentence._

### Scope and non-goals

_Why: fixes the boundary so scope change shows up as a change record._

#### Ceilings

_Why: caps effort or spend with a stop rule, so an overrun is a decision and not drift; cost accounting stays outside groundwork._

_One line per ceiling: unit, amount, stop rule. Write `not applicable: reason` when there is none._

### Requirements

_Why: lists what the result must do, each with a test, so the traceability matrix has ids to point at._

| id | statement | acceptance test | priority | source |
|---|---|---|---|---|

_`id` is `RQ-01`, stable. `priority` is `core`, `cut later` or `cut first` (appetite mode, `references/milestones-and-timeline.md` section 10). Where an existing file owns requirements, point the registry at it and omit this table._

#### Constraints

_Why: states the limits the solution must respect, so a plan that breaks one is visible._

_Three lines: technical, business, timeline. Each is one line or `not applicable: reason`._

#### Data and access

_Why: a source the project may not use, keep or publish from ends it late when that is found late._

| source | planned uses (collect, store, model, publish) | clause or written permission for each use, with its URL and the date read | duty to keep or delete | what is dropped if a use is refused |
|---|---|---|---|---|

_A use with no clause or permission behind it reads `unverified`. A request for go/no-go names every `unverified` source the outcome depends on and the cheapest check for it. Write `not applicable: no external source` when there is none._

#### Open questions

_Why: lists what is unknown with the date an answer is needed, so a late answer shows as a risk to the plan._

_Each entry is written as a question ending in a question mark, carries a needed-by date and is recorded as a PROPOSED decision; list its Decisions row here as `row <n>`, the id status_check cites at T1, and keep no second list._

### Security

_Why: answers "does this include security?" while the plan can still change, so each threat has a check and an owner before work starts._

_Three lines: `- Assets and data:` what the project holds or touches that needs protecting (credentials, personal data, hostile or untrusted input, a published result); `- Threats considered:` what could go wrong with each; `- Checks:` each check with its owner and the milestone or phase it runs in. When the project touches no such asset, the section is one line, `not applicable: reason`. With GSD as engine the checks are GSD's own: the `<threat_model>` block GSD requires by default in each phase plan, and `/gsd-secure-phase <n>` after the phase executes; this section names them and groundwork writes nothing into `.planning/`. Each threat with a check becomes a type R row in Risks and assumptions below, with that check as its trigger or test._

### Definition of Done for this profile

_Why: says what finished means for this kind of work, checked at closure._

### Kill criteria

_Why: names the conditions under which the project stops, read first by the portfolio ranking._

_When the benefit is time saved, include a net weekly saving of zero or less, or a payback beyond four weeks, measured against the outcome baseline._

### Stakeholders (shown only when a second person exists)

_Why: lists who reads, depends on or reviews the result; omitted for a solo project._

## Plan

### Header

_Why: points at the brief and records the review state of the plan. `date_baselined` reads `not applicable: status PROPOSED` until approval; an undecided field reads `not applicable: reason` or names its Open question._

```yaml
Brief:
tier:
status:
grilled:
date_baselined:
capacity_hours_per_week:
```

### Result paths

_Why: names the one or two outcomes the milestones lead to (T1 range: one or two)._

### Milestones

_Why: each milestone is a verifiable state with a completion condition and dates (T1 range: two to four)._

```yaml
- id:
  result_path:
  state_statement:
  completion_condition:
  baseline_date:
  current_target_date:
  actual_date:
  date_type:
  estimate:
    O:
    M:
    P:
    basis:
    uplift:
  buffer:
  dependencies:
  verified:
  actual_effort_hours:
  validated:
  status:
```

_Empty fields are written as `basis: NONE`, `uplift: (no history)` or `not applicable: reason`. `date_type` is `fixed` (external, cannot move, tolerance zero, buffer before it) or `estimated`. `remaining` (working days) is added to a row only when the owner states it. Status takes one of PLANNED, ON TRACK, AT RISK, LATE, DONE, DROPPED. Dates are ISO 8601. O, M and P are in working days._

### Next-milestone activities

_Why: lists activities for the next milestone only, so detail stays current and each has a test, an executor and a budget._

| id | done-when test | inputs and files | executor | budget | check command |
|---|---|---|---|---|---|

_`id` is `AC1`. `executor` is owner, lead, Sonnet, Haiku or script. `budget` is tool calls or tokens, or `not applicable: reason`._

### Buffer and tolerance

_Why: places the buffer before the major milestone and sets the variance that triggers a re-baseline._

_With `capacity_hours_per_week` set, add the capacity check line from `references/milestones-and-timeline.md` section 4: hours of work against hours available to the window end date._

### Change records

_Why: keeps the baseline dates intact while recording every approved change._

```yaml
- id:
  date:
  milestone:
  what_changed:
  reason:
  documents_affected:
  old_baseline:
  new_baseline:
  approval:
```

_A baseline date changes only through a record in this block. From 2026-12-14 the `approval` (or `confirmation`) field holds `"APPROVE change <id>" (Name, YYYY-MM-DD)` with the record's own full id; records dated earlier keep the earlier rule. A record counts as approved only as `references/milestones-and-timeline.md` section 8 defines._

## Risks and assumptions

_Why: lists what could go wrong and what is taken as true, each with a trigger or test._

### Debt rules

_Why: settles before the plan is approved how long the result must last, what must stay right, which check proves it and the working rule. Rules: `references/raid-and-decisions.md` section 8._

_1. Lifetime: throwaway with a deletion date, kept until a date, or maintained?_
_2. What must stay right: the few behaviours, figures or claims that others will rely on._
_3. The check: the cheapest one that would show any of them is wrong; when it runs, and who or what runs it._
_4. How changes are accepted: the check passes, the change can be explained, and the owner approves any change to an expected result._

### Register

_Why: holds every entry in one table._

| id | type | statement | trigger or test | response | review date | expiry date | need-by date | status |
|---|---|---|---|---|---|---|---|---|

_`expiry date` applies to assumptions; write `not applicable: not an assumption` for R, I and D rows._
_`need-by date` applies to type D rows; write `not applicable: not a dependency` for R, A and I rows._

## Decisions

_Why: records choices that constrain later work, in six columns at T1._

| date | decision | why | reversible (Y/N) | status (PROPOSED, ACCEPTED) | needed-by |
|---|---|---|---|---|---|

_`needed-by` applies to PROPOSED rows; write `not applicable: decided` for ACCEPTED rows._

## Status

_Why: gives the current position at a glance; written by `status` mode at session end._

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

_Keys, order and value formats follow `references/status-contract.md`; the Project Dashboard parses this block._
