"""Zero-dependency production-friendly HTTP server for the Demo 3 storefront."""
from __future__ import annotations

import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

BASE_DIR = Path(__file__).resolve().parent
VERSION = os.getenv("APP_VERSION", "v1")


class StoreHandler(SimpleHTTPRequestHandler):
    server_version = "FormaFoundDemo/1.0"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/healthz":
            healthy = os.getenv("DEMO_FAIL_HEALTH", "0") != "1"
            self.send_json({"status": "ok" if healthy else "unhealthy", "version": VERSION}, 200 if healthy else 503)
        elif path == "/api/meta":
            self.send_json({"version": VERSION, "app": "forma-and-found", "environment": os.getenv("APP_ENV", "demo")})
        elif path == "/api/products":
            self.send_json({"message": "This classroom storefront uses a local client-side catalog."})
        else:
            # Prevent accidental exposure of source/build/infra files via web root.
            decoded = unquote(path)
            safe_files = {"/", "/index.html", "/styles.css", "/app.js"}
            is_asset = decoded.startswith("/assets/") and decoded.endswith(".webp") and decoded.count("/") == 2
            if decoded not in safe_files and not is_asset:
                self.send_error(404)
                return
            if decoded == "/":
                self.path = "/index.html"
            super().do_GET()

    def do_HEAD(self):
        self.send_error(405)

    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        if urlsplit(self.path).path.endswith(".html") or urlsplit(self.path).path in ("/", "/index.html"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    print(f"Forma & Found {VERSION} listening on :{port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), StoreHandler).serve_forever()
