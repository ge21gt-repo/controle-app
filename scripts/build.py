"""Monta dist/index.html (arquivo único) a partir de src/ + data/."""
import json, os, re
s = lambda p: open(p, encoding="utf-8").read()
h = s("src/index.template.html").replace("/*CSS*/", s("src/style.css"))

def dump(path, fallback):
    if not os.path.exists(path):
        raw = fallback
    else:
        raw = json.dumps(json.load(open(path, encoding="utf-8")), ensure_ascii=False)
    return raw.replace("</", "<\\/")

h = h.replace("/*DATA*/", "".join([
    "window.DATA=" + dump("data/issues.json", "[]") + ";",
    "window.COMMITS=" + dump("data/commits.json", "{}") + ";",
    "window.HISTORY=" + dump("data/history.json", '{"events":[]}') + ";",
    "window.META=" + dump("data/meta.json", "{}") + ";",
]))
h = h.replace("/*JS*/", "\n".join([
    s("src/app.core.js"), s("src/app.home.js"), s("src/app.history.js"), s("src/app.drawer.js"),
]))
os.makedirs("dist", exist_ok=True)
open("dist/index.html", "w", encoding="utf-8").write(h)
if re.search(r"ATATT3[A-Za-z0-9_\-]{8,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}", h):
    raise SystemExit("token detectado no build")
print("dist/index.html", len(h), "bytes")
