#!/usr/bin/env python3
"""Check pinned Linux files and extract functions with recorded compatibility changes."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def main():
    provenance = json.loads((ROOT / "provenance.json").read_text())
    for entry in provenance["files"]:
        content = (ROOT / "vendor" / entry["path"]).read_bytes()
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise SystemExit(f"Changed upstream file: {entry['path']}")
    selections = {
        "int_sqrt.inc": ("lib/math/int_sqrt.c", ["unsigned long int_sqrt"]),
        "bsearch.inc": ("include/linux/bsearch.h", ["void *__inline_bsearch"]),
        "hex2bin.inc": ("lib/hexdump.c", ["int hex_to_bin", "int hex2bin"]),
        "hex_dump.inc": ("lib/hexdump.c", ["int hex_dump_to_buffer"]),
    }
    destination = ROOT / "extracted"
    destination.mkdir(exist_ok=True)
    extraction = []
    for filename, (source, signatures) in selections.items():
        text = (ROOT / "vendor" / source).read_text()
        pieces = []
        for signature in signatures:
            match = re.search(r"^" + re.escape(signature) + r"\([^;]*?\n\{.*?^\}", text, re.M | re.S)
            if not match:
                raise SystemExit(f"Function not found: {signature}")
            # These selected bodies have no column-zero closing braces inside them.
            body = match[0]
            adaptations = []
            if signature == "void *__inline_bsearch":
                # GNU C treats void-pointer arithmetic as byte arithmetic. Eva's
                # parser rejects it; make the identical byte stride explicit.
                body = body.replace("pivot = base +", "pivot = (const char *)base +")
                adaptations.append("Cast base to const char * for GNU void-pointer byte arithmetic.")
            pieces.append(body)
            extraction.append({"output": filename, "source": source,
                "function": signature, "start_line": text.count('\n', 0, match.start()) + 1,
                "end_line": text.count('\n', 0, match.end()) + 1, "adaptations": adaptations})
        license_id = "GPL-2.0-only" if source == "lib/hexdump.c" else "GPL-2.0"
        header = f"/* SPDX-License-Identifier: {license_id}\n * Function bodies from Linux {provenance['tag']}: {source}.\n * Compatibility changes recorded in extraction.json.\n * Original source, comments, and licensing retained in ../vendor/.\n */\n"
        if source == "lib/math/int_sqrt.c":
            header += "/* Copyright (C) 2013 Davidlohr Bueso <davidlohr.bueso@hp.com> */\n"
        (destination / filename).write_text(header + "\n\n".join(pieces) + "\n")
    (destination / "extraction.json").write_text(json.dumps(extraction, indent=2) + "\n")
    print("Verified pinned source hashes; extracted five bodies (one recorded byte-pointer cast).")


if __name__ == "__main__":
    main()
