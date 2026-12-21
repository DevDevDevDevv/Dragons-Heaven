"""
MCP bridge for Unreal Editor (replaces the UEPythonServer C++ plugin).

Unreal runs this file automatically at editor startup when the
Python Editor Script Plugin is enabled. It listens on http://localhost:8500:
  GET  /status   -> {"status": "running", ...}
  POST /execute  -> body {"code": "..."} -> {"status": "success"|"error", "result"/"message": ...}
Code runs on the editor's main thread, so the unreal API is safe to use.
"""
import io
import json
import queue
import threading
import traceback
import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import unreal

PORT = 8500
_jobs = queue.Queue()


def _run_code(code):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            exec(compile(code, "<mcp>", "exec"), {"__name__": "__mcp__", "unreal": unreal})
        return {"status": "success", "result": out.getvalue()}
    except Exception:
        return {"status": "error", "message": traceback.format_exc(), "result": out.getvalue()}


def _tick(_delta):
    # Runs on the main thread every editor frame.
    while True:
        try:
            code, done, box = _jobs.get_nowait()
        except queue.Empty:
            return
        box["r"] = _run_code(code)
        done.set()


class _Handler(BaseHTTPRequestHandler):
    def _send(self, obj, code=200):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.rstrip("/") == "/status":
            self._send({"status": "running", "version": "0.1.0-py", "port": PORT, "python_available": True})
        else:
            self._send({"status": "error", "message": "not found"}, 404)

    def do_POST(self):
        if self.path.rstrip("/") != "/execute":
            return self._send({"status": "error", "message": "not found"}, 404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            code = body["code"]
        except Exception:
            return self._send({"status": "error", "message": "Missing 'code' parameter or invalid JSON"})
        done, box = threading.Event(), {}
        _jobs.put((code, done, box))
        if not done.wait(60):
            return self._send({"status": "error", "message": "Timed out waiting for editor main thread"})
        self._send(box["r"])

    def log_message(self, *args):
        pass


def _start():
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), _Handler)
    except OSError as e:
        unreal.log_warning(f"[MCP] Could not start server on port {PORT}: {e}")
        return
    threading.Thread(target=server.serve_forever, daemon=True).start()
    unreal.register_slate_post_tick_callback(_tick)
    unreal.log(f"[MCP] Unreal Python server listening on http://localhost:{PORT}")


_start()
