import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import history
import lib
import crosswalk


def issue(key, summary="Um card", status="Em testes", assignee="caua.dias", created="2026-11-01T10:00:00.000-0300", sprints=None):
    return {
        "key": key,
        "fields": {
            "summary": summary,
            "status": {"name": status},
            "assignee": {"displayName": assignee},
            "creator": {"displayName": "Cauã Dias"},
            "created": created,
            "updated": created,
            "customfield_10020": [{"id": 1, "name": n} for n in (sprints or [])],
        },
    }


class HistoryTests(unittest.TestCase):
    def test_day_is_brasilia(self):
        day, week = lib.day_week("2026-11-25T01:30:00Z")
        self.assertEqual(day, "2026-11-24")
        self.assertEqual(week, "2026-W48")

    def test_deploy_env_uses_branch(self):
        self.assertEqual(lib.deploy_env("Deploy Backend (dev/hom)", ".github/workflows/deploy.yml", "homologacao"), "hom")
        self.assertEqual(lib.deploy_env("Deploy Backend (dev/hom)", ".github/workflows/deploy.yml", "development"), "dev")
        self.assertEqual(lib.deploy_env("ci", ".github/workflows/actions.yaml", "main"), "producao")
        self.assertEqual(lib.deploy_env("ci", ".github/workflows/actions.yaml", "staging"), "hom")
        self.assertIsNone(lib.deploy_env("CI", ".github/workflows/ci.yml", "main"))
        self.assertIsNone(lib.deploy_env("Testes (API)", ".github/workflows/testes.yml", "homologacao"))
        self.assertIsNone(lib.deploy_env("ci", ".github/workflows/actions.yaml", "feat/coisa"))

    def test_person_alias(self):
        self.assertEqual(lib.person("Ga0512", "Gabriel Cicotoste"), "Gabriel Cicotoste")
        self.assertEqual(lib.person("caua.dias"), "Cauã Dias")
        self.assertEqual(lib.person("joaoarturlb", "Joao Batista"), "João Artur de Ligorio Batista")
        self.assertEqual(lib.person("gabs21", "Gabriel Cicotoste"), "Gabriel Cicotoste")

    def test_redact_blocks_tokens(self):
        self.assertNotIn("ghp_", lib.redact("token ghp_" + "a" * 30 + " no meio"))
        self.assertIn("[segredo]", lib.redact("token ghp_" + "a" * 30))
        sample = "curl -H 'authorization: Bearer eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJ1c3VhcmlvIn0.assinaturaexemplo'"
        masked = lib.redact(sample, 420)
        self.assertNotIn("eyJhbGci", masked)
        self.assertIn("authorization", masked)
        self.assertIn("[segredo]", masked)
        self.assertEqual(lib.secret_rules("doc AKIAIOSFODNN7EXAMPLE publicada"), [])
        self.assertEqual(lib.secret_rules("Bearer 123e4567-e89b-12d3-a456-426614174000"), [])
        self.assertIn("aws_access_key", lib.secret_rules("AKIA" + "B" * 16))
        self.assertIn("github", lib.secret_rules("ghp_" + "a" * 30))

    def test_raw_dump_masks_and_public_dump_refuses(self):
        import tempfile
        token = "Bearer eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJ1c3VhcmlvIn0.assinaturaexemplo"
        with tempfile.TemporaryDirectory() as tmp:
            raw = os.path.join(tmp, "raw_jira.json")
            lib.dump(raw, {"description": "authorization: " + token})
            with open(raw, encoding="utf-8") as fh:
                stored = fh.read()
            self.assertNotIn("eyJhbGci", stored)
            self.assertIn("[segredo]", stored)
            self.assertEqual(lib.secret_rules(stored), [])
            public = os.path.join(tmp, "issues.json")
            with self.assertRaises(SystemExit):
                lib.dump(public, {"description": token})
            self.assertFalse(os.path.exists(public))
            lib.assert_public("página sem token", "dist/index.html")
            with self.assertRaises(SystemExit):
                lib.assert_public("html " + token, "dist/index.html")

    def test_changelog_becomes_events(self):
        issues = [issue("PI2-10", sprints=["Quadro Sprint 7"])]
        logs = {"PI2-10": [{
            "id": "99", "who": "Cauã Dias", "t": "2026-11-20T15:00:00.000-0300",
            "items": [{"field": "status", "fieldId": "status", "from": "Em andamento", "to": "Em testes"}],
        }]}
        comments = {"PI2-10": [{"id": "7", "who": "Sandro Laudares", "t": "2026-11-21T09:00:00.000-0300", "text": "segue em HOM"}]}
        events = history.jira_from_changelog(issues, logs, comments)
        kinds = sorted(e["kind"] for e in events)
        self.assertEqual(kinds, ["comment", "criado", "status"])
        status = next(e for e in events if e["kind"] == "status")
        self.assertEqual(status["frm"], "Em andamento")
        self.assertEqual(status["to"], "Em testes")
        self.assertEqual(status["who"], "Cauã Dias")
        self.assertEqual(status["sps"], ["Quadro Sprint 7"])

    def test_merge_keeps_jira_until_changelog_arrives(self):
        old = [{"id": "jira:PI2-1:criado", "src": "jira", "repo": "", "t": "2026-11-01T12:00:00-03:00"}]
        fresh = [{"id": "gh:commit:ge21gt-repo/treinamento:abc", "src": "github", "repo": "ge21gt-repo/treinamento", "t": "2026-11-02T12:00:00-03:00"}]
        merged = history.merge(old, None, fresh, None, ["ge21gt-repo/treinamento"])
        ids = {e["id"] for e in merged}
        self.assertIn("jira:PI2-1:criado", ids)
        self.assertIn("gh:commit:ge21gt-repo/treinamento:abc", ids)

    def test_changelog_replaces_retrato(self):
        old = [{"id": "jira:PI2-1:criado", "src": "jira", "repo": "", "t": "2026-11-01", "approx": True}]
        fresh = [{"id": "jira:PI2-1:99:status", "src": "jira", "repo": "", "t": "2026-11-02"}]
        merged = history.merge(old, fresh, None, None, None)
        ids = [e["id"] for e in merged]
        self.assertEqual(ids, ["jira:PI2-1:99:status"])

    def test_sprint_window_and_active_default(self):
        self.assertTrue(lib.sprint_window("2026-11-25", {"start": "2026-11-25", "end": ""}))
        self.assertFalse(lib.sprint_window("2026-11-24", {"start": "2026-11-25", "end": ""}))
        sprints, active, live = history.choose_sprints([
            {"name": "Quadro Sprint 7", "state": "closed", "start": "2026-11-11", "end": "2026-11-24"},
            {"name": "Quadro Sprint 8", "state": "active", "start": "2026-11-25", "end": "2026-12-09"},
        ])
        self.assertEqual(active, "Quadro Sprint 8")
        self.assertTrue(live)
        _, future, live_future = history.choose_sprints([
            {"id": 1, "name": "quadro Sprint 1", "state": "closed", "start": "2026-01-01"},
            {"id": 7, "name": "Quadro Sprint 7", "state": "closed", "start": "2026-11-11"},
            {"id": 8, "name": "Quadro Sprint 8", "state": "future", "start": "2026-11-25"},
        ])
        self.assertEqual(future, "Quadro Sprint 8")
        self.assertTrue(live_future)
        _, still_active, _ = history.choose_sprints([
            {"id": 8, "name": "Quadro Sprint 8", "state": "active", "start": "2026-11-25"},
            {"id": 9, "name": "Quadro Sprint 9", "state": "future", "start": "2026-12-09"},
        ])
        self.assertEqual(still_active, "Quadro Sprint 8")
        _, newest, _ = history.choose_sprints([
            {"id": 8, "name": "Quadro Sprint 8", "state": "future", "start": "2026-11-25"},
            {"id": 9, "name": "Quadro Sprint 9", "state": "future", "start": "2026-12-09"},
        ])
        self.assertEqual(newest, "Quadro Sprint 9")
        events = [{"day": "2026-11-25", "sps": []}]
        history.windows(events, sprints)
        self.assertEqual(events[0]["sw"], ["Quadro Sprint 8"])

    def test_github_deploy_and_commit(self):
        repos = {"ge21gt-repo/treinamento": {
            "plat": "treinamento",
            "commits": [{"sha": "abc1234", "who": "Gabriel Cicotoste", "login": "Ga0512", "date": "2026-11-12T13:13:03Z", "message": "merge: PI2-10", "url": "https://github.com/x"}],
            "prs": [], "issues": [],
            "runs": [{"id": 5, "name": "Deploy Backend (dev/hom)", "path": ".github/workflows/deploy.yml", "branch": "homologacao", "env": "hom", "actor": "Ga0512", "created": "2026-11-12T13:13:12Z", "url": "https://github.com/x"}],
            "releases": [],
        }}
        events = history.github_events(repos)
        kinds = {e["kind"]: e for e in events}
        self.assertEqual(kinds["commit"]["who"], "Gabriel Cicotoste")
        self.assertEqual(kinds["commit"]["key"], "PI2-10")
        self.assertEqual(kinds["deploy"]["env"], "hom")
        self.assertEqual(lib.day_week(kinds["deploy"]["t"])[0], "2026-11-12")


    def test_relink_keeps_cards_out_of_the_history(self):
        """relink devolve (cards, events). A coleta precisa gravar nessa ordem."""
        cards = [{"k": "PI2-1", "s": "um card", "t": "Tarefa", "gh": None}]
        events = [{"id": "jira:PI2-1:comment:1", "src": "jira", "kind": "comment", "key": "PI2-1", "sum": "ok", "detail": ""}]
        out_cards, out_events = crosswalk.relink(cards, events)
        self.assertEqual(out_cards[0]["k"], "PI2-1")
        self.assertEqual(out_events[0]["id"], "jira:PI2-1:comment:1")
        with open(os.path.join(os.path.dirname(__file__), "..", "scripts", "history.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("cards, events = crosswalk.relink(cards, events)", src)
        self.assertNotIn("events, cards = crosswalk.relink", src)

    def test_embed_tolerates_missing_planilha(self):
        import build
        self.assertEqual(build.embed(os.path.join(os.path.dirname(__file__), "no-such-planilha.json"), '{"rows":[]}'), '{"rows":[]}')
        with open(os.path.join(os.path.dirname(__file__), "..", "scripts", "collect.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertNotIn('dump("data/planilha_jira.json"', src)
        self.assertNotIn("open(\"data/planilha_jira.json\", \"w\"", src)


if __name__ == "__main__":
    unittest.main()
