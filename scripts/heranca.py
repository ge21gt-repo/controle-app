"""Relatório de cards herdados: quem segurou o card em cada sprint anterior.

Lê o retrato já coletado (issues, meta, changelog e comentários). Não chama o
Jira e não altera card nenhum. Sem changelog, o card entra mesmo assim e o
responsável da sprint fica em branco.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

SEM = "Sem justificativa registrada"


def _norm(name):
    return (name or "").strip().casefold()


def active_sprint(sprints, preferred=""):
    """Sprint atual pelo estado, ou pelo nome que o meta já escolheu. Sem id fixo."""
    sprints = [s for s in (sprints or []) if s.get("name")]
    if preferred:
        for s in sprints:
            if _norm(s.get("name")) == _norm(preferred):
                return s
    active = [s for s in sprints if s.get("state") == "active"]
    if active:
        return max(active, key=lambda s: (s.get("id") or 0, s.get("start") or ""))
    return None


def assignee_changes(changelog):
    """Mudanças de responsável, em ordem. O changelog de sprint não entra aqui."""
    out = []
    for entry in changelog or []:
        for item in entry.get("items") or []:
            field = (item.get("field") or "").strip().lower()
            fid = (item.get("fieldId") or "").strip().lower()
            if field != "assignee" and fid != "assignee":
                continue
            out.append({
                "t": entry.get("t") or "",
                "dt": lib.parse_dt(entry.get("t") or ""),
                "frm": lib.person(item.get("from") or "") or (item.get("from") or "").strip(),
                "to": lib.person(item.get("to") or "") or (item.get("to") or "").strip(),
            })
    out.sort(key=lambda ch: (ch["dt"] is None, ch["dt"] or ch["t"]))
    return out


def _at(changes, moment):
    """Responsável naquele instante. None se o changelog não conta a história."""
    if not changes or moment is None:
        return None
    who = changes[0]["frm"]
    seen = False
    for ch in changes:
        if ch["dt"] is None:
            continue
        if ch["dt"] <= moment:
            who = ch["to"]
            seen = True
        else:
            break
    if not seen and changes[0]["dt"] and changes[0]["dt"] > moment:
        return changes[0]["frm"]
    return who if seen or changes[0]["frm"] else who


def assignee_during(changes, start, end):
    """Quem estava com o card no fim da sprint, e quem passou por ela, em ordem.

    Sem nenhuma mudança de responsável, devolve ("", []) — o responsável atual
    não é copiado para o passado.
    """
    if not changes or not start or not end:
        return "", []
    start_dt = lib.parse_dt(start[:10] + "T00:00:00-03:00")
    end_dt = lib.parse_dt(end[:10] + "T23:59:59-03:00")
    if not start_dt or not end_dt:
        return "", []
    who_end = _at(changes, end_dt)
    holders = []

    def add(name):
        name = (name or "").strip()
        if name and (not holders or holders[-1] != name):
            holders.append(name)

    add(_at(changes, start_dt))
    for ch in changes:
        if ch["dt"] and start_dt < ch["dt"] <= end_dt:
            add(ch["to"])
    if who_end and who_end not in holders:
        holders.append(who_end)
    return (who_end or ""), holders


def first_sprint_day(changelog, fallback):
    """Dia em que o card entrou numa sprint, pelo changelog, senão o início da mais antiga."""
    days = []
    for entry in changelog or []:
        for item in entry.get("items") or []:
            field = (item.get("field") or "").strip().lower()
            fid = (item.get("fieldId") or "").strip().lower()
            if field not in lib.SPRINT_FIELD_NAMES and fid not in lib.SPRINT_FIELD_NAMES:
                continue
            if (item.get("to") or "").strip():
                day = lib.day_week(entry.get("t") or "")[0]
                if len(day) == 10:
                    days.append(day)
    if days:
        return min(days)
    return fallback or ""


def comments_in(comments, start, end):
    if not start or not end:
        return []
    out = []
    for c in comments or []:
        day = lib.day_week(c.get("t") or "")[0]
        if start <= day <= end and (c.get("text") or "").strip():
            out.append({
                "who": lib.person(c.get("who") or "") or (c.get("who") or "").strip(),
                "t": day,
                "text": c.get("text") or "",
            })
    out.sort(key=lambda c: c["t"])
    return out


def justificativa_texto(comments, campo=""):
    parts = []
    for c in comments or []:
        day = c.get("t") or ""
        if len(day) == 10:
            day = f"{day[8:10]}/{day[5:7]}/{day[:4]}"
        who = c.get("who") or "alguém"
        parts.append(f"{who} ({day}): {c.get('text') or ''}".strip())
    campo = (campo or "").strip()
    if parts and campo:
        return " · ".join(parts) + f" · Campo: {campo}"
    if parts:
        return " · ".join(parts)
    if campo:
        return campo
    return SEM


def earlier_sprints(card_names, sprints, active):
    """Sprints do card anteriores à sprint atual, pela data de início."""
    by = {_norm(s.get("name")): s for s in sprints or []}
    active_start = (active.get("start") or "")[:10]
    out = []
    seen = set()
    for name in card_names or []:
        if _norm(name) == _norm(active.get("name")):
            continue
        sp = by.get(_norm(name))
        if not sp:
            continue
        start = (sp.get("start") or "")[:10]
        if active_start and start and start >= active_start:
            continue
        key = _norm(sp.get("name"))
        if key in seen:
            continue
        seen.add(key)
        out.append(sp)
    out.sort(key=lambda s: ((s.get("start") or ""), s.get("id") or 0))
    return out


def field_text(value):
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return lib.redact(value, 400)
    if isinstance(value, dict):
        if value.get("value"):
            return lib.redact(str(value["value"]), 400)
        if value.get("name") and "content" not in value:
            return lib.redact(str(value["name"]), 400)
        return lib.redact(lib.adf_text(value), 400)
    if isinstance(value, list):
        bits = [field_text(v) for v in value]
        return lib.redact(" · ".join(b for b in bits if b), 400)
    return lib.redact(str(value), 400)


def card_campo(raw_issue, fields):
    if not raw_issue or not fields:
        return ""
    bag = raw_issue.get("fields") or {}
    bits = []
    for field in fields:
        text = field_text(bag.get(field.get("id")))
        if text:
            bits.append(f"{field.get('name')}: {text}" if len(fields) > 1 else text)
    return " · ".join(bits)


def build(cards, sprints, active_name, changelogs, comments, campos, today):
    active = active_sprint(sprints, active_name)
    empty = {
        "generatedAt": "",
        "today": today or "",
        "activeSprint": None,
        "counts": {"naSprint": 0, "herdados": 0, "abertos": 0},
        "cards": [],
    }
    if not active:
        return empty
    by_key = {}
    epics = {}
    for card in cards or []:
        key = card.get("k") or card.get("key") or ""
        if key:
            by_key[key] = card
        if card.get("t") == "Epic" and key:
            epics[key] = card.get("s") or ""
    in_sprint = []
    for card in cards or []:
        if card.get("t") == "Epic" or not card.get("k"):
            continue
        names = card.get("sps") or []
        if not any(_norm(n) == _norm(active.get("name")) for n in names):
            continue
        in_sprint.append(card)
    rows = []
    for card in in_sprint:
        past = earlier_sprints(card.get("sps") or [], sprints, active)
        if not past:
            continue
        changes = assignee_changes((changelogs or {}).get(card["k"]))
        campo = (campos or {}).get(card["k"]) or ""
        coms = (comments or {}).get(card["k"]) or []
        starts = [(s.get("start") or "")[:10] for s in past if s.get("start")]
        entered = first_sprint_day((changelogs or {}).get(card["k"]), min(starts) if starts else "")
        sprints_out = []
        for sp in past:
            who, durante = assignee_during(changes, sp.get("start") or "", sp.get("end") or sp.get("start") or "")
            notes = comments_in(coms, (sp.get("start") or "")[:10], (sp.get("end") or "")[:10])
            sprints_out.append({
                "id": sp.get("id"),
                "name": sp.get("name") or "",
                "start": (sp.get("start") or "")[:10],
                "end": (sp.get("end") or "")[:10],
                "who": who,
                "durante": durante,
                "comments": notes,
                "texto": justificativa_texto(notes, campo),
            })
        epic_key = card.get("ep") or ""
        rows.append({
            "k": card["k"],
            "s": card.get("s") or "",
            "st": card.get("st") or "",
            "cat": card.get("cat") or "",
            "a": lib.person(card.get("a") or "") or (card.get("a") or ""),
            "ep": epic_key,
            "epic": epics.get(epic_key) or "",
            "c": (card.get("c") or "")[:10],
            "entered": entered,
            "url": f"https://grupoge21.atlassian.net/browse/{card['k']}",
            "campo": campo,
            "sprints": sprints_out,
        })
    rows.sort(key=lambda r: r["k"])
    abertos = sum(1 for r in rows if r.get("cat") != "done")
    return {
        "generatedAt": "",
        "today": today or "",
        "activeSprint": {
            "id": active.get("id"),
            "name": active.get("name") or "",
            "state": active.get("state") or "",
            "start": (active.get("start") or "")[:10],
            "end": (active.get("end") or "")[:10],
        },
        "counts": {"naSprint": len(in_sprint), "herdados": len(rows), "abertos": abertos},
        "cards": rows,
    }


def _campos_from_raw(raw_issues, field_defs):
    by = {}
    if not field_defs:
        return by
    for issue in raw_issues or []:
        key = issue.get("key")
        if not key:
            continue
        text = card_campo(issue, field_defs)
        if text:
            by[key] = text
    return by


def main():
    os.chdir(lib.ROOT)
    cards = lib.load("data/issues.json", []) or []
    if cards and isinstance(cards, list) and isinstance(cards[0], dict) and cards[0].get("kind") and not cards[0].get("k"):
        print("issues.json não é lista de cards — herança não gerada")
        return 0
    meta = lib.load("data/meta.json", {}) or {}
    sprints = meta.get("sprints") or lib.load("data/raw_sprints.json", []) or []
    report = build(
        cards,
        sprints,
        meta.get("activeSprint") or "",
        lib.load("data/raw_jira_changelog.json", {}) or {},
        lib.load("data/raw_jira_comments.json", {}) or {},
        _campos_from_raw(
            lib.load("data/raw_jira.json", []) or [],
            lib.load("data/raw_justificativa_fields.json", []) or [],
        ),
        meta.get("today") or "",
    )
    generated, _label, today = lib.now_label()
    report["generatedAt"] = generated
    if not report.get("today"):
        report["today"] = today
    lib.dump("data/heranca.json", report)
    counts = report["counts"]
    print(
        "herdados", counts["herdados"],
        "de", counts["naSprint"],
        "na", (report.get("activeSprint") or {}).get("name") or "—",
        "abertos", counts["abertos"],
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
