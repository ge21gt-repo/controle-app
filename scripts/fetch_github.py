"""Baixa issues/PRs da org ge21gt-repo e commits recentes dos repositórios do projeto.
Uso: GITHUB_TOKEN=... python scripts/fetch_github.py   (token fine-grained, só leitura)"""
import os,json,urllib.request,urllib.parse
T=os.environ["GITHUB_TOKEN"]; ORG=os.environ.get("GITHUB_ORG","ge21gt-repo")
H={"Authorization":f"Bearer {T}","Accept":"application/vnd.github+json"}
def g(u): return json.load(urllib.request.urlopen(urllib.request.Request("https://api.github.com"+u,headers=H)))
def search(q):
    out=[];p=1
    while True:
        d=g("/search/issues?per_page=100&sort=updated&page=%d&q=%s"%(p,urllib.parse.quote(q)))
        for x in d["items"]:
            out.append({"number":x["number"],"title":x["title"],"state":x["state"],"html_url":x["html_url"],
              "repository":x["repository_url"].split("repos/")[1],"user":x["user"]["login"],"comments":x["comments"],
              "updated_at":x["updated_at"],"closed_at":x.get("closed_at"),"is_pull_request":"pull_request" in x})
        if len(d["items"])<100 or p>=10: break
        p+=1
    return out
json.dump(search(f"org:{ORG} is:issue")+search(f"org:{ORG} is:pr"),open("data/raw_github_issues.json","w"),ensure_ascii=False)
prs=g(f"/repos/{ORG}/treinamento/pulls?state=all&per_page=100")
json.dump([{"number":p["number"],"title":p["title"],"html_url":p["html_url"],"merged_at":p.get("merged_at")} for p in prs],open("data/raw_github_prs.json","w"),ensure_ascii=False)
REPOS=["ge21gt-repo/treinamento","ge21gt-repo/certidoes","ge21gt-repo/visualizador3d","sandrolaudares/visualizador3d","sandrolaudares/atendimentoidesp"]
C={}
for r in REPOS:
    try: c=g(f"/repos/{r}/commits?per_page=6")
    except Exception as e: print("sem acesso a",r,e); continue
    C[r]=[{"sha":x["sha"][:7],"who":x["commit"]["author"]["name"],"d":x["commit"]["author"]["date"][:10],"m":x["commit"]["message"].split("\n")[0][:110],"url":x["html_url"]} for x in c]
json.dump(C,open("data/commits.json","w"),ensure_ascii=False)
print("ok")
