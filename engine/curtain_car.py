"""Behind the Curtain (29. 11. 2026): the family car of the 1970s-80s - an original small two-door two-stroke car (our own
design, no real model, no badge, no number plate), drawn after the user's Flow references for proportions and period feel.

Prop "small_car" (ground prop, origin = road under the middle, front = +x, real scale: ~3.5 m long, same "s" as a character):
    "props": [{"icon": "small_car", "x": 960, "y": 1050, "s": .8, "pop": false, "drive": {"from": -2400, "to": 0, "dur": 5},
               "driver": "dad", "passengers": ["mum", "kid"], "color": "#B8573E"}]
  o: color, view ("side" | "rear"), driver / passengers (cast ids: heads and shoulders through the windows, hands on the
     wheel), engine (True while driving; idle shake + thin blue two-stroke exhaust), rack (luggage on a roof rack),
     cover (grey tarp over the whole car), hood (bonnet open), drive / face (like tram and tank).
Set "car_inside": the driver's view - windscreen with the road coming at you (estate blocks, lamps and trees slide past),
  thin steering wheel held by two hands in coat sleeves, flat dashboard with one round speedometer (needle follows speed),
  rear-view mirror. o: time, speed (km/h, 50; 0 = parked), coat (sleeve colour), seed."""
import math
import os
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import look as LK
from . import curtain_sets as CS
from . import curtain_props as CP
from . import persp as P
from .props import ICONS, GROUND
from .sets import SETS

CP.VEH_K['small_car'] = 1.0  # drawn at 400 units per metre = character scale
CAR_COL = '#8E9A86'
L2 = 700.0  # half length (3.5 m)


def _body_path():
    """Side silhouette: short rounded bonnet, upright windscreen, long flat roof, short rounded tail (front = +x)."""
    p = skia.Path()
    p.moveTo(-L2 + 20, -120); p.lineTo(-L2, -170); p.quadTo(-L2 - 6, -300, -L2 + 40, -330)  # tail
    p.lineTo(-450, -350); p.quadTo(-430, -560, -330, -575); p.lineTo(170, -578)  # rear pillar, roof
    p.quadTo(250, -575, 300, -470); p.lineTo(340, -362)  # windscreen
    p.quadTo(560, -352, 650, -330); p.quadTo(L2 + 12, -300, L2, -200); p.lineTo(L2 - 14, -120)  # bonnet, nose
    p.close(); return p


def _wheel(c, x, y, r, dist, moving):
    circ(c, x, y, r, '#242422', LW * .7); circ(c, x, y, r * .58, '#B8BAB4', LW * .5); circ(c, x, y, r * .16, '#6A6A66', LW * .3)
    a = dist / r
    for k in range(4): aa = a + k * math.pi / 2; c.drawLine(x + r * .2 * math.cos(aa), y + r * .2 * math.sin(aa), x + r * .5 * math.cos(aa), y + r * .5 * math.sin(aa), ink(4, '#7A7A76'))


def _person_in(c, cid, x, y_ground, face, t, k=1.0, hands=False):
    """Head and shoulders of a cast member sitting in the car (profile, clipped by the caller to the window)."""
    from . import render as R
    from . import kit as KT
    cast = (R._G.get('cast') or {})
    lk = cast.get(cid) if isinstance(cid, str) else cid
    if lk is None: return
    if not isinstance(lk, dict): lk = getattr(lk, 'look', None) or {}
    lk = KT.make_look(lk)
    s = 1.0 * k  # a character at s 1 is ~1.7 m = 680 units; sitting in the car the head is ~0.4 m lower
    br = math.sin(t * 2 * math.pi / 4.2 + hash(str(cid)) % 7)
    KT.draw_char(c, x, y_ground + 170 * k, s, lk, face=face, eyes='dot', mouth='flat', breath=br, view='profile', emotion='calm')


def ic_small_car(c, t, o):
    if o.get('view') == 'rear': return _car_rear(c, t, o)
    col = o.get('color', CAR_COL); dk = shade(col, .72); lt = shade(col, 1.12)
    moving, dist = CP._drive(c, t, o, CP.VEH_K['small_car'])
    eng = o.get('engine', bool(o.get('drive')) or bool(o.get('driver')))
    if eng:  # two-stroke idle shake (from the clock, constant rate - rule 29)
        c.translate(0, 1.6 * math.sin(t * 2 * math.pi * 11) + (1.4 * math.sin(t * 2 * math.pi * 1.7) if moving else 0))
    c.drawOval(skia.Rect(-L2 - 30, -16, L2 + 30, 18), fp((0, 0, 0), 80, blur=12))
    pt_, hv_ = CP.suspension(o, t, wheelbase=2.0)  # 3. 12. (plan etapa 1): the body pitches and bobs on its springs, the wheels stay on the road
    c.save(); c.translate(0, -hv_ * 400.0 / CP.VEH_K['small_car']); c.rotate(pt_, 10, -108)
    cover = o.get('cover')
    body = _body_path()
    # people first (behind the glass), then the body with the window openings cut out
    win_f = skia.Path(); win_f.moveTo(-30, -350); win_f.lineTo(-30, -555); win_f.lineTo(160, -556); win_f.quadTo(225, -552, 262, -470); win_f.lineTo(296, -362); win_f.close()
    win_r = skia.Path(); win_r.moveTo(-400, -350); win_r.quadTo(-380, -520, -310, -548); win_r.lineTo(-70, -553); win_r.lineTo(-70, -350); win_r.close()
    if not cover:
        for (wp, tint) in ((win_r, '#56626C'), (win_f, '#56626C')): c.drawPath(wp, fp(tint))
        c.save(); c.clipPath(win_f, doAntiAlias=True)
        if o.get('driver'): _person_in(c, o['driver'], 40, 0, 1.0, t)
        dsh = skia.Path(); dsh.moveTo(200, -330); dsh.lineTo(230, -392); dsh.lineTo(320, -398); dsh.lineTo(330, -330); dsh.close(); c.drawPath(dsh, fp('#3A3E42'))  # dashboard top
        c.restore()
        c.save(); c.clipPath(win_r, doAntiAlias=True)
        for i, pid in enumerate(o.get('passengers', [])[:2]): _person_in(c, pid, -170 - i * 150, 0, 1.0, t + i, .9 if i else 1.0)
        c.restore()
        for wp in (win_r, win_f): c.drawPath(wp, fp('#E6EEF2', 46))
        if o.get('driver'):  # steering wheel rim + the near hand on it
            c.save(); c.clipPath(win_f, doAntiAlias=True)
            c.drawOval(skia.Rect(212, -462, 246, -368), ink(9, '#1E1E1C')); oval(c, 210, -452, 240, -424, '#E0C2A0', LW * .3); c.restore()
    if not cover: body = skia.Op(skia.Op(body, win_f, skia.PathOp.kDifference_PathOp), win_r, skia.PathOp.kDifference_PathOp)  # window openings
    shape(c, body, col, LW * .9)
    c.save(); c.clipPath(body, doAntiAlias=True)
    c.drawRect(skia.Rect(-L2 - 40, -230, L2 + 40, -120), fp(dk, 120))  # lower body darker (sill)
    c.drawRect(skia.Rect(-L2 - 40, -575, L2 + 40, -540), fp(lt, 160))  # roof light
    c.restore()
    if not cover:
        for wp in (win_r, win_f):  # cut-outs: glass edges
            c.drawPath(wp, ink(LW * .55)); c.drawPath(wp, ink(5, '#C8CAC6'))
        c.drawLine(-50, -350, -50, -556, ink(16, col)); c.drawLine(-50, -350, -50, -556, ink(LW * .4))  # B-pillar
        dr = skia.Path(); dr.moveTo(-60, -350); dr.lineTo(-60, -150); dr.quadTo(-58, -128, -30, -126); dr.lineTo(300, -126); dr.lineTo(330, -362)
        c.drawPath(dr, ink(LW * .45, shade(col, .55)))  # door seam
        rect(c, -30, -330, 20, -316, '#C8CAC6', LW * .3, r=4)  # door handle
        c.drawLine(-L2 + 30, -250, L2 - 30, -250, ink(4, '#D0D2CE'))  # chrome strip
        if o.get('hood'):
            hp = skia.Path(); hp.moveTo(340, -362); hp.lineTo(420, -620); hp.lineTo(650, -520); hp.lineTo(650, -340); hp.close(); shape(c, hp, lt, LW * .7)
    else:
        tp = skia.Path(); tp.moveTo(-L2 - 10, -100); tp.quadTo(-L2 - 30, -340, -440, -380); tp.quadTo(-420, -600, -320, -600); tp.lineTo(180, -600)
        tp.quadTo(330, -560, 360, -380); tp.quadTo(L2 + 30, -330, L2 + 14, -100); tp.close(); shape(c, tp, '#8E9090', LW * .8)
        for xx in (-500, -200, 100, 420): c.drawLine(xx, -560, xx + 30, -110, ink(3, '#6E7070'))
    # lamps, bumpers
    oval(c, L2 - 30, -290, L2 + 8, -230, '#F2EEDC', LW * .4)
    rect(c, -L2 - 2, -250, -L2 + 26, -206, '#A8442E', LW * .35, r=4)
    for sx in (-1, 1): rect(c, sx * L2 - (24 if sx > 0 else -24) - 30, -150, sx * L2 + (24 if sx > 0 else -24) + 30 * 0, -118, '#C8CAC6', LW * .45, r=6)
    for wx in (-420, 440):  # wheel arches (on the body)
        c.drawArc(skia.Rect(wx - 128, -246, wx + 128, 10), 180, 180, True, fp('#2E2E2C'))
    m_ = c.getTotalMatrix(); c.restore()
    for wx in (-420, 440): _wheel(c, wx, -108, 108, dist, moving)  # the wheels stay on the road
    c.save(); c.setMatrix(m_)
    if o.get('rack'):
        line(c, -380, -580, -380, -610, 6, INK); line(c, 120, -580, 120, -610, 6, INK); rect(c, -430, -620, 170, -606, '#3A3A38', LW * .3)
        rect(c, -400, -730, -120, -620, '#7A5A3C', LW * .6, r=8); rect(c, -110, -700, 140, -620, '#8A7A58', LW * .6, r=8); rect(c, -360, -790, -150, -730, '#6E705E', LW * .5, r=8)
        c.drawLine(-420, -690, 150, -660, ink(4, '#2A2A28'))
    if eng and not cover:  # thin blue two-stroke smoke from the tail pipe, drifting back
        for k in range(5):
            ph = (t * .9 + k / 5) % 1
            x_ = -L2 - 40 - ph * 380 - (dist % 1) * 0; y_ = -100 - ph * 90 + 12 * math.sin(t * 2 + k)
            c.drawCircle(x_, y_, 22 + 70 * ph, fp('#B8C2D2', int(120 * (1 - ph) * min(1, ph * 5)), blur=10))
    c.restore()


def _car_rear(c, t, o):
    col = o.get('color', CAR_COL); dk = shade(col, .72)
    moving, dist = CP._drive(c, t, o, CP.VEH_K['small_car'])
    eng = o.get('engine', True)
    if eng: c.translate(0, 1.5 * math.sin(t * 2 * math.pi * 11))
    c.drawOval(skia.Rect(-340, -16, 340, 18), fp((0, 0, 0), 80, blur=12))
    for sx in (-1, 1): rect(c, sx * 250 - 50, -140, sx * 250 + 50, 0, '#242422', LW * .6, r=14)
    b = skia.Path(); b.moveTo(-300, -120); b.lineTo(-320, -330); b.quadTo(-300, -380, -250, -390); b.lineTo(-210, -560); b.quadTo(0, -590, 210, -560)
    b.lineTo(250, -390); b.quadTo(300, -380, 320, -330); b.lineTo(300, -120); b.close(); shape(c, b, col, LW * .9)
    w = skia.Path(); w.moveTo(-190, -400); w.lineTo(-170, -540); w.quadTo(0, -560, 170, -540); w.lineTo(190, -400); w.close(); shape(c, w, '#56626C', LW * .5)
    if o.get('driver'):
        c.save(); c.clipPath(w, doAntiAlias=True); c.drawCircle(-70, -430, 62, fp('#3A3430')); c.drawCircle(80, -440, 58, fp('#4A3A2E')) if o.get('passengers') else None; c.restore()
    c.drawPath(w, fp('#E6EEF2', 40))
    c.drawRect(skia.Rect(-300, -230, 300, -120), fp(dk, 120))
    for sx in (-1, 1): rect(c, sx * 250 - 34, -330, sx * 250 + 34, -270, '#A8442E', LW * .35, r=6)
    rect(c, -310, -150, 310, -118, '#C8CAC6', LW * .45, r=6); rect(c, -70, -260, 70, -210, '#E6E2D6', LW * .35)  # blank plate
    if eng:
        for k in range(5):
            ph = (t * .8 + k / 5) % 1; c.drawCircle(-200 - ph * 60, -110 - ph * 260, 24 + 90 * ph, fp('#B8C2D2', int(120 * (1 - ph) * min(1, ph * 5)), blur=10))


# ---------------------------------------------------------------- the driver's view
def _dash_more(c, tt, speed):
    """A denser period dashboard (original design): wipers, visors, vents, small gauges, warning lamps, a radio with
    grille and dial, pull knobs, toggle switches, glovebox, ashtray."""
    for (x0, y0, x1, y1) in ((520, 702, 900, 668), (1180, 702, 1560, 670)):  # wipers parked at the screen's foot
        c.drawLine(x0, y0, x1, y1, ink(9, '#1E1E1C')); c.drawLine(x0, y0, x1, y1, ink(4, '#4A4A46'))
    for (x0, x1) in ((300, 760), (1160, 1620)):  # sun visors folded up
        rect(c, x0, 92, x1, 126, '#6A665C', LW * .4, r=10)
    for vx in (210, 1640):  # air vents
        rect(c, vx, 738, vx + 120, 786, '#3E3C38', LW * .4, r=8)
        for j in range(5): c.drawLine(vx + 10, 746 + j * 9, vx + 110, 746 + j * 9, ink(3, '#26251F'))
    for (gx, gy, lab) in ((800, 790, 'F'), (900, 790, 'T')):  # fuel and temperature
        circ(c, gx, gy, 34, '#2A2A28', LW * .5); circ(c, gx, gy, 26, '#E8E4D6', LW * .25)
        a = math.radians(200 + (110 if lab == 'F' else 70) + 4 * math.sin(tt * .5 + gx)); c.drawLine(gx, gy, gx + 20 * math.cos(a), gy + 20 * math.sin(a), ink(3, '#B83A2E'))
        for k in range(5): b = math.radians(200 + k * 35); c.drawLine(gx + 18 * math.cos(b), gy + 18 * math.sin(b), gx + 24 * math.cos(b), gy + 24 * math.sin(b), ink(2, '#3A3A36'))
    for k, colr_ in enumerate(('#5FA05A', '#E0A030', '#C8463A', '#4A7AB8')):  # warning lamps (blinker on, the rest dark)
        on = k == 0 and int(tt * 2.2) % 2 == 0 and speed > 0
        circ(c, 560 + k * 34, 742, 10, colr_ if on else shade(colr_, .45), LW * .25)
    rect(c, 1170, 758, 1470, 852, '#34322E', LW * .5, r=10)  # radio: grille left, dial window right
    for j in range(8): c.drawLine(1186 + j * 9, 772, 1186 + j * 9, 838, ink(3, '#1E1D1A'))
    rect(c, 1270, 774, 1452, 806, '#E6DFC8', LW * .25, r=4)
    for j in range(12): c.drawLine(1282 + j * 14, 778, 1282 + j * 14, 786 + (j % 2) * 5, ink(2, '#5A5448'))
    c.drawLine(1350, 776, 1350, 804, ink(3, '#C8463A'))
    for k in range(3): circ(c, 1300 + k * 58, 828, 13, '#26251F', LW * .4)
    for k in range(2): circ(c, 470 + k * 56, 905, 13, '#2E2D2A', LW * .4); c.drawLine(470 + k * 56, 905, 470 + k * 56, 922, ink(3, '#1E1D1A'))  # pull knobs
    for k in range(4):  # toggle switches
        x = 1530 + k * 48; rect(c, x, 812, x + 26, 846, '#2E2D2A', LW * .3, r=4); c.drawLine(x + 13, 829, x + 13 + (6 if k % 2 else -6), 806, ink(5, '#B8B4A8'))
    rr = skia.RRect.MakeRectXY(skia.Rect(1500, 880, 1860, 1000), 18, 18); c.drawRRect(rr, ink(4, '#3E3C36'))  # glovebox
    rect(c, 1650, 900, 1710, 914, '#8A867A', LW * .25, r=4)
    rect(c, 990, 990, 1080, 1022, '#3A3834', LW * .4, r=6)  # ashtray


def _cast_look(cid):
    from . import render as R
    from . import kit as KT
    lk = (R._G.get('cast') or {}).get(cid) if isinstance(cid, str) else cid
    if lk is None: return None
    if not isinstance(lk, dict): lk = getattr(lk, 'look', None) or {}
    return KT.make_look(lk)


def _front_passenger(c, cid, tt, speed):
    """10. 12. (audit 4b): the front-seat passenger beside the driver - head and shoulders in profile at the right edge,
    looking ahead through the windscreen; the body is cut by the frame edge. Moves only with the car: breath, a small
    road bob while driving and a slow glance toward the driver (all from the clock, rule 29)."""
    from . import kit as KT
    lk = _cast_look(cid)
    if lk is None: return
    bob = (2.0 * math.sin(tt * 2 * math.pi * 1.7) + 1.2 * math.sin(tt * 2 * math.pi * 2.9)) if speed > 0 else 0.0
    br = math.sin(tt * 2 * math.pi / 4.6 + 1.3)
    gl = .5 - .5 * math.cos(2 * math.pi * min(1.0, max(0.0, ((tt + 2.0) % 9.0 - 6.0) / 2.6)))  # 0 -> 1 -> 0 every 9 s
    c.save(); c.translate(0, bob)
    KT.draw_char(c, 1770 - 50 * gl, 2400, 3.0, lk, face=-1.0, eyes='dot', mouth='flat', breath=br, view='profile', emotion='calm', head_drop=-.04 * gl)
    c.restore()


def _mirror_people(c, ids, tt):
    """10. 12. (audit 4b): back-seat passengers seen in the rear-view mirror - small heads and shoulders, facing us."""
    from . import kit as KT
    c.save(); c.clipRect(skia.Rect(896, 120, 1104, 160), doAntiAlias=True)
    for i, cid in enumerate(ids[:2]):
        lk = _cast_look(cid)
        if lk is None: continue
        x = 1045 - i * 95 if len(ids) > 1 else 1000
        KT.draw_char(c, x, 415, .45, lk, face=0.0, eyes='dot', mouth='flat', breath=math.sin(tt * 1.4 + i), view='front', emotion='calm')
    c.drawRect(skia.Rect(896, 120, 1104, 160), fp('#E6EEF2', 40))  # glass sheen over the reflection
    c.restore()


def set_car_inside(c, o):
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 61))); lights, bulbs = [], []
    hz = 470.0; cam = P.Cam(hz, 1010, 700, 1.15); sky = CS.SKY[time][1]
    CS._sky(c, time, hz + 40)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    P._ground(c, cam, -40, 40, 1.0, 200, '#7E7C6A', sky, lines=False)
    c.drawPath(cam.quad([(-2.2, .01, 1.0), (5.0, .01, 1.0), (5.0, .01, 200), (-2.2, .01, 200)]), fp('#5E5E5A'))
    from .curtain_estate import panel_facade, PANEL
    old_ = os.environ.get("RM_CARHOUSE_OLD") == "1"
    if old_:  # before 9. 12.: the blocks drawn once into the background (they stood still while lamps and trees moved)
        for X in (-13.0, 15.0):
            z = 190
            while z > 8:
                z0 = max(8.0, z - 40)
                panel_facade(c, cam, lambda u, v, d=0.0, X=X, sg=(1 if X > 0 else -1): (X - sg * d, v, u), z0, z, rnd.choice((5, 8)), rnd.choice(PANEL), time, rnd, lights, sky, .3 if time != 'day' else 0, (z0 + z) / 2)
                z = z0 - 14
    speed = float(o.get('speed', 50)); vz = speed / 3.6
    st0 = float(o.get('shot_t0', 0.0))
    blocks = []  # 9. 12. (his note: "domy jsou dvourozměrné"): the blocks slide past like the lamps, with an end wall toward us
    if not old_:
        rb = random.Random(int(o.get('seed', 61)) * 7 + 3)
        for X in (-13.0, 15.0):
            for k in range(4): blocks.append(dict(X=X, k=k, fl=rb.choice((5, 8, 11)), col=rb.choice(PANEL), seed=rb.randrange(10 ** 6), len=rb.choice((36.0, 40.0, 48.0)), off=rb.uniform(0, 20)))

    def houses(c, t):
        tt = t - st0; out = []
        for b in blocks:
            z0 = 3.0 + ((b['k'] * 54.0 + b['off'] - vz * tt) % 216.0); z1 = z0 + b['len']
            if z1 < 4.0: continue
            out.append((z0, z1, b))
        for (z0, z1, b) in sorted(out, key=lambda r: -r[0]):  # far first
            X = b['X']; sg = 1 if X > 0 else -1; za = max(z0, 3.2); top = 1.0 + b['fl'] * 2.8 + .4
            if z0 >= 3.2:  # the block's end wall, turned toward the car: this is what makes it read as a body, not a flat card
                end = cam.quad([(X, 0, z0), (X + sg * 12.0, 0, z0), (X + sg * 12.0, top, z0), (X, top, z0)])
                cf = P._hexc(P._fog(shade(b['col'], .78), (z0 + z1) / 2, sky)); shape(c, end, cf, max(.8, LW * min(1.0, 14 / z0)))
                sw = max(.6, 2.2 * min(1.0, 14 / z0)); sc_ = P._hexc(P._fog(shade(b['col'], .6), z0, sky))
                for f in range(1, b['fl'] + 1): p1, p2 = cam.P(X, 1.0 + f * 2.8, z0 - .01), cam.P(X + sg * 12.0, 1.0 + f * 2.8, z0 - .01); c.drawLine(*p1, *p2, ink(sw, sc_))  # panel seams
                for u in (3.0, 9.0): p1, p2 = cam.P(X + sg * u, 1.0, z0 - .01), cam.P(X + sg * u, top - .4, z0 - .01); c.drawLine(*p1, *p2, ink(sw, sc_))
                for f in range(b['fl']):  # a narrow window per floor on the end wall
                    v = 1.0 + f * 2.8 + .9
                    c.drawPath(cam.quad([(X + sg * 5.2, v, z0 - .01), (X + sg * 6.8, v, z0 - .01), (X + sg * 6.8, v + 1.3, z0 - .01), (X + sg * 5.2, v + 1.3, z0 - .01)]), fp(P._hexc(P._fog('#4A5660', z0, sky))))
            panel_facade(c, cam, lambda u, v, d=0.0, X=X, sg=sg: (X - sg * d, v, u), za, z1, b['fl'], b['col'], time, random.Random(b['seed']), [], sky, .3 if time != 'day' else 0, (za + z1) / 2)

    def road(c, t):  # dashes, lamps and trees coming toward the windscreen (depth from the clock: rule 29)
        tt = t - st0
        if blocks: houses(c, t)
        for k in range(14):
            Z = 2.0 + ((k * 6.0 - vz * tt) % 84.0)
            a1, a2 = cam.P(1.4, .02, Z), cam.P(1.4, .02, Z + 2.5); c.drawLine(*a1, *a2, ink(max(1.5, 26 / Z), '#D8D8D0', 220))
        for k in range(7):
            Z = 3.0 + ((k * 13.0 - vz * tt) % 91.0)
            b0, b1 = cam.P(-4.2, 0, Z), cam.P(-4.2, 6.5, Z); w_ = max(1.5, .25 * cam.f / Z); c.drawLine(*b0, *b1, ink(w_, '#3E3E3A'))
            b2 = cam.P(-3.0, 6.6, Z); c.drawLine(*b1, *b2, ink(w_ * .7, '#3E3E3A'))
        for k in range(9):
            Z = 4.0 + ((k * 9.7 + 5 - vz * tt) % 87.0); X = 8.0 + (k % 2) * .6
            b0, b1 = cam.P(X, 0, Z), cam.P(X, 2.2, Z); w_ = max(1.2, .18 * cam.f / Z); c.drawLine(*b0, *b1, ink(w_, '#4A3E34'))
            for a in (-0.6, 0, .6): b2 = cam.P(X + 1.2 * math.sin(a), 2.2 + 1.6 * math.cos(a), Z); c.drawLine(*b1, *b2, ink(max(1, w_ * .5), '#4A3E34'))

    coat = o.get('coat', '#6E705E')
    pas_ = [] if os.environ.get("RM_CARPASS_OLD") == "1" else list(o.get('passengers') or [])  # 10. 12. (audit 4b): people in the car
    front_, rear_ = (pas_[0] if pas_ else None), pas_[1:3]

    def front(c, t):  # car body around the windscreen, dashboard, wheel, hands
        tt = t - st0
        fr = skia.Path(); fr.addRect(skia.Rect(-900, -600, W + 900, H + 600))
        ws = skia.Path(); ws.moveTo(60, 700); ws.quadTo(80, 120, 240, 90); ws.lineTo(1700, 90); ws.quadTo(1850, 120, 1870, 700); ws.close()
        frame = skia.Op(fr, ws, skia.PathOp.kDifference_PathOp); shape(c, frame, '#4A4A46', LW * .8)
        c.drawPath(ws, ink(10, '#2A2A28'))
        rect(c, 880, 110, 1120, 170, '#3A3A38', LW * .5, r=14); c.drawRect(skia.Rect(896, 120, 1104, 160), fp('#8A949A'))  # mirror
        if rear_: _mirror_people(c, rear_, tt)
        dash = skia.Path(); dash.moveTo(-100, 700); dash.quadTo(960, 610, W + 100, 700); dash.lineTo(W + 100, H + 50); dash.lineTo(-100, H + 50); dash.close()
        shape(c, dash, '#5A5852', LW * .8); c.drawLine(-100, 724, W + 100, 724, ink(4, '#3A3A36'))
        cx, cy = 640, 820; circ(c, cx, cy, 70, '#2A2A28', LW * .6); circ(c, cx, cy, 58, '#E8E4D6', LW * .3)
        for k in range(9): a = math.radians(150 + k * 30); c.drawLine(cx + 46 * math.cos(a), cy + 46 * math.sin(a), cx + 56 * math.cos(a), cy + 56 * math.sin(a), ink(3, '#3A3A36'))
        sp = speed * (1 + .03 * math.sin(tt * 1.3)); a = math.radians(150 + min(120, sp) / 120 * 240); c.drawLine(cx, cy, cx + 48 * math.cos(a), cy + 48 * math.sin(a), ink(4, '#B83A2E'))
        if os.environ.get("RM_CARDASH_OLD") == "1":
            for k in range(3): circ(c, 1240 + k * 70, 800, 16, '#3A3A36', LW * .4)  # knobs
        else: _dash_more(c, tt, speed)  # 9. 12. (his note: "palubní deska může být hustější")
        if front_: _front_passenger(c, front_, tt, speed)
        steer = 4 * math.sin(tt * .7) + 2 * math.sin(tt * 1.9)  # small corrections
        c.save(); c.translate(760, 930); c.rotate(steer)
        c.drawOval(skia.Rect(-330, -250, 330, 250), ink(30, INK)); c.drawOval(skia.Rect(-330, -250, 330, 250), ink(22, '#2A2A28'))
        c.drawLine(-320, 0, 320, 0, ink(16, '#2A2A28')); circ(c, 0, 0, 70, '#3A3A36', LW * .5); circ(c, 0, 0, 26, '#B85A3A', LW * .4)
        for sx in (-1, 1):  # hands at a quarter to three, coat sleeves from the bottom edge
            hx, hy = sx * 300, -90
            sl = skia.Path(); sl.moveTo(hx - 70, hy + 40); sl.lineTo(hx + 70, hy + 40); sl.lineTo(hx + sx * 110 + 60, 360); sl.lineTo(hx + sx * 110 - 90, 360); sl.close(); shape(c, sl, coat, LW * .7)
            oval(c, hx - 50, hy - 46, hx + 50, hy + 50, '#E0C2A0', LW * .6)
            for j in range(3): c.drawLine(hx - 34 + j * 22, hy - 40, hx - 30 + j * 22, hy - 6, ink(3, '#B8967A'))
        c.restore()

    return dict(floor=1050, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, anim=[road], front=front, spots=[(960, 1050)])


ICONS.update(small_car=ic_small_car)
GROUND.update({'small_car'})
SETS.update(car_inside=LK._with_extras('car_inside', set_car_inside))
LK.FLOORS.update(car_inside=1050)


# ================================================================ sets around the car (29. 11. evening, after the Flow references)
def _co():
    from .curtain_estate import _colour_on
    return _colour_on()


def _bs(c, time, y):
    from .curtain_estate import blue_sky
    blue_sky(c, time, y)


def _gr():
    from .curtain_estate import grass
    return grass()
from . import curtain_berlin as CB
from . import sets as S
FL = 1050.0
PM = 320.0  # px per metre (side-on sets)


def _brick_wall(c, x0, y0, x1, y1, rnd, col='#C8C2B0'):
    c.drawRect(skia.Rect(x0, y0, x1, y1), fp(col)); bh = 30
    for r_ in range(int((y1 - y0) / bh) + 1):
        y = y0 + r_ * bh; c.drawLine(x0, y, x1, y, ink(1.6, shade(col, .82), 200)); off = (r_ % 2) * 60
        x = x0 + off
        while x < x1: c.drawLine(x, y, x, y + bh, ink(1.6, shade(col, .82), 200)); x += 120
    for _ in range(int((x1 - x0) / 140)):
        x = rnd.uniform(x0, x1 - 80); y = rnd.uniform(y0, y1 - 40); c.drawRect(skia.Rect(x, y, x + rnd.uniform(40, 120), y + 30), fp(shade(col, rnd.uniform(.9, 1.06))))


def _metal_door(c, x0, x1, y0, y1, col, rnd):
    rect(c, x0, y0, x1, y1, col, LW * .7); xm = (x0 + x1) / 2; c.drawLine(xm, y0, xm, y1, ink(LW * .5))
    for k in range(2):  # rust runs from the hinges and the bottom
        x = rnd.uniform(x0 + 20, x1 - 40); c.drawRect(skia.Rect(x, y0 + rnd.uniform(0, 200), x + 14, y1), fp('#8A5A3A', 70, blur=6))
    c.drawRect(skia.Rect(x0, y1 - 60, x1, y1), fp('#7A5A3A', 60, blur=10))
    for xx in (x0 + 30, x1 - 30):
        for yy in (y0 + 60, y1 - 80): rect(c, xx - 8, yy, xx + 8, yy + 40, '#4A4A46', LW * .2)
    for k in range(6): c.drawLine(xm - 140 + k * 20, y1 - 120, xm - 140 + k * 20, y1 - 60, ink(3, shade(col, .7)))  # vent slots
    line(c, xm + 30, (y0 + y1) / 2, xm + 70, (y0 + y1) / 2, 7, '#B8BCBC')


def set_garage_row(c, o):
    """Row of brick garages behind the housing estate: corrugated roof edge, gutter, metal double doors (grey, rust, one red);
    o.open = index 0-2 of the garage that stands open (default 1 = middle; None = all shut): workbench, tool board with
    outlines, a lamp, tyres and a jerry can inside. The open door leaves are drawn in front of the figures (front layer):
    keep people out of x 600-680 and 1240-1320 when it is open. A car goes inside with props (small_car view "rear", y 1000)."""
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 71))); lights, bulbs = [], []
    CS._sky(c, time, 300); _bs(c, time, 300)
    for _ in range(5):  # bare trees and the backs of panel blocks far behind
        x = rnd.uniform(0, W); c.drawRect(skia.Rect(x, 120, x + rnd.uniform(200, 400), 330), fp('#A8A698', 150))
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    _brick_wall(c, -900, 170, W + 900, FL, rnd)
    poly(c, [(-900, 150), (W + 900, 150), (W + 900, 196), (-900, 196)], '#7E7C74', LW * .6)  # roof edge
    for k in range(-20, 60): c.drawLine(k * 40, 150, k * 40 + 6, 196, ink(3, '#5E5C56'))  # corrugation
    line(c, -900, 206, W + 900, 206, 16, INK); line(c, -900, 206, W + 900, 206, 10, '#8A8A84')  # gutter
    doors = [(-420, 200), (680, 1240), (1780, 2340)]; cols = ['#8E9294', '#9A5A42', '#7E8A84']
    op = o.get('open', 1); door_rect = None; front_parts = []
    for i, (x0, x1) in enumerate(doors):
        y0 = FL - 2.1 * PM
        rect(c, x0 - 30, y0 - 30, x1 + 30, FL, '#B8B2A0', LW * .6)
        if op == i:
            c.drawRect(skia.Rect(x0, y0, x1, FL), fp('#3A3834'))  # inside
            c.drawRect(skia.Rect(x0, y0, x1, y0 + 40), fp('#2A2826'))
            rect(c, x0 + 30, FL - 300, x0 + 260, FL - 280, '#7A5A3C', LW * .4)  # workbench
            for lx in (x0 + 40, x0 + 250): c.drawLine(lx, FL - 280, lx, FL - 20, ink(8, '#5A4430'))
            rect(c, x0 + 40, y0 + 120, x0 + 250, y0 + 300, '#6A5A44', LW * .3)  # tool board with outlines
            for k in range(5): c.drawLine(x0 + 60 + k * 38, y0 + 140, x0 + 60 + k * 38, y0 + 230 + (k % 2) * 30, ink(5, '#B8BCBC'))
            c.drawLine(x0 + 200, y0 + 40, x0 + 200, y0 + 90, ink(2, '#2A2A28')); poly(c, [(x0 + 180, y0 + 90), (x0 + 220, y0 + 90), (x0 + 232, y0 + 112), (x0 + 168, y0 + 112)], '#4A4E48', LW * .3)
            lamp = time != 'day' or True
            c.drawRect(skia.Rect(x0 + 168, y0 + 112, x0 + 232, y0 + 116), fp('#FFE6A8')); bulbs.append((x0 + 200, y0 + 112, 260, '#FFE6A8', 90))
            lights.append(('oval', x0 + 200, FL - 40, 300, 60, .35))
            for k in range(2): circ(c, x1 - 90, FL - 60 - k * 90, 55, '#2A2A28', LW * .4); circ(c, x1 - 90, FL - 60 - k * 90, 22, '#4A4A46', LW * .2)  # tyres
            rect(c, x0 + 290, FL - 120, x0 + 350, FL - 10, '#5E6A44', LW * .4, r=4)  # jerry can
            rect(c, x1 - 200, y0 + 150, x1 - 40, y0 + 162, '#7A5A3C', LW * .3)  # shelf
            for k in range(4): rect(c, x1 - 190 + k * 38, y0 + 110, x1 - 164 + k * 38, y0 + 150, rnd.choice(('#B8B4A8', '#8A7A58', '#9A5A42')), LW * .2)
            c.drawRect(skia.Rect(x0, y0, x1, FL), fp('#000000', 40))
            door_rect = (x0, y0, x1, FL); col = cols[i]

            def leaves(c, t, x0=x0, x1=x1, y0=y0, col=col):  # open leaves swing toward the camera (seen narrow)
                for (xa, xb, sg) in ((x0 - 110, x0, -1), (x1, x1 + 110, 1)):
                    p = skia.Path(); p.moveTo(xa if sg < 0 else xb, y0 - 30); p.lineTo(xb if sg < 0 else xa, y0); p.lineTo(xb if sg < 0 else xa, FL); p.lineTo(xa if sg < 0 else xb, FL + 30); p.close()
                    shape(c, p, col, LW * .6); c.drawPath(p, fp('#000000', 30))
            front_parts.append(leaves)
        else:
            _metal_door(c, x0, x1, y0, FL, cols[i], rnd)
    c.drawRect(skia.Rect(-900, FL, W + 900, H + 10), fp('#9A988E'))  # concrete apron
    for k in range(-1, 9): c.drawLine(k * 270, FL, k * 270 - 40, H, ink(2, '#7E7C74'))
    for _ in range(30): x_ = rnd.uniform(0, W); c.drawLine(x_, FL + 2, x_ + rnd.uniform(-3, 3), FL - rnd.uniform(6, 16), ink(2, '#6E7458'))  # weeds at the wall
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))

    def front(c, t):
        for f in front_parts: f(c, t)
    return dict(floor=FL, ambient=CS.AMB[time] if time != 'day' else ('#DCD6CA' if _co() else '#C4C8CC'), lights=lights, bulbs=bulbs, outdoor=True,
                front=front if front_parts else None, doors=[door_rect] if door_rect else [], spots=[(300, FL), (960, FL), (1600, FL)])


def petrol_pump(c, x, y, s=1.0, col='#B8573E'):
    """Old petrol pump ~1.9 m with a round-topped head, dial window and hose (x, y = ground under the middle)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    rect(c, -120, -40, 120, 0, '#8A8882', LW * .5)
    b = skia.Path(); b.moveTo(-90, -40); b.lineTo(-90, -500); b.quadTo(-90, -610, 0, -610); b.quadTo(90, -610, 90, -500); b.lineTo(90, -40); b.close(); shape(c, b, col, LW * .8)
    rect(c, -60, -520, 60, -420, '#E8E4D6', LW * .5, r=8); [c.drawLine(-44 + k * 22, -500, -44 + k * 22, -480, ink(3, '#3A3A36')) for k in range(5)]
    rect(c, -60, -400, 60, -380, shade(col, .8), LW * .3)
    h = skia.Path(); h.moveTo(90, -350); h.quadTo(200, -300, 150, -120); h.quadTo(130, -60, 110, -200); c.drawPath(h, ink(9, INK)); c.drawPath(h, ink(5, '#2E2E2C'))
    rect(c, 90, -380, 130, -300, '#3A3A36', LW * .4, r=4)  # nozzle holder
    c.restore()


def oil_can(c, x, y, s=1.0, tilt=0.0):
    """Measuring can for two-stroke oil (x, y = bottom centre)."""
    c.save(); c.translate(x, y); c.rotate(-tilt * 40); c.scale(s, s)
    poly(c, [(-50, 0), (50, 0), (44, -120), (-44, -120)], '#B8573E', LW * .5); c.drawLine(40, -100, 110, -170, ink(10, INK)); c.drawLine(40, -100, 110, -170, ink(6, '#B8573E'))
    h = skia.Path(); h.moveTo(-40, -110); h.quadTo(-80, -170, -10, -150); c.drawPath(h, ink(6, INK))
    for k in range(3): c.drawLine(-40, -30 - k * 30, -20, -30 - k * 30, ink(2, '#E8E4D6'))
    c.restore()


def set_petrol_station(c, o):
    """Small petrol station by a country road: flat-roofed concrete kiosk with a window, door and a tin awning, one pump on a
    concrete island (pump_col: its colour - the warm accent), telegraph pole with sagging wires, fields and low hills. Side-on,
    floor y 1050 (cars and people stand on the forecourt). Put the car at x ~1100 with its filler next to the pump (x 700)."""
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 73))); lights, bulbs = [], []
    hz = 640.0; CS._sky(c, time, hz); _bs(c, time, hz)
    for k in range(3):  # low hills, rows of poplars
        p = skia.Path(); p.moveTo(-900, hz); [p.lineTo(x, hz - 40 - 30 * math.sin(x / 300 + k * 2) - k * 10) for x in range(-900, W + 950, 50)]; p.lineTo(W + 900, hz + 10); p.close()
        c.drawPath(p, fp(P._hexc(P._fog('#7E846A', 200 - k * 50, CS.SKY[time][1]))))
    for x in (1500, 1560, 1640): line(c, x, hz, x, hz - 120, 5, '#5A604A'); oval(c, x - 18, hz - 170, x + 18, hz - 60, '#6E7656', LW * .3)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    c.drawRect(skia.Rect(-900, hz, W + 900, FL - 60), fp('#8E9064' if _co() else '#8A8C6E'))  # field
    for k in range(10): c.drawLine(-900, hz + 10 + k * k * 4, W + 900, hz + 10 + k * k * 4, ink(2, '#7A7C5E', 150))
    # telegraph pole with wires
    line(c, 1760, 120, 1760, FL - 40, 16, INK); line(c, 1760, 120, 1760, FL - 40, 10, '#6A5A44'); line(c, 1700, 160, 1820, 160, 8, '#5A4A38')
    for k in range(3):
        p = skia.Path(); p.moveTo(-900, 260 + k * 18); p.quadTo(800, 330 + k * 18, 1700 + k * 50, 160); c.drawPath(p, ink(2, '#2A2A28', 200))
    # kiosk
    kx0, kx1, ky0 = 860, 1500, FL - 2.9 * PM
    rect(c, kx0, ky0, kx1, FL - 40, '#C8C2B2', LW * .8); CB._plaster(c, kx0 + 20, ky0 + 40, kx1 - 20, FL - 80, rnd, 3, '#D8D2C2')
    rect(c, kx0 - 30, ky0 - 40, kx1 + 30, ky0 + 10, '#A8A498', LW * .6)  # roof slab
    rect(c, kx0 + 80, ky0 + 200, kx0 + 400, ky0 + 520, '#5E6A74', LW * .6); c.drawLine(kx0 + 240, ky0 + 200, kx0 + 240, ky0 + 520, ink(LW * .5))
    lit = time != 'day'
    if lit: c.drawRect(skia.Rect(kx0 + 80, ky0 + 200, kx0 + 400, ky0 + 520), fp('#F2D58A', 160)); lights.append(('pool', kx0 + 240, ky0 + 360, 400, .4))
    poly(c, [(kx0 + 40, ky0 + 170), (kx0 + 440, ky0 + 170), (kx0 + 480, ky0 + 240), (kx0 + 0, ky0 + 240)], '#8A8E8E', LW * .5)  # tin awning
    rect(c, kx0 + 480, ky0 + 200, kx0 + 760, FL - 40, '#7A7E78', LW * .6); circ(c, kx0 + 720, FL - 400, 8, '#B8BCBC', LW * .3)  # door
    line(c, kx1 + 20, ky0, kx1 + 20, FL - 40, 14, '#8E8E86')  # drainpipe
    c.drawRect(skia.Rect(-900, FL - 60, W + 900, H + 10), fp('#A6A49A')); c.drawLine(-900, FL - 60, W + 900, FL - 60, ink(LW * .4, '#7E7C74'))  # forecourt
    for _ in range(6): x_ = rnd.uniform(0, W); c.drawLine(x_, FL - 30, x_ + rnd.uniform(-80, 80), FL + rnd.uniform(-10, 30), ink(1.6, '#86847A'))
    rect(c, 520, FL - 60, 880, FL - 20, '#B8B4A8', LW * .5)  # pump island
    petrol_pump(c, 700, FL - 50, .98, o.get('pump_col', '#B8573E'))
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    return dict(floor=FL, ambient=CS.AMB[time] if time != 'day' else ('#DED8CC' if _co() else '#C8CCD0'), lights=lights, bulbs=bulbs, outdoor=True,
                spots=[(380, FL), (1100, FL), (1600, FL)], doors=[(kx0 + 480, ky0 + 200, kx0 + 760, FL - 40)])


def set_car_office(c, o):
    """Office where car orders are filed (1970s-80s): window band, grey filing cabinets, coat stand, wall clock, desk with a
    desk lamp, stamp and ink pad, stacks of order forms. The desk front is drawn in front of the clerk (front layer):
    the clerk sits behind it at x 1300-1600 ("sit": true, face -1); the visitor stands at x 500-1000."""
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 75))); lights, bulbs = [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, FL), fp('#D2CCB6')); c.drawRect(skia.Rect(-900, 660, W + 900, FL), fp('#A4A48C')); c.drawLine(-900, 660, W + 900, 660, ink(LW * .5, '#6E6E58'))
    CB._plaster(c, 0, 60, W, 620, rnd, 3)
    wx0, wx1, wy0, wy1 = 120, 1100, 90, 560  # window band
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1)
    from .curtain_estate import _panel_wall
    _panel_wall(c, wx0 - 200, wx1 + 200, wy1 + 260, 40, 7, rnd, time, [], [], ent=None, seam_w=2, near=False); c.restore()
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), ink(LW * .8))
    for k in range(1, 4): line(c, wx0 + k * (wx1 - wx0) / 4, wy0, wx0 + k * (wx1 - wx0) / 4, wy1, 10, '#8E9294')
    rect(c, wx0 - 20, wy1, wx1 + 20, wy1 + 22, '#B8B4A8', LW * .4)
    for k in range(2):  # filing cabinets
        x0 = 1560 + k * 190; rect(c, x0, FL - 1.32 * PM, x0 + 180, FL, '#8E9290', LW * .6)
        for j in range(4): rect(c, x0 + 14, FL - 1.32 * PM + 16 + j * 100, x0 + 166, FL - 1.32 * PM + 100 + j * 100, '#9A9E9C', LW * .3); line(c, x0 + 70, FL - 1.32 * PM + 50 + j * 100, x0 + 110, FL - 1.32 * PM + 50 + j * 100, 6, '#5A5E5C')
    for k in range(3): rect(c, 1580 + k * 50, FL - 1.32 * PM - 90, 1620 + k * 50, FL - 1.32 * PM, ('#B8573E', '#6E7A84', '#8A7A58')[k], LW * .3)  # binders
    cx, cy = 1400, 230; circ(c, cx, cy, 62, '#F2EEE2', LW * .6); circ(c, cx, cy, 4, INK, 0)  # wall clock (stopped at ten to three)
    c.drawLine(cx, cy, cx + 30, cy - 18, ink(5, INK)); c.drawLine(cx, cy, cx - 10, cy - 46, ink(3, INK))
    line(c, 1240, 340, 1240, FL, 8, '#6A5040'); [line(c, 1240, 360, 1240 + sx * 40, 330, 6, '#6A5040') for sx in (-1, 1)]  # coat stand
    p = skia.Path(); p.moveTo(1222, 350); p.quadTo(1240, 336, 1258, 350); p.lineTo(1290, 420); p.lineTo(1300, 700); p.quadTo(1240, 716, 1180, 700); p.lineTo(1190, 420); p.close(); shape(c, p, '#7A7C70', LW * .5)  # a coat on it
    c.drawLine(1240, 360, 1240, 690, ink(2, '#5A5C52'))
    c.drawRect(skia.Rect(-900, FL, W + 900, H + 10), fp('#9A8E78'))
    for k in range(-2, 14): c.drawLine(k * 180, FL, k * 180 - 50, H, ink(2, '#867A64'))

    def front(c, t):
        dy = FL - .66 * PM; dx0, dx1 = 1120, 1880
        rect(c, dx0, dy, dx1, dy + 22, '#8A6A48', LW * .6); rect(c, dx0 + 10, dy + 22, dx1 - 10, FL, '#7A5C3E', LW * .6)
        for k in range(3): rect(c, dx0 + 30, dy + 50 + k * 80, dx0 + 260, dy + 120 + k * 80, '#86663E', LW * .3)
        for k in range(5): rect(c, dx0 + 60 - k * 3, dy - 10 - k * 8, dx0 + 260 - k * 3, dy - 2 - k * 8, '#F2EEE2', LW * .25)  # order forms
        rect(c, dx0 + 320, dy - 14, dx0 + 400, dy, '#3A2E2E', LW * .3); rect(c, dx0 + 330, dy - 12, dx0 + 390, dy - 4, '#8A2E2E', 0)  # ink pad
        rect(c, dx0 + 430, dy - 60, dx0 + 450, dy - 16, '#6A4A30', LW * .3); rect(c, dx0 + 414, dy - 16, dx0 + 466, dy, '#5A3A28', LW * .3)  # stamp
        rect(c, dx0 + 520, dy - 14, dx0 + 640, dy, '#B8573E', LW * .3)  # red folder (warm accent)
        c.drawLine(dx1 - 160, dy, dx1 - 150, dy - 160, ink(6, INK)); poly(c, [(dx1 - 180, dy - 200), (dx1 - 120, dy - 170), (dx1 - 140, dy - 140), (dx1 - 200, dy - 170)], '#5E6A5A', LW * .4)  # desk lamp
    return dict(floor=FL, ambient='#E8E6DE', lights=lights, bulbs=bulbs, outdoor=False, windows=[(wx0, wy0, wx1, wy1)], front=front,
                spots=[(600, FL), (900, FL), (1450, FL)], exit_x=-200)


def set_panel_kitchen(c, o):
    """Small kitchen in a panel flat (1970s-80s): laminate cupboards with a worktop, enamel gas stove with a kettle, small
    fridge, window with the next block outside, radiator, little table with an oilcloth (chairs: "sit": true at x 1250 / 1600).
    o: time, seed. Side-on, floor y 1050."""
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 77))); lights, bulbs = [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, FL), fp('#E2DCC8'))
    for yy in range(560, 760, 40):  # tiled splashback
        for xx in range(-40, 900, 40): rect(c, xx, yy, xx + 40, yy + 40, '#E8E8DE', 1.5, v='#B8B8AE')
    for (x0, x1) in ((-40, 300), (300, 640)):  # wall cupboards
        rect(c, x0, 120, x1, 440, '#D8CCA8', LW * .6); c.drawLine((x0 + x1) / 2, 120, (x0 + x1) / 2, 440, ink(LW * .4)); [line(c, (x0 + x1) / 2 + sx * 20, 400, (x0 + x1) / 2 + sx * 20, 360, 5, '#8A8A84') for sx in (-1, 1)]
    rect(c, -60, 740, 640, 770, '#B8B4A0', LW * .6)  # worktop
    for x0 in (-40, 300): rect(c, x0, 770, x0 + 340, FL - 10, '#D8CCA8', LW * .6); line(c, x0 + 150, 800, x0 + 190, 800, 6, '#8A8A84')
    rect(c, 660, 720, 900, FL - 10, '#ECEAE2', LW * .7)  # gas stove
    for xx in (720, 840): circ(c, xx, 728, 26, '#3A3A36', LW * .4)
    rect(c, 680, 800, 880, 990, '#D8D6CE', LW * .4); line(c, 700, 790, 860, 790, 5, '#8A8A84')
    k_ = skia.Path(); k_.moveTo(810, 724); k_.lineTo(800, 650); k_.quadTo(840, 630, 880, 650); k_.lineTo(870, 724); k_.close(); shape(c, k_, '#B8573E', LW * .5)  # kettle (warm)
    rect(c, 920, 620, 1100, FL - 10, '#F2F0E8', LW * .7); line(c, 1080, 660, 1080, 760, 6, '#8A8A84')  # small fridge
    wx0, wx1, wy0, wy1 = 1180, 1640, 150, 600
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1)
    from .curtain_estate import _panel_wall
    _panel_wall(c, wx0 - 300, wx1 + 300, wy1 + 380, 46, 8, rnd, time, [], [], ent=None, seam_w=2, near=False); c.restore()
    rect(c, wx0 - 16, wy0 - 16, wx1 + 16, wy0, '#ECEAE2', LW * .6); rect(c, wx0 - 16, wy1, wx1 + 16, wy1 + 20, '#ECEAE2', LW * .6)
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), ink(LW * .7)); line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 12, '#ECEAE2')
    c.drawRect(skia.Rect(wx0, wy0, wx0 + 140, wy1), fp('#F4F0E4', 120)); c.drawRect(skia.Rect(wx1 - 140, wy0, wx1, wy1), fp('#F4F0E4', 120))  # net curtains
    rect(c, 1220, 660, 1600, 780, '#D8D6CE', LW * .5); [c.drawLine(1240 + k * 30, 670, 1240 + k * 30, 770, ink(3, '#B8B6AE')) for k in range(12)]  # radiator
    c.drawRect(skia.Rect(-900, FL, W + 900, H + 10), fp('#A89A80'))
    for k in range(-2, 14): c.drawLine(k * 160, FL, k * 160 - 50, H, ink(2, '#968A72'))
    rect(c, 1300, FL - .74 * PM, 1560, FL - .74 * PM + 20, '#C8D2DA', LW * .5)  # table with oilcloth
    for lx in (1320, 1540): line(c, lx, FL - .74 * PM + 20, lx, FL, 8, '#8A8A84')
    if time != 'day': bulbs.append((1430, 60, 400, '#FFE6A8', 90)); lights.append(('pool', 1430, 700, 600, .45))
    c.drawLine(1430, -20, 1430, 40, ink(3, INK)); poly(c, [(1390, 40), (1470, 40), (1490, 80), (1370, 80)], '#E8D8A8', LW * .4)  # ceiling lamp
    return dict(floor=FL, ambient='#EAE6DA' if time == 'day' else CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=False,
                windows=[(wx0, wy0, wx1, wy1)], spots=[(400, FL), (1250, FL), (1600, FL)], exit_x=-200)


def ic_petrol_pump(c, t, o): petrol_pump(c, 0, 200, .5, o.get('col', '#B8573E'))
def ic_oil_can(c, t, o): oil_can(c, 0, 120, 1.4, float(o.get('tilt', 0)))


ICONS.update(petrol_pump=ic_petrol_pump, oil_can=ic_oil_can)
SETS.update(garage_row=LK._with_extras('garage_row', set_garage_row), petrol_station=LK._with_extras('petrol_station', set_petrol_station),
            car_office=LK._with_extras('car_office', set_car_office), panel_kitchen=LK._with_extras('panel_kitchen', set_panel_kitchen))
LK.FLOORS.update(garage_row=FL, petrol_station=FL, car_office=FL, panel_kitchen=FL)
S.SEATS.update(car_office=900, panel_kitchen=900)
P.PERSP.update(garage_row=lambda sp: (538.0, 1.6), petrol_station=lambda sp: (538.0, 1.6), car_office=lambda sp: (538.0, 1.6), panel_kitchen=lambda sp: (538.0, 1.6))


# ================================================================ more of the housing estate (29. 11. night, after the Flow references)
def _far_blocks(c, time, y_base, rnd, pxm=40.0, x0=-200, x1=2120):
    from .curtain_estate import _panel_wall
    sky = CS.SKY[time][1]; x = x0
    while x < x1:
        w = rnd.uniform(500, 900); fl = rnd.choice((5, 8)); yb = y_base - rnd.uniform(0, 30)
        c.save(); _panel_wall(c, x, x + w, yb, pxm, fl, rnd, time, [], [], ent=None, seam_w=1.5, near=False); c.restore()
        top = yb - (1.0 + fl * 2.8 + .4) * pxm; c.drawRect(skia.Rect(x - 2, top - 4, x + w + 2, yb), fp(sky, 110))  # distance haze
        x += w + rnd.uniform(120, 360)


def _bare_tree_flat(c, x, y, h, rnd, col='#4A3E34'):
    def br(x0, y0, a, L_, d):
        if d == 0: return
        x1, y1 = x0 + L_ * math.cos(a), y0 - L_ * math.sin(a); c.drawLine(x0, y0, x1, y1, ink(max(1.5, d * 2.2), col))
        for s_ in (-1, 1): br(x1, y1, a + s_ * rnd.uniform(.3, .6), L_ * rnd.uniform(.55, .75), d - 1)
    line(c, x, y, x, y - h * .45, max(5, h * .03), col)
    for a in (1.15, 1.57, 2.0): br(x, y - h * .45, a + rnd.uniform(-.1, .1), h * .3, 4)


def set_bus_stop(c, o):
    """Concrete bus shelter on the estate road: thick side slabs, a flat roof slab, a wooden bench (sit: true at x 560-1000,
    no chair is drawn), a lamp, a stop sign on a pole (blank plate), the road in front, panel blocks and bare trees behind.
    Side-on, floor y 1050 (the pavement inside the shelter)."""
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 81))); lights, bulbs = [], []
    CS._sky(c, time, 640); _bs(c, time, 640)
    _far_blocks(c, time, 640, rnd)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    c.drawRect(skia.Rect(-900, 640, W + 900, FL - 40), fp(_gr()))  # grass behind
    for x in (120, 1500, 1720): _bare_tree_flat(c, x, 700, 520, rnd, P._hexc(P._fog('#4A3E34', 60, CS.SKY[time][1])))
    sx0, sx1, top = 380, 1180, FL - 2.5 * PM
    rect(c, sx0, top + 40, sx1, FL, '#A29E92', LW * .9)  # back slab
    for _ in range(5):
        x = rnd.uniform(sx0, sx1 - 60); c.drawRect(skia.Rect(x, top + rnd.uniform(60, 200), x + rnd.uniform(16, 50), FL - rnd.uniform(0, 120)), fp('#8E8A80', 60, blur=8))
    rect(c, sx0 - 140, top + 10, sx0 + 20, FL + 10, '#B2AEA2', LW * .9); c.drawRect(skia.Rect(sx0 - 20, top + 10, sx0 + 20, FL + 10), fp('#8E8A80'))  # thick side slab (left)
    rect(c, sx1 - 20, top + 30, sx1 + 40, FL + 10, '#A8A498', LW * .7)  # right edge
    poly(c, [(sx0 - 180, top - 20), (sx1 + 140, top + 10), (sx1 + 140, top + 50), (sx0 - 180, top + 26)], '#C4C0B4', LW * .7)  # roof slab
    c.drawRect(skia.Rect(sx0 + 20, top + 50, sx1 - 20, top + 110), fp('#000000', 40, blur=14))
    # bench: concrete legs, three wooden slats
    for lx in (600, 960): poly(c, [(lx - 40, FL), (lx + 40, FL), (lx + 30, FL - 150), (lx - 30, FL - 150)], '#C8C4B8', LW * .5)
    rect(c, 520, FL - 166, 1040, FL - 144, '#8A6A48', LW * .4); rect(c, 520, FL - 300, 1040, FL - 280, '#8A6A48', LW * .4); rect(c, 520, FL - 250, 1040, FL - 230, '#8A6A48', LW * .4)
    for lx in (580, 980): line(c, lx, FL - 300, lx, FL - 166, 8, '#6A6862')
    # stop sign pole and lamp
    line(c, 1420, FL - 4, 1420, 380, 10, INK); line(c, 1420, FL - 4, 1420, 380, 6, '#8E9294'); rect(c, 1370, 300, 1470, 420, '#E8E4D6', LW * .6); circ(c, 1420, 360, 36, '#5E6A74', LW * .4)
    line(c, 1640, FL - 4, 1640, 40, 14, INK); line(c, 1640, FL - 4, 1640, 40, 9, '#9A9A92'); line(c, 1640, 40, 1560, 30, 8, INK)
    on = time != 'day'; oval(c, 1520, 20, 1600, 50, '#F2D58A' if on else '#C8C2B0', LW * .4)
    if on: bulbs.append((1560, 46, 360, '#FFE2A0', 90)); lights.append(('pool', 1560, FL, 420, .5))
    c.drawRect(skia.Rect(-900, FL - 40, W + 900, FL + 30), fp('#A6A49A'))  # pavement
    line(c, -900, FL + 30, W + 900, FL + 30, 12, '#8E8C84')  # kerb
    c.drawRect(skia.Rect(-900, FL + 36, W + 900, H + 10), fp('#5E5E5A'))  # road
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    return dict(floor=FL, ambient=CS.AMB[time] if time != 'day' else ('#DCD6CA' if _co() else '#C4C8CC'), lights=lights, bulbs=bulbs, outdoor=True,
                spots=[(700, FL), (1200, FL), (1600, FL)])


def set_panel_stairwell(c, o):
    """Stairwell of a panel block: landing with a flat door (left) and the lift door with a wired-glass window and a call
    button (middle), green oil-paint dado, a window on the half-landing, a concrete flight rising to the right with a metal
    railing and a plastic handrail (railing in front of the figures; walking up uses the engine's stairs ramp).
    o: time, lift (True), seed. Side-on, floor y 1050."""
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 83))); lights, bulbs = [], []
    c.drawRect(skia.Rect(-900, -600, W + 900, FL), fp('#D8D4C6')); c.drawRect(skia.Rect(-900, 640, W + 900, FL), fp('#7E9070'))
    c.drawLine(-900, 640, W + 900, 640, ink(LW * .5, '#5E6E52'))
    CB._plaster(c, 0, 40, W, 620, rnd, 4)
    for _ in range(4):  # chipped paint on the dado
        x = rnd.uniform(0, W); p = skia.Path(); p.addOval(skia.Rect(x, rnd.uniform(700, 980), x + rnd.uniform(30, 80), rnd.uniform(1000, 1030))); c.drawPath(p, fp('#B8B6A4')); c.drawPath(p, ink(1.5, '#5E6E52'))
    # flat door
    rect(c, 120, FL - 2.05 * PM, 120 + .9 * PM, FL, '#9A7A54', LW * .7); rect(c, 120 + .65 * PM, FL - 1.1 * PM, 120 + .8 * PM, FL - 1.04 * PM, '#B8BCBC', LW * .3)
    rect(c, 120 + .3 * PM, FL - 1.6 * PM, 120 + .6 * PM, FL - 1.5 * PM, '#D8D0B8', LW * .2); circ(c, 120 + .45 * PM, FL - 1.75 * PM, 8, '#3A3A36', 0)  # name plate, spy hole
    rect(c, 110, FL - 14, 120 + .9 * PM + 10, FL + 6, '#7A6A54', LW * .3)  # doormat
    rect(c, 120 + 1.05 * PM, FL - 1.5 * PM, 120 + 1.15 * PM, FL - 1.35 * PM, '#E8E4D6', LW * .3); circ(c, 120 + 1.1 * PM, FL - 1.42 * PM, 6, '#3A3A36', 0)  # bell
    if o.get('lift', True):  # lift door (wired glass window, call button)
        lx0 = 620; rect(c, lx0 - 16, FL - 2.15 * PM, lx0 + .95 * PM + 16, FL, '#8A8E84', LW * .7); rect(c, lx0, FL - 2.05 * PM, lx0 + .95 * PM, FL, '#8E9A7E', LW * .6)
        for _ in range(6): x = rnd.uniform(lx0 + 10, lx0 + .9 * PM); y = rnd.uniform(FL - 2 * PM, FL - 40); c.drawOval(skia.Rect(x, y, x + rnd.uniform(16, 50), y + rnd.uniform(10, 40)), fp('#C8C4B0'))
        rect(c, lx0 + .3 * PM, FL - 1.75 * PM, lx0 + .62 * PM, FL - 1.3 * PM, '#B8C4C4', LW * .4)
        for k in range(6): c.drawLine(lx0 + .3 * PM + k * 18, FL - 1.75 * PM, lx0 + .3 * PM + k * 18, FL - 1.3 * PM, ink(1.2, '#7E8A8A'))
        line(c, lx0 + .75 * PM, FL - 1.0 * PM, lx0 + .85 * PM, FL - 1.0 * PM, 7, '#B8BCBC')
        rect(c, lx0 + 1.1 * PM, FL - 1.45 * PM, lx0 + 1.22 * PM, FL - 1.25 * PM, '#C8C2A8', LW * .3); circ(c, lx0 + 1.16 * PM, FL - 1.35 * PM, 9, '#B8573E' if o.get('called') else '#3A3A36', LW * .2)
    wx0, wx1, wy0, wy1 = 1080, 1320, 130, 460  # window on the half-landing (diffuse)
    c.drawRect(skia.Rect(wx0 - 26, wy0 - 26, wx1 + 26, wy1 + 26), fp('#C8C4B6'))  # deep reveal in the panel
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1 + 200)
    from .curtain_estate import _panel_wall
    _panel_wall(c, wx0 - 300, wx1 + 300, wy1 + 420, 30, 8, rnd, time, [], [], ent=None, seam_w=1.5, near=False)
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), fp('#E8ECEE', 70)); c.restore()  # dusty glass
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), ink(14, '#ECEAE2')); c.drawRect(skia.Rect(wx0 - 7, wy0 - 7, wx1 + 7, wy1 + 7), ink(LW * .6))
    line(c, (wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1, 12, '#ECEAE2'); line(c, wx0, wy0 + 110, wx1, wy0 + 110, 10, '#ECEAE2')
    line(c, wx1 - 26, wy0 + 200, wx1 - 26, wy0 + 260, 6, '#B8BCBC')  # handle
    rect(c, wx0 - 34, wy1 + 20, wx1 + 34, wy1 + 40, '#B8B4A8', LW * .4)  # sill
    line(c, -900, 30, W + 900, 30, 10, '#9A9A92')  # wiring conduit along the ceiling
    # stairs
    SX0, STEP_W, STEP_H, N = 1180, 70, 44, 11
    pts = [(SX0, FL)]
    for i in range(N): sx = SX0 + i * STEP_W; sy = FL - STEP_H * (i + 1); pts += [(sx, sy), (sx + STEP_W, sy)]
    pts += [(SX0 + N * STEP_W, FL)]; poly(c, pts, '#A8A498', LW * .5)
    for i in range(N): sx = SX0 + i * STEP_W; sy = FL - STEP_H * (i + 1); c.drawLine(sx, sy, sx + STEP_W, sy, ink(4, '#7E7A70')); c.drawLine(sx, sy, sx, sy + STEP_H, ink(2.5, '#8A867C'))
    c.drawRect(skia.Rect(-900, FL, W + 900, H + 10), fp('#A49E8E'))
    for _ in range(300): x = rnd.uniform(-20, W + 20); y = rnd.uniform(FL + 4, H); c.drawCircle(x, y, rnd.uniform(1.5, 4), fp(rnd.choice(('#8A8476', '#B8B2A2', '#6E6A60'))))  # terrazzo
    hr = FL - 300

    def railing(c_, t_=0.0):
        yb = FL + 26; x0 = SX0 + 2 * STEP_W
        for i in range(2, N, 1):
            sx = SX0 + i * STEP_W + 35; line(c_, sx, yb - STEP_H * (i + 1), sx, hr + 86 - (sx - SX0 + 20) * STEP_H / STEP_W, 4, '#2A2C2A')
        line(c_, x0, hr + 86 - (x0 - SX0 + 20) * STEP_H / STEP_W, SX0 + N * STEP_W + 60, hr + 86 - (N * STEP_W + 80) * STEP_H / STEP_W, 13, INK)
        line(c_, x0, hr + 86 - (x0 - SX0 + 20) * STEP_H / STEP_W, SX0 + N * STEP_W + 60, hr + 86 - (N * STEP_W + 80) * STEP_H / STEP_W, 7, '#4A3A2E')  # plastic handrail
        line(c_, x0 + 35, yb - STEP_H * 3, x0 + 35, hr + 86 - (x0 + 35 - SX0 + 20) * STEP_H / STEP_W, 7, '#2A2C2A')
    lights.append(('pool', 700, 60, 500, .3))
    return dict(floor=FL, ambient='#E2E2D8' if time == 'day' else CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=False,
                windows=[(wx0, wy0, wx1, wy1)], doors=[(120, FL - 2.05 * PM, 120 + .9 * PM, FL)], front=railing,
                stairs=(SX0, SX0 + N * STEP_W, STEP_H / STEP_W, STEP_W), spots=[(400, FL), (900, FL), (1100, FL)])


def set_estate_court(c, o):
    """Courtyard between the panel blocks: blocks behind (balconies with washing), worn grass, a concrete path, a carpet-beating
    frame (o.carpet: a rug hangs on it), a sandpit with a bucket, a bench (sit: true at x 1500-1760), young trees on stakes.
    Side-on, floor y 1050 (the path)."""
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 85))); lights, bulbs = [], []
    from .curtain_estate import _panel_wall
    CS._sky(c, time, 200); _bs(c, time, 200)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    _panel_wall(c, -200, W + 200, 700, 52, 8, rnd, time, lights, bulbs, ent=None, seam_w=2, near=False)
    from .curtain_estate import ACC
    for k in range(5):  # balconies sticking out, some with washing (parapets in the block's colour)
        bx = 160 + k * 380 + rnd.uniform(-30, 30); bacc = ACC[(k * 2) % len(ACC)] if k % 2 else ACC[0]
        for f in range(1, 7, 2):
            by = 700 - 52 - f * 2.8 * 52
            rect(c, bx, by - 60, bx + 150, by, bacc if _co() else '#B8B4A8', LW * .3)
            if _co():
                from .curtain_estate import weather
                weather(c, bx, by - 60, bx + 150, by, bacc, rnd, .8)
            if rnd.random() < .4:
                for j in range(4): c.drawRect(skia.Rect(bx + 10 + j * 34, by - 92, bx + 34 + j * 34, by - 62), fp(rnd.choice(('#E8E4DA', '#B8C4CC', '#D8C8B8'))))
    c.drawRect(skia.Rect(-900, 700, W + 900, FL - 20), fp(_gr()))  # grass
    for _ in range(14): x = rnd.uniform(0, W); c.drawOval(skia.Rect(x, rnd.uniform(740, 990), x + rnd.uniform(80, 260), rnd.uniform(1000, 1030)), fp('#9A9078', 140))  # trodden bare patches
    for x in (220, 1880): _bare_tree_flat(c, x, 900, 420, rnd); [line(c, x + d, 900, x + d * .3, 720, 4, '#7A6A54') for d in (-40, 40)]  # stakes
    # carpet-beating frame
    fx0, fx1, fy = 560, 980, FL - 1.9 * PM
    for xx in (fx0, fx1): line(c, xx, FL - 10, xx, fy, 12, INK); line(c, xx, FL - 10, xx, fy, 7, '#6E7270')
    line(c, fx0 - 10, fy, fx1 + 10, fy, 12, INK); line(c, fx0 - 10, fy, fx1 + 10, fy, 7, '#6E7270')
    line(c, fx0, fy + .45 * PM, fx1, fy + .45 * PM, 8, '#6E7270')
    if o.get('carpet', True):
        rect(c, 640, fy - 6, 900, fy + 1.1 * PM, '#8A4A3A', LW * .6)
        rect(c, 660, fy + 20, 880, fy + 1.1 * PM - 20, '#A8603E', LW * .3)
        for k in range(4): c.drawLine(670, fy + 40 + k * 70, 870, fy + 40 + k * 70, ink(3, '#C89A5A'))
        for k in range(12): c.drawLine(650 + k * 22, fy + 1.1 * PM, 650 + k * 22, fy + 1.1 * PM + 18, ink(2, '#C8B890'))  # fringe
    # sandpit + bucket
    rect(c, 1080, FL - 110, 1440, FL - 40, '#8A6A48', LW * .6); c.drawRect(skia.Rect(1090, FL - 100, 1430, FL - 70), fp('#D8C49A'))
    poly(c, [(1300, FL - 110), (1340, FL - 110), (1336, FL - 150), (1304, FL - 150)], '#B8573E', LW * .3)
    # bench
    for lx in (1540, 1720): line(c, lx, FL - 4, lx, FL - 150, 10, '#6A6862')
    rect(c, 1500, FL - 166, 1760, FL - 144, '#8A6A48', LW * .4); rect(c, 1500, FL - 300, 1760, FL - 280, '#8A6A48', LW * .4)
    c.drawRect(skia.Rect(-900, FL - 20, W + 900, FL + 40), fp('#A6A49A'))  # concrete path
    for k in range(-1, 10): c.drawLine(k * 230, FL - 20, k * 230 - 10, FL + 40, ink(2, '#86847A'))
    c.drawRect(skia.Rect(-900, FL + 40, W + 900, H + 10), fp('#7A7A5E'))
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    return dict(floor=FL, ambient=CS.AMB[time] if time != 'day' else ('#DCD6CA' if _co() else '#C4C8CC'), lights=lights, bulbs=bulbs, outdoor=True,
                spots=[(400, FL), (1000, FL), (1600, FL)])


SETS.update(bus_stop=LK._with_extras('bus_stop', set_bus_stop), panel_stairwell=LK._with_extras('panel_stairwell', set_panel_stairwell),
            estate_court=LK._with_extras('estate_court', set_estate_court))
LK.FLOORS.update(bus_stop=FL, panel_stairwell=FL, estate_court=FL)
S.SEATS.update(bus_stop=FL - 160, estate_court=FL - 160)
S.SEAT_SPANS.update(bus_stop=[(520, 1040)], estate_court=[(1500, 1760)])
P.PERSP.update(bus_stop=lambda sp: (538.0, 1.6), panel_stairwell=lambda sp: (538.0, 1.6), estate_court=lambda sp: (538.0, 1.6))
