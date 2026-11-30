# Plan

## Header

```yaml
Brief: project/BRIEF.md
tier: T2
grilled: not grilled
date_baselined: 2026-09-14
```

## Result paths

Frozen-test-set result for the classifier, reported against the 0.8 target.

## Milestones

```yaml
- id: M1
  result_path: Frozen-test-set result
  state_statement: Labelled ticket set of at least 1,500 tickets exists and the test set is frozen by checksum
  completion_condition: Checksum of the test set recorded in the repository
  baseline_date: 2026-10-05
  current_target_date: 2026-10-05
  actual_date: 2026-10-05
  estimate:
    O: 6
    M: 10
    P: 15
    basis: INFERENCE from the August labelling pilot (11 working days)
    uplift: (no history)
  buffer: 0
  dependencies: none
  verified: 2026-10-05
  validated: not applicable: validated at the final run
  status: DONE
- id: M2
  result_path: Frozen-test-set result
  state_statement: Final run result file exists and is read against the target
  completion_condition: Result file written whatever the number, with seeds and commit tag
  baseline_date: 2026-11-10
  current_target_date: 2026-11-10
  actual_date: 2026-11-10
  estimate:
    O: 15
    M: 25
    P: 35
    basis: INFERENCE from M1 and the training pilot
    uplift: (no history)
  buffer: 5
  dependencies: M1
  verified: 2026-11-10
  validated: not applicable: validated at the final run
  status: DONE
- id: M3
  result_path: Frozen-test-set result
  state_statement: Write-up of the result is accepted by the support lead
  completion_condition: Support lead signs off the write-up
  baseline_date: 2026-11-27
  current_target_date: 2026-11-27
  actual_date:
  estimate:
    O: 3
    M: 5
    P: 8
    basis: NONE
    uplift: (no history)
  buffer: 3
  dependencies: M2
  verified:
  validated:
  status: PLANNED
```

## Next-milestone activities

Write up the result with the confusion matrix and the error analysis.

## Buffer

Five working days before M2 and three before M3.

## Tolerance

20% of M or five working days, whichever is larger.

## Change records

```yaml
(none)
```
