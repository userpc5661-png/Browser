"""Verify that the browser rejects untrusted TLS and offers no certificate override."""

import argparse
import functools
import http.server
import ssl
import subprocess
import tempfile
import threading
import urllib.request
from pathlib import Path

from browser_harness import FIXTURES, QuietHandler, open_driver, servo_command
from smoke import expect_title


def test_tls(executable, output, fixture_dir):
    paths = []

    class TrackingHandler(QuietHandler):
        def do_GET(self):
            paths.append(self.path)
            super().do_GET()

    cert, key = fixture_dir / "test.crt", fixture_dir / "test.key"
    subprocess.run([
        "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
        "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
        "-keyout", str(key), "-out", str(cert),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    handler = functools.partial(TrackingHandler, directory=FIXTURES)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(cert, key)
        server.socket = tls.wrap_socket(server.socket, server_side=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            address = f"https://127.0.0.1:{server.server_port}/render.html"
            trusted_control = urllib.request.build_opener(
                urllib.request.ProxyHandler({}),
                urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(cert))),
            )
            with trusted_control.open(address + "?control", timeout=5) as response:
                assert b"Rust Browser test fixture" in response.read()

            command = servo_command(executable, fixture_dir / "profile", headless=True)
            with open_driver(command, output.parent / "tls-smoke.log", servo=True) as browser:
                browser.navigate(address + "?browser")
                expect_title(browser, "Certificate error")
                assert browser.script(
                    "return Array.from(document.querySelectorAll('button'), button => button.textContent.trim());"
                ) == ["Go back"]
            assert paths == ["/render.html?control"], paths
        finally:
            server.shutdown()
            thread.join()

    output.write_text(
        '{"passed":["verified control connection","blocked untrusted TLS","no override control"]}\n',
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--output", type=Path, default=Path("dist/tls-smoke.json"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rust-browser-tls-") as temporary:
        test_tls(args.executable.resolve(), args.output, Path(temporary))


if __name__ == "__main__":
    main()
