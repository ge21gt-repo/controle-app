"""Baixa commits, PRs, issues, deploys e releases dos repositórios do projeto.

Uso: GH_READ_TOKEN=... python scripts/fetch_github.py
     (GITHUB_TOKEN também é aceito)

O token precisa ler os repositórios privados da org ge21gt-repo
(Contents, Pull requests, Issues, Actions, Metadata). O GITHUB_TOKEN
automático de um workflow só enxerga este repositório.

Gera data/raw_github.json (fora do git), data/commits.json e os
data/raw_github_issues.json / raw_github_prs.json que o transform.py usa.
"""
import os, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

TOKEN = os.environ.get("GH_READ_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""


def headers():
    return {
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "painel-idesp",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def get(path):
    try:
        return lib.request_json("https://api.github.com" + path, headers())
    except SystemExit as e:
        # repositório criado e ainda sem commit
        if "HTTP 409" in str(e):
            return None
        raise


def pages(path, cap=4, key=None):
    out = []
    for page in range(1, cap + 1):
        sep = "&" if "?" in path else "?"
        data = get(f"{path}{sep}per_page=100&page={page}")
        if data is None:
            return None
        batch = data.get(key) if key and isinstance(data, dict) else data
        if not isinstance(batch, list):
            break
        out.extend(batch)
        if len(batch) < 100:
            break
    return out


def tracked_branches(repo, meta):
    names = {meta.get("default_branch") or "main"}
    listed = pages(f"/repos/{repo}/branches?", cap=2) or []
    have = {b.get("name") for b in listed}
    for name in lib.TRACK_BRANCHES:
        if name in have:
            names.add(name)
    # homologação e desenvolvimento primeiro: o mesmo commit fica com o branch de publicação
    order = [b for b in ("homologacao", "staging", "main", "master", "production", "prod", "development", "develop", "dev") if b in names]
    for name in names:
        if name not in order:
            order.append(name)
    return order


def commits_of(repo):
    meta = get(f"/repos/{repo}")
    if not meta:
        return None
    found = {}
    for branch in tracked_branches(repo, meta):
        q = urllib.parse.urlencode({"sha": branch, "since": lib.SINCE})
        batch = pages(f"/repos/{repo}/commits?{q}", cap=4)
        if batch is None:
            continue
        for c in batch:
            sha = c.get("sha") or ""
            if not sha or sha in found:
                continue
            commit = c.get("commit") or {}
            author = commit.get("author") or {}
            login = ((c.get("author") or {}) or {}).get("login") or ""
            found[sha] = {
                "sha": sha[:7],
                "shaFull": sha,
                "who": author.get("name") or "",
                "login": login,
                "date": author.get("date") or (commit.get("committer") or {}).get("date") or "",
                "message": lib.redact((commit.get("message") or "").split("\n", 1)[0], 140),
                "url": c.get("html_url") or "",
                "branch": branch,
            }
    return list(found.values())


def pulls_of(repo):
    batch = pages(f"/repos/{repo}/pulls?state=all&sort=updated&direction=desc", cap=3)
    if batch is None:
        return []
    out = []
    for p in batch:
        out.append({
            "number": p.get("number"),
            "title": lib.redact(p.get("title") or "", 140),
            "user": ((p.get("user") or {}).get("login")) or "",
            "state": p.get("state") or "",
            "created": p.get("created_at") or "",
            "merged": p.get("merged_at") or "",
            "closed": p.get("closed_at") or "",
            "url": p.get("html_url") or "",
            "base": ((p.get("base") or {}).get("ref")) or "",
            "head": ((p.get("head") or {}).get("ref")) or "",
            "headSha": ((p.get("head") or {}).get("sha")) or "",
            "body": lib.redact(p.get("body") or "", 400),
        })
    return out


def issues_of(repo):
    q = urllib.parse.urlencode({"state": "all", "since": lib.SINCE, "sort": "updated", "direction": "desc"})
    batch = pages(f"/repos/{repo}/issues?{q}", cap=3)
    if batch is None:
        return []
    out = []
    for i in batch:
        if "pull_request" in i:
            continue
        out.append({
            "number": i.get("number"),
            "title": lib.redact(i.get("title") or "", 140),
            "user": ((i.get("user") or {}).get("login")) or "",
            "state": i.get("state") or "",
            "created": i.get("created_at") or "",
            "closed": i.get("closed_at") or "",
            "updated": i.get("updated_at") or "",
            "comments": i.get("comments") or 0,
            "url": i.get("html_url") or "",
        })
    return out


def runs_of(repo):
    q = urllib.parse.urlencode({"status": "success", "created": f">={lib.SINCE[:10]}", "exclude_pull_requests": "true"})
    batch = pages(f"/repos/{repo}/actions/runs?{q}", cap=4, key="workflow_runs")
    if batch is None:
        return []
    out = []
    for r in batch:
        name, path, branch = r.get("name") or "", r.get("path") or "", r.get("head_branch") or ""
        env = lib.deploy_env(name, path, branch)
        if not env:
            continue
        out.append({
            "id": r.get("id"),
            "name": lib.redact(name, 80),
            "path": path,
            "branch": branch,
            "env": env,
            "actor": ((r.get("actor") or {}).get("login")) or "",
            "created": r.get("run_started_at") or r.get("created_at") or "",
            "url": r.get("html_url") or "",
            "sha": (r.get("head_sha") or "")[:7],
        })
    return out


def releases_of(repo):
    batch = pages(f"/repos/{repo}/releases?", cap=1)
    if batch is None:
        return []
    out = []
    for r in batch:
        if r.get("draft"):
            continue
        out.append({
            "tag": r.get("tag_name") or "",
            "name": lib.redact(r.get("name") or r.get("tag_name") or "", 80),
            "author": ((r.get("author") or {}).get("login")) or "",
            "published": r.get("published_at") or "",
            "url": r.get("html_url") or "",
        })
    return out


def legacy(repos):
    """Arquivos que transform.py e o drawer já consomem."""
    issues, prs, commits = [], [], {}
    for name, info in repos.items():
        for i in info["issues"]:
            issues.append({
                "number": i["number"], "title": i["title"], "state": i["state"], "html_url": i["url"],
                "repository": name, "user": i["user"], "comments": i.get("comments") or 0,
                "updated_at": i.get("updated") or i.get("created") or "", "closed_at": i.get("closed") or None,
                "is_pull_request": False,
            })
        for p in info["prs"]:
            issues.append({
                "number": p["number"], "title": p["title"], "state": p["state"], "html_url": p["url"],
                "repository": name, "user": p["user"], "comments": 0,
                "updated_at": p.get("merged") or p.get("closed") or p.get("created") or "",
                "closed_at": p.get("closed") or None, "is_pull_request": True,
            })
            if name.endswith("/treinamento"):
                prs.append({"number": p["number"], "title": p["title"], "html_url": p["url"], "merged_at": p.get("merged") or None})
        ordered = sorted(info["commits"], key=lambda c: c.get("date") or "", reverse=True)
        commits[name] = [
            {"sha": c["sha"], "who": lib.person(c.get("login"), c.get("who")), "d": (c.get("date") or "")[:10],
             "m": c.get("message") or "", "url": c.get("url") or ""}
            for c in ordered[:6]
        ]
    lib.dump("data/raw_github_issues.json", issues)
    lib.dump("data/raw_github_prs.json", prs)
    lib.dump("data/commits.json", commits)


def main():
    if not TOKEN:
        print("GH_READ_TOKEN ausente — coleta do GitHub ignorada")
        return 0
    os.chdir(lib.ROOT)
    repos, missing = {}, []
    for name, plat in lib.REPOS:
        try:
            commits = commits_of(name)
        except SystemExit as e:
            print("erro em", name, e)
            missing.append(name)
            continue
        if commits is None:
            print("sem acesso a", name)
            missing.append(name)
            continue
        info = {
            "plat": plat,
            "commits": commits,
            "prs": pulls_of(name),
            "issues": issues_of(name),
            "runs": runs_of(name),
            "releases": releases_of(name),
        }
        repos[name] = info
        print(f"{name}: {len(commits)} commits, {len(info['prs'])} prs, {len(info['issues'])} issues, {len(info['runs'])} deploys")
    fetched = lib.now_label()[0]
    lib.dump("data/raw_github.json", {"fetchedAt": fetched, "repos": repos, "missing": missing})
    legacy(repos)
    print("ok", len(repos), "repositórios;", len(missing), "sem acesso")
    return 0


if __name__ == "__main__":
    sys.exit(main())
