import { assess, parseRepo, refusal, render } from "./check.js";
const form = document.getElementById("form"), input = document.getElementById("in"), out = document.getElementById("out");
let last = 0;
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const turn = ++last, parsed = parseRepo(input.value);
  if (!parsed) { out.textContent = "FAIL not a GitHub repository"; input.focus(); return; }
  const name = parsed.join("/");
  out.textContent = `Asking GitHub about ${name}\u2026`;
  let line;
  try {
    const r = await fetch(`https://api.github.com/repos/${name}`, { headers: { Accept: "application/vnd.github+json" }, signal: AbortSignal.timeout(20000) });
    if (r.ok) line = render(assess(await r.json()));
    else {
      const left = r.headers.get("X-RateLimit-Remaining"), reason = r.status === 403 ? refusal(await r.json().catch(() => null), left) : "";
      line = `FAIL ${name}: HTTP ${r.status}` + (left === "0" ? " (API rate limit: retry later, or use the command with a token)" : r.status === 404 ? " (it does not exist, or it is private)" : reason && ` (${reason})`);
    }
  } catch { line = `FAIL ${name}: GitHub did not answer`; }
  if (turn === last) out.textContent = line; // an older answer never replaces a newer one
});
