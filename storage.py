import base64
import json
import os
import tempfile

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DATA_FILE = os.path.join(DATA_DIR, "health.json")
GITHUB_PATH = "data/health.json"
GITHUB_API = "https://api.github.com"

DEFAULT_DATA = {
    "profile": {
        "name": "",
        "gender": "女",
        "birthdate": "",
        "height_cm": None,
        "body_fat_pct": None,
        "activity_level": 1.375,
        "target_weight_kg": None,
        "target_date": "",
        "cycle_length_days": 28,
        "period_length_days": 5,
    },
    "weights": [],
    "meals": [],
    "exercises": [],
    "training_plan": {},
    "training_done": {},
    "month_plans": {},
    "plan_done": {},
    "periods": [],
    "custom_foods": [],
}


def _default():
    return json.loads(json.dumps(DEFAULT_DATA))


def _fill_defaults(data):
    for key, default_value in DEFAULT_DATA.items():
        data.setdefault(key, json.loads(json.dumps(default_value)))
    return data


def _github_config():
    """配置了 GITHUB_TOKEN + GITHUB_REPO 就启用云端存储，否则用本地文件。"""
    token = repo = None
    try:
        import streamlit as st
        token = st.secrets.get("GITHUB_TOKEN")
        repo = st.secrets.get("GITHUB_REPO")
    except Exception:
        pass
    token = token or os.environ.get("GITHUB_TOKEN")
    repo = repo or os.environ.get("GITHUB_REPO")
    if token and repo:
        return token, repo
    return None


def _gh_headers(token):
    return {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}


def _gh_get(token, repo):
    """返回 (内容dict 或 None, sha 或 None)。"""
    import requests
    url = f"{GITHUB_API}/repos/{repo}/contents/{GITHUB_PATH}"
    r = requests.get(url, headers=_gh_headers(token), timeout=15)
    if r.status_code == 404:
        return None, None
    r.raise_for_status()
    payload = r.json()
    content = json.loads(base64.b64decode(payload["content"]).decode("utf-8"))
    return content, payload["sha"]


def _gh_save(token, repo, data):
    import requests
    url = f"{GITHUB_API}/repos/{repo}/contents/{GITHUB_PATH}"
    _, sha = _gh_get(token, repo)
    body = {
        "message": "update health data",
        "content": base64.b64encode(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")).decode("ascii"),
    }
    if sha:
        body["sha"] = sha
    r = requests.put(url, headers=_gh_headers(token), json=body, timeout=15)
    if r.status_code == 409:  # sha 过期，重试一次
        _, sha = _gh_get(token, repo)
        if sha:
            body["sha"] = sha
        r = requests.put(url, headers=_gh_headers(token), json=body, timeout=15)
    r.raise_for_status()


def load_data():
    cfg = _github_config()
    if cfg:
        try:
            content, _ = _gh_get(*cfg)
            if content is None:
                return _default()
            return _fill_defaults(content)
        except Exception:
            # 网络/权限问题时不至于白屏，退回本地文件（只读场景）
            pass
    if not os.path.exists(DATA_FILE):
        return _default()
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return _fill_defaults(data)


def save_data(data):
    cfg = _github_config()
    if cfg:
        _gh_save(*cfg, data)
        return
    os.makedirs(DATA_DIR, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=DATA_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, DATA_FILE)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
