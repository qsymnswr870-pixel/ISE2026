import json
import sys
import tempfile
import unittest
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from web_app import RentalServer


class BrowserBackendTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.server = RentalServer(0, Path(folder.name) / "test.sqlite3", test_mode=True)
        thread = Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.cookie = ""

    def request(self, path, data=None, *, origin=None):
        headers = {"Origin": origin or self.server.origin, "Cookie": self.cookie}
        body = None
        if data is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(data)
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            connection.request("POST" if body else "GET", path, body, headers)
            response = connection.getresponse()
            if cookie := response.getheader("Set-Cookie"):
                self.cookie = cookie.split(";", 1)[0]
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def action(self, name, **fields):
        return self.request("/api/action", {"action": name, **fields})

    def sign_in(self, username, password):
        return self.action("sign-in", email=username + "@powerbank.example", password=password)

    def test_browser_session_and_rental(self):
        self.assertEqual(self.request("/api/state")[0], 401)
        self.assertEqual(self.action("rent", code="ST-001")[0], 401)
        self.assertEqual(self.sign_in("user", "wrong")[0], 401)
        self.assertEqual(self.sign_in("user", "UserDemo123!"), (200, {"role": "User"}))
        self.assertEqual(self.action("advance-clock", seconds=60)[0], 403)
        self.assertEqual(self.request("/api/action", {"action": "rent", "code": "ST-001"},
                                      origin="https://example.invalid")[0], 403)
        self.assertEqual(self.action("rent", code="ST-001")[0], 200)
        status, result = self.action("return", code="ST-002", location="Campus entrance")
        self.assertEqual(status, 409)
        self.assertIn("Try Campus Gate", result["message"])
        self.assertEqual(self.action("return", code="ST-001", location="Campus entrance")[0], 200)
        _, state = self.request("/api/state")
        self.assertIsNone(state["active"])
        self.assertEqual(state["records"][0]["refund_cny"], 99)
        self.assertEqual(self.action("sign-out")[0], 200)
        self.assertEqual(self.request("/api/state")[0], 401)
        self.assertEqual(self.sign_in("admin", "AdminDemo123!"), (200, {"role": "Admin"}))
        self.assertEqual(self.action("rent", code="ST-001")[0], 403)
        self.assertEqual(self.action("advance-clock", seconds=60)[0], 200)
