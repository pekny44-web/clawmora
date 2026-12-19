"""Behind the Curtain ep. 3 (30. 11. 2026): the factory hall at night after the shift - the six weeks of building the float
(a memory: use film_sections + the cold grade). After the user's Flow references (zip ref3: 028 hall with a real tractor,
100/101 the gang at the cardboard on trestles, 015/021 painting it from a step, 040 light, 044 paint cans) and the period
research (claude/warsaw-1975-dobove-detaily.md): Polish lathes (generic, no maker's plate), a wall newspaper board, a plan
board, a thermos and sandwiches in paper, one empty beer bottle on the windowsill, a garland of red and white-red pennants
(no star - not documented for a Polish factory in 1975), two real 1970s slogans on posters (Polish + a small English line).

Set "factory_hall" (side-on: floor y 1050, 200 px per metre (horizon 730) - give characters only x and y = 1050..1080):
  o: time (night default; the windows are black, the tubes are the light), real_tractor (True: a dusty real tractor parked at
     the left), posters (True), garland (True), bottle (True), bench (True), seed, flicker (True: one tube flickers now and then).
The cardboard model is built right on the trailer (on sawhorses it would fall off - user 30. 11.): prop "paper_parade" with
  "tractor": false and "build" 0..1 (raw cardboard -> painted; numbers from .8), e.g.
  {"icon": "paper_parade", "x": 900, "y": 1050, "pop": false, "tractor": false, "build": .5}
  (build 0..1 = how finished it is: < 1 leaves panels raw cardboard and the cab without a roof; paint where build > .6).
"""
import math
import random
import skia
from .kit import *
from . import kit as KT
from . import look as LK
from . import curtain_sets as CS
from .sets import SETS

FLOOR = 1050
PXM = 200.0  # a big hall: the camera stands further back than in the rooms (the 3.5 m float must fit)


def _font(sz, bold=True):
    try: return skia.Font(skia.Typeface('DejaVu Sans', skia.FontStyle.Bold() if bold else skia.FontStyle.Normal()), sz)
    except Exception: return skia.Font(None, sz)


def _text_c(c, s, x, y, sz, col, bold=True, maxw=None):
    f = _font(sz, bold); w = f.measureText(s)
    if maxw and w > maxw: f = _font(sz * maxw / w, bold); w = f.measureText(s)
    c.drawString(s, x - w / 2, y, f, fp(col))


def lathe(c, x, y, s=1.0, col='#6F8676'):
    """A generic 1960s-70s centre lathe in side view, ~2.6 m long, ~1.4 m high (no maker's plate)."""
    k = PXM / 400.0 * s
    c.save(); c.translate(x, y); c.scale(k, k)
    for lx in (-420, 380): rect(c, lx - 70, -360, lx + 70, 0, shade(col, .82), LW * .6, r=6)  # cabinet legs
    rect(c, -520, -430, 520, -360, col, LW * .7, r=8)  # bed
    c.drawRect(skia.Rect(-510, -425, 510, -410), fp(shade(col, 1.15), 160))
    rect(c, -520, -640, -260, -430, col, LW * .7, r=14)  # headstock
    circ(c, -230, -540, 70, '#9A9A92', LW * .6); circ(c, -230, -540, 26, '#5A5A54', LW * .4)  # chuck
    for k_ in range(3): circ(c, -470 + k_ * 70, -600, 16, '#2E2E2A', LW * .3)  # knobs
    rect(c, -60, -500, 120, -430, shade(col, .9), LW * .6, r=6)  # carriage
    rect(c, 300, -560, 460, -430, col, LW * .6, r=10)  # tailstock
    line(c, 460, -510, 520, -510, 10, '#5A5A54')
    line(c, -500, -380, 500, -380, 6, '#3A3E38')  # lead screw
    c.restore()


def _poster(c, x0, y0, x1, y1, lines_pl, lines_en, col='#B8463A', paper='#EEE4CC', rnd=None):
    """A printed slogan poster: coloured header band, the Polish slogan large and centred, a small English translation
    underneath (so an American viewer can read it). Text never shrinks below a readable size: give short lines."""
    rect(c, x0, y0, x1, y1, paper, LW * .5)
    c.drawRect(skia.Rect(x0 + 10, y0 + 10, x1 - 10, y0 + 34), fp(col))
    n = len(lines_pl); sz = 30; cy = y0 + 76
    for ln in lines_pl:
        _text_c(c, ln, (x0 + x1) / 2, cy, sz, '#2E2620', maxw=x1 - x0 - 22); cy += sz + 8
    c.drawLine(x0 + 30, cy - 10, x1 - 30, cy - 10, ink(2, col))
    cy += 14
    for ln in lines_en:
        _text_c(c, ln, (x0 + x1) / 2, cy, 17, '#5A4E42', bold=False, maxw=x1 - x0 - 22); cy += 22
    for (px, py) in ((x0 + 12, y0 + 12), (x1 - 12, y0 + 12)): circ(c, px, py, 6, '#8A8A86', LW * .2)


def _wall_newspaper(c, x0, y0, x1, y1, rnd, title='GAZETKA'):
    """Gazetka scienna: a framed board with pinned pages, a hand-drawn bar chart and a title strip (no readable claims)."""
    w = x1 - x0
    rect(c, x0, y0, x1, y1, '#7A5E44', LW * .6); rect(c, x0 + 14, y0 + 14, x1 - 14, y1 - 14, '#C8BC9C', LW * .3)
    c.drawRect(skia.Rect(x0 + 24, y0 + 22, x1 - 24, y0 + 60), fp('#A84A3E'))
    _text_c(c, title, (x0 + x1) / 2, y0 + 50, 26, '#EEE6D2', maxw=w - 60)
    n = 2 if w < 320 else 4; pw = (w - 40 - (n - 1) * 12) / n
    for k in range(n):
        px = x0 + 20 + k * (pw + 12); py = y0 + 76 + (k % 2) * 16
        rect(c, px, py, px + pw, py + 110, '#EEE8D8', LW * .25)
        for j_ in range(5): line(c, px + 8, py + 18 + j_ * 18, px + pw - 8, py + 18 + j_ * 18, 3, '#9A9282')
    bx = x0 + 30; by = y1 - 30; bw = (w - 60) / 5
    for k, h in enumerate((40, 60, 50, 80, 95)):
        rect(c, bx + k * bw + 4, by - h, bx + (k + 1) * bw - 4, by, '#A84A3E' if k == 4 else '#5E8A7A', LW * .25)


def _garland(c, x0, x1, y, sag=60, t=0.0):
    pts = [(x0 + (x1 - x0) * u, y + sag * 4 * u * (1 - u)) for u in [k / 24 for k in range(25)]]
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    c.drawPath(p, ink(3, '#3A3630'))
    for k in range(24):
        (ax, ay), (bx, by) = pts[k], pts[k + 1]; mx = (ax + bx) / 2
        tri = skia.Path(); tri.moveTo(ax + 4, ay); tri.lineTo(bx - 4, by); tri.lineTo(mx, (ay + by) / 2 + 56); tri.close()
        if k % 2:
            shape(c, tri, '#A84A3E', LW * .3)
        else:
            c.save(); c.clipPath(tri, doAntiAlias=True)
            c.drawRect(skia.Rect(ax - 10, ay - 10, bx + 10, (ay + by) / 2 + 22), fp('#EEEBE2')); c.drawRect(skia.Rect(ax - 10, (ay + by) / 2 + 22, bx + 10, ay + 80), fp('#C04636'))
            c.restore(); c.drawPath(tri, ink(LW * .3))


def _bottle(c, bx_, by_, col='#5A3A1E', k=1.0):
    """An empty half-litre beer bottle standing at (bx_, by_ = bottom): brown or green glass, a plain paper label, a glint."""
    c.save(); c.translate(bx_, by_); c.scale(k, k)
    p = skia.Path(); p.moveTo(-14, 0); p.lineTo(-14, -50); p.quadTo(-14, -62, -5, -70); p.lineTo(-5, -92); p.lineTo(5, -92); p.lineTo(5, -70); p.quadTo(14, -62, 14, -50); p.lineTo(14, 0); p.close()
    shape(c, p, col, LW * .3); c.drawRect(skia.Rect(-12, -40, 12, -20), fp('#C8BC94', 200)); c.drawRect(skia.Rect(-9, -86, -6, -74), fp('#FFFFFF', 90))
    c.drawRect(skia.Rect(-6, -96, 6, -90), fp('#8A8A82')); c.restore()


def _tube(c, x, y, on=1.0):
    line(c, x - 40, -200, x - 40, y, 2, '#2A2A28'); line(c, x + 40, -200, x + 40, y, 2, '#2A2A28')
    rect(c, x - 110, y, x + 110, y + 18, '#5A5C58', LW * .3, r=4)
    c.drawRect(skia.Rect(x - 100, y + 18, x + 100, y + 30), fp('#EEF6F2' if on > .5 else '#8A9290'))


def set_factory_hall(c, o):
    time = o.get('time', 'night'); rnd = random.Random(int(o.get('seed', 31))); lights, bulbs, anim = [], [], []
    # walls: oil-painted grey-green dado to 1.8 m, whitewash above, stained
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#E0D4B4'))  # warm whitewash (rule 48: never grey)
    dado = FLOOR - 1.8 * PXM
    c.drawRect(skia.Rect(-900, dado, W + 900, FLOOR), fp('#4E8A7A')); line(c, -900, dado, W + 900, dado, 5, '#3A6A5E')  # oil-painted teal-green dado
    for _ in range(14):  # damp and soot stains
        x_ = rnd.uniform(-100, W + 100); y_ = rnd.uniform(-100, dado); c.drawOval(skia.Rect(x_ - 90, y_ - 40, x_ + 90, y_ + 120), fp('#8E8A7C', 40, blur=14))
    # tall steel-framed windows, black at night
    for wx in (120, 700, 1280):
        wx1 = wx + 340; wy0, wy1 = -120, dado - 40
        c.drawRect(skia.Rect(wx, wy0, wx1, wy1), fp('#1E2A44' if time == 'night' else '#8EA6BE'))
        for k in range(1, 6): line(c, wx + k * 70, wy0, wx + k * 70, wy1, 5, '#3A3E3A')
        for k in range(1, 8): line(c, wx, wy0 + k * (wy1 - wy0) / 8, wx1, wy0 + k * (wy1 - wy0) / 8, 5, '#3A3E3A')
        c.drawRect(skia.Rect(wx, wy0, wx1, wy1), ink(LW * .8))
        rect(c, wx - 20, wy1, wx1 + 20, wy1 + 24, '#9A988A', LW * .5)  # sill
        if o.get('bottle', True):  # 1. 12. (user: more empty bottles, ~5 a picture, three side by side): brown and green beer bottles, plain labels
            for bx_ in ((wx1 - 120, wx1 - 88, wx1 - 56) if wx == 1280 else (wx + 60,) if wx == 700 else ()):
                _bottle(c, bx_, wy1, '#5A3A1E' if bx_ % 3 else '#3E5A2E')
    cs = o.get('lang') == 'cs'  # 8. 12. 2026 (Melouch): Czechoslovak posters + 'NÁSTĚNKA' instead of the Polish ones (default unchanged)
    if o.get('posters', True) and cs:
        _poster(c, 470, dado - 330, 690, dado - 30, ['Plán', 'je zákon'], ['The plan is law'], rnd=rnd)
        _poster(c, 1050, dado - 300, 1270, dado - 60, ['Kvalitou', 'k vyšší', 'produktivitě'], ['Quality for higher', 'productivity'], col='#3E7A6A', rnd=rnd)
    elif o.get('posters', True):
        _poster(c, 470, dado - 330, 690, dado - 30, ['Aby Polska', 'rosła w siłę,', 'a ludzie żyli', 'dostatniej'], ['So that Poland grows strong', 'and people live better'], rnd=rnd)
        _poster(c, 1050, dado - 300, 1270, dado - 60, ['Budujemy', 'drugą', 'Polskę'], ['We are building', 'a second Poland'], col='#3E7A6A', rnd=rnd)
    _wall_newspaper(c, 1650, dado - 330, 1900, dado - 30, rnd, title='NÁSTĚNKA' if cs else 'GAZETKA')
    # back row of lathes along the wall (drawn after the floor)
    # floor: worn concrete with oil stains (the back wall meets it at 0.45 m depth line)
    c.drawRect(skia.Rect(-900, FLOOR - 90, W + 900, H + 600), fp('#9A8E78'))
    line(c, -900, FLOOR - 90, W + 900, FLOOR - 90, 3, '#6E6A5E')
    for lx in (180, 620, 1060, 1500): lathe(c, lx, FLOOR - 90, .9, ('#7FB09A', '#6E9AB0', '#7FB09A', '#C8A04E')[(lx // 440) % 4])
    for _ in range(10):
        x_ = rnd.uniform(0, W); y_ = rnd.uniform(FLOOR - 80, H); c.drawOval(skia.Rect(x_ - 120, y_ - 14, x_ + 120, y_ + 14), fp('#5A564C', 50, blur=6))
    # 1. 12. (user: the floor is too uniform): concrete slabs with joints running toward the back, worn paths, paint drips,
    # cardboard offcuts and string from six weeks of work, chalk marks
    for k in range(-6, 14):
        x0 = k * 220; c.drawLine(x0 + (x0 - W / 2) * .12, FLOOR - 90, x0 + (x0 - W / 2) * .55, H + 40, ink(2, '#6E6658', 150))
    for yy in (FLOOR - 40, FLOOR + 30): c.drawLine(-900, yy, W + 900, yy, ink(1.6, '#6E6658', 120))
    c.drawRect(skia.Rect(-900, FLOOR - 20, W + 900, FLOOR + 10), fp('#B4A890', 40, blur=10))  # the worn path along the lathes
    for _ in range(26):  # red paint drips and spots near the float
        x_ = rnd.uniform(180, 1000); y_ = rnd.uniform(FLOOR - 70, FLOOR + 40); r_ = rnd.uniform(3, 9); c.drawOval(skia.Rect(x_ - r_ * 1.6, y_ - r_ * .5, x_ + r_ * 1.6, y_ + r_ * .5), fp('#B8452E', 200))
    for _ in range(9):  # cardboard offcuts
        x_ = rnd.uniform(100, 1400); y_ = rnd.uniform(FLOOR - 60, FLOOR + 60); w_ = rnd.uniform(30, 70); a_ = rnd.uniform(-.3, .3)
        q = skia.Path(); q.moveTo(x_, y_); q.lineTo(x_ + w_, y_ + w_ * a_ * .4); q.lineTo(x_ + w_ * .9, y_ + 12); q.lineTo(x_ - 6, y_ + 10); q.close(); shape(c, q, '#C9AE84', LW * .25)
    st_ = skia.Path(); st_.moveTo(1180, FLOOR + 30); st_.cubicTo(1230, FLOOR, 1290, FLOOR + 60, 1350, FLOOR + 24); c.drawPath(st_, ink(2, '#E8E0C8'))  # a loose string
    if o.get('bottle', True): _bottle(c, 1470, FLOOR + 6, '#3E5A2E', .9)  # one more by the bench leg
    if o.get('real_tractor', True):  # a dusty real tractor parked at the left (part of the scene, not moving)
        from . import curtain_parade as CPR
        c.save(); c.translate(-1500 * PXM / 400.0 + 120, FLOOR - 70); c.scale(PXM / 400.0 * .8, PXM / 400.0 * .8)
        CPR._real_tractor(c, 0.0, {'engine': False}, 0.0, False); c.restore()
    if o.get('bench', True):  # workbench right: thermos, sandwiches in paper, newspaper, paint cans, brushes
        by = FLOOR - .9 * PXM
        rect(c, 1500, by, 1920, by + 26, '#6A5038', LW * .6)
        for lx in (1520, 1890): rect(c, lx - 10, by + 26, lx + 10, FLOOR + 20, '#4A3A2A', LW * .4)
        rect(c, 1560, by - 110, 1600, by, '#5E7A8A', LW * .4, r=8); rect(c, 1556, by - 126, 1604, by - 108, '#3A3A36', LW * .3, r=4)  # thermos
        p = skia.Path(); p.moveTo(1630, by); p.lineTo(1720, by); p.lineTo(1700, by - 30); p.lineTo(1650, by - 30); p.close(); shape(c, p, '#E2D8C0', LW * .3)  # sandwich parcel
        rect(c, 1740, by - 8, 1860, by, '#D8D2C0', LW * .3)  # newspaper
        for cx_ in (1780, 1830): rect(c, cx_ - 24, by - 56, cx_ + 24, by, '#9A9A96', LW * .35, r=4); c.drawRect(skia.Rect(cx_ - 24, by - 30, cx_ + 24, by - 26), fp('#C8392E'))
    if o.get('bench', True):  # a warm enamel work lamp over the bench (the one warm light in the hall)
        lx_, ly_ = 1700, FLOOR - 2.1 * PXM; line(c, lx_, -200, lx_, ly_, 2, '#2A2A28')
        p = skia.Path(); p.moveTo(lx_ - 16, ly_); p.lineTo(lx_ + 16, ly_); p.lineTo(lx_ + 60, ly_ + 46); p.lineTo(lx_ - 60, ly_ + 46); p.close(); shape(c, p, '#2E6A5A', LW * .4)
        circ(c, lx_, ly_ + 50, 16, '#FFE2A0', LW * .2); bulbs.append((lx_, ly_ + 50, 160, '#FFD890', 120)); lights.append(('pool', lx_, FLOOR - .9 * PXM, 520, .8))
    if o.get('garland', True): _garland(c, -40, W + 40, 60, 90)
    # fluorescent tubes (the light): cold pools
    tubes = (320, 960, 1600)
    for k, tx in enumerate(tubes):
        _tube(c, tx, 20)
        bulbs.append((tx, 44, 220, '#DDEEFF', 90)); lights.append(('pool', tx, FLOOR, 900, .75))
    if o.get('flicker', True):
        def flick(c_, t):
            u = (t % 7.3)
            if 3.0 < u < 3.5 and int(u * 22) % 3 == 0:  # the middle tube stutters for half a second every ~7 s
                c_.drawRect(skia.Rect(860, 38, 1060, 50), fp('#4A5250')); c_.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#0A1018', 26))
        anim.append(flick)
    return dict(floor=FLOOR, ambient='#A4ACB8' if time == 'night' else '#E2E0D6', lights=lights, bulbs=bulbs, anim=anim,
                windows=[], spots=[(600, FLOOR), (1100, FLOOR), (1400, FLOOR)], doors=[])


SETS.update(factory_hall=LK._with_extras('factory_hall', set_factory_hall))
LK.FLOORS.update(factory_hall=FLOOR)
from . import persp as _P
_P.PERSP.update(factory_hall=lambda sp: (730.0, 1.6))
