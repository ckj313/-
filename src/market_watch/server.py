from __future__ import annotations

import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


class DashboardRequestHandler(BaseHTTPRequestHandler):
    service = None
    web_dir = None

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/dashboard":
            force_refresh = parse_qs(parsed.query).get("refresh", ["0"])[0] in {"1", "true"}
            return self._write_json(self.service.get_dashboard(force_refresh=force_refresh))
        if parsed.path.startswith("/api/coins/"):
            symbol = parsed.path.rsplit("/", 1)[-1].upper()
            coin = self.service.get_coin(symbol)
            if not coin:
                return self._write_json({"error": f"Unknown symbol: {symbol}"}, status=HTTPStatus.NOT_FOUND)
            return self._write_json(coin)
        if parsed.path == "/api/signals":
            return self._write_json(self.service.list_signals())
        return self._serve_static(parsed.path)

    def do_POST(self):
        parsed = urlparse(self.path)
        payload = self._read_json_body()
        if parsed.path == "/api/ingest/kol":
            return self._write_json(self.service.ingest_kol_signal(payload), status=HTTPStatus.CREATED)
        if parsed.path == "/api/alerts/test":
            return self._write_json(self.service.send_test_alert(payload))
        if parsed.path == "/api/refresh":
            return self._write_json(self.service.refresh())
        return self._write_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def log_message(self, format, *args):  # noqa: A003
        return

    def _serve_static(self, path: str):
        if path in {"/", ""}:
            path = "/index.html"
        target = (Path(self.web_dir) / path.lstrip("/")).resolve()
        if not str(target).startswith(str(Path(self.web_dir).resolve())) or not target.exists():
            return self._write_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
        content_type, _ = mimetypes.guess_type(target.name)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(target.read_bytes())

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def _write_json(self, payload, status: int = HTTPStatus.OK):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def create_server(service, host: str, port: int, web_dir: Path) -> ThreadingHTTPServer:
    class ConfiguredDashboardHandler(DashboardRequestHandler):
        pass

    ConfiguredDashboardHandler.service = service
    ConfiguredDashboardHandler.web_dir = web_dir
    return ThreadingHTTPServer((host, port), ConfiguredDashboardHandler)
