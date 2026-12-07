"""Monta dist/index.html (arquivo único) a partir de src/ + data/."""
import json, os, shutil, sys
sys.path.insert(0, "scripts")
import lib
s = lambda p: open(p, encoding="utf-8").read()

def embed(path, fallback):
    """JSON embutido no HTML. Arquivo ausente usa o fallback e não quebra o build."""
    if not os.path.exists(path):
        raw = fallback
    else:
        raw = json.dumps(json.load(open(path, encoding="utf-8")), ensure_ascii=False)
    return raw.replace("</", "<\\/")


def main():
    h = s("src/index.template.html").replace("/*CSS*/", s("src/style.css"))
    h = h.replace("/*DATA*/", "".join([
        "window.DATA=" + embed("data/issues.json", "[]") + ";",
        "window.COMMITS=" + embed("data/commits.json", "{}") + ";",
        "window.HISTORY=" + embed("data/history.json", '{"events":[]}') + ";",
        "window.META=" + embed("data/meta.json", "{}") + ";",
        "window.PLANILHA=" + embed("data/planilha_jira.json", '{"rows":[]}') + ";",
        "window.HERANCA=" + embed("data/heranca.json", '{"cards":[],"missing":true}') + ";",
    ]))
    h = h.replace("/*JS*/", "\n".join([
        s("src/app.core.js"), s("src/app.home.js"), s("src/app.history.js"), s("src/app.heranca.js"), s("src/app.drawer.js"),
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
    build_performance()


def build_performance():
    """Página /performance.html (relatório semanal) e os JSON de data/performance/."""
    tpl = "src/performance.template.html"
    if not os.path.exists(tpl):
        return
    h = s(tpl).replace("/*CSS*/", s("src/style.css")).replace("/*PCSS*/", s("src/performance.css")).replace("/*PJS*/", s("src/performance.js"))
    lib.assert_public(h, "dist/performance.html")
    open("dist/performance.html", "w", encoding="utf-8").write(h)
    src, dst = os.path.join("data", "performance"), os.path.join("dist", "data", "performance")
    if os.path.isdir(src):
        os.makedirs(dst, exist_ok=True)
        for f in sorted(os.listdir(src)):
            if f.endswith(".json"):
                raw = s(os.path.join(src, f))
                lib.assert_public(raw, f)
                open(os.path.join(dst, f), "w", encoding="utf-8").write(raw)
    print("dist/performance.html", len(h), "bytes")


if __name__ == "__main__":
    main()
