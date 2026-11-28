"""Fetch the exact Servo commit and apply the Rust Browser source overlay."""

import argparse
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(source, *arguments, check=True):
    return subprocess.run(
        ["git", "-C", str(source), *arguments],
        text=True, check=check, capture_output=True,
    )


def prepare(source):
    source = source.resolve()
    revision = (ROOT / "servo-revision.txt").read_text().strip()
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("The Servo revision must be a full Git commit ID.")

    if not source.exists():
        source.mkdir(parents=True)
    if not (source / ".git").exists():
        if any(source.iterdir()):
            raise ValueError(f"Refusing to initialize a nonempty directory: {source}")
        git(source, "init").check_returncode()
    if os.name == "nt":
        git(source, "config", "core.longpaths", "true")
    head = git(source, "rev-parse", "HEAD", check=False)
    if head.returncode:
        # Check out the pinned LF source exactly as stored in Git on all hosts.
        git(source, "config", "core.autocrlf", "false")
        subprocess.run(
            ["git", "-C", str(source), "fetch", "--depth=1",
             "https://github.com/servo/servo.git", revision],
            check=True,
        )
        git(source, "checkout", "--detach", "FETCH_HEAD")
        head = git(source, "rev-parse", "HEAD")
    if head.stdout.strip() != revision:
        raise ValueError(f"Expected Servo {revision} in {source}, got {head.stdout.strip()}.")

    patch = (ROOT / "patches" / "servo-shell.patch").read_bytes().replace(b"\r\n", b"\n")

    def apply(*options):
        return subprocess.run(
            ["git", "-C", str(source), "apply", *options, "-"],
            input=patch, capture_output=True,
        )

    check = apply("--check")
    if check.returncode == 0:
        apply().check_returncode()
    elif apply("--reverse", "--check").returncode != 0:
        raise ValueError(
            "The Servo tree has conflicting changes. Prepare a clean directory.\n"
            + check.stderr.decode(errors="replace")
        )

    overlay = ROOT / "overlay"
    for item in sorted(overlay.rglob("*")):
        if item.is_file():
            destination = source / item.relative_to(overlay)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists() and destination.read_bytes() != item.read_bytes():
                raise ValueError(f"Conflicting overlay file: {destination}")
            shutil.copyfile(item, destination)
    print(f"Prepared Servo {revision} in {source}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / ".build" / "servo")
    arguments = parser.parse_args()
    try:
        prepare(arguments.source)
    except subprocess.CalledProcessError as error:
        parser.exit(error.returncode, (error.stderr or str(error)) + "\n")
