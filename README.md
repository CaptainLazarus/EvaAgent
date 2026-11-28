# EvaAgent

EvaAgent is a CS6215 project investigating whether an LLM can use
Frama-C/Eva feedback to guide numerical static analysis of C programs.

The repository currently contains:

- `baseline/`: a pinned Eva 33.0 runner, smoke subjects, Linux-derived
  exploratory studies, and recorded evidence;
- `subjects/`: integration harnesses for real-world C projects;
- `report/`: the course-report scaffold and references;
- `codebases/README.md`: exact upstream repository and revision manifest.

Upstream Linux, curl, and libpng working trees and the local Frama-C bundle are
intentionally excluded from Git. They are reproducible inputs rather than
project-owned source code.

See `baseline/README.md` for setup and baseline usage. The LLM-guided control
loop and main three-project evaluation are not yet implemented.
