import json
from datetime import date, timedelta
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

from app import connect, add_shift, update_shift, delete_shift, dashboard, seed_demo, handler_for


class ShiftTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "test.db"
        self.db = connect(self.path)
        self.today = date.today()
        self.shift = {"date": self.today.isoformat(), "job": "Cafe", "hours": "4", "earnings": "100"}

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_create_and_persistence(self):
        ident = add_shift(self.db, self.shift)
        db = connect(self.path)
        self.assertEqual(dashboard(db)["shifts"][0]["id"], ident)
        self.assertEqual(dashboard(db)["rate"], 25)
        db.close()

    def test_weighted_average(self):
        add_shift(self.db, self.shift)
        add_shift(self.db, dict(self.shift, hours="6", earnings="300"))
        result = dashboard(self.db)
        self.assertEqual(result["total"], 400)
        self.assertEqual(result["hours"], 10)
        self.assertEqual(result["rate"], 40)
        self.assertEqual(result["chart"][-1]["earnings"], 400)

    def test_update_and_delete(self):
        ident = add_shift(self.db, self.shift)
        self.assertTrue(update_shift(self.db, ident, dict(self.shift, earnings="125")))
        self.assertEqual(dashboard(self.db)["total"], 125)
        self.assertTrue(delete_shift(self.db, ident))
        self.assertEqual(dashboard(self.db)["count"], 0)
        self.assertFalse(delete_shift(self.db, ident))

    def test_validation(self):
        for change in ({"hours": "0"}, {"hours": "25"}, {"earnings": "-5"}, {"earnings": "2.001"},
                       {"date": "yesterday"}, {"date": (self.today+timedelta(days=1)).isoformat()},
                       {"job": " "}, {"hours": "NaN"}, {"hours": "Infinity"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                add_shift(self.db, dict(self.shift, **change))
        self.assertEqual(dashboard(self.db)["count"], 0)

    def test_period_and_trend(self):
        add_shift(self.db, self.shift)
        add_shift(self.db, dict(self.shift, date=(self.today-timedelta(days=7)).isoformat(), earnings="50"))
        add_shift(self.db, dict(self.shift, date=(self.today-timedelta(days=35)).isoformat(), earnings="10"))
        self.assertEqual(dashboard(self.db, "7")["count"], 1)
        self.assertEqual(dashboard(self.db, "30")["count"], 2)
        self.assertEqual(dashboard(self.db, "all")["count"], 3)
        self.assertEqual(dashboard(self.db, "7")["week_change"], 100)

    def test_demo(self):
        seed_demo(self.db)
        result = dashboard(self.db, "all")
        self.assertEqual(result["count"], 8)
        self.assertEqual(result["best_job"]["name"], "Restaurant")
        with self.assertRaises(ValueError):
            seed_demo(self.db)

    def test_http_endpoints(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(self.path))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        def request(path, method="GET", body=None):
            req = Request(base+path, method=method,
                          data=json.dumps(body).encode() if body is not None else None,
                          headers={"Content-Type": "application/json"})
            with urlopen(req) as response:
                return response.status, json.load(response)
        try:
            with urlopen(base+"/") as response:
                self.assertIn(b"ShiftIQ", response.read())
            status, body = request("/api/shifts", "POST", self.shift)
            self.assertEqual(status, 201)
            ident = body["id"]
            self.assertEqual(request("/api/dashboard")[1]["total"], 100)
            request(f"/api/shifts/{ident}", "PUT", dict(self.shift, earnings=120))
            self.assertEqual(request("/api/dashboard")[1]["total"], 120)
            request(f"/api/shifts/{ident}", "DELETE", {})
            self.assertTrue(request("/api/dashboard")[1]["database_empty"])
            with self.assertRaises(HTTPError) as error:
                request("/api/shifts", "POST", dict(self.shift, hours=-1))
            self.assertEqual(error.exception.code, 400)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()
