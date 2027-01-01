# retrospective in detail

[All skills](../README.md) · [Short version](../retrospective/README.md) · [The protocol](../retrospective/SKILL.md)

`retrospective` keeps an append-only journal per project and turns it into a retro run by a panel of lenses. Each retro ends with owned actions, and the next one starts by settling them, so retros build on each other.

**On this page:** [the hook](#automatic-capture) · [storage](#storage) · [ground rules](#ground-rules) · [ACTIONS and LITE](#actions-and-lite) · [adapting](#adapting-this-skill) · [files](#files)

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/glance-retrospective-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/glance-retrospective-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/glance-retrospective-dark.svg">
    <img src="art/glance-retrospective-light.svg" alt="retrospective at a glance. Run it with: /retrospective run &lt;slug&gt;, also log, actions and lite. Lenses: 8 standing, at most 3 findings each. Depends on: nothing, pairs with critique, handoff." width="100%">
  </picture>
</p>

## Match the size to the stakes

A full panel on a routine weekly check-in spends structure the week does not need. A mini-retro on a project close-out leaves the questions that need a debate unasked.

At every size a facilitator hears the quieter perspectives before the dominant one, so the first findings do not set the direction for the rest.

## Automatic capture

A Stop hook, `scripts/retro_capture.py`, runs each time Claude finishes a turn. It uses the standard library only and makes no network or model call.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/retrospective-capture-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/retrospective-capture-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/retrospective-capture-dark.svg">
    <img src="art/retrospective-capture-light.svg" alt="The capture hook. Each time Claude finishes a turn, the hook looks for marked lines. A marked line goes to the journal, up to 20 a session. A decision with no expected outcome becomes a question for you. A session with no marker at all leaves one line in the error log." width="100%">
  </picture>
</p>

- Write each marker at the start of a line, in capitals. Leading spaces or a bullet are fine.
- `DECISION` lines count only when you wrote them. The other four count from either side of the conversation, with at most 8 a session from Claude.
- Each marker is written once per session, however many turns it stays on screen.
- A `DECISION` with no `| expect:` blocks the stop once, so that Claude can ask you for it. Set `RETRO_ASK=0` to turn the asking off.
- Once a week, if a project has 10 or more new lines and no retro for 7 days, the hook asks whether to run one.

### Register the hook

Add it to `settings.json`. If you already run other hooks, merge it into the `hooks` object.

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3",
            "args": ["/absolute/path/to/retrospective/scripts/retro_capture.py"],
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

- Use an absolute path. With `args` present, Claude Code runs the command [without a shell](https://code.claude.com/docs/en/hooks), so a `~` is not expanded and paths with spaces need no quoting.
- On Windows, set `command` to the full path of `python.exe`. A bare `python` can open the Microsoft Store stub, which gives no output and no error.

### Check that it works

When a session holds no marker at all, the hook writes one `zero-extract` line to `retro-log/capture-errors.log`. A hook that fires and writes nothing otherwise looks exactly like a broken one, and that gap went unnoticed in this skill's own development until hook v2.4. The hook is now at v2.5.

## Storage

```
<project>/.claude/retro-log/
  journal/<slug>.jsonl      append-only capture, manual or hook-written, never rewritten
  actions.jsonl             one line per action; a status update appends a new line, last wins
  retros/<slug>-<date>.md   optional byte-identical copies; the originals go to <notes-root>/retros/
  questions/<slug>.jsonl    gaps only the user can settle, drained one at a time
  capture-errors.log        hook diagnostics: true failures and zero-extract firings
```

- `<project>` comes from `$CLAUDE_PROJECT_DIR` or the folder the session runs in.
- The slug is the project folder's name in lower case, with hyphens for spaces. Set `RETRO_SLUG` to override it.
- `global` is a reserved slug for a retro across projects. It reads the project you run it from and writes to that project's notes folder.

## Ground rules

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/retrospective-verdicts-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/retrospective-verdicts-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/retrospective-verdicts-dark.svg">
    <img src="art/retrospective-verdicts-light.svg" alt="How a decision is judged. A good choice that went well is a good call. A good choice that went badly is a good call with bad luck. A bad choice that went well is a bad call with good luck. A bad choice that went badly is a bad call." width="100%">
  </picture>
</p>

- **Nobody is blamed.** The panel works under Kerth's Prime Directive, which assumes everyone did the best they could with what they knew at the time.
- **Decisions are judged on what was known.** Luck is named as luck.
- **Every finding needs an anchor.** That is a journal line, a file, a diff or a log entry. A finding without one is dropped.
- **Every finding is concrete.** If the change it asks for stays unclear after a brief look, it is rewritten or dropped.
- **Wins weigh as much as defects.** Each is named with what produced it, so it can be repeated on purpose.

## ACTIONS and LITE

`/retrospective actions [slug|all] [--overdue]` lists each action's latest status by due date and flags the overdue ones.

LITE is a small retro that `critique`, `handoff` or `close-session` starts. From `critique` and `handoff` it runs only when at least two of its five conditions hold, such as a finding that recurs across runs or a request for lessons. It writes up to 12 journal lines and at most one action, and it never convenes the panel. The conditions are in [`references/lite.md`](../retrospective/references/lite.md).

## Adapting this skill

- **Capture.** The hook is optional. Typing lines with `/retrospective log`, or asking for a sweep at the end of a session, is a complete way to use the skill.
- **The finance lens.** It uses whatever cost data exists. The run counts in a `critique` log are one source, your own tooling's metrics are another, and the time between journal lines is the fallback.
- **Your own persona.** Define it in your project config with a `name` and a `mandate`, following the example at the end of [`references/panel.md`](../retrospective/references/panel.md). It competes for a place on the panel under the same rules as a standing lens.
- **The lens set.** Edit `references/panel.md`. Each lens is a self-contained block of questions.

## Files

```
SKILL.md                    LOG, RUN, ACTIONS and LITE modes, storage schema, ground rules
references/panel.md         facilitator protocol, 8 lenses and the project-persona extension point
references/lite.md          the LITE trigger test and protocol, for paired skills
references/formats.md       the retro document template
scripts/retro_capture.py    Stop hook: deterministic marker extraction, no model call
evals/evals.json            three regression cases, fixtures in evals/fixtures/
evals/results-2026-10.md    one run per case, with and without the skill, on an earlier version
```
