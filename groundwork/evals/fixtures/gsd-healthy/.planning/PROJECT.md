# Rota Planner

## What This Is

A web app for clinic managers to build a weekly staff rota, see shift clashes and leave conflicts immediately, and publish the rota to staff by email.

## Core Value

A manager can produce a clash-free weekly rota in under ten minutes.

## Requirements

### Validated

(None yet: ship to validate)

### Active

- [ ] Manager can create a weekly rota from a staff list
- [ ] Clashes and leave conflicts are flagged as shifts are placed
- [ ] Manager can publish the rota to staff by email

### Out of Scope

- Payroll export: separate system owns it
- Mobile app: web only for the first release

## Context

Three pilot clinics use paper rotas today. Staff lists are small (8 to 25 people).

## Constraints

- **Tech stack**: Python and a small web framework: existing team skill
- **Timeline**: pilot clinics start in January: contractual with the first pilot

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Server-rendered pages, no SPA | Small team, simple screens | Pending |
| Email through the clinic's existing provider | Avoids a new vendor | Pending |

---
*Last updated: 2026-09-18 after Phase 1 planning*
