"""Coleta diária: Jira, GitHub, páginas públicas e histórico.

Segredos (nunca no repositório):
  JIRA_EMAIL, JIRA_TOKEN     API do Jira em grupoge21.atlassian.net
  GH_READ_TOKEN              leitura da org ge21gt-repo (ou GITHUB_TOKEN)

Sem esses segredos o script termina com sucesso e só atualiza o que dá
(páginas públicas e o histórico já gravado), para o workflow não ficar
vermelho antes da configuração.

data/planilha_jira.json não entra nesta coleta. A planilha Google não é
lida da Actions; o arquivo é atualizado por fora e o build só o embute.
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

HERE = os.path.dirname(os.path.abspath(__file__))


def run(script):
    proc = subprocess.run([sys.executable, os.path.join(HERE, script)], cwd=lib.ROOT)
    if proc.returncode != 0:
        raise SystemExit(f"{script} terminou com código {proc.returncode}")


def main():
    os.chdir(lib.ROOT)
    # Não gravar data/planilha_jira.json. A coleta não enxerga a planilha Google.
    if os.environ.get("JIRA_EMAIL") and os.environ.get("JIRA_TOKEN"):
        run("fetch_jira.py")
    else:
        print("sem segredo do Jira — cards atuais preservados")
    if os.environ.get("GH_READ_TOKEN") or os.environ.get("GITHUB_TOKEN"):
        run("fetch_github.py")
    else:
        print("sem GH_READ_TOKEN — atividade de código preservada")
    # O cruzamento precisa dos dois brutos. No Actions eles não vêm do git,
    # então o GitHub é lido antes de montar data/issues.json.
    if os.path.exists("data/raw_jira.json"):
        run("transform.py")
    run("probe_pages.py")
    extras = [a for a in sys.argv[1:] if a.endswith(".json")]
    proc = subprocess.run([sys.executable, os.path.join(HERE, "history.py"), *extras], cwd=lib.ROOT)
    if proc.returncode != 0:
        raise SystemExit(f"history.py terminou com código {proc.returncode}")
    run("heranca.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
