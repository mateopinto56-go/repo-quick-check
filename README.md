English | [Español](README.es.md)

# repo-quick-check

Check a GitHub repository in a few seconds before you add it as a dependency or copy its code. One file, standard library only. You need git and Python 3.10 or newer.

## Try it with one command

```sh
uv run -q https://raw.githubusercontent.com/mateopinto56-go/repo-quick-check/v0.3.0/repo_quick_check.py psf/requests
```

Replace `psf/requests` with the repository you want to check. You need [uv](https://docs.astral.sh/uv/); there is nothing to clone.

![Terminal: repo-quick-check prints one line about psf/requests](docs/demo.gif)

Or [try it in your browser](https://mateopinto56-go.github.io/repo-quick-check/try/), with nothing to install.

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

If there are warnings, the line starts with `WARN` and lists them first.

`some/abandoned-repo` (above) and `owner/repo` (below) are placeholders: replace them with the repository you want to check, as `OWNER/REPO`, a github.com URL or an SSH address (`git@github.com:OWNER/REPO.git`). A repository GitHub cannot find prints `FAIL ...: HTTP 404` (with `--json`, `{"repo": "OWNER/REPO", "error": "HTTP 404", "warnings": ["check failed: HTTP 404"]}`) and exits `1`.

## What it flags

| Warning | Rule |
| --- | --- |
| unclear license | GitHub found no license, or there is one that it does not recognize, as in curl, Node.js and PostgreSQL. The warning says which (not in v0.3.0 yet): without a license, [you may not reuse the code](https://choosealicense.com/no-permission/); with one that GitHub does not recognize, read it |
| archived | the owner archived the repository |
| no push for N days | last push more than a year ago |
| no commit on BRANCH for N days (not in v0.3.0 yet) | somebody pushed less than a year ago, but the last commit on the default branch is older: GitHub counts pushes to any branch, also those of bots |
| suspicious growth | 500+ stars in a repository less than 60 days old |
| little adoption | under 10 stars after 30 days |

A warning is a reason to look closer, not a verdict. The tool reads the current star total, not its history, so a sudden jump in an older repository gives no warning.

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
