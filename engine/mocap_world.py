"""Things in the world that a mocap clip's hands work on (14 Dec 2026, his "Jj" 20:35; references/mocap-verbs.md "World things").

A clip verb may carry "world": <name> (verbs.json, or world= in the act recipe). The thing stands on the floor in front of the
figure, fixed in the set, and the moving part follows the clip's hand, so the movement reads without inventing a new pose:
  lever : a floor lever (pedestal + rod); the rod turns about its pivot toward the grip hand   (Pulling_Lever)
  chest : a wooden chest 0.7 x 0.5 m with a hinged lid; the lid's free edge follows the hand that reaches it (Opening_A_Lid)
15 Dec 2026 (his "Vsechny" 00:48: types / writes / drives sat on air) - seated clips get what they sit at, placed from the
clip's own hips and hands (measured: Typing hips 0.58 m high 0.43 m behind the ankles, hands 0.71 m; Writing 0.63 / 0.36 /
0.73; Driving 0.62 / 0.53, hands 0.90 m, 0.22 m behind the ankles):
  typewriter : a chair behind the figure, a table in front, a typewriter under the hands             (Typing)
  desk       : a chair, a table and a sheet of paper under the hands                                (Writing)
  wheel      : a car seat behind, a steering wheel on its column in front of the hands               (Driving)
  stairs     : three plain concrete steps 0.31 / 0.55 / 0.80 m the clip climbs (CMU 01_02 x 0.056 m a unit)  (climbs)
  ledge      : a block 0.78 m high behind the start, the edge he jumps off (Landing starts in the air)  (jumps down)
The chair / seat, the steps and the ledge are drawn BEHIND the figure (behind()), the table / wheel in front of it (front()); placed along the clip's
forward axis projected at the figure's body angle (the way bvh.proj does), so a figure at 3/4 gets a foreshortened table.
Drawn after the figure, the gripping hands drawn again on top (engine/shots.py). Units: 1 m = U drawing units, the crate body of
200 units = 0.6 m. "world_dx": metres in front of the feet (default per thing), "world_hand": r | l.
RM_BVHWORLD_OLD=1 = nothing drawn (as before)."""
import math
import os
import skia
from .kit import fp, ink, rect, circ, shade, LW

U = 200.0 / .6  # drawing units per metre
WORLD = {'lever': {'dx': .42}, 'chest': {'dx': .35}, 'typewriter': {'dx': 0.0}, 'desk': {'dx': 0.0}, 'wheel': {'dx': 0.0}, 'stairs': {'dx': 0.0}, 'ledge': {'dx': 0.0}}
# seated things, metres along the clip's forward axis from the anchor (the feet) and up from the floor (measured, see above)
SEAT = {'typewriter': dict(seat=.47, back=-.43, desk=.62, near=-.02, far=.55, hands=.05),
        'desk': dict(seat=.50, back=-.36, desk=.66, near=.0, far=.60, hands=.10),
        'wheel': dict(seat=.50, back=-.36, wheel=(.90, -.10), car=True),
        'stairs': dict(steps=((.31, .10, .36), (.55, .36, .60), (.80, .60, 1.30))),  # (top m, from m, to m) along the forward axis
        'ledge': dict(top=.78, edge=-.10, back=-1.0)}
MCLIP = .975  # a Mixamo actor is ~1.80 m, the engine's figure 1.75 m  # default distance of the thing's middle in front of the feet (m)


def on():
    return os.environ.get('RM_BVHWORLD_OLD') != '1'


def anchor(name, x, y, ppm, sg, mc):
    """Screen point under the thing's middle: (x, y) = the figure's feet, ppm = pixels per metre, sg = +1 facing right."""
    dx = float(mc.get('world_dx', WORLD[name]['dx']))
    return x + sg * dx * ppm, y


def _local(p, ax, ay, sg, k):
    """a point in the caller's coordinates (charfmt.hand_at) -> the thing's drawing units"""
    return (p[0] - ax) / (sg * k), (p[1] - ay) / k


def lever(c, ax, ay, ppm, sg, hand):
    """Floor lever: a cast pedestal 0.55 m high with a quadrant on top; the rod (0.75 m) points from the pivot toward the hand,
    within 15-165 deg of the floor on the figure's side, so a hand far away never drags it through the floor."""
    k = ppm / U; c.save(); c.translate(ax, ay); c.scale(sg * k, k)  # local: +x = away from the figure, y down, 1 m = U
    piv = (0.0, -.55 * U)
    c.drawOval(skia.Rect(-70, -8, 70, 10), fp((0, 0, 0), 60, blur=6))
    p = skia.Path(); p.moveTo(-55, 0); p.lineTo(-34, piv[1] + 20); p.lineTo(34, piv[1] + 20); p.lineTo(55, 0); p.close()
    c.drawPath(p, fp('#5C6A5E')); c.drawPath(p, ink(LW * .6))
    rect(c, -62, -16, 62, 0, '#4A564C', LW * .5)  # foot plate
    for bx in (-44, 44): circ(c, bx, -8, 5, '#9AA09A', LW * .25)  # bolts
    q = skia.Path(); q.addArc(skia.Rect(-70, piv[1] - 70, 70, piv[1] + 70), 180, 180)
    c.drawPath(q, ink(14, '#3E4840')); c.drawPath(q, ink(3, '#2A302C'))  # the notched quadrant the rod moves along
    if hand is not None:
        hx_, hy_ = _local(hand, ax, ay, sg, k)
        ang = math.degrees(math.atan2(-(hy_ - piv[1]), hx_ - piv[0]))
        if ang < 0: ang = 165.0 if ang < -90 else 15.0  # below the pivot: lying flat on that side
    else: ang = 60.0
    ang = max(15.0, min(165.0, ang)); a = math.radians(ang); L = .75 * U
    ex, ey = piv[0] + L * math.cos(a), piv[1] - L * math.sin(a)
    c.drawLine(piv[0], piv[1], ex, ey, ink(16, '#22262A')); c.drawLine(piv[0], piv[1], ex, ey, ink(9, '#565E64'))
    c.drawLine(piv[0], piv[1], ex, ey, ink(2, '#8A9298'))  # sheen
    circ(c, ex, ey, 15, '#B8342C', LW * .5)  # red knob
    circ(c, piv[0], piv[1], 14, '#3A4240', LW * .5); circ(c, piv[0], piv[1], 5, '#9AA09A', 0)  # pivot
    c.restore()


def chest(c, ax, ay, ppm, sg, open_=None, clip_t=0.0):
    """Wooden chest 0.7 m long, 0.5 m high (planks, iron corners), the lid hinged on the far top edge. The lid opens by the
    clip's own time: open_ = (clip second it starts to lift, clip second it is fully up, degrees), eased between (looked-at
    sheets give the seconds: the free edge then meets the hands). Without open_ the lid stays shut."""
    k = ppm / U; c.save(); c.translate(ax, ay); c.scale(sg * k, k)
    W, H = .7 * U, .5 * U; x0, x1 = -W / 2, W / 2; col = '#8E6E48'
    c.drawOval(skia.Rect(x0 - 12, -8, x1 + 12, 10), fp((0, 0, 0), 70, blur=8))
    rect(c, x0, -H, x1, 0, col, LW * .55)
    for j in range(3): rect(c, x0, -H + j * H / 3, x1, -H + (j + 1) * H / 3 - 4, shade(col, 1.06 - .05 * j), LW * .3)
    for xx in (x0, x1 - 16): rect(c, xx, -H, xx + 16, 0, '#4A4C4E', LW * .3)  # iron corners
    rect(c, -14, -H + 8, 14, -H + 40, '#B8A24A', LW * .3)  # hasp
    hx, hy = x1, -H  # the hinge: the far top edge (local -x faces the figure)
    L = W; ang = 0.0
    if open_:
        a0, a1, mx = float(open_[0]), float(open_[1]), float(open_[2]) if len(open_) > 2 else 85.0
        u = max(0.0, min(1.0, (clip_t - a0) / max(1e-3, a1 - a0))); ang = max(0.0, min(110.0, mx * u * u * (3 - 2 * u)))
    a = math.radians(ang); T = 16.0
    ex, ey = hx - L * math.cos(a), hy - L * math.sin(a)  # the lid's free edge
    nx, ny = -math.sin(a) * T, math.cos(a) * T
    if ang > 6: rect(c, x0 + 6, hy - 6, x1 - 6, hy + 14, '#33251A', 0)  # the dark inside
    lid = skia.Path(); lid.moveTo(hx, hy); lid.lineTo(ex, ey); lid.lineTo(ex - nx, ey - ny); lid.lineTo(hx - nx, hy - ny); lid.close()
    c.drawPath(lid, fp(shade(col, 1.12))); c.drawPath(lid, ink(LW * .5))
    c.restore()


def _fwd(ab):
    """screen x of 1 m along the clip's forward axis at body angle ab (deg, signed as ps['body']); bvh.proj: forward * sin"""
    return math.sin(math.radians(ab))


def behind(name, c, x, y, ppm, ab):
    """The chair / car seat under the clip's hips, drawn before the figure. (x, y) = the figure's feet, ppm = px per metre."""
    if name not in SEAT: return
    g = SEAT[name]; f = _fwd(ab) * ppm * MCLIP; k = ppm * MCLIP
    if 'steps' in g or 'top' in g:  # concrete steps / a ledge: blocks standing on the floor, top face lighter, ink edges
        sd = 1.0 if f >= 0 else -1.0; col = '#8C8A84'
        blocks = [(h, a, b) for h, a, b in g['steps']] if 'steps' in g else [(g['top'], g['back'], g['edge'])]
        for h, a, b in blocks:
            x0, x1 = x + a * f, x + b * f
            if abs(x1 - x0) < .12 * k: x1 = x0 + sd * .12 * k  # a step never thinner than its tread seen from the front
            lo, hi = min(x0, x1), max(x0, x1); ty = y - h * k
            c.drawRect(skia.Rect(lo - 6, y - 4, hi + 10, y + 8), fp((0, 0, 0), 50, blur=6))
            rect(c, lo, ty, hi, y, col, LW * .6)
            rect(c, lo, ty, hi, ty + .035 * k, shade(col, 1.18), LW * .4)  # the tread / top edge catches the light
        return
    bx = x + g['back'] * f; sy = y - g['seat'] * k; sd = 1.0 if f >= 0 else -1.0
    half = max(.12 * k, abs(.22 * f))  # the seat's depth seen at this angle (never thinner than its front)
    col = '#5A4632' if g.get('car') else '#8A5A36'
    if g.get('car'):  # a car seat: a padded cushion and a tall raked back with a head rest, on a dark floor rail
        rect(c, bx - half - .02 * k, y - .10 * k, bx + half, y, '#2E3234', LW * .4)
        rect(c, bx - half, sy - .02 * k, bx + half, y - .10 * k, '#3E4246', LW * .4)
        p = skia.Path(); p.addRoundRect(skia.Rect(bx - half, sy - .07 * k, bx + half, sy + .05 * k), 10, 10)
        c.drawPath(p, fp(col)); c.drawPath(p, ink(LW * .6))
        rx0 = bx - sd * half; q = skia.Path(); q.moveTo(rx0 - sd * .02 * k, sy); q.lineTo(rx0 - sd * .14 * k, sy - .62 * k)
        q.lineTo(rx0 + sd * .04 * k, sy - .64 * k); q.lineTo(rx0 + sd * .10 * k, sy); q.close()
        c.drawPath(q, fp(shade(col, 1.08))); c.drawPath(q, ink(LW * .6))
        rect(c, rx0 - sd * .16 * k - .06 * k, sy - .80 * k, rx0 - sd * .16 * k + .07 * k, sy - .66 * k, shade(col, 1.1), LW * .5, r=8)
        return
    for lx in (bx - half * .85, bx + half * .85):  # a plain wooden kitchen / office chair
        c.drawLine(lx, sy, lx + (lx - bx) * .06, y, ink(9 * k / 400 + 4))
        c.drawLine(lx, sy, lx + (lx - bx) * .06, y, ink(9 * k / 400, shade(col, .9)))
    rect(c, bx - half, sy - .025 * k, bx + half, sy + .02 * k, col, LW * .6, r=5)
    ex = bx - sd * half * .9  # the back rises from the seat's rear edge
    c.drawLine(ex, sy, ex - sd * .03 * k, sy - .46 * k, ink(.05 * k + 3)); c.drawLine(ex, sy, ex - sd * .03 * k, sy - .46 * k, ink(.05 * k, col))
    rect(c, ex - sd * .03 * k - .035 * k, sy - .48 * k, ex - sd * .03 * k + .035 * k, sy - .30 * k, shade(col, 1.06), LW * .5, r=5)


def front(name, c, x, y, ppm, ab, hands=()):
    """The table + typewriter / paper, or the steering wheel, drawn after the figure; the clip's hands drawn again on top."""
    if name not in SEAT or 'steps' in SEAT[name] or 'top' in SEAT[name]: return
    g = SEAT[name]; f = _fwd(ab) * ppm * MCLIP; k = ppm * MCLIP; sd = 1.0 if f >= 0 else -1.0
    hs = [h for h in hands if h is not None]
    hm = (sum(h[0] for h in hs) / len(hs), sum(h[1] for h in hs) / len(hs)) if hs else None  # where the hands were drawn
    if 'wheel' in g:
        wy, wf = g['wheel']; wx = x + wf * f; cy = y - wy * k; R = .19 * k
        if hm: wx, cy = hm[0] + sd * .03 * k, hm[1]  # the rim is where the hands hold it
        rx = max(.05 * k, R * abs(math.cos(math.radians(ab))))  # the wheel faces the driver: an edge seen in profile
        dx = x + (wf + .55) * f; dy = y - .70 * k  # the column goes forward and down into the dashboard
        c.drawLine(wx, cy, dx, dy, ink(.05 * k + 3)); c.drawLine(wx, cy, dx, dy, ink(.05 * k, '#3A3E42'))
        rect(c, dx - sd * .05 * k, dy - .10 * k, dx + sd * .35 * k, dy + .06 * k, '#2E3234', LW * .5, r=6)  # a stub of dashboard
        c.drawOval(skia.Rect(wx - rx, cy - R, wx + rx, cy + R), ink(.035 * k + 3)); c.drawOval(skia.Rect(wx - rx, cy - R, wx + rx, cy + R), ink(.035 * k, '#2A2D30'))
        circ(c, wx, cy, .03 * k, '#4A4E52', LW * .4)
    else:
        hx = x + g['hands'] * f; ty = y - g['desk'] * k
        if hm:  # the keys / the paper under the drawn hands: the table top just below them
            hx = hm[0]; ty = hm[1] + (.10 if name == 'typewriter' else .03) * k
        x0, x1 = hx - sd * .22 * k, hx + sd * max(.30 * k, abs(.45 * f)); lo, hi = min(x0, x1), max(x0, x1)
        col = '#7A5A3C'
        for lx in (x1 - sd * .04 * k,):  # the far leg (the near one is behind his knees)
            c.drawLine(lx, ty, lx, y, ink(.05 * k + 3)); c.drawLine(lx, ty, lx, y, ink(.05 * k, shade(col, .85)))
        rect(c, lo - .02 * k, ty - .02 * k, hi + .02 * k, ty + .03 * k, col, LW * .6, r=4)
        if name == 'typewriter':  # a dark body under the hands, a roller and a sheet standing up behind the keys
            rect(c, hx - .16 * k, ty - .11 * k, hx + .16 * k, ty - .02 * k, '#2C3034', LW * .5, r=8)
            rect(c, hx - .18 * k, ty - .15 * k, hx + .18 * k, ty - .11 * k, '#1E2124', LW * .4, r=6)
            rect(c, hx - .10 * k + sd * .06 * k, ty - .30 * k, hx + .10 * k + sd * .06 * k, ty - .14 * k, '#F2EEE2', LW * .4)
        else:  # a sheet of paper lying flat (seen edge on, so a thin pale slab) and a pen tray
            rect(c, hx - .14 * k, ty - .025 * k, hx + .14 * k, ty - .015 * k, '#F2EEE2', LW * .3)
    from . import charfmt as _CF
    for h in hands:
        if h is not None: _CF.redraw_hand(c, *h)
