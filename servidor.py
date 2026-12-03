#!/usr/bin/env python3
"""Servidor local: sirve la demo y /api/verificar (misma lógica que Vercel).
Uso:  python servidor.py [puerto]     (por defecto 8000)
"""
import json
import os
import re
import sys
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "api"))
from _scraper import procesar  # noqa: E402


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path == "/api/verificar":
            codigo = (urllib.parse.parse_qs(url.query).get("codigo") or [""])[0].strip()
            status, cuerpo = procesar(codigo, self.client_address[0])
            body = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return
        if re.fullmatch(r"/[0-9-]+/?", url.path):
            self.path = "/index.html"
        return super().do_GET()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print("Abra http://localhost:%d/index.html" % port)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
