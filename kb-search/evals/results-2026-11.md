# kb-search evaluation results, November 2026

kb-search against grep, measured on 2026-11-22 on the author's own notes. The notes are
private, so a clone of this repository cannot repeat the run. It can check the scorer with
`python tools/eval_kb.py --selftest` and confirm that `tools/index.py` and `tools/search.py`
are the files the run used, by md5.

## Method

The corpus was 257 files of handoffs, retrospectives and critique logs. 24 questions were
written from those files, each with a gold section (a file and a heading), and the question
set was pinned by md5, together with the decision threshold, before `eval_kb.py` existed and
before any search ran.

- kb-search ranked chunks with its own `search_domain` function and default excerpts. The run
  built one in-memory index over all three folders, while `search.py` searches one domain per
  call, because each question's folder would be unknown to someone asking it.
- grep scored a chunk by the number of the question's content words it contains as
  case-insensitive substrings, which is what `grep -i -F` per word finds, and took the top 5.
- The primary measure was recall@5, the share of questions whose gold section is in a
  retriever's top 5. Mean reciprocal rank and tokens returned were reported and decided
  nothing. Tokens are characters divided by 4.

The run executed under Python 3.15.2 and 3.12.10 with identical result files, and a second
agent that had read only the method recomputed the grep ranks, both recall figures, the
difference and the decision, and agreed on all four.

## Results

| Measure | kb-search | grep |
|---|---|---|
| recall@5, 24 questions | 0.792 (19) | 0.625 (15) |
| mean reciprocal rank within the top 5 | 0.618 | 0.373 |
| mean tokens returned per question | 829 | 183,154 |

The difference in recall@5 is 0.167, with a paired bootstrap 95 per cent interval of 0.042 to
0.333 (9,999 resamples, seed 20261122). kb-search found 4 questions that grep missed and grep
found none that kb-search missed, which gives an exact McNemar p of 0.125. Both retrievers
missed 5 questions.

## Limits

- 24 questions is a small set. The interval excludes 0, while McNemar's test on 4 discordant
  questions does not reach 0.05. The pre-registered decision compared the point estimate with
  a threshold of 0.10.
- One model drafted the questions while reading their gold sections, so a question may share
  words with its answer. Both retrievers are lexical, so this helps both, by an amount not
  measured.
- grep's token figure counts every line that matches any content word of the question. It is
  the cost of an unranked multi-word grep and a ceiling, since an agent that greps one rare
  word reads far less.
- 8 of the 24 questions concern one experiment, because most retrospectives of the period
  belong to it.

## Files the run used

| File | md5 |
|---|---|
| `tools/eval_kb.py` | 6600fa63 |
| `tools/index.py` | 00098b2e |
| `tools/search.py` | d0933877 |
