"""Behind the Curtain ep. 3 (30. 11. 2026, "The Paper Tractor"): the May Day float. Drawn after the user's Flow references
(zip ref3: 054/055 real tractor side, 016/017 rear 3/4, 092/093 trailer, 012/047/048 float, 052/053 peeling corner,
064/065 leaning with poles, 035/036/067 collapsed). Our own designs - no real model copied, no badge, no number plate.

Prop "paper_parade" (ground prop, origin = road under the middle of the trailer, front = +x, real scale 400 units per metre,
same "s" as a character next to it; "pop": false):
  {"icon": "paper_parade", "x": 960, "y": 1040, "pop": false, "drive": {"from": -2400, "to": 0, "dur": 6},
   "state": "ok" | "corner" | "lean" | "slump", ...}
  o: state      ok      - the glossy cardboard tractor standing on the trailer
                corner  - a panel at the front-bottom corner of the bonnet peels open (peel 0..1, or animated with peel_dur)
                lean    - the whole cardboard model tilts about one wheel line (lean = degrees, + = toward the front/+x; animated
                          from 0 with a damped wobble over lean_dur, back to 0 again from recover_at if given)
                slump   - the model folds down onto the deck over slump_dur seconds (cab falls back, bonnet sags, wheels lie flat)
     tractor (True) - draw the real tractor pulling the trailer; driver (cast id, head + shoulders on the seat)
     poles  - list of x (units along the rig, e.g. [-500, 0, 450]): wooden steadying poles from the street up to the model;
              grip(o, i) gives the hand point of pole i for the characters (shared grip, see references/adult-rig.md)
     view   "side" (default) | "rear" | "front";  tape (True) - beige tape strips over the seams; numbers (True) - "1975" painted
     colour: card (accent, glossy orange-red), dusty real tractor, olive-grey trailer.
"""
import math
import skia
from .kit import *
from . import curtain_props as CP
from .props import ICONS, GROUND

CP.VEH_K['paper_parade'] = 1.0  # 400 units per metre = character scale

CARD = '#D2552E'      # glossy painted cardboard (the episode accent)
CARD_DK = '#9E3A22'
CARD_RAW = '#C9AE84'  # raw cardboard where it tears or folds
TAPE = '#E4D6B0'
TRAC = '#B4532F'      # real tractor: faded, dusty orange-red
TRAC_DK = '#7E3B24'
TRAILER = '#6E6A55'
DECK = '#8A7656'
TYRE = '#262522'

DECK_Y = -360.0       # deck top 0.9 m above the road
DECK_X = 920.0        # half deck length (4.6 m)


def mix(a, b, k):
    ra, rb = rgb(a), rgb(b); return '#%02x%02x%02x' % tuple(int(ra[i] + (rb[i] - ra[i]) * k) for i in range(3))


def _since(o): return max(0.0, float(o.get('since', 0.0)))


def _wheel(c, x, y, r, dist, tread=True, hub='#B8B2A0'):
    circ(c, x, y, r, TYRE, LW * .7)
    if tread:  # chunky lugs on a farm tyre, rotating with the distance
        a0 = dist / max(r, 1)
        for k in range(14):
            a = a0 + k * 2 * math.pi / 14
            c.drawLine(x + r * .82 * math.cos(a), y + r * .82 * math.sin(a), x + r * .98 * math.cos(a + .12), y + r * .98 * math.sin(a + .12), ink(max(3, r * .07), '#3A3834'))
    circ(c, x, y, r * .56, hub, LW * .5); circ(c, x, y, r * .2, shade(hub, .7), LW * .35)
    a0 = dist / max(r, 1)
    for k in range(6):
        a = a0 + k * math.pi / 3
        circ(c, x + r * .38 * math.cos(a), y + r * .38 * math.sin(a), r * .045, shade(hub, .6), 0)


# ---------------------------------------------------------------- real tractor (side) ---------------------------------
def _driver_look(cid):
    from . import render as R_
    from . import kit as KT_
    lk_ = ((R_._G.get('cast') or {}).get(cid) or {}) if isinstance(cid, str) else cid
    if not isinstance(lk_, dict): lk_ = getattr(lk_, 'look', None) or {}
    return KT_.make_look(lk_) if lk_ else None


# seat and steering geometry (computed from the seated drawing: 'table' arms put the hand 159 forward, 114 above the seat)
SEAT_DX, SEAT_Y, SEAT_DROP = -90.0, -555.0, 255.0   # seat top 1.39 m, footplate 0.75 m (seat - drop)
WHEEL_R = 86.0                                      # steering wheel 0.43 m across
COL_U = (0.57, 0.82)                                # steering column: from the wheel hub down and forward to the dash


def _steer_geo(rx):
    hx, hy = rx + SEAT_DX + 159, SEAT_Y - 114          # the near hand on the rim (back of the wheel)
    px, py = COL_U[1], -COL_U[0]                       # wheel plane (perpendicular to the column), front rim higher
    cx, cy = hx + px * WHEEL_R * .82, hy + py * WHEEL_R * .82
    return (hx, hy), (cx, cy), (cx + COL_U[0] * 140, cy + COL_U[1] * 140)  # the column ends in the dash top (user 30. 11.: only down to the body)


def _real_tractor(c, t, o, dist, moving):
    """Small two-cylinder farm tractor, open seat, no cab (refs 054/055, 000/001). Rear axle x 1520, front axle x 2280.
    30. 11. (user: 'looks like a man on a toy'): low rounded bonnet with the engine showing below it, a raked steering
    column with a tilted wheel, a pan seat on a spring stem just above the fender, and a real seated driver (cast id)
    whose hands hold the rim and whose legs go down behind the fender to the footplate."""
    rx, fx = 1520.0, 2280.0; rr, fr = 260.0, 150.0
    hand, hub, dash = _steer_geo(rx)
    # drawbar + hitch
    line(c, DECK_X - 20, -230, rx - 230, -300, 26, INK); line(c, DECK_X - 20, -230, rx - 230, -300, 16, '#4A4A40')
    # chassis / gearbox between the axles (grey cast iron, under everything)
    rect(c, rx - 40, -400, fx + 60, -250, '#5A5650', LW * .6, r=14)
    for k in range(4): line(c, rx + 120 + k * 90, -390, rx + 120 + k * 90, -262, 4, '#3E3A36')  # ribs on the gearbox
    # engine block under the bonnet: cylinders, manifold, a little filter
    rect(c, rx + 330, -430, fx - 10, -300, '#6A665E', LW * .5, r=10)
    for k in range(2): rect(c, rx + 380 + k * 150, -420, rx + 480 + k * 150, -320, '#57534C', LW * .35, r=8)
    line(c, rx + 360, -405, fx - 40, -405, 8, '#3A3632')
    # front axle beam + support
    rect(c, fx - 60, -320, fx + 70, -255, '#3A3834', LW * .45, r=8)
    # bonnet: long, low and rounded at the grille; slightly higher at the dash
    hood = skia.Path(); hood.moveTo(rx + 270, -425); hood.lineTo(rx + 270, -545); hood.quadTo(rx + 280, -560, rx + 320, -560)
    hood.lineTo(fx + 100, -550); hood.cubicTo(fx + 175, -548, fx + 202, -515, fx + 204, -462); hood.lineTo(fx + 206, -372)
    hood.quadTo(fx + 204, -338, fx + 168, -336); hood.lineTo(fx + 120, -336); hood.cubicTo(fx + 70, -338, fx + 50, -420, fx - 10, -425); hood.close()
    shape(c, hood, TRAC, LW * .8)
    c.save(); c.clipPath(hood, doAntiAlias=True)
    c.drawRect(skia.Rect(rx + 260, -565, fx + 220, -530), fp(shade(TRAC, 1.18), 150))   # light along the top
    c.drawRect(skia.Rect(rx + 260, -455, fx + 220, -330), fp(TRAC_DK, 80))             # shade under the curve
    for k in range(6): xx = rx + 340 + k * 120; c.drawLine(xx, -556, xx + 24, -462, ink(8, '#C8B89A', 36))  # dust
    c.restore()
    for k in range(6): line(c, fx + 152 + k * 9, -512, fx + 152 + k * 9, -360, 4, '#3A2A20')  # grille slats
    line(c, rx + 290, -478, fx + 120, -478, 3, TRAC_DK)                                  # bonnet seam
    # dash + fuel tank behind the bonnet, the column rises from it
    dsh = skia.Path(); dsh.moveTo(rx + 180, -425); dsh.lineTo(rx + 200, -585); dsh.quadTo(rx + 215, -600, rx + 250, -598)
    dsh.lineTo(rx + 300, -590); dsh.lineTo(rx + 300, -425); dsh.close(); shape(c, dsh, shade(TRAC, .9), LW * .6)
    # exhaust stack (upright, middle of the bonnet)
    rect(c, rx + 520, -850, rx + 548, -556, '#3A3632', LW * .45, r=6); oval(c, rx + 512, -866, rx + 556, -842, '#2A2826', LW * .35)
    # front wheel with a small mudguard
    _wheel(c, fx, -fr, fr, dist, hub='#C8B8A0')
    mg = skia.Path(); mg.addArc(skia.Rect(fx - fr - 22, -fr - fr - 22, fx + fr + 22, -fr + fr + 22), 200, 120)
    c.drawPath(mg, ink(LW * 1.9)); c.drawPath(mg, ink(LW * 1.2, TRAC))
    # seat on a spring stem (behind the driver), and the driver himself
    sx = rx + SEAT_DX
    line(c, sx + 10, SEAT_Y + 10, rx - 10, -360, 18, '#3A3632')                          # stem to the axle housing
    for k in range(3): oval(c, sx - 8, SEAT_Y + 40 + k * 22, sx + 30, SEAT_Y + 58 + k * 22, '#5A5650', LW * .25)  # spring
    lk = _driver_look(o.get('driver')) if o.get('driver') else None
    if lk is not None:
        from . import kit as KT_
        y_ = SEAT_Y + (KT_.hip_h(lk) - KT_.rig_geo(lk)[2] - 8)
        br = math.sin(t * 2 * math.pi / 4.2 + 1.3)
        bump = (1.6 * math.sin(t * 2 * math.pi * 3.1)) if moving else 0.0                # the seat jiggles over the cobbles
        c.save(); c.translate(0, bump)
        KT_.draw_char(c, sx, y_, 1.0, lk, face=1, view='profile', sit=SEAT_DROP, arms=('table', 'table'),
                      eyes='dot', mouth='flat', breath=br, emotion='calm')
        c.restore()
    # seat pan + small curved back (drawn over his hips: he sits IN it)
    pan = skia.Path(); pan.moveTo(sx - 95, SEAT_Y - 4); pan.lineTo(sx + 95, SEAT_Y - 4); pan.quadTo(sx + 100, SEAT_Y + 22, sx + 70, SEAT_Y + 26)
    pan.lineTo(sx - 80, SEAT_Y + 26); pan.quadTo(sx - 100, SEAT_Y + 20, sx - 95, SEAT_Y - 4); pan.close(); shape(c, pan, '#4A443C', LW * .5)
    bk = skia.Path(); bk.moveTo(sx - 96, SEAT_Y); bk.quadTo(sx - 124, SEAT_Y - 90, sx - 104, SEAT_Y - 170); bk.lineTo(sx - 80, SEAT_Y - 166)
    bk.quadTo(sx - 96, SEAT_Y - 90, sx - 72, SEAT_Y); bk.close(); shape(c, bk, '#4A443C', LW * .5)
    # rear fender (flat-topped arc with a lip) and the big rear wheel in front of his legs
    fr_r = skia.Rect(rx - rr - 30, -rr - rr - 28, rx + rr + 30, -rr + rr + 28)
    c.drawArc(fr_r, 180, 180, True, fp(TRAC))
    fen = skia.Path(); fen.addArc(fr_r, 180, 180); c.drawPath(fen, ink(LW * .8))
    _wheel(c, rx, -rr, rr, dist, hub='#C8B8A0')
    lip = skia.Path(); lip.addArc(skia.Rect(rx - rr - 30, -rr - rr - 28, rx + rr + 30, -rr + rr + 28), 196, 148)
    c.drawPath(lip, ink(LW * 2.2)); c.drawPath(lip, ink(LW * 1.4, shade(TRAC, 1.1)))
    # steering column + tilted wheel (in front of the driver's body, the near hand closes over the rim)
    line(c, dash[0], dash[1], hub[0], hub[1], 13, INK); line(c, dash[0], dash[1], hub[0], hub[1], 7, '#3A3632')
    ang = math.degrees(math.atan2(-COL_U[0], COL_U[1]))
    c.save(); c.translate(hub[0], hub[1]); c.rotate(ang)
    c.drawOval(skia.Rect(-WHEEL_R, -20, WHEEL_R, 20), ink(13, INK)); c.drawOval(skia.Rect(-WHEEL_R, -20, WHEEL_R, 20), ink(7, '#2A2826'))
    for a_ in (0, 120, 240):
        c.drawLine(0, 0, WHEEL_R * .95 * math.cos(math.radians(a_)), 20 * .95 * math.sin(math.radians(a_)), ink(5, '#2A2826'))
    c.drawCircle(0, 0, 9, fp('#2A2826'))
    c.restore()
    if lk is not None:  # near hand: a fist closing over the rim
        from . import kit as KT_
        sk_ = {'light': '#F0D2B4', 'medium': '#D4A882', 'dark': '#8A5A3C'}.get(lk.get('skin', 'light'), '#F0D2B4')
        try: KT_._hand(c, hand[0] + 4, hand[1] + 2, 1.0, sk_, 'fist')
        except Exception: oval(c, hand[0] - 22, hand[1] - 18, hand[0] + 22, hand[1] + 18, sk_, LW * .35)
    if o.get('wreath', o.get('decor', float(o.get('build', 1.0)) >= 1.0)):  # May Day decoration on the grille (ref 000/001): greenery + red bows (1. 12.: on with the float decor)
        for k in range(5): circ(c, fx + 205, -520 + k * 38, 24, '#5E7A44', LW * .3)
        for yy in (-500, -390): circ(c, fx + 220, yy, 15, '#C8392E', LW * .3)
    if moving or o.get('engine', True):  # blue-grey exhaust puffs drifting back
        for k in range(5):
            ph = (t * .8 + k / 5) % 1
            c.drawCircle(rx + 534 - ph * 420, -870 - ph * 160 + 14 * math.sin(t * 2 + k), 26 + 90 * ph, fp('#A8B0BC', int(110 * (1 - ph) * min(1, ph * 6)), blur=12))


# ---------------------------------------------------------------- trailer -------------------------------------------
def _trailer(c, dist):
    for wx in (-560.0, 560.0):
        _wheel(c, wx, -160, 160, dist, hub='#A8A28E')
    rect(c, -DECK_X + 60, -280, DECK_X - 60, -230, '#3E3C34', LW * .5)  # chassis rail
    rect(c, -DECK_X, DECK_Y, DECK_X, -280, DECK, LW * .7)  # deck edge (planks seen from the side)
    for k in range(1, 9): x = -DECK_X + k * (2 * DECK_X / 9); line(c, x, DECK_Y + 6, x, -286, 3, shade(DECK, .7))
    line(c, -DECK_X, DECK_Y + 40, DECK_X, DECK_Y + 40, 3, shade(DECK, .78))


# ---------------------------------------------------------------- cardboard model (side, local coords) ----------------
# local: origin on the deck in the middle, y up negative; the model is 3.8 m long, 2.6 m tall
def _card_parts():
    cab = skia.Path(); cab.moveTo(-640, -320); cab.lineTo(-640, -1040); cab.lineTo(-560, -1060); cab.lineTo(-80, -1060); cab.lineTo(-60, -1000); cab.lineTo(-60, -320); cab.close()
    win = skia.Path(); win.moveTo(-580, -980); win.lineTo(-560, -1010); win.lineTo(-140, -1010); win.lineTo(-120, -980); win.lineTo(-120, -700); win.lineTo(-580, -700); win.close()
    hood = skia.Path(); hood.moveTo(-60, -620); hood.lineTo(-60, -260); hood.lineTo(740, -260); hood.lineTo(760, -300); hood.lineTo(760, -600); hood.lineTo(720, -640); hood.close()
    fender = skia.Path(); fender.addArc(skia.Rect(-760, -700, 0, 60), 180, 180); fender.close()
    return cab, win, hood, fender


def _card_side(c, t, o, p_peel=0.0, slump=0.0):
    cab, win, hood, fender = _card_parts()
    rr, fr = 330.0, 190.0; rw = (-380.0, -rr); fw = (520.0, -fr)
    s = slump
    # wheels (cardboard discs): when slumping they tip over and become flat ellipses lying on the deck
    for (wx, wy), r in ((fw, fr), (rw, rr)):
        if s <= 0:
            circ(c, wx, wy, r, '#3A3630', LW * .7); circ(c, wx, wy, r * .62, CARD, LW * .5); circ(c, wx, wy, r * .2, CARD_DK, LW * .4)
            for k in range(8):
                a = k * math.pi / 4; c.drawLine(wx + r * .7 * math.cos(a), wy + r * .7 * math.sin(a), wx + r * .95 * math.cos(a), wy + r * .95 * math.sin(a), ink(8, '#57524A'))
        else:
            ry = r * max(.12, 1 - s * .95); cy = wy * (1 - s) + (-ry) * s
            oval(c, wx - r, cy - ry, wx + r, cy + ry, '#3A3630', LW * .6); oval(c, wx - r * .62, cy - ry * .62, wx + r * .62, cy + ry * .62, CARD, LW * .4)
    # cab: rotates back about its rear-bottom corner while slumping
    c.save()
    if s > 0:  # the cab crumples down onto the deck: squashed from the top, leaning back a little
        k = ease(min(1, s * 1.1))
        c.translate(-640, 0); c.rotate(-14 * k); c.translate(640, 0)
        c.translate(0, 0); c.concat(skia.Matrix.MakeAll(1, -.25 * k, 0, 0, 1 - .78 * k, 0, 0, 0, 1))
    shape(c, cab, CARD, LW * .8)
    c.save(); c.clipPath(cab, doAntiAlias=True)
    c.drawRect(skia.Rect(-700, -1070, 0, -1000), fp(shade(CARD, 1.18), 170))  # roof highlight (gloss)
    c.drawRect(skia.Rect(-700, -420, 0, -300), fp(CARD_DK, 110))
    c.restore()
    shape(c, win, '#7E8A86', LW * .5); c.drawPath(win, fp('#E6EEF2', 60))
    line(c, -350, -1010, -350, -700, 8, CARD); line(c, -350, -1010, -350, -700, 3, INK)
    for yy in (-860, -560): line(c, -640, yy, -60, yy, 3, CARD_DK)  # panel seams
    c.restore()
    # bonnet: sags (shear down at the front) while slumping
    c.save()
    if s > 0:
        k = ease(min(1, max(0, s * 1.3 - .15)))
        c.translate(-60, 0); c.concat(skia.Matrix.MakeAll(1, 0, 0, .18 * k, 1 - .62 * k, 0, 0, 0, 1)); c.translate(60, 0)
    shape(c, hood, CARD, LW * .8)
    c.save(); c.clipPath(hood, doAntiAlias=True)
    c.drawRect(skia.Rect(-80, -650, 780, -590), fp(shade(CARD, 1.18), 170))
    c.drawRect(skia.Rect(-80, -340, 780, -250), fp(CARD_DK, 110))
    for k in range(4): line(c, 40 + k * 170, -610, 40 + k * 170, -270, 3, CARD_DK)  # panel seams
    c.restore()
    if o.get('numbers', True) and s < .6:  # Halina's painted numbers (only a year - no invented plan figure)
        try:
            fnt = skia.Font(skia.Typeface('DejaVu Sans', skia.FontStyle.Bold()), 150)
            c.drawString('1975', 160, -380, fnt, fp('#F2E6C8', int(255 * (1 - s))))
        except Exception:
            pass
    oval(c, 690, -560, 770, -470, '#E89A48', LW * .5)  # headlight (painted disc)
    rect(c, 470, -880, 530, -620, '#3A3630', LW * .45, r=8); oval(c, 462, -900, 538, -870, '#2A2826', LW * .35)  # exhaust (cardboard tube)
    # the peeling corner at the bottom front of the bonnet (hinge = vertical seam at x 590)
    if p_peel > 0:
        a = 58 * ease(p_peel)
        c.save(); c.translate(590, -300)
        flap = skia.Path(); flap.moveTo(0, 0); flap.lineTo(0, -230); flap.lineTo(170, -230); flap.lineTo(170, 40); flap.close()
        c.drawPath(flap, fp(CARD_RAW))  # raw cardboard behind the flap
        c.scale(math.cos(math.radians(a)), 1); c.skew(0, math.sin(math.radians(a)) * .35)
        shape(c, flap, shade(CARD, .92), LW * .5); line(c, 0, -230, 0, 0, 4, CARD_DK)
        c.restore()
    c.restore()
    # rear fender over the big wheel
    if s < .9:
        c.save()
        if s > 0: c.scale(1, 1 - .8 * s)
        shape(c, fender, CARD, LW * .7); c.restore()
    if o.get('tape', True) and s < .5:  # beige tape over the seams
        for (x0, y0, x1, y1) in ((-70, -640, -50, -540), (-90, -980, -40, -940), (560, -320, 620, -300), (-650, -500, -620, -440)):
            c.drawLine(x0, y0, x1, y1, ink(26, TAPE, 230))


def _card_model(c, t, o, dist, moving):
    st = o.get('state', 'ok'); since = _since(o)
    c.save(); c.translate(0, DECK_Y)
    sway = 0.0
    if moving:  # the light model wobbles on the trailer while it rolls (from the clock: rule 29)
        sway = 1.2 * math.sin(t * 2 * math.pi * .55) + .5 * math.sin(t * 2 * math.pi * 1.3)
    ang = sway
    if st == 'lean':
        tgt = float(o.get('lean', -9)); dur = float(o.get('lean_dur', 1.6))
        u = min(1, since / dur); a = tgt * ease(u)
        if u >= 1: a = tgt + 1.4 * math.exp(-(since - dur) * 1.4) * math.sin((since - dur) * 7)  # damped wobble
        ra = o.get('recover_at')
        if ra is not None and since > float(ra):
            v = min(1, (since - float(ra)) / float(o.get('recover_dur', 2.2))); a = a * (1 - ease(v))
        ang += a
    if ang:  # pivot about the wheel line on the side it falls to
        px = 740.0 if ang > 0 else -760.0
        c.translate(px, 0); c.rotate(ang); c.translate(-px, 0)
    peel = 0.0
    if st == 'corner' or o.get('peel') is not None:
        peel = float(o['peel']) if o.get('peel') is not None else min(1.0, since / float(o.get('peel_dur', .8)))
    slump = 0.0
    if st == 'slump':
        slump = min(1.0, since / float(o.get('slump_dur', 3.5)))
        slump = slump ** 1.6  # slow start, then it goes
    _card_side(c, t, o, peel, slump)
    c.restore()
    if st == 'slump' and 0 < slump < 1:  # one loose panel drifting down after the rest
        ph = slump
        c.save(); c.translate(-300 + 220 * ph, DECK_Y - 1100 * (1 - ph) - 60); c.rotate(60 * math.sin(ph * 5))
        rect(c, -90, -60, 90, 60, CARD, LW * .45); c.restore()


def _poles(c, o):
    """Poles leaning against the model (used when no character holds them, e.g. in the hall)."""
    for i, px in enumerate(o.get('poles') or []):
        gx, gy = grip_point(o, i)
        line(c, gx - 120, -40, px, DECK_Y - 520, 18 + LW * .9, INK); line(c, gx - 120, -40, px, DECK_Y - 520, 18, '#9A7A50')


def grip_point(o, i):
    """Where a character steadying pole i stands with the hands (rig units, origin = road under the trailer middle):
    about chest height (1.3 m), half a metre in front of the trailer edge; the pole top touches the model at x = poles[i]."""
    px = float((o.get('poles') or [0])[i])
    return px - 250, -520.0


def ic_paper_parade(c, t, o):
    v = o.get('view', 'side')
    if v == 'rear': return _parade_rear(c, t, o)
    if v == 'front': return _parade_front(c, t, o)
    moving, dist = CP._drive(c, t, o, CP.VEH_K['paper_parade'])
    c.drawOval(skia.Rect(-DECK_X - 80, -20, (2500 if o.get('tractor', True) else DECK_X + 80), 22), fp((0, 0, 0), 80, blur=14))
    global CARD, CARD_DK
    keep = (CARD, CARD_DK); b_ = float(o.get('build', 1.0))
    if b_ < 1.0:  # half-finished in the hall: raw cardboard turning into the painted colour (30. 11.: built right on the trailer -
        k_ = min(1.0, max(0.0, (b_ - .45) / .5))  # on sawhorses it would fall off, user)
        CARD = mix(CARD_RAW, keep[0], k_); CARD_DK = mix(shade(CARD_RAW, .8), keep[1], k_)
        o = dict(o, numbers=o.get('numbers', b_ >= .8))
    if o.get('tractor', True):
        if moving: c.save(); c.translate(0, 1.2 * math.sin(t * 2 * math.pi * 9))
        _real_tractor(c, t, o, dist, moving)
        if moving: c.restore()
    dec = o.get('decor', b_ >= 1.0)  # 1. 12. (user): the float is decorated - a greeting on the skirt, flowers along the deck, flags
    _trailer(c, dist)
    if dec: _float_skirt(c, t, o)
    _card_model(c, t, o, dist, moving)
    if dec: _float_flowers(c, t, o)
    _poles(c, o)
    CARD, CARD_DK = keep


def _font_b(sz, bold=True):
    try: return skia.Font(skia.Typeface('DejaVu Sans', skia.FontStyle.Bold() if bold else skia.FontStyle.Normal()), sz)
    except Exception: return skia.Font(None, sz)


def _float_skirt(c, t, o):
    """A cloth skirt round the trailer (white over red, like the national bunting) with the gang's greeting painted on it:
    POZDROWIENIA OD ZAŁOGI URSUSA (greetings from the Ursus crew) + a small English line for the viewer."""
    top, bot = DECK_Y + 6, -70.0; mid = top + (bot - top) * .58
    sk = skia.Path(); sk.moveTo(-DECK_X - 6, top)
    for k in range(13): x0 = -DECK_X - 6 + k * (2 * DECK_X + 12) / 12; sk.lineTo(x0, top)
    sk.lineTo(DECK_X + 6, top); sk.lineTo(DECK_X + 6, bot)
    for k in range(24, -1, -1):  # a soft scalloped hem that sways a little
        x0 = -DECK_X - 6 + k * (2 * DECK_X + 12) / 24; sk.lineTo(x0, bot + 10 * math.sin(k * 1.3 + t * 2.2) * (1 if k % 2 else .4))
    sk.close()
    c.save(); c.clipPath(sk, doAntiAlias=True)
    c.drawRect(skia.Rect(-DECK_X - 20, top - 10, DECK_X + 20, mid), fp('#F2EEE4')); c.drawRect(skia.Rect(-DECK_X - 20, mid, DECK_X + 20, bot + 20), fp('#C8392E'))
    for k in range(1, 12): xx = -DECK_X + k * 2 * DECK_X / 12; c.drawLine(xx, top, xx + 8, bot, ink(5, '#000000', 22))  # cloth folds
    f1 = _font_b(78); txt = 'POZDROWIENIA OD ZAŁOGI URSUSA'; w1 = f1.measureText(txt)
    if w1 > 2 * DECK_X - 80: f1 = _font_b(78 * (2 * DECK_X - 80) / w1); w1 = f1.measureText(txt)
    c.drawString(txt, -w1 / 2, top + (mid - top) * .5 + 28, f1, fp('#B8322A'))
    f2 = _font_b(40, False); t2 = 'Greetings from the Ursus workers'; w2 = f2.measureText(t2)
    c.drawString(t2, -w2 / 2, mid + (bot - mid) * .5 + 15, f2, fp('#F6F0E4'))
    c.restore(); c.drawPath(sk, ink(LW * .7))
    c.drawLine(-DECK_X - 6, top, DECK_X + 6, top, ink(LW * .9))


def _flower(c, x, y, r, col, rot=0.0):
    """A paper carnation: a frilled disc in two tones on a green calyx."""
    p = skia.Path(); n = 14
    for k in range(n * 2):
        a = rot + k * math.pi / n; rr = r * (1.0 if k % 2 == 0 else .78)
        (p.moveTo if k == 0 else p.lineTo)(x + rr * math.cos(a), y + rr * math.sin(a) * .9)
    p.close(); shape(c, p, col, LW * .35); c.drawCircle(x, y, r * .45, fp(shade(col, .82)))


def _float_flowers(c, t, o):
    """Red and white paper carnations with leaves along the front edge of the deck, a bunch at each corner, and two little
    white-red flags on sticks at the trailer corners, fluttering."""
    rnd = __import__('random').Random(5)
    for k in range(18):
        x = -DECK_X + 40 + k * (2 * DECK_X - 80) / 17; y = DECK_Y - 18 + 6 * math.sin(k * 2.1)
        for sx in (-1, 1): lf = skia.Path(); lf.moveTo(x, y + 8); lf.quadTo(x + sx * 40, y - 10, x + sx * 58, y + 14); lf.quadTo(x + sx * 30, y + 16, x, y + 8); shape(c, lf, '#4E8A3A', LW * .3)
        _flower(c, x, y, 30 + rnd.uniform(-4, 4), '#C8323E' if k % 2 == 0 else '#F4F0E8', k * .4)
    for cx_ in (-DECK_X + 30, DECK_X - 30):  # corner bunches + a little flag
        for (dx, dy, col) in ((-30, -40, '#C8323E'), (20, -60, '#F4F0E8'), (0, -20, '#D8443E'), (34, -24, '#C8323E')): _flower(c, cx_ + dx, DECK_Y + dy, 34, col)
        line(c, cx_, DECK_Y, cx_ + 10, DECK_Y - 480, 10, '#8A7050')
        fx, fy = cx_ + 10, DECK_Y - 480; fw, fh = 170, 110; p_ = skia.Path(); p_.moveTo(fx, fy)
        for k in range(1, 7): u = k / 6; p_.lineTo(fx + fw * u, fy + 10 * math.sin(t * 5 + u * 4 + cx_) * u)
        for k in range(6, -1, -1): u = k / 6; p_.lineTo(fx + fw * u, fy + fh + 10 * math.sin(t * 5 + u * 4 + cx_) * u)
        p_.close(); c.save(); c.clipPath(p_, doAntiAlias=True); c.drawRect(skia.Rect(fx - 10, fy - 30, fx + fw + 20, fy + fh / 2), fp('#F2F0EA'))
        c.drawRect(skia.Rect(fx - 10, fy + fh / 2, fx + fw + 20, fy + fh + 30), fp('#C8392E')); c.restore(); c.drawPath(p_, ink(LW * .5))


# ---------------------------------------------------------------- rear / front (persp shots) ------------------------
def _parade_rear(c, t, o):
    """Seen from behind, driving away (persp street): trailer back, two wheels, the cardboard model's back and big wheels."""
    moving, dist = CP._drive(c, t, o, CP.VEH_K['paper_parade'])
    st = o.get('state', 'ok'); since = _since(o)
    c.drawOval(skia.Rect(-520, -18, 520, 20), fp((0, 0, 0), 80, blur=12))
    for sx in (-1, 1): rect(c, sx * 380 - 60, -300, sx * 380 + 60, 0, TYRE, LW * .6, r=16)
    rect(c, -460, DECK_Y, 460, -280, DECK, LW * .7)
    c.save(); c.translate(0, DECK_Y)
    ang = 1.0 * math.sin(t * 2 * math.pi * .55) if moving else 0.0
    if st == 'lean': ang += float(o.get('lean', -9)) * ease(min(1, since / float(o.get('lean_dur', 1.6))))
    if ang: px = 420.0 if ang > 0 else -420.0; c.translate(px, 0); c.rotate(ang); c.translate(-px, 0)
    sq = 1.0
    if st == 'slump': sq = 1 - .78 * ease(min(1, since / float(o.get('slump_dur', 3.5))))
    c.scale(1, sq)
    for sx in (-1, 1):  # big rear cardboard wheels seen edge-on
        rect(c, sx * 360 - 70, -680, sx * 360 + 70, 0, '#3A3630', LW * .6, r=40)
    rect(c, -300, -1060, 300, -320, CARD, LW * .8)  # cab back
    rect(c, -240, -980, 240, -700, '#7E8A86', LW * .5); c.drawRect(skia.Rect(-240, -980, 240, -700), fp('#E6EEF2', 60))
    c.drawRect(skia.Rect(-300, -1060, 300, -1010), fp(shade(CARD, 1.18), 170))
    for (x0, y0, x1, y1) in ((-300, -560, 300, -560),): line(c, x0, y0, x1, y1, 3, CARD_DK)
    c.restore()


def _parade_front(c, t, o):
    """Coming toward the camera: the real tractor's grille with the driver, the cardboard model looming above behind."""
    moving, dist = CP._drive(c, t, o, CP.VEH_K['paper_parade'])
    c.translate(0, 1.2 * math.sin(t * 2 * math.pi * 9) if moving else 0)
    c.drawOval(skia.Rect(-560, -18, 560, 20), fp((0, 0, 0), 80, blur=12))
    # cardboard model behind (higher, partly hidden)
    rect(c, -330, -1460, 330, -720, CARD, LW * .8); rect(c, -270, -1380, 270, -1120, '#7E8A86', LW * .5)
    c.drawRect(skia.Rect(-330, -1460, 330, -1410), fp(shade(CARD, 1.18), 170))
    for sx in (-1, 1): oval(c, sx * 250 - 60, -980, sx * 250 + 60, -860, '#E89A48', LW * .5)
    # real tractor front (ref 000/001): big rear tyres and fenders at the sides, the narrow bonnet with the grille in the
    # middle, lamps on brackets, and the seated driver behind a wheel he holds with both hands (30. 11.: no toy look)
    for sx in (-1, 1): rect(c, sx * 380 - 75, -520, sx * 380 + 75, 0, TYRE, LW * .6, r=30)   # big rear tyres behind
    for sx in (-1, 1):  # rear fenders seen end-on: flat hoods over the tyres
        fd = skia.Path(); fd.moveTo(sx * 300, -480); fd.lineTo(sx * 300, -575); fd.quadTo(sx * 300, -600, sx * 330, -600)
        fd.lineTo(sx * 440, -600); fd.quadTo(sx * 468, -600, sx * 468, -572); fd.lineTo(sx * 468, -480); fd.close(); shape(c, fd, TRAC, LW * .6)
    lk = _driver_look(o.get('driver')) if o.get('driver') else None
    if lk is not None:
        from . import kit as KT_
        from .shots import arm_target_front
        y_ = SEAT_Y + (KT_.hip_h(lk) - KT_.rig_geo(lk)[2] - 8)
        for i_, hx_ in enumerate((-92, 92)):
            KT_.ARM['_steer%d' % i_] = arm_target_front(lk, hx_, -700, i_, 0, y_ + 0, 1.0)
        br = math.sin(t * 2 * math.pi / 4.2 + 1.3)
        c.save(); clip = skia.Path(); clip.addRect(skia.Rect(-500, -1600, 500, -590)); c.clipPath(clip, doAntiAlias=True)
        KT_.draw_char(c, 0, y_, 1.0, lk, face=0.0, sit=SEAT_DROP, arms=('_steer0', '_steer1'), eyes='dot', mouth='flat', breath=br, emotion='calm')
        c.restore()
    # steering column + wheel (a wide flat ring in front of his chest)
    line(c, 0, -690, 0, -600, 14, INK); line(c, 0, -690, 0, -600, 8, '#3A3632')
    c.drawOval(skia.Rect(-112, -722, 112, -676), ink(13, INK)); c.drawOval(skia.Rect(-112, -722, 112, -676), ink(7, '#2A2826'))
    if lk is not None:
        sk_ = {'light': '#F0D2B4', 'medium': '#D4A882', 'dark': '#8A5A3C'}.get(lk.get('skin', 'light'), '#F0D2B4')
        for hx_ in (-92, 92): oval(c, hx_ - 20, -716, hx_ + 20, -682, sk_, LW * .35)  # fists over the rim
    for sx in (-1, 1): rect(c, sx * 200 - 42, -300, sx * 200 + 42, 0, TYRE, LW * .5, r=16)   # front tyres
    rect(c, -250, -330, 250, -282, '#3A3834', LW * .45, r=8)                              # front axle beam
    bon = skia.Path(); bon.moveTo(-140, -300); bon.lineTo(-150, -560); bon.quadTo(-150, -610, -90, -612); bon.lineTo(90, -612)
    bon.quadTo(150, -610, 150, -560); bon.lineTo(140, -300); bon.close(); shape(c, bon, TRAC, LW * .8)
    c.save(); c.clipPath(bon, doAntiAlias=True); c.drawRect(skia.Rect(-160, -620, 160, -585), fp(shade(TRAC, 1.18), 150)); c.restore()
    gr = skia.Path(); gr.addRoundRect(skia.Rect(-100, -560, 100, -330), 24, 24); shape(c, gr, '#4A3A30', LW * .5)
    for k in range(7): line(c, -84 + k * 28, -545, -84 + k * 28, -345, 5, '#2A201A')
    for sx in (-1, 1):  # headlamps on short brackets beside the bonnet
        line(c, sx * 150, -520, sx * 205, -520, 10, '#3A3632'); circ(c, sx * 230, -520, 38, '#E8E2C8', LW * .45); circ(c, sx * 230, -520, 22, '#F6F2E0', 0)
    rect(c, 112, -880, 136, -606, '#3A3632', LW * .4, r=6); oval(c, 104, -896, 144, -874, '#2A2826', LW * .3)  # exhaust (beside him, not over him)
    if o.get('wreath', False):
        for k in range(7): circ(c, -120 + k * 40, -600 + 22 * math.sin(k / 6 * math.pi), 24, '#5E7A44', LW * .3)
        circ(c, 0, -585, 16, '#C8392E', LW * .3)


def draw_held_stick(c, kind, hx, hy, s, d, o, t):
    """A pole steadying the float, or a little May Day flag on a stick, through the hand point (hx, hy), screen units.
    o: angle (deg from vertical, + = toward the face side; pole default 32, flag 6), len (metres; pole 2.6, flag 1.1),
       grip (0..1 where along the stick the hand holds it; pole .35, flag .25), color (flag: 'red' | 'pl' white-red)."""
    pole = kind == "pole"
    ang = math.radians(d * float(o.get('angle', 32 if pole else 6)))
    L = float(o.get('len', 2.6 if pole else 1.1)) * 400 * s; g = float(o.get('grip', .35 if pole else .25))
    sway = (0 if pole else 2.5 * math.sin(t * 1.7))
    a = ang + math.radians(sway)
    ux, uy = math.sin(a), -math.cos(a)
    x0, y0 = hx - ux * L * g, hy - uy * L * g; x1, y1 = hx + ux * L * (1 - g), hy + uy * L * (1 - g)
    w = (18 if pole else 9) * s
    c.drawLine(x0, y0, x1, y1, ink(w + LW * s * .9)); c.drawLine(x0, y0, x1, y1, ink(w, '#9A7A50' if pole else '#B89A6A'))
    if not pole:  # the little flag at the top, fluttering (from the clock)
        fw, fh = 150 * s, 100 * s; fx, fy = x1, y1
        p_ = skia.Path(); p_.moveTo(fx, fy)
        for k in range(1, 7):
            u = k / 6; p_.lineTo(fx + d * fw * u, fy + 10 * s * math.sin(t * 5 + u * 4) * u)
        for k in range(6, -1, -1):
            u = k / 6; p_.lineTo(fx + d * fw * u, fy + fh + 10 * s * math.sin(t * 5 + u * 4) * u)
        p_.close()
        col = o.get('color', 'red')
        if col == 'pl':
            c.save(); c.clipPath(p_, doAntiAlias=True); c.drawRect(skia.Rect(fx - fw - 20, fy - 40 * s, fx + fw + 20, fy + fh / 2), fp('#F2F0EA'))
            c.drawRect(skia.Rect(fx - fw - 20, fy + fh / 2, fx + fw + 20, fy + fh + 40 * s), fp('#C8392E')); c.restore(); c.drawPath(p_, ink(LW * s * .6))
        else:
            shape(c, p_, '#B8463A', LW * s * .6)


ICONS.update(paper_parade=ic_paper_parade)
GROUND.update({'paper_parade'})


# ---------------------------------------------------------------- small May Day props (refs 070, 044, 103, 085) ---------
# Icon space: about +-170 = 0.2 m at the default held size (holding_opts s .24); give "s" bigger for inserts.
def ic_ice_cream(c, t, o):
    """A waffle cone with two scoops (strawberry + vanilla) pressed into its mouth side by side (refs 070/085; 30. 11.: the
    user rejected the first stacked version - no napkin over the cone, no drip that read as a face)."""
    def scoop(cx, cy, r, col, seed):
        p = skia.Path(); n = 40
        for k in range(n):  # a soft round scoop with a gently lumpy edge
            a = k * 2 * math.pi / n; rr = r * (1 + .035 * math.sin(k * .9 + seed) + .025 * math.sin(k * 2.2 + seed * 3))
            q = (cx + rr * math.cos(a), cy + rr * math.sin(a) * .92)
            p.moveTo(*q) if k == 0 else p.lineTo(*q)
        p.close(); shape(c, p, col, LW * .65)
        c.save(); c.clipPath(p, doAntiAlias=True)
        c.drawOval(skia.Rect(cx - r * 1.2, cy + r * .15, cx + r * 1.2, cy + r * 1.4), fp(shade(col, .86), 150))  # shade underneath
        for k in range(2):  # the scoop's curl
            y_ = cy - r * (.05 + .3 * k); arc = skia.Path(); arc.moveTo(cx - r * (.6 - .15 * k), y_ + r * .1); arc.quadTo(cx - r * .05, y_ - r * .22, cx + r * (.55 - .15 * k), y_)
            c.drawPath(arc, ink(3, shade(col, .8)))
        c.drawOval(skia.Rect(cx - r * .5, cy - r * .75, cx - r * .1, cy - r * .48), fp(shade(col, 1.1), 170))  # soft light
        c.restore()
    scoop(-28, -62, 60, '#E8A2A8', 1.0)   # strawberry (left, a little higher)
    scoop(30, -52, 58, '#F4E8C6', 4.0)    # vanilla
    # cone (behind the scoops' lower edge): tall waffle, grid clipped to it
    cone = skia.Path(); cone.moveTo(-78, -30); cone.quadTo(0, -14, 78, -30); cone.lineTo(4, 200); cone.lineTo(-4, 200); cone.close()
    shape(c, cone, '#D9A862', LW * .7)
    c.save(); c.clipPath(cone, doAntiAlias=True)
    for k in range(-8, 9):
        c.drawLine(-140 + k * 24, -40, 140 + k * 24, 230, ink(3.5, '#A97838')); c.drawLine(140 + k * 24, -40, -140 + k * 24, 230, ink(3.5, '#A97838'))
    c.drawRect(skia.Rect(20, -40, 90, 220), fp('#8A5A22', 40))  # shade side of the cone
    c.restore(); c.drawPath(cone, ink(LW * .7))
    rim = skia.Path(); rim.moveTo(-82, -30); rim.quadTo(0, -6, 82, -30); rim.quadTo(0, -2, -82, -22); rim.close(); shape(c, rim, '#C8924A', LW * .45)  # cone lip in front


def ic_sausage_roll(c, t, o):
    """A grilled sausage in a split bread roll with a line of mustard, on a square of paper (ref 070)."""
    pp = skia.Path(); pp.moveTo(-150, 60); pp.lineTo(140, 30); pp.lineTo(160, 110); pp.lineTo(-130, 140); pp.close(); shape(c, pp, '#F2EEE4', LW * .5)
    back = skia.Path(); back.addRRect(skia.RRect.MakeRectXY(skia.Rect(-140, -60, 140, 40), 50, 50)); shape(c, back, shade('#D8A060', .9), LW * .7)  # top half of the roll, behind
    sg = skia.Path(); sg.addRRect(skia.RRect.MakeRectXY(skia.Rect(-170, -30, 170, 26), 28, 28)); shape(c, sg, '#8A4A2E', LW * .7)
    for k in range(5): c.drawLine(-120 + k * 60, -26, -96 + k * 60, 20, ink(5, '#5E2E1A'))  # grill marks
    bun = skia.Path(); bun.moveTo(-140, 10); bun.lineTo(140, 10); bun.quadTo(150, 100, 60, 104); bun.lineTo(-60, 104); bun.quadTo(-150, 100, -140, 10); bun.close()
    shape(c, bun, '#D8A060', LW * .7); c.drawRect(skia.Rect(-110, 16, 110, 30), fp(shade('#D8A060', 1.15), 150))  # front half of the roll over it
    m = skia.Path(); m.moveTo(-140, -14)
    for k in range(1, 15): m.lineTo(-140 + k * 20, -14 + (7 if k % 2 else -7))
    c.drawPath(m, ink(9, '#D8B42E'))


def ic_clipboard(c, t, o):
    """Wojcik's list: a board with a metal clip, a sheet with ticked lines (no readable words), a pencil (ref 103, 105)."""
    rect(c, -120, -160, 120, 170, '#7A5A3A', LW * .7, r=12)
    rect(c, -100, -130, 100, 150, '#EEE6D0', LW * .4)
    rect(c, -44, -176, 44, -128, '#9A9A92', LW * .5, r=8); oval(c, -18, -190, 18, -164, '#B8B8B0', LW * .4)
    n = int(o.get('lines', 7)); done = int(o.get('ticked', 5))
    for k in range(n):
        y = -98 + k * 34
        rect(c, -84, y - 10, -64, y + 10, '#EEE6D0', LW * .3)
        if k < done: c.drawLine(-82, y, -74, y + 8, ink(4, '#3A3A6A')); c.drawLine(-74, y + 8, -60, y - 12, ink(4, '#3A3A6A'))
        L = 60 + (k * 37) % 70
        p_ = skia.Path(); p_.moveTo(-50, y)
        for j in range(1, 8): p_.lineTo(-50 + j * L / 7, y + (3 if j % 2 else -3))
        c.drawPath(p_, ink(3, '#4A4A5A'))
    if o.get('pencil', True): line(c, 70, 150, 150, -10, 12, '#C8603A'); line(c, 140, 10, 150, -10, 6, '#3A3A36')


def ic_paint_can(c, t, o):
    """An old paint tin with drips down the side and a wire handle (ref 044); colour = the paint (default the accent)."""
    col = o.get('color', CARD)
    rect(c, -90, -110, 90, 140, '#A8A49A', LW * .7, r=6); oval(c, -90, -128, 90, -92, shade(col, .9), LW * .6)
    c.drawRect(skia.Rect(-88, -20, 88, 60), fp('#D8D0BC')); line(c, -88, -20, 88, -20, 2, '#8A867C')
    for (dx, L) in ((-50, 70), (-10, 40), (40, 95)): line(c, dx, -100, dx, -100 + L, 14, col)
    h_ = skia.Path(); h_.moveTo(-92, -96); h_.quadTo(0, -230, 92, -96); c.drawPath(h_, ink(5, '#5A5A54'))


def ic_paint_brush(c, t, o):
    col = o.get('color', CARD)
    line(c, -160, 80, 40, -20, 22 + LW * .8, INK); line(c, -160, 80, 40, -20, 22, '#B08850'); rect(c, 30, -60, 90, 10, '#9A9A92', LW * .5, r=4)
    br = skia.Path(); br.moveTo(84, -62); br.lineTo(160, -90); br.lineTo(170, -10); br.lineTo(88, 12); br.close(); shape(c, br, col, LW * .6)


ICONS.update(ice_cream=ic_ice_cream, sausage_roll=ic_sausage_roll, clipboard=ic_clipboard, paint_can=ic_paint_can, paint_brush=ic_paint_brush)


# ---------------------------------------------------------------- soda-water cart "saturator" (refs soda.rar: side view, 3/4 in the crowd, seller, rinser, glass)
def _glass(c, x, y, h=70, w=44, fill=None, k=1.0):
    """A thick ribbed drinking glass standing at (x, y = bottom)."""
    g = skia.Path(); g.moveTo(x - w * .5 * k, y - h * k); g.lineTo(x + w * .5 * k, y - h * k); g.lineTo(x + w * .42 * k, y); g.lineTo(x - w * .42 * k, y); g.close()
    if fill: c.save(); c.clipPath(g, doAntiAlias=True); c.drawRect(skia.Rect(x - w * k, y - h * .62 * k, x + w * k, y), fp(fill, 210)); c.restore()
    c.drawPath(g, fp('#E8F0F0', 90)); c.drawPath(g, ink(LW * .35 * k, '#5A6A6A'))
    for j in range(1, 4): c.drawLine(x - w * .5 * k + j * w * .25 * k, y - h * .9 * k, x - w * .42 * k + j * w * .21 * k, y - h * .1 * k, ink(1.5 * k, '#8AA0A0', 160))
    c.drawRect(skia.Rect(x - w * .42 * k, y - 8 * k, x + w * .42 * k, y), fp('#C8D8D8', 160))


def ic_saturator(c, t, o):
    """Street soda-water cart (side view, real size: 1.5 m long, counter 1.0 m, awning 2.2 m; 400 units per metre, origin =
    pavement under the middle). Two glass syrup cylinders (raspberry red, lemon yellow) with taps, a glass rinser, a wire rack
    of thick glasses, a striped awning on four poles, a push handle at the left. o: awning (True), stool (True), glasses (6),
    syrup levels red / yellow (0..1), view "side" (default) | "front"."""
    if o.get('view') == 'front': return _saturator_front(c, t, o)
    c.drawOval(skia.Rect(-360, -16, 380, 20), fp((0, 0, 0), 70, blur=12))
    if o.get('stool', True):  # little wooden stool at the right end
        rect(c, 430, -190, 560, -168, '#8A6440', LW * .5, r=4)
        for lx in (444, 546): line(c, lx, -168, lx + (lx - 495) * .12, 0, 12, '#6E4E30')
        line(c, 448, -80, 542, -80, 7, '#6E4E30')
    # body: blue-grey sheet metal with beige panels and rust, on a chassis with four small spoked wheels
    rect(c, -300, -400, 300, -150, '#6A8496', LW * .8, r=6)
    for (x0, x1) in ((-286, -40), (-20, 286)): rect(c, x0, -386, x1, -170, '#C8B48E' if x0 > -100 else '#5E7A8E', LW * .4, r=4)
    for (rx_, ry_, rw_) in ((-250, -200, 40), (120, -360, 30), (240, -190, 26), (-60, -300, 22)): c.drawOval(skia.Rect(rx_ - rw_, ry_ - rw_ * .6, rx_ + rw_, ry_ + rw_ * .6), fp('#8A5A36', 70, blur=3))
    for xx in (-286, -40, -20, 286): c.drawCircle(xx + (8 if xx < 0 else -8), -378, 4, fp('#3A3A36'))  # rivets
    rect(c, -310, -168, 310, -130, '#4A4A44', LW * .5, r=6)  # chassis rail
    for wx in (-220.0, 220.0):
        circ(c, wx, -62, 62, '#2E2C28', LW * .6); circ(c, wx, -62, 48, '#8A8478', LW * .3)
        for k in range(8): a = k * math.pi / 4; c.drawLine(wx, -62, wx + 46 * math.cos(a), -62 + 46 * math.sin(a), ink(4, '#4A463E'))
        circ(c, wx, -62, 10, '#3A3632', 0)
    # push handle at the left
    line(c, -300, -380, -380, -470, 16 + LW * .8, INK); line(c, -300, -380, -380, -470, 16, '#7A7A72'); line(c, -390, -460, -370, -480, 22, '#4A4038')
    # counter (zinc top, overhanging)
    rect(c, -330, -428, 330, -400, '#B8B8B0', LW * .6, r=4); c.drawRect(skia.Rect(-326, -426, 326, -418), fp('#E2E2DA', 160))
    # syrup cylinders with taps (the centre of the cart's look)
    for i, (cx_, col, lev) in enumerate(((-190, '#8E2234', float(o.get('red', .75))), (-100, '#E2B030', float(o.get('yellow', .6))))):
        line(c, cx_, -428, cx_, -470, 12, '#8A8A82')
        rect(c, cx_ - 36, -490, cx_ + 36, -470, '#9A9A92', LW * .45, r=4)            # bottom cap
        rect(c, cx_ - 32, -690, cx_ + 32, -490, '#E8F0EE', LW * .5)                  # glass
        c.drawRect(skia.Rect(cx_ - 30, -490 - 196 * lev, cx_ + 30, -492), fp(col, 225))
        c.drawRect(skia.Rect(cx_ - 26, -680, cx_ - 16, -500), fp('#FFFFFF', 110))   # glint
        rect(c, cx_ - 38, -712, cx_ + 38, -690, '#9A9A92', LW * .45, r=4)            # top cap
        tap = skia.Path(); tap.moveTo(cx_ + 30, -452); tap.lineTo(cx_ + 62, -452); tap.lineTo(cx_ + 62, -436); c.drawPath(tap, ink(9, '#7A7A72'))
        circ(c, cx_ + 46, -462, 9, '#5A5A54', LW * .3)
    circ(c, -265, -470, 26, '#9A9A92', LW * .45); circ(c, -265, -470, 16, '#EEEAE0', LW * .3)  # pressure gauge
    line(c, -265, -470, -255, -480, 3, '#3A3A36')
    hose = skia.Path(); hose.moveTo(-265, -444); hose.quadTo(-230, -405, -190, -445); c.drawPath(hose, ink(7, '#3A3A36'))
    # glass rinser (a little dish with a spout of water)
    oval(c, -10, -446, 70, -428, '#B8C0C0', LW * .4); line(c, 30, -446, 30, -470, 6, '#8A8A82')
    for k in range(3):
        ph = (t * 3 + k / 3) % 1; c.drawCircle(30 + (k - 1) * 8 * ph, -472 - 24 * math.sin(math.pi * ph), 4, fp('#C8E4EE', int(200 * (1 - ph))))
    # wire rack of glasses at the right
    for yy in (-428, -560): line(c, 110, yy, 290, yy, 5, '#7A7A72')
    for xx in (110, 290): line(c, xx, -428, xx, -660, 5, '#7A7A72')
    n = int(o.get('glasses', 6))
    for k in range(min(n, 8)):
        _glass(c, 135 + (k % 4) * 44, -428 if k < 4 else -560, 74, 40)
    # awning: four poles and a striped canopy with a scalloped edge
    if o.get('awning', True):
        for xx in (-300, 300): line(c, xx, -428, xx, -880, 10 + LW * .7, INK); line(c, xx, -428, xx, -880, 10, '#7A7A72')
        can = skia.Path(); can.moveTo(-350, -840); can.lineTo(-250, -930); can.lineTo(250, -930); can.lineTo(350, -840); can.lineTo(-350, -840); can.close()
        c.save(); c.clipPath(can, doAntiAlias=True)
        c.drawRect(skia.Rect(-360, -940, 360, -830), fp('#E8D8B4'))
        for k in range(-5, 6): c.drawRect(skia.Rect(k * 70 - 18, -940, k * 70 + 18, -830), fp('#C2564A'))
        c.restore(); c.drawPath(can, ink(LW * .7))
        sc = skia.Path(); sc.moveTo(-350, -840)
        for k in range(10): sc.quadTo(-350 + k * 70 + 35, -800, -350 + (k + 1) * 70, -840)
        sc.close(); c.save(); c.clipPath(sc, doAntiAlias=True)
        for k in range(-5, 6): c.drawRect(skia.Rect(k * 70 - 18, -850, k * 70 + 18, -790), fp('#C2564A'))
        c.restore(); c.drawPath(sc, ink(LW * .5))


def _saturator_front(c, t, o):
    """Front view (ref: the man behind the cart, soda.rar 2nd upload): long blue cart seen from the customer's side, three
    syrup cylinders at the left, the soda tap in the middle, a siphon bottle and a tray of glasses at the right, a flat
    striped awning on four poles. The seller is a cast member standing behind it (smaller y)."""
    c.drawOval(skia.Rect(-420, -16, 420, 22), fp((0, 0, 0), 70, blur=12))
    for wx in (-300.0, 300.0):  # wheels at the ends, under small arched fenders
        circ(c, wx, -70, 70, '#2E2C28', LW * .6); circ(c, wx, -70, 34, '#8A8478', LW * .35); circ(c, wx, -70, 10, '#3A3632', 0)
        fd = skia.Path(); fd.addArc(skia.Rect(wx - 92, -162, wx + 92, 22), 180, 180); c.drawPath(fd, ink(14 + LW, INK)); c.drawPath(fd, ink(14, '#5E7A8E'))
    rect(c, -400, -400, 400, -150, '#6A8496', LW * .8, r=6)
    line(c, -400, -232, 400, -232, 6, '#4E6878'); rect(c, -400, -168, 400, -140, '#4A4A44', LW * .5, r=4)
    for xx in (-280, -60, 160): line(c, xx, -400, xx, -232, 3, '#4E6878')
    for (rx_, ry_, rw_) in ((-330, -190, 40), (60, -360, 30), (300, -200, 34), (-140, -300, 22)): c.drawOval(skia.Rect(rx_ - rw_, ry_ - rw_ * .6, rx_ + rw_, ry_ + rw_ * .6), fp('#8A5A36', 70, blur=3))
    line(c, -20, -130, -20, -60, 8, '#4A4A44')  # stand leg
    hose = skia.Path(); hose.moveTo(-150, -400); hose.cubicTo(-120, -300, 90, -300, 140, -400); c.drawPath(hose, ink(9, '#3A3632')); c.drawPath(hose, ink(5, '#6A4A36'))
    rect(c, -430, -428, 430, -400, '#B8B8B0', LW * .6, r=4); c.drawRect(skia.Rect(-426, -426, 426, -418), fp('#E2E2DA', 160))
    for i, (cx_, col, lev) in enumerate(((-330, '#E08A90', .7), (-250, '#E8A64A', .6), (-170, '#E8CC5A', .65))):
        rect(c, cx_ - 30, -446, cx_ + 30, -428, '#9A9A92', LW * .4, r=4); rect(c, cx_ - 26, -590, cx_ + 26, -446, '#E8F0EE', LW * .45)
        c.drawRect(skia.Rect(cx_ - 24, -446 - 140 * lev, cx_ + 24, -448), fp(col, 225)); c.drawRect(skia.Rect(cx_ - 20, -580, cx_ - 12, -452), fp('#FFFFFF', 110))
        rect(c, cx_ - 32, -606, cx_ + 32, -590, '#9A9A92', LW * .4, r=4)
    line(c, -40, -428, -40, -540, 14, '#8A8A82'); line(c, -64, -540, -16, -540, 10, '#8A8A82'); line(c, -60, -540, -60, -510, 7, '#6A6A62'); line(c, -20, -540, -20, -512, 7, '#6A6A62')  # soda tap
    sy = skia.Path(); sy.moveTo(150, -428); sy.lineTo(150, -540); sy.quadTo(150, -580, 180, -590); sy.lineTo(200, -590); sy.quadTo(230, -580, 230, -540); sy.lineTo(230, -428); sy.close(); shape(c, sy, '#9AA0A0', LW * .5)  # siphon
    line(c, 180, -590, 180, -628, 10, '#6A6A62'); line(c, 180, -622, 150, -612, 6, '#6A6A62')
    rect(c, 260, -444, 400, -428, '#8A8A82', LW * .35, r=3)
    for k in range(5): _glass(c, 276 + k * 28, -444, 46, 24)
    if o.get('awning', True):
        for xx in (-400, -360, 360, 400): line(c, xx, -428, xx, -840, 9 + LW * .6, INK); line(c, xx, -428, xx, -840, 9, '#7A7A72')
        aw = skia.Path(); aw.addRect(skia.Rect(-440, -940, 440, -840))
        c.save(); c.clipPath(aw); c.drawRect(skia.Rect(-450, -950, 450, -830), fp('#E8D0A0'))
        for k in range(-7, 8): c.drawRect(skia.Rect(k * 60 - 16, -950, k * 60 + 16, -830), fp('#C2564A'))
        c.restore(); c.drawPath(aw, ink(LW * .7)); line(c, -440, -846, 440, -846, 3, '#8A5A4A')


def ic_soda_glass(c, t, o):
    """A thick glass of pink (raspberry) soda water, bubbles rising (icon space, held: SNACKS)."""
    _glass(c, 0, 140, 280, 170, o.get('fill', '#E896A0'))
    for k in range(6):
        ph = (t * .9 + k / 6) % 1; c.drawCircle(-40 + k * 16, 130 - 150 * ph, 6, fp('#FFFFFF', int(200 * (1 - ph))))


ICONS.update(saturator=ic_saturator, soda_glass=ic_soda_glass)
GROUND.update({'saturator'})


def ic_cardboard_bit(c, t, o):
    """A torn piece of the red painted cardboard (the end of the episode, held in the hand)."""
    p = skia.Path(); p.moveTo(-120, -60); p.lineTo(90, -90); p.lineTo(110, -20); p.lineTo(130, 40); p.lineTo(40, 70); p.lineTo(-30, 50); p.lineTo(-110, 80); p.lineTo(-140, 10); p.close()
    shape(c, p, CARD, LW * .7)
    e = skia.Path(); e.moveTo(-110, 80); e.lineTo(-140, 10); e.lineTo(-128, 6); e.lineTo(-98, 74); e.close(); c.drawPath(e, fp(CARD_RAW))  # raw torn edge
    c.drawRect(skia.Rect(-80, -70, 60, -50), fp(shade(CARD, 1.18), 160))
    c.drawLine(-60, -10, 60, -30, ink(14, TAPE, 220))


ICONS.update(cardboard_bit=ic_cardboard_bit)


def ic_carnations(c, t, o):
    """1. 12. (user: give the women a flower here and there in the parade): three red carnations with long stems and a sprig
    of asparagus fern, the stems wrapped in a twist of white paper (held: SNACKS, grip at the paper)."""
    for (dx, dy, a) in ((-46, -210, -.25), (6, -240, 0.0), (52, -200, .28)):
        line(c, 0, 60, dx, dy + 30, 7, '#4E7A3A')
        _flower(c, dx, dy, 36, '#C8323E' if dx != 6 else '#D8443E', a)
    for k in range(5): line(c, 10, 20, 70 + k * 6, -120 - k * 22, 3, '#6E9A4A')
    pp = skia.Path(); pp.moveTo(-40, -30); pp.lineTo(40, -40); pp.lineTo(18, 90); pp.lineTo(-10, 92); pp.close(); shape(c, pp, '#F2EEE4', LW * .5)
    c.drawLine(-30, -24, 14, 84, ink(2, '#C8C0AE'))


ICONS.update(carnations=ic_carnations)
