# handoff in detail

[All skills](../README.md) · [Short version](../handoff/README.md) · [The protocol](../handoff/SKILL.md)

Prose lets a decision you made and a suggestion you liked read the same, and a few sessions later a plan nobody committed to is treated as settled. `handoff` keeps them in separate labelled sections, and a linter checks the snapshot against the rules.

**On this page:** [why this shape](#why-this-shape) · [measure_savings.py](#measure_savingspy) · [session_watch.py](#session_watchpy) · [lessons](#lessons-from-using-it) · [files](#files)

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/glance-handoff-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/glance-handoff-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/glance-handoff-dark.svg">
    <img src="art/glance-handoff-light.svg" alt="handoff at a glance. Run it with: /handoff, [next objective]. Writes: one snapshot, eight labelled sections. Depends on: nothing, pairs with critique, retrospective." width="100%">
  </picture>
</p>

## Why this shape

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/handoff-decided-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/handoff-decided-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/handoff-decided-dark.svg">
    <img src="art/handoff-decided-light.svg" alt="Where an idea goes in the snapshot. If you committed to it, DECIDED. If you did not and it is clear where it came from, PROPOSED. If its origin is unclear, PROPOSED with the mark origin-uncertain." width="100%">
  </picture>
</p>

- **DECIDED and PROPOSED** carry the most weight. Once an idea lands well in conversation, it is tempting to write "we're doing X". When in doubt, the snapshot claims less.
- **UNVERIFIED** exists for long sessions. Past roughly 30 turns, the snapshot must say that it was written late and may have dropped early decisions. The linter checks for that line.
- **PATTERN** makes handoffs add up across a project. It draws on the critique log and the retro journal where they exist, so it needs no capture step of its own.
- **STATE** carries line and byte counts, so the next session can see that a file changed after the snapshot was written.

After writing, a review skill checks the snapshot itself where one is installed. Serious findings are fixed and the rest are listed.

`SKILL.md` has the exact line shape for each section and the full rule set.

## measure_savings.py

It checks the structure and the counts, and it can compare a snapshot with a prose recap. No saving has been measured here, so none is claimed.

Run these from the root of this repository:

```bash
# Section caps, a single FIRST line, header shape and the long-session UNVERIFIED rule
python handoff/tools/measure_savings.py your-handoff.md --lint

# Recount STATE's lines and bytes from the files on disk and flag any drift
python handoff/tools/measure_savings.py your-handoff.md --state-check --base-dir /path/to/project

# Compare with a prose recap of the same content, by a fixed characters-per-token estimate
python handoff/tools/measure_savings.py your-handoff.md --compare prose-equivalent.md
```

`--state-check` verifies the file rows in STATE, which are those with a version and `<n>L <n>B`. Installs and processes have nothing on disk to check, so it skips them.

## session_watch.py

A hook that counts your turns in code. A `CLAUDE.md` rule alone cannot do this, because Claude has no turn counter and its sense of elapsed conversation is what degrades as a session grows.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/handoff-turns-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/handoff-turns-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/handoff-turns-dark.svg">
    <img src="art/handoff-turns-light.svg" alt="A session of 40 turns as a folded strip. The first signal comes at turn 25, a session counts as long at about turn 30, and the second signal comes at turn 35." width="100%">
  </picture>
</p>

The hook states the count, and `CLAUDE.md` says what to do about it. [The set-up page](../handoff/CLAUDE_md-snippet.md) has both halves.

Four facts from the [hooks reference](https://code.claude.com/docs/en/hooks) shaped the code:

- **It runs on `UserPromptSubmit`.** Claude Code adds plain text from this event to the context before the model answers. A `Stop` hook runs after the reply.
- **Every message is a statement of fact.** Text framed as a system command can trip prompt-injection defences.
- **It is quick.** The event allows 30 seconds and the set-up page asks for 10. The hook filters lines before parsing any, and stops reading once its last signal has fired.
- **The count is a floor.** The transcript lags the live conversation, so every message says "at least".

### Check that it works

A working hook and a broken one both stay silent until turn 25, so test it with a real transcript from `~/.claude/projects/<project-slug>/*.jsonl`:

```bash
echo '{"transcript_path":"/path/to/transcript.jsonl","session_id":"check-1"}' \
  | HANDOFF_WARN_TURNS=1 python3 handoff/tools/session_watch.py
```

You should see one line that begins `Session state:`. Use a new `session_id` each time, because each signal fires only once per session.

> [!NOTE]
> On any error the hook does nothing, because a hook that raises could block your prompt. That also makes silent failure possible, so run the check again after a Python upgrade or a settings change.

## Lessons from using it

- **Claimed savings went unmeasured.** This skill carried a savings figure of its own until December 2026. It was removed because nothing had measured it.
- **The reviewer's own output went unchecked.** When this skill's example snapshot was finally linted, it failed twice, with an invalid `session-length` value and a three-line FIRST against a cap of one.
- **Wrapper code got less scrutiny than the payload.** Two installer defects shipped that way. The hook is wrapper code too, so its tests cover the failure paths more heavily than the normal one.
- **A hook failed silently.** A journal-capture hook in another skill stopped working, and it was noticed only when a file showed a stale date. A hook that fails silently now ships with a check.
- **Two proposals came up twice without being applied.** Write the snapshot about two-thirds of the way through a session, and have the next session restate STATE before acting. Both are now rules in `SKILL.md`.
- **Several personas added tokens and no content.** A handoff transfers state and leaves judgement to the review step. The schema is what made it work.

## Files

```
SKILL.md                        the protocol
example-handoff.md              a sanitised worked example, with a v3.0 header
CLAUDE_md-snippet.md            session-length set-up: config, hook registration, verification
tools/measure_savings.py        lint, state check, compare
tools/session_watch.py          UserPromptSubmit hook: turn counting and handoff signals
tools/test_measure_savings.py   23 tests
tools/test_session_watch.py     33 tests
evals/evals.json                three regression cases, fixtures in evals/fixtures/
evals/results-2026-10.md        one run per case, with and without the skill, on an earlier version
```
