"""Loopback-only WebDriver and fixture server utilities for local tests."""

import contextlib
import functools
import http.server
import json
import os
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextlib.contextmanager
def site():
    handler = functools.partial(QuietHandler, directory=FIXTURES)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/render.html"
        finally:
            server.shutdown()
            thread.join()


def free_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


class DriverError(RuntimeError):
    pass


class Driver:
    def __init__(self, process, port, log):
        self.process = process
        self.origin = f"http://127.0.0.1:{port}"
        self.log = log
        self.session = None
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(self, method, path, data=None, timeout=30):
        body = None if data is None else json.dumps(data).encode()
        request = urllib.request.Request(
            self.origin + path, data=body, method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with self.opener.open(request, timeout=timeout) as response:
                return json.load(response)["value"]
        except urllib.error.HTTPError as error:
            raise DriverError(error.read().decode(errors="replace")) from error

    def wait_ready(self):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise DriverError(f"Browser terminated early. Inspect {self.log}")
            try:
                if self.call("GET", "/status", timeout=0.25)["ready"]:
                    return
            except (OSError, DriverError):
                pass
            time.sleep(0.025)
        raise DriverError(f"Timed out waiting for WebDriver. Inspect {self.log}")

    def start(self, capabilities=None):
        self.wait_ready()
        value = self.call("POST", "/session", {"capabilities": {"alwaysMatch": capabilities or {}}})
        self.session = value["sessionId"]

    def command(self, method, path, data=None):
        return self.call(method, f"/session/{self.session}{path}", data)

    def navigate(self, address):
        self.command("POST", "/url", {"url": address})

    def script(self, source, *arguments):
        return self.command("POST", "/execute/sync", {"script": source, "args": arguments})


@contextlib.contextmanager
def open_driver(command, log, capabilities=None, *, port=None, start=True, servo=False):
    port = port if port is not None else free_port()
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("wb") as capture:
        started_at = time.perf_counter()
        environment = os.environ.copy()
        no_proxy = ",".join(filter(None, [environment.get("NO_PROXY"), "localhost", "127.0.0.1"]))
        environment.update(NO_PROXY=no_proxy, no_proxy=no_proxy)
        process = subprocess.Popen(
            [str(item).replace("{port}", str(port)) for item in command],
            stdout=capture, stderr=subprocess.STDOUT,
            env=environment,
        )
        driver = Driver(process, port, log)
        driver.started_at = started_at
        try:
            if start:
                driver.start(capabilities)
            yield driver
        finally:
            if driver.session and process.poll() is None:
                try:
                    route = f"/session/{driver.session}"
                    if servo:
                        route += "/servo/shutdown"
                    driver.call("DELETE", route, timeout=5)
                except (OSError, DriverError):
                    pass
            if process.poll() is None:
                try:
                    process.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


def servo_command(executable, profile, *, headless, temporary_flag=None):
    command = [
        executable, "--webdriver", "{port}", "--config-dir", profile, "about:blank",
    ]
    if headless:
        command.append("--headless")
    if temporary_flag:
        command.append(temporary_flag)
    return command
