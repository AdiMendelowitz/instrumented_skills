# Brief

_Tier T1 and above. At T1 this is a section of CHARTER.md; at T2 and above it is this file. Each field has a one-line reason._

## Title

_Why: names the project once so every other file can point at it._

## Status

_Why: shows whether the brief is draft, approved or superseded._

## Profile

_Why: selects the profile file and the Definition of Done family._

## Tier

_Why: sets how many controls apply; it only ever rises within a project._

## Engine

_Why: records which software engine the project uses (GSD, Superpowers or neither) so no second engine starts._

_Four lines: `- Engine:` GSD, Superpowers or neither; `- Used for:` the milestone ids whose work runs through it; `- Entry command:` for GSD `/gsd-new-project` when the repository has no `.planning/` and `/gsd-discuss-phase <n>` when it has one, for Superpowers `superpowers:brainstorming`; `- Runs in:` Claude Code, since neither engine runs from Cowork or claude.ai. With neither, the last three lines read `not applicable: reason`._

## Problem (evidence)

_Why: states what is wrong today and the evidence for it, so the outcome has something to answer._

## Outcome and metric (baseline, target, measurement date)

_Why: turns the outcome into a number with a starting point and a date to read it. Lines: `- Metric:`, `- Baseline:`, `- target: <op> <number>`, `- Measurement date:`; results go in STATUS Notes as `result: <number> on <date>`._

## Options considered (including do nothing)

_Why: shows the choice was made against alternatives, with do-nothing as the reference._

_When the benefit is time saved (a script, an automation or a skill), give each option four figures: build hours, hours saved per week, upkeep hours per week, and payback in weeks, which is build hours divided by (hours saved per week minus upkeep hours per week)._

## Go/no-go

_Why: records the decision to proceed, with the date and the approval sentence._

## Scope and non-goals

_Why: fixes the boundary so scope change shows up as a change record._

### Ceilings

_Why: caps effort or spend with a stop rule, so an overrun is a decision and not drift; cost accounting stays outside groundwork._

_One line per ceiling: unit, amount, stop rule. Write `not applicable: reason` when there is none._

## Requirements

_Why: lists what the result must do, each with a test, so the traceability matrix has ids to point at._

| id | statement | acceptance test | priority | source |
|---|---|---|---|---|

_`id` is `RQ-01`, stable. `priority` is `core`, `cut later` or `cut first` (appetite mode, `references/milestones-and-timeline.md` section 10). Where an existing file owns requirements (a PRD, `.planning/REQUIREMENTS.md`, a Superpowers spec), point the registry at it and omit this table._

### Constraints

_Why: states the limits the solution must respect, so a plan that breaks one is visible._

_Three lines: technical, business, timeline. Each is one line or `not applicable: reason`._

### Data and access

_Why: a source the project may not use, keep or publish from ends it late when that is found late._

| source | planned uses (collect, store, model, publish) | clause or written permission for each use, with its URL and the date read | duty to keep or delete | what is dropped if a use is refused |
|---|---|---|---|---|

_A use with no clause or permission behind it reads `unverified`. A request for go/no-go names every `unverified` source the outcome depends on and the cheapest check for it. Write `not applicable: no external source` when there is none._

### Open questions

_Why: lists what is unknown with the date an answer is needed, so a late answer shows as a risk to the plan._

_Each entry is written as a question ending in a question mark, carries a needed-by date and is recorded as a PROPOSED decision; list its decision id here and keep no second list._

## Security

_Why: answers "does this include security?" while the plan can still change, so each threat has a check and an owner before work starts._

_Three lines: `- Assets and data:` what the project holds or touches that needs protecting (credentials, personal data, hostile or untrusted input, a published result); `- Threats considered:` what could go wrong with each; `- Checks:` each check with its owner and the milestone or phase it runs in. When the project touches no such asset, the section is one line, `not applicable: reason`. With GSD as engine the checks are GSD's own: the `<threat_model>` block GSD requires by default in each phase plan, and `/gsd-secure-phase <n>` after the phase executes; this section names them and groundwork writes nothing into `.planning/`._

## Definition of Done for this profile

_Why: says what finished means for this kind of work, checked at closure._

## Kill criteria

_Why: names the conditions under which the project stops, read first by the portfolio ranking._

_When the benefit is time saved, include a net weekly saving of zero or less, or a payback beyond four weeks, measured against the outcome baseline._

## Stakeholders (shown only when a second person exists)

_Why: lists who reads, depends on or reviews the result; omitted for a solo project._
