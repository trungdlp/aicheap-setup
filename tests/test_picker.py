import unittest, runpy, tempfile, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rules = runpy.run_path(str(ROOT / "routing.py"))


class RoutingTests(unittest.TestCase):
    def test_categories(self):
        examples = [
            "viết code",
            "sửa lỗi animation",
            "review code",
            "build game",
            "git push",
            "Unity MCP",
            "game design",
            "thiết kế UI",
            "gen asset",
            "model 3D",
            "tạo video",
            "tạo nhạc",
            "đọc ảnh",
            "tìm kiếm web",
            "Excel",
            "đổi tên file",
            "lập kế hoạch",
            "chào bạn",
        ]
        self.assertEqual(len(examples), 18)
        for key, prompt in zip(rules["LABELS"], examples):
            text, pic = rules["prompt"]({"input": prompt})
            self.assertEqual(rules["classify"](text, pic), key, prompt)

    def test_prefs(self):
        with tempfile.TemporaryDirectory() as tmp:
            g = runpy.run_path(str(ROOT / "routing.py"))
            g["load"].__globals__.update(
                ROOT=Path(tmp), PREFS=Path(tmp) / "routes.json"
            )
            self.assertEqual(g["load"](), g["preset"]("auto"))
            (Path(tmp) / "mode.txt").write_text("cheap,gpt")
            self.assertEqual(g["load"](), g["preset"]("assets"))
            data = g["preset"]("save")
            data["debug"] = "reverse"
            g["save"](data)
            for prompt, expected in [
                ("fix bug", "reverse"),
                ("[gpt] fix bug", "gpt"),
                ("[cheap] gen ảnh", "cheap"),
                ("[image] test", "gpt"),
                ("tạo script load asset", "cheap"),
            ]:
                self.assertEqual(
                    g["select"](
                        {
                            "input": [
                                {"role": "user", "content": "gen image"},
                                {"role": "user", "content": prompt},
                            ]
                        }
                    ),
                    expected,
                )

    @unittest.skipUnless(
        sys.platform in ("win32", "darwin") and sys.version_info >= (3, 14),
        "desktop Tk",
    )
    def test_menu(self):
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        m = runpy.run_path(str(ROOT / "picker.py"))
        with tempfile.TemporaryDirectory() as tmp:
            g = m["rules"]
            g["load"].__globals__.update(
                ROOT=Path(tmp), PREFS=Path(tmp) / "routes.json"
            )
            state = [False]

            def toggle():
                state[0] = not state[0]

            menu, refresh, controls = m["make_menu"](
                root, lambda: None, lambda: state[0], toggle
            )
            self.assertEqual(len(controls), 18)
            for key, (_, _, _, sub) in controls.items():
                for i, mode in enumerate(g["OPTIONS"]):
                    sub.invoke(i)
                    self.assertEqual(g["load"]()[key], mode)
            for i, name in enumerate(("assets", "save", "auto")):
                menu.invoke(4 + i)
                self.assertEqual(g["load"](), g["preset"](name))
            menu.invoke(9)
            refresh()
            self.assertTrue(state[0])
            self.assertEqual(menu.entrycget(9, "label"), "Mở rộng")
