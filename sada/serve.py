"""Local preview of the same website and compile endpoint used on Vercel."""

import argparse
import errno
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from api.compile import handler
from sada.compiler import ROOT

HOST = "127.0.0.1"
DEFAULT_PORT = 8080


class LocalHandler(SimpleHTTPRequestHandler):
    send_json = handler.send_json

    def do_POST(self):
        if self.path == "/api/compile":
            handler.do_POST(self)
        else:
            self.send_error(404)


def open_server(port, handler_factory):
    try:
        return ThreadingHTTPServer((HOST, DEFAULT_PORT if port is None else port), handler_factory)
    except OSError as exc:
        unavailable = exc.errno in {errno.EADDRINUSE, errno.EACCES, errno.EPERM} or (
            getattr(exc, "winerror", None) in {10013, 10048}
        )
        if port is not None or not unavailable:
            raise
        return ThreadingHTTPServer((HOST, 0), handler_factory)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, help="Port number. 0 se available port select hota hai.")
    args = parser.parse_args()
    if args.port is not None and not 0 <= args.port <= 65535:
        parser.error("--port 0 se 65535 ke darmiyan hona chahiye")
    request = partial(LocalHandler, directory=str(ROOT / "public"))
    try:
        server = open_server(args.port, request)
    except OSError as exc:
        parser.exit(1, f"Sada ka local server start nahin hua ({exc}). python -m sada.serve --port 0 try karein.\n")
    with server:
        print(f"Sada online: http://{HOST}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
