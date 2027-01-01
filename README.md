![The GitHub page of react/create-react-app, with 103 thousand stars, and under it what repo-quick-check says: WARN, no push for 683 days](docs/repo-quick-check.webp)

English | [Español](README.es.md)

# repo-quick-check: a GitHub repo health checker

**Check if a GitHub repo is maintained before you use it.** One line says if it is a fork of a repository with as many stars or more, if it has a license, if somebody still works on it, and if there is a warning sign of fake stars: too many, too soon.

Paste this in a terminal, in any folder:

```sh
curl -fsSO https://mateopinto56-go.github.io/repo-quick-check/repo_quick_check.py &&
  python3 repo_quick_check.py react/create-react-app
```

It prints the line of the picture, with the figures of today. The warning is right: its owners [deprecated Create React App in February 2025](https://react.dev/blog/2025/02/14/sunsetting-create-react-app), and the stars do not say so.

Then put the repository that you want to check: `OWNER/REPO` or its address. It is one file, `repo_quick_check.py`, that stays in the folder; it installs nothing, and it only reads from GitHub, and without a token it sees only public data. It needs Python 3.9 or newer, which macOS brings with the command line tools and most Linux systems already have.

Or [try it in your browser](https://mateopinto56-go.github.io/repo-quick-check/try/). With [uv](https://docs.astral.sh/uv/), a fixed version: `uv run -q https://raw.githubusercontent.com/mateopinto56-go/repo-quick-check/v0.6.0/repo_quick_check.py OWNER/REPO`.

To keep a copy, clone it:

```sh
git clone https://github.com/mateopinto56-go/repo-quick-check.git && cd repo-quick-check
```

```sh
python3 repo_quick_check.py https://github.com/psf/requests
python3 repo_quick_check.py some/abandoned-repo --json
```

The first command prints a line like this, with the figures of the day you run it:

```text
OK psf/requests · license Apache-2.0 · last push 2026-12-03 · issues+PRs 262 · stars 54878 · age 5774 d
```

If there are warnings, the line starts with `WARN` and lists them first. This is a fork on the day it was made:

```text
WARN fork of psf/requests (55117 stars); too new to judge: created on 2026-12-31 · some/fork · license Apache-2.0 · last push 2026-12-31 · issues+PRs 0 · stars 0 · age 0 d
```

![Terminal: repo-quick-check says OK for psf/requests, and warns that atom/atom is archived](docs/demo.gif)

`some/abandoned-repo`, `some/fork` (both above) and `owner/repo` (below) are placeholders: replace them with the repository you want to check, as `OWNER/REPO`, a github.com URL or an SSH address (`git@github.com:OWNER/REPO.git`). A repository GitHub cannot find prints `FAIL ...: HTTP 404` (with `--json`, `{"repo": "OWNER/REPO", "error": "HTTP 404", "warnings": ["check failed: HTTP 404"]}`) and exits `1`.

## What it flags

| Warning | Rule |
| --- | --- |
| fork of OWNER/REPO (N stars) | it is a fork, and the original has as many stars or more, so the original may be the one you want. If it says `archived` after the stars, the original is closed, and a fork may be where the work goes on |
| unclear license | GitHub found no license, or there is one that it does not recognize, as in curl, Node.js and PostgreSQL. The warning says which: without a license, [you may not reuse the code](https://choosealicense.com/no-permission/); with one that GitHub does not recognize, read it |
| archived | the owner archived the repository |
| no push for N days | last push more than a year ago |
| no commit on BRANCH for N days | somebody pushed less than a year ago, but the last commit on the default branch is older: GitHub counts pushes to any branch, also those of bots |
| suspicious growth | 500+ stars in a repository less than 60 days old |
| too new to judge | created on GitHub in the last 30 days, with fewer than 500 stars |
| little adoption | under 10 stars after 30 days |

A warning is a reason to look closer, not a verdict. The tool reads the current star total, not its history, so a sudden jump in an older repository gives no warning.

A fork brings the license and the commits of the original, and a new one shows the original's last push as its own, so they do not tell you if anybody looks after the fork. A copy uploaded as a new repository gives no fork warning, because GitHub does not know where it comes from.

With `--json`, `fork_of` is the repository it was forked from, or `null` if it is not a fork. It is there also when the fork has more stars than the original, and then there is no warning. In a fork of a fork, it is the one with more stars of the two that GitHub names: the one it was made from, and the first of all.

The `issues+PRs` figure is GitHub's `open_issues_count`, which counts open pull requests as issues.

## Exit codes

`0` OK, `1` warnings or failure (network, HTTP error, bad input), `2` usage. Useful in scripts and CI:

```sh
python3 repo_quick_check.py owner/repo || echo "review before adopting"
```

With `--json`, `repo` is `null` in a failure when the input is not a GitHub repository. Usage errors (exit `2`) print the help as plain text, also with `--json`.

## Rate limit

Each check makes two calls. Unauthenticated calls to the GitHub API are limited per hour, to 60. Export `GITHUB_TOKEN` (or `GH_TOKEN`, the variable the GitHub CLI reads) to raise the limit; `GITHUB_TOKEN` wins if both are set; the token only needs public read access.

## Tests

```sh
python3 -m unittest discover -s tests
```

## License

MIT

---

Want it set up for you? → [We install it for you](https://github.com/mateopinto56-go/agent-ops-toolkit/blob/main/docs/lo-instalamos.md?utm_source=github&utm_medium=readme&utm_campaign=repo-quick-check)
