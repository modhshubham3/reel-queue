#!/usr/bin/env python3
"""The automatic analysis, in plain Hinglish: what ran, what did not, how many views, what to do next. NO model, NO tokens: arithmetic on
yt_stats.json (real YouTube numbers, yt_stats.py) + yt_history.jsonl (what changed since the last runs) + ig_stats.json (Instagram numbers you type
with /igset, until the Instagram API is connected). Writes yt_report.txt and prints it.   python yt_report.py"""
import json, time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABEL = {"interview": "Interview", "kahani": "Kahani", "gta": "GTA", "cricket": "Cricket"}
MIN_AGE_DAYS = 3        # a video younger than this has not had its chance yet: left out of every average

def jload(p):
    try: return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception: return {}

def history():
    p = HERE / "yt_history.jsonl"
    if not p.exists(): return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try: out.append(json.loads(line))
        except Exception: pass
    return out

def before(hist, ts, secs):
    """the newest snapshot taken at least `secs` before ts (None if the history is not that long yet)"""
    ok = [h for h in hist if h["ts"] <= ts - secs]
    return ok[-1] if ok else None

def age_days(v, now):
    try: return (now - datetime.fromisoformat(v["published"].replace("Z", "")).replace(tzinfo=timezone.utc)).total_seconds() / 86400
    except Exception: return 0

def delta(now_v, old_v, sign=True): return "—" if old_v is None else (f"{now_v - old_v:+d}" if sign else str(now_v - old_v))
def avg(xs): return round(sum(xs) / len(xs), 1) if xs else 0
def short(t, n=34): t = (t or "").split("#")[0].strip(); return t if len(t) <= n else t[:n - 1] + "…"

def build():
    st = jload(HERE / "yt_stats.json")
    if not st.get("videos"): return "📈 Report: abhi YouTube ke numbers nahi aaye. Bot mein /stats bhejo (channel ka sign-in taaza hona chahiye: python yt_auth.py <channel>)."
    ts = st["ts"]; now = datetime.fromtimestamp(ts, timezone.utc); hist = history(); h1 = before(hist, ts, 20 * 3600); h7 = before(hist, ts, 6.5 * 86400)
    vids = list(st["videos"].values()); out = [f"📈 REPORT {st.get('at', '')} (YouTube ke asli numbers)"]
    for ch in ("interview", "kahani", "gta", "cricket"):
        mine = [v for v in vids if v.get("ch") == ch]; pub = [v for v in mine if v["privacy"] == "public"]
        if not mine: continue
        cs = (st.get("channel_stats") or {}).get(ch, {}); a1 = ((h1 or {}).get("ch") or {}).get(ch); a7 = ((h7 or {}).get("ch") or {}).get(ch)
        aged = [v for v in pub if age_days(v, now) >= MIN_AGE_DAYS]; low = [v for v in aged if v["views"] <= 2]
        line = f"\n{LABEL[ch]}: {len(pub)} public"
        if cs: line += f" · subs {cs['subs']} (24h {delta(cs['subs'], a1 and a1['subs'])}, 7d {delta(cs['subs'], a7 and a7['subs'])}) · views {cs['views']} (24h {delta(cs['views'], a1 and a1['views'])}, 7d {delta(cs['views'], a7 and a7['views'])})"
        out.append(line)
        if aged: out.append(f"  avg {avg([v['views'] for v in aged])}/video · {round(100 * len(low) / len(aged))}% videos par 0-2 views (sirf {MIN_AGE_DAYS}+ din purane {len(aged)} video)")
        top = sorted(aged, key=lambda v: -v["views"])[:2]
        for v in top: out.append(f"  ⭐ {v['views']} views · {short(v['title'])} (W{v['week'].replace('week', '')}, {v['secs']}s)")
        if len(mine) > len(pub): out.append(f"  ({len(mine) - len(pub)} video abhi private/schedule mein)")
    allaged = [v for v in vids if v["privacy"] == "public" and age_days(v, now) >= MIN_AGE_DAYS]
    if allaged:
        fm = {"≤60s": [v for v in allaged if 0 < v["secs"] <= 60], "61-180s": [v for v in allaged if 60 < v["secs"] <= 180], ">180s (lamba)": [v for v in allaged if v["secs"] > 180]}
        out.append("\nFormat (avg views, kitne video): " + " | ".join(f"{k}: {avg([v['views'] for v in g])} ({len(g)})" for k, g in fm.items() if g))
        wk = {}
        for v in allaged: wk.setdefault(int(v["week"].replace("week", "") or 0), []).append(v["views"])
        out.append("Week-wise avg: " + " | ".join(f"W{w}: {avg(x)} ({len(x)})" for w, x in sorted(wk.items()) if len(x) >= 3))
    hv = jload(HERE / "hook_variants.json").get("ids", [])     # Test A: videos whose first 3 seconds were rewritten (cold-open hook)
    if hv:
        rows = []
        for rid in hv:
            v = st["videos"].get(rid)
            if not v: rows.append(f"{rid}: abhi upload nahi"); continue
            base = avg([w["views"] for w in allaged if w.get("ch") == v.get("ch") and w["id"] not in hv]) if allaged else 0
            rows.append(f"{rid} ({LABEL.get(v.get('ch'), '')}): {v['views']} views" + ("" if age_days(v, now) >= MIN_AGE_DAYS else f" (abhi {int(age_days(v, now))} din ka, {MIN_AGE_DAYS} din tak ruko)") + f" vs lane avg {base}")
        out.append("\n🧪 Hook test (naye pehle 3 second): " + " | ".join(rows))
    ig = jload(HERE / "ig_stats.json")
    if ig: out.append("\nInstagram (haath se bhare, " + "; ".join(f"{LABEL.get(c, c)}: {d.get('followers', '?')} followers, {d.get('views30', '?')} views/30din ({d.get('at', '')})" for c, d in ig.items()) + ")")
    # --- the verdict: rules only, each one says the number it is based on
    tips = []
    if allaged:
        best = max((k for k, g in fm.items() if len(g) >= 5), key=lambda k: avg([v["views"] for v in fm[k]]), default=None)
        worst_lane = min(((c, avg([v["views"] for v in allaged if v.get("ch") == c])) for c in LABEL if any(v.get("ch") == c for v in allaged)), key=lambda x: x[1], default=None)
        low_share = round(100 * len([v for v in allaged if v["views"] <= 2]) / len(allaged))
        if best: tips.append(f"Sabse achha format abhi: {best} (avg {avg([v['views'] for v in fm[best]])}). Naye video isi lambai ke banao.")
        if low_share >= 50: tips.append(f"{low_share}% video par 0-2 views: kahani nahi, pehle 2 second (hook) ya title badlo. YouTube Studio mein 'Viewed vs swiped away' dekho.")
        if worst_lane and worst_lane[1] < 10: tips.append(f"{LABEL[worst_lane[0]]} lane kamzor (avg {worst_lane[1]}): uske upload roz 1 par laao, aur naam wali famous cheez title mein pehle likho.")
        top1 = max(allaged, key=lambda v: v["views"])
        tips.append(f"Sabse achha video: '{short(top1['title'], 40)}' ({top1['views']} views, {LABEL.get(top1.get('ch'), '')}). Wahi andaaz doharao.")
        if h7 and all(((st.get('channel_stats') or {}).get(c, {}).get("subs", 0) - ((h7.get("ch") or {}).get(c, {}).get("subs", 0))) <= 0 for c in LABEL): tips.append("7 din mein ek bhi naya subscriber nahi: end mein sirf 'Follow' kaafi nahi, ek wajah do (Part 2 kal, ya agla sawaal).")
    if tips: out.append("\n👉 KYA KARO\n" + "\n".join(f"• {t}" for t in tips[:4]))
    if not h7: out.append("\n(7 din ka comparison abhi nahi: history jama ho rahi hai, har 3 ghante mein ek nishaan.)")
    text = "\n".join(out); (HERE / "yt_report.txt").write_text(text, encoding="utf-8"); return text

if __name__ == "__main__":
    import sys
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    print(build())
