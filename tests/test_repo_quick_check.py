import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import repo_quick_check as rqc

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def repo(**kw):
    base = {
        "full_name": "o/r",
        "pushed_at": "2026-11-30T00:00:00Z",
        "created_at": "2024-01-01T00:00:00Z",
        "license": {"spdx_id": "MIT"},
        "stargazers_count": 120,
        "open_issues_count": 4,
        "archived": False,
    }
    base.update(kw)
    return base


class ParseRepo(unittest.TestCase):
    def test_accepts_slug_url_and_git_suffix(self):
        for text in ("o/r", "https://github.com/o/r", "https://github.com/o/r.git", "https://github.com/o/r/"):
            self.assertEqual(rqc.parse_repo(text), ("o", "r"), text)

    def test_accepts_www_no_scheme_and_subpaths(self):
        for text in ("https://www.github.com/o/r", "github.com/o/r", "https://github.com/o/r/tree/main/src", "https://github.com/o/r?tab=readme"):
            self.assertEqual(rqc.parse_repo(text), ("o", "r"), text)

    def test_rejects_other_hosts(self):
        self.assertIsNone(rqc.parse_repo("https://gitlab.com/o/r"))


class Assess(unittest.TestCase):
    def test_healthy_repo_has_no_warnings(self):
        self.assertEqual(rqc.assess(repo(), NOW)["warnings"], [])

    def test_missing_license(self):
        self.assertIn("unclear license", rqc.assess(repo(license=None), NOW)["warnings"])

    def test_archived_and_stale(self):
        w = rqc.assess(repo(archived=True, pushed_at="2024-06-01T00:00:00Z"), NOW)["warnings"]
        self.assertIn("archived", w)
        self.assertTrue(any(x.startswith("no push for") for x in w))

    def test_suspicious_growth(self):
        w = rqc.assess(repo(created_at="2026-11-20T00:00:00Z", stargazers_count=900), NOW)["warnings"]
        self.assertTrue(any("suspicious" in x for x in w))

    def test_render_prefix(self):
        self.assertTrue(rqc.render(rqc.assess(repo(), NOW)).startswith("OK o/r"))
        self.assertTrue(rqc.render(rqc.assess(repo(archived=True), NOW)).startswith("WARN archived"))


class Cli(unittest.TestCase):
    def test_usage(self):
        self.assertEqual(rqc.main([]), 2)

    def test_bad_input(self):
        self.assertEqual(rqc.main(["not a repo"]), 1)


if __name__ == "__main__":
    unittest.main()
