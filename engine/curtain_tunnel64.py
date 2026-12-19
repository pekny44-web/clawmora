"""Behind the Curtain, Tunnel 57 (9. 12. 2026): Berlin, October 1964. Three side-on sets at the berlin_* scale
(floor line y 1050, 320 px per metre: a 1.72 m adult is ~550 px, the 0.9 m crawlway 288 px) and two animated props.

Sets
  "cellar64"  West Berlin: the cellar of an empty bakery (Bernauer Strasse 97, generic drawing). Brick vault, the old
              bread oven, two bare bulbs, clay heaps and sacks along the wall, the shaft cut away below the floor line with
              timber lining, a timber frame with a rope pulley and a bucket over it, the air hose going down.
              o: time (night default), earth (0..1 size of the clay heaps), hose (bool), seed.
  "yard64"    East Berlin: the back courtyard of a tenement (Strelitzer Strasse 55, generic). Tenement back walls with
              windows, the arched passage to the street on the left with a lamp, the outhouse block on the right
              (door 2 = the tunnel exit; "door_open": true shows the dark doorway), cobbles, dustbins.
              o: time (night default), door_open (bool), lit (0..1 share of lit windows), seed.
  "tunnel64"  12 m down, side-on cut through the crawlway: soil strata above and below, the tunnel 0.90 m high with a
              timber frame every metre, a cable with bulbs, plank floor. "face_x" (design px) ends the tunnel there
              (unfinished: clay face, loose earth); without it the tunnel runs off both edges.
              o: time (ignored, always lamp-lit), face_x, seed.

Props (draw_prop, s = 1 at 320 px/m; origin = the ground under the figure)
  "crawler"   a digger on hands and knees, side-on, limbs cycling ~1 Hz. o: face (1 right / -1 left), v (px/s forward,
              counted from the prop's cue), dig (bool: scrapes at the face with a short spade instead of crawling),
              col (jacket colour), cap (bool).
  "earth_box" a small wooden box of clay on runners (the tunnel cart), o: full (bool), v (px/s, pulled along).
All drawings are generic, no real people, no insignia."""
import math
import random
import skia
from .kit import *
from . import look as LK
from . import curtain_sets as CS
from .sets import SETS
from . import props as PR

PPM = 320.0
FLOOR = 1050
TUN_TOP = FLOOR - 0.90 * PPM      # 762
BRICK = ['#C8784E', '#B8693F', '#D08A5C', '#BE7448']
SOIL = ['#B98A57', '#A97A4A', '#C69A62', '#9C6E44', '#B4864F']


def _bricks(c, x0, y0, x1, y1, rnd, base='#C8784E', bw=96, bh=34):
    c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1)); c.drawRect(skia.Rect(x0, y0, x1, y1), fp(shade(base, .82)))
    j = 0; y = y0
    while y < y1:
        off = (bw / 2) * (j % 2); x = x0 - off
        while x < x1:
            c.drawRect(skia.Rect(x + 3, y + 3, x + bw - 3, y + bh - 3), fp(rnd.choice(BRICK)))
            x += bw
        y += bh; j += 1
    c.restore()


def _bulb(c, x, y, cord_top=-40):
    line(c, x, cord_top, x, y - 26, 4, INK); rect(c, x - 12, y - 30, x + 12, y - 14, '#5A5650', LW * .4)
    circ(c, x, y, 20, '#FFE9A8', LW * .5)


def set_cellar64(c, o):
    time = CS._t(o); rnd = random.Random(int(o.get('seed', 57))); lights, bulbs = [], []
    earth = float(o.get('earth', .6))
    _bricks(c, -900, -600, W + 900, FLOOR, rnd)
    # vault arches (darker bands of brick) and plaster patches
    for ax in (-200, 760, 1720):
        p = skia.Path(); p.moveTo(ax - 520, 330); p.quadTo(ax, -170, ax + 520, 330); c.drawPath(p, ink(46, '#8E4E30', 150))
    # the old bread oven (it is a bakery cellar)
    rect(c, 40, 560, 560, FLOOR, '#9A5A3A', LW); rect(c, 20, 530, 580, 566, '#6E3E28', LW * .7)
    p = skia.Path(); p.moveTo(170, 860); p.lineTo(170, 760); p.quadTo(300, 650, 430, 760); p.lineTo(430, 860); p.close(); shape(c, p, '#2A1C16', LW * .8)
    rect(c, 150, 860, 450, 890, '#5E5A52', LW * .6); circ(c, 300, 805, 10, '#B8B0A0', LW * .3)
    # clay heaps and sacks against the back wall
    for (hx, hw) in ((760, 300), (1040, 240)):
        h = 70 + 190 * earth; p = skia.Path(); p.moveTo(hx - hw / 2, FLOOR); p.quadTo(hx - hw * .2, FLOOR - h * 1.3, hx + hw * .05, FLOOR - h)
        p.quadTo(hx + hw * .3, FLOOR - h * .9, hx + hw / 2, FLOOR); p.close(); shape(c, p, '#B07A46', LW * .7)
        for k in range(5): c.drawCircle(hx - hw * .3 + k * hw * .15, FLOOR - h * (.3 + .1 * (k % 3)), 6, fp('#8A5A30'))
    for k in range(3):
        sx = 640 + k * 70; rect(c, sx - 34, FLOOR - 120, sx + 34, FLOOR, '#C9B48A', LW * .6, r=18)
        line(c, sx - 20, FLOOR - 104, sx + 20, FLOOR - 104, 3, '#7A6A4A')
    # floor + the shaft cut away below it
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#7E6A52'))
    sx0, sx1 = 1260, 1580
    c.drawRect(skia.Rect(sx0, FLOOR, sx1, H + 600), fp('#2C2018'))
    for xx in (sx0, sx1 - 22): rect(c, xx, FLOOR, xx + 22, H + 40, '#9A7448', LW * .5)
    for yy in (FLOOR + 10, FLOOR + 70): rect(c, sx0, yy, sx1, yy + 16, '#8A6640', LW * .4)
    line(c, -900, FLOOR, sx0, FLOOR, LW); line(c, sx1, FLOOR, W + 900, FLOOR, LW)
    # timber frame with pulley and rope + bucket over the shaft
    for (fx0, fx1) in ((sx0 - 30, sx0 + 40), (sx1 + 30, sx1 - 40)):
        line(c, fx0, FLOOR, (sx0 + sx1) / 2 + (fx1 - fx0) * .3, 420, 22, '#7A5634')
    rect(c, sx0 - 40, 400, sx1 + 40, 432, '#7A5634', LW * .6)
    cx = (sx0 + sx1) / 2; circ(c, cx, 450, 30, '#6A6A6A', LW * .6); circ(c, cx, 450, 8, '#3A3A3A', 0)
    line(c, cx + 28, 452, cx + 28, 900, 4, '#D8C8A0'); line(c, cx - 28, 452, cx - 28, 1000, 4, '#D8C8A0')
    poly(c, [(cx + 2, 900), (cx + 54, 900), (cx + 46, 980), (cx + 10, 980)], '#8A8E92', LW * .6)
    c.drawOval(skia.Rect(cx + 6, 892, cx + 50, 908), fp('#9A6A3A'))
    if o.get('hose', True):  # air hose from a household vacuum, down the shaft
        rect(c, 1700, 940, 1860, FLOOR, '#B8C4C0', LW * .7, r=26); circ(c, 1780, 990, 16, '#5A6A66', LW * .3)
        p = skia.Path(); p.moveTo(1700, 1000); p.cubicTo(1640, 1010, 1600, 980, sx1 - 30, 1060); p.lineTo(sx1 - 34, H + 40)
        c.drawPath(p, ink(16, '#3E4440'))
    # field telephone on a crate (the line to the far end)
    rect(c, 1880, 930, 2020, FLOOR, '#8A6A44', LW * .6); rect(c, 1900, 880, 1990, 930, '#4A5A46', LW * .5, r=8)
    # bulbs
    for bx in (520, 1180):
        _bulb(c, bx, 230, -600); bulbs.append((bx, 230, 160, '#FFE0A0', 130)); lights.append(('pool', bx, 700, 620, .75))
    amb = '#7A5A54' if time == 'night' else CS.AMB.get(time, '#7A5A54')
    return dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, spots=[(400, FLOOR), (800, FLOOR), (1100, FLOOR), (1700, FLOOR)],
                shaft=(sx0, sx1))


def _cobbles(c, y0, rnd):
    c.drawRect(skia.Rect(-900, y0, W + 900, H + 600), fp('#6E7486'))
    for j in range(9):
        y = y0 + j * 26; w = 54 + j * 6
        x = -900 - (j % 2) * w / 2
        while x < W + 900:
            c.drawRoundRect(skia.Rect(x + 3, y + 3, x + w - 3, y + 24), 8, 8, fp(rnd.choice(['#7E8498', '#868CA0', '#767C90'])))
            x += w


def set_yard64(c, o):
    time = CS._t(o); rnd = random.Random(int(o.get('seed', 55))); lights, bulbs, wins = [], [], []
    lit = float(o.get('lit', .25))
    CS._sky(c, time, 200)
    # back wall of the tenement at true scale (side-on, 320 px/m): ground-floor windows 1.3 m tall, sill 1.0 m;
    # the first-floor sills show at the top of the frame
    rect(c, -900, -600, W + 900, FLOOR, '#C9A66E', LW)
    c.drawRect(skia.Rect(-900, FLOOR - 0.45 * PPM, W + 900, FLOOR), fp('#B08A5A'))  # plinth
    line(c, -900, FLOOR - 0.45 * PPM, W + 900, FLOOR - 0.45 * PPM, LW * .5)
    for row, (wy0, wy1) in enumerate(((FLOOR - 2.3 * PPM, FLOOR - 1.0 * PPM), (FLOOR - 5.6 * PPM, FLOOR - 4.3 * PPM))):
        for k in range(6):
            x = 560 + k * 420
            if row == 0 and x > 1000: continue  # the outhouse stands there
            ww = 0.85 * PPM; on = rnd.random() < lit
            rect(c, x, wy0, x + ww, wy1, '#FFD98A' if on else '#2E3446', LW * .7)
            line(c, x + ww / 2, wy0, x + ww / 2, wy1, 7, '#E8E0D0'); line(c, x, wy0 + (wy1 - wy0) * .35, x + ww, wy0 + (wy1 - wy0) * .35, 7, '#E8E0D0')
            rect(c, x - 14, wy1, x + ww + 14, wy1 + 18, '#B49058', LW * .5)
            if on: lights.append(('pool', x + ww / 2, (wy0 + wy1) / 2, 260, .35)); wins.append((x, wy0, x + ww, wy1))
    for (px, py) in ((420, 140), (900, 620)):
        p = skia.Path(); p.addOval(skia.Rect(px, py, px + 170, py + 80)); shape(c, p, '#B5926A', 0)
    # arched passage to the street (2.6 m high, 1.7 m wide), lamp in it
    ax0, ax1, atop = 0, 0 + 1.7 * PPM, FLOOR - 2.6 * PPM
    rect(c, ax0, atop + (ax1 - ax0) / 2, ax1, FLOOR, '#1C1E2A', LW); p = skia.Path(); p.addArc(skia.Rect(ax0, atop, ax1, atop + (ax1 - ax0)), 180, 180); shape(c, p, '#1C1E2A', LW)
    _bulb(c, (ax0 + ax1) / 2, atop + 150, atop - 10); bulbs.append(((ax0 + ax1) / 2, atop + 150, 140, '#FFE0A0', 110)); lights.append(('pool', (ax0 + ax1) / 2, 900, 340, .5))
    # the outhouse block: brick base, two wooden doors (2.0 x 0.8 m), tar roof; door 2 = the tunnel exit
    bx0, bx1 = 1120, 1900; dtop = FLOOR - 2.0 * PPM
    rect(c, bx0, dtop - 110, bx1, FLOOR, '#8E5E3C', LW); poly(c, [(bx0 - 40, dtop - 100), (bx1 + 40, dtop - 100), (bx1 + 10, dtop - 170), (bx0 - 10, dtop - 170)], '#3E3A3A', LW * .7)
    dw = 0.8 * PPM
    for k, dx in enumerate((bx0 + 90, bx0 + 90 + dw + 140)):
        door_col = '#4E6A8A' if k == 0 else '#5C7A9A'
        if k == 1 and o.get('door_open'):
            rect(c, dx, dtop, dx + dw, FLOOR, '#0E0C10', LW * .8)
            poly(c, [(dx + dw, dtop), (dx + dw + 90, dtop + 30), (dx + dw + 90, FLOOR + 10), (dx + dw, FLOOR)], door_col, LW * .7)
        else:
            rect(c, dx, dtop, dx + dw, FLOOR, door_col, LW * .8); rect(c, dx + dw * .35, dtop + 50, dx + dw * .65, dtop + 100, '#1A1A22', LW * .3)
            circ(c, dx + dw - 30, dtop + 330, 9, '#C8C0A8', LW * .2)
    # dustbins and a washing line
    for (dx, col) in ((760, '#7A8478'), (930, '#6E7870')):  # dustbins ~1 m
        rect(c, dx - 75, FLOOR - 300, dx + 75, FLOOR, col, LW * .7, r=10); rect(c, dx - 82, FLOOR - 318, dx + 82, FLOOR - 294, shade(col, .8), LW * .5, r=8)
    _cobbles(c, FLOOR, rnd); line(c, -900, FLOOR, W + 900, FLOOR, LW)
    amb = CS.AMB.get(time, '#3E4766')
    return dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, windows=wins, spots=[(500, FLOOR), (900, FLOOR), (1300, FLOOR), (1600, FLOOR)],
                door=(bx0 + 90 + dw + 140, bx0 + 90 + 2 * dw + 140))


def set_tunnel64(c, o):
    rnd = random.Random(int(o.get('seed', 12))); lights, bulbs = [], []
    face = o.get('face_x')
    # soil strata
    y = -600; k = 0
    while y < H + 600:
        h = 90 + rnd.random() * 120; c.drawRect(skia.Rect(-900, y, W + 900, y + h), fp(SOIL[k % len(SOIL)])); y += h; k += 1
    for _ in range(70):
        sx, sy = rnd.uniform(-200, W + 200), rnd.uniform(-100, H + 100); r = rnd.uniform(6, 20)
        if TUN_TOP - 30 < sy < FLOOR + 30: continue
        circ(c, sx, sy, r, rnd.choice(['#8E8478', '#A49A8C', '#7A6E60']), LW * .3)
    x1 = face if face is not None else W + 900
    # the crawlway
    c.drawRect(skia.Rect(-900, TUN_TOP, x1, FLOOR), fp('#3A2A1E'))
    c.drawRect(skia.Rect(-900, FLOOR - 22, x1, FLOOR), fp('#8A6A44'))  # plank floor
    for xx in range(-900, int(x1), 120): line(c, xx, FLOOR - 22, xx, FLOOR, 2, '#5A4430')
    x = -880 + 160
    while x < x1 - 40:
        rect(c, x - 14, TUN_TOP, x + 14, FLOOR - 22, '#A07A4A', LW * .5)
        rect(c, x - 60, TUN_TOP - 4, x + 60, TUN_TOP + 22, '#9A7244', LW * .5)
        x += PPM
    line(c, -900, TUN_TOP + 34, x1, TUN_TOP + 34, 4, '#1E1E1E')
    for bx in range(-560, int(x1) - 60, 640):
        _bulb(c, bx, TUN_TOP + 74, TUN_TOP + 34); bulbs.append((bx, TUN_TOP + 74, 120, '#FFE0A0', 120)); lights.append(('pool', bx, TUN_TOP + 140, 260, .6))
    if face is not None:  # the clay face and loose earth
        p = skia.Path(); p.moveTo(face, TUN_TOP); p.quadTo(face + 30, (TUN_TOP + FLOOR) / 2, face, FLOOR); p.lineTo(face + 40, FLOOR); p.lineTo(face + 40, TUN_TOP); p.close()
        shape(c, p, '#8A5E34', LW * .6)
        p = skia.Path(); p.moveTo(face - 220, FLOOR - 22); p.quadTo(face - 80, FLOOR - 110, face, FLOOR - 70); p.lineTo(face, FLOOR - 22); p.close(); shape(c, p, '#A8743E', LW * .5)
    line(c, -900, TUN_TOP, x1, TUN_TOP, LW); line(c, -900, FLOOR, x1, FLOOR, LW)
    return dict(floor=FLOOR, ambient='#6A5040', lights=lights, bulbs=bulbs, spots=[(600, FLOOR), (1200, FLOOR)], ceiling=FLOOR - 288)  # 9. 12.: crawlway roof (0.9 m) for blasts


# ---------------------------------------------------------------- props
def _limb(c, a, b, w, col):
    c.drawLine(a[0], a[1], b[0], b[1], ink(w + 7, INK)); c.drawLine(a[0], a[1], b[0], b[1], ink(w, col))


def ic_crawler(c, t, o):
    """Side-on digger on hands and knees (s = 1 at 320 px/m). Origin = ground under the hips."""
    f = 1 if float(o.get('face', 1)) >= 0 else -1; since = max(0.0, float(o.get('since', 0)))
    dig = bool(o.get('dig', False)); v = float(o.get('v', 0 if dig else 60))
    c.save(); c.translate(v * since * f, 0); c.scale(f, 1)
    ph = (t * (1.6 if dig else 1.0)) * 2 * math.pi
    jac = o.get('col', '#3F6FA8'); trou = '#5A4632'; skin = '#E3B28E'
    hip = (-40, -190); sh = (150, -210 + 6 * math.sin(ph * 2)); head = (250, -270 + 5 * math.sin(ph * 2))
    if dig:
        sw = math.sin(ph)
        knee_b = (-120, -10); knee_f = (-60, -10)
        hand_f = (290 + 50 * sw, -110 - 30 * sw); hand_b = (260 + 40 * sw, -60 - 20 * sw)
    else:
        a = math.sin(ph); b = math.sin(ph + math.pi)
        knee_b = (-110 + 34 * a, -10 + 10 * max(0, -a)); knee_f = (-70 + 34 * b, -10 + 10 * max(0, -b))
        hand_f = (200 + 40 * b, -4 + 14 * max(0, b)); hand_b = (170 + 40 * a, -4 + 14 * max(0, a))
    foot_b = (knee_b[0] - 150, -20); foot_f = (knee_f[0] - 150, -20)
    c.drawOval(skia.Rect(-260, -14, 330, 14), fp((0, 0, 0), 60, blur=10))
    _limb(c, hip, knee_b, 40, shade(trou, .8)); _limb(c, knee_b, foot_b, 34, shade(trou, .8))
    _limb(c, sh, hand_b, 30, shade(jac, .78))
    p = skia.Path(); p.moveTo(hip[0] - 50, hip[1] - 30); p.cubicTo(hip[0], hip[1] - 70, sh[0] - 20, sh[1] - 70, sh[0] + 40, sh[1] - 30)
    p.lineTo(sh[0] + 30, sh[1] + 40); p.cubicTo(sh[0] - 40, sh[1] + 60, hip[0], hip[1] + 60, hip[0] - 60, hip[1] + 30); p.close(); shape(c, p, jac, LW * .8)
    _limb(c, hip, knee_f, 42, trou); _limb(c, knee_f, foot_f, 36, trou)
    for fo in (foot_b, foot_f): rect(c, fo[0] - 40, fo[1] - 16, fo[0] + 6, fo[1] + 14, '#2E2A26', LW * .4, r=6)
    circ(c, head[0], head[1], 46, skin, LW * .7)
    if o.get('cap', True):
        p = skia.Path(); p.addArc(skia.Rect(head[0] - 50, head[1] - 54, head[0] + 46, head[1] + 30), 180, 180); shape(c, p, '#4A4A44', LW * .5)
        rect(c, head[0] + 20, head[1] - 20, head[0] + 62, head[1] - 10, '#4A4A44', LW * .4)
    circ(c, head[0] + 26, head[1] + 2, 5, INK, 0)
    _limb(c, sh, hand_f, 32, jac)
    for hd in (hand_f, hand_b): circ(c, hd[0], hd[1], 15, skin, LW * .4)
    if dig:  # short spade in the front hand
        ang = math.atan2(hand_f[1] - sh[1], hand_f[0] - sh[0]); ex, ey = hand_f[0] + 90 * math.cos(ang), hand_f[1] + 90 * math.sin(ang)
        line(c, hand_f[0] - 40 * math.cos(ang), hand_f[1] - 40 * math.sin(ang), ex, ey, 12, '#8A6A40')
        c.save(); c.translate(ex, ey); c.rotate(math.degrees(ang)); rect(c, 0, -26, 44, 26, '#8E959C', LW * .5, r=6); c.restore()
        for k in range(3):  # crumbs falling
            u = (t * 1.6 + k / 3) % 1; c.drawCircle(ex + 10 - 30 * u, ey + 40 + 150 * u * u, 7, fp('#8A5E34', int(255 * (1 - u))))
    c.restore()


def ic_earth_box(c, t, o):
    since = max(0.0, float(o.get('since', 0))); v = float(o.get('v', 0)); c.save(); c.translate(v * since, 0)
    c.drawOval(skia.Rect(-170, -10, 170, 12), fp((0, 0, 0), 60, blur=8))
    rect(c, -150, -30, 150, -10, '#6A5A48', LW * .5, r=8)
    poly(c, [(-140, -30), (140, -30), (150, -150), (-150, -150)], '#A07A4A', LW * .7)
    if o.get('full', True):
        p = skia.Path(); p.moveTo(-140, -150); p.quadTo(0, -220, 140, -150); p.close(); shape(c, p, '#9A6A3A', LW * .5)
    line(c, 150, -60, 260, -60, 4, '#D8C8A0'); c.restore()


def ic_border_cap(c, t, o):
    """9 Dec (audit, Tunnel 57 shot 52): a border guard's peaked cap that falls and rolls to a stop on the cobbles - the aftermath
    shown on a thing (INSTRUKCE Safety). Grey-green, no badge or insignia (Safety: no regime insignia). s = 1 at 320 px/m (cap
    ~0.28 m). v = roll speed px/s at the start; it slows to a stop over `stop` seconds. Origin = ground under the cap."""
    since = max(0.0, float(o.get('since', 0))); v = float(o.get('v', 0)); stop = max(.3, float(o.get('stop', 1.4)))
    u = min(since, stop); dist = v * (u - u * u / (2 * stop))  # constant deceleration to 0 at `stop`
    fall = min(1.0, since / .25); drop = -90 * (1 - fall) ** 2  # it lands first (0.25 s), then rolls
    rot = (-18 * math.sin(u / stop * 3 * math.pi) * (1 - u / stop)) if v else 0.0  # it rocks on its crown as it slides and settles flat
    c.save(); c.translate(dist, drop)
    c.drawOval(skia.Rect(-62, -6, 62, 8), fp((0, 0, 0), 70, blur=6))
    c.save(); c.translate(0, -36); c.rotate(rot)
    crown = '#5E6B4E'; band = '#3F4A36'
    p = skia.Path(); p.moveTo(-58, 6); p.cubicTo(-60, -40, 52, -46, 62, -8); p.lineTo(46, 10); p.close(); shape(c, p, crown, LW * .6)
    rect(c, -50, 4, 44, 22, band, LW * .5, r=4)
    p = skia.Path(); p.moveTo(40, 14); p.quadTo(78, 18, 86, 30); p.lineTo(36, 26); p.close(); shape(c, p, '#2A2A26', LW * .5)
    c.restore(); c.restore()


SETS.update(cellar64=LK._with_extras('cellar64', set_cellar64), yard64=LK._with_extras('yard64', set_yard64),
            tunnel64=LK._with_extras('tunnel64', set_tunnel64))
LK.FLOORS.update(cellar64=FLOOR, yard64=FLOOR, tunnel64=FLOOR)
PR.ICONS.update(crawler=ic_crawler, earth_box=ic_earth_box, border_cap=ic_border_cap)
PR.GROUND.update({'crawler', 'earth_box', 'border_cap'})
