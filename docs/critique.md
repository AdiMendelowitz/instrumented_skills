# critique in detail

[All skills](../README.md) · [Short version](../critique/README.md) · [The protocol](../critique/SKILL.md)

`critique` reviews a document, a prompt, a code file or a set of files that belong together. Every run appends a line to a log, and the next run on the same target reads that line first.

**On this page:** [old findings](#what-happens-to-an-old-finding) · [fixes and council mode](#what-gets-fixed-and-council-mode) · [the log](#where-the-log-lives) · [applying every finding](#applying-every-finding) · [lenses](#changing-the-lenses) · [files](#files)

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/glance-critique-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/glance-critique-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/glance-critique-dark.svg">
    <img src="art/glance-critique-light.svg" alt="critique at a glance. Run it with: /critique &lt;file&gt;, [purpose] [council]. Lenses: 5 always on, one more set per file type. Depends on: nothing." width="100%">
  </picture>
</p>

## What happens to an old finding

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/critique-old-findings-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/critique-old-findings-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/critique-old-findings-dark.svg">
    <img src="art/critique-old-findings-light.svg" alt="What happens to an old finding. If the file has not changed since the last run, every old finding is still present. If it has changed, each one is checked against the file and comes back as fixed, still present or withdrawn." width="100%">
  </picture>
</p>

The log records the file's size and the time it was read, which is how the next run knows that nothing has changed. A patch you never applied therefore comes back as still present.

A finding that is still present after two or more runs points at the process. Where `retrospective` is installed, critique then starts its short LITE retro.

## What gets fixed, and council mode

Findings carry a severity from SEV1, which defeats the file's purpose, to SEV3, which is cosmetic.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/critique-rules-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="art/critique-rules-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/critique-rules-dark.svg">
    <img src="art/critique-rules-light.svg" alt="Two rules. The patched copy holds the fixes for SEV1 and SEV2, and SEV3 goes to the backlog. Council mode is one size up, plus every matching set of lenses, plus a panel of roles." width="100%">
  </picture>
</p>

Add the word `council` for a harder review of something important, as in `/critique docs/plan.md "a plan the team can execute this week" council`. Each role on the panel applies its own test. Among them are a data scientist, a tech lead and an architect.

## Adapting this skill

### Where the log lives

- **In Claude Code**, the log is `${CLAUDE_PROJECT_DIR}/.claude/critique-log/<slug>.jsonl`, one file per target.
- **In a hosted session that can't write to `.claude/`**, the line is staged in `prepared/` in your notes folder, and the reply says so.
- **On a hosted chat surface**, the log lives in memory. One general index covers targets that span projects, and a project index covers the rest. Give a project its own index only when it has enough history to make that worth it.

### Applying every finding

To have it apply everything on every run, add a standing fix-everything line to the project's `CLAUDE.md`. Without that line, ask for it when you run the skill.

### Changing the lenses

Each bundle file is a self-contained set of lens definitions, so you can add, remove or reword one without touching the others. When you introduce a new file type, add a signature row to the P2 table in `SKILL.md`.

The five always-on lenses are never dropped, so keep them off the list of lenses that can be dropped at the cap.

## Regression testing

Run a fixed set of files through the old and the new version whenever you change `SKILL.md` or a bundle. The [regression cases](../critique/evals/README.md) page shows how.

## Files

```
SKILL.md                     the protocol: stages P0 to P7, tiers, budgets, log schema
code.md                      lens bundle for source files
docs.md                      lens bundle for prompts and process documents
systems.md                   lens bundle for architecture and design docs, with a finance section
ml.md                        lens bundle for model and analytics write-ups
multifile.md                 lens bundle for documents that reference each other
evals/README.md              the regression-testing method
evals/evals.json             three ready cases, fixtures in evals/fixtures/
evals/results-2026-10.md     one run per case, with and without the skill, on an earlier version
```
