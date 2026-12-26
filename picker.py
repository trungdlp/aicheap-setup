"""Shared picker. A normal click restores the compact dot."""

from pathlib import Path
import json, runpy, sys

ROOT = Path(__file__).resolve().parent
rules = runpy.run_path(str(ROOT / "routing.py"))


EN = {
    "Lập trình": "Programming",
    "Game & thiết kế": "Games & design",
    "Công việc": "Other work",
    "Viết & sửa code": "Write & edit code",
    "Debug & sửa lỗi": "Debug & fix bugs",
    "Review & tối ưu": "Review & optimize",
    "Ảnh, sprite & texture": "Images, sprites & textures",
    "Model 3D": "3D models",
    "Nhạc, giọng & SFX": "Music, voice & SFX",
    "Đọc ảnh & screenshot": "Analyze images & screenshots",
    "Tìm kiếm web": "Web search",
    "Quản lý file": "File management",
    "Phân tích & kế hoạch": "Analysis & planning",
    "Chat khác": "General chat",
    "Auto ngược": "Reverse Auto",
    "Code AI Cheap • Asset ChatGPT": "AI Cheap for code • ChatGPT for assets",
    "Tiết kiệm": "Economy",
    "Auto cho tất cả": "Auto for all",
    "Tùy chọn": "Custom",
    "Gần nhất": "Last response",
    "Chưa có phản hồi": "No responses yet",
    "Thu nhỏ": "Minimize",
    "Mở rộng": "Expand",
    "Chuyển cửa sổ": "Switch windows",
    "Không lưu được lựa chọn": "Could not save settings",
    "Đang mở…": "Opening…",
    "Nút AI Cheap": "AI Cheap menu",
    "Không mở được": "Could not open",
}


def language():
    try:
        return (
            "vi"
            if (ROOT / "language.txt").read_text(encoding="utf8").strip() == "vi"
            else "en"
        )
    except (OSError, UnicodeError):
        return "en"


def translate(label, lang=None):
    return EN.get(label, label) if (lang or language()) == "en" else label


def badge(routes):
    return translate(rules["badge"](routes))


def make_menu(root, redraw, compact, toggle, switch=None):
    import tkinter as tk
    from tkinter import messagebox

    def new(parent):
        return tk.Menu(
            parent,
            tearoff=False,
            bg="#242424",
            fg="#eeeeee",
            activebackground="#236657",
            activeforeground="white",
            selectcolor="#31c8a0",
        )

    menu = new(root)
    controls = {}

    def apply(data):
        try:
            rules["save"](data)
        except OSError as exc:
            messagebox.showerror(
                translate("Không lưu được lựa chọn"), str(exc), parent=root
            )
        refresh()
        redraw()

    def change(key):
        data = rules["load"]()
        data[key] = controls[key][2].get()
        apply(data)

    for group, items in rules["GROUPS"].items():
        section = new(menu)
        menu.add_cascade(label=group, menu=section)
        for n, (key, title) in enumerate(items.items()):
            sub = new(section)
            section.add_cascade(label=title, menu=sub)
            value = tk.StringVar(root)
            controls[key] = (section, n, value, sub)
            for mode, name in rules["OPTIONS"].items():
                sub.add_radiobutton(
                    label=name,
                    variable=value,
                    value=mode,
                    command=lambda k=key: change(k),
                )
    menu.add_separator()
    presets = [
        ("assets", "Code AI Cheap • Asset ChatGPT"),
        ("save", "Tiết kiệm"),
        ("auto", "Auto cho tất cả"),
    ]
    for mode, name in presets:
        menu.add_command(label=name, command=lambda m=mode: apply(rules["preset"](m)))
    menu.add_separator()
    menu.add_command(label="Gần nhất", state="disabled")
    menu.add_command(label="Thu nhỏ", command=toggle)
    if switch:
        menu.add_command(label="Chuyển cửa sổ", command=switch)

    update_index = menu.index("end") + 1

    def check():
        runpy.run_path(str(ROOT / "updater.py"))["check_ui"](
            root, menu, update_index, language() == "vi"
        )

    menu.add_command(label="Check for updates", command=check)
    locale = tk.StringVar(root)
    languages = new(menu)

    def set_language():
        try:
            tmp = ROOT / "language.tmp"
            tmp.write_text(locale.get(), encoding="utf8")
            tmp.replace(ROOT / "language.txt")
        except OSError as exc:
            messagebox.showerror(
                translate("Không lưu được lựa chọn"), str(exc), parent=root
            )
        refresh()
        redraw()

    for code, name in (("en", "English"), ("vi", "Tiếng Việt")):
        languages.add_radiobutton(
            label=name, value=code, variable=locale, command=set_language
        )
    menu.add_cascade(label="Language / Ngôn ngữ", menu=languages)

    def refresh():
        lang = language()
        locale.set(lang)
        if menu.entrycget(update_index, "state") != "disabled":
            menu.entryconfigure(
                update_index,
                label="Kiểm tra cập nhật" if lang == "vi" else "Check for updates",
            )

        def tr(name):
            return translate(name, lang)

        data = rules["load"]()
        for i, group in enumerate(rules["GROUPS"]):
            menu.entryconfigure(i, label=tr(group))
        for key, (section, n, var, sub) in controls.items():
            var.set(data[key])
            section.entryconfigure(
                n,
                label=tr(rules["LABELS"][key])
                + "     •     "
                + tr(rules["OPTIONS"][data[key]]),
            )
            for index, (mode, name) in enumerate(rules["OPTIONS"].items()):
                suffix = {
                    "auto": "   ChatGPT → AI Cheap",
                    "reverse": "   AI Cheap → ChatGPT",
                }.get(mode, "")
                sub.entryconfigure(index, label=tr(name) + suffix)
        for i, (_, name) in enumerate(presets, 4):
            menu.entryconfigure(i, label=tr(name))
        try:
            last = (ROOT / "last-status.txt").read_text(encoding="utf8").strip()
        except OSError:
            last = tr("Chưa có phản hồi")
        menu.entryconfigure(8, label=tr("Gần nhất") + ": " + last)
        menu.entryconfigure(9, label=tr("Mở rộng" if compact() else "Thu nhỏ"))
        if switch:
            menu.entryconfigure(10, label=tr("Chuyển cửa sổ"))

    refresh()
    return menu, refresh, controls


def watch_updates(root, folder, restart):
    marker = runpy.run_path(str(folder / "updater.py"))["marker"]
    initial = marker(folder)

    def poll():
        if marker(folder) != initial:
            from tkinter import messagebox

            messagebox.showinfo(
                "AI Cheap",
                (
                    "Đã cập nhật. Menu sẽ nạp lại."
                    if language() == "vi"
                    else "Update installed. The menu will reload."
                ),
                parent=root,
            )
            restart()
        else:
            root.after(1000, poll)

    root.after(1000, poll)


def main():
    import tkinter as tk

    root = tk.Tk()
    root.title("Codex • AI Cheap")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    button = tk.Label(
        root,
        bg="#252525",
        fg="#72e1bd",
        cursor="hand2",
        font=("Segoe UI", 10, "bold"),
        padx=6,
        pady=5,
    )
    button.pack(fill="both", expand=True)
    statefile = ROOT / "position.json"
    try:
        state = json.loads(statefile.read_text())
    except (ValueError, OSError):
        state = {}
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    state.setdefault("x", 80)
    state.setdefault("y", sh - 110)

    def compact():
        return bool(state.get("compact"))

    def draw():
        state["x"] = min(max(state["x"], 0), sw - 128)
        state["y"] = min(max(state["y"], 28), sh - 40)
        root.geometry(f"+{state['x']}+{state['y']}")
        button.config(
            text="●" if compact() else "●  " + badge(rules["load"]()) + "   ▾"
        )

    def toggle():
        state["compact"] = not compact()
        draw()
        statefile.write_text(json.dumps(state))

    menu, refresh, _ = make_menu(root, draw, compact, toggle)
    drag = []

    def press(e):
        drag[:] = [e.x_root, e.y_root, state["x"], state["y"], False]

    def move(e):
        if not drag:
            return
        dx, dy = e.x_root - drag[0], e.y_root - drag[1]
        if abs(dx) + abs(dy) > 5:
            drag[4] = True
            state.update(x=drag[2] + dx, y=drag[3] + dy)
            draw()

    def popup(e):
        refresh()
        try:
            menu.tk_popup(e.x_root, e.y_root)
        finally:
            menu.grab_release()

    def release(e):
        if drag and drag[4]:
            statefile.write_text(json.dumps(state))
        elif compact():
            toggle()
        else:
            popup(e)
        drag.clear()

    button.bind("<ButtonPress-1>", press)
    button.bind("<B1-Motion>", move)
    button.bind("<ButtonRelease-1>", release)
    button.bind("<Button-3>", popup)

    def tick():
        if (ROOT / "stop").exists() or not (ROOT / "instance").exists():
            return root.destroy()
        root.after(500, tick)

    def restart():
        import os

        root.destroy()
        args = [sys.executable, "-I", str(ROOT / "picker.py")]
        if sys.platform == "win32":
            import subprocess

            subprocess.Popen(args, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.execv(sys.executable, args)

    watch_updates(root, ROOT, restart)
    draw()
    tick()
    root.mainloop()


if __name__ == "__main__":
    main()
