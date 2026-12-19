"""Behind the Curtain, Tempelhof 78 (15 Dec 2026): six side-on sets for the LOT 165 hijacking, August 1978, drawn from
Muse's references (zip "Tempelhof78_reference_vsechny", his word 15 Dec 13:25). berlin_* scale: floor line y 1050,
320 px per metre (a 1.75 m adult ~560 px, door 2.05 m = 656 px, seat 0.45 m). Colour: bright and saturated (his note).

Sets (o = the row's set options; every set takes time and seed)
  "cabin78"   Tu-134 cabin seen across the aisle: the far row of seats in profile facing right (the nose is right), oval
              windows in the curved fuselage wall, hat rack, reading lights, red carpet. Heads of seated passengers show
              over the seat backs. o: full (0..1 share of taken seats, default .85), empty ("5,7": rows left free for a
              figure), first (number of the leftmost row, default 3), door (bool: cockpit door on the right edge),
              door_open (bool), time (day default: light through the windows).
              Row n stands at x = 260 + (n - first) * 256 (pitch 0.8 m); info rows {n: seat x}, seat 906.
  "cockpit78" Tu-134 flight deck side-on (measured 16 Dec: eye CK_EYE, glareshield 17 deg below it): door to the cabin left, the captain's seat in profile facing
              right, the control column, the main panel with round gauges, the slanted windscreen with sky, the glazed
              navigator's nose below it, overhead switch panel, a hand microphone on its cord. o: time, clouds (bool).
  "hall78"    Tempelhof check-in hall: pale stone wall with tall windows between pilasters, wooden benches, a wall
              clock, polished stone floor with window light. Outside the glass: the apron, a parked airliner tail and
              (o buses) two buses. o: time (day default), buses (bool), benches (int, default 3).
  "market78"  Sopot flea market: a stall under a canvas awning, a cloth-covered table 0.8 m with coins, clocks, jugs and
              (o pistol) an old pistol, a crate, more stalls and townhouses behind, cobbles. o: time (day), pistol (bool).
  "train78"   Train compartment along the window: two facing benches (left faces right, right faces left), a fold-down
              table under the window, luggage racks with cases, wood panels, fields and trees outside. o: time (day),
              cases (int 0..4).
  "sky78"     The Tu-134 in flight, big in the frame, with 0..2 MiG-21s beside it (o fighters, turn).
  "airport78" Gdańsk airport hall: customs counter and / or ticket desk (o desk), glass front with a parked Tu-134.
  "cell78"    Prison cell: painted walls, a barred window high up with a light shaft, an iron bunk bed, a sink, a steel
              door with a closed hatch on the right. o: time (day: sun shaft; night: a lamp).
All drawings are generic, no real people, no insignia, no text."""
import math
import random
import skia
from .kit import *
from . import look as LK
from . import curtain_sets as CS
from .sets import SETS, SEATS, SEAT_SPANS

PPM = 320.0
FLOOR = 1050
SEAT_Y = FLOOR - 0.45 * PPM          # 906
M = lambda m: m * PPM                 # metres -> px


def _tday(o, default='day'):
    t = o.get('time', default)
    return t if t in CS.SKY else default


def _light_amb(time, day='#F4EEE2'):
    return day if time == 'day' else CS.AMB.get(time, day)


def _clouds(c, rnd, y0, y1, n=6, col='#FFFFFF', a=200):
    for _ in range(n):
        x = rnd.uniform(-200, W + 200); y = rnd.uniform(y0, y1); w = rnd.uniform(220, 520)
        for k in range(3):
            c.drawOval(skia.Rect(x - w / 2 + k * w * .22, y - 30 - k * 8, x - w / 4 + k * w * .3, y + 24), fp(col, a))


def _hair_head(c, x, y, r, rnd):
    hair = rnd.choice(['#2A1E16', '#5A3A22', '#8A5A2E', '#C99A4E', '#3A3A3A', '#9A9088', '#6A2E1E'])
    skin = rnd.choice(['#F1C9A5', '#E8B890', '#F6D5B8', '#D9A07A'])
    c.drawCircle(x, y, r, fp(skin)); c.drawCircle(x, y, r, ink(LW * .45))
    p = skia.Path(); p.addArc(skia.Rect(x - r, y - r, x + r, y + r), 150, 230); p.close(); shape(c, p, hair, LW * .45)


# ---------------------------------------------------------------- cabin78
def _seat_profile(c, x, base, back, cush, cloth, face=1):
    """One airline seat in profile, the passenger faces +x when face = 1. x = front edge of the cushion. Chunky 1970s seat:
    0.5 m deep cushion, 0.2 m thick back to 1.12 m, white headrest cloth, armrest, two legs on a floor rail."""
    f = face; bx = x - f * M(.5)
    line(c, x - f * M(.1), SEAT_Y + 20, x - f * M(.12), FLOOR - 8, 11, '#3E434A'); line(c, bx + f * M(.1), SEAT_Y + 20, bx + f * M(.08), FLOOR - 8, 11, '#3E434A')
    line(c, x - f * M(.16), FLOOR - 9, bx + f * M(.02), FLOOR - 9, 8, '#3E434A')
    rect(c, min(bx, x), SEAT_Y - 18, max(bx, x) + 6, SEAT_Y + 34, cush, LW * .7, r=16)
    top = FLOOR - M(1.12); bw = M(.2)
    c.save(); c.translate(bx, SEAT_Y + 20); c.rotate(-f * 8)
    rect(c, -bw / 2 - f * 10, -(SEAT_Y + 20 - top), bw / 2 - f * 10, 10, back, LW * .8, r=24)
    rect(c, -bw / 2 - f * 6, -(SEAT_Y + 20 - top) + 6, bw / 2 - f * 14, -(SEAT_Y + 20 - top) + 74, cloth, LW * .5, r=16)
    c.restore()
    rect(c, min(bx, x - f * M(.1)), SEAT_Y - 80, max(bx, x - f * M(.1)), SEAT_Y - 58, shade(back, .78), LW * .5, r=10)
    return bx, top


def set_cabin78(c, o):
    time = _tday(o); rnd = random.Random(int(o.get('seed', 165))); lights = []
    first = int(o.get('first', 3)); full = float(o.get('full', .85))
    empty = {int(x) for x in str(o.get('empty', '')).replace(';', ',').split(',') if x.strip().isdigit()}
    # fuselage wall: cream panels, curving in to the ceiling
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#EFE4C8'))
    c.drawRect(skia.Rect(-900, -600, W + 900, 120), fp('#DCCFAE'))
    p = skia.Path(); p.moveTo(-900, 120); p.lineTo(W + 900, 120); p.lineTo(W + 900, 250); p.quadTo(W / 2, 300, -900, 250); p.close(); shape(c, p, '#E6DABA', LW * .6)
    # dado band and lower wall
    c.drawRect(skia.Rect(-900, FLOOR - M(.62), W + 900, FLOOR), fp('#C9B68C')); line(c, -900, FLOOR - M(.62), W + 900, FLOOR - M(.62), LW * .5)
    # windows: Tu-134 round-ish ovals, sill 1.0 m, 0.38 m high, one per 0.8 m
    sky0, sky1 = CS.SKY[time]
    for k in range(-1, 9):
        wx = 120 + k * 256; wy0, wy1 = FLOOR - M(1.42), FLOOR - M(1.02)
        rect(c, wx - 46, wy0 - 16, wx + 46, wy1 + 16, '#D6C9A6', LW * .5, r=40)
        p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(wx - 34, wy0, wx + 34, wy1), 34, 34))
        c.save(); c.clipPath(p, doAntiAlias=True); c.drawRect(skia.Rect(wx - 40, wy0, wx + 40, wy1), sp(linear(0, wy0, 0, wy1, [hx(sky0), hx(sky1)])))
        if time == 'day': c.drawOval(skia.Rect(wx - 30 + (k % 3) * 8, wy1 - 40, wx + 40, wy1 - 18), fp('#FFFFFF', 210))
        c.restore(); c.drawPath(p, ink(LW * .6))
        if time == 'day': lights.append(('pool', wx, wy1 + 120, 220, .35))
    # hat rack (open shelf with a lip) and the reading-light strip under it
    rect(c, -900, 300, W + 900, 372, '#D2C39C', LW * .7); rect(c, -900, 372, W + 900, 396, '#B9A87E', LW * .5)
    for k in range(-1, 9):
        lx = 140 + k * 256; c.drawCircle(lx, 384, 7, fp('#FFF2B8')); circ(c, lx + 40, 384, 6, '#7A7464', LW * .3)
    for k in range(5):  # coats and bags on the rack
        bx = rnd.uniform(0, W); rect(c, bx, 262, bx + rnd.uniform(90, 170), 300, rnd.choice(['#8A3A2E', '#3A5A7A', '#7A6A3A', '#5A3A5A']), LW * .5, r=10)
    exit_ = str(o.get('door', '')).strip().lower() == 'exit' and __import__('os').environ.get('RM_EXITDOOR_OLD') != '1'
    ex_rect = None
    if exit_:
        # 16. 12. 2026 (tempelhof78 row 83 "Kurt opens the door and throws the pistol onto the tarmac": the cockpit door at the
        # frame edge read as a dark strip, his 10:06 "nebudeme pouštět něco, co víme že umíme líp"): door=exit = the open
        # passenger door in the far wall, daylight, the Tempelhof apron below the horizon, the door panel swung out; no seat
        # in front of it. door_x = its centre (default 1560). Size 0.8 x 1.75 m is an estimate (no measured Tu-134 drawing).
        # RM_EXITDOOR_OLD=1 = door=exit is read as door=1 (the cockpit door).
        dxc = float(o.get('door_x', 1560)); ew, eh = M(.8), M(1.75)
        ex0, ex1, ey0, ey1 = dxc - ew / 2, dxc + ew / 2, FLOOR - eh, FLOOR
        rect(c, ex0 - 34, ey0 - 34, ex1 + 34, ey1, '#D6C9A6', LW * .7, r=46)  # the frame and its seal
        op = skia.Path(); op.addRRect(skia.RRect.MakeRectXY(skia.Rect(ex0, ey0, ex1, ey1), 40, 40))
        c.save(); c.clipPath(op, doAntiAlias=True)
        hy_ = FLOOR - M(1.05)  # horizon: the eye looks out level from ~2.5 m above the apron, so the apron fills the lower part
        c.drawRect(skia.Rect(ex0, ey0, ex1, hy_), sp(linear(0, ey0, 0, hy_, [hx(sky0), hx(sky1)])))
        if time == 'day':
            for k in range(2): c.drawOval(skia.Rect(ex0 + 20 + k * 110, ey0 + 60 + k * 70, ex0 + 150 + k * 110, ey0 + 100 + k * 70), fp('#FFFFFF', 220))
        c.drawRect(skia.Rect(ex0, hy_, ex1, ey1 + 10), fp('#9A9C98'))  # the apron
        rect(c, ex0 - 10, hy_ - 46, ex1 + 10, hy_ + 4, '#C9BFA8', LW * .4)  # the long terminal building on the horizon
        for k in range(8): c.drawRect(skia.Rect(ex0 + 6 + k * 34, hy_ - 34, ex0 + 26 + k * 34, hy_ - 14), fp('#4A5866'))
        c.drawRect(skia.Rect(ex0 - 10, hy_ - 58, ex1 + 10, hy_ - 46), fp('#7E8890'))
        for k in range(3): line(c, ex0 + 20 + k * 90, hy_ + 60 + k * 50, ex0 + 70 + k * 100, hy_ + 60 + k * 50, 7, '#E8C640')  # apron lines
        c.drawRect(skia.Rect(ex0, hy_ + 2, ex1, ey1), sp(linear(0, hy_, 0, ey1, [hx('#9A9C98'), hx('#7C807E')])))
        for k in range(3): line(c, ex0 + 10 + k * 96, hy_ + 70 + k * 60, ex0 + 80 + k * 96, hy_ + 70 + k * 60, 7, '#E8C640')
        # the door panel swung out and forward: its inner face, seen edge-on in perspective at the right side
        pp = skia.Path(); pp.moveTo(ex1 - 70, ey0 + 20); pp.lineTo(ex1 + 4, ey0 - 10); pp.lineTo(ex1 + 4, ey1 + 10); pp.lineTo(ex1 - 70, ey1 - 30); pp.close()
        shape(c, pp, '#E2D6B6', LW * .6); circ(c, ex1 - 34, ey0 + 170, 16, '#C9E0EE', LW * .3)
        c.restore(); c.drawPath(op, ink(LW * 1.1))
        line(c, ex0 - 58, ey0 + 120, ex0 - 58, ey0 + 380, 12, '#8A8A86')  # grab handle beside the door
        lights.append(('pool', dxc, FLOOR + 90, 320, .55)); ex_rect = (ex0, ey0, ex1, ey1)
    # seats and heads
    rows = {}; back_c, cush_c = '#2E8C9E', '#257A8A'
    n_rows = 9
    for i in range(n_rows):
        n = first + i; x = 260 + i * 256 + M(.52)            # front edge of the cushion
        if ex_rect is not None and x > ex_rect[0] - M(.15) and x - M(.6) < ex_rect[2] + M(.1): continue  # no seat in front of the open door
        bx, top = _seat_profile(c, x, None, back_c, cush_c, '#F7F4EC')
        rows[n] = int(bx + M(.2))
        if n not in empty and rnd.random() < full:
            hxp = bx + M(.2); hy = top + 30
            if __import__('os').environ.get('RM_CABINLEGS_OLD') != '1':  # 18 Dec 2026 (his 17 Dec 01:57 "Postavy v letadle nemají ani nohy
                # naznačené"): thigh along the cushion, knee past its front edge, shin to the floor, a shoe; under the torso
                tr = ['#2E3440', '#4A3E34', '#3A4A5A', '#5A5248', '#22262C'][n % 5]; ky = SEAT_Y - 34; kx = x + 18  # not rnd: seats, heads and colours stay as before
                for w_, col_ in ((LW * .9, INK), (0, tr)):  # outline, then the cloth
                    line(c, hxp + 6, SEAT_Y - 40, kx, ky, 58 + w_, col_); line(c, kx, ky, x + 34, FLOOR - 30, 48 + w_, col_)
                c.drawOval(skia.Rect(x + 14, FLOOR - 42, x + 92, FLOOR - 10), fp('#1E1A18')); c.drawOval(skia.Rect(x + 14, FLOOR - 42, x + 92, FLOOR - 10), ink(LW * .4))
            p = skia.Path(); p.moveTo(hxp - 50, hy + 160); p.lineTo(hxp - 46, hy + 70); p.quadTo(hxp, hy + 40, hxp + 52, hy + 74); p.lineTo(hxp + 60, hy + 160); p.close()
            shape(c, p, rnd.choice(['#B0503A', '#3A6A9A', '#D8A23A', '#5A7A3A', '#7A4A7A', '#C8C0B0', '#2E6A5A']), LW * .6)
            _hair_head(c, hxp + 4, hy, 42, rnd)
    # aisle carpet (camera side)
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#B4403A'))
    for k in range(-4, 30): line(c, k * 90, FLOOR + 20, k * 90 + 60, H + 40, 3, '#9C3430')
    line(c, -900, FLOOR, W + 900, FLOOR, LW)
    doors = [ex_rect] if ex_rect is not None else []
    if o.get('door', False) and ex_rect is None:  # cockpit bulkhead on the right
        dx0, dx1, dtop = W - 260, W - 260 + M(.6), FLOOR - M(1.85)
        rect(c, dx0 - 40, 120, W + 900, FLOOR, '#D8CBA6', LW)
        if o.get('door_open', True):
            rect(c, dx0, dtop, dx1, FLOOR, '#2C3440', LW); rect(c, dx0 + 20, dtop + 60, dx1 - 20, dtop + 220, '#8AB0D0', LW * .4)
        else:
            rect(c, dx0, dtop, dx1, FLOOR, '#C4B48C', LW); circ(c, dx0 + 30, dtop + M(1.0), 10, '#8A8A8A', LW * .3)
        doors.append((dx0, dtop, dx1, FLOOR))
    spots = [(rows[n], FLOOR) for n in sorted(rows)][::2]
    return dict(floor=FLOOR, ambient=_light_amb(time), lights=lights, spots=spots, seat=SEAT_Y, rows=rows, doors=doors,
                motes='#FFF1C8' if time == 'day' else None)


# ---------------------------------------------------------------- cockpit78
def _gauge(c, x, y, r, rnd):
    circ(c, x, y, r, '#1E2228', LW * .4); c.drawCircle(x, y, r * .78, fp('#2A3038'))
    for k in range(8):
        a = k * math.pi / 4; line(c, x + r * .6 * math.cos(a), y + r * .6 * math.sin(a), x + r * .74 * math.cos(a), y + r * .74 * math.sin(a), 2, '#E8E8E0')
    a = rnd.uniform(0, 2 * math.pi); line(c, x, y, x + r * .62 * math.cos(a), y + r * .62 * math.sin(a), 3, '#F4B030')


def _set_cockpit78_old(c, o):
    time = _tday(o); rnd = random.Random(int(o.get('seed', 134))); lights = []
    # sky behind the windscreen
    CS._sky(c, time, FLOOR)
    if o.get('clouds', True): _clouds(c, rnd, 200, 640, 7, '#FFFFFF', 190 if time == 'day' else 70)
    # the flight-deck shell: grey-green walls with the windscreen frame cut out
    shell = '#7A8C84'
    p = skia.Path(); p.setFillType(skia.PathFillType.kEvenOdd)
    p.addRect(skia.Rect(-900, -600, W + 900, H + 600))
    ws = [(1180, 250), (1820, 150), (1960, 560), (1300, 560)]          # windscreen, slanted
    p.moveTo(*ws[0]); [p.lineTo(*q) for q in ws[1:]]; p.close()
    nose = [(1420, 800), (2000, 760), (2000, FLOOR), (1520, FLOOR)]    # glazed navigator's nose, lower right
    p.moveTo(*nose[0]); [p.lineTo(*q) for q in nose[1:]]; p.close()
    c.drawPath(p, fp(shell)); c.drawPath(p, ink(LW))
    line(c, 1500, 214, 1630, 560, 16, '#4E5A56')                          # windscreen post
    for xx in (1600, 1780): line(c, xx, 790, xx + 30, FLOOR, 12, '#4E5A56')  # nose glazing bars
    c.drawRect(skia.Rect(1420, 800, 2000, FLOOR), fp('#9CC8E0', 70))
    # overhead switch panel
    rect(c, 300, -40, 1300, 150, '#5E6A66', LW * .7)
    for k in range(30): rect(c, 330 + (k % 15) * 62, 20 + (k // 15) * 60, 350 + (k % 15) * 62, 50 + (k // 15) * 60, '#D8D4C4', LW * .3, r=4)
    # main instrument panel and glareshield
    rect(c, 1120, 540, 1460, 590, '#3A403E', LW * .7, r=10)
    rect(c, 1140, 590, 1440, 860, '#4E5652', LW * .8)
    for k in range(12): _gauge(c, 1185 + (k % 4) * 72, 640 + (k // 4) * 72, 30, rnd)
    rect(c, 1160, 860, 1420, 900, '#3A403E', LW * .5)
    # throttle pedestal
    rect(c, 1060, 860, 1160, FLOOR, '#5A625E', LW * .6)
    for k in range(3): line(c, 1080 + k * 26, 860, 1070 + k * 26, 800, 8, '#2A2E30'); circ(c, 1070 + k * 26, 796, 10, '#E8E0C8', LW * .3)
    # control column with the yoke (captain's)
    line(c, 1050, FLOOR - 6, 1080, 760, 22, '#3A3E40'); rect(c, 1040, 720, 1120, 770, '#2A2E30', LW * .6, r=18)
    line(c, 1060, 720, 1060, 690, 14, '#2A2E30'); line(c, 1100, 720, 1100, 690, 14, '#2A2E30')
    # captain's seat in profile, facing right
    rect(c, 760, SEAT_Y - 10, 1010, SEAT_Y + 40, '#6A4A3A', LW * .7, r=14)
    p = skia.Path(); p.moveTo(770, SEAT_Y + 10); p.lineTo(800, FLOOR - M(1.22)); p.quadTo(760, FLOOR - M(1.3), 720, FLOOR - M(1.2)); p.lineTo(720, SEAT_Y + 20); p.close()
    shape(c, p, '#7A5444', LW * .8)
    rect(c, 830, SEAT_Y - 90, 990, SEAT_Y - 70, '#5A3E30', LW * .5, r=8)                      # armrest
    line(c, 880, SEAT_Y + 40, 880, FLOOR - 8, 16, '#3A3E40'); rect(c, 780, FLOOR - 20, 980, FLOOR - 4, '#3A3E40', LW * .4)
    # hand microphone hanging on its curly cord
    p = skia.Path(); p.moveTo(1130, 590);
    for k in range(10): p.quadTo(1140 + (k % 2) * 16, 610 + k * 12, 1132, 616 + k * 12)
    c.drawPath(p, ink(3, '#1E1E1E')); rect(c, 1116, 734, 1150, 790, '#2A2A2A', LW * .4, r=12)
    # left bulkhead with the open door to the cabin (0.6 x 1.85 m)
    dx0, dx1, dtop = 80, 80 + M(.6), FLOOR - M(1.85)
    rect(c, -900, -600, dx0, FLOOR, '#8A9A92', LW); rect(c, dx1, -600, 300, FLOOR, '#8A9A92', LW)
    rect(c, dx0, dtop, dx1, FLOOR, '#EFE4C8', LW)
    for k in range(3): rect(c, dx0 + 20, dtop + 120 + k * 150, dx1 - 20, dtop + 200 + k * 150, '#2E8C9E', LW * .4, r=14)   # seat backs beyond
    poly(c, [(dx1, dtop), (dx1 + 80, dtop + 30), (dx1 + 80, FLOOR - 20), (dx1, FLOOR)], '#B8AA84', LW * .6)                 # the door leaf, open
    # floor
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#4A524E')); line(c, -900, FLOOR, W + 900, FLOOR, LW)
    lights.append(('pool', 1500, 420, 520, .45))
    return dict(floor=FLOOR, ambient=_light_amb(time, '#EEF2F0'), lights=lights, seat=SEAT_Y,
                spots=[(dx0 + 100, FLOOR), (600, FLOOR), (880, FLOOR)], doors=[(dx0, dtop, dx1, FLOOR)], seat_x=880, yoke=(1080, 745))


# 15. 12. 2026 (his 23:14 "spíš diagram než obrázek", 23:18 "Jo"): cockpit78 redrawn as a picture. RM_COCKPIT78_OLD=1 = old.
_CK_SKY = dict(day=('#5E9ED6', '#BFE0F2'), dawn=('#7E8794', '#E2C9A8'), dusk=('#4A4A78', '#E0A27E'), night=('#0E1424', '#26304A'))


def _dial(c, x, y, r, rnd, face='#20262C', needle='#F4B030', ticks=10):
    """A round instrument: bezel, dark face with ticks, one needle, a glass glint."""
    c.drawCircle(x + r * .12, y + r * .16, r * 1.08, fp('#000000', 60))
    circ(c, x, y, r * 1.08, '#5A6260', LW * .5); circ(c, x, y, r * .9, face, LW * .3)
    for k in range(ticks):
        a = -math.pi * 1.25 + k * math.pi * 1.5 / (ticks - 1)
        line(c, x + r * .62 * math.cos(a), y + r * .62 * math.sin(a), x + r * .8 * math.cos(a), y + r * .8 * math.sin(a), max(1.5, r * .06), '#EDEBE0')
    a = rnd.uniform(-math.pi * 1.2, math.pi * .2)
    line(c, x, y, x + r * .66 * math.cos(a), y + r * .66 * math.sin(a), max(2.5, r * .1), needle); c.drawCircle(x, y, r * .1, fp('#EDEBE0'))
    p = skia.Path(); p.addArc(skia.Rect(x - r * .7, y - r * .7, x + r * .7, y + r * .7), 200, 70); c.drawPath(p, ink(max(2, r * .09), '#FFFFFF', 90))


def _set_cockpit78_v2(c, o):
    """cd29b5e (15. 12. 23:40), rejected by him 23:47: glareshield above the pilot's eyes. RM_COCKPIT78M_OLD=1."""
    time = _tday(o); rnd = random.Random(int(o.get('seed', 134))); lights = []; day = time == 'day'
    CS._sky(c, time, FLOOR)                                               # far plane (multiplane hit)
    s0, s1 = _CK_SKY[time]
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), sp(linear(0, 120, 0, 760, [hx(s0), hx(s1)])))
    if day:
        c.drawCircle(1840, 170, 420, sp(radial(1840, 170, 420, [hx('#FFF6D8', 230), hx('#FFF6D8', 0)])))
        c.drawCircle(1840, 170, 70, fp('#FFFBEA', 235))
    if o.get('clouds', True): _clouds(c, rnd, 380, 700, 6, '#FFFFFF', 210 if day else 60)
    # ---- shell: wall with the windscreen and the lower side window cut out (even-odd; kept under set_soft)
    wall = '#6E978E'
    ws = [(1250, 330), (1700, 236), (1790, 610), (1320, 610)]
    side = [(1620, 700), (1980, 680), (1980, 960), (1640, 960)]
    p = skia.Path(); p.setFillType(skia.PathFillType.kEvenOdd); p.addRect(skia.Rect(-900, -600, W + 900, FLOOR))
    for q in (ws, side):
        p.moveTo(*q[0]); [p.lineTo(*pt) for pt in q[1:]]; p.close()
    c.drawPath(p, sp(linear(0, 200, 0, FLOOR, [hx(shade(wall, .82)), hx(wall), hx(shade(wall, .9))], [0, .55, 1])))
    # padded wall panels with seams and rivets (volume)
    for x0 in range(300, 1240, 230):
        for (y0_, y1_) in ((330, 560), (580, 820)):
            rect(c, x0 + 10, y0_, x0 + 210, y1_, shade(wall, 1.03), LW * .25, r=18)
            c.drawRect(skia.Rect(x0 + 14, y1_ - 26, x0 + 206, y1_ - 4), fp('#000000', 22))
    for x0 in range(300, 1240, 115): c.drawCircle(x0, 300, 4, fp(shade(wall, .6)))
    c.drawPath(p, ink(LW))
    # window frames: thick posts and sills
    for q in (ws, side):
        pp = skia.Path(); pp.moveTo(*q[0]); [pp.lineTo(*pt) for pt in q[1:]]; pp.close(); c.drawPath(pp, ink(26, '#3E4A48')); c.drawPath(pp, ink(LW * .6))
    line(c, 1478, 284, 1556, 610, 24, '#3E4A48'); line(c, 1478, 284, 1556, 610, LW * .4)
    line(c, 1800, 690, 1812, 960, 18, '#3E4A48')
    # ---- ceiling, darker, curving down to the windscreen, with the overhead switch panel
    cp = skia.Path(); cp.moveTo(-900, -600); cp.lineTo(W + 900, -600); cp.lineTo(W + 900, 150); cp.lineTo(1760, 210)
    cp.quadTo(1200, 300, 300, 268); cp.lineTo(-900, 268); cp.close(); shape(c, cp, '#3E4A4A', LW)
    for x0 in range(-200, 1700, 160): line(c, x0, 268 - (x0 > 300) * 10, x0 + 30, -100, 3, '#2E3838')
    rect(c, 560, 170, 1180, 262, '#2C3434', LW * .7, r=12)
    for k in range(24):
        sx = 590 + (k % 12) * 48; sy = 190 + (k // 12) * 36
        rect(c, sx, sy, sx + 18, sy + 24, '#CFCBBB', LW * .25, r=4); c.drawCircle(sx + 9, sy + 6, 4, fp('#E2B040' if k % 5 == 0 else '#8A8A80'))
    # ---- floor, darker, with rails and the seat's shadow
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), sp(linear(0, FLOOR, 0, H, [hx('#3A4442'), hx('#2C3432')])))
    line(c, -900, FLOOR, W + 900, FLOOR, LW)
    for yy in (FLOOR + 14, FLOOR + 26): line(c, 600, yy, 1100, yy, 4, '#22282A')
    c.drawOval(skia.Rect(700, FLOOR - 14, 1120, FLOOR + 22), fp('#000000', 70, blur=10))
    # ---- left: bulkhead, door frame, open door with the cabin beyond (0.75 x 1.85 m)
    dx0, dx1, dtop = 170, 170 + M(.75), FLOOR - M(1.85)
    rect(c, -900, -600, 300 - 140, FLOOR, '#5E847C', LW)
    c.save(); dr = skia.Path(); dr.addRect(skia.Rect(dx0, dtop, dx1, FLOOR)); c.clipPath(dr, doAntiAlias=True)
    c.drawRect(skia.Rect(dx0, dtop, dx1, FLOOR), fp('#EFE4C8'))
    c.drawRect(skia.Rect(dx0, dtop, dx1, dtop + 70), fp('#D6C9A6'))
    c.drawRect(skia.Rect(dx0, FLOOR - 70, dx1, FLOOR), fp('#B4403A'))
    rect(c, dx0 + 120, dtop + 150, dx0 + 190, dtop + 260, '#D6C9A6', LW * .4, r=34)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(dx0 + 132, dtop + 162, dx0 + 178, dtop + 248), 23, 23), sp(linear(0, dtop + 162, 0, dtop + 248, [hx(s0), hx(s1)])))
    for bx in (dx0 - 10, dx0 + 130):
        rect(c, bx, dtop + 300, bx + 70, FLOOR - 150, '#2E8C9E', LW * .5, r=22); rect(c, bx + 4, dtop + 300, bx + 66, dtop + 360, '#F7F4EC', LW * .3, r=14)
        rect(c, bx - 60, FLOOR - 240, bx + 40, FLOOR - 180, '#257A8A', LW * .4, r=14)
    _hair_head(c, dx0 + 168, dtop + 288, 32, rnd)
    c.drawRect(skia.Rect(dx0, dtop, dx1, FLOOR), fp('#20303A', 50)); c.restore()
    rect(c, dx0 - 34, dtop - 34, dx0, FLOOR, '#4E726A', LW * .7); rect(c, dx1, dtop - 34, dx1 + 34, FLOOR, '#4E726A', LW * .7)
    rect(c, dx0 - 34, dtop - 34, dx1 + 34, dtop, '#4E726A', LW * .7)
    leaf = [(dx1 + 34, dtop - 10), (dx1 + 150, dtop + 40), (dx1 + 150, FLOOR - 6), (dx1 + 34, FLOOR)]
    poly(c, leaf, '#8FB0A6', LW * .8)
    rect(c, dx1 + 60, dtop + 120, dx1 + 130, dtop + 300, shade('#8FB0A6', 1.08), LW * .35, r=10)
    circ(c, dx1 + 126, dtop + M(1.0), 10, '#C8C0A8', LW * .3)
    # ---- captain's seat: aircraft seat in profile on a pedestal with rails, facing right
    rect(c, 820, SEAT_Y + 34, 960, FLOOR - 4, '#2E3434', LW * .6, r=8)
    rect(c, 740, FLOOR - 22, 1040, FLOOR - 2, '#22282A', LW * .4, r=6)
    rect(c, 750, SEAT_Y - 14, 1012, SEAT_Y + 44, '#6A4030', LW * .8, r=20)
    c.drawRect(skia.Rect(760, SEAT_Y + 22, 1006, SEAT_Y + 40), fp('#000000', 40))
    bk = skia.Path(); bk.moveTo(752, SEAT_Y + 20); bk.lineTo(706, 560); bk.quadTo(704, 520, 744, 516); bk.lineTo(820, 512)
    bk.quadTo(850, 512, 846, 548); bk.lineTo(836, SEAT_Y - 10); bk.close(); shape(c, bk, '#7A4A36', LW * .8)
    for yy in (640, 720, 800): line(c, 718 + (yy - 560) * -.06 + 10, yy, 836, yy, 3, '#5A3424')
    hr = skia.Path(); hr.addRRect(skia.RRect.MakeRectXY(skia.Rect(712, 470, 836, 560), 30, 30)); shape(c, hr, '#F2EEE2', LW * .6)
    rect(c, 846, SEAT_Y - 96, 1000, SEAT_Y - 70, '#4E2E22', LW * .5, r=12); line(c, 880, SEAT_Y - 70, 870, SEAT_Y - 14, 12, '#3A2A22')
    # ---- console from the floor, the main panel on it, glareshield hood
    con = skia.Path(); con.moveTo(1180, FLOOR); con.lineTo(1226, 860); con.lineTo(1600, 860); con.lineTo(1600, FLOOR); con.close()
    shape(c, con, '#465250', LW * .8)
    for yy in (920, 990): line(c, 1210 - (yy - 900) * .2, yy, 1590, yy, 3, '#343E3C')
    pan = skia.Path(); pan.moveTo(1210, 640); pan.lineTo(1610, 626); pan.lineTo(1600, 870); pan.lineTo(1226, 870); pan.close()
    shape(c, pan, '#39423F', LW * .9)
    for (gx, gy, gr) in ((1300, 712, 50), (1424, 708, 50), (1534, 706, 34), (1272, 816, 28), (1350, 820, 24), (1424, 818, 30), (1500, 812, 22), (1562, 790, 22)):
        _dial(c, gx, gy, gr, rnd)
    for k in range(6): rect(c, 1452 + k * 22, 842, 1466 + k * 22, 860, '#CFCBBB', LW * .2, r=3)
    for (lx, lc_) in ((1560, '#E8A030'), (1586, '#5CC870'), (1250, '#E04A30')): c.drawCircle(lx, 846 if lx > 1300 else 680, 7, fp(lc_))
    gl = skia.Path(); gl.moveTo(1186, 646); gl.quadTo(1190, 604, 1240, 600); gl.lineTo(1622, 586); gl.quadTo(1650, 590, 1640, 632); gl.close()
    shape(c, gl, '#252C2C', LW * .8)
    c.drawRect(skia.Rect(1214, 640, 1604, 664), fp('#000000', 70))
    # hand microphone on its hook and curly cord
    mp = skia.Path(); mp.moveTo(1218, 660)
    for k in range(9): mp.quadTo(1206 + (k % 2) * 18, 676 + k * 11, 1214, 682 + k * 11)
    c.drawPath(mp, ink(3, '#1E1E1E')); rect(c, 1196, 760, 1232, 816, '#2A2A2A', LW * .4, r=12)
    # ---- throttle quadrant (beside the seat) with four real levers
    rect(c, 1010, 840, 1150, FLOOR, '#3E4846', LW * .7, r=10)
    qd = skia.Path(); qd.addArc(skia.Rect(1000, 780, 1160, 940), 200, 140); c.drawPath(qd, ink(14, '#2A3230')); c.drawPath(qd, ink(LW * .4))
    for k, (ang, kc) in enumerate(((-118, '#1E1E1E'), (-104, '#1E1E1E'), (-92, '#C8C0A8'), (-80, '#C8C0A8'))):
        a = math.radians(ang + 18); bx_, by_ = 1070, 880; tx, ty = bx_ + 118 * math.cos(a), by_ + 118 * math.sin(a)
        line(c, bx_ + 40 * math.cos(a), by_ + 40 * math.sin(a), tx, ty, 9, '#7A807C'); line(c, bx_ + 40 * math.cos(a), by_ + 40 * math.sin(a), tx, ty, 2, INK)
        rect(c, tx - 14, ty - 9, tx + 14, ty + 9, kc, LW * .4, r=8)
    # ---- control column with a ram's-horn yoke (column from the floor in front of the console, yoke at the hands)
    line(c, 1236, FLOOR - 4, 1150, 790, 26, '#2E3434'); line(c, 1236, FLOOR - 4, 1150, 790, LW * .5)
    rect(c, 1206, FLOOR - 28, 1262, FLOOR - 2, '#22282A', LW * .4, r=8)
    c.save(); c.translate(1150, 780); c.scale(.62, .62); c.translate(-1112, -764)
    yk = skia.Path(); yk.moveTo(1052, 676); yk.quadTo(1036, 632, 1066, 628); yk.quadTo(1074, 700, 1100, 742)
    yk.quadTo(1112, 754, 1124, 742); yk.quadTo(1150, 700, 1158, 628); yk.quadTo(1188, 632, 1172, 676)
    yk.quadTo(1160, 760, 1112, 778); yk.quadTo(1064, 760, 1052, 676); yk.close(); shape(c, yk, '#232828', LW * 1.1)
    circ(c, 1112, 764, 18, '#5A6260', LW * .6); c.restore()
    # ---- light from the windscreen: a soft warm shaft over the seat and the panel
    if time != 'night':
        sh = skia.Path(); sh.moveTo(1250, 330); sh.lineTo(1790, 610); sh.lineTo(1160, FLOOR); sh.lineTo(620, FLOOR); sh.close()
        c.drawPath(sh, sp(linear(1520, 380, 860, FLOOR, [hx('#FFF0C0', 95 if day else 40), hx('#FFF0C0', 0)]), blur=30))
        lights += [('pool', 960, 700, 420, .5), ('pool', 1420, 740, 300, .45), ('pool', 1520, 420, 520, .5)]
    else:
        lights += [('pool', 1420, 740, 260, .4)]
    return dict(floor=FLOOR, ambient=_light_amb(time, '#E4EAE8'), lights=lights, seat=SEAT_Y,
                spots=[(dx0 + 120, FLOOR), (600, FLOOR), (880, FLOOR)], doors=[(dx0, dtop, dx1, FLOOR)], seat_x=880, yoke=(1112, 720))



# 16. 12. 2026 (his 23:52 cy-direct §2 5a, sketch "Jj" 02:17): cockpit78 measured. The seated figure (x 880, s .841) has
# its eye at ~(885, 641) (measured on story shot 68); the glareshield top lies 17 deg below the eye at 0.75 m (y ~715),
# the windscreen runs from the glareshield up above the head, the panel down to the knees, leg room with rudder pedals
# under it, the yoke between the knees and the panel, the throttle pedestal right of the seat (behind him side-on),
# the navigator's glazed nose ahead and below. RM_COCKPIT78M_OLD=1 = cd29b5e, RM_COCKPIT78_OLD=1 = the first drawing.
CK_EYE = (885, 641)


def set_cockpit78(c, o):
    env = __import__('os').environ
    if env.get('RM_COCKPIT78_OLD') == '1': return _set_cockpit78_old(c, o)
    if env.get('RM_COCKPIT78M_OLD') == '1': return _set_cockpit78_v2(c, o)
    time = _tday(o); rnd = random.Random(int(o.get('seed', 134))); lights = []; day = time == 'day'
    ex, ey = CK_EYE
    PX = ex + M(.75)                      # panel face x (eye to panel 0.75 m)
    GT = ey + round(M(.75) * math.tan(math.radians(17)))   # glareshield top, 17 deg below the eye (~714)
    KN = 885                              # knee height (seated figure)
    NX = 1330                             # front bulkhead: panel ends, the nose begins
    CS._sky(c, time, FLOOR)
    s0, s1 = _CK_SKY[time]
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR + 200), sp(linear(0, 120, 0, 900, [hx(s0), hx(s1)])))
    if day:
        c.drawCircle(1840, 170, 420, sp(radial(1840, 170, 420, [hx('#FFF6D8', 230), hx('#FFF6D8', 0)])))
        c.drawCircle(1840, 170, 70, fp('#FFFBEA', 235))
    if o.get('clouds', True): _clouds(c, rnd, 380, 820, 7, '#FFFFFF', 210 if day else 60)
    # ---- shell with holes: windscreen (glareshield up above the head, slanted back) and the navigator's nose glazing
    wall = '#6E978E'
    ws = [(1060, 400), (1250, 352), (NX + 6, GT - 8), (PX + 40, GT - 8)]
    nose = [(NX + 30, GT + 40), (1700, GT + 20), (1980, GT + 10), (1980, FLOOR + 120), (NX + 30, FLOOR + 120)]
    p = skia.Path(); p.setFillType(skia.PathFillType.kEvenOdd); p.addRect(skia.Rect(-900, -600, W + 900, FLOOR))
    for q in (ws, nose):
        p.moveTo(*q[0]); [p.lineTo(*pt) for pt in q[1:]]; p.close()
    c.drawPath(p, sp(linear(0, 200, 0, FLOOR, [hx(shade(wall, .82)), hx(wall), hx(shade(wall, .9))], [0, .55, 1])))
    c.save(); c.clipPath(p, doAntiAlias=True)
    for x0 in range(300, 1000, 230):
        for (y0_, y1_) in ((330, 560), (580, 820)):
            rect(c, x0 + 10, y0_, x0 + 210, y1_, shade(wall, 1.03), LW * .25, r=18)
            c.drawRect(skia.Rect(x0 + 14, y1_ - 26, x0 + 206, y1_ - 4), fp('#000000', 22))
    for x0 in range(300, 1240, 115): c.drawCircle(x0, 300, 4, fp(shade(wall, .6)))
    c.restore()
    c.drawPath(p, ink(LW))
    # window frames: thick posts, the windscreen centre post, the nose glazing bars
    for q in (ws, nose):
        pp = skia.Path(); pp.moveTo(*q[0]); [pp.lineTo(*pt) for pt in q[1:]]; pp.close(); c.drawPath(pp, ink(26, '#3E4A48')); c.drawPath(pp, ink(LW * .6))
    line(c, 1160, 376, 1236, GT - 8, 22, '#3E4A48'); line(c, 1160, 376, 1236, GT - 8, LW * .4)
    for bx in (1560, 1790):
        line(c, bx, GT + 26, bx + 30, FLOOR + 120, 16, '#3E4A48'); line(c, bx, GT + 26, bx + 30, FLOOR + 120, LW * .35)
    line(c, NX + 30, 930, 1980, 900, 12, '#3E4A48')
    # ---- ceiling curving down to the windscreen top, overhead switch panel (kept)
    cp = skia.Path(); cp.moveTo(-900, -600); cp.lineTo(W + 900, -600); cp.lineTo(W + 900, 150); cp.lineTo(1500, 230)
    cp.quadTo(1150, 290, 300, 268); cp.lineTo(-900, 268); cp.close(); shape(c, cp, '#3E4A4A', LW)
    for x0 in range(-200, 1500, 160): line(c, x0, 268 - (x0 > 300) * 10, x0 + 30, -100, 3, '#2E3838')
    rect(c, 560, 170, 1180, 262, '#2C3434', LW * .7, r=12)
    for k in range(24):
        sx = 590 + (k % 12) * 48; sy = 190 + (k // 12) * 36
        rect(c, sx, sy, sx + 18, sy + 24, '#CFCBBB', LW * .25, r=4); c.drawCircle(sx + 9, sy + 6, 4, fp('#E2B040' if k % 5 == 0 else '#8A8A80'))
    # ---- floor up to the front bulkhead; beyond it the nose floor lies lower (seen through the glazing)
    c.drawRect(skia.Rect(-900, FLOOR, NX + 30, H + 600), sp(linear(0, FLOOR, 0, H, [hx('#3A4442'), hx('#2C3432')])))
    line(c, -900, FLOOR, NX + 30, FLOOR, LW)
    for yy in (FLOOR + 14, FLOOR + 26): line(c, 600, yy, 1100, yy, 4, '#22282A')
    c.drawOval(skia.Rect(700, FLOOR - 14, 1120, FLOOR + 22), fp('#000000', 70, blur=10))
    # ---- left: bulkhead, door frame, open door with the cabin beyond (kept)
    dx0, dx1, dtop = 170, 170 + M(.75), FLOOR - M(1.85)
    rect(c, -900, -600, 300 - 140, FLOOR, '#5E847C', LW)
    c.save(); dr = skia.Path(); dr.addRect(skia.Rect(dx0, dtop, dx1, FLOOR)); c.clipPath(dr, doAntiAlias=True)
    c.drawRect(skia.Rect(dx0, dtop, dx1, FLOOR), fp('#EFE4C8'))
    c.drawRect(skia.Rect(dx0, dtop, dx1, dtop + 70), fp('#D6C9A6'))
    c.drawRect(skia.Rect(dx0, FLOOR - 70, dx1, FLOOR), fp('#B4403A'))
    rect(c, dx0 + 120, dtop + 150, dx0 + 190, dtop + 260, '#D6C9A6', LW * .4, r=34)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(dx0 + 132, dtop + 162, dx0 + 178, dtop + 248), 23, 23), sp(linear(0, dtop + 162, 0, dtop + 248, [hx(s0), hx(s1)])))
    for bx in (dx0 - 10, dx0 + 130):
        rect(c, bx, dtop + 300, bx + 70, FLOOR - 150, '#2E8C9E', LW * .5, r=22); rect(c, bx + 4, dtop + 300, bx + 66, dtop + 360, '#F7F4EC', LW * .3, r=14)
        rect(c, bx - 60, FLOOR - 240, bx + 40, FLOOR - 180, '#257A8A', LW * .4, r=14)
    _hair_head(c, dx0 + 168, dtop + 288, 32, rnd)
    c.drawRect(skia.Rect(dx0, dtop, dx1, FLOOR), fp('#20303A', 50)); c.restore()
    rect(c, dx0 - 34, dtop - 34, dx0, FLOOR, '#4E726A', LW * .7); rect(c, dx1, dtop - 34, dx1 + 34, FLOOR, '#4E726A', LW * .7)
    rect(c, dx0 - 34, dtop - 34, dx1 + 34, dtop, '#4E726A', LW * .7)
    leaf = [(dx1 + 34, dtop - 10), (dx1 + 150, dtop + 40), (dx1 + 150, FLOOR - 6), (dx1 + 34, FLOOR)]
    poly(c, leaf, '#8FB0A6', LW * .8)
    rect(c, dx1 + 60, dtop + 120, dx1 + 130, dtop + 300, shade('#8FB0A6', 1.08), LW * .35, r=10)
    circ(c, dx1 + 126, dtop + M(1.0), 10, '#C8C0A8', LW * .3)
    # ---- throttle pedestal right of the seat: on the far side, so drawn before the seat (his body covers most of it)
    rect(c, 930, 830, 1110, FLOOR - 2, '#3E4846', LW * .7, r=10)
    qd = skia.Path(); qd.addArc(skia.Rect(940, 770, 1100, 930), 200, 140); c.drawPath(qd, ink(14, '#2A3230')); c.drawPath(qd, ink(LW * .4))
    for k, (ang, kc) in enumerate(((-118, '#1E1E1E'), (-104, '#1E1E1E'), (-92, '#C8C0A8'), (-80, '#C8C0A8'))):
        a = math.radians(ang + 18); bx_, by_ = 1010, 870; tx, ty = bx_ + 104 * math.cos(a), by_ + 104 * math.sin(a)
        line(c, bx_ + 36 * math.cos(a), by_ + 36 * math.sin(a), tx, ty, 9, '#7A807C'); line(c, bx_ + 36 * math.cos(a), by_ + 36 * math.sin(a), tx, ty, 2, INK)
        rect(c, tx - 13, ty - 8, tx + 13, ty + 8, kc, LW * .4, r=8)
    # ---- captain's seat (kept)
    rect(c, 820, SEAT_Y + 34, 960, FLOOR - 4, '#2E3434', LW * .6, r=8)
    rect(c, 740, FLOOR - 22, 1040, FLOOR - 2, '#22282A', LW * .4, r=6)
    rect(c, 750, SEAT_Y - 14, 1012, SEAT_Y + 44, '#6A4030', LW * .8, r=20)
    c.drawRect(skia.Rect(760, SEAT_Y + 22, 1006, SEAT_Y + 40), fp('#000000', 40))
    bk = skia.Path(); bk.moveTo(752, SEAT_Y + 20); bk.lineTo(706, 560); bk.quadTo(704, 520, 744, 516); bk.lineTo(820, 512)
    bk.quadTo(850, 512, 846, 548); bk.lineTo(836, SEAT_Y - 10); bk.close(); shape(c, bk, '#7A4A36', LW * .8)
    for yy in (640, 720, 800): line(c, 718 + (yy - 560) * -.06 + 10, yy, 836, yy, 3, '#5A3424')
    hr = skia.Path(); hr.addRRect(skia.RRect.MakeRectXY(skia.Rect(712, 470, 836, 560), 30, 30)); shape(c, hr, '#F2EEE2', LW * .6)
    rect(c, 846, SEAT_Y - 96, 1000, SEAT_Y - 70, '#4E2E22', LW * .5, r=12); line(c, 880, SEAT_Y - 70, 870, SEAT_Y - 14, 12, '#3A2A22')
    # ---- front bulkhead below the nose glazing, rudder pedals hanging from under the panel (leg room left open)
    poly(c, [(NX - 20, KN), (NX + 30, KN), (NX + 30, FLOOR), (NX - 20, FLOOR)], '#465250', LW * .7)
    c.drawRect(skia.Rect(PX + 10, KN, NX - 20, FLOOR), fp('#000000', 46))
    for k, px_ in enumerate((PX - 30, PX + 6)):
        line(c, px_ + 70, KN + 4, px_ + 12, FLOOR - 40, 10, '#2E3434'); line(c, px_ + 70, KN + 4, px_ + 12, FLOOR - 40, LW * .35)
        poly(c, [(px_ - 22, FLOOR - 64), (px_ + 30, FLOOR - 52), (px_ + 26, FLOOR - 20), (px_ - 26, FLOOR - 30)], '#3A4240' if k else '#2A3030', LW * .5)
    # ---- main panel: from the glareshield down to the knees, face slanted back at the top
    pan = skia.Path(); pan.moveTo(PX + 6, GT + 10); pan.lineTo(NX, GT + 6); pan.lineTo(NX - 20, KN); pan.lineTo(PX + 22, KN); pan.close()
    shape(c, pan, '#39423F', LW * .9)
    for (gx, gy, gr) in ((PX + 62, GT + 56, 36), (PX + 146, GT + 54, 36), (PX + 222, GT + 52, 26),
                         (PX + 52, GT + 132, 22), (PX + 110, GT + 134, 20), (PX + 170, GT + 132, 24), (PX + 226, GT + 124, 18)):
        _dial(c, gx, gy, gr, rnd)
    for k in range(5): rect(c, PX + 90 + k * 20, KN - 22, PX + 104 + k * 20, KN - 8, '#CFCBBB', LW * .2, r=3)
    for (lx, ly, lc_) in ((PX + 196, KN - 16, '#E8A030'), (PX + 222, KN - 16, '#5CC870'), (PX + 24, GT + 22, '#E04A30')): c.drawCircle(lx, ly, 6, fp(lc_))
    # glareshield hood: top 17 deg below the eye, overhanging the panel face
    gl = skia.Path(); gl.moveTo(PX - 6, GT + 22); gl.quadTo(PX - 6, GT, PX + 30, GT - 2); gl.lineTo(NX + 4, GT - 6)
    gl.quadTo(NX + 22, GT - 2, NX + 14, GT + 20); gl.close(); shape(c, gl, '#252C2C', LW * .8)
    c.drawRect(skia.Rect(PX + 10, GT + 20, NX - 6, GT + 36), fp('#000000', 70))
    # hand microphone on its hook and curly cord, at the panel's left edge
    mp = skia.Path(); mp.moveTo(PX + 6, GT + 30)
    for k in range(8): mp.quadTo(PX - 6 + (k % 2) * 18, GT + 44 + k * 10, PX + 2, GT + 50 + k * 10)
    c.drawPath(mp, ink(3, '#1E1E1E')); rect(c, PX - 16, GT + 120, PX + 18, GT + 172, '#2A2A2A', LW * .4, r=12)
    # ---- control column from the floor between the knees and the panel, ram's-horn yoke at the hands
    yx, yy_ = 1080, 790
    line(c, PX - 10, FLOOR - 4, yx, yy_ + 10, 24, '#2E3434'); line(c, PX - 10, FLOOR - 4, yx, yy_ + 10, LW * .5)
    rect(c, PX - 38, FLOOR - 28, PX + 18, FLOOR - 2, '#22282A', LW * .4, r=8)
    c.save(); c.translate(yx, yy_); c.scale(.6, .6); c.translate(-1112, -764)
    yk = skia.Path(); yk.moveTo(1052, 676); yk.quadTo(1036, 632, 1066, 628); yk.quadTo(1074, 700, 1100, 742)
    yk.quadTo(1112, 754, 1124, 742); yk.quadTo(1150, 700, 1158, 628); yk.quadTo(1188, 632, 1172, 676)
    yk.quadTo(1160, 760, 1112, 778); yk.quadTo(1064, 760, 1052, 676); yk.close(); shape(c, yk, '#232828', LW * 1.1)
    circ(c, 1112, 764, 18, '#5A6260', LW * .6); c.restore()
    # ---- light from the windscreen: a soft warm shaft over the seat and the panel (kept, follows the new glass)
    if time != 'night':
        sh = skia.Path(); sh.moveTo(1060, 400); sh.lineTo(NX, GT); sh.lineTo(1160, FLOOR); sh.lineTo(560, FLOOR); sh.close()
        c.drawPath(sh, sp(linear(1200, 420, 800, FLOOR, [hx('#FFF0C0', 95 if day else 40), hx('#FFF0C0', 0)]), blur=30))
        lights += [('pool', 940, 700, 420, .5), ('pool', PX + 120, GT + 80, 260, .45), ('pool', 1220, 480, 420, .5)]
    else:
        lights += [('pool', PX + 120, GT + 80, 240, .4)]
    return dict(floor=FLOOR, ambient=_light_amb(time, '#E4EAE8'), lights=lights, seat=SEAT_Y,
                spots=[(dx0 + 120, FLOOR), (600, FLOOR), (880, FLOOR)], doors=[(dx0, dtop, dx1, FLOOR)], seat_x=880, yoke=(yx, yy_),
                eye=CK_EYE, glareshield=(PX, GT))


# ---------------------------------------------------------------- hall78
def _bus_far(c, x, y, k, col):
    rect(c, x, y - 120 * k, x + 420 * k, y - 20 * k, col, LW * .5, r=14 * k)
    for j in range(6): rect(c, x + 20 * k + j * 64 * k, y - 104 * k, x + 70 * k + j * 64 * k, y - 66 * k, '#2A3444', LW * .3)
    for wx in (x + 80 * k, x + 330 * k): circ(c, wx, y - 18 * k, 20 * k, '#222222', LW * .3)


def set_hall78(c, o):
    time = _tday(o); rnd = random.Random(int(o.get('seed', 1978))); lights = []
    sky0, sky1 = CS.SKY[time]
    # outside: sky, apron, a parked airliner tail, buses
    c.drawRect(skia.Rect(-900, -600, W + 900, 700), sp(linear(0, -100, 0, 700, [hx(sky0), hx(sky1)])))
    c.drawRect(skia.Rect(-900, 700, W + 900, FLOOR), fp('#A8A89C'))
    poly(c, [(1300, 700), (1360, 470), (1430, 470), (1440, 700)], '#E8E6E0', LW * .5)       # T-tail fin
    rect(c, 1290, 460, 1520, 486, '#E8E6E0', LW * .4); rect(c, 1370, 520, 1420, 560, '#C8342E', 0)
    rect(c, 900, 660, 1500, 720, '#E8E6E0', LW * .4, r=30)
    if o.get('buses', False):
        _bus_far(c, 200, 760, .9, '#E0A030'); _bus_far(c, 640, 770, .9, '#D8C84A')
    # the hall wall: stone pilasters, tall window bays (sill 0.6 m), mullions
    stone = '#E9DDBF'
    bays = list(range(-120, W + 200, 420))
    p = skia.Path(); p.setFillType(skia.PathFillType.kEvenOdd); p.addRect(skia.Rect(-900, -600, W + 900, FLOOR))
    for bx in bays: p.addRect(skia.Rect(bx + 70, -600, bx + 350, FLOOR - M(.6)))
    c.drawPath(p, fp(stone)); c.drawPath(p, ink(LW * .8))
    for bx in bays:
        for k in (1, 2, 3): line(c, bx + 70 + k * 70, -600, bx + 70 + k * 70, FLOOR - M(.6), 6, '#5E6266')
        for yy in range(-40, int(FLOOR - M(.6)), 130): line(c, bx + 70, yy, bx + 350, yy, 5, '#5E6266')
        rect(c, bx - 20, -600, bx + 70, FLOOR, '#DCCEAC', LW * .6)                             # pilaster
        rect(c, bx - 34, FLOOR - M(.3), bx + 84, FLOOR, '#CFC09C', LW * .5)
        lights.append(('pool', bx + 210, FLOOR + 40, 300, .4))
    c.drawRect(skia.Rect(-900, FLOOR - M(.6), W + 900, FLOOR - M(.6) + 22), fp('#CFC09C'))
    line(c, -900, FLOOR - M(.6), W + 900, FLOOR - M(.6), LW * .5)
    # a wall clock on the second pilaster (round face, no numerals)
    cx = bays[2] + 25; circ(c, cx, 300, 60, '#F6F2E6', LW * .7); line(c, cx, 300, cx + 10, 258, 6); line(c, cx, 300, cx + 36, 316, 5)
    # polished floor with window reflections
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#C8B48E'))
    for bx in bays: c.drawRect(skia.Rect(bx + 80, FLOOR + 4, bx + 340, H + 40), fp('#F2E8D0', 90))
    for k in range(-4, 30): line(c, -900, FLOOR + 24 + k * 30, W + 900, FLOOR + 24 + k * 30, 1.5, '#B8A47E')
    line(c, -900, FLOOR, W + 900, FLOOR, LW)
    # wooden benches (seat 0.45 m), the camera side of the hall
    seats = []
    for i in range(int(o.get('benches', 3))):
        x0 = 140 + i * 620; x1 = x0 + M(1.5)
        rect(c, x0, SEAT_Y - 14, x1, SEAT_Y + 10, '#A0602E', LW * .6, r=6)
        rect(c, x0, SEAT_Y - M(.48), x1, SEAT_Y - M(.36), '#A0602E', LW * .5, r=6)
        for xx in (x0 + 30, x1 - 40): rect(c, xx, SEAT_Y - M(.48), xx + 12, FLOOR - 4, '#5A3A20', LW * .3)
        seats.append((x0 + x1) / 2)
    return dict(floor=FLOOR, ambient=_light_amb(time), lights=lights, seat=SEAT_Y, benches=seats,
                spots=[(s, FLOOR) for s in seats], doors=[], motes='#FFF1C8' if time == 'day' else None)


# ---------------------------------------------------------------- market78
def _pistol_old(c, x, y, s=1.0):
    """An old revolver-shaped starter pistol lying on its side, muzzle right; origin = the table top under it."""
    c.save(); c.translate(x, y); c.scale(s, s)
    rect(c, -10, -34, 90, -20, '#3A3A3E', LW * .4, r=4)                       # barrel
    rect(c, -30, -44, 20, -14, '#4A4A50', LW * .4, r=6)                       # cylinder/frame
    poly(c, [(-34, -18), (-12, -18), (-26, 14), (-50, 10)], '#6A3E22', LW * .4)  # grip
    line(c, -12, -16, -4, -6, 3, '#2A2A2A'); c.restore()


def set_market78(c, o):
    time = _tday(o); rnd = random.Random(int(o.get('seed', 28))); lights = []
    CS._sky(c, time, 640)
    _clouds(c, rnd, 60, 260, 5, '#FFFFFF', 170)
    # townhouses behind (pastel, saturated)
    x = -200
    for col in ('#E8A87C', '#9CC8B8', '#E8D07A', '#C89AB8', '#8AB4D8', '#E8B890'):
        w = rnd.uniform(360, 460); CS.tenement(c, x, x + w, 700, .62, col, time, rnd.randint(0, 99), floors=3); x += w + 10
    # cobbles
    c.drawRect(skia.Rect(-900, 700, W + 900, H + 600), fp('#8E8A84'))
    for j in range(14):
        y = 700 + j * 26 + j * j * 1.4; w = 40 + j * 6
        xx = -900 - (j % 2) * w / 2
        while xx < W + 900:
            c.drawRoundRect(skia.Rect(xx + 3, y + 3, xx + w - 3, y + 22 + j * 2), 7, 7, fp(rnd.choice(['#A09A92', '#9A948A', '#A8A29A'])))
            xx += w
    # far stalls
    for fx, cl in ((60, '#D8563A'), (1500, '#3A8AB8')):
        rect(c, fx, 720, fx + 360, 830, '#E8DCC0', LW * .5)
        poly(c, [(fx - 30, 610), (fx + 390, 610), (fx + 370, 660), (fx - 10, 660)], cl, LW * .5)
        for xx in (fx, fx + 360): line(c, xx, 640, xx, 830, 6, '#5A3A20')
    # the main stall: canvas awning on poles, cloth-covered table 0.8 m
    tx0, tx1, ty = 520, 1380, FLOOR - M(.8)
    for xx in (tx0 - 20, tx1 + 20): line(c, xx, 330, xx, FLOOR, 14, '#6A4426')
    p = skia.Path(); p.moveTo(tx0 - 90, 300); p.lineTo(tx1 + 90, 300); p.lineTo(tx1 + 60, 400)
    for k in range(9, -1, -1): p.quadTo(tx0 - 60 + (tx1 - tx0 + 120) * (k + .5) / 10, 440, tx0 - 60 + (tx1 - tx0 + 120) * k / 10, 400)
    p.close(); shape(c, p, '#2E9A6A', LW * .8)
    for k in range(0, 10, 2): rect(c, tx0 - 80 + k * (tx1 - tx0 + 160) / 10, 302, tx0 - 80 + (k + 1) * (tx1 - tx0 + 160) / 10, 398, '#F2EAD2', 0)
    def table(c2, t=0.0):
        rnd = random.Random(int(o.get('seed', 28)) + 7)  # the same wares in every frame
        rect(c2, tx0, ty, tx1, ty + 26, '#F2EAD8', LW * .7)
        p = skia.Path(); p.moveTo(tx0, ty + 26); p.lineTo(tx1, ty + 26); p.lineTo(tx1 + 10, ty + M(.55)); p.quadTo((tx0 + tx1) / 2, ty + M(.6), tx0 - 10, ty + M(.55)); p.close()
        shape(c2, p, '#E8DCC4', LW * .7)
        # wares on the table
        for k in range(26):
            cx = rnd.uniform(tx0 + 40, tx1 - 260); c2.drawCircle(cx, ty + 6, 9, fp(rnd.choice(['#C8A040', '#B07A3A', '#D8D0C0']))); c2.drawCircle(cx, ty + 6, 9, ink(1.5))
        circ(c2, tx0 + 120, ty - 30, 30, '#E8D89A', LW * .5); line(c2, tx0 + 120, ty - 30, tx0 + 132, ty - 50, 3)   # pocket watch
        poly(c2, [(tx0 + 300, ty), (tx0 + 380, ty), (tx0 + 370, ty - 110), (tx0 + 340, ty - 130), (tx0 + 310, ty - 110)], '#4A7AB0', LW * .6)  # jug
        rect(c2, tx0 + 470, ty - 80, tx0 + 560, ty, '#B85A3A', LW * .5, r=10); rect(c2, tx0 + 490, ty - 100, tx0 + 540, ty - 80, '#B85A3A', LW * .4)  # teapot
        rect(c2, tx1 - 230, ty - 130, tx1 - 120, ty, '#8A5A30', LW * .5); circ(c2, tx1 - 175, ty - 80, 34, '#F4EEDC', LW * .4)   # mantel clock
        if o.get('pistol', False): _pistol_old(c2, tx1 - 60, ty + 2, 1.1)

    # crate with old brass on the ground
    rect(c, 1460, FLOOR - 150, 1680, FLOOR, '#B07A44', LW * .7)
    for k in range(3): line(c, 1460, FLOOR - 120 + k * 45, 1680, FLOOR - 120 + k * 45, 4, '#8A5A30')
    circ(c, 1530, FLOOR - 170, 30, '#D8B04A', LW * .5); circ(c, 1610, FLOOR - 160, 24, '#C89A3A', LW * .5)
    line(c, -900, FLOOR, W + 900, FLOOR, LW * .6)
    lights.append(('pool', 960, 600, 900, .3))
    return dict(floor=FLOOR, ambient=_light_amb(time), lights=lights, spots=[(380, FLOOR), (960, FLOOR), (1560, FLOOR)],
                table=(tx0, tx1, ty), front=table, doors=[])


# ---------------------------------------------------------------- train78
def set_train78(c, o):
    time = _tday(o); rnd = random.Random(int(o.get('seed', 78))); lights = []
    # outside the window: sky, fields, trees
    wx0, wx1, wy0, wy1 = 520, 1400, FLOOR - M(1.95), FLOOR - M(.9)
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1))
    CS._sky(c, time, wy1)
    for k, col in enumerate(('#8CBA5A', '#A8C860', '#6E9E48')):
        p = skia.Path(); y = wy0 + 150 + k * 60; p.moveTo(wx0, y)
        for j in range(6): p.quadTo(wx0 + (j + .5) * 160, y - 30 + 20 * (j % 2), wx0 + (j + 1) * 160, y)
        p.lineTo(wx1, wy1); p.lineTo(wx0, wy1); p.close(); shape(c, p, col, LW * .3)
    for k in range(7):
        tx = rnd.uniform(wx0, wx1); ty = wy0 + rnd.uniform(140, 200); circ(c, tx, ty - 40, rnd.uniform(26, 44), '#3E7A3A', LW * .3); line(c, tx, ty - 10, tx, ty + 14, 6, '#5A3A20')
    c.restore()
    # wood-panelled wall with the window frame
    p = skia.Path(); p.setFillType(skia.PathFillType.kEvenOdd); p.addRect(skia.Rect(-900, -600, W + 900, FLOOR)); p.addRect(skia.Rect(wx0, wy0, wx1, wy1))
    c.drawPath(p, fp('#B9784A')); c.drawPath(p, ink(LW))
    for k in range(-2, 12): line(c, k * 200, -600, k * 200, FLOOR, 2, '#A0683E')
    rect(c, wx0 - 26, wy0 - 26, wx1 + 26, wy0, '#8E5634', LW * .6); rect(c, wx0 - 26, wy1, wx1 + 26, wy1 + 30, '#8E5634', LW * .6)
    line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy0 + 120, 8, '#6A6A66')                  # top-light divider
    # fold-down table under the window (0.7 m)
    rect(c, 840, FLOOR - M(.72), 1080, FLOOR - M(.68), '#7A4A2A', LW * .6); line(c, 960, FLOOR - M(.68), 960, FLOOR - M(.45), 8, '#5A5A58')
    # luggage racks at 1.95 m with cases
    for (r0, r1) in ((-40, 500), (1420, W + 40)):
        rect(c, r0, FLOOR - M(2.02), r1, FLOOR - M(1.96), '#A8A8A4', LW * .5)
        for k in range(5): line(c, r0 + k * (r1 - r0) / 4, FLOOR - M(1.96), r0 + k * (r1 - r0) / 4, FLOOR - M(1.86), 3, '#8A8A86')
    for k in range(int(o.get('cases', 3))):
        cx = (60, 300, 1480, 1700)[k]; rect(c, cx, FLOOR - M(2.02) - 120, cx + 180, FLOOR - M(2.02), ('#7A3A2A', '#3A5A8A', '#5A7A3A', '#8A6A3A')[k], LW * .6, r=10)
    # two facing benches (seat 0.45 m, back to 1.25 m): left faces right, right faces left
    green, dark = '#4E8A4A', '#3A6E3A'
    for (x0, x1, f) in ((60, 560, 1), (1360, 1860, -1)):
        bk = x0 if f == 1 else x1 - M(.18); rect(c, bk, FLOOR - M(1.25), bk + M(.18), SEAT_Y + 20, green, LW * .7, r=16)
        rect(c, x0, SEAT_Y - 10, x1, SEAT_Y + 34, dark, LW * .7, r=12)
        rect(c, x0, SEAT_Y + 34, x1, FLOOR, '#7A4A2A', LW * .6)
        hr = bk; rect(c, hr + 6, FLOOR - M(1.22), hr + M(.18) - 6, FLOOR - M(1.08), '#F4F0E4', LW * .4, r=8)
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#5A5048')); line(c, -900, FLOOR, W + 900, FLOOR, LW)
    lights.append(('pool', (wx0 + wx1) / 2, 900, 600, .45))
    return dict(floor=FLOOR, ambient=_light_amb(time), lights=lights, seat=SEAT_Y, spots=[(320, FLOOR), (960, FLOOR), (1600, FLOOR)],
                benches=[(300, 1), (1620, -1)], doors=[])


# ---------------------------------------------------------------- cell78
def set_cell78(c, o):
    time = _tday(o); rnd = random.Random(int(o.get('seed', 8))); lights, bulbs = [], []
    wall = '#9CB4C0'
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp(wall))
    c.drawRect(skia.Rect(-900, FLOOR - M(1.3), W + 900, FLOOR), fp('#6E8C9C')); line(c, -900, FLOOR - M(1.3), W + 900, FLOOR - M(1.3), LW * .5)
    for k in range(6):  # stains and patches
        x = rnd.uniform(0, W); y = rnd.uniform(100, 600); c.drawOval(skia.Rect(x, y, x + rnd.uniform(60, 160), y + rnd.uniform(30, 70)), fp('#8AA2AE', 120))
    # barred window high up (sill 2.2 m)
    wx0, wx1, wy0, wy1 = 880, 1140, FLOOR - M(2.95), FLOOR - M(2.2)
    rect(c, wx0 - 18, wy0 - 18, wx1 + 18, wy1 + 18, '#7E96A2', LW * .6)
    sky0, sky1 = CS.SKY[time]; c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), sp(linear(0, wy0, 0, wy1, [hx(sky0), hx(sky1)]))); c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), ink(LW * .6))
    for k in range(1, 5): line(c, wx0 + k * (wx1 - wx0) / 5, wy0, wx0 + k * (wx1 - wx0) / 5, wy1, 9, '#2E3236')
    line(c, wx0, (wy0 + wy1) / 2, wx1, (wy0 + wy1) / 2, 9, '#2E3236')
    if time == 'day':  # sun shaft to the floor, bars in it
        p = skia.Path(); p.moveTo(wx0, wy1); p.lineTo(wx1, wy1); p.lineTo(wx1 - 420, FLOOR); p.lineTo(wx0 - 520, FLOOR); p.close(); c.drawPath(p, fp('#FFF2C8', 70, blur=6))
        lights.append(('pool', 700, FLOOR, 360, .5))
    else:
        cx = 600; line(c, cx, -600, cx, 120, 4); circ(c, cx, 150, 26, '#FFE9A8', LW * .5); bulbs.append((cx, 150, 160, '#FFE0A0', 120)); lights.append(('pool', cx, 800, 600, .6))
    # iron bunk bed on the left: beds at 0.45 m and 1.45 m
    bx0, bx1 = 80, 80 + M(1.95)
    for xx in (bx0, bx1): line(c, xx, FLOOR - M(1.75), xx, FLOOR - 4, 14, '#3E4A54')
    for by in (FLOOR - M(.45), FLOOR - M(1.45)):
        rect(c, bx0, by - 6, bx1, by + 16, '#3E4A54', LW * .5)
        rect(c, bx0 + 16, by - 40, bx1 - 16, by - 6, '#C8BFA8', LW * .5, r=10)                     # mattress
        rect(c, bx0 + 30, by - 64, bx0 + 170, by - 34, '#F0EADA', LW * .4, r=14)                    # pillow
        rect(c, bx0 + 260, by - 50, bx1 - 60, by - 30, '#6A7A5A', LW * .4, r=8)                     # folded blanket
    line(c, bx1 - 40, FLOOR - M(1.45), bx1 - 40, FLOOR - M(.45), 8, '#3E4A54')                      # ladder rail
    # sink and tap on the back wall
    rect(c, 1240, FLOOR - M(.92), 1400, FLOOR - M(.8), '#E8ECEC', LW * .6, r=10); line(c, 1320, FLOOR - M(.8), 1320, FLOOR - M(.3), 10, '#8A9298')
    line(c, 1350, FLOOR - M(.92), 1350, FLOOR - M(1.02), 6, '#8A9298'); line(c, 1350, FLOOR - M(1.02), 1320, FLOOR - M(1.02), 6, '#8A9298')
    # steel door with a closed hatch (0.9 x 2.05 m) on the right
    dx0, dx1, dtop = 1560, 1560 + M(.9), FLOOR - M(2.05)
    rect(c, dx0 - 20, dtop - 20, dx1 + 20, FLOOR, '#5E6E78', LW * .6)
    rect(c, dx0, dtop, dx1, FLOOR, '#7A8A94', LW)
    for (yy) in (dtop + 80, FLOOR - 120): line(c, dx0, yy, dx1, yy, 4, '#5E6E78')
    rect(c, dx0 + 70, dtop + M(1.2), dx1 - 70, dtop + M(1.2) + 70, '#5E6E78', LW * .5)              # food hatch
    rect(c, dx0 + 110, dtop + M(.55), dx1 - 110, dtop + M(.55) + 40, '#2A2E32', LW * .4, r=6)        # spy hole slot
    for yy in (dtop + 120, FLOOR - 180): rect(c, dx0 - 30, yy, dx0 + 10, yy + 70, '#3E4A54', LW * .4)  # hinges
    circ(c, dx1 - 50, dtop + M(1.0), 14, '#3E4A54', LW * .3)
    # floor
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#7C7A74')); line(c, -900, FLOOR, W + 900, FLOOR, LW)
    return dict(floor=FLOOR, ambient=_light_amb(time, '#E8EEF2'), lights=lights, bulbs=bulbs, seat=SEAT_Y,
                spots=[(400, FLOOR), (1000, FLOOR), (1400, FLOOR)], doors=[(dx0, dtop, dx1, FLOOR)], bed=((bx0 + bx1) / 2, FLOOR - M(.45)))


_NEW = dict(cabin78=set_cabin78, cockpit78=set_cockpit78, hall78=set_hall78, market78=set_market78, train78=set_train78, cell78=set_cell78)
SETS.update({k: LK._with_extras(k, f) for k, f in _NEW.items()})
LK.FLOORS.update({k: FLOOR for k in _NEW})
SEATS.update({k: SEAT_Y for k in _NEW})
# the sets' own seats: a sitter there gets no extra chair (shots.py SEAT_SPANS)
SEAT_SPANS.update(cabin78=[(260 + i * 256 - 20, 260 + i * 256 + 190) for i in range(9)], cockpit78=[(760, 1010)],
                  hall78=[(140 + i * 620, 140 + i * 620 + 480) for i in range(3)], train78=[(60, 560), (1360, 1860)], cell78=[(80, 704)])


# ---------------------------------------------------------------- aircraft (side views, facing right)
def tu134(c, x, y, k=1.0, gear=False, face=1):
    """Tu-134 in profile, nose right: long tube, glazed navigator's nose below the cockpit windows, two engines on the
    rear fuselage, swept T-tail, swept wing. Blue cheatline and blue fin, no text, no logo. (x, y) = the fuselage centre
    line at the wing root; the drawing is ~1000 k px long (37 m)."""
    c.save(); c.translate(x, y); c.scale(k * face, k)
    white, blue, grey = '#F6F6F2', '#1E3E8A', '#B8BCC2'
    # far wing (behind the body)
    # body
    p = skia.Path(); p.moveTo(-560, -38); p.lineTo(330, -42); p.cubicTo(400, -42, 440, -20, 450, 10); p.cubicTo(452, 30, 420, 44, 380, 44)
    p.lineTo(-480, 40); p.cubicTo(-540, 38, -600, 20, -620, -6); p.close(); shape(c, p, white, LW * .7 / k)
    rect(c, -600, -6, 420, 8, blue, 0)                                                     # cheatline
    for j in range(22): c.drawOval(skia.Rect(-420 + j * 32, -24, -408 + j * 32, -10), fp('#2A3A5A'))   # cabin windows
    # cockpit windows and the glazed nose
    poly(c, [(352, -34), (410, -30), (420, -16), (360, -18)], '#2A3A5A', LW * .3 / k)
    p = skia.Path(); p.moveTo(400, 8); p.cubicTo(440, 6, 456, 20, 450, 36); p.cubicTo(430, 46, 400, 44, 390, 36); p.close(); shape(c, p, '#9CCBE8', LW * .4 / k)
    for xx in (412, 428): line(c, xx, 10, xx + 4, 42, 2 / k, '#4A6A8A')
    # rear engines
    for dy, sh in ((-4, 1.0),):
        rect(c, -510, -92 + dy, -290, -26 + dy, shade(white, .95 * sh), LW * .6 / k, r=30)
        c.drawOval(skia.Rect(-304, -90 + dy, -280, -28 + dy), fp('#3A3E46'))
        line(c, -380, -20, -360, -38, 10 / k, grey)
    # T-tail fin and stabiliser
    poly(c, [(-470, -38), (-560, -38), (-660, -250), (-600, -250)], blue, LW * .6 / k)
    poly(c, [(-700, -258), (-520, -250), (-540, -236), (-690, -244)], white, LW * .5 / k)
    # near wing
    poly(c, [(-80, 28), (110, 30), (-150, 70), (-240, 70)], grey, LW * .6 / k)
    if gear:
        for gx in (-120, 330): line(c, gx, 40, gx, 110, 10 / k, '#3A3E46'); circ(c, gx, 118, 22, '#22252A', LW * .4 / k)
    c.restore()


def mig21(c, x, y, k=1.0, face=1, camo=False):
    """MiG-21 in profile, nose right: round intake with the shock cone, bubble canopy, delta wing, swept fin, drop tank.
    No star, no number (INSTRUKCE Safety: no insignia). ~420 k px long (15.8 m at the same scale as tu134)."""
    c.save(); c.translate(x, y); c.scale(k * face, k)
    body = '#8E9A6A' if camo else '#C4C8CC'
    p = skia.Path(); p.moveTo(-210, -14); p.lineTo(170, -18); p.lineTo(200, -12); p.lineTo(200, 12); p.lineTo(170, 16); p.lineTo(-200, 14); p.close()
    shape(c, p, body, LW * .6 / k)
    if camo:
        for (a, b, w) in ((-150, -6, 60), (-40, 4, 70), (60, -8, 50)): c.drawOval(skia.Rect(a, b - 8, a + w, b + 8), fp('#5E6A3E'))
    p = skia.Path(); p.moveTo(200, -12); p.lineTo(232, -4); p.lineTo(232, 4); p.lineTo(200, 12); p.close(); shape(c, p, '#3A3E44', LW * .4 / k)  # intake + cone
    p = skia.Path(); p.moveTo(110, -18); p.quadTo(140, -40, 168, -18); p.close(); shape(c, p, '#8CC0E0', LW * .4 / k)                          # canopy
    poly(c, [(-170, -14), (-110, -14), (-200, -96), (-230, -96)], body, LW * .5 / k)                                                          # fin
    poly(c, [(40, 10), (70, 10), (-110, 34), (-160, 34)], shade(body, .9), LW * .5 / k)                                                       # delta wing
    rect(c, -60, 20, 40, 34, shade(body, .8), LW * .4 / k, r=8)                                                                             # drop tank
    c.drawOval(skia.Rect(-226, -10, -204, 10), fp('#2A2A2A'))
    c.restore()


# ---------------------------------------------------------------- sky78
def _set_sky78_still(c, o):
    """The airliner in flight over East Germany: blue sky, cloud banks below, the Tu-134 big in the frame flying right,
    o fighters (0..2) MiG-21s beside it (one ahead above, one behind below). o: time, fighters, turn (deg, a bank as it
    turns west). The 15 Dec still picture: RM_SKYMOVE_OLD=1."""
    time = _tday(o); rnd = random.Random(int(o.get('seed', 30)))
    top, bot = ('#2E6AB8', '#8CC4E8') if time == 'day' else CS.SKY[time]
    c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), sp(linear(0, -100, 0, H, [hx(top), hx(bot)])))
    _clouds(c, rnd, 120, 420, 6, '#FFFFFF', 150)
    for k in range(9):  # cloud bank below
        cx = -200 + k * 300; c.drawOval(skia.Rect(cx - 220, 860 - (k % 3) * 30, cx + 240, 1200), fp('#F4F2EA'))
        c.drawOval(skia.Rect(cx - 160, 900 - (k % 2) * 40, cx + 200, 1200), fp('#E2E4E6'))
    nf = int(o.get('fighters', 0))
    if nf >= 2: mig21(c, 520, 860, .9, camo=True)
    c.save(); c.translate(960, 520); c.rotate(-float(o.get('turn', 0))); tu134(c, 0, 0, 1.2); c.restore()
    if nf >= 1: mig21(c, 1500, 250, .8)
    return dict(floor=FLOOR, ambient='#F2F6FA', lights=[], spots=[], doors=[])


def set_sky78(c, o):
    """The airliner in flight over East Germany: blue sky, cloud banks below, the Tu-134 big in the frame flying right,
    o fighters (0..2) MiG-21s beside it (one ahead above, one behind below). o: time, fighters, turn (deg, a bank as it
    turns west), climb (1 = taking off: nose up 9 deg, rising through the shot).
    16. 12. 2026 (his 09:40 "První slabé místa"): the picture moves - high clouds drift left slowly, the cloud bank below
    faster (parallax, the plane flies right), the plane bobs a little, the fighters keep station with their own small
    drift. Drawn per frame (info anim) with the set's own set_soft / set_line_var. RM_SKYMOVE_OLD=1 = the still picture."""
    if __import__('os').environ.get('RM_SKYMOVE_OLD') == '1': return _set_sky78_still(c, o)
    time = _tday(o); rnd = random.Random(int(o.get('seed', 30)))
    top, bot = ('#2E6AB8', '#8CC4E8') if time == 'day' else CS.SKY[time]
    c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), sp(linear(0, -100, 0, H, [hx(top), hx(bot)])))
    hi = [(rnd.uniform(-200, W + 400), rnd.uniform(120, 420), rnd.uniform(220, 520)) for _ in range(7)]
    nf = int(o.get('fighters', 0)); turn = float(o.get('turn', 0)); climb = str(o.get('climb', 0)) in ('1', '1.0', 'True')
    soft = SOFT[0]
    from .softline import LineCanvas, SoftCanvas
    amp = c._amp if isinstance(c, LineCanvas) else 0.0
    t0 = []
    SPAN = W + 1400

    def wrap(x): return (x + 700) % SPAN - 700

    def anim(cv, t):
        if not t0: t0.append(t)
        u = t - t0[0]
        SOFT[0] = soft
        cc = SoftCanvas(cv) if soft > 0 else cv
        if amp > 0: INKS[0] = {}; cc = LineCanvas(cc, amp, INKS[0])
        try:
            for (x, y, w) in hi:  # high clouds, slow
                xx = wrap(x - 38 * u)
                for k in range(3):
                    cv.drawOval(skia.Rect(xx - w / 2 + k * w * .22, y - 30 - k * 8, xx - w / 4 + k * w * .3, y + 24), fp('#FFFFFF', 150))
            for k in range(12):  # cloud bank below, faster
                cx = wrap(-200 + k * 300 - 150 * u)
                cv.drawOval(skia.Rect(cx - 220, 860 - (k % 3) * 30, cx + 240, 1200), fp('#F4F2EA'))
                cv.drawOval(skia.Rect(cx - 160, 900 - (k % 2) * 40, cx + 200, 1200), fp('#E2E4E6'))
            bob = 8 * math.sin(u * 1.3)
            if nf >= 2: mig21(cc, 520 + 14 * math.sin(u * .7), 860 + 10 * math.sin(u * 1.1 + 1), .9, camo=True)
            py = 520 + bob; rot = -turn
            if climb: py = 700 - min(u, 6.0) * 30 + bob; rot = -9.0
            cc.save(); cc.translate(960 + 10 * math.sin(u * .5), py); cc.rotate(rot); tu134(cc, 0, 0, 1.2); cc.restore()
            if nf >= 1: mig21(cc, 1500 + 18 * math.sin(u * .6 + 2), 250 + 9 * math.sin(u * 1.4), .8)
        finally:
            SOFT[0] = 0.0; INKS[0] = None
    return dict(floor=FLOOR, ambient='#F2F6FA', lights=[], spots=[], doors=[], anim=[anim])


if __import__('os').environ.get('RM_SKYMOVE_OLD') != '1':  # 16. 12.: gcheck / stagecheck count sky78 as moving
    from .props import MOVING_SETS as _MS78
    _MS78.add('sky78')


# ---------------------------------------------------------------- airport78
def set_airport78(c, o):
    """Gdańsk airport hall 1978 side-on: brown panelled wall and a glass front onto the apron with a parked Tu-134;
    o desk = "customs" (curved counter 1.0 m, rubber stamp, a form, tray) on the left, "ticket" (straight counter with a
    dial phone, a ticket printer and a luggage scale) on the right, or "both" (default). Seats and a luggage trolley by
    the glass, a plant, a wall clock without numerals. o: time (day)."""
    time = _tday(o); rnd = random.Random(int(o.get('seed', 165))); lights = []
    desk = o.get('desk', 'both')
    # outside: sky, grass, apron, the airliner
    c.drawRect(skia.Rect(-900, -600, W + 900, 760), sp(linear(0, -100, 0, 760, [hx('#3E7EC8'), hx('#B8DCF0')])))
    _clouds(c, rnd, 80, 300, 5, '#FFFFFF', 220)
    c.drawRect(skia.Rect(-900, 640, W + 900, 720), fp('#7EB04E')); c.drawRect(skia.Rect(-900, 700, W + 900, FLOOR), fp('#B4B0A6'))
    tu134(c, 1180, 700 - 140 * .62, .62, gear=True)
    # wall: panels top, glass front from 0.4 m to the beam
    gx0, gx1, gy0, gy1 = 560, W + 900, 220, FLOOR - M(.4)
    p = skia.Path(); p.setFillType(skia.PathFillType.kEvenOdd); p.addRect(skia.Rect(-900, -600, W + 900, FLOOR)); p.addRect(skia.Rect(gx0, gy0, gx1, gy1))
    c.drawPath(p, fp('#A8774E')); c.drawPath(p, ink(LW))
    for xx in range(gx0, W + 200, 300): line(c, xx, gy0, xx, gy1, 12, '#5A6A76')
    line(c, gx0, gy0 + 6, W + 900, gy0 + 6, 14, '#5A6A76')
    for k in range(4): rect(c, -40 + k * 150, -600, 100 + k * 150, gy0 - 20, shade('#A8774E', .92 + .06 * (k % 2)), LW * .4)
    rect(c, 60, 300, 480, 560, '#F4EEDC', LW * .7)                                         # blank notice board
    circ(c, 760, 120, 56, '#F6F2E6', LW * .7); line(c, 760, 120, 770, 80, 6); line(c, 760, 120, 796, 136, 5)
    # seats by the glass and a trolley with cases
    for k in range(4): rect(c, 800 + k * 92, SEAT_Y - 20, 880 + k * 92, SEAT_Y + 20, '#2E7A8A', LW * .5, r=8); rect(c, 800 + k * 92, SEAT_Y - 110, 880 + k * 92, SEAT_Y - 20, '#2E7A8A', LW * .5, r=8)
    line(c, 800, SEAT_Y + 20, 1160, SEAT_Y + 20, 8, '#3A3E44')
    rect(c, 1120, FLOOR - 200, 1240, FLOOR - 120, '#4E7A6A', LW * .5, r=8); rect(c, 1110, FLOOR - 120, 1250, FLOOR - 100, '#8A8E92', LW * .4)
    # plant
    rect(c, 660, FLOOR - 160, 760, FLOOR, '#C8A06A', LW * .6)
    for a in range(-3, 4): line(c, 710, FLOOR - 160, 710 + a * 30, FLOOR - 300 + abs(a) * 20, 10, '#3E8A3A')
    desks = {}
    # the counters stand in front of the staff behind them (info front): customs left, ticket desk right
    def counters(c2, t=0.0):
        if desk in ('customs', 'both'):  # curved customs counter, 1.0 m, with a stamp, a form and a tray
            x0, x1, ty = 120, 620, FLOOR - M(1.0)
            rect(c2, x0, ty, x1, FLOOR, '#3E7A8A', LW * .8, r=20); rect(c2, x0 - 10, ty - 18, x1 + 10, ty + 8, '#E8DCC0', LW * .7, r=10)
            rect(c2, x0 + 40, ty - 34, x0 + 140, ty - 18, '#5A5E66', LW * .4)                                          # tray
            rect(c2, x0 + 200, ty - 22, x0 + 330, ty - 16, '#FFFFFF', LW * .3)                                          # form
            rect(c2, x0 + 380, ty - 46, x0 + 410, ty - 18, '#2A2A2E', LW * .4); circ(c2, x0 + 395, ty - 54, 12, '#2A2A2E', LW * .3)  # stamp
        if desk in ('ticket', 'both'):
            x0, x1, ty = 1320, 1880, FLOOR - M(1.05)
            rect(c2, x0, ty, x1, FLOOR, '#4E7088', LW * .8); rect(c2, x0 - 10, ty - 18, x1 + 10, ty + 8, '#D8CCB0', LW * .7)
            rect(c2, x0 + 60, ty - 70, x0 + 160, ty - 18, '#E8B060', LW * .5, r=14); circ(c2, x0 + 110, ty - 44, 16, '#F4EEDC', LW * .3)   # dial phone
            rect(c2, x0 + 240, ty - 60, x0 + 340, ty - 18, '#D8C49A', LW * .5, r=6)                                    # ticket printer
            rect(c2, x1 - 200, ty - 40, x1 - 80, ty - 18, '#B8BCC0', LW * .5); line(c2, x1 - 140, ty - 40, x1 - 140, ty - 70, 6, '#8A8E92')  # scale
    if desk in ('customs', 'both'): desks['customs'] = (370, FLOOR - M(1.0))
    if desk in ('ticket', 'both'): desks['ticket'] = (1600, FLOOR - M(1.05))
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#8C9AA0'))
    for k in range(-4, 30): line(c, k * 140, FLOOR, k * 140 - 80, H + 40, 2, '#7A888E')
    line(c, -900, FLOOR, W + 900, FLOOR, LW)
    lights.append(('pool', 1200, 500, 800, .35))
    return dict(floor=FLOOR, ambient=_light_amb(time), lights=lights, seat=SEAT_Y, desks=desks, front=counters,
                spots=[(380, FLOOR), (900, FLOOR), (1600, FLOOR)], doors=[])


_NEW2 = dict(sky78=set_sky78, airport78=set_airport78)
SETS.update({k: LK._with_extras(k, f) for k, f in _NEW2.items()})
LK.FLOORS.update({k: FLOOR for k in _NEW2})
SEATS.update({k: SEAT_Y for k in _NEW2})
SEAT_SPANS.update(airport78=[(800, 1172)])


# ---------------------------------------------------------------- cafe78 (15 Dec 2026: Muse's kavarna.webp, his message 17:55)
def _car_side(c, x, y, k, col, face=1):
    """A generic 1970s saloon parked side-on (no badge, no plate text); origin = the middle of the kerb line under it."""
    c.save(); c.translate(x, y); c.scale(k * face, k)
    p = skia.Path(); p.moveTo(-230, -40); p.lineTo(-222, -88); p.lineTo(-120, -96); p.lineTo(-70, -150); p.lineTo(90, -150)
    p.lineTo(140, -96); p.lineTo(226, -88); p.lineTo(232, -40); p.close(); shape(c, p, col, LW * .6)
    for (a, b) in ((-110, -10), (0, 128)):  # side windows
        q = skia.Path(); q.moveTo(a + (8 if a < 0 else 0), -100); q.lineTo(a + 40 if a < 0 else a, -142); q.lineTo(b - (2 if b < 0 else 38), -142); q.lineTo(b, -100); q.close()
        shape(c, q, '#9AB0BC', LW * .4)
    line(c, -226, -62, 228, -62, 3, shade(col, .7))
    for wx in (-140, 140): circ(c, wx, -38, 38, '#2A2A2C', LW * .5); circ(c, wx, -38, 16, '#B8B8B8', 0)
    c.restore()


def set_cafe78(c, o):
    """West Berlin Kneipe, 1978 (Muse's reference): bar with brass taps and a bottle shelf on the left, wood wainscot,
    cream walls, three pendant lamps, a door to the back room, a big window on the right onto a street of yellow
    tenements, trees and parked cars, bentwood chairs at round marble tables, a radiator, hexagonal floor tiles.
    o: time (day default), tables (0..2, default 2). Bar top 1.05 m, table 0.75 m, door 2.05 m."""
    time = _tday(o); rnd = random.Random(int(o.get('seed', 62))); lights = []
    wall, wood, wood_d = '#E6D2A6', '#9A5E32', '#7A4624'
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp(wall))
    c.drawRect(skia.Rect(-900, 150, W + 900, 168), fp(shade(wall, .9)))              # ceiling moulding
    # window onto the street (right)
    wx0, wx1, wy0, wy1 = 1140, W + 60, FLOOR - M(2.35), FLOOR - M(.78)
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1))
    CS._sky(c, time, wy1)
    x = wx0 - 60
    for col in ('#E8C870', '#E0B860', '#EAD08A', '#D8B058'):
        w = rnd.uniform(300, 380); CS.tenement(c, x, x + w, wy1 - 70, .62, col, time, rnd.randint(0, 99), floors=3); x += w + 8
    for tx in (1260, 1560, 1860):  # street trees
        line(c, tx, wy1 - 70, tx, wy1 - 200, 12, '#6A4A30')
        for (dx, dy, r) in ((0, -270, 90), (-60, -230, 70), (60, -225, 72)): circ(c, tx + dx, wy1 + dy, r, '#7A9A5A', LW * .4)
    c.drawRect(skia.Rect(wx0, wy1 - 72, wx1, wy1), fp('#8E8C88'))                    # road and kerb
    for cx_, col in ((1290, '#B06A3E'), (1660, '#5E7A9A'), (2000, '#8A8E92')): _car_side(c, cx_, wy1 - 18, .62, col)
    c.restore()
    rect(c, wx0 - 18, wy0 - 18, wx1, wy0, '#3E4A58', LW * .6)                      # window frame
    rect(c, wx0 - 18, wy1, wx1, wy1 + 22, '#3E4A58', LW * .6)
    for fx in (wx0 - 18, 1520, 1900): rect(c, fx, wy0, fx + 22, wy1, '#3E4A58', LW * .5)
    line(c, 1170, wy0 + 30, 1300, wy0 + 260, 5, '#FFFFFF', 70)  # a soft glint on the glass
    # wood wainscot to 1.1 m, under the window too
    wt = FLOOR - M(1.1)
    rect(c, -900, wt, wx0 - 18, FLOOR, wood, LW * .6)
    rect(c, wx0 - 18, wy1 + 22, W + 900, FLOOR, wood, LW * .6)
    for k in range(-3, 13): line(c, k * 110, wt + 20, k * 110, FLOOR, 3, wood_d)
    rect(c, -900, wt - 14, wx0 - 18, wt, shade(wood, .85), LW * .4)
    # door to the back room (2.05 m)
    dx0, dx1, dtop = 760, 1000, FLOOR - M(2.05)
    rect(c, dx0 - 26, dtop - 26, dx1 + 26, FLOOR, wood_d, LW * .7)
    rect(c, dx0, dtop, dx1, FLOOR, '#D8C8A2', LW * .5)
    rect(c, dx0 + 120, dtop + 30, dx1 - 10, FLOOR, '#EDE4D0', LW * .5)              # the back-room door, ajar
    circ(c, dx0 + 132, FLOOR - M(1.0), 7, '#C8A040', LW * .3)
    # radiator under the window
    rx0, rx1 = 1240, 1820
    for k in range(int((rx1 - rx0) / 26)): rect(c, rx0 + k * 26, FLOOR - M(.78), rx0 + k * 26 + 20, FLOOR - 40, '#4E5E74', LW * .3, r=6)
    # bar on the left: bottle shelves, taps, counter 1.05 m
    for sy in (330, 470):
        rect(c, -40, sy, 560, sy + 16, wood_d, LW * .5)
        xx = 10
        while xx < 520:
            col = rnd.choice(['#2E6A3A', '#4A7A3E', '#6A3A1E', '#2E5A3A', '#C8D8D0'])
            h = rnd.uniform(90, 120); rect(c, xx, sy - h + 30, xx + 26, sy, col, LW * .35, r=6); rect(c, xx + 8, sy - h, xx + 18, sy - h + 32, col, LW * .3)
            rect(c, xx + 3, sy - h * .55, xx + 23, sy - h * .25, '#EEE4C8', 0); xx += 38
    circ(c, 460, 230, 46, '#4E8A3E', LW * .4); rect(c, 432, 250, 488, 316, '#B86A3E', LW * .4)   # plant on the top shelf
    bt = FLOOR - M(1.05)
    rect(c, -900, bt, 640, FLOOR, wood, LW * .8)
    rect(c, -900, bt - 22, 666, bt + 6, shade(wood, 1.15), LW * .7, r=8)
    for px in (40, 250, 460): rect(c, px, bt + 40, px + 170, FLOOR - 40, shade(wood, .92), LW * .4)
    line(c, -900, FLOOR - 70, 640, FLOOR - 70, 10, '#C8A040')                        # brass foot rail
    line(c, 160, bt - 22, 160, bt - 170, 16, '#C8A040'); line(c, 160, bt - 170, 470, bt - 170, 16, '#C8A040'); line(c, 470, bt - 170, 470, bt - 22, 16, '#C8A040')
    for tx in range(190, 460, 54): line(c, tx, bt - 170, tx, bt - 120, 8, '#C8A040'); rect(c, tx - 7, bt - 236, tx + 7, bt - 174, '#1E1E20', LW * .3, r=6)
    for gx in (520, 570): rect(c, gx, bt - 74, gx + 34, bt - 22, '#D8E4E4', LW * .35)  # glasses on the bar
    # round marble tables (0.75 m) with bentwood chairs
    tt = FLOOR - M(.75)
    def chair(cx, face):
        line(c, cx - 40 * face, FLOOR, cx - 40 * face, FLOOR - M(.45), 6, '#6A3A1E'); line(c, cx + 40 * face, FLOOR, cx + 40 * face, FLOOR - M(.45), 6, '#6A3A1E')
        rect(c, cx - 56, FLOOR - M(.45) - 16, cx + 56, FLOOR - M(.45), '#5E6A3A', LW * .4, r=8)
        p = skia.Path(); p.moveTo(cx - 50 * face, FLOOR - M(.45)); p.quadTo(cx - 70 * face, FLOOR - M(.75), cx - 46 * face, FLOOR - M(.98))
        c.drawPath(p, ink(10, '#6A3A1E'))
    for i_, tx in enumerate((1080, 1580)[:int(o.get('tables', 2))]):
        chair(tx - 150, 1); chair(tx + 150, -1)
        line(c, tx, tt, tx, FLOOR - 12, 12, '#2A2A2C'); rect(c, tx - 70, FLOOR - 14, tx + 70, FLOOR, '#2A2A2C', 0, r=6)
        c.drawOval(skia.Rect(tx - 150, tt - 16, tx + 150, tt + 16), fp('#EEE6D6')); c.drawOval(skia.Rect(tx - 150, tt - 16, tx + 150, tt + 16), ink(LW * .5))
        rect(c, tx - 40, tt - 70, tx - 10, tt - 8, '#D8E4E4', LW * .35); rect(c, tx + 20, tt - 46, tx + 56, tt - 8, '#EEE4C8', LW * .35, r=8)
    # pendant lamps
    for lx, ly in ((330, 250), (700, 330), (1480, 260)):
        line(c, lx, -40, lx, ly - 70, 3, '#3A2E22')
        poly(c, [(lx - 46, ly - 70), (lx + 46, ly - 70), (lx + 80, ly), (lx - 80, ly)], '#F2DCA8', LW * .5)
        c.drawOval(skia.Rect(lx - 26, ly - 10, lx + 26, ly + 16), fp('#FFF2C8'))
        lights.append(('pool', lx, ly + 200, 420, .35))
    # hexagonal tiles
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 600), fp('#B07A3E'))
    for j in range(4):
        y = FLOOR + 6 + j * 22
        for i in range(-2, 48): c.drawOval(skia.Rect(i * 44 + (j % 2) * 22, y, i * 44 + (j % 2) * 22 + 34, y + 12 + j * 2), fp('#D8A85A'))
    line(c, -900, FLOOR, W + 900, FLOOR, LW * .6)
    return dict(floor=FLOOR, ambient=_light_amb(time, '#F6E6C4'), lights=lights, seat=SEAT_Y,
                spots=[(380, FLOOR), (960, FLOOR), (1330, FLOOR)], doors=[(dx0, dtop, dx1, FLOOR)], table=(1430, 1730, tt))


_NEW3 = dict(cafe78=set_cafe78)
SETS.update({k: LK._with_extras(k, f) for k, f in _NEW3.items()})
LK.FLOORS.update({k: FLOOR for k in _NEW3})
SEATS.update({k: SEAT_Y for k in _NEW3})
SEAT_SPANS.update(cafe78=[(874, 986), (1174, 1286), (1374, 1486), (1674, 1786)])


# ---------------------------------------------------------------- props (16 Dec 2026)
def family_photo78(c, t, o):
    """16. 12. 2026 (tempelhof78 row 90 "your family is still in the East": she held Tunnel 57's pinned photo of two young
    men, too small to read): a black-and-white family snapshot held in the hand, 1970s white deckled border: an invented
    father, mother, grandmother and a child in front of a house wall (generic, no real faces). Anchor: bottom centre."""
    c.save(); c.rotate(float(o.get('tilt', -4)))
    p = skia.Path(); n = 24
    for k in range(n + 1):  # deckled edge: small teeth along the border
        x = -100 + 200 * k / n; p.lineTo(x, -140 - (4 if k % 2 else 0)) if k else p.moveTo(x, -140)
    for k in range(1, n + 1): y = -140 + 140 * k / n; p.lineTo(100 + (4 if k % 2 else 0), y)
    for k in range(1, n + 1): x = 100 - 200 * k / n; p.lineTo(x, (4 if k % 2 else 0))
    for k in range(1, n): y = -140 * k / n; p.lineTo(-100 - (4 if k % 2 else 0), y)
    p.close(); shape(c, p, '#F4F1E8', LW * .45)
    c.drawRect(skia.Rect(-86, -126, 86, -14), fp('#9A9890'))                 # sky / wall
    c.drawRect(skia.Rect(-86, -60, 86, -14), fp('#7E7C74'))                  # ground
    for k in range(4): c.drawRect(skia.Rect(-80 + k * 44, -120, -46 + k * 44, -92), fp('#B4B2AA'))  # the house wall's windows
    def person(x, top, w, hair, coat, skirt=False):
        c.drawRoundRect(skia.Rect(x - w, top + 22, x + w, -14), w * .6, w * .6, fp(coat))      # body
        if skirt: c.drawRect(skia.Rect(x - w * .8, -34, x + w * .8, -14), fp(shade(coat, .85)))
        r = w * .62; c.drawCircle(x, top + 10, r, fp('#D6D2C6'))                                  # face
        hp = skia.Path(); hp.addArc(skia.Rect(x - r, top + 10 - r, x + r, top + 10 + r), 180, 180); hp.close(); c.drawPath(hp, fp(hair))
        c.drawCircle(x - r * .35, top + 12, 1.8, fp('#2A2A28')); c.drawCircle(x + r * .35, top + 12, 1.8, fp('#2A2A28'))
    person(-52, -104, 18, '#3E3E3A', '#4A4A46')              # father
    person(-12, -96, 16, '#5A5A54', '#6E6C66', skirt=True)    # mother
    person(52, -92, 15, '#C8C6BE', '#5E5C56', skirt=True)     # grandmother, white hair
    person(18, -64, 11, '#4E4E48', '#8A8880')                 # child in front
    c.restore()


from .props import ICONS as _ICONS78  # noqa: E402
_ICONS78.update(family_photo78=family_photo78)
