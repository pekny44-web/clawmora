"""Perspective (27. 11. 2026, Behind the Curtain): sets with a real camera, so sizes are computed, never guessed.

A perspective set has a horizon (screen y of the camera's eye level) and a camera height (m, default 1.6). Anything standing on the
ground with its feet / wheels at screen y gets the scale that matches its distance:
    pixels per metre at y = (y - horizon) / cam_h        (one-point perspective, flat ground)
so a 1.7 m adult standing anywhere has his eyes near the horizon line, a tank is 2.35 m, a tram 3.1 m - automatically.

story.json: on perspective sets ("prague_street" default view "persp", "square68", "kitchen60") leave out "s" (or write "s": "auto")
for characters and ground props; give "y" = where the feet / wheels touch the ground (bigger y = closer). Explicit numbers still win.
Characters and props are drawn in depth order (far first). Set options: "horizon" (y), "cam_h" (m), "vx" (vanishing point x)."""
import math
import os
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import kit as KT
from . import shots as SH
from . import look as LK
from . import sets as S
from .props import draw_prop, GROUND
from . import curtain_sets as CS
from .sets import SETS

PERSP = {}  # set name -> function(spec) -> (horizon, cam_h) or None


def persp_for(setname, spec):
    f = PERSP.get(setname)
    r = f(spec or {}) if f else None
    if r and (spec or {}).get('horizon') is not None: r = (float(spec['horizon']), r[1])
    if r and (spec or {}).get('cam_h') is not None: r = (r[0], float(spec['cam_h']))
    return r


def char_px(look):
    """Height in design px of a standing character drawn at s = 1 (no 'height' factor: the factor is applied when drawing)."""
    if not KT.is_v2(look): return 560.0
    hs, dh, LL = KT.rig_geo(look); he = KT.HEGG * (1.16 if look.get('rig') == 'adult' else 1.0)
    return -(KT.head_cy(look) - KT.HEAD_R * hs * he)


_ADULT = [None]


def adult_px():
    if _ADULT[0] is None: _ADULT[0] = char_px(KT.make_look(dict(rig='adult')))
    return _ADULT[0]


def ppm(y, p):
    return max(4.0, (y - p[0])) / p[1]


def auto_s(y, p, look=None, metres=1.7):
    """Scale for something standing at screen y: a character (look) or a ground prop drawn at adult character scale."""
    return ppm(y, p) * metres / (char_px(look) if look else adult_px())


def _num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)


# ---------------------------------------------------------------- shots: auto scale + depth order
_wide_init = SH.Wide.__init__


def _wide(self, sh, tl, cast, env):
    sp = sh["spec"]; p = persp_for(sp.get("set"), sp)
    if p and sp.get("chars"):
        floor = LK.FLOORS.get(sp.get("set"), 1010); ch = []
        for d in sp["chars"]:
            if os.environ.get("RM_DEPTHSET_OLD") != "1":
                from . import depthwalk as _DW; d = _DW.prepare(d)  # 9. 12.: "to_y" / "to_x" = walk into depth on the set's ground too
            if not _num(d.get("s")) and d.get("id") in cast and not d.get("sit"):
                d = dict(d, s=round(auto_s(d.get("y", floor), p, cast[d["id"]]), 4))
            elif not _num(d.get("s")): d = dict(d, s=round(auto_s(d.get("y", floor), p, cast.get(d.get("id"))), 4))
            ch.append(d)
        sh = dict(sh, spec=dict(sp, chars=ch))
    _wide_init(self, sh, tl, cast, env)
    self.persp = p


SH.Wide.__init__ = _wide
_layer = SH.Shot.draw_layer


def _pos(q, since, p, spec):
    """Ground position of a prop at `since` seconds after it appears. "approach": {"from_y": 560, "dur": 6, "ease": true} moves it along
    the ground toward the camera (from_y < y) or away (from_y > y) on its own line to the vanishing point; the scale follows."""
    x, y = q.get("x", 1500), q.get("y", 760); ap = q.get("approach")
    if not ap: return x, y
    u = min(1.0, max(0.0, since) / max(.1, float(ap.get("dur", 5)))); e = u if ap.get("ease") is False else ease(u)
    y0 = float(ap.get("from_y", p[0] + 40)); yy = lerp(y0, y, e); vx = float(spec.get("vx", 960))
    return vx + (x - vx) * (yy - p[0]) / max(1.0, (y - p[0])), yy


def _layer_persp(self, c, t):
    p = getattr(self, 'persp', None)
    if not p: return _layer(self, c, t)
    props_ = self.spec.get("props", []); items = []
    for a in self.actors:  # 1. 12. (ep. 3, user: people stand ON the float and hold it): "ride": <prop index> + "dx" (prop units, 400 / m)
        ri = a.d.get("ride")
        if ri is None or not (0 <= int(ri) < len(props_)): items.append((a.y, 0, a)); continue
        q = props_[int(ri)]; tt = self.cue(q.get("at"), 0); x_, y_ = _pos(q, t - tt, p, self.spec)
        s_ = q["s"] if _num(q.get("s")) else auto_s(y_, p, metres=float(q.get("metres", 1.7)))
        dv = q.get("drive"); drv = 0.0
        if dv:
            u_ = min(1.0, max(0.0, t - tt) / max(.1, float(dv.get("dur", 5)))); e_ = u_ if dv.get("ease") is False else ease(u_)
            drv = lerp(float(dv.get("from", -2200)), float(dv.get("to", 0)), e_)
        fq = -1 if q.get("face", 1) == -1 else 1
        a.s = s_; a.x = a.cur_x = x_ + fq * (drv + float(a.d.get("dx", 0.0)) * s_); a.y = a.floor = y_ + float(a.d.get("deck", -360.0)) * s_
        items.append((y_ + .01, 2, a))
    items += [(float(q["depth_y"]) if _num(q.get("depth_y")) else _pos(q, t - self.cue(q.get("at"), 0), p, self.spec)[1], 1, q) for q in props_ if not q.get("back")]  # 2. 12.: depth_y = sort as if standing there (a radio on someone's knees: his feet y + 1)
    items += [(float(ly), 3, fn) for (ly, fn) in ((getattr(self, "info", None) or {}).get("layers") or ())]  # 2. 12. (ep. 4, user: who is in front, who behind): set parts at their depth - feet y below ly = in front of it
    for _, kind, it in sorted(items, key=lambda r: (r[0], r[1])):
        if kind in (0, 2): it.draw(c, t); continue
        if kind == 3: it(c, t); continue
        q = it; tt = self.cue(q.get("at"), 0); u = K(t, tt, .35)
        if t < tt: continue
        x_, y_ = _pos(q, t - tt, p, self.spec)
        s_ = q["s"] if _num(q.get("s")) else auto_s(y_, p, metres=float(q.get("metres", 1.7)))
        draw_prop(c, q["icon"], x_, y_, s_ * (back(u, 1.5) if q.get("pop", True) else 1.0), t, rot=q.get("rot", 0),
                  since=t - (self.cue(q["change_at"], 0) if q.get("change_at") is not None else tt) - .35, **{k: v for k, v in q.items() if k not in ("icon", "x", "y", "s", "at", "rot", "since", "metres", "change_at")})  # 30. 11.: change_at = cue for a state change of a prop that is there from the start
    self.draw_interactions(c, t)
    fr_ = (getattr(self, "info", None) or {}).get("front")  # 29. 11.: set parts in front of the figures (banister)
    if fr_: fr_(c, t)


SH.Shot.draw_layer = _layer_persp


# ---------------------------------------------------------------- camera
class Cam:
    def __init__(self, horizon=520.0, vx=960.0, f=700.0, cam_h=1.6):
        self.h, self.vx, self.f, self.ch = horizon, vx, f, cam_h

    def P(self, X, Y, Z):
        Z = max(Z, .05); return (self.vx + self.f * X / Z, self.h + self.f * (self.ch - Y) / Z)

    def quad(self, pts):
        p = skia.Path(); q = [self.P(*a) for a in pts]; p.moveTo(*q[0])
        for v in q[1:]: p.lineTo(*v)
        p.close(); return p


def _fog(col, Z, sky, k=230.0):
    a = 1 - math.exp(-Z / k); r1, r2 = rgb(col), rgb(sky); return tuple(int(r1[i] + (r2[i] - r1[i]) * a) for i in range(3))


def _hexc(t): return '#%02x%02x%02x' % t


def _facade(c, cam, Wf, u0, u1, top, col, time, rnd, lights, sky, lit_p, depth, ground_h=4.4, floor_h=3.3, out=1):
    """A period Prague tenement (after the user's references) on any plane: Wf(u, v, d) -> world (X, Y, Z), u along the facade,
    v height, d = distance out of the wall (toward the street). Window surrounds, pediments on the first floor, sills, string courses,
    heavy main cornice, rusticated ground floor, arched doorway, shop windows with an awning, drainpipe, damp stains."""
    def Q(pts, d=0.0): return cam.quad([Wf(u, v, d) for (u, v) in pts])
    def L(u_a, v_a, u_b, v_b, w, colr, a=255, d=0.0):
        p1, p2 = cam.P(*Wf(u_a, v_a, d)), cam.P(*Wf(u_b, v_b, d)); c.drawLine(*p1, *p2, ink(w, colr, a))
    near = depth < 70; mid = depth < 120; cf = _hexc(_fog(shade(col, out), depth, sky)); dk = shade(cf, .78); lt = shade(cf, 1.1)
    wl = max(.8, LW * min(1.0, 14 / depth))  # ink width falls off with distance
    shape(c, Q([(u0, 0), (u1, 0), (u1, top), (u0, top)]), cf, wl)
    if near:  # damp stains / weathering
        for _ in range(rnd.randint(2, 5)):
            uu = rnd.uniform(u0, u1); vv = rnd.uniform(.3, top - 2); w_ = rnd.uniform(.8, 2.4); h_ = rnd.uniform(1.0, 3.5)
            c.drawPath(Q([(uu, vv), (uu + w_, vv), (uu + w_ * .8, vv + h_), (uu + w_ * .2, vv + h_ * .9)]), fp(dk, 50, blur=3))
    # main cornice: dark underside band, lighter lip, dentils, roof behind
    c.drawPath(Q([(u0, top - 1.1), (u1, top - 1.1), (u1, top - .5), (u0, top - .5)]), fp(dk))
    c.drawPath(Q([(u0, top - .5), (u1, top - .5), (u1, top), (u0, top)], .35), fp(lt))
    if near:
        n_ = int((u1 - u0) / .45)
        for k in range(n_):
            uu = u0 + k * .45; c.drawPath(Q([(uu, top - .9), (uu + .2, top - .9), (uu + .2, top - .6), (uu, top - .6)], .2), fp(shade(cf, .72)))
    L(u0, top, u1, top, wl * .8, INK)
    roof = '#5E564C' if rnd.random() < .6 else '#7A4E3A'
    c.drawPath(Q([(u0, top), (u1, top), (u1, top + 2.2), (u0, top + 2.2)], -2.4), fp(_hexc(_fog(roof, depth, sky))))
    if rnd.random() < .5 and mid:  # dormer
        uu = rnd.uniform(u0 + 2, u1 - 4); c.drawPath(Q([(uu, top + .2), (uu + 1.6, top + .2), (uu + 1.6, top + 1.8), (uu, top + 1.8)], -.6), fp(_hexc(_fog(shade(cf, .95), depth, sky))))
        c.drawPath(Q([(uu + .3, top + .5), (uu + 1.3, top + .5), (uu + 1.3, top + 1.5), (uu + .3, top + 1.5)], -.55), fp('#3A3E48'))
    nfl = int((top - 1.2 - ground_h) / floor_h); n = max(1, int((u1 - u0) / 3.2)); step = (u1 - u0) / n
    pane = dict(night='#232A3A', dawn='#5E6676', dusk='#4A4458', day='#7E8A94')[time]
    ped = rnd.choice(('tri', 'seg', 'flat'))
    if mid and nfl > 0 and rnd.random() < .7:  # pilasters between the window bays (upper floors), with a base and a capital
        vb, vt = ground_h, ground_h + nfl * floor_h
        for i in range(n + 1):
            uu = u0 + step * i
            if i in (0, n): uu += .3 if i == 0 else -.3
            c.drawPath(Q([(uu - .22, vb), (uu + .22, vb), (uu + .22, vt), (uu - .22, vt)], .08), fp(shade(cf, 1.06)))
            if near: L(uu - .22, vb, uu - .22, vt, wl * .3, dk); c.drawPath(Q([(uu - .32, vt - .3), (uu + .32, vt - .3), (uu + .32, vt), (uu - .32, vt)], .12), fp(lt))
    for f_ in range(nfl):
        y0 = ground_h + f_ * floor_h
        if f_ == 0:  # string course over the ground floor
            c.drawPath(Q([(u0, y0 - .35), (u1, y0 - .35), (u1, y0), (u0, y0)], .15), fp(lt)); L(u0, y0 - .35, u1, y0 - .35, wl * .6, dk)
        else: L(u0, y0, u1, y0, wl * .5, dk)
        for i in range(n):
            uc = u0 + step * (i + .5); ua, ub = uc - .62, uc + .62; ya, yb = y0 + .85, y0 + 2.75
            if mid:  # surround (šambrána) + sill
                c.drawPath(Q([(ua - .2, ya - .1), (ub + .2, ya - .1), (ub + .2, yb + .2), (ua - .2, yb + .2)], .05), fp(lt))
                c.drawPath(Q([(ua - .3, ya - .25), (ub + .3, ya - .25), (ub + .3, ya - .08), (ua - .3, ya - .08)], .2), fp(shade(cf, 1.15)))
            lit = rnd.random() < lit_p; pc = '#E9C77A' if lit else _hexc(_fog(pane, depth, sky, 160))
            q = Q([(ua, ya), (ub, ya), (ub, yb), (ua, yb)]); c.drawPath(q, fp(pc))
            if near: c.drawPath(q, ink(wl * .55))
            if near:  # mullion + transom
                L(uc, ya, uc, yb, wl * .45, INK); L(ua, ya + 1.3, ub, ya + 1.3, wl * .45, INK)
            if lit and time in ('night', 'dawn'):
                cx, cy = cam.P(*Wf(uc, (ya + yb) / 2, 0)); lights.append(('pool', cx, cy, 260 / max(depth, 1), .3))
            if f_ == 0 and mid:  # first floor (piano nobile): pediments
                if ped == 'tri': c.drawPath(Q([(ua - .35, yb + .25), (ub + .35, yb + .25), (uc, yb + .85)], .15), fp(lt)); c.drawPath(Q([(ua - .35, yb + .25), (ub + .35, yb + .25), (uc, yb + .85)], .15), ink(wl * .4, dk))
                elif ped == 'seg':
                    pts = [(ua - .35, yb + .25)] + [(uc + (ub - ua + .7) / 2 * math.cos(math.pi * (1 - k / 8)), yb + .25 + .5 * math.sin(math.pi * k / 8)) for k in range(9)] + [(ub + .35, yb + .25)]
                    c.drawPath(Q(pts, .15), fp(lt)); c.drawPath(Q(pts, .15), ink(wl * .4, dk))
                else: c.drawPath(Q([(ua - .35, yb + .25), (ub + .35, yb + .25), (ub + .35, yb + .45), (ua - .35, yb + .45)], .15), fp(lt))
            if f_ in (0, 1) and i % 3 == 1 and near:  # balcony slab + railing
                c.drawPath(Q([(ua - .3, ya - .2), (ub + .3, ya - .2), (ub + .3, ya - .2), (ua - .3, ya - .2)], 0), fp(dk))
                for (va, da, db) in ((ya - .2, 0, .9),):
                    c.drawPath(cam.quad([Wf(ua - .3, va, 0), Wf(ub + .3, va, 0), Wf(ub + .3, va, .9), Wf(ua - .3, va, .9)]), fp(shade(cf, .75)))
                    c.drawPath(cam.quad([Wf(ua - .3, va, .9), Wf(ub + .3, va, .9), Wf(ub + .3, va + .9, .9), Wf(ua - .3, va + .9, .9)]), ink(wl * .4))
                    for k in range(8):
                        uu = ua - .3 + k * (ub - ua + .6) / 7; p1, p2 = cam.P(*Wf(uu, va, .9)), cam.P(*Wf(uu, va + .9, .9)); c.drawLine(*p1, *p2, ink(wl * .3))
    # ground floor: rustication, arched doorway, shop windows with an awning
    gq = Q([(u0, 0), (u1, 0), (u1, ground_h - .35), (u0, ground_h - .35)]); c.drawPath(gq, fp(shade(cf, .92)))
    if near:
        for k in range(1, 8): L(u0, k * .5, u1, k * .5, wl * .3, shade(cf, .72), 160)
    door = rnd.randrange(n)
    for i in range(n):
        uc = u0 + step * (i + .5)
        if i == door:
            ua, ub = uc - .8, uc + .8; arch = [(ua - .25, 0), (ub + .25, 0), (ub + .25, 2.5)] + [(uc + 1.05 * math.cos(math.pi * k / 10), 2.5 + 1.05 * math.sin(math.pi * k / 10)) for k in range(11)] + [(ua - .25, 2.5)]
            c.drawPath(Q(arch, .05), fp(lt))
            dpts = [(ua, 0), (ub, 0), (ub, 2.5)] + [(uc + .8 * math.cos(math.pi * k / 10), 2.5 + .8 * math.sin(math.pi * k / 10)) for k in range(11)] + [(ua, 2.5)]
            dq = Q(dpts); c.drawPath(dq, fp(_hexc(_fog('#5A4632', depth, sky)))); c.drawPath(dq, ink(wl * .55))
            if near:
                L(uc, 0, uc, 2.5, wl * .45, INK); L(ua, 2.5, ub, 2.5, wl * .4, INK)
                c.drawPath(Q([(ua + .1, 2.55)] + [(uc + .7 * math.cos(math.pi * k / 8), 2.55 + .7 * math.sin(math.pi * k / 8)) for k in range(9)] + [(ub - .1, 2.55)]), fp(_hexc(_fog(pane, depth, sky, 160))))
        else:
            ua, ub = uc - 1.15, uc + 1.15; lit = rnd.random() < lit_p * .5
            q = Q([(ua, .55), (ub, .55), (ub, 3.2), (ua, 3.2)]); c.drawPath(q, fp('#E9C77A' if lit else _hexc(_fog(pane, depth, sky, 160))))
            if near:
                c.drawPath(q, ink(wl * .55)); L(uc, .55, uc, 3.2, wl * .4, INK)
                c.drawPath(Q([(ua - .2, .3), (ub + .2, .3), (ub + .2, .55), (ua - .2, .55)], .1), fp(shade(cf, .75)))
                if rnd.random() < .4:  # canvas awning
                    aw = _hexc(_fog(rnd.choice(('#C8BCA0', '#9A8A70', '#B8AC94')), depth, sky))
                    c.drawPath(cam.quad([Wf(ua - .1, 3.45, 0), Wf(ub + .1, 3.45, 0), Wf(ub + .1, 2.95, 1.1), Wf(ua - .1, 2.95, 1.1)]), fp(aw))
                    c.drawPath(cam.quad([Wf(ua - .1, 3.45, 0), Wf(ub + .1, 3.45, 0), Wf(ub + .1, 2.95, 1.1), Wf(ua - .1, 2.95, 1.1)]), ink(wl * .4))
    if near:  # drainpipe at the building edge
        p1, p2 = cam.P(*Wf(u0 + .35, 0, .12)), cam.P(*Wf(u0 + .35, top - .6, .12)); c.drawLine(*p1, *p2, ink(max(1.5, 3.2 * 14 / depth), shade(cf, .62)))
    p1, p2 = cam.P(*Wf(u0, 0, 0)), cam.P(*Wf(u0, top, 0)); c.drawLine(*p1, *p2, ink(wl * .7))


SHADE_SIDE = [1]  # the street side in shadow (+1 right, -1 left)
FACADES_P = ['#A89676', '#8E8A7C', '#B2A284', '#7E7C70', '#9C8A6C', '#94948A', '#A6967A', '#8A7E68', '#B09A7C']


def facade_side(c, cam, X, z0, z1, top, col, time, rnd, lights, sky, lit_p, ground_h=4.4, floor_h=3.3):
    """Tenement on the plane X (left < 0 < right), from depth z0 to z1, height top (m)."""
    sgn = 1 if X > 0 else -1; sh_ = .8 if (X > 0) == (SHADE_SIDE[0] > 0) and time != 'night' else 1.0
    _facade(c, cam, lambda u, v, d=0.0: (X - sgn * d, v, u), z0, z1, top, col, time, rnd, lights, sky, lit_p, (z0 + z1) / 2, ground_h, floor_h, out=sh_)


def facade_front(c, cam, Z, x0, x1, top, col, time, rnd, lights, sky, lit_p, ground_h=4.4, floor_h=3.3):
    """A tenement facing the camera at depth Z, from X x0 to x1 (m)."""
    _facade(c, cam, lambda u, v, d=0.0: (u, v, Z - d), x0, x1, top, col, time, rnd, lights, sky, lit_p, Z, ground_h, floor_h)


def _far_skyline(c, cam, Z, xs, sky, rnd):
    """Generic old-town skyline far away (no real landmark): baroque domes with lanterns, gothic spires, a clock tower. In haze."""
    col = _hexc(_fog('#8A8678', Z, sky, 700)); dk = _hexc(_fog('#5E5A50', Z, sky, 700)); lw_ = max(1.0, LW * .45)
    for (X, kind, h) in xs:
        def P(x, y): return cam.P(X + x, y, Z)
        if kind == 'dome':
            b = cam.quad([(X - 7, 0, Z), (X + 7, 0, Z), (X + 7, h, Z), (X - 7, h, Z)]); shape(c, b, col, lw_)  # drum
            d = skia.Path(); n = 16; d.moveTo(*P(-7.5, h))
            for k in range(n + 1): a = math.pi * k / n; d.lineTo(*P(-7.5 * math.cos(a), h + 7.5 * math.sin(a) * 1.15))
            d.close(); shape(c, d, dk, lw_)
            l_ = cam.quad([(X - 1.2, h + 8.6, Z), (X + 1.2, h + 8.6, Z), (X + 1.2, h + 11.5, Z), (X - 1.2, h + 11.5, Z)]); shape(c, l_, col, lw_)
            a1, a2 = P(0, h + 11.5), P(0, h + 14); c.drawLine(*a1, *a2, ink(lw_ * 1.5, dk))
            for k in range(-2, 3): a1 = P(k * 2.6, h * .35); a2 = P(k * 2.6, h * .75); c.drawLine(*a1, *a2, ink(max(1, lw_ * 2), dk))
        else:  # tower with a pointed spire (+ small corner spires)
            b = cam.quad([(X - 4, 0, Z), (X + 4, 0, Z), (X + 4, h, Z), (X - 4, h, Z)]); shape(c, b, col, lw_)
            sp = skia.Path(); sp.moveTo(*P(-4.4, h)); sp.lineTo(*P(4.4, h)); sp.lineTo(*P(0, h + (h * .8 if kind == 'spire' else 6))); sp.close(); shape(c, sp, dk, lw_)
            for sx in (-1, 1):
                q = skia.Path(); q.moveTo(*P(sx * 4.4 - 1, h)); q.lineTo(*P(sx * 4.4 + 1, h)); q.lineTo(*P(sx * 4.4, h + 5)); q.close(); shape(c, q, dk, lw_)
            if kind == 'clock': cx, cy = P(0, h * .72); circ(c, cx, cy, max(2, 2.2 * cam.f / Z), '#E8E4D8', lw_)
            for k in range(3): a1 = P(-1.5, h * (.3 + k * .18)); a2 = P(-1.5, h * (.3 + k * .18) + 2.2); c.drawLine(*a1, *a2, ink(max(1, lw_ * 2), dk))


def _ground(c, cam, x0, x1, z0, z1, col, sky, lines=True, dz=1.0):
    c.drawPath(cam.quad([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]), fp(col))
    if lines:
        z = z0
        while z < z1:  # cobble rows (constant depth) get closer together with distance
            a1, a2 = cam.P(x0, 0, z), cam.P(x1, 0, z); c.drawLine(*a1, *a2, ink(1.4, shade(col, .82), int(170 * math.exp(-z / 60))))
            z *= 1.0 + .06 * dz
        X = x0
        while X <= x1 + 1e-6:
            a1, a2 = cam.P(X, 0, z0), cam.P(X, 0, z1); c.drawLine(*a1, *a2, ink(1.0, shade(col, .86), 70)); X += .5


def _stones(c, cam, x0, x1, z0, z1, col, rnd):
    """Real cobblestones near the camera (rows of small stones with a little colour play and a dark joint)."""
    z = z0; row = 0
    while z < z1:
        dz = .16 + .012 * z; X = x0 + (row % 2) * .09
        while X < x1:
            w = .17 + rnd.uniform(-.02, .02); q = cam.quad([(X + .012, 0, z + .01), (X + w - .012, 0, z + .01), (X + w - .012, 0, z + dz - .01), (X + .012, 0, z + dz - .01)])
            c.drawPath(q, fp(shade(col, rnd.uniform(.84, 1.14)))); X += w
        z += dz; row += 1


def _rail(c, cam, X, z0, z1):
    for dx in (-.72, .72):
        p = cam.quad([(X + dx - .04, 0, z0), (X + dx + .04, 0, z0), (X + dx + .04, 0, z1), (X + dx - .04, 0, z1)]); c.drawPath(p, fp('#2A2824'))
        a1, a2 = cam.P(X + dx, .002, z0), cam.P(X + dx, .002, z1); c.drawLine(*a1, *a2, ink(1.2, '#9A968C'))


def _lamp(c, cam, X, Z, time, lights, bulbs):
    sgn = 1 if X > 0 else -1; b0, b1 = cam.P(X, 0, Z), cam.P(X, 6.0, Z); w = max(1.5, 1.6 * cam.f / Z * .12)
    c.drawLine(*b0, *b1, ink(w + 2, INK)); c.drawLine(*b0, *b1, ink(w, '#3E3E3A'))
    a1 = cam.P(X - sgn * 1.2, 6.1, Z); c.drawLine(*b1, *a1, ink(max(1.5, w * .7), INK))
    lx, ly = a1; r = 260 / Z * .6
    poly(c, [(lx - r * .5, ly), (lx + r * .5, ly), (lx + r * .3, ly + r * .8), (lx - r * .3, ly + r * .8)], '#F2D58A' if time in ('night', 'dawn') else '#C8C2B0', max(1, LW * .5 * min(1, 8 / Z)))
    if time in ('night', 'dawn'):
        a = .9 if time == 'night' else .35; g = cam.P(X - sgn * 1.2, 0, Z)
        lights.append(('pool', lx, ly + r, 1800 / Z, a)); lights.append(('oval', g[0], g[1], 2600 / Z, 700 / Z, .5 * a)); bulbs.append((lx, ly + r * .5, 900 / Z, '#FFD98A', 110 if time == 'night' else 50))


def _tree(c, cam, X, Z, sky, rnd):
    """Street linden: trunk + a few overlapping crown blobs at real size (~9 m)."""
    b0, b1 = cam.P(X, 0, Z), cam.P(X, 3.2, Z); w = max(1.5, .35 * cam.f / Z)
    c.drawLine(*b0, *b1, ink(w + 2, INK)); c.drawLine(*b0, *b1, ink(w, _hexc(_fog('#5A4A3A', Z, sky))))
    cx, cy = cam.P(X, 6.2, Z); r = 2.9 * cam.f / Z; lw_ = max(.6, LW * .6 * min(1, 12 / Z))
    crown = skia.Path(); blobs = []
    for k in range(16):  # many leaf clumps merged into one silhouette with a bumpy edge
        a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(0, .72); rr = r * rnd.uniform(.26, .38)
        bx, by = cx + r * d * math.cos(a), cy + r * .78 * d * math.sin(a); blobs.append((bx, by, rr)); q = skia.Path(); q.addCircle(bx, by, rr)
        crown = q if k == 0 else skia.Op(crown, q, skia.PathOp.kUnion_PathOp)
    base = _hexc(_fog('#66724A', Z, sky)); c.drawPath(crown, fp(base)); c.save(); c.clipPath(crown, doAntiAlias=True)
    for (bx, by, rr) in blobs:  # shadow below-right of each clump, light top-left
        c.drawCircle(bx + rr * .35, by + rr * .4, rr * .8, fp(_hexc(_fog('#4E5A38', Z, sky)), 150))
    for (bx, by, rr) in blobs[:8]: c.drawCircle(bx - rr * .3, by - rr * .35, rr * .45, fp(_hexc(_fog('#86925E', Z, sky)), 170))
    for k in range(3):  # branches showing through
        a1 = (cx + rnd.uniform(-.3, .3) * r, cy + r * .2); c.drawLine(cx, cy + r * .7, *a1, ink(max(1, lw_ * 1.3), _hexc(_fog('#4A3A2A', Z, sky)), 200))
    c.restore(); c.drawPath(crown, ink(lw_))


def set_street_persp(c, o):
    """Prague tenement street in one-point perspective (generic, no landmarks). Road 10 m with two tram tracks, 3 m pavements,
    tenements both sides, lamps, tram wires, street closed far away by a tenement. o: time, horizon (520), vx (960), lit, seed,
    tracks, wires, lamps, trees (False), shade_side (1 = right side in shadow, -1 left). Characters / ground props: give feet y
    (pavement near ~ 900-1060), leave out s."""
    time = CS._t(o); hz = float(o.get('horizon', 520)); vx = float(o.get('vx', 960)); cam = Cam(hz, vx, 700, float(o.get('cam_h', 1.6))); SHADE_SIDE[0] = int(o.get('shade_side', 1))
    rnd = random.Random(o.get('seed', 3)); lights, bulbs = [], []; lit_p = o.get('lit') if o.get('lit') is not None else dict(night=.18, dawn=.12, dusk=.4, day=0)[time]
    sky = CS.SKY[time][1]; CS._sky(c, time, hz + 40)
    ZF = 170.0
    if o.get('skyline', True): _far_skyline(c, cam, 320.0, [(-6, 'spire', 40), (9, 'dome', 36)], sky, rnd)  # inside the street opening
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    facade_front(c, cam, ZF, -24, 24, 20, CS.FACADES[5], time, rnd, lights, sky, lit_p)
    _ground(c, cam, -8, 8, 1.2, ZF, '#6E6A62', sky); c.drawPath(cam.quad([(-5, 0, 1.2), (5, 0, 1.2), (5, 0, 16), (-5, 0, 16)]), fp('#3E3A34')); _stones(c, cam, -5, 5, 1.2, 16, '#6E6A62', rnd)
    for X in (-8, 8):  # pavements (lighter) + curb faces
        x0, x1 = (min(X, X * 5 / 8), max(X, X * 5 / 8)); c.drawPath(cam.quad([(x0, .15, 1.2), (x1, .15, 1.2), (x1, .15, ZF), (x0, .15, ZF)]), fp('#9C988E'))
        Xc = X * 5 / 8; c.drawPath(cam.quad([(Xc, 0, 1.2), (Xc, .15, 1.2), (Xc, .15, ZF), (Xc, 0, ZF)]), fp('#5E5A52'))
        z = 1.2
        while z < ZF: a1, a2 = cam.P(x0, .15, z), cam.P(x1, .15, z); c.drawLine(*a1, *a2, ink(1.2, '#7E7A70', int(150 * math.exp(-z / 50)))); z += 1.5
    if o.get('tracks', True):
        for X in (-1.6, 1.6): _rail(c, cam, X, 1.2, ZF)
    for X in (-8, 8):  # facades, far to near
        z = ZF; blocks = []
        while z > 1.0:
            w = rnd.uniform(14, 22); blocks.append((max(1.0, z - w), z)); z -= w
        for (z0, z1) in blocks:
            facade_side(c, cam, X, z0, z1, rnd.choice((18.4, 21.7, 21.7, 25.0)), rnd.choice(FACADES_P), time, rnd, lights, sky, lit_p)
    if o.get('trees'):
        for Z in (140, 110, 80, 56, 34, 20, 11):
            for X in (-6.6, 6.6): _tree(c, cam, X, Z + (5 if X > 0 else 0), sky, rnd)
    if o.get('lamps', True):
        for Z in (150, 120, 90, 60, 36, 18, 8): _lamp(c, cam, 5.6 * (1 if Z % 60 else -1), Z, time, lights, bulbs); _lamp(c, cam, -5.6 * (1 if Z % 60 else -1), Z + 14, time, lights, bulbs)
    if o.get('wires', True):
        for X in (-1.6, 1.6):
            a1, a2 = cam.P(X, 6.2, 1.5), cam.P(X, 6.2, ZF); c.drawLine(*a1, *a2, ink(2, '#1E1E22', 220))
        for Z in (12, 40, 70, 100, 130):
            a1, a2 = cam.P(-8, 7.5, Z), cam.P(8, 7.5, Z); c.drawLine(*a1, *a2, ink(max(1, 30 / Z), '#1E1E22', 200))
    c.drawRect(skia.Rect(-900, hz - 120, W + 900, hz + 30), fp(sky, 60, blur=30))  # distance haze
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    return dict(floor=980, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, horizon=hz, cam_h=cam.ch,
                spots=[(500, 980), (960, 980), (1400, 980)])


def set_square_persp(c, o):
    """City square, August 1968 (generic), in perspective: tenement row far back, side rows receding, cobbles, tram rails,
    crowd standing at real sizes (scaled by distance) with Czechoslovak flags and blank signs; open centre for the tank.
    o: time, horizon (500), vx (960), crowd (True), density (1.0), seed."""
    time = CS._t(o); hz = float(o.get('horizon', 500)); cam = Cam(hz, float(o.get('vx', 960)), 700, float(o.get('cam_h', 1.6)))
    rnd = random.Random(o.get('seed', 5)); lights, bulbs = [], []; lit_p = dict(night=.18, dawn=.12, dusk=.4, day=0)[time]
    sky = CS.SKY[time][1]; CS._sky(c, time, hz + 40)
    ZB = 80.0
    if o.get('skyline', True): _far_skyline(c, cam, 150.0, [(-38, 'spire', 40), (14, 'dome', 42), (58, 'clock', 40)], sky, rnd)  # peeking over the back row
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    x = -70.0
    while x < 70:
        w = rnd.uniform(16, 24); facade_front(c, cam, ZB, x, x + w, rnd.choice((18.4, 21.7, 25.0)), rnd.choice(FACADES_P), time, rnd, lights, sky, lit_p); x += w
    _ground(c, cam, -70, 70, 1.0, ZB, '#6E6A62', sky, dz=1.4); _stones(c, cam, -9, 9, 1.0, 14, '#6E6A62', rnd)
    for X in (-42, 42):
        z = ZB
        while z > 3:
            w = rnd.uniform(16, 22); facade_side(c, cam, X, max(3.0, z - w), z, rnd.choice((18.4, 21.7)), rnd.choice(FACADES_P), time, rnd, lights, sky, lit_p); z -= w
    for X in (-1.6, 1.6): _rail(c, cam, X, 1.0, ZB)
    if o.get('crowd', True):
        people = []
        dens = float(o.get('density', 1.0))
        for _ in range(int(700 * dens)):
            Z = 3.5 + 72 * rnd.random() ** 1.6; sd = rnd.choice((-1, 1))  # denser toward the camera; most people line the open middle
            X = sd * rnd.uniform(5.2 + Z * .1, 12 + Z * .25) if rnd.random() < .75 else rnd.uniform(-40, 40)
            if abs(X) < 5.5 + Z * .12 and Z < 45: continue  # keep the middle open (tank, hero)
            people.append((Z, X))
        cols = ['#5A564C', '#6E6656', '#4A4C48', '#7A7262', '#5C5A50', '#686A5E', '#8A7E66']
        for Z, X in sorted(people, reverse=True):
            fx, fy = cam.P(X, 0, Z); k = cam.f / Z / 680 * 1.7 * rnd.uniform(.92, 1.06)  # real size: 1.7 m person
            col = _hexc(_fog(rnd.choice(cols), Z, sky)); hh = 680 * k; lw_ = max(.6, LW * .9 * k)
            sw = rnd.uniform(88, 104) * k; top_ = fy - hh * .8; b = skia.Path()  # shoulders + coat
            b.moveTo(fx - sw * .5, top_); b.quadTo(fx - sw * 1.05, top_ + 6 * k, fx - sw, top_ + 70 * k); b.lineTo(fx - sw * .85, fy); b.lineTo(fx + sw * .85, fy)
            b.lineTo(fx + sw, top_ + 70 * k); b.quadTo(fx + sw * 1.05, top_ + 6 * k, fx + sw * .5, top_); b.close(); shape(c, b, col, lw_)
            hc = _hexc(_fog(rnd.choice(['#2A2420', '#4A3A2A', '#7A7266', '#3A3028']), Z, sky)); hy = fy - hh * .88; facing = rnd.random() < .5
            circ(c, fx, hy, 44 * k, hc if not facing else _hexc(_fog('#D8B894', Z, sky)), lw_ * .8)
            if facing: c.drawArc(skia.Rect(fx - 44 * k, hy - 44 * k, fx + 44 * k, hy + 44 * k), 180, 180, True, fp(hc))
            if rnd.random() < .14:  # a raised arm (fist or open hand) - protest, no weapons
                sx_ = rnd.choice((-1, 1)); ax, ay = fx + sx_ * sw * .8, top_ + 10 * k; hx2, hy2 = ax + sx_ * 30 * k, top_ - hh * .42
                c.drawLine(ax, ay, hx2, hy2, ink(max(1.2, 30 * k), INK)); c.drawLine(ax, ay, hx2, hy2, ink(max(1, 30 * k - 2 * lw_), col))
                circ(c, hx2, hy2, 18 * k, _hexc(_fog('#D8B894', Z, sky)), lw_ * .7)
            if rnd.random() < .22: c.drawOval(skia.Rect(fx - 50 * k, hy - 54 * k, fx + 50 * k, hy - 18 * k), fp(shade(col, .7)))  # cap / hat
            r_ = rnd.random()
            if r_ < .03:  # flag on a pole
                tx, ty = fx + 20 * k, fy - hh * 1.5; line(c, fx + 20 * k, fy - hh * .5, tx, ty, max(1, 14 * k), INK)
                fw, fh = 260 * k, 170 * k; c.drawRect(skia.Rect(tx, ty, tx + fw, ty + fh / 2), fp('#F2F0EA')); c.drawRect(skia.Rect(tx, ty + fh / 2, tx + fw, ty + fh), fp('#B8392E'))
                tri = skia.Path(); tri.moveTo(tx, ty); tri.lineTo(tx + fw * .45, ty + fh / 2); tri.lineTo(tx, ty + fh); tri.close(); c.drawPath(tri, fp('#2E4E8A'))
                c.drawRect(skia.Rect(tx, ty, tx + fw, ty + fh), ink(max(.6, 4 * k)))
            elif r_ < .05:  # blank hand-painted sign
                sx_, sy_ = fx, fy - hh * 1.35; line(c, fx, fy - hh * .5, sx_, sy_ + 60 * k, max(1, 12 * k), '#6A5A44')
                rect(c, sx_ - 120 * k, sy_ - 60 * k, sx_ + 120 * k, sy_ + 60 * k, '#E8E0CC', max(.6, 4 * k))
    c.drawRect(skia.Rect(-900, hz - 100, W + 900, hz + 20), fp(sky, 50, blur=26))
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    return dict(floor=1000, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, horizon=hz, cam_h=cam.ch,
                spots=[(700, 1000), (960, 1000), (1240, 1000)])


_street_flat = CS.set_prague_street


def set_prague_street(c, o):
    if o.get('view', 'persp') in CS.STREET_VIEWS: return _street_flat(c, o)
    return set_street_persp(c, o)


SETS.update(prague_street=LK._with_extras('prague_street', set_prague_street), square68=LK._with_extras('square68', set_square_persp),
            square68_flat=LK._with_extras('square68_flat', CS.set_square68))
LK.FLOORS.update(prague_street=980, square68=1000)
PERSP.update(prague_street=lambda sp: None if sp.get('view', 'persp') in CS.STREET_VIEWS else (float(sp.get('horizon', 520)), 1.6),
             square68=lambda sp: (float(sp.get('horizon', 500)), 1.6),
             kitchen60=lambda sp: (538.0, 1.6))  # side-on room: floor line y 1050 at 320 px/m
