#!/usr/bin/env python3
"""YouTube: apne channel ke naye comments ka chhota AI reply (har channel max N, default 2).
  python yt_replies.py [--max 2] [channel ...]
Reply text My HQ ka AI banata hai (laptop key se). Quota: comments.insert = 50 unit/reply, isliye kam rakha hai.
Token ko 'youtube.force-ssl' permission chahiye: nahi hai to "LOGIN <channel>" chhapta hai -> Telegram /login <channel>."""
import json, os, sys
from datetime import datetime, timezone
from pathlib import Path
import requests
import yt_publish as y

HERE = Path(__file__).resolve().parent
HQ_URL = os.environ.get("HQ_URL", "https://my-hq-kappa.vercel.app").rstrip("/")
args = sys.argv[1:]; MAX = 2
if "--max" in args: i = args.index("--max"); MAX = max(1, min(5, int(args[i + 1]))); del args[i:i + 2]
chans = args or sorted(p.stem[3:] for p in (HERE / "tokens").glob("yt_*.json"))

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
        th = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=me, maxResults=40, order="time", textFormat="plainText").execute().get("items", [])
        todo = []
        for t in th:
            top = t["snippet"]["topLevelComment"]["snippet"]
            if (top.get("authorChannelId") or {}).get("value") == me: continue
            if any(((r["snippet"].get("authorChannelId") or {}).get("value") == me) for r in (t.get("replies") or {}).get("comments", [])): continue
            if age_days(top.get("publishedAt", "")) > 21: continue
            todo.append({"id": t["id"], "text": top.get("textDisplay", "")[:300], "post": ""})
            if len(todo) >= MAX: break
        if not todo: print(f"{ch}: koi naya comment nahi"); continue
        r = requests.post(f"{HQ_URL}/api/ig", json={"action": "ai_replies", "channel": ch, "items": todo}, headers={"x-laptop-key": key}, timeout=90).json()
        done = 0
        for x in r.get("replies") or []:
            c = todo[x["i"]] if 0 <= x.get("i", -1) < len(todo) else None
            if not c or len(x.get("reply") or "") < 2: continue
            try:
                yt.comments().insert(part="snippet", body={"snippet": {"parentId": c["id"], "textOriginal": x["reply"]}}).execute(); done += 1
                print(f"{ch}: \"{c['text'][:50]}\" -> \"{x['reply']}\"")
            except Exception as e:
                if "insufficient" in str(e).lower() or "403" in str(e): print(f"LOGIN {ch}: comment ki permission nahi, /login {ch} dobara karo"); break
                print(f"{ch}: reply fail ({str(e)[:80]})")
        total += done
    except Exception as e: print(f"{ch}: error {str(e)[:120]}")
print(f"TOTAL {total}")
