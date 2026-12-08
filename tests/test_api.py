import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer

from row_gate.server import RowGateHandler


VALID_ROW = {"sku": "AB-0123", "description": "  Desk cable clips  ", "quantity": 24, "unit": "pcs"}


class APIIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), RowGateHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def request(self, method, path, body=None, content_type=None):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=3)
        try:
            headers = {"Content-Type": content_type} if content_type else {}
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            content = response.read()
            self.assertEqual(int(response.getheader("Content-Length")), len(content))
            return response.status, response.getheader("Content-Type"), content
        finally:
            connection.close()

    def post_json(self, body, expected_status):
        status, content_type, response = self.request("POST", "/api/rows", body, "application/json")
        self.assertEqual(status, expected_status)
        self.assertEqual(content_type, "application/json; charset=utf-8")
        return json.loads(response)

    def test_accepts_and_normalizes_row(self):
        result = self.post_json(json.dumps(VALID_ROW), 200)
        self.assertEqual(result, {"row": {**VALID_ROW, "description": "Desk cable clips"}})

    def test_accepts_quantity_and_description_bounds(self):
        for quantity in (1, 10000):
            with self.subTest(quantity=quantity):
                row = {**VALID_ROW, "quantity": quantity, "description": "a" * 80}
                self.assertEqual(self.post_json(json.dumps(row), 200)["row"], row)

    def test_rejects_bad_fields(self):
        cases = {
            "sku": ["ab-0123", "AB-123", "AB-٠١٢٣"],
            "description": ["   ", "a" * 81, 10],
            "quantity": [0, -1, 10001, 2.0, "2", True],
            "unit": ["box", "PCS", []],
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    result = self.post_json(json.dumps({**VALID_ROW, field: value}), 422)
                    self.assertEqual(result["error"]["code"], "invalid_row")
                    self.assertEqual(list(result["error"]["fields"]), [field])
                    self.assertNotIn("row", result)

    def test_reports_multiple_errors_and_unknown_fields(self):
        result = self.post_json('{"sku":"abc","extra":3}', 422)
        self.assertEqual(set(result["error"]["fields"]), {"body", *VALID_ROW})

    def test_rejects_non_object(self):
        for body in ("null", "[]", "123", '"row"'):
            with self.subTest(body=body):
                result = self.post_json(body, 422)
                self.assertIn("body", result["error"]["fields"])

    def test_rejects_malformed_json(self):
        for body in (b"{", b'{"a":1,"a":2}', b'{"quantity":NaN}', b"\xff", b""):
            with self.subTest(body=body):
                self.assertEqual(self.post_json(body, 400)["error"]["code"], "invalid_json")

    def test_rejects_oversized_body(self):
        self.assertEqual(self.post_json(b" " * 8193, 413)["error"]["code"], "body_too_large")

    def test_rejects_wrong_content_type(self):
        status, _, response = self.request("POST", "/api/rows", "{}", "text/plain")
        self.assertEqual(status, 415)
        self.assertEqual(json.loads(response)["error"]["code"], "unsupported_media_type")

    def test_page_and_examples_are_served_together(self):
        for path, mime in (("/", "text/html"), ("/app.js", "text/javascript"), ("/styles.css", "text/css")):
            with self.subTest(path=path):
                status, content_type, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertTrue(content_type.startswith(mime))
                self.assertTrue(body)

        status, _, response = self.request("GET", "/api/examples")
        self.assertEqual(status, 200)
        for row in json.loads(response)["rows"]:
            self.assertEqual(self.post_json(json.dumps(row), 200)["row"], row)


if __name__ == "__main__":
    unittest.main()
