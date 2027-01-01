<h1>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/critique-title-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/critique-title-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/critique-title-dark.svg">
    <img src="../docs/art/critique-title-light.svg" alt="critique, folded as a magnifying glass" width="100%">
  </picture>
</h1>

**A file review that reads its own last log before it starts, so the second pass reconciles what the first one found.**

[All skills](../README.md) · [In detail](../docs/critique.md) · [The protocol](SKILL.md) · Version 2.13, depends on nothing

## Quick start

From the root of this repository:

```bash
./install.sh critique
```

On Windows, run `.\install.ps1 -Skills critique`.

In Claude Code, run `/critique docs/plan.md "a plan the team can execute this week"`. The words in quotes tell it what the file is for. You get:

- a summary of at most five lines, then the findings
- a patched copy, `plan.v2.md`
- the command that puts the copy in place

Your file is never overwritten. In a git repository the copy goes to `prepared/` in your [notes folder](../README.md#where-files-go).

## What happens in a run

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/critique-stages-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/critique-stages-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/critique-stages-dark.svg">
    <img src="../docs/art/critique-stages-light.svg" alt="The eight stages of a critique run, 0 to 7: checklist, size and the last log, lenses and old findings, attack the file, rank the findings, patch a copy and test it again, suggest additions, gate and write the log. The log written in stage 7 is read in stage 1 of the next run." width="100%">
  </picture>
</p>

Every old finding comes back as FIXED, STILL-PRESENT or WITHDRAWN.

Five lenses always run: purpose, evidence, falsification, pre-mortem and red team. The file's type adds one more set.

## How much it spends

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/critique-budget-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/critique-budget-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/critique-budget-dark.svg">
    <img src="../docs/art/critique-budget-light.svg" alt="What a run may spend. One file under 300 lines: 5 tool calls to review and at most 8 findings. 300 to 1,500 lines, or two to five files: 10 calls and 12 findings. Over 1,500 lines, or six or more files: 20 calls and 18 findings." width="100%">
  </picture>
</p>

Writing the patch, its checks and the log come on top. A run that finds no defect is a valid result, so the model has no reason to invent one.

## Read more

- [Where the log lives, council mode, and changing the lenses](../docs/critique.md)
- [Test your own changes to the skill](evals/README.md)
- [One run per test case, with and without the skill](evals/results-2026-10.md), on an earlier version
