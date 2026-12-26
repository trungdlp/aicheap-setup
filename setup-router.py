"""Install, inspect or remove the optional ChatGPT-first local router."""

import argparse
import getpass
import http.client
import os
from pathlib import Path
import plistlib
import runpy
import secrets
import socket
import subprocess
import sys
import time
import tomllib
import warnings

BASE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").resolve()
ROOT = HOME / "aicheap-router"
CONFIG = HOME / "config.toml"
KEY = HOME / "aicheap-api-key"
INSTANCE = ROOT / "instance"
STOP = ROOT / "stop"
SCRIPT = ROOT / "quota_router.py"
LABEL = "io.aicheap.codex-router"
PORT = 49381
BLOCK = b'# AI Cheap quota router\nopenai_base_url = "http://127.0.0.1:49381/v1"\n'
write = runpy.run_path(str(BASE / "setup-codex.py"))["secure_write"]


def config(data):
    conf = tomllib.loads(data.decode("utf-8-sig"))
    if (
        conf.get("model_provider", "openai") != "openai"
        or "openai_base_url" in conf
        or "openai" in conf.get("model_providers", {})
    ):
        raise ValueError(
            "Expected the default OpenAI provider without a custom URL. See FALLBACK.md."
        )
    return BLOCK + data.removeprefix(b"\xef\xbb\xbf")


def startup():
    if os.name == "nt":
        folder = subprocess.check_output(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                "[Console]::OutputEncoding=[Text.Encoding]::UTF8; [Environment]::GetFolderPath('Startup')",
            ],
            encoding="utf8",
        ).strip()
        if not Path(folder).is_absolute():
            raise ValueError("Startup folder missing")
        return Path(folder) / "AI Cheap Codex Router.lnk"
    return Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")


def plist(python, script):
    return plistlib.dumps(
        dict(
            Label=LABEL,
            ProgramArguments=[str(python), "-I", str(script)],
            RunAtLoad=True,
            KeepAlive=dict(SuccessfulExit=False),
            ThrottleInterval=10,
        )
    )


def start(path):
    if os.name == "nt":
        exe = Path(sys.executable).with_name("pythonw.exe")
        if not exe.is_file():
            raise ValueError("Install Python with pythonw.exe")
        env = dict(
            os.environ,
            ROUTER_EXE=str(exe),
            ROUTER_LINK=str(path),
            ROUTER_FILE=str(SCRIPT),
        )
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                """
        $ErrorActionPreference='Stop'
        $l=(New-Object -ComObject WScript.Shell).CreateShortcut($env:ROUTER_LINK)
        $l.TargetPath=$env:ROUTER_EXE
        $l.Arguments='-I "'+$env:ROUTER_FILE+'"'
        $l.Save()
        """,
            ],
            check=True,
            env=env,
        )
        os.startfile(
            str(exe), arguments=subprocess.list2cmdline(["-I", str(SCRIPT)]), show_cmd=0
        )
    else:
        write(path, plist(sys.executable, SCRIPT))
        subprocess.run(
            ["launchctl", "bootstrap", f"gui/{os.getuid()}", str(path)], check=True
        )


def healthy():
    if not INSTANCE.is_file():
        return False
    conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=1)
    try:
        conn.request("GET", "/health")
        response = conn.getresponse()
        return response.status == 200 and response.read(128) == INSTANCE.read_bytes()
    except (OSError, http.client.HTTPException):
        return False
    finally:
        conn.close()


def stop(path):
    write(STOP, b"stop")
    if os.name != "nt" and path.exists():
        subprocess.run(
            ["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], check=False
        )
    path.unlink(missing_ok=True)
    for _ in range(40):
        if not healthy():
            break
        time.sleep(0.15)
    else:
        raise RuntimeError("Router still running. Quit Codex and retry uninstall.")
    INSTANCE.unlink(missing_ok=True)


def install():
    path = startup()
    if INSTANCE.exists() or path.exists():
        raise ValueError(
            "Existing installation. Check status or uninstall before reinstalling."
        )
    original = CONFIG.read_bytes() if CONFIG.exists() else b""
    updated = config(original)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", PORT))
    if KEY.exists():
        key = KEY.read_text(encoding="utf-8-sig").strip()
    else:
        key = os.environ.get("AICHEAP_API_KEY")
        if not key:
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                key = getpass.getpass("AI Cheap API key: ")
    if not key or any(c.isspace() for c in key):
        raise ValueError("Invalid key")
    if original:
        backup = HOME / f"config.toml.backup-router-{time.time_ns()}"
        write(backup, original)
        print("Backup:", backup)
    if not KEY.exists():
        write(KEY, key.encode())
    for name in ("routing.py", "picker.py", "quota_router.py", "updater.py"):
        write(ROOT / name, (BASE / name).read_bytes())
    STOP.unlink(missing_ok=True)
    write(INSTANCE, secrets.token_hex(16).encode())
    try:
        start(path)
        for _ in range(60):
            if healthy():
                break
            time.sleep(0.2)
        else:
            raise RuntimeError(
                "Router did not start. Check Python 3.14 and port 49381."
            )
        if (CONFIG.read_bytes() if CONFIG.exists() else b"") != original:
            raise RuntimeError("Config changed during installation")
        write(CONFIG, updated)
    except BaseException:
        stop(path)
        raise
    print("Installed. Fully quit and reopen Codex.")


def uninstall():
    if not INSTANCE.exists():
        raise ValueError("No managed router installation found.")
    data = CONFIG.read_bytes() if CONFIG.exists() else b""
    normalized = data.replace(b"\r\n", b"\n")
    if normalized.startswith(BLOCK):
        restored = normalized[len(BLOCK) :]
        tomllib.loads(restored.decode())
        write(CONFIG, restored)
    elif "127.0.0.1:49381" in data.decode("utf-8-sig"):
        raise ValueError(
            "Move or remove the router override manually before uninstalling."
        )
    stop(startup())
    for name in ("routing.py", "picker.py", "quota_router.py", "updater.py"):
        (ROOT / name).unlink(missing_ok=True)
    print("Router removed. Kept key, backups and status. Reopen Codex.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "status", "uninstall", "update"])
    args = parser.parse_args()
    if sys.platform not in ("win32", "darwin"):
        parser.error("Requires macOS or Windows.")
    if args.action == "update":
        if not INSTANCE.is_file() or not SCRIPT.is_file():
            raise ValueError("No managed installation. See FALLBACK.md.")
        updater = runpy.run_path(str(BASE / "updater.py"))
        legacy = not (ROOT / "updater.py").exists()
        updater["update"](ROOT, {n: (BASE / n).read_bytes() for n in updater["FILES"]})
        print(
            "Updated. Sign out and back in to activate the new menu."
            if legacy or not healthy()
            else "Updated. The menu will reload."
        )
        return 0
    if args.action == "status":
        active = healthy()
        configured = (
            CONFIG.is_file()
            and tomllib.loads(CONFIG.read_text(encoding="utf-8-sig")).get(
                "openai_base_url"
            )
            == "http://127.0.0.1:49381/v1"
        )
        print(
            "Running:",
            active,
            "Configured:",
            configured,
            "Autostart:",
            startup().is_file(),
        )
        status = ROOT / "last-status.txt"
        if status.exists():
            print(status.read_text(encoding="utf8"))
        return 0 if active and configured else 1
    if args.action == "uninstall":
        uninstall()
    else:
        if sys.version_info < (3, 14):
            parser.error("Install Python 3.14+ with compression.zstd.")
        from compression import zstd

        try:
            import tkinter
        except ImportError:
            parser.error(
                "Tk is required. Install Python 3.14 with Tcl/Tk from python.org."
            )

        install()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        OSError,
        RuntimeError,
        ValueError,
        EOFError,
        getpass.GetPassWarning,
        subprocess.CalledProcessError,
    ) as e:
        sys.exit(
            str(e)
            if type(e) in (RuntimeError, ValueError)
            else f"Router setup failed ({type(e).__name__}). See FALLBACK.md."
        )
