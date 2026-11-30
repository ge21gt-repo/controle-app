# controle-app — Painel IDESP 2026

Painel de acompanhamento do **Projeto IDESP 2026 (PI2)**, board Jira 351 "Sistemas IDE SP (por Epic)".
Cruza a **planilha de sprints** com o card do **Jira** e com o **GitHub** (issues, PRs, commits).
O fluxo do painel é Planilha → Jira → GitHub.

O resultado é um **único HTML estático** (`dist/index.html`), sem backend e sem credenciais embutidas.
A visão **Histórico** mostra o que cada pessoa mudou, por dia, por semana e por sprint.
A visão **Herdados** lista os cards da sprint atual que já estavam em sprints anteriores, com o responsável de cada uma e a justificativa registrada.

## Estrutura
```
src/        template HTML, CSS e JS (Início, Planilha, Lista, Histórico, Herdados, drawer)
data/       issues.json, commits.json, history.json, meta.json, pages.json, planilha_jira.json, heranca.json, snapshots/
scripts/    fetch_jira.py · fetch_github.py · probe_pages.py · transform.py · history.py · heranca.py · collect.py · build.py
dist/       index.html gerado (o que vai para o Amplify)
```

## Atualizar os dados
```bash
export JIRA_EMAIL=... JIRA_TOKEN=... GH_READ_TOKEN=...   # nunca commitar
python scripts/collect.py     # Jira + GitHub + páginas + histórico
python scripts/build.py       # dist/index.html (falha se detectar token)
```
Os arquivos `data/raw_*.json` ficam fora do git. O histórico (`data/history.json`),
o retrato (`data/meta.json`, `data/issues.json`, `data/commits.json`) e um snapshot
por dia (`data/snapshots/AAAA-MM-DD.json`) entram no repositório: é assim que o
painel estático lembra o que aconteceu.

`data/planilha_jira.json` não entra na coleta: a Actions não lê a planilha Google.
O arquivo é atualizado por fora e o `build.py` só o embute. Se ele faltar, o painel
segue com a lista vazia.

`data/heranca.json` sai da coleta, a partir do changelog e das datas das sprints.
Se o arquivo ainda não existe, a tela Herdados avisa e o restante do painel segue.

`collect.py` segue em frente se algum segredo faltar. Sem o Jira, os cards continuam
no último retrato. Sem o GitHub, a atividade de código já gravada é preservada.
As páginas públicas são lidas sem token; a primeira vez só marca a linha de base,
e a mudança do HTML vira evento de publicação na coleta seguinte.

## Segredos
Este repositório é público. Nenhum token entra no git. No GitHub:
**Settings → Secrets and variables → Actions** do `ge21gt-repo/controle-app`.

| Segredo | Para quê |
|---|---|
| `JIRA_EMAIL` | E-mail da conta em `grupoge21.atlassian.net` |
| `JIRA_TOKEN` | Token de API da Atlassian (não a senha). Escopo de leitura do projeto PI2 |
| `GH_READ_TOKEN` | PAT fino com leitura de Contents, Issues, Pull requests e Actions na org `ge21gt-repo`. O `GITHUB_TOKEN` do workflow só enxerga este repositório |

O workflow `.github/workflows/coleta.yml` roda todo dia às 08:00 (America/Sao_Paulo)
e também em *Run workflow*. Ele commita `data/` na `main`. O Amplify, ligado a esse
branch, publica o site. A conta do Actions precisa poder dar push na `main`.

## O que a coleta observa
- **Jira** — sprints do board 351 (a sprint ativa é o padrão; as fechadas continuam no seletor), changelog de status, responsável, sprint e épico, e comentários.
- **GitHub** — commits nas branches `development`, `homologacao`, `staging`, `main` e equivalentes, PRs, issues, releases e workflows de deploy que terminaram com sucesso.
- **Deploy** — a branch diz o ambiente: `development` → DEV, `homologacao`/`staging` → HOM, `main`/`master` → produção. Workflows só de teste (CI, Testes) não contam. Entram os workflows `deploy`/`terraform` e os `actions.yaml` que publicam imagem (SIMM, portal, visualizador, download).
- **Páginas** — hash do HTML público de idesp.sp.gov.br, homologa, development, treinamento-hom/dev e atendimento-hom.

## Sprints
O nome deixa de ser fixo. `fetch_jira.py` lê `GET /rest/agile/1.0/board/351/sprint`.
A sprint do painel é a que está `active` no Jira. Se nenhuma estiver ativa, vale a
mais nova que ainda não fechou — inclusive `future`, que é como a Sprint 8 fica
até alguém iniciar o quadro. As fechadas continuam no seletor.
Enquanto o token do Jira não roda, o painel assume a Sprint 7 fechada em 24/11/2026
e a Sprint 8 desde 25/11/2026. Os cards do retrato de 06/11 seguem marcados
como Sprint 7 (`s7`).

Um JWT ou token colado na descrição de um card é mascarado em `data/raw_*.json`
(esses arquivos não entram no git) e também no texto que vai para `issues.json`.
O build recusa `dist/index.html` se algum token escapar.

## Pontos de configuração
- **Módulos e repositórios**: `EPIC_PLAT`, `REPO` e `SCREENS` em `transform.py`; nomes e repositórios em `PLAT` (`src/app.core.js`). Servem ao histórico e ao fallback do GitHub. A lista que a coleta percorre está em `scripts/lib.py` (`REPOS`, `PAGES`). A planilha em si fica em `data/planilha_jira.json`; o link de cada linha usa a planilha `1T87r0XXk4y1YopCfvu9XbN6LWh2o5uXpSu3G52pGc7M`, aba `gid=1884460795`.
- **Mesma pessoa no Jira e no GitHub**: dicionário `ALIASES` em `scripts/lib.py` (e o espelho curto no JS).
- O vínculo Jira → GitHub usa a chave no título, no corpo, no branch e na mensagem do commit (`PI2-384`, `pi2 252`, `feature/20261119/PI2-384`). O commit da ponta do PR herda a mesma chave. A planilha liga cada linha ao card pela chave em `planilha_jira.json`.

## Publicação
**Deploy contínuo:** app Amplify `controle-app` (appId `d3a8kzepqh509p`, conta 111292427077, us-east-1),
conectado a este repositório. Cada push na `main` roda o `amplify.yml` (`python3 scripts/build.py`)
e publica `dist/` em https://controle.ge21gt.cloud (autenticação básica).

O app antigo `painel-idesp-2026` (`dyq41646wjm7h`, deploy manual por zip) pode ser removido.
