#!/usr/bin/env python3
"""Pull the real numbers (views, likes, comments, public or not) of every video this tool uploaded and write yt_stats.json.
  python yt_stats.py            all channels that have tokens/yt_<channel>.json
Reads uploaded.json (queue id -> YouTube video id) and every weekN/queue.csv (queue id -> channel, title). Read-only.
Quota: videos.list costs 1 unit per call (50 ids per call), so a full refresh is a handful of units. Needs the same token as the upload."""
import csv, json, re, sys
from datetime import datetime, timezone
from pathlib import Path
import yt_publish as y   # reuses service(channel), the UTF-8 fix and uploaded.json

HERE = Path(__file__).resolve().parent
def main():
    rows = {}
    for q in sorted(HERE.parent.glob("week*/queue.csv")):
        for r in csv.DictReader(open(q, encoding="utf-8-sig")): rows[r["id"].strip()] = (r["channel"].strip(), r["title"].strip(), q.parent.name)
    by_ch = {}
    for rid, vid in y.done.items():
        if rid in rows: by_ch.setdefault(rows[rid][0], []).append((rid, vid if isinstance(vid, str) else str(vid.get("id", vid) if isinstance(vid, dict) else vid)))
    out = {"ts": int(datetime.now(timezone.utc).timestamp()), "at": datetime.now().strftime("%Y-%m-%d %H:%M"), "channels": {}, "videos": {}, "login_bad": []}   # login_bad: Google ne login sach mein mana kiya (umar dekh ke andaza nahi)
    for ch, items in by_ch.items():
        if not (HERE / "tokens" / f"yt_{ch}.json").exists(): print(f"{ch}: no token, skipped"); continue
        yt = y.service(ch); ids = {v: rid for rid, v in items}; got = []
        try: yt.channels().list(part="id", mine=True).execute()   # login check: ek channel ka token kharab ho to baaki channels ke numbers phir bhi aayein
        except Exception as e:
            if "invalid_grant" in str(e): out["login_bad"].append(ch)   # net band ya Google ki gadbad = login kharab nahi
            print(f"{ch}: TOKEN/login problem, skipped ({str(e)[:60]})"); continue
        for i in range(0, len(ids), 50):
            chunk = list(ids)[i:i + 50]
            for it in yt.videos().list(part="statistics,status,snippet,contentDetails", id=",".join(chunk)).execute().get("items", []):
                s = it.get("statistics", {}); rid = ids[it["id"]]
                m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", it.get("contentDetails", {}).get("duration", "")); secs = (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)) if m else 0
                v = {"id": rid, "ch": ch, "secs": secs, "yt": it["id"], "title": rows[rid][1][:70], "week": rows[rid][2], "privacy": it["status"]["privacyStatus"], "views": int(s.get("viewCount", 0)),
                     "likes": int(s.get("likeCount", 0)), "comments": int(s.get("commentCount", 0)), "published": it["snippet"].get("publishedAt", "")[:16]}
                out["videos"][rid] = v; got.append(v)
        try:   # channel totals: subscribers, all-time views
            it = yt.channels().list(part="statistics,snippet,brandingSettings", mine=True).execute()["items"][0]   # same 1 quota unit
            cs = it["statistics"]; sn = it.get("snippet", {}); bc = (it.get("brandingSettings") or {}).get("channel", {})
            out.setdefault("channel_stats", {})[ch] = {"subs": int(cs.get("subscriberCount", 0)), "views": int(cs.get("viewCount", 0)), "videos": int(cs.get("videoCount", 0)),
                "profile": {"title": sn.get("title", ""), "handle": sn.get("customUrl", ""), "desc": (sn.get("description") or "")[:1000], "keywords": (bc.get("keywords") or "")[:500], "country": sn.get("country", "")}}
        except Exception as e: print(f"{ch}: channel totals skipped ({str(e)[:60]})")
        pub = [v for v in got if v["privacy"] == "public"]; top = sorted(pub, key=lambda v: -v["views"])[:3]
        out["channels"][ch] = {"uploaded": len(got), "public": len(pub), "views": sum(v["views"] for v in pub), "avg_views": round(sum(v["views"] for v in pub) / len(pub), 1) if pub else 0,
                               "zero_view_public": sum(v["views"] == 0 for v in pub), "comments": sum(v["comments"] for v in pub), "with_comments": [v["id"] for v in pub if v["comments"]],
                               "top": [{"id": v["id"], "title": v["title"], "views": v["views"]} for v in top]}
        print(f"{ch}: {len(pub)} public, {out['channels'][ch]['views']} views, avg {out['channels'][ch]['avg_views']}")
    (HERE / "yt_stats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    # history: one compact line per run, so the report can say what CHANGED (views per day, new subscribers). Last 200 runs kept.
    hp = HERE / "yt_history.jsonl"; old = hp.read_text(encoding="utf-8").splitlines() if hp.exists() else []
    snap = {"ts": out["ts"], "ch": out.get("channel_stats", {}), "v": {rid: v["views"] for rid, v in out["videos"].items()}}
    hp.write_text("\n".join((old + [json.dumps(snap, separators=(",", ":"))])[-200:]) + "\n", encoding="utf-8")
    print("wrote yt_stats.json")

if __name__ == "__main__": main()
