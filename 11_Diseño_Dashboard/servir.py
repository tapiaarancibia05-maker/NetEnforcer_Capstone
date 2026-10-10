"""Servidor local del dashboard con diseño NOC.

Sirve NetEnforcer_Dashboard.html y reenvía /api/* a la API de NetEnforcer.

Uso:
    python servir.py                      # API local en 127.0.0.1:8000
    python servir.py --api http://54.166.12.174   # API del lab en la EC2
    python servir.py --port 5180

Luego abre http://localhost:5180/
"""
import argparse
import http.server
import os
import socketserver
import urllib.error
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))


def crear_handler(api_base: str):
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=AQUI, **kwargs)

        def do_GET(self):
            if self.path.startswith("/api/"):
                return self._proxy()
            if self.path.split("?")[0] in ("", "/"):
                self.path = "/NetEnforcer_Dashboard.html"
            return super().do_GET()

        def _proxy(self):
            try:
                with urllib.request.urlopen(api_base + self.path, timeout=30) as r:
                    body = r.read()
                    self.send_response(r.status)
                    self.send_header("Content-Type", r.headers.get("Content-Type", "application/json"))
            except urllib.error.HTTPError as e:
                body = e.read()
                self.send_response(e.code)
                self.send_header("Content-Type", "application/json")
            except Exception as e:  # API caída o inalcanzable
                body = ('{"detail":"%s"}' % str(e).replace('"', "'")).encode()
                self.send_response(502)
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def end_headers(self):
            if not self.path.startswith("/api/"):
                self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, fmt, *args):
            pass

    return Handler


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5180)
    ap.add_argument("--api", default=os.environ.get("NE_API", "http://127.0.0.1:8000"))
    args = ap.parse_args()
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", args.port), crear_handler(args.api.rstrip("/"))) as srv:
        print(f"Dashboard: http://localhost:{args.port}/   (API: {args.api})")
        srv.serve_forever()
