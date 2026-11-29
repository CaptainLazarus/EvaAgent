#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

config="experiment/study-deadline.json"
control_config="experiment/study-deadline-conditions.json"
code_output="results/official-three-deadline-v1"
control_output="results/official-three-deadline-conditions-only-v1"

for command in python3 git uv; do
  command -v "$command" >/dev/null || { printf 'Missing command: %s\n' "$command" >&2; exit 1; }
done
[[ -f soclaas.env ]] || { printf 'Missing soclaas.env with API settings.\n' >&2; exit 1; }
[[ ! -e "$code_output" && ! -e "$control_output" ]] || {
  printf 'Deadline-study outputs already exist; preserve them and use new output paths.\n' >&2
  exit 1
}

if [[ ! -x baseline/.tools/frama-c/bin/frama-c ]]; then
  python3 baseline/setup.py
fi
if [[ ! -d codebases/frama-c-case-studies/.git ]]; then
  git clone --filter=blob:none --sparse \
    https://git.frama-c.com/pub/open-source-case-studies.git \
    codebases/frama-c-case-studies
  git -C codebases/frama-c-case-studies sparse-checkout set jsmn mini-gmp libmodbus
  git -C codebases/frama-c-case-studies checkout --detach \
    4a852abb5661b35ea69d328fcdd50ba8764c6990
fi
if [[ ! -x .venv-study/bin/python ]]; then
  uv venv .venv-study
  uv pip install --python .venv-study/bin/python -r experiment/plotting-requirements.txt
fi

python3 experiment/study.py --config "$config" --output "$code_output" --phase fixed
python3 experiment/study.py --config "$config" --output "$code_output" --phase llm

python3 - "$code_output" "$control_output" "$control_config" <<'PY'
import json
from pathlib import Path
import shutil
import sys

source, destination, config_path = map(Path, sys.argv[1:])
config = json.loads(config_path.read_text())
destination.mkdir(parents=True, exist_ok=False)
for name in config['subjects']:
    src, dst = source / name, destination / name
    dst.mkdir()
    shutil.copytree(src / 'source', dst / 'source', symlinks=True)
    shutil.copytree(src / 'fixed', dst / 'fixed', symlinks=True)
    shutil.copyfile(src / 'source-sha256.json', dst / 'source-sha256.json')
PY

python3 experiment/study.py --config "$control_config" --output "$control_output" --phase llm
python3 experiment/audit.py --input "$code_output"
python3 experiment/audit.py --input "$control_output"
.venv-study/bin/python experiment/summarize_prompt_comparison.py \
  --code-block "$code_output" --conditions-only "$control_output" \
  --config "$config" --output report/prompt-comparison
printf '\nPrompt comparison complete. Compile report/main.tex to build the paper.\n'
