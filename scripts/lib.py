"""Utilitários da coleta. Sem dependências além da biblioteca padrão.
Nada daqui lê nem grava segredo em arquivo: tokens só existem em variáveis de ambiente.
"""
import json, os, re, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

BRT = timezone(timedelta(hours=-3))
SINCE = "2026-01-01T00:00:00Z"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Repositórios que alimentam o painel. A plataforma é a mesma do app (src/app.core.js).
REPOS = [
    ("ge21gt-repo/treinamento", "treinamento"),
    ("ge21gt-repo/lms-treinamento-idesp-front", "treinamento"),
    ("ge21gt-repo/lms-treinamento-idesp-infra", "treinamento"),
    ("ge21gt-repo/certidoes", "certidao"),
    ("ge21gt-repo/visualizador3d", "mapas3d"),
    ("ge21gt-repo/idesp-visualizador-3d", "mapas3d"),
    ("sandrolaudares/visualizador3d", "mapas3d"),
    ("ge21gt-repo/atendimentoIDESP", "atendimento"),
    ("ge21gt-repo/atendimento-idesp-ui", "atendimento"),
    ("ge21gt-repo/atendimento-idesp-api", "atendimento"),
    ("ge21gt-repo/idesp-atendimento", "atendimento"),
    ("sandrolaudares/atendimentoidesp", "atendimento"),
    ("ge21gt-repo/idesp-portal", "idesp"),
    ("ge21gt-repo/idesp-download-api", "idesp"),
    ("ge21gt-repo/idesp-visualizador-ui", "idesp"),
    ("ge21gt-repo/idesp-visualizador-api", "idesp"),
    ("ge21gt-repo/idesp-simm-front", "simm"),
    ("ge21gt-repo/idesp-simm-api", "simm"),
    ("ge21gt-repo/IDESP-devOps", "infra"),
    ("ge21gt-repo/IDESP-CICD", "infra"),
    ("ge21gt-repo/mapeamento-uso-cobertura-mg", "idesp"),
]
REPO_PLAT = dict(REPOS)

# Branches que publicam ambiente. O restante é trabalho ainda não implantado.
BRANCH_ENV = {
    "homologacao": "hom", "hom": "hom", "staging": "hom",
    "development": "dev", "develop": "dev", "dev": "dev",
    "main": "producao", "master": "producao", "production": "producao", "prod": "producao",
}
TRACK_BRANCHES = list(BRANCH_ENV)

# Páginas públicas usadas como sinal extra de publicação (sem login).
PAGES = [
    ("idesp", "producao", "https://www.idesp.sp.gov.br/aplicacoes"),
    ("idesp", "hom", "https://homologa.idesp.sp.gov.br/aplicacoes"),
    ("idesp", "dev", "https://development.idesp.sp.gov.br/aplicacoes"),
    ("simm", "hom", "https://homologa.idesp.sp.gov.br/simm/"),
    ("simm", "dev", "https://development.idesp.sp.gov.br/simm/"),
    ("mapas3d", "hom", "https://homologa.idesp.sp.gov.br/mapas3d/"),
    ("treinamento", "hom", "https://treinamento-hom.ge21gt.cloud"),
    ("treinamento", "dev", "https://treinamento-dev.ge21gt.cloud"),
    ("atendimento", "hom", "https://atendimento-hom.ge21gt.cloud"),
]

# Nomes que são a mesma pessoa no Jira e no GitHub. A chave é minúscula.
ALIASES = {
    "ga0512": "Gabriel Cicotoste",
    "gabriel cicotoste": "Gabriel Cicotoste",
    "caua-dias-ge": "Cauã Dias",
    "caua.dias": "Cauã Dias",
    "cauã dias": "Cauã Dias",
    "caua dias": "Cauã Dias",
    "sandrolaudares": "Sandro Laudares",
    "sandrolaudaresfapetec": "Sandro Laudares",
    "sandro.laudares": "Sandro Laudares",
    "sandro laudares": "Sandro Laudares",
    "andrefelipevsilva": "André Felipe Vale da Silva",
    "andré felipe vale da silva": "André Felipe Vale da Silva",
    "andre felipe vale da silva": "André Felipe Vale da Silva",
    "wagner miranda alexandre": "Wagner Miranda Alexandre",
    "sandro firmino": "Sandro Firmino",
    "sandrofirminoge21": "Sandro Firmino",
    "andresilva": "André Felipe Vale da Silva",
    "andré silva": "André Felipe Vale da Silva",
    "andre silva": "André Felipe Vale da Silva",
    "andref": "André Felipe Vale da Silva",
    "wagmiranda190-cell": "Wagner Miranda Alexandre",
    "wagner alexandre": "Wagner Miranda Alexandre",
    "davi couto": "Davi Couto",
    "eduardo.souza": "Eduardo Souza",
    "eduardo souza": "Eduardo Souza",
    "christian rezende freitas": "Christian Rezende Freitas",
    "tatiana brant": "Tatiana Brant",
    "vitoria marche": "Vitoria Marche",
    "vitória marche": "Vitoria Marche",
    "joão artur de ligorio batista": "João Artur de Ligorio Batista",
    "joao artur de ligorio batista": "João Artur de Ligorio Batista",
    "joaoarturlb": "João Artur de Ligorio Batista",
    "joao batista": "João Artur de Ligorio Batista",
    "wagalexandre": "Wagner Miranda Alexandre",
    "wagner": "Wagner Miranda Alexandre",
    "gabs21": "Gabriel Cicotoste",
    "laudares26": "Sandro Laudares",
    "laudares": "Sandro Laudares",
    "devin-ai-integration[bot]": "Devin AI",
    "devin ai": "Devin AI",
}

# Quem saiu do time deixa de aparecer como membro atual no painel.
# O histórico continua atribuído ao nome antigo.
FORMER_TEAM = frozenset({"Davi Couto"})

# Plataformas que cada pessoa da equipe cobre hoje.
# Eduardo Souza assumiu as áreas que eram do Davi Couto.
TEAM_AREAS = {
    "Eduardo Souza": ("mapas3d", "certidao"),
}

# JWT (eyJ…) ou token opaco longo depois de "Bearer". Um UUID não é credencial.
_JWT = r"eyJ[A-Za-z0-9_-]{8,}(?:\.[A-Za-z0-9_-]{8,})+"
SECRET_RULES = (
    ("atlassian", re.compile(r"ATATT3[A-Za-z0-9_\-]{8,}")),
    ("github", re.compile(r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
    # AKIAIOSFODNN7EXAMPLE é o exemplo da documentação da AWS, não uma chave.
    ("aws_access_key", re.compile(r"AKIA(?!IOSFODNN7EXAMPLE)[0-9A-Z]{16}")),
    ("x_access_token", re.compile(r"x-access-token:[^\s\"']+")),
    ("bearer", re.compile(rf"Bearer\s+(?:{_JWT}|[A-Za-z0-9+/_]{{40,}}={{0,2}})")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)
SECRET = re.compile("|".join(f"(?:{rx.pattern})" for _, rx in SECRET_RULES))
KEY_RE = re.compile(r"\b([A-Z][A-Z0-9]+-\d+)\b")
SPRINT_FIELD_NAMES = {"sprint", "customfield_10020"}
EPIC_FIELD_NAMES = {"epic link", "parent", "issue parent association"}


def redact(s, limit=160):
    if s is None:
        return ""
    text = SECRET.sub("[segredo]", str(s)).replace("\r", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def person(*names):
    cleaned = [str(n).strip() for n in names if n and str(n).strip()]
    for n in cleaned:
        hit = ALIASES.get(n.lower())
        if hit:
            return hit
    for n in cleaned:
        if " " in n and "@" not in n:
            return n
    for n in cleaned:
        if "@" not in n:
            return n
    for n in cleaned:
        if "@" in n:
            return n.split("@", 1)[0]
    return ""


def first_key(text):
    m = KEY_RE.search(text or "")
    return m.group(1) if m else ""


def parse_dt(s):
    if not s:
        return None
    raw = str(s).strip().replace("Z", "+00:00")
    raw = re.sub(r"\.(\d+)", lambda m: "." + m.group(1)[:6], raw)
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=BRT)
    return dt


def day_week(s):
    dt = parse_dt(s)
    if not dt:
        day = str(s or "")[:10]
        return day, ""
    d = dt.astimezone(BRT).date()
    y, w, _ = d.isocalendar()
    return d.isoformat(), f"{y}-W{w:02d}"


def now_label():
    dt = datetime.now(BRT)
    return dt.isoformat(timespec="seconds"), dt.strftime("%d/%m/%Y, ") + f"{dt.hour}h", dt.date().isoformat()


def adf_text(x):
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        own = x.get("text") or ""
        return own + " ".join(adf_text(c) for c in (x.get("content") or []))
    if isinstance(x, list):
        return " ".join(adf_text(c) for c in x)
    return ""


def is_deploy_workflow(name, path):
    blob = f"{name or ''} {path or ''}".lower()
    if "deploy" in blob or "terraform" in blob:
        return True
    base = (path or "").rsplit("/", 1)[-1].lower()
    return base in ("actions.yaml", "actions.yml", "idesp.yaml", "idesp.yml", "simm.yaml", "simm.yml")


def deploy_env(name, path, branch):
    """Ambiente publicado por um workflow bem-sucedido, ou None se for só CI/teste."""
    if not is_deploy_workflow(name, path):
        return None
    env = BRANCH_ENV.get((branch or "").lower())
    if env:
        return env
    n = (name or "").lower()
    if "homolog" in n:
        return "hom"
    if re.search(r"\bprod", n):
        return "producao"
    return None


def sprint_window(day, sprint):
    start = (sprint.get("start") or "")[:10]
    if not start or not day:
        return False
    end = (sprint.get("end") or "")[:10] or "9999-12-31"
    return start <= day <= end


def request_json(url, headers, timeout=60, raw=False):
    """GET com nova tentativa em 429/5xx. 404 devolve None. raw=True devolve (body, status)."""
    last = None
    for attempt in range(5):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read()
                if raw:
                    return body, resp.status, dict(resp.headers)
                return json.loads(body.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return (b"", 404, {}) if raw else None
            if e.code in (429, 502, 503, 504) and attempt < 4:
                wait = int(e.headers.get("Retry-After") or (2 ** attempt))
                time.sleep(min(wait, 20))
                last = e
                continue
            detail = e.read()[:240]
            raise SystemExit(f"HTTP {e.code} em {url.split('?')[0]}: {detail[:180]!r}") from e
        except urllib.error.URLError as e:
            last = e
            time.sleep(min(2 ** attempt, 10))
    raise SystemExit(f"falha de rede em {url.split('?')[0]}: {last}")


def secret_rules(text):
    return [name for name, rx in SECRET_RULES if rx.search(text or "")]


def is_raw_dump(path):
    """data/raw_*.json fica fora do git. O resto é publicado ou commitado."""
    name = os.path.basename(path or "")
    return name.startswith("raw_") and name.endswith(".json")


def assert_public(text, where):
    hits = secret_rules(text)
    if hits:
        raise SystemExit(f"token detectado em {where} ({', '.join(hits)})")


def dump(path, obj):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    hits = secret_rules(raw)
    if hits:
        if is_raw_dump(path):
            raw = SECRET.sub("[segredo]", raw)
            left = secret_rules(raw)
            if left:
                raise SystemExit(f"recusa a gravar {path}: o segredo continua depois da máscara ({', '.join(left)})")
            print(f"aviso: {path} mascarou trecho ({', '.join(hits)}). Esse arquivo não entra no git.")
        else:
            raise SystemExit(f"recusa a gravar {path}: o conteúdo parece ter um segredo ({', '.join(hits)})")
    with open(path, "w", encoding="utf-8") as f:
        f.write(raw)


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)
