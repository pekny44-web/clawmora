"""Animated atmosphere drawn per frame over the cached set: rain (in windows indoors, full frame outdoors),
snow, falling leaves, drifting fog, and steam from set points (kettle). Shot field: "weather": "rain" | "snow" |
"leaves" | "fog" | "rain+fog" ... ; steam is automatic when the set has a steam source ("steam": false turns it off)."""
import math, random
import skia
from .kit import *

_R = random.Random(21)
DROPS = [(_R.uniform(0, 1), _R.uniform(0, 1), _R.uniform(.7, 1.3)) for _ in range(260)]
FLAKES = [(_R.uniform(0, 1), _R.uniform(0, 1), _R.uniform(4, 9), _R.uniform(0, 6)) for _ in range(140)]
LEAVES = [(_R.uniform(0, 1), _R.uniform(0, 1), _R.uniform(.8, 1.3), _R.uniform(0, 6), _R.choice(['#D9823A', '#E0A23C', '#B5552E', '#C9A04A']))
          for _ in range(22)]


def rain(c, t, x0, y0, x1, y1, dense=1.0, a=150, speed=1400, slant=.18, lw=2.6, ln=46):
    w, h = x1 - x0, y1 - y0; n = int(len(DROPS) * dense * min(1, (w * h) / (W * H) * 2.2 + .15))
    p = ink(lw, '#DCE6F4', a)
    for (u, v, k) in DROPS[:n]:
        L = ln * k; y = y0 + ((v * h + t * speed * k) % (h + L)) - L; x = x0 + (u * w + (y - y0) * slant) % w
        c.drawLine(x, y, x + L * slant, y + L, p)


def window_rain(c, t, rects):
    for (x0, y0, x1, y1) in rects:
        c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1)); c.drawRect(skia.Rect(x0, y0, x1, y1), fp('#3A4A6A', 46))
        rain(c, t, x0, y0, x1, y1, 1.0, 170, 900, .12)
        for i, (u, v, k) in enumerate(DROPS[:26]):  # drops sliding down the glass
            yy = y0 + ((v * (y1 - y0) + t * 40 * k) % (y1 - y0)); xx = x0 + u * (x1 - x0)
            c.drawCircle(xx, yy, 4 * k, fp('#EAF2FA', 150)); c.drawLine(xx, yy - 26 * k, xx, yy - 4, ink(2.2, '#EAF2FA', 80))
        c.restore()


def splashes(c, t, y, x0=-200, x1=W + 200):
    for i, (u, v, k) in enumerate(DROPS[:40]):
        ph = (t * 2.2 * k + v) % 1; x = x0 + u * (x1 - x0); r = 6 + 22 * ph
        c.drawOval(skia.Rect(x - r, y + v * 50 - r * .25, x + r, y + v * 50 + r * .25), ink(2, '#DCE6F4', int(160 * (1 - ph))))


def snow(c, t, x0=-200, y0=-200, x1=W + 200, y1=H + 100):
    w, h = x1 - x0, y1 - y0
    for (u, v, r, ph) in FLAKES:
        y = y0 + (v * h + t * 70 * (r / 6)) % h; x = x0 + (u * w + 30 * math.sin(t * .8 + ph)) % w
        c.drawCircle(x, y, r, fp('#FFFFFF', 210))


def leaves(c, t):
    for (u, v, k, ph, col_) in LEAVES:
        y = -120 + (v * (H + 240) + t * 90 * k) % (H + 240); x = (u * W + 120 * math.sin(t * .7 * k + ph)) % W
        c.save(); c.translate(x, y); c.rotate(math.degrees(math.sin(t * 1.6 * k + ph)) * 1.2); c.scale(k, k)
        lf = skia.Path(); lf.moveTo(0, -22); lf.quadTo(18, 0, 0, 22); lf.quadTo(-18, 0, 0, -22); lf.close(); shape(c, lf, col_, 3.2)
        c.drawLine(0, -18, 0, 18, ink(2, shade(col_, .7))); c.restore()


def fog(c, t, a=60):
    for i, (y, s, sp_) in enumerate(((620, 1.0, 14), (820, 1.3, -10), (980, 1.1, 8))):
        x = (W / 2 + t * sp_ + i * 600) % (W + 1600) - 800; rx, ry = 900 * s, 150 * s
        c.save(); c.translate(x, y); c.scale(1, ry / rx)
        c.drawCircle(0, 0, rx, sp(radial(0, 0, rx, [C((245, 240, 236), a), C((245, 240, 236), a * .5), C((245, 240, 236), 0)], [0, .5, 1]))); c.restore()


MOTES = [(_R.uniform(0, 1), _R.uniform(0, 1), _R.uniform(2.5, 7), _R.uniform(0, 6), _R.uniform(.6, 1.4)) for _ in range(34)]


def motes(c, t, v='#FFFFFF', a=110):
    """Floating dust / bokeh specks: slow drift up and sideways, soft pulse (graphics backdrops, sunny rooms)."""
    for (u, w, r, ph, k) in MOTES:
        x = (u * (W + 200) + 18 * math.sin(t * .35 * k + ph) + t * 6 * k) % (W + 200) - 100
        y = (w * (H + 200) - t * 14 * k) % (H + 200) - 100
        al = a * (.55 + .45 * math.sin(t * .9 * k + ph)); c.drawCircle(x, y, r * 2.4, fp(v, al * .25, blur=r)); c.drawCircle(x, y, r * .7, fp(v, al))


FLIES = [(_R.uniform(.05, .95), _R.uniform(.45, .9), _R.uniform(0, 6), _R.uniform(.6, 1.3)) for _ in range(18)]


def fireflies(c, t):
    for (u, w, ph, k) in FLIES:
        x = u * W + 60 * math.sin(t * .4 * k + ph) + 25 * math.sin(t * 1.3 + ph * 2); y = w * H + 40 * math.sin(t * .5 * k + ph * 1.7)
        a = max(0.0, math.sin(t * 1.6 * k + ph)) ** 2
        if a < .02: continue
        c.drawCircle(x, y, 26, fp('#E8FF9A', 60 * a, blur=10)); c.drawCircle(x, y, 5, fp('#F6FFC8', 255 * a))


def steam(c, t, x, y, s=1.0, a=150):
    for k in range(4):
        ph = (t * .45 + k / 4) % 1; yy = y - ph * 260 * s; xx = x + 26 * s * math.sin(t * 1.8 + k * 1.7) * (.4 + ph)
        r = (18 + 40 * ph) * s; c.drawCircle(xx, yy, r, fp('#FFFFFF', int(a * (1 - ph) * min(1, ph * 6))))


class Atmosphere:
    """Per-shot atmosphere. back(c,t) draws behind the characters (window rain, steam), front(c,t) over them."""
    def __init__(self, spec, info):
        # 9. 12.: "motes": "#colour" turns dust specks on in any shot
        w = spec.get("weather") or ""; self.kinds = set(w.replace(",", "+").split("+")) - {""}
        self.info = info or {}; self.steam_on = spec.get("steam", True)
        self.outdoor = bool(self.info.get("outdoor")) or spec.get("set") in ("street", "skyline")
        self.motes = spec["motes"] if isinstance(spec.get("motes"), str) else (self.info.get("motes") if spec.get("motes", True) else None); self.flies = self.info.get("fireflies") and spec.get("fireflies", True)

    def active(self): return bool(self.kinds) or (self.steam_on and self.info.get("steam")) or bool(self.motes) or bool(self.flies) or bool(self.info.get("anim"))

    def back(self, c, t):
        for f in self.info.get("anim", []): f(c, t)  # 27. 11. 2026: per-frame set life (bus: the city past the windows, swaying straps)
        if "rain" in self.kinds and not self.outdoor: window_rain(c, t, self.info.get("windows", []))
        if "rain" in self.kinds and self.outdoor: rain(c, t + 7.3, -300, -200, W + 300, H + 100, 1.0, 70, 900, .14, 1.4, 26)  # 28. 11.: far rain behind the figures (thin, slow) - depth
        if "snow" in self.kinds and not self.outdoor:
            for (x0, y0, x1, y1) in self.info.get("windows", []): c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1)); snow(c, t, x0, y0, x1, y1); c.restore()
        if self.steam_on:
            for (x, y) in self.info.get("steam", []): steam(c, t, x, y)
        if self.motes: motes(c, t, self.motes, 150 if self.info.get("dark") else 120)
        if self.flies: fireflies(c, t)

    def front(self, c, t):
        if "rain" in self.kinds and self.outdoor:
            c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#2A3550', 40)); rain(c, t, -300, -200, W + 300, H + 100, 1.0, 120)
            rain(c, t * 1.15 + 3.1, -300, -200, W + 300, H + 100, .22, 150, 2000, .22, 4.2, 90)  # near rain: few big fast streaks in front
            splashes(c, t, self.info.get("floor", 1000) - 20)
        if "snow" in self.kinds and self.outdoor: snow(c, t)
        if "leaves" in self.kinds: leaves(c, t)
        if "fog" in self.kinds: fog(c, t)
