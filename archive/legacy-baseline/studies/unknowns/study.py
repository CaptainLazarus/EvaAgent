#!/usr/bin/env python3
"""Reproduce a small Eva-only configuration matrix; do not infer causes from counts."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
SUBJECTS = [
    ("sqrt", "sqrt_harness.c", ["sqrt_correct"]),
    ("search", "bsearch_harness.c", ["search_correct"]),
    ("hex2bin", "hex2bin_harness.c", ["return_code", "first_byte"]),
    ("formatter", "hex_dump_harness.c", ["formatted_length", "terminated"]),
    ("reciprocal", "reciprocal/harness.c", ["shift_bounded", "exponent_bounded", "shift_vs_exponent"]),
]
PROFILES = {
    "default": [],
    "precision5": ["-eva-precision", "5"],
    "slevel100": ["-eva-slevel", "100"],
    "relational": ["-eva-domains", "cvalue,equality,octagon,gauges", "-eva-octagon-through-calls", "-eva-equality-through-calls=all"],
    "bitwise": ["-eva-domains", "cvalue,bitwise"],
    "subdivide8": ["-eva-subdivide-non-linear", "8"],
}


def property_statuses(log, record, names):
    """Infer silent valid statuses only when the complete summary reconciles."""
    if record["status"] != "completed":
        return dict.fromkeys(names, "not_evaluated")
    found = {}
    for name, status in re.findall(r"(?:assertion|check)\s+'([^']+)'\s+got status\s+(unknown|invalid)", log):
        if name in names:
            found[name] = status
    summary = record.get("assertions") or {}
    counts = {s: sum(v == s for v in found.values()) for s in ("unknown", "invalid")}
    consistent = (summary.get("total") == len(names)
                  and summary.get("valid") == len(names) - len(found)
                  and all(summary.get(s) == counts[s] for s in counts))
    return {n: found.get(n, "valid" if consistent else "not_resolved_from_log") for n in names}


def snapshot():
    paths = ["compat.h", "provenance.json"] + [s[1] for s in SUBJECTS]
    paths += [f"extracted/{n}.inc" for n in ("int_sqrt", "bsearch", "hex2bin", "hex_dump")]
    paths += [f"reciprocal/{n}" for n in ("compat.h", "kernel_helpers.h", "kernel.inc", "provenance.json", "reciprocal_div.c", "reciprocal_div.h")]
    paths += [str(p.relative_to(BASE / "linux")) for p in (BASE / "linux/vendor").rglob("*") if p.is_file()]
    manifest = []
    harnesses = {s[1] for s in SUBJECTS}
    for name in paths:
        source = BASE / "linux" / name
        target = ROOT / "inputs/linux" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        original = source.read_bytes()
        if name in harnesses:
            # Observe, rather than assume, unresolved assertions for later checks.
            target.write_bytes(original.replace(b"//@ assert ", b"//@ check "))
        else:
            shutil.copyfile(source, target)
        manifest.append({"file": name, "original_sha256": hashlib.sha256(original).hexdigest(),
                         "snapshot_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                         "change": "assert annotations changed to observational check" if name in harnesses else None})
    (ROOT / "input-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    config = {"version_prefix": "33.0", "timeout_seconds": 5, "memory_mb": 1024,
              "arguments": ["-eva", "-machdep", "x86_64"], "profiles": PROFILES,
              "support_files": ["inputs/**/*", "input-manifest.json"],
              "subjects": [{"name": name, "file": "inputs/linux/" + file, "role": "observational_unknown_study"}
                           for name, file, _ in SUBJECTS]}
    (ROOT / "config.json").write_text(json.dumps(config, indent=2) + "\n")


def summarize(results):
    rows = []
    for profile in PROFILES:
        directory = results / profile
        records = json.loads((directory / "summary.json").read_text())
        by_name = {r["name"]: r for r in records}
        for name, _, properties in SUBJECTS:
            record = by_name[name]
            log = (directory / name / "stdout.log").read_text() + "\n" + (directory / name / "stderr.log").read_text()
            statuses = property_statuses(log, record, properties)
            for prop, status in statuses.items():
                rows.append({"subject": name, "property": prop, "profile": profile,
                             "property_status": status, "run_status": record["status"],
                             "runtime_alarms": record["alarms"], "unknown_preconditions": (record["preconditions"] or {}).get("unknown"),
                             "unsupported_diagnostics": record["unsupported_diagnostics"],
                             "wall_seconds": record["wall_seconds"], "peak_rss_kb": record["peak_rss_kb"],
                             "log": str((directory / name / "stdout.log").relative_to(results))})
    (results / "properties.json").write_text(json.dumps(rows, indent=2) + "\n")
    with (results / "properties.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = ["| Subject / property | " + " | ".join(PROFILES) + " |",
             "|---|" + "---|" * len(PROFILES)]
    for name, _, props in SUBJECTS:
        for prop in props:
            cells = [next(r["property_status"] for r in rows if r["subject"] == name and r["property"] == prop and r["profile"] == profile) for profile in PROFILES]
            lines.append(f"| {name}: {prop} | " + " | ".join(cells) + " |")
    (results / "matrix.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New evidence directory")
    parser.add_argument("--summarize-only", action="store_true")
    args = parser.parse_args()
    results = args.output.resolve()
    if not args.summarize_only:
        results.mkdir(parents=True, exist_ok=False)
        snapshot()
        for profile in PROFILES:
            print(f"Running {profile} (five subjects, sequential, 5s/run cap)", flush=True)
            subprocess.run([sys.executable, str(BASE / "run.py"), "--config", str(ROOT / "config.json"),
                            "--profile", profile, "--output", str(results / profile)], check=False)
    summarize(results)


if __name__ == "__main__":
    main()
