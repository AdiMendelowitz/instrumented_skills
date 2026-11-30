# Brief

## Title
Orbit churn analysis

## Status
Approved 2026-10-19

## Profile
Data analysis

## Tier
T2

## Engine
neither

## Problem (evidence)
Monthly churn rose from 3.1% in June to 4.4% in August (platform dashboard). The product team cannot say why.

## Outcome and metric (baseline, target, measurement date)
Product team can name the top three churn drivers with an estimated hazard ratio for each. Metric: share of the product team's open churn questions answered by the report. Baseline: 0 of 6 questions. Target: at least 5 of 6. Measured at the readout on 2026-12-04.

## Options considered (including do nothing)
Do nothing (churn keeps rising, no explanation). Churn classifier (predicts who, not why). Survival analysis (chosen: answers when and why).

## Go/no-go
Go, 2026-10-19, "Go ahead with survival analysis."

## Scope and non-goals
In scope: August and September cohorts, Cox model, one report. Non-goals: retention interventions, real-time scoring.

## Definition of Done for this profile
Report reproduces from raw export with one command, assumptions listed, leakage checks recorded.

## Kill criteria
Stop if the September export has not arrived by 2026-11-30 or if fewer than 2,000 subscribers per cohort remain after cleaning.

## Stakeholders (shown only when a second person exists)
Product team (reads the report), platform team (supplies exports).
