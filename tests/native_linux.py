"""Drive native ServoShell controls through an X11 display using xdotool."""

import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path

from browser_harness import site


def x11(*arguments):
    return subprocess.run(
        ["xdotool", *arguments], check=True, text=True, capture_output=True, timeout=5,
    ).stdout.strip()


def wait_for_window(process, title):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"Browser exited early with status {process.returncode}")
        try:
            windows = x11("search", "--all", "--onlyvisible", "--pid", str(process.pid), "--name", title)
            return windows.splitlines()[0]
        except subprocess.CalledProcessError:
            time.sleep(0.1)
    raise AssertionError(f"No browser window matched {title!r}")


def test_browser(executable, profile, fixture, output):
    with (output / "native-linux.log").open("wb") as log, subprocess.Popen(
        [str(executable), "--config-dir", str(profile)],
        stdout=log, stderr=subprocess.STDOUT,
    ) as process:
        try:
            window = wait_for_window(process, "^New Tab .* Rust Browser$")
            x11("windowfocus", "--sync", window)
            x11("key", "--clearmodifiers", "ctrl+l")
            x11("type", "--clearmodifiers", fixture)
            x11("key", "Return")
            wait_for_window(process, "^Script executed .* Rust Browser$")
            x11("key", "--clearmodifiers", "ctrl+t")
            wait_for_window(process, "^New Tab .* Rust Browser$")
            x11("key", "--clearmodifiers", "ctrl+l")
            x11("type", "--clearmodifiers", fixture + "?next=1")
            x11("key", "Return")
            wait_for_window(process, "^Second fixture .* Rust Browser$")
            x11("key", "--clearmodifiers", "ctrl+w")
            wait_for_window(process, "^Script executed .* Rust Browser$")
            x11("key", "--clearmodifiers", "ctrl+shift+t")
            wait_for_window(process, "^Second fixture .* Rust Browser$")
            x11("key", "--clearmodifiers", "ctrl+q")
            if process.wait(timeout=15):
                raise AssertionError("Browser did not exit cleanly")
        finally:
            if process.poll() is None:
                process.kill()

    snapshot = json.loads((profile / "browser-profile.json").read_text())
    assert snapshot["recent"][0] == fixture + "?next=1"
    assert set(snapshot["history"]) == {fixture, fixture + "?next=1"}
    assert snapshot["session"] == [fixture, fixture + "?next=1"]
    (output / "native-linux.json").write_text(json.dumps({
        "passed": ["offline startup", "open tab", "address navigation", "close tab", "reopen tab", "persist profile"],
    }, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--output", type=Path, default=Path("dist"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rust-browser-native-") as temporary, site() as fixture:
        test_browser(args.executable.resolve(), Path(temporary) / "profile", fixture, args.output)


if __name__ == "__main__":
    main()
