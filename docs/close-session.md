# close-session in detail

[All skills](../README.md) · [Short version](../close-session/README.md) · [The protocol](../close-session/SKILL.md)

`close-session` runs four phases in order. On a groundwork project it refreshes the project's status first, and it lists leftover files before it writes the handoff.

**On this page:** [the phases](#the-phases) · [the cleanup sweep](#the-cleanup-sweep) · [the cleanup tool](#the-cleanup-tool) · [adapting](#adapting-this-skill) · [files](#files)

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/glance-close-session-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/glance-close-session-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/glance-close-session-dark.svg">
    <img src="art/glance-close-session-light.svg" alt="close-session at a glance. Run it with: /close-session. Limit: two rounds, for each critique loop. Works best with: retrospective, critique, and handoff." width="100%">
  </picture>
</p>

## The phases

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/close-session-phases-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/close-session-phases-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/close-session-phases-dark.svg">
    <img src="art/close-session-phases-light.svg" alt="What close-session runs, in order: phase 0 refreshes the status of a governed project, phase 1 looks back, phase 2 challenges the retro, the cleanup sweep lists leftover files, phase 3 checks everything and writes the handoff, and phase 4 writes the next prompt." width="100%">
  </picture>
</p>

- **Phase 0** runs only where groundwork governs the project.
- **Phase 1** runs the short LITE retro at an ordinary close. It runs a full one when the session ended a project milestone, when you ask for it, or when the last full retro is seven or more days old or has no date. Closing a project milestone always brings the full panel.
- **Phase 2** critiques a full retro and corrects it. The short one skips this phase.
- **Phase 3** gives the documents to a reader that did not see them being written, and turns what it finds into the handoff. Where that isn't possible, a second cold read stands in and the close says so.
- **Phase 4** writes the next session's prompt, critiques it, and prints the message that starts it.

The skill asks before it writes anything new into your folders.

## The cleanup sweep

The sweep looks for backups, copies and caches that are no longer needed. It writes a list to `prepared/cleanup.md` in your notes folder and **deletes nothing itself**.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/close-session-sweep-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/close-session-sweep-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/close-session-sweep-dark.svg">
    <img src="art/close-session-sweep-light.svg" alt="How leftover files are removed on Windows. The sweep lists files and deletes nothing. You keep the line CLEANUP: yes in the start message. You run the tool, which checks each file again. The files are removed, and any file it cannot confirm is skipped." width="100%">
  </picture>
</p>

A file is listed only when there is evidence that it is safe to lose:

- its content is in git history
- a later version has landed at its destination
- it is a cache that can be rebuilt

If you keep the `CLEANUP: yes` line in the start message, the next session hands you the command that removes the listed files. In a cloud project, it removes the listed files in the project's shared folder itself, after it checks each one again.

## The cleanup tool

`tools/run-cleanup.ps1` removes the files on the list. It checks each one again when you run it, skips anything it can't confirm, and logs what it did. It needs Windows. On macOS and Linux you get the list and no command.

Its test is a manual one for Windows PowerShell 5.1, and CI does not run it:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File close-session\tools\test-run-cleanup.ps1 -Work <new folder>
```

## Adapting this skill

Decide the notes folder first, as [Where files go](../README.md#where-files-go) describes. Install `handoff` as well, because the handoff checks use its `tools/measure_savings.py`.

## Files

```
SKILL.md                             the protocol: environment detection, budget, phases, save and verify, the close
references/design-rationale.md       the evidence behind each choice, for when a rule looks unmotivated
references/session-start-template.md the shape of the Phase 4 prompt
tools/run-cleanup.ps1                removes the files on an approved cleanup list
tools/test-run-cleanup.ps1           its manual test, for Windows PowerShell 5.1
evals/evals.json                     three regression cases, fixtures in evals/fixtures/
evals/results-2026-10.md             one run per case, with and without the skill, on an earlier version
```
