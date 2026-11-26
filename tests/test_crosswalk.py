import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import history
import lib
import crosswalk


class KeyTests(unittest.TestCase):
    def test_separators_and_path(self):
        known = ["PI2-384", "PI2-252", "PI2-8", "TASK-079"]
        self.assertEqual(lib.find_keys("feature/20261119/PI2-384", known), ["PI2-384"])
        self.assertEqual(lib.find_keys("Feature/pi2 252", known), ["PI2-252"])
        self.assertEqual(lib.find_keys("PI2_384", known), ["PI2-384"])
        self.assertEqual(lib.find_keys("pi2-384", known), ["PI2-384"])
        self.assertEqual(lib.find_keys("espelho TASK-079 no texto", known), ["TASK-079"])
        self.assertEqual(lib.find_keys("Fix/pi2 8 viewrule lock", known), ["PI2-8"])

    def test_boundaries_and_unknown(self):
        known = ["PI2-384"]
        self.assertEqual(lib.find_keys("somethingPI2-384", known), [])
        self.assertEqual(lib.find_keys("página 5", known), [])
        self.assertEqual(lib.find_keys("US-15 no commit", known), [])
        self.assertEqual(lib.first_key("merge: PI2-10"), "PI2-10")

    def test_glued_only_when_unambiguous(self):
        self.assertEqual(lib.find_keys("fecha PI2384", ["PI2-384"]), ["PI2-384"])
        self.assertEqual(lib.find_keys("fecha PI2384", ["PI2-384", "PI23-84"]), [])
        self.assertEqual(lib.find_keys("fecha PI2384"), [])

    def test_pr_head_and_commit_sha(self):
        repos = {"ge21gt-repo/idesp-visualizador-ui": {
            "plat": "idesp",
            "commits": [{
                "sha": "e7138d4", "shaFull": "e7138d41c85f5c0bd09345f003a29c7c7c963911",
                "who": "André", "login": "andrefelipevsilva", "date": "2026-11-19T15:33:18Z",
                "message": "fix: paginação do catálogo além da página 5",
                "url": "https://github.com/ge21gt-repo/idesp-visualizador-ui/commit/e7138d4",
            }],
            "prs": [{
                "number": 419, "title": "fix: paginação do catálogo além da página 5",
                "body": "sem chave", "head": "feature/20261119/PI2-384",
                "headSha": "e7138d41c85f5c0bd09345f003a29c7c7c963911",
                "user": "andrefelipevsilva", "created": "2026-11-19T15:34:06Z",
                "merged": "2026-11-19T15:34:37Z", "closed": "",
                "url": "https://github.com/ge21gt-repo/idesp-visualizador-ui/pull/419",
            }],
            "issues": [], "runs": [], "releases": [],
        }}
        events = history.github_events(repos, ["PI2-384"])
        by_id = {e["id"]: e["key"] for e in events}
        self.assertEqual(by_id["gh:pr:ge21gt-repo/idesp-visualizador-ui:419:open"], "PI2-384")
        self.assertEqual(by_id["gh:commit:ge21gt-repo/idesp-visualizador-ui:e7138d4"], "PI2-384")

    def test_relink_from_titles_and_merge_commits(self):
        cards = [
            {"k": "PI2-384", "orig": None, "gh": None, "p": "simm", "s": "paginação"},
            {"k": "PI2-252", "orig": "TASK-079", "gh": None, "p": "simm", "s": "campos"},
        ]
        events = [
            {"id": "gh:pr:ge21gt-repo/idesp-visualizador-ui:419:open", "src": "github", "kind": "pr",
             "t": "2026-11-19T15:34:06Z", "key": "", "sum": "fix: paginação do catálogo além da página 5",
             "detail": "fix: paginação do catálogo além da página 5", "repo": "ge21gt-repo/idesp-visualizador-ui",
             "url": "https://github.com/ge21gt-repo/idesp-visualizador-ui/pull/419", "who": "André"},
            {"id": "gh:pr:ge21gt-repo/idesp-visualizador-ui:419:merge", "src": "github", "kind": "pr",
             "t": "2026-11-19T15:34:37Z", "key": "", "sum": "fix: paginação do catálogo além da página 5",
             "detail": "", "repo": "ge21gt-repo/idesp-visualizador-ui",
             "url": "https://github.com/ge21gt-repo/idesp-visualizador-ui/pull/419", "who": "André"},
            {"id": "gh:commit:ge21gt-repo/idesp-visualizador-ui:c0033ea", "src": "github", "kind": "commit",
             "t": "2026-11-19T15:34:37Z", "key": "", "sum": "Merge pull request #419 from ge21gt-repo/feature/20261119/PI2-384",
             "detail": "", "repo": "ge21gt-repo/idesp-visualizador-ui", "url": "https://github.com/x/commit/c0033ea"},
            {"id": "gh:commit:ge21gt-repo/idesp-visualizador-ui:e7138d4", "src": "github", "kind": "commit",
             "t": "2026-11-19T15:33:18Z", "key": "", "sum": "fix: paginação do catálogo além da página 5",
             "detail": "", "repo": "ge21gt-repo/idesp-visualizador-ui", "url": "https://github.com/x/commit/e7138d4"},
            {"id": "gh:pr:ge21gt-repo/idesp-simm-front:571:open", "src": "github", "kind": "pr",
             "t": "2026-11-19T15:34:51Z", "key": "", "sum": "update visualizador", "detail": "",
             "repo": "ge21gt-repo/idesp-simm-front", "url": "https://github.com/ge21gt-repo/idesp-simm-front/pull/571", "who": "André"},
            {"id": "gh:commit:ge21gt-repo/idesp-simm-front:f6989c7", "src": "github", "kind": "commit",
             "t": "2026-11-19T15:38:37Z", "key": "", "sum": "Merge pull request #571 from ge21gt-repo/feature/20261119/PI2-384",
             "detail": "", "repo": "ge21gt-repo/idesp-simm-front", "url": "https://github.com/x/commit/f6989c7"},
            {"id": "gh:pr:ge21gt-repo/idesp-simm-api:238:open", "src": "github", "kind": "pr",
             "t": "2026-11-25T23:43:08Z", "key": "", "sum": "Feature/pi2 252", "detail": "",
             "repo": "ge21gt-repo/idesp-simm-api", "url": "https://github.com/ge21gt-repo/idesp-simm-api/pull/238", "who": "Sandro"},
            {"id": "gh:pr:ge21gt-repo/idesp-visualizador-api:147:open", "src": "github", "kind": "pr",
             "t": "2026-11-25T23:51:46Z", "key": "", "sum": "Feature/pi2 252", "detail": "branch feature/PI2-252",
             "repo": "ge21gt-repo/idesp-visualizador-api", "url": "https://github.com/ge21gt-repo/idesp-visualizador-api/pull/147", "who": "Sandro"},
            {"id": "gh:commit:ge21gt-repo/idesp-simm-api:abc1234", "src": "github", "kind": "commit",
             "t": "2026-11-25T23:40:00Z", "key": "", "sum": "TASK-079 ajuste", "detail": "",
             "repo": "ge21gt-repo/idesp-simm-api", "url": "https://github.com/x/commit/abc1234"},
        ]
        crosswalk.relink(cards, events)
        nums = {p["n"] for p in cards[0]["gh"]["prs"]}
        self.assertEqual(nums, {419, 571})
        shas = {c["sha"] for c in cards[0]["gh"]["commits"]}
        self.assertIn("e7138d4", shas)
        self.assertEqual({p["n"] for p in cards[1]["gh"]["prs"]}, {238, 147})
        self.assertTrue(any(c["sha"] == "abc1234" for c in cards[1]["gh"]["commits"]))
        self.assertEqual(events[2]["key"], "PI2-384")
        self.assertEqual(events[3]["key"], "PI2-384")


if __name__ == "__main__":
    unittest.main()
