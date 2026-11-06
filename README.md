# controle-app — Painel IDESP 2026

Painel de acompanhamento do **Projeto IDESP 2026 (PI2)**, board Jira 351 "Sistemas IDE SP (por Epic)".
Cruza cada card do Jira com o **GitHub** (issues, PRs, commits) e com a **tela da plataforma** onde
a tarefa acontece (Treinamento, Certidões, SIMM, Portal IDESP, Visualizador 3D, Atendimento, Infra).

O resultado é um **único HTML estático** (`dist/index.html`), sem backend e sem credenciais embutidas.

## Estrutura
```
src/        template HTML, CSS e JS do app (index.template.html, style.css, app.core.js, app.drawer.js)
data/       issues.json (cards já cruzados) e commits.json — o retrato atual
scripts/    fetch_jira.py · fetch_github.py · transform.py · build.py · deploy_amplify.sh
dist/       index.html gerado (o que vai para o Amplify)
```

## Atualizar os dados
```bash
export JIRA_EMAIL=... JIRA_TOKEN=... GITHUB_TOKEN=...   # nunca commitar
python scripts/fetch_jira.py      # data/raw_jira.json, data/raw_sprint.json
python scripts/fetch_github.py    # data/raw_github_*.json, data/commits.json
python scripts/transform.py       # data/issues.json
python scripts/build.py           # dist/index.html (falha se detectar token)
./scripts/deploy_amplify.sh       # publica no app Amplify dyq41646wjm7h
```
Os arquivos `data/raw_*.json` ficam fora do git (`.gitignore`).

## Pontos de configuração
- **Sprint**: `transform.py` filtra pelo nome `"Quadro Sprint 7"` — trocar ao virar a sprint.
- **Plataformas, telas e rotas**: dicionários `EPIC_PLAT`, `REPO` e `SCREENS` em `transform.py`;
  ambientes HOM/DEV e repositórios por plataforma em `PLAT` (`src/app.core.js`).
- O vínculo Jira → GitHub é por título (`Issue NN` ↔ issue do `ge21gt-repo/treinamento`).
  Para vínculo real por branch/PR, ativar o app **GitHub for Jira** e usar a chave do card no nome da branch.

## Publicação
**Deploy contínuo:** app Amplify `controle-app` (appId `d3a8kzepqh509p`, conta 111292427077, us-east-1),
conectado a este repositório. Cada push na `main` roda o `amplify.yml` (`python3 scripts/build.py`)
e publica `dist/` em https://main.d3a8kzepqh509p.amplifyapp.com (autenticação básica).

O app antigo `painel-idesp-2026` (`dyq41646wjm7h`, deploy manual por zip) pode ser removido.
