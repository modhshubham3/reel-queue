#!/usr/bin/env python3
"""Make the NEXT k videos of each channel in one week public RIGHT NOW (earliest publish_at first).
  python yt_go_public.py ..\\week12\\queue.csv 1      -> per channel: 1 video goes public now
A row already uploaded as scheduled (private) is switched to public (no re-upload, yt_make_public.py);
a row not uploaded yet is uploaded straight as public (yt_publish.py --now). Already-public rows are skipped.
"""
import csv, json, subprocess, sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
HERE = Path(__file__).resolve().parent

def main():
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    q = Path(sys.argv[1]); k = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1
    rows = sorted(csv.DictReader(open(q, encoding="utf-8-sig")), key=lambda r: r["publish_at"].strip())
    done = json.loads((HERE / "uploaded.json").read_text(encoding="utf-8-sig")) if (HERE / "uploaded.json").exists() else {}
    import yt_publish as y
    pub_cache = {}
    def is_public(r):
        vid = done.get(r["id"].strip())
        if not vid: return False
        if vid not in pub_cache:
            try: pub_cache[vid] = y.service(r["channel"].strip()).videos().list(part="status", id=vid).execute()["items"][0]["status"]["privacyStatus"] == "public"
            except Exception: pub_cache[vid] = False
        return pub_cache[vid]
    print(f"TOTAL {3 * k}", flush=True)   # progress bar: up to k per channel
    for ch in ("interview", "kahani", "gta", "cricket"):
        picked = []
        for r in rows:
            if r["channel"].strip() != ch or len(picked) >= k: continue
            if done.get(r["id"].strip()) and is_public(r): continue
            picked.append(r)
        if not picked: print(f"skip   [{ch}] is week mein public karne ko kuch nahi bacha"); continue
        for r in picked:
            rid = r["id"].strip()
            if done.get(rid): cmd = ["yt_make_public.py", str(q), "--only", rid]
            else: cmd = ["yt_publish.py", str(q), "--only", rid, "--now"]
            p = subprocess.run([sys.executable, "-u"] + cmd, cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
            for line in (p.stdout + p.stderr).splitlines():
                if line.strip() and not line.startswith("finished"): print(line)
            done = json.loads((HERE / "uploaded.json").read_text(encoding="utf-8-sig")) if (HERE / "uploaded.json").exists() else {}
    print("finished")

if __name__ == "__main__": main()
