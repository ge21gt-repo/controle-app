"""Observa as páginas públicas da plataforma e registra quando o HTML muda.

Não autentica em lugar nenhum. A primeira leitura só cria a linha de base
(data/pages.json); a mudança de hash vira evento na coleta seguinte.
"""
import hashlib, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib


def look(url):
    try:
        body, status, _ = lib.request_json(url, {"User-Agent": "painel-idesp"}, timeout=25, raw=True)
    except SystemExit:
        return {"status": 0, "hash": "", "bytes": 0}
    if status != 200 or not body:
        return {"status": status, "hash": "", "bytes": len(body or b"")}
    sample = body[:200_000]
    digest = hashlib.sha256(sample).hexdigest()[:16]
    return {"status": status, "hash": digest, "bytes": len(body)}


def main():
    os.chdir(lib.ROOT)
    prev = lib.load("data/pages.json", {}) or {}
    prev_pages = prev.get("pages") or {}
    checked = lib.now_label()[0]
    pages, changes = {}, []
    for plat, env, url in lib.PAGES:
        seen = look(url)
        seen.update({"plat": plat, "env": env, "url": url, "checkedAt": checked})
        old = prev_pages.get(url) or {}
        if old.get("hash") and seen.get("hash") and old["hash"] != seen["hash"]:
            changes.append({
                "url": url, "plat": plat, "env": env, "t": checked,
                "hash": seen["hash"], "before": old["hash"],
            })
        pages[url] = seen
        print(url, seen["status"], seen["hash"] or "-")
    lib.dump("data/pages.json", {"checkedAt": checked, "pages": pages})
    lib.dump("data/raw_pages_changes.json", changes)
    print("páginas", len(pages), "mudanças", len(changes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
