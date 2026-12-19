"""5. 12. 2026 (ComradeYou v14, FILE mode): the system's paper world - a typed official sheet on a desk.
Explains rules, numbers and verdicts; never a map (maps are paper_map). Everything is cued to VO words.

"kind": "file_doc", "s": [a, b],
"doc": {
  "head_l": "FILE No. 56/114", "head_r": "SALGOTARJAN 1956",        small typed header (optional)
  "title": "ORDER ON USE OF FIREARMS", "title_at": word,             typed out
  "lines": [{"text": "1. Verbal warning", "at": word}, ...],         max 6; each typed out (~30 chars/s)
  "strikes": [{"line": 2, "at": word}],                              red pencil strike through a line (0.4 s)
  "verdict": {"text": "DENIED", "at": word, "x": 1280, "y": 760, "rot": -11, "color": "#A32D2D"}   rubber stamp
  "counter": {"to": 131, "from": 0, "at": word, "dur": 1.6, "label": "DEAD", "source": "official figure"}
  "picto": {"n": 10, "hl": 3, "at": word, "label": "3 IN 10"}       a row of figures, hl in the accent
  "clear_at": word                                                    page turn: all ink fades, empty paper stays
  "icons": [{"icon": "pistol", "at": word, "x": 420, "y": 0, "s": 1, "rot": -4}]   drawn objects fade in on the sheet (10. 12.)
}
Fonts (open licence, engine/fonts): Special Elite (Apache 2.0) = typewriter; Oswald (OFL) = numbers.
Sounds: tick per typed line, scribble per strike, thud per verdict, paper on clear."""
import os
import math
import numpy as np
import skia

from .kit import W, H, ease, ease_out, K, fp, ink
from . import shots as SH
from .shots import Shot, PADX, PADY
from .mapx import paper_image

FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
_TF = {}
INK = '#24221E'; RED = '#C1271B'; WARM = '#E9A23B'
CPS = 30.0  # typed characters per second


def tf(name):
    if name not in _TF:
        p = os.path.join(FD, name)
        _TF[name] = skia.Typeface.MakeFromFile(p) if os.path.exists(p) else skia.Typeface.MakeDefault()
    return _TF[name]


def typed(s, t, t0):
    n = int(max(0.0, t - t0) * CPS)
    return s[:n]


class FileDoc(Shot):
    kind = "file_doc"; vig = .5

    def __init__(self, *a):
        super().__init__(*a)
        self.setname = None; self.time = "day"; self.night = False; self.dark_ok = False
        d = self.doc = dict(self.spec.get("doc") or {})
        dur = self.t1 - self.t0
        self.tt = self.cue(d.get("title_at"), .02) if d.get("title") else None
        self.lines = []
        for i, L in enumerate((d.get("lines") or [])[:6]):
            L = L if isinstance(L, dict) else {"text": str(L)}
            t = self.cue(L.get("at"), .1 + .12 * i); self.lines.append(dict(text=str(L["text"]), t=t)); self.events.append(("tick", t))
        if self.tt is not None: self.events.append(("tick", self.tt))
        self.strikes = []
        for S in d.get("strikes") or []:
            i = int(S.get("line", 0))
            if 0 <= i < len(self.lines):
                t = self.cue(S.get("at"), .6); self.strikes.append(dict(line=i, t=t, seed=i * 7 + 3)); self.events.append(("scribble", t))
        v = d.get("verdict")
        self.verdict = dict(v, t=self.cue(v.get("at"), .8)) if v else None
        if self.verdict: self.events.append(("thud", self.verdict["t"]))
        c = d.get("counter")
        self.counter = dict(c, t=self.cue(c.get("at"), .3)) if c else None
        p = d.get("picto")
        self.picto = dict(p, t=self.cue(p.get("at"), .4)) if p else None
        self.icons = [dict(I, t=self.cue(I.get("at"), .5)) for I in (d.get("icons") or [])]  # 10. 12.: drawn objects on the sheet (rifle, pistol ...)
        self.clear = self.cue(d.get("clear_at"), 0) if d.get("clear_at") else None
        if self.clear: self.events.append(("paper", self.clear))

    def light_on(self): return False
    def extra_lights(self): return []

    def build_bg(self, c):
        self.info = {}
        c.drawRect(skia.Rect(-PADX, -PADY, W + PADX, H + PADY), fp('#4A3C30'))
        for k in range(-20, 40): c.drawLine(-PADX, k * 46 + (k % 3) * 7, W + PADX, k * 46 + 30 + (k % 5) * 6, ink(3, '#40332A', 90))
        c.save(); c.translate(960, 545); c.rotate(-1.2)
        sh = skia.Rect(-800, -490, 800, 490); c.drawRect(sh.makeOffset(14, 18), fp('#000000', 80, blur=20))
        img = paper_image(91, fold=False, stain=True); c.save(); c.clipRect(sh); c.drawImage(img, -W / 2 - PADX, -H / 2 - PADY); c.restore()
        c.drawRect(sh, ink(2, '#8A7C60', 160))
        for k in range(4): c.drawCircle(-760, -300 + k * 200, 14, fp('#3A2E24', 120))  # file punch holes
        c.restore()

    def alpha(self, t):
        if self.clear is None: return 1.0
        return 1.0 - ease(K(t, self.clear, .6))

    def world(self, c, t):
        self.draw_bg(c); d = self.doc; A = self.alpha(t)
        if A <= 0: return
        c.save(); c.translate(960, 545); c.rotate(-1.2)
        fh = skia.Font(tf("SpecialElite-Regular.ttf"), 36); ft = skia.Font(tf("SpecialElite-Regular.ttf"), 84)
        fl = skia.Font(tf("SpecialElite-Regular.ttf"), 76)
        a8 = lambda x: int(255 * A * x)
        if d.get("head_l"): c.drawString(str(d["head_l"]), -700, -420, fh, fp(INK, a8(.75)))
        if d.get("head_r"):
            s = str(d["head_r"]); c.drawString(s, 700 - fh.measureText(s), -420, fh, fp(INK, a8(.75)))
        y = -290 + max(0, 4 - len(self.lines)) * 50
        if self.tt is not None:
            s = typed(str(d["title"]).upper(), t, self.tt)
            c.drawString(s, -680, y, ft, fp(INK, a8(.95)))
            if len(s) == len(str(d["title"])): c.drawLine(-700, y + 30, 700, y + 30, ink(2.5, INK, a8(.7)))
            y += 160
        self.ly = []
        for L in self.lines:
            s = typed(L["text"], t, L["t"]); fl_ = fl
            if os.environ.get("RM_FILEFIT_OLD") != "1":  # 13. 12. (Hranice pilot rows 5, 73: a long line ran off the card's right edge):
                # the whole line's width decides its size (no change while it types), from 76 down to fit the card (x -640 .. 700)
                wl_ = fl.measureText(L["text"])
                if wl_ > 1340: fl_ = skia.Font(tf("SpecialElite-Regular.ttf"), 76 * 1340 / wl_)
            if s: c.drawString(s, -640, y, fl_, fp(INK, a8(.92)))
            self.ly.append((y, fl_.measureText(L["text"]))); y += 122
        for S in self.strikes:
            u = ease_out(K(t, S["t"], .4))
            if u <= 0: continue
            ly, w = self.ly[S["line"]]; self.pencil(c, -665, ly - 22, -620 + w + 30, ly - 28, u, S["seed"], A)
        if self.counter: self.draw_counter(c, t, A)
        if self.picto: self.draw_picto(c, t, A)
        for I in self.icons:  # 10. 12.: an icon fades in on its cue, like a photo clipped to the sheet
            u = ease_out(K(t, I["t"], .45))
            if u <= 0: continue
            from .props import ICONS as _IC
            f_ = _IC.get(I.get("icon"))
            if not f_: continue
            c.saveLayerAlpha(None, int(255 * A * u)); c.save(); c.translate(float(I.get("x", 420)), float(I.get("y", 0)) + (1 - u) * 12)
            c.rotate(float(I.get("rot", -4))); c.scale(float(I.get("s", 1.0)), float(I.get("s", 1.0))); f_(c, t, I); c.restore(); c.restore()
        if self.verdict: self.draw_stamp(c, t, A)
        c.restore()

    def pencil(self, c, x0, y0, x1, y1, u, seed, A):
        rng = np.random.default_rng(seed); n = 24; xe = x0 + (x1 - x0) * u
        for k, (w, a) in enumerate(((11, 245), (5, 200))):
            p = skia.Path(); p.moveTo(x0, y0 + k * 2)
            for i in range(1, n + 1):
                f = i / n; x = x0 + (xe - x0) * f
                p.lineTo(x, y0 + (y1 - y0) * f * u + math.sin(f * 9 + seed) * 2.2 + rng.uniform(-1.4, 1.4) + k * 2)
            pt = ink(w, RED, int(a * A)); pt.setStrokeCap(skia.Paint.kRound_Cap); c.drawPath(p, pt)

    def draw_stamp(self, c, t, A):
        v = self.verdict; u = K(t, v["t"], .14)
        if u <= 0: return
        sc = 1.0 + (1 - ease_out(u)) * .7; col = v.get("color", '#8E1B16')
        f = skia.Font(tf("SpecialElite-Regular.ttf"), v.get("size", 120)); s = str(v["text"]).upper(); w = f.measureText(s)
        c.save(); c.translate(v.get("x", 1330) - 960, v.get("y", 900) - 545); c.rotate(v.get("rot", -11)); c.scale(sc, sc)
        a = int(250 * A * min(1, u * 1.6))
        r = skia.Rect(-w / 2 - 34, -82, w / 2 + 34, 34)
        r = skia.Rect(-w / 2 - 40, -100, w / 2 + 40, 40); c.drawRect(r, ink(9, col, a)); c.drawRect(r.makeInset(16, 16), ink(4, col, a))
        c.drawString(s, -w / 2, 4, f, fp(col, a))
        rng = np.random.default_rng(5)  # worn ink: paper-coloured specks
        for _ in range(60):
            c.drawCircle(rng.uniform(r.left(), r.right()), rng.uniform(r.top(), r.bottom()), rng.uniform(1, 3), fp('#E4D8BC', int(120 * A)))
        c.restore()

    def draw_counter(self, c, t, A):
        k = self.counter; u = ease_out(K(t, k["t"], float(k.get("dur", 1.6))))
        if K(t, k["t"], .01) <= 0: return
        v = k.get("from", 0) + (k["to"] - k.get("from", 0)) * u
        s = f"{int(round(v)):,}".replace(",", " ")
        fn = skia.Font(tf("Oswald-var.ttf"), 210); fs = skia.Font(tf("SpecialElite-Regular.ttf"), 30); fl = skia.Font(tf("SpecialElite-Regular.ttf"), 50)
        x = k.get("x", 330); y = k.get("y", 120)
        w = fn.measureText(s); c.drawString(s, x - w / 2, y, fn, fp(k.get("color", INK), int(245 * A)))
        if k.get("label"):
            L = str(k["label"]).upper(); c.drawString(L, x - fl.measureText(L) / 2, y + 70, fl, fp(INK, int(230 * A)))
        if k.get("source") and u > .9:
            L = str(k["source"]); c.drawString(L, x - fs.measureText(L) / 2, y + 118, fs, fp(INK, int(150 * A)))

    def draw_picto(self, c, t, A):
        p = self.picto; n = int(p.get("n", 10)); hl = int(p.get("hl", 0)); y = p.get("y", 330); gap = min(130, 1300 / n); x0 = -gap * (n - 1) / 2
        for i in range(n):
            u = ease_out(K(t, p["t"] + i * .08, .3))
            if u <= 0: continue
            col = WARM if i < hl else INK; a = int(230 * A * u); x = x0 + i * gap
            c.drawCircle(x, y - 70, 20, fp(col, a))
            body = skia.RRect.MakeRectXY(skia.Rect(x - 30, y - 42, x + 30, y + 40), 24, 24); c.drawRRect(body, fp(col, a))
        if p.get("label") and K(t, p["t"] + n * .08, .3) > 0:
            fl = skia.Font(tf("Oswald-var.ttf"), 60); L = str(p["label"]).upper(); c.drawString(L, -fl.measureText(L) / 2, y + 130, fl, fp(INK, int(230 * A)))

    def camera(self, u):
        z, fx, fy, r = super().camera(u); return z, fx, fy, 0.0

    def default_zoom(self): return 1.03


SH.KINDS.update(file_doc=FileDoc)
