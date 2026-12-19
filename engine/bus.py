"""Bus episode (part 6 of the thinking series, 27. 11. 2026): city bus interior set with the city scrolling past the windows,
swaying hand straps and passing street-light glows; props for the story (stop button, STOP REQUESTED sign, a bus seen from the
street, a bus stop, a giant cactus, a gift bag, knitting, a sandwich) and a birthday-party dressing for the living room.
All original drawings in the channel ink style. Popis: references/bus.md."""
import math
import random
import skia
from .kit import *
from .props import ICONS
from . import sets as S
from .sets import SETS, AMBIENT

SEAT_FAB, SEAT_FAB_D = '#2F4E7A', '#243E63'
POLE = '#E8B931'
WALL, WALL_D = '#DCD5C6', '#C9C0AE'
WIN_Y0, WIN_Y1 = 262, 560
WINS = ((150, 700), (735, 1285), (1320, 1840))
SKY = dict(night=('#1A2560', '#2E3B80'), dusk=('#6A4A86', '#E89A7A'), day=('#8CC8EC', '#D8EEF8'))


def _moquette(c, path, base):
    """Classic bus seat fabric: a small repeating pattern of dots and dashes, clipped to the seat."""
    c.save(); c.clipPath(path, doAntiAlias=True); r = random.Random(11)
    b = path.getBounds()
    y = b.top() + 10
    while y < b.bottom():
        x = b.left() + (18 if int(y) % 2 else 0)
        while x < b.right():
            k = r.random()
            if k < .35: c.drawCircle(x, y, 5, fp('#E8B931', 210))
            elif k < .6: c.drawLine(x - 8, y, x + 8, y, ink(4, '#3FA7A0', 220))
            elif k < .72: c.drawCircle(x, y, 4, fp('#D9534A', 200))
            x += 36
        y += 30
    c.restore()


def _outside_layers(seed=4):
    r = random.Random(seed); far, near = [], []
    x = 0
    while x < 3600:  # far blocks of the city
        w = r.uniform(120, 260); h = r.uniform(90, 230); far.append((x, w, h, r.random())); x += w + r.uniform(10, 60)
    x = 0
    while x < 3600:  # near things: street lamps, trees, shop fronts
        near.append((x, r.choice(('lamp', 'lamp', 'tree', 'shop')), r.random())); x += r.uniform(380, 620)
    return far, near


_LAY = _outside_layers()


def outside(c, t, x0, y0, x1, y1, time, speed=1.0, moving=True):
    """The street seen from a moving bus: sky, far city blocks (slow) and near lamps/trees/shops (fast), clipped to the window."""
    c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
    s0, s1 = SKY.get(time, SKY['night'])
    c.drawRect(skia.Rect(x0, y0, x1, y1), sp(linear(0, y0, 0, y1, [hx(s0), hx(s1)])))
    off_f = (t * 70 * speed if moving else 0) % 3600; off_n = (t * 420 * speed if moving else 0) % 3600
    base = y1 + 10
    lit = time != 'day'
    blk = dict(night='#121A46', dusk='#4A3560', day='#A9B6C6')[time]
    for rep in (0, 3600):
        for (bx, w, h, q) in _LAY[0]:
            xx = bx - off_f + rep - 600
            if xx > x1 or xx + w < x0: continue
            c.drawRect(skia.Rect(xx, base - h, xx + w, base), fp(blk))
            if lit:
                rr = random.Random(int(bx))
                for j in range(int(h // 34)):
                    for i in range(int(w // 34)):
                        if rr.random() < .35: c.drawRect(skia.Rect(xx + 12 + i * 34, base - h + 14 + j * 34, xx + 26 + i * 34, base - h + 30 + j * 34), fp('#F2D88C', 200))
    for rep in (0, 3600):
        for (nx, kind, q) in _LAY[1]:
            xx = nx - off_n + rep - 600
            if xx > x1 + 200 or xx < x0 - 300: continue
            if kind == 'lamp':
                c.drawLine(xx, base, xx, y0 + 40, ink(14, '#1A1A22')); c.drawLine(xx, y0 + 40, xx + 50, y0 + 30, ink(10, '#1A1A22'))
                if lit:
                    c.drawCircle(xx + 50, y0 + 40, 14, fp('#FFF0B4')); c.drawCircle(xx + 50, y0 + 40, 80, fp('#FFE08A', 70, blur=24))
            elif kind == 'tree':
                c.drawLine(xx, base, xx, base - 90, ink(18, '#2A1E1A'))
                c.drawCircle(xx, base - 150, 90, fp('#1E3A2E' if lit else '#4E8A5E')); c.drawCircle(xx + 60, base - 110, 60, fp('#24452F' if lit else '#5E9C68'))
            else:
                c.drawRect(skia.Rect(xx - 120, base - 150, xx + 120, base), fp('#3A2A40' if lit else '#C9A98A'))
                c.drawRect(skia.Rect(xx - 96, base - 120, xx + 96, base - 20), fp('#F6DE96' if lit else '#BFE3F2'))
                if lit: c.drawRect(skia.Rect(xx - 110, base - 130, xx + 110, base - 10), fp('#FFD98A', 60, blur=20))
    c.drawRect(skia.Rect(x0, y0, x1, y1), fp('#FFFFFF', 26))  # glass
    gl = skia.Path(); gl.moveTo(x0 + 40, y1); gl.lineTo(x0 + 140, y0); gl.lineTo(x0 + 200, y0); gl.lineTo(x0 + 100, y1); gl.close()
    c.drawPath(gl, fp('#FFFFFF', 30))
    c.restore()


def _strap(c, x, y, t, i, moving):
    a = (5 * math.sin(t * 1.7 + i * .9) + (3 if moving else 0)) if moving else 1.5 * math.sin(t * 1.1 + i)
    c.save(); c.translate(x, y); c.rotate(a)
    c.drawLine(0, 0, 0, 92, ink(14, INK)); c.drawLine(0, 0, 0, 92, ink(7, '#3A3A46'))
    h = skia.Path(); h.moveTo(0, 88); h.lineTo(-30, 150); h.quadTo(0, 166, 30, 150); h.close()
    c.drawPath(h, ink(16, INK)); c.drawPath(h, ink(8, '#F2F0EA')); c.restore()


def set_bus(c, o):
    """City bus interior, side view: a row of blue patterned seats along the wall (sit x 220-1700), big windows with the city moving
    past, a grab rail with swaying straps, yellow poles with red stop buttons, an ad strip. Keys: time (night default), ad (text of the
    poster over the left window), moving (True: the outside scrolls, straps sway), speed (1.0), sign (text of the LED panel, dark)."""
    time = o.get('time', 'night'); moving = o.get('moving', True)
    c.drawRect(skia.Rect(-900, -600, W + 900, 150), fp('#EDE6D6'))  # ceiling
    for x0 in (120, 760, 1400):
        rect(c, x0, 40, x0 + 420, 76, '#FFF7DC', LW * .7, r=16); c.drawRect(skia.Rect(x0 - 20, 20, x0 + 440, 96), fp('#FFF4C8', 90, blur=20))
    c.drawRect(skia.Rect(-900, 150, W + 900, 640), fp(WALL))  # wall
    rect(c, -900, 168, W + 900, 236, '#C9C0AE', LW * .6)  # ad strip
    ad = o.get('ad')
    if ad is not False:
        rect(c, 190, 176, 660, 228, '#F6EBD9', LW * .6, r=6); rect(c, 196, 182, 236, 222, '#9A8FBF', LW * .4, r=4)
        if ad: label(c, ad, 438, 216, fit_size(ad, 34, 380), INK, align='center', skew=-0.08)
    rect(c, 780, 176, 1240, 228, '#BFE3D2', LW * .6, r=6); c.drawCircle(820, 202, 16, fp('#F2C14E')); c.drawLine(860, 202, 1200, 202, ink(10, '#7FB89C'))
    rect(c, 1380, 178, 1780, 226, '#1A1416', LW * .7, r=8)  # LED panel (lit by the bus_sign prop)
    sg = o.get('sign', 'NEXT STOP')
    if sg: label(c, sg, 1580, 214, fit_size(sg, 30, 360), '#6A3A22', align='center', skew=0, font=MARKER)
    for (a, b) in WINS:  # window frames (the view is drawn per frame)
        rect(c, a - 16, WIN_Y0 - 16, b + 16, WIN_Y1 + 16, '#2E3440', LW, r=28)
        rect(c, a, WIN_Y0, b, WIN_Y1, '#1A2560', LW * .6, r=18)
        c.drawLine(a, WIN_Y0 + 70, b, WIN_Y0 + 70, ink(10, '#2E3440'))  # top vent bar
    rect(c, -900, 586, W + 900, 640, WALL_D, LW * .6)
    c.drawRect(skia.Rect(-900, 640, W + 900, 1040), fp('#B7AE9C'))
    # seats: backs, then cushions
    for k in range(8):
        x0 = 200 + k * 190; bk = skia.Path(); bk.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0 + 6, 640, x0 + 184, 880), 34, 34))
        shape(c, bk, SEAT_FAB, LW); _moquette(c, bk, SEAT_FAB)
        c.drawLine(x0 + 30, 660, x0 + 160, 660, ink(6, shade(SEAT_FAB, 1.3), 140))
        rect(c, x0 + 60, 632, x0 + 130, 650, '#C9C0AE', LW * .5, r=8)  # grab handle on top of the seat
    cush = skia.Path(); cush.addRRect(skia.RRect.MakeRectXY(skia.Rect(196, 858, 1724, 916), 22, 22)); shape(c, cush, SEAT_FAB_D, LW)
    _moquette(c, cush, SEAT_FAB_D)
    for k in range(1, 8): c.drawLine(200 + k * 190, 862, 200 + k * 190, 912, ink(4, shade(SEAT_FAB_D, .7)))
    c.drawRect(skia.Rect(196, 916, 1724, 1040), fp('#2A2A34'))  # under the seats
    for k in range(5): c.drawLine(260 + k * 360, 916, 260 + k * 360, 1040, ink(14, '#8A8E98'))
    c.drawRect(skia.Rect(-900, 1040, W + 900, H + 600), fp('#5A5F6B'))  # floor
    r_ = random.Random(3)
    for _ in range(160): c.drawCircle(r_.uniform(-200, W + 200), r_.uniform(1050, H + 80), 3, fp('#6E7380'))
    c.drawRect(skia.Rect(-900, 1036, W + 900, 1048), fp('#E8B931')); line(c, -900, 1036, W + 900, 1036, LW * .6)
    # grab rail + poles with stop buttons
    line(c, -900, 150, W + 900, 150, 22, INK); line(c, -900, 150, W + 900, 150, 12, '#C9CDD6')
    for px in (110, 1810):
        line(c, px, 150, px, 1040, 24, INK); line(c, px, 150, px, 1040, 14, POLE)
        rect(c, px - 22, 700, px + 22, 750, '#2A2A34', LW * .6, r=8); circ(c, px, 725, 13, '#C8242C', LW * .5)
    lights = [('path', skia.Path.Rect(skia.Rect(a, WIN_Y0, b, WIN_Y1)), .95, 14) for (a, b) in WINS]
    lights += [('pool', 330, 60, 700, .8), ('pool', 970, 60, 700, .8), ('pool', 1610, 60, 700, .8), ('oval', 960, 1040, 900, 130, .7)]
    info = dict(floor=1040, ambient=dict(night='#7A80B0', dusk='#A890AE', day=AMBIENT['day'])[time], lights=lights,
                bulbs=[(330, 58, 260, '#FFF4C8', 70), (970, 58, 260, '#FFF4C8', 70), (1610, 58, 260, '#FFF4C8', 70)],
                spots=[(500, 1040), (960, 1040), (1420, 1040)], seat=880, windows=[(a, WIN_Y0, b, WIN_Y1) for (a, b) in WINS])
    spd = float(o.get('speed', 1.0))

    def anim(c_, t):
        for (a, b) in WINS: outside(c_, t, a, WIN_Y0, b, WIN_Y1, time, spd, moving)
        if moving and time != 'day':  # a warm glow sweeps along the wall each time a street lamp passes
            ph = (t * 420 * spd / 470) % 1.0; gx = W + 300 - ph * (W + 900)
            c_.drawRect(skia.Rect(gx - 260, 150, gx + 260, 900), fp('#FFD98A', 34, blur=60))
        for i, sx in enumerate(range(230, 1800, 250)): _strap(c_, sx, 160, t, i, moving)
    info['anim'] = [anim]
    return info


# ---------------------------------------------------------------- props
def ic_stop_button(c, t, o):
    """Big red STOP button on a yellow pole (close-up). o: pressed (seconds after appearing -> it sinks and glows), text ('STOP')."""
    since = o.get('since', t); pr = o.get('pressed'); on = pr is True or (isinstance(pr, (int, float)) and since >= pr)
    rect(c, -44, -420, 44, 420, POLE, LW, r=20)
    for k in range(3): c.drawLine(-30, -380 + k * 300, -30, -300 + k * 300, ink(8, shade(POLE, 1.25), 160))
    rect(c, -150, -130, 150, 130, '#2A2A34', LW, r=34)
    dip = 10 if on else 0
    if on:
        for k in range(3):
            ph = (since * 1.2 + k / 3) % 1; rr = 120 + ph * 120
            c.drawCircle(0, dip, rr, ink(LW * .8, '#FF5A5A', int(150 * (1 - ph))))
        c.drawCircle(0, dip, 150, fp('#FF4040', 90, blur=30))
    circ(c, 0, dip, 92, '#E2342C' if on else '#B8242C', LW)
    c.drawArc(skia.Rect(-70, -70 + dip, 70, 70 + dip), 200, 80, False, ink(10, '#FF8A80', 200))
    label(c, o.get('text', 'STOP'), 0, 22 + dip, 54, '#FFFFFF', align='center', stroke=6, skew=0)


def ic_bus_sign(c, t, o):
    """The LED panel lit: STOP REQUESTED in orange dots. o: text, blink (True)."""
    since = o.get('since', t); txt = o.get('text', 'STOP REQUESTED')
    rect(c, -300, -46, 300, 46, '#1A1416', LW, r=10)
    a = 255 if (not o.get('blink', True)) or since > 1.2 or (since * 3) % 1 < .6 else 90
    c.drawRect(skia.Rect(-290, -36, 290, 36), fp('#FF8A2A', int(a * .25), blur=14))
    label(c, txt, 0, 18, fit_size(txt, 44, 540), '#FFB04A', align='center', skew=0, font=MARKER, alpha=a / 255)


def ic_bus(c, t, o):
    """A city bus from the street, side view; origin = ground under the middle. o: doors ('open' / 'closed'), color, number,
    lit (windows warm, default not day), moving (wheels turn)."""
    body = o.get('color', '#2F8F8A'); since = o.get('since', t)
    c.drawOval(skia.Rect(-760, -20, 760, 30), fp((0, 0, 0), 80, blur=14))
    b = skia.Path(); b.addRRect(skia.RRect.MakeRectXY(skia.Rect(-740, -560, 740, -60), 60, 60)); shape(c, b, body, LW)
    c.drawRect(skia.Rect(-736, -250, 736, -210), fp('#F6EBD9')); line(c, -736, -250, 736, -250, LW * .5); line(c, -736, -210, 736, -210, LW * .5)
    lit = o.get('lit', True)
    for k in range(5):
        x0 = -660 + k * 250
        if -320 < x0 < -60: continue
        rect(c, x0, -500, x0 + 200, -290, '#FFE3A0' if lit else '#9FC8DC', LW * .8, r=14)
        if lit: c.drawRect(skia.Rect(x0 - 10, -510, x0 + 210, -280), fp('#FFD98A', 50, blur=14))
    op = o.get('doors', 'closed') == 'open'; dx = 80 if op else 0
    rect(c, -320, -520, -80, -70, '#2A2E38', LW * .8, r=10)
    for (d0, sgn) in ((-320, -1), (-200, 1)):
        x0 = d0 + sgn * dx * (.0 if sgn < 0 else 1) - (dx if sgn < 0 else 0) * 0
        xx = d0 - dx if sgn < 0 else d0 + dx
        rect(c, xx, -510, xx + 120, -80, '#BFE3F2' if not lit else '#F6DE96', LW * .7, r=8)
        c.drawLine(xx + 60, -500, xx + 60, -90, ink(5, '#2A2E38'))
    rect(c, 560, -540, 720, -470, '#1A1416', LW * .7, r=8)
    label(c, str(o.get('number', '14')), 640, -488, 50, '#FFB04A', align='center', skew=0, font=MARKER)
    for wx in (-480, 480):
        rot = (t * 360 if o.get('moving') else 0)
        circ(c, wx, -60, 76, '#1E1E26', LW); circ(c, wx, -60, 36, '#8A8E98', LW * .6)
        c.save(); c.translate(wx, -60); c.rotate(rot)
        for k in range(5): c.drawLine(0, 0, 30 * math.cos(k * 1.256), 30 * math.sin(k * 1.256), ink(5, '#5A5E68'))
        c.restore()
    circ(c, 718, -130, 18, '#FFF0B4', LW * .5)


def ic_bus_stop(c, t, o):
    """A bus stop sign on a pole; origin = foot of the pole. o: text (stop name), number."""
    line(c, 0, 0, 0, -700, 22, INK); line(c, 0, 0, 0, -700, 12, '#8A8E98')
    rect(c, -120, -880, 120, -640, '#2F6B9A', LW, r=22); circ(c, 0, -810, 54, '#F6EBD9', LW * .7)
    bp = skia.Path(); bp.addRRect(skia.RRect.MakeRectXY(skia.Rect(-30, -836, 30, -790), 8, 8)); shape(c, bp, '#2F8F8A', LW * .5)
    for wx in (-18, 18): c.drawCircle(wx, -786, 6, fp(INK))
    txt = o.get('text', 'BUS STOP'); label(c, txt, 0, -690, fit_size(txt, 40, 210), '#FFFFFF', align='center', skew=0)


def ic_cactus(c, t, o):
    """A giant potted cactus (as tall as a coat rack) with a little pink flower. Pot at the origin. o: sweater (a knitted green-cream
    sweater on the main stem), flower (True), sway."""
    sw = 1.5 * math.sin(t * 1.1) if o.get('sway', True) else 0
    pot = skia.Path(); pot.moveTo(-130, -30); pot.lineTo(130, -30); pot.lineTo(104, 170); pot.lineTo(-104, 170); pot.close(); shape(c, pot, '#C8775A', LW)
    rect(c, -148, -60, 148, -20, '#B5654A', LW, r=8)
    c.save(); c.rotate(sw)
    g, gd, gl = '#5E9C5A', '#467A44', '#7FBF72'
    def arm(x0, y0, x1, y1, ytop, w):  # an elbow arm: a horizontal capsule into a vertical one
        h = skia.Path(); h.addRRect(skia.RRect.MakeRectXY(skia.Rect(min(x0, x1) - w / 2, y0 - w / 2, max(x0, x1) + w / 2, y0 + w / 2), w / 2, w / 2))
        v = skia.Path(); v.addRRect(skia.RRect.MakeRectXY(skia.Rect(x1 - w / 2, ytop, x1 + w / 2, y0 + w / 2), w / 2, w / 2))
        return skia.Op(h, v, skia.PathOp.kUnion_PathOp) or v
    main = skia.Path(); main.addRRect(skia.RRect.MakeRectXY(skia.Rect(-70, -1180, 70, -40), 70, 70))
    for p in (arm(0, -560, -200, -560, -880, 96), arm(0, -760, 190, -760, -1040, 90), main):
        shape(c, p, g, LW); c.save(); c.clipPath(p, doAntiAlias=True)
        sh_ = skia.Path(p); sh_.offset(26, 0); c.drawPath(skia.Op(p, sh_, skia.PathOp.kDifference_PathOp), fp(gd)); c.restore()
    for xx in (-34, 0, 34): c.drawLine(xx, -1140, xx, -60, ink(4, gd))
    for xx, y0, y1 in ((-200, -860, -600), (190, -1020, -800)): c.drawLine(xx, y0, xx, y1, ink(4, gd))
    r_ = random.Random(5)
    for _ in range(46):
        x_ = r_.uniform(-60, 60); y_ = r_.uniform(-1150, -60); c.drawLine(x_, y_, x_ + r_.choice((-14, 14)), y_ - 8, ink(2.6, '#F6EBD9'))
    c.drawLine(-30, -1150, -10, -1170, ink(8, gl, 160))
    if o.get('sweater'):
        sv = skia.Path(); sv.addRRect(skia.RRect.MakeRectXY(skia.Rect(-82, -720, 82, -330), 40, 40)); shape(c, sv, '#7FB06A', LW)
        c.save(); c.clipPath(sv, doAntiAlias=True)
        for k in range(9): c.drawLine(-90, -700 + k * 44, 90, -700 + k * 44, ink(10, '#F6EBD9' if k % 3 == 1 else '#6A9A58'))
        c.restore()
        for yy in (-720, -330): rect(c, -86, yy - 14, 86, yy + 14, '#6A9A58', LW * .7, r=10)
    if o.get('flower', True):
        for k in range(5):
            a = k * 1.256; c.drawOval(skia.Rect(-22 + 26 * math.cos(a), -1210 + 22 * math.sin(a), 22 + 26 * math.cos(a), -1176 + 22 * math.sin(a)), fp('#F2A0B8'))
        c.drawCircle(0, -1192, 14, fp('#F2C14E'))
    c.restore()


def ic_gift_bag(c, t, o):
    """A paper gift bag with tissue paper and a bow. o: color."""
    v = o.get('color', '#E8664A')
    for k, tc in enumerate(('#F6EBD9', '#F2A0B8', '#BFE3D2')):
        tp = skia.Path(); tp.moveTo(-60 + k * 40, -150); tp.lineTo(-30 + k * 40, -230 + k * 10); tp.lineTo(0 + k * 40, -150); tp.close(); shape(c, tp, tc, LW * .6)
    bg = skia.Path(); bg.moveTo(-120, -160); bg.lineTo(120, -160); bg.lineTo(132, 150); bg.lineTo(-132, 150); bg.close(); shape(c, bg, v, LW)
    c.drawLine(-120, -120, 124, -120, ink(LW * .5, shade(v, .8)))
    for sx in (-1, 1):
        h = skia.Path(); h.moveTo(sx * 70, -160); h.cubicTo(sx * 70, -240, sx * 20, -240, sx * 20, -160); c.drawPath(h, ink(10, INK)); c.drawPath(h, ink(4, '#F6EBD9'))
    for sx in (-1, 1):
        lp = skia.Path(); lp.moveTo(0, -20); lp.cubicTo(sx * 70, -80, sx * 80, 20, 0, -20); shape(c, lp, '#F2C14E', LW * .6)
    circ(c, 0, -20, 14, '#E3A93A', LW * .5)


def ic_knitting(c, t, o):
    """Two knitting needles with a green knitted piece hanging from them and a ball of yarn. o: color, click (the needles move)."""
    v = o.get('color', '#7FB06A'); k = 6 * math.sin(t * 6) if o.get('click', True) else 0
    piece = skia.Path(); piece.addRRect(skia.RRect.MakeRectXY(skia.Rect(-110, -40, 110, 150), 24, 24)); shape(c, piece, v, LW)
    c.save(); c.clipPath(piece, doAntiAlias=True)
    for j in range(5):
        for i in range(-5, 6): c.drawLine(i * 22 - 8, -24 + j * 36, i * 22, -6 + j * 36, ink(5, shade(v, .78))); c.drawLine(i * 22 + 8, -24 + j * 36, i * 22, -6 + j * 36, ink(5, shade(v, .78)))
    c.restore()
    for (a, d) in ((-18 + k, -1), (18 - k, 1)):
        c.save(); c.translate(0, -40); c.rotate(a)
        c.drawLine(-220 * d, 0, 160 * d, 0, ink(14, INK)); c.drawLine(-220 * d, 0, 160 * d, 0, ink(7, '#C9A04A')); c.drawCircle(-224 * d, 0, 14, fp('#C8242C'))
        c.restore()
    circ(c, 190, 110, 56, v, LW); c.drawArc(skia.Rect(150, 70, 230, 150), 30, 200, False, ink(5, shade(v, .78)))
    y = skia.Path(); y.moveTo(150, 90); y.quadTo(120, 40, 90, -20); c.drawPath(y, ink(5, shade(v, .8)))


def ic_sandwich(c, t, o):
    """A tuna sandwich: two triangles of bread with lettuce."""
    for dx in (-60, 60):
        tri = skia.Path(); tri.moveTo(dx - 110, 80); tri.lineTo(dx + 110, 80); tri.lineTo(dx, -110); tri.close(); shape(c, tri, '#EFCB8A', LW)
        c.drawLine(dx - 90, 66, dx + 90, 66, ink(12, '#7FBF72')); c.drawLine(dx - 80, 50, dx + 80, 50, ink(10, '#F2E6CF'))
        inn = skia.Path(); inn.moveTo(dx - 80, 70); inn.lineTo(dx + 80, 70); inn.lineTo(dx, -80); inn.close(); c.drawPath(inn, ink(4, '#D4A866'))


def ic_balloons(c, t, o):
    """A bunch of party balloons on strings; origin = where the strings meet. o: colors, number ('30' = a gold number balloon)."""
    cols = o.get('colors', ('#E8664A', '#F2C14E', '#7FB89C', '#9A8FBF', '#F2A0B8'))
    for k, (bx, by) in enumerate(((-120, -420), (10, -520), (140, -430), (-40, -330), (90, -300))):
        bx += 8 * math.sin(t * 1.1 + k)
        c.drawLine(0, 0, bx, by + 80, ink(3, INK))
        b = skia.Path(); b.addOval(skia.Rect(bx - 66, by - 84, bx + 66, by + 84)); shape(c, b, cols[k % len(cols)], LW)
        c.drawArc(skia.Rect(bx - 44, by - 64, bx + 20, by + 10), 200, 60, False, ink(10, '#FFFFFF', 140))
    if o.get('number'): label(c, str(o['number']), 10, -620, 140, '#F2C14E', align='center', stroke=10, skew=0)


ICONS.update(stop_button=ic_stop_button, bus_sign=ic_bus_sign, bus=ic_bus, bus_stop=ic_bus_stop, cactus=ic_cactus, gift_bag=ic_gift_bag,
             knitting=ic_knitting, sandwich=ic_sandwich, balloons=ic_balloons)


# ---------------------------------------------------------------- party dressing for the living room ("party": true)
def _party(c, o, info):
    if not o.get('party'): return info
    pn = 14; bunt = skia.Path(); bunt.moveTo(120, 120); bunt.quadTo(960, 260, 1800, 120); c.drawPath(bunt, ink(4, INK))
    cols = ('#E8664A', '#F2C14E', '#7FB89C', '#9A8FBF', '#F2A0B8')
    for k in range(pn):
        u = (k + .5) / pn; x = 120 + u * 1680; y = 120 + 4 * u * (1 - u) * 140 * .5 * 2 - 4
        poly(c, [(x - 36, y), (x + 36, y), (x, y + 70)], cols[k % 5], LW * .6)
    tb = 1330  # snack table on the right
    rect(c, tb, 850, tb + 420, 880, '#F6EBD9', LW * .8, r=6); line(c, tb + 30, 880, tb + 30, 1030, 14, INK); line(c, tb + 390, 880, tb + 390, 1030, 14, INK)
    cloth = skia.Path(); cloth.moveTo(tb - 10, 852); cloth.lineTo(tb + 430, 852); cloth.lineTo(tb + 420, 930); cloth.quadTo(tb + 210, 950, tb, 930); cloth.close(); shape(c, cloth, '#F2A0B8', LW * .7)
    for (bx, col) in ((tb + 70, '#E8B931'), (tb + 200, '#D9534A'), (tb + 330, '#7FB89C')):
        bw = skia.Path(); bw.moveTo(bx - 50, 820); bw.quadTo(bx, 870, bx + 50, 820); bw.close(); shape(c, bw, '#F6EBD9', LW * .6)
        for k in range(4): c.drawCircle(bx - 24 + k * 16, 814 - (k % 2) * 8, 12, fp(col))
    ck = tb + 210; rect(c, ck - 60, 740, ck + 60, 800, '#F6EBD9', LW * .7, r=10); rect(c, ck - 60, 740, ck + 60, 760, '#F2A0B8', LW * .5, r=8)
    for k in (-1, 1): line(c, ck + k * 22, 700, ck + k * 22, 740, 8, '#9A8FBF'); c.drawCircle(ck + k * 22, 692, 7, fp('#FFC85A'))
    from .props import draw_prop
    draw_prop(c, 'balloons', 330, 1000, .62, 0, number=o.get('party_number', '30'))
    info = dict(info); info['bulbs'] = list(info.get('bulbs', [])) + [(ck + k * 22, 692, 40, '#FFD98A', 120) for k in (-1, 1)]
    return info


from . import look as LK  # noqa: E402
_home = SETS['home']


def _home_party(c, o):
    return _party(c, o, _home(c, o))


SETS['home'] = _home_party
SETS['bus'] = LK._with_extras('bus', set_bus)
LK.FLOORS['bus'] = 1040
S.SEATS['bus'] = 880
S.SEAT_SPANS['bus'] = [(220, 1700)]
