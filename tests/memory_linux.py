"""Compare Servo's reported Linux PSS with the directly sampled kernel value."""

import argparse
import json
import tempfile
from pathlib import Path

from browser_harness import open_driver, servo_command
from smoke import expect_title


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--output", type=Path, default=Path("dist/memory-smoke.json"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="rust-browser-memory-test-") as temporary:
        command = servo_command(args.executable.resolve(), Path(temporary), headless=True)
        with open_driver(command, args.output.parent / "memory-smoke.log", servo=True) as browser:
            browser.navigate("about:memory")
            expect_title(browser, "about:memory")
            data = browser.command("POST", "/execute/async", {
                "script": """
                    const done = arguments[arguments.length - 1];
                    navigator.servo.reportMemory().then(text => done(JSON.parse(text)));
                """,
                "args": [],
            })
            process = next(report for report in data if report["isMainProcess"])
            report = next(item["size"] for item in process["reports"] if item["path"] == ["pss"])
            rollup = Path(f"/proc/{browser.process.pid}/smaps_rollup").read_text()
            pss_line = next(line for line in rollup.splitlines() if line.startswith("Pss:"))
            measured = int(pss_line.split()[1]) * 1024
            assert measured * 0.5 <= report <= measured * 1.5, (report, measured)
    args.output.write_text(
        json.dumps({"browser_pss_bytes": report, "kernel_pss_bytes": measured}, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
