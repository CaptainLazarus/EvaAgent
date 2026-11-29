#!/usr/bin/env python3
"""Build three paired manual-partition experiments from pinned Linux extracts.

SPDX-License-Identifier: GPL-2.0-only
"""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "partition-cases"


def save(name, contents):
    if name.endswith(".c"):
        contents = contents.replace('"../compat.h"', '"compat.h"')
    (OUT / name).write_text(contents)


def main():
    OUT.mkdir(exist_ok=True)
    # Observational ACSL checks never reduce states as asserted assumptions can.
    hex_harness = '''/* SPDX-License-Identifier: GPL-2.0-only */
#include "../compat.h"
#include "hex_KERNEL.inc"
int main(void) {
    unsigned char ch = Frama_C_unsigned_char_interval(0, 255);
    int result = hex_to_bin(ch);
    //@ check bounded: -1 <= result && result <= 15;
    return 0;
}
'''
    hex_code = (ROOT / "extracted/hex2bin.inc").read_text()
    for variant, before, after in [("none", "", ""), ("split", "//@ split ch;", ""),
                                    ("late", "", "//@ split ch;")]:
        code = hex_code.replace("unsigned char cu = ch & 0xdf;",
                                before + "\n unsigned char cu = ch & 0xdf;\n" + after)
        save(f"hex_{variant}.inc", code)
        save(f"hex_{variant}.c", hex_harness.replace("KERNEL", variant))

    search_base = (ROOT / "bsearch_harness.c").read_text().replace('"compat.h"', '"../compat.h"')
    search_base = re.sub(r"^    //@ assert .*\n", "", search_base, flags=re.M)
    search_code = (ROOT / "extracted/bsearch.inc").read_text().replace(
        "result = cmp(key, pivot);",
        "//@ check pivot_valid: \\valid_read(pivot + (0 .. size - 1));\n result = cmp(key, pivot);")
    for variant in ["none", "split", "count_only", "loop_only"]:
        code = search_code
        harness = search_base.replace('"extracted/bsearch.inc"', f'"search_{variant}.inc"')
        if variant in ("split", "loop_only"):
            code = code.replace("while (num > 0)", "//@ dynamic_split num;\n while (num > 0)")
        if variant in ("split", "count_only"):
            harness = harness.replace("    int *found", "    //@ split count;\n    int *found")
        save(f"search_{variant}.inc", code)
        save(f"search_{variant}.c", harness)

    formatter_base = (ROOT / "hex_dump_harness.c").read_text().replace('"compat.h"', '"../compat.h"')
    formatter_base = re.sub(r"^    //@ assert .*\n", "", formatter_base, flags=re.M)
    formatter_base = formatter_base.replace('"extracted/hex_dump.inc"', '"formatter.inc"')
    formatter_code = (ROOT / "extracted/hex_dump.inc").read_text().replace(
        "if ((len % groupsize) != 0)",
        "//@ check group_normalized: groupsize == 1 || groupsize == 2 || groupsize == 4 || groupsize == 8;\n if ((len % groupsize) != 0)")
    save("formatter.inc", formatter_code)
    for variant in ("none", "split"):
        harness = formatter_base
        if variant == "split":
            harness = harness.replace("    int result", "    //@ split group_size;\n    int result")
        save(f"formatter_{variant}.c", harness)

    config = json.loads((ROOT / "config.json").read_text())
    # Identical on both sides of each comparison; needed only for byte enumeration.
    config["arguments"] += ["-eva-split-limit", "256"]
    config["support_files"] = ["*.inc", "compat.h", "provenance.json"]
    subjects = [("hex_none", "no_split"), ("hex_split", "manual_partition"),
                ("search_none", "no_split"), ("search_split", "manual_partition"),
                ("formatter_none", "no_split"), ("formatter_split", "manual_partition")]
    config["subjects"] = [{"name": n, "file": f"{n}.c", "role": role} for n, role in subjects]
    save("config.json", json.dumps(config, indent=2) + "\n")
    config["subjects"] = [{"name": n, "file": f"{n}.c", "role": "ablation"}
                          for n in ("hex_late", "search_count_only", "search_loop_only")]
    save("ablation-config.json", json.dumps(config, indent=2) + "\n")
    save("compat.h", (ROOT / "compat.h").read_text())
    save("provenance.json", (ROOT / "provenance.json").read_text())
    print("Built three paired partition experiments and three placement/selection ablations.")


if __name__ == "__main__":
    main()
