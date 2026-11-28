"""Exercise the compiled browser against a deterministic loopback fixture."""

import argparse
import base64
import io
import json
import tempfile
import time
from pathlib import Path

from PIL import Image

from browser_harness import open_driver, servo_command, site


def expect_title(driver, title):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        actual = driver.command("GET", "/title")
        if actual == title:
            return
        time.sleep(0.025)
    raise AssertionError(f"Expected title {title!r}, got {actual!r}")


def test_navigation(driver, fixture):
    driver.navigate(fixture)
    expect_title(driver, "Script executed")
    assert driver.script("return getComputedStyle(document.querySelector('#marker')).backgroundColor;") == "rgb(37, 191, 128)"
    png = base64.b64decode(driver.command("GET", "/screenshot"))
    with Image.open(io.BytesIO(png)) as screenshot:
        assert screenshot.convert("RGB").getpixel((45, 45)) == (37, 191, 128)
    assert "rust_browser_fixture=present" in driver.script("return document.cookie;")
    driver.navigate(fixture + "?next=1")
    expect_title(driver, "Second fixture")
    driver.command("POST", "/back", {})
    assert driver.command("GET", "/url") == fixture
    driver.command("POST", "/forward", {})
    assert driver.command("GET", "/url") == fixture + "?next=1"
    driver.command("POST", "/refresh", {})
    expect_title(driver, "Second fixture")
    # ServoShell opens WebDriver browsing contexts in separate windows.
    first = driver.command("GET", "/window")
    second = driver.command("POST", "/window/new", {"type": "tab"})["handle"]
    assert second != first
    driver.command("POST", "/window", {"handle": second})
    driver.navigate(fixture)
    expect_title(driver, "Script executed")
    assert first in driver.command("DELETE", "/window")
    driver.command("POST", "/window", {"handle": first})


def test_isolation(executable, profile, fixture, args):
    first = servo_command(executable, profile, headless=args.headless)
    private = servo_command(executable, profile, headless=args.headless, temporary_flag="--private")
    with open_driver(first, args.report.parent / "smoke-regular.log", servo=True) as ordinary:
        ordinary.navigate(fixture)
        ordinary.script("localStorage.setItem('shared_check', 'present');")
        ordinary.script("document.cookie = 'shared_cookie=present; Max-Age=7200; Path=/';")
        assert ordinary.script("return localStorage.getItem('shared_check');") == "present"
    with open_driver(first, args.report.parent / "smoke-regular-reopen.log", servo=True) as ordinary:
        ordinary.navigate(fixture)
        assert ordinary.script("return localStorage.getItem('shared_check');") == "present"
        assert "shared_cookie=present" in ordinary.script("return document.cookie;")
    with open_driver(private, args.report.parent / "smoke-private.log", servo=True) as isolated:
        isolated.navigate(fixture)
        assert isolated.script("return localStorage.getItem('shared_check');") is None
        assert "shared_cookie=present" not in isolated.script("return document.cookie;")
        isolated.script("localStorage.setItem('private_check', 'present');")
        isolated.script("document.cookie = 'private_cookie=present; Max-Age=7200; Path=/';")
    with open_driver(private, args.report.parent / "smoke-private-reopen.log", servo=True) as isolated:
        isolated.navigate(fixture)
        assert isolated.script("return localStorage.getItem('private_check');") is None
        assert "private_cookie=present" not in isolated.script("return document.cookie;")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--upstream-baseline", action="store_true")
    parser.add_argument("--small-texture-atlases", action="store_true")
    parser.add_argument("--report", type=Path, default=Path("dist/smoke.json"))
    args = parser.parse_args()
    passed = []
    with tempfile.TemporaryDirectory(prefix="rust-browser-smoke-") as temporary, site() as fixture:
        profile = Path(temporary) / "profile"
        command = servo_command(args.executable.resolve(), profile, headless=args.headless)
        if args.small_texture_atlases:
            command.extend(["--pref", "gfx_small_texture_atlases=true"])
        with open_driver(command, args.report.parent / "smoke-navigation.log", servo=True) as driver:
            test_navigation(driver, fixture)
        passed.extend(["local navigation", "CSS style", "JavaScript", "rendered pixel", "cookies", "new and closed WebDriver context"])
        if not args.upstream_baseline:
            test_isolation(args.executable.resolve(), profile, fixture, args)
            passed.append("private storage isolation")
    args.report.write_text(json.dumps({"passed": passed}, indent=2) + "\n", encoding="utf-8")
    print(f"Passed {len(passed)} checks.")


if __name__ == "__main__":
    main()
