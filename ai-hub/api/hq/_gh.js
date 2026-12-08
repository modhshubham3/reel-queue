// Shared helpers for HQ: GitHub + Vercel, called only from the server (tokens never reach the phone).
const GH = "https://api.github.com", VC = "https://api.vercel.com";
const gh = async (path, opt = {}) => {
  const r = await fetch(GH + path, { ...opt, headers: { authorization: "Bearer " + process.env.GITHUB_TOKEN, accept: "application/vnd.github+json", "x-github-api-version": "2022-11-28", "user-agent": "studio-hq", ...(opt.headers || {}) }, signal: AbortSignal.timeout(15000) });
  if (r.status === 204) return {};
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`github ${r.status}: ${j.message || ""}`.slice(0, 160));
  return j;
};
const team = () => process.env.VERCEL_TEAM_ID ? (process.env.VERCEL_TEAM_ID.startsWith("team_") ? "teamId=" : "slug=") + process.env.VERCEL_TEAM_ID : "";
const vc = async (path, opt = {}) => {
  const sep = path.includes("?") ? "&" : "?";
  const r = await fetch(VC + path + (team() ? sep + team() : ""), { ...opt, headers: { authorization: "Bearer " + process.env.VERCEL_TOKEN, "content-type": "application/json", ...(opt.headers || {}) }, signal: AbortSignal.timeout(15000) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`vercel ${r.status}: ${(j.error && j.error.message) || ""}`.slice(0, 160));
  return j;
};
module.exports = { gh, vc };
