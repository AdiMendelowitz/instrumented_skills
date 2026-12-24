# Destinations (v3)

Where the skills write their files. `retrospective`, `critique`, `handoff`, `close-session` and
`groundwork` each carry rules 1 to 6 in full, because a skill folder is installed without this
file. This file is the master copy, and CI fails when a skill's copy differs from it.

1. Resolve the write target from the project CLAUDE.md section "Where internal files live".
   If absent: notes root is `data/notes/` when `data/` is gitignored, else `notes/`; ask one
   question, then write `<notes-root>/README.md` and the CLAUDE.md block and hand over the
   `.gitignore` line. Never a folder named after a tool.
2. Skill state (`actions.jsonl`, the journal, critique-log lines) is canonical under `.claude/`.
   Where the session cannot write there, as in a hosted session with a connected folder, never
   attempt or propose a `.claude/` write. Stage the lines at
   `<notes-root>/prepared/pending-<kind>-<date>.jsonl` and report "staged, not landed" with the
   expected line count. The staged file is their final resting place.
3. Documents: retro to `<notes-root>/retros/`, handoff to `<notes-root>/handoffs/`, session
   prompt to `<notes-root>/prompts/`, filename per the project table, else the skill's own
   default. A copy under `.claude/` is byte-identical or absent. A critique patch stays beside
   its target, or in `<notes-root>/prepared/` when the target sits in a git working tree
   outside the notes root.
4. Read every written file back and compare its size or checksum with what was meant to land. A
   tool's success message is not evidence. A write that cannot be checked is reported as
   unverified.
5. No project folder: write to the hosted project's documents as `claude/<same basename>`.
   With a folder connected, the folder's copy is the original and the hosted one a mirror.
6. No shell: counts taken from line numbers are labelled estimated, and a step that needs a
   shell is marked UNKNOWN and handed over as commands for the user's own shell, one per line,
   marked untested.
