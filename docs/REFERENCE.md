# Reference

[All skills](../README.md)

**On this page:** [connections](#how-each-connection-works) · [optional hooks](#optional-hooks) · [tests](#tests) · [where files go](#where-files-go-in-detail) · [installing](#other-ways-to-install) · [adapting](#adapting-to-your-setup)

**In detail:** [critique](critique.md) · [retrospective](retrospective.md) · [handoff](handoff.md) · [kb-search](kb-search.md) · [close-session](close-session.md) · [groundwork](groundwork.md) · [claims-check](../claims-check/README.md)

## How each connection works

Every connection is optional, and each skill works alone.

- **kb-search reads what the others write.** `critique` already reconciles a file against its own last log entry. With `kb-search` it can also ask whether the same root cause fired on another file. A retro can check whether an old action was ever done, and a handoff can look up what a past session settled.
- **critique's run counts feed the finance lens.** Every log entry has a `counters` block with calls, bytes, output characters, severities, and new and carried findings. `retrospective` can cite it as evidence for a cost finding. Without it, the lens uses the time between journal lines.
- **critique and handoff can start a short retro.** The signal is a problem that keeps coming back, such as a finding still present after two or more runs, or a handoff with a filled PATTERN section. The short retro, called LITE, writes a few journal lines. close-session starts it at every ordinary close.
- **handoff asks for a review of its own snapshot.** Serious findings are fixed and the rest are listed.

These skills stand apart from the diagram:

- `close-session` runs `retrospective`, `critique` and `handoff` in sequence, then writes the next session's opening prompt.
- `groundwork` keeps project records of its own, and hands a session to `handoff` and `close-session` when they are installed.
- `claims-check` keeps no log and calls no other skill. It saves its runs under `.scratch/claims-check/` in the repository it checks.

## Optional hooks

A hook runs automatically once it is registered in `settings.json`.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/hooks-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/hooks-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/hooks-dark.svg">
    <img src="art/hooks-light.svg" alt="When the two optional hooks run. You send a message and the prompt hook, for handoff, counts your turns. Claude replies, and the Stop hook, for retrospective, copies marked lines to the journal." width="100%">
  </picture>
</p>

- The [prompt hook](handoff.md#session_watchpy) belongs to `handoff`. Without it, you decide when a session is long enough to hand off.
- The [Stop hook](retrospective.md#automatic-capture) belongs to `retrospective`. Without it, you log each line yourself.

## Tests

The Python tools use the standard library only. On every push, CI runs on Linux and Windows with Python 3.12, 3.13 and 3.15.

- To run a test suite yourself, install `pytest` and run `python -m pytest -q` in `handoff/tools/`, `kb-search/tools/`, `claims-check/tools/` or `retrospective/scripts/`.
- The [groundwork self-tests](groundwork.md#self-tests) need no `pytest`.
- The [cleanup tool's test](close-session.md#the-cleanup-tool) is manual, for Windows only.

## Where files go in detail

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/notes-folder-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/notes-folder-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/notes-folder-dark.svg">
    <img src="art/notes-folder-light.svg" alt="How the notes folder is chosen. If CLAUDE.md names one, that folder is used. If not, the skill asks you once: it proposes data/notes/ when data/ is gitignored, and notes/ when it is not." width="100%">
  </picture>
</p>

- **Documents** are the retros, handoffs and session prompts. They go to a notes folder that your project's `CLAUDE.md` names under the heading "Where internal files live".
- **Without that heading**, the skill also writes it for you after its question, and gives you the `.gitignore` line.
- **Logs and journals** go under the project's `.claude/` folder.

[`DESTINATIONS.md`](../DESTINATIONS.md) holds the full rules.

## Other ways to install

One skill at a time, on macOS or Linux:

```bash
./install.sh critique kb-search
```

The same on Windows, in PowerShell:

```powershell
.\install.ps1 -Skills critique,kb-search
```

By hand, one folder per skill:

```bash
cp -r critique ~/.claude/skills/
```

- If Windows blocks the script, run `Unblock-File .\install.ps1` first.
- The scripts copy any skill they replace to `.claude/skills-backup` in your home folder.
- On a hosted chat surface with project instructions, upload the skill folder, or paste its `SKILL.md` and references into the project.

## Adapting to your setup

Each detail page has a section on the parts that depend on your environment, such as where logs live and how to add a lens: [critique](critique.md#adapting-this-skill), [retrospective](retrospective.md#adapting-this-skill), [kb-search](kb-search.md#adapting-this-skill), [close-session](close-session.md#adapting-this-skill) and [groundwork](groundwork.md#adapting-this-skill).
