"""Attribute the primary Linux browser process's idle PSS on the same display."""

import argparse
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from browser_harness import open_driver, servo_command

MIB = 1024 * 1024


def sample(command, log):
    with open_driver(command, log, servo=True) as driver:
        driver.navigate("about:blank")
        time.sleep(1)
        process = psutil.Process(driver.process.pid)
        counters = {}
        for line in Path(f"/proc/{process.pid}/smaps_rollup").read_text().splitlines():
            name, _, value = line.partition(":")
            if name in {"Pss", "Pss_Anon", "Pss_File", "Pss_Shmem"}:
                counters[name] = int(value.split()[0]) / 1024
        mappings = sorted(process.memory_maps(), key=lambda entry: entry.pss, reverse=True)
        return {
            "mib": counters,
            "largest_mappings_mib": [
                {"name": Path(item.path).name, "pss": item.pss / MIB}
                for item in mappings[:10]
            ],
            "child_processes": len(process.children(recursive=True)),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--output", type=Path, default=Path("benchmarks/linux-memory-profile.json"))
    parser.add_argument("--iterations", type=int, default=3)
    args = parser.parse_args()
    if not sys.platform.startswith("linux") or args.iterations < 1:
        parser.error("Linux and at least one iteration are required.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output = {"scope": "Primary browser process, idle after about:blank"}
    with tempfile.TemporaryDirectory(prefix="rust-browser-memory-") as temporary:
        for mode in ("headless", "headed"):
            runs = []
            for index in range(args.iterations):
                profile = Path(temporary) / f"{mode}-{index}"
                command = servo_command(args.executable.resolve(), profile, headless=mode == "headless")
                runs.append(sample(command, args.output.parent / f"memory-{mode}-{index}.log"))
            output[mode] = {
                "runs": runs,
                "median_mib": {
                    metric: statistics.median(row["mib"][metric] for row in runs)
                    for metric in runs[0]["mib"]
                },
            }
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
