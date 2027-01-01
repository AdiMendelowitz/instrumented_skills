# RAID and decisions

Load in `plan` and `status`, and whenever the tier is T2 or higher. RAID covers risks, assumptions, issues and dependencies. Decisions are recorded so a later reader sees why a choice was made.

## Contents

1. RAID fields
2. Status vocabulary
3. Pre-mortem
4. Assumption tests
5. ADR fields
6. T1 decision table
7. Existing decision logs
8. Technical debt

## 1. RAID fields

No standards body defines a RAID schema; the fields below are a design choice (practitioner guidance, secondary; PMI definition of an assumption). The dependency fields are the weakest-evidenced.

| Field | Applies to | Rule |
|---|---|---|
| id | all | `R1`, `A1`, `I1`, `D1`; stable |
| type | all | R risk, A assumption, I issue, D dependency |
| statement | all | what could happen, is assumed, has happened, or is waited on |
| trigger or test | all | the observable event or check that moves the entry out of OPEN |
| response | all | the action taken or planned when the trigger fires |
| review date | all | the next date the entry gets looked at |
| status | all | OPEN, WATCHING, TRIGGERED, CLOSED |
| expiry date | assumptions | retires an assumption nobody retested |
| need-by date | dependencies | the date a type D entry must arrive; past it with the entry not CLOSED, the status block's risk dimension reads red (`references/status-contract.md`) |
| owner | only when a second person exists | omit for a solo project |

A literal pipe inside a cell is written `\|`, as in GitHub-flavoured Markdown tables; `tools/status_check.py` reads it as part of the cell.

The excluded file names in SKILL.md apply to every RAID read. When exposure scores high, or the project handles personal, secret, hostile or untrusted data (for example malware samples or scraped third-party content), RAID carries at least one entry on secrets or sensitive data, with a test. Each threat that the Security section of the brief names with a check becomes a type R entry whose trigger or test is that check; with GSD as engine the test reads GSD's own result (the phase's `<threat_model>` block, the `*-SECURITY.md` file that `/gsd-secure-phase` writes), and groundwork writes nothing into `.planning/`.

A statement without a trigger or test cannot change state, so write the test first. In `plan` mode every external dependency and every risk named at intake becomes an entry with a trigger or test and a review date; a dependency that sits only inside a milestone row is a defect. A service the plan uses that runs out (CI minutes, a model allowance) is entered as a risk whose review date is the date it resets. At T1 the entries go in the risks section of `CHARTER.md`.

## 2. Status vocabulary

| Status | Meaning | Moves to |
|---|---|---|
| OPEN | raised; no action yet | WATCHING when a trigger and response exist; CLOSED with a reason |
| WATCHING | trigger defined, response ready | TRIGGERED when the trigger fires; CLOSED when it can no longer happen |
| TRIGGERED | trigger fired, response running | CLOSED when the response has finished or the issue is resolved |
| CLOSED | no longer live; reason recorded | no move; a recurrence is a new entry |

STATUS lists entries in OPEN, WATCHING or TRIGGERED by id. An entry past its review date is a defect to fix in the next `status` run.

## 3. Pre-mortem

Run at plan approval for T2 and above. Method: Klein (HBR, 2007; read in abstract only); the improvement percentage in secondary sources is UNKNOWN and unused.

1. After the plan is drafted and before it is approved, say: "It is the planned end date and the project has failed."
2. Write at least five reasons for the failure. Cap the writing at about two minutes of effort; the first reasons are the cheap ones.
3. Rank the reasons by likelihood and damage and keep the top three or more.
4. Turn each kept reason into a RAID entry with a trigger or test and a response, or change the plan so the reason cannot happen.
5. Write one failure entry for each milestone in the plan: a type R entry whose statement names the milestone id, whose trigger or test is an observable result proving that the milestone failed (a threshold missed on a stated date, a check that returns the wrong answer), whose response is chosen now from fix, replace, descope or stop, and whose review date is on or before the milestone's current target date. The entry starts WATCHING and is CLOSED, with the milestone id as its reason, when the milestone is DONE. "Not yet done" is never a failure test. A milestone whose failure could not make the outcome metric miss gets no entry; name it in the pre-mortem list with the reason.
6. On the entry's review date the owner records the verdict. Closing the entry, firing it and recording a decision are edits to RAID and DECISIONS: `status` prints the edit that is due in full, names it in its `Next:` line and applies it only after the owner's explicit yes, like every change outside STATUS.md; until then the entry reads `past review date`. A reading before the milestone's current target date that meets neither the completion condition nor the failure test is no verdict: set the next review date, no later than that target date. On or after the target date such a result is inconclusive: record one PROPOSED decision whose context names the milestone id and the failure entry id, with a needed-by date. One such decision may be open per milestone; deciding it lets the owner record the milestone as DONE or fires the failure entry.
7. Record the list under "Pre-mortem" in `RAID.md`, with the date.
8. Re-run it at a re-baseline that moves the final milestone. A plan approved before step 5 existed gains its failure entries at that re-run, or earlier when the owner asks.

## 4. Assumption tests

For each assumption, name the cheapest check and an expiry date. Test the important, low-evidence assumptions first. An assumption that passes its test becomes a fact in the brief and closes. One that fails becomes a risk or an issue.

## 5. ADR fields

Write an ADR for T2 and above when a decision constrains later work or is costly to reverse (the significance test follows adr.github.io). One decision per record, one H2 per ADR in `DECISIONS.md`.

| Field | Content |
|---|---|
| id | `ADR-01`, stable |
| date | decision date |
| needed-by | the latest date the decision can wait; required while PROPOSED, `not applicable: decided` after |
| context | the forces and constraints behind the decision |
| decision | the choice, in one sentence |
| alternatives | options rejected, with the reason for each |
| consequences | what becomes easier and what becomes harder, including the negative ones |
| reversibility | cheap or costly to undo |
| status | PROPOSED, ACCEPTED, SUPERSEDED, REJECTED |
| supersedes | the earlier record this one replaces |

Accepted records are immutable. A change is a new record that supersedes the old one (Nygard 2011; AWS ADR process). A dated amendment block appended under an accepted record is allowed only when it narrows the record's scope or corrects a stated fact without changing the decision; anything else is a new record.

## 6. T1 decision table

At T1 keep six columns inside `CHARTER.md`: date, decision, why, reversible (Y/N), status (PROPOSED, ACCEPTED) and needed-by. Promote an entry to a full ADR when the tier rises or when the decision turns out to be costly to reverse.

## 7. Existing decision logs

When `.planning/PROJECT.md` has a Key Decisions table, or a Superpowers spec records a decision, that is the decisions file for the registry. Read it and do not create `DECISIONS.md` beside it. Add a groundwork ADR only for a decision the existing log does not hold, and point the registry at both.

## 8. Technical debt

Technical debt is a shortcut, or a constraint found later, that makes the next change slower or riskier. It sits in code, data, documents, settings and tests. Say in advance what must stay right, record only what will matter again, and act when it gets in the way.

**Before the plan is approved**, answer four questions under "Debt rules" in `RAID.md` (T1: in the risks section of `CHARTER.md`), one or two lines each. A plan approved earlier answers them before its next milestone is DONE.

1. Lifetime: throwaway, kept until a date, or maintained? A throwaway gets a deletion date and skips the other three, until a decision or deliverable relies on it.
2. What must stay right: the few behaviours, figures or claims that others will rely on.
3. The check: the cheapest one that would show any of them is wrong, one command where possible, otherwise a named manual check; when it runs, and who or what runs it. It passes before the first milestone is DONE. A final evaluation, such as a held-out test set, stays out of the recurring check.
4. How changes are accepted: the check passes and the change can be explained. The owner approves any change to an expected result, a tolerance or the reach of a test, on evidence that does not come from the changed output. A rule that a tool can test goes in the check; an instruction file holds only the rest.

**When a shortcut or constraint is likely to matter again**, add a type I entry; leave the others out. Its statement opens with `Debt:` and gives the place and the later cost. Its trigger is the event that makes it due, such as "a second data source is added". Its response may read `decide when due`; the fix, its hours and its test are worked out then. Its review date is the target date of the milestone that will next touch the place, else of the last one. A code comment may name the entry's id and never replaces it. A result known to be wrong is a defect, not debt: fix it, or enter it as TRIGGERED.

**Before each milestone is marked DONE**, run the check, then look only at entries whose trigger has fired, at what slowed the work since the last milestone, and at what the next one will touch. Leave the rest alone. Drifted copies, checks nobody runs, unused files and expiring values are common finds. Show each find with the smallest evidence that demonstrates it: a failing example, an observed cost, or the two passages that disagree.

An entry whose trigger has fired gets one of four verdicts:

- delete: remove the thing, after a check of who or what still uses it and the owner's yes;
- fix: now, or as an activity of the next milestone, with the entry TRIGGERED until the fix lands;
- drop the part of the scope that depends on it;
- accept: the owner says so in words; the entry is CLOSED with that reason and a new entry carries the next trigger. Nothing that rests on it is called verified.

Moving its review date is not a verdict; an entry that was looked at and whose trigger has not fired gets its date by the rule above. `status` prints the RAID edits and waits for the owner's yes, as in section 3 step 6. Set no fixed share of time for debt, no target of zero warnings and no score that decides the order: no source found supports them. This step is a design choice, and no source found tests it as a whole.
