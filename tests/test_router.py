import os, sys, json, threading, unittest, tempfile, runpy, plistlib, uuid, http.client, io, socket
from pathlib import Path
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]


class SetupTests(unittest.TestCase):
    def test_config_and_plist(self):
        setup = runpy.run_path(str(BASE / "setup-router.py"))
        for raw in (
            b'model_provider="aicheap"',
            b'openai_base_url="custom"',
            b"[model_providers.openai]",
        ):
            with self.assertRaises(ValueError):
                setup["config"](raw)
        self.assertEqual(
            setup["config"](b"[features]\nx=true"),
            setup["BLOCK"] + b"[features]\nx=true",
        )
        self.assertEqual(
            plistlib.loads(setup["plist"]("/test python", "file & path"))[
                "ProgramArguments"
            ],
            ["/test python", "-I", "file & path"],
        )

    @unittest.skipUnless(
        sys.version_info >= (3, 14) and sys.platform in ("win32", "darwin"),
        "desktop Python 3.14",
    )
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory(prefix="router test ") as tmp, patch.dict(
            os.environ, CODEX_HOME=tmp, AICHEAP_API_KEY="example"
        ):
            setup = runpy.run_path(str(BASE / "setup-router.py"))
            g = setup["install"].__globals__
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            g["PORT"] = port
            g["BLOCK"] = g["BLOCK"].replace(b"49381", str(port).encode())
            g["startup"] = lambda: Path(tmp) / (
                "test.lnk" if os.name == "nt" else "test.plist"
            )
            g["LABEL"] = "io.aicheap.test." + uuid.uuid4().hex
            source = Path(tmp) / "src"
            source.mkdir()
            (source / "quota_router.py").write_text(
                (BASE / "quota_router.py")
                .read_text()
                .replace("PORT = 49381", f"PORT = {port}")
            )
            for name in ("routing.py", "picker.py", "updater.py"):
                (source / name).write_bytes((BASE / name).read_bytes())
            g["BASE"] = source
            original = b'model="example"\n'
            g["CONFIG"].write_bytes(original)
            try:
                g["install"]()
                self.assertTrue(g["healthy"]())
                self.assertTrue(g["startup"]().exists())
                self.assertEqual(g["CONFIG"].read_bytes(), g["BLOCK"] + original)
            finally:
                if g["INSTANCE"].exists():
                    g["uninstall"]()
            self.assertFalse(g["startup"]().exists())
            self.assertEqual(g["CONFIG"].read_bytes(), original)

    @unittest.skipUnless(
        sys.version_info >= (3, 14), "compression.zstd requires Python 3.14"
    )
    def test_route(self):
        from compression import zstd

        mod = runpy.run_path(str(BASE / "quota_router.py"))
        fail_cheap = 200
        calls = []
        mode = "usage_limit_reached"

        class Mock:
            def __init__(self, host, **kwargs):
                self.host = host

            def request(self, method, path, body, headers):
                calls.append((self.host, headers, body))
                self.status = (
                    (429 if mode else 200) if self.host == "chatgpt.com" else fail_cheap
                )
                self.buf = io.BytesIO(
                    json.dumps(
                        dict(error=dict(type=mode, resets_in_seconds=900))
                    ).encode()
                )

            def getresponse(self):
                return self

            def read(self, n):
                return self.buf.read(n)

            def read1(self, n):
                return self.buf.read(n)

            def getheaders(self):
                return []

            def close(self):
                pass

        with mod["Server"](("127.0.0.1", 0), mod["Proxy"]) as server, patch(
            "http.client.HTTPSConnection", Mock
        ), patch.object(Path, "read_text", return_value="dummy"):
            server.event = lambda *args: None
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:

                def check(t, route, status=200, auth="one", prior=False):
                    calls.clear()
                    conn = http.client.HTTPConnection(
                        "127.0.0.1", server.server_port, timeout=3
                    )
                    body = zstd.compress(
                        json.dumps(
                            dict(
                                input=t,
                                metadata={"x": 1},
                                previous_response_id="xyz" if prior else None,
                            )
                        ).encode()
                    )
                    conn.request(
                        "POST",
                        "/v1/responses",
                        body,
                        {
                            "thread-id": t,
                            "authorization": "Bearer " + auth,
                            "content-encoding": "zstd",
                            "chatgpt-account-id": "test",
                        },
                    )
                    r = conn.getresponse()
                    r.read()
                    conn.close()
                    self.assertEqual((r.status, [v[0] for v in calls]), (status, route))
                    for host, headers, raw in calls:
                        if host == "api.aicheap.io":
                            self.assertEqual(headers["Authorization"], "Bearer dummy")
                            self.assertNotIn("chatgpt-account-id", str(headers).lower())
                            self.assertEqual(json.loads(raw)["input"], t)
                            self.assertNotIn("metadata", json.loads(raw))

                a, b, c = [str(uuid.uuid4()) for _ in range(3)]
                g = "chatgpt.com"
                h = "api.aicheap.io"
                check(a, [g, h])
                check(a, [h])
                check(b, [g, h])
                check(b, [h])
                check(a, [g, h], auth="two")
                check(a, [], 409, prior=True)
                mode = "rate_limit_exceeded"
                check(c, [g], 429)
                check("", [g], 429)
                mode = None
                check(c, [g])
                with server.cooldowns.lock:
                    for key in server.cooldowns.deadlines:
                        server.cooldowns.deadlines[key] -= 301
                check(a, [g])
                check(b, [g])
                mod["rules"]["select"] = lambda body: "reverse"
                check(a, [h])
                for fail_cheap in (429, 500, 503):
                    check(a, [h, g])
                fail_cheap = 401
                check(a, [h], 401)
                mod["rules"]["select"] = lambda body: "cheap"
                fail_cheap = 503
                check(a, [h], 503)
                mod["rules"]["select"] = lambda body: "gpt"
                mode = "usage_limit_reached"
                check(a, [g], 429)
            finally:
                server.shutdown()
