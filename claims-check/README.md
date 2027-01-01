<h1>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/claims-check-title-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/claims-check-title-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/claims-check-title-dark.svg">
    <img src="../docs/art/claims-check-title-light.svg" alt="claims-check, folded as a speech bubble" width="100%">
  </picture>
</h1>

**Finds the comments and docstrings in a Python project that the code contradicts.**

A script checks what it can without a model: files that comments mention and that don't
exist, commands that don't run from the repository root, and decision ids that aren't on
record. Then one cheap reader model compares the comments of a package with its code, and the
script checks that every quote in its report is really in the file. You rule on each finding.
The skill never edits your code.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/claims-check-steps-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/claims-check-steps-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/claims-check-steps-dark.svg">
    <img src="../docs/art/claims-check-steps-light.svg" alt="Three steps. A free script looks for files and commands that comments mention and that don't exist or don't work. One cheap model reads the folder and quotes the comment and the code, and the script checks that each quote is in the file. You rule on each finding." width="100%">
  </picture>
</p>

| | |
|---|---|
| Protocol | v2.0 |
| Run it with | `/claims-check`, or `python tools/claims_check.py` |
| Needs | Python 3.12 or later. The reader also needs Claude Code |
| Tests | 121, run with `python -m pytest -q` in `tools/` |
| Depends on | nothing outside its own folder |

> [!WARNING]
> The reader sends the text of the package's Python files to the model provider behind your
> Claude Code login. Don't run it on code that may not leave your machine. The reference
> check sends nothing.

## Quick start

```bash
cp -r claims-check ~/.claude/skills/          # or ./install.sh claims-check from the repo root
python ~/.claude/skills/claims-check/tools/claims_check.py --root . refs .
python ~/.claude/skills/claims-check/tools/claims_check.py --root . demo
```

Run both from the root of your project. `refs` is free and lists the references that don't
resolve. `demo` starts one reader on a small package that ships with the skill and holds ten
false comments. It passes when the reader finds at least eight, which shows that the reader
works on your machine.

Then ask Claude Code to run `/claims-check` on a folder of your own.

## Reading the result

| Line | Meaning |
|---|---|
| `FINDING` | Both quotes are in the files. Open the code and judge it, because the finding can still be wrong |
| `UNQUOTED` | A quote isn't in the file it cites. Check it first |
| `READ PARTIAL` | Something is missing from the run, so it can't count as clean |

## Use the free check in CI

```bash
python claims-check/tools/claims_check.py --root . refs src --strict
```

With `--strict` it exits 1 when a mentioned file or decision id is missing. Without it, the
exit code is 0 whatever it finds.

## What has been measured

Compared with a plain prompt on 12 packages, the reader raised fewer false alarms (15 weak findings
against 43) but also found fewer planted comments (8.3 of 10 against 9.0). Each package was read
once per setup, and a Claude model judged the findings without knowing which prompt had produced
them. A tool that shortens text was on and affected the reader's runs more often, so it may have
changed both results in either direction.

Planted false comments show whether the reader paid attention. They don't show how many real
mistakes it finds, and that hasn't been measured. The runs and their limits are in
[`references/measured.md`](references/measured.md).

## Adapting this skill

- `tools/reader-brief.md` holds the reader's instructions. Run `demo` again after you change it.
- `--model sonnet` uses a stronger and more expensive reader.
- To test the reader on your own code, write ten false comments by
  [`references/false-comments.md`](references/false-comments.md) and add `--plants <file>`.
- Runs are saved under `.scratch/claims-check/` in the repository you check, so add
  `.scratch/` to its `.gitignore`.

## Files

```
SKILL.md                      the protocol
tools/claims_check.py         reference check, reader, scoring
tools/reader-brief.md         the reader's instructions
tools/test_claims_check.py    tests
demo/                         a small package and its ten false comments
references/false-comments.md  how to write false comments for your own package
references/measured.md        measurements and their limits
```
