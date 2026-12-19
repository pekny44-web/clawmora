# 9. 12.: mouth track vs phoneme times: python3 scripts/mouth_eval.py vo.wav vo.json (from scripts/vo_tts_espeak.py)
import sys, json, numpy as np
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__file__), '..'))
from engine import render as R
from engine.kit import FPS
wav, evj = sys.argv[1], sys.argv[2]
from engine.timing import load_audio
x = load_audio(wav, 16000); dur = len(x) / 16000
class TL:
    story = {}; total_frames = int(dur * FPS) + 1
    def voice_segments(self): return [(0.0, dur, 0.0)]
env = R.Env(TL(), wav, None); tr = env.track
ev = [e for e in json.load(open(evj))["events"] if e[0] == "ph"]
V = set("aeiouAEIOUV0@3")
def kind(p):
    q = p.strip("',:#2")
    if q in ("", "_"): return "pause"
    if q[0] in "mbp" and q[:1] != "": return "lab"
    if any(ch in V for ch in q): return "vow"
    return "cons"
gt = []
for f in range(len(tr)):
    tms = f / FPS * 1000; cur = "pause"
    for e in ev:
        if e[1] <= tms: cur = kind(e[2])
    gt.append(cur)
def score(lead):
    ok = {"lab": [0, 0], "vow": [0, 0], "pause": [0, 0]}
    for f, g in enumerate(gt):
        if g not in ok: continue
        m = tr[f + lead] if 0 <= f + lead < len(tr) else "closed"
        good = (m == "closed") if g in ("lab", "pause") else (m != "closed")
        ok[g][0] += good; ok[g][1] += 1
    return {k: round(a / max(1, b), 2) for k, (a, b) in ok.items()}
def seg_hits(lead):
    segs = []; f = 0
    while f < len(gt):
        if gt[f] == "lab":
            g = f
            while g < len(gt) and gt[g] == "lab": g += 1
            segs.append((f, g)); f = g
        else: f += 1
    hit = sum(any(0 <= k + lead < len(tr) and tr[k + lead] == "closed" for k in range(a - 1, b + 2)) for a, b in segs)
    return f"{hit}/{len(segs)}"
for L in (-1, 0, 1): print(L, score(L), "MBP hit", seg_hits(L))
