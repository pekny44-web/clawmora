"""Behind the Curtain, episode 2 (29. 11. 2026), part 2: what script v4 still needed.

Sets (side-on, floor y 1050, 320 px per metre like curtain_berlin):
  "berlin_front92"  outside the tenement, Berlin 1992: grey stucco ground floor with damp stains, double front door with a
                    fanlight (x 1080), two barred ground-floor windows, gas-style street lamp, wet cobbles with puddles,
                    building corner on the right (x 1640) with a dark side street = "around the corner". Outdoor: weather
                    "rain" draws full-frame rain + splashes. o: time (default dawn = grey morning), seed,
                    dog (seconds after the shot start: a stray dog trots across the pavement, right to left), dog_dur (5 s).
  "school_office"   director's office of an East Berlin school 1985: beige wall, window with net curtain, desk with papers
                    and a desk phone, filing cabinet, coat stand, a framed official portrait (faceless generic bust - never
                    a real likeness). Variant "corridor" = school corridor: closed office door with frosted glass; o.figures
                    = number of grey blurred silhouettes behind the glass (0-2). o: time, variant, seed.
  "village_room"    teacher's rented room in a village 1986-88: low ceiling, faded wallpaper, tiled stove (glow
                    animated), iron bed, small table, deep windowsill with fields outside. o.foil = True puts the smoothed
                    silver foil on the sill (the episode's warm accent). o: time, foil, seed.
Props (icons): silver_foil (o: flat = smoothed sheet, else crumpled wrapper; it glints), knit_scarf (folded grey scarf,
o: col), sealed_twice (envelope with a second, crooked strip of tape over the flap).
Stairwell extra: berlin_stairwell o.scarf_door = True hangs the grey scarf on the right door's handle.
All generic: no real people, no insignia, no readable real names."""
import math
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import look as LK
from . import curtain_sets as CS
from . import curtain_berlin as CB
from .props import ICONS, GROUND
from .sets import SETS

FLOOR = 1050
PXM = 320.0
SCARF = '#8E9090'
FOIL = '#E8E4DA'


# ---------------------------------------------------------------- props
def silver_foil(c, x, y, s=1.0, flat=True, t=0.0):
    """Silver foil from a Western chocolate bar, ~12 x 8 cm. flat = smoothed with a thumbnail (fine creases), else crumpled."""
    c.save(); c.translate(x, y); c.scale(s, s)
    rnd = random.Random(4)
    if flat:
        p = skia.Path(); p.moveTo(-120, -70); p.lineTo(118, -76); p.lineTo(124, 72); p.lineTo(-116, 78); p.close()
        shape(c, p, FOIL, LW * .45, '#6E6A62')
        for _ in range(9):  # creases left after smoothing
            x0 = rnd.uniform(-110, 100); y0 = rnd.uniform(-60, 60)
            c.drawLine(x0, y0, x0 + rnd.uniform(-40, 60), y0 + rnd.uniform(-30, 30), ink(1.6, '#A8A49A', 170))
    else:
        p = skia.Path(); k = 11
        for i in range(k + 1):
            a = i / k * 2 * math.pi; r = 70 * (1 + .22 * math.sin(a * 4 + 1) + .1 * rnd.random())
            px, py = r * 1.4 * math.cos(a), r * math.sin(a)
            p.moveTo(px, py) if i == 0 else p.lineTo(px, py)
        p.close(); shape(c, p, FOIL, LW * .45, '#6E6A62')
        for _ in range(7): c.drawLine(rnd.uniform(-80, 60), rnd.uniform(-50, 40), rnd.uniform(-60, 90), rnd.uniform(-40, 50), ink(2, '#9A968C', 190))
    # the glint: a warm sheen that slowly travels across (the only shiny thing in the episode)
    g = (t * .35) % 1.6 - .3
    c.save(); c.clipPath(p)
    c.drawRect(skia.Rect(-160, -100, 160, 100), sp(linear(-160 + g * 320, -100, -60 + g * 320, 100,
               [hx('#FFF6D8', 0), hx('#FFE8A8', 200), hx('#FFF6D8', 0)])))
    c.restore(); c.restore()


def knit_scarf(c, x, y, s=1.0, col=SCARF):
    """Hand-knitted scarf folded in three, ~0.3 x 0.12 m, with ribbing and fringe."""
    c.save(); c.translate(x, y); c.scale(s, s)
    for j in range(3):
        y0 = -40 + j * 26
        rect(c, -150 + j * 6, y0, 150 - j * 4, y0 + 30, shade(col, 1 - j * .05), LW * .5, r=10)
        for k in range(14): c.drawLine(-140 + k * 21 + j * 6, y0 + 4, -142 + k * 21 + j * 6, y0 + 26, ink(1.8, shade(col, .78)))
    for k in range(6): c.drawLine(150 - 10, 36 + 0, 150 - 10 + k * 3, 60, ink(4, col))
    c.restore()


def scarf_on_handle(c, hx_, hy, col=SCARF):
    """The scarf hung over a door handle: a loop over the lever, two tails hanging down, fringe at the ends."""
    lp = skia.Path(); lp.addRRect(skia.RRect.MakeRectXY(skia.Rect(hx_ - 34, hy - 18, hx_ + 30, hy + 22), 16, 16)); shape(c, lp, col, LW * .55)
    for (dx, ln) in ((-24, 240), (14, 200)):
        p = skia.Path(); p.moveTo(hx_ + dx - 16, hy + 10); p.lineTo(hx_ + dx + 18, hy + 10); p.lineTo(hx_ + dx + 22, hy + ln); p.lineTo(hx_ + dx - 14, hy + ln); p.close()
        shape(c, p, shade(col, .96 if dx < 0 else 1.04), LW * .55)
        for k in range(5): c.drawLine(hx_ + dx - 10, hy + 50 + k * 46, hx_ + dx + 18, hy + 52 + k * 46, ink(1.8, shade(col, .78)))
        for k in range(5): c.drawLine(hx_ + dx - 10 + k * 7, hy + ln, hx_ + dx - 10 + k * 7, hy + ln + 22, ink(3.5, col))


def sealed_twice(c, x, y, s=1.0):
    """Envelope opened and re-sealed: the original flap plus a crooked strip of tape across it (someone with less patience)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    rect(c, -210, -130, 210, 130, '#E6DCC2', LW * .6, r=4)
    poly(c, [(-210, -130), (0, 20), (210, -130)], '#DCD0B2', LW * .5)
    c.save(); c.rotate(-7); rect(c, -190, -40, 190, 6, '#D8CC9A', LW * .35); c.drawRect(skia.Rect(-190, -40, 190, 6), fp('#FFFFFF', 50)); c.restore()
    rect(c, 120, -110, 186, -36, '#B8A28A', LW * .35)  # stamp
    for k in range(3): c.drawLine(-150, 50 + k * 24, 40 - k * 30, 50 + k * 24, ink(3, '#5A5650', 160))
    c.restore()


def ic_silver_foil(c, t, o): silver_foil(c, 0, 0, 2.2, bool(o.get('flat', True)), t)
def ic_knit_scarf(c, t, o): knit_scarf(c, 0, 0, 2.0, o.get('col', SCARF))
def ic_sealed_twice(c, t, o): sealed_twice(c, 0, 0, 1.2)


def _foil_glint(x, y, s, flat):
    def f(c, t): silver_foil(c, x, y, s, flat, t)
    return f


def stray_dog(c, x, y, s=1.0, ph=0.0, d=-1, col='#5E5448'):
    """Side-view stray mutt (~0.55 m at the shoulder) mid-trot; x, y = ground under the middle, d = -1 runs left, ph = gait phase 0..1.
    Two-segment legs (thigh + shin/forearm), deep chest, tucked belly, wedge head with a snout, low tail."""
    c.save(); c.translate(x, y); c.scale(s * (-1 if d < 0 else 1), s)
    dk = shade(col, .74); c.drawOval(skia.Rect(-80, -7, 90, 7), fp((0, 0, 0), 55, blur=6))
    w = 2 * math.pi; bob = 3.5 * math.sin(ph * 2 * w)
    def leg(hx, hy, off, front, far):
        a_ = math.sin((ph + off) * w)  # swing -1..1
        lift = max(0.0, math.cos((ph + off) * w))  # foot up while swinging forward
        up = 46 if front else 52; lo = 56 if front else 50
        th = math.radians(22 * a_ + (8 if not front else 0)); kx = hx + up * math.sin(th); ky = hy + up * math.cos(th)
        bend = math.radians((-1 if front else 1) * (12 + 38 * lift)); ph2 = th + bend
        fx = kx + lo * math.sin(ph2); fy = min(0.0, ky + lo * math.cos(ph2) - hy - 0.0 + hy)
        col_ = dk if far else col; p_ = skia.Path(); p_.moveTo(hx, hy); p_.lineTo(kx, ky); p_.lineTo(fx, fy)
        c.drawPath(p_, ink(19, INK)); c.drawPath(p_, ink(19 - 2 * LW * .45, col_))
        c.drawOval(skia.Rect(fx - 4, fy - 6, fx + 16, fy + 2), fp(col_))
    c.save(); c.translate(0, -bob)
    leg(-52, -104, .5, False, True); leg(56, -100, 0.0, True, True)
    tl = skia.Path(); tl.moveTo(-74, -118); tl.cubicTo(-104, -122, -122, -112 - 8 * math.sin(ph * 2 * w), -134, -96); tl.cubicTo(-118, -104, -100, -108, -76, -104); tl.close(); shape(c, tl, col, LW * .45)
    b_ = skia.Path(); b_.moveTo(-80, -112); b_.cubicTo(-80, -136, -40, -136, 10, -132); b_.cubicTo(50, -134, 76, -132, 82, -112)
    b_.cubicTo(86, -92, 70, -80, 52, -80); b_.cubicTo(20, -84, -10, -96, -40, -92); b_.cubicTo(-66, -88, -82, -96, -80, -112); b_.close(); shape(c, b_, col, LW * .55)
    n_ = skia.Path(); n_.moveTo(54, -128); n_.cubicTo(70, -150, 86, -162, 100, -164); n_.lineTo(112, -140); n_.cubicTo(98, -128, 86, -112, 80, -100); n_.close(); shape(c, n_, col, LW * .5)
    h_ = skia.Path(); h_.moveTo(86, -170); h_.cubicTo(96, -186, 122, -186, 130, -170); h_.lineTo(156, -160); h_.cubicTo(160, -154, 158, -146, 150, -144)
    h_.cubicTo(136, -142, 120, -140, 108, -138); h_.cubicTo(92, -140, 82, -154, 86, -170); h_.close(); shape(c, h_, col, LW * .55)
    c.drawCircle(156, -155, 5, fp(INK)); c.drawCircle(118, -164, 3.6, fp(INK))
    e_ = skia.Path(); e_.moveTo(96, -176); e_.cubicTo(88, -170, 86, -152, 94, -146); e_.cubicTo(100, -156, 104, -166, 106, -176); e_.close(); shape(c, e_, dk, LW * .4)
    c.drawLine(-50, -128, 60, -128, ink(3, '#FFFFFF', 30))  # wet sheen along the back
    leg(-40, -100, 0.0, False, False); leg(66, -98, .5, True, False)
    c.restore(); c.restore()


def _dog_run(t0, dur=5.0, x0=2150, x1=-250, y=FLOOR + 30, s=1.0):
    def f(c, t):
        u = (t - t0) / dur
        if u < 0 or u > 1: return
        x = x0 + (x1 - x0) * u; stray_dog(c, x, y, s, ((t - t0) * 2.4) % 1.0, -1 if x1 < x0 else 1)
    return f


def _star(c, x, y, r, col):
    p = skia.Path()
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * .42
        (p.moveTo if k == 0 else p.lineTo)(x + rr * math.cos(a), y + rr * math.sin(a))
    p.close(); shape(c, p, col, LW * .25)


def _noticeboard(c, x0, y0, x1, y1):
    """29. 11. (user): the school Wandzeitung by the director's office - cork board, red header strip with a SMALL star
    (the only star in the episode), two real period slogans in German with one English line under each, pinned notices.
    Slogans: Lenin's "Lernen, lernen und nochmals lernen" (used in GDR schools, SED documents 1972/1979) and the
    Pioneer greeting "Fuer Frieden und Sozialismus - seid bereit!" (DHM poster 1982)."""
    rect(c, x0 - 14, y0 - 14, x1 + 14, y1 + 14, '#6A5038', LW * .7); rect(c, x0, y0, x1, y1, '#B89A6A', LW * .3)
    rnd = random.Random(3)
    for _ in range(160): c.drawCircle(rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(1, 2.5), fp('#A08458', 160))
    rect(c, x0 + 10, y0 + 10, x1 - 10, y0 + 54, '#A8382E', LW * .3); _star(c, x0 + 36, y0 + 32, 13, '#E8C060')
    label(c, 'WANDZEITUNG', (x0 + x1) / 2 + 14, y0 + 44, 30, '#F2E8D4', align='center', skew=0.0)
    for k, (de, en) in enumerate((('Lernen, lernen und nochmals lernen!', 'Learn, learn and learn again!'),
                                   ('Für Frieden und Sozialismus - seid bereit!', 'For peace and socialism - be ready!'))):
        yy = y0 + 76 + k * 118; rect(c, x0 + 24, yy, x1 - 24, yy + 98, '#F0E8D4', LW * .3)
        label(c, de, (x0 + x1) / 2, yy + 46, fit_size(de, 30, x1 - x0 - 70), '#8A2A22', align='center', skew=0.0)
        label(c, en, (x0 + x1) / 2, yy + 82, fit_size(en, 22, x1 - x0 - 70), '#4A4640', align='center', skew=0.0)
        c.drawCircle(x0 + 34, yy + 10, 5, fp('#C83A2E')); c.drawCircle(x1 - 34, yy + 10, 5, fp('#C83A2E'))
    for k in range(3):  # small pinned notices (unreadable)
        xx = x0 + 40 + k * ((x1 - x0 - 80) / 3); rect(c, xx, y1 - 104, xx + 120, y1 - 22, '#E6DEC8', LW * .25)
        for j in range(3): c.drawLine(xx + 12, y1 - 84 + j * 18, xx + 104 - j * 14, y1 - 84 + j * 18, ink(2, '#6A6458', 150))


def _daisies(c, x, y, s=1.0):
    """a small pot of marguerites (Margeriten) on the table; x, y = bottom of the pot."""
    c.save(); c.translate(x, y); c.scale(s, s)
    for k in range(7):
        a = -1.1 + k * .37; ex, ey = 70 * math.sin(a), -120 - 30 * math.cos(a * 1.5)
        c.drawLine(0, -50, ex, ey, ink(3, '#5A7A4A'))
        for j in range(8): aa = j * math.pi / 4; c.drawOval(skia.Rect(ex + 14 * math.cos(aa) - 7, ey + 14 * math.sin(aa) - 4, ex + 14 * math.cos(aa) + 7, ey + 14 * math.sin(aa) + 4), fp('#F4F0E4'))
        c.drawCircle(ex, ey, 6, fp('#E8B830'))
    poly(c, [(-38, -60), (38, -60), (28, 0), (-28, 0)], '#B8684A', LW * .45); rect(c, -42, -68, 42, -56, '#A85A3E', LW * .35)
    c.restore()


def _carnation_box(c, x0, x1, y):
    """window box (Blumenkasten) with red carnations - the classic GDR window decoration; y = bottom of the box."""
    for k in range(9):
        fx = x0 + 20 + k * (x1 - x0 - 40) / 8; fy = y - 70 - (k % 3) * 14
        c.drawLine(fx, y - 30, fx + (k % 2) * 6 - 3, fy, ink(3, '#5A7A4A'))
        for j in range(5): c.drawCircle(fx + 7 * math.cos(j * 1.25), fy + 6 * math.sin(j * 1.25), 7, fp('#C0392E'))
        c.drawCircle(fx, fy, 5, fp('#E05A48'))
    rect(c, x0, y - 34, x1, y, '#8A6A48', LW * .5)


def _bookshelf(c, x0, y0, x1):
    """wall shelf with a row of books (spines in faded period colours)."""
    rnd = random.Random(11); x = x0 + 10
    while x < x1 - 30:
        w = rnd.uniform(14, 26); h = rnd.uniform(70, 96); col = rnd.choice(['#7A4A3A', '#4A5A6A', '#6A6A4A', '#8A7A5A', '#5A4A5A', '#A08A6A'])
        rect(c, x, y0 - h, x + w, y0, col, LW * .25); c.drawLine(x + 3, y0 - h * .7, x + w - 3, y0 - h * .7, ink(2, '#E8DCC0', 140)); x += w + 2
    rect(c, x0 - 10, y0, x1 + 10, y0 + 16, '#6A5038', LW * .5)
    for bx in (x0 + 20, x1 - 20): poly(c, [(bx - 6, y0 + 16), (bx + 6, y0 + 16), (bx, y0 + 50)], '#4A3828', LW * .25)


# ---------------------------------------------------------------- sets
def _cobbles(c, rnd, y0, y1, wet=True):
    c.drawRect(skia.Rect(-900, y0, W + 900, y1 + 600), fp('#5E605E'))
    row = 0; y = y0 + 6
    while y < y1:
        h = 22 + (y - y0) * .05; off = (row % 2) * 30
        x = -60 + off
        while x < W + 60:
            w = 54 + rnd.uniform(-6, 6); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x, y, x + w, y + h), 8, 8), fp('#727470' if rnd.random() < .5 else '#686A66'))
            x += w + 6
        y += h + 6; row += 1
    if wet:
        for (px, pw) in ((380, 260), (1240, 340), (1780, 180)):
            c.drawOval(skia.Rect(px - pw / 2, y0 + 110, px + pw / 2, y0 + 150), fp('#9AA6B8', 120))
            c.drawLine(px - pw * .3, y0 + 126, px + pw * .2, y0 + 126, ink(2, '#E0E8F2', 120))


def set_berlin_front92(c, o):
    time = CS._t(dict(o, time=o.get('time', 'dawn'))); rnd = random.Random(int(o.get('seed', 12))); lights, bulbs = [], []
    CS._sky(c, time, 200)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    # facade of the tenement (only the ground floor and a bit of the first floor fit in frame)
    rect(c, -900, -600, 1640, FLOOR, '#8E8C84', LW * .8)
    for _ in range(9):  # damp stains and soot streaks
        x = rnd.uniform(-60, 1560); w = rnd.uniform(60, 180)
        c.drawRect(skia.Rect(x, rnd.uniform(-40, 300), x + w, FLOOR - rnd.uniform(0, 160)), fp('#6E6C66', rnd.randint(30, 60), blur=18))
    CB._plaster(c, 0, 120, 1560, 980, rnd, 6, '#A8A49A')
    c.drawRect(skia.Rect(-900, 520, 1640, 548), fp('#7A7870')); c.drawLine(-900, 548, 1640, 548, ink(LW * .5, '#5A5852'))  # cornice
    for k in range(4): c.drawLine(-900, 860 + k * 46, 1640, 860 + k * 46, ink(2, '#7A786E'))  # rusticated plinth
    # first-floor windows (top of frame)
    for wx in (150, 620, 1460):
        rect(c, wx - 90, 120, wx + 90, 420, '#5A6270', LW * .6); c.drawLine(wx, 120, wx, 420, ink(LW * .45)); c.drawLine(wx - 90, 230, wx + 90, 230, ink(LW * .45))
        c.drawRect(skia.Rect(wx - 110, 420, wx + 110, 440), fp('#7A7870'))
    # ground-floor barred windows
    for wx in (260, 1430):
        rect(c, wx - 110, 620, wx + 110, 860, '#4A525E', LW * .6)
        for k in range(1, 6): line(c, wx - 110 + k * 37, 610, wx - 110 + k * 37, 870, 6, '#2E2E2C')
    # double front door with fanlight
    dx0, dx1, dy0 = 900, 1260, FLOOR - 2.6 * PXM
    rect(c, dx0 - 40, dy0 - 150, dx1 + 40, FLOOR, '#7A786E', LW * .8)
    p = skia.Path(); p.moveTo(dx0, dy0); p.quadTo((dx0 + dx1) / 2, dy0 - 140, dx1, dy0); p.close(); shape(c, p, '#6A7484', LW * .5)
    for k in range(1, 5): c.drawLine((dx0 + dx1) / 2, dy0, dx0 + k * (dx1 - dx0) / 5, dy0 - 60, ink(3, INK))
    for (a, b) in ((dx0, (dx0 + dx1) / 2), ((dx0 + dx1) / 2, dx1)):
        rect(c, a, dy0, b, FLOOR, '#5E4A36', LW * .7)
        rect(c, a + 26, dy0 + 30, b - 26, dy0 + 330, '#6A5440', LW * .4); rect(c, a + 26, dy0 + 380, b - 26, FLOOR - 40, '#6A5440', LW * .4)
    line(c, (dx0 + dx1) / 2 - 40, dy0 + 420, (dx0 + dx1) / 2 - 8, dy0 + 420, 8, '#B8A878')
    rect(c, dx1 + 60, dy0 + 250, dx1 + 110, dy0 + 420, '#B8B0A0', LW * .35)  # bell panel
    for k in range(5): circ(c, dx1 + 85, dy0 + 275 + k * 30, 6, '#3A3A36', LW * .2)
    rect(c, dx0 - 40, FLOOR - 24, dx1 + 40, FLOOR + 8, '#8A887E', LW * .5)  # step
    # corner and side street
    c.drawRect(skia.Rect(1640, -600, W + 900, FLOOR), fp('#3E424A'))
    rect(c, 1640, -600, 1690, FLOOR, '#7A786E', LW * .7)
    for k in range(4): rect(c, 1760 + k * 70, 300 + k * 30, 1800 + k * 70, 420 + k * 30, '#2A2E36', LW * .3)
    # street lamp
    line(c, 520, 200, 520, FLOOR + 40, 14, INK); line(c, 520, 200, 520, FLOOR + 40, 8, '#3A3E3A')
    poly(c, [(480, 150), (560, 150), (548, 206), (492, 206)], '#4A4E48', LW * .5)
    lit = time in ('night', 'dusk', 'dawn')
    c.drawRect(skia.Rect(494, 160, 546, 200), fp('#FFE6A8' if lit else '#C8CCC4'))
    if lit: bulbs.append((520, 180, 120, '#FFE6A8', 90)); lights.append(('pool', 520, FLOOR, 520, .55))
    # pavement + cobbles
    c.drawRect(skia.Rect(-900, FLOOR - 4, W + 900, FLOOR + 80), fp('#8A8882')); line(c, -900, FLOOR + 80, W + 900, FLOOR + 80, LW * .6)
    for k in range(9): c.drawLine(-40 + k * 240, FLOOR, -40 + k * 240, FLOOR + 80, ink(2, '#6E6C66'))
    _cobbles(c, rnd, FLOOR + 84, H)
    amb = '#A4ACB8' if time != 'night' else CS.AMB['night']
    anim = [_dog_run(float(o.get('shot_t0', 0.0)) + float(o['dog']), float(o.get('dog_dur', 5.0)))] if o.get('dog') is not None else []
    return dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, outdoor=True, windows=[], anim=anim,
                spots=[(300, FLOOR), (1080, FLOOR), (1500, FLOOR)], doors=[(dx0, dy0, dx1, FLOOR)], exit_x=1700)


def _portrait(c, x, y):
    """Framed official portrait, deliberately generic: a dark suit and a pale blank face - a presence, never a person."""
    rect(c, x - 140, y - 180, x + 140, y + 180, '#8A6A3A', LW * .8); rect(c, x - 116, y - 156, x + 116, y + 156, '#C8C2B0', LW * .4)
    c.save(); c.clipRect(skia.Rect(x - 116, y - 156, x + 116, y + 156))
    b = skia.Path(); b.moveTo(x - 120, y + 160); b.quadTo(x - 100, y + 30, x, y + 26); b.quadTo(x + 100, y + 30, x + 120, y + 160); b.close(); shape(c, b, '#3A3E44', LW * .4)
    poly(c, [(x - 22, y + 30), (x + 22, y + 30), (x, y + 96)], '#E8E4DA', LW * .3)
    oval(c, x - 52, y - 100, x + 52, y + 30, '#D8CCB8', LW * .4)
    hr = skia.Path(); hr.moveTo(x - 54, y - 50); hr.quadTo(x - 58, y - 112, x - 4, y - 108); hr.quadTo(x + 50, y - 106, x + 54, y - 52); hr.quadTo(x + 30, y - 86, x - 10, y - 84); hr.quadTo(x - 40, y - 82, x - 54, y - 50); hr.close()
    c.drawPath(hr, fp('#8A8478'))  # grey side-parted hair
    c.restore()


def set_school_office(c, o):
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 14))); lights, bulbs = [], []
    if o.get('variant') == 'corridor':
        c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#D4CCB2'))
        c.drawRect(skia.Rect(-900, 560, W + 900, FLOOR), fp('#8A9478')); c.drawLine(-900, 560, W + 900, 560, ink(LW * .6, '#5A6450'))
        CB._plaster(c, 0, 80, W, 520, rnd, 4)
        dx0, dx1, dy0 = 820, 820 + .95 * PXM, FLOOR - 2.1 * PXM
        rect(c, dx0 - 24, dy0 - 24, dx1 + 24, FLOOR, '#6A5A44', LW * .8); rect(c, dx0, dy0, dx1, FLOOR, '#8A7458', LW * .7)
        gx0, gy0, gx1, gy1 = dx0 + 34, dy0 + 40, dx1 - 34, dy0 + 330
        rect(c, gx0, gy0, gx1, gy1, '#E2E2D8', LW * .5)
        n = int(o.get('figures', 2))
        for k in range(n):  # grey jackets behind frosted glass: soft blurred shapes, no faces
            fx = gx0 + (gx1 - gx0) * (.32 + .38 * k)
            c.drawOval(skia.Rect(fx - 34, gy0 + 60, fx + 34, gy0 + 140), fp('#7A7C7C', 150, blur=10))
            c.drawRect(skia.Rect(fx - 70, gy0 + 140, fx + 70, gy1), fp('#6A6E70', 150, blur=12))
        c.drawRect(skia.Rect(gx0, gy0, gx1, gy1), fp('#FFFFFF', 40))
        line(c, dx1 - 50, dy0 + 380, dx1 - 14, dy0 + 380, 9, '#B8A878')
        rect(c, dx0 + 60, dy0 - 80, dx1 - 60, dy0 - 40, '#E8E0C4', LW * .35)  # door sign (unreadable)
        c.drawRect(skia.Rect(dx0 + 80, dy0 - 66, dx1 - 80, dy0 - 54), fp('#5A5650'))
        _noticeboard(c, 160, 230, 700, 600)
        rect(c, 1300, 760, 1700, 800, '#7A6A52', LW * .5)  # bench
        for bx in (1330, 1670): rect(c, bx - 10, 800, bx + 10, FLOOR, '#5A4A38', LW * .3)
        doors = [(dx0, dy0, dx1, FLOOR)]; wins = []
    else:
        c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#D2C8AE'))
        c.drawRect(skia.Rect(-900, 640, W + 900, FLOOR), fp('#9A8C70')); c.drawLine(-900, 640, W + 900, 640, ink(LW * .6, '#6A5E48'))
        CB._plaster(c, 0, 60, W, 600, rnd, 3)
        wx0, wy0, wx1, wy1 = 160, 160, 560, 640
        c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1)
        CS.tenement(c, wx0 - 200, wx1 + 200, wy1 + 380, .7, CS.FACADES[1], time, 41, floors=3)
        c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), fp('#F4F0E4', 110)); c.restore()  # net curtain
        c.drawRect(skia.Rect(wx0 - 16, wy0 - 16, wx1 + 16, wy1 + 16), ink(LW * .7)); line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 8)
        _portrait(c, 1040, 330)
        rect(c, 1560, 380, 1820, FLOOR, '#8C8E86', LW * .7)  # filing cabinet
        for k in range(4): rect(c, 1580, 410 + k * 160, 1800, 550 + k * 160, '#9A9C94', LW * .35); line(c, 1660, 470 + k * 160, 1720, 470 + k * 160, 8, '#5A5C56')
        # desk (0.75 m high), papers, desk phone
        dy = FLOOR - .75 * PXM
        rect(c, 700, dy, 1380, dy + 34, '#7A5E40', LW * .7); rect(c, 720, dy + 34, 1000, FLOOR, '#6A5038', LW * .6)
        rect(c, 1340, dy + 34, 1366, FLOOR, '#5A4430', LW * .4)
        for k in range(3): c.save(); c.rotate(rnd.uniform(-3, 3)); rect(c, 820 + k * 40, dy - 10 - k * 6, 1000 + k * 40, dy - 4 - k * 6, '#ECE6D4', LW * .3); c.restore()
        poly(c, [(1150, dy), (1300, dy), (1284, dy - 60), (1166, dy - 60)], '#2E2E2C', LW * .5)  # desk phone: body, dial, handset on the cradle
        circ(c, 1225, dy - 30, 22, '#D8D2C0', LW * .3); circ(c, 1225, dy - 30, 7, '#2E2E2C', LW * .2)
        hs = skia.Path(); hs.moveTo(1140, dy - 74); hs.quadTo(1225, dy - 96, 1310, dy - 74); hs.lineTo(1306, dy - 62); hs.quadTo(1225, dy - 78, 1144, dy - 62); hs.close(); shape(c, hs, '#2E2E2C', LW * .4)
        for ex in (1140, 1310): oval(c, ex - 20, dy - 84, ex + 20, dy - 58, '#2E2E2C', LW * .4)
        doors = []; wins = [(wx0, wy0, wx1, wy1)]
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#8A7A60')); line(c, -900, FLOOR, W + 900, FLOOR, LW)
    for k in range(12): c.drawLine(-100 + k * 180, FLOOR, -160 + k * 180, H, ink(2, '#7A6A52'))  # parquet
    return dict(floor=FLOOR, ambient=CS.AMB[time] if time != 'day' else '#ECE6DA', lights=lights, bulbs=bulbs, windows=wins,
                spots=[(500, FLOOR), (1040, FLOOR), (1450, FLOOR)], doors=doors, motes='#FFF1C8' if time == 'day' else None)


def set_village_room(c, o):
    time = CS._t(dict(o, time=o.get('time', 'dusk'))); rnd = random.Random(int(o.get('seed', 17))); lights, bulbs, anim = [], [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#BDB294'))
    for k in range(-2, 26):  # faded wallpaper stripes with a small motif
        x = k * 90; c.drawRect(skia.Rect(x, -600, x + 40, FLOOR), fp('#B2A688', 150))
        for j in range(8): c.drawCircle(x + 64, 40 + j * 130, 6, fp('#A0946E', 160))
    c.drawRect(skia.Rect(-900, -600, W + 900, 40), fp('#8A8068'))  # low ceiling beam
    CB._plaster(c, 0, 100, W, 900, rnd, 3, '#C8BEA2')
    # small deep window with fields
    wx0, wy0, wx1, wy1 = 1180, 260, 1520, 600
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1)
    c.drawRect(skia.Rect(wx0, wy0 + 200, wx1, wy1), fp('#C8C4B4' if time != 'night' else '#4A5068'))
    for k in range(5): c.drawLine(wx0, wy0 + 220 + k * 28, wx1, wy0 + 210 + k * 30, ink(2, '#8A8E7E', 120))
    rect(c, wx0 + 210, wy0 + 150, wx0 + 236, wy0 + 205, '#6A6458', LW * .3)  # far chimney
    c.restore()
    rect(c, wx0 - 30, wy0 - 30, wx1 + 30, wy0, '#C8BEA2', LW * .5); rect(c, wx0 - 30, wy0, wx0, wy1, '#C8BEA2', LW * .5); rect(c, wx1, wy0, wx1 + 30, wy1, '#C8BEA2', LW * .5)
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), ink(LW * .6)); line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 8); line(c, wx0, wy0 + 150, wx1, wy0 + 150, 8)
    rect(c, wx0 - 60, wy1, wx1 + 60, wy1 + 40, '#D2C8AE', LW * .6)  # deep sill
    _carnation_box(c, wx1 - 170, wx1 + 40, wy1 + 4)  # 29. 11. (user): carnations in the window box
    if o.get('foil'): anim.append(_foil_glint(wx0 + 90, wy1 + 6, .17, True))
    _bookshelf(c, 470, 470, 800)  # 29. 11. (user): a shelf of books
    # tiled stove left, iron bed right, small table
    CB.kachelofen(c, 300, FLOOR, PXM / 400.0, 0)
    anim.append(CB._stove_flicker(300, FLOOR - 140 * PXM / 400.0, .7))
    by = FLOOR - .5 * PXM
    rect(c, 1600, by, 2000, by + 40, '#D8D0BC', LW * .5)
    for bx in (1606, 1990): line(c, bx, FLOOR - 1.0 * PXM, bx, FLOOR, 10, '#3A3E3A')
    for k in range(5): line(c, 1606 + k * 4, FLOOR - 1.0 * PXM + 10, 1606 + k * 4, by, 3, '#3A3E3A')
    rect(c, 1600, by - 10, 1760, by + 6, '#ECE6D4', LW * .4, r=8)  # pillow
    ty = FLOOR - .72 * PXM
    rect(c, 640, ty, 980, ty + 28, '#7A6046', LW * .6)
    for tx in (660, 960): rect(c, tx - 9, ty + 28, tx + 9, FLOOR, '#6A5038', LW * .4)
    _daisies(c, 900, ty, .7)  # 29. 11. (user): marguerites in a pot on the table
    line(c, 810, -600, 810, 120, 3, INK); circ(c, 810, 150, 20, '#FFF0C0' if time in ('night', 'dusk') else '#D8D4C8', LW * .4)
    if time in ('night', 'dusk'): bulbs.append((810, 150, 130, '#FFE6A8', 100)); lights.append(('pool', 810, FLOOR, 560, .7))
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#7E6E56')); line(c, -900, FLOOR, W + 900, FLOOR, LW)
    for k in range(10): c.drawLine(-100 + k * 220, FLOOR + 4, -100 + k * 220, H, ink(2.5, '#6A5C48'))  # floor boards
    return dict(floor=FLOOR, ambient=CS.AMB[time] if time != 'day' else '#E8E2D6', lights=lights, bulbs=bulbs, anim=anim,
                windows=[(wx0, wy0, wx1, wy1)], spots=[(560, FLOOR), (1080, FLOOR), (1400, FLOOR)], doors=[])


def _stairwell_plus(f):
    def g(c, o):
        info = f(c, o)
        if o.get('scarf_door') and o.get('variant') != 'hall':
            x1 = 1500 + .45 * PXM; hy = FLOOR - 2.05 * PXM + 2.05 * PXM * .5 + 8
            scarf_on_handle(c, x1 - 40, hy, o.get('scarf_col', SCARF))
        return info
    g.__name__ = getattr(f, '__name__', 'berlin_stairwell'); return g


ICONS.update(silver_foil=ic_silver_foil, knit_scarf=ic_knit_scarf, sealed_twice=ic_sealed_twice)
SETS['berlin_stairwell'] = _stairwell_plus(SETS['berlin_stairwell'])
SETS.update(berlin_front92=LK._with_extras('berlin_front92', set_berlin_front92),
            school_office=LK._with_extras('school_office', set_school_office),
            village_room=LK._with_extras('village_room', set_village_room))
LK.FLOORS.update(berlin_front92=FLOOR, school_office=FLOOR, village_room=FLOOR)
try:
    from . import persp as _P
    _P.PERSP.update(berlin_front92=lambda sp: (538.0, 1.6), school_office=lambda sp: (538.0, 1.6), village_room=lambda sp: (538.0, 1.6))
except Exception:
    pass
