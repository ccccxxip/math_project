"""Локальный веб-сервер и CLI-запуск решателя транспортной задачи."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import sys
import threading
from urllib.parse import urlparse
import webbrowser

from data_utils import export_csv_text, generate_random_problem, get_presets, parse_csv_text
from solver import solve_transport

STATIC_DIR = Path(__file__).resolve().parent / "static"


class AppHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, raw, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, data, status=200):
        self._send(json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", status)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/presets":
            return self._json({"presets": get_presets()})
        target = STATIC_DIR / ("index.html" if path in ("/", "/index.html") else path.lstrip("/").removeprefix("static/"))
        if (path in ("/", "/index.html") or path.startswith("/static/")) and target.is_file() and str(target.resolve()).startswith(str(STATIC_DIR.resolve())):
            mime = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            if mime.startswith("text/") or mime == "application/javascript":
                mime += "; charset=utf-8"
            return self._send(target.read_bytes(), mime)
        return self._json({"error": "Не найдено"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            size = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(size).decode("utf-8")) if size > 0 else {}
            if path == "/api/solve":
                p = body["problem"]
                sol = solve_transport(p["supplies"], p["demands"], p["costs"], body.get("method", "least_cost"), p.get("dummy_cost", 0.0), p.get("supplier_names"), p.get("consumer_names"))
                return self._json({"problem": p, "solution": sol})
            if path == "/api/random":
                return self._json({"problem": generate_random_problem(**{k: body[k] for k in ("m", "n", "mode", "cost_min", "cost_max", "forbidden_prob") if k in body})})
            if path == "/api/import_csv":
                return self._json({"problem": parse_csv_text(body.get("content", ""))})
            if path == "/api/export_csv":
                p = body["problem"]
                sol = solve_transport(p["supplies"], p["demands"], p["costs"], body.get("method", "least_cost"), p.get("dummy_cost", 0.0), p.get("supplier_names"), p.get("consumer_names"), compare_methods=False)
                return self._json({"filename": "transport_solution.csv", "content": export_csv_text(p, sol)})
            return self._json({"error": "Маршрут не найден"}, 404)
        except Exception as err:
            return self._json({"error": str(err)}, 400)


def run_cli(target, method):
    presets = get_presets()
    if target in presets:
        prob = presets[target]["problem"]
    elif Path(target).is_file():
        prob = parse_csv_text(Path(target).read_text(encoding="utf-8-sig"))
    else:
        print(f"Не найдено: {target}", file=sys.stderr)
        return 1

    sol = solve_transport(prob["supplies"], prob["demands"], prob["costs"], method, prob.get("dummy_cost", 0.0), prob.get("supplier_names"), prob.get("consumer_names"))
    print(f"\n=== {prob['title']} ===")
    print(f"Метод: {sol['method_label']} | Итераций: {sol['iterations']} | Затраты: {sol['optimal_cost']}")
    print(f"Альтернативный план: {sol['alternative_message']}")
    for r in sol["routes"]:
        print(f"  {r['from']} -> {r['to']}: {r['qty']:g} (тариф {r['cost']})")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--cli", metavar="PRESET_OR_CSV")
    parser.add_argument("--method", choices=["least_cost", "northwest"], default="least_cost")
    args = parser.parse_args()
    if args.cli:
        return run_cli(args.cli, args.method)

    for port in range(args.port, args.port + 20):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", port), AppHandler)
            break
        except OSError:
            srv = None
    if srv is None:
        return 1

    url = f"http://127.0.0.1:{port}"
    print(f"Сервер запущен: {url} (Ctrl+C для остановки)")
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
