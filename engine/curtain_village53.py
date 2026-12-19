"""12. 12. 2026 (Hranice, window 4 lacks L5, L9, L10, L12, his "postupně dodělej" 13:47).

Sets (side-on, floor y 1050, 320 px per metre like wall61 / border53; the shared "forest" stays as it was):
  "woods53"   Bohemian Forest 1953, period and plain (no mushrooms, no logs to sit on): spruce trunks in three planes, moss,
              ferns. o: time (day default; dusk, dawn, night), road (true: a dirt forest road with ruts across the floor -
              the motorbike and the guide's path), meadow (true: open wet meadow, the trees only far behind and at the
              edges - "the last stretch", Bavaria at dawn), seed.
  "village53" a border-zone village street 1953: whitewashed cottages with small windows and tiled roofs, picket fence,
              well, woodpile, dirt road. o: time (day default), empty (true: the evacuated village - shutters nailed,
              broken panes, weeds, no smoke, one door swings), seed.
  "lodge53"   a forester's lodge inside: log walls, small window to the forest, plank door right, table with an oil lamp
              (flickers), bench, iron stove left (glow), generic antlers and a hat on a peg. o: time (night default), seed.
Prop "chair" (13. 12., Hranice row 82 "an empty chair"): a plain wooden chair, origin = the floor under it, 400 units / m like
the vehicles (s .8 at 320 px/m). o: color, face (1 = back on the left).
Prop "window_glow" (13. 12., "the village wakes"): a lamp lit behind a cottage window, origin = the window's centre (village53
windows are 112 x 128 px: centres x 57, 171, 670, 772, 1300, 1420, y 608; since 13. 12. the cottages are at .6 / floor 900:
windows 134 px, centres x 68, 182, 681, 783, 1311, 1431, y 573 - use *1.2), dark before its cue word, warm fade-in after.
Nothing existing changes: new names only (no RM_*_OLD switch needed)."""
import math
import os
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import look as LK
from . import curtain_sets as CS
from .sets import SETS

FLOOR = 1050
PXM = 320.0
TONES = dict(  # far trees, mid trees, near trunks, ground
    day=('#7E9A7A', '#4E6E48', '#5A4630', '#6E7A46'), dusk=('#6E6476', '#4A4656', '#3A2E2A', '#4E4A3A'),
    dawn=('#9AA2AA', '#6E7A72', '#4A3E34', '#6A6E56'), night=('#1E2E36', '#16242A', '#101A1C', '#1E2620'))


def _spruce(c, x, base, h, col):
    """A spruce: a thin trunk and stacked drooping tiers."""
    c.drawRect(skia.Rect(x - h * .018, base - h, x + h * .018, base), fp(shade(col, .7)))
    for k in range(7):
        y = base - h + k * h * .13; w = h * (.06 + k * .045)
        p = skia.Path(); p.moveTo(x, y - h * .05); p.lineTo(x + w, y + h * .1); p.lineTo(x - w, y + h * .1); p.close(); c.drawPath(p, fp(col))


def _woods(c, o, time, rnd):
    far, mid, near, gr = TONES[time]
    CS._sky(c, time, 760)
    if time == 'night':
        for _ in range(50): c.drawCircle(rnd.uniform(0, W), rnd.uniform(0, 380), rnd.uniform(.8, 1.8), fp('#E8ECF4', rnd.randint(80, 190)))
    meadow = o.get('meadow')
    for k in range(34 if not meadow else 40):  # far tree line
        x = -100 + k * 62 + rnd.uniform(-20, 20); _spruce(c, x, 760, rnd.uniform(160, 260), far)
    MP_.far_end(c)
    c.drawRect(skia.Rect(-900, 760, W + 900, H + 400), fp(gr))
    if meadow:
        for _ in range(140):  # tussocks of wet grass
            x = rnd.uniform(-40, W + 40); y = rnd.uniform(780, FLOOR + 30); h = 8 + 30 * (y - 760) / 300
            for d in (-1, 0, 1): c.drawLine(x, y, x + d * h * .4, y - h, ink(2.2, shade(gr, 1.2 if time != 'night' else .8)))
        xs = ((-60, 520), (1760, 560))
    else:
        xs = tuple((x, rnd.uniform(560, 760)) for x in range(-40, W + 80, 230))
        for x, h in xs: _spruce(c, x + rnd.uniform(-40, 40), 840, h, mid)
    if o.get('road'):
        c.drawRect(skia.Rect(-900, 930, W + 900, FLOOR + 40), fp(shade(gr, .82)))
        for y in (962, 1020): c.drawLine(-900, y, W + 900, y + rnd.uniform(-4, 4), ink(10, shade(gr, .62)))
    for x0 in ((-30, 1790) if not meadow else (-60,)):  # near trunks framing the frame
        c.drawRect(skia.Rect(x0, -200, x0 + 130, FLOOR + 40), fp(near)); c.drawRect(skia.Rect(x0, -200, x0 + 130, FLOOR + 40), ink(LW * .4, shade(near, .6)))
        for k in range(9): c.drawLine(x0 + 20 + k * 12, -200, x0 + 18 + k * 12, FLOOR + 30, ink(2, shade(near, .8), 120))
    for _ in range(14):  # ferns in front
        x = rnd.uniform(-20, W + 20); y = FLOOR + rnd.uniform(0, 30)
        for k in range(6): c.drawLine(x, y, x + (k - 2.5) * 20, y - 40 - rnd.uniform(0, 30), ink(4, shade(gr, .7)))


def set_woods53(c, o):
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 531)))
    _woods(c, o, time, rnd)
    rays = []
    if time in ('day', 'dawn') and not o.get('meadow'):
        for k in range(4):
            ray = skia.Path(); x0 = 600 + k * 220; ray.moveTo(x0, -100); ray.lineTo(x0 + 60, -100); ray.lineTo(x0 - 260, 1080); ray.lineTo(x0 - 380, 1080); ray.close()
            c.drawPath(ray, fp('#FFF1C8' if time == 'day' else '#FFD8A8', 22, blur=16))
    amb = CS.AMB.get(time, CS.AMB['day'])
    return dict(floor=FLOOR, ambient=amb, lights=[], bulbs=[], outdoor=True, windows=[], anim=[],
                spots=[(520, FLOOR), (960, FLOOR), (1400, FLOOR)], doors=[], exit_x=2100)


def _cottage(c, x0, w, empty, time, rnd, anim, k, F=880, sc=.5):
    """A cottage set back behind the gardens: its own floor F and scale sc (a farther plane)."""
    P = PXM * sc
    wall = '#E8E2D2' if time != 'night' else '#6A6E7A'; roof = '#A4523A' if time != 'night' else '#4A3036'
    top = F - 3.0 * P; rect(c, x0, top, x0 + w, F, wall, LW * .6)
    p = skia.Path(); p.moveTo(x0 - 30, top); p.lineTo(x0 + w / 2, top - 1.9 * P); p.lineTo(x0 + w + 30, top); p.close(); shape(c, p, roof, LW * .6)
    for j in range(int(w // 60)): c.drawLine(x0 - 10 + j * 60, top, x0 + w / 2, top - 1.9 * P, ink(1.5, shade(roof, .8), 120))
    cx = x0 + w * .72; rect(c, cx, top - 1.6 * P, cx + 40, top - .9 * P, '#B8A890', LW * .4)  # chimney
    for wx in (x0 + w * .16, x0 + w * .46):
        wr = skia.Rect(wx, top + .9 * P, wx + .7 * P, top + 1.7 * P)
        lit = (not empty) and time in ('night', 'dusk') and rnd.random() < .6
        c.drawRect(wr, fp('#F2D58A' if lit else ('#3A4048' if not empty else '#22262A'))); c.drawRect(wr, ink(LW * .4))
        if empty:  # nailed shutter boards across a broken pane
            for d in (-12, 12): c.drawLine(wr.left() - 10, wr.top() + wr.height() / 2 + d, wr.right() + 10, wr.top() + wr.height() / 2 - d * 2, ink(14, '#7A6448'))
            c.drawLine(wr.left() + 10, wr.top() + 10, wr.left() + 40, wr.top() + 30, ink(2, '#C8CCD0'))
        else:
            c.drawLine(wr.left() + wr.width() / 2, wr.top(), wr.left() + wr.width() / 2, wr.bottom(), ink(5)); c.drawLine(wr.left(), wr.top() + wr.height() / 2, wr.right(), wr.top() + wr.height() / 2, ink(5))
    dx = x0 + w * .78 - .45 * P; dr = (dx, F - 2.0 * P, dx + .9 * P, F)
    rect(c, *dr, '#6E5438', LW * .5)
    if empty and k == 0:  # one door swings in the wind (the thing that moves in an aftermath shot)
        def door(cc, t, dr=dr):
            a = .35 + .25 * math.sin(t * 1.3) + .08 * math.sin(t * 3.1)
            cc.drawRect(skia.Rect(dr[0], dr[1], dr[2], dr[3]), fp('#0E0C0A'))
            pth = skia.Path(); x_ = dr[0] + (dr[2] - dr[0]) * (1 - a)
            pth.moveTo(dr[0], dr[1]); pth.lineTo(x_, dr[1] + 30 * a); pth.lineTo(x_, dr[3] - 20 * a); pth.lineTo(dr[0], dr[3]); pth.close(); shape(cc, pth, '#6E5438', LW * .5)
        anim.append(door)
    elif not empty:
        def smoke(cc, t, cx=cx, top=top):
            for j in range(6):
                u = (t * .25 + j / 6) % 1.0; cc.drawCircle(cx + 20 + u * 90, top - 1.6 * P - u * 260, 18 + 30 * u, fp('#D8D8D4', int(120 * (1 - u)), blur=8))
        anim.append(smoke)
    if empty:
        for _ in range(16): x = rnd.uniform(x0, x0 + w); c.drawLine(x, F, x + rnd.uniform(-10, 10), F - rnd.uniform(30, 80), ink(3, '#6E7A46'))  # weeds


def set_village53(c, o):
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 532))); anim = []; empty = bool(o.get('empty'))
    CS._sky(c, time, 700)
    far = TONES[time][0]
    for k in range(34): _spruce(c, -100 + k * 62 + rnd.uniform(-20, 20), 700, rnd.uniform(140, 240), far)  # the forest behind the village
    MP_.far_end(c)
    c.drawRect(skia.Rect(-900, 700, W + 900, H + 400), fp('#8A9A5E' if time == 'day' else shade(TONES[time][3], 1.0)))
    cf_, cs_ = (880, .5) if os.environ.get('RM_VILLAGESCALE_OLD') == '1' else (900, .6)  # 13. 12. (Hranice F3 defect 5): at half scale the
    # cottages read smaller than Pavel and the motorbike; .6 on a nearer plane gives a 2 m door ~385 px against his 560 px
    for x0, w in ((-60, 380), (560, 340), (1180, 400)): _cottage(c, x0, w, empty, time, rnd, anim, int(x0 > 0) + int(x0 > 1000), F=cf_, sc=cs_)
    for x in range(-40, W + 60, 44):  # picket fence in front of the gardens
        if empty and rnd.random() < .25: continue
        rect(c, x, FLOOR - .9 * PXM + (30 if empty and rnd.random() < .3 else 0), x + 16, FLOOR - 20, '#C8B898' if time != 'night' else '#4A4440', LW * .3)
    c.drawLine(-40, FLOOR - .6 * PXM, W + 60, FLOOR - .6 * PXM, ink(10, '#A8987A' if time != 'night' else '#3A3430'))
    c.drawRect(skia.Rect(-900, FLOOR - 10, W + 900, H + 400), fp('#9A8460' if time != 'night' else '#2E2A24'))  # the dirt road
    for y in (FLOOR + 14, FLOOR + 22): c.drawLine(-900, y, W + 900, y, ink(4, '#7A6648' if time != 'night' else '#1E1A16'))
    amb = CS.AMB.get(time, CS.AMB['day'])
    return dict(floor=FLOOR, ambient=amb, lights=[], bulbs=[], outdoor=True, windows=[], anim=anim,
                spots=[(520, FLOOR), (960, FLOOR), (1400, FLOOR)], doors=[], exit_x=2100)


def set_lodge53(c, o):
    time = CS._t(dict(o, time=o.get('time', 'night'))); rnd = random.Random(int(o.get('seed', 533))); anim, bulbs, lights = [], [], []
    for k in range(-1, 14):  # log wall: horizontal round logs
        y = -40 + k * 80; col = rnd.choice(('#8A6A46', '#80623E', '#94704A'))
        c.drawRect(skia.Rect(-900, y, W + 900, y + 80), fp(col)); c.drawLine(-900, y + 78, W + 900, y + 78, ink(4, '#4A3622'))
        c.drawLine(-900, y + 12, W + 900, y + 12, ink(3, shade(col, 1.15), 120))
    wx0, wy0, wx1, wy1 = 760, 300, 1060, 560  # small window to the forest
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1)
    for k in range(6): _spruce(c, wx0 + 20 + k * 56, wy1 + 10, 200, TONES[time][1])
    c.restore(); c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), ink(LW * .8, '#3A2A1A')); line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 8, '#3A2A1A'); line(c, wx0, (wy0 + wy1) / 2, wx1, (wy0 + wy1) / 2, 8, '#3A2A1A')
    dx = 1560; rect(c, dx, FLOOR - 2.0 * PXM, dx + .95 * PXM, FLOOR, '#5E4228', LW * .6)  # plank door
    for k in range(1, 4): c.drawLine(dx + k * .95 * PXM / 4, FLOOR - 2.0 * PXM, dx + k * .95 * PXM / 4, FLOOR, ink(3, '#3E2A18'))
    circ(c, dx + 30, FLOOR - 1.0 * PXM, 9, '#2A2A2A', LW * .3)
    for s_ in (-1, 1):  # generic antlers on a board
        p = skia.Path(); p.moveTo(500, 260); p.quadTo(500 + s_ * 60, 180, 500 + s_ * 110, 120); c.drawPath(p, ink(12, '#E2D6BC'))
        for j in range(3): c.drawLine(500 + s_ * (40 + j * 22), 210 - j * 30, 500 + s_ * (30 + j * 22), 170 - j * 30, ink(8, '#E2D6BC'))
    rect(c, 470, 250, 530, 300, '#5E4228', LW * .4)
    c.drawLine(1380, 330, 1380, 360, ink(6, '#3A2A1A')); oval(c, 1340, 352, 1420, 380, '#4E5A3A', LW * .4)  # hat on a peg
    sx = 200  # iron stove left
    rect(c, sx, FLOOR - .85 * PXM, sx + .6 * PXM, FLOOR, '#2E2E30', LW * .5); rect(c, sx + 40, -200, sx + 80, FLOOR - .85 * PXM, '#3A3A3C', LW * .4)
    def stove(cc, t):
        a = 150 + int(50 * math.sin(t * 7.0) * math.sin(t * 2.3)); cc.drawRect(skia.Rect(sx + 30, FLOOR - .5 * PXM, sx + .6 * PXM - 30, FLOOR - .25 * PXM), fp('#FF8A3A', a))
    anim.append(stove)
    ty = FLOOR - .75 * PXM; rect(c, 820, ty, 1260, ty + 32, '#7A5634', LW * .6)  # table
    for tx in (850, 1230): rect(c, tx - 10, ty + 32, tx + 10, FLOOR, '#6A4A2C', LW * .4)
    rect(c, 700, FLOOR - .45 * PXM, 1380, FLOOR - .45 * PXM + 24, '#6E4E30', LW * .5)  # bench behind
    lx, ly = 1180, ty  # oil lamp
    oval(c, lx - 30, ly - 50, lx + 30, ly, '#B8862E', LW * .4); rect(c, lx - 16, ly - 130, lx + 16, ly - 50, '#F4EEDC', LW * .3, r=10)
    def lamp(cc, t):
        a = 200 + int(40 * math.sin(t * 9.0) * math.sin(t * 3.7)); cc.drawCircle(lx, ly - 85, 14, fp('#FFE6A0', a, blur=3))
    anim.append(lamp); bulbs.append((lx, ly - 85, 180, '#FFE0A0', 120)); lights.append(('pool', lx, FLOOR, 700, .8))
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#5E4A34')); line(c, -900, FLOOR, W + 900, FLOOR, LW)
    for k in range(10): c.drawLine(-100 + k * 220, FLOOR + 4, -100 + k * 220, H, ink(2.5, '#4A3A28'))
    return dict(floor=FLOOR, ambient=CS.AMB[time] if time != 'day' else '#E8E2D6', lights=lights, bulbs=bulbs, anim=anim,
                windows=[(wx0, wy0, wx1, wy1)], spots=[(560, FLOOR), (1040, FLOOR), (1400, FLOOR)], doors=[(dx, FLOOR - 2.0 * PXM, dx + .95 * PXM, FLOOR)])


SETS.update(woods53=LK._with_extras('woods53', set_woods53), village53=LK._with_extras('village53', set_village53),
            lodge53=LK._with_extras('lodge53', set_lodge53))
LK.FLOORS.update(woods53=FLOOR, village53=FLOOR, lodge53=FLOOR)


def ic_chair(c, t, o):  # 13. 12.: seat 0.45 m, back 0.45 m above it (look.chair), at 400 units / m
    LK.chair(c, 0, 0, o.get('color', '#8A5A36'), -180, int(o.get('face', 1)))


from .props import ICONS as _IC, GROUND as _GR
_IC['chair'] = ic_chair; _GR.add('chair')


def ic_window_glow(c, t, o):  # 13. 12.: the cue word lights the window (since = time after the cue - .35 s)
    u = max(0.0, min(1.0, (float(o.get('since', 0.0)) + .35) / .6))
    if u <= 0: return
    wr = skia.Rect(-56, -64, 56, 64); c.drawRect(wr, fp('#F2D58A', int(255 * u))); c.drawRect(wr, ink(LW * .4))
    c.drawLine(0, -64, 0, 64, ink(5)); c.drawLine(-56, 0, 56, 0, ink(5))
    c.drawCircle(0, 0, 120, fp('#F2D58A', int(60 * u), blur=40))


_IC['window_glow'] = ic_window_glow; _GR.add('window_glow')
