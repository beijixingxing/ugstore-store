#!/usr/bin/env python3
"""Self-tests for scripts/validate_catalog.py (stdlib unittest)."""
import hashlib
import http.server
import json
import os
import sys
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_catalog as vc  # noqa: E402


def good_app(name="com.example.app", url=None):
    payload = b"fake-upk-bytes"
    if url is None:
        url = "https://example.com/upk/amd64_nasync_%s_1.0.0.0001.upk" % name
    return {
        "appname": name,
        "display_name": "Example App",
        "upk_version": "1.0.0.0001",
        "download_urls": {"amd64": url},
        "assets": [{
            "kind": "upk",
            "platform": "amd64",
            "url": url,
            "file_name": os.path.basename(url),
            "label": "amd64",
            "size": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }],
        "platforms": ["amd64"],
    }


class CatalogValidatorTests(unittest.TestCase):
    def test_repository_catalog_is_valid(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apps.json")
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        errors = []
        vc.validate_catalog(data, errors)
        self.assertEqual(errors, [])

    def test_minimal_valid_catalog(self):
        errors = []
        vc.validate_catalog({"apps": [good_app()], "sources": []}, errors)
        self.assertEqual(errors, [])

    def test_invalid_fields_are_rejected(self):
        app = good_app()
        app["upk_version"] = "1.0.0"
        app["category"] = "unknown"
        app["display_name"] = ""
        app["assets"][0]["sha256"] = "ABC"
        app["assets"][0]["file_name"] = "../bad.upk"
        app["download_urls"]["amd64"] = "https://user:pass@example.com/app.upk"
        app["gateway_probe"] = {"path": "/", "match": ""}
        app["install_params"] = [{"key": "BAD KEY", "name": ""}]
        errors = []
        vc.validate_catalog({"apps": [app]}, errors)
        joined = "\n".join(errors)
        for needle in ("upk_version", "category", "display_name", "sha256", "file_name",
                       "credentials", "gateway_probe", "install_params"):
            self.assertIn(needle, joined)

    def test_download_urls_must_match_assets(self):
        app = good_app()
        app["download_urls"]["amd64"] = "https://example.com/other.upk"
        errors = []
        vc.validate_catalog({"apps": [app]}, errors)
        self.assertTrue(any("must match assets" in e for e in errors), errors)

    def test_duplicate_appname(self):
        errors = []
        vc.validate_catalog({"apps": [good_app(), good_app()]}, errors)
        self.assertTrue(any("duplicate appname" in e for e in errors), errors)

    def test_sources_structure(self):
        app = good_app()
        data = {
            "apps": [app],
            "sources": [
                {"url": "https://example.com/src.json", "appnames": [app["appname"]]},
                {"url": "https://example.com/src.json", "appnames": ["com.other.app"]},
            ],
        }
        errors = []
        vc.validate_catalog(data, errors)
        joined = "\n".join(errors)
        self.assertIn("already an inline app", joined)
        self.assertIn("duplicate source URL", joined)

    def test_check_remote_allowlist(self):
        good = good_app("com.example.remote")
        remote_bytes = json.dumps({"apps": [good]}).encode()
        server = LocalServer({"/remote.json": remote_bytes, "/app.upk": b"fake-upk-bytes"})
        self.addCleanup(server.close)
        data = {
            "apps": [good_app()],
            "sources": [{"url": server.url("/remote.json"), "appnames": ["com.example.remote"]}],
        }
        errors = []
        vc.validate_catalog(data, errors, check_remote=True, allow_private=True)
        self.assertEqual(errors, [])

        data["sources"][0]["appnames"] = ["com.example.missing"]
        errors = []
        vc.validate_catalog(data, errors, check_remote=True, allow_private=True)
        self.assertTrue(any("does not contain appname" in e for e in errors), errors)

    def test_private_remote_blocked_by_default(self):
        good = good_app("com.example.remote")
        remote_bytes = json.dumps({"apps": [good]}).encode()
        server = LocalServer({"/remote.json": remote_bytes})
        self.addCleanup(server.close)
        data = {
            "apps": [good_app()],
            "sources": [{"url": server.url("/remote.json"), "appnames": ["com.example.remote"]}],
        }
        errors = []
        vc.validate_catalog(data, errors, check_remote=True)
        self.assertTrue(any("non-public" in e for e in errors), errors)

    def test_assets_required_and_unknown_fields_rejected(self):
        app = good_app()
        del app["assets"]
        app["unexpected"] = 1
        errors = []
        vc.validate_catalog({"apps": [app]}, errors)
        joined = "\n".join(errors)
        self.assertIn("assets is required", joined)
        self.assertIn("unknown field 'unexpected'", joined)

        app2 = good_app()
        app2["assets"][0]["bad"] = True
        errors = []
        vc.validate_catalog({"apps": [app2]}, errors)
        self.assertIn("unknown field 'bad'", "\n".join(errors))

    def test_check_assets_download_verification(self):
        payload = b"real-upk-content-for-test"
        server = LocalServer({"/app.upk": payload})
        self.addCleanup(server.close)
        url = server.url("/app.upk")
        app = good_app(url=url)
        app["assets"][0]["size"] = len(payload)
        app["assets"][0]["sha256"] = hashlib.sha256(payload).hexdigest()
        errors = []
        vc.validate_catalog({"apps": [app]}, errors, check_assets=True, allow_private=True)
        self.assertEqual(errors, [])

        bad_sha = json.loads(json.dumps(app))
        bad_sha["assets"][0]["sha256"] = "0" * 64
        errors = []
        vc.validate_catalog({"apps": [bad_sha]}, errors, check_assets=True, allow_private=True)
        self.assertTrue(any("sha256 mismatch" in e for e in errors), errors)

        bad_size = json.loads(json.dumps(app))
        bad_size["assets"][0]["size"] = len(payload) + 1
        errors = []
        vc.validate_catalog({"apps": [bad_size]}, errors, check_assets=True, allow_private=True)
        self.assertTrue(any("size" in e for e in errors), errors)

    def test_only_app_filter(self):
        app = good_app()
        errors = []
        vc.validate_catalog({"apps": [app]}, errors, only_app="com.example.missing")
        self.assertTrue(any("not found" in e for e in errors), errors)


class LocalServer:
    def __init__(self, files):
        self.files = dict(files)

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(handler):
                body = self.files.get(handler.path)
                if body is None:
                    handler.send_response(404)
                    handler.end_headers()
                    return
                handler.send_response(200)
                handler.send_header("Content-Type", "application/octet-stream")
                handler.send_header("Content-Length", str(len(body)))
                handler.end_headers()
                handler.wfile.write(body)

            def log_message(handler, *args):
                pass

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def url(self, path):
        return "http://127.0.0.1:%d%s" % (self.port, path)

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
