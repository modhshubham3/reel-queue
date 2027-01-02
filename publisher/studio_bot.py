#!/usr/bin/env python3
"""studio_bot.py: run the weekly YouTube/Instagram publishing from your phone through a private Telegram bot.

Only talks OUT to Telegram (no ports to open) and only obeys the one chat in CHAT_ID. Secrets live in bot.env (see bot.env.example).
EASY MODE: send /menu (or any message) and tap the buttons. Anything that uploads asks "Haan / Nahi" first (120 seconds).
The old typed commands (/ytcheck /yt2upload /yt3upload /yt3 ID /igcheck /ig ID /update /confirm /cancel ...) still work.
"""
import csv, difflib, html, io, json, os, re, subprocess, sys, threading, time, zlib
from datetime import datetime
from pathlib import Path
import requests

HERE = Path(__file__).resolve().parent
WEEK = HERE.parent / "week1"
RAW = "https://raw.githubusercontent.com/modhshubham3/reel-queue/ccr-cb619668-8pcm8x"
FILES = ("ig_publish.py", "yt_publish.py", "yt_daily.py", "yt_niche.py", "yt_replies.py", "yt_hashtags.py", "yt_auth.py", "yt_make_public.py", "yt_go_public.py", "yt_stats.py", "yt_report.py", "hook_variants.json", "yt_order.json", "studio_bot.py", "ask.py", "notify.py", "UPLOAD_MENU.bat", "UPDATE.bat", "run_studio_bot.bat")
CONFIRM_SECONDS = 120

def load_env():
    f = HERE / "bot.env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"'))
load_env()
TOKEN = os.environ.get("BOT_TOKEN", ""); CHAT = str(os.environ.get("CHAT_ID", "")).strip()
API = os.environ.get("TELEGRAM_API", "https://api.telegram.org") + f"/bot{TOKEN}/"
http = requests.Session(); pending = {}; busy = threading.Lock()
_tls = threading.local()
def cur_chat(): return getattr(_tls, "chat", None) or CHAT   # who the current command came from (threads started for a helper must set it again)

def log(m): print(time.strftime("%H:%M:%S"), m, flush=True)
from collections import deque
OUTLOG = deque(maxlen=60)   # the owner's last bot messages, shown in the dashboard's Log tab
def tg(method, **kw):
    r = http.post(API + method, timeout=kw.pop("t", 70), **kw); return r.json()
def send(text, buttons=None, html_mode=False):
    """buttons = [[(label, callback_data), ...], ...]; callback_data is just a command like "/status" (max 64 bytes).
    html_mode=True: text may contain <b>/<code> tags (a <code> block copies with one tap on the phone)."""
    if html_mode and len(text) > 3900: html_mode = False; text = re.sub(r"<[^>]+>", "", text)   # never cut a tag in half
    if cur_chat() == CHAT: OUTLOG.append({"t": int(time.time()), "m": text[:1500]})
    chunks = [text[i:i + 3900] for i in range(0, max(len(text), 1), 3900)]
    for n, c in enumerate(chunks):
        data = {"chat_id": cur_chat(), "text": c}
        if html_mode: data["parse_mode"] = "HTML"
        if buttons and n == len(chunks) - 1:
            data["reply_markup"] = json.dumps({"inline_keyboard": [[({"text": l, "url": d} if d.startswith("https://") else {"text": l, "callback_data": d}) for l, d in row] for row in buttons]})
        r = tg("sendMessage", data=data, t=30)
    return ((r or {}).get("result") or {}).get("message_id")

WEEK2 = HERE.parent / "week2"; Q2 = str(WEEK2 / "queue.csv")
WEEK3 = HERE.parent / "week3"; Q3 = str(WEEK3 / "queue.csv")
Q = str(WEEK / "queue.csv"); M = str(WEEK / "meta.json")
WEEK4 = HERE.parent / "week4"; Q4 = str(WEEK4 / "queue.csv")
WEEK5 = HERE.parent / "week5"; Q5 = str(WEEK5 / "queue.csv")
WEEK6 = HERE.parent / "week6"; Q6 = str(WEEK6 / "queue.csv")
WEEK7 = HERE.parent / "week7"; Q7 = str(WEEK7 / "queue.csv")
WEEK8 = HERE.parent / "week8"; Q8 = str(WEEK8 / "queue.csv")
WEEK9 = HERE.parent / "week9"; Q9 = str(WEEK9 / "queue.csv")   # laptop Claude: the other 21 Week-6 stories as ~1 min parts (tools/split_parts.py)
WEEK10 = HERE.parent / "week10"; Q10 = str(WEEK10 / "queue.csv")   # laptop Claude: NEW ~1 min Shorts (5 beats each), made 1 Dec 2026, from 17 Dec
WEEK11 = HERE.parent / "week11"; Q11 = str(WEEK11 / "queue.csv")   # laptop Claude: 30 NEW ~1 min Shorts, made 3 Dec 2026, 21-30 Dec
WEEK12 = HERE.parent / "week12"; Q12 = str(WEEK12 / "queue.csv")   # laptop Claude: 30 NEW ~1 min Shorts, made 4 Dec 2026, 31 Dec - 9 Jan
WEEK13 = HERE.parent / "week13"; Q13 = str(WEEK13 / "queue.csv")   # laptop Claude: 30 NEW ~1 min Shorts, made 6 Dec 2026, 10-19 Jan
WEEK14 = HERE.parent / "week14"; Q14 = str(WEEK14 / "queue.csv")   # laptop Claude: 30 NEW ~1 min Shorts, made 7 Dec 2026, 20-29 Jan
WEEK15 = HERE.parent / "week15"; Q15 = str(WEEK15 / "queue.csv")   # laptop Claude: 30 NEW ~1 min Shorts, made 7-8 Dec 2026, 30 Jan - 8 Feb 2027
WEEK16 = HERE.parent / "week16"; Q16 = str(WEEK16 / "queue.csv")   # laptop Claude: 30 NEW ~1 min Shorts, made 8 Dec 2026, 9-18 Feb 2027
WEEK17 = HERE.parent / "week17"; Q17 = str(WEEK17 / "queue.csv")   # laptop Claude: 30 NEW ~1 min Shorts, made 8 Dec 2026, 19-28 Feb 2027
WEEK18 = HERE.parent / "week18"; Q18 = str(WEEK18 / "queue.csv")   # laptop Claude: 30 NEW ~1 min Shorts, made 8 Dec 2026, 1-10 Mar 2027
WEEKS = {"1": ("Week 1", Q), "2": ("Week 2", Q2), "3": ("Week 3", Q3), "4": ("Week 4", Q4), "5": ("Week 5 (v2)", Q5), "6": ("Week 6 (lambi kahani)", Q6), "7": ("Week 7 (Shorts parts)", Q7), "8": ("Week 8 (Shorts parts)", Q8), "9": ("Week 9 (Shorts parts)", Q9), "10": ("Week 10 (naye 1-min Shorts)", Q10), "11": ("Week 11 (30 naye 1-min Shorts)", Q11), "12": ("Week 12 (30 naye 1-min Shorts)", Q12), "13": ("Week 13 (30 naye 1-min Shorts)", Q13), "14": ("Week 14 (30 naye 1-min Shorts)", Q14), "15": ("Week 15 (30 naye 1-min Shorts)", Q15), "16": ("Week 16 (30 naye 1-min Shorts)", Q16), "17": ("Week 17 (30 naye 1-min Shorts)", Q17), "18": ("Week 18 (30 naye 1-min Shorts)", Q18)}
for _q in sorted(HERE.parent.glob("week*/queue.csv")):   # any new weekN folder (made by the laptop Claude) shows up without editing this file
    _n = _q.parent.name[4:]
    if _n.isdigit() and _n not in WEEKS: WEEKS[_n] = (f"Week {_n}", str(_q))

# ---------------------------------------------------------------- sending videos to the phone
def send_video(path, caption=""):
    p = Path(path)
    if not p.exists(): send(f"Video nahi mila: {p.name}"); return False
    if p.stat().st_size > 49 * 1024 * 1024: send(f"{p.name} 49 MB se bada hai, Telegram bot isse nahi bhej sakta."); return False
    with open(p, "rb") as fh:
        r = http.post(API + "sendVideo", data={"chat_id": cur_chat(), "caption": caption[:1000], "supports_streaming": "true"},
                      files={"video": (p.name, fh, "video/mp4")}, timeout=600).json()
    if not r.get("ok"): send(f"{p.name} nahi gaya: {str(r.get('description'))[:120]}")
    return bool(r.get("ok"))

video_lock = threading.Lock()
def watch(week, lane=""):
    """send the videos of one week's queue (optionally one lane) to the chat, one by one"""
    def work():
        if not video_lock.acquire(blocking=False): send("Videos pehle se bhej raha hoon, thoda ruko."); return
        try:
            rows = [r for r in qrows(WEEKS[week][1]) if not lane or r["channel"].strip() == lane]
            if not rows: send(f"{WEEKS[week][0]}: koi video nahi mila."); return
            send(f"🎬 {WEEKS[week][0]}" + (f" ({CH_LABEL.get(lane, lane)})" if lane else "") + f": {len(rows)} videos bhej raha hoon...")
            ok = 0
            for r in rows:
                ok += send_video(Path(WEEKS[week][1]).parent / r["file"].strip(), f"{r['id']} · {r['title']}")
            send(f"✅ {ok}/{len(rows)} videos bhej diye.", [[("📊 Status", "/status"), ("🏠 Menu", "/menu")]])
        except Exception as e: send(f"Error: {e}")
        finally: video_lock.release()
    threading.Thread(target=work, daemon=True).start()

NEW_DIR = HERE.parent / "out" / "v2"; SEEN = HERE / "watch_sent.json"
OLD_V2 = ["v2-jwt", "v2-dhruv", "v2-fog", "v2-union", "v2-null", "v2-rank", "v2-bandar-pul", "v2-shravan", "v2-govardhan", "v2-inputbuffer", "v2-hitstop", "v2-navmesh"]
def watch_new_videos():
    """every finished new video in out/v2 goes to the phone by itself, once. 'Finished' = size unchanged for 2 checks and older than 60 s."""
    d = jload(SEEN); sent = d.get("mtimes") or {s: 0 for s in d.get("sent", OLD_V2)}   # stem -> mtime of the version already sent (0 = old, never resend)
    sizes = {}
    while True:
        try:
            for f in sorted(NEW_DIR.glob("*.mp4")) if NEW_DIR.exists() else []:
                st = f.stat(); prev = sent.get(f.stem)
                if prev is not None and (prev == 0 or st.st_mtime <= prev + 1): continue          # this version already sent
                if st.st_size < 200_000 or time.time() - st.st_mtime < 60 or sizes.get(f.stem) != st.st_size: sizes[f.stem] = st.st_size; continue
                sent[f.stem] = st.st_mtime; SEEN.write_text(json.dumps({"mtimes": sent}))           # remember first: never sent twice
                with video_lock:
                    send_video(f, f"🎬 {'UPDATED (theek kiya hua) version' if prev else 'Naya video bana'}: {f.stem}  ({st.st_size / 1048576:.1f} MB, {time.strftime('%H:%M')})")
                log(f"auto-sent new video {f.name}")
        except Exception as e: log(f"watch error: {e}")
        time.sleep(30)

OUTBOX = HERE / "outbox"
def outbox_loop():
    """Claude (or any local script) drops outbox/*.json = {"text": "...", "videos": [{"path": "...", "caption": "..."}]};
    the bot sends it and moves the file to outbox/sent/. No secrets are needed outside the bot."""
    (OUTBOX / "sent").mkdir(parents=True, exist_ok=True); (OUTBOX / "failed").mkdir(exist_ok=True)
    while True:
        try:
            for job in sorted(OUTBOX.glob("*.json")):
                try: d = json.loads(job.read_text(encoding="utf-8-sig"))   # -sig: files written on Windows often start with a BOM
                except Exception as e:
                    log(f"outbox bad file {job.name}: {e}"); job.rename(OUTBOX / "failed" / job.name); continue
                job.rename(OUTBOX / "sent" / job.name)            # claim it first: never sent twice
                if d.get("text"): send(d["text"], [[("📊 Status", "/status"), ("🏠 Menu", "/menu")]])
                with video_lock:
                    for v in d.get("videos", []): send_video((HERE / v["path"]).resolve() if not Path(v["path"]).is_absolute() else v["path"], v.get("caption", ""))
                log(f"outbox sent: {job.name}")
        except Exception as e: log(f"outbox error: {e}")
        time.sleep(20)
CHANNELS = ("interview", "kahani", "gta", "cricket")
CH_LABEL = {"interview": "Interview", "kahani": "Kahani", "gta": "GTA", "cricket": "Cricket"}

def qrows(path):
    p = Path(path)
    return list(csv.DictReader(open(p, encoding="utf-8-sig"))) if p.exists() else []
def jload(p):
    """UTF-8 always (Windows' default cp1252 breaks on emoji/Hindi), BOM tolerated; a broken file reads as empty instead of killing the caller"""
    p = Path(p)
    if not p.exists(): return {}
    try: return json.loads(p.read_bytes().decode("utf-8-sig"))
    except Exception: return json.loads(p.read_bytes().decode("utf-8", "replace"))

def get_week(n):
    """download weekN/queue.csv and every video it lists from the public reel-queue repo (skips files already complete)"""
    W = HERE.parent / f"week{n}"
    def work():
        if not busy.acquire(blocking=False): send("Ek kaam pehle se chal raha hai, thoda ruko."); return
        try:
            send(f"▶ Week {n} download shuru...")
            (W / "videos").mkdir(parents=True, exist_ok=True)
            r = requests.get(f"{RAW}/week{n}/queue.csv", timeout=60); r.raise_for_status(); (W / "queue.csv").write_bytes(r.content)
            rows_ = list(csv.DictReader(open(W / "queue.csv", encoding="utf-8-sig"))); got = miss = 0; last = time.time()
            JOB.clear(); JOB.update({"label": f"Week {n} download (laptop pe)", "start": int(time.time()), "n": 0, "total": len(rows_), "ok": 0, "fail": 0, "last": ""})
            for row in rows_:
                JOB.update({"n": got + miss, "ok": got, "fail": miss, "last": row["file"].strip()[-60:]})
                dest = W / row["file"].strip()
                try:
                    h = requests.head(f"{RAW}/week{n}/{row['file'].strip()}", timeout=60, allow_redirects=True)
                    size = int(h.headers.get("Content-Length", 0))
                    if dest.exists() and size and dest.stat().st_size == size: got += 1; continue
                    with requests.get(f"{RAW}/week{n}/{row['file'].strip()}", stream=True, timeout=300) as rr:
                        rr.raise_for_status()
                        with open(dest, "wb") as fh:
                            for chunk in rr.iter_content(1 << 20): fh.write(chunk)
                    got += 1
                except Exception as e:
                    miss += 1; send(f"FAIL {row['id']}: {str(e)[:100]}")
                if time.time() - last > 25: send(f"... {got}/{len(rows_)} videos aa chuke"); last = time.time()
            send(f"✅ Week {n}: {got}/{len(rows_)} videos laptop par hain" + (f", {miss} fail (dobara dabao)" if miss else f". Ab YouTube ▶ Week {n} se check aur upload."), [[("▶️ YouTube", "/youtube"), ("🏠 Menu", "/menu")]])
        except Exception as e: send(f"Error: {e}")
        finally: JOB.clear(); busy.release()
    threading.Thread(target=work, daemon=True).start()

def get_week2(): get_week("2")

# ---------------------------------------------------------------- INBOX: cloud (Claude) mein bani videos laptop tak apne aap
# Cloud: video reel-queue/inbox/videos/ mein + row inbox/queue.csv mein (publisher/inbox_add.py). Laptop: har 10 min yahan se download -> week99 = "📥 Inbox".
# Download .part mein hota hai aur queue.csv tabhi likhi jaati hai jab file poori ho, isliye autopilot kabhi aadhi file nahi uthata.
INBOX_N = "99"; INBOX_DIR = HERE.parent / f"week{INBOX_N}"
def inbox_reg():
    if (INBOX_DIR / "queue.csv").exists(): WEEKS[INBOX_N] = ("📥 Inbox (cloud se)", str(INBOX_DIR / "queue.csv"))
inbox_reg()
inbox_lock = threading.Lock(); SYNCED = []
def inbox_sync(manual=False):
    if not inbox_lock.acquire(blocking=False):
        if manual: send("Inbox pehle se check ho raha hai.")
        return
    try:
        _tls.chat = CHAT
        r = requests.get(f"{RAW}/inbox/queue.csv?t={int(time.time())}", timeout=60)
        if r.status_code == 404:
            if manual: send("📥 Inbox khaali hai (cloud ne abhi koi video nahi bheji).")
            return
        r.raise_for_status()
        txt = r.content.decode("utf-8-sig"); rd = csv.DictReader(io.StringIO(txt, newline="")); rows_ = list(rd); cols = rd.fieldnames or []
        have = {(x.get("id") or "").strip() for x in qrows(INBOX_DIR / "queue.csv")}
        (INBOX_DIR / "videos").mkdir(parents=True, exist_ok=True); ok = []; new = []; fail = []
        for row in rows_:
            rid = (row.get("id") or "").strip(); f = (row.get("file") or "").strip()
            if not rid or not f or ".." in f: continue
            dest = INBOX_DIR / f
            try:
                if not dest.exists():
                    tmp = dest.with_name(dest.name + ".part")
                    with requests.get(f"{RAW}/inbox/{f}", stream=True, timeout=300) as rr:
                        rr.raise_for_status()
                        with open(tmp, "wb") as fh:
                            for chunk in rr.iter_content(1 << 20): fh.write(chunk)
                    if tmp.stat().st_size < 50_000: tmp.unlink(); raise RuntimeError("file bahut chhoti, shayad adhuri")
                    tmp.replace(dest)
                ok.append(row)
                if rid not in have:
                    new.append(row); cur = qrows(INBOX_DIR / "queue.csv")      # har video aate hi list mein: agli badi file ka intezaar nahi
                    with open(INBOX_DIR / "queue.csv.tmp", "w", encoding="utf-8-sig", newline="") as fh:
                        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(cur + [row])
                    (INBOX_DIR / "queue.csv.tmp").replace(INBOX_DIR / "queue.csv"); inbox_reg()
            except Exception as e: fail.append(f"{rid}: {str(e)[:80]}")
        files = {x["id"].strip(): x.get("file") or "" for x in ok}   # video badli ho to cloud naye naam (..-v2.mp4) se bhejta hai: wahi naam yahan bhi
        fresh = {x["id"].strip(): x.get("description") for x in ok}   # 25 Dec tak description ki lines jud ke khaali ho jaati thi: purani rows ka text bhi GitHub wala karo
        if new or not (INBOX_DIR / "queue.csv").exists() or any(x["id"].strip() in fresh and ((x.get("description") or "") != (fresh[x["id"].strip()] or "") or (x.get("file") or "") != files[x["id"].strip()]) for x in qrows(INBOX_DIR / "queue.csv")):
            with open(INBOX_DIR / "queue.csv", "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(ok)
            inbox_reg()
        SYNCED.append(1); del SYNCED[1:]
        if new or fail or manual:
            send("📥 Inbox: " + (f"{len(new)} nayi video cloud se laptop pe aa gayi ✅\n" + "\n".join(f"• {CH_LABEL.get(x['channel'].strip(), x['channel'])}: {clean_title(x)[:60]}" for x in new[:10]) + "\nApne slot pe YouTube + Insta pe khud chali jayengi." if new else f"kuch naya nahi ({len(ok)} video pehle se laptop pe).")
                 + ("\n\n⚠ " + "\n⚠ ".join(fail[:5]) if fail else ""),
                 ([[("⚡ Priority abhi post karo", "/priority now")]] if any((x.get("priority") or "").strip().lower() == "yes" for x in new) else []) + [[("📊 Status", "/status"), b_menu()[0]]])
    except Exception as e:
        log(f"inbox error: {str(e)[:120]}")
        if manual: send(f"Inbox error: {str(e)[:150]}")
    finally: inbox_lock.release()

REVIEW = HERE / "review.json"   # owner ka Yes/No: {"yes": [ids], "no": [ids]} (Studio ke 🙋 card se)
def review_rows():
    """Inbox ki priority=review videos (factory ko doubt tha) jinpe owner ne abhi Yes/No nahi diya"""
    rv = jload(REVIEW); done = set(rv.get("yes", [])) | set(rv.get("no", []))
    return [r for r in qrows(INBOX_DIR / "queue.csv") if (r.get("priority") or "").strip().lower() == "review" and r["id"].strip() not in done]
def held_ids():
    """yt_order.json hold + review wali jinpe abhi ✅ nahi + jinpe ❌. Ye kahin post nahi hoti."""
    rv = jload(REVIEW); yes = set(rv.get("yes", []))
    h = set(order_cfg().get("hold", [])) | set(rv.get("no", []))
    for r in qrows(INBOX_DIR / "queue.csv"):
        if (r.get("priority") or "").strip().lower() == "review" and r["id"].strip() not in yes: h.add(r["id"].strip())
    return h
YT_PROF = {   # Profile doctor ka YouTube text (Studio PSUG ke saath same rakho). Sirf yahi text lagta hai, command se koi free text nahi.
    "cricket": {"desc": "Cricket rules explained in under a minute. Every day: one tricky OUT or NOT OUT situation, the exact MCC law, and the big cricket news (IPL, India, World Cup). Subscribe and test your cricket brain.", "kw": "cricket rules, cricket laws, out or not out, ipl news, cricket shorts, mcc laws, cricket quiz"},
    "interview": {"desc": "Har din ek interview sawaal aur uska sahi jawab, 1 minute mein. Freshers, HR round, salary negotiation, resume tips. Subscribe karo aur agla interview crack karo.", "kw": "interview tips, hr interview questions, freshers interview, salary negotiation, resume tips, job interview hindi"},
    "kahani": {"desc": "Sachchi kahaniyan, 1 minute mein. Asli log, asli himmat: har kahani verified sources se. Roz ek nayi kahani. Subscribe karo.", "kw": "sachchi kahani, real story hindi, inspiring stories, kahaniyan, true story shorts"},
    "gta": {"desc": "GTA news, leaks jo sach nikle, aur sabse mazedaar moments. Subscribe karo.", "kw": "gta 6, gta vi news, gta moments, gta shorts"}}
def yt_prof_set(ch, what):
    """Studio 'Laga do' button: channel description / keywords YouTube API se badlo (channels.update = 50 quota units). Purana brandingSettings rakh ke sirf ek field badalta hai."""
    try:
        ai = ((jload(PROFAI).get("ch") or {}).get(ch) or {}); t = ai.get("ytDesc" if what == "desc" else "ytKw") or YT_PROF.get(ch, {}).get(what)
        if not t: send(f"❌ ytprof: '{ch} {what}' ka text nahi hai."); return
        import yt_publish as y
        yt = y.service(ch); it = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]
        bc = dict((it.get("brandingSettings") or {}).get("channel") or {}); old = bc.get("description" if what == "desc" else "keywords", "")
        bc["description" if what == "desc" else "keywords"] = t
        yt.channels().update(part="brandingSettings", body={"id": it["id"], "brandingSettings": {"channel": bc}}).execute()
        send(f"✅ YouTube {LABEL.get(ch, ch) if 'LABEL' in globals() else ch}: {'description' if what == 'desc' else 'keywords'} badal diya.\nPehle: {(old or '(khaali)')[:120]}\nAb: {t[:120]}")
        threading.Thread(target=lambda: subprocess.run([sys.executable, str(HERE / "yt_stats.py")], cwd=str(HERE), timeout=600), daemon=True).start()
    except Exception as e: send(f"❌ YouTube profile update fail: {str(e)[:200]}")

def review_set(ans, rid):
    rv = jload(REVIEW); rv.setdefault("yes", []); rv.setdefault("no", [])
    for k in ("yes", "no"):
        if rid in rv[k]: rv[k].remove(rid)
    rv[ans].append(rid); REVIEW.write_text(json.dumps(rv), encoding="utf-8"); FORCE_DATA.set()
    r = next((x for x in qrows(INBOX_DIR / "queue.csv") if x["id"].strip() == rid), None)
    send(("✅ Haan: " if ans == "yes" else "❌ Nahi: ") + (clean_title(r)[:70] if r else rid) + ("\nApne slot pe post ho jayegi." if ans == "yes" else "\nYe video kahin post nahi hogi."))

def review_bulk(ans, ids):
    """Studio 'Jaldi chhaanto': ek saath kai Haan/Nahi, ek hi message"""
    have = {r["id"].strip() for r in qrows(INBOX_DIR / "queue.csv")}; ids = [i for i in ids if i in have]
    rv = jload(REVIEW); rv.setdefault("yes", []); rv.setdefault("no", [])
    for k in ("yes", "no"): rv[k] = [i for i in rv[k] if i not in ids]
    rv[ans] += ids; REVIEW.write_text(json.dumps(rv), encoding="utf-8"); FORCE_DATA.set()
    send(f"{'✅' if ans == 'yes' else '❌'} Chhaant: {len(ids)} video {'Haan' if ans == 'yes' else 'Nahi'}")

REVIEW_AUTO_H = 3   # owner (19 Dec): "Auto post karo, intervention kam ho". Sirf naye-format wale review: 3 ghante jawab nahi = khud Haan.
def review_kind(r):
    """'format' = shak sirf naye format ka (facts pakke) -> 3 ghante baad khud post. 'fact' = facts/controversy/asli insaan -> kabhi khud nahi."""
    w = ((r.get("description") or "").strip().splitlines() or [""])[0]
    if re.match(r"^REVIEW\[format\]", w, re.I): return "format"
    if re.match(r"^REVIEW\[", w, re.I): return "fact"
    if re.search(r"source|fact|wikipedia|controvers|aarop|maut|insaan|person|claim|pakka nahi|unconfirm", w, re.I): return "fact"
    return "format" if re.search(r"format|pehli|first|naya|experiment", w, re.I) else "fact"
def review_auto():
    rv = jload(REVIEW); seen = rv.setdefault("seen", {}); now = int(time.time()); ch = False
    for r in review_rows():
        rid = r["id"].strip()
        if rid not in seen: seen[rid] = now; ch = True
    if ch: REVIEW.write_text(json.dumps(rv), encoding="utf-8")
    for r in review_rows():
        rid = r["id"].strip()
        if review_kind(r) == "format" and now - seen.get(rid, now) > REVIEW_AUTO_H * 3600:
            review_set("yes", rid); send(f"⏰ {REVIEW_AUTO_H} ghante koi jawab nahi aaya. Shak sirf naye format ka tha (facts pakke), isliye khud Haan kar diya. Rokna ho to: /review no {rid}")

POSTNOW = HERE / "postnow.json"   # Studio 📥 Inbox ka "⚡ Abhi post karo": {"ids": [...]} — queue.csv chhue bina priority jaisa
def post_now(rid):
    r = next((x for x in qrows(INBOX_DIR / "queue.csv") if x["id"].strip() == rid), None)
    if not r: send(f"❌ Inbox mein '{rid}' nahi mili (laptop pe abhi aayi nahi?)."); return
    rv = jload(REVIEW)
    if rid in rv.get("no", []) or (r.get("priority") or "").strip().lower() == "review": review_set("yes", rid)   # tumne khud dabaya = Haan
    d = jload(POSTNOW); ids = d.get("ids", [])
    if rid not in ids: ids.append(rid)
    POSTNOW.write_text(json.dumps({"ids": ids[-200:]}), encoding="utf-8"); priority_now()
def inbox_list():
    """Studio 📥 Inbox: har video ka haal (YouTube/Insta gayi ya nahi, ruki hai ya nahi)"""
    y = set(jload(HERE / "uploaded.json")); pub, man = ig_done_ids(); igd = pub | man; hold = held_ids(); out = []; rv = jload(REVIEW)
    igp = set((igapi_state().get("pending") or {}).keys())
    for r in qrows(INBOX_DIR / "queue.csv"):
        rid = r["id"].strip(); ch = r["channel"].strip()
        out.append({"id": rid, "ch": ch, "title": clean_title(r)[:90], "file": r["file"].strip(), "yt": rid in y, "ig": rid in igd, "ig_wait": rid in igp and rid not in igd, "ig_need": ch in CH_HANDLE and rid not in yt_only(),
                    "held": rid in hold, "pr": (r.get("priority") or "").strip().lower(), "here": (INBOX_DIR / r["file"].strip()).exists(), "ok": rid in rv.get("yes", []), "no": rid in rv.get("no", []),
                    "why": re.sub(r"^REVIEW(\[\w+\])?:\s*", "", ((r.get("description") or "").strip().splitlines() or [""])[0])[:120] if (r.get("priority") or "").strip().lower() == "review" else ""})
    return out[-120:]
def prio_rows():
    """Inbox ki priority=yes videos jo abhi kahin baaki hain -> [(row, yt_baaki, ig_baaki)]"""
    y = set(jload(HERE / "uploaded.json")); pub, man = ig_done_ids(); igd = pub | man; out = []
    hold = held_ids()
    for r in qrows(INBOX_DIR / "queue.csv"):
        if (r.get("priority") or "").strip().lower() != "yes" and r["id"].strip() not in set(jload(POSTNOW).get("ids", [])): continue
        if r["id"].strip() in hold: continue
        rid = r["id"].strip(); yt_left = rid not in y; ig_left = rid not in igd and r["channel"].strip() in CH_HANDLE and rid not in yt_only()
        if (yt_left or ig_left) and (INBOX_DIR / r["file"].strip()).exists(): out.append((r, yt_left, ig_left))
    return out

def priority_now():
    """⚡ Priority post: Inbox ki priority videos ABHI YouTube (seedha public) + Instagram pe. Roz-2 wali apni limit yahan nahi lagti; Google/Meta ki asli limit lagti hai."""
    def work():
        _tls.chat = CHAT; P = prio_rows()
        if not P: send("⚡ Koi priority video baaki nahi."); return
        send(f"⚡ Priority: {len(P)} video abhi bhej raha hoon (YouTube {sum(1 for _, a, _ in P if a)}, Insta {sum(1 for _, _, b in P if b)})...")
        yt = [r for r, a, _ in P if a]
        if yt:
            q = INBOX_DIR / "priority.csv"; cols = list(yt[0].keys())
            with open(q, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(yt)
            for i in range(20):
                if autoyt_once(manual=True, per=len(yt), qs=[str(q)], daily=99): break
                time.sleep(15)        # koi aur kaam chal raha tha: thoda ruk ke
        ig = {}
        for r, _, b in prio_rows():
            if b: ig[r["channel"].strip()] = ig.get(r["channel"].strip(), 0) + 1
        if ig:
            for i in range(40):
                if busy.acquire(blocking=False): break
                time.sleep(15)
            else: send("⚡ Insta: laptop doosre kaam mein busy hai, /priority now dobara dabao."); return
            try:
                JOB.clear(); JOB.update({"label": "⚡ Priority: Instagram", "start": int(time.time()), "n": 0, "total": sum(ig.values()), "ok": 0, "fail": 0, "last": ""})
                lines = []
                for ch, n in ig.items():
                    for i in range(n): lines += igapi_run(datetime.now().strftime("%Y-%m-%d %H:%M") + f" prio-{ch}-{i}", manual=True, only=ch)
                send("⚡ Priority Instagram:\n" + "\n".join(lines), [[("📊 Status", "/status"), b_menu()[0]]])
            except Exception as e: send(f"⚠ Priority Instagram: {str(e)[:300]}")
            finally: JOB.clear(); busy.release(); FORCE_DATA.set()
    threading.Thread(target=work, daemon=True).start()

AUTOAT = HERE / "auto_at.json"   # {id: {"n": kitni baar try, "t": aakhri try}}
def auto_at_run():
    """yt_order.json 'auto_at' {id: "YYYY-MM-DD HH:MM"}: owner ne in videos ka auto-post pehle hi Haan kiya hai (25 Dec). Time aate hi YouTube + Insta pe khud jati hain.
    Laptop band tha to chalu hote hi. Studio mein ❌ Nahi dabaya to kabhi nahi. Ek baar mein ek video. 'yt_only' wali Insta pe nahi jati."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M"); _tls.chat = CHAT
    for rid, when in sorted((order_cfg().get("auto_at") or {}).items(), key=lambda x: x[1]):
        rv = jload(REVIEW); st = jload(AUTOAT); t = st.get(rid, {"n": 0, "t": 0})
        if when > now or rid in rv.get("no", []) or rid in order_cfg().get("hold", []) or t["n"] >= 5 or time.time() - t["t"] < 900: continue
        r = next((x for x in qrows(INBOX_DIR / "queue.csv") if x["id"].strip() == rid), None)
        if not r or not (INBOX_DIR / r["file"].strip()).exists(): continue
        ch = r["channel"].strip(); pub, man = ig_done_ids()
        yl = autoyt_on() and rid not in jload(HERE / "uploaded.json")
        il = igapi_on() and ch in CH_HANDLE and rid not in yt_only() and rid not in pub | man and rid not in (igapi_state().get("pending") or {})
        if not yl and not il: continue
        if busy.locked(): return      # doosra kaam chal raha hai: 10 min baad
        st[rid] = {"n": t["n"] + 1, "t": int(time.time())}; AUTOAT.write_text(json.dumps(st), encoding="utf-8")
        if rid not in rv.get("yes", []): rv.setdefault("yes", []).append(rid); REVIEW.write_text(json.dumps(rv), encoding="utf-8")
        send(f"⏰ Auto-post ka time ({when}): {clean_title(r)[:70]}")
        if yl:
            q = INBOX_DIR / "auto_at.csv"
            with open(q, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(r.keys()), extrasaction="ignore"); w.writeheader(); w.writerow(r)
            autoyt_once(manual=True, per=1, only=ch, qs=[str(q)], daily=99)
        if il and busy.acquire(timeout=600):
            try: ig_go(rid)
            finally: busy.release()
        FORCE_DATA.set(); return

def inbox_loop():
    time.sleep(90)
    while True:
        inbox_sync(); time.sleep(600)

def desc_redo_run():
    """yt_order.json 'desc_redo' {id: naye text ka ek tukda}: wo tukda laptop ki list mein aate hi live YouTube description badlo (ek baar, 50 quota)."""
    st = jload(AUTOAT); dn = st.get("_redo", {}); up = jload(HERE / "uploaded.json")
    txt = {r["id"].strip(): r.get("description") or "" for r in qrows(INBOX_DIR / "queue.csv")}      # GitHub 5 min purani file de sakta hai: naya text sach mein aaya tabhi
    todo = [i for i, v in (order_cfg().get("desc_redo") or {}).items() if v in txt.get(i, "") and dn.get(i, {}).get("v") != v and i in up and time.time() - dn.get(i, {}).get("t", 0) > 1800]
    if not todo or not SYNCED or busy.locked(): return      # pehle Inbox ka naya text aa jaye
    p = subprocess.run([sys.executable, str(HERE / "yt_publish.py"), "--redo-desc", ",".join(todo)], cwd=HERE, capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    fixed = {l[6:].strip() for l in p.stdout.splitlines() if l.startswith("FIXED ")}; want = order_cfg().get("desc_redo") or {}
    st = jload(AUTOAT); st["_redo"] = {**dn, **{i: {"v": want[i] if i in fixed else None, "t": int(time.time())} for i in todo}}; AUTOAT.write_text(json.dumps(st), encoding="utf-8")
    _tls.chat = CHAT
    if fixed: send("✅ YouTube description badal diya: " + ", ".join(sorted(fixed)))

def ig_redo_run():
    """yt_order.json 'ig_repost' {id: version}: owner Insta se reel khud delete karta hai, phir wahi reel nayi file + cover ke saath ek baar dobara jati hai.
    version = nayi file ke naam ka hissa (x-..-v2.mp4 -> "v2"). Purani jab tak Insta pe hai tab tak kuch nahi hota (har 10 min mein ek halki jaanch): double post nahi."""
    st = jload(AUTOAT); dn = st.get("_igrepost", {})
    for rid, v in (order_cfg().get("ig_repost") or {}).items():
        if dn.get(rid) == v or not igapi_on() or rid not in jload(IGM) or rid in (igapi_state().get("pending") or {}): continue
        r = next((x for x in all_rows() if x["id"].strip() == rid), None)
        if not r or str(v) not in r["_path"].stem or not r["_path"].exists() or time.time() - IG_LIVE_AT.get(rid, 0) < 600: continue
        IG_LIVE_AT[rid] = time.time(); ch = r["channel"].strip()
        if hq_ig({"action": "is_live", "handle": CH_HANDLE[ch], "channel": ch, "caption": ig_text(r)[0]}, timeout=40).get("live") is not False: continue
        if not busy.acquire(blocking=False): return
        try:
            st = jload(AUTOAT); st["_igrepost"] = {**st.get("_igrepost", {}), rid: v}; AUTOAT.write_text(json.dumps(st), encoding="utf-8")
            ig_mark([rid], on=False); ig_go(rid)
        finally: busy.release()
        return
IG_LIVE_AT = {}

def order_refresh():
    """yt_order.json (post ke time, hold) seedha GitHub se, bina bot update ke. 2 Jan: GitHub API jawab na de to naya time laptop tak nahi pahunchta tha."""
    try:
        r = requests.get(f"{RAW}/publisher/yt_order.json?t={int(time.time())}", timeout=30); r.raise_for_status(); new = json.loads(r.content.decode("utf-8-sig"))
        if isinstance(new, dict) and "auto_at" in new and new != order_cfg():
            tmp = HERE / "yt_order.json.tmp"; tmp.write_bytes(r.content); tmp.replace(HERE / "yt_order.json"); log("yt_order.json: naye time aa gaye")
    except Exception as e: log(f"yt_order refresh: {str(e)[:120]}")

def auto_at_loop():
    time.sleep(40); k = 0
    while True:      # har minute, download se alag: badi file aa rahi ho to bhi time pe post
        if k % 4 == 0: order_refresh()
        k += 1
        try: auto_at_run(); desc_redo_run(); ig_redo_run()
        except Exception as e: log(f"auto_at: {str(e)[:150]}")
        time.sleep(60)

# ---------------------------------------------------------------- Instagram MANUAL flow: pick channel + count -> video + caption + first comment -> you post -> tap Done
IG_CTA = {"cricket": "One cricket rule a day 🏏 Follow @beyondtheboundary15", "interview": "Follow @interview.chai for C# and SQL explained simply ☕", "kahani": "Roz ek nayi kahani 🌙 Follow @kahaniyon.wali.raat"}   # gta: koi Instagram account nahi hai, isliye CTA nahi
IG_ASK = {   # first-comment questions; one is picked per video from its id, so the same video always gets the same one
    "cricket": ["OUT or NOT OUT? Comment A or B 👇", "Did you know this rule? Yes or No 👇", "Tag a friend who argues about cricket rules 🏏", "Which rule should we explain next? 👇"],
    "interview": ["Ye answer interview mein bolne se pehle pata tha? 1 likho agar haan, 2 agar nahi 👇", "Is topic ka agla video kaunsa chahiye? Comment mein likho 👇", "Save kar lo, interview se pehle ek baar dekh lena 📌", "Tumhare interview mein ye kabhi pucha gaya? Batao 👇"],
    "kahani": ["Is kahani se tumne kya seekha? Ek line mein comment karo 👇", "Ye kahani tumhe kisne sunayi thi? Dada, dadi, nana ya nani? 👇", "Agli kahani kaunsi chahiye? Naam likho 👇", "Kisi apne ko ye kahani bhejo jise sunna pasand ho 🌙"],
    "gta": ["Pata tha games mein ye aise hota hai? Haan ya Nahi 👇", "Agla kaunsa game trick samjhaun? Comment karo 👇", "Save kar lo, dost ko bhejo jo games ka shauqeen ho 🎮", "Sabse ajeeb game bug jo tumne dekha? Likho 👇"]}
IG_ASK_ID = {   # kahani wali videos jinpe channel ka aam sawaal ajeeb lagega
    "x-cricket-gabba-rap1": "Gabba wale din tum kahan the? Batao 👇",
    "x-cricket-gabba-rap2": "Siraj ke liye ek line likho 👇",
    "x-cricket-gabba-film": "Sabse zyada goosebumps kahan aaye? Second likh do 👇"}
IG_DROP_TAGS = {"#shorts", "#gta6"}       # #Shorts is a YouTube tag; #GTA6 would suggest an official GTA VI video (we say "not official" in the video)
IGM = HERE / "ig_manual.json"; IGB = HERE / "ig_batch.json"

def all_rows():
    """every row of every week's queue (unique id), oldest week and YouTube slot first"""
    seen = {}
    for n in sorted(WEEKS):
        base = Path(WEEKS[n][1]).parent
        for r in qrows(WEEKS[n][1]):
            rid = (r.get("id") or "").strip()
            if rid and rid not in seen: r = dict(r); r["_path"] = base / r["file"].strip(); r["_week"] = n; seen[rid] = r
    return sorted(seen.values(), key=lambda r: (int(r["_week"]), (r.get("publish_at") or "").strip().replace("T", " "), r["id"].strip()))   # week 1 first, then by YouTube slot

def ig_done_ids():
    """-> (publora_ids, manual_ids). Publora = scheduled/posted by ig_publish.py, manual = you tapped Done"""
    return set(jload(HERE / "ig_uploaded.json")), set(jload(IGM))

IGSKIP = HERE / "ig_skip.json"
def ig_skip():
    """weeks that never go to Instagram. Default: week 6 (3-minute versions of stories that exist as Shorts parts in weeks 7-9: would be posted twice). Owner: /igskip"""
    d = jload(IGSKIP); return set(d.get("weeks", ["6"]))

def order_cfg(): return jload(HERE / "yt_order.json")
def yt_only(): return set(order_cfg().get("yt_only", []))   # lambi film: sirf YouTube, Insta kabhi nahi
def inbox_only(): return set(order_cfg().get("inbox_only", []))   # in channels ki purani line ruki: sirf Inbox (week 99) ki videos jati hain
def slot_ok(kind, ch, hm):
    """yt_order.json 'yt_slots_only'/'ig_slots_only': kuch channels sirf apne slot pe (din mein 1). hm = 'HH:MM'"""
    a = order_cfg().get(f"{kind}_slots_only", {}).get(ch); return not a or hm in a

def ig_pending(ch=None):
    """videos that are made (file on the laptop, or already on YouTube) but not on Instagram yet (not in Publora, not marked done).
    Same order as YouTube: oldest week first, then by publish slot, parts in order. Instagram no longer waits for the YouTube upload."""
    yt = set(jload(HERE / "uploaded.json")); pub, man = ig_done_ids(); skip = pub | man; sw = ig_skip()
    rows = [r for r in all_rows() if (r["id"].strip() in yt or r["_path"].exists()) and r["id"].strip() not in skip and r["_week"] not in sw and (not ch or r["channel"].strip() == ch)]
    io = inbox_only(); rows = [r for r in rows if r["channel"].strip() not in io or r["_week"] == INBOX_N]
    hold = held_ids() | yt_only(); pn = set(jload(POSTNOW).get("ids", [])); rows = [r for r in rows if r["id"].strip() not in hold]   # yt_order.json hold + review (owner ka ✅ baaki) + ❌
    return sorted(rows, key=lambda r: (r["id"].strip() not in pn, (r.get("priority") or "").strip().lower() != "yes", r["_week"] != INBOX_N, int(r["_week"]), (r.get("publish_at") or "").strip().replace("T", " "), r["id"].strip()))   # Inbox (cloud wali nayi) sabse pehle

def clean_title(r): return re.sub(r"\s*#\w+", "", r.get("title") or "").strip()

def ig_text(r):
    """-> (caption, first comment). Week 1: written text from meta.json. Other weeks: built from the YouTube row (hook, body, one follow line, up to 4 hashtags)."""
    rid = r["id"].strip(); ch = r["channel"].strip()
    try: meta = {m["id"]: m for m in json.loads((WEEK / "meta.json").read_text(encoding="utf-8-sig"))}
    except Exception: meta = {}
    if rid in meta and meta[rid].get("ig") and meta[rid].get("comment"): return meta[rid]["ig"].strip(), meta[rid]["comment"].strip()
    desc = re.sub(r"(?im)^REVIEW(\[\w+\])?:.*(\n\s*)*", "", r.get("description") or "").strip()   # andar ka review note caption mein nahi
    paras = [x.strip() for x in re.split(r"\n\s*\n", desc) if x.strip()]
    body = [x for x in paras if not x.startswith("#") and not re.match(r"(?i)(subscribe|follow|roz ek)", x)]
    last = paras[-1] if paras and paras[-1].startswith("#") else (r.get("title") or "")
    tags = [t for t in re.findall(r"#\w+", last) if t.lower() not in IG_DROP_TAGS][:4]
    cap = "\n\n".join([clean_title(r)] + body + ([] if re.search(r"(?i)follow karo", desc) else [IG_CTA.get(ch, "")]) + ([" ".join(tags)] if tags else [])).strip()
    asks = IG_ASK.get(ch) or IG_ASK["interview"]
    return cap[:2200], IG_ASK_ID.get(rid) or asks[zlib.crc32(rid.encode()) % len(asks)]

def ig_mark(ids, on=True):
    d = jload(IGM)
    for i in ids:
        if on: d[i] = {"at": datetime.now().strftime("%Y-%m-%d %H:%M")}
        else: d.pop(i, None)
    IGM.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")

def ig_counts():
    """-> {channel: (on YouTube, on Instagram, still to post on Instagram)}"""
    yt = set(jload(HERE / "uploaded.json")); pub, man = ig_done_ids(); ig = pub | man; sw = ig_skip(); rows = [r for r in all_rows() if r["_week"] not in sw]; out = {}
    for ch in CHANNELS:
        ids = [r["id"].strip() for r in rows if r["channel"].strip() == ch]
        ready = {r["id"].strip() for r in rows if r["channel"].strip() == ch and (r["id"].strip() in yt or r["_path"].exists())}   # bana hua video: YouTube pe ho ya na ho
        out[ch] = (sum(i in yt for i in ids), sum(i in ig for i in ids), sum(i in ready and i not in ig for i in ids))
    return out

def show_igman(ch=""):
    c = ig_counts()
    if ch not in CHANNELS:
        send("📲 Instagram manual post\nChannel chuno (bracket mein: YouTube par gaye lekin Instagram par abhi nahi):",
             [[(f"{CH_LABEL[n]} ({c[n][2]})", f"/igman {n}")] for n in CHANNELS] + [[("📊 Status", "/status"), ("⬅️ Wapas", "/instagram")]]); return
    yt, ig, left = c[ch]
    if not left: send(f"{CH_LABEL[ch]}: YouTube {yt} · Instagram {ig} · baaki 0. Sab ho gaya ✅", [[("⬅️ Wapas", "/igman")]]); return
    send(f"{CH_LABEL[ch]}: YouTube {yt} · Instagram {ig} · baaki {left}\nKitne videos chahiye? (video + caption + pehla comment aayega)",
         [[(str(k), f"/igsend {ch} {k}") for k in (1, 3, 5) if k < left] + [(f"Sab {left}" if left <= 10 else "10", f"/igsend {ch} {min(left, 10)}")], [("📋 List dekho", f"/iglist {ch}"), ("⬅️ Wapas", "/igman")]])

def ig_send(ch, n):
    chat = cur_chat()          # the thread below must answer the same chat (owner or helper)
    def work():
        _tls.chat = chat
        if not video_lock.acquire(blocking=False): send("Videos pehle se bhej raha hoon, thoda ruko."); return
        try:
            pend = ig_pending(ch)
            if not pend: send(f"{CH_LABEL[ch]}: Instagram ke liye kuch baaki nahi ✅", [[("⬅️ Wapas", "/igman")]]); return
            take = pend[:n]; done_now = []
            send(f"📲 {CH_LABEL[ch]}: {len(pend)} baaki. Abhi {len(take)} bhej raha hoon...")
            for r in take:
                rid = r["id"].strip(); cap, com = ig_text(r)
                if not send_video(r["_path"], f"📲 {rid} · {CH_LABEL[ch]}\n{clean_title(r)}"): send(f"⚠ {rid}: video nahi gaya, isko chhod diya (upar wala message dekho)."); continue
                mid = send(f"<b>{html.escape(rid)}</b> · {html.escape(clean_title(r))}\n\n📝 <b>CAPTION</b> (tap karke copy):\n<code>{html.escape(cap)}</code>\n\n💬 <b>PEHLA COMMENT</b> (post ke baad daalo):\n<code>{html.escape(com)}</code>\n\n⚠ Post karte waqt Instagram mein 'AI label' ON karo.",
                     post_button(rid, False), html_mode=True)
                m = jload(IGMSG); m[rid] = [chat, mid]; IGMSG.write_text(json.dumps(m))
                done_now.append(rid)
            IGB.write_text(json.dumps(done_now))
            if done_now: send(f"✅ {len(done_now)} video bheje.\nHar video post karne ke baad uske neeche ✅ dabao, ya sab ek saath post kar chuke ho to neeche wala button.",
                              [[(f"✅ Sab {len(done_now)} post ho gaye", "/igdoneall")], [("📲 Aur chahiye", f"/igman {ch}"), ("🏠 Menu", "/menu")]])
        except Exception as e: send(f"Error: {e}")
        finally: video_lock.release()
    threading.Thread(target=work, daemon=True).start()

IGMSG = HERE / "ig_msgs.json"      # video id -> [chat, message id] of the caption message that carries its Done button
def post_button(rid, done): return [[("✅ Posted (wapas karna ho to dabao)" if done else "✅ Post kar diya", f"/igundo {rid}" if done else f"/igdone {rid}")]]
def refresh_buttons(ids, done):
    """flip the button of each video's own message in place (no new message)"""
    m = jload(IGMSG)
    for i in ids:
        if i in m:
            try: tg("editMessageReplyMarkup", data={"chat_id": m[i][0], "message_id": m[i][1], "reply_markup": json.dumps({"inline_keyboard": [[{"text": l, "callback_data": d} for l, d in row] for row in post_button(i, done)]})}, t=20)
            except Exception: pass
def in_button(): return getattr(_tls, "cb", None) is not None     # this command came from tapping a button
def toast(text): _tls.toast = text                                # small popup on the button instead of a chat message

def ig_done_cmd(arg, on=True):
    rows = {r["id"].strip(): r for r in all_rows()}; ids = [i for i in re.split(r"[\s,]+", arg) if i]
    bad = [i for i in ids if i not in rows]; ids = [i for i in ids if i in rows]
    if not ids: send("Aise video ID nahi mila: " + (", ".join(bad) or "(ID likho, jaise /igdone i39)"), [[("📲 Manual post", "/igman")]]); return
    was = set(jload(IGM)); fresh = [i for i in ids if (i not in was) == on]       # ids that really change (done -> done is nothing)
    if not fresh:
        ch0 = rows[ids[0]]["channel"].strip(); refresh_buttons(ids, on)
        if in_button(): toast("Pehle se Posted ✅" if on else "Ye baaki hi tha"); return
        send(("ℹ️ Pehle se done hai: " if on else "ℹ️ Ye baaki hi tha: ") + ", ".join(ids) + f"\n{CH_LABEL.get(ch0, ch0)}: Instagram par baaki {ig_counts()[ch0][2]}", [[(f"📲 {CH_LABEL.get(ch0, ch0)}: agla", f"/igman {ch0}")]]); return
    ids = fresh
    ig_mark(ids, on); c = ig_counts(); ch = rows[ids[0]]["channel"].strip(); refresh_buttons(ids, on)
    if in_button(): toast(("Posted ✅" if on else "Wapas baaki ↩️") + f"  (baaki {c[ch][2]})"); return
    send(("✅ Done mark kiya: " if on else "↩️ Wapas baaki kiya: ") + ", ".join(ids) + (f"\n(ID nahi mile: {', '.join(bad)})" if bad else "") + f"\n{CH_LABEL.get(ch, ch)}: Instagram par baaki {c[ch][2]}",
         [[(f"📲 {CH_LABEL.get(ch, ch)}: agla", f"/igman {ch}"), ("📊 Status", "/status")]])

def ig_list(ch):
    rows = ig_pending(ch)
    if not rows: send(f"{CH_LABEL.get(ch, ch)}: Instagram ke liye kuch baaki nahi ✅", [[("⬅️ Wapas", "/igman")]]); return
    send(f"{CH_LABEL.get(ch, ch)}: Instagram par baaki {len(rows)}\n\n" + "\n".join(f"{r['id'].strip()} · {clean_title(r)[:55]}" for r in rows[:40]) + ("\n..." if len(rows) > 40 else ""),
         [[("📲 Bhejo", f"/igman {ch}"), ("⬅️ Wapas", "/igman")]])

# ---------------------------------------------------------------- Friday bridge: the Friday phone app <-> this bot, through ntfy.sh (no open ports, no accounts)
# Phone reads  <topic>-status  (counts + real YouTube numbers, no secrets) and writes  <topic>-cmd  (signed commands from a SAFE list).
# Topic + secret are made once, kept in bot.env, and shown only in your private Telegram chat as a pairing code ( /friday ).
# Uploads (ytNupload) run straight away when signed: the dashboard asks Haan/Nahi itself. Replies appear in Telegram and in the dashboard Log.
# <topic>-data carries the full dashboard data (videos, history, report, log) as a JSON attachment, every 10 min (90 s while busy).
import hashlib, hmac, secrets
BRIDGE_HOST = os.environ.get("BRIDGE_HOST", "https://ntfy.sh").rstrip("/")
BRIDGE_SAFE = re.compile(r"^/?(update|status|inbox|priority( now)?|replies( on| off| yt| auto| review)?|rdel [0-9a-f]{8}|niche( (interview|kahani|gta|cricket))?|menu|stats|report( fresh)?|igman( (interview|kahani|gta|cricket))?|igsend (interview|kahani|gta|cricket) \d{1,2}|iglist (interview|kahani|gta|cricket)|igdone [\w, ]{1,400}|igundo [\w ]{1,40}|igset (interview|kahani|gta|cricket) \d{1,9} \d{1,12}|igset \d{1,9} \d{1,12} \d{1,9} \d{1,12} \d{1,9} \d{1,12}|watch \d{1,2} (interview|kahani|gta)|week \d{1,2}|yt\d{0,2}check|ytpubcheck \d{1,2}|yt\d{0,2}upload|ytgo \d{1,2} (?:[1-9]|[1-9]\d)|autopilot( now| on| off)?|autopilot now (interview|kahani|gta|cricket)( [12])?|igapi( now| on| off)?|igapi now (interview|kahani|gta|cricket)( [1-3])?|review (yes|no) [\w-]{1,60}|rvbulk (yes|no) [\w-]{1,60}(,[\w-]{1,60}){0,59}|ytprof (cricket|interview|kahani|gta) (desc|kw)|profai|postnow [\w-]{1,60}|iggo [\w-]{1,60}|login (cricket|interview|kahani|gta)|logincode (cricket|interview|kahani|gta) [0-9a-f]{16} [0-9a-f]{40,2400}|ans [0-9a-f]{8} [0-3]|pushsub [A-Za-z0-9_-]{100,1400}|pushcat( [a-z,]{1,60})?|pushtest|asktest|order (stop|open|start \d{1,2}))$")
BRIDGE_UPLOAD = re.compile(r"^/?(yt\d{0,2}upload)$")
BSEEN = HERE / "bridge_seen.json"

def bridge_conf():
    """-> (topic, secret); created and saved to bot.env the first time"""
    if not os.environ.get("BRIDGE_TOPIC") or not os.environ.get("BRIDGE_SECRET"):
        t, k = "friday-" + secrets.token_urlsafe(18).replace("_", "x").replace("-", "y"), secrets.token_hex(16)
        with open(HERE / "bot.env", "a", encoding="utf-8") as f: f.write(f"\nBRIDGE_TOPIC={t}\nBRIDGE_SECRET={k}\n")
        os.environ["BRIDGE_TOPIC"], os.environ["BRIDGE_SECRET"] = t, k
    return os.environ["BRIDGE_TOPIC"], os.environ["BRIDGE_SECRET"]

def bridge_pairing():
    t, k = bridge_conf()
    send("🔗 Friday app pairing\nApp mein: Settings > Studio > ye poori line paste karo (sirf tumhare liye, kisi ko mat dena):\n\n" + f"friday-pair:{t}:{k}" +
         "\n\nIske baad Friday se bolo: 'studio ka status batao'. Bot apni taraf se har ~2 minute mein status bhejta hai, aur app ke hukum sirf ek safe list se chalte hain (upload kabhi nahi).", [b_menu()])

def sign(secret, mid, ts, cmd): return hmac.new(secret.encode(), f"{mid}|{ts}|{cmd}".encode(), hashlib.sha256).hexdigest()

def jload_text(p):
    try: return Path(p).read_text(encoding="utf-8")
    except Exception: return ""

def bridge_status():
    c = ig_counts(); weeks = {}
    for n in WEEKS:
        pr = week_progress(n)
        if pr: weeks[n] = {"name": WEEKS[n][0], "yt": pr[0], "total": pr[1]}
    st = jload(HERE / "yt_stats.json"); ch = st.get("channels", {})
    return {"v": 1, "ts": int(time.time()), "at": datetime.now().strftime("%Y-%m-%d %H:%M"), "weeks": weeks,
            "ig": {n: {"yt": c[n][0], "ig": c[n][1], "left": c[n][2]} for n in CHANNELS}, "auto_ig": auto_on(), "busy": busy.locked(), "job": dict(JOB), "last_job": dict(LASTJOB),
            "report": (jload_text(HERE / "yt_report.txt") or "")[:1500], "stats_at": st.get("at"), "stats": {n: {k: ch[n][k] for k in ("uploaded", "public", "views", "avg_views", "zero_view_public", "comments", "top") if k in ch[n]} for n in ch}}

def yt_weeks():
    """autopilot kis kram mein weeks chalaye: yt_order.json (GitHub se aata hai). Default: naya week pehle, week 6 (lambi videos) skip"""
    o = jload(HERE / "yt_order.json"); skip = set(o.get("skip", ["6"]))
    ws = [n for n in WEEKS if n not in skip and Path(WEEKS[n][1]).exists()]
    ws = sorted(ws, key=int, reverse=o.get("order", "newest") == "newest")
    return ([INBOX_N] if INBOX_N in ws else []) + [w for w in ws if w != INBOX_N]   # Inbox hamesha pehle

def plan_data():
    """Studio ka 'Aaj ka plan': kis time kya public hoga (YouTube 10:00/18:00, Insta 13:00/19:30), aage ki line, aaj kya ho gaya"""
    today = datetime.now().strftime("%Y-%m-%d"); out = {"day": today}
    try:
        yd = jload(HERE / "yt_daily.json"); up = jload(HERE / "uploaded.json"); pubs = set(jload(HERE / "yt_public.json"))
        priv = {k: v.get("privacy") for k, v in (jload(HERE / "yt_stats.json").get("videos") or {}).items()}
        _wk = yt_weeks(); rows = sorted((r for r in all_rows() if str(r["_week"]) in _wk), key=lambda r: _wk.index(str(r["_week"])))
        nxt = {}
        for ch in CHANNELS:
            mine = [r for r in rows if r["channel"].strip() == ch and (ch not in inbox_only() or str(r["_week"]) == INBOX_N) and r["id"].strip() not in held_ids()]
            a = [r for r in mine if r["id"].strip() in up and r["id"].strip() not in pubs and priv.get(r["id"].strip()) != "public"]
            b = [r for r in mine if r["id"].strip() not in up and r["_path"].exists()]
            nxt[ch] = [{"id": r["id"].strip(), "t": clean_title(r)[:80], "k": "up"} for r in a[:4]] + [{"id": r["id"].strip(), "t": clean_title(r)[:80], "k": "new"} for r in b[:4]]
            nxt[ch] = nxt[ch][:4] + [{"n": len(a) + len(b)}]
        aj = jload(AUTOYT)
        out["yt"] = {"slots": [f"{h:02d}:{m:02d}" for h, m in YT_SLOTS], "done": [x[11:] for x in aj.get("slots", []) if x.startswith(today)], "on": autoyt_on(),
                     "count": yd.get(today, {}), "max": 2, "next": nxt, "log": [x for x in yd.get("log", []) if x.get("d") == today], "runs": [x for x in aj.get("runs", []) if x.get("d") == today]}
    except Exception as e: out["yt_err"] = str(e)[:120]
    try:
        st = igapi_state(); nx = {}
        for ch in CH_HANDLE:
            pend = [r for r in ig_pending(ch) if r["_path"].exists()]
            nx[ch] = [{"id": r["id"].strip(), "t": clean_title(r)[:80]} for r in pend[:4]] + [{"n": len(pend)}]
        out["ig"] = {"slots": [f"{h:02d}:{m:02d}" for h, m in IGAPI_SLOTS], "done": {k[11:]: v for k, v in (st.get("done") or {}).items() if k.startswith(today)},
                     "ran": [x[11:] for x in st.get("slots", []) if x.startswith(today)], "on": igapi_on(), "next": nx, "log": [x for x in st.get("log", []) if x.get("d") == today],
                     "last": st.get("last") if str((st.get("last") or {}).get("at", "")).startswith(today) else None,
                     "pending": [{"ch": v.get("ch"), "id": k} for k, v in (st.get("pending") or {}).items()]}
    except Exception as e: out["ig_err"] = str(e)[:120]
    return out

def _notify():
    try: import notify; return notify     # naya file: purane updater ne na laya ho to bot girna nahi chahiye (heal loop la dega)
    except Exception: return None

def notify_loop():
    time.sleep(45); n = _notify()
    if n:
        try: n.keys(); FORCE_DATA.set()
        except Exception as e: log(f"notify keys: {str(e)[:100]}")
    while n:
        try:
            st = jload(HERE / "yt_stats.json").get("videos") or {}
            if n.watch([(r["id"].strip(), clean_title(r)[:80]) for r in review_rows()], list(OUTLOG), yt_bad_now(), st): FORCE_DATA.set()
        except Exception as e: log(f"notify error: {str(e)[:100]}")
        time.sleep(20)

def dash_data():
    """everything the web dashboard shows, in one JSON (sent as an ntfy attachment, so no 4 KB limit). No secrets in here."""
    st = jload(HERE / "yt_stats.json"); vids = st.get("videos", {}); now = time.time()
    hist = []
    try:
        for line in (HERE / "yt_history.jsonl").read_text(encoding="utf-8").splitlines():
            try: hist.append(json.loads(line))
            except Exception: pass
    except Exception: pass
    old = next((h for h in reversed(hist) if h["ts"] <= now - 86400), hist[0] if hist else None)
    old7 = next((h for h in reversed(hist) if h["ts"] <= now - 7 * 86400), hist[0] if hist else None)
    vlist = [{**{k: v.get(k) for k in ("id", "ch", "title", "week", "views", "likes", "comments", "secs", "published", "privacy", "yt")},
              "d24": v.get("views", 0) - (old or {}).get("v", {}).get(rid, v.get("views", 0)), "d7": v.get("views", 0) - (old7 or {}).get("v", {}).get(rid, v.get("views", 0))} for rid, v in vids.items()]
    series = [{"ts": h["ts"], "ch": {c: {"subs": x.get("subs", 0), "views": x.get("views", 0)} for c, x in h.get("ch", {}).items()}} for h in hist]
    weeks = {}
    for n in WEEKS:
        pr = week_progress(n)
        if pr:
            _d = sorted((r.get("publish_at") or "").strip()[:10] for r in qrows(WEEKS[n][1]) if (r.get("publish_at") or "").strip())
            weeks[n] = {"name": WEEKS[n][0], "done": pr[0], "total": pr[1], "per": {c: list(x) for c, x in pr[2].items()}, "upload": upload_cmd(n).lstrip("/"), "check": check_cmd(n).lstrip("/"),
                        "from": _d[0] if _d else "", "to": _d[-1] if _d else ""}
    c = ig_counts(); toks = {}
    for n in CHANNELS:
        f = HERE / "tokens" / f"yt_{n}.json"
        toks[n] = round((now - f.stat().st_mtime) / 86400, 1) if f.exists() else None
    return {"v": 2, "ts": int(now), "at": datetime.now().strftime("%Y-%m-%d %H:%M"), "stats_at": st.get("at"), "busy": busy.locked(), "job": dict(JOB), "last_job": dict(LASTJOB), "auto_ig": auto_on(),
            "channels": st.get("channels", {}), "channel_stats": st.get("channel_stats", {}), "videos": vlist, "series": series[-200:], "weeks": weeks,
            "ig": {n: {"yt": c[n][0], "ig": c[n][1], "left": c[n][2]} for n in CHANNELS}, "ig_stats": jload(HERE / "ig_stats.json"), "niche": jload(HERE / "niche.json"), "replies": (lambda st: {"on": not st.get("off"), "mode": st.get("mode", "auto"), "log": st.get("log", [])[-20:]})(jload(REPLIES) if REPLIES.exists() else {}), "tokens": toks, "yt_bad": yt_bad_now(), "yt_login": ({"ch": LOGIN["ch"], "url": LOGIN["url"], "until": int(LOGIN["until"])} if LOGIN.get("url") and time.time() < LOGIN.get("until", 0) else None), "gcp": gcp_project(),
            "report": jload_text(HERE / "yt_report.txt"), "log": list(OUTLOG)[-60:],
            "asks": _notify().pending() if _notify() else [], "order": _notify().order() if _notify() else None, "push": _notify().info() if _notify() else None, "version": jload(VERFILE), "autopilot": {"on": autoyt_on(), **(jload(AUTOYT).get("last") or {})},
            "plan": plan_data(), "ai_plan": {k: v for k, v in jload(AIPLAN).items() if k != "tried"}, "prof_ai": {k: v for k, v in jload(PROFAI).items() if k != "tried"}, "inbox_list": inbox_list(), "review": [{"id": r["id"].strip(), "ch": r["channel"].strip(), "title": clean_title(r)[:90], "why": re.sub(r"^REVIEW(\[\w+\])?:\s*", "", ((r.get("description") or "").strip().splitlines() or [""])[0])[:200], "file": r["file"].strip(), "kind": review_kind(r), "auto_at": (jload(REVIEW).get("seen", {}).get(r["id"].strip(), 0) + REVIEW_AUTO_H * 3600) if review_kind(r) == "format" else 0} for r in review_rows()], "priority": [{"id": r["id"].strip(), "ch": r["channel"].strip(), "title": clean_title(r)[:80], "yt": a, "ig": b} for r, a, b in prio_rows()], "igapi": {"on": not jload(IGAPI).get("off"), "last": jload(IGAPI).get("last"), "pending": len(jload(IGAPI).get("pending", {})), "slots": ["13:00", "19:30"], "link": igapi_link()}}

def bpub(t, body, file=False):
    """status/data/ack -> pehle My HQ (laptop key se; ghar ka IP ntfy ke 250 msg/din quota mein nahi phansta), na chale to seedha ntfy.
    -> object with .status_code (200 = pahunch gaya)"""
    try:
        if os.environ.get("LAPTOP_IG_KEY"):
            r = requests.post(f"{HQ_URL}/api/relay", json={"t": t, "body": body.decode("utf-8") if isinstance(body, bytes) else body},
                              headers={"x-laptop-key": os.environ["LAPTOP_IG_KEY"]}, timeout=60)
            if r.ok: return r
            log(f"hq relay {r.status_code}: {r.text[:100]}")
    except Exception as e: log(f"hq relay error: {str(e)[:100]}")
    if file: return requests.put(f"{BRIDGE_HOST}/{t}", data=body, headers={"Filename": "data.json", "Cache": "yes", "Title": "studio-data"}, timeout=60)
    return requests.post(f"{BRIDGE_HOST}/{t}", data=body, headers={"Cache": "yes"}, timeout=20)

BRIDGE_ERR = {}
def dash_check():
    """/dashcheck: run every dashboard step once and say which one breaks"""
    out = ["🩺 Dashboard check"]; t, k = bridge_conf(); out.append(f"Topic: {t[:14]}… (dashboard ⚙ mein yahi hona chahiye)")
    for name, fn in (("status banana", bridge_status), ("data banana", dash_data)):
        try: body = json.dumps(fn(), ensure_ascii=False); out.append(f"✅ {name}: {len(body)//1024} KB")
        except Exception as e: out.append(f"❌ {name}: {type(e).__name__}: {str(e)[:200]}"); body = None
    try:
        r = requests.post(f"{HQ_URL}/api/relay", json={"t": f"{t}-ack", "body": json.dumps({"id": "check", "ok": True, "msg": "dashcheck"})}, headers={"x-laptop-key": igapi_key()}, timeout=30)
        out.append(f"{'✅' if r.ok else '❌'} My HQ raasta (naya, ntfy limit se bacha): HTTP {r.status_code}" + ("" if r.ok else " → Telegram ke '🔗 Laptop ko ijazat do' button se HQ mein Haan dabao"))
    except Exception as e: out.append(f"❌ My HQ tak nahi pahunch paaya: {str(e)[:150]}")
    try:
        r = requests.post(f"{BRIDGE_HOST}/{t}-status", data=json.dumps({"v": 1, "ts": int(time.time()), "check": True}).encode(), headers={"Cache": "yes"}, timeout=20)
        out.append(f"{'✅' if r.ok else '❌'} {BRIDGE_HOST} tak pahunch: HTTP {r.status_code} {'' if r.ok else r.text[:150]}")
    except Exception as e: out.append(f"❌ {BRIDGE_HOST} tak nahi pahunch paaya (internet/ISP block?): {type(e).__name__}: {str(e)[:200]}")
    send("\n".join(out), [b_menu()])

def cmd_events(topic, since):
    """phone ke commands: pehle seedha ntfy.sh; wahan na pahunche (ISP/SSL/429) to My HQ ke raaste (Vercel ntfy se poochta hai).
    -> (events list | None, "ntfy"|"hq")"""
    err = ""
    try:
        r = requests.get(f"{BRIDGE_HOST}/{topic}-cmd/json", params={"poll": "1", "since": since}, timeout=30)
        if r.ok:
            out = []
            for line in r.text.splitlines():
                try: out.append(json.loads(line))
                except Exception: pass
            return out, "ntfy"
        err = f"ntfy {r.status_code}"
    except Exception as e: err = f"ntfy {type(e).__name__}"
    try:
        r = requests.get(f"{HQ_URL}/api/relay", params={"t": f"{topic}-cmd", "since": "10m"}, headers={"x-laptop-key": igapi_key()}, timeout=40)
        if r.ok: return r.json().get("events", []), "hq"
        err += f", hq {r.status_code}"
    except Exception as e: err += f", hq {type(e).__name__}"
    raise RuntimeError(f"commands nahi mil rahe ({err})")

def bridge_loop():
    """every ~2 min: publish the status; every ~20 s: look for signed commands from the phone"""
    topic, secret = bridge_conf(); seen = set(jload(BSEEN).get("ids", [])); last_pub = last_data = last_cmd = last_data_sent = 0.0; since = "5m"; h_data = h_stat = ""
    while True:
        try:
            # ntfy.sh free limits (requests + messages + attachment size per day, laptop aur phone ek WiFi = ek IP): sirf zaroorat pe bhejo
            if FORCE_DATA.is_set(): FORCE_DATA.clear(); last_data = 0.0; last_pub = 0.0; h_data = h_stat = ""
            stt = bridge_status(); key = json.dumps({k: v for k, v in stt.items() if k not in ("ts", "at")}, sort_keys=True, default=str)
            gap = time.time() - last_pub
            if (busy.locked() and gap > 90) or (key != h_stat and gap > 120) or gap > 900:     # ntfy: 250 msg/din per IP, isliye kam
                body = json.dumps(stt, ensure_ascii=False, separators=(",", ":"))
                while len(body.encode("utf-8")) > 3900 and stt.get("report"): stt["report"] = stt["report"][:-200]; body = json.dumps(stt, ensure_ascii=False, separators=(",", ":"))   # ntfy allows 4096 bytes
                rr = bpub(f"{topic}-status", body.encode("utf-8")); last_pub = time.time(); h_stat = key
                if rr.status_code == 429: log("ntfy 429 on status: slowing down"); last_pub = time.time() + 300
            fast = busy.locked() or time.time() - last_cmd < 900
            if time.time() - last_data > (300 if fast else 1800):
                last_data = time.time()     # set first: a failing upload must not retry every 20 s
                try:
                    dd = dash_data(); dkey = json.dumps({k: v for k, v in dd.items() if k not in ("ts", "at")}, sort_keys=True, default=str)
                    if dkey != h_data or time.time() - last_data_sent > 3600:
                        rr = bpub(f"{topic}-data", json.dumps(dd, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), file=True)
                        if rr.status_code == 429: log("ntfy 429 on data: slowing down"); last_data = time.time() + 900
                        else: h_data = dkey; last_data_sent = time.time()
                except Exception as e: log(f"dashboard data error: {str(e)[:100]}")
            evs, via = cmd_events(topic, since)
            if evs is None: time.sleep(60); continue
            for ev in evs:
                if ev.get("event") != "message": continue
                if via == "ntfy": since = ev.get("id", since)
                try: c = json.loads(ev.get("message", ""))
                except Exception: continue
                mid, ts, cmd, sig = str(c.get("id", "")), int(c.get("ts", 0)), str(c.get("cmd", "")).strip(), str(c.get("sig", ""))
                ok = bool(mid) and mid not in seen and abs(time.time() - ts) < 600 and hmac.compare_digest(sig, sign(secret, mid, ts, cmd)) and bool(BRIDGE_SAFE.match(cmd))
                if mid: seen.add(mid); BSEEN.write_text(json.dumps({"ids": sorted(seen)[-300:]}))
                msg = "ok" if ok else "refused (signature, time, repeat or not on the safe list)"
                log(f"bridge cmd {cmd[:40]}: {msg}")
                try: bpub(f"{topic}-ack", json.dumps({"id": mid, "ok": ok, "msg": msg}).encode())
                except Exception: pass
                if ok:
                    last_cmd = time.time(); last_pub = 0.0; last_data = 0.0
                    if re.match(r"/?(ans|pushsub|pushcat|pushtest|asktest|order)\b", cmd):     # Telegram pe echo nahi
                        if _notify(): threading.Thread(target=_notify().command, args=(cmd,), daemon=True).start()
                        FORCE_DATA.set(); continue
                    go = re.fullmatch(r"/?ytgo (\d{1,2}) ([1-9]\d?)", cmd)
                    if go and go.group(1) in WEEKS:     # the dashboard already asked "sure?": run without a second Telegram confirm
                        send(f"🖥 Dashboard: {WEEKS[go.group(1)][0]}, har channel ke {go.group(2)} video ABHI PUBLIC"); run(["yt_go_public.py", WEEKS[go.group(1)][1], go.group(2)], f"{WEEKS[go.group(1)][0]}: abhi public"); continue
                    up = BRIDGE_UPLOAD.match(cmd); act = ACTIONS.get(up.group(1)) if up else None
                    if up and act: send(f"🖥 Dashboard se upload shuru: {act[2]}"); run(act[1], act[2])
                    elif up: send(f"🖥 Dashboard: '{cmd}' naam ka upload nahi mila.")
                    else: send(f"🤖 App/Dashboard ne bheja: {cmd}"); handle(cmd if cmd.startswith("/") else "/" + cmd)
        except Exception as e:
            log(f"bridge error: {str(e)[:120]}")
            if not BRIDGE_ERR.get("sent"):        # tell the owner once, so a silent dashboard has a visible reason
                BRIDGE_ERR["sent"] = True
                try: _tls.chat = CHAT; send(f"⚠ Dashboard ke buttons (phone → laptop) abhi nahi pahunch rahe: {str(e)[:250]}\nData My HQ ke raaste jaata rehta hai. Jaanch: /dashcheck"); _tls.chat = None
                except Exception: pass
        time.sleep(20)

def make_report(refresh=False):
    """-> the report text. refresh=True first pulls fresh YouTube numbers (yt_stats.py)."""
    if refresh and (HERE / "tokens").exists():
        try: subprocess.run([sys.executable, str(HERE / "yt_stats.py")], cwd=HERE, capture_output=True, timeout=600, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
        except Exception as e: log(f"stats refresh failed: {str(e)[:80]}")
    r = subprocess.run([sys.executable, str(HERE / "yt_report.py")], cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    return (r.stdout or r.stderr or "report nahi bana").strip()

IG_ASK_TEXT = ("📸 Instagram numbers (1 minute):\nInstagram app → har account → Professional dashboard → Followers aur 'Views' (last 30 days).\n\n"
               "Teeno ek saath, is order mein (Interview, Kahani, GTA), followers phir views:\n/igset 51 14800 120 30000 9 900\n\nYa ek-ek:  /igset kahani 120 30000")
def ig_reminder_due():
    d = jload(HERE / "ig_stats.json")
    return not d or any(time.time() - (d.get(c) or {}).get("ts", 0) > 6.5 * 86400 for c in CHANNELS if not (d.get(c) or {}).get("api"))

def report_loop():
    """every day at 21:00 (laptop time): fresh numbers + the analysis, sent to the owner"""
    while True:
        try:
            now = datetime.now(); nxt = now.replace(hour=21, minute=0, second=0, microsecond=0)
            if nxt <= now: nxt = nxt + __import__("datetime").timedelta(days=1)
            time.sleep(max(60, (nxt - now).total_seconds()))
            _tls.chat = CHAT; send(make_report(refresh=True), [[("📈 Dobara", "/report"), b_menu()[0]]])
            if ig_reminder_due(): send("⏰ Hafte ka Instagram update ka time.\n\n" + IG_ASK_TEXT)   # weekly nudge until the Graph API does it
            _tls.chat = None
        except Exception as e: log(f"report loop error: {str(e)[:100]}"); time.sleep(600)

# ---------------------------------------------------------------- AI plan (roz 1 baar, khud)
AIPLAN = HERE / "ai_plan.json"
def ai_plan_run(force=False):
    """Laptop apne YouTube + Insta numbers My HQ AI (sirf free models) ko deta hai -> aaj ka tip + har channel ka 1 naya experiment.
    Studio ke AI PLAN card mein apne aap dikhta hai (dash_data -> "ai_plan"). Owner ko kuch dabana nahi."""
    today = datetime.now().strftime("%Y-%m-%d"); old = jload(AIPLAN)
    if not force and (old.get("day") == today or time.time() - old.get("tried", 0) < 3 * 3600): return
    if not os.environ.get("LAPTOP_IG_KEY"): return
    st = jload(HERE / "yt_stats.json"); vids = list((st.get("videos") or {}).values()); igs = jload(HERE / "ig_stats.json"); lines = []
    for c in CHANNELS:
        v = sorted([x for x in vids if x.get("ch") == c and x.get("privacy") == "public" and x.get("published")], key=lambda x: x.get("published") or "")[-12:]
        if v: lines.append(f"{c} YouTube (purani->nayi): " + "; ".join(f'"{str(x.get("title",""))[:50]}" {x.get("views",0)}v {x.get("secs","?")}s' for x in v))
        g = igs.get(c) or {}
        if g: lines.append(f"{c} Insta: followers {g.get('followers','?')}, 30d views {g.get('views30','?')}, 30d reach {g.get('reach30','?')}")
    if not lines: return
    sysm = ("Tum YouTube Shorts + Instagram Reels growth analyst ho. Channels: cricket (English, cricket rules/news), interview (job interview tips, Hinglish), "
            "kahani (sachchi kahaniyan, Hindi), gta (GTA gaming; owner band karne ka soch raha). Sirf diye gaye numbers se baat karo, kuch ghado mat. "
            "Paid ads, fake accounts, doosron ka content copy: kabhi nahi. Sirf JSON do, koi aur text nahi.")
    ask = ("GOAL (owner ka, isi ke liye kaam karo): cricket YouTube pe 30 Jun 2027 tak 500 subs + 90 din mein 3M Shorts views (YouTube paise ka level), pehla padaav 31 Mar 2027: 200 subs, 1M views/90 din, Insta 2K followers. Har tip is goal ka gap kam karne wali ho.\n\nDATA:\n" + "\n".join(lines) + "\n\nJSON do is shape mein: {\"tip\": \"Hinglish 2-3 line: aaj sabse zaroori 1 kaam aur kyu (numbers ke saath), har line pe [Pakka]/[Lagta hai]/[Andaza]\", "
           "\"ch\": {\"cricket\": {\"t\": \"experiment ka naam (max 8 shabd)\", \"why\": \"kyu, data se (1 line)\", \"make\": \"video kaise banana (1-2 line)\"}, \"interview\": {...}, \"kahani\": {...}}}")
    st2 = {**old, "tried": int(time.time())}; AIPLAN.write_text(json.dumps(st2, ensure_ascii=False), encoding="utf-8")
    try:
        r = requests.post(f"{HQ_URL}/api/chat", json={"messages": [{"role": "system", "content": sysm}, {"role": "user", "content": ask}], "max_tokens": 900, "temperature": 0.4},
                          headers={"x-laptop-key": igapi_key()}, timeout=120)
        j = r.json(); txt = j.get("text") or ""
        m = re.search(r"\{.*\}", txt, re.S); d = json.loads(m.group(0)) if m else {}
        if not d.get("tip"): log(f"ai plan: jawab samajh nahi aaya ({r.status_code})"); return
        ch = {c: {k: str(x.get(k, ""))[:300] for k in ("t", "why", "make")} for c, x in (d.get("ch") or {}).items() if c in CHANNELS and isinstance(x, dict) and x.get("t")}
        AIPLAN.write_text(json.dumps({"day": today, "at": datetime.now().strftime("%Y-%m-%d %H:%M"), "tip": str(d["tip"])[:900], "ch": ch, "by": j.get("provider", ""), "tried": int(time.time())}, ensure_ascii=False), encoding="utf-8")
        FORCE_DATA.set(); log("🧠 AI plan taaza")
    except Exception as e: log(f"ai plan error: {str(e)[:100]}")

PROFAI = HERE / "prof_ai.json"
def _clean_pub(t, n):   # AI text public jayega: link/email/phone hata do, lambai kaato
    t = re.sub(r"https?://\S+|www\.\S+|\S+@\S+|\+?\d[\d\s-]{8,}\d", "", str(t or "")).strip()
    return t[:n].rsplit(" ", 1)[0] if len(t) > n else t
def prof_ai_run(force=False):
    """Profile doctor ka text: har channel ki ASLI top videos + abhi ki bio/description dekh ke free AI likhta hai (hafte mein 1 baar). Studio wahi dikhata hai, ytprof wahi lagata hai."""
    old = jload(PROFAI)
    if not force and (time.time() - old.get("ts", 0) < 7 * 86400 or time.time() - old.get("tried", 0) < 6 * 3600): return
    if not os.environ.get("LAPTOP_IG_KEY"): return
    st = jload(HERE / "yt_stats.json"); vids = list((st.get("videos") or {}).values()); cs = st.get("channel_stats") or {}; igs = jload(HERE / "ig_stats.json"); lines = []
    for c in ("cricket", "interview", "kahani"):
        top = sorted([x for x in vids if x.get("ch") == c and x.get("privacy") == "public"], key=lambda x: -x.get("views", 0))[:6]
        pr = (cs.get(c) or {}).get("profile") or {}; g = igs.get(c) or {}
        if not top and not pr: continue
        lines.append(f"[{c}] YouTube naam: \"{pr.get('title','?')}\" | abhi description: \"{(pr.get('desc') or '(khaali)')[:300]}\" | keywords: \"{(pr.get('keywords') or '(khaali)')[:150]}\" | subs {(cs.get(c) or {}).get('subs','?')}\n"
                     f"  Insta naam: \"{g.get('name','?')}\" | bio: \"{(g.get('bio') or '?')[:160]}\" | followers {g.get('followers','?')}\n"
                     "  Top videos (views): " + "; ".join(f'\"{str(x.get("title",""))[:60]}\" {x.get("views",0)}' for x in top))
    if not lines: return
    sysm = ("Tum Instagram + YouTube profile expert ho. Sirf diye gaye data se likho: jo topic top videos mein sabse zyada views laaye, profile wahi promise kare. "
            "Kuch ghado mat (koi number, award, follower count, link nahi). Bhasha: cricket = English, interview = Hinglish, kahani = Hindi (Roman). Sirf JSON.")
    ask = ("DATA:\n" + "\n".join(lines) + "\n\nHar channel ke liye JSON: {\"cricket\": {\"kw\": \"naam mein jodne ka 2-3 shabd ka search keyword\", "
           "\"igBio\": \"max 140 akshar, 3 line: kya milta hai (top videos ke topic se) / kitni baar / follow kyun + 👇\", "
           "\"ytDesc\": \"300-500 akshar: kya milta hai, kitni baar, kyun subscribe; search shabd natural tareeke se\", \"ytKw\": \"6-10 comma-separated search phrases\", "
           "\"why\": \"1 line: kis top video/topic ki wajah se ye likha\"}, \"interview\": {...}, \"kahani\": {...}}. Jis channel ka data nahi, use chhod do.")
    PROFAI.write_text(json.dumps({**old, "tried": int(time.time())}, ensure_ascii=False), encoding="utf-8")
    try:
        r = requests.post(f"{HQ_URL}/api/chat", json={"messages": [{"role": "system", "content": sysm}, {"role": "user", "content": ask}], "max_tokens": 1400, "temperature": 0.3},
                          headers={"x-laptop-key": igapi_key()}, timeout=150)
        j = r.json(); m = re.search(r"\{.*\}", j.get("text") or "", re.S); d = json.loads(m.group(0)) if m else {}
        out = {}
        for c, x in d.items():
            if c not in CHANNELS or not isinstance(x, dict): continue
            o = {"kw": _clean_pub(x.get("kw"), 30), "igBio": _clean_pub(x.get("igBio"), 150), "ytDesc": _clean_pub(x.get("ytDesc"), 900), "ytKw": _clean_pub(x.get("ytKw"), 400), "why": str(x.get("why", ""))[:200]}
            if len(o["ytDesc"]) >= 100 and o["igBio"]: out[c] = o
        if not out: log(f"profile AI: jawab samajh nahi aaya ({r.status_code})"); return
        PROFAI.write_text(json.dumps({"ts": int(time.time()), "at": datetime.now().strftime("%Y-%m-%d"), "by": j.get("provider", ""), "ch": out, "tried": int(time.time())}, ensure_ascii=False), encoding="utf-8")
        FORCE_DATA.set(); log("🪪 profile AI taaza")
    except Exception as e: log(f"profile AI error: {str(e)[:100]}")

def stats_loop():
    """real YouTube numbers every 15 min (read-only, ~1 quota unit per call, ~1k/din of 10k); also on /stats. Studio ka odometer isi se ghoomta hai."""
    time.sleep(90); last = 0.0
    while True:      # wall clock se: laptop so ke utha to turant naye numbers (sleep(3h) laptop ki neend mein ruk jaata tha)
        try:
            if time.time() - last > 15 * 60 and (HERE / "tokens").exists():
                last = time.time()
                subprocess.run([sys.executable, str(HERE / "yt_stats.py")], cwd=HERE, capture_output=True, timeout=600, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
                FORCE_DATA.set()
            review_auto()
            if datetime.now().hour >= 8: ai_plan_run(); prof_ai_run()   # subah 8 ke baad, din mein 1 baar (fail ho to 3 ghante baad dobara)
            nj = jload(HERE / "niche.json"); today = datetime.now().strftime("%Y-%m-%d")   # niche scan: roz 1 channel (100 quota units), 21:00 ke baad = din ke uploads ho chuke
            if datetime.now().hour >= 21 and (HERE / "tokens").exists() and not any(str((v or {}).get("at", "")).startswith(today) for v in nj.values()):
                subprocess.run([sys.executable, str(HERE / "yt_niche.py")], cwd=HERE, capture_output=True, timeout=300, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
                FORCE_DATA.set()
        except Exception as e: log(f"stats error: {str(e)[:100]}")
        time.sleep(120)

# ---------------------------------------------------------------- status
def week_progress(n):
    """-> (done, total, {channel: (done, total)}) for one week's YouTube queue, or None if its queue.csv is missing"""
    rows = qrows(WEEKS[n][1])
    if not rows: return None
    y = jload(HERE / "uploaded.json"); per = {}
    for r in rows:
        c = r["channel"].strip(); d, t = per.get(c, (0, 0)); per[c] = (d + (r["id"].strip() in y), t + 1)
    return sum(d for d, _ in per.values()), len(rows), per

def status():
    i = jload(HERE / "ig_uploaded.json")
    toks = [n for n in CHANNELS if (HERE / "tokens" / f"yt_{n}.json").exists()]
    out = ["📊 STATUS", "", "YouTube (upload ho gaye / kul):"]
    todo = []
    for n in sorted(WEEKS, key=int):
        p = week_progress(n)
        if p is None: out.append(f" {WEEKS[n][0]}: queue file nahi mili"); continue
        d, t, per = p
        line = f" {WEEKS[n][0]}: {d}/{t}" + ("  ✅ poora" if d == t else "  (" + " · ".join(f"{CH_LABEL.get(c, c)} {a}/{b}" for c, (a, b) in per.items()) + ")")
        out.append(line)
        if d < t: todo.append((n, t - d))
    c = ig_counts(); man = jload(IGM)
    out += ["", "Instagram (jo YouTube par gaye, unme se):"] + [f" {CH_LABEL[n]}: YouTube {c[n][0]} · Instagram {c[n][1]} · baaki {c[n][2]}" for n in CHANNELS]
    out += [f" (Instagram = Publora schedule {len(i)} + haath se post {len(man)})"]
    out += ["", f"Instagram schedule hue: {len(i)}",
            f"YouTube sign-in: {', '.join(CH_LABEL[t] + ' (' + str(int((time.time() - (HERE / 'tokens' / f'yt_{t}.json').stat().st_mtime) / 86400)) + ' din purana)' for t in toks) or 'koi nahi'}" + ("" if len(toks) == 3 else "  ⚠ baaki channels ka sign-in chahiye (yt_auth.py)") + ("  ⚠ login toota: " + ", ".join(CH_LABEL[c] for c in yt_bad_now()) if yt_bad_now() else ""),
            f"Publora key: {'haan' if (HERE / 'publora_key.txt').exists() else 'NAHI'}", ""]
    nxt = next((t for t in todo if t[0] == "5"), next((t for t in todo if t[0] == "6"), todo[-1] if todo else None))    # oldest unfinished v2 week first
    out.append("👉 Agla kaam: " + (f"{WEEKS[nxt[0]][0]} ke {nxt[1]} video baaki hain. YouTube ▶ {WEEKS[nxt[0]][0]} dabao." if nxt else "YouTube par kuch baaki nahi."))
    out.append("ℹ️ Week 3 ke Interview/Kahani YouTube ki upload limit se ruke hain (channel phone-verify karo). Week 4 purane style ka hai.")
    return "\n".join(out)

# ---------------------------------------------------------------- running scripts
JOB, LASTJOB = {}, {}
FORCE_DATA = threading.Event()     # the job running now (dashboard shows a live progress bar) and the last finished one

def run(cmd, label):
    """run a script in a thread, send its output back as it appears, then a plain-language summary"""
    def work():
        if not busy.acquire(blocking=False): send("Ek kaam pehle se chal raha hai, thoda ruko."); return
        try:
            JOB.clear(); JOB.update({"label": label, "start": int(time.time()), "n": 0, "total": None, "ok": 0, "fail": 0, "last": ""})
            send(f"▶ {label} shuru... (bas intezaar karo, ye khud batayega)")
            p = subprocess.Popen([sys.executable, "-u"] + cmd, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
            buf, last = [], time.time(); ok = fail = limit = skip = plan = pub = held = 0
            for line in p.stdout:
                line = line.rstrip()
                if line.startswith("   PUBLIC"): pub += 1
                elif line.startswith("   OK"): ok += 1
                elif line.startswith("   FAILED") or line.startswith("   ERROR") or line.startswith("ERROR"): fail += 1
                elif line.startswith("   LIMIT") or line.startswith("   STOP"): limit += 1
                elif line.startswith("skip") and ("limit" in line or "Limit" in line): held += 1      # skipped because the channel hit its daily limit: NOT done
                elif line.startswith("skip"): skip += 1                                               # already uploaded / already public / already scheduled
                elif line.startswith("plan"): plan += 1
                tm = re.match(r"^TOTAL (\d+)", line)
                if tm and JOB.get("total") is None: JOB["total"] = int(tm.group(1)); continue
                JOB.update({"n": ok + pub + skip + fail + limit + held + plan, "ok": ok + pub, "fail": fail + limit + held})
                if line and not line.startswith(("skip", "TOTAL")): JOB["last"] = line.strip()[:120]
                if line and not line.startswith("skip"): buf.append(line[:300])   # 'skip' lines are counted, not spammed
                if buf and time.time() - last > 25: send("\n".join(buf)); buf, last = [], time.time()
            p.wait()
            if buf: send("\n".join(buf))
            bits = []
            if plan: bits.append(f"{plan} videos ka plan dikha (kuch upload nahi hua)")
            if ok: bits.append(f"{ok} upload ho gaye ✅")
            if pub: bits.append(f"{pub} video abhi PUBLIC ho gaye ✅")
            if skip: bits.append(f"{skip} pehle se ho chuke the (dobara nahi bheje)")
            if limit or held: bits.append(f"⚠ {limit + held} video LIMIT ki wajah se NAHI gaye: abhi bhi baaki hain. Kal dobara dabao.")
            if fail: bits.append(f"{fail} fail ❌ (upar ka message dekho)")
            bad = fail or ((limit or held) and not (ok or pub))
            if cmd and cmd[0] in ("yt_publish.py", "yt_daily.py", "yt_go_public.py", "yt_make_public.py") and "--dry-run" not in cmd and (ok or pub or skip):
                JOB.update({"label": "YouTube se naye numbers la raha hoon (public/scheduled)", "n": 0, "total": None, "last": ""})
                try: subprocess.run([sys.executable, str(HERE / "yt_stats.py")], cwd=HERE, capture_output=True, timeout=600, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
                except Exception as e: log(f"stats after job: {str(e)[:100]}")
                FORCE_DATA.set()      # dashboard ko turant naya data
            LASTJOB.clear(); LASTJOB.update({"label": label, "end": int(time.time()), "ok": ok + pub, "skip": skip, "fail": fail + limit + held, "plan": plan, "good": not bad and p.returncode == 0})
            head = ("✅" if p.returncode == 0 and not bad else "⚠") + f" {label} khatam."
            send(head + ("\n" + "\n".join("• " + b for b in bits) if bits else "") + ("" if p.returncode == 0 else f"\n(code {p.returncode})"), [[("📊 Status", "/status"), ("🏠 Menu", "/menu")]])
        except Exception as e: send(f"Error: {e}")
        finally: JOB.clear(); busy.release()
    threading.Thread(target=work, daemon=True).start()

def ask(argv, label, text):
    """real uploads: remember the job and ask with Haan / Nahi buttons (also /confirm and /cancel as text)"""
    pending["p"] = (time.time() + CONFIRM_SECONDS, argv, label)
    send(text + f"\n\nKarun? ({CONFIRM_SECONDS} second ke andar jawab do)", [[("✅ Haan, karo", "/confirm"), ("❌ Nahi", "/cancel")]])

ACTIONS = {  # name -> (needs confirm, argv, label)
    "ytcheck": (False, ["yt_publish.py", Q, "--dry-run"], "YouTube Week 1 check"),
    "yttest": (True, ["yt_publish.py", Q, "--only", "i1"], "YouTube test (i1)"),
    "ytupload": (True, ["yt_publish.py", Q], "YouTube Week 1 upload"),
    "yt2check": (False, ["yt_publish.py", Q2, "--dry-run"], "YouTube Week 2 check"),
    "yt2upload": (True, ["yt_publish.py", Q2], "YouTube Week 2 → seedha PUBLIC (max 2 roz)"),
    "yt3check": (False, ["yt_publish.py", Q3, "--dry-run"], "YouTube Week 3 check"),
    "yt3upload": (True, ["yt_publish.py", Q3], "YouTube Week 3 → seedha PUBLIC (max 2 roz)"),
    "yt4check": (False, ["yt_publish.py", Q4, "--dry-run"], "YouTube Week 4 check"),
    "yt4upload": (True, ["yt_publish.py", Q4], "YouTube Week 4 → seedha PUBLIC (max 2 roz)"),
    "yt5check": (False, ["yt_publish.py", Q5, "--dry-run"], "YouTube Week 5 check"),
    "yt5upload": (True, ["yt_publish.py", Q5], "YouTube Week 5 → seedha PUBLIC (max 2 roz)"),
    "yt6check": (False, ["yt_publish.py", Q6, "--dry-run"], "YouTube Week 6 check"),
    "yt6upload": (True, ["yt_publish.py", Q6], "YouTube Week 6 → seedha PUBLIC (max 2 roz)"),
    "yt7check": (False, ["yt_publish.py", Q7, "--dry-run"], "YouTube Week 7 check"),
    "yt7upload": (True, ["yt_publish.py", Q7], "YouTube Week 7 → seedha PUBLIC (max 2 roz)"),
    "yt8check": (False, ["yt_publish.py", Q8, "--dry-run"], "YouTube Week 8 check"),
    "yt8upload": (True, ["yt_publish.py", Q8], "YouTube Week 8 → seedha PUBLIC (max 2 roz)"),
    "yt9check": (False, ["yt_publish.py", Q9, "--dry-run"], "YouTube Week 9 check"),
    "yt9upload": (True, ["yt_publish.py", Q9], "YouTube Week 9 → seedha PUBLIC (max 2 roz)"),
    "yt10check": (False, ["yt_publish.py", Q10, "--dry-run"], "YouTube Week 10 check"),
    "yt10upload": (True, ["yt_publish.py", Q10], "YouTube Week 10 → seedha PUBLIC (max 2 roz)"),
    "yt11check": (False, ["yt_publish.py", Q11, "--dry-run"], "YouTube Week 11 check"),
    "yt11upload": (True, ["yt_publish.py", Q11], "YouTube Week 11 → seedha PUBLIC (max 2 roz)"),
    "yt12check": (False, ["yt_publish.py", Q12, "--dry-run"], "YouTube Week 12 check"),
    "yt12upload": (True, ["yt_publish.py", Q12], "YouTube Week 12 → seedha PUBLIC (max 2 roz)"),
    "yt13check": (False, ["yt_publish.py", Q13, "--dry-run"], "YouTube Week 13 check"),
    "yt13upload": (True, ["yt_publish.py", Q13], "YouTube Week 13 → seedha PUBLIC (max 2 roz)"),
    "yt14check": (False, ["yt_publish.py", Q14, "--dry-run"], "YouTube Week 14 check"),
    "yt14upload": (True, ["yt_publish.py", Q14], "YouTube Week 14 → seedha PUBLIC (max 2 roz)"),
    "yt15check": (False, ["yt_publish.py", Q15, "--dry-run"], "YouTube Week 15 check"),
    "yt15upload": (True, ["yt_publish.py", Q15], "YouTube Week 15 → seedha PUBLIC (max 2 roz)"),
    "yt16check": (False, ["yt_publish.py", Q16, "--dry-run"], "YouTube Week 16 check"),
    "yt16upload": (True, ["yt_publish.py", Q16], "YouTube Week 16 → seedha PUBLIC (max 2 roz)"),
    "yt17check": (False, ["yt_publish.py", Q17, "--dry-run"], "YouTube Week 17 check"),
    "yt17upload": (True, ["yt_publish.py", Q17], "YouTube Week 17 → seedha PUBLIC (max 2 roz)"),
    "yt18check": (False, ["yt_publish.py", Q18, "--dry-run"], "YouTube Week 18 check"),
    "yt18upload": (True, ["yt_publish.py", Q18], "YouTube Week 18 → seedha PUBLIC (max 2 roz)"),
    "stats": (False, ["yt_stats.py"], "YouTube numbers (views, likes, comments)"),
    "ythash": (True, ["yt_hashtags.py", Q], "YouTube: purane videos mein hashtags"),
    "igcheck": (False, ["ig_publish.py", M, "--dry-run"], "Instagram check"),
    "igtest": (True, ["ig_publish.py", M, "--only", "i2"], "Instagram test (i2)"),
    "igplan": (False, ["ig_publish.py", M, "--plan"], "Instagram plan/limits"),
    "igfree": (True, ["ig_publish.py", M, "--lanes", "interview,kahani"], "Instagram free-plan (interview+kahani)"),
    "igall": (True, ["ig_publish.py", M], "Instagram poora hafta"),
}
for _n, (_lbl, _q) in WEEKS.items():   # check/upload buttons for weeks added only as folders
    ACTIONS.setdefault(f"yt{_n}check", (False, ["yt_publish.py", _q, "--dry-run"], f"YouTube {_lbl} check"))
    ACTIONS.setdefault(f"yt{_n}upload", (True, ["yt_publish.py", _q], f"YouTube {_lbl} → seedha PUBLIC (max 2 roz)"))
# old weeks: a video whose date has passed gets a new free date (21:00) instead of going public at once
for _k, (_c, _a, _l) in list(ACTIONS.items()):
    if re.fullmatch(r"yt\d*(upload|check)", _k) and _a[0] == "yt_publish.py" and "--redate-past" not in _a: ACTIONS[_k] = (_c, _a + ["--redate-past"], _l)
# NAYA NIYAM (owner): koi schedule nahi. "upload" = us week ki agli videos SEEDHA PUBLIC, har channel max 2 roz, public pakka hone pe hi ✅
for _k, (_c, _a, _l) in list(ACTIONS.items()):
    if re.fullmatch(r"yt\d*upload", _k) and _a[0] == "yt_publish.py":
        ACTIONS[_k] = (_c, ["yt_daily.py", _a[1], "--per", "2", "--daily", "2"], _l.replace("→ seedha PUBLIC (max 2 roz)", "→ seedha PUBLIC (har channel max 2 roz)").replace(" upload", " → seedha PUBLIC (max 2 roz)"))
EXPLAIN = {  # one plain sentence shown before the Haan/Nahi question
    "yttest": "Sirf test: Week 1 ka ek video (i1) upload hoga.",
    "ytupload": "Week 1 ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi).",
    "yt2upload": "Week 2 ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi).",
    "yt3upload": "Week 3 ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi) (28 Nov se 2 Dec). Jo ho chuke wo dobara nahi jayenge.",
    "yt5upload": "Week 5 (naye v2 style) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Jo ho chuke wo dobara nahi jayenge.",
    "yt9upload": "Week 9 (baaki 21 kahaniyan x 4 Shorts parts, 7 Dec se roz 3 har channel par) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt10upload": "Week 10 (naye ~1 minute ke Shorts, 5 beats, har channel ka 1 roz, 17 Dec se) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt11upload": "Week 11 (30 naye ~1 minute ke Shorts, har channel ke 10, har channel ka 1 roz, 21-30 Dec) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt12upload": "Week 12 (30 naye ~1 minute ke Shorts, har channel ke 10, har channel ka 1 roz, 31 Dec - 9 Jan) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt13upload": "Week 13 (30 naye ~1 minute ke Shorts, har channel ke 10, har channel ka 1 roz, 10-19 Jan) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt14upload": "Week 14 (30 naye ~1 minute ke Shorts, har channel ke 10, har channel ka 1 roz, 20-29 Jan) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt15upload": "Week 15 (30 naye ~1 minute ke Shorts, har channel ke 10, har channel ka 1 roz, 30 Jan - 8 Feb 2027) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt16upload": "Week 16 (30 naye ~1 minute ke Shorts, har channel ke 10, har channel ka 1 roz, 9-18 Feb 2027) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt17upload": "Week 17 (30 naye ~1 minute ke Shorts, har channel ke 10, har channel ka 1 roz, 19-28 Feb 2027) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt18upload": "Week 18 (30 naye ~1 minute ke Shorts, har channel ke 10, har channel ka 1 roz, 1-10 Mar 2027) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt8upload": "Week 8 (6 kahaniyan x 3 Shorts parts, 5-6 Dec) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Quota ~6 video/din hai: khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge. Pehle YouTube sign-in (token) taaza hona chahiye.",
    "yt7upload": "Week 7 (3 kahaniyon ke 4-4 Shorts parts, 29 Nov) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). YouTube ka upload quota ~6 video/din hai: quota khatam ho to kal dobara dabao, jo ho chuke wo dobara nahi jayenge.",
    "yt6upload": "Week 6 (lambi kahani style, 13-17 Dec) ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi). Jo ho chuke wo dobara nahi jayenge.",
    "yt4upload": "Week 4 ke jo video abhi YouTube par nahi gaye, wo seedha PUBLIC honge (har channel max 2 roz, koi schedule nahi) (3 Dec se 7 Dec). Jo ho chuke wo dobara nahi jayenge.",
    "ythash": "Purane YouTube videos ke description mein hashtags jode jayenge.",
    "igtest": "Sirf test: Instagram par ek video (i2).",
    "igfree": "Instagram par Interview + Kahani ke video schedule honge (free plan ki limit ke andar).",
    "igall": "Instagram par poora hafta schedule hoga (limit lag sakti hai).",
}

# ---------------------------------------------------------------- menus
def b_menu(): return [("🏠 Menu", "/menu")]
def check_cmd(n): return "/ytcheck" if n == "1" else f"/yt{n}check"
def upload_cmd(n): return "/ytupload" if n == "1" else f"/yt{n}upload"

def show_menu(prefix=""):
    send((prefix + "\n\n" if prefix else "") + "Kya karna hai? Button dabao 👇\n(Kuch bhi upload hone se pehle main 'Haan / Nahi' poochhunga.)",
         [[("📊 Status: kya ho chuka", "/status"), ("📈 Report", "/report")], [("▶️ YouTube upload", "/youtube")], [("📸 Instagram", "/instagram")], [("⚙️ Aur options", "/more")]])

def show_youtube():
    send("YouTube: kaunsa week?\n(Week 6 = naya lamba storyteller style, 13-17 Dec | Week 5 = v2 style, 8-12 Dec | Week 4 = purana style)", [[("🧩 Week 7 (parts, 12)", "/week 7"), ("🧩 Week 8 (parts, 18)", "/week 8")], [("🧩 Week 9 (parts, 84)", "/week 9"), ("🆕 Week 10 (1-min Shorts)", "/week 10")], [("🆕 Week 11 (1-min, 30)", "/week 11"), ("🆕 Week 12 (1-min, 30)", "/week 12")], [("🆕 Week 13 (1-min, 30)", "/week 13"), ("🆕 Week 14 (1-min, 30)", "/week 14")], [("🆕 Week 15 (1-min, 30)", "/week 15"), ("🆕 Week 16 (1-min, 30)", "/week 16")], [("🆕 Week 17 (1-min, 30)", "/week 17"), ("🆕 Week 18 (1-min, 30)", "/week 18")], [("🆕 Week 6 (lambi, 30)", "/week 6"), ("⭐ Week 5 (v2, 30)", "/week 5")], [("Week 4 (30)", "/week 4")], [("Week 3 (30)", "/week 3")], [("Week 2 (30)", "/week 2"), ("Week 1 (21)", "/week 1")], *[[(f"🆕 Week {k}", f"/week {k}")] for k in sorted((k for k in WEEKS if int(k) > 18), key=int)], [b_menu()[0]]])

def show_week(n):
    if n not in WEEKS: return show_youtube()
    name = WEEKS[n][0]; p = week_progress(n)
    if p is None: send(f"{name}: queue file laptop par nahi mili." + (" Pehle 'Aur options' ▶ Week 2 download." if n == "2" else ""), [[("⬅️ Wapas", "/youtube")]]); return
    d, t, per = p
    lines = [f"{name}: {d}/{t} YouTube par ho chuke."] + [f" {CH_LABEL.get(c, c)}: {a}/{b}" for c, (a, b) in per.items()] + ["", "1) Pehle 🔍 Check dabao (kuch upload nahi hota, sirf plan dikhta hai).", "2) Phir ⬆️ Upload. Channel ki limit lage to 'Sirf ek channel' se baaki channels chalao."]
    kb = [[("🔍 Pehle check (safe)", check_cmd(n))], [("⬆️ Saare baaki upload", upload_cmd(n))],
          [(f"Sirf {CH_LABEL[c]}", f"/ytch {n} {c}") for c in CHANNELS]]
    kb.append([(f"🎬 {CH_LABEL[c]} phone par", f"/watch {n} {c}") for c in CHANNELS])
    kb.append([("⚡ Jo upload ho chuke, abhi PUBLIC karo", f"/ytpub {n}")])
    kb.append([("🔍 Public check (kuch nahi badlega)", f"/ytpubcheck {n}")])
    if n == "2": kb.append([("⚡ Turant public (har channel ke 2)", "/yt2now 2")])
    kb.append([("⬅️ Wapas", "/youtube"), b_menu()[0]])
    send("\n".join(lines), kb)

def show_instagram():
    send("Instagram:\n• ⚡ Abhi post = agle video TURANT Instagram par (schedule nahi). Har post 15/mahine ki free limit mein se katega.\n• Check = sirf dekho (kuch post nahi)\n• Plan = limits dekho\n• Schedule = time par post hoga\nAuto: bot khud har 3 ghante mein agla video schedule karta hai.\nSirf jo Instagram account Publora mein connected hai, wahi chalega.",
         [[("📸 AUTO-POST (Meta API, roz 2 baar)", "/igapi")], [("📲 Manual post (video + caption)", "/igman")], [("⚡ Abhi post: agla 1", "/igpost 1"), ("⚡ Abhi post: agle 3", "/igpost 3")], [("🔍 Check (safe)", "/igcheck"), ("📋 Plan/limits", "/igplan")], [("🗓️ Schedule (free plan)", "/igfree")], [("🗓️ Schedule poora hafta", "/igall")],
          [("🤖 Auto ON", "/igauto on"), ("Auto OFF", "/igauto off")], [b_menu()[0]]])

def show_more():
    send("Aur options:", [[("🔄 Naye scripts download (/update)", "/update")], [("⬇️ Week 7 videos download", "/w7get"), ("⬇️ Week 8 videos", "/w8get")], [("📈 YouTube numbers (stats)", "/stats")], [("🔗 Friday app pairing", "/friday")], [("👩 Instagram helper (biwi/dost)", "/helper")], [("⬇️ Week 2 videos download", "/w2get")], [("🏷️ Purane YouTube videos mein hashtags", "/ythash")], [("❌ Cancel", "/cancel"), b_menu()[0]]])

HELP = ("Bas /menu bhejo aur button dabao. Kuch type karne ki zaroorat nahi.\n\n"
        "Short list:\n/menu  main buttons\n/status  kya ho chuka, kya baaki\n/youtube  YouTube upload (week chuno)\n/instagram  Instagram\n/more  aur options\n/cancel  rok do\n\n"
        "Purane commands bhi chalte hain: /yt3check /yt3upload /yt3 ID /yt2upload /ytcheck /igcheck /update ...\n\nInstagram haath se: /igman (channel + kitne videos), /igdone ID (post ho gaya), /igundo ID, /iglist kahani")
KNOWN = set(ACTIONS) | {"igapi", "autopilot", "ytgo", "dashcheck", "login", "menu", "status", "youtube", "instagram", "more", "help", "start", "update", "cancel", "confirm", "w2get", "w7get", "w8get", "report", "igset", "helper", "igskip", "friday", "yt2now", "igauto", "ignow", "yt3", "yt", "ig", "week", "ytch", "ytpub", "ytpubcheck", "watch", "igpost", "igman", "igsend", "igdone", "igdoneall", "igundo", "iglist"}

SAFE_SUGGEST = {"menu", "status", "youtube", "instagram", "more", "help", "cancel", "start"}
AUTO = HERE / "auto.json"; kick = threading.Event()
def auto_on(): return bool(jload(AUTO).get("on"))
def set_auto(v): AUTO.write_text(json.dumps({"on": v}))
def autopilot():
    last = 0.0
    while True:
        kick.wait(30)
        try:
            forced = kick.is_set(); kick.clear()
            if not auto_on() or igapi_on() or (not forced and time.time() - last < 3 * 3600): continue   # Meta API auto-post chalu = Publora (schedule) band
            if not busy.acquire(blocking=False): continue
            try:
                last = time.time(); JOB.clear(); JOB.update({"label": "Auto Instagram (Publora)", "start": int(time.time()), "n": 0, "total": None, "ok": 0, "fail": 0, "last": ""})
                out = subprocess.run([sys.executable, str(HERE / "ig_publish.py"), M, "--lanes", "interview,kahani"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800, cwd=str(HERE)).stdout
                keep = [l.strip()[:200] for l in out.splitlines() if l.startswith(("upload", "   OK", "   FAILED", "   ERROR", "   STOP", "No API"))]
                if any(("OK" in l or "FAILED" in l or "ERROR" in l) for l in keep): send("Auto Instagram:\n" + "\n".join(keep))
            finally: JOB.clear(); busy.release()
        except Exception as e: log(f"autopilot error: {e}")

GH_API = "https://api.github.com/repos/modhshubham3/reel-queue/commits/" + RAW.rsplit("/", 1)[1]
VERFILE = HERE / "bot_version.txt"
def remote_head():
    """-> (sha, first line of the commit message) of the newest bot code, or (None, '')"""
    try:
        j = requests.get(GH_API, timeout=30).json()
        return j.get("sha"), (j.get("commit", {}).get("message", "").splitlines() or [""])[0][:200]
    except Exception: return None, ""
def raw_changed():
    """GitHub API fail ho to: GitHub wali studio_bot.py aur laptop wali alag hain?"""
    try:
        r = requests.get(f"{RAW}/publisher/studio_bot.py?t={int(time.time())}", timeout=60); r.raise_for_status()
        return r.content.replace(b"\r\n", b"\n") != (HERE / "studio_bot.py").read_bytes().replace(b"\r\n", b"\n")
    except Exception: return False
def update(sha=None, msg="", auto=False):
    """download every bot file (pinned to one commit, so no CDN cache), refuse code that does not even compile, keep the old copy in .prev/, then restart"""
    ok = []; base = RAW
    if not sha: sha, msg = remote_head()
    if sha and re.fullmatch(r"[0-9a-f]{40}", sha): base = RAW.rsplit("/", 1)[0] + "/" + sha
    got = {}
    for f in FILES:
        try:
            r = requests.get(f"{base}/publisher/{f}" + ("" if base != RAW else f"?t={int(time.time())}"), timeout=60); r.raise_for_status(); got[f] = r.content
            if f.endswith(".py"): compile(r.content.decode("utf-8"), f, "exec")      # a broken file would crash-loop the bot: never install it
            ok.append(f)
        except SyntaxError as e: ok.append(f"{f} FAIL (code mein galti, install nahi kiya: line {e.lineno})")
        except Exception as e: ok.append(f"{f} FAIL ({str(e)[:60]})")
    if any("FAIL" in x for x in ok):
        send("⚠ Update ruka (purana code chalta rahega):\n" + "\n".join(x for x in ok if "FAIL" in x)); return False
    prev = HERE / ".prev"; prev.mkdir(exist_ok=True)
    for f, data in got.items():
        try:
            if (HERE / f).exists(): (prev / f).write_bytes((HERE / f).read_bytes())
        except Exception: pass
        (HERE / f).write_bytes(data)
    for f in ("meta.json", "queue.csv"):
        try:
            r = requests.get(f"{base}/week1/{f}", timeout=60); r.raise_for_status(); WEEK.mkdir(exist_ok=True); (WEEK / f).write_bytes(r.content)
        except Exception: pass
    if sha: VERFILE.write_text(json.dumps({"sha": sha, "msg": msg, "at": int(time.time())}), encoding="utf-8")
    send(("🔄 Bot apne aap update ho raha hai" if auto else "🔄 Update ho gaya") + (f" (version {sha[:7]})" if sha else "") + (f"\nKya naya: {msg}" if msg else "") + "\n~15 second mein wapas chalu.")
    os._exit(3)   # run_studio_bot.bat restarts with the new code

def auto_update_loop():
    """every 10 min: newer bot code on GitHub? install it by itself (only when no upload is running)"""
    time.sleep(60)
    if not VERFILE.exists():                      # first run of this feature: remember the current version, do not restart
        sha, msg = remote_head()
        if sha: VERFILE.write_text(json.dumps({"sha": sha, "msg": msg, "at": int(time.time())}), encoding="utf-8")
    while True:
        try:
            cur = jload(VERFILE).get("sha"); sha, msg = remote_head()
            heal = False
            missing = [f for f in FILES if not (HERE / f).exists()]       # an older update() may not have known a newer file: heal it (max once an hour)
            if missing and sha and time.time() - jload(HERE / "auto_update.json").get("heal", 0) > 3600:
                a = jload(HERE / "auto_update.json"); a["heal"] = int(time.time()); (HERE / "auto_update.json").write_text(json.dumps(a), encoding="utf-8")
                log(f"missing files {missing}: reinstalling"); heal = True
            if not sha and raw_changed(): sha, msg = "", "GitHub API nahi mila, seedha file compare se"   # API blocked/rate-limited: compare the file itself
            if sha is not None and (heal or not sha or (cur and sha != cur)) and not jload(HERE / "auto_update.json").get("off"):
                if busy.acquire(blocking=False):
                    busy.release(); _tls.chat = CHAT; update(sha, msg, auto=True)
        except Exception as e: log(f"auto update error: {str(e)[:100]}")
        time.sleep(600)

# ---------------------------------------------------------------- Autopilot v1: YouTube uploads + login reminders without pressing anything
AUTOYT = HERE / "autopilot_yt.json"
def autoyt_on(): return not jload(AUTOYT).get("off")
YT_SLOTS = [(10, 0), (18, 0)]        # roz 2 baar: har baar har channel ki 1 video seedha PUBLIC (din mein max 2)
def autoyt_once(manual=False, only=None, per=1, qs=None, daily=2, hm=None):
    """har channel ki agli video SEEDHA PUBLIC (pehle se upload-par-private wali pehle). Koi schedule nahi. Public pakka hone pe hi ✅"""
    if not busy.acquire(blocking=False):
        if manual: send("Ek kaam pehle se chal raha hai, thoda ruko.")
        return False
    try:
        _tls.chat = CHAT; ok = 0; lines = []; probs = []; why = []; tail = []
        JOB.clear(); JOB.update({"label": "🤖 Autopilot: YouTube seedha PUBLIC", "start": int(time.time()), "n": 0, "total": len(CHANNELS), "ok": 0, "fail": 0, "last": ""})
        qs = qs or [WEEKS[n][1] for n in yt_weeks()]
        p = subprocess.Popen([sys.executable, "-u", str(HERE / "yt_daily.py"), *qs, "--per", str(per), "--daily", str(daily), *(["--channel", only] if only else []), *(["--skipch", _sk] if hm and not only and (_sk := ",".join(c for c in CHANNELS if not slot_ok("yt", c, hm))) else [])], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
        for l in p.stdout:
            l = l.rstrip()
            if l.startswith("   PUBLIC"):
                ok += 1; m = re.match(r"\s+PUBLIC (\S+)\s+\[(\w+)\] (.*)", l)
                lines.append(f"✅ {CH_LABEL.get(m.group(2), m.group(2))}: {m.group(3)[:60]}\n{m.group(1)}" if m else l.strip()[:150])
                JOB.update({"n": ok, "ok": ok, "last": l.strip()[:120]})
            elif l.startswith(("   FAILED", "   LIMIT", "   STOP", "   TOKEN")): probs.append(("🔑 " if "TOKEN" in l else "⚠ ") + l.strip()[:170]); JOB["fail"] = len(probs); YT_BAD.update({c: time.time() for c in (re.findall(r"\[(\w+)\]", l)[:1] if "TOKEN" in l else [])})
            elif l.startswith(("public", "upload")): JOB["last"] = l.strip()[:120]
            elif l.startswith("skip"): why.append("• " + l[4:].strip()[:150])
            elif l.strip(): tail.append(l.strip()[:200]); del tail[:-4]
        p.wait()
        if p.returncode and not ok: probs.append("⚠ yt_daily.py ruk gaya:\n" + "\n".join(tail))
        if ok or probs or manual:
            msg = (f"▶️ YouTube: {ok} video PUBLIC ho gayi (YouTube se check kiya) ✅" if ok else "▶️ YouTube: is baar koi nayi video public nahi hui.")
            send(msg + ("\n\n" + "\n".join(lines) if lines else "") + ("\n\n" + "\n".join(probs[:6]) if probs else "") + ("\n\nKyun:\n" + "\n".join(why[:8]) if why and not ok else ""), [[("📊 Status", "/status"), b_menu()[0]]])
        if ok:
            try: subprocess.run([sys.executable, str(HERE / "yt_stats.py")], cwd=HERE, capture_output=True, timeout=600, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
            except Exception: pass
            FORCE_DATA.set()
        rs = {}   # har channel ki wajah (Studio ke 'Aaj ka plan' mein dikhti hai)
        for l in probs + why:
            m = re.search(r"\[(\w+)\]", l); t = re.sub(r"^[^\w]*(FAILED|LIMIT|STOP|TOKEN|skip)?\s*:?\s*(\S+:\s*)?(\[\w+\]:?\s*)?", "", l.lstrip("•⚠🔑 ")).strip()
            if "quota" in l.lower(): t = "Google API ki aaj ki limit khatam (sab channel ek hi Google project pe). Kal 1:30 PM IST ke baad apne aap."
            if m: rs.setdefault(m.group(1), t[:140])
            elif "quota" in l.lower(): rs.setdefault("*", t)
        nw = datetime.now(); jw = jload(AUTOYT); jw["last"] = {"at": nw.strftime("%Y-%m-%d %H:%M"), "ok": ok, "limited": [x[:60] for x in probs[:3]]}
        jw["runs"] = ([x for x in jw.get("runs", []) if x.get("d") == nw.strftime("%Y-%m-%d")] + [{"d": nw.strftime("%Y-%m-%d"), "t": nw.strftime("%H:%M"), "why": rs}])[-8:]
        AUTOYT.write_text(json.dumps(jw), encoding="utf-8")
        return True
    finally: JOB.clear(); busy.release()

def autoyt_loop():
    """every morning ~09:10 (laptop time): uploads; every evening 20:00: login reminder, only for channels Google really refused"""
    done_day = jload(AUTOYT).get("day"); warned_day = None
    while True:
        try:
            now = datetime.now(); today = now.strftime("%Y-%m-%d")
            if autoyt_on():
                j = jload(AUTOYT); dn = [x for x in j.get("slots", []) if x.startswith(today)]
                for h, m in YT_SLOTS:
                    key = f"{today} {h:02d}:{m:02d}"
                    if (now.hour, now.minute) >= (h, m) and now.hour < h + 4 and key not in dn:
                        if autoyt_once(hm=f"{h:02d}:{m:02d}"):
                            j = jload(AUTOYT); j["slots"] = dn + [key]; j["day"] = today; AUTOYT.write_text(json.dumps(j), encoding="utf-8")
                        break
            if now.hour >= 20 and warned_day != today:
                warned_day = today; old = yt_need_login()
                if old:
                    _tls.chat = CHAT; send("🔑 YouTube login toot gaya: " + ", ".join(CH_LABEL[c] for c in old) + ". 2 minute ka kaam, tab tak in channels ka upload ruka hai.", [[(f"🔑 {CH_LABEL[c]}", f"/login {c}") for c in old]])
        except Exception as e: log(f"autopilot yt error: {str(e)[:120]}")
        time.sleep(300)

# ---------------------------------------------------------------- Instagram AUTO-POST (Meta API, through My HQ). Roz 2 slot (13:00, 19:30), har juda account 1 reel per slot.
# Video laptop se Vercel Blob (temp) mein jaati hai -> My HQ us URL se Reel post karta hai -> file delete. Instagram token kabhi laptop pe nahi aata.
# Laptop ki pehchaan: bot.env ka LAPTOP_IG_KEY (yahin banta hai). Owner Telegram link se My HQ mein 1 tap karke isko ijazat deta hai.
HQ_URL = os.environ.get("HQ_URL", "https://my-hq-kappa.vercel.app").rstrip("/")
IGAPI = HERE / "igapi.json"
IGAPI_SLOTS = [(13, 0), (19, 30)]
CH_HANDLE = {"interview": "interview.chai", "kahani": "kahaniyon.wali.raat", "cricket": "beyondtheboundary15"}   # gta ka Instagram account exist nahi karta (15 Dec 2026)
def igapi_key():
    if not os.environ.get("LAPTOP_IG_KEY"):
        k = secrets.token_hex(24)
        with open(HERE / "bot.env", "a", encoding="utf-8") as f: f.write(f"\nLAPTOP_IG_KEY={k}\n")
        os.environ["LAPTOP_IG_KEY"] = k
    return os.environ["LAPTOP_IG_KEY"]
def igapi_link(): return f"{HQ_URL}/#laptop={hashlib.sha256(igapi_key().encode()).hexdigest()}"
def hq_ig(body, timeout=90):
    r = requests.post(f"{HQ_URL}/api/ig", json=body, headers={"x-laptop-key": igapi_key()}, timeout=timeout)
    try: j = r.json()
    except Exception: j = {"error": r.text[:200]}
    if r.status_code == 401: raise PermissionError(j.get("error") or "laptop juda nahi")
    if not r.ok: raise RuntimeError(j.get("error") or f"HQ {r.status_code}")
    return j
def igapi_state(): return jload(IGAPI)
def igapi_save(d): IGAPI.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
def igapi_on(): return not igapi_state().get("off")
def igapi_upload(path):
    """file -> public temp URL on Vercel Blob (one PUT, token valid 1 h, only video, max 300 MB)"""
    t = hq_ig({"action": "blob_token"}, timeout=40)
    size = Path(path).stat().st_size
    with open(path, "rb") as f:
        r = requests.put(f"{t['api']}/?pathname={t['pathname']}", data=f, timeout=900,
                         headers={"authorization": "Bearer " + t["token"], "x-api-version": t.get("api_version", "11"), "x-content-type": "video/mp4", "x-add-random-suffix": "0", "x-content-length": str(size)})
    if not r.ok: raise RuntimeError(f"upload {r.status_code}: {r.text[:200]}")
    return r.json()["url"]
def igapi_post_one(ch, r):
    """one row -> Instagram. -> (state, text). state: posted | skipped | pending | error"""
    rid = r["id"].strip(); cap, com = ig_text(r); handle = CH_HANDLE[ch]
    url = igapi_upload(r["_path"])
    try: j = hq_ig({"action": "publish", "id": rid, "handle": handle, "channel": ch, "video_url": url, "caption": cap, "comment": com}, timeout=120)
    except Exception:
        try: hq_ig({"action": "discard", "video_url": url}, timeout=30)
        except Exception: pass
        raise
    if j.get("posted") or j.get("skipped"):
        ig_mark([rid]); story_later(ch, rid, j); return ("posted" if j.get("posted") else "skipped"), (j.get("permalink") or "")
    if j.get("pending"):
        st = igapi_state(); st.setdefault("pending", {})[rid] = {"ch": ch, "c": j["pending"], "url": url, "com": com, "t": int(time.time()), "s": j.get("story_c")}; igapi_save(st)
        return "pending", j.get("status", "")
    return "error", json.dumps(j)[:200]
def story_later(ch, rid, j):
    """reel post ho gayi par uski Story abhi ready nahi: id yaad rakho, loop baad mein daalega"""
    if j.get("story_c"):
        st = igapi_state(); st.setdefault("stories", {})[rid] = {"ch": ch, "c": j["story_c"], "t": int(time.time())}; igapi_save(st)
def story_finish_pending():
    st = igapi_state(); ss = st.get("stories", {})
    for rid, p in list(ss.items()):
        try:
            j = hq_ig({"action": "story_finish", "handle": CH_HANDLE[p["ch"]], "channel": p["ch"], "container": p["c"]}, timeout=60)
            if j.get("story") != "pending" or time.time() - p["t"] > 20 * 3600:
                ss.pop(rid, None); log(f"story {rid}: {j.get('story')}")
        except Exception as e: log(f"story {rid}: {str(e)[:100]}")
    st = igapi_state(); st["stories"] = ss; igapi_save(st)
def igapi_finish_pending():
    st = igapi_state(); pend = st.get("pending", {}); changed = False
    for rid, p in list(pend.items()):
        try:
            j = hq_ig({"action": "finish", "handle": CH_HANDLE[p["ch"]], "channel": p["ch"], "container": p["c"], "video_url": p["url"], "comment": p["com"], "story": p.get("s")}, timeout=90)
            if j.get("posted"):
                ig_mark([rid]); pend.pop(rid); changed = True; story_later(p["ch"], rid, j); st = {**igapi_state(), "pending": pend}
                st["log"] = [x for x in st.get("log", []) if x.get("d") == datetime.now().strftime("%Y-%m-%d")][-40:] + [{"d": datetime.now().strftime("%Y-%m-%d"), "t": datetime.fromtimestamp(p.get("t", time.time())).strftime("%H:%M"), "ch": p["ch"], "id": rid, "title": rid, "url": str(j.get("permalink") or "")[:200]}]
                _tls.chat = CHAT; send(f"📸 {CH_LABEL[p['ch']]}: reel post ho gayi ✅ ({rid})\n{j.get('permalink') or ''}")
            elif j.get("status") in ("ERROR", "EXPIRED") or time.time() - p["t"] > 6 * 3600: pend.pop(rid); changed = True; _tls.chat = CHAT; send(f"⚠ {CH_LABEL[p['ch']]}: {rid} Instagram ne process nahi kiya ({j.get('status')}). Agle slot mein agla video jayega.")
        except Exception as e: log(f"igapi finish {rid}: {str(e)[:100]}")
    if changed: st["pending"] = pend; igapi_save(st); FORCE_DATA.set()
def ig_go(rid):
    """Studio 📥 Inbox '📲 Insta pe abhi': sirf ye ek video abhi Instagram pe (YouTube apne slot pe hi)"""
    _tls.chat = CHAT
    try:
        r = next((x for c in CH_HANDLE for x in ig_pending(c) if x["id"].strip() == rid), None)
        if not r: send(f"📲 {rid}: Insta pe bhejne layak nahi (pehle se gayi, ruki hui, ya laptop pe file nahi)."); return
        if not r["_path"].exists(): send(f"📲 {rid}: laptop pe file abhi nahi aayi, 5 min baad dabao."); return
        ch = r["channel"].strip(); state, info = igapi_post_one(ch, r)
        FORCE_DATA.set()   # Studio ka 📥 Inbox turant 'Insta ✅ / ⏳' dikhaye
        send({"posted": f"✅ Insta {CH_LABEL[ch]}: {rid} post ho gaya {info}", "skipped": f"↩ Insta {CH_LABEL[ch]}: {rid} pehle se tha", "pending": f"⏳ Insta {CH_LABEL[ch]}: {rid} process ho raha hai, 5-10 min", "error": f"⚠ Insta {CH_LABEL[ch]}: {rid} {info}"}.get(state, f"Insta: {state} {info}"))
    except PermissionError as e: send(f"🔑 Laptop My HQ se juda nahi ({e}).")
    except Exception as e: send(f"⚠ Insta {rid}: {str(e)[:200]}")
def igapi_run(slot, manual=False, only=None):
    """har juda account: agla baaki video (file laptop pe ho) -> Instagram. Returns lines for Telegram."""
    _tls.chat = CHAT; lines = []
    acc = hq_ig({"action": "accounts"}, timeout=40).get("accounts", [])
    chans = [a["channel"] for a in acc if a.get("channel") in CH_HANDLE and (not only or a.get("channel") == only)]
    if not chans and only: return [f"{CH_LABEL.get(only, only)} ka Insta My HQ se juda nahi."]
    if not chans: return ["Koi Insta account My HQ se juda nahi."]
    st = igapi_state(); done = st.setdefault("done", {}).setdefault(slot, [])
    for ch in chans:
        if ch in done and not manual: continue
        if not manual and not slot_ok("ig", ch, slot[-5:]): continue
        pend = [r for r in ig_pending(ch) if r["_path"].exists() and r["id"].strip() not in st.get("pending", {})]
        if not pend: lines.append(f"{CH_LABEL[ch]}: post karne ko video nahi bacha (laptop pe file nahi / sab ho gaye)"); done.append(ch); continue
        r = pend[0]; rid = r["id"].strip()
        JOB.update({"label": f"📸 Instagram auto-post: {CH_LABEL[ch]}", "last": rid})
        try:
            state, info = igapi_post_one(ch, r)
            if state == "posted":
                _s = igapi_state(); _s["log"] = [x for x in _s.get("log", []) if x.get("d") == datetime.now().strftime("%Y-%m-%d")][-40:] + [{"d": datetime.now().strftime("%Y-%m-%d"), "t": datetime.now().strftime("%H:%M"), "ch": ch, "id": rid, "title": clean_title(r)[:90], "url": str(info)[:200]}]; igapi_save(_s)
            lines.append({"posted": f"✅ {CH_LABEL[ch]}: {rid} post ho gaya {info}", "skipped": f"↩ {CH_LABEL[ch]}: {rid} pehle se Insta pe tha (mark kar diya)",
                          "pending": f"⏳ {CH_LABEL[ch]}: {rid} Instagram process kar raha hai, 5-10 min mein post ho jayega", "error": f"⚠ {CH_LABEL[ch]}: {rid} {info}"}[state])
            if state == "skipped":      # pehle se tha: isi slot mein agla try karo (ek baar)
                pend2 = [x for x in ig_pending(ch) if x["_path"].exists() and x["id"].strip() not in st.get("pending", {})]
                if pend2:
                    s2, i2 = igapi_post_one(ch, pend2[0]); lines.append(f"{'✅' if s2 == 'posted' else '⏳' if s2 == 'pending' else '↩' if s2 == 'skipped' else '⚠'} {CH_LABEL[ch]}: {pend2[0]['id'].strip()} {s2} {i2}")
            done.append(ch)
        except PermissionError as e:
            lines.append(f"🔑 Laptop abhi My HQ se juda nahi ({e}). Neeche wala button 1 baar dabao."); break
        except Exception as e: lines.append(f"⚠ {CH_LABEL[ch]}: {str(e)[:200]}"); done.append(ch)
        st = {**igapi_state(), "done": {**igapi_state().get("done", {}), slot: done}}; igapi_save(st)
    st = igapi_state(); st["done"] = {k: v for k, v in st.get("done", {}).items() if k >= (datetime.now().strftime("%Y-%m-%d"))[:10] or k == slot}; st["last"] = {"at": datetime.now().strftime("%Y-%m-%d %H:%M"), "lines": lines[-6:]}; igapi_save(st)
    return lines
CAROUSELS_URL = "https://raw.githubusercontent.com/modhshubham3/reel-queue/ccr-cb619668-8pcm8x/inbox/carousels.json"
def carousel_run():
    """inbox/carousels.json (cloud Claude banata hai): image carousel jinka 'after' time aa gaya -> Instagram (My HQ se). Har id ek hi baar."""
    try: q = requests.get(CAROUSELS_URL + f"?t={int(time.time())}", timeout=20).json()
    except Exception as e: log(f"carousel list: {str(e)[:80]}"); return
    st = igapi_state(); done = st.setdefault("carousels_done", []); now = datetime.now().strftime("%Y-%m-%d %H:%M")
    for c in (q if isinstance(q, list) else []):
        cid = str(c.get("id", "")); ch = str(c.get("channel", ""))
        if not cid or cid in done or ch not in CH_HANDLE or str(c.get("after", "")) > now: continue
        base = CAROUSELS_URL.rsplit("/", 1)[0] + "/"
        urls = [base + str(u) for u in c.get("images", [])]
        _tls.chat = CHAT
        try:
            j = hq_ig({"action": "carousel", "handle": CH_HANDLE[ch], "channel": ch, "image_urls": urls, "caption": str(c.get("caption", ""))}, timeout=120)
        except PermissionError as e: send(f"🔑 Carousel {cid}: laptop My HQ se juda nahi ({e})", [[("🔗 Laptop ko ijazat do", igapi_link())]]); return
        except Exception as e:      # 3 baar try (har 5 min), phir chhod do
            st = igapi_state(); tr = st.setdefault("carousel_tries", {}); tr[cid] = tr.get(cid, 0) + 1
            if tr[cid] >= 3: st.setdefault("carousels_done", []).append(cid); send(f"⚠ Carousel {cid} ({CH_LABEL[ch]}) 3 baar fail: {str(e)[:200]}")
            igapi_save(st); continue
        if j.get("posted") or j.get("skipped"):
            st = igapi_state(); st.setdefault("carousels_done", []).append(cid); igapi_save(st)
            send(f"🖼 {CH_LABEL[ch]}: carousel {'post ho gaya ✅' if j.get('posted') else 'pehle se Insta pe tha ↩'} ({cid})\n{j.get('permalink') or ''}")
        else: send(f"⚠ Carousel {cid}: {json.dumps(j)[:200]} (agle 5 min mein phir try)")
def igapi_loop():
    time.sleep(120)
    try:      # pehli baar: owner ko ijazat wala link
        st = igapi_state()
        if not st.get("linked_msg"):
            _tls.chat = CHAT
            send("📸 Instagram AUTO-POST taiyaar hai.\nRoz 1:00 pm aur 7:30 pm, har juda Insta account pe 1 reel apne aap (caption + pehla comment ke saath).\n\nBas 1 baar: neeche wala button dabao → My HQ khulega → 'Haan' dabao. (Laptop ko post karne ki ijazat; Insta ka password/token laptop pe nahi aata.)",
                 [[("🔗 Laptop ko ijazat do (1 tap)", igapi_link())], [("📸 Auto-post status", "/igapi"), b_menu()[0]]])
            st["linked_msg"] = int(time.time()); igapi_save(st)
    except Exception as e: log(f"igapi intro: {str(e)[:100]}")
    while True:
        try:
            if igapi_state().get("pending"): igapi_finish_pending()
            if igapi_state().get("stories"): story_finish_pending()
            if igapi_on():
                try: carousel_run()
                except Exception as e: log(f"carousel: {str(e)[:120]}")
            now = datetime.now()
            for h, m in IGAPI_SLOTS:
                slot = now.strftime("%Y-%m-%d") + f" {h:02d}:{m:02d}"
                if igapi_on() and (now.hour, now.minute) >= (h, m) and now.hour < h + 3 and slot not in igapi_state().get("slots", []):
                    if not busy.acquire(blocking=False): break      # YouTube upload chal raha: baad mein
                    try:
                        JOB.clear(); JOB.update({"label": "📸 Instagram auto-post", "start": int(time.time()), "n": 0, "total": None, "ok": 0, "fail": 0, "last": ""})
                        lines = igapi_run(slot)
                    finally: JOB.clear(); busy.release()
                    st = igapi_state(); st["slots"] = (st.get("slots", []) + [slot])[-20:]; igapi_save(st)      # ye slot ho gaya (fail ho to bhi: agla slot phir try)
                    if lines:
                        _tls.chat = CHAT; need = any("🔑" in l for l in lines)
                        send("📸 Instagram auto-post (" + slot[-5:] + "):\n" + "\n".join(lines), [[("🔗 Laptop ko ijazat do", igapi_link())]] if need else [[("📸 Status", "/igapi"), b_menu()[0]]])
                    FORCE_DATA.set()
        except Exception as e: log(f"igapi loop: {str(e)[:150]}")
        time.sleep(300)
def igapi_cmd(arg):
    a = arg.lower().strip()
    if a in ("on", "off"):
        st = igapi_state(); st["off"] = a == "off"; igapi_save(st); send("📸 Instagram auto-post " + ("BAND ⏸" if a == "off" else "CHALU ▶ (1:00 pm, 7:30 pm)"), [[("📸 Status", "/igapi"), b_menu()[0]]]); return
    m = re.fullmatch(r"now\s+(\w+)(?:\s+([1-3]))?", a)     # "/igapi now cricket 2": sirf us channel pe N reel abhi
    if m and m.group(1) in CH_HANDLE:
        ch, n = m.group(1), int(m.group(2) or 1)
        if not busy.acquire(blocking=False): send("Ek kaam pehle se chal raha hai, thoda ruko."); return
        def work1():
            try:
                _tls.chat = CHAT; JOB.clear(); JOB.update({"label": f"📸 Instagram: {CH_LABEL[ch]} abhi {n}", "start": int(time.time()), "n": 0, "total": n, "ok": 0, "fail": 0, "last": ""})
                send(f"📸 {CH_LABEL[ch]}: {n} reel abhi bhej raha hoon (har ek 1-3 min)...")
                lines = []
                for i in range(n): lines += igapi_run(datetime.now().strftime("%Y-%m-%d %H:%M") + f" manual-{ch}-{i}", manual=True, only=ch)
                send("📸 Instagram:\n" + "\n".join(lines), [[("📸 Status", "/igapi"), b_menu()[0]]])
            except Exception as e: send(f"⚠ Instagram: {str(e)[:300]}")
            finally: JOB.clear(); busy.release(); FORCE_DATA.set()
        threading.Thread(target=work1, daemon=True).start(); return
    if a == "now":
        if not busy.acquire(blocking=False): send("Ek kaam pehle se chal raha hai, thoda ruko."); return
        def work():
            try:
                _tls.chat = CHAT; JOB.clear(); JOB.update({"label": "📸 Instagram: abhi post", "start": int(time.time()), "n": 0, "total": None, "ok": 0, "fail": 0, "last": ""})
                send("📸 Abhi har juda account pe 1 reel bhej raha hoon (1-3 min)...")
                lines = igapi_run(datetime.now().strftime("%Y-%m-%d %H:%M") + " manual", manual=True)
                send("📸 Instagram:\n" + "\n".join(lines), [[("🔗 Laptop ko ijazat do", igapi_link())]] if any("🔑" in l for l in lines) else [[("📸 Status", "/igapi"), b_menu()[0]]])
            except Exception as e: send(f"⚠ Instagram: {str(e)[:300]}")
            finally: JOB.clear(); busy.release(); FORCE_DATA.set()
        threading.Thread(target=work, daemon=True).start(); return
    st = igapi_state(); c = ig_counts()
    try: acc = [a["u"] for a in hq_ig({"action": "accounts"}, timeout=30).get("accounts", [])]; linked = "✅ juda"
    except PermissionError: acc, linked = [], "❌ abhi nahi (neeche button)"
    except Exception as e: acc, linked = [], f"? ({str(e)[:80]})"
    last = st.get("last") or {}
    send("📸 Instagram AUTO-POST\n" + f"Haal: {'BAND ⏸' if st.get('off') else 'CHALU ▶'} · roz 1:00 pm + 7:30 pm, har account 1 reel\nLaptop ↔ My HQ: {linked}\nJude accounts: {', '.join('@' + u for u in acc) or '–'}\n" +
         "Baaki: " + " · ".join(f"{CH_LABEL[n]} {c[n][2]}" for n in CHANNELS) + (f"\nProcess ho rahe: {len(st.get('pending', {}))}" if st.get("pending") else "") +
         (f"\n\nPichhli baar ({last.get('at')}):\n" + "\n".join(last.get("lines", [])) if last else ""),
         [[("▶ Abhi 1-1 post karo", "/igapi now")], [("🏏 Sirf Cricket: 2 abhi", "/igapi now cricket 2")], [("⏸ Band karo" if not st.get("off") else "▶ Chalu karo", "/igapi " + ("off" if not st.get("off") else "on"))], [("🔗 Laptop ko ijazat do", igapi_link())], [b_menu()[0]]])

# ---------------------------------------------------------------- command handling (typed text and button taps both land here)
# ---------------------------------------------------------------- helpers (e.g. the person who posts the Instagram videos by hand)
HELPERS = HERE / "helpers.json"
HELPER_CMDS = {"igman", "igsend", "igdone", "igundo", "iglist", "igdoneall"}
def helpers(): return jload(HERE / "helpers.json")
def helper_name(cid): return helpers().get(str(cid), "Helper")

def tg_text(chat_id, text):
    try: tg("sendMessage", data={"chat_id": chat_id, "text": text}, t=30)
    except Exception as e: log(f"send to {chat_id} failed: {str(e)[:80]}")

def notify_owner(text):
    old = getattr(_tls, "chat", None); _tls.chat = CHAT
    try: send(text)
    finally: _tls.chat = old

_notes = {"ids": [], "who": "", "timer": None}; _notes_lock = threading.Lock()
def _flush_notes():
    with _notes_lock:
        ids, who = _notes["ids"], _notes["who"]; _notes["ids"] = []; _notes["timer"] = None
    if ids: notify_owner(f"👩 {who} ne Instagram par {len(ids)} video post mark kiye: {', '.join(ids)}\n(baaki: " + ", ".join(f"{CH_LABEL[n]} {ig_counts()[n][2]}" for n in CHANNELS) + ")")
def queue_note(who, ids, delay=45):
    with _notes_lock:
        _notes["who"] = who; _notes["ids"] += [i for i in ids if i not in _notes["ids"]]
        if _notes["timer"]: _notes["timer"].cancel()
        t = threading.Timer(delay, _flush_notes); t.daemon = True; _notes["timer"] = t; t.start()

def helper_menu(prefix=""):
    c = ig_counts()
    send((prefix + "\n\n" if prefix else "") + "Namaste 🙏 Ye Instagram post karne ka helper hai.\nChannel chuno: video + caption + pehla comment aayega. Video phone mein save karo, Instagram par post karo, phir ✅ dabao.\nRoz ka target: har channel ke 3-4 video.",
         [[(f"📲 {CH_LABEL[n]} ({c[n][2]} baaki)", f"/igman {n}")] for n in CHANNELS] + [[("📊 Kitna baaki", "/status")]])

def helper_status():
    c = ig_counts()
    send("📊 Instagram par kitna baaki:\n" + "\n".join(f" {CH_LABEL[n]}: {c[n][2]} baaki (ho chuke {c[n][1]})" for n in CHANNELS), [[(f"📲 {CH_LABEL[n]}", f"/igman {n}") for n in CHANNELS]])

def handle(text):
    """owner: everything. helper: only the Instagram hand-posting commands, answers go to the helper's own chat, the owner is told what was marked done."""
    t = text.strip(); cmd, _, arg = t.partition(" "); cmd = cmd.lower().split("@")[0].lstrip("/"); arg = arg.strip()
    if cur_chat() == CHAT: return _handle(text)
    if cmd in ("start", "menu", "help", "instagram", "youtube", "more"): return helper_menu()
    if cmd == "status": return helper_status()
    if cmd not in HELPER_CMDS: return send("Ye aapke liye nahi hai. Neeche se Instagram wala button dabao.", [[("📲 Instagram post", "/igman")]])
    ids = (json.loads(IGB.read_text(encoding="utf-8")) if IGB.exists() else []) if cmd == "igdoneall" else [i for i in re.split(r"[\s,]+", arg) if i] if cmd == "igdone" else []
    me = helper_name(cur_chat()); before = set(jload(IGM))
    _handle(text)
    new = [i for i in ids if i in set(jload(IGM)) and i not in before]            # only what really changed just now
    if new: queue_note(me, new)

UNK = {}
def unknown_chat(chat_id, who):
    """a stranger opened the bot: tell them their chat id (to give to the owner), tell the owner how to allow them. Once an hour per chat."""
    if time.time() - UNK.get(chat_id, 0) < 3600: return
    UNK[chat_id] = time.time()
    tg_text(chat_id, f"Ye private bot hai. Aapki chat ID: {chat_id}\nYe ID bot ke malik ko bhejo, wo aapko jod denge.")
    notify_owner(f"🔔 Koi naya chat bot ke paas aaya: {who[:30]} (ID {chat_id}). Instagram helper banana hai to bhejo:\n/helper add {chat_id} {who[:20]}")

def process_update(u):
    """one Telegram update: owner and helpers are served, everyone else only gets their chat id"""
    cq = u.get("callback_query")
    msg = (cq.get("message") if cq else u.get("message")) or {}
    chat = msg.get("chat") or {}; cid = str(chat.get("id")); hs = helpers()
    if cid != CHAT and cid not in hs:
        if not cq and chat.get("type") == "private" and msg.get("text"): unknown_chat(cid, (chat.get("first_name") or chat.get("username") or "Naam nahi"))
        return
    _tls.chat = cid
    if cq:                                  # a button tap
        _tls.cb = (cid, msg.get("message_id")); _tls.toast = ""
        log(f"button ({cid}): {str(cq.get('data'))[:40]}")
        try: handle(cq.get("data") or "")
        finally:
            try: tg("answerCallbackQuery", data={"callback_query_id": cq.get("id"), "text": _tls.toast or ""}, t=15)
            except Exception: pass
            _tls.cb = None
        return
    if not msg.get("text"): return
    log(f"cmd ({cid}): {msg['text'][:40]}"); handle(msg["text"])

YT_BAD = {}   # {channel: kab} jin channels pe upload ne invalid_grant dekha; naya token file (login ke baad) is time se naya ho to bad nahi. Studio 🔑 card dikhata hai. jin channels pe upload ne invalid_grant dekha (token expire): Studio 🔑 card dikhata hai
LOGIN = {}   # YouTube sign-in from the phone: /login <channel> -> link; the pasted localhost address comes back here
def login_start(ch):
    if ch not in CHANNELS: return send("Kaunsa channel?", [[(f"🔑 {CH_LABEL[c]}", f"/login {c}") for c in CHANNELS]])
    if not (HERE / "client_secret.json").exists(): return send("client_secret.json laptop par nahi mila, login nahi ho sakta.")
    from google_auth_oauthlib.flow import InstalledAppFlow
    flow = InstalledAppFlow.from_client_secrets_file(str(HERE / "client_secret.json"), ["https://www.googleapis.com/auth/youtube", "https://www.googleapis.com/auth/youtube.force-ssl"])
    flow.redirect_uri = "http://localhost:8080/"
    url, _ = flow.authorization_url(prompt="consent select_account", access_type="offline")
    LOGIN.clear(); LOGIN.update(ch=ch, flow=flow, until=time.time() + 900, url=url); FORCE_DATA.set()
    send(f"🔑 {CH_LABEL[ch]} channel ka YouTube login (15 minute ke andar):\n\n1. Ye link kholo:\n{url}\n\n"
         f"2. Wo Google account chuno jisme {CH_LABEL[ch]} channel hai.\n"
         "3. 'Google hasn't verified this app' aaye: Advanced → Go to ... (unsafe). Ye aapka hi app hai.\n4. Continue / Allow dabao.\n"
         "5. Aakhri page 'site can't be reached' dikhayega: theek hai. Address bar ka POORA address (localhost:8080/?state=...&code=...) copy karke yahin bhej do."
         + app_fix_hint())
def yt_bad_now():
    """Jin channels ka login Google ne sach mein mana kiya (upload ya har 15 min ka numbers check), aur uske BAAD naya login nahi hua. Token ki umar se andaza nahi:
    app 22 Dec se Production mein hai, login 7 din mein khatam nahi hota."""
    st = jload(HERE / "yt_stats.json"); seen = dict(YT_BAD)
    for c in st.get("login_bad") or []: seen[c] = max(seen.get(c, 0), st.get("ts", 0))
    out = []
    for c, t in seen.items():
        f = HERE / "tokens" / f"yt_{c}.json"
        if not f.exists() or f.stat().st_mtime < t: out.append(c)
    return sorted(out)
def yt_need_login(): return [c for c in CHANNELS if not (HERE / "tokens" / f"yt_{c}.json").exists() or c in yt_bad_now()]
def gcp_project():
    """Google Cloud project id (secret nahi): Studio 'Publish app' link ke liye"""
    try: c = json.loads((HERE / "client_secret.json").read_text(encoding="utf-8")); return (c.get("installed") or c.get("web") or {}).get("project_id")
    except Exception: return None
def app_fix_hint():
    """'Access blocked ... not completed the Google verification' aaye to: is account ko Test users mein daalne ka seedha link (project_id secret nahi hai)"""
    try:
        c = json.loads((HERE / "client_secret.json").read_text(encoding="utf-8")); pid = (c.get("installed") or c.get("web") or {}).get("project_id")
    except Exception: pid = None
    if not pid: return ""
    return ("\n\n⚠ Agar 'Access blocked: ... has not completed the Google verification' aaye (naya Gmail account):\n"
            f"a) Laptop pe ye link kholo: https://console.cloud.google.com/auth/audience?project={pid}\n"
            "b) 'Permission nahi hai' aaye to upar photo pe tap karke dusra Gmail chuno (jisse ye app bana tha).\n"
            "c) Test users → + Add users → naya Gmail likho → Save. Phir dobara /login.")
def login_decrypt(nonce, hexs):
    """Studio se aaya login address: ntfy public hai, isliye Studio ise pairing secret se XOR-encrypt karta hai (HMAC-SHA256 keystream + har baar naya nonce)."""
    _, k = bridge_conf(); c = bytes.fromhex(hexs); ks = b""; i = 0
    while len(ks) < len(c): ks += hmac.new(k.encode(), f"login|{nonce}|{i}".encode(), hashlib.sha256).digest(); i += 1
    return bytes(a ^ b for a, b in zip(c, ks)).decode("utf-8", "replace")

def login_finish(text):
    if not LOGIN or time.time() > LOGIN.get("until", 0): LOGIN.clear(); return send("Login ka time nikal gaya. Dobara: /login <channel>", [b_menu()])
    ch = LOGIN["ch"]
    try:
        os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
        LOGIN["flow"].fetch_token(authorization_response=text.strip()); creds = LOGIN["flow"].credentials
        YT_BAD.pop(ch, None)
        (HERE / "tokens").mkdir(exist_ok=True); (HERE / "tokens" / f"yt_{ch}.json").write_text(creds.to_json())
    except Exception as e:
        return send(f"❌ Login fail: {str(e)[:200]}\nDobara: /login {ch}", [b_menu()])
    finally: LOGIN.clear(); FORCE_DATA.set()
    title = "?"
    try:
        from googleapiclient.discovery import build
        title = build("youtube", "v3", credentials=creds).channels().list(part="snippet", mine=True).execute()["items"][0]["snippet"]["title"]
    except Exception as e: log(f"login title: {str(e)[:80]}")
    send(f"✅ {CH_LABEL[ch]} login ho gaya: YouTube channel '{title}'. Galat channel ho to Studio mein dobara 🔑 {CH_LABEL[ch]} dabao aur dusra account chuno.")

def _handle(text):
    t = text.strip(); cmd, _, arg = t.partition(" "); cmd = cmd.lower().split("@")[0].lstrip("/"); arg = arg.strip()
    if "code=" in t and "localhost" in t: return login_finish(t)
    if cmd == "logincode":
        ch, _, rest = arg.partition(" "); nonce, _, hx = rest.partition(" ")
        if not LOGIN or LOGIN.get("ch") != ch: return send(f"🔑 {CH_LABEL.get(ch, ch)}: login ka time nikal gaya. Studio mein dobara 🔑 dabao.")
        try: return login_finish(login_decrypt(nonce, hx))
        except Exception as e: return send(f"❌ Login fail: {str(e)[:120]}. Studio mein dobara 🔑 dabao.")
    if cmd == "login": return login_start(arg.lower() or next(iter(yt_need_login()), ""))
    if cmd in ("start", "menu"): show_menu()
    elif cmd == "help": send(HELP, [b_menu()])
    elif cmd == "status": send(status(), [[("▶️ YouTube", "/youtube"), b_menu()[0]]])
    elif cmd == "youtube": show_youtube()
    elif cmd == "instagram": show_instagram()
    elif cmd == "more": show_more()
    elif cmd == "week": show_week(arg)
    elif cmd == "update": update()
    elif cmd == "igapi": igapi_cmd(arg)
    elif cmd == "cancel": pending.clear(); send("Cancel kar diya. Kuch nahi hua.", [b_menu()])
    elif cmd == "confirm":
        p = pending.pop("p", None)
        if not p or time.time() > p[0]: send("Koi pending kaam nahi (ya time khatam ho gaya). Menu se dobara chuno.", [b_menu()])
        else: run(p[1], p[2])
    elif cmd == "w2get": get_week2()
    elif cmd == "w7get": get_week("7")
    elif cmd == "w8get": get_week("8")
    elif cmd == "report":
        send("📈 Numbers nikal raha hoon (1-2 minute)...") if arg.lower() == "fresh" else None
        def _work(): send(make_report(refresh=(arg.lower() == "fresh")), [[("🔄 Naye numbers", "/report fresh"), b_menu()[0]]])
        threading.Thread(target=_work, daemon=True).start()
    elif cmd == "igset":     # Instagram numbers by hand until the Instagram API is connected:  /igset interview 51 14800   or all three:  /igset 51 14800 120 30000 9 900
        a = arg.split(); rows = []
        if len(a) == 3 and a[0].lower() in CHANNELS and a[1].isdigit() and a[2].isdigit(): rows = [(a[0].lower(), int(a[1]), int(a[2]))]
        elif len(a) == 6 and all(x.isdigit() for x in a): rows = [(c, int(a[2 * i]), int(a[2 * i + 1])) for i, c in enumerate(CHANNELS[:3])]
        if rows:
            d = jload(HERE / "ig_stats.json"); now = int(time.time())
            for c, f, v in rows: d[c] = {**{k: x for k, x in (d.get(c) or {}).items() if k in ("media", "api")}, "followers": f, "views30": v, "at": datetime.now().strftime("%d %b"), "ts": now}
            (HERE / "ig_stats.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            with open(HERE / "ig_history.jsonl", "a", encoding="utf-8") as fh: fh.write(json.dumps({"ts": now, "ch": {c: {"followers": f, "views30": v} for c, f, v in rows}}) + "\n")
            send("✅ Instagram save:\n" + "\n".join(f"{CH_LABEL[c]}: {f} followers, {v} views (30 din)" for c, f, v in rows) + "\nDashboard pe 2 minute mein dikhega.", [[("📈 Report", "/report"), b_menu()[0]]])
        else: send(IG_ASK_TEXT, [[b_menu()[0]]])
    elif cmd == "helper":
        h = helpers(); sub, _, rest = arg.partition(" "); sub = sub.lower()
        if sub == "add":
            cid, _, nm = rest.strip().partition(" ")
            if not cid.lstrip("-").isdigit(): send("ID likho, jaise:  /helper add 123456789 Naam")
            else:
                h[cid] = nm.strip() or "Helper"; HELPERS.write_text(json.dumps(h, ensure_ascii=False), encoding="utf-8")
                send(f"✅ {h[cid]} (ID {cid}) ab Instagram helper hai: sirf video + caption + Done. Upload ya baaki kuch wo nahi kar sakte/sakti.", [[("👩 Helpers", "/helper"), b_menu()[0]]])
                tg_text(cid, "Aap jud gaye ✅ /menu bhejo.")
        elif sub == "remove" and rest.strip() in h:
            nm = h.pop(rest.strip()); HELPERS.write_text(json.dumps(h, ensure_ascii=False), encoding="utf-8"); send(f"🗑️ {nm} ko hata diya.", [[("👩 Helpers", "/helper")]])
        else: send("👩 Instagram helpers:\n" + ("\n".join(f" {v}: {k}" for k, v in h.items()) or " (koi nahi)") + "\n\nJodne ke liye helper ko is bot mein /start bhejne bolo, aapko uski ID mil jayegi, phir:\n/helper add ID Naam\nHatane ke liye: /helper remove ID", [[b_menu()[0]]])
    elif cmd == "igskip":
        if arg: IGSKIP.write_text(json.dumps({"weeks": [] if arg.lower() == "none" else [w for w in re.split(r"[\s,]+", arg) if w.isdigit()]})); 
        send("Instagram par in weeks ke video NAHI jayenge: " + (", ".join(sorted(ig_skip(), key=int)) or "(koi nahi)") + "\nBadalne ke liye: /igskip 1,2,6   (sab dobara chalu: /igskip none)", [[("📲 Manual post", "/igman"), b_menu()[0]]])
    elif cmd == "rvbulk":
        ans, _, ids = arg.partition(" ")
        if ans in ("yes", "no"): review_bulk(ans, [i for i in ids.strip().split(",") if i])
    elif cmd == "review":
        ans, _, rid = arg.partition(" "); rid = rid.strip()
        if ans in ("yes", "no") and rid: review_set(ans, rid)
        else: send("🙋 Review baaki:\n" + ("\n".join(f"• {r['id'].strip()}: {clean_title(r)[:60]}" for r in review_rows()) or "(kuch nahi)"))
    elif cmd == "iggo":   # Studio 📥 Inbox: /iggo <id> = sirf Insta, abhi
        if re.fullmatch(r"[\w-]{1,60}", arg.strip()): threading.Thread(target=ig_go, args=(arg.strip(),), daemon=True).start()
        else: send("Use: /iggo <video id>")
    elif cmd == "postnow":   # Studio 📥 Inbox: /postnow <id> = ye video abhi YouTube + Insta
        if re.fullmatch(r"[\w-]{1,60}", arg.strip()): threading.Thread(target=post_now, args=(arg.strip(),), daemon=True).start()
        else: send("Use: /postnow <video id>")
    elif cmd == "profai": threading.Thread(target=prof_ai_run, args=(True,), daemon=True).start(); send("🪪 Profile ka naya text ban raha hai (1-2 min), Studio mein dikhega.")
    elif cmd == "ytprof":    # Studio Profile doctor: /ytprof cricket desc  ya  /ytprof cricket kw
        a = arg.split()
        if len(a) == 2 and a[0] in YT_PROF and a[1] in ("desc", "kw"): threading.Thread(target=yt_prof_set, args=(a[0], a[1]), daemon=True).start()
        else: send("Use: /ytprof <cricket|interview|kahani|gta> <desc|kw>")
    elif cmd == "priority":
        if arg == "now": priority_now()
        else:
            P = prio_rows()
            send("⚡ Priority videos (Inbox):\n" + ("\n".join(f"• {CH_LABEL.get(r['channel'].strip(), r['channel'])}: {clean_title(r)[:60]}  [{'YT baaki' if a else 'YT ✅'} · {'Insta baaki' if b else 'Insta ✅'}]" for r, a, b in P) or "(koi baaki nahi)"),
                 [[("⚡ Abhi post karo", "/priority now")]] if P else [[b_menu()[0]]])
    elif cmd == "niche":
        def _nw():
            p = subprocess.run([sys.executable, str(HERE / "yt_niche.py"), *([arg] if arg in CHANNELS else [])], cwd=HERE, capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
            _tls.chat = CHAT; send("🔥 Niche scan:\n" + (p.stdout.strip() or p.stderr.strip()[-300:] or "kuch nahi")); FORCE_DATA.set()
        threading.Thread(target=_nw, daemon=True).start()
    elif cmd == "inbox": threading.Thread(target=inbox_sync, args=(True,), daemon=True).start()
    elif cmd == "rdel": threading.Thread(target=reply_del, args=(arg.strip(),), daemon=True).start()
    elif cmd in ("rsend", "rskip", "redit"): threading.Thread(target=review_act, args=(cmd, arg), daemon=True).start()
    elif cmd == "replies":
        if arg in ("auto", "review"):
            st = jload(REPLIES) if REPLIES.exists() else {}; st["mode"] = arg; REPLIES.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8"); FORCE_DATA.set()
            send("💬 Reply mode: " + ("AUTO (sab khud jayenge, Studio mein dikhenge, 🗑 se hata sakte ho)" if arg == "auto" else "REVIEW (sawaal/galti wale Telegram pe ✅ ke liye aayenge)"))
        elif arg in ("on", "off"):
            st = jload(REPLIES) if REPLIES.exists() else {}; st["off"] = arg == "off"; REPLIES.write_text(json.dumps(st), encoding="utf-8")
            send(f"💬 Auto comment reply {'BAND' if arg == 'off' else 'CHALU'} ✅")
        else: send("💬 Comments check kar raha hoon..."); threading.Thread(target=replies_run, args=(True, arg == "yt"), daemon=True).start()
    elif cmd == "friday": bridge_pairing()
    elif cmd == "dashcheck": threading.Thread(target=dash_check, daemon=True).start()
    elif cmd == "yt2now":
        ask(["yt_publish.py", Q2, "--now"] + (["--per-channel", arg] if arg.isdigit() else []), "YouTube Week 2 TURANT PUBLIC",
            "⚠ Week 2: " + (f"har channel ke agle {arg} video" if arg.isdigit() else "saare baaki video") + " abhi PUBLIC ho jayenge (schedule nahi).")
    elif cmd == "igauto":
        if arg.lower() == "on": set_auto(True); kick.set(); send("Auto Instagram ON. Abhi ek round chalega, phir har 3 ghante mein jo slot khaali hoga usme agla video schedule hoga.", [b_menu()])
        elif arg.lower() == "off": set_auto(False); send("Auto Instagram OFF.", [b_menu()])
        else: send("Auto Instagram abhi: " + ("ON" if auto_on() else "OFF"), [[("🤖 ON", "/igauto on"), ("OFF", "/igauto off")]])
    elif cmd == "igman": show_igman(arg.lower())
    elif cmd == "igsend":    # "/igsend kahani 3": send the next 3 videos with caption + first comment
        ch, _, k = arg.lower().partition(" ")
        if ch in CHANNELS and k.strip().isdigit() and 1 <= int(k) <= 10: ig_send(ch, int(k))
        else: show_igman()
    elif cmd == "igdone": ig_done_cmd(arg)
    elif cmd == "igundo": ig_done_cmd(arg, on=False)
    elif cmd == "igdoneall":
        ids = json.loads(IGB.read_text(encoding="utf-8")) if IGB.exists() else []
        if ids:
            ig_done_cmd(" ".join(ids)); IGB.write_text("[]")
            if in_button():     # the "Sab post ho gaye" message itself turns into the confirmation
                cb = _tls.cb
                try: tg("editMessageText", data={"chat_id": cb[0], "message_id": cb[1], "text": f"✅ {len(ids)} video Posted mark ho gaye.", "reply_markup": json.dumps({"inline_keyboard": [[{"text": "📲 Aur chahiye", "callback_data": "/igman"}, {"text": "🏠 Menu", "callback_data": "/menu"}]]})}, t=20)
                except Exception: pass
        else: send("Abhi koi bheja hua batch nahi hai. Video ke neeche ✅ dabao ya /igdone ID likho.", [[("📲 Manual post", "/igman")]])
    elif cmd == "iglist": ig_list(arg.lower())
    elif cmd == "igpost":    # "/igpost 3": publish the next N not-yet-posted videos RIGHT NOW (never re-publishes scheduled ones)
        k = arg if arg.isdigit() and 1 <= int(arg) <= 5 else "1"
        ask(["ig_publish.py", M, "--now", "--max", k], f"Instagram: agle {k} abhi post", f"⚡ Instagram par agle {k} video TURANT post honge (schedule nahi). Har ek 15/mahine ki free limit mein se katega. Jo account Publora mein connected nahi, uske video skip honge.")
    elif cmd == "ignow" and arg: ask(["ig_publish.py", M, "--only", arg, "--now"], f"IG {arg} ABHI POST", f"Instagram par {arg} turant post hoga (schedule nahi).")
    elif cmd == "watch":     # "/watch 5 kahani": send that week's videos to the phone
        w, _, ln = arg.partition(" ")
        if w in WEEKS: watch(w, ln.strip().lower() if ln.strip().lower() in CHANNELS else "")
        else: show_youtube()
    elif cmd == "ytpub":     # "/ytpub 3": videos already uploaded as SCHEDULED become public right now (no re-upload)
        w = arg.strip()
        if w in WEEKS: ask(["yt_make_public.py", WEEKS[w][1]], f"YouTube {WEEKS[w][0]}: ABHI PUBLIC", f"⚠ {WEEKS[w][0]} ke jo video schedule ke saath upload hue the (abhi private), wo TURANT PUBLIC ho jayenge. Schedule ka time ignore hoga. Ye wapas nahi hota (chaho to Studio mein dobara private kar sakte ho).")
        else: show_youtube()
    elif cmd == "autopilot":
        if arg.lower() == "off": AUTOYT.write_text(json.dumps({**jload(AUTOYT), "off": True}), encoding="utf-8"); send("🤖 Autopilot YouTube OFF. Upload ab sirf button se.", [b_menu()])
        elif arg.lower() == "on": j = jload(AUTOYT); j.pop("off", None); AUTOYT.write_text(json.dumps(j), encoding="utf-8"); send("🤖 Autopilot YouTube ON: roz 10:00 + 18:00, har channel ki 1 video seedha PUBLIC (din mein max 2).", [b_menu()])
        elif re.fullmatch(r"now\s+\w+(\s+[12])?", arg.lower()) and arg.lower().split()[1] in CHANNELS:     # "/autopilot now cricket 2": sirf us channel ki N video abhi PUBLIC
            _p = arg.lower().split(); _ch, _n = _p[1], int(_p[2]) if len(_p) > 2 else 1
            threading.Thread(target=autoyt_once, kwargs={"manual": True, "only": _ch, "per": _n}, daemon=True).start(); send(f"🤖 YouTube: sirf {CH_LABEL[_ch]} ki {_n} video abhi PUBLIC kar raha hoon... (khatam hote hi bataunga)")
        elif arg.lower() == "now": threading.Thread(target=autoyt_once, kwargs={"manual": True}, daemon=True).start(); send("🤖 Autopilot abhi chal raha hai... (khatam hote hi bataunga)")
        else:
            l = jload(AUTOYT).get("last") or {}
            send(f"🤖 Autopilot YouTube: {'ON' if autoyt_on() else 'OFF'}\nPichhli baar: {l.get('at', 'abhi nahi')} · {l.get('ok', 0)} public", [[("▶ Abhi chalao", "/autopilot now")], [("🏏 Sirf Cricket: 2 abhi", "/autopilot now cricket 2")], [("ON", "/autopilot on"), ("OFF", "/autopilot off")]])
    elif cmd == "ytgo":      # "/ytgo 12 1": next video of each channel in week 12 goes public right now
        w, _, k = arg.partition(" "); k = k.strip() if re.fullmatch(r"[1-9]\d?", k.strip()) else "1"
        if w in WEEKS: ask(["yt_go_public.py", WEEKS[w][1], k], f"{WEEKS[w][0]}: abhi public", f"⚡ {WEEKS[w][0]}: har channel ka agla {k} video ABHI PUBLIC hoga (schedule wala bhi). Wapas nahi hota.")
        else: show_youtube()
    elif cmd == "ytpubcheck":
        w = arg.strip()
        if w in WEEKS: run(["yt_make_public.py", WEEKS[w][1], "--dry-run"], f"YouTube {WEEKS[w][0]}: public check")
        else: show_youtube()
    elif cmd == "ytch":      # "/ytch 3 kahani": one channel of one week
        w, _, ch = arg.partition(" ")
        if w in WEEKS and ch.strip().lower() in CHANNELS: ask(["yt_publish.py", WEEKS[w][1], "--channel", ch.strip().lower()], f"YouTube {WEEKS[w][0]}: sirf {CH_LABEL[ch.strip().lower()]}", f"{WEEKS[w][0]}: sirf {CH_LABEL[ch.strip().lower()]} channel ke baaki video upload/schedule honge.")
        else: show_youtube()
    elif cmd == "yt3" and arg: ask(["yt_publish.py", Q3, "--only", arg], f"YT Week 3 {arg}", f"Week 3 ka video {arg} upload/schedule hoga.")
    elif cmd in ("yt", "ig") and arg:
        ask((["yt_publish.py", Q, "--only", arg] if cmd == "yt" else ["ig_publish.py", M, "--only", arg]), f"{cmd.upper()} {arg}", f"{cmd.upper()} {arg} upload/schedule hoga.")
    elif cmd in ACTIONS:
        need, argv, label = ACTIONS[cmd]
        if not need: run(argv, label)
        else: ask(argv, label, f"{label}\n{EXPLAIN.get(cmd, 'Ye asli upload/schedule karega.')}")
    else:
        near = difflib.get_close_matches(cmd, sorted(KNOWN), n=1, cutoff=0.6) if cmd else []
        if near and near[0] in SAFE_SUGGEST: send(f"'{t[:30]}' samajh nahi aaya. Kya tumhara matlab /{near[0]} tha?", [[(f"✅ Haan: /{near[0]}", f"/{near[0]}")], [b_menu()[0]]])
        elif near and near[0].startswith(("yt", "ig")):     # never suggest a real upload command from a typo: show the menu with the week/channel choice instead
            send(f"'{t[:30]}' samajh nahi aaya. Upload karna hai? Neeche se week chuno, galat command se bachne ke liye.", [[("▶️ YouTube upload", "/youtube")], [("📸 Instagram", "/instagram")], [b_menu()[0]]])
        else: show_menu("Ye samajh nahi aaya.")

BOT_COMMANDS = [("menu", "Main buttons"), ("login", "YouTube login (phone se)"), ("status", "Kya ho chuka, kya baaki"), ("youtube", "YouTube upload"), ("instagram", "Instagram"), ("more", "Aur options"), ("cancel", "Rok do"), ("help", "Madad")]

REPLIES = HERE / "replies.json"   # {"off", "yt_day", "perm_day", "seen": [comment ids], "pending": {key: {...}}}
KIND_HI = {"question": "❓ Sawaal", "critique": "⚠ Galti batayi / asehmat", "other": "💬 Comment"}
def review_send(st, items):
    """mushkil comments: AI ka draft Telegram pe, owner ✅/❌/✏ kare"""
    for it in items:
        k = hashlib.sha1(f"{it['p']}{it['cid']}".encode()).hexdigest()[:8]
        st.setdefault("pending", {})[k] = it
        send(f"{KIND_HI.get(it.get('kind'), '💬 Comment')} · {it['where']}\n\n\"{it['text'][:200]}\"\n\n🤖 Draft reply:\n{it['draft']}\n\n(Badalna ho to likho: /redit {k} apna reply)",
             [[("✅ Bhejo", f"/rsend {k}"), ("❌ Chhodo", f"/rskip {k}")]])
def replies_run(manual=False, yt=False):
    """Insta: vote/tareef ka reply khud; sawaal/galti wale comments Telegram pe approval ke liye. yt=True: YouTube bhi."""
    _tls.chat = CHAT; st = jload(REPLIES) if REPLIES.exists() else {}; lines = []; seen = st.get("seen", []); review = []; blocked = False
    try:
        auto = st.get("mode", "auto") == "auto"
        r = requests.post(f"{HQ_URL}/api/ig", json={"action": "ig_replies", "max": 3, "seen": seen[-600:], "auto": "all" if auto else ""}, headers={"x-laptop-key": igapi_key()}, timeout=130).json()
        if r.get("skipped"): lines.append("Insta: " + r["skipped"])
        if r.get("error"): lines.append("⚠ Insta server: " + str(r["error"])[:200])
        if manual: lines.append("ℹ " + " · ".join(f"{x.get('handle')}: {x.get('media', '?')} post, {x.get('comments', '?')} comment" for x in r.get("results") or []))
        perm = False
        for x in r.get("results") or []:
            if x.get("error") and "permission" in x["error"]: perm = True; continue
            for it in x.get("replied") or []:
                if manual: lines.append(f"📸 {x['handle']}: \"{it['c']}\" → \"{it['r']}\"")
                if it.get("rid"): log_reply(st, {"p": "ig", "handle": x["handle"], "cid": it.get("cid"), "rid": it["rid"], "user": it.get("user"), "c": it["c"], "r": it["r"], "kind": it.get("kind")})
            seen += x.get("skip_ids") or []
            have = {i.get("rid") for i in st.get("log", [])}
            for it in sorted(x.get("mine") or [], key=lambda i: i.get("at") or ""):   # Instagram pe pehle se apne reply: list mein bhar do
                if it.get("rid") and it["rid"] not in have:
                    try: ts = datetime.strptime((it.get("at") or "")[:19], "%Y-%m-%dT%H:%M:%S").timestamp() - time.timezone if it.get("at") else time.time()
                    except Exception: ts = time.time()
                    log_reply(st, {"p": "ig", "handle": x["handle"], "ts": ts, **{k: it.get(k) for k in ("cid", "rid", "user", "c", "r")}}); have.add(it["rid"])
            for it in x.get("review") or []:
                seen.append(it["id"]); review.append({"p": "ig", "handle": x["handle"], "cid": it["id"], "kind": it.get("kind"), "text": it["text"], "draft": it["draft"], "where": f"📸 {x['handle']} · @{it.get('user')} · post: {it.get('post', '')[:40]}"})
            if x.get("error"): lines.append(f"⚠ {x['handle']}: {x['error'][:100]}")
            if "access blocked" in (x.get("error") or "").lower(): blocked = True
        if perm and (manual or st.get("perm_day") != time.strftime("%Y-%m-%d")):
            st["perm_day"] = time.strftime("%Y-%m-%d")
            lines.append("⚠ Insta comment reply ke liye Meta permission chahiye (instagram_manage_comments).")
    except Exception as e: lines.append(f"Insta reply error: {str(e)[:120]}")
    if yt:
        try:
            p = subprocess.run([sys.executable, str(HERE / "yt_replies.py"), "--max", "3", *(["--all"] if st.get("mode", "auto") == "auto" else [])], cwd=HERE, capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
            for l in p.stdout.splitlines():
                if l.startswith("REVIEW "):
                    try:
                        j = json.loads(l[7:]); seen.append(j["id"])
                        review.append({"p": "yt", "ch": j["ch"], "cid": j["id"], "kind": j.get("kind"), "text": j["text"], "draft": j["draft"], "where": f"▶ YouTube {CH_LABEL.get(j['ch'], j['ch'])}"})
                    except Exception: pass
                elif l.startswith("SEEN "): seen.append(l[5:].strip())
                elif l.startswith("DONE "):
                    try:
                        j = json.loads(l[5:]); log_reply(st, {"p": "yt", "ch": j["ch"], "handle": "YouTube " + CH_LABEL.get(j["ch"], j["ch"]), "cid": j["id"], "rid": j["rid"], "c": j["text"][:80], "r": j["reply"], "kind": j.get("kind")})
                        lines.append(f'▶ YouTube {CH_LABEL.get(j["ch"], j["ch"])}: "{j["text"][:60]}" → "{j["reply"][:110]}"')
                    except Exception: pass
                elif "->" in l or l.startswith("LOGIN") or ("error" in l and manual): lines.append("▶ " + l[:160])
            st["yt_day"] = time.strftime("%Y-%m-%d")
        except Exception as e: lines.append(f"YouTube reply error: {str(e)[:120]}")
    st["seen"] = seen[-1500:]
    if blocked and not manual:   # Meta ne app roka: baar-baar call se block bigadta hai, 6 ghante chup
        st["block_until"] = time.time() + 6 * 3600
        lines = ["⛔ Meta ne Insta API rok di hai (API access blocked). Auto replies 6 ghante ke liye ruke. Gauri ka Facebook kholo aur koi security check ho to poora karo; developers.facebook.com pe StudioStats ka alert dekho."]
    FORCE_DATA.set()
    if lines: send("💬 Comment replies:\n" + "\n".join(lines[:25]))
    elif manual and not review: send("💬 Koi naya comment nahi mila.")
    if review: send(f"🧐 {len(review)} comment aapke faisle ke liye (sawaal / galti batayi). Neeche har ek pe ✅ ya ❌ dabao:"); review_send(st, review[:15])
    REPLIES.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
def log_reply(st, it):
    it.setdefault("ts", time.time()); it["t"] = time.strftime("%d %b %H:%M", time.localtime(it["ts"])); it["k"] = hashlib.sha1(str(it.get("rid")).encode()).hexdigest()[:8]
    st["log"] = sorted(st.get("log", []) + [it], key=lambda i: i.get("ts", 0))[-60:]
def reply_del(k):
    """Studio/Telegram ka 🗑: auto reply wapas lo"""
    _tls.chat = CHAT; st = jload(REPLIES) if REPLIES.exists() else {}; it = next((x for x in st.get("log", []) if x.get("k") == k), None)
    if not it: return send("Ye reply list mein nahi mila.")
    try:
        if it["p"] == "ig":
            r = requests.post(f"{HQ_URL}/api/ig", json={"action": "ig_reply_del", "handle": it["handle"], "reply_id": it["rid"]}, headers={"x-laptop-key": igapi_key()}, timeout=60).json()
            if not r.get("ok"): raise RuntimeError(r.get("error") or "fail")
        else:
            p = subprocess.run([sys.executable, str(HERE / "yt_replies.py"), "--del", it["ch"], it["rid"]], cwd=HERE, capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
            if "DELETED" not in p.stdout: raise RuntimeError((p.stdout + p.stderr).strip()[-150:])
        it["deleted"] = True; REPLIES.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8"); FORCE_DATA.set()
        send(f"🗑 Reply hata diya: \"{it['r'][:80]}\"")
    except Exception as e: send(f"Reply nahi hata: {str(e)[:150]}")
def review_act(cmd, arg):
    _tls.chat = CHAT; st = jload(REPLIES) if REPLIES.exists() else {}; k, _, txt = arg.partition(" "); it = st.get("pending", {}).get(k.strip())
    if not it: return send("Ye comment ab list mein nahi (pehle hi ho gaya ya purana).")
    if cmd == "rskip": st["pending"].pop(k); REPLIES.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8"); return send("❌ Chhod diya.")
    msg = txt.strip() if cmd == "redit" else it["draft"]
    if len(msg) < 2: return send("Reply likho: /redit " + k + " apna reply")
    try:
        if it["p"] == "ig":
            r = requests.post(f"{HQ_URL}/api/ig", json={"action": "ig_reply_send", "handle": it["handle"], "comment_id": it["cid"], "message": msg}, headers={"x-laptop-key": igapi_key()}, timeout=60).json()
            if not r.get("ok"): raise RuntimeError(r.get("error") or "fail")
            if r.get("id"): log_reply(st, {"p": "ig", "handle": it["handle"], "cid": it["cid"], "rid": r["id"], "c": it["text"][:80], "r": msg}); FORCE_DATA.set()
        else:
            p = subprocess.run([sys.executable, str(HERE / "yt_replies.py"), "--send", it["ch"], it["cid"], msg], cwd=HERE, capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
            if "SENT" not in p.stdout: raise RuntimeError((p.stdout + p.stderr).strip()[-150:])
        st["pending"].pop(k); REPLIES.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8"); send(f"✅ Reply chala gaya: \"{msg[:100]}\"")
    except Exception as e: send(f"Reply nahi gaya: {str(e)[:150]}")
REPLIES_QUIET_UNTIL = 1797478200   # 17 Dec 2026 09:00 IST: Meta ke "unusual activity" block ke baad 2 din auto replies chup, sirf posting
def replies_loop():
    """har ghante (9:00-23:00) Insta comments ka reply; roz 21:30 ke baad 1 baar YouTube bhi"""
    time.sleep(300)
    while True:
        try:
            st = jload(REPLIES) if REPLIES.exists() else {}; h = time.localtime().tm_hour
            if not st.get("off") and 9 <= h < 23 and time.time() > max(st.get("block_until", 0), REPLIES_QUIET_UNTIL):
                yt = time.strftime("%H:%M") >= "21:30" and st.get("yt_day") != time.strftime("%Y-%m-%d")
                replies_run(False, yt)
        except Exception as e: log(f"replies error: {str(e)[:120]}")
        time.sleep(3600)

def prompt_loop():
    """'PROMPT comment karo' wali reels: har 10 min sirf PROMPT comments ka fixed reply (sasta, AI nahi). Baaki comments replies_loop (har ghante)."""
    time.sleep(120)
    while True:
        try:
            st = jload(REPLIES) if REPLIES.exists() else {}; h = time.localtime().tm_hour
            if not st.get("off") and 8 <= h < 24 and time.time() > max(st.get("block_until", 0), REPLIES_QUIET_UNTIL):
                r = requests.post(f"{HQ_URL}/api/ig", json={"action": "ig_prompt_replies"}, headers={"x-laptop-key": igapi_key()}, timeout=110).json()
                st = jload(REPLIES) if REPLIES.exists() else {}; got = []
                for x in r.get("results") or []:
                    for it in x.get("replied") or []:
                        log_reply(st, {"p": "ig", "handle": x["handle"], "cid": it.get("cid"), "rid": it["rid"], "user": it.get("user"), "c": it["c"], "r": it["r"], "kind": "prompt"}); got.append(f"@{it.get('user')} ({x['handle']})")
                    if "access blocked" in (x.get("error") or "").lower(): st["block_until"] = time.time() + 6 * 3600
                if got:
                    REPLIES.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8"); FORCE_DATA.set()
                    send("✅ PROMPT comment ka reply gaya: " + ", ".join(got[:8]))
        except Exception as e: log(f"prompt replies error: {str(e)[:120]}")
        time.sleep(600)

def review_desc_fix_once():
    """Ek baar: YouTube pe jo videos 'REVIEW[...]' line ke saath gayi, unka description saaf karo."""
    st = jload(REPLIES) if REPLIES.exists() else {}
    if st.get("desc_fixed"): return
    time.sleep(240)
    try:
        p = subprocess.run([sys.executable, str(HERE / "yt_publish.py"), "--fix-review"], cwd=HERE, capture_output=True, text=True, timeout=900, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
        fixed = [l[6:] for l in p.stdout.splitlines() if l.startswith("FIXED ")]
        st = jload(REPLIES) if REPLIES.exists() else {}; st["desc_fixed"] = time.strftime("%Y-%m-%d"); REPLIES.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        if fixed: send("✅ YouTube description se andar ka 'REVIEW' note hata diya: " + ", ".join(fixed[:10]))
    except Exception as e: log(f"desc fix error: {str(e)[:120]}")

def desc_full_once():
    """Ek baar (25 Dec): jin videos ka YouTube description khaali (sirf hashtags) gaya, unpe poora text + credit lagao."""
    st = jload(REPLIES) if REPLIES.exists() else {}
    if st.get("desc_full"): return
    time.sleep(100)
    for _ in range(60):      # pehle Inbox ki list naye tareeke se padhi jaye
        r = next((x for x in qrows(INBOX_DIR / "queue.csv") if x["id"].strip() == "x-cricket-gabba-rap1"), None)
        if r and "\n" in (r.get("description") or "") and not busy.locked(): break
        time.sleep(30)
    else: return
    try:
        p = subprocess.run([sys.executable, str(HERE / "yt_publish.py"), "--fix-empty"], cwd=HERE, capture_output=True, text=True, timeout=900, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
        fixed = [l[6:] for l in p.stdout.splitlines() if l.startswith("FIXED ")]; bad = [l for l in p.stdout.splitlines() if l.startswith("fail ")]
        if "TOTAL" in p.stdout and not bad:
            st = jload(REPLIES) if REPLIES.exists() else {}; st["desc_full"] = time.strftime("%Y-%m-%d"); REPLIES.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        _tls.chat = CHAT
        if fixed: send(f"✅ YouTube: {len(fixed)} video ka khaali description bhar diya (credit + sources):\n" + ", ".join(fixed[:15]))
        if bad: send("⚠ Description theek karna baaki: " + bad[0][:150])
    except Exception as e: log(f"desc full error: {str(e)[:120]}")

def main():
    if not TOKEN or not CHAT: raise SystemExit("bot.env mein BOT_TOKEN aur CHAT_ID chahiye (bot.env.example dekho).")
    threading.Thread(target=autopilot, daemon=True).start()
    threading.Thread(target=outbox_loop, daemon=True).start()
    threading.Thread(target=watch_new_videos, daemon=True).start()
    threading.Thread(target=bridge_loop, daemon=True).start()
    threading.Thread(target=stats_loop, daemon=True).start()
    threading.Thread(target=report_loop, daemon=True).start()
    threading.Thread(target=auto_update_loop, daemon=True).start()
    threading.Thread(target=notify_loop, daemon=True).start()
    threading.Thread(target=autoyt_loop, daemon=True).start()
    threading.Thread(target=igapi_loop, daemon=True).start()
    threading.Thread(target=inbox_loop, daemon=True).start()
    threading.Thread(target=auto_at_loop, daemon=True).start()
    threading.Thread(target=replies_loop, daemon=True).start()
    threading.Thread(target=prompt_loop, daemon=True).start()
    threading.Thread(target=review_desc_fix_once, daemon=True).start()
    threading.Thread(target=desc_full_once, daemon=True).start()
    log("studio bot chalu"); OFF = HERE / "tg_offset.txt"
    try: offset = int(OFF.read_text().strip())      # last handled update, so /update (which exits) is never replayed
    except Exception: offset = None
    try: tg("setMyCommands", data={"commands": json.dumps([{"command": c, "description": d} for c, d in BOT_COMMANDS])}, t=30)   # the "/" list shows only these 7
    except Exception as e: log(f"setMyCommands failed: {e}")
    try: show_menu("Studio bot chalu ✅")
    except Exception as e: log(f"startup send failed: {e}")
    while True:
        try:
            d = tg("getUpdates", data={"timeout": 50, **({"offset": offset} if offset else {})}, t=70)
            for u in d.get("result", []):
                offset = u["update_id"] + 1
                try: OFF.write_text(str(offset))   # remember BEFORE handling (at-most-once)
                except Exception: pass
                try: process_update(u)
                finally: _tls.chat = None
        except Exception as e: log(f"poll error: {e}"); time.sleep(5)

if __name__ == "__main__": main()
