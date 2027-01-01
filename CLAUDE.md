# instrumented_skills

Claude Code skills, one folder each. A skill must work when only its own folder is installed.

- `DESTINATIONS.md` is the master copy of the rules on where files go. The skills that
  write files repeat rules 1 to 6 word for word, so change the master and every copy together. CI compares them.
- Python tools use the standard library only and run on Linux and Windows.
- Run the tests with `python -m pytest -q` in `handoff/tools`, `kb-search/tools`, `claims-check/tools` and
  `retrospective/scripts`, and the groundwork self-tests as its README shows.
- State a number only with the run that measured it.

## Where internal files live

This repository holds no session notes. Put your own table in `CLAUDE.local.md`, which is
gitignored.
