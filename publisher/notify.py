"""Studio ke phone notifications (standard Web Push, free). Keys aur subscription sirf is laptop pe (vapid.json, push_subs.json)."""
import base64, json, os, re, secrets, shutil, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlparse
from ask import ASKS, ANS, NOTES, ORDER, read, write

HERE = Path(__file__).resolve().parent
KEYS, SUBS, STATE, CATS_F = HERE / "vapid.json", HERE / "push_subs.json", HERE / "push_state.json", HERE / "push_cats.json"
CATS = ("ask", "review", "post", "fail", "report", "views")
TITLE = {"ask": "Claude ka sawaal", "review": "Haan ya Nahi?", "post": "Post ho gaya", "fail": "Kuch ruk gaya", "report": "Aaj ki report", "views": "Views badh rahe"}
HOSTS = re.compile(r"(^|\.)(fcm\.googleapis\.com|push\.services\.mozilla\.com|push\.apple\.com|notify\.windows\.com)$")
_tried = [False]
ERR = [""]

def lib():
    try: import pywebpush
    except ImportError:
        if _tried[0]: return None
        _tried[0] = True
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "pywebpush"], timeout=600, capture_output=True, text=True, errors="ignore")
        try: import pywebpush
        except ImportError as e:
            ERR[0] = ((r.stderr or "").strip().splitlines() or [str(e)])[-1][:160]; return None
    return pywebpush

def b64(b): return base64.urlsafe_b64encode(b).decode().rstrip("=")

def keys():
    k = read(KEYS, None)
    if k or not lib(): return k
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization as s
    p = ec.generate_private_key(ec.SECP256R1())
    k = {"private": b64(p.private_numbers().private_value.to_bytes(32, "big")),
         "public": b64(p.public_key().public_bytes(s.Encoding.X962, s.PublicFormat.UncompressedPoint))}
    write(KEYS, k); return k

def cats(): return [c for c in read(CATS_F, list(CATS)) if c in CATS]

def push(cat, body):
    if cat not in cats(): return 0
    subs, k, w = read(SUBS, []), keys(), lib()
    if not (subs and k and w): return 0
    n, keep = 0, []
    for s in subs:
        try:
            w.webpush(subscription_info=s, data=json.dumps({"title": TITLE[cat], "body": body[:180], "tag": cat}), vapid_private_key=k["private"],
                      vapid_claims={"sub": "https://studio-dashboard-one-plum.vercel.app"}, ttl=6 * 3600, timeout=20); n += 1; keep.append(s)
        except Exception as e:
            code = getattr(getattr(e, "response", None), "status_code", 0)
            if code not in (404, 410): keep.append(s)        # 404/410 = phone ne unsubscribe kar diya
            print(f"push fail: {code} {str(e)[:100]}")
    if len(keep) != len(subs): write(SUBS, keep)
    return n

def command(cmd):
    """Studio se aaye signed hukum: ans / pushsub / pushcat / pushtest. -> True agar humara tha"""
    a = cmd.lstrip("/").split()
    if a[0] == "ans" and len(a) == 3:
        q = next((x for x in read(ASKS, []) if x["id"] == a[1]), None)
        if q and int(a[2]) < len(q["opts"]):
            write(ANS, {**read(ANS, {}), a[1]: int(a[2])})
            if q.get("test"): push("ask", "Jawab laptop tak pahunch gaya: " + q["opts"][int(a[2])])
    elif a[0] == "asktest":
        q = {"id": secrets.token_hex(4), "q": "Test: ye sawaal phone pe aaya?", "opts": ["Haan", "Nahi"], "test": True, "at": int(time.time()), "until": int(time.time() + 2700)}
        write(ASKS, (read(ASKS, []) + [q])[-10:])
    elif a[0] == "order" and len(a) >= 2:
        o = read(ORDER, {})
        if a[1] == "stop": write(ORDER, {**o, "on": False})
        elif a[1] == "setup": setup()
        elif a[1] == "start" and len(a) == 3 and not (o.get("on") and time.time() - o.get("beat", 0) < 5400):   # chalte kaam pe dobara tap = kuch nahi
            n = min(50, max(1, int(a[2])))
            keep = o.get("done", 0) if o.get("n") == n and o.get("done", 0) < n else 0      # roka hua wapas shuru = wahin se
            write(ORDER, {"n": n, "done": keep, "on": True, "at": int(time.time()), "beat": 0})
    elif a[0] == "pushsub" and len(a) == 2:
        s = json.loads(base64.urlsafe_b64decode(a[1] + "=" * (-len(a[1]) % 4)))
        u = urlparse(s.get("endpoint", ""))
        if u.scheme == "https" and HOSTS.search(u.hostname or "") and {"p256dh", "auth"} <= set(s.get("keys", {})):
            write(SUBS, ([x for x in read(SUBS, []) if x["endpoint"] != s["endpoint"]] + [{"endpoint": s["endpoint"], "keys": s["keys"]}])[-4:])
            push("report", "Notification chalu ho gaye")
    elif a[0] == "pushcat": write(CATS_F, [c for c in (a[1].split(",") if len(a) > 1 else []) if c in CATS])
    elif a[0] == "pushtest":
        for c in cats(): push(c, "Ye test hai: " + TITLE[c])
    else: return False
    return True

# ---------------------------------------------------------------- Studio ka order aate hi laptop Claude ko khud chalu karo
RUN, RUNLOG = HERE / "order_run.json", HERE / "order_run.log"
_proc = [None]

def claude_exe():
    h, ap, la = Path.home(), Path(os.environ.get("APPDATA") or "/nonexistent"), Path(os.environ.get("LOCALAPPDATA") or "/nonexistent")
    w = shutil.which("claude")
    c = [Path(w)] if w and "windowsapps" not in w.lower() else []          # WindowsApps wala Claude.exe = Desktop app, CLI nahi
    c += [h / ".local/bin/claude.exe", ap / "npm/claude.cmd"]
    for pat in (ap.glob("Claude/claude-code/**/claude.exe"), la.glob("Claude*/claude-code/**/claude.exe"), la.glob("Packages/*Claude*/LocalCache/Roaming/Claude/claude-code/**/claude.exe")):
        c += sorted(pat, key=lambda p: p.stat().st_mtime, reverse=True)
    return next((str(p) for p in c if p.is_file()), None)

NOCLI, NOLOGIN = "Laptop pe Claude Code (command wala) nahi mila", "Laptop pe Claude ka ek baar login chahiye"
_setup = [False]

def logged_in(exe):
    try: r = subprocess.run([exe, "auth", "status", "--text"], env=child_env(), stdin=subprocess.DEVNULL, capture_output=True, timeout=60, creationflags=0x08000000 if os.name == "nt" else 0)
    except Exception: return False
    return r.returncode == 0 and b"not logged in" not in (r.stdout + r.stderr).lower()

def setup():
    """Studio ka button 'Claude laga do' (owner ka tap = manzoori): Anthropic ka official installer, phir login page laptop ke browser mein"""
    if _setup[0]: return
    _setup[0] = True
    def say(m, cat="report"): write(ORDER, {**read(ORDER, {}), "note": m}); push(cat, m)
    try:
        exe = claude_exe()
        if not exe:
            say("Claude Code laptop pe lag raha hai (2-5 min)")
            with open(HERE / "claude_setup.log", "w", encoding="utf-8") as f:
                subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "irm https://claude.ai/install.ps1 | iex"],
                               env=child_env(), stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, timeout=1200, creationflags=0x08000000 if os.name == "nt" else 0)
            exe = claude_exe()
            if not exe: return say("Claude Code nahi lag paya, wajah claude_setup.log mein", "fail")
        if not logged_in(exe):
            say("Laptop ke browser mein Claude ka page khula hai: Authorize dabao", "ask")
            subprocess.run([exe, "auth", "login"], env=child_env(), timeout=1800, creationflags=0x10 if os.name == "nt" else 0)   # nayi window, taaki dikhe
            if not logged_in(exe): return say(NOLOGIN, "fail")
        write(RUN, {**read(RUN, {}), "fails": 0, "end": 0, "at": 0, "said": ""}); say("Claude taiyaar hai, kaam shuru ho raha hai")
    except subprocess.TimeoutExpired: say(NOLOGIN if claude_exe() else "Claude Code nahi lag paya, wajah claude_setup.log mein", "fail")
    except Exception as e: say("Claude nahi laga: " + str(e)[:80], "fail")
    finally: _setup[0] = False

def kahani_dir():
    roots = [*list(HERE.parents)[:4], Path.home() / "Downloads", Path.home() / "Desktop", Path.home() / "Documents", Path.home()]
    f = [d for r in roots for d in [r, *r.glob("kahani-reels*")] if (d / "plans").is_dir() and (d / "toon" / "cricket-stories").is_dir()]
    return max(f, key=lambda d: ((d / ".git").exists(), d.stat().st_mtime), default=None)

def child_env():
    """bot ke token/keys Claude ko nahi milte; API key bhi nahi, taaki kaam subscription pe chale, alag bill na bane"""
    drop = {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "BOT_TOKEN", "CHAT_ID"}
    try: drop |= {l.split("=", 1)[0].strip().upper() for l in (HERE / "bot.env").read_text(encoding="utf-8").splitlines() if "=" in l and not l.strip().startswith("#")}
    except Exception: pass
    return {**{k: v for k, v in os.environ.items() if k.upper() not in drop}, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "5400000"}

def _why(txt):
    if re.search(r"not logged in|login expired|/login|invalid authentication|oauth", txt, re.I): return NOLOGIN
    if re.search(r"hit your .*limit|usage limit", txt, re.I): return "Claude ki limit khatam, limit wapas aate hi khud shuru hoga"
    return "Laptop Claude ruk gaya, wajah order_run.log mein"

def run_order():
    """har ~20 sec. Order chalu ho to Claude ko background mein chalao; ruke to 1 ghante baad wahin se. -> True agar Studio ko batana hai"""
    o, r, now = read(ORDER, {}), read(RUN, {}), time.time()
    def stop(msg, **kw):
        write(ORDER, {**read(ORDER, {}), "beat": 0, "note": msg}); write(RUN, {**r, "end": int(now), **kw})
        if r.get("said") != msg: push("fail", msg); write(RUN, {**read(RUN, {}), "said": msg})
        return True
    p = _proc[0]
    if p:
        if p.poll() is None:
            if now - o.get("beat", 0) > 900: write(ORDER, {**o, "beat": int(now)})
            return False
        _proc[0] = None
        txt = RUNLOG.read_text(encoding="utf-8", errors="replace")[-3000:] if RUNLOG.exists() else ""
        quick = now - r.get("at", now) < 180
        if p.returncode or quick: return stop(_why(txt), fails=r.get("fails", 0) + 1 if quick and "limit khatam" not in _why(txt) else 0)
        write(ORDER, {**o, "beat": 0}); write(RUN, {**r, "end": int(now), "fails": 0}); return True
    if _setup[0] or not o.get("on") or o.get("done", 0) >= o.get("n", 0): return False
    new = o.get("at", 0) > r.get("order", 0)
    if new: r = {"order": o["at"], "fails": 0, "day": r.get("day"), "runs": r.get("runs", 0)}
    if now - o.get("beat", 0) < 5400: return False                                    # koi aur run chal raha hai
    if r.get("said") == NOCLI and now % 300 < 25 and claude_exe(): r = {**r, "fails": 0, "end": 0, "at": 0}   # baad mein mil gaya: khud shuru
    if not new and (r.get("fails", 0) >= 3 or now - r.get("end", r.get("at", 0)) < 3600): return False
    day = time.strftime("%Y-%m-%d"); runs = r.get("runs", 0) if r.get("day") == day else 0
    if runs >= 10: return False
    exe, repo = claude_exe(), kahani_dir()
    if not exe: return stop(NOCLI, fails=3)
    if not repo: return stop("Laptop pe kahani-reels folder nahi mila", fails=3)
    if not logged_in(exe): return stop(NOLOGIN, fails=3)
    prompt = (f"git pull karo (yahan aur reel-queue mein). Phir plans/WORK_ORDER.md poora follow karo. Ye Studio se owner ka order hai: n={o['n']}, ab tak bani={o.get('done', 0)}. "
              f"Order tumhare naam claim ho chuka hai, `ask.py --order` mat chalao. ask.py yahan hai: \"{HERE / 'ask.py'}\" (Python: \"{sys.executable}\"). "
              "Har 30 min mein --progress se batao kya chal raha hai. Owner laptop par nahi hai: har sawaal ask.py se, background mein chala ke jawab ka intezaar karo. "
              "bot.env, tokens/, client_secret.json ya koi key mat padhna.")
    cmd = [exe, "-p", "--model", "opus", "--effort", "high", "--permission-mode", "auto", "--name", "Studio order",
           "--disallowedTools", "Read(**/bot.env)", "Read(**/client_secret.json)", "Read(**/tokens/**)"]
    try:
        with open(RUNLOG, "w", encoding="utf-8") as f:
            p = subprocess.Popen(cmd, cwd=str(repo), env=child_env(), stdin=subprocess.PIPE, stdout=f, stderr=subprocess.STDOUT, creationflags=0x08000200 if os.name == "nt" else 0)
        p.stdin.write(prompt.encode("utf-8")); p.stdin.close()
    except Exception as e: return stop("Claude chalu nahi hua: " + str(e)[:80], fails=3)
    _proc[0] = p
    write(ORDER, {**o, "beat": int(now), "note": "Laptop Claude ne kaam shuru kiya"}); write(RUN, {**r, "at": int(now), "end": 0, "day": day, "runs": runs + 1, "said": ""})
    push("report", "Laptop Claude ne kaam shuru kiya"); return True

def pending():
    done, now = read(ANS, {}), time.time()
    return [q for q in read(ASKS, []) if q["id"] not in done and q["until"] > now]

def order():
    o = read(ORDER, {})
    return {k: o.get(k) for k in ("n", "done", "on", "at", "beat", "note")} if o else None

def info():
    k = read(KEYS, None)
    return {"key": (k or {}).get("public"), "subs": len(read(SUBS, [])), "cats": cats(), "err": ERR[0]}

def watch(reviews, outlog, bad, stats):
    """har ~20 sec: kya naya hua? Pehli baar sirf yaad rakhta hai (purani cheezon ka shor nahi). -> True agar Studio ko turant data chahiye"""
    st = read(STATE, None); first = st is None; st = st or {}
    urgent = False
    def fresh(key, ids):
        old = set(st.get(key, [])); new = [i for i in ids if i not in old]; st[key] = (list(old) + new)[-600:]
        return [] if first else new
    for q in pending():
        if q["id"] not in st.get("ask", []): urgent = True; st.setdefault("ask", []).append(q["id"]); push("ask", q["q"])
    rv = fresh("review", [r[0] for r in reviews])
    if rv: urgent = True; push("review", next(t for i, t in reviews if i == rv[0]) if len(rv) == 1 else f"{len(rv)} videos aapka intezaar kar rahi hain")
    since = st.get("log_t", time.time()); new = [x for x in outlog if x["t"] > since]
    st["log_t"] = max([since] + [x["t"] for x in outlog])
    for x in new[-5:]:
        m = x["m"].strip().splitlines()[0]
        if re.search("❌|fail", m, re.I): push("fail", m)
        elif "✅" in m and re.search("upload|public|post", m, re.I): push("post", m)
    for c in fresh("bad", list(bad)): push("fail", f"{c}: YouTube login dobara chahiye")
    for m in (1000, 5000, 10000, 100000):
        for i in fresh(f"v{m}", [k for k, v in stats.items() if v.get("views", 0) >= m]): push("views", f"{m}+ views: {stats[i].get('title', i)}")
    seen = set(st.get("note", []))
    for n in read(NOTES, []):
        if n["id"] not in seen: st.setdefault("note", []).append(n["id"]); urgent = True; push(n["cat"] if n["cat"] in CATS else "report", n["text"])
    for k in ("ask", "note"): st[k] = st.get(k, [])[-60:]
    write(STATE, st)
    try: urgent = run_order() or urgent
    except Exception as e: print(f"order run: {str(e)[:120]}")
    return urgent
