#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

for command in python3 git uv; do
  if ! command -v "$command" >/dev/null 2>&1; then
    printf 'Missing required command: %s\n' "$command" >&2
    exit 1
  fi
done

if [[ ! -f soclaas.env ]]; then
  printf 'Missing soclaas.env. Add SOCLAAS_BASE_URL, SOCLAAS_API_KEY, and SOCLAAS_MODEL locally.\n' >&2
  exit 1
fi

if [[ -e results/official-three-v1/config.json ]]; then
  printf 'Refusing to overwrite results/official-three-v1. Move the existing results or edit experiment/study.json for a new study.\n' >&2
  exit 1
fi

printf '%s\n' 'Running regression tests…'
python3 -m unittest discover -s experiment -p 'test_*.py' -v

printf '%s\n' 'Installing pinned Frama-C 33.0 bundle if needed…'
python3 baseline/setup.py

if [[ ! -d codebases/frama-c-case-studies/.git ]]; then
  printf '%s\n' 'Downloading pinned official Frama-C case studies…'
  git clone --filter=blob:none --sparse \
    https://git.frama-c.com/pub/open-source-case-studies.git \
    codebases/frama-c-case-studies
  git -C codebases/frama-c-case-studies sparse-checkout set jsmn mini-gmp libmodbus
  git -C codebases/frama-c-case-studies checkout --detach \
    4a852abb5661b35ea69d328fcdd50ba8764c6990
fi

if [[ ! -x .venv-study/bin/python ]]; then
  uv venv .venv-study
fi
uv pip install --python .venv-study/bin/python \
  -r experiment/plotting-requirements.txt

printf '%s\n' 'Running fixed Eva baselines…'
python3 experiment/study.py --phase fixed

printf '%s\n' 'Running bounded LLM refinement trials…'
python3 experiment/study.py --phase llm

printf '%s\n' 'Auditing results and generating report tables and charts…'
python3 experiment/audit.py
.venv-study/bin/python experiment/summarize.py

printf '\nStudy complete. Open report/results.html\n'
