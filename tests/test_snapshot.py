import http.server
import importlib.util
import json
import os
import tempfile
import threading
import unittest

HERE = os.path.dirname(__file__)
spec = importlib.util.spec_from_file_location("snapshot", os.path.join(HERE, "..", "charts", "gtm-tool-finder-snapshot", "files", "snapshot.py"))
snap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snap)


class FakeKube(http.server.BaseHTTPRequestHandler):
    store = {}
    log = []

    def _send(self, code, body):
        raw = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")

    def do_PUT(self):
        FakeKube.log.append(("PUT", self.path, self.headers.get("Authorization")))
        name = self.path.rsplit("/", 1)[1]
        if name not in FakeKube.store:
            return self._send(404, {"kind": "Status", "code": 404})
        FakeKube.store[name] = self._body()
        self._send(200, FakeKube.store[name])

    def do_POST(self):
        FakeKube.log.append(("POST", self.path, self.headers.get("Authorization")))
        body = self._body()
        FakeKube.store[body["metadata"]["name"]] = body
        self._send(201, body)

    def log_message(self, *a):
        pass


class SnapshotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), FakeKube)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d" % cls.srv.server_port

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_fetch_all_follows_pagination(self):
        entries = snap.fetch_all("https://gtm-tool-finder-api.jaizendra.workers.dev")
        self.assertGreater(len(entries), 100)  # more than one 100-entry page
        self.assertEqual(len({e["id"] for e in entries}), len(entries))

    def test_create_then_update(self):
        FakeKube.store.clear()
        FakeKube.log.clear()
        with tempfile.NamedTemporaryFile("w", suffix=".tok", delete=False) as f:
            f.write("test-token\n")
        args = ["--kube-api", self.url, "--namespace", "demo", "--name", "dir", "--token-file", f.name, "--kind", "glossary"]
        self.assertEqual(snap.main(args), 0)
        self.assertEqual([m for m, _, _ in FakeKube.log], ["PUT", "POST"])  # 404 on PUT, then create
        self.assertEqual(snap.main(args), 0)
        self.assertEqual([m for m, _, _ in FakeKube.log], ["PUT", "POST", "PUT"])  # second run updates
        cm = FakeKube.store["dir"]
        self.assertEqual(cm["metadata"]["namespace"], "demo")
        self.assertEqual(FakeKube.log[0][2], "Bearer test-token")
        data = json.loads(cm["data"]["directory.json"])
        self.assertEqual(len(data), int(cm["data"]["count"]))
        self.assertTrue(all(e["kind"] == "glossary" for e in data))
        os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
