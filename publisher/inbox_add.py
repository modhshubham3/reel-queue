"""Cloud (Claude) side of the Inbox: put a finished MP4 into reel-queue/inbox so the laptop bot picks it up.

    python3 publisher/inbox_add.py video.mp4 --channel kahani --title "..." --desc "..." [--tags "a,b"] [--id x-kahani-01]

Then commit + push reel-queue. Every 10 min the laptop (studio_bot.py inbox_loop) downloads new rows into week99
("Inbox"), and the normal autopilot slots post them first (YouTube 10:00/18:00, Insta 13:00/19:30).
NOTE: reel-queue is a PUBLIC repo, so a video here is visible on GitHub before it is posted.
"""
import argparse, csv, re, shutil, sys, time
from pathlib import Path

CH = {"interview", "kahani", "gta", "cricket"}
COLS = ["id", "channel", "file", "title", "description", "tags", "publish_at", "made_for_kids", "synthetic", "priority"]
INBOX = Path(__file__).resolve().parent.parent / "inbox"

a = argparse.ArgumentParser()
a.add_argument("video"); a.add_argument("--channel", required=True); a.add_argument("--title", required=True)
a.add_argument("--desc", default=""); a.add_argument("--priority", action="store_true"); a.add_argument("--tags", default=""); a.add_argument("--id", default="")
o = a.parse_args()
v = Path(o.video)
if o.channel not in CH: sys.exit(f"channel {CH} mein se ho")
if not v.exists() or v.suffix.lower() != ".mp4": sys.exit("MP4 file nahi mili")
if v.stat().st_size > 95 * 1024 * 1024: sys.exit("95 MB se badi: GitHub 100 MB se badi file nahi leta")
q = INBOX / "queue.csv"
rows = list(csv.DictReader(open(q, encoding="utf-8-sig"))) if q.exists() else []
rid = o.id or f"x-{o.channel}-{time.strftime('%m%d%H%M')}"
if not re.fullmatch(r"[\w-]{3,40}", rid) or any(r["id"] == rid for r in rows): sys.exit(f"id galat ya pehle se hai: {rid}")
(INBOX / "videos").mkdir(parents=True, exist_ok=True)
shutil.copy2(v, INBOX / "videos" / f"{rid}.mp4")
rows.append({"id": rid, "channel": o.channel, "file": f"videos/{rid}.mp4", "title": o.title, "description": o.desc,
             "tags": o.tags, "publish_at": "", "made_for_kids": "no", "synthetic": "yes", "priority": "yes" if o.priority else ""})
with open(q, "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=COLS, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
print(f"OK {rid} -> inbox ({len(rows)} total). Ab reel-queue commit + push karo.")
