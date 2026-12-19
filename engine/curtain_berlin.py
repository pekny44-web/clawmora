"""Behind the Curtain, episode 2 (28. 11. 2026): East Berlin 1985 / Berlin 1992.

Sets (side-on rooms like kitchen60: floor line y 1050, 320 px per metre, a 1.7 m adult at y 1050 is ~544 px):
  "berlin_stairwell"  4th-floor landing of an old Prenzlauer Berg tenement: two-tone oil-painted wall with flaking plaster,
                      two flat doors (left = hers, right = his) with name plates and bells, banister down the middle,
                      bare bulb, small courtyard window. Variant "hall" = ground floor with the row of mailboxes.
                      o: time, variant ("landing" | "hall"), note (True = paper note on the left door), bucket (x of a coal
                      bucket by the left door, 0 = none), bucket2 (x of a second bucket), name_l / name_r (plate text,
                      default unreadable bars), lit (bulb on, default True at night/dusk/dawn), seed.
  "reading_room92"    archive reading room 1992 (day): tall window, long table with green lamps, grey file folder,
                      shelves of grey boxes. Variant "interrogation" = small bare office 1986: plain wall, desk, desk lamp
                      turned toward the visitor's chair, curtained window, empty frame on the wall (no portrait).
                      o: time, variant ("archive" | "interrogation"), folder (True), seed.
Props (icons): coal_bucket (ground), kachelofen (ground, tiled stove, o: glow), door_note (o: text), stasi_file
(grey folder, o: open, name), west_letter (envelope with a stamp, o: wavy = steamed, crooked flap).
All generic: no real people, no real addresses, no insignia."""
import math
import random
import skia
from .kit import *
from . import look as LK
from . import curtain_sets as CS
from .props import ICONS, GROUND
from .sets import SETS

FLOOR = 1050
PXM = 320.0  # px per metre on these side-on sets


def _plaster(c, x0, y0, x1, y1, rnd, n=7, col='#E6DCC4'):
    """Flaking plaster patches: lighter irregular blobs with a dark edge, bits of brick showing in some."""
    for _ in range(n):
        x = rnd.uniform(x0, x1); y = rnd.uniform(y0, y1); w = rnd.uniform(40, 120); h = w * rnd.uniform(.45, .8)
        p = skia.Path(); k = 9
        for i in range(k + 1):
            a = i / k * 2 * math.pi; r = 1 + .28 * math.sin(a * 3 + x)
            px, py = x + w / 2 * r * math.cos(a), y + h / 2 * r * math.sin(a)
            p.moveTo(px, py) if i == 0 else p.lineTo(px, py)
        p.close(); shape(c, p, col, LW * .35, '#8E8470')
        if rnd.random() < .45:
            for j in range(2): rect(c, x - w * .25 + j * w * .22, y - 8, x - w * .05 + j * w * .22, y + 8, '#A8705A', LW * .25)


def _door(c, x, plate='', bell=True, col='#7A6A52', note=False):
    """Flat door 0.9 x 2.05 m, x = centre, standing on the floor: frame, two panels, handle, name plate, bell button."""
    w, h = .9 * PXM, 2.05 * PXM; x0, x1, y0 = x - w / 2, x + w / 2, FLOOR - h
    rect(c, x0 - 22, y0 - 22, x1 + 22, FLOOR, shade(col, .8), LW * .8)
    rect(c, x0, y0, x1, FLOOR, col, LW * .8)
    rect(c, x0 + 30, y0 + 34, x1 - 30, y0 + h * .46, shade(col, 1.08), LW * .5)
    rect(c, x0 + 30, y0 + h * .52, x1 - 30, FLOOR - 34, shade(col, 1.08), LW * .5)
    rect(c, x1 - 46, y0 + h * .5 - 6, x1 - 18, y0 + h * .5 + 60, '#B8A878', LW * .4, r=4); line(c, x1 - 60, y0 + h * .5 + 8, x1 - 22, y0 + h * .5 + 8, 9, '#C8B88A')
    circ(c, x - 6, y0 + h * .3, 7, '#2A2A28', LW * .3)  # peephole
    px0 = x - 70; rect(c, px0, y0 + h * .4, px0 + 140, y0 + h * .4 + 34, '#E8E0C4', LW * .35)  # name plate
    if plate: label(c, plate, x, y0 + h * .4 + 26, fit_size(plate, 24, 124), '#2E2E2E', align='center', skew=0)
    else: c.drawRect(skia.Rect(px0 + 20, y0 + h * .4 + 12, px0 + 120, y0 + h * .4 + 22), fp('#5A5650'))
    if bell: rect(c, x1 + 36, y0 + h * .48, x1 + 66, y0 + h * .48 + 40, '#D8D0BA', LW * .35, r=4); circ(c, x1 + 51, y0 + h * .48 + 20, 7, '#3A3A36', LW * .25)
    if note: door_note(c, x - 10, y0 + h * .62, .75)
    return (x0, y0, x1, FLOOR)


def door_note(c, x, y, s=1.0, text='Coal is in the hall. K.', rot=-4):
    """Small note on squared paper with a hand-written line, pinned with a tack (x, y = centre). Warm accent paper."""
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.drawRect(skia.Rect(-112, -66, 118, 72), fp((0, 0, 0), 60, blur=8))
    rect(c, -115, -70, 115, 70, '#F2DDB2', LW * .4)
    for i in range(-5, 6): c.drawLine(i * 20, -70, i * 20, 70, ink(1.2, '#C9B48E', 150))
    for j in range(-3, 4): c.drawLine(-115, j * 20, 115, j * 20, ink(1.2, '#C9B48E', 150))
    words = text.split('. ')
    for k, t_ in enumerate(words[:2]):
        t_ = t_ if t_.endswith('.') or k == len(words[:2]) - 1 else t_ + '.'
        label(c, t_, 0, -12 + k * 46, fit_size(t_, 34, 200, FONT_HAND), '#3A3046', font=FONT_HAND, align='center', skew=0)
    circ(c, 0, -60, 9, '#B8392E', LW * .3)
    c.restore()


def coal_bucket(c, x, y, s=1.0, full=True, shadow=True):
    """Zinc coal bucket (Kohleneimer) ~0.35 m, x, y = ground under the middle; heaped brown-coal briquettes."""
    c.save(); c.translate(x, y); c.scale(s, s)
    if shadow: c.drawOval(skia.Rect(-70, -10, 70, 10), fp((0, 0, 0), 70, blur=8))
    poly(c, [(-62, 0), (62, 0), (74, -128), (-74, -128)], '#8E9290', LW * .6)
    for k in (-90, -50): c.drawLine(-70, k, 70, k, ink(2.4, '#6E7270'))
    oval(c, -76, -138, 76, -118, '#5A5E5C', LW * .5)
    if full:
        rnd = random.Random(3)
        for i in range(16):
            bx = -60 + (i % 6) * 24 + rnd.uniform(-4, 4); by = -132 - (i // 6) * 12 - (12 if 1 < i % 6 < 4 else 0)
            rect(c, bx - 12, by - 8, bx + 12, by + 8, '#3A3026', LW * .25, r=3)
    p = skia.Path(); p.moveTo(-70, -128); p.cubicTo(-60, -210, 60, -210, 70, -128); c.drawPath(p, ink(4, '#4E5250'))
    c.restore()


def kachelofen(c, x, y, s=1.0, glow=0.0):
    """Tiled stove (Kachelofen) ~0.65 x 1.7 m, x, y = floor under the middle: glazed tiles, brass doors, warm glow."""
    c.save(); c.translate(x, y); c.scale(s, s)
    w, h = 130, 680  # half-width, height in prop units (400 units / m)
    c.drawOval(skia.Rect(-w - 20, -14, w + 20, 14), fp((0, 0, 0), 80, blur=10))
    rect(c, -w - 12, -60, w + 12, 0, '#6E5A48', LW * .6)
    rect(c, -w, -h, w, -60, '#C9B79A', LW * .8)
    rows = 9; th = (h - 60) / rows
    for j in range(rows):
        for i in range(3):
            tx0 = -w + i * (2 * w / 3); ty0 = -h + j * th
            rect(c, tx0 + 4, ty0 + 4, tx0 + 2 * w / 3 - 4, ty0 + th - 4, '#D8C8A8' if (i + j) % 2 else '#CDBB9A', LW * .25, r=6)
    rect(c, -w - 16, -h - 30, w + 16, -h, '#B8A486', LW * .6)
    for (dy, dh) in ((-330, 110), (-170, 70)):
        rect(c, -56, dy, 56, dy + dh, '#B08A44', LW * .5, r=6); circ(c, 40, dy + dh / 2, 7, '#7A5A2A', LW * .25)
        if glow > 0 and dy == -170: c.drawRect(skia.Rect(-50, dy + 6, 50, dy + dh - 6), fp('#F2A050', int(200 * glow), blur=6))
    if glow > 0: c.drawCircle(0, -140, 320, fp('#F2A050', int(110 * glow), blur=70))
    c.restore()


def stasi_file(c, x, y, s=1.0, open_=False, name=''):
    """Grey cardboard file folder (x, y = centre): typed label strip, string tie; open = typed pages with a code-name line."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawRect(skia.Rect(-206, -146, 214, 154), fp((0, 0, 0), 70, blur=10))
    if not open_:
        rect(c, -210, -150, 210, 150, '#9C9A92', LW * .7, r=4)
        rect(c, -120, -96, 120, -40, '#E8E4D8', LW * .4)
        if name: label(c, name, 0, -58, fit_size(name, 30, 220), '#2A2A2A', align='center', skew=0)
        else: c.drawRect(skia.Rect(-90, -74, 90, -62), fp('#3A3A36'))
        c.drawLine(-210, 40, 210, 40, ink(2, '#7E7C74')); circ(c, 200, 0, 9, '#C8C2B0', LW * .3); c.drawLine(200, 0, 240, 30, ink(3, '#E8E0C8'))
    else:
        rect(c, -420, -150, 0, 150, '#9C9A92', LW * .6, r=4); rect(c, 0, -150, 420, 150, '#9C9A92', LW * .6, r=4)
        for side in (-1, 1):
            x0 = -400 if side < 0 else 20
            rect(c, x0, -136, x0 + 380, 140, '#F0ECE0', LW * .4)
            for k in range(11):
                if side > 0 and k == 4: c.drawRect(skia.Rect(x0 + 30, -112 + k * 22, x0 + 230, -102 + k * 22), fp('#F2A050', 150)); continue
                c.drawLine(x0 + 30, -106 + k * 22, x0 + 350 - (k * 37 % 90), -106 + k * 22, ink(4, '#5A5A58', 210))
        if name: label(c, name, 230, -110, fit_size(name, 26, 160), '#2A2A2A', align='center', skew=0)
    c.restore()


def west_letter(c, x, y, s=1.0, wavy=False):
    """Thin airmail-weight envelope with a stamp and a postmark (no readable address); wavy = steamed open and re-glued."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawRect(skia.Rect(-196, -112, 204, 122), fp((0, 0, 0), 60, blur=8))
    p = skia.Path(); n = 20
    def wy(u): return (7 * math.sin(u * 9) if wavy else 0)
    p.moveTo(-200, -115 + wy(0))
    for i in range(1, n + 1): u = i / n; p.lineTo(-200 + 400 * u, -115 + wy(u))
    for i in range(n, -1, -1): u = i / n; p.lineTo(-200 + 400 * u, 115 + wy(u + .3))
    p.close(); shape(c, p, '#EEE6D2', LW * .5)
    fl = skia.Path(); off = 10 if wavy else 0
    fl.moveTo(-200, -115); fl.lineTo(off, 6 + off); fl.lineTo(200, -115); c.drawPath(fl, ink(2.6, '#B8AE96'))
    rect(c, 110, -95, 180, -15, '#7A9AB8', LW * .35); rect(c, 118, -87, 172, -23, '#9AB4C8', LW * .2)
    for k in range(3):
        q = skia.Path(); q.addArc(skia.Rect(60 - k * 10, -100 - k * 10, 140 + k * 10, -20 + k * 10), 120, 120); c.drawPath(q, ink(2, '#5A5A6A', 150))
    for k in range(3): c.drawLine(-120, 20 + k * 26, 60 - k * 30, 20 + k * 26, ink(4, '#4A4A5A', 170))
    c.restore()


# ---------------------------------------------------------------- small period details + per-frame life (28. 11. 2026)
def timer_switch(c, x, y):
    """Stairwell timer light switch (Minutenlicht): round plate with a glowing orange push button."""
    rect(c, x - 22, y - 30, x + 22, y + 30, '#D8D0BA', LW * .35, r=6); circ(c, x, y, 11, '#E8822E', LW * .3)
    c.drawCircle(x, y, 18, fp('#F2A050', 90, blur=8))


def doormat(c, x, w=220):
    rect(c, x - w / 2, FLOOR - 4, x + w / 2, FLOOR + 22, '#8A6A44', LW * .35, r=4)
    for k in range(9): c.drawLine(x - w / 2 + 12 + k * (w - 24) / 8, FLOOR, x - w / 2 + 12 + k * (w - 24) / 8, FLOOR + 18, ink(2, '#6E5232'))


def wall_calendar(c, x, y):
    """Paper wall calendar on a nail: picture half (pale landscape), month grid below; no readable text."""
    circ(c, x, y - 12, 5, '#3A3A36', LW * .2); rect(c, x - 80, y, x + 80, y + 220, '#F2EEE2', LW * .4)
    rect(c, x - 70, y + 10, x + 70, y + 100, '#A8B8A0', LW * .25); poly(c, [(x - 70, y + 100), (x - 20, y + 50), (x + 20, y + 80), (x + 70, y + 40), (x + 70, y + 100)], '#7E9070', LW * .2)
    c.drawRect(skia.Rect(x - 50, y + 112, x + 50, y + 124), fp('#B8392E', 200))
    for r_ in range(5):
        for k in range(7): c.drawRect(skia.Rect(x - 66 + k * 19, y + 134 + r_ * 16, x - 56 + k * 19, y + 142 + r_ * 16), fp('#6A6660', 160))


def dish_rack(c, x, y):
    for k in range(4): oval(c, x - 50 + k * 26, y - 70, x - 30 + k * 26, y, '#ECE8DE', LW * .3)
    rect(c, x - 70, y - 10, x + 70, y, '#8A8A84', LW * .3)


def coal_shovel(c, x, y):
    line(c, x, y - 300, x + 30, y - 40, 7, '#5A4A3A'); poly(c, [(x + 10, y - 50), (x + 60, y - 40), (x + 52, y), (x + 4, y - 8)], '#4E5250', LW * .3)


def _stove_flicker(x, y, k=1.0):
    def f(c, t):
        a = .55 + .25 * math.sin(t * 7.3) + .15 * math.sin(t * 13.1 + 1.3) + .08 * math.sin(t * 29.0)
        for tf in STOVE_FLARE:  # a fresh briquette: the fire flares up for a moment
            if 0 <= t - tf < 1.6: a += .9 * math.exp(-(t - tf) * 2.2) * min(1.0, (t - tf) * 8)
        c.drawCircle(x, y, 150 * k, fp('#F2A050', int(70 * k * max(0, a)), blur=40))
        c.drawRect(skia.Rect(x - 36 * k, y - 22 * k, x + 36 * k, y + 22 * k), fp('#FFC070', int(120 * max(0, a)), blur=6))
    return f


def _bulb_flicker(x, y):
    def f(c, t):
        dip = 1.0 if (int(t * 1.7) % 11) else max(.35, abs(math.sin(t * 40)))  # now and then a short stutter
        c.drawCircle(x, y, 60, fp('#FFE6A8', int(60 * dip), blur=20))
    return f


def _chimney_smoke(win, xs):
    x0, y0, x1, y1 = win
    def f(c, t):
        c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
        for i, sx in enumerate(xs):
            for k in range(6):
                u = ((t * .12 + k / 6 + i * .37) % 1.0); px = sx + 40 * u + 10 * math.sin(t * .8 + k); py = y1 - 40 - u * (y1 - y0)
                c.drawCircle(px, py, 14 + 30 * u, fp('#C8C4BC', int(90 * (1 - u)), blur=10))
        c.restore()
    return f


def _wisps(pts):
    """Thin coffee steam: two faint curling lines per cup (the engine's default steam is too big at table scale)."""
    def f(c, t):
        for (x, y) in pts:
            for k in range(2):
                p = skia.Path(); p.moveTo(x - 6 + k * 12, y)
                for j in range(1, 9):
                    u = j / 8; p.lineTo(x - 6 + k * 12 + 9 * math.sin(t * 1.6 + u * 5 + k * 2), y - u * 70)
                c.drawPath(p, ink(3, '#FFFFFF', 70))
    return f


def _light_snow(win):
    x0, y0, x1, y1 = win; rnd = random.Random(11); fl = [(rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(.5, 1)) for _ in range(28)]
    def f(c, t):
        c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
        for (u, v, sp_) in fl:
            px = x0 + (u * (x1 - x0) + 14 * math.sin(t * .7 + v * 9)) ; py = y0 + ((v + t * .06 * sp_) % 1.0) * (y1 - y0)
            c.drawCircle(px, py, 2.6 * sp_, fp('#F4F4F0', 200))
        c.restore()
    return f


def _beam_dust(path):
    def f(c, t):
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True); rnd = random.Random(7)
        for k in range(40):
            bx = rnd.uniform(800, 1800); by = rnd.uniform(0, 1100); sp_ = rnd.uniform(.3, 1.0)
            px = bx + 30 * math.sin(t * .3 * sp_ + k); py = (by - t * 12 * sp_) % 1100
            c.drawCircle(px, py, rnd.uniform(1.5, 3.2), fp('#FFF6DC', 150))
        c.restore()
    return f


def set_berlin_stairwell(c, o):
    time = CS._t(o); rnd = random.Random(int(o.get('seed', 5))); lights, bulbs = [], []
    hall = o.get('variant') == 'hall'
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#CFC3A6'))
    c.drawRect(skia.Rect(-900, 600, W + 900, FLOOR), fp('#7E8A70'))  # oil-paint dado
    c.drawLine(-900, 600, W + 900, 600, ink(LW * .7, '#4E5A44'))
    for k in range(5): c.drawLine(-900, 620 + k * 4, W + 900, 620 + k * 4, ink(1, '#6E7A60', 90))
    _plaster(c, -100, 80, W + 100, 560, rnd, 8); _plaster(c, -100, 640, W + 100, 1000, rnd, 4, '#98A288')
    # 29. 11. (user: period wall paint): stencilled frieze above the oil-paint dado, typical of old Berlin stairwells
    c.drawLine(-900, 560, W + 900, 560, ink(3, '#8A7A5A', 200))
    for k in range(-2, 34):
        fx_ = k * 64 + 16; dp = skia.Path(); dp.moveTo(fx_, 580); dp.lineTo(fx_ + 14, 566); dp.lineTo(fx_ + 28, 580); dp.lineTo(fx_ + 14, 594); dp.close()
        c.drawPath(dp, fp('#8A6A4A', 150)); c.drawCircle(fx_ + 46, 580, 4, fp('#7E8A70', 170))
    c.drawLine(-900, 598, W + 900, 598, ink(2, '#8A7A5A', 180))
    # small courtyard window, high on the wall
    wx0, wy0, wx1, wy1 = 860, 110, 1060, 360
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1)
    CS.tenement(c, wx0 - 260, wx1 + 260, wy1 + 420, .7, CS.FACADES[3], time, 31, floors=3)
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), fp('#DDE4EA' if time == 'day' else '#8A94A6', 64)); c.restore()  # 28. 11.: atmospheric perspective
    for (a, b, cc, d) in ((wx0 - 16, wy0 - 16, wx1 + 16, wy0), (wx0 - 16, wy1, wx1 + 16, wy1 + 16), (wx0 - 16, wy0, wx0, wy1), (wx1, wy0, wx1 + 16, wy1)):
        rect(c, a, b, cc, d, '#B8AE98', LW * .6)
    line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 10, INK); line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 5, '#B8AE98')
    doors = []; stairs = None; front = None
    if hall:
        # ground floor: front door on the left, the row of wooden mailboxes, stairs rising to the right out of the frame
        doors.append(_door(c, 260, bell=False, col='#6A5A44'))
        c.drawRect(skia.Rect(180, 470, 340, 700), fp('#C8D0D4', 160))
        bx0, by0 = 480, 560
        for r_ in range(2):
            for k in range(6):
                x0 = bx0 + k * 110; y0 = by0 + r_ * 120
                rect(c, x0, y0, x0 + 100, y0 + 110, '#8A6A48', LW * .5); rect(c, x0 + 16, y0 + 18, x0 + 84, y0 + 30, '#2A2420', LW * .2)
                rect(c, x0 + 26, y0 + 54, x0 + 74, y0 + 70, '#E8E0C4', LW * .2)
        c.drawRect(skia.Rect(bx0 - 14, by0 - 14, bx0 + 6 * 110 + 4, by0 + 244), ink(LW * .7))
        SX0, STEP_W, STEP_H = 1200, 60, 40
        pts = [(SX0, FLOOR)]
        for i in range(20): sx = SX0 + i * STEP_W; sy = FLOOR - STEP_H * (i + 1); pts += [(sx, sy), (sx + STEP_W, sy)]
        pts += [(SX0 + 20 * STEP_W, FLOOR)]; poly(c, pts, '#9A9080', LW * .5)
        for i in range(20): sx = SX0 + i * STEP_W; sy = FLOOR - STEP_H * (i + 1); c.drawLine(sx, sy, sx + STEP_W, sy, ink(4, '#6E665A')); c.drawLine(sx, sy, sx, sy + STEP_H, ink(2.5, '#7E7668'))
        hr = FLOOR - 300
        def _banister(c_, t_=0.0, SX0=SX0, STEP_W=STEP_W, STEP_H=STEP_H, hr=hr):
            # 29. 11. (user: the banister must be closer to us than a figure on the stairs): drawn IN FRONT of the figures,
            # on the near edge of the flight, starting at the second step so the bottom of the stairs stays open
            yb = FLOOR + 26; x0 = SX0 + 2 * STEP_W
            for i in range(2, 20, 2):
                sx = SX0 + i * STEP_W + 30; line(c_, sx, yb - STEP_H * (i + 1), sx, hr + 60 + 26 - (sx - SX0 + 20) * STEP_H / STEP_W, 5, '#2A2420')
            line(c_, x0, hr + 86 - (x0 - SX0 + 20) * STEP_H / STEP_W, SX0 + 20 * STEP_W, hr + 86 - 20 * STEP_H, 13, INK)
            line(c_, x0, hr + 86 - (x0 - SX0 + 20) * STEP_H / STEP_W, SX0 + 20 * STEP_W, hr + 86 - 20 * STEP_H, 7, '#6A4A30')
            line(c_, x0 + 30, yb - STEP_H * 3, x0 + 30, hr + 86 - (x0 + 30 - SX0 + 20) * STEP_H / STEP_W, 9, '#4A3424')  # newel post
            circ(c_, x0 + 30, hr + 80 - (x0 + 30 - SX0 + 20) * STEP_H / STEP_W, 11, '#6A4A30', LW * .35)
        front = _banister
        stairs = (SX0, SX0 + 20 * STEP_W, STEP_H / STEP_W, STEP_W)
    else:
        doors.append(_door(c, 420, o.get('name_l', ''), note=bool(o.get('note', False))))
        doors.append(_door(c, 1500, o.get('name_r', '')))
        doormat(c, 420); doormat(c, 1500)  # 29. 11. (user): one bell per door only - the stair-light timer switches are gone
        # 29. 11. (user): a plain stretch of wall between the two flats (the stairs no longer cut in behind a banister)
        c.drawLine(960, 600, 960, FLOOR, ink(2, '#4E5A44', 70))
    # bare bulb on a cord
    lit = o.get('lit', time in ('night', 'dusk', 'dawn'))
    line(c, 960, -600, 960, 60, 3, INK); rect(c, 948, 56, 972, 80, '#3A3A36', LW * .3)
    circ(c, 960, 100, 22, '#FFF0C0' if lit else '#D8D4C8', LW * .4)
    if lit: bulbs.append((960, 100, 150, '#FFE6A8', 120)); lights.append(('pool', 960, 560, 720, .85))
    anim = [_bulb_flicker(960, 100)] if lit else []
    # floor: worn terrazzo
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#8C8676'))
    for i in range(140): c.drawCircle(rnd.uniform(-100, W + 100), rnd.uniform(FLOOR + 4, H), rnd.uniform(1.5, 4), fp('#A69E8C', 200))
    line(c, -900, FLOOR, W + 900, FLOOR, LW)
    for bx in (o.get('bucket', 0), o.get('bucket2', 0)):
        if bx: coal_bucket(c, float(bx), FLOOR + 6, PXM / 400.0)
    amb = CS.AMB[time] if time != 'day' else '#E8E2D6'
    return dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, windows=[(wx0, wy0, wx1, wy1)],
                spots=[(420, FLOOR), (960, FLOOR), (1500, FLOOR)], doors=doors, anim=anim, stairs=stairs, front=front,
                motes='#FFF1C8' if time == 'day' else None)


def _green_lamp(c, x, y, on=True):
    rect(c, x - 10, y - 110, x + 10, y, '#B8A06A', LW * .3); oval(c, x - 40, y - 12, x + 40, y + 6, '#B8A06A', LW * .4)
    p = skia.Path(); p.moveTo(x - 70, y - 100); p.quadTo(x, y - 150, x + 70, y - 100); p.lineTo(x + 60, y - 92); p.lineTo(x - 60, y - 92); p.close()
    shape(c, p, '#2E6A4A', LW * .5)
    if on: c.drawOval(skia.Rect(x - 120, y - 40, x + 120, y + 40), fp('#FFE6A8', 70, blur=24))


def set_reading_room92(c, o):
    time = CS._t(o); rnd = random.Random(int(o.get('seed', 9))); lights, bulbs = [], []
    inter = o.get('variant') == 'interrogation'
    if inter:
        c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#C8C4B4'))
        c.drawRect(skia.Rect(-900, 640, W + 900, FLOOR), fp('#8C8E84')); c.drawLine(-900, 640, W + 900, 640, ink(LW * .6, '#5A5C54'))
        wx0, wy0, wx1, wy1 = 1320, 150, 1640, 560  # window with heavy curtains, almost closed
        c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1); c.restore()
        c.drawRect(skia.Rect(wx0 - 18, wy0 - 18, wx1 + 18, wy1 + 18), ink(LW * .7))
        rect(c, wx0 - 40, wy0 - 40, wx0 + 140, wy1 + 60, '#6A6450', LW * .6); rect(c, wx1 - 140, wy0 - 40, wx1 + 40, wy1 + 60, '#6A6450', LW * .6)
        for k in range(4): c.drawLine(wx0 - 20 + k * 40, wy0 - 30, wx0 - 20 + k * 40, wy1 + 50, ink(2, '#4E4A3A'))
        rect(c, 640, 200, 900, 440, '#B8B2A0', LW * .7); rect(c, 660, 220, 880, 420, '#D2CCBA', LW * .3)  # empty frame (no portrait)
        rect(c, 120, 300, 420, 1050, '#9A988C', LW * .7)  # filing cabinet
        for k in range(4): rect(c, 140, 320 + k * 180, 400, 480 + k * 180, '#A8A698', LW * .4); rect(c, 240, 390 + k * 180, 300, 404 + k * 180, '#5A5A54', LW * .3)
        # desk + two chairs: investigator (left, faces right) and visitor (right, faces left)
        LK.chair(c, 780, 1060, '#5A5248', 900, 1); LK.chair(c, 1500, 1060, '#5A5248', 900, -1)
        rect(c, 900, 820, 1380, 860, '#6E5E48', LW); rect(c, 920, 860, 1000, 1050, '#5E5040', LW * .6); rect(c, 1280, 860, 1360, 1050, '#5E5040', LW * .6)
        stasi_file(c, 1040, 806, .32)
        rect(c, 1110, 760, 1210, 820, '#3E4440', LW * .5, r=8); rect(c, 1100, 744, 1220, 762, '#2E3230', LW * .4, r=6)  # typewriter
        for k in range(3): c.drawLine(1122, 784 + k * 10, 1198, 784 + k * 10, ink(3, '#8A8E88'))
        rect(c, 1130, 700, 1190, 746, '#F0ECE0', LW * .3)
        oval(c, 960, 800, 1010, 818, '#8A8A84', LW * .3)  # ashtray
        # desk lamp turned toward the visitor
        rect(c, 1220, 806, 1300, 820, '#3A3A36', LW * .4); line(c, 1260, 806, 1230, 700, 8, '#3A3A36'); line(c, 1230, 700, 1290, 650, 8, '#3A3A36')
        p = skia.Path(); p.moveTo(1270, 620); p.lineTo(1340, 690); p.lineTo(1310, 710); p.lineTo(1250, 650); p.close(); shape(c, p, '#3A3A36', LW * .5)
        beam = _beam(1330, 700, 1560, 560, 1640, 900); c.drawPath(beam, fp('#FFF0C8', 60, blur=20))
        bulbs.append((1325, 700, 90, '#FFF0C8', 160)); lights.append(('pool', 1500, 760, 420, 1.0))
        c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#6E6A5E'))
        for i in range(-4, 26): c.drawLine(i * 90, FLOOR, i * 90 - 120, H, ink(2, '#5E5A50'))
        line(c, -900, FLOOR, W + 900, FLOOR, LW)
        return dict(floor=FLOOR, ambient='#2C364C' if time != 'day' else '#B8C0C8', lights=lights, bulbs=bulbs,
                    windows=[(wx0, wy0, wx1, wy1)], spots=[(780, FLOOR), (1140, FLOOR), (1500, FLOOR)], seat=900,
                    anim=[_beam_dust(beam)])
    # archive reading room, 1992
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#DCD6C6'))
    c.drawRect(skia.Rect(-900, 700, W + 900, FLOOR), fp('#B8B0A0')); c.drawLine(-900, 700, W + 900, 700, ink(LW * .6, '#8A8272'))
    wx0, wy0, wx1, wy1 = 1260, 60, 1720, 640
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, 'day' if time == 'day' else time, wy1)
    CS.tenement(c, wx0 - 200, wx1 + 200, wy1 + 360, .8, CS.FACADES[1], time, 41, floors=4)
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), fp('#DDE4EA' if time == 'day' else '#8A94A6', 64)); c.restore()  # 28. 11.: atmospheric perspective
    for (a, b, cc, d) in ((wx0 - 22, wy0 - 22, wx1 + 22, wy0), (wx0 - 22, wy1, wx1 + 22, wy1 + 22), (wx0 - 22, wy0, wx0, wy1), (wx1, wy0, wx1 + 22, wy1)):
        rect(c, a, b, cc, d, '#ECE8DC', LW * .7)
    for xx in (wx0 + (wx1 - wx0) / 3, wx0 + 2 * (wx1 - wx0) / 3): line(c, xx, wy0, xx, wy1, 10, INK); line(c, xx, wy0, xx, wy1, 5, '#ECE8DC')
    line(c, wx0, 300, wx1, 300, 10, INK); line(c, wx0, 300, wx1, 300, 5, '#ECE8DC')
    sun = _beam(wx0, wy1, wx1, wy1, 900, FLOOR + 60, 1500)
    if time == 'day': c.drawPath(sun, fp('#FFF6DC', 46, blur=18))
    # shelves with grey archive boxes
    rect(c, 40, 80, 1100, 700, '#8A7E6A', LW * .8)
    for j, sy in enumerate((220, 360, 500, 640)):
        rect(c, 40, sy, 1100, sy + 16, '#6E6252', LW * .5); x = 60
        while x < 1060:
            bw = rnd.choice((54, 60, 66)); rect(c, x, sy - 118, x + bw, sy, rnd.choice(('#9C9A92', '#A8A69C', '#908E86')), LW * .35)
            rect(c, x + 10, sy - 96, x + bw - 10, sy - 74, '#E8E4D8', LW * .2); x += bw + 4
    # long table + chairs + lamps
    LK.chair(c, 220, 1060, '#7A6A54', 900, 1); LK.chair(c, 1320, 1060, '#7A6A54', 900, -1)  # at the two table ends
    rect(c, 300, 820, 1240, 860, '#8C7454', LW)
    for lx in (330, 1200): rect(c, lx - 14, 860, lx + 14, 1050, '#6E5A40', LW * .6)
    for lx in (520, 860): _green_lamp(c, lx, 818)
    if o.get('folder', True): stasi_file(c, 1110, 806, .3)
    lights.append(('pool', 1000, 760, 520, .6))
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#9A8A6E'))
    for i in range(-6, 30):
        for j in range(3): c.drawRect(skia.Rect(i * 80 + (j % 2) * 40, FLOOR + j * 30, i * 80 + (j % 2) * 40 + 78, FLOOR + j * 30 + 28), fp('#A8987A' if (i + j) % 2 else '#8E7E64'))
    line(c, -900, FLOOR, W + 900, FLOOR, LW)
    return dict(floor=FLOOR, ambient='#EEEAE0' if time == 'day' else CS.AMB[time], lights=lights, bulbs=bulbs,
                windows=[(wx0, wy0, wx1, wy1)], spots=[(220, FLOOR), (760, FLOOR), (1320, FLOOR), (1600, FLOOR)], seat=900,
                anim=[_beam_dust(_beam(wx0, wy0, wx1, wy0, 700, FLOOR + 60, 1700))] if time == 'day' else [])


def _beam(x0, y0, x1, y1, x2, y2, x3=None):
    p = skia.Path(); p.moveTo(x0, y0)
    if x3 is None: p.lineTo(x1, y1); p.lineTo(x2, y2)
    else: p.lineTo(x1, y1); p.lineTo(x3, y2); p.lineTo(x2, y2)
    p.close(); return p


def set_berlin_kitchen(c, o):
    """Anna's kitchen, East Berlin 1985 (side-on like kitchen60; a smaller table than kitchen60: sit at 1240 / 1640).
    Left: tiled stove (Kachelofen) with a coal bucket, middle: flat door to the hall + small sink with a curtain under it
    and a wall shelf (coffee tin, cups, small radio), right: window with a lace half-curtain over the courtyard, table with
    oilcloth (0.9 m), two chairs (sit at x 1240 / 1640), pendant lamp. o: time, glow (stove fire 0..1, default .7 at night/dusk/dawn), bucket (x, default 520,
    0 = none), radio_on, seed."""
    time = CS._t(o); rnd = random.Random(int(o.get('seed', 4))); lights, bulbs = [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#D6CBB0'))
    for i in range(-10, 40):  # faded wallpaper stripes + small motif
        x = i * 64; c.drawRect(skia.Rect(x, -600, x + 22, 640), fp('#CDBF9E', 160))
        for j in range(6): c.drawCircle(x + 43, 40 + j * 110 + (i % 2) * 55, 5, fp('#B8A47E', 150))
    c.drawRect(skia.Rect(-900, 640, W + 900, FLOOR), fp('#8E9A84')); c.drawLine(-900, 640, W + 900, 640, ink(LW * .7, '#5E6A56'))
    wall2 = o.get('variant') == 'wall2'
    wx0, wy0, wx1, wy1 = 1220, 150, 1640, 560; glow = 0.0; xm = bool(o.get('christmas', False)); anim = []; radio_x = 1100
    if wall2:  # 28. 11.: the opposite wall (reverse angle): tall dresser with plates, coat hooks, small mirror, wall clock, family photo
        rect(c, 180, 250, 620, FLOOR, '#9A8466', LW); rect(c, 200, 280, 600, 600, '#B8A588', LW * .6)
        for k in range(2): rect(c, 215 + k * 195, 295, 395 + k * 195, 585, '#C9D2D0', LW * .5)
        for k in range(5): circ(c, 250 + k * 75, 360, 26, '#EDE8DC', LW * .3); circ(c, 250 + k * 75, 470, 26, '#E2DCCD', LW * .3)
        rect(c, 200, 620, 600, FLOOR - 20, '#A89272', LW * .6); line(c, 400, 630, 400, FLOOR - 30, 4, INK)
        rect(c, 760, 380, 1060, 404, '#6E5C46', LW * .6)
        for k in range(4): circ(c, 790 + k * 80, 418, 9, '#3A3028', 0)
        poly(c, [(790, 420), (845, 420), (870, 760), (770, 760)], '#6E7050', LW * .7)  # Anna's olive coat on a hook
        rect(c, 1080, 300, 1200, 440, '#C8C2B0', LW * .6, r=10); rect(c, 1092, 312, 1188, 428, '#D8E0E2', LW * .3, r=6)  # small mirror
        circ(c, 1760, 240, 58, '#EDE6D4', LW * .7); line(c, 1760, 240, 1760, 200, 5, INK); line(c, 1760, 240, 1790, 252, 5, INK)  # wall clock
        rect(c, 1500, 300, 1640, 470, '#7A6A54', LW * .6); rect(c, 1515, 315, 1625, 455, '#C8BCA2', 0)  # framed photo (no face)
    else:
        # window over the courtyard
        wx0, wy0, wx1, wy1 = 1220, 150, 1640, 560
        c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1)
        CS.tenement(c, wx0 - 120, wx1 + 120, wy1 + 300, .9, CS.FACADES[3], time, 17, floors=3)
        c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), fp('#DDE4EA' if time == 'day' else '#8A94A6', 64)); c.restore()  # 28. 11.: atmospheric perspective - the far courtyard is paler and cooler
        for (a, b, cc, d) in ((wx0 - 20, wy0 - 20, wx1 + 20, wy0), (wx0 - 20, wy1, wx1 + 20, wy1 + 20), (wx0 - 20, wy0, wx0, wy1), (wx1, wy0, wx1 + 20, wy1)):
            rect(c, a, b, cc, d, '#E8E2D2', LW * .7)
        line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 12, INK); line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 6, '#E8E2D2')
        rect(c, wx0, 330, wx1, 450, '#F2EDE0', LW * .4)
        for i in range(13):
            for j in range(4): c.drawCircle(wx0 + 18 + i * 31, 350 + j * 28, 6, ink(2, '#CFC6B0'))
        rect(c, wx0 - 40, wy1 + 20, wx1 + 40, wy1 + 44, '#CFC6B0', LW * .6)
        # door to the hall
        _door(c, 700, bell=False, col='#8A7A60')
        wall_calendar(c, 1760, 230)
        # sink with a curtain + wall shelf
        rect(c, 890, 760, 1090, 1050, '#E2D8C0', LW * .7)
        for k in range(6): c.drawLine(902 + k * 34, 790, 896 + k * 34, 1040, ink(2, '#C8B898'))
        rect(c, 870, 730, 1110, 762, '#B8B4A8', LW * .7); rect(c, 900, 700, 1080, 734, '#D8D8D2', LW * .5, r=8)
        line(c, 990, 600, 990, 700, 8, INK); line(c, 990, 600, 1030, 600, 8, INK)
        SY = 470  # 29. 11. (user: the radio shelf hung too high): shelf at ~1.8 m, within reach above the sink
        rect(c, 880, SY, 1160, SY + 18, '#7A6A54', LW * .6)
        rect(c, 900, SY - 80, 960, SY, '#B8392E', LW * .5, r=6); rect(c, 900, SY - 88, 960, SY - 72, '#8A2A22', LW * .4, r=4)  # coffee tin
        for k in range(3): circ(c, 990 + k * 34, SY - 14, 14, '#E8E4DA', LW * .3)
        radio_x = 1100; CS.tube_radio(c, radio_x, SY, .42, bool(o.get('radio_on', False)))
        dish_rack(c, 1040, 730)
        xm = bool(o.get('christmas', False))
        if xm:  # GDR Christmas: Schwibbogen in the window, Räuchermann on the shelf, Stollen on the table (o: christmas, coffee_bag)
            raeuchermann(c, 960, 300, .9)
        # tiled stove + coal bucket
        glow = float(o.get('glow', .7 if time in ('night', 'dusk', 'dawn') else 0.0))
        kachelofen(c, 300, FLOOR, PXM / 400.0, glow)
        if glow > 0:
            lights.append(('pool', 300, 940, 520, .9 * glow)); bulbs.append((300, FLOOR - 110, 110, '#F2A050', int(170 * glow)))
        bx = o.get('bucket', 520)
        if bx: coal_bucket(c, float(bx), FLOOR + 6, PXM / 400.0)
        coal_shovel(c, 430, FLOOR)
        anim = [_chimney_smoke((wx0, wy0, wx1, wy1), (1300, 1520))]
        if xm:
            schwibbogen(c, (wx0 + wx1) / 2, wy1 + 20, .9); anim += [_candles((wx0 + wx1) / 2, wy1 + 20, .9), _smoke_wisp(990, 220)]
            bulbs.append(((wx0 + wx1) / 2, wy1 - 70, 220, '#FFC870', 110)); lights.append(('pool', (wx0 + wx1) / 2, wy1, 420, .6))
        if glow > 0: anim.insert(0, _stove_flicker(300, FLOOR - 110, PXM / 400.0 * 1.25))
    # pendant lamp, floor, table, chairs
    line(c, 1440, -600, 1440, 120, 4, INK); poly(c, [(1380, 120), (1500, 120), (1540, 190), (1340, 190)], '#E8E2D0', LW * .7)
    if time in ('night', 'dawn', 'dusk'): bulbs.append((1440, 196, 160, '#FFE0A0', 120)); lights.append(('pool', 1440, 420, 640, .9))
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#8A7458'))
    for i in range(-8, 30): c.drawLine(i * 110, FLOOR, i * 110 - 60, H, ink(2.5, '#6E5A42'))
    line(c, -900, FLOOR, W + 900, FLOOR, LW)
    LK.chair(c, 1230, 1060, '#7A6A54', 900, 1); LK.chair(c, 1650, 1060, '#7A6A54', 900, -1)  # 1.3 m hip to hip
    for lx in (1330, 1550): line(c, lx, 850, lx, 1050, 14, INK); line(c, lx, 850, lx, 1050, 8, '#6A5A44')
    rect(c, 1300, 820, 1580, 870, '#D8D0BC', LW)
    for i in range(7):
        for j in range(2):
            if (i + j) % 2 == 0: c.drawRect(skia.Rect(1300 + i * 40, 820 + j * 25, 1340 + i * 40, 845 + j * 25), fp('#B8A078', 200))
    c.drawLine(1300, 820, 1580, 820, ink(LW)); c.drawLine(1300, 870, 1580, 870, ink(LW))
    steam_pts = []
    if xm: stollen(c, 1440, 822, .55)
    if o.get('coffee_bag'): west_coffee(c, float(o.get('coffee_bag')) if not isinstance(o.get('coffee_bag'), bool) else 1530, 822, .6)
    cups = o.get('cups', False)
    if cups:  # true = both cups; a list of x = only those (a character in pose "cup" brings its own mug in the hand)
        for mx in ((1390, 1490) if cups is True else cups): LK.mug(c, mx, 822, '#E8E4DA', .7); steam_pts.append((mx, 796))
    if steam_pts: anim.append(_wisps(steam_pts))
    if o.get('snow') and not wall2: anim.append(_light_snow((wx0, wy0, wx1, wy1)))
    amb = CS.AMB[time] if time != 'day' else '#EEEAE2'
    return dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, windows=[] if wall2 else [(wx0, wy0, wx1, wy1)],
                spots=[(520, FLOOR), (700, FLOOR), (1000, FLOOR), (1440, FLOOR)], seat=900, radio=(radio_x, 450),
                anim=anim, motes='#FFF1C8' if time == 'day' else None)


# ---------------------------------------------------------------- seated arms at a table (28. 11. 2026)
# Profile sitters at a side-on table (kitchen60 / berlin_kitchen / reading_room92 / interrogation desk):
#   pose "table" = both forearms rest on the table top, hands forward;  "cup" = the near hand holds the character's own
#   mug (drawn with the hand, so leave that cup out of the set: berlin_kitchen "cups": [1490]), the other forearm on the
#   table, and every ~6.5 s a sip: the mug rises to the mouth, tilts, and goes back down;  "pat" = one hand reaches across the
#   table and pats the other person's hand twice right after the beat (Christmas Eve); "hand_out" = the same reach
#   without patting (the other person's hand meets it: use it for the one being patted);
#   "hands_folded" = hands together on the table (listening, being questioned); seated "idle" now rests the hands on the
#   thighs instead of letting the arms hang beside the chair.
from . import kit as _K
_K.ARM.update(table=((-130, -238), (-232, -264), True), cup=((-132, -240), (-244, -270), True),
              sip=((-196, -262), (-170, -346), True), folded=((-130, -238), (-218, -264), True),
              thigh=((-98, -237), (-163, -219), True),
              reach_table=((-168, -246), (-360, -266), True), reach_table_low=((-168, -240), (-360, -254), True))
_K.ARM.update(collar=((-128, -282), (-46, -336), True), coat_back=((-96, -246), (-118, -176), True),
              hang_up=((-150, -380), (-120, -500), True))
_K.POSES.update(table=('table', 'table'), cup=('table', 'cup'), hands_folded=('folded', 'folded'), pat=('table', 'reach_table'), hand_out=('table', 'reach_table'))


# ---------------------------------------------------------------- Christmas 1985 (GDR): Erzgebirge folk art, Stollen, Western coffee
def _arch_pt(u):  # point on the Schwibbogen's outer curve (cubic -170,0 / -170,-150 / 170,-150 / 170,0)
    m = 1 - u; xx = m ** 3 * -170 + 3 * m * m * u * -170 + 3 * m * u * u * 170 + u ** 3 * 170
    yy = 3 * m * m * u * -150 + 3 * m * u * u * -150; return xx, yy


def schwibbogen(c, x, y, s=1.0, lit=True):
    """Erzgebirge candle arch (Schwibbogen) on a window sill (x, y = bottom centre): black fretwork arch, village and
    forest silhouettes, seven candles. Lit = warm flames (the glow itself is animated by _candles)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    p = skia.Path(); p.moveTo(-170, 0); p.cubicTo(-170, -150, 170, -150, 170, 0); p.lineTo(150, 0); p.cubicTo(150, -122, -150, -122, -150, 0); p.close()
    shape(c, p, '#2A2420', LW * .3)
    rect(c, -180, -14, 180, 0, '#2A2420', LW * .3)
    for (hx_, hw, hh) in ((-90, 40, 46), (-40, 34, 38), (20, 46, 52), (80, 36, 40)):
        poly(c, [(hx_ - hw / 2, -14), (hx_ - hw / 2, -14 - hh * .6), (hx_, -14 - hh), (hx_ + hw / 2, -14 - hh * .6), (hx_ + hw / 2, -14)], '#2A2420', LW * .2)
    for tx in (-130, 128): poly(c, [(tx - 16, -14), (tx, -70), (tx + 16, -14)], '#2A2420', LW * .2)
    for k in range(7):
        cx, cy = _arch_pt((k + 1) / 8); cy += 2
        rect(c, cx - 5, cy - 26, cx + 5, cy, '#F2EEE2', LW * .2)
        if lit: c.drawOval(skia.Rect(cx - 5, cy - 42, cx + 5, cy - 26), fp('#FFD27A'))
    c.restore()


def _candles(x, y, s):
    pts = [(x + _arch_pt((k + 1) / 8)[0] * s, y + (_arch_pt((k + 1) / 8)[1] + 2 - 34) * s) for k in range(7)]
    def f(c, t):
        for i, (cx, cy) in enumerate(pts):
            a = .75 + .2 * math.sin(t * 9 + i * 1.7) + .08 * math.sin(t * 23 + i)
            c.drawCircle(cx, cy, 26 * s, fp('#FFC870', int(110 * a), blur=10))
    return f


def raeuchermann(c, x, y, s=1.0):
    """Small turned-wood smoking man (Räuchermann) ~15 cm: round hat, painted coat, pipe; a cone smoulders inside."""
    c.save(); c.translate(x, y); c.scale(s, s)
    rect(c, -26, -8, 26, 0, '#8A6A44', LW * .3)
    poly(c, [(-22, -8), (22, -8), (16, -70), (-16, -70)], '#3E6A4A', LW * .35)
    circ(c, 0, -86, 17, '#E8C8A0', LW * .3); rect(c, -24, -104, 24, -98, '#2A2420', LW * .25); rect(c, -14, -126, 14, -102, '#2A2420', LW * .25)
    c.drawLine(10, -80, 32, -74, ink(3, '#6A4A30')); circ(c, 34, -76, 5, '#6A4A30', LW * .2)
    for k in range(3): circ(c, 0, -60 + k * 16, 3, '#E8D27A', LW * .1)
    c.restore()


def _smoke_wisp(x, y):
    def f(c, t):
        for k in range(5):
            u = ((t * .25 + k / 5) % 1.0); c.drawCircle(x + 10 * math.sin(t * 1.3 + k) + 18 * u, y - 70 * u, 4 + 10 * u, fp('#E8E4DC', int(110 * (1 - u)), blur=6))
    return f


def stollen(c, x, y, s=1.0):
    """Christmas Stollen on a plate (x, y = plate bottom centre), dusted with sugar, one slice cut."""
    c.save(); c.translate(x, y); c.scale(s, s)
    oval(c, -110, -16, 110, 4, '#ECE8DE', LW * .4)
    p = skia.Path(); p.moveTo(-86, -10); p.cubicTo(-90, -70, 60, -74, 70, -12); p.close(); shape(c, p, '#E8DCC0', LW * .4)
    for k in range(6): c.drawCircle(-60 + k * 22, -40 + (k % 2) * 8, 3, fp('#8A4A2A'))
    rect(c, 74, -36, 96, -10, '#E8DCC0', LW * .3)
    c.restore()


def west_coffee(c, x, y, s=1.0):
    """A small vacuum-packed bag of Western coffee (no brand: plain red band, gold stripe). x, y = bottom centre."""
    c.save(); c.translate(x, y); c.scale(s, s)
    rect(c, -34, -110, 34, 0, '#B8392E', LW * .4, r=6); c.drawRect(skia.Rect(-34, -64, 34, -52), fp('#E2C05A'))
    for k in range(3): c.drawLine(-26 + k * 26, -104, -22 + k * 26, -76, ink(2, '#8A2A22'))
    label(c, 'KAFFEE', 0, -24, 15, '#F2EEE2', align='center', skew=0)
    c.restore()


def coat_rack(c, x, y, s=1.0, coat='#6E7050', hat=None, scarf=None):  # coat None = empty rack
    """Standing wooden coat rack ~1.8 m (x, y = floor under the middle) with a coat hung on a hook; optional hat on top
    and a scarf. Use it so seated characters are never drawn in their coats (the coat hangs here instead)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawOval(skia.Rect(-120, -12, 120, 12), fp((0, 0, 0), 70, blur=8))
    for a in (-1, 1): line(c, 0, -40, a * 110, 0, 12, INK); line(c, 0, -40, a * 110, 0, 6, '#6A4A30')
    line(c, 0, 0, 0, -720, 16, INK); line(c, 0, 0, 0, -720, 9, '#7A5636'); circ(c, 0, -726, 14, '#7A5636', LW * .4)
    for a in (-1, 1): line(c, 0, -680, a * 70, -720, 7, INK)
    if not coat: c.restore(); return
    _hanging_coat(c, coat, scarf); c.restore()
    if hat: c.save(); c.translate(x, y); c.scale(s, s); oval(c, -60, -760, 60, -726, hat, LW * .4); rect(c, -38, -800, 38, -744, hat, LW * .4, r=14); c.restore()


def hanging_coat(c, x, ytop, s, coat='#6E7050'):
    """The coat alone, hanging from its collar at (x, ytop) - carried up to the hook by the hand."""
    c.save(); c.translate(x, ytop + 700 * s); c.scale(s, s); _hanging_coat(c, coat, None); c.restore()


def _hanging_coat(c, coat, scarf):
    p = skia.Path(); p.moveTo(-70, -660); p.quadTo(0, -700, 70, -660); p.lineTo(96, -220); p.quadTo(0, -196, -96, -220); p.close()
    shape(c, p, coat, LW * .6); c.drawLine(10, -650, 16, -230, ink(LW * .4))
    for yy in (-560, -470, -380): c.drawCircle(24, yy, 6, fp(shade(coat, .6)))
    rect(c, -70, -470, 70, -440, shade(coat, .82), LW * .25)
    sl = skia.Path(); sl.moveTo(-60, -640); sl.quadTo(-96, -470, -70, -300); sl.lineTo(-36, -300); sl.quadTo(-60, -460, -30, -630); sl.close(); shape(c, sl, shade(coat, .92), LW * .4)
    if scarf: rect(c, -26, -690, 26, -380, scarf, LW * .35, r=10)


def ic_briquette(c, t, o):
    rect(c, -60, -34, 60, 34, '#3A3026', LW * .6, r=10); c.drawLine(-40, -10, 40, -10, ink(3, '#5A4A3A'))


def ic_coffee_pot(c, t, o):
    """Enamel coffee pot held by the handle; o: tilt 0..1 (pours a thin stream from the spout), face."""
    f = o.get('face', 1); tl = float(o.get('tilt', 0.0)); c.save(); c.scale(f, 1); c.rotate(48 * tl)
    p = skia.Path(); p.moveTo(-60, -170); p.lineTo(60, -170); p.lineTo(90, 60); p.quadTo(0, 90, -90, 60); p.close(); shape(c, p, '#E8E4DA', LW * .7)
    rect(c, -70, -190, 70, -166, '#2E4E6A', LW * .5, r=8); c.drawLine(-86, 20, 86, 20, ink(6, '#2E4E6A'))
    sp = skia.Path(); sp.moveTo(80, -60); sp.lineTo(170, -150); sp.lineTo(176, -136); sp.lineTo(92, -30); sp.close(); shape(c, sp, '#E8E4DA', LW * .5)
    hd = skia.Path(); hd.addArc(skia.Rect(-150, -150, -50, 0), 90, 180); c.drawPath(hd, ink(14)); c.drawPath(hd, ink(7, '#2E4E6A'))
    c.restore()
    if tl > .45:  # the stream falls straight down from the tipped spout
        a = math.radians(48 * tl); sx = f * (176 * math.cos(a) + 136 * math.sin(a)); sy = -136 * math.cos(a) + 176 * math.sin(a)
        c.drawLine(sx, sy, sx + f * 6, sy + 260, ink(9, '#5A3A22', int(220 * min(1.0, (tl - .45) * 4))))


ICONS.update(briquette=ic_briquette, coffee_pot=ic_coffee_pot)
_K.ARM.update(reach_floor=((-150, -230), (-250, -150), True), stove_door=((-160, -240), (-300, -200), True),
              pour=((-130, -262), (-150, -268), True),
              read=((-120, -250), (-128, -290), True))  # 28. 11.: paper held up in front of the chest, read


# ---------------------------------------------------------------- icons
def ic_coal_bucket(c, t, o): coal_bucket(c, 0, 150, 1.6, o.get('full', True))
def ic_kachelofen(c, t, o): kachelofen(c, 0, 330, .95, float(o.get('glow', .6)) * (.85 + .15 * math.sin(t * 2.3)))
def ic_door_note(c, t, o): door_note(c, 0, 0, 1.6, o.get('text', 'Coal is in the hall. K.'))
def ic_stasi_file(c, t, o):
    stasi_file(c, 0, 0, 1.0, bool(o.get('open', False)), o.get('name', ''))
    fl = o.get('flip')  # seconds between page turns: a page lifts from the right and falls onto the left
    if fl and o.get('open'):
        ph = (o.get('since', t) % float(fl)) / float(fl)
        if ph < .45:
            u = ph / .45; ang = math.pi * u; w_ = 380 * math.cos(ang); lift = 60 * math.sin(ang)
            p = skia.Path(); p.moveTo(0, -136); p.lineTo(w_, -136 - lift); p.lineTo(w_, 140 - lift * .6); p.lineTo(0, 140); p.close()
            shape(c, p, '#F6F2E8' if w_ > 0 else '#E8E4D8', LW * .4)
            for k in range(6): c.drawLine(min(0, w_) + abs(w_) * .1, -100 + k * 30 - lift * .5, max(0, w_) - abs(w_) * .15, -100 + k * 30 - lift * .5, ink(3, '#8A8A86', int(160 * abs(math.cos(ang)))))
def ic_west_letter(c, t, o): west_letter(c, 0, 0, 1.1, bool(o.get('wavy', False)))


def ic_schwibbogen(c, t, o): schwibbogen(c, 0, 120, 1.6); _candles(0, 120, 1.6)(c, t)
def ic_west_coffee(c, t, o): west_coffee(c, 0, 140, 2.4)
def ic_raeuchermann(c, t, o): raeuchermann(c, 0, 160, 2.6); _smoke_wisp(90, -40)(c, t)


STOVE_FLARE = []  # times when a briquette goes into the stove (the fire flares up)
COAT_HUNG = {}  # actor id -> time the coat lands on the rack (set by the "coat_off" action)


def ic_coat_rack(c, t, o):
    h = o.get('hang'); shown = not h or t >= COAT_HUNG.get(h, 1e9)
    coat_rack(c, 0, 0, 1.0, o.get('coat', '#6E7050') if shown else None, o.get('hat') if shown else None, o.get('scarf') if shown else None)


def ic_coat_bundle(c, t, o):
    """A coat held in front of the body, just taken off: collar in the hands, the rest hanging down in folds."""
    col = o.get('coat', '#6E7050'); dk = shade(col, .78)
    p = skia.Path(); p.moveTo(-150, -60); p.quadTo(0, -110, 150, -60); p.lineTo(170, 330); p.quadTo(0, 370, -170, 330); p.close()
    shape(c, p, col, LW * .6)
    for k in (-80, 10, 90): c.drawLine(k, -40, k + 12, 330, ink(LW * .35, dk))
    rect(c, -110, 60, 110, 96, dk, LW * .3)  # belt loop band
    sl = skia.Path(); sl.moveTo(110, -50); sl.quadTo(190, 100, 150, 260); sl.lineTo(112, 260); sl.quadTo(140, 110, 80, -40); sl.close(); shape(c, sl, shade(col, .9), LW * .4)
    for yy in (0, 70, 140): c.drawCircle(-20, yy, 7, fp(shade(col, .55)))


ICONS.update(coat_rack=ic_coat_rack, coat_bundle=ic_coat_bundle)
GROUND.update({'coat_rack'})
ICONS.update(schwibbogen=ic_schwibbogen, west_coffee=ic_west_coffee, raeuchermann=ic_raeuchermann)
def suitcase(c, x, y, s=1.0, col='#7A5A3C', shadow=True):
    """29. 11.: period cardboard suitcase ~0.62 x 0.40 m with metal corners and a handle; x, y = ground under the middle (grip at y - 178)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    if shadow: c.drawOval(skia.Rect(-120, -10, 120, 10), fp((0, 0, 0), 70, blur=8))
    h_ = skia.Path(); h_.addArc(skia.Rect(-30, -182, 30, -150), 180, 180); c.drawPath(h_, ink(9, INK)); c.drawPath(h_, ink(5, shade(col, .6)))
    rect(c, -124, -160, 124, 0, col, LW * .6, r=10)
    c.drawRect(skia.Rect(-124, -112, 124, -104), fp(shade(col, .72)))
    for sx in (-1, 1):
        rect(c, sx * 70 - 9, -118, sx * 70 + 9, -98, '#A8A08C', LW * .35, r=2)
        for (cx_, cy_) in ((sx * 112, -148), (sx * 112, -12)):
            k_ = skia.Path(); k_.addCircle(cx_, cy_, 13); c.save(); c.clipRect(skia.Rect(-124, -160, 124, 0)); c.drawPath(k_, fp('#9A927E')); c.restore()
    c.drawRect(skia.Rect(-124, -160, 124, -128), fp('#FFFFFF', 22)); c.restore()


def moving_box(c, x, y, s=1.0, col='#B4946A', shadow=True):
    """29. 11.: cardboard box tied with string ~0.5 x 0.38 m; x, y = ground under the middle."""
    c.save(); c.translate(x, y); c.scale(s, s)
    if shadow: c.drawOval(skia.Rect(-100, -10, 100, 10), fp((0, 0, 0), 70, blur=8))
    rect(c, -100, -150, 100, 0, col, LW * .6, r=4); poly(c, [(-100, -150), (100, -150), (88, -168), (-88, -168)], shade(col, 1.12), LW * .5)
    c.drawLine(0, -168, 0, 0, ink(3, '#6A5A40')); c.drawLine(-100, -78, 100, -78, ink(3, '#6A5A40')); c.restore()


def ic_suitcase(c, t, o): suitcase(c, 0, 150, 1.5, o.get('col', '#7A5A3C'))
def ic_moving_box(c, t, o): moving_box(c, 0, 150, 1.6, o.get('col', '#B4946A'))


CARRY = dict(coal_bucket=(coal_bucket, .62, 196.0, 7.0), suitcase=(suitcase, .82, 180.0, 3.0))  # things that hang from the near hand: (draw, scale, grip height, swing deg)
ICONS.update(suitcase=ic_suitcase, moving_box=ic_moving_box)
GROUND.update({'suitcase', 'moving_box'})
ICONS.update(coal_bucket=ic_coal_bucket, kachelofen=ic_kachelofen, door_note=ic_door_note, stasi_file=ic_stasi_file, west_letter=ic_west_letter)
GROUND.update({'coal_bucket', 'kachelofen'})
SETS.update(berlin_stairwell=LK._with_extras('berlin_stairwell', set_berlin_stairwell),
            reading_room92=LK._with_extras('reading_room92', set_reading_room92),
            berlin_kitchen=LK._with_extras('berlin_kitchen', set_berlin_kitchen))
LK.FLOORS.update(berlin_stairwell=FLOOR, reading_room92=FLOOR, berlin_kitchen=FLOOR)
from . import sets as _S  # the sets draw their own chairs: the engine must not add a second one
_S.SEAT_SPANS.update(berlin_kitchen=[(1180, 1290), (1590, 1700)], reading_room92=[(170, 270), (730, 830), (1270, 1370), (1450, 1550)])
try:
    from . import persp as _P
    _P.PERSP.update(berlin_stairwell=lambda sp: (538.0, 1.6), reading_room92=lambda sp: (538.0, 1.6), berlin_kitchen=lambda sp: (538.0, 1.6))
except Exception:
    pass
