#!/usr/bin/env python3
"""Insert observational diagnostics; no assumptions or invariants are added.
SPDX-License-Identifier: GPL-2.0-only
"""
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent


def main():
    code = (PARENT / "kernel.inc").read_text()
    probes = [
        ("post_shift = l;", "post_shift = l;\n //@ check after_init: post_shift <= l;"),
        ("u64 lo = mlow >> 1, hi = mhigh >> 1;", "//@ check loop_entry: post_shift <= l;\n u64 lo = mlow >> 1, hi = mhigh >> 1;"),
        ("R.m = (u32)mhigh;", "//@ check after_loop: post_shift <= l;\n R.m = (u32)mhigh;"),
        ("R.is_wide_m = mhigh > U32_MAX;", "//@ check after_fields: R.sh <= R.exp;\n R.is_wide_m = mhigh > U32_MAX;"),
    ]
    for old, new in probes:
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    (ROOT / "observed.inc").write_text(code)
    c_code = re.sub(r"//@ check (\w+): (.*?);", lambda m:
        f"int observed_{m[1]} = ({m[2]});\n //@ check c_{m[1]}: observed_{m[1]} == 1;", code)
    (ROOT / "c_observed.inc").write_text(c_code)
    harness = (PARENT / "harness.c").read_text().replace('"kernel.inc"', '"observed.inc"')
    (ROOT / "observed.c").write_text(harness)
    c_harness = harness.replace('"observed.inc"', '"c_observed.inc"').replace(
        "//@ check shift_vs_exponent: result.sh <= result.exp;",
        "int holds = result.sh <= result.exp;\n //@ check c_return_relation: holds == 1;")
    (ROOT / "c_observed.c").write_text(c_harness)
    for name in ("compat.h", "kernel_helpers.h", "provenance.json"):
        shutil.copyfile(PARENT / name, ROOT / name)
    config = json.loads((PARENT / "config.json").read_text())
    config["timeout_seconds"] = 5
    config["support_files"] = ["*.inc", "compat.h", "kernel_helpers.h", "provenance.json"]
    for name, subject in (("config.json", "observed"), ("c-config.json", "c_observed")):
        config["subjects"] = [{"name": subject, "file": subject + ".c", "role": "observational_diagnostics"}]
        (ROOT / name).write_text(json.dumps(config, indent=2) + "\n")
    print("Built ACSL-direct and C-boolean diagnostic copies; algorithm and inputs retained.")


if __name__ == "__main__":
    main()
