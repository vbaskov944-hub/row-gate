"""Serve the row API and its demo from the same origin."""

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .validation import InvalidRow, validate_row

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
}
MAX_BODY_BYTES = 8192
SAMPLE_ROWS = [
    validate_row({"sku": "AB-0123", "description": "Desk cable clips", "quantity": 24, "unit": "pcs"}),
    validate_row({"sku": "CT-0410", "description": "Cotton ribbon", "quantity": 12, "unit": "m"}),
    validate_row({"sku": "PK-0702", "description": "Paper filler", "quantity": 3, "unit": "kg"}),
]


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON object keys must be unique.")
        result[key] = value
    return result


def reject_constant(token):
    raise ValueError(f"{token} is not valid JSON.")


class RowGateHandler(BaseHTTPRequestHandler):
    def send_payload(self, status, content_type, payload):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)

    def send_json(self, status, data):
        payload = json.dumps(data, ensure_ascii=True).encode("utf-8")
        self.send_payload(status, "application/json; charset=utf-8", payload)

    def send_problem(self, status, code, message, fields=None):
        error = {"code": code, "message": message}
        if fields is not None:
            error["fields"] = fields
        self.send_json(status, {"error": error})

    def do_GET(self):
        path = self.path.partition("?")[0]
        if path == "/api/examples":
            self.send_json(HTTPStatus.OK, {"rows": SAMPLE_ROWS})
            return
        if path in STATIC_FILES:
            filename, content_type = STATIC_FILES[path]
            self.send_payload(HTTPStatus.OK, content_type, (STATIC_DIR / filename).read_bytes())
            return
        self.send_problem(HTTPStatus.NOT_FOUND, "not_found", "This route does not exist.")

    def do_POST(self):
        if self.path.partition("?")[0] != "/api/rows":
            self.send_problem(HTTPStatus.NOT_FOUND, "not_found", "This route does not exist.")
            return
        if self.headers.get_content_type() != "application/json":
            self.send_problem(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "unsupported_media_type",
                              "Set Content-Type to application/json.")
            return

        length = self.headers.get("Content-Length", "")
        if not length.isascii() or not length.isdecimal():
            self.send_problem(HTTPStatus.BAD_REQUEST, "invalid_body", "Send a JSON request body.")
            return
        significant_digits = length.lstrip("0") or "0"
        if len(significant_digits) > 4 or int(significant_digits) > MAX_BODY_BYTES:
            self.send_problem(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "body_too_large",
                              f"Send at most {MAX_BODY_BYTES} bytes.")
            return

        try:
            body = self.rfile.read(int(significant_digits)).decode("utf-8")
            value = json.loads(body, object_pairs_hook=strict_object, parse_constant=reject_constant)
        except (ValueError, RecursionError):
            self.send_problem(HTTPStatus.BAD_REQUEST, "invalid_json",
                              "Send valid UTF-8 JSON with unique object keys.")
            return

        try:
            row = validate_row(value)
        except InvalidRow as error:
            self.send_problem(HTTPStatus.UNPROCESSABLE_ENTITY, "invalid_row", str(error), error.fields)
            return
        self.send_json(HTTPStatus.OK, {"row": row})


def main():
    parser = argparse.ArgumentParser(description="Run the Row Gate demo.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer((args.host, args.port), RowGateHandler) as server:
        print(f"Row Gate listening on http://{args.host}:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
