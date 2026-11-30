# Close

Load in `close` mode. Close covers the Realise and Close stages: it checks the outcome against the brief, records each benefit as accepted, not accepted or deferred, and hands over to `close-session`. It never writes a retrospective or a handoff; those belong to `retrospective` and `handoff`.

## Contents

1. Preconditions
2. The closure record
3. The closure gate
4. What the apply turn writes
5. Handover
6. Output contract for close

## 1. Preconditions

Read BRIEF, PLAN, STATUS, RAID and the project's row in `PORTFOLIO.md` in the same turn, and quote the figures read now. Close only when every milestone in PLAN is DONE or DROPPED. When a milestone is still open, write nothing and say which milestones are open and what the next milestone date is. Ask one question: whether the user means to stop early (then the brief's kill criteria and a DROPPED milestone record apply, and that is a change record in `status`, not a closure) or to keep going. Closing an unfinished project is the user's decision and is never inferred.

## 2. The closure record

`assets/templates/closure.md` defines the sections. Fill each one from files read in this turn.

- Metric result against target: the BRIEF metric with its baseline, target and measurement date, then the measured value from STATUS or the file that holds it, then MET or NOT MET by arithmetic on those two numbers. When no measured value exists, write `unmeasured, measure by <date>` and do not give a verdict.
- Validated by: the person or test that confirmed the result in use, taken from a file. Where no file names one, write `UNKNOWN: not stated in <file>` and ask who confirms.
- Benefits: one line per benefit named in BRIEF. A benefit is accepted when the evidence is in the files and the user says so, not accepted when the evidence contradicts it, and DEFERRED when it cannot yet be judged. A DEFERRED benefit carries a review date and becomes one row under "Deferred benefits" in `PORTFOLIO.md`.
- Residual risks (accepted on closure approval): every RAID entry in state OPEN or WATCHING, listed for the user to accept. A risk is accepted only when the user says so; until then the line reads `awaiting acceptance`.
- Archive location: where the files rest. Default: they stay where they are, and nothing is deleted or moved.
- Lessons pointer: the path of the retrospective when one exists, otherwise `retrospective owed`.
- Checks not run and known limitations: every check the project did not run and every limitation the owner should know about, each with the reason; when there are none, write `not applicable: every planned check ran`.

## 3. The closure gate

Closure is a gate. The first turn writes nothing and ends with a preview of the record: each section as it would read, the exact paths of every file the apply turn will write, and the PORTFOLIO row. Any explicit yes from the user in a later turn approves it, and the yes is quoted verbatim in the closure record. A yes that names one risk or one benefit approves only that item.

## 4. What the apply turn writes

Only these, and only after the approving turn:

- `<notes-root>/project/CLOSURE.md`, from the template, with the quoted approval.
- The project's row in `PORTFOLIO.md`: state CLOSING when a benefit is DEFERRED, otherwise CLOSED, plus one Deferred benefits row per DEFERRED benefit.

Make a `.bak-YYYY-MM-DD` copy of `PORTFOLIO.md` before changing it (the date of the apply turn; add `-2` when the name is taken). Read both files back and quote the line count or md5 from the same turn (DESTINATIONS rule 4). No other file changes.

## 5. Handover

After the write, say that `close-session` runs next and unmodified, and that `retrospective` is owed when the closure record says so. Do not run either. The last line of the apply turn names the closure path in full and the next skill.

## 6. Output contract for close

| Mode | Writes | Fields | Last line of the reply |
|---|---|---|---|
| `close`, turn 1 | nothing | the closure record as it would read (metric result against target with the verdict, benefits, residual risks awaiting acceptance, archive location, lessons pointer), every file path in full | `Awaiting approval: closure on <closure path>; deferred benefit rows on <portfolio path>.` |
| `close`, apply turn | `CLOSURE.md` with the approval quoted; the project row and any Deferred benefits rows in `PORTFOLIO.md`, after a `.bak-YYYY-MM-DD` copy of it | echo of the approval, files written, line count or md5 read-backs | `Closure written and verified at <closure path>. Next: run close-session.` |
| `close`, refused (a milestone is open, or a precondition fails) | nothing | the open milestones or the failed precondition, with the dates read this turn, and one question | `Nothing was written. Close needs <what>.` |
