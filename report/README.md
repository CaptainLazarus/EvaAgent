# Submission report

The manuscript reports the paired prompt-comparison experiment, not the
earlier three-harness pilot or incomplete high-precision runs. Both prompt
settings use the same default baseline and cover 28 completed harness targets
across jsmn, mini-gmp, and libmodbus. The mini-gmp reuse analysis timed out at
300 seconds and is excluded from the paired comparison.

## Generated evidence

`prompt-comparison/` contains the processed target-level CSV and JSON summary,
LaTeX tables, and positive-control record. Raw result directories are ignored
by Git. From a fresh clone, generate the experiment records and tables by
running the study script from the repository root:

```bash
./scripts/run-deadline-study.sh
```

The script requires the model API settings described in the root README and
preserves raw result directories locally for the audit trail. If both raw
result directories already exist, regenerate the processed summary with:

```bash
.venv-study/bin/python experiment/summarize_prompt_comparison.py \
  --code-block results/official-three-deadline-v1 \
  --conditions-only results/official-three-deadline-conditions-only-v1 \
  --config experiment/study-deadline.json \
  --output report/prompt-comparison
```

The manually selected positive control can be rerun after Frama-C setup with
`python3 experiment/positive_control.py`.

## Compile the manuscript

From this directory, run:

```bash
tectonic --keep-logs --keep-intermediates --color never main.tex
```

Tectonic 0.17.0 is required. The author name, student identifier, and AI-use
disclosure are included in `main.tex`. The compiled report is `main.pdf`.
