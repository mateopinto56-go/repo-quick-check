# Changelog

What changed in each release, newest first. Versions follow [Semantic Versioning](https://semver.org).

## [v0.6.0](https://github.com/mateopinto56-go/repo-quick-check/releases/tag/v0.6.0) - 2026-12-31

A fork made this morning, from a project that is alive and has a license, came out as `OK`, because it brings the license, the commits and the last push of the original. Nothing said that it was a fork, and only the `age 0 d` at the end of the line said that it was new.

- New warning: `fork of OWNER/REPO (N stars)`, when the original has as many stars as the fork or more. It adds `archived` if the original is. `--json` has a new field, `fork_of`, also for a fork with more stars than the original, which gives no warning.
- New warning: `too new to judge: created on YYYY-MM-DD`, in the first 30 days of a repository with fewer than 500 stars. Until now, those days gave no warning about its age or its stars.
- **A repository that passed may give a warning now**, and then the exit code is `1`. The calls to the API are the same two.
- The page to try it gives the same two warnings. When it cannot read what you typed, it says how to write it.

## [v0.5.0](https://github.com/mateopinto56-go/repo-quick-check/releases/tag/v0.5.0) - 2026-12-30

- It runs with Python 3.9 too, which is the one that macOS brings with its command line tools. It asked for 3.10.
- New: a short address to download it, `https://mateopinto56-go.github.io/repo-quick-check/repo_quick_check.py`. The first command of the README uses it, and works in an empty folder without installing anything else.
- When GitHub cannot be reached, the line gives the reason. Before, it said only `URLError`. The `error` text of `--json` changes in the same way.
- The README starts with a picture of what it does, and its title says what it is: a GitHub repo health checker. The web page of the project has the same title, and a description.

## [v0.4.0](https://github.com/mateopinto56-go/repo-quick-check/releases/tag/v0.4.0) - 2026-12-30

- New: a [page](https://mateopinto56-go.github.io/repo-quick-check/try/) to try it in the browser, with nothing to install.
- New warning: `no commit on BRANCH for N days`. A project that nobody touches could pass because GitHub's last push counts every branch, also those of bots. `--json` has a new field, `last_commit`. **A repository that passed may give a warning now**, and each check makes two calls to the API instead of one.
- `unclear license` says now which of the two it is: GitHub found no license, or there is one that it does not recognize. With the first, you may not reuse the code unless the author gives a license somewhere else; the second, as in curl, Node.js and PostgreSQL, means that you have to read it. The exit code does not change. **The text in `warnings` of `--json` changes**: a script that looks for exactly `unclear license` no longer finds it. Look for text that starts with it, or read `license` (`NONE` or `NOASSERTION`).

## [v0.3.0](https://github.com/mateopinto56-go/repo-quick-check/releases/tag/v0.3.0) - 2026-12-23

Adds SSH addresses and `GH_TOKEN`, and prints most failures as JSON when you ask for `--json`. v0.2.0 printed them as plain text.

### Fixed

- With `--json`, these failures now print a JSON object with `repo`, `error` and `warnings`: an input that is not a GitHub repository, an HTTP error, a network error, and an answer that is not JSON. The exit code is still 1. `warnings` holds the failure, so a script that counts warnings does not take it for a clean repository.
- An HTTP 403 that is not the rate limit, such as a repository blocked by GitHub, now shows the reason GitHub gives. Before, it always said to retry later.
- A token with a line break at the end, as in a pasted secret or a `.env` file with Windows line endings, now works. Before, every check ended in `ValueError` without reaching GitHub.

### New

- You can paste the address of an SSH clone: `git@github.com:OWNER/REPO.git` or `ssh://git@github.com/OWNER/REPO.git`.
- `GH_TOKEN` is used if `GITHUB_TOKEN` is not set.
- The README is also in Spanish: `README.es.md`.

### Known limits

- If the server answers 200 with JSON that is not a repository, as a proxy may do, the program still ends in a Python traceback with exit code 1, and `--json` prints no JSON.
- Usage errors (exit code 2) print the help as plain text, also with `--json`.

### What you need to do

- If a script uses `--json`, check the exit code and look for the `error` key before you read the other fields.
- If you have `GH_TOKEN` set and not `GITHUB_TOKEN`, it is now sent to the GitHub API. If it has expired, checks that worked in v0.2.0 fail with HTTP 401 (with a line break or a non-Latin character inside it, `ValueError` or `UnicodeEncodeError`): renew it, or unset it for this command. A valid `GH_TOKEN` can also make a check fail with HTTP 403 on a public repository, if the organization requires SSO authorization for tokens or does not accept that kind of token: authorize the token for that organization, or unset it for this command.

Thanks to @mwc0 for the SSH addresses and `GH_TOKEN`.

## [v0.2.0](https://github.com/mateopinto56-go/repo-quick-check/releases/tag/v0.2.0) - 2026-12-20

First release published to GitHub Packages.

## [v0.1.0](https://github.com/mateopinto56-go/repo-quick-check/releases/tag/v0.1.0) - 2026-12-11

### What's Changed
- Accept more URL forms, add error-path tests, label issues+PRs ([#4](https://github.com/mateopinto56-go/repo-quick-check/pull/4))
- Reject look-alike hosts, accept uppercase scheme and host ([#6](https://github.com/mateopinto56-go/repo-quick-check/pull/6))
- Add CONTRIBUTING guide ([#7](https://github.com/mateopinto56-go/repo-quick-check/pull/7))
- fix(repo-quick-check): do not crash with UnicodeEncodeError on ASCII stdout ([#18](https://github.com/mateopinto56-go/repo-quick-check/pull/18))
- docs: add FUNDING.yml and an install-for-you link ([#19](https://github.com/mateopinto56-go/repo-quick-check/pull/19))
