"""10. 12. 2026 (Tunnel 57, his note 13:56: "jednu zeď si nakresli ... s ostnatým drátem, už nepřekonatelnou"; weapons
"obrázky zbraní, i strážím je dát").

Set (side-on, floor y 1050, 320 px per metre like curtain_berlin):
  "wall61"  the Berlin Wall of 1961-64 seen from the East side: a wall of grey hollow concrete blocks ~2.2 m high on the
            line of the old wire, Y-brackets with barbed wire on top, rooftops of West Berlin behind, a floodlight post,
            sand strip and cobbles in front. o: time (default dusk), seed,
            build (seconds after the shot start): the old wire fence on concrete posts stands alone, then the block
            courses rise bottom-up over build_dur (2.4 s) and the barbed wire appears on top - "the wire becomes a wall".
            Without build the wall is complete from the first frame.
Props (icons, generic - no maker marks, no insignia):
  "rifle"   a generic military assault rifle, side-on, muzzle right (o: s, col for the wood)
  "pistol"  a small generic semi-automatic pistol, side-on, muzzle right
Held: "holding": "rifle" = carried upright in the near hand, butt down (CARRY in curtain_berlin).
Nothing existing changes: new names only (no RM_*_OLD switch needed)."""
import math
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import look as LK
from . import curtain_sets as CS
from . import curtain_berlin as CB
from .props import ICONS
from .sets import SETS

FLOOR = 1050
PXM = 320.0
WALL_TOP = FLOOR - 40 - 2.2 * PXM      # ~306 (first-generation block wall ~2 m + capping)
BASE = FLOOR - 40                       # wall foot (a sand strip lies in front of it)
COURSE = .25 * PXM                      # block course height
BLOCK = .5 * PXM


def _wire_fence(c, a=255):
    """The first wire of August 1961: concrete posts with slack barbed-wire strands."""
    for x in range(-200, 2200, 360):
        rect(c, x - 14, BASE - 1.9 * PXM, x + 14, BASE, '#9C9A92', LW * .5)
    for k in range(6):
        y = BASE - 40 - k * 100
        p = skia.Path(); p.moveTo(-220, y)
        for x in range(-200, 2200, 360): p.quadTo(x - 180, y + 14, x, y)
        c.drawPath(p, ink(3, '#3A3A38', a)); _barbs(c, -200, 2200, y, a)


def _barbs(c, x0, x1, y, a=255, step=46):
    for x in range(int(x0), int(x1), step):
        c.drawLine(x - 7, y - 7, x + 7, y + 7, ink(2.4, '#2E2E2C', a)); c.drawLine(x - 7, y + 7, x + 7, y - 7, ink(2.4, '#2E2E2C', a))


def _courses(c, n_shown, rnd_seed, drop=0.0):
    """Hollow-block courses from the foot up; n_shown may be fractional (the top course slides into place)."""
    rnd = random.Random(rnd_seed); n = int(math.ceil((BASE - WALL_TOP) / COURSE))
    for k in range(n):
        if k >= n_shown: break
        part = min(1.0, n_shown - k); y1 = BASE - k * COURSE; y0 = y1 - COURSE; dy = (1 - part) * -60
        off = (BLOCK / 2) * (k % 2)
        c.drawRect(skia.Rect(-260, y0 + dy, W + 260, y1 + dy), fp('#8A8880', int(255 * part)))  # mortar behind the blocks
        x = -260 - off
        while x < W + 260:
            g = rnd.choice(('#B4B2AA', '#ACAAA2', '#BAB8B0', '#A6A49C'))
            rr = skia.Rect(x + 3, y0 + 3 + dy, x + BLOCK - 3, y1 - 3 + dy)
            c.drawRect(rr, fp(g, int(255 * part))); c.drawRect(rr, ink(LW * .35, '#6E6C66', int(255 * part)))
            for h in (.3, .7):  # the hollow cores show as faint darker panels on the face
                c.drawRect(skia.Rect(x + BLOCK * h - 22, y0 + 18 + dy, x + BLOCK * h + 22, y1 - 18 + dy), fp('#8E8C84', int(60 * part)))
            x += BLOCK
    if n_shown > 0:  # mortar shadow at the foot
        c.drawRect(skia.Rect(-260, BASE - 6, W + 260, BASE + 4), fp('#5E5C56', 160))


def _crown(c, a=255):
    """Y-brackets on top of the wall with five barbed strands - the wall cannot be climbed."""
    top = WALL_TOP
    rect(c, -260, top - 16, W + 260, top + 6, '#9A988F', LW * .5)  # capping
    for x in range(-120, 2100, 330):
        c.drawLine(x, top - 12, x, top - 60, ink(9, '#4A4A46', a))
        c.drawLine(x, top - 60, x - 70, top - 150, ink(8, '#4A4A46', a)); c.drawLine(x, top - 60, x + 70, top - 150, ink(8, '#4A4A46', a))
    for k, (dx, dy) in enumerate(((-70, -150), (-40, -110), (0, -66), (40, -110), (70, -150))):
        y = top + dy; p = skia.Path(); p.moveTo(-260, y)
        for x in range(-120, 2200, 330): p.quadTo(x + dx - 165, y + 10, x + dx, y)
        c.drawPath(p, ink(3, '#2E2E2C', a)); _barbs(c, -240, W + 240, y, a, 38)


def _west_roofs(c, time, rnd):
    """West Berlin beyond: tenement rooftops, chimneys, a church spire - seen only above the wall."""
    far = '#8C93A0' if time != 'night' else '#2A3044'
    for x0, w, h in ((-200, 520, 360), (300, 420, 300), (700, 560, 400), (1240, 380, 330), (1600, 520, 380)):
        y0 = BASE - 2.6 * PXM - h + 340
        rect(c, x0, y0, x0 + w, WALL_TOP + 40, far, LW * .4)
        for k in range(int(w // 90)):
            wx = x0 + 30 + k * 90; lit = time in ('dusk', 'night') and rnd.random() < .45
            c.drawRect(skia.Rect(wx, y0 + 40, wx + 40, y0 + 92), fp('#F2D58A' if lit else shade(far, .8)))
        c.drawRect(skia.Rect(x0 + w * .7, y0 - 50, x0 + w * .7 + 30, y0), fp(shade(far, .85)))  # chimney
    p = skia.Path(); p.moveTo(1150, -20); p.lineTo(1185, 150); p.lineTo(1115, 150); p.close(); shape(c, p, shade(far, .9), LW * .4)  # spire
    rect(c, 1112, 150, 1188, WALL_TOP + 40, shade(far, .9), LW * .4)


def set_wall61(c, o):
    time = CS._t(dict(o, time=o.get('time', 'dusk'))); rnd = random.Random(int(o.get('seed', 61))); lights, bulbs = [], []
    CS._sky(c, time, 700)
    _west_roofs(c, time, rnd)
    MP_.far_end(c)
    # sand strip + cobbles
    c.drawRect(skia.Rect(-900, BASE, W + 900, FLOOR + 20), fp('#C9B98E')); c.drawLine(-900, FLOOR + 20, W + 900, FLOOR + 20, ink(LW * .5, '#8E7E5A'))
    for _ in range(40):
        x = rnd.uniform(-100, W + 100); c.drawLine(x, BASE + rnd.uniform(6, 50), x + rnd.uniform(20, 60), BASE + rnd.uniform(6, 50), ink(2, '#B0A07A'))
    from .curtain_berlin2 import _cobbles
    c.drawRect(skia.Rect(-900, FLOOR + 20, W + 900, H + 400), fp('#7E7C76')); _cobbles(c, rnd, FLOOR + 24, H, wet=time in ('night', 'dusk'))
    # floodlight post (East side)
    lx = 1760; rect(c, lx - 12, 260, lx + 12, FLOOR + 10, '#5A5E62', LW * .5)
    poly(c, [(lx - 50, 230), (lx + 10, 230), (lx + 26, 280), (lx - 66, 280)], '#4A4E52', LW * .5)
    lit = time in ('night', 'dusk', 'dawn')
    c.drawRect(skia.Rect(lx - 56, 276, lx + 16, 290), fp('#FFF2C0' if lit else '#C8CCC4'))
    if lit: bulbs.append((lx - 20, 284, 160, '#FFF2C0', 110)); lights.append(('pool', lx - 300, FLOOR, 900, .6))
    b = o.get('build')
    anim = []
    if b is None:
        _courses(c, 99, 7); _crown(c)
    else:
        t0 = float(o.get('shot_t0', 0.0)) + float(b); dur = float(o.get('build_dur', 2.4))
        n = int(math.ceil((BASE - WALL_TOP) / COURSE))

        def build(cc, t, t0=t0, dur=dur, n=n):
            u = max(0.0, min(1.0, (t - t0) / dur))
            _wire_fence(cc, int(255 * (1 - min(1.0, u * 1.6))))
            if u > 0: _courses(cc, u * n, 7)
            if u >= 1: _crown(cc, int(255 * min(1.0, (t - t0 - dur) / .5)))
        anim.append(build)
    amb = CS.AMB['night'] if time == 'night' else ('#B8A8C4' if time == 'dusk' else '#E8E6E0')
    return dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, outdoor=True, windows=[], anim=anim,
                spots=[(500, FLOOR), (960, FLOOR), (1400, FLOOR)], doors=[], exit_x=2100)


# ---------------------------------------------------------------- weapons (generic, no marks)
def rifle(c, x=0.0, y=0.0, s=1.0, col='#8A5A34', shadow=False, upright=False):
    """Generic assault rifle ~0.88 m, side-on, muzzle to the right; origin = butt end at (x, y) (centre line).
    upright=True: butt at (x, y), muzzle up (carried in the hand)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    if upright: c.rotate(-90)
    steel = '#3E4044'; dk = '#24262A'
    p = skia.Path(); p.moveTo(0, -22); p.lineTo(78, -16); p.lineTo(84, 10); p.lineTo(70, 30); p.lineTo(0, 34); p.close(); shape(c, p, col, LW * .45)  # stock
    rect(c, 80, -20, 190, 8, steel, LW * .45)                    # receiver
    p = skia.Path(); p.moveTo(118, 6); p.lineTo(142, 6); p.lineTo(136, 52); p.lineTo(116, 52); p.close(); shape(c, p, col, LW * .4)  # grip
    p = skia.Path(); p.moveTo(150, 6); p.lineTo(176, 6); p.quadTo(186, 50, 172, 86); p.lineTo(150, 82); p.quadTo(162, 46, 150, 6); p.close(); shape(c, p, dk, LW * .4)  # curved magazine
    rect(c, 190, -16, 250, 6, col, LW * .4, r=4)                # handguard
    rect(c, 250, -10, 325, -2, steel, LW * .35)                  # barrel
    rect(c, 196, -24, 262, -16, steel, LW * .3)                  # gas tube
    c.drawLine(316, -10, 316, -22, ink(4, dk)); c.drawLine(214, -20, 214, -30, ink(4, dk))  # sights
    c.drawLine(122, 6, 134, 22, ink(3, dk))                      # trigger guard hint
    c.restore()


def pistol(c, x=0.0, y=0.0, s=1.0):
    """Generic small semi-automatic pistol ~0.16 m, muzzle to the right; origin = middle of the grip base."""
    c.save(); c.translate(x, y); c.scale(s, s)
    steel = '#3A3C40'
    rect(c, -40, -96, 96, -62, steel, LW * .45, r=5)            # slide
    p = skia.Path(); p.moveTo(-36, -64); p.lineTo(6, -64); p.lineTo(-4, 0); p.lineTo(-44, 0); p.close(); shape(c, p, '#5A4636', LW * .45)  # grip
    p = skia.Path(); p.moveTo(6, -62); p.quadTo(34, -60, 30, -36); p.quadTo(14, -34, 6, -44); c.drawPath(p, ink(LW * .4))  # trigger guard
    for k in range(4): c.drawLine(-30 + k * 8, -54, -38 + k * 8, -10, ink(2, '#3E3026'))  # grip lines
    c.drawLine(88, -98, 88, -104, ink(3, steel))
    c.restore()


def ic_rifle(c, t, o): rifle(c, -162 * o.get('k', 1.0), 0, o.get('k', 1.0), o.get('col', '#8A5A34'))
def ic_pistol(c, t, o): pistol(c, -20, 48, 1.0)


def _carry_rifle(c, x, y, s=1.0, shadow=False):
    """CARRY hook (curtain_berlin.CARRY): drawn from its 'ground point' (x, y) = the butt; upright, muzzle up."""
    rifle(c, x, y, s, upright=True)


ICONS.update(rifle=ic_rifle, pistol=ic_pistol)
CB.CARRY.update(rifle=(_carry_rifle, 1.0, 150.0, 2.0))
SETS['wall61'] = LK._with_extras('wall61', set_wall61)
LK.FLOORS.update(wall61=FLOOR)
