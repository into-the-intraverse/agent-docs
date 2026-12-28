#!/usr/bin/env python3
"""Local, stdlib-only visualization server for the research graph.

Binds to 127.0.0.1 only (never exposed off the machine) and serves the static
dashboard from ``web/`` plus two JSON endpoints:

    GET /api/graph      -> {"nodes": [...], "edges": [...], "meta": {...}}
    GET /api/node/<id>  -> a node with its incoming/outgoing edges

The graph serializer is reused from rg.py so the data matches `rg.py export --json`.
"""

import argparse
import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(SCRIPT_DIR, "web")

sys.path.insert(0, SCRIPT_DIR)
import rg  # noqa: E402  (local module next to this file)

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "rg-viz/1.0"

    def log_message(self, fmt, *args):
        # Quiet by default; one concise line per request.
        sys.stderr.write("  %s\n" % (fmt % args))

    # -- response helpers -------------------------------------------------
    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # -- routing ----------------------------------------------------------
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/graph":
            return self._api_graph()
        if path.startswith("/api/node/"):
            return self._api_node(unquote(path[len("/api/node/"):]))
        return self._static(path)

    def _api_graph(self):
        g = rg.Graph()
        try:
            self._send_json(g.export())
        finally:
            g.close()

    def _api_node(self, node_id):
        g = rg.Graph()
        try:
            node = g.get_with_neighbors(node_id)
            self._send_json(node)
        except rg.RGError as exc:
            self._send_json({"error": str(exc)}, status=404)
        finally:
            g.close()

    def _static(self, path):
        if path in ("", "/"):
            path = "/index.html"
        # Resolve within WEB_DIR and refuse any path traversal.
        rel = path.lstrip("/")
        target = os.path.normpath(os.path.join(WEB_DIR, rel))
        if not target.startswith(WEB_DIR + os.sep) and target != WEB_DIR:
            return self._send_bytes(b"forbidden", "text/plain; charset=utf-8", 403)
        if not os.path.isfile(target):
            return self._send_bytes(b"not found", "text/plain; charset=utf-8", 404)
        ext = os.path.splitext(target)[1].lower()
        with open(target, "rb") as fh:
            self._send_bytes(fh.read(), CONTENT_TYPES.get(ext, "application/octet-stream"))


def serve(port=8765, open_browser=True, attempts=10):
    """Start the server, trying a few ports if the first is taken."""
    last_err = None
    for candidate in range(port, port + attempts):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
        except OSError as exc:
            last_err = exc
            continue
        url = "http://127.0.0.1:%d/" % candidate
        print("Research Graph visualization: %s" % url)
        print("Serving from %s  (Ctrl-C to stop)" % WEB_DIR)
        if open_browser:
            try:
                webbrowser.open(url)
            except Exception:
                pass
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
        finally:
            httpd.server_close()
        return 0
    print("error: no free port in range %d-%d (%s)"
          % (port, port + attempts - 1, last_err), file=sys.stderr)
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Research graph web visualization.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    return serve(port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    sys.exit(main())
