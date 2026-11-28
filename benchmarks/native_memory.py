"""Measure a single normal browser window without launching WebDriver."""

import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchmark import MEMORY_METRIC, cpu, memory


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/loaded":
            self.server.loaded.set()
            body = b"OK"
        else:
            body = b"""<!doctype html><title>Memory fixture</title>
<style>body{background:#20304a;color:white}</style>
<h1>Memory fixture</h1><script>window.onload=()=>fetch('/loaded')</script>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def measure(executable, profile, mode, url, page_ready, log):
    profile.mkdir()
    (profile / "browser-profile.json").write_text(
        json.dumps({"version": 1, "mode": mode}), encoding="utf-8",
    )
    env = os.environ.copy()
    no_proxy = ",".join(filter(None, [env.get("NO_PROXY"), "localhost", "127.0.0.1"]))
    env.update(NO_PROXY=no_proxy, no_proxy=no_proxy)
    with log.open("wb") as output, subprocess.Popen(
        [str(executable), "--config-dir", str(profile), url],
        env=env, stdout=output, stderr=subprocess.STDOUT,
    ) as browser:
        try:
            if page_ready is not None and not page_ready.wait(15):
                raise RuntimeError(f"Fixture script did not finish. See {log}.")
            time.sleep(3)
            if browser.poll() is not None:
                raise RuntimeError(f"Browser exited before measurement. See {log}.")
            size_mib, process_count = memory(browser.pid)
            if size_mib is None:
                raise RuntimeError(f"{MEMORY_METRIC} is unavailable for the browser process tree.")
            return {
                "memory_mib": size_mib,
                "processes": process_count,
                "cpu_percent_of_one_core": cpu(browser.pid),
            }
        finally:
            if browser.poll() is None:
                browser.terminate()
                try:
                    browser.wait(4)
                except subprocess.TimeoutExpired:
                    browser.kill()
                    browser.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("dist/native-memory.json"))
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("At least one iteration is required.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    cases = [
        ("candidate-balanced", args.executable.resolve(), "Balanced"),
        ("candidate-ultra-lite", args.executable.resolve(), "Ultra Lite"),
    ]
    if args.baseline:
        cases.insert(0, ("baseline-balanced", args.baseline.resolve(), "Balanced"))
    results = {label: {"idle": [], "one_page": []} for label, _, _ in cases}
    with tempfile.TemporaryDirectory(prefix="rust-browser-native-memory-") as temporary, (
        ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
    ) as server:
        server.loaded = threading.Event()
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            fixture_url = f"http://127.0.0.1:{server.server_port}/"
            for run in range(args.iterations):
                offset = run % len(cases)
                for label, executable, mode in cases[offset:] + cases[:offset]:
                    for state, url in (("idle", "about:blank"), ("one_page", fixture_url)):
                        name = f"memory-{label}-{run}-{state}"
                        server.loaded.clear()
                        sample = measure(
                            executable, Path(temporary) / name, mode, url,
                            server.loaded if state == "one_page" else None,
                            args.output.parent / f"{name}.log",
                        )
                        results[label][state].append(sample)
        finally:
            server.shutdown()
            thread.join()
    report = {
        "host": platform.platform(),
        "scope": "Single headed window in a fresh profile, without WebDriver",
        "memory_metric": MEMORY_METRIC,
        "samples": results,
        "median_mib": {
            label: {state: statistics.median(row["memory_mib"] for row in samples)
                    for state, samples in states.items()}
            for label, states in results.items()
        },
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["median_mib"], indent=2))


if __name__ == "__main__":
    main()
