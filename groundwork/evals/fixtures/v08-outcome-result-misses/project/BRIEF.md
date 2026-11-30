# Brief

## Title
Ticket triage classifier

## Status
Approved 2026-09-14

## Profile
ML research

## Tier
T2

## Engine
neither

## Problem (evidence)
Support agents route about 1,900 tickets a month by hand and 22% reach the wrong queue first time (support desk export, August 2026).

## Outcome and metric (baseline, target, measurement date)
Tickets reach the right queue first time.
- Metric: macro recall on the frozen test set of 600 tickets
- Baseline: 0.55 (keyword rules, measured 2026-09-14)
- target: >= 0.8
- Measurement date: 2026-11-10

## Options considered (including do nothing)
Do nothing (22% misrouted). Keyword rules (baseline). Fine-tuned small classifier (chosen).

## Go/no-go
Go, 2026-09-14, "Go ahead with the classifier."

## Scope and non-goals
In scope: five queues, English tickets, one frozen test set. Non-goals: auto-replies, other languages.

## Definition of Done for this profile
Result reproduces from a tagged commit, test set used once, seeds recorded, negative results reported.

## Kill criteria
Stop if fewer than 1,500 labelled tickets are available by 2026-10-09.
