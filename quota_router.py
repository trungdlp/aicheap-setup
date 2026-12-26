"""Quota router for existing and new Codex chats. No request/header logging."""

import socket, hashlib, uuid, runpy, subprocess, sys
import io
import http.client, http.server, json, time, threading, pathlib, os
from compression import zstd

HOME = pathlib.Path(__file__).resolve().parent.parent
if (
    HOME.name == "aicheap-switch"
    and pathlib.Path(__file__).parent.name == "quota-router"
):
    HOME = HOME.parent


ROOT = pathlib.Path(__file__).resolve().parent
rules = runpy.run_path(str(ROOT / "routing.py"))


def decode(raw, encoding):
    if encoding == "zstd":
        with zstd.open(io.BytesIO(raw), "rb") as stream:
            raw = stream.read(64 * 1024 * 1024 + 1)
        if len(raw) > 64 * 1024 * 1024:
            raise ValueError("Too large")
    return json.loads(raw)


def chat_id(headers):
    try:
        return uuid.UUID(headers.get("thread-id") or headers.get("session-id") or "")
    except ValueError:
        return None


class Cooldowns:
    def __init__(self):
        self.lock = threading.Lock()
        self.deadlines = {}

    def active(self, key):
        with self.lock:
            return self.deadlines.get(key, 0) > time.monotonic()

    def begin(self, key, error):
        try:
            delay = (
                float(error["resets_at"]) - time.time()
                if error.get("resets_at")
                else float(error.get("resets_in_seconds") or 60)
            )
        except (ValueError, TypeError, OverflowError):
            delay = 60
        with self.lock:
            now = time.monotonic()
            self.deadlines = {k: v for k, v in self.deadlines.items() if v > now}
            self.deadlines[key] = now + min(300, max(1, delay))


PORT = 49381


class Proxy(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if (
            self.path == "/health"
            and self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
        ):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(self.server.instance.encode())
            return
        self.send_error(426, "Upgrade Required")

    def openai(self, raw):
        conn = http.client.HTTPSConnection("chatgpt.com", timeout=300)
        headers = {
            k: v
            for k, v in self.headers.items()
            if k.lower()
            not in (
                "host",
                "connection",
                "transfer-encoding",
                "content-length",
                "accept-encoding",
            )
        }
        conn.request("POST", "/backend-api/codex" + self.path[3:], raw, headers)
        r = conn.getresponse()
        self.server.event("ChatGPT", r.status)
        return conn, r

    def do_POST(self):
        conn = None
        try:
            if (
                self.path not in ("/v1/responses", "/v1/responses/compact")
                or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"
                or "Origin" in self.headers
                or not self.headers.get("Authorization", "").startswith("Bearer ")
            ):
                return self.send_error(403)
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 64 * 1024 * 1024:
                return self.send_error(413)
            raw = self.rfile.read(n)
            thread = chat_id(self.headers)
            allowed = self.path == "/v1/responses" and thread is not None
            if not self.headers.get("ChatGPT-Account-ID"):
                return self.send_error(403, "Sign in with ChatGPT")
            identity = hashlib.sha256(self.headers["Authorization"].encode()).digest()
            scope = (identity, thread)
            selected = "gpt"
            if allowed and self.headers.get("Content-Encoding", "identity") in (
                "identity",
                "zstd",
            ):
                body = decode(raw, self.headers.get("Content-Encoding"))
                selected = rules["select"](body)
            cheap = selected in ("cheap", "reverse") or (
                selected == "auto" and self.server.cooldowns.active(scope)
            )
            if not cheap:
                conn, r = self.openai(raw)
                if selected == "auto" and r.status == 429:
                    data = r.read(65536)
                    try:
                        err = json.loads(data)["error"]
                        cheap = err.get("type") == "usage_limit_reached"
                        if cheap:
                            self.server.cooldowns.begin(scope, err)
                    except (ValueError, TypeError, KeyError, AttributeError):
                        cheap = False
                    if not cheap:
                        self.send_response(429)
                        self.send_header("Content-Type", "application/json")
                        self.end_headers()
                        self.wfile.write(data)
                        return
            if cheap:
                if conn:
                    conn.close()
                if body.get("previous_response_id"):
                    return self.send_error(409, "Full history required")
                body.pop("prompt_cache_key", None)
                body.pop("metadata", None)
                body.pop("client_metadata", None)
                body["store"] = False
                key = (HOME / "aicheap-api-key").read_text(encoding="utf-8-sig").strip()
                try:
                    conn = http.client.HTTPSConnection("api.aicheap.io", timeout=300)
                    conn.request(
                        "POST",
                        "/openai/v1/responses",
                        json.dumps(body).encode(),
                        {
                            "Authorization": "Bearer " + key,
                            "Content-Type": "application/json",
                            "Accept": "text/event-stream",
                        },
                    )
                    r = conn.getresponse()
                    self.server.event("AI Cheap", r.status)
                except (OSError, http.client.HTTPException):
                    if selected != "reverse":
                        raise
                    r = None
                if selected == "reverse" and (
                    r is None or r.status == 429 or 500 <= r.status < 600
                ):
                    if conn:
                        conn.close()
                    cheap = False
                    conn, r = self.openai(raw)
            self.send_response(r.status)
            for k, v in r.getheaders():
                if k.lower() in (
                    "content-type",
                    "content-encoding",
                    "retry-after",
                    "x-request-id",
                ) or (not cheap and k.lower().startswith("x-codex-")):
                    self.send_header(k, v)
            self.end_headers()
            while chunk := r.read1(65536):
                self.wfile.write(chunk)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            return
        except Exception as e:
            self.server.event(type(e).__name__, 502)
            try:
                self.send_error(502)
            except OSError:
                pass
        finally:
            if conn:
                conn.close()


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False

    def __init__(self, *args, **kwargs):
        self.cooldowns = Cooldowns()
        super().__init__(*args, **kwargs)

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def event(self, provider, status):
        try:
            path = pathlib.Path(__file__).with_name("last-status.txt")
            path.write_text(
                time.strftime("%Y-%m-%d %H:%M:%S") + " " + provider + " " + str(status),
                encoding="utf8",
            )
        except OSError:
            pass

    def handle_error(self, *args):
        pass


def serve():
    root = pathlib.Path(__file__).resolve().parent
    instance = (root / "instance").read_text().strip()
    with Server(("127.0.0.1", PORT), Proxy) as server:
        server.instance = instance
        server.timeout = 1
        marker = runpy.run_path(str(root / "updater.py"))["marker"]
        current = marker(root)
        picker = None
        if (root / "picker.py").is_file() and not (root / "no-picker").exists():
            picker = subprocess.Popen([sys.executable, "-I", str(root / "picker.py")])
        while (root / "instance").exists() and not (root / "stop").exists():
            version = marker(root)
            if version != current:
                try:
                    server.RequestHandlerClass = runpy.run_path(
                        str(root / "quota_router.py")
                    )["Proxy"]
                    current = version
                except Exception:
                    server.event("ReloadError", 500)
            server.handle_request()
        if picker:
            try:
                picker.wait(timeout=3)
            except subprocess.TimeoutExpired:
                picker.terminate()


if __name__ == "__main__":
    serve()
