# Measured study report

The evaluation uses jsmn, mini-gmp, and libmodbus from the official Frama-C
case-study collection. `main.tex` documents the protocol and includes generated
results. Earlier historical-CVE plans are superseded by this precision study.

## Results and charts

After the study completes, run from the repository root:

```bash
.venv-study/bin/python experiment/summarize.py
```

Outputs:

- `results.html`: readable results with charts and interpretation;
- `data/study-results.csv` and `.json`: measurements and frozen configuration;
- `results-table.tex` and `results-discussion.tex`: generated report sections;
- `figures/runtime-alarms.*`: unresolved runtime-alarm comparison;
- `figures/workflow-time.*`: cost comparison, including failures;
- `figures/llm-trials.*`: each independent LLM trajectory's final result.

Each chart is available as PDF, PNG, and SVG. The generator refuses to publish
comparisons until every planned LLM trajectory has finished. Raw logs and source
snapshots are in `results/official-three-v1/`; the reproduction protocol is in
`experiment/README.md`.

## TeX manuscript

With an existing TeX installation containing `acmart`:

```bash
cd report
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

Author name, NUS email, student identifier, publication URL/commit, and the
student's final AI disclosure review are marked in the manuscript because
those details cannot be inferred. The current environment has no `pdflatex` or
`latexmk`, so the manuscript was not compiled and its final page count is not
claimed. Generated chart PDFs are ready for TeX inclusion.

## Interpretation

Alarm count is a workload/precision measure, not an adjudicated false-positive
rate. The study uses one model and selected entry points in three prepared
library snapshots. Global and LLM policies have different total budgets; both
outcomes and costs are reported. A failed analysis never establishes resolution.
The study does not establish whole-library safety, bug-detection accuracy or
known-bug retention.
