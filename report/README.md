# Submission report

The manuscript reports the deadline prompt-comparison study, not the earlier
three-harness pilot or the incomplete high-precision matrix. The paired study
uses the same default baseline for both prompt arms and covers 28 completed
harness targets across jsmn, mini-gmp, and libmodbus; mini-gmp reuse timed out
at 300 seconds and is excluded from the paired alarm comparison.

## Generated evidence

`prompt-comparison/` contains the target-level CSV and JSON summary, the LaTeX
table, and PDF/PNG/SVG outcome figures. Regenerate them with:

```bash
.venv-study/bin/python experiment/summarize_prompt_comparison.py \
  --code-block results/official-three-deadline-v1 \
  --conditions-only results/official-three-deadline-conditions-only-v1 \
  --config experiment/study-deadline.json \
  --output report/prompt-comparison
```

The raw result directories are ignored by Git; preserve them locally for the
audit trail. `experiment/README.md` describes the limits and reproduction
commands.

## Compile the manuscript

From this directory, run:

```bash
tectonic --keep-logs --keep-intermediates --color never main.tex
```

Tectonic 0.17.0 is required. The author name, student identifier, and AI-use
disclosure are included in `main.tex`. The compiled submission version is
`main.pdf`.
