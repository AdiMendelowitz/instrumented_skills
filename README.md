<h1>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/hero-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/art/hero-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/art/hero-dark.svg">
    <img src="docs/art/hero-light.svg" alt="instrumented_skills. A folded crane carries six skills, one on each part: critique, retrospective, handoff, kb-search, close-session and groundwork. The seventh, claims-check, is a folded speech bubble that stands apart." width="100%">
  </picture>
</h1>

[![ci](https://github.com/AdiMendelowitz/instrumented_skills/actions/workflows/ci.yml/badge.svg)](https://github.com/AdiMendelowitz/instrumented_skills/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

**Six Claude Code skills that work from a written record of earlier sessions, and a seventh that checks code comments.**

Without a record, a plan that was only proposed soon reads like one that was agreed, and a defect found on Monday is found again on Thursday.

[Quick start](#quick-start) · [The skills](#the-skills) · [How they connect](#how-they-connect) · [The rules](#the-rules-they-follow) · [Where files go](#where-files-go) · [Reference](docs/REFERENCE.md)

## Quick start

On macOS or Linux:

```bash
git clone https://github.com/AdiMendelowitz/instrumented_skills
cd instrumented_skills
./install.sh
```

On Windows, in PowerShell:

```powershell
git clone https://github.com/AdiMendelowitz/instrumented_skills
cd instrumented_skills
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Open Claude Code in any project and run `/critique README.md`. Change the file, run it again, and the second review starts from the first one's log.

The Python tools need Python 3.10 or later, and claims-check needs 3.12.

## The skills

<p>
  <a href="critique/"><picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/card-critique-phone-dark.svg"><source media="(max-width: 600px)" srcset="docs/art/card-critique-phone-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/art/card-critique-dark.svg"><img src="docs/art/card-critique-light.svg" alt="critique: reviews a file and rechecks its last findings"></picture></a>
  <a href="retrospective/"><picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/card-retrospective-phone-dark.svg"><source media="(max-width: 600px)" srcset="docs/art/card-retrospective-phone-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/art/card-retrospective-dark.svg"><img src="docs/art/card-retrospective-light.svg" alt="retrospective: turns a journal into lessons with evidence"></picture></a>
  <a href="handoff/"><picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/card-handoff-phone-dark.svg"><source media="(max-width: 600px)" srcset="docs/art/card-handoff-phone-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/art/card-handoff-dark.svg"><img src="docs/art/card-handoff-light.svg" alt="handoff: keeps decisions apart from suggestions"></picture></a>
  <a href="kb-search/"><picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/card-kb-search-phone-dark.svg"><source media="(max-width: 600px)" srcset="docs/art/card-kb-search-phone-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/art/card-kb-search-dark.svg"><img src="docs/art/card-kb-search-light.svg" alt="kb-search: ranks past logs without a model call"></picture></a>
  <a href="close-session/"><picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/card-close-session-phone-dark.svg"><source media="(max-width: 600px)" srcset="docs/art/card-close-session-phone-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/art/card-close-session-dark.svg"><img src="docs/art/card-close-session-light.svg" alt="close-session: closes a session and writes the next prompt"></picture></a>
  <a href="groundwork/"><picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/card-groundwork-phone-dark.svg"><source media="(max-width: 600px)" srcset="docs/art/card-groundwork-phone-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/art/card-groundwork-dark.svg"><img src="docs/art/card-groundwork-light.svg" alt="groundwork: plans a project and recomputes its status"></picture></a>
  <a href="claims-check/"><picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/card-claims-check-phone-dark.svg"><source media="(max-width: 600px)" srcset="docs/art/card-claims-check-phone-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/art/card-claims-check-dark.svg"><img src="docs/art/card-claims-check-light.svg" alt="claims-check: finds comments that the code contradicts"></picture></a>
</p>

Each skill works on its own.

> [!IMPORTANT]
> One step of claims-check sends your Python files to the model provider behind your Claude Code login.

The thinking behind the first six is on the blog, in [Skills That Remember](https://blog.adimendelowitz.dev/skills/intro.html).

## How they connect

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/loop-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/art/loop-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/art/loop-dark.svg">
    <img src="docs/art/loop-light.svg" alt="The loop: read the last log, do the work, write the log. The next session starts by reading that log." width="100%">
  </picture>
</p>

Solid red arrows are records. Dashed blue arrows are signals.

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/connect-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/art/connect-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/art/connect-dark.svg">
    <img src="docs/art/connect-light.svg" alt="How six of the skills connect. Records: critique sends its log, retrospective its journal and handoff its snapshots to kb-search, and critique sends its run counts to retrospective. Signals: handoff asks critique for a review, and critique and handoff may start a short retrospective." width="100%">
  </picture>
</p>

## The rules they follow

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/rules-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/art/rules-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/art/rules-dark.svg">
    <img src="docs/art/rules-light.svg" alt="Five rules. critique: every old finding becomes fixed, still present or withdrawn. retrospective: a finding is a claim plus evidence. handoff: decided and proposed never overlap. groundwork: variance is the target date minus the baseline date. kb-search ranks with BM25: the sum over words of ln(1 + (N - n + 0.5) / (n + 0.5)) times 2.5 f / (f + 1.5 (0.25 + 0.75 L / A)), where N is the number of pieces of text, n those with the word, f its uses in this piece, L the length of the piece and A the average length." width="100%">
  </picture>
</p>

## Where files go

<p>
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/art/files-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/art/files-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/art/files-dark.svg">
    <img src="docs/art/files-light.svg" alt="Where files go. In your project, the notes folder holds retros, handoffs and prompts for you to read. The .claude folder holds logs and journals for the skills." width="100%">
  </picture>
</p>

Name your notes folder in `CLAUDE.md` under "Where internal files live". If you don't, the skill asks once, writes that section for you and gives you the line for `.gitignore`.

## Go further

- [Optional hooks](docs/REFERENCE.md#optional-hooks) that capture journal lines and count turns
- [Other ways to install](docs/REFERENCE.md#other-ways-to-install), including one skill at a time
- [Tests](docs/REFERENCE.md#tests) and [adapting the skills](docs/REFERENCE.md#adapting-to-your-setup)

By [Adi Mendelowitz](https://adimendelowitz.dev). [MIT licence](LICENSE). Questions and bugs go in a [GitHub issue](https://github.com/AdiMendelowitz/instrumented_skills/issues).
