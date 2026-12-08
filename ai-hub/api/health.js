// GET /api/health -> which providers have a key (never the key itself)
const { P, ORDER, cors } = require("./_lib");
module.exports = (req, res) => {
  cors(res);
  res.status(200).json({ ok: true, order: ORDER(), providers: Object.fromEntries(Object.entries(P).map(([n, p]) => [n, { configured: !!p.key(), model: p.model(), free: p.free }])),
    apps: (process.env.HUB_TOKENS || "").split(",").map(s => s.split(":")[0].trim()).filter(Boolean) });
};
