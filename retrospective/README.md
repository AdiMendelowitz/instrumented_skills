<h1>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/retrospective-title-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/retrospective-title-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/retrospective-title-dark.svg">
    <img src="../docs/art/retrospective-title-light.svg" alt="retrospective, folded as an arrow that turns back" width="100%">
  </picture>
</h1>

**Retros built from a journal of marked lines, where no lens reports a finding it cannot point to.**

[All skills](../README.md) · [In detail](../docs/retrospective.md) · [The protocol](SKILL.md) · Version 1.16, depends on nothing

## Quick start

From the root of this repository:

```bash
./install.sh retrospective
```

On Windows, run `.\install.ps1 -Skills retrospective`.

1. While you work, ask for a line in the journal:

   ```
   /retrospective log reports DECISION: move the nightly job to 04:00 | expect: no lock timeouts this week
   /retrospective log reports FRICTION: the lock timed out twice
   ```

2. At the end of the week, run `/retrospective run reports`. The word after the command is a slug, the short name of the project.

With the optional [Stop hook](../docs/retrospective.md#automatic-capture), you type only the marked part and the hook copies it into the journal. It makes no model call.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/retrospective-markers-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/retrospective-markers-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/retrospective-markers-dark.svg">
    <img src="../docs/art/retrospective-markers-light.svg" alt="A journal line, unfolded: the marker DECISION, then what you chose, then the outcome you expect after expect. The five markers: DECISION, you choose something. EVENT, something happened. RESULT, an outcome is known. FRICTION, something slowed you down. WIN, something worked and is worth repeating." width="100%">
  </picture>
</p>

## How big is the retro?

The journal lines since the last retro set the size. A lens is one point of view, and each fan has one pleat for each lens.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/retrospective-size-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/retrospective-size-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/retrospective-size-dark.svg">
    <img src="../docs/art/retrospective-size-light.svg" alt="The journal sets the size of the retro. Up to 15 lines: a mini-retro with 2 lenses. 16 to 60 lines: a medium retro with 4 lenses. 61 lines or more: a full panel with up to 8 lenses. Each retro ends in owned actions, and the next retro settles those first." width="100%">
  </picture>
</p>

Closing a project, or asking for a "full retro", also brings the full panel. Where the hook didn't run, the skill counts what the session and recent handoffs show too, and uses the larger number.

A decision is judged against its own `expect`, so a good decision with a bad outcome is still named as a good decision.

## Read more

- [The hook, storage, ground rules, the ACTIONS and LITE modes, and adapting](../docs/retrospective.md)
- [One run per test case, with and without the skill](evals/results-2026-10.md), on an earlier version
