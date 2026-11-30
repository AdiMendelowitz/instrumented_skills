# Plan

## Header

```yaml
Brief: project/BRIEF.md
tier: T2
grilled: not grilled
date_baselined: 2026-10-12
```

## Result paths

Report on churn drivers, accepted by the product team.

## Milestones

```yaml
- id: M1
  result_path: Report on churn drivers
  state_statement: Cleaned August dataset exists and is accepted
  completion_condition: Row counts reconcile with the platform dashboard within 1%
  baseline_date: 2026-10-26
  current_target_date: 2026-10-26
  actual_date: 2026-10-26
  estimate:
    O: 7
    M: 10
    P: 14
    basis: INFERENCE from two earlier cleaning tasks (8 and 12 working days)
    uplift: (no history)
  buffer: 0
  dependencies: none
  verified: 2026-10-26
  validated: not applicable: validated at readout
  status: DONE
- id: M2
  result_path: Report on churn drivers
  state_statement: Cox model report exists and is accepted by the product team
  completion_condition: Hazard ratios for acquisition channel, plan type and tenure band reproduce from one command
  baseline_date: 2026-11-13
  current_target_date: 2026-11-27
  actual_date:
  estimate:
    O: 3
    M: 5
    P: 9
    basis: INFERENCE from M1 and one earlier modelling task
    uplift: (no history)
  buffer: 5
  dependencies: M1
  verified:
  validated:
  status: AT RISK
- id: M3
  result_path: Report on churn drivers
  state_statement: Readout delivered and the product team has accepted the report
  completion_condition: Product team signs off the report after the readout
  baseline_date: 2026-12-11
  current_target_date: 2026-12-11
  actual_date:
  estimate:
    O: 3
    M: 5
    P: 8
    basis: NONE
    uplift: (no history)
  buffer: 5
  dependencies: M2
  verified:
  validated:
  status: PLANNED
```

## Next-milestone activities

Fit the Cox model on the September cohort, run proportional-hazards checks, write the one-command reproduction script.

## Buffer

Five working days before M2 and five before M3.

## Tolerance

20% of M or five working days, whichever is larger.

## Change records

```yaml
- id: CR-01
  date: 2026-10-19
  milestone: M1
  old_baseline: 2026-10-23
  new_baseline: 2026-10-26
  reason: Platform team delivered the August export three days late.
  approval: "APPROVE change CR-01" (Adi, 2026-10-19, whole turn)
- id: CR-02
  date: 2026-10-27
  milestone: M3
  old_baseline: 2026-12-04
  new_baseline: 2026-12-11
  reason: Readout moved to the product team's next planning slot.
  approval: "APPROVE change CR-02" (Adi, 2026-10-27, whole turn)
- id: CR-03
  date: 2026-11-16
  milestone: M2
  old_baseline: 2026-11-13
  new_baseline: 2026-11-27
  reason: September export arrived with a changed column layout and needs re-cleaning.
  approval: awaiting APPROVE change CR-03
```
