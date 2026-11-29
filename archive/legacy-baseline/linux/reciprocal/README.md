# Linux advanced reciprocal multiplier generation

`reciprocal_value_adv` from Linux v6.12 `lib/math/reciprocal_div.c` builds the
multiplier and shift parameters used to replace integer division in generated
code. Its arithmetic is an implementation of an advanced invariant-integer
division algorithm, documented in the upstream `reciprocal_div.h`.

The function body is unchanged in `kernel.inc`. `provenance.json` records the
full upstream commit, URLs, and hashes; both original source files are retained.
Upstream GPL-2.0 licensing is retained; harness/model additions are GPL-2.0-only.
See the parent suite's `vendor/LICENSES/preferred/GPL-2.0` for license text.

## Caller bounds and property bounds are different

The harness **supplies** these inputs:

- Divisor: 1 through 2,147,483,647 inclusive (nonzero, below 2^31).
- Requested precision: 1 through 32 inclusive.
- x86-64 machine model; 32-bit unsigned int, 64-bit unsigned long/long long.

These are restrictions on the analyzed calling context, not facts Eva discovered
or a proof of the full mathematical algorithm's applicability for every parameter
combination. The upstream header documents special handling for large divisors.
No conditions are inserted to force a desired result or ignore an Eva alarm.

Eva **infers** `l` and `post_shift` in `[0,31]`. It proves the observational
checks `result.sh <= 31` and `result.exp <= 31`, while leaving
`result.sh <= result.exp` unknown. All 47 statements are reached in the selected
functions, and no runtime-error alarm is reported. This is not verification that
the generated multiplier reproduces every division result.

Both default precision and `-eva-precision 3` give those property statuses.
The consistent final evidence is `evidence/reciprocal-final-default` and
`evidence/reciprocal-final-precision3`. Both complete in well under one second.
Earlier `reciprocal-default` and `reciprocal-precision3` runs have the same
numeric behavior, but predate making the helper header local for archiving.

## Compatibility models

The standalone wrapper replaces kernel headers with explicit types/structures.
The `fls` model uses the shared shift-loop implementation, with a 64-iteration
unroll directive on that helper so its own precision loss does not dominate.
No hints, partitions, invariants, or unroll directives are added to the kernel
algorithm. `do_div` computes its unsigned quotient; the remainder is never used
by this function. `WARN` logging is omitted, but its condition is **not assumed
false**. No native program or LLM is run.

## Run

From `project/eva-baseline`:

```bash
python3 run.py --config linux/reciprocal/config.json
python3 run.py --config linux/reciprocal/config.json --profile precision-3
```

The baseline runner preserves source/supporting-input snapshots, raw logs, and
structured metrics. The 10-second timeout and 1-GiB per-process address-space
limit remain enabled.

## Relational analysis investigation — 28 November 2026

Eva remains the selected symbolic baseline. The question being investigated is
how to establish and preserve numerical relationships, not only individual
interval endpoints. No LLM integration has been implemented or selected.

Follow-up: [the five-subject classification study](../../studies/unknowns/README.md)
separates wrong candidate properties, runtime safety, unresolved functional
relations, and query/model limitations. It retains this reciprocal example as a
query/propagation diagnostic, not a confirmed missing-invariant opportunity.

### The actual inductive argument

Let `p = post_shift`. The candidate loop invariant is `0 <= p <= l <= 31`.
Initialization assigns `p = l`. The loop body never writes `l`, and either exits
without modifying `p` or performs `p--` only when `p > 0`. Thus decrement cannot
underflow, and the relation `p <= l` is preserved. Since both values are at most
31, the assignments into unsigned-byte fields preserve their values and order.
The complicated multiplier arithmetic is irrelevant to this particular property,
except that its operations must have defined semantics on the analyzed inputs.

This distinguishes three tasks: invent a candidate relation, check its induction
obligations, and ensure the relation is represented/propagated to the final query.
Failure of the last task is not evidence that invariant discovery is difficult.

### What Eva actually did

The original three caller-side checks were run with default, equality, octagon,
gauges, combined domains, precision 11, and octagon/combined interprocedural
variants. Each run established the two individual bounds but left the direct
ACSL struct-field relation unknown, with zero runtime alarms. Each experiment
stores its exact arguments and configuration in `evidence/relational-*`.

Merely enabling an expressive domain therefore did not settle the original query.
However, diagnostic copies distinguish expressibility from reporting/propagation:

| Diagnostic copy | Eva configuration | Local relation checks established | Caller relation |
|---|---|---|---|
| C comparison evaluated into a Boolean, then checked | Default | 0/4 | Unknown |
| Same C comparisons | cvalue + octagon, through calls | 4/4 | Unknown |
| Direct ACSL comparisons at the same locations | cvalue + octagon, through calls | 0/4 | Unknown |

The four local locations are after initialization, inside the loop, after the
loop, and after writing the result fields. The original two independent output
bounds are valid in all three variants. New annotations use ACSL `check`, not
trusted `assume` or reducing `assert`. The C comparisons are read-only expressions
stored in fresh diagnostic integers. They do not change the algorithm's inputs
or branches, but instrumentation can influence analysis, so this is an encoding
and location experiment, not a proof of the exact internal implementation cause.

The observed evidence shows that Eva's relational machinery can establish this
invariant locally, while the original property query and returned aggregate
remain obstacles. Do not describe this as "octagons cannot express p <= l" or
as an established need for an LLM. The source/manual documents that octagons
track syntactic lvalues and are intraprocedural by default; through-call mode
helps in general but did not resolve this returned-field check.

### Independent checks of extracted proof obligations

`relational/check_induction.py` uses the already installed Z3 4.13.4 to check
manually extracted 32-bit unsigned transition obligations: initialization,
decrement preservation, absence of decrement underflow, break preservation,
and preservation through unsigned-byte field casts. The negation of each was
UNSAT. It also rejects the unjustified replacement `p <= 20` with a SAT witness.
These results are saved in `evidence/relational-induction/obligations.json`.

This is **not** an automatically translated end-to-end proof of the C source.
Its assumptions and transition encoding are explicit and manually supplied;
Z3 supplements the investigation and does not replace Eva as the project baseline.

### Literature: how the machinery developed

This is a focused review of numerical relations within one program, not relational
verification comparing two different programs. Paper results below are author
reports, not reproductions on this machine. Reading depth is stated to avoid
conflating an abstract with an implementation audit.

| Work | Input → mechanism → output | Relevance / implementation evidence |
|---|---|---|
| [Cousot & Halbwachs, POPL 1978](https://www.di.ens.fr/~cousot/COUSOTpapers/POPL78.shtml) | Program → polyhedral abstract interpretation → linear equalities/inequalities | Foundational way to express `p-l <= 0`. Author abstract/bibliography inspected; not a modern runnable pipeline. |
| [Miné, PADO-II 2001](https://mine.perso.lip6.fr/publi/article-mine-padoII.pdf) | Numerical program → difference-bound matrices → `x-y <= c` invariants | A zone already expresses our specific relation; full polyhedra are unnecessary. Abstract/definitions inspected. |
| [Miné, HOSC 2006](https://mine.perso.lip6.fr/publi/article-mine-HOSC06.pdf) | Program statements → octagon transfer, join, widening/narrowing → `±x±y <= c` invariants | Basis for practical weakly relational numerical analysis. PDF downloaded, introductory/domain sections inspected. Eva has an installed octagon domain. |
| [Gawlitza & Monniaux, LMCS 2012](https://lmcs.episciences.org/689/pdf) | Transition formula + linear templates → strategy iteration/SMT → strongest inductive invariant within the stated template semantics | Addresses precision lost by widening and joins; guarantees have assumptions, including the paper's linear-real-arithmetic formulation. Abstract inspected. Not an arbitrary C bit-vector guarantee. |
| [Garg et al., ICE, CAV 2014](https://madhu.cs.illinois.edu/CAV14ice.pdf) | Examples + counterexamples + implication constraints → learner/teacher loop → checked invariant | Classical precursor to candidate-generation plus checking; ML need not mean an LLM. Abstract inspected. |
| [Heo, Oh & Yang, SAS 2016](https://www.cs.ox.ac.uk/people/hongseok.yang/paper/sas16.pdf) | C code + pre-analysis-generated labels → learned variable-pair classifier → clusters for partial octagon analysis | Direct AI precedent for deciding **which relationships to track**. PDF introduction and experiments read; 17 C projects, leave-one-out validation. Authors report about 33× faster than their impact-preanalysis comparator, with a precision tradeoff. Not an LLM or Eva implementation. |
| [Code2Inv, CAV 2020](https://link.springer.com/chapter/10.1007/978-3-030-53291-8_9) | Program graph + invariant grammar → neural/RL candidate search + checker feedback → verified invariant or failure | [Public implementation](https://github.com/PL-ML/code2inv). Framework section and repository inspected; not installed. |
| [Schwarz & Seidl, SAS 2023](https://link.springer.com/chapter/10.1007/978-3-031-44245-2_21) | Octagon constraints → improved closure/normalization and assignment algorithms → derived relational constraints | Modern improvements to classical machinery. Abstract inspected; not an LLM paper. |
| [Pei et al., ICML 2023](https://proceedings.mlr.press/v202/pei23a.html) | Code → fine-tuned model with sequential invariant scratchpad → predicted invariants | Prediction is not certification. Abstract inspected; quality compared with a dynamic tool given five traces, not a soundness guarantee. |
| [LEMUR, ICLR 2024](https://arxiv.org/html/2310.04870v5) | Program/property → LLM proposes intermediate properties → automated verifiers check/repair subgoals → proof or unresolved | [Source and benchmarks](https://github.com/wu-haoze/Lemur-program-verification). Method and experimental sections inspected. Reports 107 solved Code2Inv instances vs 68 for ESBMC at the same 10-minute limit; not an Eva comparison. |
| [LOOPY, FMCAD 2024](https://adharshkamath.github.io/papers/loopy_fmcad24.pdf) | C code → LLM candidate clauses → Houdini pruning + verifier-guided repair → checked invariants/proofs | Uses **Frama-C WP**, not Eva, with SMT provers. PDF method, oracle, and results read. [Code](https://github.com/microsoft/loop-invariant-gen-experiments) is available but archived. Reports 398/469 scalar cases vs Ultimate 430/469; arrays 127/169 vs 12/169. No universal AI win. |
| [Su et al., VMCAI 2025](https://arxiv.org/abs/2411.14735) | Pointer/object operations → MRU object abstraction + equality/numerical reduced product → object-field invariants | Particularly relevant to carrying relationships into fields and through memory. PDF implementation and experiments read. [Crab implementation](https://github.com/LinerSu/crab/tree/VMCAI-2025), [benchmarks](https://github.com/LinerSu/MRU-Domain-Benchmarks), [artifact](https://zenodo.org/records/13849174). Their AI4BMC means abstract interpretation + BMC, **not artificial intelligence**. |
| [ACInv, 2024 preprint / 2026 journal](https://arxiv.org/html/2412.10483v3) | Code structure + loop/modified-variable information → staged LLM generation/augmentation → invariant annotations evaluated with Frama-C | Full HTML method/results inspected. Handles structural as well as numerical programs; not identified as an Eva-specific relational-domain extension. Artifact not verified here. |
| [Quokka, 2025 preprint / revised 2026](https://arxiv.org/abs/2509.21629) | Program/property → LLM proposes location + invariant → separately validate invariant and proof usefulness → verified result and speedup measurement | Closest modern evaluation model for checking whether a candidate relation helps. Abstract, pipeline excerpt, and [official repo](https://github.com/Anjiang-Wei/Quokka) inspected. 866 evaluation instances, 3,589 training instances, nine LLMs. Not an Eva pipeline. |
| [Heurix, SAS 2026](https://frama-c.com/html/publications.html) | Analyzer-generated labels + code features → learned heuristics → Eva/Mopsa strategy selection | Includes program-level domain selection, plus unrolling/delayed joins. Abstract and artifact README inspected; full paper not obtained. [Artifact](https://zenodo.org/records/21280274) **not downloaded**, as instructed. |
| [Understanding Formal Reasoning Failures, 2025](https://arxiv.org/abs/2503.12686) | 22 SV-COMP programs + abstract-interpretation prompts → LLM invariants → soundness/error analysis | Useful for failure taxonomy; not a sound standalone replacement for Eva. Abstract inspected. |

Further adjacent work: [SAIL, PLDI 2026](https://arxiv.org/abs/2511.13663)
synthesizes and checks abstract transformers for neural-network verification,
not ordinary C loop relations; [NEAT, SAS 2026](https://conf.researchr.org/details/splash-issta-2026/sas-2026-papers/9/NEAT-Agentic-Interpretation-Lattice-Structured-Evidence-for-LLM-Based-Program-Analy)
organizes evidence judgments in a lattice, not a numerical relational invariant
domain. These should not be conflated with our selected task.

### Practical conclusions for an Eva-based project

1. Classify an unknown before proposing a new method: insufficient domain
   expressiveness, lost fixpoint precision, memory/call propagation, query
   encoding, unsupported semantics, or actual violation are different causes.
2. Start with equality/octagon/gauges and suitable existing precision controls.
   Preserve a documented default and stronger symbolic configurations.
3. Candidate generation is one possible LLM role. Candidate checking and
   end-to-end usefulness must be measured separately; a true invariant can be
   redundant, unhelpful, or unusable by a particular backend.
4. Relation selection/variable clustering is another possible role, with direct
   ML precedents. Do not infer novelty from using a different model.
5. The current example is a diagnostic case, not an established AI opportunity.
   Eva already proves the relation locally in one encoding. Do not use a query
   representation limitation as evidence of improved semantic reasoning.
6. Metrics should include additional target properties established over strong
   Eva configurations, checker acceptance, unresolved cases, wrong candidates
   rejected, end-to-end time, resource/LLM budget, and individual failure causes.

### Reproduce the focused checks

```bash
# From project/eva-baseline:
python3 linux/reciprocal/relational/build_diagnostics.py
python3 run.py --config linux/reciprocal/config.json --profile octagon-interprocedural
python3 run.py --config linux/reciprocal/relational/c-config.json --profile default
python3 run.py --config linux/reciprocal/relational/c-config.json --profile octagon-interprocedural
python3 run.py --config linux/reciprocal/relational/config.json --profile octagon-interprocedural
python3 linux/reciprocal/relational/check_induction.py --output results/induction.json
```

The last command requires `z3-solver`, already present here; it does not install
anything. Final diagnostic runs are `evidence/relational-final-c-default`,
`relational-final-c-octagon`, and `relational-final-acsl-octagon`. All finished in
about 0.2 seconds each. No AI model or heavyweight artifact was run/downloaded.
