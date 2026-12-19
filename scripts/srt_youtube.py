"""srt_youtube: sentence-level YouTube subtitles (17 Dec 2026, tempelhof78 packaging).

    PYTHONHASHSEED=0 python3 scripts/srt_youtube.py <P> [out.srt]   (default P/out/<slug>_youtube.srt)

`engine srt` / `final` write word chunks (2-6 words, burned-caption style). This writes one cue per sentence on the
same output clock, max 2 lines x 42 chars; a longer or >7 s sentence is split at a comma or the middle.
Check: the cue text joined must equal script.txt (printed as text==script).
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.render import setup, _G
P = os.path.abspath(sys.argv[1]); out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(P, "out", os.path.basename(P) + "_youtube.srt")
os.makedirs(os.path.dirname(out), exist_ok=True)
setup(P); tl = _G["tl"]
MAXL = 42
def ts(s): s = max(0, s); return f"{int(s//3600):02d}:{int(s%3600//60):02d}:{int(s%60):02d},{int(round(s*1000))%1000:03d}"
def lines(ws):
    txt = " ".join(ws)
    if len(txt) <= MAXL: return [txt]
    best = None
    for i in range(1, len(ws)):
        a, b = " ".join(ws[:i]), " ".join(ws[i:])
        if len(a) > MAXL or len(b) > MAXL: continue
        score = abs(len(a)-len(b)) - (12 if re.search(r"[,;:]$", ws[i-1]) else 0)
        if best is None or score < best[0]: best = (score, [a, b])
    return best[1] if best else None
cues = []
for si in sorted(tl.S):
    ws = [(w["w"], tl.out(w["t"])) for w in tl.S[si]["words"]]
    end = tl.out(tl.S[si]["end"])
    def emit(seg, e):
        L = lines([w for w, _ in seg])
        if L is None or (e - seg[0][1] > 7 and len(seg) > 6):  # split at best comma / middle
            k = max(range(1, len(seg)), key=lambda i: (bool(re.search(r"[,;:]$", seg[i-1][0])), -abs(i - len(seg)/2)))
            emit(seg[:k], seg[k][1]); emit(seg[k:], e); return
        cues.append([seg[0][1], e, L])
    emit(ws, end)
for i, c in enumerate(cues):
    c[1] = c[1] + .3
    if i + 1 < len(cues): c[1] = min(c[1], cues[i+1][0] - .04)
    if c[1] - c[0] < 1.0 and (i + 1 >= len(cues) or cues[i+1][0] - c[0] >= 1.0): c[1] = max(c[1], c[0] + 1.0)
with open(out, "w", encoding="utf-8") as fh:
    for n, (a, b, L) in enumerate(cues, 1): fh.write(f"{n}\n{ts(a)} --> {ts(b)}\n" + "\n".join(L) + "\n\n")
txt = lambda x: re.sub(r"\s+", " ", x).strip()
print(len(cues), "cues ->", out, "| text==script:", txt(" ".join(" ".join(c[2]) for c in cues)) == txt(open(os.path.join(P, "script.txt"), encoding="utf-8").read()))
