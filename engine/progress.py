"""Progress tracker for list videos (Mental Tips, 25. 11. 2026), e.g. "5 Core Beliefs That Quietly Control Your Life".
The viewer always sees how far along the list they are, so they want to finish it.

Story field (the list, once):
  "progress": {"items": [{"icon": "mirror", "label": "NOT GOOD ENOUGH"}, ...], "title": "5 CORE BELIEFS",
               "steps": [[12, 1], [24, 2], [36, 3], [48, 4], [60, 5], [72, 0]]}
  "steps" = [index of the first shot, step] like grade_sections; step 0 hides the badge. Optional "x", "y" (badge spot,
  default top-left; it moves below a clock badge by itself), "badge": false (no corner badge, grid shots only).

1. Corner badge on every shot inside a step (not on chapter cards, clock cards or progress shots):
   (hidden on versus / split shots, whose titles sit there; moved down under a freeze badge)
   pill "2 / 5" + a row of dots: done = filled with a check, current = big accent ring, still to come = hollow.
   Per shot: "step": 3 overrides the section, "step": 0 or "progress": false hides it,
   "tick": "word" = the current dot gets its check on that word (pop sound).
2. kind "progress": the whole list as cards (one row up to 5, two rows for 6-10):
     {"kind": "progress", "s": [40], "step": 3, "at": "third", "tick": "word", "theme": "paper"}
   done cards show icon + label + check; the current card flips from "?" to its icon on "at" (default +0.4 s) and lifts;
   cards still to come show "?". "step": N+1 (or "all": true) = recap with every card done; "reveal_all": true shows all
   icons without checks (an overview at the start: "here are five beliefs").
"""
import math
import skia
from .kit import *
from . import shots as SH
from . import look as LK
from .props import draw_prop, ICONS

DONE = '#5E9E6E'
HIDE_KINDS = ("progress", "versus", "split")  # their titles sit top-left


def cfg(tl):
    return (getattr(tl, 'story', {}) or {}).get("progress") or {}


def step_of(shot):
    """Step shown on this shot (0 = none)."""
    sp_ = shot.spec; pr = cfg(shot.tl)
    if not pr or sp_.get("progress") is False: return 0
    if "step" in sp_: return int(sp_["step"] or 0)
    k = shot.sh.get("k", 0); st = 0
    for first, n in sorted(pr.get("steps", []), key=lambda x: x[0]):
        if k >= first: st = int(n)
    return st


def check(c, x, y, r, k=1.0, fill=DONE):
    """Round check mark stamp."""
    if k <= 0: return
    c.save(); c.translate(x, y); s = back(k, 1.8); c.scale(s, s)
    c.drawCircle(3, 5, r, fp((0, 0, 0), 60, blur=6)); circ(c, 0, 0, r, fill, LW * .8)
    p = skia.Path(); p.moveTo(-r * .45, 0); p.lineTo(-r * .1, r * .35); p.lineTo(r * .5, -r * .38)
    pe = ink(max(4, r * .22), '#FFFFFF'); pe.setStrokeJoin(skia.Paint.kRound_Join); c.drawPath(p, pe); c.restore()


def draw_badge(shot, c, t):
    pr = cfg(shot.tl); n = step_of(shot); items = pr.get("items", [])
    if not n or not items or shot.card or getattr(shot, "kind", "") in HIDE_KINDS or pr.get("badge") is False: return
    if getattr(shot, "kind", "") == "clock" and shot.spec.get("s") is None: return
    N = len(items); n = min(n, N)
    a = K(t, shot.t0 + .15, .35) * (1 - K(t, shot.t1 - .45, .35))
    if a <= 0: return
    x0 = pr.get("x", 70); y = pr.get("y", 255 if shot.spec.get("clock") else 100) + (90 if shot.spec.get("freeze") else 0)
    tick = shot.cue(shot.spec["tick"], .5) if shot.spec.get("tick") else None
    th = LK.THEMES['paper']; txt = f"{n} / {N}"; size = 50
    f = skia.Font(KALAM, size); pw = f.measureText(txt) + size * 1.1
    c.saveLayer(None, fp((255, 255, 255), 255 * a))
    LK.pill(c, txt, x0 + pw / 2, y + 14, size, th)
    gap = 56; dx = x0 + pw + 40; r = 18
    for i in range(N):
        cx = dx + i * gap
        if i + 1 < n: check(c, cx, y, r, 1.0)
        elif i + 1 == n:
            u = back(K(t, shot.t0 + .25, .45), 1.6)
            c.drawCircle(cx + 2, y + 4, r * 1.45 * u, fp((0, 0, 0), 50, blur=6))
            circ(c, cx, y, r * 1.45 * u, '#FFF8EA', LW * .9); circ(c, cx, y, r * .75 * u, '#E8664A', 0)
            if tick is not None and t >= tick: check(c, cx, y, r * 1.45, K(t, tick, .35))
        else:
            c.drawCircle(cx, y, r * .8, fp('#FFF8EA', 150)); c.drawCircle(cx, y, r * .8, ink(LW * .55, INK, 200))
    c.restore()


class Progress(SH.Shot):
    kind = "progress"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        pr = cfg(self.tl); self.items = pr.get("items") or []
        if not self.items: raise ValueError("kind 'progress' needs story \"progress\": {\"items\": [...]}")
        N = len(self.items); sp_ = self.spec
        self.n = N + 1 if sp_.get("all") else min(int(sp_.get("step", 1)), N + 1)
        self.reveal_all = bool(sp_.get("reveal_all"))
        self.t_rev = self.cue(sp_.get("at"), .4) if sp_.get("at") else self.t0 + .4
        self.t_tick = self.cue(sp_["tick"], .6) if sp_.get("tick") else None
        self.events.append(("paper", self.t0 + .1))
        if self.n <= N and not self.reveal_all: self.events.append(("pop", self.t_rev))
        if self.t_tick is not None: self.events.append(("pop", self.t_tick))
        rows = 1 if N <= 5 else 2; per = math.ceil(N / rows)
        cw = min(320, (1720 - (per - 1) * 34) / per); ch = 400 if rows == 1 else 300; top = 300 if rows == 1 else 250
        self.cards = []
        for i in range(N):
            r_, col = divmod(i, per); m = per if r_ < rows - 1 else N - per * (rows - 1)
            x = 960 + (col - (m - 1) / 2) * (cw + 34); y = top + r_ * (ch + 40) + ch / 2
            self.cards.append(dict(x=x, y=y, w=cw, h=ch, t=self.t0 + .1 + .07 * i))

    def build_bg(self, c): self.info = SH.SETS["void"](c, self.gfx_opts(False))

    def world(self, c, t):
        super().world(c, t); th = self.thm(); pr = cfg(self.tl); N = len(self.items)
        title = self.spec.get("title", pr.get("title"))
        if title: LK.pill(c, title, 960, 170 if N <= 5 else 150, fit_size(title, 64, 1100), th, alpha=K(t, self.t0 + .05, .3))
        for i, (it, cd) in enumerate(zip(self.items, self.cards)):
            k = K(t, cd["t"], .35)
            if k <= 0: continue
            state = 'done' if i + 1 < self.n else 'cur' if i + 1 == self.n else 'todo'
            if self.reveal_all and state != 'done': state = 'show'
            flip = 1.0; shown = state in ('done', 'show')
            lift = 0.0; sc = 1.0
            if state == 'cur':
                u = K(t, self.t_rev - .2, .45); flip = abs(math.cos(u * math.pi)); shown = u >= .5
                lift = -24 * ease(K(t, self.t_rev, .4)); sc = 1 + .08 * ease(K(t, self.t_rev, .4))
            x, y, w, h = cd["x"], cd["y"] + lift, cd["w"], cd["h"]
            c.save(); c.translate(x, y); kk = back(k, 1.4) * sc; c.scale(kk * max(flip, .02), kk)
            dim = state == 'todo'
            rr = skia.RRect.MakeRectXY(skia.Rect(-w / 2, -h / 2, w / 2, h / 2), 30, 30)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2 + 10, -h / 2 + 16, w / 2 + 10, h / 2 + 16), 30, 30), fp((0, 0, 0), 30 if dim else 45, blur=14))
            c.drawRRect(rr, fp(th['plate'], 150 if dim else 245))
            c.drawRRect(rr, ink(LW * (1.3 if state == 'cur' and shown else 1.0), th['accent'] if state == 'cur' and shown else INK, 150 if dim else 255))
            label(c, str(i + 1), -w / 2 + 34, -h / 2 + 56, 46, th['accent'] if not dim else INK, font=MARKER, align='center', skew=0, alpha=.45 if dim else 1)
            if shown:
                s_ = (.44 if h >= 400 else .34) * min(1.0, w / 320)
                draw_prop(c, it.get("icon", "bulb"), 0, -h * .14, s_, t, since=t - cd["t"], **(it.get("opts") or {}))
                lab = it.get("label", "")
                if lab:
                    lines = wrap(lab, 44, w - 44, KALAM)[:2]; sz = min(fit_size(ln, 44, w - 44, KALAM) for ln in lines)
                    for j, ln in enumerate(lines):
                        label(c, ln, 0, h * .3 + (j - (len(lines) - 1) / 2) * sz * 1.05 + 10, sz, th['text'], font=KALAM, align='center', skew=0)
            else:
                label(c, "?", 0, h * .1, 170 if h >= 400 else 130, th['doodle'] if dim else th['accent'], font=MARKER, align='center', skew=0, alpha=.55 if dim else 1)
            c.restore()
            if state == 'done': check(c, x + w / 2 - 30, y - h / 2 + 30, 32, K(t, cd["t"] + .2, .3))
            if state == 'cur' and self.t_tick is not None and t >= self.t_tick: check(c, x + w / 2 - 30, y - h / 2 + 30, 32, K(t, self.t_tick, .35))

    def default_zoom(self): return 1.03


def lint(story, tl, built):
    """plan checks for the tracker."""
    pr = story.get("progress"); out = []
    if not pr:
        if any(s["spec"].get("kind") == "progress" or s["spec"].get("tick") for s in tl.shots): out.append("story: shots use the progress tracker but story \"progress\" is missing")
        return out
    items = pr.get("items", []); N = len(items)
    if not 2 <= N <= 10: out.append(f"story: progress has {N} items (2-10)")
    for j, it in enumerate(items):
        if it.get("icon") and it["icon"] not in ICONS: out.append(f"story: progress item {j + 1}: unknown icon '{it['icon']}'")
        if len(it.get("label", "").split()) > 4: out.append(f"story: progress item {j + 1}: label '{it['label']}' has more than 4 words")
    last = 0
    for first, n in sorted(pr.get("steps", []), key=lambda x: x[0]):
        if n and n < last: out.append(f"story: progress steps go backwards at shot {first} ({last} -> {n})")
        if n > N: out.append(f"story: progress step {n} at shot {first} but only {N} items")
        last = n or last
    return out


def install():
    SH.KINDS["progress"] = Progress
    osc = SH.Shot.screen
    if getattr(osc, "_progress", False): return

    def screen(self, c, t):
        osc(self, c, t)
        if cfg(self.tl): draw_badge(self, c, t)
    screen._progress = True; SH.Shot.screen = screen
    osfx = SH.Shot.sfx_events

    def sfx_events(self):
        ev = list(osfx(self))
        if self.spec.get("tick") and not isinstance(self, Progress) and step_of(self): ev.append(("pop", self.cue(self.spec["tick"], .5)))
        return ev
    sfx_events._progress = True; SH.Shot.sfx_events = sfx_events


install()
