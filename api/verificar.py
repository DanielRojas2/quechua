"""Función serverless de Vercel: GET /api/verificar?codigo=XXXX"""
import json
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(__file__))
from _scraper import procesar  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        codigo = (q.get("codigo") or [""])[0].strip()
        fwd = self.headers.get("x-forwarded-for", "")
        ip = fwd.split(",")[0].strip() or self.client_address[0]
        status, cuerpo = procesar(codigo, ip)
        body = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
