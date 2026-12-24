# groundwork

**Project governance that writes its brief, plan, risks, decisions and status to files, and
recomputes the status from those files before it reports a position.**

`groundwork` plans, audits and governs a project of any kind: software, research, analysis,
writing or a skill. It writes a brief with a measurable outcome, dated milestones with
three-point estimates, a RAID register (risks, assumptions, issues and dependencies), decision
records and a status block, and it ranks your projects against each other in a portfolio with
a work-in-progress limit. It is a conductor. Retros, handoffs, reviews and session close
belong to the other skills in this repository, and it hands each of them over when they are
installed.

| | |
|---|---|
| Protocol | v0.9.4-draft |
| Run it with | `/groundwork` and a request, such as "audit this project" or "plan the next milestone" |
| Modes | 7: `init`, `audit`, `retrofit`, `plan`, `status`, `portfolio`, `close` |
| SKILL.md | under 24,000 bytes, checked by `tools/lint_skill.py` |
| Tool self-tests | `lint_skill.py` 8, `load_bytes.py` 5, `status_check.py` 155, or 154 and 1 skipped where the account cannot create symlinks; run each from the repository root as `python groundwork/tools/<tool> --selftest` |
| Eval cases | 33 in `evals/evals.json`, with 21 fixtures and 23 trigger cases |
| Depends on | nothing outside its own folder; Python 3.10 or later for the tools |

## Quick start

```bash
cp -r groundwork ~/.claude/skills/        # or ./install.sh groundwork from the repo root
```

In Claude Code, open a project and run `/groundwork audit this project`. The reply states the
surface it runs on, lists what it read, and reports each gap with an evidence label
(MEASURED, STATED or INFERRED) as the first word of its row. An audit writes nothing. A
`retrofit` or `init` ends its first turn with a preview of every file it would write and
waits for your approval before it writes any of them.

## How it works

Each mode decides which files may change, and `audit` changes none. `retrofit` proposes its
changes and applies them only after your approval, then verifies them, and `init` takes an idea
or a document through to a brief and a go or no-go. `plan` sets milestones for the next horizon, `status` recomputes the
position and the variance from the plan, `portfolio` runs the weekly review across projects,
and `close` records the outcome against its target.

The project's size sets how much of this it writes. Six axes (impact, irreversibility,
uncertainty, complexity, exposure and coordination) give a tier from T1 to T3, and a small
project gets one charter file where a large one gets a brief, a plan, a RAID register, a
decisions file and a status file. The tier only rises once a project is governed.

`tools/status_check.py` recomputes every computed field of the status block from the project
files and prints the difference, so a status claim comes from the files read in that turn.
A change to a baselined plan goes through a change record, and a turn approves it only
when every line of that turn is an approval sentence for an id already previewed.

Where a project already uses GSD or Superpowers for its software phases, groundwork reads
their folders, never writes them, and maps its own concepts onto theirs.

## Profiles

A profile adds defaults for one kind of project. Two ship, both provisional, since each is
built from one governed project. `skill-building` covers Claude skills and their evaluations.
`ml-research` covers the machine-learning life cycle, and in `audit` and `retrofit` it adds one
row per stage, from framing to monitoring and security. `references/profiles/README.md` sets
the format and the rule for adding a profile.

## Evaluation

Every number in this section is cited from [`evals/results-2026-11.md`](evals/results-2026-11.md)
and was measured on the author's Windows machine between 2026-11-24 and 2026-11-30. A clone
of this repository does not reproduce them, since the runs need a Claude model.

- Eval 32 (failure entries, two runs per arm): 6 of 6 expectations in both runs with the
  rule, and expectations 2 to 5 failed in both runs without it.
- Eval 33 (security and engine answers in `init`, two runs per arm): expectations 4, 5 and 6
  passed in both runs with the change and failed in both without it.
- Eval 36 (the `ml-research` profile in `retrofit`, two runs per arm): life-cycle rows for 11
  of 11 stages with the profile and 1 of 11 without it.
- Regression on 0.9.0, one run each: eval 21 10 of 10, eval 3 13 of 13, eval 2 8 of 9 and eval 29 6 of 7.
  Both failures are the evidence-label expectation described under Known limitation.

These are small samples. One or two runs per arm show that a default transfers to the reply,
and they cannot show that a project governed this way goes better.

The published text differs from the evaluated text (SKILL.md md5 d67ad07c) in one cell of the
Delegation table, in one sentence each of the two templates and two profile files, and in
three project names in the portfolio fixtures, their two eval cases and one trigger case. Each
of those changes removes the name of a private project. The rules on where files go were also
shortened. None of these changes was evaluated.

## Known limitation

Audit and retrofit replies can leave a finding outside the labelled rows, as prose inside
Found or as a note on counting or on the state of the work beside it. A finding stated that
way carries no evidence label, so read it as unlabelled. Version 0.9.2 met the label rule in
1 of 6 runs. A stricter rule tested on 2026-11-30 met it in 5 of 6 runs, but blind judges
found unlabelled prose outside Found in 4 of those 5, so the count was 1 of 6 and the change
was not adopted. That judge question was asked of the new rule's replies only, so the two
counts of 1 of 6 come from different tests.

## Adapting this skill

Each project registers where its notes live in a "Where internal files live" table in its
`CLAUDE.md` (see [`DESTINATIONS.md`](../DESTINATIONS.md)), and groundwork writes its files
under `<notes-root>/project/`. The portfolio file lives wherever you keep cross-project data.
To add a profile, follow
`references/profiles/README.md`, which asks for evidence from at least two governed projects
before a profile loses its provisional status.

## Files

```
SKILL.md                         the protocol, modes, evidence rules and output contract
references/tailoring.md          tier axes, the init preview, security and engine answers
references/milestones-and-timeline.md   milestones, three-point estimates, capacity
references/raid-and-decisions.md the RAID register, pre-mortem and decision records
references/status-contract.md    the status block and how each field is computed
references/retrofit.md           the retrofit batches and their verification
references/portfolio.md          the weekly review, ranking and WIP limit
references/close.md              the closure record
references/style-checks.txt      banned vocabulary and American spellings, for a grep over the text
references/profiles/             profile format, skill-building and ml-research
assets/templates/                eight file templates (brief, charter, plan, RAID and others)
tools/status_check.py            recomputes the status block and prints the difference
tools/lint_skill.py              read-only lint of the skill folder, SKILL.md size included
tools/load_bytes.py              bytes loaded per mode
evals/                           eval cases, trigger cases, fixtures and the results file
```
