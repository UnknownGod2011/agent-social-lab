"""Exercise the built #evidence view in a fresh, local Chrome on the CI runner.

The fixture lives only in the test HTTP response and never enters web/dist.
Uses Chrome's headless DOM test mode, without installing a browser in production.
"""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/check", "/check-portable", "/exercise.html"):
            body = (self.server.portable if self.path == "/exercise.html"
                    else (ROOT / "web/tests/evidence.html").read_bytes())
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def log_message(self, *args):
        pass


def main():
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        raise RuntimeError("The UI check needs a Chrome or Chromium installation")
    factory = functools.partial(Handler, directory=str(ROOT / "web/dist"))
    with ThreadingHTTPServer(("127.0.0.1", 0), factory) as server, tempfile.TemporaryDirectory() as profile:
        offline = Path(profile) / "exercise.html"
        subprocess.run(["node", "web/scripts/export-evidence.mjs", str(offline)], cwd=ROOT, check=True)
        server.portable = offline.read_bytes()
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for route in ("check", "check-portable"):
                result = subprocess.run([
                    chrome, "--headless", "--disable-gpu", "--disable-background-networking",
                    "--no-first-run", f"--user-data-dir={Path(profile) / route}", "--dump-dom",
                    "--virtual-time-budget=16000", "--force-prefers-reduced-motion",
                    f"http://127.0.0.1:{server.server_port}/{route}",
                ], capture_output=True, text=True, timeout=75, check=True)
                status = result.stdout.split("<output>")[-1].split("</output>")[0][:400]
                print("Evidence UI:", route, status, flush=True)
                if status != "PASS desktop tablet mobile narrow":
                    raise RuntimeError("Evidence UI test failed")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
