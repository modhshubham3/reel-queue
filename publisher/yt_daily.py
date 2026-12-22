#!/usr/bin/env python3
"""YouTube: koi schedule nahi. Har run mein har channel ki AGLI video seedha PUBLIC, aur public hone ki jaanch ke baad hi "PUBLIC".
python yt_daily.py ..\\week1\\queue.csv ..\\week2\\queue.csv ...      (purane week pehle)
  --per 1      is run mein har channel ki kitni (default 1)
  --daily 2    ek din mein har channel ki max kitni (default 2; yt_daily.json yaad rakhta hai)
  --dry-run    sirf batao, kuch mat badlo
Kram (har channel): 1) jo video pehle upload ho chuki par abhi private/scheduled hai -> PUBLIC (re-upload nahi, 50 units)
                    2) warna agli nayi video upload, seedha public (privacyStatus=public, publishAt nahi)
Dono ke baad videos.list se dobara padh ke privacyStatus == "public" pakka karte hain. Tabhi line "   PUBLIC ..." chhapti hai.
"""
import csv, json, sys, time
from datetime import datetime
from pathlib import Path
import yt_publish as y   # service(channel), body_for(), uploaded.json (y.done), UTF-8 fix

HERE = Path(__file__).parent
STATE = HERE / "yt_daily.json"          # {"YYYY-MM-DD": {"kahani": 2, ...}}
PUBLIC = HERE / "yt_public.json"         # rid -> video id, jo pakka public hain (dobara check nahi karte: quota bachao)
KEEP = ("license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids", "containsSyntheticMedia")

def jl(p):
    try: return json.loads(p.read_text(encoding="utf-8"))
    except Exception: return {}

def save_state(st, today, ch, rid, r, vid=None):
    log = [x for x in st.get("log", []) if x.get("d") == today][-40:]
    log.append({"d": today, "t": datetime.now().strftime("%H:%M"), "ch": ch, "id": rid, "title": (r.get("title") or "")[:90], "yt": vid or y.done.get(rid)})
    STATE.write_text(json.dumps({today: st.get(today, {}), "log": log}), encoding="utf-8"); st["log"] = log

def statuses(yt, vids):
    out = {}
    for i in range(0, len(vids), 50):
        for it in yt.videos().list(part="status", id=",".join(vids[i:i + 50])).execute().get("items", []): out[it["id"]] = it["status"]
    return out

def verify(yt, vid, tries=4):
    for _ in range(tries):
        try:
            it = yt.videos().list(part="status", id=vid).execute().get("items", [])
            if it and it[0]["status"].get("privacyStatus") == "public": return True
        except Exception: pass
        time.sleep(5)
    return False

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args: raise SystemExit(__doc__)
    dry = "--dry-run" in sys.argv
    per = int(sys.argv[sys.argv.index("--per") + 1]) if "--per" in sys.argv else 1
    daily = int(sys.argv[sys.argv.index("--daily") + 1]) if "--daily" in sys.argv else 2
    only_ch = sys.argv[sys.argv.index("--channel") + 1].strip().lower() if "--channel" in sys.argv else None
    rows = []
    for q in args:
        q = Path(q)
        if not q.is_file(): continue   # "--skipch ''" jaise flag values ("" = ".") folder hote hain, file nahi
        for r in csv.DictReader(open(q, encoding="utf-8-sig")): r["_q"] = q; rows.append(r)
    today = datetime.now().strftime("%Y-%m-%d"); st = jl(STATE); cnt = st.get(today, {}); pub = jl(PUBLIC)
    chans = [c for c in dict.fromkeys(r["channel"].strip() for r in rows) if not only_ch or c.lower() == only_ch]
    skipch = set(sys.argv[sys.argv.index("--skipch") + 1].split(",")) if "--skipch" in sys.argv else set()
    chans = [c for c in chans if c not in skipch]   # yt_order.json yt_slots_only: ye channel is slot mein nahi
    o = jl(HERE / "yt_order.json"); inbox_only = set(o.get("inbox_only", [])); per_day = o.get("per_day", {})
    rows = [r for r in rows if r["channel"].strip() not in inbox_only or r["_q"].parent.name == "week99"]
    rv = jl(HERE / "review.json"); yes = set(rv.get("yes", []))   # Studio 🙋: priority=review videos sirf owner ke ✅ ke baad; ❌ kabhi nahi
    hold = set(o.get("hold", [])) | set(rv.get("no", [])) | {r["id"].strip() for r in rows if (r.get("priority") or "").strip().lower() == "review" and r["id"].strip() not in yes}
    rows = [r for r in rows if r["id"].strip() not in hold]   # roki hui videos   # yt_order.json: in channels ki purani line ruki hai, sirf Inbox
    print(f"TOTAL {len(chans) * per}", flush=True)
    from googleapiclient.errors import HttpError
    made = 0
    for ch in chans:
        dmax = min(daily, per_day[ch]) if ch in per_day and daily < 99 else daily
        left = min(per, dmax - cnt.get(ch, 0))
        if left <= 0: print(f"skip   [{ch}]: aaj ke {dmax} public ho chuke (din ki limit)"); continue
        mine = [r for r in rows if r["channel"].strip() == ch]
        try: yt = None if dry else y.service(ch)
        except SystemExit as e: print(f"   FAILED [{ch}]: {e}"); continue
        try:
            # 1) pehle se upload, par public nahi
            up = [(r["id"].strip(), y.done[r["id"].strip()]) for r in mine if r["id"].strip() in y.done and r["id"].strip() not in pub]
            if up and not dry:
                S = statuses(yt, [v for _, v in up])
                for rid, v in up:
                    if S.get(v, {}).get("privacyStatus") == "public": pub[rid] = v
                PUBLIC.write_text(json.dumps(pub, indent=1), encoding="utf-8")
                for rid, v in up:
                    if left <= 0: break
                    s = S.get(v)
                    if not s or s.get("privacyStatus") == "public": continue
                    r = next(x for x in mine if x["id"].strip() == rid)
                    print(f"public {rid}: [{ch}] {r['title'][:60]!r} (pehle {s.get('privacyStatus')}" + (", schedule hata diya" if s.get("publishAt") else "") + ")", flush=True)
                    yt.videos().update(part="status", body={"id": v, "status": {**{k: s[k] for k in KEEP if k in s}, "privacyStatus": "public"}}).execute()
                    if verify(yt, v):
                        pub[rid] = v; PUBLIC.write_text(json.dumps(pub, indent=1), encoding="utf-8"); cnt[ch] = cnt.get(ch, 0) + 1; left -= 1; made += 1
                        st[today] = cnt; save_state(st, today, ch, rid, r)
                        print(f"   PUBLIC https://youtube.com/shorts/{v}  [{ch}] {r['title'][:70]}", flush=True)
                    else: print(f"   FAILED {rid}: public kiya par YouTube abhi bhi public nahi dikha raha. Agli baar phir try.")
            # 2) nayi video: upload seedha public
            for r in mine:
                if left <= 0: break
                rid = r["id"].strip()
                if rid in y.done: continue
                f = (r["_q"].parent / r["file"].strip()).resolve()
                if not f.exists(): print(f"skip   {rid}: file laptop pe nahi ({f.name})"); continue
                if not (r.get("publish_at") or "").strip(): r["publish_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                try: body, _ = y.body_for(r, now=True)
                except ValueError: r["publish_at"] = datetime.now().strftime("%Y-%m-%d %H:%M"); body, _ = y.body_for(r, now=True)
                print(f"{'plan ' if dry else 'upload'} {rid}: [{ch}] {body['snippet']['title']!r} -> seedha PUBLIC", flush=True)
                if dry: left -= 1; continue
                from googleapiclient.http import MediaFileUpload
                req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(f), mimetype="video/mp4", resumable=True, chunksize=-1))
                resp, tries = None, 0
                while resp is None:
                    try: _, resp = req.next_chunk()
                    except HttpError as e:
                        if getattr(e.resp, "status", 0) in (500, 502, 503, 504) and tries < 5: tries += 1; time.sleep(5); continue
                        raise
                    except Exception as e:
                        if "invalid_grant" in str(e): raise
                        if tries < 5: tries += 1; print(f"   network error, retry {tries}/5"); time.sleep(5); continue
                        raise
                vid = resp["id"]; y.done[rid] = vid; y.done_path.write_text(json.dumps(y.done, indent=1))
                if verify(yt, vid):
                    pub[rid] = vid; PUBLIC.write_text(json.dumps(pub, indent=1), encoding="utf-8"); cnt[ch] = cnt.get(ch, 0) + 1; left -= 1; made += 1
                    st[today] = cnt; save_state(st, today, ch, rid, r)
                    print(f"   PUBLIC https://youtube.com/shorts/{vid}  [{ch}] {body['snippet']['title'][:70]}", flush=True)
                else: print(f"   FAILED {rid}: upload hua ({vid}) par public pakka nahi hua. Agli baar 'pehle se upload' wale raste se public hogi.")
            if left > 0 and not dry: print(f"skip   [{ch}]: aur video nahi bachi (sab public / file nahi)")
        except HttpError as e:
            s = str(e)
            if "uploadLimitExceeded" in s: print(f"   LIMIT: [{ch}] channel ki aaj ki upload limit. Kal phir.")
            elif "quotaExceeded" in s: print(f"   STOP: Google API quota khatam. Kal phir apne aap."); break
            elif "insufficientPermissions" in s or getattr(e.resp, "status", 0) == 403: print(f"   FAILED [{ch}]: permission nahi. yt_auth.py {ch} se dobara login. {s[:150]}")
            else: print(f"   FAILED [{ch}]: {s[:250]}")
        except Exception as e:
            if "invalid_grant" in str(e): print(f"   TOKEN: [{ch}] ka YouTube login expire. Studio → 🔑 YouTube login card se login karo")
            else: print(f"   FAILED [{ch}]: {str(e)[:250]}")
    print(f"finished: {made} public" + (" (dry run)" if dry else ""))

if __name__ == "__main__": main()
