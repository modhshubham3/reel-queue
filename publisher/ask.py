"""Laptop Claude -> Studio: sawaal poochho (phone pe jawab) ya notification bhejo. Sab is laptop ki files mein, GitHub pe kuch nahi.
  python ask.py "Task mein rok jod doon?" "Haan" "Nahi" [--wait 45]   -> jawab print, ya NO_ANSWER
  python ask.py --note report "Aaj ki video ban gayi"                  -> sirf notification
"""
import json, secrets, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
ASKS, ANS, NOTES = HERE / "asks.json", HERE / "ask_answers.json", HERE / "notes.json"

def read(p, d):
    try: return json.loads(p.read_text(encoding="utf-8"))
    except Exception: return d
def write(p, v):
    t = p.with_suffix(".tmp"); t.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8"); t.replace(p)

def main(a):
    wait = 45
    if "--wait" in a: i = a.index("--wait"); wait = float(a[i + 1]); del a[i:i + 2]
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
