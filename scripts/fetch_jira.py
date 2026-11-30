"""Baixa sprints, cards, changelog e comentários do board 351 (PI2).

Só leitura: nenhum card é alterado.

Uso: JIRA_EMAIL=... JIRA_TOKEN=... python scripts/fetch_jira.py
Gera (todos fora do git):
  data/raw_jira.json            cards
  data/raw_sprints.json         sprints do board
  data/raw_jira_changelog.json  só os campos que o histórico usa
  data/raw_jira_comments.json   trechos curtos de comentário
"""
import base64, os, re, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

BASE = os.environ.get("JIRA_BASE", "https://grupoge21.atlassian.net").rstrip("/")
BOARD = os.environ.get("JIRA_BOARD", "351")
EMAIL = os.environ.get("JIRA_EMAIL", "")
TOKEN = os.environ.get("JIRA_TOKEN", "")
FIELDS = ",".join([
    "summary", "status", "assignee", "issuetype", "priority", "updated", "created",
    "duedate", "parent", "labels", "description", "subtasks", "creator", "comment",
    "customfield_10020",
])
KEEP_FIELDS = lib.SPRINT_FIELD_NAMES | lib.EPIC_FIELD_NAMES | {"status", "assignee", "resolution"}


def headers():
    raw = base64.b64encode(f"{EMAIL}:{TOKEN}".encode()).decode()
    return {"Authorization": "Basic " + raw, "Accept": "application/json", "User-Agent": "painel-idesp"}


def get(path):
    return lib.request_json(BASE + path, headers())


def search(jql):
    out, tok = [], None
    while True:
        q = urllib.parse.urlencode({"jql": jql, "fields": FIELDS, "maxResults": 100})
        if tok:
            q += "&nextPageToken=" + urllib.parse.quote(tok)
        data = get("/rest/api/3/search/jql?" + q)
        out.extend(data.get("issues") or [])
        tok = data.get("nextPageToken")
        if not tok:
            return out


def sprints():
    out, start = [], 0
    while True:
        data = get(f"/rest/agile/1.0/board/{BOARD}/sprint?state=active,closed,future&startAt={start}&maxResults=50")
        if not data:
            raise SystemExit(f"board {BOARD} não encontrado ou sem permissão")
        vals = data.get("values") or []
        out.extend(vals)
        start += len(vals)
        if data.get("isLast", True) or not vals:
            return out


def slim_sprint(s):
    return {
        "id": s.get("id"),
        "name": s.get("name") or "",
        "state": s.get("state") or "",
        "start": (s.get("startDate") or "")[:10],
        "end": (s.get("completeDate") or s.get("endDate") or "")[:10],
        "goal": lib.redact(s.get("goal") or "", 240),
    }


def attach_sprints(issues, sps):
    """Se a busca não devolveu customfield_10020, marca a sprint por uma JQL leve."""
    if any((i.get("fields") or {}).get("customfield_10020") for i in issues):
        return
    by_key = {i["key"]: i for i in issues}
    for sp in sps:
        found = search(f"sprint = {sp['id']}")
        for i in found:
            card = by_key.get(i["key"])
            if not card:
                continue
            arr = card["fields"].setdefault("customfield_10020", [])
            if not any(x.get("id") == sp["id"] for x in arr if isinstance(x, dict)):
                arr.append({"id": sp["id"], "name": sp["name"], "state": sp["state"]})
        print("sprint", sp["name"], "cards", len(found))


def changelog(key):
    out, start = [], 0
    while True:
        data = get(f"/rest/api/3/issue/{urllib.parse.quote(key)}/changelog?startAt={start}&maxResults=100")
        vals = (data or {}).get("values") or []
        for h in vals:
            items = []
            for it in h.get("items") or []:
                field = (it.get("field") or "").strip()
                if field.lower() not in KEEP_FIELDS and (it.get("fieldId") or "") not in KEEP_FIELDS:
                    continue
                items.append({
                    "field": field,
                    "fieldId": it.get("fieldId") or "",
                    "from": lib.redact(it.get("fromString") or "", 120),
                    "to": lib.redact(it.get("toString") or "", 120),
                })
            if items:
                author = ((h.get("author") or {}).get("displayName")) or ""
                out.append({"id": str(h.get("id")), "who": author, "t": h.get("created") or "", "items": items})
        start += len(vals)
        total = (data or {}).get("total") or 0
        if not vals or start >= total:
            return out


def comments(key):
    out, start = [], 0
    while True:
        data = get(f"/rest/api/3/issue/{urllib.parse.quote(key)}/comment?startAt={start}&maxResults=100")
        vals = (data or {}).get("comments") or []
        for c in vals:
            text = lib.redact(lib.adf_text(c.get("body")), 400)
            if not text:
                continue
            who = ((c.get("author") or {}).get("displayName")) or ""
            out.append({"id": str(c.get("id")), "who": who, "t": c.get("created") or "", "text": text})
        start += len(vals)
        total = (data or {}).get("total") or 0
        if not vals or start >= total:
            return out


def discover_justificativa():
    """Campos cujo nome parece justificativa ou motivo. Uma chamada, sem gravar no card."""
    try:
        fields = get("/rest/api/3/field") or []
    except SystemExit as exc:
        print("campos de justificativa indisponíveis:", exc)
        return []
    if not isinstance(fields, list):
        return []
    found = []
    for field in fields:
        name = field.get("name") or ""
        if re.search(r"justific|motivo", name, re.I) and field.get("id"):
            found.append({"id": field["id"], "name": name})
    return found


def main():
    if not EMAIL or not TOKEN:
        print("JIRA_EMAIL e JIRA_TOKEN ausentes — coleta do Jira ignorada")
        return 0
    os.chdir(lib.ROOT)
    global FIELDS
    just_fields = discover_justificativa()
    if just_fields:
        FIELDS = FIELDS + "," + ",".join(f["id"] for f in just_fields)
        lib.dump("data/raw_justificativa_fields.json", just_fields)
        print("campos de justificativa", ", ".join(f["name"] for f in just_fields))
    sps = [slim_sprint(s) for s in sprints()]
    issues = search("project = PI2 ORDER BY key ASC")
    attach_sprints(issues, sps)
    print(len(issues), "cards;", len(sps), "sprints")
    logs, coms = {}, {}
    keys = [i["key"] for i in issues]

    def one(key):
        return key, changelog(key), comments(key)

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(one, k) for k in keys]
        done = 0
        for fut in as_completed(futures):
            key, ch, cm = fut.result()
            if ch:
                logs[key] = ch
            if cm:
                coms[key] = cm
            done += 1
            if done % 50 == 0:
                print("histórico", done, "/", len(keys))
    lib.dump("data/raw_jira.json", issues)
    lib.dump("data/raw_sprints.json", sps)
    lib.dump("data/raw_jira_changelog.json", logs)
    lib.dump("data/raw_jira_comments.json", coms)
    print("changelog", len(logs), "cards com comentário", len(coms))
    return 0


if __name__ == "__main__":
    sys.exit(main())
