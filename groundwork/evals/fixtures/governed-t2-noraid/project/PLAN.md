# Plan

## Header

```yaml
Brief: project/BRIEF.md
tier: T2
grilled: not grilled
date_baselined: 2026-09-04
```

## Result paths

Report on churn drivers, accepted by the product team.

## Milestones

```yaml
- id: M1
  result_path: Report on churn drivers
  state_statement: Cleaned August dataset exists and is accepted
  completion_condition: Row counts reconcile with the platform dashboard within 1%
  baseline_date: 2026-09-11
  current_target_date: 2026-09-11
  actual_date: 2026-09-14
  estimate:
    O: 3
    M: 5
    P: 8
    basis: INFERENCE from two earlier cleaning tasks (4 and 6 working days)
    uplift: (no history)
  buffer: 0
  dependencies: none
  verified: 2026-09-14
  validated: not applicable: validated at readout
  status: DONE
- id: M2
  result_path: Report on churn drivers
  state_statement: Cox model report exists and is accepted by the product team
  completion_condition: Hazard ratios for acquisition channel, plan type and tenure band reproduce from one command
  baseline_date: 2026-10-02
  current_target_date: 2026-10-02
  actual_date:
  estimate:
    O: 4
    M: 8
    P: 14
    basis: INFERENCE from M1 and one earlier modelling task
    uplift: (no history)
  buffer: 3
  dependencies: M1, September export from the platform team
  verified:
  validated:
  status: ON TRACK
- id: M3
  result_path: Report on churn drivers
  state_statement: Readout delivered and the product team has accepted the report
  completion_condition: Product team signs off the report after the readout
  baseline_date: 2026-11-13
  current_target_date: 2026-11-13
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

Fit Cox model on September cohort, run proportional-hazards checks, write the one-command reproduction script.

## Buffer

Three working days before M2 and five before M3.

## Tolerance

20% of M or five working days, whichever is larger.

## Change records

```yaml
(none)
```
