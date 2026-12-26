"""Shared picker. A normal click restores the compact dot."""

from pathlib import Path
import json, runpy, sys

ROOT = Path(__file__).resolve().parent
rules = runpy.run_path(str(ROOT / "routing.py"))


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
            messagebox.showerror("Không lưu được lựa chọn", str(exc), parent=root)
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
                caption = {
                    "auto": "Auto   ChatGPT → AI Cheap",
                    "reverse": "Auto ngược   AI Cheap → ChatGPT",
                }.get(mode, name)
                sub.add_radiobutton(
                    label=caption,
                    variable=value,
                    value=mode,
                    command=lambda k=key: change(k),
                )
    menu.add_separator()
    for mode, name in [
        ("assets", "Code AI Cheap • Asset ChatGPT"),
        ("save", "Tiết kiệm"),
        ("auto", "Auto cho tất cả"),
    ]:
        menu.add_command(label=name, command=lambda m=mode: apply(rules["preset"](m)))
    menu.add_separator()
    menu.add_command(label="Gần nhất", state="disabled")
    menu.add_command(label="Thu nhỏ", command=toggle)
    if switch:
        menu.add_command(label="Chuyển cửa sổ", command=switch)

    def refresh():
        data = rules["load"]()
        for key, (section, n, var, sub) in controls.items():
            var.set(data[key])
            section.entryconfigure(
                n,
                label=rules["LABELS"][key]
                + "     •     "
                + rules["OPTIONS"][data[key]],
            )
        try:
            last = (ROOT / "last-status.txt").read_text(encoding="utf8").strip()
        except OSError:
            last = "Chưa có phản hồi"
        menu.entryconfigure(8, label="Gần nhất: " + last)
        menu.entryconfigure(9, label="Mở rộng" if compact() else "Thu nhỏ")

    refresh()
    return menu, refresh, controls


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
            text="●" if compact() else "●  " + rules["badge"](rules["load"]()) + "   ▾"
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

    draw()
    tick()
    root.mainloop()


if __name__ == "__main__":
    main()
