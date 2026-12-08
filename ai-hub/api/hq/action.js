// POST /api/hq/action  {type:"rerun", repo, run}  |  {type:"rerun_failed", repo, run}  |  {type:"cancel", repo, run}
//                      {type:"dispatch", repo, workflow, ref?, inputs?}  |  {type:"redeploy", deployment, name}
const { appFor, cors } = require("../_lib");
const { gh, vc } = require("./_gh");
const okRepo = s => /^[\w.-]+\/[\w.-]+$/.test(s || "");
module.exports = async (req, res) => {
  cors(res);
  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  if (appFor(req) !== "studio") return res.status(401).json({ error: "sirf studio token" });
  const b = typeof req.body === "string" ? JSON.parse(req.body || "{}") : (req.body || {});
  try {
    if (["rerun", "rerun_failed", "cancel"].includes(b.type)) {
      if (!okRepo(b.repo) || !/^\d+$/.test(String(b.run))) throw new Error("repo/run galat");
      const path = { rerun: "rerun", rerun_failed: "rerun-failed-jobs", cancel: "cancel" }[b.type];
      await gh(`/repos/${b.repo}/actions/runs/${b.run}/${path}`, { method: "POST" });
    } else if (b.type === "dispatch") {
      if (!okRepo(b.repo) || !/^[\w.-]+$/.test(String(b.workflow))) throw new Error("repo/workflow galat");
      const repo = await gh(`/repos/${b.repo}`);
      await gh(`/repos/${b.repo}/actions/workflows/${b.workflow}/dispatches`, { method: "POST", body: JSON.stringify({ ref: b.ref || repo.default_branch, inputs: b.inputs || {} }) });
    } else if (b.type === "redeploy") {
      if (!/^dpl_\w+$/.test(b.deployment || "") || !b.name) throw new Error("deployment galat");
      await vc(`/v13/deployments?forceNew=1`, { method: "POST", body: JSON.stringify({ name: b.name, deploymentId: b.deployment, target: "production" }) });
    } else throw new Error("type samajh nahi aaya");
    console.log(JSON.stringify({ hq: b.type, repo: b.repo || b.name }));
    res.status(200).json({ ok: true });
  } catch (e) { res.status(400).json({ error: e.message }); }
};
