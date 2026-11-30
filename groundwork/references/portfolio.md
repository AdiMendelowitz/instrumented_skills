# Portfolio

Load in `portfolio` mode. The portfolio layer answers one question: which of the user's projects to work on this week, given a limit on concurrent work. It is the only weekly chore in groundwork; per-project STATUS is updated at session end, and tiers are re-scored at milestone boundaries.

## Contents

1. The file and its home
2. States and the WIP limit
3. Weekly review
4. Ranking rule
5. Loose ends
6. Deferred benefits
7. What the review writes
8. Output contract for portfolio and loose ends

## 1. The file and its home

`PORTFOLIO.md` is one file per person, at the path the "Where internal files live" table records under `portfolio` (for example `ops/groundwork/PORTFOLIO.md`). It is private operating data: it never enters the skill package, a repository or a Project. When the file is unreachable on the current surface (claude.ai with no folder), say so, read only what the user pastes, and write nothing. Copy `assets/templates/portfolio.md` when the file does not exist, after the user approves the preview that shows its path.

The review touches this file and no other. It reads other files only to refresh the next milestone, next milestone date and last touched cells (from each project's own status block and that file's date) and never edits a project's own files.

## 2. States and the WIP limit

States: IDEA, ACTIVE, PAUSED, BLOCKED, CLOSING, CLOSED. The WIP limit counts projects at tier T2 or T3 in state ACTIVE; T1 projects are listed, reported and unlimited. The default limit is 3, a design choice with no external source, and it lives in the file under "WIP limit".

Report the count as `WIP <n> of <limit>`, name the projects counted, and give the room left. When the count exceeds the limit, say by how many and propose a state change for one project; propose only, since moving a project out of ACTIVE is the user's decision.

## 3. Weekly review

Before the review, run `<skill>/tools/status_check.py --portfolio <PORTFOLIO.md>` on the user's own machine (`py -3 -I` on Windows; add `--root-map <Windows prefix>=<mounted path>` only where the project paths are mounted under another prefix). A full weekly review runs it with `--write`; a question about one part of the portfolio runs it without. Read-only, it compares each reachable row with its project STATUS and flags profile cells that are not labels; with `--write` it also copies each reachable project's next milestone, its date and last touched from that project's own status block, after a verified backup, and prints the changes, the backup and the md5. Quote its output; unreachable rows are listed and do not fail the review.

Three steps, adapted from the Getting Things Done weekly review.

1. Get clear: list the loose ends and ask for nothing new unless the user offers it.
2. Get current: refresh the next milestone, next milestone date and last touched cells with `--write` and report each row's next milestone date against today. Milestone dates come from each project's own documents through `--write`; never type one by hand, and never edit a state or tier the user has not stated.
3. Get creative: list IDEA rows and anything PAUSED for more than 60 days (a design choice), as questions for the user and not as actions.

Then rank (section 4), report the WIP count, append one line to the weekly review log, and end with the output-contract line.

## 4. Ranking rule

Applied to rows in state ACTIVE, in this order. The order is a design choice informed by the priority rules surveyed in Hopkins et al. (2007).

1. Drop any row whose `kill criteria met (yes/no)` cell reads `yes`. The criteria themselves stay in the project's BRIEF; the user sets the cell, and the review never judges whether a criterion is met. List the dropped row apart as `dropped: kill criteria met` with the cell quoted, and propose closing or pausing it. A cell reading `no` keeps the row in.
2. Order the rest by `next milestone date`, earliest first.
3. Break ties by `remaining hours`, fewest first; a cell reading `unknown` sorts last.
4. Break remaining ties by tier, higher tier first.

State the rule used in one line above the list, so the user can override it. Quote the dates read from the file in this turn.

## 5. Loose ends

A loose end is sub-day work with a "done when" test and no other control (`references/tailoring.md`, section 3). Add a row only when the user supplies or agrees a done-when test that someone could check. When the user names the item and gives the test, add the row without asking for an hours estimate: the explicit request and the test are the only controls a loose end needs, and the hours rule in `references/tailoring.md` governs only work that groundwork routes itself. When the user gives no test, write nothing, ask for the test in one question and do not ask about hours; work with no test belongs in a brief.

## 6. Deferred benefits

A closed project whose benefit review is still due keeps one row under "Deferred benefits" with a review date. The weekly review lists every row whose review date is on or before today and asks whether the benefit can now be judged.

## 7. What the review writes

A question about one part of the portfolio (the WIP count, the ranking, the loose ends) is answered read-only from the file, with no log line and no refreshed cells. Only a full weekly review, requested as such, writes the log line.

- Without approval: the weekly review log line and the next milestone, next milestone date and last touched cells refreshed by `--write`, since all are computed from files read in the same turn.
- Written when the user asks in plain words (a loose end, a state change, a new project row): exactly that change, and nothing else in the file. Several such changes previewed together form portfolio batch `P<n>`, applied by `APPROVE batch P<n>` as the whole message.
- Never: a project's state change, tier change or kill-criteria outcome that the user did not state.

After a write, read the file back and quote the line count and md5 (DESTINATIONS rule 4).

## 8. Output contract for portfolio and loose ends

| Mode | Writes | Fields | Last line of the reply |
|---|---|---|---|
| loose end (sub-day work with a done-when test, `portfolio` mode) | one row in `PORTFOLIO.md` under loose ends, only when a done-when test exists; otherwise nothing | the item and its done-when test | `Loose end added: <item>; done when: <test>.` or, when nothing was written, `Loose end: <item>; done when: <test>. Nothing was written.` |
| `portfolio` | for a full weekly review: the log line and the next milestone, next milestone date and last touched cells refreshed by `--write` in `PORTFOLIO.md`; a state change, project row or loose end only when the user asks for it in plain words | rule used, ranked list with dates, rows dropped for met kill criteria, WIP count against the limit, due deferred benefits | `Ranked: <names in order>. WIP <n> of <limit>. Logged in <PORTFOLIO.md path>.` |
