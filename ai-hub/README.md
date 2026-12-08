# AI Hub

One AI endpoint for every app. Keys live only in this Vercel project's environment variables.

- `POST /api/chat` with `Authorization: Bearer <app token>` and `{"messages":[{"role":"user","content":"..."}]}` returns `{"text", "provider", "model"}` (plus OpenAI-style `choices`).
- `GET /api/health` lists which providers are configured (never the keys).

Env vars (set in Vercel, never in code):
- `HUB_TOKENS` = `studio:<random>,health:<random>` (one token per app)
- `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` (free tiers), optional `DEEPSEEK_API_KEY` (paid)
- optional `HUB_ORDER` (default `gemini,groq,openrouter`), `*_MODEL` overrides

Use from any app:
```js
const r = await fetch("https://<hub>.vercel.app/api/chat", {method:"POST", headers:{authorization:"Bearer "+TOKEN,"content-type":"application/json"}, body: JSON.stringify({messages:[{role:"user",content:"Hi"}]})});
const {text} = await r.json();
```
