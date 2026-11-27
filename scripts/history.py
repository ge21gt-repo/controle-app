"""Monta data/history.json, data/meta.json e o retrato diário em data/snapshots/.

Pode rodar sem token: preserva o que já foi coletado e, na ausência de
changelog, registra o retrato atual dos cards como ponto de partida.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import crosswalk

FALLBACK_SPRINTS = [
    {"id": None, "name": "Quadro Sprint 7", "state": "closed", "start": "", "end": "2026-11-24", "goal": ""},
    {"id": None, "name": "Quadro Sprint 8", "state": "active", "start": "2026-11-25", "end": "", "goal": ""},
]


def event(src, kind, when, who, **extra):
    day, week = lib.day_week(when)
    if not day:
        return None
    item = {
        "id": extra.pop("id"),
        "t": when,
        "day": day,
        "week": week,
        "src": src,
        "kind": kind,
        "who": lib.person(who) or who or "sem responsável",
        "key": extra.pop("key", "") or "",
        "sum": lib.redact(extra.pop("sum", ""), 140),
        "plat": extra.pop("plat", "") or "",
        "epic": extra.pop("epic", "") or "",
        "sps": extra.pop("sps", []) or [],
        "frm": lib.redact(extra.pop("frm", ""), 80),
        "to": lib.redact(extra.pop("to", ""), 80),
        "url": extra.pop("url", "") or "",
        "repo": extra.pop("repo", "") or "",
        "env": extra.pop("env", "") or "",
        "how": extra.pop("how", "") or "",
        "detail": lib.redact(extra.pop("detail", ""), 160),
        "approx": bool(extra.pop("approx", False)),
    }
    return item


def card_meta(issues):
    by = {}
    for o in issues or []:
        by[o.get("k") or o.get("key")] = o
    return by


def sprint_names(fields):
    arr = (fields or {}).get("customfield_10020") or []
    if isinstance(arr, dict):
        arr = [arr]
    names = []
    for s in arr:
        if isinstance(s, dict) and s.get("name"):
            names.append(s["name"])
    return names


def jira_from_changelog(issues, changelogs, comments):
    by = {i["key"]: i for i in issues}
    out = []
    for key, issue in by.items():
        f = issue.get("fields") or {}
        summary = f.get("summary") or ""
        sps = sprint_names(f)
        creator = ((f.get("creator") or {}).get("displayName")) or ""
        base = dict(key=key, sum=summary, sps=sps, url=f"https://grupoge21.atlassian.net/browse/{key}")
        created = event("jira", "criado", f.get("created") or "", creator, id=f"jira:{key}:criado", **base)
        if created:
            out.append(created)
        for h in changelogs.get(key) or []:
            for it in h.get("items") or []:
                field = (it.get("field") or "").strip().lower()
                fid = (it.get("fieldId") or "").lower()
                if field == "status":
                    kind = "status"
                elif field == "assignee":
                    kind = "assignee"
                elif field in lib.SPRINT_FIELD_NAMES or fid in lib.SPRINT_FIELD_NAMES:
                    kind = "sprint"
                elif field in lib.EPIC_FIELD_NAMES or fid in lib.EPIC_FIELD_NAMES:
                    kind = "epico"
                elif field == "resolution":
                    kind = "status"
                else:
                    continue
                item = event(
                    "jira", kind, h.get("t") or "", h.get("who") or "",
                    id=f"jira:{key}:{h.get('id')}:{field}",
                    frm=it.get("from") or "", to=it.get("to") or "", **base,
                )
                if item:
                    out.append(item)
        for c in comments.get(key) or []:
            item = event(
                "jira", "comment", c.get("t") or "", c.get("who") or "",
                id=f"jira:{key}:comment:{c.get('id')}", detail=c.get("text") or "", **base,
            )
            if item:
                out.append(item)
    return out


def jira_from_retrato(cards, when):
    """Ponto de partida quando o changelog ainda não foi baixado."""
    out = []
    for o in cards:
        if o.get("t") == "Epic":
            continue
        base = dict(
            key=o.get("k") or "", sum=o.get("s") or "", plat=o.get("p") or "",
            epic=o.get("ep") or "", sps=o.get("sps") or (["Quadro Sprint 7"] if o.get("s7") else []),
            url=f"https://grupoge21.atlassian.net/browse/{o.get('k')}", approx=True,
        )
        who = o.get("a") or ""
        created = event("jira", "criado", (o.get("c") or "") + "T12:00:00-03:00", who, id=f"jira:{o.get('k')}:criado", **base)
        if created:
            created["detail"] = "responsável no retrato; o autor real entra com o changelog"
            out.append(created)
        if o.get("u") and o.get("u") != o.get("c"):
            updated = event(
                "jira", "atualizado", o["u"] + "T12:00:00-03:00", who,
                id=f"jira:{o.get('k')}:retrato", to=o.get("st") or "", **base,
            )
            if updated:
                updated["detail"] = "status neste retrato"
                out.append(updated)
    return out


def annotate_cards(events, cards):
    by = card_meta(cards)
    for e in events:
        card = by.get(e.get("key"))
        if not card:
            continue
        e["plat"] = e["plat"] or card.get("p") or ""
        e["epic"] = e["epic"] or card.get("ep") or ""
        e["sum"] = e["sum"] or card.get("s") or ""
        if not e["sps"]:
            e["sps"] = card.get("sps") or (["Quadro Sprint 7"] if card.get("s7") else [])
    return events


def github_events(repos, known=None):
    import re
    pr_keys, sha_keys = {}, {}
    for name, info in (repos or {}).items():
        if info.get("error"):
            continue
        for p in info.get("prs") or []:
            text = " ".join([p.get("title") or "", p.get("body") or "", p.get("head") or ""])
            keys = lib.find_keys(text, known)
            if not keys:
                continue
            pr_keys[(name, p.get("number"))] = keys
            sha = (p.get("headSha") or "").lower()
            if sha:
                sha_keys[(name, sha[:7])] = keys

    def commit_keys(name, commit):
        text = " ".join([commit.get("message") or "", commit.get("branch") or ""])
        keys = lib.find_keys(text, known)
        sha = (commit.get("sha") or commit.get("shaFull") or "").lower()[:7]
        if sha and (name, sha) in sha_keys:
            keys = list(dict.fromkeys(keys + sha_keys[(name, sha)]))
        msg = commit.get("message") or ""
        m = re.search(r"pull request #(\d+)", msg, re.I) or re.search(r"\(#(\d+)\)", msg)
        if m:
            keys = list(dict.fromkeys(keys + pr_keys.get((name, int(m.group(1))), [])))
        return keys[0] if keys else ""

    out = []
    for name, info in (repos or {}).items():
        if info.get("error"):
            continue
        plat = info.get("plat") or lib.REPO_PLAT.get(name, "")
        for c in info.get("commits") or []:
            text = c.get("message") or ""
            item = event(
                "github", "commit", c.get("date") or "", lib.person(c.get("login"), c.get("who")),
                id=f"gh:commit:{name}:{c.get('sha')}", key=commit_keys(name, c), sum=text, plat=plat,
                repo=name, url=c.get("url") or "", detail=text,
            )
            if item:
                out.append(item)
        for p in info.get("prs") or []:
            who = lib.person(p.get("user"))
            title = p.get("title") or ""
            text = " ".join([title, p.get("body") or "", p.get("head") or ""])
            key = lib.first_key(text, known)
            base = dict(key=key, sum=title, plat=plat, repo=name, url=p.get("url") or "", detail=title)
            opened = event("github", "pr", p.get("created") or "", who, id=f"gh:pr:{name}:{p.get('number')}:open", how="abriu", **base)
            if opened:
                out.append(opened)
            if p.get("merged"):
                merged = event("github", "pr", p["merged"], who, id=f"gh:pr:{name}:{p.get('number')}:merge", how="fez merge", **base)
                if merged:
                    out.append(merged)
            elif p.get("closed"):
                closed = event("github", "pr", p["closed"], who, id=f"gh:pr:{name}:{p.get('number')}:close", how="fechou", **base)
                if closed:
                    out.append(closed)
        for i in info.get("issues") or []:
            who = lib.person(i.get("user"))
            title = i.get("title") or ""
            base = dict(key=lib.first_key(title, known), sum=title, plat=plat, repo=name, url=i.get("url") or "", detail=title)
            opened = event("github", "issue", i.get("created") or "", who, id=f"gh:issue:{name}:{i.get('number')}:open", how="abriu", **base)
            if opened:
                out.append(opened)
            if i.get("closed"):
                closed = event("github", "issue", i["closed"], who, id=f"gh:issue:{name}:{i.get('number')}:close", how="fechou", **base)
                if closed:
                    out.append(closed)
        for r in info.get("runs") or []:
            env = r.get("env") or lib.deploy_env(r.get("name"), r.get("path"), r.get("branch"))
            if not env:
                continue
            item = event(
                "deploy", "deploy", r.get("created") or "", lib.person(r.get("actor")),
                id=f"gh:run:{name}:{r.get('id')}", plat=plat, repo=name, env=env,
                url=r.get("url") or "", sum=r.get("name") or "", detail=r.get("branch") or "",
            )
            if item:
                out.append(item)
        for rel in info.get("releases") or []:
            item = event(
                "deploy", "release", rel.get("published") or "", lib.person(rel.get("author")),
                id=f"gh:release:{name}:{rel.get('tag')}", plat=plat, repo=name,
                url=rel.get("url") or "", sum=rel.get("name") or rel.get("tag") or "",
                detail=rel.get("tag") or "",
            )
            if item:
                out.append(item)
    return out


def page_events(changes):
    out = []
    for c in changes or []:
        item = event(
            "pagina", "pagina", c.get("t") or "", "Página pública",
            id=f"pagina:{c.get('url')}:{c.get('hash')}", plat=c.get("plat") or "",
            env=c.get("env") or "", url=c.get("url") or "",
            detail="o HTML público mudou desde a leitura anterior",
        )
        if item:
            out.append(item)
    return out


def windows(events, sprints):
    for e in events:
        names = []
        for sp in sprints:
            if lib.sprint_window(e.get("day"), sp) and sp.get("name") not in names:
                names.append(sp["name"])
        e["sw"] = names
    return events


def dedupe(events):
    seen, out = set(), []
    for e in events:
        if not e or e["id"] in seen:
            continue
        seen.add(e["id"])
        out.append(e)
    out.sort(key=lambda e: e.get("t") or "", reverse=True)
    return out


def _sprint_rank(s):
    return (s.get("id") or 0, s.get("start") or "", s.get("name") or "")


def choose_sprints(raw):
    """Sprint atual: a ativa, ou a mais nova que ainda não fechou.

    O Jira deixa a próxima sprint como 'future' até alguém clicar em iniciar.
    O painel trata essa sprint como a atual, para a Sprint 8 não sumir no dia
    em que começa.
    """
    if not raw:
        return FALLBACK_SPRINTS, "Quadro Sprint 8", False
    active = [s for s in raw if s.get("state") == "active"]
    if active:
        chosen = max(active, key=_sprint_rank)
    else:
        open_ = [s for s in raw if s.get("state") != "closed"]
        chosen = max(open_ or raw, key=_sprint_rank)
    return raw, chosen.get("name") or "Quadro Sprint 8", True


def merge(prev, fresh_jira, fresh_github, fresh_pages, github_repos_fetched):
    prev = prev or []
    if fresh_jira is not None:
        kept = [e for e in prev if e.get("src") != "jira"]
        jira = fresh_jira
    else:
        kept = prev
        jira = []
    if github_repos_fetched is not None:
        gone = set(github_repos_fetched)
        kept = [e for e in kept if e.get("repo") not in gone]
        # eventos de github/deploy sem repo (não deve ocorrer) permanecem
        github = fresh_github or []
    else:
        github = []
    pages = fresh_pages or []
    page_ids = {e["id"] for e in pages}
    kept = [e for e in kept if e["id"] not in page_ids]
    return dedupe(kept + jira + github + pages)


def write_snapshot(day, cards, note):
    path = os.path.join("data", "snapshots", day + ".json")
    if note == "baseline" and os.path.exists(path):
        return
    slim = [
        {"k": o.get("k"), "st": o.get("st"), "a": o.get("a") or "", "p": o.get("p"),
         "ep": o.get("ep"), "sps": o.get("sps") or (["Quadro Sprint 7"] if o.get("s7") else [])}
        for o in cards if o.get("t") != "Epic"
    ]
    lib.dump(path, {"date": day, "note": note, "issues": slim})


def build(cards, raw_issues, sprints_raw, changelogs, comments, github_docs, page_changes, prev_events):
    sprints, active, from_jira = choose_sprints(sprints_raw)
    fresh_jira = None
    if changelogs is not None and raw_issues is not None:
        fresh_jira = annotate_cards(jira_from_changelog(raw_issues, changelogs, comments or {}), cards)
    elif not any(e.get("src") == "jira" for e in prev_events):
        fresh_jira = jira_from_retrato(cards, "")
    repos, fetched = {}, None
    for doc in github_docs:
        if not doc:
            continue
        fetched = fetched or []
        for name, info in (doc.get("repos") or {}).items():
            if info.get("error"):
                continue
            fetched.append(name)
            base = repos.setdefault(name, {"plat": info.get("plat") or lib.REPO_PLAT.get(name, ""),
                                            "commits": [], "prs": [], "issues": [], "runs": [], "releases": []})
            for part in ("commits", "prs", "issues", "runs", "releases"):
                base[part].extend(info.get(part) or [])
    fresh_github = github_events(repos, crosswalk.known_keys(cards)) if fetched is not None else None
    if fresh_github is not None:
        fresh_github = annotate_cards(fresh_github, cards)
    fresh_pages = page_events(page_changes) if page_changes is not None else None
    events = merge(prev_events, fresh_jira, fresh_github, fresh_pages, fetched)
    windows(events, sprints)
    return events, sprints, active, from_jira


def main():
    os.chdir(lib.ROOT)
    cards = lib.load("data/issues.json", []) or []
    prev = lib.load("data/history.json", {}) or {}
    raw_issues = lib.load("data/raw_jira.json")
    changelogs = lib.load("data/raw_jira_changelog.json") if raw_issues is not None else None
    comments = lib.load("data/raw_jira_comments.json", {}) if changelogs is not None else None
    sprints_raw = lib.load("data/raw_sprints.json")
    github_docs = []
    if os.path.exists("data/raw_github.json"):
        github_docs.append(lib.load("data/raw_github.json"))
    for extra in sys.argv[1:]:
        if os.path.exists(extra):
            github_docs.append(lib.load(extra))
    page_changes = lib.load("data/raw_pages_changes.json", []) if os.path.exists("data/pages.json") else None
    events, sprints, active, from_jira = build(
        cards, raw_issues, sprints_raw, changelogs, comments, github_docs, page_changes, prev.get("events") or [],
    )
    events, cards = crosswalk.relink(cards, events)
    events = annotate_cards(events, cards)
    # Proteção: nenhum evento sem "src" pode derrubar a coleta diária.
    events = [e for e in events if isinstance(e, dict)]
    sem_src = [e for e in events if not e.get("src")]
    for e in sem_src:
        e["src"] = "github" if e.get("repo") else "jira"
    if sem_src:
        print("eventos sem src corrigidos:", len(sem_src), file=sys.stderr)
    lib.dump("data/issues.json", cards)
    generated, label, today = lib.now_label()
    # O retrato de 06/11 continua datado assim enquanto o Jira não for recolhido.
    if not from_jira and not any(e.get("src") == "github" for e in events):
        label, today = "06/11/2026, 14h", "2026-11-06"
    warnings = []
    if not from_jira:
        warnings.append("Jira ainda é o retrato de 06/11/2026. A coleta diária preenche o changelog quando JIRA_EMAIL e JIRA_TOKEN estiverem nos segredos do repositório.")
    missing = []
    for doc in github_docs:
        missing.extend(doc.get("missing") or [])
    if not github_docs:
        warnings.append("GitHub ainda não foi coletado. Falta o segredo GH_READ_TOKEN.")
    elif missing:
        warnings.append("Sem leitura de " + str(len(missing)) + " repositórios. O token precisa enxergar os repositórios privados da org.")
    meta = {
        "generatedAt": generated,
        "label": label if from_jira or github_docs else "06/11/2026, 14h",
        "today": today if from_jira else "2026-11-06",
        "jira": from_jira,
        "github": bool(github_docs),
        "activeSprint": active,
        "sprints": sprints,
        "warnings": warnings,
        "missingRepos": missing,
        "counts": {
            "events": len(events),
            "jira": sum(1 for e in events if e.get("src") == "jira"),
            "github": sum(1 for e in events if e.get("src") == "github"),
            "deploy": sum(1 for e in events if e.get("src") in ("deploy", "pagina")),
        },
    }
    if not from_jira:
        meta["label"] = "06/11/2026, 14h"
        meta["today"] = "2026-11-06"
    else:
        meta["label"] = label
        meta["today"] = today
    lib.dump("data/history.json", {"generatedAt": meta["generatedAt"], "events": events})
    lib.dump("data/meta.json", meta)
    write_snapshot("2026-11-06", cards, "baseline")
    if from_jira:
        write_snapshot(today, cards, "jira")
    print("eventos", len(events), "sprint ativa", active, "jira", from_jira)
    return 0


if __name__ == "__main__":
    sys.exit(main())
