"""Measure browser process trees and WebDriver timings on Windows and Linux."""

import argparse
import collections
import json
import platform
import statistics
import sys
import tempfile
import threading
import time
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from browser_harness import DriverError, open_driver, servo_command, site

PUBLIC = {
    "Example": "https://example.com/",
    "Wikipedia": "https://en.wikipedia.org/wiki/Main_Page",
    "Google": "https://www.google.com/",
    "GitHub": "https://github.com/",
    "Reddit": "https://www.reddit.com/",
    "YouTube": "https://www.youtube.com/",
    "ChatGPT": "https://chatgpt.com/",
    "Instagram": "https://www.instagram.com/",
}
MIB = 1024 * 1024
MEMORY_METRIC = "PSS" if sys.platform.startswith("linux") else "USS"


def processes(pid):
    try:
        root = psutil.Process(pid)
        return [root, *root.children(recursive=True)]
    except psutil.NoSuchProcess:
        return []


def memory(pid, exclude=None):
    total = 0
    count = 0
    for process in processes(pid):
        if process.pid == exclude:
            continue
        try:
            details = process.memory_full_info()
            total += getattr(details, MEMORY_METRIC.lower())
            count += 1
        except psutil.NoSuchProcess:
            continue
        except (psutil.AccessDenied, AttributeError):
            return None, None
    return (total / MIB, count) if count else (None, None)


def cpu(pid, duration=2.0, exclude=None):
    def snapshot():
        samples = {}
        for process in processes(pid):
            if process.pid == exclude:
                continue
            try:
                identity = process.pid, process.create_time()
                times = process.cpu_times()
                samples[identity] = times.user + times.system
            except psutil.NoSuchProcess:
                continue
            except psutil.AccessDenied:
                return None
        return samples

    first = snapshot()
    start = time.perf_counter()
    time.sleep(duration)
    last = snapshot()
    if first is None or last is None:
        return None
    delta = sum(max(0, value - first.get(key, 0)) for key, value in last.items())
    return 100 * delta / (time.perf_counter() - start)


def browser_configuration(name, executable, profile, headless):
    if name == "servo":
        return servo_command(executable, profile, headless=headless), {}
    if name == "firefox":
        options = {"args": ["-profile", str(profile)] + (["-headless"] if headless else [])}
        return [executable, "--port", "{port}"], {"moz:firefoxOptions": options}
    options = {"args": [f"--user-data-dir={profile}"] + (["--headless=new"] if headless else [])}
    engine = "goog:chromeOptions" if name == "chrome" else "ms:edgeOptions"
    return [executable, "--port={port}"], {engine: options}


def sample(name, tool, profile, fixture, headless, public, log):
    command, caps = browser_configuration(name, tool, profile, headless)
    profile.mkdir(exist_ok=True)
    result = {}
    with open_driver(command, log, start=False, servo=name == "servo") as driver:
        pid = driver.process.pid
        exclude = pid if name != "servo" else None
        peaks = []
        stop = threading.Event()

        def sample_peak():
            while not stop.wait(0.2):
                value, _ = memory(pid, exclude)
                if value is not None:
                    peaks.append(value)

        observer = threading.Thread(target=sample_peak)
        observer.start()
        try:
            start = driver.started_at
            driver.start(caps)
            driver.navigate("about:blank")
            result["automation_startup_ms"] = (time.perf_counter() - start) * 1000
            time.sleep(0.5)
            result["idle_mib"], result["idle_processes"] = memory(pid, exclude)
            result["idle_cpu_percent_of_one_core"] = cpu(pid, exclude=exclude)

            start = time.perf_counter()
            driver.navigate(fixture)
            result["local_navigation_ms"] = (time.perf_counter() - start) * 1000
            result["local_fcp_ms"] = driver.script(
                "return performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? null;"
            )
            result["one_context_mib"], _ = memory(pid, exclude)
            try:
                result["scroll_frame_intervals_ms"] = driver.command("POST", "/execute/async", {
                    "script": """
                        const done = arguments[arguments.length - 1], intervals = [];
                        let previous;
                        function frame(now) {
                            if (previous !== undefined) intervals.push(now - previous);
                            previous = now;
                            window.scrollBy(0, 15);
                            if (intervals.length >= 30) done(intervals);
                            else requestAnimationFrame(frame);
                        }
                        requestAnimationFrame(frame);
                    """,
                    "args": [],
                })
            except (OSError, DriverError) as error:
                result["scroll_error"] = str(error)

            for count in range(2, 11):
                new = driver.command("POST", "/window/new", {"type": "tab"})
                driver.command("POST", "/window", {"handle": new["handle"]})
                driver.navigate(fixture)
                if count in {5, 10}:
                    result[f"{count}_contexts_mib"], _ = memory(pid, exclude)
            time.sleep(0.5)
            if name != "servo":
                result["ten_context_cpu_percent_of_one_core"] = cpu(pid, exclude=exclude)

            if public:
                result["public_sites"] = {}
                for label, address in PUBLIC.items():
                    try:
                        start = time.perf_counter()
                        driver.navigate(address)
                        latency = (time.perf_counter() - start) * 1000
                        final_url = driver.command("GET", "/url")
                        title = driver.script("return document.title;")
                        result["public_sites"][label] = {
                            "automation_navigation_ms": latency,
                            "final_url": final_url,
                            "title": title,
                            "browser_error": title == "Error loading page" or final_url.startswith(("about:", "servo:")),
                        }
                    except (OSError, DriverError) as error:
                        result["public_sites"][label] = {"error": str(error)}
        finally:
            stop.set()
            observer.join()
        result["sampled_peak_mib"] = max(peaks, default=None)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--label", default="Rust Browser")
    parser.add_argument("--output", type=Path, default=Path("benchmarks/latest.json"))
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--public-sites", action="store_true")
    for comparison in ("chrome", "firefox", "edge"):
        parser.add_argument(f"--{comparison}-driver", type=Path)
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("At least one iteration is required.")
    targets = {"servo": args.executable}
    for name in ("chrome", "firefox", "edge"):
        candidate = getattr(args, f"{name}_driver")
        if candidate:
            targets[name] = candidate
    args.output.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "host": platform.platform(),
        "servo_label": args.label,
        "headless": args.headless,
        "memory_metric": MEMORY_METRIC,
        "logical_cpus": psutil.cpu_count(),
        "comparisons_not_run": [name for name in ("chrome", "firefox", "edge") if name not in targets],
        "browser_results": {},
    }
    failures = 0
    with tempfile.TemporaryDirectory(prefix="rust-browser-benchmark-") as temporary, site() as fixture:
        for name, tool in targets.items():
            runs = []
            samples = collections.defaultdict(list)
            for round_number in range(args.iterations + 1):
                profile = Path(temporary) / name
                try:
                    run = sample(
                        name, tool.resolve(), profile, fixture, args.headless, args.public_sites,
                        args.output.parent / f"{name}-{round_number}.log",
                    )
                    if round_number:
                        for key, value in run.items():
                            if isinstance(value, (int, float)):
                                samples[key].append(value)
                    runs.append(run)
                except (DriverError, OSError) as error:
                    failures += 1
                    runs.append({"error": str(error)})
            summary["browser_results"][name] = {
                "first_profile_launch": runs[0],
                "warm_profile_runs": runs[1:],
                "warm_medians": {key: statistics.median(values) for key, values in samples.items()},
            }
    args.output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(args.output)
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
