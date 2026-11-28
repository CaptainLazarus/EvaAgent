# EvaAgent

EvaAgent is a CS6215 project investigating whether an LLM can use
Frama-C/Eva feedback to guide numerical static analysis of C programs.

The repository currently contains:

- `baseline/`: a pinned Eva 33.0 runner, smoke subjects, Linux-derived
  exploratory studies, and recorded evidence;
- `experiment/`: a conditions-only LLM refinement pipeline comparing Eva
  defaults, precision 5, precision 11, a deterministic preset escalation, and
  LLM-guided local directives;
- `results/`: the schema and retention policy for generated experiment runs;
- `subjects/`: integration harnesses for real-world C projects;
- `report/`: the report, generated result tables and charts, and references;
- `codebases/README.md`: exact upstream repository and revision manifest.

Upstream working trees and the local Frama-C bundle are
intentionally excluded from Git. They are reproducible inputs rather than
project-owned source code.

The main study uses **jsmn, mini-gmp, and libmodbus** from the official Frama-C
case studies. See `experiment/README.md` for the frozen protocol and reproduction
commands. `experiment/study.py` collects the results; `experiment/summarize.py`
generates CSV/JSON tables and PDF/PNG/SVG charts. The earlier Linux studies and
synthetic subjects remain exploratory evidence and regression controls.

## Reproduce the complete study

On Linux x86-64, an agent can run the tests, obtain the pinned analyzer and
case studies, execute every baseline and LLM trial, audit the saved evidence,
and regenerate all tables and charts with one command:

```bash
./scripts/run-study.sh
```

Requirements: Python 3, Git, `uv`, and a local `soclaas.env` containing
`SOCLAAS_BASE_URL`, `SOCLAAS_API_KEY`, and `SOCLAAS_MODEL`. The script downloads
the official Frama-C 33.0 bundle (~256 MB) and the pinned official Frama-C
case-study repository, then installs the pinned plotting dependencies. It
requires network access. The fixed runs and nine LLM trajectories can take a
long time; each Eva analysis has a 60-second limit and each LLM trajectory is
capped at 36 calls. The script refuses to overwrite existing main-study results.

When it finishes, open `report/results.html`. Raw, ignored run evidence is in
`results/official-three-v1/`; generated CSV/JSON tables and PDF/PNG/SVG figures
are in `report/data/` and `report/figures/`. See `experiment/README.md` for the
protocol, scope, known limits and individual commands. The manuscript is
`report/main.tex`; compiling its PDF additionally requires a TeX installation
with `acmart`.

For an agent, the task can be stated as: “From the repository root, run
`./scripts/run-study.sh`, monitor it to completion, and report the conclusion
from `report/results.html`. Do not change the frozen protocol or overwrite
existing results.”
