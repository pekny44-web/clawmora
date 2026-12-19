"""12. 12. 2026 (Hranice, window 4 lacks L1-L4, his "Napsala jsi že tu chybí 12 věci tak je postupně dodělej" 13:47).

Set (side-on, figures on floor y 1050, 320 px per metre like wall61):
  "border53"  the Czechoslovak border strip of 1952-56 seen from the Czech forest edge at night (fakta F33, F34):
              ploughed control strip in front, then THREE fences receding - a near barbed-wire fence, the middle one
              electric (white insulators, taut wires, a faint live shimmer), a far barbed-wire fence - mines hidden in
              the ground between them, a wooden watchtower with a searchlight whose beam sweeps the strip, the Bavarian
              forest beyond. No insignia anywhere.
              o: time (night default; dusk, dawn, day), seed,
                 edge (default true): dark forest-edge trunks and branches framing the left and right of the near plane,
                 tower (default true), beam (default true at night / dawn): the searchlight sweeps; sweep = seconds per
                 sweep (9), phase = 0..1 offset, beam_at = x the beam rests on when sweep = 0,
                 guard: "watch" (a figure in the tower cabin, looking along the beam) | "away" (turned the other way) | none,
                 fence: "live" (default) | "down" (Dec 1989: posts standing, wire cut and sagging, no shimmer) | "gone"
                 (only stumps of posts: the closing image),
                 mines: "hidden" (default, nothing drawn) | "marked" (small dark mounds between the fences, for the
                 explaining shots) | "dug" (1956: open pits and spoil heaps),
                 weather: snow / fog are drawn by the engine's own weather layer (unchanged),
                 depth (13. 12., RM_FENCEDEPTH_OLD=1 = off): the live and the near fence are drawn as depth layers at their base y
                 (800 / 900): a figure standing or lying beyond a fence (feet above that y) is behind its wires.
Props (icons):
  "spark"    a short electric spark from a wire: white-orange burst at change_at (0.35 s), embers fall and fade (0.8 s).
             Use {"icon": "spark", "x": .., "y": .., "s": 1, "pop": false, "change_at": "<cue>"}.
  "stick"    a dry forest stick ~1.1 m (origin = the held end, pointing right).
  "cutters"  long-handled wire cutters ~0.6 m (origin = the end of the handles, jaws to the right).
Held: "holding": "stick" / "cutters" like any icon.
Nothing existing changes: new names only (no RM_*_OLD switch needed), as wall61 (10. 12.)."""
import math, os
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import look as LK
from . import curtain_sets as CS
from .props import ICONS
from .sets import SETS

FLOOR = 1050
PXM = 320.0
# the three fence planes: (base y, scale against the floor plane)
NEAR, MID, FAR = (900, .62), (800, .46), (720, .34)
TOWER_X = 1520


def _glow(w, v, a, blur):
    p = ink(w, v, a); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur)); return p


def _furrows(c, y0, y1, rnd, col, dark):
    """Ploughed earth between y0 and y1: horizontal furrows, darker and wider towards us."""
    c.drawRect(skia.Rect(-900, y0, W + 900, y1), fp(col))
    y = y0 + 6; k = 0
    while y < y1:
        g = (y - y0) / max(1.0, y1 - y0); step = 8 + 26 * g
        p = skia.Path(); p.moveTo(-900, y)
        for x in range(-900, W + 900, 120): p.quadTo(x + 60, y + rnd.uniform(-2, 2) * (1 + g * 3), x + 120, y)
        c.drawPath(p, ink(1.2 + 3.2 * g, dark, 150 + int(80 * g)))
        y += step; k += 1


def _post(c, x, base, s, col, h=1.9):
    rect(c, x - 9 * s, base - h * PXM * s, x + 9 * s, base, col, LW * .35 * max(.5, s))


def _barbed(c, base, s, a=255, sag=1.0, cut=None, spacing=330, wire='#2E2E2C'):
    """A barbed-wire fence on wooden posts in one plane: posts every `spacing` px (scaled), five strands."""
    col = '#6A5A44'
    xs = list(range(-120, W + 260, int(spacing * s * 1.6)))
    for x in xs: _post(c, x, base, s, col)
    for k in range(5):
        y = base - (.25 + k * .36) * PXM * s
        p = skia.Path(); p.moveTo(xs[0], y)
        for a0, a1 in zip(xs, xs[1:]):
            if cut is not None and a0 <= cut < a1:  # Dec 1989: the strand is cut here and hangs down
                p.quadTo((a0 + cut) / 2, y + 10 * s, cut - 6, y + (40 + 30 * k) * s); p.moveTo(cut + 6, y + (50 + 26 * k) * s)
                p.quadTo((cut + a1) / 2, y + 12 * s, a1, y); continue
            p.quadTo((a0 + a1) / 2, y + 10 * s * sag, a1, y)
        c.drawPath(p, ink(max(1.6, 3.2 * s), wire, a))
        for x in range(xs[0], xs[-1], max(14, int(40 * s))):
            if cut is not None and abs(x - cut) < 30: continue
            d = 5 * s + 1; c.drawLine(x - d, y - d, x + d, y + d, ink(max(1.2, 2.4 * s), wire, a)); c.drawLine(x - d, y + d, x + d, y - d, ink(max(1.2, 2.4 * s), wire, a))


def _live(c, base, s, t, live=True, cut=None, wcol='#4A4C50'):
    """The middle fence: taut smooth wires on posts with white ceramic insulators; live = a faint blue shimmer runs."""
    xs = list(range(-60, W + 260, int(300 * s * 1.6)))
    for x in xs: _post(c, x, base, s, '#5E5644', 2.2)
    for k in range(7):
        y = base - (.2 + k * .3) * PXM * s
        for x in xs: oval(c, x - 6 * s - 4, y - 4 * s - 3, x + 6 * s + 4, y + 4 * s + 3, '#F2F0E6', LW * .25)  # insulators
        if cut is not None:
            c.drawLine(xs[0], y, cut - 8, y + 30 * s, ink(max(1.4, 2.6 * s), wcol))
            c.drawLine(cut + 8, y + 40 * s, xs[-1], y, ink(max(1.4, 2.6 * s), wcol)); continue
        c.drawLine(xs[0], y, xs[-1], y, ink(max(1.4, 2.6 * s), wcol))
        if live:  # a soft glint travels along each wire - the current, read as "hum" (the sound is the ambience)
            u = (t * .35 + k * .17) % 1.0; gx = -60 + u * (W + 320)
            c.drawLine(gx - 120, y, gx + 120, y, _glow(3 * s + 1, '#BFE3FF', 70, 4))


def _mines(c, mode, rnd):
    if mode not in ('marked', 'dug'): return
    for _ in range(26):
        x = rnd.uniform(-40, W + 40); y = rnd.uniform(MID[0] + 14, NEAR[0] - 10); g = (y - MID[0]) / (NEAR[0] - MID[0]); r = 10 + 8 * g
        if mode == 'marked':
            c.drawOval(skia.Rect(x - r, y - r * .35, x + r, y + r * .35), fp('#3A2E24', 200))
        else:
            c.drawOval(skia.Rect(x - r * 1.4, y - r * .5, x + r * 1.4, y + r * .5), fp('#20180F', 230))  # open pit
            c.drawOval(skia.Rect(x + r * 1.2, y - r * .9, x + r * 3.2, y + r * .2), fp('#7A5E3E'))  # spoil heap


def _far_forest(c, time, rnd):
    col = dict(night='#16262E', dusk='#3E3A4E', dawn='#5E6670', day='#6E8E62')[time]
    y = FAR[0] - 70
    p = skia.Path(); p.moveTo(-900, FAR[0] + 10); p.lineTo(-900, y)
    x = -900
    while x < W + 900:
        h = rnd.uniform(40, 110); p.lineTo(x + 30, y - h); p.lineTo(x + 60, y); x += 60
    p.lineTo(W + 900, FAR[0] + 10); p.close(); c.drawPath(p, fp(col))


def _tower(c, time, guard):
    """Wooden watchtower on four legs at the far fence plane; cabin with a roof; searchlight on the cabin rail."""
    s = .2; base = FAR[0] - 8; x = TOWER_X;  # behind the far fence: ~8 m tall at this distance
    wood = '#6E5A40' if time != 'night' else '#3A3026'
    leg_h = 7.5 * PXM * s; top = base - leg_h
    for dx0, dx1 in ((-150, -80), (150, 80)):
        c.drawLine(x + dx0 * s, base, x + dx1 * s, top, ink(10 * s, wood))
    for k in range(1, 4):  # cross braces
        y = base - leg_h * k / 4; w0 = 150 - 70 * k / 4
        c.drawLine(x - w0 * s, y, x + (w0 - 18) * s, y - leg_h / 4, ink(5 * s, wood))
    cab = skia.Rect(x - 110 * s, top - 150 * s, x + 110 * s, top)
    c.drawRect(cab, fp(shade(wood, 1.15))); c.drawRect(cab, ink(LW * .4, '#1E1A14'))
    win = skia.Rect(x - 90 * s, top - 130 * s, x + 90 * s, top - 70 * s)
    c.drawRect(win, fp('#0E1418' if time == 'night' else '#8A9AA4'))
    if guard in ('watch', 'away'):  # a plain figure in the window: cap and shoulders, no insignia
        gx = x + (20 if guard == 'watch' else -10) * s
        c.drawOval(skia.Rect(gx - 30 * s, top - 82 * s, gx + 30 * s, top - 60 * s), fp('#3E4A3A'))  # shoulders
        circ(c, gx, top - 96 * s, 16 * s, '#C8A486' if time != 'night' else '#6A5446', 0)
        c.drawRect(skia.Rect(gx - 18 * s, top - 116 * s, gx + 18 * s, top - 104 * s), fp('#3E4A3A'))  # cap
        nx = gx + (10 if guard == 'watch' else -10) * s; c.drawCircle(nx, top - 96 * s, 3 * s, fp('#2A2018'))  # nose: which way he looks
    p = skia.Path(); p.moveTo(x - 140 * s, top - 150 * s); p.lineTo(x, top - 210 * s); p.lineTo(x + 140 * s, top - 150 * s); p.close()
    shape(c, p, shade(wood, .8), LW * .4)
    lamp = (x - 120 * s, top - 40 * s)
    c.drawRect(skia.Rect(lamp[0] - 20 * s, lamp[1] - 14 * s, lamp[0] + 14 * s, lamp[1] + 14 * s), fp('#2A2C30'))
    return lamp


NT_LEGS = 5.0  # m: the near tower's legs (the cabin and lamp stay in frame on the strip)


def _near_tower_lamp(x, base, k):
    return (x - 1.15 * k, base - NT_LEGS * k - .55 * k)


def _near_tower(c, time, x, base, k, guard=None):
    """13. 12. (his note 12. 12. 19:48 "věž v popředí", Muse ref hranice-hlidka/12): the watchtower near the camera, in front
    of the fences: four splayed legs (two seen) with X braces, a 2.4 m board cabin with a window rail and a hipped roof, the
    searchlight on the cabin corner. k = px per metre at its base. The guards walk in front of it, so it is theirs."""
    wood = '#6E5A40' if time != 'night' else '#3E3428'; dk = shade(wood, .7)
    top = base - NT_LEGS * k; hw0, hw1 = 1.6 * k, 1.05 * k
    for sx in (-1, 1): c.drawLine(x + sx * hw0, base, x + sx * hw1, top, ink(.22 * k, wood))
    for j in range(3):  # X braces between the legs, three bays
        y0 = base - NT_LEGS * k * j / 3; y1 = base - NT_LEGS * k * (j + 1) / 3
        w0 = hw0 + (hw1 - hw0) * j / 3; w1 = hw0 + (hw1 - hw0) * (j + 1) / 3
        c.drawLine(x - w0, y0, x + w1, y1, ink(.1 * k, dk)); c.drawLine(x + w0, y0, x - w1, y1, ink(.1 * k, dk))
    lad = skia.Path(); lad.moveTo(x + .3 * k, base); lad.lineTo(x + .3 * k, top)
    c.drawPath(lad, ink(.06 * k, dk))
    for j in range(14): yy = base - NT_LEGS * k * j / 14; c.drawLine(x + .3 * k, yy, x + .75 * k, yy, ink(.04 * k, dk))
    c.drawLine(x + .75 * k, base, x + .75 * k, top, ink(.06 * k, dk))
    cab = skia.Rect(x - 1.2 * k, top - 1.9 * k, x + 1.2 * k, top); c.drawRect(cab, fp(shade(wood, 1.12))); c.drawRect(cab, ink(LW * .5, '#1E1A14'))
    for j in range(1, 6): c.drawLine(x - 1.2 * k, top - 1.9 * k * j / 6, x + 1.2 * k, top - 1.9 * k * j / 6, ink(1.5, dk, 160))
    win = skia.Rect(x - 1.0 * k, top - 1.75 * k, x + 1.0 * k, top - 1.05 * k); c.drawRect(win, fp('#0E1418' if time == 'night' else '#7A8A94'))
    if guard in ('watch', 'away'):
        gx = x + (.2 if guard == 'watch' else -.2) * k
        c.drawOval(skia.Rect(gx - .3 * k, top - 1.2 * k, gx + .3 * k, top - .95 * k), fp('#2E3626'))
        circ(c, gx, top - 1.38 * k, .14 * k, '#6A5446' if time == 'night' else '#C8A486', 0)
        c.drawRect(skia.Rect(gx - .17 * k, top - 1.58 * k, gx + .17 * k, top - 1.48 * k), fp('#2E3626'))
    rf = skia.Path(); rf.moveTo(x - 1.55 * k, top - 1.9 * k); rf.lineTo(x, top - 2.7 * k); rf.lineTo(x + 1.55 * k, top - 1.9 * k); rf.close()
    shape(c, rf, shade(wood, .78), LW * .5)
    lx, ly = _near_tower_lamp(x, base, k)
    c.drawRect(skia.Rect(lx - .2 * k, ly - .16 * k, lx + .16 * k, ly + .16 * k), fp('#2A2C30')); c.drawRect(skia.Rect(lx - .2 * k, ly - .16 * k, lx + .16 * k, ly + .16 * k), ink(LW * .3, '#101010'))


def _beam(c, lamp, t, o, time):
    """The searchlight beam: a pale cone from the lamp to a bright pool on the strip; the pool sweeps left-right."""
    sweep = float(o.get('sweep', 9.0))
    if sweep > 0:
        u = ((t + float(o.get('phase', 0.0)) * sweep) / sweep) % 1.0; tx = 120 + (W - 240) * (.5 - .5 * math.cos(2 * math.pi * u))
    else: tx = float(o.get('beam_at', 700))
    ty = NEAR[0] + 40; a = 70 if time == 'night' else 34
    p = skia.Path(); p.moveTo(lamp[0], lamp[1] - 6); p.lineTo(tx - 160, ty); p.lineTo(tx + 160, ty); p.lineTo(lamp[0], lamp[1] + 6); p.close()
    c.drawPath(p, fp('#FFF6D8', a, blur=10))
    c.drawOval(skia.Rect(tx - 230, ty - 46, tx + 230, ty + 46), fp('#FFF6D8', a + 60, blur=16))
    c.drawCircle(lamp[0], lamp[1], 12, fp('#FFFBEA', 230, blur=4))


def _edge(c, time, rnd):
    """Forest-edge trunks framing the near plane (Pavel's side); darkest layer."""
    col = dict(night='#0C1416', dusk='#2A2630', dawn='#3A3E44', day='#4E5E3E')[time]
    for x, w in ((-40, 120), (110, 60), (1790, 110), (1700, 54)):
        c.drawRect(skia.Rect(x, -200, x + w, FLOOR + 60), fp(col))
    for x0, y0, x1, y1 in ((60, 120, 420, 40), (40, 300, 300, 260), (1780, 160, 1460, 70), (1800, 360, 1580, 330)):
        c.drawLine(x0, y0, x1, y1, ink(14, col)); c.drawLine((x0 + x1) / 2, (y0 + y1) / 2, (x0 + x1) / 2 + (x1 - x0) * .2, y1 - 50, ink(8, col))
    for _ in range(18):  # fern tufts on the forest floor
        x = rnd.choice((rnd.uniform(-20, 360), rnd.uniform(1560, 1940))); y = FLOOR + rnd.uniform(-10, 30)
        for k in range(5): c.drawLine(x, y, x + (k - 2) * 18, y - 50 - rnd.uniform(0, 30), ink(4, col))


def set_border53(c, o):
    time = CS._t(dict(o, time=o.get('time', 'night'))); rnd = random.Random(int(o.get('seed', 53))); lights, bulbs = [], []
    CS._sky(c, time, FAR[0])
    if time == 'night':
        for _ in range(60): c.drawCircle(rnd.uniform(0, W), rnd.uniform(0, 420), rnd.uniform(.8, 2.0), fp('#E8ECF4', rnd.randint(90, 200)))
    _far_forest(c, time, rnd)
    MP_.far_end(c)
    earth, dark = dict(night=('#3A3228', '#1C1812'), dusk=('#6A5440', '#3E3024'), dawn=('#7A6A58', '#4A3E30'), day=('#9A7A54', '#6A5236'))[time]
    _furrows(c, FAR[0] - 4, FLOOR + 80, rnd, earth, dark)
    c.drawRect(skia.Rect(-900, FLOOR + 20, W + 900, H + 400), fp(shade(earth, .8)))  # the forest floor where the figures stand
    fence = o.get('fence', 'live'); cut = o.get('cut_x', 980) if fence == 'down' else None
    wire = '#9A9C9E' if time == 'night' else ('#5A5A58' if time in ('dusk', 'dawn') else '#2E2E2C')
    tower = o.get('tower', True) and fence != 'gone'
    near_ = o.get('tower') == 'near' and fence != 'gone' and os.environ.get('RM_NEARTOWER_OLD') != '1'  # 13. 12.: tower=near (+ tower_x) = the tower by the camera
    lamp = _tower(c, time, o.get('guard')) if tower and not near_ else None
    if fence == 'gone':
        for base, s in (FAR, MID, NEAR):
            for x in range(-120, W + 260, int(330 * s * 1.6)): rect(c, x - 9 * s, base - .25 * PXM * s, x + 9 * s, base, '#6A5A44', LW * .3)
    else:
        _barbed(c, FAR[0], FAR[1], cut=cut, wire=wire)
    _mines(c, o.get('mines', 'hidden'), rnd)
    anim = []
    layers = []
    if fence != 'gone':
        live = fence == 'live'
        f_mid = lambda cc, t, live=live, cut=cut: _live(cc, MID[0], MID[1], t, live, cut, wire)
        f_near = lambda cc, t, cut=cut: _barbed(cc, NEAR[0], NEAR[1], cut=cut, wire=wire)
        if o.get('depth') and os.environ.get('RM_FENCEDEPTH_OLD') != '1':
            # 13. 12. (Hranice F3 defect 2): depth=1 - the live and the near fence are set layers at their base y, so a figure whose
            # feet are above that line (beyond the fence: ground= / prone ground=) is drawn behind its wires, one in front over them
            layers += [(MID[0], f_mid), (NEAR[0], f_near)]
        else:
            anim.append(f_mid); anim.append(f_near)
    if near_:
        # on the strip just in front of the live fence (y 808): whole in frame, 3.4x the far tower, between the live and the near
        # barbed fence (drawn after the one, before the other); px/m from the ground plane (horizon 655)
        tx_, tb_ = float(o.get('tower_x', 1480)), 790.0; tk_ = PXM * (tb_ - 655.0) / 395.0
        anim.insert(1 if fence != 'gone' else 0, lambda cc, t, tx_=tx_: _near_tower(cc, time, tx_, tb_, tk_, o.get('guard')))
        lamp = _near_tower_lamp(tx_, tb_, tk_)
    if lamp is not None and o.get('beam', time in ('night', 'dawn')):
        anim.append(lambda cc, t, lamp=lamp: _beam(cc, lamp, t, o, time))
        bulbs.append((lamp[0], lamp[1], 120, '#FFF6D8', 90))
    if o.get('edge', True): anim.append(lambda cc, t: _edge(cc, time, random.Random(int(o.get('seed', 53)) + 1)))
    amb = CS.AMB.get(time, CS.AMB['night'])
    out_ = dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, outdoor=True, windows=[], anim=anim,
                spots=[(520, FLOOR), (960, FLOOR), (1400, FLOOR)], doors=[], exit_x=2100)
    if layers: out_['layers'] = layers
    return out_


# ---------------------------------------------------------------- props
def ic_spark(c, t, o):
    """Electric spark at change_at: white-orange burst 0.35 s, then embers fall and fade by 0.8 s. Origin = the touch point."""
    u = float(o.get('since', 99)) + .35
    if u < 0 or u > 1.2: return
    rnd = random.Random(int(o.get('seed', 7)))
    if u < .35:
        k = 1 - u / .35
        c.drawCircle(0, 0, 60 * k + 20, fp('#FFE9B0', int(200 * k), blur=18))
        for i in range(10):
            a = rnd.uniform(0, 2 * math.pi); L = rnd.uniform(40, 110) * (0.6 + .4 * k)
            p = skia.Path(); p.moveTo(0, 0); mx, my = math.cos(a) * L * .5 + rnd.uniform(-10, 10), math.sin(a) * L * .5 + rnd.uniform(-10, 10)
            p.lineTo(mx, my); p.lineTo(math.cos(a) * L, math.sin(a) * L); c.drawPath(p, ink(3.4, '#FFFFFF', int(255 * k)))
            c.drawPath(p, _glow(8, '#FF9A3A', int(120 * k), 3))
        c.drawCircle(0, 0, 10, fp('#FFFFFF', int(255 * k)))
    for i in range(12):  # embers
        vx = rnd.uniform(-90, 90); vy = rnd.uniform(-120, -20); g = 420.0
        x = vx * u; y = vy * u + .5 * g * u * u; a = max(0.0, 1 - u / 1.2)
        c.drawCircle(x, y, 3, fp('#FFB24A', int(230 * a)))


def ic_stick(c, t, o):
    """A dry forest stick ~1.1 m; origin = the held end, pointing right (s .24 when held ~ true size at 320 px/m)."""
    col = o.get('col', '#7A5E3E'); L = float(o.get('L', 1400))
    p = skia.Path(); p.moveTo(0, 0); p.quadTo(L * .4, -18, L * .7, -6); p.quadTo(L * .85, 0, L, -14)
    c.drawPath(p, ink(26, '#2A2018')); c.drawPath(p, ink(18, col))
    c.drawLine(L * .45, -14, L * .55, -70, ink(12, '#2A2018')); c.drawLine(L * .45, -14, L * .55, -70, ink(7, col))  # side twig


def ic_cutters(c, t, o):
    """Long-handled wire cutters ~0.6 m; origin = the end of the handles, jaws to the right."""
    steel = '#5A5E64'; grip = o.get('col', '#B0382E')
    for dy in (-14, 14):
        c.drawLine(0, dy * 2.2, 520, dy * .5, ink(22, '#1E1E20')); c.drawLine(0, dy * 2.2, 520, dy * .5, ink(16, steel))
        c.drawLine(0, dy * 2.2, 210, dy * 1.6, ink(26, '#1E1E20')); c.drawLine(0, dy * 2.2, 210, dy * 1.6, ink(20, grip))
    circ(c, 540, 0, 22, steel, LW * .4)
    p = skia.Path(); p.moveTo(540, -16); p.lineTo(690, -6); p.lineTo(560, 4); p.close(); shape(c, p, '#3E4248', LW * .35)
    p = skia.Path(); p.moveTo(540, 16); p.lineTo(690, 6); p.lineTo(560, -4); p.close(); shape(c, p, '#3E4248', LW * .35)


ICONS.update(spark=ic_spark, stick=ic_stick, cutters=ic_cutters)
HELD_END = {"stick", "cutters"}  # 12. 12. (task 4): origin = the held end, pointing right: held at the fist, pointing where the figure faces
SETS['border53'] = LK._with_extras('border53', set_border53)
LK.FLOORS.update(border53=FLOOR)


# 12. 12. 2026 (Hranice, his note 19:48 + Muse reference hranice-hlidka/06): a long bolt-action rifle (98N / vz. 24 family,
# documented in PS companies 1953 by Muse's sources - unverified) with its leather sling, side view, muzzle right, origin =
# the middle; L = overall length in px. Slung on a figure by engine/shots.py ("holding": "rifle_sling").
def rifle98(c, L, wood='#8A5430', metal='#3A3C40', strap='#6A4224'):
    k = L / 1100.0
    def P(pts):
        q = skia.Path(); q.moveTo(pts[0][0] * k, pts[0][1] * k)
        for x, y in pts[1:]: q.lineTo(x * k, y * k)
        q.close(); return q
    stock = P([(-550, -6), (-300, -22), (-210, -26), (-150, -16), (300, -16), (420, -12), (420, 6), (-140, 10), (-200, 30), (-300, 34), (-550, 48)])
    barrel = P([(-170, -30), (550, -22), (550, -12), (-170, -14)])
    bolt = P([(-160, -42), (-90, -42), (-90, -28), (-160, -28)])
    c.drawPath(barrel, fp(metal)); c.drawPath(barrel, ink(max(1.5, 3 * k), '#141414'))
    c.drawPath(stock, fp(wood)); c.drawPath(stock, ink(max(1.5, 3 * k), '#141414'))
    c.drawPath(bolt, fp(metal)); c.drawPath(bolt, ink(max(1.2, 2.4 * k), '#141414'))
    for x0, x1 in ((-20, -2), (260, 278)): c.drawRect(skia.Rect(x0 * k, -18 * k, x1 * k, 8 * k), fp(metal))
    sl = skia.Path(); sl.moveTo(-420 * k, 40 * k); sl.quadTo(-60 * k, 150 * k, 300 * k, 10 * k)
    c.drawPath(sl, ink(max(2.0, 9 * k), strap))


ICONS.update(rifle98=lambda c, t, o: rifle98(c, 1100 * float(o.get('k', .5))), rifle_sling=lambda c, t, o: None)  # rifle_sling: drawn on the back by shots.py, nothing in the hand

