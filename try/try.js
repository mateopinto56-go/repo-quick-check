import { assess, hint, parseRepo, render } from "./check.js";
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
    else line = `FAIL ${name}: HTTP ${r.status}` + hint(r.status, await r.json().catch(() => null), r.headers.get("X-RateLimit-Remaining"));
  } catch { line = `FAIL ${name}: GitHub did not answer`; }
  if (turn === last) out.textContent = line; // an older answer never replaces a newer one
});
