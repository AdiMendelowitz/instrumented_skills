# Checkout test forensics

Re-analysis of the single-page checkout A/B test that Marlow Retail ran in July 2026. The test reported a 4.1% conversion lift and finance does not trust it. This project re-examines the raw events to say whether the lift is real.

## Layout

- `analysis/` Python scripts, numbered in the order they were written.
- `data-notes.md` what the vendor export contains and how it was loaded.
- `notes/` session handoffs.

## Approach

A sample-ratio check first, then a lift estimate with a sequential-testing correction rather than a plain t-test, because the vendor dashboard peeked at the result daily.

## Status

Events are loaded and counted per arm. The sample-ratio check has not been run.
