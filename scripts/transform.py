"""Cruza Jira x GitHub x telas da plataforma. Entrada: data/raw_*.json. Saída: data/issues.json."""
import json,os,re,sys,unicodedata,collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import lib
def load(path, default):
    return json.load(open(path)) if os.path.exists(path) else default
I=load("data/raw_jira.json", []); gh=load("data/raw_github_issues.json", [])
def n(s): return unicodedata.normalize("NFD",s.lower()).encode("ascii","ignore").decode()
def txt(x):
    if isinstance(x,dict):
        o=x.get("text","")
        return o+" ".join(txt(c) for c in x.get("content",[]) or [])
    return ""
byk={i["key"]:i for i in I}
# GitHub: "Issue NN" -> gh issue
ghn={}
for x in gh:
    m=re.match(r"Issue (\d+)",x["title"])
    if m and not x["is_pull_request"]: ghn[int(m.group(1))]=x
prs=[x for x in gh if x["is_pull_request"] and x["repository"].endswith("/treinamento")]
prmap=collections.defaultdict(list)
for p in load("data/raw_github_prs.json", []):
    for k in re.findall(r"#(\d+)",p["title"]): prmap[int(k)].append(p)
def epic_of(i):
    f=i["fields"]; p=f.get("parent")
    while p:
        pi=byk.get(p["key"])
        if p.get("fields",{}).get("issuetype",{}).get("name")=="Epic" or (pi and pi["fields"]["issuetype"]["name"]=="Epic"): return p["key"]
        if not pi: return p["key"]
        p=pi["fields"].get("parent")
    return None
EPIC_PLAT={"PI2-287":"treinamento","PI2-290":"certidao","PI2-288":"atendimento","PI2-278":"mapas3d","PI2-294":"idesp","PI2-289":"infra","PI2-267":"treinamento","PI2-169":"atendimento","PI2-183":"idesp","PI2-168":"infra","PI2-367":"infra","PI2-366":"infra","PI2-255":"infra","PI2-166":"infra","PI2-152":"infra","PI2-150":"infra","PI2-142":"infra","PI2-141":"infra","PI2-140":"infra","PI2-137":"infra","PI2-136":"infra"}
REPO={"treinamento":[("ge21gt-repo/treinamento","Repositório do sistema (backend + issues)")],
 "certidao":[("ge21gt-repo/certidoes","Portal e backoffice de certidões")],
 "mapas3d":[("ge21gt-repo/visualizador3d","Repositório da organização"),("sandrolaudares/visualizador3d","Seu fork com as ferramentas Cesium")],
 "atendimento":[("sandrolaudares/atendimentoidesp","Repositório inicial (só o commit de criação)")],
 "idesp":[],"simm":[],"infra":[]}
def plat(i,ep):
    s=n(i["fields"]["summary"])
    if re.search(r"\[3d\]|3d|mdt|mds|terreno|cesium|tiles",s): return "mapas3d"
    if re.search(r"\bsimm\b|contexto|camada|municip|catalogo",s) and ep!="PI2-287": return "simm"
    if re.search(r"geonetwork|geoserver|kubernetes|rke2|runner|ci/cd|alertmanager|gcp|infra|observab|deploy|certificados rke",s) and ep not in("PI2-287","PI2-290"): return "infra"
    if s.startswith("[sc-") : return "certidao"
    if s.startswith("[task-"): return "atendimento"
    if s.startswith("[ti2-"): return "treinamento"
    return EPIC_PLAT.get(ep) or ("idesp" if re.search(r"idesp|download|portal|aplicac|visualizador|metadad",s) else "outros")
SCREENS={
"treinamento":[("Fórum","/forum",r"forum|topico"),("Certificados","/certificados",r"certificad|qr code"),("Aulas e presença","/aulas",r"\baula|presenc|permanencia|chat|notificac|socket"),("Turmas","/turmas",r"turma"),("Avaliações e correções","/correcoes",r"avaliac|questa|gabarito|nota|correc|tentativa|alternativa"),("Trilhas e inscrição","/trilhas",r"trilha|inscric"),("Cursos e unidades","/cursos",r"curso|unidade|modulo|conteudo|editor|pdf|upload|texto|tiptap|duracao"),("Usuários e acesso","/login",r"keycloak|login|logout|usuari|credenciament|senha|lgpd|perfil|gov\.br"),("Relatórios","/relatorios",r"relatorio|metrica"),("Catálogo","/catalogo",r"catalogo")],
"atendimento":[("Chamados","/chamados",r"chamad|ticket|situac|tipos|sla"),("Chat do painel","/painel/chat",r"chat|mensag"),("Planilha","/painel/planilha",r"planilha|vocabulario|import"),("Usuários","/painel/usuarios",r"usuari|keycloak|login|conta|perfil|permiss"),("Catálogo","/catalogo",r"catalogo|servico"),("E-mail e notificações","/painel",r"e-?mail|notific")],
"simm":[("Contextos","/simm/",r"contexto"),("Camadas e estilos","/simm/",r"camada|estilo|opacidade|getmap|tabela de atributos"),("Usuários e permissões","/simm/",r"usuari|permiss|role|instituic|gestor|administrador"),("Carga de dados","/carga-dados",r"carga|upload")],
"idesp":[("Aplicações (portal)","/aplicacoes",r"aplicac|sistemas|cards"),("Download de bases","/download",r"download"),("Visualizador 2D","/visualizador",r"visualizador|getmap"),("Contextos","/mapas/contextos",r"contexto"),("Formulário AP","/simm/",r"formulario|secao")],
"mapas3d":[("Visualizador 3D","/mapas3d/",r".")],
"infra":[("GeoServer","/geosimm/web/",r"geoserver"),("GeoNetwork","/geonetwork/srv/por/catalog.search",r"geonetwork|metadad"),("Cluster e pipelines","",r".")],
"certidao":[("Portal do solicitante","",r"solicit|portal|pedido"),("Backoffice e análise","",r"sobreposic|analise|conflit|geometr|divisa|kml|shape"),("Homologação e entrega","",r"homolog|manual|treinamento|teste|aceite")],
}
def screen(p,s):
    s=n(s)
    for nm,path,rx in SCREENS.get(p,[]):
        if re.search(rx,s): return nm,path
    return ("Geral","")
out=[]
for i in I:
    f=i["fields"]; ep=epic_of(i); p=plat(i,ep) if f["issuetype"]["name"]!="Epic" else EPIC_PLAT.get(i["key"],"outros")
    sc=screen(p,f["summary"])
    m=re.search(r"Issue (\d+)",f["summary"]); g=None
    if m and int(m.group(1)) in ghn:
        x=ghn[int(m.group(1))]; g={"url":x["html_url"],"num":x["number"],"state":x["state"],"title":x["title"],"user":x["user"],"comments":x["comments"],"updated":x["updated_at"][:10],"closed":(x.get("closed_at") or "")[:10],"prs":[{"n":q["number"],"t":q["title"],"url":q["html_url"],"merged":(q.get("merged_at") or "")[:10]} for q in prmap.get(x["number"],[])]}
    om=re.match(r"\[([A-Z0-9]+-\d+)\]",f["summary"])
    sps=[]
    for s in (f.get("customfield_10020") or []):
        if isinstance(s, dict) and s.get("name") and s["name"] not in sps: sps.append(s["name"])
    if g:
        g["title"]=lib.redact(g.get("title") or "", 180)
        g["prs"]=[{**q, "t": lib.redact(q.get("t") or "", 180)} for q in g.get("prs") or []]
    out.append(dict(k=i["key"],s=lib.redact(f["summary"], 255),st=f["status"]["name"],cat=f["status"]["statusCategory"]["key"],a=(f.get("assignee") or {}).get("displayName",""),t=f["issuetype"]["name"],pr=(f.get("priority") or {}).get("name",""),u=f["updated"][:10],c=f["created"][:10],due=f.get("duedate"),ep=ep,par=(f.get("parent") or {}).get("key"),subs=[x["key"] for x in f.get("subtasks",[])],sp=bool(sps),sps=sps,orig=om.group(1) if om else None,d=lib.redact(re.sub(r"\s+"," ",txt(f.get("description") or {})), 420),p=p,scr=sc[0],path=sc[1],gh=g))
# compatibilidade com a coleta antiga, que marcava a Sprint 7 num arquivo à parte
if os.path.exists("data/raw_sprint.json"):
    s7={i["key"] for i in json.load(open("data/raw_sprint.json")) if "Sprint 7" in ((i["fields"].get("sprint") or {}).get("name") or "")}
    for o in out:
        if o["k"] in s7 and "Quadro Sprint 7" not in o["sps"]: o["sps"].append("Quadro Sprint 7")
for o in out: o["s7"]=any("Sprint 7" in (n or "") for n in o["sps"])
lib.dump("data/issues.json", out)
c=collections.Counter((o["p"],o["scr"]) for o in out if o["cat"]!="done")
for k,v in sorted(c.items()): print(v,k)
print("gh linked",sum(1 for o in out if o["gh"]),"s7",sum(o["s7"] for o in out))
print("outros:",[o["s"][:60] for o in out if o["p"]=="outros"][:15])
