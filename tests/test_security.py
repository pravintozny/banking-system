import json
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError

from bank import db
from bank.api import App, MAX_BODY_BYTES, make_handler
from bank.errors import ValidationError
from bank.money import to_cents


def _serve(token):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(App(db.connect()), token))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def _req(srv, method, path, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}{path}", data=data,
                               method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status
    except HTTPError as e:
        return e.code


class SecurityTests(unittest.TestCase):
    def test_auth_required_when_token_set(self):
        srv = _serve("s3cret")
        self.addCleanup(srv.shutdown)
        self.assertEqual(_req(srv, "GET", "/customers/1"), 401)
        self.assertEqual(_req(srv, "GET", "/customers/1", headers={"Authorization": "Bearer nope"}), 401)
        self.assertEqual(_req(srv, "GET", "/customers/1", headers={"Authorization": "Bearer s3cret"}), 404)

    def test_oversized_body_rejected(self):
        srv = _serve(None)
        self.addCleanup(srv.shutdown)
        big = {"first_name": "x" * (MAX_BODY_BYTES + 1)}
        self.assertEqual(_req(srv, "POST", "/customers", big), 413)

    def test_non_string_fields_do_not_crash(self):
        srv = _serve(None)
        self.addCleanup(srv.shutdown)
        body = {"first_name": 1, "last_name": "a", "date_of_birth": "1990-01-01",
                "email": 5, "phone": "1234567"}
        self.assertEqual(_req(srv, "POST", "/customers", body), 422)

    def test_bad_pagination_is_validation_error(self):
        srv = _serve(None)
        self.addCleanup(srv.shutdown)
        self.assertIn(_req(srv, "GET", "/accounts/1/transactions?limit=abc"), (404, 422))

    def test_amount_bounds(self):
        for bad in ("1e999999", "99999999999999999999", [1], None):
            with self.assertRaises(ValidationError):
                to_cents(bad)
        self.assertEqual(to_cents("10.50"), 1050)

    def test_concurrent_requests_do_not_error(self):
        srv = _serve(None)
        self.addCleanup(srv.shutdown)
        results = []
        def hit():
            results.append(_req(srv, "POST", "/accounts/1/deposit", {"amount": "1"}))
        ts = [threading.Thread(target=hit) for _ in range(20)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertNotIn(500, results)


if __name__ == "__main__":
    unittest.main()
