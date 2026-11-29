# Eva numerical-analysis baseline

A small, non-AI baseline for C numerical analysis. It records what Frama-C Eva
proves, leaves unresolved, or reports as a possible runtime error. It does not
implement the proposed LLM policy or the experimental abstract debugger.

Earlier Linux analyses and their result records are preserved under
[`archive/legacy-baseline/`](../archive/legacy-baseline/). They are historical
exploration and are not used by the current submission experiment.

## Run

From this directory:

```bash
python3 run.py
```

Eva 33.0 is already extracted into `.tools/frama-c` on the current machine.
On another Linux x86-64 machine, first run:

```bash
python3 setup.py
python3 run.py
```

Setup downloads only the official Frama-C 33.0 Arsenic bundle (~256 MB), verifies
its recorded SHA-256, and extracts the relocatable binary locally. It does not
run the bundle's installation script, create global symlinks, require sudo,
compile OCaml, install a GUI integration, or download Heurix. Python 3.11+, bash,
the bundle's extraction utilities, and a working GCC-compatible C preprocessor
are needed. Tested on Linux x86-64 with GCC available.

An existing installation can be selected explicitly:

```bash
python3 run.py --frama-c /path/to/frama-c
```

The runner checks the version before analysis. Change a separate configuration
file intentionally if comparing another release; don't mix versions silently.

## What is measured

Pipeline: C source + entry/input assumptions + configuration → Eva → logs,
abstract values, assertion statuses, runtime-error alarms, and coverage.

| Subject | Purpose | Observed result with Eva 33.0 defaults |
|---|---|---|
| `range_safe.c` | Input in `[0,10]`, add two, check bounds | Assertion valid |
| `table_unsplit.c` | Correlated array reads, difference always 10 | Assertion unknown |
| `table_split.c` | Same computation with built-in `split i` | Assertion valid |
| `assertion_false.c` | Deliberately false assertion | Assertion invalid |
| `division_alarm.c` | Divisor can be zero | Possible division-by-zero alarm |

The split case is a **manual precision control**, not an AI method. These are
synthetic smoke subjects, not evidence of generalization or a sufficient project
evaluation. The table example is adapted from the Eva manual's value-partitioning
example. Its safety follows by enumerating the three input values.

`Frama_C_interval` describes possible analysis inputs; the C programs are never
executed. Entry point is `main`, machine model `x86_64`; these tiny programs have
no external application libraries. Eva uses its bundled models for its helper.
Source assertions are properties to check, not trusted input restrictions. Eva
can nevertheless use an assertion to reduce states after checking it: values
printed later may be conditional on that assertion. In particular, the unsplit
example's final `difference = 10` does **not** mean its assertion was proven.
Read the assertion status, not just the final values.

The default profile leaves Eva's precision settings at the pinned version's
defaults. The optional controlled profile isolates the cvalue domain and sets
state superposition and automatic loop unrolling to zero:

```bash
python3 run.py --profile cvalue-controlled
```

**Cvalue is richer than a pure interval domain.** Do not call these experiments
an interval-only baseline. The controlled profile is not a replacement for the
default-profile comparison.

## Outputs and limits

Each invocation creates a new `results/<UTC timestamp>/` directory containing:

- `environment.json`: exact version, executable, selected configuration, OS.
- `config.json`: configuration snapshot.
- `summary.json` and `summary.csv`: per-subject metrics.
- One directory per subject: source snapshot/hash, command, stdout/stderr, and
  structured result.

Metrics include assertion counts (valid/unknown/invalid), Eva's runtime-alarm
count (`alarms`), reached/total statements, wall time, Linux child peak RSS in
KiB, exit status, and completion/timeout/failure status. **Assertion warnings
are separate from Eva's runtime-alarm count.** A zero runtime-alarm count is
not a statement that every assertion is valid. Unknown is not a confirmed bug.

Runs are sequential, with a 30-second wall timeout and 1 GiB address-space limit
per process. Timeout kills the process group, including preprocessing children.
Peak RSS comes from Linux `wait4`, not total system memory; the address-space
limit is not an aggregate process-tree memory cap. Timing includes startup and
preprocessing and is not a statistically robust performance benchmark.

Missing metrics stay null/empty. A nonzero exit, timeout, or missing assertion
summary is not treated as a successful zero-alarm result. Partial metrics may
still be present; filter by status before comparisons. Raw logs are authoritative.

## Analyze another C file

```bash
python3 run.py --source /absolute/path/example.c
python3 run.py --source /absolute/path/example.c --extra-arg=-main --extra-arg=my_entry
```

Repeat `--source` to analyze files as **independent subjects**. This does not link
multiple translation units into one project. Use a copied config for a new
dataset/profile. Include paths, macros, assumptions, and entry points must be
recorded and held constant across comparisons. For nontrivial subjects, archive
headers, library models, and build inputs too; the runner snapshots only the main
C file and is not a complete build-capture system.

```bash
python3 -m unittest -v test_runner.py
```

Regression tests cover missing summaries, separation of assertion/runtime-error
counts, failed processes, and wall timeouts. Tests that use a fake executable
exercise process handling only; sample results above come from actual Eva runs.

## Sources

- [Official download and installation](https://www.frama-c.com/html/get-frama-c.html)
- [Eva manual: value partitioning and interpretation of results](https://www.frama-c.com/download/frama-c-eva-manual.pdf)
- [Eva overview](https://www.frama-c.com/fc-plugins/eva.html)

The installer SHA-256 is a locally recorded content pin, not an independently
published vendor signature. No analyzed program was compiled into an executable
or run, and no LLM service was called.
