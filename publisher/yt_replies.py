#!/usr/bin/env python3
"""YouTube: apne channel ke naye comments ka chhota AI reply.
  python yt_replies.py [--max 3] [channel ...]      vote/tareef ka reply khud; sawaal/galti wale "REVIEW {json}" chhapta hai (bot Telegram pe poochta hai)
  python yt_replies.py --send <channel> <comment_thread_id> <reply text>    owner ke ✅ ke baad bhejo
Reply text My HQ ka AI banata hai (laptop key se). Quota: comments.insert = 50 unit/reply, isliye kam rakha hai.
Token ko 'youtube.force-ssl' permission chahiye: nahi hai to "LOGIN <channel>" chhapta hai -> Telegram /login <channel>."""
import json, os, sys
from datetime import datetime, timezone
from pathlib import Path
import requests
import yt_publish as y

HERE = Path(__file__).resolve().parent
HQ_URL = os.environ.get("HQ_URL", "https://my-hq-kappa.vercel.app").rstrip("/")
AUTO = ("vote", "praise")
# "PROMPT" comment (AI se kaise bana videos): AI ke bina seedha free prompt ka link, har baar alag line (spam jaisa na lage)
PROMPT_RE = __import__("re").compile(r"\bprompts?\b", __import__("re").I)
PROMPT_URL = {c: f"https://github.com/modhshubham3/reel-queue/blob/ccr-cb619668-8pcm8x/prompts/{c}.md" for c in ("cricket", "interview", "kahani")}
PROMPT_LINES = ("Ye lo free prompt 🙌 {u}", "Prompt yahan hai, free 👉 {u} Kaam aaye to share karna!", "Mil gaya? 👉 {u} Script + scenes + caption sab isme hai 🙌", "Free prompt 👇 {u} Banao to batana kaisi bani!")
args = sys.argv[1:]

def insert(yt, parent, text):
    return yt.comments().insert(part="snippet", body={"snippet": {"parentId": parent, "textOriginal": text[:300]}}).execute().get("id")

if args[:1] == ["--send"]:
    ch, parent, text = args[1], args[2], " ".join(args[3:]).strip()
    try: insert(y.service(ch), parent, text); print("SENT")
    except Exception as e: print(("LOGIN " + ch + ": " if "insufficient" in str(e).lower() else "error ") + str(e)[:150])
    raise SystemExit

if args[:1] == ["--del"]:
    try: y.service(args[1]).comments().delete(id=args[2]).execute(); print("DELETED")
    except Exception as e: print("error " + str(e)[:150])
    raise SystemExit
ALL = "--all" in args; args = [a for a in args if a != "--all"]
MAX = 3
if "--max" in args: i = args.index("--max"); MAX = max(1, min(5, int(args[i + 1]))); del args[i:i + 2]
chans = args or sorted(p.stem[3:] for p in (HERE / "tokens").glob("yt_*.json"))
try: seen = set(json.loads((HERE / "replies.json").read_text(encoding="utf-8")).get("seen", []))
except Exception: seen = set()

def age_days(ts):
    try: return (datetime.now(timezone.utc) - datetime.fromisoformat(ts.replace("Z", "+00:00"))).total_seconds() / 86400
    except Exception: return 99

key = os.environ.get("LAPTOP_IG_KEY")
if not key: raise SystemExit("LAPTOP_IG_KEY nahi mila (bot.env)")
total = 0
for ch in chans:
    try:
        yt = y.service(ch)
        me = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
        th = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=me, maxResults=50, order="time", textFormat="plainText").execute().get("items", [])
        todo = []
        for t in th:
            top = t["snippet"]["topLevelComment"]["snippet"]
            if t["id"] in seen or (top.get("authorChannelId") or {}).get("value") == me: continue
            if any(((r["snippet"].get("authorChannelId") or {}).get("value") == me) for r in (t.get("replies") or {}).get("comments", [])): continue
            if age_days(top.get("publishedAt", "")) > 21: continue
            todo.append({"id": t["id"], "text": top.get("textDisplay", "")[:300], "post": ""})
            if len(todo) >= MAX: break
        for c in [c for c in todo if (len(c["text"]) <= 60 and PROMPT_RE.search(c["text"])) and ch in PROMPT_URL]:
            todo.remove(c)
            msg = PROMPT_LINES[(total + len(c["id"])) % len(PROMPT_LINES)].format(u=PROMPT_URL[ch])
            try:
                rid = insert(yt, c["id"], msg); total += 1
                print("DONE " + json.dumps({"ch": ch, "id": c["id"], "rid": rid, "kind": "prompt", "text": c["text"], "reply": msg}, ensure_ascii=False))
            except Exception as e: print(f"{ch}: prompt reply fail ({str(e)[:80]})")
        if not todo: print(f"{ch}: koi naya comment nahi"); continue
        r = requests.post(f"{HQ_URL}/api/ig", json={"action": "ai_replies", "channel": ch, "items": todo}, headers={"x-laptop-key": key}, timeout=90).json()
        for x in r.get("replies") or []:
            c = todo[x["i"]] if 0 <= x.get("i", -1) < len(todo) else None
            if not c: continue
            if len(x.get("reply") or "") < 2: print("SEEN " + c["id"]); continue
            if not ALL and x.get("kind") not in AUTO:   # sawaal / galti batayi: owner pehle dekhe
                print("REVIEW " + json.dumps({"ch": ch, "id": c["id"], "kind": x.get("kind"), "text": c["text"], "draft": x["reply"]}, ensure_ascii=False)); continue
            try:
                rid = insert(yt, c["id"], x["reply"]); total += 1
                print("DONE " + json.dumps({"ch": ch, "id": c["id"], "rid": rid, "kind": x.get("kind"), "text": c["text"], "reply": x["reply"]}, ensure_ascii=False))
            except Exception as e:
                if "insufficient" in str(e).lower() or "403" in str(e): print(f"LOGIN {ch}: comment ki permission nahi, /login {ch} dobara karo"); break
                print(f"{ch}: reply fail ({str(e)[:80]})")
    except Exception as e: print(f"{ch}: error {str(e)[:120]}")
print(f"TOTAL {total}")
