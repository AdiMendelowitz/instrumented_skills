# Orbit churn analysis

Analysis of subscriber churn for the Orbit mobile app. Churn rose through the third quarter and nobody on the product team can say why, so this project looks for the drivers.

## Layout

- `analysis/` Python scripts, numbered in the order they were written.
- `data/raw/` platform exports (not committed).
- `notes/` working notes and session handoffs.

## Approach

Survival analysis (Kaplan-Meier curves, then a Cox model) rather than a churn classifier, because the product team wants to know when and why subscribers leave and not only who is likely to leave.

## Status

Cleaning is mostly done. The curves for the August cohort exist. The Cox model is not started.
