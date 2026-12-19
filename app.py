"""Простой запуск локальной веб-страницы с решением задачи."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import threading
import webbrowser

from solver import solve_all

HTML_FILE = Path(__file__).resolve().parent / "index.html"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, body: bytes, content_type: str):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/data":
            raw = json.dumps(solve_all(), ensure_ascii=False).encode("utf-8")
            return self._send(raw, "application/json; charset=utf-8")
        return self._send(HTML_FILE.read_bytes(), "text/html; charset=utf-8")


def main():
    port = 8080
    while True:
        try:
            server = HTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            port += 1

    url = f"http://127.0.0.1:{port}"
    print(f"Откройте в браузере: {url} (Ctrl+C — остановить)")
    threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
