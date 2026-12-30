#!/usr/bin/env python3
"""Retention numbers per video (YouTube Analytics, read-only) -> yt_retention.json.

  python yt_retention.py              all channels that have tokens/yt_<channel>.json
  python yt_retention.py cricket      one channel

Why: yt_stats.py only has views/likes/comments. Views alone cannot say WHY a Short stops: was the hook weak
(people swipe at 1 sec) or the middle boring (people leave at 60%)? This adds, per video, for the last 28 days:
  averageViewPercentage, averageViewDuration (sec), views, shares, subscribersGained, likes
Needs the read-only scope https://www.googleapis.com/auth/yt-analytics.readonly in the token.
Old tokens do not have it: run  python yt_auth.py <channel>  once more (sign in again). Upload keeps working either way.
If Google says the scope is not allowed, add it on the OAuth consent screen in Google Cloud (Data access -> Add scopes).
Quota: 1 query per channel. Read-only, changes nothing on YouTube.
"""
import json, sys
from datetime import date, timedelta, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCOPE = "https://www.googleapis.com/auth/yt-analytics.readonly"
METRICS = "views,averageViewDuration,averageViewPercentage,shares,subscribersGained,likes"


def analytics(channel):
    tok = HERE / "tokens" / f"yt_{channel}.json"
    if not tok.exists():
        return None, "no token"
    data = json.loads(tok.read_text(encoding="utf-8"))
    if SCOPE not in (data.get("scopes") or []):
        return None, f"token has no analytics scope: run  python yt_auth.py {channel}  once more"
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    return build("youtubeAnalytics", "v2", credentials=Credentials.from_authorized_user_file(str(tok))), None


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    chans = want or sorted(p.stem[3:] for p in (HERE / "tokens").glob("yt_*.json"))
    end = date.today(); start = end - timedelta(days=28)
    out = {"at": datetime.now().strftime("%Y-%m-%d %H:%M"), "window": f"{start}..{end}", "channels": {}, "videos": {}, "skipped": {}}
    for ch in chans:
        ya, why = analytics(ch)
        if not ya:
            out["skipped"][ch] = why; print(f"{ch}: skipped ({why})"); continue
        try:
            r = ya.reports().query(ids="channel==MINE", startDate=str(start), endDate=str(end), metrics=METRICS,
                                   dimensions="video", sort="-views", maxResults=200).execute()
        except Exception as e:
            out["skipped"][ch] = str(e)[:160]; print(f"{ch}: analytics error ({str(e)[:120]})"); continue
        cols = [h["name"] for h in r.get("columnHeaders", [])]
        rows = [dict(zip(cols, row)) for row in r.get("rows", [])]
        for x in rows:
            out["videos"][x["video"]] = {"ch": ch, **{k: x[k] for k in cols if k != "video"}}
        if rows:
            pct = sorted(x["averageViewPercentage"] for x in rows)
            out["channels"][ch] = {"videos": len(rows), "median_view_pct": pct[len(pct) // 2],
                                   "shares": sum(x["shares"] for x in rows), "subs_gained": sum(x["subscribersGained"] for x in rows)}
        print(f"{ch}: {len(rows)} videos")
    (HERE / "yt_retention.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote yt_retention.json (keys are YouTube video ids; match them with yt_stats.json 'yt')")


if __name__ == "__main__":
    main()
