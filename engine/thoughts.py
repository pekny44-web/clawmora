"""Thinking series tools (Mental Tips, 24. 11. 2026): automatic thoughts made visible.

1. Thought stream  - shot field "thoughts" (wide, walk, closeup, icon with chars, split sides): small bubbles that pop out
   of a character's head, drift up and fade, fast and "automatic".
     "thoughts": [{"text": "I'M FIRED", "at": "fired", "who": "mia", "tone": "dark"}, ...]
     "stream":   {"who": "mia", "words": ["FIRED?", "EVERYONE KNOWS", "RESUME!"], "at": "sentence", "every": .45,
                  "tone": "dark", "life": 2.2, "side": "right"}          (a fast burst, one bubble every `every` s)
   tone: dark (grey-blue storm bubble), light (warm cream), calm (soft sage), neutral (white). "spark": false = no flash.
2. Thought chain   - kind "chain": SITUATION -> THOUGHT -> FEELING -> ACTION cards, lit one by one on cue words,
   one row or two rows that fork from one shared situation; "rewrites" cross a card out and write a new one.
     {"kind": "chain", "s": [..], "shared": true,
      "rows": [{"who": "mia", "tone": "dark", "steps": [{"text": "A NOTE", "icon": "sticky_note", "at": "note"},
                                                        {"text": "I'M FIRED", "icon": "cloud_rain", "at": "fired"}, ...]},
               {"who": "leo", "tone": "light", "steps": [...]}],
      "rewrites": [{"row": 0, "step": 1, "text": "MAYBE THE PROJECT", "icon": "sun", "at": "maybe"}],
      "heads": ["SITUATION", "THOUGHT", "FEELING", "ACTION"]}
3. Freeze + rewind - shot field "freeze" on any shot: the picture stops (desaturated, pause badge), can rewind and
   replay in slow motion; the voice and captions keep running.
     "freeze": {"at": "freeze", "label": "AUTOMATIC THOUGHT", "rewind": "rewind", "back": 1.5, "replay": .5,
                "until": "word" (resume normal play when not rewinding)}
4. Split world     - kind "split": two live world shots side by side (same moment, two reactions).
     {"kind": "split", "s": [..], "left": {wide spec: set, time, chars, thoughts...}, "right": {...},
      "titles": ["MIA", "LEO"], "focus": [x_left, x_right], "zoom": .95}
5. Series          - story "series": {"name": "YOUR THINKING", "part": 1}: chapter cards get "Your thinking · Part 1" as
   subtitle (unless they have "sub"); shot field "badge": "PART 1" shows a small pill top-left for the shot.
Extra icons: sticky_note (text), white_bear, bridge (sway), bell (ring), grass_eyes (rustle), glasses (tint colour).
"""
import math, random
import numpy as np, skia
from .kit import *
from . import shots as SH
from . import look as LK
from .props import ICONS, draw_prop

TONES = dict(dark=('#5A6378', '#F4F1EA', '#3A4256'), light=('#FFF1C8', '#2B2D3C', '#E9C46A'),
             calm=('#DCEBD2', '#2F4A3A', '#8FAE7E'), neutral=('#FFFFFF', '#1F2A44', '#C9C2B2'))


# ---------------------------------------------------------------- 1. thought stream
def _cloud_path(w, h, seed):
    r = random.Random(seed); p = skia.Path(); n = 7
    for i in range(n):
        a = i / n * math.tau; p.addOval(skia.Rect(math.cos(a) * w * .38 - w * .22, math.sin(a) * h * .3 - h * .26,
                                                   math.cos(a) * w * .38 + w * .22, math.sin(a) * h * .3 + h * .26 * r.uniform(.9, 1.1)))
    p.addOval(skia.Rect(-w * .44, -h * .36, w * .44, h * .36)); return skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp)


def thought_bubble(c, text, x, y, age, life, tone='dark', size=46, seed=0, hx=None, hy=None, spark=True):
    """One automatic thought: pops fast (0.18 s), floats, fades over its last 0.5 s. (x, y) = centre at birth."""
    if age < 0 or age > life: return
    fill, txt_c, edge = TONES.get(tone, TONES['dark'])
    k = back(min(age / .18, 1), 1.8); fade = 1 - K(age, life - .5, .5); rise = 70 * ease_out(age / life)
    f = skia.Font(KALAM, size); tw = f.measureText(text); w = max(190, tw + 110); h = size * 2.6
    cx, cy = x, y - rise
    if spark and hx is not None and age < .35:  # a quick flash at the head: the thought "fires"
        a = 1 - age / .35
        for i in range(5):
            an = -math.pi / 2 + (i - 2) * .45; r0, r1 = 40, 40 + 60 * min(1, age / .15)
            c.drawLine(hx + r0 * math.cos(an), hy + r0 * math.sin(an), hx + r1 * math.cos(an), hy + r1 * math.sin(an), ink(6, '#FFE27A', 255 * a))
    if hx is not None:  # trailing dots back to the head
        for i, rr in enumerate((9, 14)):
            u = .35 + i * .3; dx, dy = lerp(hx, cx, u), lerp(hy - 40, cy + h * .35, u)
            c.drawCircle(dx, dy, rr * k, fp(fill, 255 * fade)); c.drawCircle(dx, dy, rr * k, ink(3.5, INK, 255 * fade))
    c.save(); c.translate(cx, cy); c.scale(k, k); c.rotate(2.5 * math.sin(age * 2 + seed))
    p = _cloud_path(w, h, seed)
    c.drawPath(p, fp((0, 0, 0), 50 * fade, blur=10)); c.drawPath(p, fp(fill, 255 * fade)); c.drawPath(p, ink(LW * .8, INK, 255 * fade))
    if tone == 'dark':  # tiny rain under a dark thought
        for i in range(3):
            yy = h * .36 + ((age * 220 + i * 23) % 40); xx = -30 + i * 30
            c.drawLine(xx, yy, xx - 4, yy + 12, ink(4, '#7FB8E8', 230 * fade))
    label(c, text, 0, size * .36, fit_size(text, size, w - 60), txt_c, align='center', skew=0, alpha=fade)
    c.restore()


def _stream_items(shot, spec):
    """All thought bubbles of a shot (or a split side): [(t_birth, text, who, tone, life, slot)]."""
    out = []
    for i, d in enumerate(spec.get("thoughts", [])):
        out.append((shot.cue(d.get("at"), .1 + .12 * i), d["text"], d.get("who"), d.get("tone", "dark"), float(d.get("life", 2.6)), i, d.get("spark", True)))
    st = spec.get("stream")
    if st:
        t0 = shot.cue(st.get("at"), .1); every = float(st.get("every", .45))
        for j, wd in enumerate(st.get("words", [])):
            out.append((t0 + j * every, wd, st.get("who"), st.get("tone", "dark"), float(st.get("life", 2.2)), 100 + j, st.get("spark", True)))
    return out


def draw_stream(shot, c, t, spec=None, hmap=None, xr=(230, W - 230), ymin=170):
    spec = spec if spec is not None else shot.spec; items = getattr(shot, "_th_items", None)
    if items is None: items = shot._th_items = _stream_items(shot, spec)
    if not items: return
    side_pref = (spec.get("stream") or {}).get("side")
    for (tb, text, who, tone, life, slot, spark) in items:
        age = t - tb
        if age < 0 or age > life: continue
        a = shot.actor(who) if shot.actors else None
        hx, hy = (a.head if a else (960, 520)); s_ = a.s if a else 1.0
        if hmap: hx, hy, s_ = hmap(hx, hy, s_)
        side = (1 if side_pref == "right" else -1) if side_pref else (1 if (slot % 2 == 0) == (hx < 960) else -1)
        r = random.Random(slot * 7 + 1)
        if s_ >= 1.6:  # close-up: bubbles around the head, alternating sides and heights
            lvl = (slot % 3); x = hx + side * (420 + r.uniform(0, 120)); y = hy - 230 + lvl * 170 + r.uniform(-30, 30)
        else:
            x = hx + side * (170 + r.uniform(0, 140)) * min(1.6, max(.8, s_)); y = hy - (180 + r.uniform(-40, 70)) * min(1.6, max(.8, s_))
        x = min(xr[1], max(xr[0], x)); y = min(H - 300, max(ymin, y))
        size = 46 if s_ < 1.6 else 58
        thought_bubble(c, text, x, y, age, life, tone, size, slot, hx, hy - 90 * s_, spark)


def stream_events(shot, spec):
    return [("bubble_pop", it[0]) for it in _stream_items(shot, spec)]  # a soft bubble pop for every thought (falls back to pop)


# ---------------------------------------------------------------- 2. thought chain
class Chain(SH.Shot):
    kind = "chain"; vig = .45
    HEADS = ["SITUATION", "THOUGHT", "FEELING", "ACTION"]

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        rows = self.spec.get("rows") or [{"steps": self.spec.get("steps", [])}]
        self.shared = bool(self.spec.get("shared")) and len(rows) > 1; self.heads = self.spec.get("heads", self.HEADS)
        self.rows = []; n = 0
        for ri, r in enumerate(rows):
            st = []
            for si, s_ in enumerate(r.get("steps", [])):
                if self.shared and ri > 0 and si == 0: st.append(None); continue
                st.append(dict(s_, t=self.cue(s_.get("at"), .05 + .2 * n))); n += 1
            self.rows.append(dict(r, steps=st))
        first = [s_ for r in self.rows for s_ in r["steps"] if s_]
        if first: first[0]["t"] = self.early(min(s_["t"] for s_ in first), "first card") if min(s_["t"] for s_ in first) - self.t0 > self.MAX_EMPTY else first[0]["t"]
        self.rew = [dict(rw, t=self.cue(rw.get("at"), .7)) for rw in self.spec.get("rewrites", [])]
        self.events += [("pop", s_["t"]) for s_ in first] + [("scribble", rw["t"]) for rw in self.rew] + [("pop", rw["t"] + .45) for rw in self.rew]
        self.ncol = max(len(r["steps"]) for r in self.rows) if self.rows else 4

    def build_bg(self, c): self.info = SH.SETS["void"](c, self.gfx_opts(False))

    def layout(self):
        n = self.ncol; cw = min(380, 1680 / n - 40); xs = [120 + cw / 2 + i * (1680 - cw) / max(1, n - 1) for i in range(n)]
        nr = len(self.rows); ys = [560] if nr == 1 else [330, 790] if nr == 2 else [250 + i * 300 for i in range(nr)]
        return xs, ys, (cw if nr > 1 else min(400, cw + 20)), (340 if nr == 1 else 290)

    def card(self, c, x, y, w, h, head, s_, t, tone, th, i_col, txt=None, icon=None, struck=0.0):
        k = back(K(t, s_["t"], .35), 1.5)
        if k <= 0: return
        fill, txt_c, edge = TONES.get(tone, TONES['neutral']) if i_col == 1 or s_.get("tone") else (th['plate'], th['text'], th['accent'])
        if s_.get("tone"): fill, txt_c, edge = TONES[s_["tone"]]
        c.save(); c.translate(x, y); c.scale(k, k)
        r = skia.RRect.MakeRectXY(skia.Rect(-w / 2, -h / 2, w / 2, h / 2), 30, 30)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2 + 8, -h / 2 + 14, w / 2 + 8, h / 2 + 14), 30, 30), fp((0, 0, 0), 45, blur=12))
        c.drawRRect(r, fp(fill)); c.drawRRect(r, ink(LW, INK))
        glow = 1 - K(t, s_["t"] + .3, .8)  # lights up when it appears
        if glow > 0: c.drawRRect(r, ink(14, '#FFE27A', 200 * glow))
        if head: LK.pill(c, head, 0, -h / 2 + 8, 34, th, fill=edge, txt='#FFFFFF' if tone == 'dark' or th['dark'] else INK)
        ic = icon if icon is not None else s_.get("icon")
        if ic: draw_prop(c, ic, 0, -14, .34 * (h / 300), t, since=t - s_["t"], **s_.get("icon_opts", {}))
        tx = txt if txt is not None else s_.get("text", "")
        if tx: label(c, tx, 0, h / 2 - 30, fit_size(tx, 44, w - 40), txt_c, align='center', skew=0)
        if struck > 0:  # scribble the old card out
            p = skia.Path(); p.moveTo(-w / 2 + 30, -h / 2 + 50)
            for j in range(6): p.lineTo(-w / 2 + 30 + (w - 60) * (j + 1) / 6, (-h / 2 + 50) if j % 2 else (h / 2 - 40))
            pm = skia.PathMeasure(p, False); L_ = pm.getLength(); seg = skia.Path(); pm.getSegment(0, L_ * min(1, struck), seg, True)
            c.drawPath(seg, ink(12, '#E8485A', 230))
        c.restore()

    def arrow(self, c, x0, y0, x1, y1, u, th):
        if u <= 0: return
        xe, ye = lerp(x0, x1, ease(u)), lerp(y0, y1, ease(u)); v = th['text'] if not th['dark'] else '#F6EBD9'
        c.drawLine(x0, y0, xe, ye, ink(10, v)); an = math.atan2(y1 - y0, x1 - x0)
        if u > .6:
            a2 = K(u, .6, .4)
            poly(c, [(xe + 26 * math.cos(an), ye + 26 * math.sin(an)), (xe + 22 * math.cos(an + 2.4), ye + 22 * math.sin(an + 2.4)),
                     (xe + 22 * math.cos(an - 2.4), ye + 22 * math.sin(an - 2.4))], v, 0) if a2 > 0 else None

    def world(self, c, t):
        self.draw_bg(c); self.atmo_back(c, t); th = self.thm(); xs, ys, cw, ch = self.layout(); nr = len(self.rows)
        for ri, r in enumerate(self.rows):
            if r.get("who") and r["steps"]:
                lab = r.get("name", r["who"].upper()); j = next(i for i, s_ in enumerate(r["steps"]) if s_ and not (self.shared and i == 0) or (s_ and not self.shared))
                s0 = r["steps"][j]; xx = xs[j] - cw / 2 + 20 + 12 * len(lab); yy = (ys[ri] if not (self.shared and j == 0) else ys[ri]) - ch / 2 - 46
                LK.pill(c, lab, xx, yy, 38, th, alpha=K(t, s0["t"], .3), rot=-3)
        for ri, r in enumerate(self.rows):  # arrows first (under cards)
            for si in range(1, len(r["steps"])):
                s_ = r["steps"][si]
                if not s_: continue
                if r["steps"][si - 1] is None:  # fork from the shared card in row 0
                    x0, y0 = xs[0] + cw / 2 - 10, (ys[0] + ys[-1]) / 2 if self.shared else ys[ri]
                else: x0, y0 = xs[si - 1] + cw / 2 + 4, ys[ri]
                if self.shared and si == 1: x0, y0 = xs[0] + cw / 2 - 10, (ys[0] + ys[-1]) / 2
                self.arrow(c, x0 + 6, y0, xs[si] - cw / 2 - 16, ys[ri], K(t, s_["t"] - .35, .35), th)
        for ri, r in enumerate(self.rows):
            tone = r.get("tone", "neutral")
            for si, s_ in enumerate(r["steps"]):
                if not s_: continue
                y = (ys[0] + ys[-1]) / 2 if (self.shared and si == 0) else ys[ri]
                rw = next((q for q in self.rew if q.get("row", 0) == ri and q.get("step") == si and t >= q["t"]), None)
                if rw and t >= rw["t"] + .45:  # the new card replaces the old one
                    nc = dict(s_, t=rw["t"] + .45, tone=rw.get("tone", "calm" if si > 0 else s_.get("tone")))
                    self.card(c, xs[si], y, cw, ch, self.heads[si] if si < len(self.heads) else None, nc, t, tone, th, si, rw.get("text"), rw.get("icon"))
                else:
                    self.card(c, xs[si], y, cw, ch, self.heads[si] if si < len(self.heads) else None, s_, t, tone, th, si,
                              struck=K(t, rw["t"], .4) if rw else 0)

    def default_zoom(self): return 1.03


# ---------------------------------------------------------------- 4. split world
class Split(SH.Shot):
    kind = "split"; vig = .5

    def __init__(self, sh, tl, cast, env):
        super().__init__(sh, tl, cast, env); self.setname = "void"; self.night = False; self.kids = []
        for side in ("left", "right"):
            sp_ = dict(self.spec.get(side, {})); sp_.setdefault("kind", "wide"); sp_["drift"] = False
            k = SH.KINDS[sp_["kind"]](dict(sh, spec=sp_), tl, cast, env); k.prepare(); self.kids.append(k)
            self.events += k.events + stream_events(k, sp_)
        self.titles = self.spec.get("titles", [])

    def build_bg(self, c):
        c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), fp('#1F2A44')); self.info = dict(floor=1010, ambient=None, lights=[], bulbs=[])

    def world(self, c, t):
        self.draw_bg(c); z = float(self.spec.get("zoom", 1.25)); fx = self.spec.get("focus")
        for i, k in enumerate(self.kids):
            x0 = 0 if i == 0 else W / 2; cx = x0 + W / 4
            fcx = fx[i] if fx else (sum(a.x for a in k.actors) / len(k.actors) if k.actors else 960)
            clip = skia.Path(); zz = 22
            if i == 0:
                clip.moveTo(-50, -50); clip.lineTo(W / 2, -50)
                for j in range(15): clip.lineTo(W / 2 + (zz if j % 2 else -zz), j * 80)
                clip.lineTo(W / 2, H + 50); clip.lineTo(-50, H + 50); clip.close()
            else:
                clip.moveTo(W + 50, -50); clip.lineTo(W / 2, -50)
                for j in range(15): clip.lineTo(W / 2 + (zz if j % 2 else -zz), j * 80)
                clip.lineTo(W / 2, H + 50); clip.lineTo(W + 50, H + 50); clip.close()
            c.save(); c.clipPath(clip, doAntiAlias=True); c.translate(cx, H / 2); c.scale(z, z); c.translate(-fcx, -float(self.spec.get("focus_y", 640)))
            c.drawImage(k.lit if getattr(k, "lit", None) is not None else k.bg, -SH.PADX, -SH.PADY, LINEAR); k.atmo_back(c, t)
            for a in sorted(k.actors, key=lambda a: a.y): a.draw(c, t)
            k.world_props(c, t); ov = k.spec.pop("thoughts", None), k.spec.pop("stream", None); k.over(c, t)
            if ov[0] is not None: k.spec["thoughts"] = ov[0]
            if ov[1] is not None: k.spec["stream"] = ov[1]
            c.restore()
            fy = float(self.spec.get("focus_y", 640))  # bubbles in screen space so they never leave the half
            c.save(); c.clipPath(clip, doAntiAlias=True)
            draw_stream(k, c, t, k.spec, hmap=lambda hx, hy, s_, cx=cx, fcx=fcx, z=z, fy=fy: (cx + (hx - fcx) * z, H / 2 + (hy - fy) * z, s_ * z),
                        xr=(x0 + 210, x0 + W / 2 - 210), ymin=290 if self.titles else 170)
            c.restore()
        zz_ = skia.Path(); zz_.moveTo(W / 2, -60)
        for j in range(15): zz_.lineTo(W / 2 + (22 if j % 2 else -22), j * 80)
        c.drawPath(zz_, ink(LW * 2.2, '#FFF6DC')); c.drawPath(zz_, ink(LW * .9, INK))
        th = LK.THEMES['paper']
        for i, tx in enumerate(self.titles[:2]):
            LK.pill(c, tx, W / 4 + i * W / 2, 110, 54, th, alpha=K(t, self.t0 + .2 + .25 * i, .3), rot=-3 if i == 0 else 3)

    def default_zoom(self): return 1.02


# ---------------------------------------------------------------- 3. freeze + rewind (time remap inside the renderer)
def freeze_map(shot, t):
    """(effective time, state) for a shot with "freeze". state: None, 'frozen', 'rewind', 'replay'."""
    fz = shot.spec.get("freeze")
    if not fz: return t, None, 0.0
    tf = shot.cue(fz.get("at"), .3)
    if t < tf: return t, None, 0.0
    if fz.get("rewind"):
        tr = shot.cue(fz["rewind"]); back_ = float(fz.get("back", 1.5)); rd = float(fz.get("rdur", .9)); sp_ = float(fz.get("replay", .5))
        if t < tr: return tf, "frozen", K(t, tf, .2)
        if t < tr + rd: return tf - back_ * ease((t - tr) / rd), "rewind", 1.0
        return tf - back_ + (t - tr - rd) * sp_, "replay", 1 - K(t, tr + rd, .4)
    if fz.get("until"):
        tu = shot.cue(fz["until"])
        if t >= tu: return t - (tu - tf), None, 0.0
    return tf, "frozen", K(t, tf, .2)


def _desat(buf, amt, dark=.12):
    if amt <= 0: return
    x = buf[..., :3].astype(np.float32); g = x.mean(2, keepdims=True)
    x = x + (g - x) * (.75 * amt); x *= 1 - dark * amt; buf[..., :3] = np.clip(x, 0, 255).astype(np.uint8)


def freeze_overlay(c, t, state, amt, fz, t_real0):
    """Pause / rewind / replay badges + streaks, drawn in design coordinates."""
    th = LK.THEMES['night']
    if state in ("frozen", "rewind") and amt > 0:
        c.save(); c.translate(120, 120); a = amt
        rect(c, -40, -44, -12, 44, '#FFF6DC', LW * .7, r=6) if state == "frozen" else None
        rect(c, 12, -44, 40, 44, '#FFF6DC', LW * .7, r=6) if state == "frozen" else None
        if state == "rewind":
            for dx in (-34, 14): poly(c, [(dx + 30, -40), (dx + 30, 40), (dx - 22, 0)], '#FFF6DC', LW * .7)
        c.restore()
        if fz.get("label") and state == "frozen": LK.pill(c, fz["label"], W / 2, 150, 56, th, alpha=K(t, t_real0 + .25, .3))
        if state == "rewind":
            r = random.Random(int(t * 30))
            for _ in range(10):
                y = r.uniform(0, H); x = r.uniform(-200, W); c.drawLine(x, y, x + r.uniform(200, 600), y, ink(r.uniform(3, 8), '#FFFFFF', 90))
    if state == "replay" and amt < 1 and t < fz.get("_rend", t_real0) + float(fz.get("badge_s", 3.0)):
        c.save(); c.translate(120, 120); poly(c, [(-24, -40), (-24, 40), (36, 0)], '#FFF6DC', LW * .7); c.restore()
        label(c, f"{float(fz.get('replay', .5)):g}x", 180, 136, 50, '#FFF6DC', align='left', skew=0, stroke=10)


def install_freeze():
    from . import render as R
    if getattr(R.draw_frame, "_fz", False): return
    orig = R.draw_frame

    def draw_frame(shot, fr_, f, whip_in, whip_out):
        fz = shot.spec.get("freeze")
        if not fz or getattr(shot, "_fz_inner", False): return orig(shot, fr_, f, whip_in, whip_out)
        t = f / FPS; te, state, amt = freeze_map(shot, t)
        if state is None: return orig(shot, fr_, f, whip_in, whip_out)
        fe = int(round(te * FPS)); fe = min(max(fe, shot.f0), shot.f1 - 1)
        caps = shot.tl.story.get("captions"); had = shot.spec.get("no_captions")
        shot.spec["no_captions"] = True
        try: orig(shot, fr_, fe, whip_in, whip_out)
        finally:
            if had is None: shot.spec.pop("no_captions", None)
            else: shot.spec["no_captions"] = had
        _desat(fr_.buf, amt if state != "replay" else amt * .6)
        c = fr_.surf.getCanvas(); c.save(); c.scale(OS, OS)
        fz2 = dict(fz, _rend=shot.cue(fz["rewind"]) + float(fz.get("rdur", .9))) if fz.get("rewind") else fz
        freeze_overlay(c, t, state, amt, fz2, shot.cue(fz.get("at"), .3))
        if caps and not shot.card and not shot.spec.get("no_captions"):
            from .captions import draw as cap_draw
            cap_draw(c, shot.tl, t, shot.tl.story.get("captions_style"))
        c.restore()
    draw_frame._fz = True; R.draw_frame = draw_frame


# ---------------------------------------------------------------- 5. series badge + chapter subtitle
def install_series():
    ot = SH.Title.world
    if getattr(ot, "_series", False): return

    def tworld(self, c, t):
        se = self.tl.story.get("series")
        if se and not self.spec.get("sub") and not self.spec.get("no_series"):
            self.spec["sub"] = f"{se.get('name', '').title()} · Part {se.get('part', 1)}" if se.get("name") else f"Part {se.get('part', 1)}"
        return ot(self, c, t)
    tworld._series = True; SH.Title.world = tworld
    osc = SH.Shot.screen

    def screen(self, c, t):
        osc(self, c, t); b = self.spec.get("badge")
        if b and not self.card:
            a = K(t, self.t0 + .3, .4) * (1 - K(t, self.t1 - .5, .4)); LK.pill(c, b, W - 80 - 14 * len(b), 96, 38, LK.THEMES['paper'], alpha=a)
    screen._series = True; SH.Shot.screen = screen


# ---------------------------------------------------------------- hook the stream into every shot
def install_stream():
    ov = SH.Shot.over
    if getattr(ov, "_th", False): return

    def over(self, c, t):
        ov(self, c, t)
        if self.spec.get("thoughts") or self.spec.get("stream"): draw_stream(self, c, t)
    over._th = True; SH.Shot.over = over
    oi = SH.Shot.sfx_events

    def sfx_events(self):
        ev = oi(self)
        if (self.spec.get("thoughts") or self.spec.get("stream")) and not isinstance(self, Split): ev = ev + stream_events(self, self.spec)
        fz = self.spec.get("freeze")
        if fz and fz.get("rewind"): ev = ev + [("rewind", self.cue(fz["rewind"]))]  # tape rewind under the rewind
        if fz and fz.get("at"): ev = ev + [("tape_click", self.cue(fz["at"]))]
        return ev
    SH.Shot.sfx_events = sfx_events


# ---------------------------------------------------------------- icons for the series
def ic_sticky_note(c, t, o):
    c.save(); c.rotate(o.get('tilt', -4))
    p = skia.Path(); p.moveTo(-180, -180); p.lineTo(180, -180); p.lineTo(180, 120); p.lineTo(120, 180); p.lineTo(-180, 180); p.close()
    c.drawPath(p, fp((0, 0, 0), 50, blur=10)); shape(c, p, o.get('color', '#FFE27A'), LW)
    fold = skia.Path(); fold.moveTo(180, 120); fold.lineTo(120, 120); fold.lineTo(120, 180); fold.close(); shape(c, fold, shade(o.get('color', '#FFE27A'), .85), LW * .7)
    rect(c, -60, -200, 60, -160, '#F4EFE2', 0, r=4)
    txt = o.get('text', 'Can we talk tomorrow?'); lines = wrap(txt, 64, 300, MARKER)[:3]
    for i, ln in enumerate(lines): label(c, ln, 0, -60 + i * 76 - (len(lines) - 1) * 20, fit_size(ln, 64, 320, MARKER), INK, font=MARKER, align='center', skew=0)
    c.restore()


def ic_white_bear(c, t, o):
    bob = 4 * math.sin(t * 2.4)
    c.save(); c.translate(0, bob)
    for sx in (-1, 1): circ(c, sx * 92, -150, 42, '#FFFFFF', LW); circ(c, sx * 92, -150, 20, '#F2C9C9', 0)
    body = skia.Path(); body.addOval(skia.Rect(-150, -30, 150, 190)); shape(c, body, '#FFFFFF', LW)
    circ(c, 0, -70, 130, '#FFFFFF', LW)
    for sx in (-1, 1): circ(c, sx * 46, -90, 11, INK, 0); c.drawCircle(sx * 46 + 4, -94, 3.5, fp('#FFFFFF'))
    oval(c, -44, -60, 44, 4, '#F4EFE2', LW * .7); oval(c, -16, -48, 16, -28, INK, 0)
    m = skia.Path(); m.moveTo(-14, -14); m.quadTo(0, -2, 14, -14); c.drawPath(m, ink(LW * .7))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 84 - 18, -48, sx * 84 + 18, -30), fp('#F4A6B8', 150))
    for sx in (-1, 1): oval(c, sx * 110 - 40, 150, sx * 110 + 40, 200, '#FFFFFF', LW * .8)
    if o.get('wave', True):
        a = 20 * math.sin(t * 5); c.save(); c.translate(130, 40); c.rotate(-40 + a); oval(c, -30, -90, 30, 10, '#FFFFFF', LW * .8); c.restore()
    c.restore()


def ic_bridge(c, t, o):
    sw = float(o.get('sway', 1.0)) * 10 * math.sin(t * 2.2)
    c.drawRect(skia.Rect(-280, 120, 280, 200), fp('#6FA6C8')); line(c, -280, 120, 280, 120, LW * .7)
    for i in range(5): c.drawLine(-240 + i * 110, 150 + (i % 2) * 20, -190 + i * 110, 150 + (i % 2) * 20, ink(4, '#FFFFFF', 160))
    for sx in (-1, 1):
        poly(c, [(sx * 260, 120), (sx * 300, 120), (sx * 300, -40), (sx * 230, -40)], '#8E8A90', LW)
        line(c, sx * 250, -40, sx * 250, -200, LW * 2.2); line(c, sx * 250, -40, sx * 250, -200, LW, '#A8784E')
    deck = skia.Path(); deck.moveTo(-250, -40); deck.quadTo(0, 60 + sw, 250, -40); c.drawPath(deck, ink(LW * 3)); c.drawPath(deck, ink(LW * 1.6, '#C9A27A'))
    rope = skia.Path(); rope.moveTo(-250, -200); rope.quadTo(0, -60 + sw, 250, -200); c.drawPath(rope, ink(LW * .8))
    for i in range(1, 10):
        x = -250 + i * 50; u = i / 10; y0 = (1 - u) ** 2 * -200 + 2 * u * (1 - u) * (-60 + sw) + u * u * -200
        y1 = (1 - u) ** 2 * -40 + 2 * u * (1 - u) * (60 + sw) + u * u * -40; c.drawLine(x, y0, x, y1, ink(3))
    if o.get('heart'):
        k = 1 + .15 * max(0, math.sin(t * 9)); c.save(); c.translate(0, -230); c.scale(k, k)
        hp = skia.Path(); hp.moveTo(0, 30); hp.cubicTo(-60, -10, -40, -60, 0, -30); hp.cubicTo(40, -60, 60, -10, 0, 30); hp.close(); shape(c, hp, '#E8485A', LW * .8); c.restore()


def ic_bell(c, t, o):
    ring = o.get('ring', True); a = 18 * math.sin(t * 14) * (1 if ring and (t * 1.2) % 1 < .5 else 0)
    c.save(); c.translate(0, -160); c.rotate(a); c.translate(0, 160)
    b = skia.Path(); b.moveTo(-150, 110); b.cubicTo(-130, 60, -120, -150, 0, -150); b.cubicTo(120, -150, 130, 60, 150, 110); b.close(); shape(c, b, '#F2C14E', LW)
    rect(c, -170, 100, 170, 130, '#E0A23C', LW, r=12); circ(c, 0, 150, 26, '#C9A04A', LW * .8); circ(c, 0, -170, 22, '#E0A23C', LW * .8)
    c.restore()
    if ring and (t * 1.2) % 1 < .5:
        for sx in (-1, 1):
            for k in range(2): arc = skia.Path(); r = 200 + k * 40; arc.addArc(skia.Rect(-r, -r - 20, r, r - 20), 150 if sx < 0 else -30, 60 * (1 if sx > 0 else 1)); c.drawPath(arc, ink(6, INK, 160))


def ic_grass_eyes(c, t, o):
    rustle = 10 * math.sin(t * 9) * (1 if (t * .6) % 1 < .4 else .2)
    for i in range(16):
        x = -230 + i * 30; h = 160 + 60 * math.sin(i * 1.7)
        bl = skia.Path(); bl.moveTo(x - 14, 160); bl.quadTo(x + rustle * (1 + i % 3), 160 - h / 2, x + rustle * 2, 160 - h); bl.quadTo(x + 4, 160 - h / 2, x + 14, 160); bl.close()
        shape(c, bl, '#6E9A5A' if i % 2 else '#5E8C4E', LW * .6)
    if o.get('eyes', True) and (t * .6) % 1 < .7:
        for sx in (-1, 1): circ(c, sx * 34, 40, 20, '#FFE27A', LW * .6); circ(c, sx * 34 + 4, 42, 8, INK, 0)


def ic_glasses(c, t, o):
    tint = o.get('tint', '#6A7088')
    for sx in (-1, 1):
        g = skia.Path(); g.addRRect(skia.RRect.MakeRectXY(skia.Rect(sx * 200 - 130, -90, sx * 200 + 130, 90), 70, 70))
        c.drawPath(g, fp(tint, 170)); c.drawPath(g, ink(LW * 2.2)); c.drawLine(sx * 200 - 70, -50, sx * 200 - 30, -70, ink(8, '#FFFFFF', 150))
    br = skia.Path(); br.moveTo(-70, -20); br.quadTo(0, -60, 70, -20); c.drawPath(br, ink(LW * 2.2))
    for sx in (-1, 1): line(c, sx * 330, -40, sx * 380, -70, LW * 2.2)


ICONS.update(sticky_note=ic_sticky_note, white_bear=ic_white_bear, bridge=ic_bridge, bell=ic_bell, grass_eyes=ic_grass_eyes, glasses=ic_glasses)


def install():
    SH.KINDS.update(chain=Chain, split=Split)
    install_stream(); install_freeze(); install_series()


install()
