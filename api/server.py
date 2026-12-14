# server.py
# HTTP REST API server for MoMo SMS transactions using Python's built-in http.server.
#
# How to run (from the main project folder):
#     python -m api.server

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

# Support running both via `python -m api.server` and `python api/server.py`
try:
    from api import auth, handlers
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import auth
    import handlers

HOST = os.getenv("API_HOST", "127.0.0.1")
PORT = int(os.getenv("API_PORT", "8000"))


class MoMoRequestHandler(BaseHTTPRequestHandler):
    """Routes HTTP requests to handlers.py after checking Basic Authentication."""

    def _send_json(self, status_code, payload, extra_headers=None):
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _authenticate(self):
        auth_header = self.headers.get("Authorization", "")
        if not auth.verify_basic_auth(auth_header):
            self._send_json(
                401,
                {"error": "Unauthorized. Valid Basic Authentication credentials required."},
                extra_headers={"WWW-Authenticate": 'Basic realm="MoMo Transactions API"'},
            )
            return False
        return True

    def _read_json_body(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return None, "Invalid Content-Length header"

        if content_length == 0:
            return None, "Request body cannot be empty"

        raw_body = self.rfile.read(content_length)
        try:
            return json.loads(raw_body.decode("utf-8")), None
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, "Invalid JSON format in request body"

    def _route_parts(self):
        path = urlparse(self.path).path.strip("/")
        return path.split("/") if path else []

    # ---------------------------------------------------------------
    # REST Endpoints
    # ---------------------------------------------------------------

    def do_GET(self):
        if not self._authenticate():
            return

        parts = self._route_parts()
        if parts == ["transactions"]:
            status, data = handlers.get_all()
            self._send_json(status, data)
        elif len(parts) == 2 and parts[0] == "transactions":
            status, data = handlers.get_by_id(parts[1])
            self._send_json(status, data)
        else:
            self._send_json(404, {"error": "Endpoint not found"})

    def do_POST(self):
        if not self._authenticate():
            return

        parts = self._route_parts()
        if parts != ["transactions"]:
            self._send_json(404, {"error": "Endpoint not found. Use POST /transactions"})
            return

        body, error = self._read_json_body()
        if error:
            self._send_json(400, {"error": error})
            return

        status, data = handlers.create(body)
        self._send_json(status, data)

    def do_PUT(self):
        if not self._authenticate():
            return

        parts = self._route_parts()
        if len(parts) != 2 or parts[0] != "transactions":
            self._send_json(404, {"error": "Endpoint not found. Use PUT /transactions/{id}"})
            return

        body, error = self._read_json_body()
        if error:
            self._send_json(400, {"error": error})
            return

        status, data = handlers.update(parts[1], body)
        self._send_json(status, data)

    def do_DELETE(self):
        if not self._authenticate():
            return

        parts = self._route_parts()
        if len(parts) != 2 or parts[0] != "transactions":
            self._send_json(404, {"error": "Endpoint not found. Use DELETE /transactions/{id}"})
            return

        status, data = handlers.delete(parts[1])
        self._send_json(status, data)


def run_server(host=HOST, port=PORT):
    if not handlers.transactions_list and os.path.exists(handlers.JSON_FILE):
        handlers.load_from_file()

    print(f"Loaded {len(handlers.transactions_list)} transactions.")
    server = ThreadingHTTPServer((host, port), MoMoRequestHandler)
    print(f"MoMo REST API running at http://{host}:{port}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    run_server()
