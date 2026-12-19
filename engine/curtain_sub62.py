"""Behind the Curtain, B-59 (13. 12. 2026): a Soviet diesel submarine, October 1962. Side-on sets at the berlin_* scale
(floor line y 1050, 320 px per metre: a 1.78 m man ~570 px, a 2.05 m door 656 px), all generic drawings, no insignia,
no real people. New names only; nothing old changes.

Inside the boat (curved hull ceiling with ribs, pipes and cable runs, deck grating; "light": "amber" (default) | "red" |
"green" | "white" sets the emergency-lamp key, "haze" 0..1 the heat haze):
  "sonar62"    the sonar room: console with scope and dials, headphones on a hook, a stool, the battery gauge on the
               wall ("needle" 0..1, 1 = full, default .12), a pencil and a sheet on the desk.
  "control62"  the control room: periscope column, chart table (0.9 m), depth gauges, valve wheels, the ladder up to
               the tower hatch on the right ("hatch_light" bool = white light falls down it).
  "radio62"    the radio room: receiver racks with dials, a log desk with an open book, a headset.
  "diesel62"   the diesel compartment: two engine blocks, coolers and pipes with salt crust, steam.
  "crew62"     the crew compartment: three-high bunks, a CO2 gauge ("co2" 0..1, default .85 = in the red).
  "torpedo62"  the bow torpedo room: four round tube doors ("doors_open" bool), a torpedo on its rack.
  "shaft62"    the narrow stairway up the conning tower: a vertical ladder, cables, the open hatch above with white
               light pouring down ("light" ignored).
Outside:
  "sea62"      "mode": "deep" (default: the boat side-on in blue-black water, three destroyer hulls on the surface above,
               "charges" n small depth charges sinking), "surface" (night sea, the boat surfaced, searchlight beams,
               a destroyer, "planes" n low aircraft), "dawn" (grey-pink sea, the boat and two destroyers, "dive" 0..1
               sinks the boat).
  "tower62"    on the bridge at the top of the conning tower, night: railing 1.0 m, the periscope standards, black sea
               and a destroyer with a searchlight; "planes" n low aircraft; "beam" bool = the searchlight on the bridge.
  "usbridge62" the bridge of a US destroyer, night: windows over black sea, red lamps, a chart table, the signal
               lamp outside the window.
  "office62"   a Moscow office, day: wooden desk with a green lamp and a telephone, a wall map, tall window, a safe,
               dust in the sunlight. Period furniture only (the old "office" set has a monitor).
"""
import math
import os
import random
import skia
from .kit import *
from . import look as LK
from . import curtain_sets as CS
from .sets import SETS

PPM = 320.0
FLOOR = 1050
CEIL = FLOOR - 2.15 * PPM          # 362: headroom in a compartment
STEEL = ['#7E8C8A', '#6F7D7C', '#8A9693']
LAMP = dict(amber=('#FFC46A', '#6A4A2E'), red=('#FF5A4A', '#5A2A2A'), green=('#B8E89A', '#344A3C'), white=('#F4F4E8', '#55606A'))


def _key(o):
    return LAMP.get(o.get('light', 'amber'), LAMP['amber'])


def _shell(c, o, rnd, wall='#7E8C8A'):
    """The inside of a pressure hull: wall, ribs, ceiling curve, pipes, cable runs, deck grating."""
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp(shade(wall, .78)))
    rect(c, -900, CEIL - 40, W + 900, FLOOR, wall, 0)
    # the ceiling curves down at both ends (we stand inside a tube)
    p = skia.Path(); p.moveTo(-900, -600); p.lineTo(W + 900, -600); p.lineTo(W + 900, CEIL + 60)
    p.quadTo(W / 2, CEIL - 260, -900, CEIL + 60); p.close(); shape(c, p, shade(wall, .62), LW * .8)
    for k in range(-1, 12):  # ribs
        x = k * 190 + rnd.randint(-8, 8)
        rect(c, x - 9, CEIL - 30, x + 9, FLOOR, shade(wall, .7), LW * .4)
    for (y, w_, col_) in ((CEIL + 22, 26, '#B84A3A'), (CEIL + 62, 18, '#C9B04A'), (CEIL + 96, 14, '#4A6E9A')):  # pipes
        rect(c, -900, y - w_ / 2, W + 900, y + w_ / 2, col_, LW * .5, r=w_ / 2)
        for k in range(0, 12): rect(c, k * 180 + 40, y - w_ / 2 - 6, k * 180 + 56, y + w_ / 2 + 6, '#5A5E60', LW * .3)
    for k in range(4):  # cable runs
        y = CEIL + 130 + k * 9; c.drawRect(skia.Rect(-900, y, W + 900, y + 5), fp('#2E2E30'))
    # deck grating
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#4E5452'))
    line(c, -900, FLOOR, W + 900, FLOOR, LW, INK)
    for k in range(-5, 30): line(c, k * 80, FLOOR + 6, k * 80 - 40, H + 40, 3, '#3A3E3C')


def _gauge(c, x, y, r, needle, red=(0.0, .15), face='#F3EBD2', label_=None):
    circ(c, x, y, r + 8, '#3E4446', LW * .6); circ(c, x, y, r, face, LW * .4)
    a0, a1 = math.radians(225), math.radians(-45)
    def ang(v): return a0 + (a1 - a0) * v
    p = skia.Path(); rr = skia.Rect(x - r * .82, y - r * .82, x + r * .82, y + r * .82)
    s0, s1 = math.degrees(-ang(red[0])), math.degrees(-ang(red[1]))
    p.addArc(rr, min(s0, s1), abs(s1 - s0)); c.drawPath(p, ink(r * .16, '#D2342C'))
    for k in range(11):
        a = ang(k / 10); line(c, x + math.cos(a) * r * .66, y - math.sin(a) * r * .66, x + math.cos(a) * r * .9, y - math.sin(a) * r * .9, 2.5, INK)
    a = ang(max(0, min(1, needle))); line(c, x, y, x + math.cos(a) * r * .78, y - math.sin(a) * r * .78, max(3, r * .07), '#1A1A1A')
    circ(c, x, y, r * .1, '#1A1A1A', 0)


def _wheel(c, x, y, r, col_='#C8342C'):
    circ(c, x, y, r, None if False else '#00000000', LW * .2)
    c.drawCircle(x, y, r, ink(r * .18, col_)); c.drawCircle(x, y, r, ink(LW * .4, INK))
    for k in range(4):
        a = k * math.pi / 4; line(c, x - math.cos(a) * r, y - math.sin(a) * r, x + math.cos(a) * r, y + math.sin(a) * r, r * .1, col_)
    circ(c, x, y, r * .2, '#5A5E60', LW * .3)


def _lamp(c, x, y, o, lights, bulbs, r=420, a=.7):
    lc, _ = _key(o)
    rect(c, x - 22, y - 30, x + 22, y + 4, '#3A3E40', LW * .4); circ(c, x, y + 18, 20, lc, LW * .5)
    for k in (-1, 0, 1): line(c, x + k * 12, y + 2, x + k * 12, y + 36, 3, INK)
    bulbs.append((x, y + 18, 150, lc, 140)); lights.append(('pool', x, y + 320, r, a))


def _info(o, lights, bulbs, spots, **kw):
    _, amb = _key(o)
    d = dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, spots=spots, ceiling=CEIL)
    if o.get('haze', .5): d['motes'] = '#FFE2B0'
    d.update(kw); return d


def set_sonar62(c, o):
    rnd = random.Random(int(o.get('seed', 59))); lights, bulbs = [], []
    _shell(c, o, rnd, '#7A8270')
    for k in range(-1, 12):  # rivets (Muse reference sonarista)
        for j in range(8): c.drawCircle(k * 190 + 22, CEIL + 170 + j * 70, 4, fp('#4E5648'))
    # the console: rack of dials, a round scope, the operator desk
    rect(c, 760, 500, 1500, 1050 - 0.76 * PPM, '#6A7260', LW)
    for k in range(12): c.drawCircle(780 + k * 62, 516, 4, fp('#3E4438'))
    for k in range(4): _gauge(c, 840 + k * 120, 570, 40, rnd.random(), red=(.85, 1.0), face='#E8E2C8')
    circ(c, 1360, 640, 92, '#2A3A30', LW * .7); circ(c, 1360, 640, 76, '#1E3A2A', LW * .3)
    for k in range(3): c.drawCircle(1360, 640, 22 + k * 22, ink(2, '#6AE08A', 160))
    line(c, 1360, 640, 1420, 590, 3, '#9AF0AA')
    for k in range(10): rect(c, 800 + k * 52, 690, 830 + k * 52, 714, rnd.choice(['#E8C84A', '#D0D0C0', '#C8342C']), LW * .3, r=4)
    dy = FLOOR - 0.76 * PPM
    rect(c, 700, dy, 1560, dy + 36, '#8A6A44', LW)                      # desk 0.76 m
    rect(c, 720, dy + 36, 760, FLOOR, '#5A4A36', LW * .5); rect(c, 1500, dy + 36, 1540, FLOOR, '#5A4A36', LW * .5)
    rect(c, 1000, dy - 8, 1160, dy + 2, '#F6F0DC', LW * .3)            # the sheet
    line(c, 1170, dy - 4, 1240, dy - 12, 6, '#C8A040')                  # pencil
    # headphones on a hook beside the console
    line(c, 1600, 560, 1600, 600, 6, INK)
    p = skia.Path(); p.moveTo(1560, 660); p.quadTo(1600, 560, 1640, 660); c.drawPath(p, ink(10, '#2A2A2A'))
    oval(c, 1540, 650, 1580, 710, '#3A3A3A', LW * .5); oval(c, 1620, 650, 1660, 710, '#3A3A3A', LW * .5)
    # stool
    rect(c, 1060, FLOOR - 0.5 * PPM, 1200, FLOOR - 0.5 * PPM + 22, '#7A4A34', LW * .6, r=8)
    line(c, 1090, FLOOR - 0.5 * PPM + 22, 1074, FLOOR, 8, '#3A3A3A'); line(c, 1170, FLOOR - 0.5 * PPM + 22, 1186, FLOOR, 8, '#3A3A3A')
    # the battery gauge on the wall, left, big enough to read
    rect(c, 280, 470, 560, 800, '#5A6664', LW)
    _gauge(c, 420, 600, 100, float(o.get('needle', .12)), red=(0.0, .18))
    rect(c, 330, 720, 510, 770, '#E8E2C8', LW * .4)
    for k in range(5): rect(c, 345 + k * 34, 734, 370 + k * 34, 758, '#3A4A3A' if k else '#C8342C', LW * .25)
    # bulkhead door at the far left (the way to the control room)
    oval(c, -40, 380, 220, 1040, '#5A6A68', LW); oval(c, -10, 420, 190, 1000, '#1E2422', LW * .5)
    _wheel(c, 205, 710, 34)
    _lamp(c, 600, CEIL + 160, o, lights, bulbs); _lamp(c, 1300, CEIL + 160, o, lights, bulbs, a=.55)
    return _info(o, lights, bulbs, [(400, FLOOR), (1130, FLOOR), (1700, FLOOR)])


def set_control62(c, o):
    rnd = random.Random(int(o.get('seed', 62))); lights, bulbs = [], []
    _shell(c, o, rnd, '#7A8A7A')
    # depth gauges and valve wheels on the back wall
    for k, v in enumerate((.35, .5, .62)): _gauge(c, 150 + k * 150, 560, 56, v, red=(.85, 1.0))
    for k in range(5): _wheel(c, 140 + k * 110, 760, 34, ['#C8342C', '#3A6EA8', '#C8342C', '#E0B030', '#3A6EA8'][k])
    rect(c, 60, 830, 680, 1050, '#5A6A5E', LW)
    for k in range(6): rect(c, 90 + k * 98, 860, 150 + k * 98, 990, '#4A5A50', LW * .4)
    # periscope column through the roof
    rect(c, 880, -600, 960, FLOOR - 120, '#9AA4A2', LW); rect(c, 850, FLOOR - 380, 990, FLOOR - 300, '#7A8482', LW)
    rect(c, 810, FLOOR - 360, 850, FLOOR - 320, '#5A6260', LW * .5); rect(c, 990, FLOOR - 360, 1030, FLOOR - 320, '#5A6260', LW * .5)
    rect(c, 860, FLOOR - 120, 980, FLOOR, '#6A7472', LW)
    # chart table 0.9 m with a chart on it
    ty = FLOOR - 0.9 * PPM
    rect(c, 1080, ty, 1560, ty + 40, '#8A6A44', LW); rect(c, 1100, ty + 40, 1540, FLOOR, '#6A5236', LW)
    poly(c, [(1120, ty - 6), (1520, ty - 6), (1540, ty + 6), (1100, ty + 6)], '#EAE2C4', LW * .3)
    line(c, 1200, ty - 2, 1440, ty + 2, 3, '#3A6EA8'); _lamp(c, 1320, CEIL + 150, o, lights, bulbs)
    # the ladder up to the tower hatch, right
    lx0, lx1 = 1700, 1820
    rect(c, 1660, -600, 1860, CEIL + 40, '#2A302E', LW * .6)
    if o.get('hatch_light'):
        c.drawPath(_beam(1760, -200, 1660, 1860, FLOOR), sp(linear(0, CEIL, 0, FLOOR, [hx('#FFFFF0', 200), hx('#FFFFF0', 0)])))
        lights.append(('pool', 1760, 800, 380, .8))
    line(c, lx0, -600, lx0, FLOOR, 10, '#B8BCB8'); line(c, lx1, -600, lx1, FLOOR, 10, '#B8BCB8')
    for y in range(-560, FLOOR, 90): line(c, lx0, y, lx1, y, 8, '#B8BCB8')
    _lamp(c, 520, CEIL + 150, o, lights, bulbs, a=.55)
    return _info(o, lights, bulbs, [(760, FLOOR), (1250, FLOOR), (1450, FLOOR), (1760, FLOOR)])


def _beam(x, y, xa, xb, yb):
    p = skia.Path(); p.moveTo(x - 30, y); p.lineTo(x + 30, y); p.lineTo(xb, yb); p.lineTo(xa, yb); p.close(); return p


def set_radio62(c, o):
    rnd = random.Random(int(o.get('seed', 23))); lights, bulbs = [], []
    _shell(c, o, rnd, '#86826A')
    for r_ in range(2):  # receiver racks
        x0 = 700 + r_ * 420; rect(c, x0, 440, x0 + 380, FLOOR - 0.76 * PPM, '#4A4E46', LW)
        for k in range(3):
            y = 470 + k * 90; rect(c, x0 + 20, y, x0 + 360, y + 76, '#5E6458', LW * .4)
            for j in range(3): _gauge(c, x0 + 70 + j * 110, y + 38, 26, rnd.random(), red=(.9, 1.0), face='#E8DCB0')
    dy = FLOOR - 0.76 * PPM; rect(c, 640, dy, 1580, dy + 36, '#8A6A44', LW); rect(c, 660, dy + 36, 700, FLOOR, '#5A4A36', LW * .5)
    rect(c, 1520, dy + 36, 1560, FLOOR, '#5A4A36', LW * .5)
    poly(c, [(900, dy - 4), (1040, dy - 14), (1180, dy - 4), (1040, dy + 2)], '#F2EAD0', LW * .3)    # open log book
    line(c, 1040, dy - 14, 1040, dy + 2, 2, INK)
    p = skia.Path(); p.moveTo(1260, dy - 4); p.quadTo(1300, dy - 60, 1340, dy - 4); c.drawPath(p, ink(8, '#2A2A2A'))      # headset on the desk
    oval(c, 1244, dy - 30, 1276, dy, '#3A3A3A', LW * .4); oval(c, 1324, dy - 30, 1356, dy, '#3A3A3A', LW * .4)
    rect(c, 300, 560, 520, 760, '#E8DCB0', LW * .6)                 # a frequency table pinned up
    for k in range(6): line(c, 320, 590 + k * 26, 500, 590 + k * 26, 3, '#7A6A4A')
    rect(c, 1100, FLOOR - 0.48 * PPM, 1240, FLOOR - 0.48 * PPM + 22, '#7A4A34', LW * .6, r=8)
    line(c, 1130, FLOOR - 0.48 * PPM + 22, 1116, FLOOR, 8, '#3A3A3A'); line(c, 1210, FLOOR - 0.48 * PPM + 22, 1224, FLOOR, 8, '#3A3A3A')
    _lamp(c, 1100, CEIL + 150, o, lights, bulbs)
    return _info(o, lights, bulbs, [(450, FLOOR), (1170, FLOOR), (1700, FLOOR)])


def set_diesel62(c, o):
    rnd = random.Random(int(o.get('seed', 22))); lights, bulbs = [], []
    _shell(c, o, rnd, '#7E7A70')
    for k, x0 in enumerate((180, 1080)):  # two engine blocks
        rect(c, x0, 600, x0 + 700, FLOOR, '#5E6E6A', LW)
        for j in range(6):
            rect(c, x0 + 30 + j * 112, 540, x0 + 120 + j * 112, 610, '#7A8682', LW * .6)
            circ(c, x0 + 75 + j * 112, 575, 14, '#C8C0A0', LW * .3)
        rect(c, x0 + 40, 700, x0 + 660, 760, '#C8342C', LW * .5, r=20)
        for j in range(5): rect(c, x0 + 60 + j * 124, 820, x0 + 150 + j * 124, 980, '#4E5A56', LW * .4)
    # coolers with salt crust on the wall between the engines
    for j in range(3):
        x = 900 + j * 50; rect(c, x, 440, x + 40, 900, '#9AA8A4', LW * .5, r=18)
        for s in range(6): c.drawCircle(x + rnd.randint(6, 34), rnd.randint(470, 880), rnd.randint(5, 11), fp('#F4F2EA'))
    # steam
    for k in range(7):
        c.drawCircle(rnd.randint(200, 1700), rnd.randint(420, 700), rnd.randint(60, 130), fp('#F2EEE6', 50, blur=30))
    _lamp(c, 520, CEIL + 150, o, lights, bulbs); _lamp(c, 1420, CEIL + 150, o, lights, bulbs)
    return _info(o, lights, bulbs, [(940, FLOOR), (120, FLOOR), (1840, FLOOR)])


def set_crew62(c, o):
    rnd = random.Random(int(o.get('seed', 29))); lights, bulbs = [], []
    _shell(c, o, rnd, '#7E8A90')
    for b in range(3):  # three-high bunks
        x0 = 120 + b * 560
        for k in range(3):
            y = FLOOR - 40 - k * 0.62 * PPM
            rect(c, x0, y - 30, x0 + 460, y, '#6A5A4A', LW * .6)
            rect(c, x0 + 10, y - 66, x0 + 450, y - 30, ['#8A9AB0', '#B0A070', '#9A7A8A'][(b + k) % 3], LW * .4, r=10)
            rect(c, x0 + 20, y - 80, x0 + 110, y - 50, '#E8E2D0', LW * .3, r=12)
        line(c, x0, FLOOR, x0, FLOOR - 1.9 * PPM, 8, '#9AA4A2'); line(c, x0 + 460, FLOOR, x0 + 460, FLOOR - 1.9 * PPM, 8, '#9AA4A2')
    rect(c, 1780, 500, 1940, 720, '#5A6664', LW)
    _gauge(c, 1860, 600, 64, float(o.get('co2', .85)), red=(.75, 1.0))
    rect(c, 1800, 680, 1920, 708, '#E8E2C8', LW * .3)
    _lamp(c, 700, CEIL + 150, o, lights, bulbs, a=.45); _lamp(c, 1500, CEIL + 150, o, lights, bulbs, a=.45)
    return _info(o, lights, bulbs, [(400, FLOOR), (960, FLOOR), (1560, FLOOR)])


def set_torpedo62(c, o):
    rnd = random.Random(int(o.get('seed', 61))); lights, bulbs = [], []
    _shell(c, o, rnd, '#8A8270')
    # the bow bulkhead: four round tube doors, 2 x 2
    rect(c, 1120, CEIL + 60, 1980, FLOOR, '#6E6A5E', LW)
    for (tx, ty) in ((1360, 560), (1700, 560), (1360, 840), (1700, 840)):
        circ(c, tx, ty, 120, '#9A9688', LW); circ(c, tx, ty, 96, '#7A766A' if not o.get('doors_open') else '#1A1A1A', LW * .6)
        for k in range(8):
            a = k * math.pi / 4; circ(c, tx + math.cos(a) * 108, ty + math.sin(a) * 108, 8, '#5A564A', LW * .2)
        rect(c, tx + 90, ty - 16, tx + 150, ty + 16, '#C8342C', LW * .4, r=8)
    # a torpedo on its rack in the foreground left
    ry = FLOOR - 0.55 * PPM
    for x in (180, 820): rect(c, x, ry, x + 40, FLOOR, '#5A5650', LW * .5)
    p = skia.Path(); p.moveTo(60, ry - 70); p.lineTo(900, ry - 70); p.quadTo(1010, ry - 35, 900, ry); p.lineTo(60, ry); p.close()
    shape(c, p, '#5E6A6E', LW); rect(c, 20, ry - 66, 70, ry - 4, '#3E4648', LW * .5)
    for x in (300, 560): line(c, x, ry - 70, x, ry, 3, '#3E4648')
    rect(c, 640, ry - 60, 760, ry - 10, '#E0B030', LW * .4)          # a plain yellow band, no markings
    _lamp(c, 760, CEIL + 150, o, lights, bulbs)
    return _info(o, lights, bulbs, [(380, FLOOR + 0), (1000, FLOOR), (1540, FLOOR)])


def set_shaft62(c, o):
    """Muse reference sachta (14. 12.): a round olive tube, pipes and boxes on the walls, a round hatch open to the sky."""
    rnd = random.Random(int(o.get('seed', 86))); lights, bulbs = [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#2E3228'))
    c.drawRect(skia.Rect(480, -600, 1440, H + 600), sp(linear(480, 0, 1440, 0, [hx('#3E4434'), hx('#7A7E62'), hx('#8A8E70'), hx('#7A7E62'), hx('#3E4434')], [0, .3, .5, .7, 1])))
    line(c, 480, -600, 480, H + 600, LW, INK); line(c, 1440, -600, 1440, H + 600, LW, INK)
    for y in range(-600, H + 600, 150):  # ring frames, curved (we look up a tube)
        p = skia.Path(); p.moveTo(480, y); p.quadTo(960, y + 36, 1440, y); c.drawPath(p, ink(10, '#4E5440')); c.drawPath(p, ink(2, INK))
    for (x, w_, col_) in ((540, 16, '#6A6E54'), (570, 10, '#B84A3A'), (1350, 18, '#6A6E54'), (1385, 10, '#C9B04A'), (1410, 8, '#5A5E4A')):
        rect(c, x - w_ / 2, -600, x + w_ / 2, H + 600, col_, LW * .4, r=w_ / 2)
    for k in range(9):  # boxes and gauges on both walls
        side = k % 2; bx = 600 + rnd.randint(0, 60) if side == 0 else 1220 + rnd.randint(0, 60); by = 120 + k * 110
        rect(c, bx, by, bx + 90, by + 70, '#5E6450', LW * .5)
        if k % 3 == 0: circ(c, bx + 45, by + 35, 22, '#E8E2C8', LW * .3)
        else: rect(c, bx + 14, by + 14, bx + 76, by + 30, '#3A3E30', LW * .2)
    # the round hatch above, open to the sky, light pouring down
    oval(c, 700, -10, 1220, 150, '#6A6E58', LW); oval(c, 760, 10, 1160, 120, '#C8DCE8', LW * .7)
    c.drawPath(_beam(960, 70, 640, 1280, H + 40), sp(linear(0, 70, 0, H, [hx('#FFFFF4', 170), hx('#FFFFF4', 10)])))
    lights.append(('pool', 960, 420, 520, .9))
    line(c, 840, -600, 840, H + 600, 12, '#B8BCA8'); line(c, 1080, -600, 1080, H + 600, 12, '#B8BCA8')
    for y in range(150, H + 200, 110): line(c, 840, y, 1080, y, 10, '#B8BCA8')
    for k in range(5): c.drawCircle(rnd.randint(700, 1200), rnd.randint(140, 700), 4, fp('#E8F4FF', 200))
    return dict(floor=FLOOR, ambient='#5A6050', lights=lights, bulbs=bulbs, spots=[(960, FLOOR)])


def _boat(c, x, y, s, face=1, wet=False):
    """The Foxtrot side-on (Muse reference ponorka, 14. 12.): long hull, red below the waterline and dark grey above, a long
    sail with a stepped back, masts and a rail; (x, y) = waterline middle, s = px per metre / 10."""
    L = 90 * s; h = 3.2 * s; lw = max(2, LW * .7)
    c.save(); c.translate(x, y); c.scale(face, 1)
    p = skia.Path(); p.moveTo(-L / 2, -h * .1)
    p.lineTo(-L / 2 + 10 * s, -h); p.lineTo(L / 2 - 12 * s, -h)
    p.quadTo(L / 2 - 2 * s, -h, L / 2, h * .2)
    p.quadTo(L / 2 - 4 * s, h * 1.6, L / 2 - 16 * s, h * 1.7); p.lineTo(-L / 2 + 16 * s, h * 1.5)
    p.quadTo(-L / 2 + 4 * s, h * 1.2, -L / 2, -h * .1); p.close()
    c.drawPath(p, fp('#3E4650'))
    c.save(); c.clipPath(p, doAntiAlias=True); c.drawRect(skia.Rect(-L, h * .15, L, h * 3), fp('#9A3A30')); c.restore()
    c.drawPath(p, ink(lw))
    line(c, -L / 2 + 2 * s, h * .15, L / 2 - 1 * s, h * .15, max(1.5, s * .4), '#5A2A24')
    for k in range(int(L / (2.2 * s))):  # limber holes along the casing
        xx = -L / 2 + 12 * s + k * 2.2 * s
        if xx < L / 2 - 14 * s: rect(c, xx, -h * .72, xx + .9 * s, -h * .45, '#1E2428', 0)
    t_ = skia.Path(); t_.moveTo(-12 * s, -h); t_.lineTo(-11 * s, -h - 4 * s); t_.lineTo(-4 * s, -h - 4.5 * s); t_.lineTo(-3 * s, -h - 8 * s)
    t_.lineTo(10 * s, -h - 8 * s); t_.quadTo(14 * s, -h - 7.5 * s, 16 * s, -h - 4 * s); t_.lineTo(18 * s, -h); t_.close(); shape(c, t_, '#48525C', lw)
    line(c, -2 * s, -h - 8.8 * s, 12 * s, -h - 8.8 * s, max(1.5, s * .35), '#2A3036')       # bridge rail
    for k in range(5): line(c, -2 * s + k * 3.5 * s, -h - 8.8 * s, -2 * s + k * 3.5 * s, -h - 8 * s, max(1, s * .25), '#2A3036')
    for k, hh in enumerate((7, 5.5, 6.2, 4.2, 3.4)):  # periscopes and masts
        xx = (1 + k * 2.2) * s; rect(c, xx, -h - 8 * s - hh * s, xx + .6 * s, -h - 8 * s, '#2E363C', max(1, LW * .2))
    for k in range(4): circ(c, L / 2 - 7 * s, -h * .2 + k * h * .45, max(2, s * .5), '#2A3236', max(1, LW * .2))
    c.restore()


def _destroyer(c, x, y, s, face=1, lamp=False):
    L = 110 * s
    c.save(); c.translate(x, y); c.scale(face, 1)
    p = skia.Path(); p.moveTo(-L / 2, -6 * s); p.lineTo(L / 2, -9 * s); p.lineTo(L / 2 - 8 * s, 4 * s); p.lineTo(-L / 2 + 4 * s, 4 * s); p.close()
    shape(c, p, '#5A646C', max(2, LW * .6))
    rect(c, -10 * s, -18 * s, 14 * s, -6 * s, '#6A747C', max(2, LW * .5)); rect(c, -4 * s, -26 * s, 8 * s, -18 * s, '#6A747C', max(2, LW * .5))
    rect(c, -30 * s, -15 * s, -24 * s, -7 * s, '#4A545C', max(1.5, LW * .4)); line(c, 2 * s, -26 * s, 2 * s, -40 * s, max(2, s), INK)
    rect(c, 20 * s, -13 * s, 30 * s, -9 * s, '#4A545C', max(1.5, LW * .3))
    c.restore()
    return (x + face * 4 * s, y - 24 * s) if lamp else None


def _plane(c, x, y, s, face=1):
    """A twin-engine patrol plane seen from below at an angle: long wing, two engines, fuselage, tail."""
    c.save(); c.translate(x, y); c.scale(face * s, s); w = LW * .5 / max(s, .3); col_ = '#262C32'
    poly(c, [(-8, -6), (14, -6), (130, 4), (130, 12), (14, 8), (-8, 8), (-130, 12), (-130, 4)], col_, w)   # wing
    oval(c, -70, -20, 50, 14, col_, w)                                                               # fuselage
    p = skia.Path(); p.moveTo(-70, -6); p.lineTo(-120, -4); p.lineTo(-122, 2); p.lineTo(-70, 6); p.close(); shape(c, p, col_, w)
    poly(c, [(-108, -2), (-100, -2), (-112, -36), (-120, -36)], col_, w)                            # fin
    poly(c, [(-112, 0), (-96, 0), (-80, 14), (-130, 14)], col_, w)                                  # tailplane
    for ex in (-46, 46): oval(c, ex - 12, -4, ex + 22, 18, col_, w)                                  # engines
    circ(c, 50, -2, 3, '#FF5A4A', 0)
    c.restore()


SEA_OLD = os.environ.get("RM_SUB62SEA_OLD") == "1"  # 14. 12. (his 10:34: the sea too dark, the ships did not read): lighter sky, water and ambient


def _sea(old, new):
    return old if SEA_OLD else new


def _keel(c, x, y, s, face=1, col='#16283A'):
    """A destroyer's hull under the waterline, seen from below the surface: a long shallow keel, rudder and screws at the stern."""
    L = 110 * s
    c.save(); c.translate(x, y); c.scale(face, 1)
    p = skia.Path(); p.moveTo(-L / 2 + 4 * s, 0); p.lineTo(L / 2 - 6 * s, 0); p.quadTo(L / 2 - 14 * s, 9 * s, L / 2 - 30 * s, 10 * s)
    p.lineTo(-L / 2 + 16 * s, 10 * s); p.quadTo(-L / 2 + 6 * s, 8 * s, -L / 2 + 4 * s, 0); p.close(); shape(c, p, col, max(1.5, LW * .4))
    rect(c, -L / 2 + 8 * s, 8 * s, -L / 2 + 12 * s, 15 * s, col, max(1, LW * .3))                       # rudder
    for k in (0, 1): circ(c, -L / 2 + 17 * s + k * 5 * s, 12.5 * s, 2.4 * s, shade(col, 1.5), max(1, LW * .25))  # screws
    c.restore()


def _water(c, y0, top, bot):
    c.drawRect(skia.Rect(-900, y0, W + 900, H + 600), sp(linear(0, y0, 0, H, [hx(top), hx(bot)])))


def set_sea62(c, o):
    rnd = random.Random(int(o.get('seed', 7))); mode = o.get('mode', 'deep'); lights, bulbs = [], []
    if mode == 'deep':
        c.drawRect(skia.Rect(-900, -600, W + 900, 170), sp(linear(0, 0, 0, 170, [hx(_sea('#0E1420', '#2A3A5C')), hx(_sea('#0E1420', '#5A6E94'))])))
        _water(c, 170, _sea('#2E6A8E', '#4A92BC'), _sea('#0A1A2A', '#143654'))
        line(c, -900, 170, W + 900, 170, 4, _sea('#6A9AB8', '#A8D4EC'))
        if str(o.get('ships', 1)) != '0':  # ships=0: no fixed destroyers (moving ones come as keel_pass cue props)
            for k, x in enumerate((420, 1060, 1640)):
                _destroyer(c, x, 170, 2.2, 1 if k % 2 else -1)
                if not SEA_OLD: _keel(c, x, 172, 2.2, 1 if k % 2 else -1)
        for k in range(int(o.get('charges', 0))):
            x = 380 + k * 160; y = 260 + rnd.randint(0, 120); rect(c, x - 14, y - 20, x + 14, y + 20, '#3A3A30', LW * .4, r=6)
        _boat(c, 960, 760, 12, 1)
        for k in range(30): c.drawCircle(rnd.randint(-100, W + 100), rnd.randint(200, H), rnd.randint(2, 5), fp('#8AC0E0', 90))
        return dict(floor=FLOOR, ambient=_sea('#2A4A66', '#6C8EAE'), lights=[('pool', 960, 700, 900, .35)], bulbs=[], spots=[(960, FLOOR)])
    if mode == 'dawn':
        CS._sky(c, 'dawn', 520); c.drawRect(skia.Rect(-900, -600, W + 900, 520), sp(linear(0, 0, 0, 520, [hx('#8A8EA8'), hx('#E8B8A8')])))
        _water(c, 520, '#9A9AA8', '#4A5466')
        for k in range(14): line(c, rnd.randint(-100, W), 540 + k * 36, rnd.randint(-100, W) + 260, 540 + k * 36, 3, '#C8C0C8', 140)
        _destroyer(c, 300, 560, 2.6, 1); _destroyer(c, 1600, 550, 2.0, -1)
        d = float(o.get('dive', 0)); c.save(); c.clipRect(skia.Rect(-900, -600, W + 900, 760)); _boat(c, 960, 760 + d * 140, 11, -1); c.restore()
        line(c, 360, 760, 1560, 760, 5, '#E8E0E0', 180)
        return dict(floor=FLOOR, ambient='#B4A8B8', lights=[], bulbs=[], spots=[(960, FLOOR)], motes=None)
    # surface, night
    c.drawRect(skia.Rect(-900, -600, W + 900, 520), sp(linear(0, 0, 0, 520, [hx(_sea('#1A2236', '#2A3858')), hx(_sea('#46506A', '#6A7898'))])))
    _water(c, 520, _sea('#2A3E52', '#3E5874'), _sea('#0A1018', '#121E30'))
    for k in range(20): line(c, rnd.randint(-100, W), 540 + k * 26, rnd.randint(-100, W) + 200, 540 + k * 26, 3, '#4A6A80', 140)
    lamp = _destroyer(c, 1560, 530, 2.4, -1, lamp=True)
    for k in range(int(o.get('planes', 0))): _plane(c, 520 + k * 640, 330 + k * 50, 1.6 - k * .3, 1 if k % 2 == 0 else -1)
    c.save(); c.clipRect(skia.Rect(-900, -600, W + 900, 790)); _boat(c, 820, 790, 13, 1); c.restore()
    line(c, 180, 790, 1460, 790, 6, '#B8D8E8', 230)
    if lamp:
        bx, by = lamp
        p = skia.Path(); p.moveTo(bx, by - 4); p.lineTo(300, 520); p.lineTo(300, 820); p.lineTo(bx, by + 4); p.close(); c.drawPath(p, sp(linear(bx, by, 300, 680, [hx('#FFFFF0', 230), hx('#FFFFF0', 0)])))
        circ(c, bx, by, 14, '#FFFFF4', LW * .3); lights.append(('pool', 780, 640, 420, .9))
    return dict(floor=FLOOR, ambient=_sea('#7A88A8', '#A4B2D0'), lights=lights, bulbs=bulbs, spots=[(760, FLOOR)])


def set_tower62(c, o):
    rnd = random.Random(int(o.get('seed', 76))); lights, bulbs = [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, 640), sp(linear(0, -100, 0, 640, [hx(_sea('#080C16', '#16203A')), hx(_sea('#1E2638', '#3E4C6E'))])))
    _water(c, 640, _sea('#1A2A3A', '#2C4258'), _sea('#05080E', '#0C1422'))
    for k in range(14): line(c, rnd.randint(-100, W), 660 + k * 30, rnd.randint(-100, W) + 200, 660 + k * 30, 3, '#4A6A80', 140)
    lamp = _destroyer(c, 1460, 650, 3.0, -1, lamp=True)
    for k in range(int(o.get('planes', 0))): _plane(c, 700 + k * 600, 300 + k * 60, 1.8 - k * .4, 1 if k % 2 == 0 else -1)
    # periscope standards and the bridge bulwark (1.0 m railing at FLOOR - 320)
    rect(c, 420, 120, 470, FLOOR - 300, '#5A666C', LW); rect(c, 560, 220, 600, FLOOR - 300, '#5A666C', LW)
    rect(c, 400, 100, 490, 150, '#4A565C', LW * .6)
    rect(c, -900, FLOOR - 1.0 * PPM, W + 900, FLOOR, '#4A565C', LW)
    rect(c, -900, FLOOR - 1.0 * PPM, W + 900, FLOOR - 1.0 * PPM + 22, '#6A767C', LW * .6)
    for k in range(-2, 14): line(c, k * 170, FLOOR - 1.0 * PPM + 30, k * 170, FLOOR, 4, '#3A444A')
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#2E363A')); line(c, -900, FLOOR, W + 900, FLOOR, LW, INK)
    if lamp and o.get('beam', True):
        bx, by = lamp
        p = skia.Path(); p.moveTo(bx, by); p.lineTo(-200, 300); p.lineTo(-200, 1000); p.close()
        c.drawPath(p, sp(linear(bx, by, 300, 700, [hx('#FFFFF0', 220), hx('#FFFFF0', 60)])))
        circ(c, bx, by, 20, '#FFFFF4', LW * .3); lights.append(('pool', 500, 700, 760, .95))
    for k in range(40): c.drawCircle(rnd.randint(-100, W + 100), rnd.randint(300, FLOOR), rnd.randint(2, 4), fp('#DDEEFF', 150))
    return dict(floor=FLOOR, ambient=_sea('#3A4656', '#5C6C86'), lights=lights, bulbs=bulbs, spots=[(400, FLOOR), (900, FLOOR), (1400, FLOOR)])


def set_usbridge62(c, o):
    rnd = random.Random(int(o.get('seed', 99))); lights, bulbs = [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#5E6A70'))
    rect(c, -900, 300, W + 900, 760, '#3A444A', LW)
    for k in range(5):  # windows over the black sea
        x0 = 80 + k * 370; rect(c, x0, 340, x0 + 320, 720, '#0E1420', LW * .7)
        c.save(); c.clipRect(skia.Rect(x0, 340, x0 + 320, 720))
        c.drawRect(skia.Rect(x0, 560, x0 + 320, 720), fp('#142030'))
        for j in range(3): line(c, x0 + rnd.randint(0, 200), 590 + j * 40, x0 + rnd.randint(150, 320), 590 + j * 40, 2, '#3A5A70')
        if k == 1: _boat(c, x0 + 160, 600, 2.2, -1)
        c.restore()
    # the signal lamp outside the second window
    rect(c, 600, 400, 680, 470, '#3A3A3A', LW * .6); circ(c, 640, 435, 26, '#FFF4C8', LW * .4); bulbs.append((640, 435, 120, '#FFF4C8', 120))
    ty = FLOOR - 0.95 * PPM
    rect(c, 1100, ty, 1640, ty + 40, '#6A5A44', LW); rect(c, 1120, ty + 40, 1620, FLOOR, '#4A4036', LW)
    poly(c, [(1140, ty - 6), (1600, ty - 6), (1620, ty + 6), (1120, ty + 6)], '#EAE2C4', LW * .3)
    rect(c, 1700, 780, 1840, FLOOR, '#4A5458', LW)                    # engine telegraph
    circ(c, 1770, 760, 60, '#C8C0A0', LW * .6); line(c, 1770, 760, 1800, 710, 5, INK)
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#3A3430')); line(c, -900, FLOOR, W + 900, FLOOR, LW, INK)
    for x in (400, 1300):
        circ(c, x, 260, 18, '#FF4A3A', LW * .4); bulbs.append((x, 260, 140, '#FF4A3A', 120)); lights.append(('pool', x, 700, 420, .5))
    return dict(floor=FLOOR, ambient='#5A3A44', lights=lights, bulbs=bulbs, spots=[(500, FLOOR), (1000, FLOOR), (1500, FLOOR)])


def set_office62(c, o):
    rnd = random.Random(int(o.get('seed', 17))); lights, bulbs = [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#C8B48A'))
    rect(c, -900, 700, W + 900, FLOOR, '#8A5E3A', LW * .6)            # wood panelling
    for k in range(-2, 14): line(c, k * 160, 700, k * 160, FLOOR, 3, '#6A4428')
    # tall window with sunlight
    rect(c, 1360, 120, 1760, 900, '#E8F0F4', LW); line(c, 1560, 120, 1560, 900, LW, INK); line(c, 1360, 480, 1760, 480, LW, INK)
    for x in (1300, 1760): rect(c, x, 80, x + 60, 960, '#7A2A2A', LW * .6)
    p = skia.Path(); p.moveTo(1360, 120); p.lineTo(1760, 120); p.lineTo(1200, FLOOR); p.lineTo(500, FLOOR); p.close()
    c.drawPath(p, fp('#FFF4D0', 60)); lights.append(('pool', 950, 900, 520, .45))
    # wall map
    rect(c, 140, 200, 760, 600, '#E8DCB4', LW); c.drawRect(skia.Rect(160, 220, 740, 580), fp('#B8D0D8'))
    p = skia.Path(); p.moveTo(160, 300); p.quadTo(420, 260, 560, 360); p.quadTo(680, 420, 740, 330); p.lineTo(740, 220); p.lineTo(160, 220); p.close(); shape(c, p, '#D8C89A', LW * .3)
    # safe, desk 0.75 m with a green lamp, telephone and papers, chair
    rect(c, 1800, 640, 2000, FLOOR, '#4A524E', LW); circ(c, 1880, 820, 26, '#B8B09A', LW * .4)
    dy = FLOOR - 0.75 * PPM
    rect(c, 640, dy, 1340, dy + 46, '#6A3E24', LW); rect(c, 660, dy + 46, 860, FLOOR, '#5A3420', LW); rect(c, 1140, dy + 46, 1320, FLOOR, '#5A3420', LW)
    rect(c, 680, dy - 6, 1300, dy + 4, '#3E6A4A', LW * .3)            # green desk felt
    line(c, 760, dy - 6, 790, dy - 120, 6, '#C8A040'); oval(c, 720, dy - 150, 860, dy - 100, '#3E8A5A', LW * .6)
    bulbs.append((790, dy - 110, 100, '#FFF0B0', 90))
    poly(c, [(1176, dy - 4), (1264, dy - 4), (1252, dy - 46), (1188, dy - 46)], '#1E1E1E', LW * .5)
    circ(c, 1220, dy - 24, 13, '#E8E0C8', LW * .25)
    p = skia.Path(); p.moveTo(1170, dy - 54); p.quadTo(1220, dy - 76, 1270, dy - 54); p.lineTo(1262, dy - 46); p.quadTo(1220, dy - 62, 1178, dy - 46); p.close(); shape(c, p, '#1E1E1E', LW * .4)
    for k in range(3): rect(c, 920 + k * 12, dy - 10 - k * 4, 1100 + k * 12, dy - 4 - k * 4, '#F2EAD0', LW * .25)
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#6A4A34')); line(c, -900, FLOOR, W + 900, FLOOR, LW, INK)
    rect(c, 300, FLOOR - 34, 1500, FLOOR + 30, '#8A2A2A', LW * .4)    # carpet runner
    return dict(floor=FLOOR, ambient='#F2E6D0', lights=lights, bulbs=bulbs, spots=[(480, FLOOR), (1000, FLOOR), (1500, FLOOR)], motes='#FFF1C8')


_NEW = dict(sonar62=set_sonar62, control62=set_control62, radio62=set_radio62, diesel62=set_diesel62, crew62=set_crew62,
            torpedo62=set_torpedo62, shaft62=set_shaft62, sea62=set_sea62, tower62=set_tower62, usbridge62=set_usbridge62,
            office62=set_office62)
SETS.update({k: LK._with_extras(k, f) for k, f in _NEW.items()})
if os.environ.get("RM_SUB62FLOOR_OLD") != "1":  # 14. 12. (his 10:34 "postavy chodí trochu nad podlahou"): without an entry a wide shot
    LK.FLOORS.update({k: FLOOR for k in _NEW})  # stood its figures on the default 1010, 40 units (12 cm) above the drawn floor line


# ---------------------------------------------------------------- cue props (14. 12. 2026, his note 07:47: the spark read as fireworks)
# New names only; "spark" (curtain_border53) is unchanged. All act on their cue word: prop="icon@x,y@word*s". No drop shadow (GROUND);
# drawn after the light mask (LIT_OVER), so white stays white at night and under water.
from .props import ICONS, GROUND, LIT_OVER, MOVING


def _u(t, o):
    """seconds since the cue word, and a seed that stays the same for every frame of this prop (its cue time)"""
    u = float(o.get('since', 99)) + .35
    return u, int(o.get('seed', round((t - u) * 100))) & 0xFFFF


def ic_charge_burst(c, t, o):
    """A depth charge going off under water: a white pressure flash that lights the water (0.3 s), a shock ring racing out
    (0.8 s), a white boiling cloud of ink-outlined puffs that swells and then lifts and thins (2.2 s), and bubbles rising
    from it (they stop ~180 units up, so place the burst that far under the surface). No fire, no rays, no embers.
    s 1 = a small signalling charge (cloud ~200 px across), s 2.6 = a big one close to the hull."""
    u, seed = _u(t, o)
    if u < 0 or u > 3.4: return
    rnd = random.Random(seed); plus = skia.BlendMode.kPlus
    if u < 1.8:                                              # dark churned water behind everything: weight, not sparkle
        k = ease_out(u / .5); a = int(140 * (1 - K(u, .8, 1.0)))
        c.drawCircle(0, -30 * u, 150 + 90 * k, fp('#04101C', a, blur=40))
    if u < .8:                                               # shock ring
        k = ease_out(u / .8); R = 60 + 460 * k; a = int(255 * (1 - k) ** 1.3)
        c.drawCircle(0, 0, R, ink(max(2.5, 24 * (1 - k)), '#FFFFFF', a))
        c.drawCircle(0, 0, R * .7, ink(max(1.5, 9 * (1 - k)), '#CFEFFF', int(a * .6)))
    step = int(u * 12)                                       # the cloud boils on twos
    puffs = []
    for i in range(11):
        an = i / 11 * 2 * math.pi + rnd.uniform(-.25, .25); dm = rnd.uniform(45, 105) if i else 0; r0 = rnd.uniform(48, 76) if i else 92
        lift = rnd.uniform(40, 150); life = rnd.uniform(1.5, 2.3)
        if u > life: continue
        g = ease_out(u / .28); sh_ = 1 - K(u, .55, life - .55) ** 1.4
        boil = 1 + .07 * math.sin(step * 1.9 + i * 2.3)
        puffs.append((math.cos(an) * dm * g * (1 + .25 * u), math.sin(an) * dm * g * .85 - lift * ease(K(u, .35, 1.6)), r0 * g * sh_ * boil))
    for x, y, r in puffs: c.drawCircle(x, y, r + 7, fp('#0C2434'))                          # one ink outline round the whole cloud
    for x, y, r in puffs: c.drawCircle(x, y, r, fp('#FFFFFF'))
    for x, y, r in puffs: c.drawCircle(x + r * .18, y + r * .22, r * .62, fp('#BFE6F6'))    # shaded underside
    for x, y, r in puffs: c.drawCircle(x - r * .12, y - r * .16, r * .6, fp('#FFFFFF'))
    if u < .32:                                              # pressure flash: lights the water for a few frames
        k = (1 - u / .32) ** 1.2
        c.drawCircle(0, 0, 420, fp('#9FD8FF', int(150 * k), blur=90, blend=plus)); c.drawCircle(0, 0, 190, fp('#FFFFFF', int(235 * k), blur=40, blend=plus))
        c.drawCircle(0, 0, 100 * (1 - .5 * u / .32), fp('#FFFFFF', int(255 * k)))
    if u > .22:                                              # bubbles leaving the cloud
        for i in range(30):
            b0 = .22 + rnd.uniform(0, .6); x0 = rnd.uniform(-100, 100); y0 = rnd.uniform(-60, 40)
            rise = rnd.uniform(90, 180); r = rnd.uniform(5, 15); ph = rnd.uniform(0, 6.28); life = rnd.uniform(1.4, 2.5)
            w = u - b0
            if w < 0 or w > life: continue
            a = int(245 * (1 - w / life) ** .7)
            x = x0 * (1 + .3 * w) + 10 * math.sin(ph + w * 5); y = y0 - rise * ease_out(w / life)
            c.drawCircle(x, y, r, ink(3, '#FFFFFF', a)); c.drawCircle(x - r * .3, y - r * .3, r * .28, fp('#FFFFFF', a))


def ic_lamp_blink(c, t, o):
    """A signal lamp working its shutter on the cue word: short, short, long (1.15 s), then dark. A round white disc with a
    halo and a thin lens streak; nothing flies out of it."""
    u, _ = _u(t, o)
    on = max((1 - abs((u - a_) / (b_ - a_) * 2 - 1) ** 6) if a_ <= u <= b_ else 0 for a_, b_ in ((0, .16), (.3, .46), (.62, 1.15)))
    if on <= 0: return
    c.drawCircle(0, 0, 120, fp('#FFF6D0', int(120 * on), blur=34)); c.drawCircle(0, 0, 54, fp('#FFFBE6', int(210 * on), blur=10))
    c.drawOval(skia.Rect(-210, -5, 210, 5), fp('#FFFFFF', int(170 * on), blur=3)); c.drawOval(skia.Rect(-4, -90, 4, 90), fp('#FFFFFF', int(110 * on), blur=3))
    c.drawCircle(0, 0, 24, fp('#FFFFFF', int(255 * on)))


def ic_glare(c, t, o):
    """A light that comes on at the cue word and stays (a searchlight swinging onto the lens, a ship's light, a hatch):
    a soft white bloom that swells in 0.3 s and breathes a little."""
    u, _ = _u(t, o)
    if u < 0: return
    k = ease_out(u / .3) * (1 + .04 * math.sin(u * 5))
    c.drawCircle(0, 0, 210 * k, fp('#EAF4FF', int(105 * min(1, k)), blur=60)); c.drawCircle(0, 0, 90 * k, fp('#FFFFF4', int(200 * min(1, k)), blur=22))
    c.drawOval(skia.Rect(-330 * k, -6, 330 * k, 6), fp('#FFFFFF', int(150 * min(1, k)), blur=4)); c.drawCircle(0, 0, 30 * k, fp('#FFFFFF', int(255 * min(1, k))))


def ic_tracer(c, t, o):
    """Tracer rounds passing: six short bright dashes crossing fast from the left, slightly downward, 0.12 s apart (1.1 s)."""
    u, seed = _u(t, o)
    if u < 0 or u > 1.3: return
    rnd = random.Random(seed); dx, dy = math.cos(.14), math.sin(.14)
    for i in range(6):
        w = u - i * .12 - rnd.uniform(0, .05); off = rnd.uniform(-46, 46)
        if w < 0 or w > .55: continue
        d = -420 + 1900 * w; x, y = dx * d - dy * off, dy * d + dx * off; L = 120
        c.drawLine(x - dx * L, y - dy * L, x, y, ink(11, '#FFB84A', 90)); c.drawLine(x - dx * L * .8, y - dy * L * .8, x, y, ink(5, '#FFE9A8', 230))
        c.drawLine(x - dx * L * .3, y - dy * L * .3, x, y, ink(3, '#FFFFFF', 255))


def _spray(c, t, o, down):
    u, seed = _u(t, o)
    if u < 0 or u > 1.5: return
    rnd = random.Random(seed); g = 620.0
    if down:                                                 # thin streaks falling in a wide sheet, the first already in the air
        for i in range(46):
            x0 = rnd.uniform(-300, 300); v = rnd.uniform(380, 640); r = rnd.uniform(1.6, 4); b0 = rnd.uniform(-.25, .5); L = rnd.uniform(26, 60)
            w = u - b0
            if w < 0 or w > .9: continue
            x = x0 + 60 * w; y = v * w + .5 * g * w * w; a = int(235 * (1 - K(w, .55, .35)))
            c.drawLine(x - L * .12, y - L, x, y, ink(r, '#F4FBFF', a))
        return
    if u < 1.0:                                              # foam at the waterline: one low mound with a lumpy top
        k = ease_out(u / .25) * (1 - K(u, .5, .5)); a = int(235 * min(1, k * 1.4)); Wd = 125 * (.6 + .4 * ease_out(u / .6)); p = skia.Path(); p.moveTo(-Wd, 6)
        for i in range(25):
            q = i / 24; x = -Wd + 2 * Wd * q; env = math.sin(math.pi * q) ** .6
            p.lineTo(x, 6 - (26 + 12 * abs(math.sin(q * 15 + seed))) * env * k)
        p.lineTo(Wd, 6); p.close(); c.drawPath(p, fp('#F2FAFF', a)); c.drawPath(p, ink(3, '#16303E', int(a * .8)))
    for i in range(40):
        an = rnd.uniform(-1.15, 1.15); v = rnd.uniform(230, 520); r = rnd.uniform(3, 8); b0 = rnd.uniform(0, .18)
        w = u - b0
        if w < 0: continue
        vx = math.sin(an) * v; vy = -math.cos(an) * v
        x = vx * w; y = vy * w + .5 * g * w * w
        if y > 10: continue
        a = int(240 * (1 - K(w, .7, .7)))
        if a <= 0: continue
        c.drawLine(x - vx * .025, y - (vy + g * w) * .025, x, y, ink(r, '#F4FBFF', a))


def ic_spray(c, t, o):
    """White water thrown up at the cue word (a hull breaking the surface, a bow wave): a foam mound and drops that rise and fall back (1.5 s)."""
    _spray(c, t, o, False)


def ic_spray_down(c, t, o):
    """Spray coming down from above on the cue word (through a hatch): thin streaks falling in a sheet ~600 units wide (1.4 s); origin = top middle."""
    _spray(c, t, o, True)


def ic_flare(c, t, o):
    """A parachute flare lit on the cue word: it blooms, then hangs and sinks slowly with a thin smoke trail above it, to the end of the shot."""
    u, seed = _u(t, o)
    if u < 0: return
    k = ease_out(u / .35); y = 26 * u; x = 14 * math.sin(u * 1.3 + seed)
    for i in range(7):                                       # smoke trail above
        w = i / 6; c.drawCircle(x * (1 - w) + 10 * math.sin(i + u), y - 30 - 150 * w * min(1, u / 2), 14 + 10 * w, fp('#C8CCD4', int(70 * (1 - w) * min(1, u))))
    fl = 1 + .06 * math.sin(u * 23)
    c.drawCircle(x, y, 260 * k * fl, fp('#FFF4D8', int(70 * k), blur=70)); c.drawCircle(x, y, 80 * k * fl, fp('#FFFBEA', int(210 * k), blur=18))
    c.drawCircle(x, y, 22 * k, fp('#FFFFFF', int(255 * k)))


def ic_ping_ring(c, t, o):
    """A sound signal in the water on the cue word: three thin arcs opening upward from the point, one after another (1.4 s)."""
    u, _ = _u(t, o)
    if u < 0 or u > 1.5: return
    for i in range(3):
        w = u - i * .2
        if w < 0 or w > .9: continue
        R = 30 + 260 * ease_out(w / .9); a = int(230 * (1 - w / .9))
        p = skia.Path(); p.addArc(skia.Rect(-R, -R, R, R), 205, 130); c.drawPath(p, ink(max(2, 9 * (1 - w / .9)), '#D8FFE8', a))
    c.drawCircle(0, 0, 10, fp('#F0FFF4', int(255 * (1 - K(u, 0, .5)))))


def _ship_night(c, s, lamp=True):
    """A destroyer side-on at night (bow left), drawn in its final colours (LIT_OVER): dark hull, lit bridge windows, a bow wave."""
    L = 110 * s
    p = skia.Path(); p.moveTo(L / 2, -6 * s); p.lineTo(-L / 2, -9 * s); p.lineTo(-L / 2 + 8 * s, 4 * s); p.lineTo(L / 2 - 4 * s, 4 * s); p.close()
    shape(c, p, '#3A4658', max(2, LW * .6))
    rect(c, -14 * s, -18 * s, 10 * s, -6 * s, '#4A586C', max(2, LW * .5)); rect(c, -8 * s, -26 * s, 4 * s, -18 * s, '#4A586C', max(2, LW * .5))
    rect(c, 24 * s, -15 * s, 30 * s, -7 * s, '#34404E', max(1.5, LW * .4)); line(c, -2 * s, -26 * s, -2 * s, -40 * s, max(2, s), INK)
    rect(c, -30 * s, -13 * s, -20 * s, -9 * s, '#34404E', max(1.5, LW * .3))
    for k in range(4): rect(c, -7 * s + k * 2.6 * s, -24 * s, -5.4 * s + k * 2.6 * s, -21.5 * s, '#FFE9A8', 0)   # bridge windows
    for k in range(6): circ(c, -40 * s + k * 14 * s, -2 * s, .9 * s, '#FFE9A8', 0)                              # portholes
    if lamp: c.drawCircle(-2 * s, -41 * s, 2.2 * s, fp('#FF6A5A', 230, blur=2))


def ic_ship_pass(c, t, o):
    """A destroyer sliding past on the surface at night, bow left: it moves the whole shot (~70 units/s at *1), and is at its
    x,y on the cue word; a white bow wave and a wake line. *1 = 550 units long (close), *0.5 = far."""
    u = float(o.get('since', 0)) + .35
    c.save(); c.translate(-70 * u, 1.5 * math.sin(u * 1.1)); s = 5.0
    _ship_night(c, s)
    for i in range(7):                                       # bow wave and wake along the waterline
        w = (u * .9 + i * .37) % 1.0
        c.drawOval(skia.Rect(-58 * s + i * 17 * s - 30 * w, 3 * s - 5 * (1 - w), -58 * s + i * 17 * s + 60 - 30 * w, 3 * s + 7), fp('#E8F4FF', int(150 * (1 - w))))
    c.drawLine(-60 * s, 4.6 * s, 62 * s + 90, 4.6 * s, ink(3, '#C8DCEC', 150))
    c.restore()


def _keel_pass(c, t, o, d):
    u = float(o.get('since', 0)) + .35; s = 2.2
    c.save(); c.translate(d * 34 * u, 0)
    _destroyer(c, 0, 0, s, d); _keel(c, 0, 2, s, d)
    for i in range(9):                                       # screw wash trailing behind the stern
        w = (u * 1.3 + i * .23) % 1.0
        c.drawCircle(-d * (48 * s + 120 * w + i * 7), 13 * s + 10 * math.sin(i * 2.1 + u * 3) * w, 3 + 7 * w, fp('#E8F6FF', int(170 * (1 - w))))
    c.restore()


def ic_keel_pass(c, t, o):
    """A destroyer seen from under the surface, moving right the whole shot (~34 units/s): its silhouette above the waterline,
    the keel, rudder and screws below, a trail of screw wash. Origin = the waterline (sea62 mode=deep: y 170); at x on the cue word.
    Use with the set option ships=0 (no fixed destroyers)."""
    _keel_pass(c, t, o, 1)


def ic_keel_pass_l(c, t, o):
    """keel_pass moving left."""
    _keel_pass(c, t, o, -1)


def ic_plane_pass(c, t, o):
    """A patrol plane crossing low and fast from the left on the cue word (1.9 s): a dark silhouette with a landing light,
    it passes its x,y 0.55 s after the word and climbs slightly. *1 = a wingspan of ~570 units (close over the tower); the speed scales with *s."""
    u, _ = _u(t, o)
    if u < 0 or u > 2.3: return
    d = 1500 * (u - .9)
    c.save(); c.translate(d, -.06 * d - 20 * math.sin(max(0, u - .9) * 1.4)); c.rotate(-4)
    _plane(c, 0, 0, 2.2, 1)
    c.drawCircle(100, 26, 110, fp('#FFF4D8', 90, blur=40)); c.drawCircle(100, 26, 14, fp('#FFFFFF', 255))
    c.drawCircle(-282, 18, 8, fp('#7CFF9A', 255 if int(u * 6) % 2 else 90)); c.drawCircle(282, 18, 8, fp('#FF5A4A', 255 if int(u * 6) % 2 == 0 else 90))
    c.restore()


def ic_sweat_drop(c, t, o):
    """A drop falling onto paper on the cue word: it falls 260 units in 0.4 s, lands with a small splash and leaves a grey wet
    spot that stays to the cut. Origin = where it lands."""
    u, seed = _u(t, o)
    if u < 0: return
    if u < .4:
        y = -260 * (1 - (u / .4) ** 2); p = skia.Path(); p.moveTo(0, y - 22); p.quadTo(11, y - 2, 0, y + 9); p.quadTo(-11, y - 2, 0, y - 22); p.close()
        c.drawPath(p, fp('#DCEAF4', 235)); c.drawPath(p, ink(2, '#5A6E80', 200)); return
    k = ease_out((u - .4) / .5)
    c.drawOval(skia.Rect(-20 * k - 4, -9 * k - 2, 20 * k + 4, 9 * k + 2), fp('#6E7468', 120))
    c.drawOval(skia.Rect(-20 * k - 4, -9 * k - 2, 20 * k + 4, 9 * k + 2), ink(1.5, '#4A5048', 150))
    if u < .75:
        rnd = random.Random(seed)
        for i in range(5):
            a = -math.pi * (.15 + .7 * rnd.random()); r = 60 * (u - .4) / .35
            c.drawCircle(r * math.cos(a), r * math.sin(a) * .8, 3, fp('#DCEAF4', int(220 * (1 - (u - .4) / .35))))


def _dot_sheet(c, rows):
    """Dima's tally sheet lying on the desk, tipped toward us: cream paper, rows of five pencil dots, a pencil beside it.
    Origin = the middle of its near edge."""
    p = skia.Path(); p.moveTo(-170, 0); p.lineTo(170, 0); p.lineTo(140, -230); p.lineTo(-140, -230); p.close()
    c.drawPath(p, fp((0, 0, 0), 60, blur=8)); shape(c, p, '#EFE6CC', LW * .5)
    line(c, -128, -196, 128, -196, 2, '#9A8E70')
    for r in range(rows):
        y = -150 + r * 62; k = 1 + (y + 230) / 230 * .22
        for i in range(5): c.drawCircle((-104 + i * 52) * k, y, 9 * k, fp('#2A2A2E'))
    c.save(); c.translate(196, -40); c.rotate(-24); rect(c, -6, -120, 6, 0, '#C9A23A', LW * .3); poly(c, [(-6, 0), (6, 0), (0, 18)], '#3A3A3A', LW * .2); c.restore()


def ic_dot_sheet(c, t, o):
    """Dima's sheet with two rows of five dots (the core image of b59), on the desk."""
    _dot_sheet(c, 2)


def ic_dot_sheet1(c, t, o):
    """Dima's sheet with the first row of five dots."""
    _dot_sheet(c, 1)


ICONS.update(dot_sheet=ic_dot_sheet, dot_sheet1=ic_dot_sheet1); GROUND.update(('dot_sheet', 'dot_sheet1'))
_CUE = dict(ship_pass=ic_ship_pass, keel_pass=ic_keel_pass, keel_pass_l=ic_keel_pass_l, plane_pass=ic_plane_pass, sweat_drop=ic_sweat_drop,
            charge_burst=ic_charge_burst, lamp_blink=ic_lamp_blink, glare=ic_glare, tracer=ic_tracer, spray=ic_spray,
            spray_down=ic_spray_down, flare=ic_flare, ping_ring=ic_ping_ring)
ICONS.update(_CUE); GROUND.update(_CUE); LIT_OVER.update(_CUE)
MOVING.update(('ship_pass', 'keel_pass', 'keel_pass_l'))
