#!/usr/bin/env python3
"""repo-quick-check OWNER/REPO | URL [--json]

Quick sanity check of a GitHub repository before you adopt it, using the
public REST API. Says if it is a fork of a repository with as many stars or more, or too new to judge, and looks
at license, last push, last commit on the default branch, archive state, open issues and star growth versus age. Set GITHUB_TOKEN (or GH_TOKEN) to raise the API rate limit.

Exit codes: 0 = OK, 1 = warnings or failure, 2 = usage error.
Growth is the current star total against the repository's age, not star history.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

SLUG_RE = re.compile(r"^([\w-]+)/([\w.-]+?)(?:\.git)?/?$", re.ASCII)
URL_RE = re.compile(r"^(?i:https?://)?(?i:www\.)?(?i:github\.com)/([\w-]+)/([\w.-]+?)(?:\.git)?(?:[/?#].*)?$", re.ASCII)
# the two forms `git remote -v` prints for an SSH clone; github.com only
SSH_RE = re.compile(r"^(?:git@(?i:github\.com):|ssh://git@(?i:github\.com)/)([\w-]+)/([\w.-]+?)(?:\.git)?/?$", re.ASCII)


def parse_repo(text):
    text = text.strip()
    m = SLUG_RE.match(text) or URL_RE.match(text) or SSH_RE.match(text)
    return m.groups() if m else None


def fetch(owner, repo, path=""):
    headers = {"User-Agent": "repo-quick-check", "Accept": "application/vnd.github+json"}
    # a secret pasted with its line break, or a .env file with CRLF, is not a valid header value
    token = os.environ.get("GITHUB_TOKEN", "").strip() or os.environ.get("GH_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"https://api.github.com/repos/{owner}/{repo}{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def last_commit(owner, repo):
    """Date of the last commit on the default branch, or None if the repository is empty. `pushed_at` counts every branch, also those of bots."""
    try:
        date = fetch(owner, repo, "/commits?per_page=1")[0]["commit"]["committer"]["date"]
        _date(date)  # an answer without a date is a failure, not an OK
        return date
    except urllib.error.HTTPError as e:
        if e.code == 409:  # empty repository
            return None
        raise


def refusal(e):
    """GitHub's own reason for a 403, or "" if it is the rate limit or gives none."""
    try:
        message = " ".join(json.load(e)["message"].split())
        limited = e.headers.get("X-RateLimit-Remaining") == "0" or "rate limit" in message.lower()
    except Exception:  # no body, or not the JSON the API sends
        return ""
    return "" if limited else message


def _date(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def assess(data, now=None):
    now = now or datetime.now(timezone.utc)
    created = _date(data["created_at"])
    # when pushed_at is null, measure inactivity from created_at
    pushed = _date(data["pushed_at"]) if data["pushed_at"] is not None else None
    idle_days = (now - (pushed or created)).days
    age_days = (now - created).days
    commit = data.get("last_commit")
    license_id = (data.get("license") or {}).get("spdx_id") or "NONE"
    stars = data.get("stargazers_count", 0)
    # GitHub sends both only for a fork: the repository it was made from, and the first of the chain
    origins = [r for r in (data.get("parent"), data.get("source")) if r]
    original = max(origins, key=lambda r: r["stargazers_count"], default=None)
    warnings = []
    if original and original["stargazers_count"] >= stars:  # with more stars than the original, the fork is the one people use
        warnings.append(f"fork of {original['full_name']} ({original['stargazers_count']} stars{', archived' if original.get('archived') else ''})")
    if license_id == "NONE":
        warnings.append("unclear license: GitHub found none")
    elif license_id == "NOASSERTION":  # curl, Node.js and PostgreSQL, for example: a license of their own, or more than one
        warnings.append("unclear license: there is one, but GitHub does not recognize it, so read it")
    if data.get("archived"):
        warnings.append("archived")
    if idle_days > 365:
        warnings.append(f"no push for {idle_days} days")
    elif commit and (now - _date(commit)).days > 365:
        warnings.append(f"no commit on {data['default_branch']} for {(now - _date(commit)).days} days")
    if stars >= 500 and age_days < 60:
        warnings.append(f"{stars} stars in {age_days} days (suspicious growth)")
    elif age_days <= 30:
        warnings.append(f"too new to judge: created on {created.date().isoformat()}")
    elif stars < 10:
        warnings.append("little adoption")
    return {
        "repo": data.get("full_name"),
        "fork_of": original["full_name"] if original else None,
        "license": license_id,
        "last_push": pushed.date().isoformat() if pushed else None,
        "last_commit": commit[:10] if commit else None,
        "open_issues": data.get("open_issues_count"),
        "stars": stars,
        "age_days": age_days,
        "warnings": warnings,
    }


def render(result):
    summary = (
        f"{result['repo']} · license {result['license']} · last push {result['last_push'] or 'unknown'}"
        f" · issues+PRs {result['open_issues']} · stars {result['stars']} · age {result['age_days']} d"
    )
    if result["warnings"]:
        return "WARN " + "; ".join(result["warnings"]) + " · " + summary
    return "OK " + summary


def fail(repo, error, hint="", as_json=False):
    if as_json:
        # with no "warnings", `jq '.warnings | length'` prints 0, as for a clean repository
        print(json.dumps({"repo": repo, "error": error + hint, "warnings": ["check failed: " + error + hint]}))
    else:
        print(f"FAIL {repo}: {error}{hint}" if repo else f"FAIL {error}")
    return 1


def main(argv):
    # Under LC_ALL=C or PYTHONUTF8=0 stdout may be ASCII; never crash on the "·" separator.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if any(a in ("-h", "--help") for a in args):
        print(__doc__.strip())
        return 0
    if len(args) != 1 or args[0].startswith("-"):  # a flag we do not know is not a repository name
        print(__doc__.strip())
        return 2
    parsed = parse_repo(args[0])
    if not parsed:
        return fail(None, "not a GitHub repository", as_json=as_json)
    owner, repo = parsed
    try:
        data = fetch(owner, repo)
        data["last_commit"] = last_commit(owner, repo)
    except urllib.error.HTTPError as e:
        hint = " (API rate limit: retry later or set GITHUB_TOKEN or GH_TOKEN)" if e.code in (403, 429) else ""
        if e.code == 403 and (reason := refusal(e)):
            hint = f" ({reason})"
        if e.code == 401:
            hint = " (bad or expired GITHUB_TOKEN or GH_TOKEN: fix it or unset it)"
        return fail(f"{owner}/{repo}", f"HTTP {e.code}", hint, as_json)
    except urllib.error.URLError as e:
        return fail(f"{owner}/{repo}", f"URLError: {e.reason}", as_json=as_json)
    except Exception as e:  # only the type: the text of a refused header has the token in it
        return fail(f"{owner}/{repo}", type(e).__name__, as_json=as_json)
    result = assess(data)
    print(json.dumps(result) if as_json else render(result))
    return 1 if result["warnings"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
