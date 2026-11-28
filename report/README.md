# Report draft

`main.tex` is a first-draft scaffold, not a completed report. It uses the
handout's required `\documentclass[sigconf]{acmart}`. Pending text and tables
must be replaced with actual implementation details and measurements.

## Build

Use an existing TeX installation with `acmart` and its dependencies:

```bash
cd ~/Projects/CS6215/project/report
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

Alternatively upload `main.tex` and `references.bib` into an Overleaf project
using the ACM template. This machine had neither `latexmk` nor `pdflatex`
when the scaffold was created; no compilation or PDF page count is claimed.

## Target length

| Content | Approximate pages |
| --- | ---: |
| Abstract and introduction | 0.75 |
| Analysis task and Eva baseline | 0.75 |
| Proposed workflow and implementation | 1.50 |
| Evaluation design | 1.25 |
| Results and case studies | 1.50 |
| Discussion and threats | 1.00 |
| Related work | 0.75 |
| Conclusion, AI disclosure, artifact link | 0.50 |
| **Target main text** | **8.00** |

The final main text must be 6–10 pages including figures, tables, appendices,
and AI Usage Statement. References may occupy at most one additional page.
The scaffold itself is not padded to reach that length. Check final pagination.

## Decisions still open

- Specific runtime-error class(es), three projects, and bug/fix revision pairs.
- Supported analysis entry points, environment models, and coverage checks.
- Allowed LLM actions, model, budgets, and stopping conditions.
- Strength of the Eva baseline and bounded non-LLM tuning comparator.
- Whether repair is implemented; measure it separately if it is.
- Alarm matching, deduplication, independent adjudication, and repeat count.

## Experimental boundaries

- Keep bug-fix patches, fixed revisions, and answer-revealing issue text outside
  the evaluated agent workspace. Also restrict repository history and network
  access as appropriate; merely hiding one file does not prevent leakage.
- Freeze prompts after pilot cases. Do not tune them using main-study answers.
- Freeze source, environment assumptions, entry points, and checked categories
  for configuration comparisons. Record every accepted action and analysis run.
- Report final LLM bug detection separately from Eva's raw alarm detection.
- Count false dismissals explicitly. Keep unresolved and unreviewed alarms
  distinct from false positives; do not use the LLM as the sole ground truth.
- Report failures, timeouts, excluded subjects, and total workflow resources.
- Use fixed revisions to investigate specific alarms, not to label all remaining
  warnings as false positives. A disappearing warning alone is not a repair proof.

The existing Linux function harnesses are exploratory pilots, not three
independent real-world codebases. No main-study results are asserted here.
