# Destinations (DESTINATIONS v2)

Identical across `retrospective`, `critique`, `handoff`, and `close-session`, and copied in full
into `groundwork/SKILL.md`. `retrospective`, `critique`, `handoff` and `close-session` carry
rules 1 to 6 in full inline, because the account copies ship without this file; this file is
the master copy they are checked against.

1. Resolve the write target from the project CLAUDE.md section "Where internal files live"
   (in Cowork, stage the project's CLAUDE.md to read it). If absent: notes root is
   `data/notes/` when `data/` is gitignored, else `notes/`; ask one question, then write
   `<notes-root>/README.md` and the CLAUDE.md block and hand over the `.gitignore` line.
   Never a folder named after a tool, never "Claude outputs".
2. Skill state (`actions.jsonl`, the journal, critique-log lines) is canonical under `.claude/`.
   On local Claude Code, write it there directly. On the Cowork device bridge `.claude/` is
   unreachable: never attempt or propose a `.claude/` write there, not even as a command handed
   to the user. Stage the lines at `<notes-root>/prepared/pending-<kind>-<date>.jsonl` and
   report "staged, not landed" with the expected post-append line count. That staged file is
   the final resting place on Cowork, not a step toward a later `.claude/` write.
3. Documents: retro to `<notes-root>/retros/`, handoff to `<notes-root>/handoffs/`, session
   prompt to `<notes-root>/prompts/`, filename per the project table, else the skill's own
   default. A copy under `.claude/` is byte-identical or absent (on Cowork, absent, per rule
   2). A critique patch stays beside its target, or in `<notes-root>/prepared/` when the
   target sits in a git working tree outside the notes root.
4. Delivery to a connected folder: write under `/mnt/user-data/outputs/`, commit with
   `device_commit_files` (`stagedPath` plus the exact `devicePath`), then re-stage and compare
   md5. Never `SendUserFile` while any folder is connected. `written: true` is not evidence.
   The bridge never writes under `.github/workflows/` or stages deeper than seven folders,
   and each commit uses a container file name not used before in the session.
5. No folder connected: write to the attached Project's docs as `claude/<same basename>`.
   With a folder connected, the device copy is the original and the Project doc a mirror.
6. Shell down (`no Plan9 drive shares mounted`): reads via `device_stage_files`, counts from
   Read line numbers labelled estimated, shell-only steps marked UNKNOWN and handed over as
   PowerShell 5.1, one command per line, marked untested. Local Claude Code has no bridge
   and no `SendUserFile`: write to the resolved path and read it back.
