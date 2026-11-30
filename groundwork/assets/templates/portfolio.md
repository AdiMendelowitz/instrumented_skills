# Portfolio

_One file per person. The weekly review touches this file and no other. Tier T1 projects are listed and unlimited; the WIP limit counts T2 and T3 projects in state ACTIVE._

## Projects

_Why: one row per project so the whole load is visible in one table._

| name | path | profile | tier | state (IDEA, ACTIVE, PAUSED, BLOCKED, CLOSING, CLOSED) | next milestone | next milestone date | remaining hours | kill criteria met (yes/no) | last touched |
|---|---|---|---|---|---|---|---|---|---|

## Loose ends

_Why: holds sub-day work with a completion test, outside the tier model._

| item | done when |
|---|---|

## WIP limit

_Why: caps concurrent T2 and T3 projects in state ACTIVE (default 3, a design choice)._

3

## Ranking rule

_Why: orders the week's work: drop any project whose kill criteria are met (the criteria themselves stay in the BRIEF), then order by due date, workload, complexity._

Drop rows whose kill criteria met cell is `yes`; order by next milestone date, then remaining hours (fewest first, `unknown` last), then tier (higher first).

## Weekly review log

_Why: records each review date and the ranked list it produced._

## Deferred benefits

_Why: holds closed projects whose benefits review is still due, each with a review date._

| project | benefit awaited | review date |
|---|---|---|
