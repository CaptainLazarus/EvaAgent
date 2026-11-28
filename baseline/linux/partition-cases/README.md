# Three verified manual-partition examples

These cases were selected **after** exploratory attempts failed on full square-
root/search correctness, coarse byte predicates, and other placements. They are
positive controls for the partitioning mechanism, not an unbiased evaluation
set, a novelty claim, or evidence that an LLM can choose these annotations.

**Follow-up: cheap built-in controls also solve the search check.** On the same
`search_none.c` input, `-eva-slevel 100` establishes the pivot check and eliminates
the memory alarm in about 0.19 seconds. `-eva-precision 5` also succeeds (about
0.25 seconds). `-eva-auto-loop-unroll 16` and `-eva-partition-history 2` alone do
not resolve it. Saved runs are in `evidence/heuristic-slevel100`,
`heuristic-precision5`, `heuristic-unroll16`, and `heuristic-history2`; each contains
its exact configuration and command. Thus the manual annotation pair is useful
for explaining partitioning, not evidence that special AI guidance is needed.

Each pair has the same input space, function body, observational ACSL `check`,
and Eva arguments. Only split annotations differ. `check` observes a property
without assuming it for later analysis. No assumption or stronger precondition
is inserted. All runs are actual Eva 33.0 runs, not native executions.

| Kernel routine | Target property | No partitions | Manual partitions |
|---|---|---|---|
| `hex_to_bin` | Return is between -1 and 15 for all byte inputs | Unknown | Valid |
| `__inline_bsearch` | Pivot covers a readable element before the comparator call | Unknown; 1 runtime alarm | Valid; 0 runtime alarms |
| `hex_dump_to_buffer` | Normalized group size is 1, 2, 4, or 8 before division | Unknown; 17 runtime alarms | Valid; 14 runtime alarms |

The formatter's remaining alarms and library-model limitations are **not**
resolved. The search result's full functional correctness and square-root
correctness are **not** the properties established in this experiment.

## 1. Hex digit: where the split occurs matters

The real Linux decoder uses branchless arithmetic, computing `cu = ch & 0xdf`
and combining two masks. Insert `//@ split ch;` **before** computing `cu`.
This yields 256 concrete-byte cases and proves the result bound.

Moving the identical annotation **after** computing `cu` leaves the bound
unknown: the earlier relationship between `ch` and `cu` has already been lost.
That ablation is `hex_late.c`. Coarser nibble/range partitions also failed in
the pilot. This is an **enumeration/placement control**, not an efficient or
particularly novel analysis policy.

## 2. Binary search: two locations are needed

The harness searches a sorted 32-element array, with input `count` in 0–32 and
key in -2–66. A static `split count` at the call site preserves the original
length. A `dynamic_split num` before the kernel loop separates states by the
current remaining length as it changes. Together they establish the pivot's
readability for the selected integer-element harness and remove its memory alarm.

Neither the caller-only nor loop-only partition proves the check with the other
settings held at the experiment's defaults. This does not mean the two annotations
are necessary under other configurations (see the successful slevel probe above).
The key is
left symbolic. Up to 33 length values are distinguished at either location;
this is not a measured bound on total live states or a two-way predicate split.
The earlier byte-pointer compatibility cast remains, identically in both cases.

## 3. Hex formatter: parameter normalization

Linux normalizes unsupported grouping sizes to one, and supports groups 1, 2,
4, or 8. The helper's return value and the original parameter can lose their
relationship. `split group_size` immediately before calling the formatter
separates the 12 allowed input values (-1 through 10). This proves the check
after normalization and removes three division-by-zero alarms. Input bytes,
buffer capacity, row size, length, and ASCII mode remain symbolic.

## Reproduce

From `project/eva-baseline`:

```bash
python3 linux/extract.py
python3 linux/build_partition_cases.py
python3 run.py --config linux/partition-cases/config.json
python3 run.py --config linux/partition-cases/ablation-config.json
```

Both sides use `-eva-split-limit 256` to allow the byte enumeration. That changes
the maximum allowed split size, not the input domain. No other precision setting
is added. See `evidence/partition-cases-final` and
`evidence/partition-ablations-final` for saved logs, commands, sources, supporting
inputs, and measurements. Runs completed in approximately 0.2–0.4 seconds each.

`build_partition_cases.py` inserts only the documented checks/partitions into
the pinned Linux-derived bodies. The original Linux files, licenses, adaptation
details, and harness limitations are described in [the parent README](../README.md).
Kernel-derived code and these adaptation files are GPL-2.0-only as described there.

The square-root case should not motivate a splitting project without additional
evidence: its nonlinear relational specification may need different machinery.
