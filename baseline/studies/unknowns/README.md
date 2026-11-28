# Classifying Eva's unknown results

Eva 33.0 remains the symbolic baseline. This study classifies existing subjects
before selecting any AI method. It implements no LLM pipeline, downloads no
analyzer/artifact, and executes no analyzed C program.

## Experimental setup

Five standalone Linux-derived harnesses, nine named target properties, and six
configurations: default, precision 5, slevel 100, relational domains with
interprocedural propagation, bitwise domain, and nonlinear subdivision 8.
All runs are sequential, limited to 5 seconds and 1 GiB address space per
process. The 30 matrix runs completed in 8.66 seconds of summed wall time;
largest recorded child peak RSS was 145,276 KiB (about 142 MiB). These are
exploratory, startup-dominated measurements, not robust speed comparisons.

The harness copies use observational ACSL `check` instead of `assert`. This
avoids reducing later abstract states by an unresolved or false user assertion.
No C operation, branch, or allowed input was changed for the matrix.
`input-manifest.json` records original and copied hashes and this annotation
change. Original pinned kernel sources/licenses and compatibility models are
preserved under `inputs/`; the parent Linux README documents their limitations.

The subjects are five routines from one project, **not five independent projects**.

## Main observations

See `evidence/unknown-study-v1/matrix.md`, `properties.csv`, and `properties.json`.
Raw stdout/stderr, exact configuration, source/support snapshots, timing, and
memory are preserved for every profile/subject.

- The same three properties were valid under every tested configuration:
  hexadecimal decoding's return code and reciprocal generation's two individual
  output bounds.
- The same six target properties remained unknown under all six configurations.
- Runtime safety is a separate measurement. Precision 5 and slevel 100 remove
  the binary-search memory alarm, but do not establish search correctness.
  Precision 5 reduces decoding alarms from 4 to 1 and formatter alarms from
  17 to 11. This does not settle their functional specifications.
- No timeout occurred. Every subject's analysis summary reports all its selected
  statements reached; this is not concrete path coverage or complete verification.

## Diagnosis, with certainty separated from hypotheses

| Unknown property | Observed evidence | Classification |
|---|---|---|
| `sqrt_correct` | Nonlinear floor-square-root specification stays unknown across the matrix; no runtime alarm | **Unresolved.** Nonlinear/bit-level loop reasoning is a plausible obstacle. No missing-invariant-only cause or domain impossibility has been established. |
| `search_correct` | Built-in precision fixes the comparator's memory alarm but leaves full search correctness unknown | **Unresolved functional/relational reasoning.** Do not confuse a safe pivot with proof that the returned answer is correct. Exact loss point remains untraced. |
| `first_byte` | Return-code property is valid but the successful output-byte relation stays unknown; stronger controls remove some safety alarms | **Unresolved value/memory correlation.** Candidate invariant, library, and propagation causes have not been isolated. |
| `formatted_length` (original lower bound 0) | A zero-length, zero-capacity, ASCII-disabled caller yields return -1; Eva marks the property invalid | **Confirmed wrong candidate specification**, not merely insufficient analysis precision and not a confirmed kernel bug. |
| `terminated` | Unknown across the matrix; `snprintf` contract evaluation emits an unsupported `format_length` diagnostic and unknown preconditions | **Mixed/unresolved.** A model limitation is confirmed present, but not established as the sole cause. It also remains unknown in a restricted byte-format context avoiding `snprintf`. |
| `shift_vs_exponent` | Previous controlled diagnostics prove local C-boolean relations with octagons, but direct ACSL and caller struct-field queries remain unknown | **Confirmed sensitivity to query encoding/location; exact cause incomplete.** Not evidence that the relation is inexpressible or that an LLM must discover it. See the reciprocal relational investigation. |

No case has yet been established to fail **solely** because of a missing invariant
that ordinary symbolic controls cannot discover. Hypotheses are not promoted
to confirmed causes because multiple controls failed.

## A concrete refutation of our original formatter property

The original harness asked for `0 <= result && result <= 129`. It allowed:

```c
size_t length = 0;
size_t capacity = 0;
int row_size = 16;
int group_size = 1;
bool ascii = 0;
```

Linux's code takes `if (!linebuflen) goto overflow1;`. With no ASCII column,
its return expression is `(groupsize * 2 + 1) * ngroups - 1`. Here `ngroups` is
zero, so the result is -1. Eva confirms `result in {-1}`, the candidate check
invalid, and zero runtime alarms. The NUL-termination property is vacuously
true in this witness because it requires termination only when capacity > 0.

This corrects a property supplied during the earlier exploration. It does not
demonstrate a kernel defect. A relaxed candidate `-1 <= result && result <= 129`
avoids this witness, but is still unknown over the full harness under default
and precision-5 configurations. We have not proved that relaxed specification
for every allowed input.

The original query and evidence are retained, not silently relabeled as a
precision problem. `formatter_corrected.c` is a separate hypothesis.

## Restricted formatter probes

Two diagnostic contexts use length 32, capacity 128, row size 32, ASCII enabled,
with arbitrary input bytes; group size is either 1 or 8. These are **restricted
calling contexts**, not improved results on the original input space.

Both profiles establish the relaxed length bound, but leave termination unknown.
The byte-format context avoids `snprintf` yet still leaves termination unknown;
the word-format context retains its unsupported contract diagnostic. Thus the
library-model problem cannot explain every unresolved termination check.

## Reproduce

From `project/eva-baseline`:

```bash
python3 studies/unknowns/study.py --output results/unknown-study
python3 run.py --config studies/unknowns/config.json \
  --source studies/unknowns/inputs/linux/formatter_zero_capacity.c
python3 run.py --config studies/unknowns/formatter-probes.json --profile default
python3 run.py --config studies/unknowns/formatter-probes.json --profile precision5
python3 -m unittest discover -s studies/unknowns -p 'test_*.py' -v
```

The matrix script snapshots the five original harnesses without overwriting the
separate diagnostic source variants. Existing evidence directories are refused.
The recorded witness is `evidence/unknown-formatter-witness`; probe evidence is
`evidence/unknown-formatter-probes-default` and
`evidence/unknown-formatter-probes-precision5`.

Per-property silent valid statuses are inferred only when the complete global
assertion summary reconciles with all named unknown/invalid diagnostics. Failed
or timed-out analyses are never treated as valid; missing/inconsistent evidence
remains unresolved. This is a parser for this named-property experiment, not a
general Frama-C property database replacement.

## Implication for the project

Retain Eva and its stronger configurations. Before choosing a candidate-generation
method, specify whether the aim is proving numerical assertions, checking memory
safety, or diagnosing unresolved properties. These produce different comparisons.
The current collection contains real numerical-loop and memory relations, but
also a wrong property and backend/query limitations. Treating all six unknowns
as interchangeable missing invariants would produce a misleading AI evaluation.
