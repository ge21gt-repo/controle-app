import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import heranca


SPRINTS = [
    {"id": 238, "name": "quadro Sprint 1", "state": "closed", "start": "2026-04-22", "end": "2026-05-21"},
    {"id": 308, "name": "quadro Sprint 2", "state": "closed", "start": "2026-05-21", "end": "2026-06-22"},
    {"id": 487, "name": "Quadro Sprint 8", "state": "active", "start": "2026-11-25", "end": "2026-12-19"},
]


def card(key, sprints, status="Em andamento", cat="indeterminate", assignee="Sandro Firmino", created="2026-03-31"):
    return {"k": key, "s": "um card " + key, "st": status, "cat": cat, "a": assignee, "t": "Tarefa",
            "ep": "PI2-294", "c": created, "sps": sprints}


class AssigneeTests(unittest.TestCase):
    def changelog(self):
        return [{
            "t": "2026-04-01T09:00:00.000-0300",
            "items": [{"field": "assignee", "fieldId": "assignee", "from": "", "to": "Cauã Dias"}],
        }, {
            "t": "2026-05-10T15:00:00.000-0300",
            "items": [{"field": "assignee", "fieldId": "assignee", "from": "Cauã Dias", "to": "André Felipe Vale da Silva"},
                      {"field": "Sprint", "fieldId": "customfield_10020", "from": "", "to": ""}],
        }, {
            "t": "2026-06-01T11:00:00.000-0300",
            "items": [{"field": "assignee", "from": "André Felipe Vale da Silva", "to": "Sandro Firmino"}],
        }]

    def test_who_held_the_card_at_the_end_of_each_sprint(self):
        changes = heranca.assignee_changes(self.changelog())
        who, durante = heranca.assignee_during(changes, "2026-04-22", "2026-05-21")
        self.assertEqual(who, "André Felipe Vale da Silva")
        self.assertEqual(durante, ["Cauã Dias", "André Felipe Vale da Silva"])
        who, durante = heranca.assignee_during(changes, "2026-05-21", "2026-06-22")
        self.assertEqual(who, "Sandro Firmino")
        self.assertEqual(durante, ["André Felipe Vale da Silva", "Sandro Firmino"])

    def test_change_on_the_last_day_counts_and_the_next_day_does_not(self):
        changes = heranca.assignee_changes([
            {"t": "2026-04-22T08:00:00.000-0300", "items": [{"field": "assignee", "from": "", "to": "Cauã Dias"}]},
            {"t": "2026-05-21T18:30:00.000-0300", "items": [{"field": "assignee", "from": "Cauã Dias", "to": "Sandro Firmino"}]},
            {"t": "2026-05-22T09:00:00.000-0300", "items": [{"field": "assignee", "from": "Sandro Firmino", "to": "André Felipe Vale da Silva"}]},
        ])
        who, durante = heranca.assignee_during(changes, "2026-04-22", "2026-05-21")
        self.assertEqual(who, "Sandro Firmino")
        self.assertEqual(durante, ["Cauã Dias", "Sandro Firmino"])

    def test_no_changelog_does_not_invent_the_current_assignee(self):
        self.assertEqual(heranca.assignee_during([], "2026-04-22", "2026-05-21"), ("", []))

    def test_sprint_items_do_not_become_assignees(self):
        changes = heranca.assignee_changes([
            {"t": "2026-04-25T10:00:00.000-0300", "items": [
                {"field": "Sprint", "fieldId": "customfield_10020", "from": "", "to": "quadro Sprint 1"},
            ]},
        ])
        self.assertEqual(changes, [])
        self.assertEqual(heranca.first_sprint_day([
            {"t": "2026-04-25T10:00:00.000-0300", "items": [
                {"field": "Sprint", "fieldId": "customfield_10020", "from": "", "to": "quadro Sprint 1"},
            ]},
        ], "2026-04-22"), "2026-04-25")

    def test_report_uses_the_active_sprint_and_keeps_justification(self):
        cards = [
            card("PI2-2", ["quadro Sprint 1", "Quadro Sprint 2", "Quadro Sprint 8"]),
            card("PI2-9", ["Quadro Sprint 8"], status="Tarefas pendentes", cat="new"),
            {"k": "PI2-294", "s": "Portal IDESP", "t": "Epic", "sps": ["Quadro Sprint 8"], "st": "", "cat": "", "a": "", "c": "2026-01-01"},
        ]
        comments = {"PI2-2": [
            {"who": "Cauã Dias", "t": "2026-06-02T14:00:00.000-0300", "text": "faltou a base do município"},
            {"who": "Cauã Dias", "t": "2026-11-26T14:00:00.000-0300", "text": "comentário da sprint atual"},
        ]}
        report = heranca.build(
            cards, SPRINTS, "Quadro Sprint 8",
            {"PI2-2": self.changelog()}, comments,
            {"PI2-2": "depende de homologação"}, "2026-11-29",
        )
        self.assertEqual(report["activeSprint"]["id"], 487)
        self.assertEqual(report["counts"], {"naSprint": 2, "herdados": 1, "abertos": 1})
        row = report["cards"][0]
        self.assertEqual(row["k"], "PI2-2")
        self.assertEqual(row["epic"], "Portal IDESP")
        self.assertEqual(row["c"], "2026-03-31")
        self.assertEqual(row["entered"], "2026-04-22")
        self.assertEqual([s["who"] for s in row["sprints"]], ["André Felipe Vale da Silva", "Sandro Firmino"])
        self.assertEqual(row["sprints"][0]["texto"], "depende de homologação")
        self.assertIn("faltou a base do município", row["sprints"][1]["texto"])
        self.assertIn("Campo: depende de homologação", row["sprints"][1]["texto"])
        self.assertNotIn("comentário da sprint atual", row["sprints"][1]["texto"])
        self.assertNotIn("PI2-9", [c["k"] for c in report["cards"]])

    def test_active_sprint_is_not_hardcoded(self):
        sprints = [
            {"id": 238, "name": "quadro Sprint 1", "state": "closed", "start": "2026-04-22", "end": "2026-05-21"},
            {"id": 999, "name": "Quadro Sprint 9", "state": "active", "start": "2026-12-20", "end": "2027-01-20"},
        ]
        cards = [card("PI2-3", ["quadro Sprint 1", "Quadro Sprint 9"], created="2026-04-01")]
        report = heranca.build(cards, sprints, "", {}, {}, {}, "2026-12-21")
        self.assertEqual(report["activeSprint"]["name"], "Quadro Sprint 9")
        self.assertEqual(report["cards"][0]["k"], "PI2-3")
        self.assertEqual(report["cards"][0]["sprints"][0]["name"], "quadro Sprint 1")
        self.assertEqual(report["cards"][0]["sprints"][0]["texto"], heranca.SEM)


if __name__ == "__main__":
    unittest.main()
