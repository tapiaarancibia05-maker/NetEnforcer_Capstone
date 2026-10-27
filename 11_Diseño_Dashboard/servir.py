"""Servidor local del dashboard con diseño NOC.

Sirve NetEnforcer_Dashboard.html y reenvía /api/* a la API de NetEnforcer.

Sirve sobre HTTPS (TLS 1.3) con el certificado mkcert de <repo>/certs
(ver 05_Laboratorio/TLS_Dashboard_Local.md).

Uso:
    python servir.py                      # API local en 127.0.0.1:8000
    python servir.py --api http://54.166.12.174   # API del lab en la EC2
    python servir.py --port 5180
    python servir.py --cert ruta.pem --key ruta-key.pem

Luego abre https://localhost:5180/
"""

import argparse
import http.server
import os
import socketserver
import ssl
import sys
import urllib.error
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
CERTS = os.path.join(os.path.dirname(AQUI), "certs")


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

        def do_POST(self):
            # Acciones del dashboard (rollback, actualizar SoT). Solo JSON y del
            # mismo origen: evita que otra página dispare acciones en segundo plano.
            if not self.path.startswith("/api/"):
                return self._error(404, "no encontrado")
            if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
                return self._error(415, "se espera application/json")
            origen = self.headers.get("Origin")
            if origen and origen != f"https://{self.headers.get('Host', '')}":
                return self._error(403, "origen no permitido")
            n = int(self.headers.get("Content-Length") or 0)
            if n > 64 * 1024:
                return self._error(413, "cuerpo demasiado grande")
            return self._proxy(self.rfile.read(n))

        def _error(self, code, detalle):
            body = ('{"detail":"%s"}' % detalle).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _proxy(self, data=None):
            req = urllib.request.Request(
                api_base + self.path, data=data, method="POST" if data is not None else "GET"
            )
            if data is not None:
                req.add_header("Content-Type", "application/json")
                req.add_header(
                    "X-Forwarded-For", self.client_address[0]
                )  # IP de origen para el registro
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    body = r.read()
                    self.send_response(r.status)
                    self.send_header(
                        "Content-Type", r.headers.get("Content-Type", "application/json")
                    )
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
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            if not self.path.startswith("/api/"):
                self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, fmt, *args):
            pass

    return Handler


def crear_contexto_tls(cert: str, key: str) -> ssl.SSLContext:
    if not (os.path.isfile(cert) and os.path.isfile(key)):
        sys.exit(
            f"Faltan certificados TLS ({cert}). Genera con:\n"
            "  mkcert -install\n"
            "  mkcert -ecdsa -cert-file certs/localhost.pem -key-file certs/localhost-key.pem"
            " localhost 127.0.0.1 ::1"
        )
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(cert, key)
    return ctx


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5180)
    ap.add_argument("--api", default=os.environ.get("NE_API", "http://127.0.0.1:8000"))
    ap.add_argument(
        "--cert", default=os.environ.get("NE_TLS_CERT", os.path.join(CERTS, "localhost.pem"))
    )
    ap.add_argument(
        "--key", default=os.environ.get("NE_TLS_KEY", os.path.join(CERTS, "localhost-key.pem"))
    )
    args = ap.parse_args()
    ctx = crear_contexto_tls(args.cert, args.key)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(
        ("127.0.0.1", args.port), crear_handler(args.api.rstrip("/"))
    ) as srv:
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
        print(f"Dashboard: https://localhost:{args.port}/   (API: {args.api})")
        srv.serve_forever()
