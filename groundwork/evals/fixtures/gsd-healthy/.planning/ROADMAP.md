# Roadmap: Rota Planner

## Overview

Build the rota grid first, then conflict detection, then publishing.

## Phases

- [ ] **Phase 1: Rota grid** - Create a rota and place shifts
- [ ] **Phase 2: Conflict detection** - Flag clashes and leave conflicts
- [ ] **Phase 3: Publishing** - Email the rota to staff

## Phase Details

### Phase 1: Rota grid
**Goal**: A manager can create a weekly rota and place shifts on a grid
**Depends on**: Nothing (first phase)
**Requirements**: [ROTA-01, ROTA-02]
**Success Criteria** (what must be TRUE):
  1. Manager can create a rota from a staff list
  2. Manager can place and move shifts on the grid
**Plans**: 2 plans

Plans:
- [ ] 01-01: Staff list and rota model
- [ ] 01-02: Weekly grid screen

### Phase 2: Conflict detection
**Goal**: Clashes and leave conflicts are flagged as shifts are placed
**Depends on**: Phase 1
**Requirements**: [ROTA-03]
**Success Criteria** (what must be TRUE):
  1. A double-booked staff member is flagged immediately
  2. A shift on approved leave is flagged immediately
**Plans**: 1 plan

Plans:
- [ ] 02-01: Clash and leave rules

### Phase 3: Publishing
**Goal**: The manager can email the rota to staff
**Depends on**: Phase 2
**Requirements**: [PUB-01, PUB-02]
**Success Criteria** (what must be TRUE):
  1. Each staff member receives their own shifts by email
  2. The manager sees which emails were sent
**Plans**: 2 plans

Plans:
- [ ] 03-01: Email sending
- [ ] 03-02: Send log screen

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Rota grid | 0/2 | Not started | - |
| 2. Conflict detection | 0/1 | Not started | - |
| 3. Publishing | 0/2 | Not started | - |
