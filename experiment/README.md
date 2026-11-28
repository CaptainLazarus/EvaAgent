# Eva precision-refinement study

The primary experiment is `study.py`, using jsmn, mini-gmp, and libmodbus from
Frama-C's official case studies. `study.json` freezes the source revision,
entry points, machine models, assumptions, policies, and resource limits.

## Reproduce

For a fresh Linux x86-64 checkout, `./scripts/run-study.sh` performs the entire
reproduction from the repository root: regression checks, Eva setup, pinned
case-study download, plotting environment setup, all fixed and LLM runs, result
audit, and table/chart generation. It requires Python 3, Git, `uv`, network
access, and local `soclaas.env` credentials; see the root README for the expected
variables and runtime limits. It refuses to overwrite existing study results.

The individual steps are also available for debugging or resuming. Download
the case studies following `codebases/README.md`, install Eva with
`python3 baseline/setup.py`, and provide the existing `soclaas.env` credentials.
From the repository root:

```bash
python3 -m unittest discover -s experiment -p 'test_*.py' -v
python3 experiment/study.py --phase fixed
python3 experiment/study.py --phase llm
uv venv .venv-study
uv pip install --python .venv-study/bin/python -r experiment/plotting-requirements.txt
.venv-study/bin/python experiment/summarize.py
```

`--output` selects a different run directory. Existing completed runs are reused;
a changed configuration requires a new directory. Incomplete LLM trajectories
are preserved and reported rather than silently replayed. The raw study lives
under `results/official-three-v1/`; tables and figures are generated into
`report/data/`, `report/figures/`, and `report/results-table.tex`.

## Frozen comparison

- Fixed policies: Eva defaults, precision 5, and precision 11, each with three
  sequential timing repetitions. Every invocation has a 60-second wall limit
  and 2048 MiB address-space limit. The unmodified official case-study sources,
  existing annotations, contracts, checks and harness are shared by all policies.
- Escalation: default, then 5, then 11 while diagnostics remain. Its cost is the
  sum of stage timing medians, including the failed stage if any. On failure it
  retains the last complete analysis. This policy is reconstructed, not timed
  as a separate invocation.
- LLM: three independent trajectories per library, starting from the same
  complete default analysis; at most three rounds, 12 targets per round and
  36 calls per trajectory. Four requests may run concurrently within a round;
  all analysis invocations remain sequential.
- Model: Soclaas `x-test-2`, reasoning effort `low`, 4096 maximum output tokens.
  The actual model identifier returned by the API is saved for every call.
  The availability check returned `deepseek-v4.1-flash-1017`.

The official command-line precision tuning is replaced by the compared policy;
modeling settings such as successful allocation on jsmn and libmodbus are
retained. Upstream in-source annotations are retained in every policy. These
are defaults **within the prepared harness**, not pristine upstream software.

## Refinement and failure handling

Every diagnostic is retained. Targets with editable C/header source and nearby
supported conditions are eligible for LLM calls. Selection prioritizes the
fewest previous attempts, then file, line and message; this avoids manually
choosing favorable warnings. The bounded call budget can leave eligible targets
unvisited. Included files, such as `jsmn.c` and `mini-gmp.c`, are edited inside
isolated copies of the whole case-study tree.

Each prompt contains the warning, its source line, at most 24 nearby control
conditions within 80 lines, their identifiers/constants and prior decisions.
Whole functions and ASTs are excluded. The model can choose `split`,
`dynamic_split`, `split_cases`, `loop_unroll`, `widen_hint`, or `stop`.

Each new directive passes schema validation and a Frama-C parse of the proposed
cumulative source. Invalid directives are rejected with logs. Accepted directives
are analyzed together once per round. Failed or timed-out batches are rolled
back to the last complete result and their time is charged. Alarm identity
includes the original relative filename, line and message. Each successful
round compares the complete warning set, including reappearing and new alarms.

Raw API responses and usage are saved before validation, including malformed
responses. Source snapshots, SHA-256 manifests, analyzer commands and logs,
parser checks, model decisions and per-round outcomes accompany the summary.
The runner and prompts are snapshotted before each study phase.

## Interpretation and limits

Runtime alarms and unresolved logical properties are reported separately.
Missing or failed measurements are never zero alarms. Alarm reductions are an
analysis-workload measure; they are not independently adjudicated false-positive
rates or evidence that the model discovers bugs. This study does not include
historical bug/fix pairs or establish known-bug retention.

Statement coverage refers to statements in analyzed functions, not the entire
library. These harnesses exercise selected behaviors; mini-gmp uses modeled
full-GMP reference operations. The official assumptions and existing precision
annotations limit generalization. One model, three libraries and three trials
support a bounded case study, not a universal conclusion about LLMs.

The condition parser is deliberately conservative: inline control statements,
`for` initializers declaring common C types, and do/while tails are skipped.
Some header/libc diagnostics remain unsupported. The global baselines and LLM
policy have different workflow budgets, so outcomes and total cost must be
compared together. A random/local heuristic policy is not measured here.

## Earlier single-source runner

`run.py` remains available for the synthetic `subjects/correlated_table.c` pilot.
It only edits directly supplied translation units. Use `study.py` for the three
library results and included-source support.

## Output-budget calibration

Some main-study responses exhausted all 4096 output tokens in reasoning and
returned no action text. They remain failed calls in the original, unchanged
`low`-effort protocol. A separate availability probe using
`study-no-reasoning.json` returned an action with reasoning disabled; it is not
part of the main comparison and is not evidence for a second policy's quality.

## Instrumentation correction

During integration, mini-gmp's form-feed section separators exposed a source
location bug: Python `splitlines()` counted them as lines, while Eva counted LF
characters. Annotation rendering and diagnostic-statement extraction now split
on LF only. A regression test and a real mini-gmp parse check cover the fix.
The incomplete affected trajectory is retained in `results/debug-formfeed/`
and excluded from the main comparison. All mini-gmp trials were restarted.
Fixed baselines and jsmn trials were unaffected; libmodbus contains no form feeds.
The original and corrected runner snapshots accompany the evidence.
