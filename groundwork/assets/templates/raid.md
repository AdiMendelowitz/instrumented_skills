# RAID register

_Tier T1 keeps risks and assumptions as a section of CHARTER.md; T2 and above use this file._

## Entry fields

_Why: every entry carries id, type (R, A, I, D), statement, trigger or test, response, review date and status; assumptions add an expiry date, dependencies a need-by date, and a second person an owner. Rules: `references/raid-and-decisions.md` section 1._

## Debt rules

_Why: settles before the plan is approved how long the result must last, what must stay right, which check proves it and the working rule. Rules: `references/raid-and-decisions.md` section 8._

_1. Lifetime: throwaway with a deletion date, kept until a date, or maintained?_
_2. What must stay right: the few behaviours, figures or claims that others will rely on._
_3. The check: the cheapest one that would show any of them is wrong; when it runs, and who or what runs it._
_4. How changes are accepted: the check passes, the change can be explained, and the owner approves any change to an expected result._

## Register

_Why: holds every entry in one table so a review reads one place._

| id | type | statement | trigger or test | response | review date | expiry date | need-by date | status |
|---|---|---|---|---|---|---|---|---|

_`expiry date` applies to assumptions; write `not applicable: not an assumption` for R, I and D rows._
_`need-by date` applies to type D rows; write `not applicable: not a dependency` for R, A and I rows._

## Pre-mortem (T2 and above)

_Why: names how the project fails before the plan is approved, so the register starts with real entries._

## Assumption tests

_Why: lists the cheapest check for each assumption and its expiry date._
