# Plan

## Header

```yaml
Brief: project/BRIEF.md
tier: T2
grilled: not grilled
date_baselined: 2026-10-19
```

## Result paths

Report on churn drivers, accepted by the product team.

## Milestones

```yaml
- id: M1
  result_path: Report on churn drivers
  state_statement: Cleaned August and September datasets exist and are accepted
  completion_condition: Row counts reconcile with the platform dashboard within 1%
  baseline_date: 2026-11-02
  current_target_date: 2026-11-02
  actual_date: 2026-11-02
  estimate:
    O: 7
    M: 10
    P: 14
    basis: INFERENCE from two earlier cleaning tasks (8 and 12 working days)
    uplift: (no history)
  buffer: 0
  dependencies: none
  verified: 2026-11-02
  validated: not applicable: validated at readout
  status: DONE
- id: M2
  result_path: Report on churn drivers
  state_statement: Cox model report exists and is accepted by the product team
  completion_condition: Hazard ratios for acquisition channel, plan type and tenure band reproduce from one command
  baseline_date: 2026-11-18
  current_target_date: 2026-11-18
  actual_date:
  remaining: 1
  estimate:
    O: 2
    M: 3
    P: 5
    basis: INFERENCE from M1 and one earlier modelling task
    uplift: (no history)
  buffer: 3
  dependencies: M1
  verified:
  validated:
  status: ON TRACK
- id: M3
  result_path: Report on churn drivers
  state_statement: Survival curves by plan type exist as a reviewed appendix
  completion_condition: Appendix reviewed by the platform team with no open comments
  baseline_date: 2026-11-06
  current_target_date: 2026-11-20
  actual_date:
  remaining: 8
  estimate:
    O: 3
    M: 5
    P: 8
    basis: INFERENCE from M2 estimate
    uplift: (no history)
  buffer: 0
  dependencies: M1
  verified:
  validated:
  status: AT RISK
- id: M4
  result_path: Report on churn drivers
  state_statement: Readout delivered and the product team has accepted the report
  completion_condition: Product team signs off the report after the readout
  baseline_date: 2026-12-04
  current_target_date: 2026-12-04
  actual_date:
  estimate:
    O: 3
    M: 5
    P: 8
    basis: NONE
    uplift: (no history)
  buffer: 5
  dependencies: M2, M3
  verified:
  validated:
  status: PLANNED
```

## Next-milestone activities

Fit the Cox model on both cohorts and run proportional-hazards checks. Draft the survival-curve appendix.

## Buffer

Three working days before M2 and five before M4.

## Tolerance

20% of M or five working days, whichever is larger.

## Change records

```yaml
(none)
```
