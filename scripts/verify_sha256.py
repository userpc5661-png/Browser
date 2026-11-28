"""Verify package checksums with either LF or CRLF line endings."""

import argparse
import hashlib
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    args = parser.parse_args()
    artifact = args.artifact
    manifest = artifact.with_name(artifact.name + ".sha256")
    expected, separator, name = manifest.read_text(encoding="ascii").rstrip("\n").partition("  ")
    if not separator or name != artifact.name:
        parser.exit(1, f"Invalid SHA-256 manifest for {artifact.name}.\n")
    with artifact.open("rb") as source:
        actual = hashlib.file_digest(source, "sha256").hexdigest()
    if actual != expected.lower():
        parser.exit(1, f"SHA-256 mismatch for {artifact.name}.\n")
    print(f"{artifact.name}: OK")


if __name__ == "__main__":
    main()
