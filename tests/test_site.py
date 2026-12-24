import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from server import StoreHandler

ROOT = Path(__file__).resolve().parents[1]


class StorefrontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), StoreHandler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=2)

    def fetch(self, path):
        with urllib.request.urlopen(self.base + path) as r:
            return r.status, r.headers, r.read()

    def test_home_renders_brand_and_asset_links(self):
        status, headers, data = self.fetch("/")
        html = data.decode()
        self.assertEqual(status, 200)
        self.assertIn("FORMA", html)
        self.assertIn("styles.css", html)
        self.assertIn("app.js", html)
        self.assertIn("text/html", headers["Content-Type"])

    def test_all_product_photos_exist_and_serve(self):
        for name in ("boucle-chair", "ceramic-vase", "oak-stool", "mushroom-lamp", "linen-cushions", "woven-throw", "hero"):
            with self.subTest(name=name):
                self.assertGreater((ROOT / "assets" / f"{name}.webp").stat().st_size, 1000)
                status, _, data = self.fetch(f"/assets/{name}.webp")
                self.assertEqual(status, 200)
                self.assertTrue(data.startswith(b"RIFF"))

    def test_healthy_endpoint(self):
        with patch.dict(os.environ, {"DEMO_FAIL_HEALTH": "0"}):
            status, headers, data = self.fetch("/healthz")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)["status"], "ok")
        self.assertEqual(headers["Cache-Control"], "no-store")

    def test_intentionally_unhealthy_endpoint(self):
        with patch.dict(os.environ, {"DEMO_FAIL_HEALTH": "1"}):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.fetch("/healthz")
        self.assertEqual(error.exception.code, 503)

    def test_version_metadata(self):
        _, _, data = self.fetch("/api/meta")
        self.assertIn("version", json.loads(data))
        self.assertEqual(json.loads(data)["app"], "forma-and-found")

    def test_sensitive_files_not_served(self):
        for path in ("/server.py", "/Dockerfile", "/buildspec.yml", "/infra/10-bluegreen-pipeline.yaml", "/README.md", "/.git/config", "/assets/../server.py"):
            with self.subTest(path=path):
                with self.assertRaises(urllib.error.HTTPError) as error:
                    self.fetch(path)
                self.assertEqual(error.exception.code, 404)

    def test_frontend_catalog_has_six_products(self):
        js = (ROOT / "app.js").read_text()
        self.assertEqual(js.count("image:'"), 6)
        self.assertIn("dataset.filter", js)
        self.assertIn("localStorage", js)


if __name__ == "__main__":
    unittest.main()
