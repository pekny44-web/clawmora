"""Behind the Curtain sets (27. 11. 2026): Prague tenement street 1968 (wide + near), 1960s kitchen with a tube radio,
city square with a crowd. New time of day 'dawn' (grey morning). Muted period palette, ink style of the engine.
All buildings are generic (no real landmarks)."""
import math
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import sets as S
from . import look as LK
from . import shots as SH
from .sets import SETS

S.AMBIENT.setdefault('dawn', '#B4B8C2')
GRADES['grey_dawn'] = ((.96, .99, 1.04), (.012, .012, .02), .96)  # cool, flat morning light
SH.TIME_GRADE.update(dawn='grey_dawn', sunrise='grey_dawn')
for _v in list(vars(SH).values()):
    if isinstance(_v, type) and 'TIME_RIM' in _v.__dict__: _v.TIME_RIM.setdefault('dawn', ('#E6E2DA', .16))

SKY = dict(night=('#151B2A', '#2A3246'), dawn=('#7E8794', '#C2BFB4'), dusk=('#5A5470', '#B88E7E'), day=('#A9B4BC', '#D9D7CE'))
FACADES = ['#B8A27E', '#9C9686', '#C2B496', '#8E8A7A', '#AA9A7C', '#A4A49A', '#B5A58A']
AMB = dict(night='#3E4766', dawn='#B4B8C2', dusk='#9C7FA6', day='#F2EEE8')


def _t(o):
    if o.get('time_word') in ('dawn', 'sunrise') or o.get('time') == 'dawn': return 'dawn'  # the engine maps dawn -> dusk light; these sets draw a grey dawn
    t = o.get('time', 'night'); return t if t in SKY else 'night'


def _sky(c, time, y1):
    MP_.sky_hit(c)  # 3. 12. (P5): far plane
    a, b = SKY[time]; c.drawRect(skia.Rect(-900, -600, W + 900, y1), sp(linear(0, -200, 0, y1, [hx(a), hx(b)])))
    if time == 'dawn':  # low flat clouds
        for (x, y, w) in ((300, 120, 520), (1100, 80, 640), (1600, 200, 420)): c.drawOval(skia.Rect(x - w / 2, y - 26, x + w / 2, y + 26), fp('#D6D2C8', 90, blur=14))


def _pane(c, x0, y0, x1, y1, time, rnd, lit_p):
    lit = rnd.random() < lit_p
    col = '#E9C77A' if lit else dict(night='#232A3A', dawn='#5E6676', dusk='#4A4458', day='#7E8A94')[time]
    rect(c, x0, y0, x1, y1, col, LW * .55)
    if not lit and time != 'night': c.drawLine(x0 + 6, y1 - 6, x0 + (x1 - x0) * .5, y0 + 6, ink(3, '#FFFFFF', 50))
    if lit and rnd.random() < .5: c.drawRect(skia.Rect(x0 + 3, y0 + 3, x1 - 3, y0 + (y1 - y0) * .35), fp('#F6E7C2', 150))  # lace curtain
    mx = (x0 + x1) / 2; my = y0 + (y1 - y0) * .36
    c.drawLine(mx, y0, mx, y1, ink(LW * .45)); c.drawLine(x0, my, x1, my, ink(LW * .45))
    return lit


def tenement(c, x0, x1, ground, k, col, time, seed, floors=4, lit_p=None, lights=None):
    """Generic old Prague tenement: shop ground floor, `floors` upper floors with framed windows, balconies, cornices, roof, chimneys.
    k = scale (1 = wide street view). Returns the roof line y."""
    rnd = random.Random(seed); fh = 150 * k; gh = 190 * k; top = ground - gh - floors * fh
    lit_p = dict(night=.18, dawn=.12, dusk=.4, day=0)[time] if lit_p is None else lit_p
    rect(c, x0, top, x1, ground, col, LW * .8)
    c.save(); c.clipRect(skia.Rect(x0, top, x1, ground)); c.drawRect(skia.Rect(x0, top, x0 + (x1 - x0) * .08, ground), fp(shade(col, .86)))
    c.restore()
    # roof + chimneys
    poly(c, [(x0 - 6 * k, top), (x1 + 6 * k, top), (x1 - 20 * k, top - 46 * k), (x0 + 20 * k, top - 46 * k)], '#5A5650', LW * .7)
    for i in range(rnd.randint(1, 3)):
        cx = rnd.uniform(x0 + 40 * k, x1 - 60 * k); rect(c, cx, top - 86 * k, cx + 26 * k, top - 30 * k, '#7A6A5A', LW * .5)
    n = max(2, int((x1 - x0) // (130 * k))); step = (x1 - x0) / n; ww, wh = min(60 * k, step * .5), 92 * k
    for f in range(floors):
        fy = top + f * fh; c.drawLine(x0, fy + fh, x1, fy + fh, ink(LW * .5, shade(col, .7)))  # cornice
        c.drawRect(skia.Rect(x0, fy + fh - 8 * k, x1, fy + fh), fp(shade(col, 1.08)))
        for i in range(n):
            cx = x0 + step * (i + .5); wy0 = fy + 26 * k
            rect(c, cx - ww / 2 - 8 * k, wy0 - 10 * k, cx + ww / 2 + 8 * k, wy0 - 2 * k, shade(col, 1.1), LW * .4)  # lintel
            lit = _pane(c, cx - ww / 2, wy0, cx + ww / 2, wy0 + wh, time, rnd, lit_p)
            if lit and lights is not None and time == 'night': lights.append(('pool', cx, wy0 + wh / 2, 70 * k, .35))
            if f in (1, 2) and (i % 3 == 1) and n >= 3:  # balcony: slab + railing
                by = wy0 + wh + 6 * k; rect(c, cx - ww - 6 * k, by, cx + ww + 6 * k, by + 10 * k, shade(col, .8), LW * .5)
                c.drawLine(cx - ww - 4 * k, by - 40 * k, cx + ww + 4 * k, by - 40 * k, ink(LW * .5))
                for b in range(9): bx = cx - ww - 4 * k + b * (2 * ww + 8 * k) / 8; c.drawLine(bx, by - 40 * k, bx, by, ink(LW * .35))
    # ground floor: shop windows + a doorway
    gy = ground - gh; c.drawRect(skia.Rect(x0, gy, x1, ground), fp(shade(col, .9)))
    c.drawLine(x0, gy, x1, gy, ink(LW * .6))
    door = rnd.randrange(n)
    for i in range(n):
        cx = x0 + step * (i + .5)
        if i == door:
            rect(c, cx - 34 * k, gy + 40 * k, cx + 34 * k, ground, '#4A3A2C', LW * .6, r=4)
            c.drawLine(cx, gy + 40 * k, cx, ground, ink(LW * .4)); circ(c, cx + 8 * k, gy + 120 * k, 3 * k, '#B8A070', LW * .3)
        else:
            _pane(c, cx - step * .34, gy + 30 * k, cx + step * .34, ground - 40 * k, time, rnd, lit_p * .5)
    return top


def street_lamp(c, x, y_floor, k, time, lights, bulbs):
    top = y_floor - 380 * k; line(c, x, y_floor, x, top, 12 * k + LW, INK); line(c, x, y_floor, x, top, 12 * k, '#3E3E3A')
    arm = skia.Path(); arm.moveTo(x, top + 10 * k); arm.quadTo(x + 30 * k, top - 30 * k, x + 70 * k, top - 10 * k); c.drawPath(arm, ink(7 * k + 2, INK))
    lx, ly = x + 70 * k, top + 4 * k
    poly(c, [(lx - 20 * k, ly - 10 * k), (lx + 20 * k, ly - 10 * k), (lx + 12 * k, ly + 24 * k), (lx - 12 * k, ly + 24 * k)],
         '#F2D58A' if time in ('night', 'dawn') else '#C8C2B0', LW * .5)
    if time in ('night', 'dawn'):
        a = .9 if time == 'night' else .35
        lights.append(('pool', lx, ly + 10 * k, 260 * k, a)); lights.append(('oval', lx, y_floor, 320 * k, 60 * k, .5 * a))
        bulbs.append((lx, ly + 8 * k, 90 * k, '#FFD98A', 110 if time == 'night' else 50))


def _wires(c, y, x0=-100, x1=W + 100, sag=30, n=2):
    for j in range(n):
        p = skia.Path(); p.moveTo(x0, y + j * 26); p.quadTo((x0 + x1) / 2, y + j * 26 + sag, x1, y + j * 26); c.drawPath(p, ink(3, '#1E1E22', 230))


def _cobbles(c, y0, y1, k, col='#6E6A62'):
    c.drawRect(skia.Rect(-900, y0, W + 900, y1 + 600), fp(col))
    rnd = random.Random(7); h = 16 * k
    for r in range(int((y1 - y0) / h) + 2):
        yy = y0 + r * h; off = (r % 2) * 14 * k
        for i in range(-2, int(W / (28 * k)) + 2):
            xx = i * 28 * k + off; c.drawRoundRect(skia.Rect(xx + 2, yy + 2, xx + 26 * k, yy + h - 1), 5, 5, fp(shade(col, rnd.uniform(.86, 1.1))))


def _rails(c, ys, col='#8A867C'):
    for y in ys:
        c.drawLine(-900, y, W + 900, y, ink(9, '#2A2824')); c.drawLine(-900, y - 2, W + 900, y - 2, ink(3, col))


STREET_VIEWS = dict(wide=(1.0, 900, .12), mid=(3.0, 930, .36), near=(6.0, 1000, .72))  # k, ground y, character / vehicle s at true scale (floor ~3.1 m = 150k px, person 1.7 m = 680s px)


def set_prague_street(c, o):
    """Old Prague tenement street, 1960s (generic, no landmarks), drawn at true scale (a floor ~3 m).
    o: time (night | dawn | day | dusk), view, lamps (True), tracks (True), wires (True), lit (share of lit windows, default .18 at night), seed.
    view "wide": whole facades, people / tram / tank s .12;  "mid": ground floor + first floor, s .36;
    "near": street level, doorway and shop window, s .72. The returned info has "scale" (that s) and "floor" (feet y)."""
    time = _t(o); view = o.get('view', 'wide'); view = view if view in STREET_VIEWS else 'wide'; k, ground, _s = STREET_VIEWS[view]
    seed = o.get('seed', 3); lights, bulbs = [], []
    _sky(c, time, ground)
    if view == 'wide':
        blur_begin(c, 1.6); x = -60
        for i in range(7):
            w = 300 + (i * 53) % 120; tenement(c, x, x + w, 760, .55, shade(FACADES[(i + 3) % 7], .8), time, seed + 40 + i, floors=4, lights=None); x += w
        c.restore()
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    x = -40 * k; i = 0
    while x < W + 40:
        w = (330 + ((seed + i) * 71) % 140) * k
        tenement(c, x, x + w, ground, k, FACADES[(seed + i) % 7], time, seed + i, floors=(3 + (i % 3 == 1)) if view == 'wide' else max(1, int(ground / (150 * k)) + 1),
                 lit_p=o.get('lit'), lights=lights); x += w; i += 1
    if o.get('wires', True) and view != 'near': _wires(c, 150 if view == 'wide' else 60, sag=20)
    pv = 50 * k ** .5; rect(c, -900, ground, W + 900, ground + pv, '#9A968C', LW * .6)  # pavement
    for j in range(-2, 40): c.drawLine(j * 90 * k, ground, j * 90 * k - 10, ground + pv, ink(2, '#7E7A70'))
    c.drawRect(skia.Rect(-900, ground + pv, W + 900, ground + pv + 12), fp('#5E5A52'))  # curb
    _cobbles(c, ground + pv + 12, H, .8 * k ** .5)
    if o.get('tracks', True) and view != 'near': _rails(c, (ground + pv + 50 * k, ground + pv + 90 * k))
    if o.get('lamps', True):
        for lx in ((260, 980, 1700) if view == 'wide' else (300, 1500) if view == 'mid' else (1560,)): street_lamp(c, lx, ground + pv * .7, .8 * min(k, 3.2), time, lights, bulbs)
    floor = ground + pv * .6; spots = [(400, floor), (960, floor), (1500, floor)]
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))  # morning haze
    return dict(floor=floor, ambient=AMB[time], lights=lights, bulbs=bulbs, outdoor=True, spots=spots, scale=_s,
                road=ground + pv + 70 * k)


def tube_radio(c, x, y, s=1.0, on=False, t=0.0):
    """1960s tube radio on a counter (x, y = bottom centre): wooden case, cloth speaker, glass dial, two knobs; on = warm dial glow."""
    c.save(); c.translate(x, y); c.scale(s, s)
    rect(c, -120, -150, 120, 0, '#7A4E2E', LW, r=22); rect(c, -108, -138, 108, -12, '#8C5C38', LW * .5, r=16)
    rect(c, -96, -126, -6, -26, '#C8B48A', LW * .6, r=10)
    for i in range(7): c.drawLine(-90, -118 + i * 14, -12, -118 + i * 14, ink(2.5, '#8A7A58'))
    rect(c, 8, -122, 98, -78, '#F2E2B0' if on else '#D8CFB2', LW * .6, r=6)
    for i in range(9): c.drawLine(16 + i * 9, -114, 16 + i * 9, -104 + (i % 2) * 6, ink(2, '#5A4A30'))
    c.drawLine(28 + 50 * (.5 + .5 * math.sin(t * .2)), -120, 28 + 50 * (.5 + .5 * math.sin(t * .2)), -80, ink(3, '#B83A2E'))
    circ(c, 30, -44, 14, '#3A2A1E', LW * .5); circ(c, 76, -44, 14, '#3A2A1E', LW * .5)
    if on: c.drawRect(skia.Rect(8, -122, 98, -78), fp('#FFD98A', 90, blur=10))
    c.restore()


def set_kitchen60(c, o):
    """Czechoslovak kitchen, 1960s: two-tone oil-painted wall, tiled splash, cabinets, enamel pots on a stove, tube radio on the
    counter (radio_on), window with a lace half-curtain to the street, oilcloth table with two chairs (sit-able), pendant lamp.
    o: time, radio_on (bool), seed."""
    time = _t(o); lights, bulbs = [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, 1050), fp('#D8CFB8'))
    c.drawRect(skia.Rect(-900, 560, W + 900, 1050), fp('#8E9A84'))  # oil-paint dado
    c.drawLine(-900, 560, W + 900, 560, ink(LW * .7, '#5E6A56'))
    # window to the street (opposite tenement outside)
    wx0, wy0, wx1, wy1 = 1180, 150, 1620, 560
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); _sky(c, time, wy1)
    tenement(c, wx0 - 80, wx1 + 80, wy1 + 300, .9, FACADES[4], time, 11, floors=3); c.restore()
    for (a, b, cc, d) in ((wx0 - 20, wy0 - 20, wx1 + 20, wy0), (wx0 - 20, wy1, wx1 + 20, wy1 + 20), (wx0 - 20, wy0, wx0, wy1), (wx1, wy0, wx1 + 20, wy1)):
        rect(c, a, b, cc, d, '#E8E2D2', LW * .7)
    line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 12, INK); line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 6, '#E8E2D2')
    line(c, wx0, 330, wx1, 330, 12, INK); line(c, wx0, 330, wx1, 330, 6, '#E8E2D2')
    rect(c, wx0, 330, wx1, 450, '#F2EDE0', LW * .4)  # lace half-curtain
    for i in range(14):
        for j in range(4): c.drawCircle(wx0 + 16 + i * 31, 350 + j * 28, 6, ink(2, '#CFC6B0'))
    rect(c, wx0 - 40, wy1 + 20, wx1 + 40, wy1 + 44, '#CFC6B0', LW * .6)  # sill
    # counter, tiles, cabinets
    for i in range(-2, 18):
        for j in range(4): c.drawRect(skia.Rect(i * 60 + 2, 600 + j * 60 + 2, i * 60 + 58, 600 + j * 60 + 58), fp('#E4E0D4'))
    rect(c, -60, 810, 1060, 1050, '#B8B4A4', LW); rect(c, -80, 786, 1080, 812, '#6E6A60', LW * .8)
    for i in range(5): rect(c, -40 + i * 220, 840, 140 + i * 220, 1030, '#C6C2B2', LW * .5, r=4); circ(c, 120 + i * 220, 900, 6, '#8A867A', LW * .3)
    rect(c, 640, 120, 1040, 360, '#C6C2B2', LW * .8); c.drawLine(840, 120, 840, 360, ink(LW * .5))  # wall cabinet
    for (px, pc) in ((700, '#E8E4DA'), (860, '#C8433A')):  # enamel pots on the stove top
        rect(c, px - 60, 700, px + 60, 786, pc, LW * .7, r=8); rect(c, px - 70, 692, px + 70, 706, shade(pc, .85), LW * .5, r=4)
        c.drawLine(px - 74, 724, px - 60, 724, ink(LW)); c.drawLine(px + 60, 724, px + 74, 724, ink(LW))
    radio_x = o.get('radio_x', 280); tube_radio(c, radio_x, 786, 1.0, o.get('radio_on', False))
    if o.get('radio_on'): lights.append(('pool', radio_x + 50, 690, 220, .5))
    # pendant lamp + table with oilcloth + chairs
    line(c, 1400, -600, 1400, 120, 4, INK); poly(c, [(1340, 120), (1460, 120), (1500, 190), (1300, 190)], '#E8E2D0', LW * .7)
    if time in ('night', 'dawn'): bulbs.append((1400, 196, 160, '#FFE0A0', 120)); lights.append(('pool', 1400, 420, 640, .9))
    c.drawRect(skia.Rect(-900, 1050, W + 900, H + 600), fp('#8A7E6A'))
    for i in range(-4, 24):
        for j in range(3): c.drawRect(skia.Rect(i * 90 + (j % 2) * 45, 1050 + j * 30, i * 90 + (j % 2) * 45 + 44, 1050 + j * 30 + 29), fp('#7A705E' if (i + j) % 2 else '#968A74'))
    line(c, -900, 1050, W + 900, 1050, LW)
    LK.chair(c, 1180, 1060, '#7A6A54', 900, 1); LK.chair(c, 1700, 1060, '#7A6A54', 900, -1)
    for lx in (1300, 1580): line(c, lx, 850, lx, 1050, 14, INK); line(c, lx, 850, lx, 1050, 8, '#6A5A44')
    tc = rect(c, 1240, 820, 1640, 870, '#D8D0BC', LW)
    for i in range(10):
        for j in range(2):
            if (i + j) % 2 == 0: c.drawRect(skia.Rect(1240 + i * 40, 820 + j * 25, 1280 + i * 40, 845 + j * 25), fp('#9AA88A', 200))
    c.drawLine(1240, 820, 1640, 820, ink(LW)); c.drawLine(1240, 870, 1640, 870, ink(LW))
    LK.mug(c, 1360, 822, '#E8E4DA', .7)
    return dict(floor=1050, ambient=AMB[time] if time != 'day' else '#EEEAE2', lights=lights, bulbs=bulbs,
                windows=[(wx0, wy0, wx1, wy1)], spots=[(500, 1050), (1000, 1050), (1440, 1050)], seat=900, radio=(radio_x, 700))


def crowd(c, x0, x1, y, rows=3, k=1.0, seed=5, flags=True, signs=True, time='day'):
    """Simple crowd silhouettes (muted coats), optional Czechoslovak flags and blank hand-painted signs. Back rows are smaller/greyer."""
    rnd = random.Random(seed); cols = ['#5A564C', '#6E6656', '#4A4C48', '#7A7262', '#5C5A50', '#686A5E', '#8A7E66']
    for r in range(rows - 1, -1, -1):
        kk = k * (1 - .14 * r); yy = y - r * 46 * k; dim = 1 - .1 * r
        n = int((x1 - x0) / (46 * kk))
        for i in range(n):
            x = x0 + i * 46 * kk + rnd.uniform(-14, 14) * kk + (r % 2) * 20 * kk; h = rnd.uniform(.9, 1.08) * 170 * kk
            col = shade(rnd.choice(cols), dim)
            if flags and rnd.random() < .05:
                fx, fy = x + 10 * kk, yy - h - 150 * kk; line(c, fx, yy - h * .5, fx, fy, 4 * kk + 2, INK)
                c.drawRect(skia.Rect(fx, fy, fx + 90 * kk, fy + 30 * kk), fp('#F2F0EA')); c.drawRect(skia.Rect(fx, fy + 30 * kk, fx + 90 * kk, fy + 60 * kk), fp('#B8392E'))
                p = skia.Path(); p.moveTo(fx, fy); p.lineTo(fx + 40 * kk, fy + 30 * kk); p.lineTo(fx, fy + 60 * kk); p.close(); c.drawPath(p, fp('#2E4E8A'))
                c.drawRect(skia.Rect(fx, fy, fx + 90 * kk, fy + 60 * kk), ink(LW * .4 * kk + 1))
            elif signs and rnd.random() < .04:
                sx = x - 10 * kk; sy = yy - h - 110 * kk; line(c, x + 10 * kk, yy - h * .4, x + 10 * kk, sy + 40 * kk, 4 * kk + 2, '#6A5A44')
                rect(c, sx - 40 * kk, sy, sx + 70 * kk, sy + 54 * kk, '#E8E0CC', LW * .4 * kk + 1)
                for j in range(2): c.drawLine(sx - 30 * kk, sy + (16 + j * 18) * kk, sx + (50 - 30 * j) * kk, sy + (16 + j * 18) * kk, ink(4 * kk, '#3A3A3A', 150))
            sw = rnd.uniform(20, 26) * kk; body = skia.Path(); top_ = yy - h * .8
            body.moveTo(x - sw * .55, top_); body.quadTo(x - sw * 1.05, top_ + 4 * kk, x - sw, top_ + 30 * kk); body.lineTo(x - sw * .9, yy); body.lineTo(x + sw * .9, yy)
            body.lineTo(x + sw, top_ + 30 * kk); body.quadTo(x + sw * 1.05, top_ + 4 * kk, x + sw * .55, top_); body.close(); shape(c, body, col, LW * .45 * kk + .8)
            c.drawLine(x, top_ + 10 * kk, x, yy, ink(LW * .25 * kk + .5, shade(col, .7)))
            hc = rnd.choice(['#2A2420', '#4A3A2A', '#7A7266', '#3A3028']); hy = yy - h * .9; back = rnd.random() < .55
            circ(c, x, hy, 18 * kk, hc if back else '#D8B894', LW * .4 * kk + .8)
            if not back: c.drawArc(skia.Rect(x - 18 * kk, hy - 18 * kk, x + 18 * kk, hy + 18 * kk), 180, 180, True, fp(hc))
            if rnd.random() < .2: c.drawOval(skia.Rect(x - 20 * kk, hy - 22 * kk, x + 20 * kk, hy - 6 * kk), fp(shade(col, .7)))  # caps / hats


def set_square68(c, o):
    """Wide city square, August 1968 (generic): tenement row far back, open cobbled square, crowd with flags and blank signs.
    o: time, crowd (True), rows (4), seed. Characters stand in front (feet y 1020, s ~.55-.7); the tank prop goes in the middle."""
    time = _t(o); lights, bulbs = [], []
    _sky(c, time, 640)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    x = -60; i = 0
    while x < W + 60:
        w = 260 + (i * 61) % 110; tenement(c, x, x + w, 640, .62, FACADES[(i + 1) % 7], time, 30 + i, floors=4, lights=lights); x += w; i += 1
    if o.get('wires', True): _wires(c, 120, sag=24)
    _cobbles(c, 640, H, .7, '#7A766C')
    if o.get('tracks', True): _rails(c, (720, 750), '#9A968C')
    if o.get('crowd', True):
        crowd(c, -40, W + 40, 700, rows=2, k=.55, seed=8, time=time)
        crowd(c, -60, 520, 900, rows=int(o.get('rows', 3)), k=.9, seed=9, time=time)
        crowd(c, 1420, W + 60, 900, rows=int(o.get('rows', 3)), k=.9, seed=10, time=time)
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    return dict(floor=1020, ambient=AMB[time], lights=lights, bulbs=bulbs, outdoor=True, spots=[(700, 1020), (960, 1020), (1240, 1020)])


SETS.update(prague_street=LK._with_extras('prague_street', set_prague_street), kitchen60=LK._with_extras('kitchen60', set_kitchen60),
            square68=LK._with_extras('square68', set_square68))
S.SEATS.update(kitchen60=900)
LK.FLOORS.update(prague_street=930, kitchen60=1050, square68=1020)
