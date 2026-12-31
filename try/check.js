// The same rules as repo_quick_check.py, for the browser. tests/test_try.py runs both on the same data.
const SLUG = /^([\w-]+)\/([\w.-]+?)(?:\.git)?\/?$/;
const URL_ = /^(?:https?:\/\/)?(?:www\.)?github\.com\/([\w-]+)\/([\w.-]+?)(?:\.git)?(?:[/?#].*)?$/i;
const SSH = /^(?:git@[Gg][Ii][Tt][Hh][Uu][Bb]\.[Cc][Oo][Mm]:|ssh:\/\/git@[Gg][Ii][Tt][Hh][Uu][Bb]\.[Cc][Oo][Mm]\/)([\w-]+)\/([\w.-]+?)(?:\.git)?\/?$/;

export function parseRepo(text) {
  const t = text.trim(), m = SLUG.exec(t) || URL_.exec(t) || SSH.exec(t);
  return m ? [m[1], m[2]] : null;
}

// GitHub's own reason for a 403, or "" if it is the rate limit or gives none.
export function refusal(body, remaining) {
  const message = typeof body?.message === "string" ? body.message.trim().split(/\s+/).join(" ") : "";
  return remaining === "0" || /rate limit/i.test(message) ? "" : message;
}

// What to add after the HTTP code. The command blames the rate limit in the same cases.
export function hint(status, body, remaining) {
  if (status === 404) return " (it does not exist, or it is private)";
  const reason = status === 403 ? refusal(body, remaining) : "";
  if (reason) return ` (${reason})`;
  return status === 403 || status === 429 ? " (API rate limit: retry later, or use the command with a token)" : "";
}

export function assess(data, now = new Date()) {
  const days = (since) => Math.floor((now - new Date(since)) / 86400000);
  const idle = days(data.pushed_at ?? data.created_at), age = days(data.created_at);
  const license = data.license?.spdx_id || "NONE", stars = data.stargazers_count ?? 0, warnings = [];
  // GitHub sends both only for a fork: the repository it was made from, and the first of the chain
  const original = [data.parent, data.source].filter(Boolean).reduce((a, b) => (a && a.stargazers_count >= b.stargazers_count ? a : b), null);
  if (original && original.stargazers_count >= stars) warnings.push(`fork of ${original.full_name} (${original.stargazers_count} stars${original.archived ? ", archived" : ""})`);
  if (license === "NONE") warnings.push("unclear license: GitHub found none");
  else if (license === "NOASSERTION") warnings.push("unclear license: there is one, but GitHub does not recognize it, so read it");
  if (data.archived) warnings.push("archived");
  if (idle > 365) warnings.push(`no push for ${idle} days`);
  else if (data.last_commit && days(data.last_commit) > 365) warnings.push(`no commit on ${data.default_branch} for ${days(data.last_commit)} days`);
  if (stars >= 500 && age < 60) warnings.push(`${stars} stars in ${age} days (suspicious growth)`);
  else if (age <= 30) warnings.push(`too new to judge: created on ${data.created_at.slice(0, 10)}`);
  else if (stars < 10) warnings.push("little adoption");
  return { repo: data.full_name, fork_of: original?.full_name ?? null, license, last_push: data.pushed_at?.slice(0, 10) ?? null, last_commit: data.last_commit?.slice(0, 10) ?? null, open_issues: data.open_issues_count, stars, age_days: age, warnings };
}

export function render(r) {
  const summary = `${r.repo} \u00b7 license ${r.license} \u00b7 last push ${r.last_push ?? "unknown"} \u00b7 issues+PRs ${r.open_issues} \u00b7 stars ${r.stars} \u00b7 age ${r.age_days} d`;
  return r.warnings.length ? `WARN ${r.warnings.join("; ")} \u00b7 ${summary}` : `OK ${summary}`;
}
