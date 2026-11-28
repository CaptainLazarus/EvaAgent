#!/usr/bin/env python3
"""Extract the official Linux x86-64 Frama-C binary locally, with no system changes."""
import argparse
import hashlib
from pathlib import Path
import platform
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parent
URL = "https://www.frama-c.com/download/frama-c-linux-x86-64-33.0-Arsenic.run"
SHA256 = "c754c31bb32d151acf7db3bcfdc5181b076bdbff813b19049e984f639eba3735"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Use an already downloaded official installer")
    args = parser.parse_args()
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        parser.error("This installer is for Linux x86-64. Supply your own executable to run.py elsewhere.")
    target = ROOT / ".tools/frama-c"
    if target.exists():
        print(f"Already present: {target}; checking executable")
        subprocess.run([str(target / "bin/frama-c"), "-version"], check=True)
        return
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="eva-setup-") as directory:
        archive = args.archive or Path(directory) / "frama-c.run"
        if not args.archive:
            print("Downloading official Frama-C 33.0 binary (~256 MB). No Heurix.", flush=True)
            with urllib.request.urlopen(URL, timeout=60) as response, archive.open("wb") as out:
                while block := response.read(1024 * 1024):
                    out.write(block)
        with archive.open("rb") as downloaded:
            digest = hashlib.file_digest(downloaded, "sha256").hexdigest()
        if digest != SHA256:
            raise SystemExit("Installer SHA-256 mismatch; refusing extraction.")
        # The binary bundle is relocatable. --noexec avoids install.sh's global symlinks/desktop entries.
        subprocess.run(["bash", str(archive.resolve()), "--noexec", "--noprogress", "--target", str(target)], check=True)
        subprocess.run([str(target / "bin/frama-c"), "-version"], check=True)
    print(f"Ready: {target}")


if __name__ == "__main__":
    main()
