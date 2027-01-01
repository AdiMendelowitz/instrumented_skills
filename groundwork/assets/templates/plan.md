# Plan

_Tier T1 and above. At T1 this is a section of CHARTER.md. Activities appear for the next milestone only. Empty fields use `basis: NONE`, `uplift: (no history)` or `not applicable: reason`; no field carries TBD._

## Header

_Why: points at the brief, so the plan argues from the brief and the brief travels with it._

```yaml
Brief:
tier:
status:
grilled:
date_baselined:
capacity_hours_per_week:
```

_`Brief` holds the path to BRIEF.md, to the brief section of CHARTER.md, to `.planning/PROJECT.md` or to a Superpowers spec. `status` is `PROPOSED` at draft and becomes `BASELINED` on approval; `baseline_date` holds the proposed value from the first draft. `date_baselined` reads `not applicable: status PROPOSED` until approval. `grilled` records the plan stress-test, or `not grilled`; it is required at T3._

## Result paths

_Why: names the outcomes the milestones lead to (T1: one or two; T2: two to four; T3: as T2 plus a traceability matrix)._

## Milestones

_Why: each is a state of the form "X exists and is accepted" with a completion condition, three-point estimate, buffer, dependencies, verified and validated fields._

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

## Next-milestone activities

_Why: keeps detailed activity for the next milestone only (rolling wave), each with a test, an executor and a budget._

| id | done-when test | inputs and files | executor | budget | check command |
|---|---|---|---|---|---|

_`id` is `AC1`. `executor` is owner, lead, Sonnet, Haiku or script. `budget` is tool calls or tokens, or `not applicable: reason`._

## Buffer

_Why: concentrates schedule buffer before the major milestone._

_With `capacity_hours_per_week` set, add the capacity check line from `references/milestones-and-timeline.md` section 4: hours of work against hours available to the window end date._

## Tolerance

_Why: sets the variance that forces a re-baseline (default: 20% of M or five working days, whichever is larger)._

## Change records

_Why: records each approved change to scope, dates or outcome while the baseline dates stay intact._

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
