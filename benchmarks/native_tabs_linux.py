"""Measure PSS with actual Rust Browser tabs in one Linux X11 window."""

import argparse
import json
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from benchmark import memory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from browser_harness import site
from native_linux import wait_for_window, x11

NEW_TAB = "^New Tab .* Rust Browser$"
LOADED = "^Second fixture .* Rust Browser$"


def measure(executable, profile, fixture, mode):
    profile.mkdir()
    config = profile / "browser-profile.json"
    config.write_text(json.dumps({"version": 1, "mode": mode}), encoding="utf-8")
    addresses = [f"{fixture}?tab={i}" for i in range(1, 11)]
    with subprocess.Popen([str(executable), "--config-dir", str(profile)]) as child:
        def sample():
            time.sleep(3)
            size, _ = memory(child.pid)
            if size is None:
                raise RuntimeError("PSS is unavailable for the browser process tree.")
            return size

        try:
            window = wait_for_window(child, NEW_TAB)
            x11("windowfocus", "--sync", window)
            sizes = {"new_tab": sample()}
            for index, address in enumerate(addresses, 1):
                if index > 1:
                    x11("key", "--clearmodifiers", "ctrl+t")
                    wait_for_window(child, NEW_TAB)
                x11("key", "--clearmodifiers", "ctrl+l")
                x11("type", "--clearmodifiers", address)
                x11("key", "Return")
                wait_for_window(child, LOADED)
                if index in (1, 5, 10):
                    sizes[str(index)] = sample()

            for _ in range(9):
                x11("key", "--clearmodifiers", "ctrl+w")
                wait_for_window(child, LOADED)
            sizes["after_closing_nine"] = sample()
            x11("key", "--clearmodifiers", "ctrl+q")
            if child.wait(timeout=15):
                raise RuntimeError("Browser did not close cleanly.")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()

    saved = json.loads(config.read_text(encoding="utf-8"))
    if saved["session"] != addresses[:1] or set(saved["recent"]) != set(addresses[1:]):
        raise RuntimeError("The saved session does not match the measured tab sequence.")
    return sizes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--mode", choices=["Balanced", "Ultra Lite"], default="Balanced")
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("dist/native-tabs-linux.json"))
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("At least one iteration is required.")

    samples = []
    with tempfile.TemporaryDirectory(prefix="rust-browser-native-tabs-") as temporary, site() as fixture:
        for index in range(args.iterations):
            profile = Path(temporary) / f"profile-{index}"
            samples.append(measure(args.executable.resolve(), profile, fixture, args.mode))

    report = {
        "host": platform.platform(),
        "scope": "Local fixture in one native X11 window, without WebDriver",
        "mode": args.mode,
        "samples_mib_pss": samples,
        "median_mib_pss": {
            state: statistics.median(sample[state] for sample in samples)
            for state in samples[0]
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["median_mib_pss"], indent=2))


if __name__ == "__main__":
    main()
