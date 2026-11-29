#!/usr/bin/env python3
"""Check hand-extracted unsigned transition obligations, not the whole C function.

Requires z3-solver; no dependency installation or LLM calls are performed.
SPDX-License-Identifier: GPL-2.0-only
"""
import argparse
import json
from pathlib import Path
import z3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    p, l = z3.BitVecs("post_shift l", 32)
    bounded_l = z3.ULE(l, 31)
    invariant = z3.And(z3.ULE(p, l), bounded_l)
    cases = [
        ("initialization", z3.And(bounded_l, p == l, z3.Not(invariant)), "unsat"),
        ("continue_step", z3.And(invariant, z3.UGT(p, 0), z3.Not(z3.ULE(p - 1, l))), "unsat"),
        ("no_unsigned_underflow", z3.And(invariant, z3.UGT(p, 0), z3.UGT(p - 1, p)), "unsat"),
        ("break_preserves", z3.And(invariant, z3.Not(z3.ULE(p, l))), "unsat"),
        ("u8_fields_preserve_relation", z3.And(invariant, z3.Not(z3.ULE(z3.Extract(7, 0, p), z3.Extract(7, 0, l)))), "unsat"),
        ("reject_unjustified_bound_20", z3.And(bounded_l, p == l, z3.Not(z3.ULE(p, 20))), "sat"),
    ]
    records = []
    for name, formula, expected in cases:
        solver = z3.Solver()
        solver.set(timeout=1000)
        solver.add(formula)
        result = solver.check()
        record = {"obligation": name, "result": str(result), "expected": expected,
                  "smt2": solver.to_smt2()}
        if result == z3.sat:
            record["counterexample"] = str(solver.model())
        records.append(record)
        print(name, result)
        if str(result) != expected:
            raise SystemExit("Unexpected proof-obligation result")
    report = {"z3_version": z3.get_version_string(),
              "scope": "Manually extracted 32-bit unsigned initialization, decrement, break, and u8-copy obligations; NOT end-to-end verification of C.",
              "assumption": "l is unchanged and lies in 0..31, matching Eva's computed range for the chosen harness.",
              "obligations": records}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
