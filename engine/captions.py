"""Word-by-word captions burned into the picture (the spoken word is highlighted) and an .srt file for YouTube.
Story: "captions": true (style: "captions_style": {"size": 60, "color": "#FFFFFF", "hi": "#FFD21F", "y": 985}).
Chunks: up to 6 words / 2.8 s, split at punctuation, never across sentences. Hidden on chapter cards and polaroids."""
import os, re
import skia
from .kit import *


def chunks(tl, max_words=6, max_dur=2.8):
    """[(start, end, [(word, t_word), ...])] on the output clock."""
    if getattr(tl, "_caps", None) is not None: return tl._caps
    out = []
    for si in sorted(tl.S):
        ws = [(w["w"], tl.out(w["t"])) for w in tl.S[si]["words"]]; send = tl.out(tl.S[si]["end"]); cur = []
        for k, (w, t) in enumerate(ws):
            cur.append((w, t))
            brk = len(cur) >= max_words or re.search(r"[,;:.!?…]$", w) or (cur and t - cur[0][1] > max_dur)
            if brk or k == len(ws) - 1:
                out.append([cur[0][1], None, cur]); cur = []
        out[-1][1] = send + .25 if out else None
    for i, c in enumerate(out):  # a chunk stays until the next one starts (max +0.6 s after its last word)
        if c[1] is None: c[1] = min(out[i + 1][0], c[2][-1][1] + .6 + .4 * len(c[2][-1][0]) / 6) if i + 1 < len(out) else c[2][-1][1] + 1
        else: c[1] = min(c[1], out[i + 1][0]) if i + 1 < len(out) else c[1]
    tl._caps = [tuple(c) for c in out]; return tl._caps


def draw(c, tl, t, style=None):
    st = dict(size=60, color='#FFFFFF', hi='#FFD21F', y=985, max_w=1560); st.update(style or {})
    cur = None
    for (a, b, ws) in chunks(tl):
        if a - .05 <= t < b: cur = ws; break
    if not cur: return
    f = skia.Font(KALAM, st["size"]); sp_ = f.measureText(" ")
    words = [w for w, _ in cur]; widths = [f.measureText(w) for w in words]; total = sum(widths) + sp_ * (len(words) - 1)
    k = min(1.0, st["max_w"] / max(total, 1)); c.save(); c.translate(W / 2, st["y"]); c.scale(k, k)
    x = -total / 2; now = max([i for i, (_, tw) in enumerate(cur) if tw <= t + .02], default=-1)
    pad = st["size"] * .32; c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-total / 2 - pad, -st["size"] * .95, total / 2 + pad, st["size"] * .38), 18, 18), fp((10, 10, 18), 120))
    for i, (w, wd) in enumerate(zip(words, widths)):
        col_ = st["hi"] if i == now else st["color"]; y = -4 if i == now else 0
        c.drawString(w, x, y, f, ink(st["size"] * .16, INK)); c.drawString(w, x, y, f, fp(col_)); x += wd + sp_
    c.restore()


def srt(tl, path):
    def ts(s): s = max(0, s); return f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(s * 1000) % 1000:03d}"
    with open(path, "w", encoding="utf-8") as fh:
        for n, (a, b, ws) in enumerate(chunks(tl), 1): fh.write(f"{n}\n{ts(a)} --> {ts(b)}\n{' '.join(w for w, _ in ws)}\n\n")
    print("subtitles ->", path); return path
