// GET /api/hq/overview -> repos + latest GitHub Actions runs + workflows, Vercel projects + deployments + env NAMES.
// Values of env vars are never read or returned.
const { appFor, cors } = require("../_lib");
const { gh, vc } = require("./_gh");
let cache = null;
module.exports = async (req, res) => {
  cors(res);
  if (req.method === "OPTIONS") return res.status(204).end();
  if (appFor(req) !== "studio") return res.status(401).json({ error: "sirf studio token" });
  if (cache && Date.now() - cache.t < 60000 && !req.query.fresh) return res.status(200).json(cache.d);
  const out = { at: new Date().toISOString(), github: null, vercel: null, errors: [] };
  if (process.env.GITHUB_TOKEN) {
    try {
      const repos = (await gh("/user/repos?per_page=100&sort=pushed&affiliation=owner")).filter(r => !r.archived);
      out.github = await Promise.all(repos.map(async r => {
        const o = { name: r.name, full: r.full_name, private: r.private, pushed: r.pushed_at, branch: r.default_branch, url: r.html_url, runs: [], workflows: [] };
        try {
          const [runs, wf] = await Promise.all([gh(`/repos/${r.full_name}/actions/runs?per_page=6`), gh(`/repos/${r.full_name}/actions/workflows?per_page=30`)]);
          o.runs = (runs.workflow_runs || []).map(x => ({ id: x.id, name: x.name, status: x.status, conclusion: x.conclusion, branch: x.head_branch, event: x.event, at: x.updated_at, url: x.html_url, title: (x.display_title || "").slice(0, 80) }));
          o.workflows = (wf.workflows || []).map(w => ({ id: w.id, name: w.name, path: w.path, state: w.state }));
        } catch (e) { o.err = e.message; }
        return o;
      }));
    } catch (e) { out.errors.push(e.message); }
  } else out.errors.push("GITHUB_TOKEN nahi daala");
  if (process.env.VERCEL_TOKEN) {
    try {
      const [p, d] = await Promise.all([vc("/v9/projects?limit=50"), vc("/v6/deployments?limit=40")]);
      const deps = d.deployments || [];
      out.vercel = await Promise.all((p.projects || []).map(async x => {
        let env = [];
        try { env = ((await vc(`/v9/projects/${x.id}/env`)).envs || []).map(e => ({ key: e.key, type: e.type, target: e.target })); } catch (e) {}
        const mine = deps.filter(y => y.projectId === x.id).slice(0, 4).map(y => ({ id: y.uid, state: y.state || y.readyState, target: y.target, at: y.created, url: "https://" + y.url, msg: ((y.meta || {}).githubCommitMessage || "").split("\n")[0].slice(0, 80) }));
        return { id: x.id, name: x.name, framework: x.framework, env, deps: mine, domains: ((x.targets || {}).production || {}).alias || [] };
      }));
    } catch (e) { out.errors.push(e.message); }
  } else out.errors.push("VERCEL_TOKEN nahi daala");
  cache = { t: Date.now(), d: out };
  res.status(200).json(out);
};
