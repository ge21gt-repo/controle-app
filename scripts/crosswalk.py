"""Liga card do Jira ao PR e aos commits do GitHub.

A chave vale no título, no corpo, no nome do branch e na mensagem do commit.
Quando o PR liga, o commit da ponta do branch (e o commit cujo assunto é o
título do PR, se for o único na hora) herda a mesma chave. Só entra chave que
existe no card (k ou orig).
"""
import os
import re
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

_MERGE = re.compile(r"pull request #(\d+) from [^/\s]+/(\S+)", re.I)
_PR_NUM = re.compile(r"(?:pull request #|\(#)(\d+)\)?", re.I)


def known_keys(cards):
    out = []
    for o in cards or []:
        if o.get("k"):
            out.append(o["k"])
        if o.get("orig"):
            out.append(o["orig"])
    return out


def _pr_number(event):
    parts = (event.get("id") or "").split(":")
    if len(parts) < 2:
        return None
    try:
        return int(parts[-2])
    except ValueError:
        return None


def _open_prs(events):
    return [e for e in events if e.get("kind") == "pr" and str(e.get("id") or "").endswith(":open")]


def _assign(event, keys):
    if not keys:
        return
    event["_keys"] = list(dict.fromkeys((event.get("_keys") or []) + list(keys)))


def relink(cards, events):
    """Preenche a chave dos eventos de GitHub e o campo gh dos cards. Muta os dois."""
    known = known_keys(cards)
    known_set = set(known)
    by_k = {o.get("k"): o for o in cards or [] if o.get("k")}
    by_orig = {}
    for o in cards or []:
        if o.get("orig"):
            by_orig.setdefault(o["orig"], []).append(o)

    prs = _open_prs(events)
    commits = [e for e in events if e.get("src") == "github" and e.get("kind") == "commit"]
    by_pr = {}
    for pr in prs:
        num = _pr_number(pr)
        if num is None:
            continue
        by_pr[(pr.get("repo") or "", num)] = pr
        _assign(pr, lib.find_keys(" ".join([pr.get("sum") or "", pr.get("detail") or ""]), known))

    for commit in commits:
        text = " ".join([commit.get("sum") or "", commit.get("detail") or ""])
        _assign(commit, lib.find_keys(text, known))
        parsed = _MERGE.search(commit.get("sum") or "")
        if not parsed:
            continue
        num, branch = int(parsed.group(1)), parsed.group(2)
        keys = lib.find_keys(branch, known) or lib.find_keys(commit.get("sum") or "", known)
        pr = by_pr.get((commit.get("repo") or "", num))
        if pr and keys:
            _assign(pr, keys)

    for commit in commits:
        if commit.get("_keys"):
            continue
        m = _PR_NUM.search(commit.get("sum") or "")
        if not m:
            continue
        pr = by_pr.get((commit.get("repo") or "", int(m.group(1))))
        if pr and pr.get("_keys"):
            _assign(commit, pr["_keys"])

    for pr in prs:
        keys = pr.get("_keys") or []
        subj = (pr.get("sum") or "").strip()
        if not keys or len(subj) < 8 or subj.lower().startswith("merge "):
            continue
        opened = lib.parse_dt(pr.get("t"))
        if not opened:
            continue
        same = [p for p in prs if p is not pr and p.get("repo") == pr.get("repo") and (p.get("sum") or "").strip() == subj and p.get("_keys")]
        if same:
            continue
        cands = []
        for commit in commits:
            if commit.get("repo") != pr.get("repo") or commit.get("_keys"):
                continue
            if (commit.get("sum") or "").strip() != subj or (commit.get("sum") or "").lower().startswith("merge "):
                continue
            when = lib.parse_dt(commit.get("t"))
            if when and opened - timedelta(hours=6) <= when <= opened + timedelta(hours=1):
                cands.append(commit)
        if len(cands) == 1:
            _assign(cands[0], keys)

    open_key = {}
    for pr in prs:
        keys = [k for k in pr.pop("_keys", []) if k in known_set]
        pr["key"] = keys[0] if keys else (pr.get("key") if pr.get("key") in known_set else "")
        if pr.get("id"):
            open_key[pr["id"][:-5]] = pr["key"]
    for commit in commits:
        keys = [k for k in commit.pop("_keys", []) if k in known_set]
        commit["key"] = keys[0] if keys else (commit.get("key") if commit.get("key") in known_set else "")
    for event in events:
        if event.get("src") != "github" or event.get("kind") not in ("pr", "commit", "issue"):
            continue
        if event.get("kind") == "pr" and event.get("id"):
            base = event["id"].rsplit(":", 1)[0]
            if base in open_key:
                event["key"] = open_key[base]
                continue
        if event.get("kind") == "issue":
            keys = lib.find_keys(" ".join([event.get("sum") or "", event.get("detail") or ""]), known)
            event["key"] = keys[0] if keys else (event.get("key") if event.get("key") in known_set else "")
        elif event.get("key") and event.get("key") not in known_set and event.get("kind") != "commit":
            event["key"] = ""

    _attach(cards, events, by_k, by_orig, known_set)
    return cards, events


def _cards_for(key, by_k, by_orig):
    if key in by_k:
        return [by_k[key]]
    return list(by_orig.get(key) or [])


def _merged_on(events):
    out = {}
    for event in events:
        if event.get("kind") == "pr" and str(event.get("id") or "").endswith(":merge"):
            out[(event.get("repo") or "", _pr_number(event))] = (event.get("t") or "")[:10]
    return out


def _attach(cards, events, by_k, by_orig, known_set):
    merged_on = _merged_on(events)
    grouped = {}
    for event in events:
        key = event.get("key") or ""
        if event.get("src") != "github" or key not in known_set:
            continue
        if event.get("kind") == "pr" and str(event.get("id") or "").endswith(":open"):
            bucket = grouped.setdefault(key, {"prs": [], "commits": []})
            bucket["prs"].append(event)
        elif event.get("kind") == "commit":
            bucket = grouped.setdefault(key, {"prs": [], "commits": []})
            bucket["commits"].append(event)

    for card in cards or []:
        keys = [k for k in (card.get("k"), card.get("orig")) if k]
        prs, commits = [], []
        seen_pr, seen_sha = set(), set()
        for key in keys:
            bucket = grouped.get(key) or {}
            for pr in bucket.get("prs") or []:
                num = _pr_number(pr)
                mark = (pr.get("repo") or "", num)
                if mark in seen_pr:
                    continue
                seen_pr.add(mark)
                prs.append(pr)
            for commit in bucket.get("commits") or []:
                sha = (commit.get("id") or "").rsplit(":", 1)[-1]
                mark = (commit.get("repo") or "", sha)
                if mark in seen_sha:
                    continue
                seen_sha.add(mark)
                commits.append(commit)
        prs.sort(key=lambda e: e.get("t") or "", reverse=True)
        commits.sort(key=lambda e: e.get("t") or "", reverse=True)
        _write_gh(card, prs[:20], commits[:12], merged_on)


def _issue_gh(card):
    g = card.get("gh")
    if not g or "/issues/" not in (g.get("url") or ""):
        return None
    kept = dict(g)
    kept["prs"] = [p for p in (g.get("prs") or []) if not p.get("repo")]
    kept["commits"] = []
    return kept


def _write_gh(card, prs, commits, merged_on):
    g = _issue_gh(card)
    direct = []
    for pr in prs:
        num = _pr_number(pr)
        direct.append({
            "n": num,
            "t": pr.get("sum") or "",
            "url": pr.get("url") or "",
            "merged": merged_on.get((pr.get("repo") or "", num), ""),
            "repo": pr.get("repo") or "",
        })
    # a data de merge fica no evento :merge, não no :open
    linked = []
    for commit in commits:
        sha = (commit.get("id") or "").rsplit(":", 1)[-1]
        linked.append({
            "sha": sha,
            "url": commit.get("url") or "",
            "m": commit.get("sum") or "",
            "repo": commit.get("repo") or "",
        })
    if not direct and not linked:
        if g:
            card["gh"] = g
        return
    if g is None:
        first = prs[0] if prs else None
        g = {
            "url": (first or {}).get("url") or (linked[0]["url"] if linked else ""),
            "num": _pr_number(first) if first else None,
            "state": "closed",
            "title": (first or {}).get("sum") or (linked[0]["m"] if linked else ""),
            "user": (first or {}).get("who") or "",
            "comments": 0,
            "updated": ((first or {}).get("t") or "")[:10],
            "closed": "",
            "repo": (first or {}).get("repo") or (linked[0]["repo"] if linked else ""),
            "prs": [],
            "commits": [],
        }
    g["prs"] = list(g.get("prs") or []) + direct
    g["commits"] = linked
    if direct and not g.get("repo"):
        g["repo"] = direct[0]["repo"]
    card["gh"] = g


def main():
    os.chdir(lib.ROOT)
    cards = lib.load("data/issues.json", []) or []
    history = lib.load("data/history.json", {}) or {}
    events = history.get("events") or []
    relink(cards, events)
    lib.dump("data/issues.json", cards)
    history["events"] = events
    lib.dump("data/history.json", history)
    by = {o.get("k"): o for o in cards}
    for key, nums in (("PI2-384", (419, 571)), ("PI2-252", (238, 147))):
        gh = (by.get(key) or {}).get("gh") or {}
        got = [(p.get("repo"), p.get("n")) for p in gh.get("prs") or []]
        shas = [c.get("sha") for c in gh.get("commits") or []]
        print(key, "prs", got)
        print(key, "commits", shas)
        for num in nums:
            assert any(p.get("n") == num for p in gh.get("prs") or []), (key, num, got)
    assert any(c.get("sha", "").startswith("e7138d4") for c in (by["PI2-384"].get("gh") or {}).get("commits") or [])
    print("ok", sum(1 for o in cards if o.get("gh")), "cards com GitHub")
    return 0


if __name__ == "__main__":
    sys.exit(main())
