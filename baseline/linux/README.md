# Linux-derived numerical-analysis subjects

**Property correction (28 November):** the formatter's original nonnegative-return
candidate is false for its allowed zero-length/zero-capacity/non-ASCII input.
See [the unknown-result classification study](../studies/unknowns/README.md).
Earlier unknown results are preserved and must not be described solely as
precision limitations. A separate relaxed candidate is tested there.

These are real kernel function bodies analyzed in standalone C harnesses, not
a whole-kernel analysis. No kernel build or Heurix download is involved.

For properties actually resolved by human-supplied partitions, see
[three paired partition experiments](partition-cases/README.md). Those narrower
checks, rather than full square-root correctness, are the current positive controls.

## Run

From `project/eva-baseline`:

```bash
python3 linux/extract.py
python3 run.py --config linux/config.json
python3 run.py --config linux/config.json --profile precision-3
```

Both configurations use Eva 33.0, `x86_64`, sequential runs, a 10-second timeout
per subject, and a 1-GiB per-process address-space limit. `precision-3` invokes
Eva's built-in `-eva-precision 3`; it is not a manually selected split or AI.
All four completed in well under a second each on this machine. These timings
are startup-dominated exploratory observations, not performance benchmarks.

## Subjects and properties

| Harness / upstream routine | Input space | Properties |
|---|---|---|
| `sqrt_harness.c` / `int_sqrt` | Every 32-bit unsigned integer, promoted to 64-bit unsigned long | `r*r <= x < (r+1)*(r+1)` using ACSL mathematical integers |
| `bsearch_harness.c` / `__inline_bsearch` | Sorted prefix length 0–32; keys -2–66; fixed table of even integers | Present iff in prefix, correct returned value; callback and pivot memory safety |
| `hex2bin_harness.c` / `hex_to_bin`, `hex2bin` | Arbitrary 32 input bytes; decode count 0–16 | Return status is 0 or -22; on success the first output byte matches the input pair; memory and arithmetic safety |
| `hex_dump_harness.c` / `hex_dump_to_buffer` | Arbitrary aligned 32 bytes; length 0–32, capacity 0–128, row size 0–40, group size -1–10, ASCII flag 0/1 | Output-length bound and NUL termination with nonzero capacity; memory and arithmetic safety |

The formatter is the largest example: over 90 lines of kernel function body,
four formatting branches, several loops, normalization of invalid settings,
truncation paths, pointer casts, and formatted library calls. The square-root
algorithm combines shifts, conditional subtraction, changing bounds, and a
nonlinear functional specification. Binary search combines shrinking lengths,
moving pointers, callback comparisons, and a relational correctness property.

## What the initial runs establish

With default Eva precision, square-root correctness and binary-search correctness
remain unknown. Hex decoding's return-code property is valid, but its first-byte
property remains unknown. Increasing built-in precision to 3 reduces hex decoding
runtime alarms from 4 to 1, without proving the first-byte property. This is
evidence that existing precision controls already help; it is not an AI result.
The formatter leaves both properties unknown and produces additional diagnostics.

| Subject | Assertion statuses, both profiles | Runtime alarms: default → precision 3 |
|---|---|---|
| Integer square root | 1 unknown | 0 → 0 |
| Binary search | 1 unknown | 1 → 1 |
| Hex decoding | 1 valid, 1 unknown | 4 → 1 |
| Hex formatter | 2 unknown | 17 → 11 |

All final runs completed with every statement reached in the selected harnesses.
This is analysis coverage, not a completeness claim or concrete path coverage.

Runtime-alarm counts exclude user assertion statuses and separately reported
function preconditions. The formatter additionally exposes a **library-model
limitation**: Eva cannot evaluate the libc contract's `format_length` logic
function for `snprintf`. Its unknown results cannot be attributed entirely to
missing state partitions. Do not call these alarms confirmed kernel bugs or
assume that splitting can resolve all of them.

`evidence/linux-default` and `linux-default-complete` retain failed early setup
attempts (missing extracts, then rejected GNU void-pointer arithmetic). The
later `linux-baseline-v1`, `linux-precision3-v1`, and `linux-formatter-default`
runs record the subsequent working harnesses. Use the final `linux-default-v2`
and `linux-precision3-v2` runs for a consistent four-subject comparison, including
supporting-file snapshots and separate precondition/unsupported diagnostics.

## Provenance, modifications, and assumptions

- Linux **v6.12**, commit `adc218676eef25575469234709c2d87185ca223a`.
- `provenance.json` records original URLs and SHA-256 for every vendored file.
- `vendor/` retains the original source, copyright comments, COPYING, and GPL-2.0
  license text. Extracted kernel code retains its upstream license. These Linux
  additions and their harness/adaptation code are supplied under GPL-2.0-only.
- `extract.py` verifies the hashes before generating `.inc` files. Extraction
  locations and changes are recorded in `extracted/extraction.json`.
- `int_sqrt`, `hex_to_bin`, `hex2bin`, and `hex_dump_to_buffer` bodies are unchanged.
- `__inline_bsearch` has one explicit `const char *` cast replacing GNU byte-wise
  arithmetic on `void *`, which Eva's parser rejected. Its preceding
  `static __always_inline` declaration modifiers are not included in extraction.
- Kernel includes/export annotations are omitted; `compat.h` supplies the small
  type/macro subset needed. These are explicitly adapted source-level subjects,
  not the kernel's complete compilation environment.
- `__fls` is modeled by a C shift loop. Its 64-step unroll annotation keeps this
  helper precise; **no split or unroll annotation is injected into the kernel
  algorithm itself**. An initial helper-induced shift alarm is retained in the
  earlier logs. This model assumes x86-64 unsigned long and a nonzero argument.
- The formatter supplies ASCII ctype and hex-digit helpers, a power-of-two test,
  and an aligned-load replacement for `get_unaligned`. Input storage is aligned
  to eight bytes; this does not cover unaligned callers or arbitrary architecture
  semantics. `snprintf` uses Frama-C's bundled libc specification rather than
  Linux's implementation. Eva emits a variadic argument promotion warning for
  one `%x` call; the original kernel call is retained.
- Harnesses initialize all input bytes nondeterministically. No model asserts
  a kernel algorithm's desired conclusion or excludes failing cases to silence
  an alarm. Properties may reduce subsequent states after checking, as described
  in the baseline README; inspect the earliest unresolved checks too.
- No native C executable is produced or executed. This is a static-analysis run,
  not exhaustive dynamic testing or an independent proof of the routines.

The examples identify realistic obstacles and inputs/outputs for baseline
exploration. They do not establish the novelty or effectiveness of a future
AI partitioning policy, nor are four routines four independent real projects.
