# Profiles

A profile is the label recorded for a project at intake (PRD FR-01): software, ml-research, data-analysis, writing, skill-building, personal-programme, or other. The file name is the label: PRD FR-01's "ML research" is `ml-research`, "data analysis" `data-analysis`, "skill" `skill-building` and "personal programme" `personal-programme`; BRIEF and PORTFOLIO record the file-name form. The label picks the siblings for the outside-view estimate (FR-05) and fills the profile column of `PORTFOLIO.md` (FR-09). The kernel serves every profile; a profile file is optional.

A profile file changes kernel defaults for one kind of project. It never removes a principle, a gate, an approval sentence or an evidence rule, and it never lowers a tier. Where a profile and a kernel reference disagree, the kernel wins and the conflict is reported.

## When a profile file may be written

1. At least two projects of that profile have been governed by groundwork, and the file cites records from them. A file built from one project says so in its Evidence section and carries `status: provisional`.
2. It ships with an eval in `evals/evals.json` that runs the same fixture with and without the profile. The profile is kept only when the profile arm passes at least two expectations that the kernel arm fails in every run, with at least two runs per arm; otherwise it is removed, not kept as inert text. Expectations written from the profile's own items measure whether the defaults transfer, not whether the project goes better; the Eval section says which kind it ran.

## File format

`references/profiles/<label>.md`, sections in this order, each item one line with its evidence:

| Section | Content |
|---|---|
| Applies to | one sentence defining the label, and two examples of projects it covers |
| Tier hints | which of the six axes tend to score high for this kind of project, and why |
| Milestone defaults | milestone shapes to propose in `plan`, in order, each with its done-when test |
| Risk and assumption seeds | RAID rows to offer at the pre-mortem, as candidates the owner keeps or drops |
| Estimate basis | the reference class and any measured estimation ratio, with its source |
| Done-when patterns | verification forms that suit this kind of work |
| Recurring decision topics | the decisions that usually need an ADR in this kind of project |
| Life-cycle coverage | optional: the stages that `audit` and `retrofit` report as one Found row each, with kernel labels and verdicts; a missing record is a finding, never a new gate |
| Evidence | the governed projects and record files each item comes from |
| Eval | the eval id and its kernel and profile scores |

Every item cites `<file>:<line>` in a governed project's records, or is marked `STATED` with who stated it. An item the kernel already says is not repeated.

Load: in `init`, `plan`, `audit` and `retrofit`, after the kernel references, when a file for the project's profile exists.
