# -*- coding: utf-8 -*-
"""本地 mock petstore（性能测试用，压自己可控的目标，不压 Swagger 公共演示服）。

三个端点：
  GET  /pet/findByStatus?status=available  -> 100 条 pet 的 JSON 数组
  GET  /pet/{id}                            -> 单条；不存在返回 404
  POST /pet                                 -> 回显请求体

启动参数：
  --host 127.0.0.1   --port 8080   --delay-ms 0

--delay-ms 让每个响应人为睡 N 毫秒，用来演示「应用慢」与「网络慢」的区别，别省。
"""
import argparse
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

DEFAULT_DELAY_MS = 0


def make_pets():
    pets = []
    for i in range(1, 101):
        pets.append({
            "id": i,
            "name": "pet-%03d" % i,
            "photoUrls": ["https://example.com/pet-%03d.png" % i],
            "status": "available",
            "tags": [{"id": 1, "name": "mock"}],
        })
    return pets


PETS = make_pets()
PETS_BY_ID = {p["id"]: p for p in PETS}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "MockPetstore/1.0"

    def log_message(self, fmt, *args):
        # 压测时不要每请求打印一行，否则 stdout 本身成为瓶颈
        pass

    def _send(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        delay = getattr(self.server, "delay_ms", 0) / 1000.0
        if delay:
            time.sleep(delay)
        self.send_response(code)
        self.send_header("Content-Type", "application/json;charset=UTF-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        path = u.path.rstrip("/") or "/"
        if path == "/pet/findByStatus":
            qs = parse_qs(u.query)
            status = (qs.get("status") or ["available"])[0]
            items = [p for p in PETS if p["status"] == status]
            self._send(200, items)
            return
        if path.startswith("/pet/"):
            raw = path[len("/pet/"):]
            if not raw.isdigit():
                self._send(400, {"code": 400, "type": "error", "message": "Invalid ID supplied"})
                return
            pet = PETS_BY_ID.get(int(raw))
            if pet is None:
                self._send(404, {"code": 404, "type": "error", "message": "Pet not found"})
                return
            self._send(200, pet)
            return
        self._send(404, {"code": 404, "type": "error", "message": "No such path: " + path})

    def do_POST(self):
        u = urlparse(self.path)
        if u.path.rstrip("/") != "/pet":
            self._send(404, {"code": 404, "type": "error", "message": "No such path"})
            return
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except Exception:
            payload = {"raw": raw.decode("utf-8", "replace")}
        self._send(200, payload)


def main(argv=None):
    ap = argparse.ArgumentParser(description="mock petstore for local load testing")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--delay-ms", type=int, default=DEFAULT_DELAY_MS, dest="delay_ms",
                    help="每个响应前人为睡 N 毫秒（默认 0），用来演示应用慢 vs 网络慢")
    args = ap.parse_args(argv)

    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    srv.daemon_threads = True
    srv.delay_ms = args.delay_ms
    print("mock petstore listening on http://%s:%d  delay_ms=%d  pets=%d" % (args.host, args.port, args.delay_ms, len(PETS)), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("stopped", flush=True)
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()