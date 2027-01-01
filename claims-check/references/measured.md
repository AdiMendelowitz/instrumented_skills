# What has been measured

The runs since 16 December used the reader brief that ships with the skill. Planted comments are invented mistakes, so the counts show attention. They are no estimate of how many real mistakes the reader finds.

| Date | What | Result |
|---|---|---|
| 10 Dec 2026 | one package of 944 lines, one run per model | Haiku found 9 of 10 planted comments for 0.042 USD; Sonnet found 10 of 10 for 0.342 USD |
| 16 to 17 Dec 2026 | this brief against a plain prompt: 12 packages, 3 Haiku runs each, a run passes at 8 of 10 planted comments | No detectable difference: 30 of 35 runs passed against 31 of 36, 0 points apart (95% interval -16 to +16). This brief cost about 45% more per pass (interval from 2% less to about twice as much) |
| 31 Dec 2026 | 47 scripts of a published study in 9 parts, Haiku | 83 of 90 planted comments found, 0.25 USD in all; of 12 other findings, 7 were real, 4 were rejected and 1 is a question |
| 31 Dec 2026 | this brief, a shorter one and a plain prompt on the same 12 packages, one Haiku run each with 10 planted comments and one without | See the next section |

## This brief against a plain prompt, 31 December 2026

| | This brief | Shorter brief | Plain prompt |
|---|---|---|---|
| Planted comments found, mean of 10 | 8.33 | 8.67 | 9.00 |
| Findings on the clean copies that hold | 59 | 76 | 63 |
| Weak findings on the clean copies | 15 | 28 | 43 |
| Runs that mention shortened text, of 24 | 18 | 19 | 2 |
| Cost of the 24 runs, USD | 3.17 | 3.82 | 2.17 |

- **Fewer false alarms than the plain prompt:** 2.33 fewer weak findings per package (interval 1.00 to 3.66 fewer).
- **Fewer planted comments found than with the plain prompt:** 0.67 fewer per package (interval 0.08 to 1.25 fewer).
- **Why this brief ships:** the shorter one had to raise no more weak findings than this one, by a rule fixed before the first run, and it raised 28 against 15. The rule compared the counts. That difference, 1.08 more per package, isn't clear by itself (interval from 0.13 fewer to 2.30 more).
- **Findings that hold:** no clear difference between this brief and the plain prompt. The shorter brief found more of them than this one, 1.42 more per package (95% interval 0.54 to 2.29).

A finding is weak when the package doesn't contradict the comment, or when a quote isn't in the file it cites. Claude (Opus) judged the 273 findings whose quotes were found, without knowing which brief had produced them. The intervals are 97.5% t intervals over 12 packages unless marked otherwise, so read them as somewhat narrower than they should be. With one run in each cell, luck between runs can't be told apart from differences between packages.

**A limit of both comparisons with a plain prompt:** all runs were behind a proxy that shortens text before the model sees it. In 28 of the 40 runs of the first comparison (36 with planted comments and 4 without) the reader with this brief mentioned a shortened brief or tried to recover it, against 0 of 40 with the plain prompt. This may have changed the results in either direction, and these tests can't show which.

**Isolation, probed in December 2026 with one Haiku run per setup:** a reader started inside a copy had its reads outside that copy refused. It didn't load the hooks of a `.claude/settings.json` one folder above. It did follow a `CLAUDE.md` inside the copy, which is why `read` copies only `.py` files. Whether it reads a `CLAUDE.md` in a folder above is unknown, so check the repository's own before a run.
