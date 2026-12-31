"""try/check.js, the copy of the rules that runs in the browser, has to say the same as repo_quick_check.py."""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import repo_quick_check as rqc  # noqa: E402

NOW = "2026-12-25T12:00:00Z"
NAMES = ["a/b", " a/b.git ", "a/b/", "https://github.com/a/b/issues?q=1", "HTTPS://WWW.GitHub.com/a/b.git", "git@GitHub.com:a/b.git",
         "GIT@github.com:a/b", "ssh://git@github.com/a/b", "github.com/a", "a", "", "https://gitlab.com/a/b", "a/b c", "\u00e1/b"]
BASE = {"full_name": "a/b", "created_at": "2020-01-01T00:00:00Z", "pushed_at": "2026-12-20T13:00:00Z", "stargazers_count": 50,
        "open_issues_count": 3, "archived": False, "license": {"spdx_id": "MIT"}, "default_branch": "main"}
CHANGES = [{}, {"license": None}, {"license": {"spdx_id": "NOASSERTION"}}, {"archived": True}, {"pushed_at": None},
           {"pushed_at": "2025-12-25T12:00:00Z"}, {"pushed_at": "2025-12-24T12:00:00Z"}, {"pushed_at": "2025-12-24T12:00:01Z"},
           {"stargazers_count": 500, "created_at": "2026-10-27T12:00:00Z"}, {"stargazers_count": 500, "created_at": "2026-10-26T12:00:00Z"},
           {"last_commit": "2022-03-13T10:00:00Z"}, {"last_commit": "2025-12-25T12:00:00Z"}, {"last_commit": "2025-12-24T12:00:00Z"},
           {"last_commit": "2022-03-13T10:00:00Z", "pushed_at": "2023-01-01T00:00:00Z"}, {"stargazers_count": 9}, {"stargazers_count": 10}, {"stargazers_count": 9, "created_at": "2026-11-25T12:00:00Z"},
           {"stargazers_count": 9, "created_at": "2026-11-24T12:00:00Z"},
           {"stargazers_count": 0, "license": None, "archived": True, "pushed_at": "2021-01-01T00:00:00Z"},
           {"stargazers_count": 499, "created_at": "2026-12-25T11:00:00Z"}, {"created_at": "2026-11-25T12:00:00Z"}, {"created_at": "2026-11-24T12:00:00Z"},
           *({"parent": {"full_name": "c/b", "stargazers_count": p, "archived": False}, "source": {"full_name": "d/b", "stargazers_count": s, "archived": True}}
             for p, s in ((50, 50), (49, 49), (9000, 3), (3, 9000), (0, 0)))]
JS = """
import { assess, parseRepo, render } from %s;
const { names, repos, now } = JSON.parse(process.argv[1]);
console.log(JSON.stringify({ names: names.map(parseRepo), answers: repos.map((r) => { const a = assess(r, new Date(now)); return [render(a), a]; }) }));
"""


@unittest.skipUnless(shutil.which("node"), "needs node")
class SameAnswers(unittest.TestCase):
    def test_browser_and_command_agree(self):
        repos = [{**BASE, **c} for c in CHANGES]
        code = JS % json.dumps((ROOT / "try" / "check.js").as_uri())
        run = subprocess.run(["node", "--input-type=module", "-e", code, json.dumps({"names": NAMES, "repos": repos, "now": NOW})],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        got, now = json.loads(run.stdout), datetime(2026, 12, 25, 12, tzinfo=timezone.utc)
        for name, js in zip(NAMES, got["names"]):
            with self.subTest(name=name):
                self.assertEqual(js, list(rqc.parse_repo(name) or []) or None)
        for repo, (line, js) in zip(repos, got["answers"]):
            with self.subTest(repo=repo):
                self.assertEqual(js, rqc.assess(repo, now))
                self.assertEqual(line, rqc.render(js))

    def test_browser_and_command_give_the_same_reason_for_a_403(self):
        cases = [("Repository access blocked", "42"), ("Two\n  lines", "42"), ("API rate limit exceeded for 1.2.3.4", "42"),
                 ("You have exceeded a secondary rate limit", "42"), ("Repository access blocked", "0"), (None, "42")]
        code = """import { refusal } from %s;
console.log(JSON.stringify(JSON.parse(process.argv[1]).map(([m, left]) => refusal(m === null ? {} : { message: m }, left))));""" % json.dumps((ROOT / "try" / "check.js").as_uri())
        run = subprocess.run(["node", "--input-type=module", "-e", code, json.dumps(cases)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        for (message, left), js in zip(cases, json.loads(run.stdout)):
            with self.subTest(message=message, left=left):
                e = io.BytesIO(json.dumps({} if message is None else {"message": message}).encode())
                e.headers = {"X-RateLimit-Remaining": left}
                self.assertEqual(js, rqc.refusal(e))

    def test_browser_and_command_blame_the_rate_limit_in_the_same_cases(self):
        cases = [(status, message, left) for status in (403, 404, 429, 500) for left in ("0", "42")
                 for message in ("Not Found", "You have exceeded a secondary rate limit", None)]
        code = """import { hint } from %s;
console.log(JSON.stringify(JSON.parse(process.argv[1]).map(([s, m, left]) => hint(s, m === null ? null : { message: m }, left))));""" % json.dumps((ROOT / "try" / "check.js").as_uri())
        run = subprocess.run(["node", "--input-type=module", "-e", code, json.dumps(cases)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        for (status, message, left), js in zip(cases, json.loads(run.stdout)):
            with self.subTest(status=status, message=message, left=left):
                body = io.BytesIO(b"" if message is None else json.dumps({"message": message}).encode())
                error, out = urllib.error.HTTPError("https://api.github.com/", status, "", {"X-RateLimit-Remaining": left}, body), io.StringIO()
                with mock.patch.object(rqc, "fetch", side_effect=error), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    rqc.main(["a/b"])
                self.assertEqual("(API rate limit" in js, "(API rate limit" in out.getvalue(), out.getvalue())
                self.assertEqual("(it does not exist" in js, status == 404)


    def test_the_page_does_not_say_ok_without_the_date_of_the_last_commit(self):
        commit = lambda date: [{"commit": {"committer": {"date": date}}}]
        cases = [[200, commit("2020-02-02T00:00:00Z")], [409, {}], [403, {}], [500, None], [200, []], [200, {}], [200, commit(None)], [200, commit("soon")]]
        code = """const at = { in: { value: "a/b" }, out: {}, form: { addEventListener: (_, f) => { at.ask = f; } } };
globalThis.document = { getElementById: (id) => at[id] };
await import(%s);
const seen = [], [data, cases] = JSON.parse(process.argv[1]);
for (const [status, body] of cases) {
  globalThis.fetch = async (url) => url.includes("/commits") ? new Response(JSON.stringify(body), { status }) : Response.json(data);
  await at.ask({ preventDefault() {} });
  seen.push(at.out.textContent.slice(0, 27));
}
console.log(JSON.stringify(seen));""" % json.dumps((ROOT / "try" / "try.js").as_uri())
        now = datetime.now(timezone.utc).isoformat()
        run = subprocess.run(["node", "--input-type=module", "-e", code, json.dumps([{**BASE, "pushed_at": now}, cases])], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        no_date = "FAIL a/b: GitHub did not ans"[:27]
        self.assertEqual(json.loads(run.stdout), ["WARN no commit on main for "[:27], "OK a/b \u00b7 license MIT \u00b7 last"[:27], "FAIL a/b: HTTP 403 (API rat", "FAIL a/b: HTTP 500"] + [no_date] * 4)


if __name__ == "__main__":
    unittest.main()
