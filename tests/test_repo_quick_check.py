import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
import urllib.error
from unittest import mock
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import repo_quick_check as rqc

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
last_commit = rqc.last_commit


def setUpModule():  # only LastCommit asks for it
    patch = mock.patch.object(rqc, "last_commit", return_value=None); patch.start(); unittest.addModuleCleanup(patch.stop)


def repo(**kw):
    base = {
        "full_name": "o/r",
        "pushed_at": "2026-11-30T00:00:00Z",
        "created_at": "2024-01-01T00:00:00Z",
        "license": {"spdx_id": "MIT"},
        "stargazers_count": 120,
        "open_issues_count": 4,
        "archived": False,
        "default_branch": "main",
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

    def test_accepts_ssh_forms(self):
        for text in ("git@github.com:octo/repo.git", "git@github.com:octo/repo", "ssh://git@github.com/octo/repo.git", "ssh://git@github.com/octo/repo"):
            self.assertEqual(rqc.parse_repo(text), ("octo", "repo"), text)

    def test_rejects_other_ssh_hosts(self):
        for text in ("git@gitlab.com:o/r.git", "ssh://git@gitlab.com/o/r.git", "git@evilgithub.com:o/r.git",
                     "git@github.com.evil.com:o/r.git", "ssh://git@github.com.evil.com/o/r"):
            self.assertIsNone(rqc.parse_repo(text), text)

    def test_rejects_other_hosts(self):
        for text in ("https://gitlab.com/o/r", "evilgithub.com/o/r", "https://evilgithub.com/o/r",
                     "github.com.evil.com/o/r", "https://github.com@evil.com/o/r", "https://evil.com/github.com/o/r"):
            self.assertIsNone(rqc.parse_repo(text), text)

    def test_host_without_repo_is_not_a_slug(self):
        self.assertIsNone(rqc.parse_repo("github.com/o"))

    def test_scheme_and_host_are_case_insensitive(self):
        self.assertEqual(rqc.parse_repo("HTTPS://GitHub.com/o/r"), ("o", "r"))


class Assess(unittest.TestCase):
    def test_healthy_repo_has_no_warnings(self):
        self.assertEqual(rqc.assess(repo(), NOW)["warnings"], [])

    def test_missing_license(self):
        self.assertIn("unclear license: GitHub found none", rqc.assess(repo(license=None), NOW)["warnings"])
        self.assertIn("unclear license: there is one, but GitHub does not recognize it, so read it", rqc.assess(repo(license={"spdx_id": "NOASSERTION"}), NOW)["warnings"])

    def test_archived_and_stale(self):
        w = rqc.assess(repo(archived=True, pushed_at="2024-06-01T00:00:00Z"), NOW)["warnings"]
        self.assertIn("archived", w)
        self.assertTrue(any(x.startswith("no push for") for x in w))

    def test_suspicious_growth(self):
        w = rqc.assess(repo(created_at="2026-11-20T00:00:00Z", stargazers_count=900), NOW)["warnings"]
        self.assertTrue(any("suspicious" in x for x in w))

    def test_little_adoption(self):
        self.assertIn("little adoption", rqc.assess(repo(stargazers_count=3), NOW)["warnings"])

    def test_a_new_repository_is_not_ok(self):
        for created, stars, says in (("2026-12-05T00:00:00Z", 0, ["too new to judge: created on 2026-12-05"]), ("2026-11-06T00:00:00Z", 499, ["too new to judge: created on 2026-11-06"]),
                                     ("2026-11-05T00:00:00Z", 499, []), ("2026-11-05T00:00:00Z", 9, ["little adoption"]), ("2026-12-01T00:00:00Z", 500, ["500 stars in 5 days (suspicious growth)"])):
            with self.subTest(created=created, stars=stars):
                self.assertEqual(rqc.assess(repo(created_at=created, stargazers_count=stars), NOW)["warnings"], says)

    def test_a_fork_says_where_it_comes_from(self):
        def origin(name, stars, archived=False):
            return {"full_name": name, "stargazers_count": stars, "archived": archived}
        for parent, source, of, says in ((origin("a/b", 9000), origin("a/b", 9000), "a/b", ["fork of a/b (9000 stars)"]),
                                         (origin("a/b", 9000, True), origin("a/b", 9000, True), "a/b", ["fork of a/b (9000 stars, archived)"]),
                                         (origin("a/b", 120), origin("a/b", 120), "a/b", ["fork of a/b (120 stars)"]),
                                         (origin("a/b", 119), origin("a/b", 119), "a/b", []),  # the fork is the one people use
                                         (origin("c/b", 3), origin("a/b", 9000), "a/b", ["fork of a/b (9000 stars)"]),  # a fork of a fork
                                         (origin("c/b", 9000), origin("a/b", 3), "c/b", ["fork of c/b (9000 stars)"]),
                                         (None, None, None, [])):
            with self.subTest(parent=parent, source=source):
                result = rqc.assess(repo(fork=True, parent=parent, source=source), NOW)
                self.assertEqual((result["fork_of"], result["warnings"]), (of, says))
        self.assertIsNone(rqc.assess(repo(), NOW)["fork_of"])

    def test_render_prefix(self):
        self.assertTrue(rqc.render(rqc.assess(repo(), NOW)).startswith("OK o/r"))
        self.assertTrue(rqc.render(rqc.assess(repo(archived=True), NOW)).startswith("WARN archived"))


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = rqc.main(argv)
    return code, out.getvalue()


def http_error(code):
    return urllib.error.HTTPError("https://api.github.com/repos/o/r", code, "x", {}, None)


class TokenEnv(unittest.TestCase):
    def auth_header(self, env):
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = b"{}"
            rqc.fetch("o", "r")
        self.assertEqual(urlopen.call_args[0][0].full_url, "https://api.github.com/repos/o/r")
        return urlopen.call_args[0][0].get_header("Authorization")

    def test_gh_token_fallback(self):
        self.assertEqual(self.auth_header({"GH_TOKEN": "abc"}), "Bearer abc")

    def test_github_token_wins(self):
        self.assertEqual(self.auth_header({"GITHUB_TOKEN": "one", "GH_TOKEN": "two"}), "Bearer one")


class Cli(unittest.TestCase):
    def test_usage(self):
        self.assertEqual(run([])[0], 2)

    def test_help_prints_usage_and_exits_zero(self):
        for flag in ("--help", "-h"):
            code, out = run([flag])
            self.assertEqual(code, 0)
            self.assertIn("repo-quick-check", out)

    def test_unknown_flag_is_a_usage_error(self):
        code, out = run(["--verbose"])
        self.assertEqual(code, 2)
        self.assertIn("repo-quick-check", out)

    def test_help_still_wins_with_json(self):
        self.assertEqual(run(["--json", "--help"])[0], 0)

    def test_bad_input(self):
        self.assertEqual(run(["not a repo"]), (1, "FAIL not a GitHub repository\n"))

    def test_run_as_a_program(self):
        for args, code, says in ((["not a repo"], 1, "FAIL not a GitHub repository\n"), (["--help"], 0, rqc.__doc__.strip() + "\n"), ([], 2, rqc.__doc__.strip() + "\n")):
            done = subprocess.run([sys.executable, rqc.__file__, *args], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual((done.returncode, done.stdout), (code, says), args)

    def test_rate_limit_hint(self):
        with mock.patch.object(rqc, "fetch", side_effect=http_error(403)):
            code, out = run(["o/r"])
        self.assertEqual(code, 1)
        self.assertIn("HTTP 403", out)
        self.assertIn("GITHUB_TOKEN", out)

    def test_403_that_is_not_the_rate_limit_shows_the_reason(self):
        def answer(message, remaining):
            body = io.BytesIO(json.dumps({"message": message}).encode())
            return urllib.error.HTTPError("https://api.github.com/repos/o/r", 403, "x", {"X-RateLimit-Remaining": remaining}, body)
        for message, remaining, limit in (("Repository access blocked", "4999", False), ("API rate limit exceeded for 192.0.2.1.", "0", True),
                                          ("You have exceeded a secondary rate limit.", "4999", True), ("Forbidden", "0", True)):
            with self.subTest(message=message), mock.patch.object(rqc, "fetch", side_effect=answer(message, remaining)):
                code, out = run(["o/r"])
                self.assertEqual(code, 1)
                self.assertEqual("API rate limit: retry later" in out, limit, out)
                if not limit:
                    self.assertEqual(out, f"FAIL o/r: HTTP 403 ({message})\n")

    def test_bad_token_hint(self):
        with mock.patch.object(rqc, "fetch", side_effect=http_error(401)):
            code, out = run(["o/r"])
        self.assertEqual(code, 1)
        self.assertIn("HTTP 401", out)
        self.assertIn("GITHUB_TOKEN", out)

    def test_not_found(self):
        with mock.patch.object(rqc, "fetch", side_effect=http_error(404)):
            code, out = run(["o/r"])
        self.assertEqual((code, out.strip()), (1, "FAIL o/r: HTTP 404"))

    def test_network_error(self):
        with mock.patch.object(rqc, "fetch", side_effect=urllib.error.URLError("down")):
            self.assertEqual(run(["o/r"]), (1, "FAIL o/r: URLError: down\n"))

    def test_a_broken_token_is_never_printed(self):
        """A line break inside the token makes Python refuse the header, and the text of that error has the token in it."""
        for args in (["o/r"], ["o/r", "--json"]):
            with mock.patch.dict(rqc.os.environ, {"GITHUB_TOKEN": "ghp_secret\npart"}, clear=True):
                code, out = run(args)
            self.assertEqual(code, 1)
            self.assertIn("ValueError", out)
            self.assertNotIn("secret", out)

    def test_json_output_and_ok_exit(self):
        with mock.patch.object(rqc, "fetch", return_value=repo(pushed_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))):
            code, out = run(["o/r", "--json"])
        self.assertEqual(code, 0)
        self.assertIn('"warnings": []', out)


class AsciiStdout(unittest.TestCase):
    def test_ascii_terminal_does_not_crash(self):
        raw = io.BytesIO()
        ascii_out = io.TextIOWrapper(raw, encoding="ascii", errors="strict")
        with mock.patch.object(rqc, "fetch", return_value=repo()), mock.patch.object(sys, "stdout", ascii_out):
            rqc.main(["o/r"])
            ascii_out.flush()
        self.assertIn(b"o/r", raw.getvalue())
class NonAscii(unittest.TestCase):
    def test_non_ascii_names_are_rejected_without_a_request(self):
        self.assertIsNone(rqc.parse_repo("o/caf\u00e9"))
        with mock.patch.object(rqc, "fetch", side_effect=AssertionError("no request")):
            self.assertEqual(run(["o/caf\u00e9"]), (1, "FAIL not a GitHub repository\n"))
class NeverPushed(unittest.TestCase):
    def test_null_pushed_at_does_not_crash(self):
        with mock.patch.object(rqc, "fetch", return_value=repo(pushed_at=None, stargazers_count=0)):
            code, out = run(["o/r"])
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("WARN"), out)
    def test_null_pushed_at_counts_idle_time_from_created_at(self):
        old = "2024-01-01T00:00:00Z"   # more than 365 days before NOW
        never, at_creation, recent = (rqc.assess(repo(created_at=old, pushed_at=p), NOW)["warnings"] for p in (None, old, "2026-11-30T00:00:00Z"))
        self.assertEqual(never, at_creation)
        self.assertIn(f"no push for {(NOW - datetime(2024, 1, 1, tzinfo=timezone.utc)).days} days", never)
        self.assertFalse(any(w.startswith("no push") for w in recent), recent)
    def test_null_pushed_at_reports_last_push_unknown(self):
        self.assertIsNone(rqc.assess(repo(pushed_at=None), NOW)["last_push"])
        with mock.patch.object(rqc, "fetch", return_value=repo(pushed_at=None)):
            self.assertIn("last push unknown", run(["o/r"])[1])
    def test_missing_pushed_at_is_still_an_error(self):
        data = repo(); del data["pushed_at"]
        with self.assertRaises(KeyError):
            rqc.assess(data, NOW)



class LastCommit(unittest.TestCase):
    """GitHub's pushed_at counts every branch: a bot can push to a project that nobody has touched for years."""
    def test_a_push_to_another_branch_does_not_hide_an_old_default_branch(self):
        old = repo(last_commit="2022-03-13T10:00:00Z", default_branch="master")
        self.assertEqual(rqc.assess(old, NOW)["warnings"], ["no commit on master for 1728 days"])
        self.assertEqual(rqc.assess(old, NOW)["last_commit"], "2022-03-13")
        self.assertEqual(rqc.assess(repo(last_commit="2026-06-01T00:00:00Z"), NOW)["warnings"], [])
        self.assertEqual(rqc.assess(repo(last_commit=None), NOW)["warnings"], [])
        old["pushed_at"] = "2023-01-01T00:00:00Z"
        self.assertEqual(rqc.assess(old, NOW)["warnings"], ["no push for 1435 days"])  # said once

    def test_it_is_asked_to_github(self):
        answer = [{"commit": {"committer": {"date": "2022-03-13T10:00:00Z"}}}]
        with mock.patch("urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(answer).encode()
            self.assertEqual(last_commit("o", "r"), "2022-03-13T10:00:00Z")
        self.assertEqual(urlopen.call_args[0][0].full_url, "https://api.github.com/repos/o/r/commits?per_page=1")
        with mock.patch("urllib.request.urlopen", side_effect=http_error(409)):
            self.assertIsNone(last_commit("o", "r"))  # an empty repository
        for answer in ([], {}, [{"commit": {"committer": {"date": None}}}], [{"commit": {"committer": {"date": "soon"}}}]):
            with mock.patch.object(rqc, "fetch", side_effect=[repo(), answer]), mock.patch.object(rqc, "last_commit", last_commit):
                code, out = run(["o/r"])
            self.assertEqual((code, out[:9]), (1, "FAIL o/r:"), answer)

    def test_a_failure_there_is_not_an_ok(self):
        with mock.patch.object(rqc, "fetch", return_value=repo()), mock.patch.object(rqc, "last_commit", side_effect=http_error(403)):
            code, out = run(["o/r"])
        self.assertEqual(code, 1); self.assertTrue(out.startswith("FAIL o/r: HTTP 403"), out)


class JsonFailures(unittest.TestCase):
    def check(self, argv, name, error):
        code, out = run(argv)
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertEqual(data["repo"], name)
        self.assertIn(error, data["error"])
        self.assertEqual(data["warnings"], ["check failed: " + data["error"]])  # an empty or missing list would read as a clean repository

    def test_bad_input(self):
        self.check(["--json", "not a repo"], None, "not a GitHub repository")

    def test_http_and_network_errors(self):
        for exc, error in ((http_error(404), "HTTP 404"), (urllib.error.URLError("down"), "URLError")):
            with mock.patch.object(rqc, "fetch", side_effect=exc):
                self.check(["o/r", "--json"], "o/r", error)


class TokenTest(unittest.TestCase):
    def sent(self, **env):
        """The Authorization header that reaches the connection; nothing leaves the machine."""
        seen, conn = {}, rqc.urllib.request.http.client.HTTPSConnection
        real = conn.putheader

        def putheader(self, name, *values):  # the real one refuses a line break
            real(self, name, *values); seen[name] = values[0]
        with mock.patch.dict(os.environ, env), mock.patch.object(conn, "putheader", putheader), \
             mock.patch.object(conn, "connect", side_effect=OSError("no network")):
            for k in {"GITHUB_TOKEN", "GH_TOKEN"} - set(env):
                os.environ.pop(k, None)
            with self.assertRaises(rqc.urllib.error.URLError):
                rqc.fetch("o", "r")
        return seen.get("Authorization")

    def test_line_break_around_the_token_is_ignored(self):
        for value in ("abc", "abc\n", "abc\r", "abc\r\n", " abc "):
            with self.subTest(value):
                self.assertEqual(self.sent(GITHUB_TOKEN=value), "Bearer abc")
        self.assertEqual(self.sent(GITHUB_TOKEN="\r\n", GH_TOKEN="abc\n"), "Bearer abc")  # blank counts as not set
        self.assertIsNone(self.sent(GITHUB_TOKEN="\n"))


if __name__ == "__main__":
    unittest.main()
