"""Monta dist/index.html (arquivo único) a partir de src/ + data/."""
import json, os, shutil, sys
sys.path.insert(0, "scripts")
import lib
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
lib.assert_public(h, "dist/index.html")
open("dist/index.html", "w", encoding="utf-8").write(h)
logo = os.path.join("src", "assets", "ge21gt.png")
if not os.path.exists(logo):
    raise SystemExit("falta src/assets/ge21gt.png")
os.makedirs(os.path.join("dist", "assets"), exist_ok=True)
shutil.copyfile(logo, os.path.join("dist", "assets", "ge21gt.png"))
print("dist/index.html", len(h), "bytes")
