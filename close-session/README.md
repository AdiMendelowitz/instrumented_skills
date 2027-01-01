<h1>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/close-session-title-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/close-session-title-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/close-session-title-dark.svg">
    <img src="../docs/art/close-session-title-light.svg" alt="close-session, folded as an envelope" width="100%">
  </picture>
</h1>

**End a session with a record the next one can act on from its first turn.**

[All skills](../README.md) · [In detail](../docs/close-session.md) · [The protocol](SKILL.md) · Version 1.21, works best with `retrospective`, `critique` and `handoff`

## Quick start

From the root of this repository:

```bash
./install.sh close-session retrospective critique handoff
```

On Windows, run `.\install.ps1 -Skills close-session,retrospective,critique,handoff`.

When a session is wrapping up, run `/close-session`. You get a five-line summary and a short message that opens the next session.

> [!IMPORTANT]
> Read the message before you paste it. Its first line starts the next session, and each further line gives an approval, such as `CLEANUP: yes`. Delete the lines you don't want to approve. The default for each one is printed underneath.

## What it writes

Each document builds on the one before it. An ordinary close writes a few journal lines instead of the retro. All of them go to your [notes folder](../README.md#where-files-go).

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/close-session-letter-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/close-session-letter-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/close-session-letter-dark.svg">
    <img src="../docs/art/close-session-letter-light.svg" alt="Each phase hands one document to the next: the retro and its corrected copy in retros, the checked handoff in handoffs, and the next prompt in prompts." width="100%">
  </picture>
</p>

Every file is read back after writing. A write that can't be verified is reported as unverified.

If `retrospective`, `critique` or `handoff` is missing, its phase runs at reduced quality and the close says so.

## Read more

- [Every phase, the cleanup sweep and its tool](../docs/close-session.md)
- [The evidence behind each choice](references/design-rationale.md)
- [The shape of the next prompt](references/session-start-template.md)
- [One run per test case, with and without the skill](evals/results-2026-10.md), on an earlier version
