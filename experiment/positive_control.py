#!/usr/bin/env python3
"""Run a deterministic positive control through EvaAgent's refinement path."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(ROOT))

from context import extract_candidates
from llm import validate_action
from run import render_annotation, resolve_executable
from study import analyze, canonicalize, copy_tree, materialize, parse_candidate, reconcile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frama-c", help="Frama-C executable. Defaults to the pinned local install.")
    parser.add_argument("--output", type=Path,
                        default=REPO / "report/prompt-comparison/positive-control.json")
    args = parser.parse_args()

    executable, version = resolve_executable(args.frama_c, "33.0")
    share = Path(subprocess.check_output([executable, "-print-share-path"], text=True).strip())
    fixture = ROOT / "subjects/positive_control.c"
    spec = {"sources": [fixture.name], "flags": ["-machdep", "x86_64"]}
    config = {"timeout_seconds": 60, "memory_mb": 2048}

    with tempfile.TemporaryDirectory(prefix="evaagent-positive-control-") as temporary:
        work_root = Path(temporary)
        snapshot = work_root / "source"
        snapshot.mkdir()
        shutil.copyfile(fixture, snapshot / fixture.name)

        baseline = analyze(executable, share, spec, snapshot, work_root / "baseline",
                           config, [], "positive-control-baseline")
        if baseline["status"] != "completed" or baseline["assertions"]["unknown"] != 1:
            raise SystemExit("Positive control precondition failed. Eva must report one unknown assertion.")

        target = next((item for item in baseline["diagnostics"]
                       if item["kind"] == "logical_property" and "assertion" in item["message"]), None)
        if target is None:
            raise SystemExit("Could not locate the expected assertion diagnostic.")
        source = snapshot / target["file"]
        candidates = extract_candidates(source, target["line"], radius=80, maximum=24)
        candidate = next((item for item in candidates
                          if item.kind == "if" and item.condition == "i == 0"), None)
        if candidate is None:
            raise SystemExit("Could not locate the expected if-condition candidate.")

        action = validate_action({
            "diagnosis": "The branch assigns j to the same value as i in each case.",
            "expected_effect": "Keeping the two if cases separate should prove i equals j.",
            "action": "split_cases",
            "candidate_id": candidate.id,
        }, {candidate.id: candidate}, {2, 4, 8, 16, 32})
        worktree = work_root / "worktree"
        copy_tree(snapshot, worktree)
        edits = {target["file"]: [(candidate, action)]}
        materialize(snapshot, worktree, edits)
        _, directive = render_annotation(source.read_text(), candidate, action)

        parsed = parse_candidate(executable, share, spec, worktree,
                                 work_root / "annotation-validation", config)
        if not parsed["parse_valid"]:
            raise SystemExit("Positive control annotation failed Frama-C parsing.")
        refined = analyze(executable, share, spec, worktree, work_root / "refined",
                          config, [], "positive-control-refined")
        comparison = reconcile(baseline, refined)
        if (refined["status"] != "completed"
                or refined["assertions"]["valid"] != 1
                or refined["assertions"]["unknown"] != 0
                or comparison["new"]):
            raise SystemExit("Positive control did not prove the assertion without new diagnostics.")

    result = {
        "purpose": "Manual positive control of the directive-validation and Eva-rerun pipeline. No LLM decision was used.",
        "frama_c_version": version,
        "fixture": "experiment/subjects/positive_control.c",
        "target": {key: target[key] for key in ("file", "line", "message", "kind")},
        "candidate": candidate.json(),
        "action": action,
        "directive": directive,
        "annotation_parse_valid": parsed["parse_valid"],
        "baseline": {key: baseline[key] for key in ("status", "alarms", "assertions")},
        "refined": {key: refined[key] for key in ("status", "alarms", "assertions")},
        "diagnostics_resolved": comparison["resolved"],
        "diagnostics_new": comparison["new"],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
