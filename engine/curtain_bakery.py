"""Behind the Curtain (27. 11. 2026): Czechoslovak bakery shop, 1968 ("bakery68"). Side-on room like kitchen60
(floor line y 1050, perspective scale like the kitchen). Back wall with wooden bread shelves (round loaves, long loaves, rolls)
and small price cards in Kcs, a long counter with a dial scale, a mechanical till and the tube radio between them,
a shop window to the street on the right with an optional hand-written paper sign. All generic, no real shop.

o: time, radio_on (bool), loaf_on_scale (bool), sign (text on the paper sign, '' = none), empty (0..1, how bare the shelves are), seed."""
import random
import skia
from .kit import *
from . import sets as S
from . import look as LK
from . import curtain_sets as CS
from .sets import SETS

CRUST = ['#B07A44', '#A06C3A', '#BC8A52', '#9A6234']


def _loaf_round(c, x, y, r, col):
    oval(c, x - r, y - r * .72, x + r, y, col, LW * .5)
    for k in (-1, 0, 1): c.drawLine(x + k * r * .4 - r * .12, y - r * .6, x + k * r * .4 + r * .12, y - r * .2, ink(2.4, shade(col, .7)))
    c.drawOval(skia.Rect(x - r * .6, y - r * .66, x, y - r * .4), fp('#F2D8A8', 60, blur=3))


def _loaf_long(c, x, y, w, col):
    rect(c, x - w / 2, y - w * .32, x + w / 2, y, col, LW * .5, r=w * .16)
    for k in range(-2, 3): c.drawLine(x + k * w * .16 - 6, y - w * .26, x + k * w * .16 + 6, y - w * .08, ink(2.2, shade(col, .7)))


def _roll(c, x, y, r, col):
    p = skia.Path(); p.moveTo(x - r, y); p.quadTo(x - r * .6, y - r * .9, x, y - r * .7); p.quadTo(x + r * .6, y - r * .9, x + r, y); p.close(); shape(c, p, col, LW * .4)
    c.drawLine(x - r * .5, y - r * .5, x + r * .5, y - r * .5, ink(1.8, shade(col, .7)))


def _price(c, x, y, s):
    rect(c, x - 44, y - 30, x + 44, y, '#F2EEE2', LW * .35); label(c, s, x, y - 7, 20, '#3A3A3A', align='center', skew=0)


def bread_scale(c, x, y, loaf=False):
    """Counter dial scale (x, y = bottom centre): cast base, round dial with a needle, flat pan on top."""
    rect(c, x - 90, y - 40, x + 90, y, '#D8D2C0', LW * .7, r=10)
    circ(c, x, y - 120, 70, '#E8E4D8', LW * .7); circ(c, x, y - 120, 56, '#F6F2E8', LW * .4)
    for i in range(9):
        a = math.radians(200 + i * 17.5); c.drawLine(x + 46 * math.cos(a), y - 120 + 46 * math.sin(a), x + 54 * math.cos(a), y - 120 + 54 * math.sin(a), ink(2))
    a = math.radians(250 if loaf else 205); c.drawLine(x, y - 120, x + 44 * math.cos(a), y - 120 + 44 * math.sin(a), ink(3, '#A03028'))
    rect(c, x - 20, y - 200, x + 20, y - 186, '#B8B2A0', LW * .5); rect(c, x - 110, y - 214, x + 110, y - 198, '#C8C2B0', LW * .6, r=6)
    if loaf: _loaf_round(c, x, y - 214, 62, CRUST[0])


def till(c, x, y):
    """Mechanical cash till (x, y = bottom centre): heavy metal body, rows of round keys, number window, crank on the side."""
    poly(c, [(x - 110, y), (x + 110, y), (x + 96, y - 150), (x - 96, y - 150)], '#5E6458', LW * .8)
    rect(c, x - 80, y - 220, x + 80, y - 150, '#6A7064', LW * .7, r=6); rect(c, x - 56, y - 206, x + 56, y - 168, '#1E2420', LW * .4)
    for i, ch in enumerate('260'): label(c, ch, x - 30 + i * 30, y - 176, 26, '#E8D27A', align='center', skew=0)
    for r_ in range(3):
        for k in range(6): circ(c, x - 70 + k * 28, y - 120 + r_ * 30, 10, '#E8E2D2', LW * .3)
    line(c, x + 110, y - 80, x + 150, y - 80, 8, INK); circ(c, x + 152, y - 80, 12, '#3A3A36', LW * .4)


def set_bakery68(c, o):
    time = CS._t(o); rnd = random.Random(int(o.get('seed', 7))); lights, bulbs = [], []
    empty = float(o.get('empty', 0.0))
    c.drawRect(skia.Rect(-900, -600, W + 900, 1050), fp('#DCD4BE'))
    c.drawRect(skia.Rect(-900, 640, W + 900, 1050), fp('#9AA48E')); c.drawLine(-900, 640, W + 900, 640, ink(LW * .7, '#5E6A56'))
    # bread shelves on the back wall
    sx0, sx1 = -40, 1120
    rect(c, sx0, 60, sx1, 640, '#8A6A48', LW)
    for j, sy in enumerate((200, 340, 480, 620)):
        rect(c, sx0, sy, sx1, sy + 18, '#6E5236', LW * .6)
        x = sx0 + 60
        while x < sx1 - 60:
            if rnd.random() < empty: x += 90; continue
            col = rnd.choice(CRUST)
            if j == 0: _roll(c, x, sy, 26, col); x += 64
            elif j in (1, 3): _loaf_round(c, x, sy, 54, col); x += 118
            else: _loaf_long(c, x, sy, 150, col); x += 168
    for (px, py, s) in ((140, 238, '0,30'), (420, 378, '2,60'), (720, 518, '3,20'), (980, 378, '2,60')): _price(c, px, py, s)
    # shop window to the street, with a paper sign
    wx0, wy0, wx1, wy1 = 1260, 120, 1840, 700
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1)
    CS.tenement(c, wx0 - 120, wx1 + 120, wy1 + 260, .85, CS.FACADES[2], time, 21, floors=3); c.restore()
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), fp('#FFFFFF', 26))
    for (a, b, cc, d) in ((wx0 - 22, wy0 - 22, wx1 + 22, wy0), (wx0 - 22, wy1, wx1 + 22, wy1 + 22), (wx0 - 22, wy0, wx0, wy1), (wx1, wy0, wx1 + 22, wy1)):
        rect(c, a, b, cc, d, '#6E5A40', LW * .7)
    c.drawLine(wx0 + 40, wy0 + 30, wx0 + 200, wy0 + 260, ink(5, '#FFFFFF', 60))
    sign = o.get('sign', '')
    if sign:
        sw = max(220, text_w(sign, 46) + 60); scx = (wx0 + wx1) / 2
        p = skia.Path(); p.addRect(skia.Rect(scx - sw / 2, 520, scx + sw / 2, 620)); c.save(); c.rotate(-2.5, scx, 570); shape(c, p, '#F4F0E4', LW * .4)
        label(c, sign, scx, 590, 46, '#2E2E2E', align='center', skew=0)
        for tx in (scx - sw / 2 + 6, scx + sw / 2 - 30): c.drawRect(skia.Rect(tx, 512, tx + 24, 530), fp('#E8E0B8', 200))
        c.restore()
    # counter
    c.drawRect(skia.Rect(-900, 1050, W + 900, H + 600), fp('#8C8676'))
    for i in range(-6, 30):
        for j in range(3): c.drawRect(skia.Rect(i * 80 + (j % 2) * 40, 1050 + j * 32, i * 80 + (j % 2) * 40 + 39, 1050 + j * 32 + 31), fp('#7E786A' if (i + j) % 2 else '#A29C8A'))
    line(c, -900, 1050, W + 900, 1050, LW)
    rect(c, -80, 800, 1180, 1050, '#B8A888', LW); rect(c, -100, 776, 1200, 806, '#6E5A40', LW * .8)
    for i in range(5): rect(c, -40 + i * 240, 830, 170 + i * 240, 1030, '#C6B898', LW * .4, r=4)
    bread_scale(c, 260, 778, bool(o.get('loaf_on_scale', False)))
    rx = int(o.get('radio_x', 560)); CS.tube_radio(c, rx, 778, .9, bool(o.get('radio_on', False)))
    if o.get('radio_on'): lights.append(('pool', rx, 690, 220, .5))
    till(c, 880, 778)
    _loaf_long(c, 1080, 778, 120, CRUST[2])  # wrapped / waiting loaf
    # two pendant lamps
    for lx in (300, 900):
        line(c, lx, -600, lx, 20, 4, INK); poly(c, [(lx - 60, 20), (lx + 60, 20), (lx + 90, 80), (lx - 90, 80)], '#E8E2D0', LW * .6)
        if time in ('night', 'dawn'): bulbs.append((lx, 86, 140, '#FFE0A0', 110))
    if time in ('night', 'dawn'): lights.append(('pool', 600, 700, 700, .7))
    amb = CS.AMB[time] if time != 'day' else '#EEEAE2'
    return dict(floor=1050, ambient=amb, lights=lights, bulbs=bulbs, windows=[(wx0, wy0, wx1, wy1)],
                spots=[(300, 1050), (700, 1050), (1100, 1050), (1500, 1050)], radio=(rx, 700))


SETS.update(bakery68=LK._with_extras('bakery68', set_bakery68))
LK.FLOORS.update(bakery68=1050)
try:
    from . import persp as _P
    _P.PERSP.update(bakery68=lambda sp: (538.0, 1.6))
except Exception:  # persp not loaded yet: __init__ imports this module after persp
    pass
