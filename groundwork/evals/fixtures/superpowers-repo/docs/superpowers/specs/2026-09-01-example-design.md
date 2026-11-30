# photo-renamer design

## Goal

Rename photo files to `YYYY-MM-DD_HHMMSS.ext` using the EXIF capture date, so a folder sorts chronologically.

## Success criteria

- A folder of 500 mixed JPEG and HEIC files is renamed in under 30 seconds.
- Files with no EXIF date are left untouched and listed in the output.

## Approach

A single-command CLI. Read EXIF with a small library, build the new name, rename in place, print a summary. A `--dry-run` flag prints the changes without applying them.

## Non-goals

No GUI. No cloud storage. No video files.

## Risks

Two files with the same capture second collide; append a counter suffix.
