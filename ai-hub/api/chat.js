// POST /api/chat  {messages:[{role,content}], max_tokens?, temperature?, provider?}
// -> {text, provider, model, app}. Also accepts OpenAI style and returns choices[0].message for compatibility.
const { P, ORDER, appFor, cors } = require("./_lib");
module.exports = async (req, res) => {
  cors(res);
  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  const app = appFor(req);
  if (!app) return res.status(401).json({ error: "token galat ya missing (Authorization: Bearer <app token>)" });
  const b = typeof req.body === "string" ? JSON.parse(req.body || "{}") : (req.body || {});
  const messages = Array.isArray(b.messages) ? b.messages.slice(-30) : null;
  if (!messages || !messages.length) return res.status(400).json({ error: "messages chahiye" });
  const order = b.provider && P[b.provider] ? [b.provider, ...ORDER().filter(x => x !== b.provider)] : ORDER();
  const tried = [];
  for (const name of order) {
    const p = P[name], key = p.key();
    if (!key) { tried.push(name + ": key nahi"); continue; }
    try {
      const r = await fetch(p.url, { method: "POST", headers: { "content-type": "application/json", authorization: "Bearer " + key },
        body: JSON.stringify({ model: p.model(), messages, max_tokens: Math.min(+b.max_tokens || 900, 2000), temperature: b.temperature ?? 0.6 }),
        signal: AbortSignal.timeout(25000) });
      const j = await r.json().catch(() => ({}));
      const text = j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content;
      if (r.ok && text) {
        console.log(JSON.stringify({ app, provider: name, ok: true }));
        return res.status(200).json({ text, provider: name, model: p.model(), app, choices: [{ message: { role: "assistant", content: text } }] });
      }
      tried.push(`${name}: ${r.status} ${(j.error && (j.error.message || j.error)) || ""}`.slice(0, 160));
    } catch (e) { tried.push(`${name}: ${String(e.message || e).slice(0, 120)}`); }
  }
  console.log(JSON.stringify({ app, ok: false, tried }));
  return res.status(502).json({ error: "koi bhi model jawab nahi de paya", tried });
};
