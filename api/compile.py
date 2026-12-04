"""Vercel endpoint. Execute only the bounded Sada interpreter."""

from http.server import BaseHTTPRequestHandler
import json

from sada.compiler import compile_source
from sada.tac import SadaError

MAX_BODY = 256_000


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY:
                self.send_json(413, {"error": "Request size ki had durust nahin"})
                return
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError
            source = body.get("source")
            stdin = body.get("stdin", "")
            if not isinstance(source, str) or not isinstance(stdin, str):
                raise ValueError
            self.send_json(200, compile_source(source, stdin))
        except (ValueError, UnicodeError, RecursionError):
            self.send_json(400, {"error": "Request format durust nahin"})
        except SadaError as exc:
            self.send_json(422, {"error": str(exc)})

    def send_json(self, status, payload):
        response = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(response)
