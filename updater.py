"""Opt-in updates from a single immutable GitHub snapshot."""

from pathlib import Path
import hashlib, json, os, re, runpy, subprocess, sys, tempfile, time, urllib.request

ROOT = Path(__file__).resolve().parent
FILES = ("routing.py", "picker.py", "quota_router.py", "updater.py")
REPO = "trungdlp/aicheap-setup"
API = "https://api.github.com/repos/" + REPO
LIMIT = 1024 * 1024


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "AI-Cheap-Setup"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = r.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Oversized response")
    return data


def digest(data):
    return hashlib.sha1(
        b"blob " + str(len(data)).encode() + b"\0" + data, usedforsecurity=False
    ).hexdigest()


def snapshot():
    commit = json.loads(fetch(API + "/commits/main"))
    rev = commit["sha"]
    tree = commit["commit"]["tree"]["sha"]
    if not all(re.fullmatch("[0-9a-f]{40}", x) for x in (rev, tree)):
        raise ValueError("Invalid revision")
    items = json.loads(fetch(API + "/git/trees/" + tree))["tree"]
    hashes = {
        e["path"]: e["sha"]
        for e in items
        if e["path"] in FILES and e["mode"] == "100644" and e["type"] == "blob"
    }
    if set(hashes) != set(FILES):
        raise ValueError("Incompatible release")
    return rev, hashes


def matches(root, hashes):
    for name in FILES:
        path = root / name
        if not path.is_file():
            return False
        raw = path.read_bytes()
        if hashes[name] not in (digest(raw), digest(raw.replace(b"\r\n", b"\n"))):
            return False
    return True


def download(rev, hashes):
    data = {}
    for name in FILES:
        raw = fetch(f"https://raw.githubusercontent.com/{REPO}/{rev}/{name}")
        if digest(raw) != hashes[name]:
            raise ValueError("Unexpected contents: " + name)
        data[name] = raw
    return data


def validate(data):
    if set(data) != set(FILES):
        raise ValueError("Unexpected file list")
    for name in FILES:
        compile(data[name], name, "exec")
    with tempfile.TemporaryDirectory() as tmp:
        for name in FILES:
            (Path(tmp) / name).write_bytes(data[name])
        subprocess.run(
            [
                sys.executable,
                "-I",
                "-c",
                "import runpy,tkinter; assert callable(runpy.run_path('picker.py')['make_menu']); assert callable(runpy.run_path('quota_router.py')['serve']); assert callable(runpy.run_path('updater.py')['update'])",
            ],
            cwd=tmp,
            check=True,
            timeout=20,
            capture_output=True,
        )


def put(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def update(root, data):
    validate(data)
    lock = root / "update.lock"
    lock.mkdir()
    try:
        old = {
            n: (root / n).read_bytes() if (root / n).is_file() else None for n in FILES
        }
        backup = root / "backups" / str(time.time_ns())
        backup.mkdir(parents=True)
        for n, content in old.items():
            if content is not None:
                (backup / n).write_bytes(content)
        changed = []
        try:
            for n in FILES:
                put(root / n, data[n])
                changed.append(n)
            put(root / "reload", str(time.time_ns()).encode())
        except BaseException:
            for n in reversed(changed):
                if old[n] is None:
                    (root / n).unlink(missing_ok=True)
                else:
                    put(root / n, old[n])
            raise
    finally:
        lock.rmdir()


def marker(root):
    try:
        return (root / "reload").read_bytes()
    except FileNotFoundError:
        return b""


def check_ui(window, menu, index, vi):
    import threading, queue
    from tkinter import messagebox

    def tr(en, vn):
        return vn if vi else en

    title = tr("Check for updates", "Kiểm tra cập nhật")
    q = queue.Queue()

    def worker(fn):
        try:
            q.put((True, fn()))
        except Exception as exc:
            q.put((False, type(exc).__name__))

    def start(fn, callback):
        def poll():
            try:
                ok, result = q.get_nowait()
            except queue.Empty:
                window.after(150, poll)
                return
            menu.entryconfigure(index, state="normal", label=title)
            if ok:
                callback(result)
            else:
                messagebox.showerror(
                    title,
                    tr(
                        "Update failed. Check your connection and permissions.",
                        "Không thể cập nhật. Kiểm tra mạng và quyền ghi.",
                    )
                    + " ("
                    + result
                    + ")",
                    parent=window,
                )

        menu.entryconfigure(
            index, state="disabled", label=tr("Checking…", "Đang kiểm tra…")
        )
        threading.Thread(target=worker, args=(fn,), daemon=True).start()
        window.after(150, poll)

    def ready(result):
        rev, hashes = result
        if matches(ROOT, hashes):
            messagebox.showinfo(
                title,
                tr("Already up to date.", "Bạn đang dùng bản mới nhất.")
                + " ("
                + rev[:8]
                + ")",
                parent=window,
            )
            return
        question = tr(
            "Install the latest code from GitHub? Your API key and preferences will stay in place.",
            "Cập nhật từ GitHub? Khóa API và các lựa chọn sẽ được giữ nguyên.",
        )
        if messagebox.askyesno(
            title, question + "\n" + REPO + " • main • " + rev[:8], parent=window
        ):
            start(lambda: update(ROOT, download(rev, hashes)), lambda _: None)

    start(snapshot, ready)
