"""Exercise the address bar and resource filtering in a headed X11 session."""

import argparse
import os
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from native_linux import wait_for_window, x11

BLOCKED_HOST = "blocked.example.test"


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/stall":
            self.server.stalled.set()
            self.server.resume.wait(20)
            return
        if self.path == "/first-party":
            body = b'<title>Missing script</title><script src="/first-party.js"></script>'
        elif self.path == "/first-party.js":
            body = b'document.title = "First party script ran";'
        elif self.path == "/filter":
            port = self.server.server_port
            body = f'''<title>Waiting for filter</title>
                <script src="http://{BLOCKED_HOST}:{port}/tracker.js"
                onerror="document.title='Tracker blocked'"></script>'''.encode()
        elif self.path == "/tracker.js":
            self.server.tracker_hit.set()
            body = b'document.title = "Tracker loaded";'
        else:
            body = b"<title>Local navigation ready</title>"
        self.send_response(200)
        kind = "application/javascript" if self.path.endswith(".js") else "text/html"
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def navigate(process, address, title):
    x11("key", "--clearmodifiers", "ctrl+l")
    x11("type", "--clearmodifiers", address)
    x11("key", "Return")
    if title is not None:
        wait_for_window(process, f"^{title} .* Rust Browser$")


def test(executable, temporary, server):
    profile = temporary / "profile"
    profile.mkdir()
    (profile / "block-domains.txt").write_text(f"{BLOCKED_HOST}\n", encoding="ascii")
    hosts = temporary / "hosts"
    hosts.write_text(f"127.0.0.1 {BLOCKED_HOST}\n", encoding="ascii")
    env = os.environ.copy()
    excluded = ",".join(filter(None, [env.get("NO_PROXY"), "localhost", "127.0.0.1", BLOCKED_HOST]))
    env.update(HOST_FILE=str(hosts), NO_PROXY=excluded, no_proxy=excluded)
    port = server.server_port
    with subprocess.Popen([str(executable), "--config-dir", str(profile)], env=env) as process:
        try:
            window = wait_for_window(process, "^New Tab .* Rust Browser$")
            x11("windowfocus", "--sync", window)
            navigate(process, f"http://{BLOCKED_HOST}:{port}/first-party", "First party script ran")
            navigate(process, f"127.0.0.1:{port}/filter", "Tracker blocked")
            if server.tracker_hit.is_set():
                raise AssertionError("Tracker request reached the server.")
            navigate(process, f"http://127.0.0.1:{port}/stall", None)
            if not server.stalled.wait(5):
                raise AssertionError("The stalled navigation did not start.")
            x11("key", "--clearmodifiers", "ctrl+t")
            wait_for_window(process, "^New Tab .* Rust Browser$")
            navigate(process, f"localhost:{port}/ready", "Local navigation ready")
            x11("key", "--clearmodifiers", "ctrl+q")
            if process.wait(timeout=8):
                raise AssertionError("The browser did not exit cleanly.")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="rust-browser-navigation-") as directory, (
        ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
    ) as server:
        server.tracker_hit = threading.Event()
        server.stalled = threading.Event()
        server.resume = threading.Event()
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            test(args.executable.resolve(), Path(directory), server)
        finally:
            server.resume.set()
            server.shutdown()
            worker.join()
    print("Passed first-party loading, tracker blocking, loopback input and stalled navigation checks.")


if __name__ == "__main__":
    main()
