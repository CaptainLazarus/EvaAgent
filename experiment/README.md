# Eva precision-refinement study

## Submission prompt comparison

The paper reports `study-deadline.json`: one default run per target followed by
two matched LLM prompt arms on the same saved baselines. The experiment covers
29 official harness targets across jsmn, mini-gmp, and libmodbus. Each arm uses
Qwen `qwen3-coder-next`, one refinement round, and at most six warning
decisions per target. Eva analyses have a 300-second wall cap and 2048 MiB
virtual address-space cap. The bounded-code arm adds at most 41 lines from the
smallest enclosing `if`, `switch`, or loop statement. The control supplies
conditions only.

Reproduce both arms and generate the paper table and figure from the repository
root:

```bash
./scripts/run-deadline-study.sh
```

This requires Python 3, Git, `uv`, network access, Frama-C setup, and
`soclaas.env`. One baseline (mini-gmp reuse) times out; the paired comparison
contains the other 28 targets. The results show zero resolved and zero new
diagnostics in both arms. They support only a bounded negative result for this
model, prompt design and call budget.

The former three-repetition, precision-0/5/11 full matrix is retained in
`study-comprehensive.json` and the local, ignored
`results/archive/official-three-comprehensive-v1/`. It was stopped before
completion for the submission deadline and must not be described as a completed
study.

The original pilot uses one selected harness per library and remains in
`study.json`. The expanded matrix uses every official jsmn and libmodbus Eva
target plus all 25 mini-gmp operation-test drivers, for 29 targets total.
`study-comprehensive.json` freezes this expanded scope, source revision, entry
points, machine models, assumptions, policies, and resource limits.

## Earlier work retained for context

The pilot (`study.json`) analyzed one selected harness per project, used
precision 0/5/11 with three repetitions, and tried a conditions-only LLM
workflow. Its 60-second cap censored most high-precision runs. The paper reports
this pilot separately and does not pool it with the paired prompt comparison.

`study-comprehensive.json` records a later plan for all 29 targets: three
repetitions each at default/precision 5/precision 11 plus three LLM trajectories
with up to three rounds. Its uncapped fixed-analysis phase was stopped after 61
records (49 complete, 11 failed, one interrupted); four failures explicitly
reported OCaml allocation failures. The local raw results are ignored by Git,
and this incomplete matrix is not part of the paper's conclusions. Do not run
this uncapped configuration as the submission reproduction.

Both earlier efforts used prepared official harnesses with their contracts,
modeling assumptions and existing annotations. Their outcomes do not represent
whole-library verification.

## Refinement and failure handling

Every diagnostic is retained. Targets with editable C/header source and nearby
supported conditions are eligible for LLM calls. Selection prioritizes the
fewest previous attempts, then file, line and message; this avoids manually
choosing favorable warnings. The bounded call budget can leave eligible targets
unvisited. Included files, such as `jsmn.c` and `mini-gmp.c`, are edited inside
isolated copies of the whole case-study tree.

Both prompt arms contain the warning, its source line, at most 24 nearby
control conditions within 80 lines, their identifiers/constants, and prior
decisions. The code-block arm additionally receives up to 41 numbered source
lines from the smallest enclosing control statement, including its header and
body when available. Whole functions and ASTs are excluded. The model can
choose `split`, `dynamic_split`, `split_cases`, `loop_unroll`, `widen_hint`, or
`stop`.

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

Function and statement coverage are reported for each harness entrypoint. The
29 targets cover all official jsmn and libmodbus Eva targets and all 25
mini-gmp operation-test drivers. The union of these harnesses gives broad
behavioral coverage, but cannot exercise unreachable functions or every possible
library context. mini-gmp uses modeled full-GMP reference operations. The
official assumptions and existing precision annotations limit generalization.
The deadline comparison uses one model, three projects, one trajectory per
target and one refinement round. It supports a bounded case study, not a
universal conclusion about LLMs.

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
The incomplete affected trajectory is retained in
`results/archive/debug-formfeed/` and excluded from the main comparison. All
mini-gmp trials were restarted.
Fixed baselines and jsmn trials were unaffected; libmodbus contains no form feeds.
The original and corrected runner snapshots accompany the evidence.
