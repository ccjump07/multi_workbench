# -*- coding: utf-8 -*-
"""
目标设置本地服务（可选，非必须）。

为什么需要它：
  总工作台各模块是 file:// 打开的，浏览器不能直接写磁盘。
  「目标设置」面板保存目标时，需要一个本地服务把数据写回 targets.json，
  并自动触发 gen_sales_data.py 重新同步到所有会话目录。

用法：
  python3 target_server.py
  然后浏览器打开 http://127.0.0.1:8765/目标设置.html （或直接打开总工作台，
  点左侧「目标设置」也能用，面板会尝试连这个服务；连不上就走「下载+跑脚本」兜底）。

接口：
  GET  /api/targets  -> 返回 targets.json 内容
  POST /api/targets  -> body 为 JSON，写入 targets.json 并重同步，返回 {"ok":true}
"""
import json, os, subprocess
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

SOURCE_DIR = os.path.dirname(os.path.abspath(__file__))
TARGETS = os.path.join(SOURCE_DIR, "targets.json")
PORT = 8765


class Handler(SimpleHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        if self.path.split("?")[0] == "/api/targets":
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            try:
                data = open(TARGETS, encoding="utf-8").read()
            except Exception:
                data = "{}"
            self.wfile.write(data.encode("utf-8"))
            return
        # 其它路径：静态文件服务（让整个工作台可经 http 打开）
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/targets":
            self.send_response(404)
            self.end_headers()
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length) if length else b"{}"
            obj = json.loads(body.decode("utf-8"))
            with open(TARGETS, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False, indent=2)
            # 写回后立即重同步到所有会话目录 + 重新注入目标
            subprocess.run(["python3", os.path.join(SOURCE_DIR, "gen_sales_data.py")],
                           cwd=SOURCE_DIR, check=False)
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True}).encode("utf-8"))
        except Exception as e:
            self.send_response(500)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))

    def log_message(self, *args):
        pass  # 静默


if __name__ == "__main__":
    os.chdir(SOURCE_DIR)
    print("目标设置服务已启动: http://127.0.0.1:%d/" % PORT)
    print("保存目标后会自动同步到所有会话目录。Ctrl+C 退出。" % ())
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
