from pathlib import Path
import sys
import runpy, unittest, tempfile
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
u = runpy.run_path(str(BASE / "updater.py"))


class Updates(unittest.TestCase):
    @unittest.skipUnless(sys.version_info >= (3, 14), "Router requires Python 3.14")
    def test_update_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "router"
            root.mkdir()
            saved = [
                root / "routes.json",
                root / "position.json",
                root / "language.txt",
                root / "mode.txt",
                root / "instance",
                root.parent / "aicheap-api-key",
                root.parent / "config.toml",
            ]
            for p in saved:
                p.write_bytes(b"keep me")
            data = {n: (BASE / n).read_bytes() for n in u["FILES"]}
            u["update"](root, data)
            first = u["marker"](root)
            self.assertTrue(first)
            hashes = {n: u["digest"](b) for n, b in data.items()}
            self.assertTrue(u["matches"](root, hashes))
            changed = {n: b + b"\n# updated\n" for n, b in data.items()}

            def fail(p, b):
                if p.name == "quota_router.py":
                    raise OSError("test")
                u["put"](p, b)

            with patch.dict(u["update"].__globals__, put=fail):
                with self.assertRaises(OSError):
                    u["update"](root, changed)
            self.assertEqual(u["marker"](root), first)
            self.assertTrue(u["matches"](root, hashes))
            with self.assertRaises(ValueError):
                u["update"](root, dict(changed, extra=b""))
            u["update"](root, changed)
            self.assertNotEqual(u["marker"](root), first)
            for p in saved:
                self.assertEqual(p.read_bytes(), b"keep me")

    def test_mismatch(self):
        with patch.dict(u["download"].__globals__, fetch=lambda url: b"unexpected"):
            with self.assertRaises(ValueError):
                u["download"]("0" * 40, {n: "1" * 40 for n in u["FILES"]})
