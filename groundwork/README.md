<h1>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/groundwork-title-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/groundwork-title-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/groundwork-title-dark.svg">
    <img src="../docs/art/groundwork-title-light.svg" alt="groundwork, folded as a house" width="100%">
  </picture>
</h1>

**Project governance that writes its brief, plan, risks, decisions and status to files, and recomputes the status from those files before it reports a position.**

[All skills](../README.md) · [In detail](../docs/groundwork.md) · [The protocol](SKILL.md) · Version 0.9.4-draft, tools need Python 3.10 or later

## Quick start

From the root of this repository:

```bash
./install.sh groundwork
```

On Windows, run `.\install.ps1 -Skills groundwork`.

Open a project and run `/groundwork audit this project`. An audit writes nothing. It lists each gap and labels the evidence behind it, for example MEASURED or UNKNOWN.

## What it builds

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/groundwork-house-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/groundwork-house-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/groundwork-house-dark.svg">
    <img src="../docs/art/groundwork-house-light.svg" alt="The project files as a house. The brief holds the outcome you can measure and the plan the dated milestones. Above them, RAID holds risks, assumptions, issues and dependencies, and decisions hold why each choice was made. The status is worked out again from the files below it. The roof is the portfolio, which ranks all your projects." width="100%">
  </picture>
</p>

A low-stakes project gets one charter file in place of the five.

## Seven things to ask for

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/groundwork-modes-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/groundwork-modes-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/groundwork-modes-dark.svg">
    <img src="../docs/art/groundwork-modes-light.svg" alt="The seven modes. For a new project: init takes an idea to a brief and a go or no-go, plan sets milestones for the next horizon, status recomputes the position and the variance, close records the outcome against its target. For a project that already exists: audit reports the gaps and changes nothing, and retrofit proposes the missing files, then writes the batches you approve. For all your projects: portfolio is the weekly review." width="100%">
  </picture>
</p>

`status` and a weekly `portfolio` review refresh their own computed fields without asking. Everything else is shown to you first and waits. Batches and plan changes need an exact sentence, such as `APPROVE batch B1`, and the reply prints it for you.

## What has been measured

I tested single rules on a few runs each. The runs show that a rule reaches the reply. They cannot show that a project governed this way goes better. The numbers are in the [results page](evals/results-2026-11.md).

One known limitation is that an audit can state a finding outside its labelled rows. Read such a finding as unlabelled.

## Read more

- [Sizes, change control, profiles, evaluation and limits](../docs/groundwork.md)
- [How to write a profile](references/profiles/README.md)
