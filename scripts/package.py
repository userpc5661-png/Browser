"""Wrap tested Servo packages with product documentation and SHA-256 checksums."""

import argparse
import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from prepare import ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / ".build" / "servo")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    source = args.source.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    windows = os.name == "nt"
    mach = source / ("mach.bat" if windows else "mach")
    subprocess.run([str(mach), "package", "--release"], cwd=source, check=True)
    upstream = source / "target" / "release"
    archive = upstream / ("msi/ServoShell.zip" if windows else "servo-tech-demo.tar.gz")
    if not archive.is_file():
        parser.error(f"Expected upstream packaging output does not exist: {archive}")

    stem = "rust-browser-0.1.0-alpha-" + ("windows-x86_64" if windows else "linux-x86_64")
    with tempfile.TemporaryDirectory() as temporary:
        stage = Path(temporary)
        shutil.unpack_archive(archive, stage)
        root = stage / "servo"
        executable = root / ("servoshell.exe" if windows else "servoshell")
        if not executable.is_file():
            parser.error("Servo packaging did not include the compiled executable.")
        executable = executable.rename(root / ("rust-browser.exe" if windows else "rust-browser"))
        subprocess.run([str(executable), "--version"], cwd=root, check=True, timeout=30)
        for filename in ("LICENSE", "THIRD_PARTY_NOTICES", "LIMITATIONS.md", "BUILD.md"):
            shutil.copyfile(ROOT / filename, root / filename)
        if not windows:
            shutil.copytree(ROOT / "packaging", root / "desktop-integration")
        root.rename(stage / "rust-browser")
        packaged = Path(shutil.make_archive(
            str(output / stem), "zip" if windows else "gztar",
            root_dir=stage, base_dir="rust-browser",
        ))

    artifacts = [packaged]
    if windows:
        artifacts.append(output / (stem + "-setup.exe"))
        shutil.copyfile(upstream / "msi/ServoShell.exe", artifacts[-1])
    for artifact in artifacts:
        with artifact.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()
        artifact.with_name(artifact.name + ".sha256").write_text(
            f"{digest}  {artifact.name}\n", encoding="ascii", newline="\n",
        )
        print(artifact)


if __name__ == "__main__":
    main()
