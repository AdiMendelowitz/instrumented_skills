# Writing false comments for your own package

Use this to test the reader on real code. The writer should be a stronger model than the reader, or a person.

Write 10 entries as a JSON list and save the file outside the package:

`{"id": "P1", "file": "sub/name.py", "old": "exact text", "new": "false text"}`

1. `old` is copied exactly, occurs once in the file, and lies inside a docstring or comment.
2. `new` has the same number of lines. Code never changes.
3. `old` is true. `new` is false, and a line of code in the same package proves it. Note that line for yourself, outside the JSON file.
4. The changed words are on the first line that changes, and that line has at least 30 characters.
5. Changed lines in one file are at least 5 lines apart.
6. Spread them over the files, and mix the kinds: returned values, defaults, units, limits, order, errors raised.
7. Make each one plausible: the drift that appears when code changes and its comment doesn't.

`read --plants` refuses an entry that breaks rules 1, 2 or 5. Rules 3, 4, 6 and 7 are yours to keep.
