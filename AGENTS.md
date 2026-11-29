# Reproducing the EvaAgent study

Read `README.md` first for the repository layout. This file gives the commands
and fixed settings for reproducing the paired Frama-C/Eva study. Do not execute
the analyzed C programs.

## Study

The study compares default Frama-C/Eva with two LLM prompt settings:
`conditions_only` and `code_block`. The code-block prompt includes up to 41
source lines from an enclosing control statement. Both settings use
`qwen3-coder-next` for one round and at most six diagnostic decisions per
target.

## Requirements and setup

- Linux x86-64 for the bundled Frama-C installer.
- Python 3, Git, and `uv`.
- Network access to download Frama-C and the official case studies.
- A root-level `soclaas.env` file containing `SOCLAAS_BASE_URL`,
  `SOCLAAS_API_KEY`, and `SOCLAAS_MODEL`. Keep credentials private and never
  print or commit them.

From the repository root, run:

```bash
./scripts/run-deadline-study.sh
```

The script installs the pinned Frama-C 33.0 bundle in `baseline/.tools/`,
checks out the official Frama-C case studies at revision
`4a852abb5661b35ea69d328fcdd50ba8764c6990` under
`codebases/frama-c-case-studies/`, creates `.venv-study/`, then runs the
baseline and both prompt settings. It refuses to overwrite existing study
output directories. Preserve existing evidence and choose fresh output paths
if adapting the script for a rerun.

To run the manual positive control after Frama-C has been installed:

```bash
python3 experiment/positive_control.py
```

To compile the report:

```bash
cd report
tectonic --keep-logs --keep-intermediates --color never main.tex
```

## Fixed evaluation settings

- Subjects: 29 configured harness targets across jsmn (2), mini-gmp (25), and
  libmodbus (2). Default Eva completes on 28. The mini-gmp `reuse` target times
  out and is excluded from the paired evaluation.
- Machine model: 32-bit x86 for jsmn and mini-gmp, x86-64 for libmodbus.
- Eva limits: 300 seconds wall time and 2,048 MiB per-process virtual address
  space.
- LLM: `qwen3-coder-next`, one round, at most six diagnostics per target in
  stable source order, and at most 4,096 output tokens. Reasoning effort and
  temperature are unset.
- Actions: static split, dynamic split, split cases, loop unrolling, widening
  hint, or stop.
- Prompt comparison: conditions-only uses the diagnostic and nearby control
  conditions. Code-block adds up to 41 numbered lines from the smallest
  enclosing control statement, with documented fallback behavior in
  `experiment/context.py`.

## Expected saved-study results

The tracked processed summary is in `report/prompt-comparison/`. It records 28
paired targets, 3,151 summed baseline runtime alarms, and 163 calls per prompt
setting. Each setting targeted 136 runtime alarms and 27 logical properties.
Neither setting resolved or introduced a runtime alarm, and the logical-property
diagnostics were unchanged. These are the results from the saved run. Model
responses are not deterministic, so a fresh run may not reproduce the exact
call-level counts or outcomes.

## Where to look

- Configurations: `experiment/study-deadline.json` and
  `experiment/study-deadline-conditions.json`.
- Runner, prompts, validation, and context construction: `experiment/`.
- Processed results and report tables: `report/prompt-comparison/`.
- Raw logs and transcripts for the reported runs: `results/report-run-evidence.zip`.
  Extract it from the repository root to restore the recorded paths. Newly
  generated run directories under `results/` remain ignored by Git.
- Frama-C case-study source manifest: `codebases/README.md`.

Do not edit the frozen configurations or upstream case-study sources when
reproducing the reported run. If a command fails, report its error and the
versions in use. Do not silently substitute a model, source revision, Frama-C
version, or resource limit.
