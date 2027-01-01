# groundwork in detail

[All skills](../README.md) · [Short version](../groundwork/README.md) · [The protocol](../groundwork/SKILL.md)

`groundwork` plans, audits and governs a project of any kind, whether software, research, analysis, writing or a skill. Retros, handoffs, reviews and session close belong to the other skills here, and it hands each of them over when they are installed.

**On this page:** [three sizes](#three-sizes) · [status](#how-the-status-stays-honest) · [approvals](#what-needs-your-approval) · [profiles](#profiles) · [evaluation](#evaluation) · [limits](#known-limitation) · [adapting](#adapting-this-skill) · [files](#files)

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/glance-groundwork-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/glance-groundwork-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/glance-groundwork-dark.svg">
    <img src="art/glance-groundwork-light.svg" alt="groundwork at a glance. Run it with: /groundwork &lt;request&gt;, such as &quot;plan the next milestone&quot;. Modes: 7. Needs: Python 3.10 or later, for its tools." width="100%">
  </picture>
</p>

## Three sizes

groundwork scores a project from low to high on impact, irreversibility, uncertainty, complexity, exposure and coordination. The scores set the size, which can rise during a project and never falls.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/groundwork-tiers-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/groundwork-tiers-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/groundwork-tiers-dark.svg">
    <img src="art/groundwork-tiers-light.svg" alt="How the size is set. Two or more of impact, irreversibility and exposure high: T3, five files and three safeguards. One of those three high, or any two of the six scores: T2, five files. Otherwise T1, one charter file." width="100%">
  </picture>
</p>

T1 is the usual size for a solo project. The three safeguards at T3 are a traceability matrix, a release and rollback plan, and a written acceptance of the risks that remain.

## How the status stays honest

`tools/status_check.py` recomputes every computed field of the status block from the project files and prints the difference. A status claim therefore comes from files read in that turn.

An audit opens each finding with one evidence label. The five labels are MEASURED, STATED, RECONSTRUCTED, INFERENCE and UNKNOWN.

Where a project already uses GSD or Superpowers for its software phases, groundwork reads their folders, never writes them, and maps its own files onto theirs.

## What needs your approval

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/groundwork-approvals-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/groundwork-approvals-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/groundwork-approvals-dark.svg">
    <img src="art/groundwork-approvals-light.svg" alt="What needs your approval. A go or no-go, a baseline or closing a project: any clear yes. A batch of files: APPROVE batch B1. A change to a baselined plan: APPROVE change CR-1." width="100%">
  </picture>
</p>

The reply gives you the id. An exact sentence counts only when your message holds nothing but such sentences. The reply that asks for one shows you in full what it approves.

## Profiles

A profile adds defaults for one kind of project. Two ship, and both are provisional because each is built from one governed project.

- `skill-building` covers Claude skills and their evaluations.
- `ml-research` covers the machine-learning life cycle. In `audit` and `retrofit` it adds one row per stage, from framing to monitoring and security.

To add one, follow [the profile guide](../groundwork/references/profiles/README.md). It asks for evidence from at least two governed projects before a profile loses its provisional status.

## Evaluation

These numbers come from [the results page](../groundwork/evals/results-2026-11.md). I measured them on versions 0.9.0 to 0.9.2, on my Windows machine, between 2026-11-24 and 2026-11-30. Repeating them needs a Claude model.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/groundwork-evals-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/groundwork-evals-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/groundwork-evals-dark.svg">
    <img src="art/groundwork-evals-light.svg" alt="Three evaluations, two runs each way. Failure entries, eval 32: 6 of 6 expectations met with the rule, 2 of 6 without. Security and engine answers, eval 33: expectations 4, 5 and 6 met with the change, none of the three without. Life-cycle stages covered, eval 36: 11 of 11 with the profile, 1 of 11 without." width="100%">
  </picture>
</p>

- For evals 32 and 33 both runs agreed. The picture shows expectations 4, 5 and 6 of eval 33. Expectations 1 and 2 failed in all four runs because of two defects in the grader.
- Regression runs on 0.9.0, once each, gave 10 of 10 (eval 21), 13 of 13 (eval 3), 8 of 9 (eval 2) and 6 of 7 (eval 29). Both failures are the limitation below.
- One or two runs show that a default reaches the reply. They cannot show that a project governed this way goes better.
- The published text is not the evaluated text. Names of private projects were removed, the rules on where files go were shortened, and the version has moved to 0.9.4. None of those changes was evaluated.

## Known limitation

Audit and retrofit replies can leave a finding outside the labelled rows. It then carries no evidence label, so read it as unlabelled.

- Version 0.9.2 met the label rule in 1 of 6 runs.
- A stricter rule met it in 5 of 6 runs, but blind judges found unlabelled prose elsewhere in 4 of those 5. The count was therefore 1 of 6, and the change was not adopted.
- The judges saw the new rule's replies only, so the two counts of 1 of 6 come from different tests.

## Adapting this skill

A table named "Where internal files live" records where a project keeps its notes. groundwork reads it from `CLAUDE.md` or from the `README.md` of the notes folder, and prefers the second. It writes its files under `<notes-root>/project/`. [`DESTINATIONS.md`](../DESTINATIONS.md) has the full rules.

The portfolio file lives wherever you keep data that spans projects.

## Self-tests

Run each from the root of this repository, for example `python groundwork/tools/lint_skill.py --selftest`.

- `lint_skill.py` runs 8 checks
- `load_bytes.py` runs 5
- `status_check.py` runs 155, or 154 with 1 skipped where the account can't create symlinks

`evals/` holds 33 eval cases with 21 fixtures, and 23 trigger cases. The linter also keeps `SKILL.md` under 24,000 bytes.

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
