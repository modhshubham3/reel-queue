#!/usr/bin/env python3
"""Niche scan: what is working RIGHT NOW in each channel's niche on YouTube (other creators' Shorts), written to niche.json.
  python yt_niche.py            the channel scanned longest ago (one per run)
  python yt_niche.py cricket    one channel
Read-only, public data. Quota: search.list = 100 units + videos/channels.list = 2 units. All channels share ONE Google
project (uploads cost ~1600 each), so the bot runs this for only ONE channel per day (100 of the 10,000 daily units).
"Outlier" = views / the creator's subscribers: a small channel with huge views means the IDEA worked, not the fame."""
import json, re, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
import yt_publish as y

HERE = Path(__file__).resolve().parent
OUT = HERE / "niche.json"
Q = {   # rotate: one query per run, so over days each channel gets several angles
    "interview": ["C# interview questions", "SQL interview questions hindi", "coding interview shorts hindi", ".NET interview question"],
    "kahani": ["hindi kahani shorts", "moral story hindi shorts", "akbar birbal kahani", "panchatantra story hindi"],
    "gta": ["gta 6 news hindi", "gta 6 record", "gta 6 pc release", "gta 6 facts shorts"],
    "cricket": ["cricket rules shorts", "cricket facts shorts", "unbelievable cricket records", "cricket history story"],
}

def scan(ch, d):
    prev = d.get(ch) or {}; qs = Q[ch]; q = qs[(prev.get("qi", -1) + 1) % len(qs)]
    yt = y.service(ch)
    after = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = [it["id"]["videoId"] for it in yt.search().list(part="id", q=q, type="video", videoDuration="short", order="viewCount",
                                                           publishedAfter=after, regionCode="IN", maxResults=25).execute().get("items", [])]
    if not ids: return {"at": datetime.now().strftime("%Y-%m-%d %H:%M"), "q": q, "qi": qs.index(q), "items": []}
    vids = yt.videos().list(part="statistics,snippet,contentDetails", id=",".join(ids)).execute().get("items", [])
    chans = {c["id"]: int(c["statistics"].get("subscriberCount", 0) or 0) for c in
             yt.channels().list(part="statistics", id=",".join({v["snippet"]["channelId"] for v in vids})).execute().get("items", [])}
    items = []
    for v in vids:
        s, sn = v.get("statistics", {}), v["snippet"]
        m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", v.get("contentDetails", {}).get("duration", ""))
        secs = (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)) if m else 0
        views = int(s.get("viewCount", 0) or 0); subs = chans.get(sn["channelId"], 0)
        days = max(0.5, (datetime.now(timezone.utc) - datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))).total_seconds() / 86400)
        items.append({"title": sn["title"][:90], "channel": sn["channelTitle"][:40], "id": v["id"], "views": views, "likes": int(s.get("likeCount", 0) or 0),
                      "comments": int(s.get("commentCount", 0) or 0), "subs": subs, "secs": secs, "days": round(days, 1),
                      "per_day": round(views / days), "outlier": round(views / max(subs, 1000), 1)})
    items.sort(key=lambda x: -x["views"])
    return {"at": datetime.now().strftime("%Y-%m-%d %H:%M"), "q": q, "qi": qs.index(q), "items": items[:15]}

def trending(yt):
    """YouTube ka official "most popular" chart, 4 desh. 1 unit per call (search se 100x sasta). Jo category band ho wo chhoot jaati hai."""
    out = {}
    for reg in ("IN", "GB", "AU", "US"):
        rows = []
        for cat in (None, "20", "17"):
            try:
                kw = {"videoCategoryId": cat} if cat else {}
                got = yt.videos().list(part="snippet,statistics", chart="mostPopular", regionCode=reg, maxResults=8, **kw).execute().get("items", [])
            except Exception: continue
            rows += [{"id": v["id"], "title": v["snippet"]["title"][:90], "channel": v["snippet"]["channelTitle"][:40], "views": int(v.get("statistics", {}).get("viewCount", 0) or 0)} for v in got]
        if rows: out[reg] = sorted({r["id"]: r for r in rows}.values(), key=lambda r: -r["views"])[:8]
    return out

def main():
    d = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    have = [c for c in Q if (HERE / "tokens" / f"yt_{c}.json").exists()]
    pick = [a for a in sys.argv[1:] if a in Q] or sorted(have, key=lambda c: (d.get(c) or {}).get("at", ""))[:1]
    for ch in pick:
        try: d[ch] = scan(ch, d); print(f"{ch}: '{d[ch]['q']}' -> {len(d[ch]['items'])} videos")
        except Exception as e:
            print(f"{ch}: skipped ({str(e)[:150]})")
            if "quota" in str(e).lower(): break
    if have:
        try:
            r = trending(y.service(have[0]))
            if r: d["_world"] = {"at": datetime.now().strftime("%Y-%m-%d %H:%M"), "regions": r}
        except Exception as e: print(f"trending: {str(e)[:120]}")
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__": main()
