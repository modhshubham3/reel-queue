"""Studio ke phone notifications (standard Web Push, free). Keys aur subscription sirf is laptop pe (vapid.json, push_subs.json)."""
import base64, json, os, re, secrets, subprocess, sys, time
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse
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
        elif a[1] == "open": run_order(force=True)
        elif a[1] == "start" and len(a) == 3 and not (o.get("on") and o.get("done", 0) < o.get("n", 0) and time.time() - o.get("beat", 0) < 5400):   # chalte kaam pe dobara tap = kuch nahi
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

# ---------------------------------------------------------------- Studio ka order -> Claude Desktop ki chat mein prompt
RUN, LISTEN = HERE / "order_run.json", HERE / "order_listen.json"

def kahani_dir():
    """laptop ki copy purani ZIP bhi ho sakti hai (plans/ ke bina), isliye sirf naam se. Na mile to chat bina folder ke khulegi."""
    h = Path.home(); f = []
    for r in [*list(HERE.parents)[:4], *[b / d for b in (h, h / "OneDrive") for d in ("Downloads", "Desktop", "Documents", ".")]]:
        try: f += [d for d in [r, *r.glob("kahani-reels*")] if d.name.startswith("kahani-reels") and d.is_dir()]
        except OSError: pass
    return max(f, key=lambda d: ("ccr" in d.name, (d / ".git").exists(), d.stat().st_mtime), default=None)

def open_chat():
    """claude://code/new = Claude Desktop ka official link: nayi chat, prompt likha hua. Bhejna (Enter) insaan ka kaam hai."""
    repo = kahani_dir()
    q = (f"Studio se owner ka order aaya hai. Pehle kahani-reels aur reel-queue ki wo git copy jisse tum push karte ho (branch ccr-cb619668-8pcm8x) git pull karo; "
         f"ye folder purani ZIP ho sakta hai. Phir us copy ke plans/LAPTOP_LOOP.md ka step 0b follow karo. ask.py yahan hai: {HERE / 'ask.py'} (Python: {sys.executable})")
    try: os.startfile("claude://code/new?" + urlencode({"q": q, **({"folder": str(repo)} if repo else {})}, quote_via=quote))
    except Exception as e: return "Claude Desktop nahi khula: " + str(e)[:80]
    return ""

_tried_at = [None]

def run_order(force=False):
    """har ~20 sec. Order pada ho aur koi chat use na utha rahi ho to ek baar chat kholo. -> True agar Studio ko batana hai"""
    o, r, now = read(ORDER, {}), read(RUN, {}), time.time()
    if not o.get("on") or o.get("done", 0) >= o.get("n", 0): return False
    if now - o.get("beat", 0) < 5400: return False                          # kaam chal raha hai
    if now - read(LISTEN, {}).get("at", 0) < 60: return False               # khuli chat sun rahi hai, wahi utha legi
    if (r.get("chat") == o.get("at") and r.get("ok") or _tried_at[0] == o.get("at")) and not force:
        if o.get("beat") and r.get("told") != o["beat"]:                    # beech mein ruk gaya: ek baar batao
            write(RUN, {**r, "told": o["beat"]}); write(ORDER, {**o, "note": "Kaam ruka hua hai"}); push("fail", "Laptop ka kaam ruka hua hai: Studio, Team, 'Chat kholo'"); return True
        return False
    _tried_at[0] = o.get("at"); err = open_chat(); msg = err or "Laptop pe Claude ki chat khul gayi, prompt likha hai: Enter dabao"
    write(RUN, {"chat": o.get("at"), "ok": not err, "told": o.get("beat")}); write(ORDER, {**o, "note": msg}); push("fail" if err else "ask", msg); return True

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
