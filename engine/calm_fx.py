"""Calm-channel effects (Mental Tips, 24. 11. 2026): eyelids, lights off/on, breathing guide circle.

1. Eyelids - any shot: "eyelids": {"close": "word", "open": "word", "dur": 1.2, "max": 1.0, "drowsy": true, "blur": true}
   Top and bottom lids close over the picture (eye-shaped edge, soft), the picture blurs, loses colour and darkens.
   close only = closes on the word and stays closed to the end of the shot (end of a Short -> loops to an opening shot);
   open only  = the shot starts closed and opens on the word (no word = at the start); both = close, then open (or reverse).
   "drowsy": two heavy half-blinks before the final close. "max" < 1 = heavy lids that never fully close (sleepy look).
   Fully closed frames count as an empty screen: keep them under 1.5 s or end the shot there.
2. Lights off / on - any world shot: "lights_off": {"at": "word", "dur": 1.0, "dark": .8, "tint": "#1C2444",
   "lamp": [840, 650], "keep": "window" | [[x, y, r], ...] | false, "moon": true, "flicker": true}
   On the word the lamp clicks (sound), flickers once and the room sinks into night; windows stay as soft moonlit holes.
   "lights_on" (same keys) does the reverse: the shot starts dark and the lamp comes on.
3. Breathing guide - any shot: "breath_guide": {"at": "word", "in": 4, "hold": 0, "out": 6, "hold2": 0, "cycles": 2,
   "x": 960, "y": 470, "r": 230, "count": true, "words": true, "color": "#9AC4A8", "sound": "bowl"}
   or explicit steps synced to the voice: "steps": [{"do": "in", "at": "in", "dur": 4}, {"do": "out", "at": "out", "dur": 6}].
   A soft circle grows on the inhale, rests on a hold, shrinks on the exhale; IN / HOLD / OUT and a 1-2-3 count in the middle.
   Also an icon: {"name": "breath_circle", "in": 4, "out": 6} (in icon shots, props).
"""
import math
import numpy as np, skia
from .kit import *
from . import shots as SH
from . import render as R

_ST = {}  # per-frame state set by the draw_frame wrapper: {"shot": shot, "t": t}
DARK = '#0B0A12'


# ---------------------------------------------------------------- helpers
def _cue(shot, at, default=0.0):
    if at is None: return shot.t0 + default
    try: return shot.cue(at, default)
    except Exception: return shot.t0 + default


def _bgxf(shot, x, y, r=None):
    """Set coordinates -> shot world coordinates (close-ups draw the set transformed)."""
    b = getattr(shot, 'bgxf', None)
    if not b: return (x, y, r)
    return (b[0] + x * b[2], b[1] + y * b[2], (r * b[2]) if r is not None else None)


# ---------------------------------------------------------------- 1. eyelids
def lid_amount(shot, t):
    e = shot.spec.get("eyelids")
    if not e: return 0.0
    d = float(e.get("dur", 1.2)); mx = float(e.get("max", 1.0)); ev = []
    if "close" in e: ev.append((_cue(shot, e["close"], .5), 1.0))
    if "open" in e or not ev: ev.append((_cue(shot, e.get("open"), 0.0), 0.0))
    ev.sort(); v = 1.0 if ev[0][1] == 0.0 else 0.0
    for (tm, to) in ev:
        if t < tm: break
        v = lerp(v, to, ease(K(t, tm, d)))
    if e.get("drowsy") and "close" in e:  # two heavy half-blinks before the close
        tc = _cue(shot, e["close"], .5)
        for (tb, depth) in ((tc - 1.7, .5), (tc - .85, .7)):
            if tb <= t < tb + .6: v = max(v, depth * math.sin(math.pi * (t - tb) / .6))
    return max(0.0, min(1.0, v)) * mx


def draw_lids(c, a):
    if a <= .001: return
    cx = W / 2; u = lambda x: (x - cx) / (W / 2)
    top_y = lerp(-90, H / 2 + 50, a); bot_y = lerp(H + 90, H / 2 - 50, a ** 1.35)
    bulge = 150 * math.sin(math.pi * min(a, 1.0)) + 30
    top = skia.Path(); top.moveTo(-60, -60); top.lineTo(W + 60, -60); top.lineTo(W + 60, top_y - bulge * .2)
    top.cubicTo(W * .78, top_y + bulge * .9, W * .22, top_y + bulge * .9, -60, top_y - bulge * .2); top.close()
    bot = skia.Path(); bot.moveTo(-60, H + 60); bot.lineTo(W + 60, H + 60); bot.lineTo(W + 60, bot_y + bulge * .15)
    bot.cubicTo(W * .78, bot_y - bulge * .55, W * .22, bot_y - bulge * .55, -60, bot_y + bulge * .15); bot.close()
    for p in (top, bot):
        c.drawPath(p, fp(DARK, 200, blur=34))  # soft inner shadow
        c.drawPath(p, fp(DARK, 255, blur=6))
    if a > .15:  # a faint warm lash line on the top lid edge
        e = skia.Path(); e.moveTo(-60, top_y - bulge * .2); e.cubicTo(W * .22, top_y + bulge * .9, W * .78, top_y + bulge * .9, W + 60, top_y - bulge * .2)
        c.drawPath(e, ink(5, '#2A2030', 160 * min(1, (a - .15) * 3) * (1 - K(a, .8, .15))))


def lid_post(buf, a, blur=True):
    """Blur, desaturate and darken the graded picture under the lids (in place)."""
    if a <= .01: return
    if blur:
        sig = 2 + 16 * a; img = np_image(buf.copy()); s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(buf.shape[1], buf.shape[0], N32, skia.kPremul_AlphaType), buf)
        c = s.getCanvas(); p = skia.Paint(ImageFilter=skia.ImageFilters.Blur(sig * OS, sig * OS, skia.TileMode.kClamp)); c.drawImage(img, 0, 0, LINEAR, p)
    x = buf[..., :3].astype(np.float32); g = (x * LUM).sum(2, keepdims=True)
    x += (g - x) * (.55 * a); x *= 1 - .35 * a; buf[..., :3] = np.clip(x, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- 2. lights off / on
def light_k(shot, t, key):
    L = shot.spec.get(key)
    if not L: return None
    ta = _cue(shot, L.get("at"), .4); d = float(L.get("dur", 1.0))
    if t < ta: k = 0.0
    else:
        dt = t - ta
        if L.get("flicker", True) and dt < .32:  # click, one flicker, then fade
            k = .55 if dt < .07 else .12 if dt < .16 else .75 if dt < .24 else .5
        else: k = ease(K(t, ta + (.32 if L.get("flicker", True) else 0), d))
    return k if key == "lights_off" else 1 - k


def draw_lights(shot, c, t):
    for key in ("lights_off", "lights_on"):
        k = light_k(shot, t, key)
        if k is None or k <= .002: continue
        L = shot.spec[key]; dark = float(L.get("dark", .8)) * k; tint = rgb(L.get("tint", '#1C2444'))
        mul = tuple(int(lerp(255, tint[i], dark)) for i in range(3))
        holes = []
        keep = L.get("keep", "window")
        if keep == "window":
            for (x0, y0, x1, y1) in (getattr(shot, 'info', None) or {}).get("windows", []):
                x, y, r = _bgxf(shot, (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) * .62); holes.append((x, y, r))
        elif isinstance(keep, list): holes = [tuple(h) for h in keep]
        c.saveLayer(None, fp((255, 255, 255), 255, blend=skia.BlendMode.kMultiply))
        c.drawRect(skia.Rect(-1200, -900, W + 1200, H + 900), fp(mul))
        lamp = L.get("lamp")
        if lamp:  # the lamp shade itself goes darker than the room (it was the light source)
            deep = tuple(int(lerp(255, tint[i], min(1.0, dark * 1.22))) for i in range(3)); lr = float(L.get("lamp_r", 120))
            c.drawCircle(lamp[0], lamp[1], lr, sp(radial(lamp[0], lamp[1], lr, [C(deep), C(deep), C(mul)], [0, .55, 1])))
        for (x, y, r) in holes:
            p = skia.Paint(AntiAlias=True); p.setShader(radial(x, y, r, [C((0, 0, 0), 255 * .85), C((0, 0, 0), 0)])); p.setBlendMode(skia.BlendMode.kDstOut); c.drawCircle(x, y, r, p)
        c.restore()
        if L.get("moon", True) and holes:  # cool moonlight falling from the windows
            for (x, y, r) in holes:
                c.drawCircle(x, y + r * .6, r * 1.5, sp(radial(x, y + r * .6, r * 1.5, [hx('#9FB4FF', int(46 * k)), hx('#9FB4FF', 0)]), blend=skia.BlendMode.kScreen))
        lamp = L.get("lamp")
        if lamp:  # the bulb: bright before the click, a tiny afterglow while it cools
            lx, ly = lamp[0], lamp[1]; g = 1 - k
            if g > .02: c.drawCircle(lx, ly, 120, sp(radial(lx, ly, 120, [hx('#FFE6A8', int(120 * g)), hx('#FFE6A8', 0)]), blend=skia.BlendMode.kScreen))


# ---------------------------------------------------------------- 3. breathing guide
def breath_steps(spec, t0, cue=None):
    """[(start, do, dur)] from explicit steps or from an in/hold/out pattern repeated `cycles` times."""
    out = []; tt = t0
    if spec.get("steps"):
        for s_ in spec["steps"]:
            st = cue(s_["at"]) if (cue and s_.get("at")) else tt; d = float(s_.get("dur", 4)); out.append((st, s_.get("do", "in"), d)); tt = st + d
        return out
    pat = [("in", spec.get("in", 4)), ("hold", spec.get("hold", 0)), ("out", spec.get("out", 6)), ("hold", spec.get("hold2", 0))]
    for _ in range(int(spec.get("cycles", 2))):
        for (do, d) in pat:
            d = float(d)
            if d > 0: out.append((tt, do, d)); tt += d
    return out


def breath_state(steps, t):
    """(k 0-1 circle size, phase name, seconds into phase, phase length) at time t."""
    k = .0; cur = None
    for (st, do, d) in steps:
        if t < st: break
        u = K(t, st, d)
        k = ease(u) if do == "in" else (1 - ease(u)) if do == "out" else (1.0 if (cur and cur[1] == "in") or k > .5 else 0.0)
        cur = (st, do, d)
    if not cur: return 0.0, None, 0.0, 0.0
    return k, cur[1], t - cur[0], cur[2]


WORDS = dict(**{"in": "BREATHE IN", "out": "BREATHE OUT", "hold": "HOLD"})


def draw_breath(c, x, y, R_, k, phase, el, plen, alpha=1.0, colr_='#9AC4A8', count=True, words=True, t=0.0):
    if alpha <= 0: return
    r = R_ * (.42 + .58 * k); a255 = 255 * alpha
    c.drawCircle(x, y, R_ * 1.25, sp(radial(x, y, R_ * 1.25, [hx(colr_, int(70 * alpha * (.4 + .6 * k))), hx(colr_, 0)])))
    ring = skia.Paint(AntiAlias=True, Color=hx('#FFFFFF', int(150 * alpha))); ring.setStyle(skia.Paint.kStroke_Style); ring.setStrokeWidth(5)
    ring.setPathEffect(skia.DashPathEffect.Make([3, 22], t * 8)); ring.setStrokeCap(skia.Paint.kRound_Cap); c.drawCircle(x, y, R_, ring)
    c.drawCircle(x + 6, y + 12, r, fp((0, 0, 0), 40 * alpha, blur=14))
    c.drawCircle(x, y, r, sp(radial(x - r * .3, y - r * .35, r * 1.4, [hx(shade(colr_, 1.18), int(a255)), hx(colr_, int(a255)), hx(shade(colr_, .86), int(a255))], [0, .55, 1])))
    c.drawCircle(x, y, r, ink(LW, INK, a255))
    c.drawOval(skia.Rect(x - r * .55, y - r * .7, x - r * .15, y - r * .45), fp('#FFFFFF', 110 * alpha))
    if phase and words:
        wd = WORDS.get(phase, phase.upper()); sz = fit_size(wd, 70, R_ * 2.4)
        label(c, wd, x, y + R_ + 105, sz, '#FFFFFF', align='center', skew=0, stroke=12, alpha=alpha)
    if phase and count and plen >= 1.5:
        n = min(int(plen), int(el) + 1); pu = 1 + .18 * (1 - K(el % 1, 0, .25))
        c.save(); c.translate(x, y + 34 * pu); c.scale(pu, pu)
        label(c, str(n), 0, 0, 96, '#FFFFFF', font=MARKER, align='center', skew=0, stroke=12, alpha=alpha); c.restore()


def draw_guide(shot, c, t):
    g = shot.spec.get("breath_guide")
    if not g: return
    t0 = _cue(shot, g.get("at"), .3)
    if t < t0: return
    steps = getattr(shot, '_bsteps', None)
    if steps is None: steps = shot._bsteps = breath_steps(g, t0, lambda w: _cue(shot, w))
    end = (steps[-1][0] + steps[-1][2]) if steps else t0
    alpha = K(t, t0, .4) * (1 - K(t, end + .3, .5))
    k, ph, el, pl = breath_state(steps, t)
    s = back(K(t, t0, .45), 1.4)
    c.save(); x, y = g.get("x", 960), g.get("y", 470); c.translate(x, y); c.scale(s, s)
    draw_breath(c, 0, 0, g.get("r", 230), k, ph, el, pl, alpha, g.get("color", '#9AC4A8'), g.get("count", True), g.get("words", True), t)
    c.restore()


def ic_breath_circle(c, t, o):
    st = o.get('since', t); steps = breath_steps(dict(o, cycles=o.get('cycles', 50)), 0.0)
    k, ph, el, pl = breath_state(steps, st)
    draw_breath(c, 0, 0, o.get('r', 170), k, ph, el, pl, 1.0, o.get('color', '#9AC4A8'), o.get('count', True), o.get('words', True), t)


# ---------------------------------------------------------------- install
def install():
    from .props import ICONS
    ICONS['breath_circle'] = ic_breath_circle
    if getattr(R.draw_frame, '_calm', False): return
    od = R.draw_frame

    def draw_frame(shot, fr_, f, whip_in, whip_out):
        _ST['shot'] = shot; _ST['t'] = f / FPS
        try: return od(shot, fr_, f, whip_in, whip_out)
        finally: _ST.clear()
    draw_frame._calm = True; R.draw_frame = draw_frame

    ofin = R.finish

    def finish(buf, *a, **kw):
        ofin(buf, *a, **kw); sh = _ST.get('shot')
        if sh is not None and sh.spec.get("eyelids"):
            am = lid_amount(sh, _ST['t'])
            if am > .01: lid_post(buf, am, sh.spec["eyelids"].get("blur", True))
    R.finish = finish

    oov = SH.Shot.over

    def over(self, c, t):
        if self.spec.get("lights_off") or self.spec.get("lights_on"): draw_lights(self, c, t)
        oov(self, c, t)
    SH.Shot.over = over

    osc = SH.Shot.screen

    def screen(self, c, t):
        osc(self, c, t)
        if self.spec.get("breath_guide"): draw_guide(self, c, t)
        if self.spec.get("eyelids"): draw_lids(c, lid_amount(self, t))
    SH.Shot.screen = screen

    osfx = SH.Shot.sfx_events

    def sfx_events(self):
        ev = list(osfx(self)); sp_ = self.spec
        for key in ("lights_off", "lights_on"):
            if sp_.get(key): ev.append(("lamp_click", _cue(self, sp_[key].get("at"), .4)))
        g = sp_.get("breath_guide")
        if g and g.get("sound"): ev.append((g["sound"], _cue(self, g.get("at"), .3)))
        if g and g.get("breath_sounds"):  # soft recorded breath on every in / out phase (opt-in)
            for (st, do, d) in breath_steps(g, _cue(self, g.get("at"), .3), lambda w: _cue(self, w)):
                if do in ("in", "out"): ev.append(("breath_" + do, st))
        e = sp_.get("eyelids")
        if e and e.get("sound") and "close" in e: ev.append((e["sound"], _cue(self, e["close"], .5)))
        return ev
    SH.Shot.sfx_events = sfx_events

    from . import audio as A  # synth fallbacks when the sound library is missing
    if 'lamp_click' not in A.SFX:
        def lamp_click():
            n = int(.06 * A.SR); tt = np.arange(n) / A.SR; return np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 140) * .5
        A.SFX['lamp_click'] = lamp_click
    for nm in ('bowl', 'blanket'):
        if nm not in A.SFX: A.SFX[nm] = A.SFX.get('ding', lambda: np.zeros(100))


install()
