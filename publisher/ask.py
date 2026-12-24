"""Laptop Claude -> Studio: sawaal poochho (phone pe jawab) ya notification bhejo. Sab is laptop ki files mein, GitHub pe kuch nahi.
  python ask.py "Task mein rok jod doon?" "Haan" "Nahi" [--wait 45]   -> jawab print, ya NO_ANSWER
  python ask.py --listen                       -> Studio ka naya order aane tak rukta hai (110 min), phir order JSON ya AGAIN
  python ask.py --note report "Aaj ki video ban gayi"                  -> sirf notification
"""
import json, secrets, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
ASKS, ANS, NOTES = HERE / "asks.json", HERE / "ask_answers.json", HERE / "notes.json"
ORDER = HERE / "order.json"   # Studio "Kaam bhejo": {"n": 50, "done": 0, "on": true, "beat": ts}

def read(p, d):
    try: return json.loads(p.read_text(encoding="utf-8"))
    except Exception: return d
def write(p, v):
    t = p.with_suffix(".tmp"); t.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8"); t.replace(p)

def main(a):
    wait = 45
    if "--wait" in a: i = a.index("--wait"); wait = float(a[i + 1]); del a[i:i + 2]
    if a[:1] == ["--order"]:                       # kaam hai? NONE / BUSY (doosra run chal raha) / JSON
        o = read(ORDER, {})
        if not o.get("on") or o.get("done", 0) >= o.get("n", 0): print("NONE")
        elif time.time() - o.get("beat", 0) < 90 * 60: print("BUSY")
        else: write(ORDER, {**o, "beat": int(time.time()), "note": "Laptop Claude ne kaam shuru kiya"}); print(json.dumps(o))
        return
    if a[:1] == ["--listen"]:                      # chat isse background mein chalaye: order aate hi chat jaag jaati hai, intezaar mein usage nahi
        end = time.time() + 110 * 60
        while time.time() < end:
            o = read(ORDER, {})
            if o.get("on") and o.get("done", 0) < o.get("n", 0) and time.time() - o.get("beat", 0) >= 90 * 60:
                write(ORDER, {**o, "beat": int(time.time()), "note": "Laptop Claude ne kaam shuru kiya"}); print(json.dumps(o)); return
            write(HERE / "order_listen.json", {"at": int(time.time())}); time.sleep(10)
        print("AGAIN"); return
    if a[:1] == ["--progress"] and len(a) >= 2:    # har video (ya har candidate ki jaanch) ke baad: kul kitni ban gayi
        o = {**read(ORDER, {}), "done": int(a[1]), "beat": int(time.time()), "note": (a[2] if len(a) > 2 else "")[:120]}
        write(ORDER, o); print("STOP" if not o.get("on") else "ok"); return
    if a[:1] == ["--release"]:                     # run khatam/ruk raha: agla run turant utha sake
        write(ORDER, {**read(ORDER, {}), "beat": 0}); print("ok"); return
    if a[:1] == ["--note"] and len(a) >= 3:
        write(NOTES, (read(NOTES, []) + [{"id": secrets.token_hex(4), "cat": a[1], "text": a[2][:200], "at": int(time.time())}])[-30:]); print("ok"); return
    if len(a) < 3: print(__doc__); sys.exit(2)
    q = {"id": secrets.token_hex(4), "q": a[0][:400], "opts": [o[:60] for o in a[1:5]], "at": int(time.time()), "until": int(time.time() + wait * 60)}
    write(ASKS, (read(ASKS, []) + [q])[-10:])
    while time.time() < q["until"]:
        r = read(ANS, {}).get(q["id"])
        if r is not None: print(q["opts"][r]); return
        time.sleep(5)
    print("NO_ANSWER")

if __name__ == "__main__": main(sys.argv[1:])
