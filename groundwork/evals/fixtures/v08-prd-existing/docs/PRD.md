# Product requirements: Rota helper

Owner: Priya Nair, practice manager. Written 2026-11-02.

## Outcome

The Friday rota is built in under 15 minutes with no clash between a nurse's leave and a shift. Baseline: 70 minutes and 3 clashes a month (practice manager's tally, September to October 2026). Target: 15 minutes or less and 0 clashes in a month. Measured on 2027-01-29, the last Friday of January.

## Users

- Receptionists (3): build and publish the rota every Friday.
- Nurses and vets (11): read the rota and request leave.
- Practice manager: approves leave and reads the monthly clash count.

## Acceptance criteria

1. A receptionist can generate a draft rota for the next week from the leave calendar in one click.
2. The draft never places a nurse on a day with approved leave.
3. The published rota is available as a PDF and as a phone-friendly page.
4. A leave request made after publication flags the affected shift to the receptionist within one minute.
5. The monthly clash count is shown on one page for the practice manager.

## Out of scope

Payroll, appointment booking, and any integration with the clinical records system.

## Constraints

One developer, evenings only, about 6 hours a week. Hosting budget of 10 GBP a month.
