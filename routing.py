"""Per-task preferences shared by the proxy and the desktop picker."""

import json, re, unicodedata, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PREFS = ROOT / "routes.json"
OPTIONS = {
    "auto": "Auto",
    "cheap": "AI Cheap",
    "gpt": "ChatGPT",
    "reverse": "Auto ngược",
}
GROUPS = {
    "Lập trình": {
        "code": "Viết & sửa code",
        "debug": "Debug & sửa lỗi",
        "review": "Review & tối ưu",
        "test": "Test & build",
        "git": "Git",
    },
    "Game & thiết kế": {
        "unity": "Unity Editor / MCP",
        "game": "Game design",
        "ui": "UI / UX",
        "image": "Ảnh, sprite & texture",
        "model": "Model 3D",
        "video": "Video & animation",
        "audio": "Nhạc, giọng & SFX",
    },
    "Công việc": {
        "vision": "Đọc ảnh & screenshot",
        "web": "Tìm kiếm web",
        "docs": "Word, Excel & PDF",
        "files": "Quản lý file",
        "plan": "Phân tích & kế hoạch",
        "chat": "Chat khác",
    },
}
LABELS = {k: v for group in GROUPS.values() for k, v in group.items()}
MEDIA = {"image", "model", "audio", "video"}
SPECIAL = MEDIA | {"vision", "web", "ui", "plan", "game", "review"}


def preset(name):
    return {
        k: (
            "auto"
            if name == "auto"
            else "gpt" if k in (MEDIA if name == "assets" else SPECIAL) else "cheap"
        )
        for k in LABELS
    }


def load():
    try:
        d = json.loads(PREFS.read_bytes())
        if isinstance(d, dict) and all(d.get(k) in OPTIONS for k in LABELS):
            return {k: d[k] for k in LABELS}
    except (OSError, ValueError, TypeError):
        pass
    try:
        raw = (ROOT / "mode.txt").read_text(encoding="utf8").strip()
        pair = ["cheap", "gpt"] if raw == "hybrid" else raw.split(",")
        if len(pair) == 2 and all(v in OPTIONS for v in pair):
            return {k: pair[int(k in MEDIA)] for k in LABELS}
    except OSError:
        pass
    return preset("auto")


def save(d):
    if set(d) != set(LABELS) or any(v not in OPTIONS for v in d.values()):
        raise ValueError("Invalid routing settings")
    temp = PREFS.with_suffix(f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(d, indent=2), encoding="utf8")
    temp.replace(PREFS)


def badge(routes):
    if routes == preset("assets"):
        return "AI/GPT"
    if routes == preset("save"):
        return "Tiết kiệm"
    if len(set(routes.values())) == 1:
        return OPTIONS[routes["chat"]]
    return "Tùy chọn"


def prompt(body):
    items = body.get("input", [])
    if isinstance(items, str):
        items = [{"role": "user", "content": items}]
    for item in reversed(items):
        if not isinstance(item, dict):
            continue
        if item.get("type") == "image_generation_call":
            return "[image]", False
        if item.get("role") != "user":
            continue
        parts = item.get("content", [])
        if isinstance(parts, str):
            parts = [{"text": parts}]
        pic = any(p.get("type") == "input_image" for p in parts if isinstance(p, dict))
        text = " ".join(p.get("text", "") for p in parts if isinstance(p, dict)).rsplit(
            "## My request:", 1
        )[-1]
        text = re.sub(
            r"<(environment_context|user_instructions|ide_context|skills_instructions)\b[^>]*>.*?</\1>",
            " ",
            text,
            flags=re.S,
        )
        text = re.sub(r"```.*?```", " ", text, flags=re.S).strip().casefold()
        if text.startswith("# agents.md instructions"):
            continue
        if text or pic:
            text = re.sub(r"\bvẽ\b", "draw", text)
            text = unicodedata.normalize("NFKD", text.replace("đ", "d"))
            return (
                " ".join(
                    "".join(c for c in text if not unicodedata.combining(c)).split()
                ),
                pic,
            )
    return "", False


RULES = [
    ("git", r"git|github|commit|push|pull request|rebase|checkout|merge branch"),
    ("review", r"review|toi uu|optimi[sz]e|refactor|kiem tra code"),
    ("debug", r"debug|loi|bug|fix|exception|crash|stack trace|sua sai"),
    ("test", r"tests?|kiem thu|build|unit test|chay thu|xuat apk"),
    (
        "web",
        r"tra cuu|tim kiem|google|internet|search|browse|tim tren mang|tim tren web",
    ),
    ("docs", r"word|excel|pdf|powerpoint|xlsx|docx|pptx|bang tinh|tai lieu|slides?"),
    (
        "files",
        r"quan ly file|doi ten|sao chep|copy|di chuyen file|xoa file|doc file|thu muc|folder|rename",
    ),
    ("plan", r"ke hoach|phan tich|len plan|planning|plan|analysis|kien truc|roadmap"),
    (
        "game",
        r"game ?design|gameplay|can bang game|level design|co che game|thiet ke game",
    ),
    ("ui", r"ui|ux|giao dien|layout|wireframe|figma"),
    ("unity", r"unity editor|mcp|prefab|gameobject|inspector|hierarchy|scene"),
    (
        "code",
        r"code|script|lap trinh|python|javascript|viet ham|class|function|api|unity|implement|c#|viet chuong trinh|trien khai|sua file",
    ),
]


def classify(text, pic=False):
    def has(pattern):
        return bool(re.search(r"(?<!\w)(?:" + pattern + r")(?!\w)", text))

    if has(
        "phan tich anh|doc anh|xem anh|screenshot|anh chup|analyze image|read image"
    ) and not has("chinh sua anh|edit image"):
        return "vision"
    if has(
        "viet (?:code|script|tool|ham)|write (?:code|a script)|tao script|tao tool"
    ) and not has("va (?:gen|tao|draw)"):
        return "code"
    if has("fix|debug|bug|sua loi|crash|exception") and not has("va (?:gen|tao|draw)"):
        return "debug"
    if has("review|refactor|toi uu"):
        return "review"
    if not has(r"khong (?:can )?(?:tao|gen|draw)|do not generate"):
        if has("model 3d|3d models?|mo hinh 3d|mesh 3d|3d asset"):
            return "model"
        if has("am thanh|nhac|music|sfx|voiceover|giong noi|sound effects?|audio"):
            return "audio"
        if has("video|hoat anh|animation|gif|animate"):
            return "video"
        if has(
            r"imagegen|image_gen|draw|gen cho toi|xoa nen|tach nen|upscale|remove background|pixel art|gen lai"
        ) or has(
            r"(?:gen|generate|regenerate|tao|thiet ke|edit|sua|render|lam|create|design|make)\b(?:(?!\b(?:script|code|loi|bug|tool|manager|loader|pipeline|prompt)\b).){0,60}\b(?:assets?|sprites?|textures?|icons?|logos?|backgrounds?|images?|pictures?|anh|hinh|tranh|nhan vat|posters?|banners?|tilesets?|illustrations?|thumbnails?)(?!\s+(?:manager|loader|pipeline))"
        ):
            return "image"
    if pic:
        return "vision"
    for category, pattern in RULES:
        if has(pattern):
            return category
    return "chat"


def select(body):
    text, pic = prompt(body)
    tag = re.match(r"^\[([a-z]+)\]", text)
    key = tag[1] if tag else ""
    if key in OPTIONS:
        return key
    if key == "asset":
        key = "image"
    if not text and not pic:
        return "auto"
    return load()[key if key in LABELS else classify(text, pic)]
