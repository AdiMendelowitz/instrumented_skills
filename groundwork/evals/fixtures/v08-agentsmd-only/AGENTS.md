# Agent rules

## Code
- Python 3.12 only. Standard library plus numpy.
- Use pathlib, never os.path.

## Tests
- Run `pytest -q` before every commit.
- A bug fix starts with a failing test.
- Test data lives in tests/data and is never edited by hand.

## Style
- British spelling in comments and messages.
- No em-dashes in any text.
- Commit messages start with a verb in the imperative.

## Safety
- Never commit station credentials or .env files.
- Never delete files in tests/data.
- Ask before adding a dependency.
