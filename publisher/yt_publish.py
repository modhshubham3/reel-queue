#!/usr/bin/env python3
"""Upload every row of queue.csv to YouTube as a SCHEDULED video (private until publish_at, then public).

  python yt_publish.py queue.csv --dry-run     show what would happen (nothing is uploaded)
  python yt_publish.py queue.csv               upload everything not uploaded yet
  python yt_publish.py queue.csv --only g03    upload only rows whose 'id' contains 'g03'
  python yt_publish.py queue.csv --now         upload and make PUBLIC IMMEDIATELY (ignores publish_at)
  python yt_publish.py queue.csv --now --per-channel 2   same, but only the next 2 videos per channel in this run

queue.csv columns: id, channel, file, title, description, tags, publish_at, made_for_kids, synthetic
  channel      = kahani | interview | gta | cricket   (needs tokens/yt_<channel>.json from yt_auth.py)
  publish_at   = 2026-11-23 19:30           (India time, IST). Must be in the future, otherwise YouTube publishes at once.
  tags         = comma separated.   made_for_kids = no (default) | yes.   synthetic = yes (default; AI voice/animation disclosure)
Official YouTube Data API, videos.insert. Facts (checked on developers.google.com, 2026-11-21): status.publishAt works only when
privacyStatus is private; status.containsSyntheticMedia is the AI-disclosure flag; status.selfDeclaredMadeForKids is the kids flag.
uploaded.json remembers finished rows, so running again never uploads a duplicate.
"""
import csv, json, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
for _s in (sys.stdout, sys.stderr):   # Windows consoles/pipes default to cp1252: an emoji in a title would crash print()
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

HERE = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))
CATEGORY = {"kahani": "24", "interview": "27", "gta": "20", "cricket": "17"}  # Entertainment, Education, Gaming, Sports
done_path = HERE / "uploaded.json"
done = json.loads(done_path.read_text(encoding="utf-8-sig")) if done_path.exists() else {}

def clean(t):
    """YouTube rejects < and > in titles, descriptions and tags."""
    return t.replace("<", " less than ").replace(">", " greater than ").replace("  ", " ")

def public_desc(d):
    """queue.csv ki pehli line 'REVIEW[...]: ...' sirf andar ka note hai (Studio review ke liye): public description mein kabhi nahi."""
    import re
    return re.sub(r"(?im)^REVIEW(\[\w+\])?:.*(\n\s*)*", "", d or "").strip()

def fix_review_desc():
    """Ek baar: pehle upload hui videos ke description se REVIEW line hatao (videos.update = 50 quota/video)."""
    import re
    rows = []
    for q in sorted(HERE.parent.glob("*/queue.csv")):
        try: rows += list(csv.DictReader(open(q, encoding="utf-8-sig")))
        except Exception: pass
    n = 0
    for r in rows:
        rid = (r.get("id") or "").strip(); vid = done.get(rid)
        if not vid or not re.search(r"(?im)^REVIEW(\[\w+\])?:", r.get("description") or ""): continue
        try:
            yt = service(r["channel"].strip()); it = (yt.videos().list(part="snippet", id=vid).execute().get("items") or [None])[0]
            if not it or not re.search(r"(?im)^REVIEW(\[\w+\])?:", it["snippet"].get("description", "")): continue
            sn = it["snippet"]; body = {"title": sn["title"], "description": public_desc(sn.get("description", "")), "categoryId": sn.get("categoryId", "22")}
            if sn.get("tags"): body["tags"] = sn["tags"]
            yt.videos().update(part="snippet", body={"id": vid, "snippet": body}).execute(); n += 1; print(f"FIXED {rid}")
        except Exception as e: print(f"fail {rid}: {str(e)[:100]}")
    print(f"TOTAL {n}")

def only_tags(d):
    import re
    return not re.sub(r"#\w+", "", d or "").strip()

def fix_empty_desc(cap=25, only=None):
    """Ek baar: Inbox ki jo videos sirf hashtags wale description ke saath gayi, unpe queue.csv ka poora text lagao (50 quota/video, max `cap`)."""
    rows = list(csv.DictReader(open(HERE.parent / "week99" / "queue.csv", encoding="utf-8-sig"))); by = {}; n = 0
    for r in rows:
        rid = (r.get("id") or "").strip(); full = public_desc(r.get("description"))
        if only and rid not in only: continue
        if done.get(rid) and not only_tags(full): by.setdefault(r["channel"].strip(), []).append((rid, done[rid], r, full))
    for ch, L in by.items():
        try: yt = service(ch)
        except (Exception, SystemExit) as e: print(f"fail {ch}: {str(e)[:100]}"); continue
        for i in range(0, len(L), 50):
            try: live = {x["id"]: x["snippet"] for x in yt.videos().list(part="snippet", id=",".join(v for _, v, _, _ in L[i:i + 50])).execute().get("items", [])}
            except Exception as e: print(f"fail {ch}: {str(e)[:100]}"); break
            for rid, vid, r, full in reversed(L[i:i + 50]):
                sn = live.get(vid)
                if not sn or not (only or only_tags(sn.get("description"))) or n >= cap: continue
                tags = [t.strip() for t in (r.get("tags") or "").split(",") if t.strip()]
                body = {"title": sn["title"], "description": clean(with_hashtags(full, tags, r["title"]))[:5000], "categoryId": sn.get("categoryId", "22")}
                if sn.get("tags"): body["tags"] = sn["tags"]
                try: yt.videos().update(part="snippet", body={"id": vid, "snippet": body}).execute(); n += 1; print(f"FIXED {rid}")
                except Exception as e: print(f"fail {rid}: {str(e)[:100]}")
    print(f"TOTAL {n}")

def with_hashtags(desc, tags, title=""):
    """Put 3-5 hashtags on the last line of the description (YouTube shows the first 3 above the title). Max 15 allowed."""
    import re
    if re.search(r"(^|\s)#\w", desc): return desc
    want = [t for t in re.findall(r"#\w+", title)]
    for t in tags:
        h = "#" + re.sub(r"[^A-Za-z0-9_]", "", t.lower().replace("c#", "csharp ").replace(".net", "dotnet ").title().replace(" ", ""))
        if len(h) > 2 and h not in want: want.append(h)
    if "#Shorts" not in want: want.insert(0, "#Shorts")
    return desc.rstrip() + "\n\n" + " ".join(want[:5])

def yes(v, default): v = (v or "").strip().lower(); return default if not v else v in ("yes", "y", "true", "1")

def body_for(r, now=False):
    when = datetime.strptime(r["publish_at"].strip(), "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    tags = [t.strip() for t in (r.get("tags") or "").split(",") if t.strip()]
    return {
        "snippet": {"title": clean(r["title"].strip())[:100], "description": clean(with_hashtags(public_desc(r["description"]), tags, r["title"]))[:5000], "tags": [clean(t) for t in tags], "categoryId": CATEGORY.get(r["channel"].strip(), "22")},
        "status": {**({"privacyStatus": "public"} if now else {"privacyStatus": "private", "publishAt": when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")}),
                   "selfDeclaredMadeForKids": yes(r.get("made_for_kids"), False), "containsSyntheticMedia": yes(r.get("synthetic"), True)},
    }, when

def service(channel):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    tok = HERE / "tokens" / f"yt_{channel}.json"
    if not tok.exists(): raise SystemExit(f"tokens/yt_{channel}.json missing: run  python yt_auth.py {channel}")
    return build("youtube", "v3", credentials=Credentials.from_authorized_user_file(str(tok)))

REDATED = Path(__file__).with_name("redated.json")
REDATE_TIME, REDATE_FROM = "21:00", "2026-12-17"     # 21:00 is unused by every queue; from 17 Dec the queues post 1 per channel per day

def new_slot(rid, ch, now):
    """Old (past-dated) video: give it the next free day at 21:00 for its channel. Remembered in redated.json."""
    m = json.loads(REDATED.read_text(encoding="utf-8")) if REDATED.exists() else {}
    if rid in m and datetime.strptime(m[rid]["at"], "%Y-%m-%d %H:%M").replace(tzinfo=IST) > now + timedelta(minutes=20): return m[rid]["at"]
    m.pop(rid, None)
    d = max((now + timedelta(days=1)).date(), datetime.strptime(REDATE_FROM, "%Y-%m-%d").date())
    used = {v["at"][:10] for v in m.values() if v["ch"] == ch}
    while d.isoformat() in used: d += timedelta(days=1)
    at = f"{d.isoformat()} {REDATE_TIME}"; m[rid] = {"ch": ch, "at": at}
    REDATED.write_text(json.dumps(m, indent=1), encoding="utf-8"); return at

def main():
    if "--fix-review" in sys.argv: return fix_review_desc()
    if "--redo-desc" in sys.argv: return fix_empty_desc(only=set(sys.argv[sys.argv.index("--redo-desc") + 1].split(",")))
    if "--fix-empty" in sys.argv: return fix_empty_desc()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv; only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    if not args: raise SystemExit(__doc__)
    q = Path(args[0]); rows = list(csv.DictReader(open(q, encoding="utf-8-sig")))
    now = datetime.now(IST); n = 0
    go = "--now" in sys.argv
    per = int(sys.argv[sys.argv.index("--per-channel") + 1]) if "--per-channel" in sys.argv else None; cnt = {}; blocked = set()
    only_ch = sys.argv[sys.argv.index("--channel") + 1].strip().lower() if "--channel" in sys.argv else None   # e.g. --channel kahani
    future_only = "--future-only" in sys.argv     # autopilot: never upload a row whose time has passed (it would go public at once)
    redate = "--redate-past" in sys.argv          # autopilot: a row whose time has passed gets a NEW future slot (never goes public at once)
    skip_ch = set(x.strip().lower() for x in sys.argv[sys.argv.index("--skip-channels") + 1].split(",")) if "--skip-channels" in sys.argv else set()
    print(f"TOTAL {sum(1 for r in rows if not only or only in r['id'].strip())}", flush=True)   # the bot's progress bar reads this
    for r in rows:
        rid = r["id"].strip()
        if only and only not in rid: continue
        if rid in done: print(f"skip   {rid}: already uploaded ({done[rid]})"); continue
        f = (q.parent / r["file"].strip()).resolve()
        if not f.exists(): print(f"ERROR  {rid}: file not found: {f}"); continue
        ch = r["channel"].strip()
        if only_ch and ch.lower() != only_ch: continue
        if ch.lower() in skip_ch: continue
        if future_only or redate:
            try: _w = datetime.strptime(r["publish_at"].strip(), "%Y-%m-%d %H:%M").replace(tzinfo=IST)
            except Exception: _w = now
            if _w <= now + timedelta(minutes=20):
                if not redate: print(f"skip   {rid}: time nikal gaya ({r['publish_at'].strip()}), future-only mode mein nahi bhejte"); continue
                r["publish_at"] = new_slot(rid, ch, now)
                print(f"redate {rid}: purani date {_w.strftime('%Y-%m-%d %H:%M')} nikal gayi, nayi date {r['publish_at']}")
        if per is not None and cnt.get(ch, 0) >= per: continue
        if ch in blocked: print(f"skip   {rid}: [{ch}] channel ki daily upload limit lag chuki hai (baaki channels chalte rahenge)"); continue
        body, when = body_for(r, go)
        warn = "  !! publish_at is in the past: it would go public IMMEDIATELY" if when <= now else ""
        print(f"{'plan ' if dry else 'upload'} {rid}: [{r['channel']}] {body['snippet']['title']!r}  at {'NOW (public immediately)' if go else when.strftime('%Y-%m-%d %H:%M') + ' IST'}  kids={body['status']['selfDeclaredMadeForKids']} synthetic={body['status']['containsSyntheticMedia']}{warn}")
        if dry: continue
        from googleapiclient.http import MediaFileUpload
        yt = service(r["channel"].strip())
        req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(f), mimetype="video/mp4", resumable=True, chunksize=-1))
        resp = None; tries = 0; failed = False
        from googleapiclient.errors import HttpError
        while resp is None:
            try: _, resp = req.next_chunk()
            except HttpError as e:
                code = getattr(e.resp, "status", 0)
                if code in (500, 502, 503, 504) and tries < 5: tries += 1; print(f"   server busy ({code}), retry {tries}/5"); time.sleep(5); continue
                if "uploadLimitExceeded" in str(e):   # per-CHANNEL daily upload limit: skip only this channel, other channels keep going
                    blocked.add(ch); print(f"   LIMIT: [{ch}] channel ki daily upload limit ({code}). Is channel ke baaki rows skip, kal dobara chalao. Google ka message: {str(e)[:200]}"); failed = True; break
                if "quotaExceeded" in str(e): print(f"   STOP: Google project ki API quota khatam ({code}). Baaki rows kal dobara chalao, ye apne aap wahin se aage badhega. Google ka message: {str(e)[:200]}"); print(f"finished: {n} uploaded"); return
                print(f"   FAILED {rid}: {e}"); failed = True; break
            except Exception as e:
                if "invalid_grant" in str(e):   # the sign-in token expired (Google app in Testing mode: 7 days) or was revoked: retrying cannot help
                    blocked.add(ch); print(f"   TOKEN: [{ch}] ka YouTube sign-in expire ho gaya. Studio → 🔑 YouTube login card → {ch} dabao. Is channel ke baaki rows skip."); print(f"   FAILED {rid}: invalid_grant"); failed = True; break
                if tries < 5: tries += 1; print(f"   network error, retry {tries}/5: {e}"); time.sleep(5); continue
                print(f"   FAILED {rid}: {e}"); failed = True; break
        if failed: continue
        done[rid] = resp["id"]; done_path.write_text(json.dumps(done, indent=1)); n += 1; cnt[ch] = cnt.get(ch, 0) + 1
        print(f"   OK https://www.youtube.com/watch?v={resp['id']}  " + ("(PUBLIC now)" if go else f"(private now, goes public at {when:%H:%M} IST)"))
    print(f"finished: {n} uploaded" + (" (dry run, nothing sent)" if dry else ""))

if __name__ == "__main__": main()
