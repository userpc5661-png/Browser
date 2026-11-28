"""Build the prepared Windows or Linux desktop application using Servo mach."""

import argparse
import os
import platform
import subprocess
from pathlib import Path

from prepare import ROOT, prepare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / ".build" / "servo")
    parser.add_argument("--log", type=Path, default=ROOT / "dist" / "build.log")
    args = parser.parse_args()
    if platform.system() not in {"Linux", "Windows"}:
        parser.error("The supported build hosts are Linux and Windows.")
    source = args.source.resolve()
    prepare(source)
    args.log.parent.mkdir(parents=True, exist_ok=True)
    mach = "mach.bat" if os.name == "nt" else "mach"
    environment = os.environ.copy()
    environment.setdefault("CARGO_PROFILE_RELEASE_LTO", "thin")
    environment.setdefault("CARGO_INCREMENTAL", "0")
    with args.log.open("w", encoding="utf-8") as log:
        with subprocess.Popen(
            [str(source / mach), "build", "--release", "--locked"],
            cwd=source, env=environment, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
        ) as process:
            for line in process.stdout:
                print(line, end="", flush=True)
                log.write(line)
                log.flush()
            return process.wait()


if __name__ == "__main__":
    raise SystemExit(main())
