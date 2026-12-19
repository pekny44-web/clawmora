"""Time of day on screen (Mental Tips, 24. 11. 2026) for the "24 Hours Inside Your ___" format and any time jump.

1. kind "clock" - a time card between scenes: a big analog clock whose hands spin from "from" to "time" (the hours fly by),
   the digital time rolls with it, a sun / moon shows the part of the day, an optional label pill underneath.
     {"kind": "clock", "s": [12], "clock": "5:40 PM", "from": "9:12 AM", "label": "WALKING HOME", "at": "Five", "roll": 1.8}
   Silent (no "s") it works as a chapter card (give it "hold": 2.2). The backdrop follows the hour (day paper, dusk, night)
   unless "theme" is set. Ticking sound while the hands spin.
2. "clock" badge on any shot - a small clock + time pill in the top-left corner for the whole shot:
     "clock": {"clock": "9:12 AM", "from": "9:11 AM", "at": "Nine", "roll": .8}   (or just "clock": "9:12 AM")
   ("time" stays the set's time of day; the clock uses "clock".)
3. icon "clock_face": {"name": "clock_face", "clock": "11:47 PM", "from": "11:00 PM", "dur": 2}
Times: "9:12 AM", "9 PM", "21:47", "9.12"; past midnight just use the next morning's time (the hands run forward).
"""
import math, re
import skia
from .kit import *
from . import shots as SH
from . import look as LK
from .props import ICONS


def parse_time(s):
    """Minutes after midnight from '9:12 AM', '9 PM', '21:47', '9.12'."""
    if isinstance(s, (int, float)): return float(s) * 60
    m = re.match(r"\s*(\d{1,2})(?:[:.](\d{2}))?\s*([aApP]\.?[mM]\.?)?\s*$", str(s))
    if not m: raise ValueError(f"clock: can't read time '{s}' (use e.g. '9:12 AM' or '21:47')")
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower().replace(".", "")
    if h > 23 or mi > 59 or (ap and not 1 <= h <= 12): raise ValueError(f"clock: '{s}' is not a valid time")
    if ap == "pm" and h < 12: h += 12
    if ap == "am" and h == 12: h = 0
    return h * 60 + mi


def fmt_time(mins, h24=False):
    mins = int(round(mins)) % 1440; h, m = divmod(mins, 60)
    if h24: return f"{h:02d}:{m:02d}"
    return f"{(h % 12) or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"


def span(a, b):
    """Forward minutes from a to b (the hands never run backwards; a later time on the next day wraps)."""
    d = (b - a) % 1440
    return d if d > 0 else 0


def part_of_day(mins):
    h = (mins % 1440) / 60
    return 'night' if h < 5.5 or h >= 21 else 'dusk' if h >= 17.5 or h < 7 else 'day'


def clock_face(c, x, y, r, mins, dark=False, rim='#F2B66D', t=0.0):
    """Round analog clock: cream face, ink outline, hour ticks, hour + minute hands for `mins` after midnight."""
    c.drawCircle(x + r * .05, y + r * .08, r, fp((0, 0, 0), 60, blur=r * .08))
    circ(c, x, y, r, rim, LW * 1.2); circ(c, x, y, r * .86, '#FFF8EA' if not dark else '#F6EBD9', LW * .7)
    for i in range(12):
        a = i * math.pi / 6; r0 = r * (.66 if i % 3 == 0 else .72)
        c.drawLine(x + r0 * math.sin(a), y - r0 * math.cos(a), x + r * .78 * math.sin(a), y - r * .78 * math.cos(a), ink(max(3, r * (.05 if i % 3 == 0 else .03)), '#2B2D3C'))
    hm = (mins / 60) % 12; ha = hm * math.pi / 6; ma = (mins % 60) * math.pi / 30
    c.drawLine(x, y, x + r * .42 * math.sin(ha), y - r * .42 * math.cos(ha), ink(max(5, r * .085), '#2B2D3C'))
    c.drawLine(x, y, x + r * .64 * math.sin(ma), y - r * .64 * math.cos(ma), ink(max(4, r * .055), '#E8664A'))
    circ(c, x, y, max(5, r * .07), '#2B2D3C', 0)


def sky_icon(c, x, y, s, mins, t):
    """Sun by day, warm sun low at dusk, moon at night."""
    pd = part_of_day(mins); c.save(); c.translate(x, y); c.scale(s, s)
    if pd == 'night': ICONS['moon'](c, t, {"zzz": False})
    else:
        c.save()
        if pd == 'dusk': c.translate(0, 30)
        ICONS['sun'](c, t, {}); c.restore()
    c.restore()


class Clock(SH.Shot):
    kind = "clock"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        sp_ = self.spec; self.m1 = parse_time(sp_.get("clock", "9:00 AM")); self.m0 = parse_time(sp_["from"]) if sp_.get("from") else self.m1 - 90
        self.tc = self.cue(sp_.get("at"), .05)
        if self.tc - self.t0 > self.MAX_EMPTY: self.tc = self.early(self.tc, "clock")
        self.roll = float(sp_.get("roll", 1.8)); self.events.append(("tick", self.tc))
        self.h24 = bool(sp_.get("h24") or self.tl.story.get("clock_24h"))

    def gfx_opts(self, floor):
        if self.spec.get("theme") or self.spec.get("color"): return super().gfx_opts(floor)
        th = dict(day='paper', dusk='dusk', night='night')[part_of_day(self.m1)]; self.th = LK.THEMES[th]
        return dict(theme=th, floor=floor, grain=self.tl.story.get("grain", True))

    def build_bg(self, c): self.info = SH.SETS["void"](c, self.gfx_opts(False))

    def now(self, t):
        u = ease(K(t, self.tc, self.roll)); return self.m0 + span(self.m0, self.m1) * u

    def world(self, c, t):
        self.draw_bg(c); self.atmo_back(c, t); th = self.thm(); mins = self.now(t); k = back(K(t, self.t0, .45), 1.4)
        c.save(); c.translate(960, 430); c.scale(k, k)
        sky_icon(c, 300, -150, .55, mins, t)
        clock_face(c, 0, 0, 230, mins, th['dark'], th['accent'], t); c.restore()
        txt = fmt_time(mins, self.h24); a = K(t, self.t0 + .15, .3)
        if a > 0: LK.big_number(c, txt, 960, 830, fit_size(fmt_time(self.m1, self.h24) + "0", 150, 900, MARKER), th['number'], -2, a)
        lab = self.spec.get("label")
        if lab: LK.pill(c, lab, 960, 950, fit_size(lab, 58, 1100), th, alpha=K(t, self.tc + self.roll * .6, .3))

    def default_zoom(self): return 1.03


def draw_badge(shot, c, t):
    cl = shot.spec.get("clock")
    if not cl or shot.card or isinstance(shot, Clock): return
    if isinstance(cl, str): cl = {"clock": cl}
    m1 = parse_time(cl.get("clock", cl.get("time"))); m0 = parse_time(cl["from"]) if cl.get("from") else m1
    tc = shot.cue(cl.get("at"), .05) if cl.get("at") else shot.t0 + .2
    a = K(t, shot.t0 + .1, .4) * (1 - K(t, shot.t1 - .45, .4))
    if a <= 0: return
    mins = m0 + span(m0, m1) * ease(K(t, tc, float(cl.get("roll", .8))))
    th = LK.THEMES['night' if part_of_day(m1) == 'night' else 'paper']; x, y = (cl.get("x", 118), cl.get("y", 118))
    c.saveLayer(None, fp((255, 255, 255), 255 * a)); s = back(K(t, shot.t0 + .1, .4), 1.5)
    c.save(); c.translate(x, y); c.scale(s, s); clock_face(c, 0, 0, 62, mins, th['dark'], th['accent'], t); c.restore()
    LK.pill(c, fmt_time(mins, cl.get("h24") or shot.tl.story.get("clock_24h")), x + 74 + 100, y + 16, 46, th, rot=-2)
    c.restore()


def ic_clock_face(c, t, o):
    m1 = parse_time(o.get("clock", o.get("time", "3:00 AM"))); m0 = parse_time(o["from"]) if o.get("from") else m1
    mins = m0 + span(m0, m1) * ease(K(o.get("since", 99), 0, float(o.get("dur", 2.0))))
    clock_face(c, 0, -10, 180, mins, False, o.get("rim", '#F2B66D'), t)


def install():
    SH.KINDS["clock"] = Clock; ICONS["clock_face"] = ic_clock_face
    osc = SH.Shot.screen
    if getattr(osc, "_clock", False): return

    def screen(self, c, t):
        osc(self, c, t)
        if self.spec.get("clock"): draw_badge(self, c, t)
    screen._clock = True; SH.Shot.screen = screen
    osfx = SH.Shot.sfx_events

    def sfx_events(self):
        ev = list(osfx(self)); cl = self.spec.get("clock")
        if isinstance(cl, dict) and cl.get("from") and not isinstance(self, Clock): ev.append(("tick", self.cue(cl.get("at"), .05) if cl.get("at") else self.t0 + .2))
        return ev
    SH.Shot.sfx_events = sfx_events


install()
