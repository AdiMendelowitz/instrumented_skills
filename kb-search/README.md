<h1>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/kb-search-title-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/kb-search-title-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/kb-search-title-dark.svg">
    <img src="../docs/art/kb-search-title-light.svg" alt="kb-search, folded as an open book" width="100%">
  </picture>
</h1>

**Ranked search over your logs and notes for the questions no single grep term can answer.**

[All skills](../README.md) · [In detail](../docs/kb-search.md) · [The protocol](SKILL.md) · Version 1.2, standard library only, no model call

## Quick start

From the root of this repository:

```bash
./install.sh kb-search
```

On Windows, run `.\install.ps1 -Skills kb-search`.

Then go to the root of a project that has a retro journal, and search it:

```bash
python3 ~/.claude/skills/kb-search/tools/search.py --root .claude --domain retro-log --query "lock timeout nightly job"
```

`--root` holds your collections and `--domain` names the one to search. On Windows, use the full path to `python.exe`, because a bare `python` can open the Microsoft Store stub.

## Grep or kb-search?

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/kb-search-choice-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/kb-search-choice-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/kb-search-choice-dark.svg">
    <img src="../docs/art/kb-search-choice-light.svg" alt="Ask first whether one word would find the answer. If it would, use grep. If it takes several words together, kb-search returns passages with the best match first." width="100%">
  </picture>
</p>

Calling kb-search where grep would have answered is the mistake this skill is most exposed to. The [search policy](references/search_policy.md) has the full order.

The ranking formula, BM25, is drawn on the [main page](../README.md#the-rules-they-follow).

## Does it find more?

I tested it on 2026-11-22 with 24 questions about 257 files of my own notes. A model wrote the questions from those files before any search ran. A filled square means that the right section was in the top five.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../docs/art/kb-search-recall-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="../docs/art/kb-search-recall-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="../docs/art/kb-search-recall-dark.svg">
    <img src="../docs/art/kb-search-recall-light.svg" alt="24 questions about my own notes. kb-search put the right section in its top five for 19 of them, and grep for 15." width="100%">
  </picture>
</p>

The set is small, so read the gap as a good sign and no more. The notes are private, so a clone cannot repeat the run. The [results page](evals/results-2026-11.md) has the method, the statistics, the token counts and the limits.

## Read more

- [What the tools do, pointing it at your own files, and tuning](../docs/kb-search.md)
