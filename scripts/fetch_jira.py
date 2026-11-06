"""Baixa os cards do board 351 (PI2) do Jira Cloud.
Uso: JIRA_EMAIL=... JIRA_TOKEN=... python scripts/fetch_jira.py
Gera data/raw_jira.json (sprint ativa + épicos) e data/raw_sprint.json (campo sprint)."""
import os,json,base64,urllib.request,urllib.parse
B=os.environ.get("JIRA_BASE","https://grupoge21.atlassian.net")
U=os.environ["JIRA_EMAIL"]; T=os.environ["JIRA_TOKEN"]
BOARD=os.environ.get("JIRA_BOARD","351")
H={"Authorization":"Basic "+base64.b64encode(f"{U}:{T}".encode()).decode(),"Accept":"application/json"}
def g(p): return json.load(urllib.request.urlopen(urllib.request.Request(B+p,headers=H)))
f="summary,status,assignee,issuetype,priority,updated,created,duedate,parent,sprint,labels,description,subtasks,issuelinks,components"
jql=urllib.parse.quote('project = PI2 AND (sprint in openSprints() OR issuetype = Epic)')
iss=[];tok=None
while True:
    d=g(f"/rest/api/3/search/jql?jql={jql}&fields={f}&maxResults=100"+(f"&nextPageToken={urllib.parse.quote(tok)}" if tok else ""))
    iss+=d["issues"];tok=d.get("nextPageToken")
    if not tok: break
json.dump(iss,open("data/raw_jira.json","w"))
sp=[];s=0
while True:
    d=g(f"/rest/agile/1.0/board/{BOARD}/issue?startAt={s}&maxResults=100&fields=sprint")
    sp+=d["issues"]
    if s+len(d["issues"])>=d["total"] or not d["issues"]: break
    s+=len(d["issues"])
json.dump(sp,open("data/raw_sprint.json","w"))
print(len(iss),"cards;",len(sp),"no board")
