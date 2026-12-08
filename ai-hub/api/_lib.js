// AI Hub: ONE place for every app's AI. Keys live only in this Vercel project's env vars.
// Providers are tried in order; if one fails or hits its free limit, the next one answers.
const P = {
  gemini:     { url: "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", key: () => process.env.GEMINI_API_KEY, model: () => process.env.GEMINI_MODEL || "gemini-2.0-flash", free: true },
  groq:       { url: "https://api.groq.com/openai/v1/chat/completions", key: () => process.env.GROQ_API_KEY, model: () => process.env.GROQ_MODEL || "llama-3.3-70b-versatile", free: true },
  openrouter: { url: "https://openrouter.ai/api/v1/chat/completions", key: () => process.env.OPENROUTER_API_KEY, model: () => process.env.OPENROUTER_MODEL || "meta-llama/llama-3.3-70b-instruct:free", free: true },
  deepseek:   { url: "https://api.deepseek.com/chat/completions", key: () => process.env.DEEPSEEK_API_KEY, model: () => process.env.DEEPSEEK_MODEL || "deepseek-chat", free: false },
};
const ORDER = () => (process.env.HUB_ORDER || "gemini,groq,openrouter").split(",").map(s => s.trim()).filter(n => P[n]);
// HUB_TOKENS = "studio:tok1,health:tok2"  (one token per app, so one app can be cut off alone)
function appFor(req) {
  const h = req.headers["authorization"] || "", tok = h.replace(/^Bearer\s+/i, "").trim();
  if (!tok) return null;
  for (const pair of (process.env.HUB_TOKENS || "").split(",")) {
    const i = pair.indexOf(":"); if (i < 1) continue;
    if (pair.slice(i + 1).trim() === tok) return pair.slice(0, i).trim();
  }
  return null;
}
function cors(res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Headers", "authorization, content-type");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
}
module.exports = { P, ORDER, appFor, cors };
