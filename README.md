# EvaAgent

EvaAgent is a CS6215 project studying whether an LLM can choose local Frama-C/Eva
precision directives that change warnings in numerical analysis of C programs.
The submission experiment compares an LLM prompt with nearby control
conditions against the same prompt augmented with a bounded enclosing code
block.

The repository is organized around the submission workflow:

- `baseline/`: pinned Frama-C 33.0 installer and small non-LLM controls;
- `experiment/`: paired prompt runner, frozen configurations, prompts, and
  summary tools;
- `results/`: archived run evidence and locally generated results;
- `report/`: the manuscript, processed results, tables, and figures;
- `archive/`: earlier exploratory evidence and unselected candidate material;
- `codebases/README.md`: the upstream repository and revision manifest.

Agent setup and reproduction instructions are in [`AGENTS.md`](AGENTS.md).

The study uses **jsmn, mini-gmp, and libmodbus** from the official Frama-C case
studies. It covers 29 official harness targets: two jsmn targets, 25 mini-gmp
operation-test drivers, and two libmodbus targets. These are harness entry
points, not complete proofs of every library function or behavior.

The symbolic baseline is [Frama-C's Eva plugin](https://www.frama-c.com/fc-plugins/eva.html),
using Frama-C 33.0. The sources and harnesses come from the
[Frama-C open-source case studies](https://git.frama-c.com/pub/open-source-case-studies)
at [revision `4a852abb5661b35ea69d328fcdd50ba8764c6990`](https://git.frama-c.com/pub/open-source-case-studies/-/tree/4a852abb5661b35ea69d328fcdd50ba8764c6990).

## Reproduce the submission study

From the repository root, run:

```bash
./scripts/run-deadline-study.sh
```

The script installs the pinned Frama-C bundle and case-study sources if they
are missing. It runs one default baseline per target, then two matched LLM
prompt arms using the same saved baselines. Each arm uses one refinement round
and up to six warning decisions per target. Eva has a 300-second wall limit and
a 2048 MiB virtual address-space limit per analysis. The code-block arm adds at
most 41 lines from the enclosing `if`, `switch`, or loop statement. Both arms
use `qwen3-coder-next` and the same action and analysis budgets.

Requirements: Python 3, Git, `uv`, network access, and `soclaas.env` containing
`SOCLAAS_BASE_URL`, `SOCLAAS_API_KEY`, and `SOCLAAS_MODEL`. The script refuses
to overwrite existing output directories.

Raw evidence is saved under `results/official-three-deadline-v1/` and
`results/official-three-deadline-conditions-only-v1/`. These run directories
are ignored by Git. The reported paired runs, pilot, and positive-control
record are archived in [`results/report-run-evidence.zip`](results/report-run-evidence.zip).
Extract the archive from the repository root to inspect its saved records. The
processed target-level CSV/JSON, summary tables, and
positive-control record are tracked under `report/prompt-comparison/`. After
the baseline setup, reproduce the manual positive control separately with:

```bash
python3 experiment/positive_control.py
```

Compile the manuscript from `report/` with Tectonic:

```bash
tectonic --keep-logs --keep-intermediates --color never main.tex
```

The compiled submission paper is `report/main.pdf`.

Earlier pilot and interrupted high-precision runs are grouped under local,
ignored `results/archive/`. The archive includes the pilot reported in the
paper. Re-running the model calls requires the API settings described above,
and model responses may vary between runs.

For an agent, the task can be stated as: “From the repository root, run
`./scripts/run-deadline-study.sh`, preserve the saved evidence, and report
whether either prompt arm changed Eva's diagnostics.”
