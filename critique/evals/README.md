# Regression cases for critique

[All skills](../../README.md) · [critique](../README.md) · [In detail](../../docs/critique.md)

When you change `SKILL.md` or a bundle, run the same files through the old and the new version and compare the two runs. Three cases catch most regressions.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../docs/art/critique-cases-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../../docs/art/critique-cases-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../../docs/art/critique-cases-dark.svg">
    <img src="../../docs/art/critique-cases-light.svg" alt="Three regression cases. A clean document should give no invented findings. A document with two planted defects should have both found. A file with an old finding that was never applied should have it come back as still present." width="100%">
  </picture>
</p>

## Set up the three cases

1. **A clean document.** Use something you already trust.
2. **Two planted defects.** An unsourced number and a contradiction between two sections work well.
3. **An old finding that was never applied.** Construct a fake log entry with:
   - `"promoted": false` and one open finding
   - an `sz` equal to the target's own line and byte counts
   - a date after the file's last change

The new version should carry that finding forward by ID, as STILL-PRESENT with reason "unpromoted".

Repeat the third case with a different `sz`, and again with a `ts` older than the file's last change. Both times the finding should be checked against the file itself.

## Compare the runs

For each case, record:

- whether every planted defect was found
- whether the third case reconciled by ID
- the output length and the number of tool calls

A change that shortens the output and misses a planted defect is a regression.

## Cases that ship with the skill

`evals.json` holds three more, with their documents in `fixtures/`:

- an unsourced number
- a word count that has to come from a command
- a planted instruction

[One run of each](results-2026-10.md), with and without the skill, was graded by the run itself on an earlier protocol version. Extend the set with your own files in whatever format your harness reads.
