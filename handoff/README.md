<h1>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/handoff-title-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/handoff-title-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/handoff-title-dark.svg">
    <img src="../docs/art/handoff-title-light.svg" alt="handoff, folded as a paper plane" width="100%">
  </picture>
</h1>

**A schema for the end of a session, so "here's where we left off" can be checked.**

[All skills](../README.md) · [In detail](../docs/handoff.md) · [The protocol](SKILL.md) · Version 3.6, depends on nothing

## Quick start

From the root of this repository:

```bash
./install.sh handoff
```

On Windows, run `.\install.ps1 -Skills handoff`.

1. At the end of a session, run `/handoff "finish the parity report"`. The snapshot goes to `handoffs/` in your [notes folder](../README.md#where-files-go).
2. Open the next session by asking Claude to read that file. It should restate where things stand before it acts.

See a [worked example](example-handoff.md).

## What goes in a snapshot

One square is one line, so the picture shows the most each section may hold.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/handoff-sections-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/handoff-sections-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/handoff-sections-dark.svg">
    <img src="../docs/art/handoff-sections-light.svg" alt="The eight sections of a handoff and the most lines each may hold. STATE 8: files, installs and running processes. DECIDED 10: what you committed to. PROPOSED 6: suggestions nobody has accepted yet. REJECTED 5: options you dropped, with the reason. OPEN 5: questions that block a next step. UNVERIFIED 5: claims nobody has rechecked. PATTERN 3: corrections that keep coming back. FIRST 1: the next action, ready to run." width="100%">
  </picture>
</p>

DECIDED and PROPOSED matter most. An idea you liked stays in PROPOSED until you commit to it.

## Check a snapshot

From the root of this repository:

```bash
python handoff/tools/measure_savings.py your-handoff.md --lint
python handoff/tools/measure_savings.py your-handoff.md --state-check --base-dir /path/to/project
```

The first command checks the structure. The second recounts the files on disk and flags any difference.

## Know when to hand off

An optional hook counts turns in code and gives Claude the count at 25 turns and again at 35. A few lines in your `CLAUDE.md` make Claude tell you. [Set up both](CLAUDE_md-snippet.md).

## Read more

- [Why this shape, both tools in detail, and lessons from using it](../docs/handoff.md)
- [One run per test case, with and without the skill](evals/results-2026-10.md), on an earlier version
