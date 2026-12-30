import { assess, hint, parseRepo, render } from "./check.js";
const form = document.getElementById("form"), input = document.getElementById("in"), out = document.getElementById("out");
let last = 0;
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const turn = ++last, parsed = parseRepo(input.value);
  if (!parsed) { out.textContent = "FAIL not a GitHub repository. Write it as owner/name, or paste its link."; input.focus(); return; }
  const name = parsed.join("/");
  out.textContent = `Asking GitHub about ${name}\u2026`;
  let line;
  try {
    const ask = (path) => fetch(`https://api.github.com/repos/${name}${path}`, { headers: { Accept: "application/vnd.github+json" }, signal: AbortSignal.timeout(20000) });
    let r = await ask("");
    const data = r.ok ? await r.json() : null;
    if (data) {
      r = await ask("/commits?per_page=1");
      if (r.ok && isNaN(Date.parse(data.last_commit = (await r.json())[0].commit.committer.date))) throw 0; // an answer without a date is a failure, not an OK
    }
    if (data && (r.ok || r.status === 409)) line = render(assess(data)); // 409: an empty repository
    else line = `FAIL ${name}: HTTP ${r.status}` + hint(r.status, await r.json().catch(() => null), r.headers.get("X-RateLimit-Remaining"));
  } catch { line = `FAIL ${name}: GitHub did not answer`; }
  if (turn === last) out.textContent = line; // an older answer never replaces a newer one
});
