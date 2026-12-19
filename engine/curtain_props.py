"""Behind the Curtain props (27. 11. 2026): generic 1960s Soviet tank, Prague tram (Tatra T3 type), tube radio icon,
newspaper special edition, Czechoslovak flag on a pole, bouquet. Vehicles drive across the frame:
"props": [{"icon": "tank", "x": 960, "y": 1000, "s": .6, "pop": false, "drive": {"from": -1400, "to": 0, "dur": 6}}]
(drive offsets in screen pixels relative to x along the driving direction, from the moment the prop appears; "ease": false = constant
speed; "face": -1 drives left). Vehicles are drawn at real-world scale: the same "s" as a character next to them.
No markings, numbers or insignia on any vehicle. Origin of the vehicles = ground under the middle."""
import math
import os
import skia
from .kit import *
from .props import ICONS, GROUND
from . import curtain_sets as CS


VEH_K = dict(tank=2.4, tram=2.0)  # vehicle drawing -> character scale (a character at s 1 is ~1.7 m = ~680 px)


def _drive(c, t, o, k):
    """Face flip, drive offset (design screen pixels at any s), then the vehicle's real-world scale k.
    Returns (moving, distance travelled in drawing units) for wheel rotation."""
    d = o.get('drive'); since = max(0.0, o.get('since', 0.0) + .35)
    if o.get('face', 1) == -1: c.scale(-1, 1)
    sc = max(1e-3, abs(c.getTotalMatrix().getScaleX()) / OS)  # current prop scale s (camera zoom included)
    o['_sc'] = sc  # 3. 12.: suspension() needs the same scale to turn the drive into metres
    if not d: c.scale(k, k); return False, 0.0
    a, b, dur = float(d.get('from', -2200)), float(d.get('to', 0)), max(.1, float(d.get('dur', 5)))
    u = min(1.0, since / dur); e = u if d.get('ease') is False else ease(u)
    x = lerp(a, b, e) / sc; c.translate(x, 0); c.scale(k, k)  # along the driving direction: from -2200 = enters from behind
    return u < 1.0, abs(x - a / sc) / k


ROAD = dict(smooth=(.008, .0), normal=(.02, .002), setts=(.03, .005), rough=(.05, .01))  # (undulation amplitude m, sett chatter m)


def suspension(o, t, wheelbase=2.0, pitch_gain=.75, f_pitch=1.25, f_heave=1.5, zeta=.32, max_deg=4.0):
    """3. 12. 2026 (plan etapa 1, physics only - no new look): the sprung body of a driving vehicle as two damped springs.
    Pitch: the body rotates against the longitudinal acceleration of the "drive" curve (nose up when it pulls away, nose
    down when it brakes, then rocks back once and settles after it stops); heave + pitch from the road under the front and
    the rear axle (o "road": smooth | normal | setts | rough, default normal; cobbles also add a fine chatter). Simulated
    from the moment the prop appears with a fixed step, so every frame is deterministic (no state between frames).
    -> (pitch in degrees, + = nose down, heave in metres, + = up). RM_SUSP_OLD=1 or o "suspension": false = rigid body."""
    if os.environ.get('RM_SUSP_OLD') == '1' or o.get('suspension') is False: return 0.0, 0.0
    d = o.get('drive')
    if not d: return 0.0, 0.0
    since = max(0.0, o.get('since', 0.0) + .35); a, b, dur = float(d.get('from', -2200)), float(d.get('to', 0)), max(.1, float(d.get('dur', 5)))
    lin = d.get('ease') is False; sc = 400.0 * max(1e-3, float(o.get('_sc', 1.0)))  # design px per metre at this prop scale
    def X(tt):  # metres along the local forward axis
        u = min(1.0, max(0.0, tt / dur)); return (a + (b - a) * (u if lin else ease(u))) / sc
    amp, chat = ROAD.get(o.get('road', 'normal'), ROAD['normal'])
    def road(xm): return amp * (math.sin(xm * 1.71 + .3) * .5 + math.sin(xm * 1.03 + 1.9) * .35 + math.sin(xm * .67 + 4.1) * .15)
    T = min(since, dur + 3.5); dt = 1 / 120.0; wp, wh = 2 * math.pi * f_pitch, 2 * math.pi * f_heave
    th = om = y = v = 0.0; n = int(T / dt)
    for i in range(n):
        tt = i * dt; acc = (X(tt + dt) - 2 * X(tt) + X(tt - dt)) / (dt * dt) if tt > dt else 0.0
        xm = X(tt); rf, rr = road(xm + wheelbase / 2), road(xm - wheelbase / 2)  # local axis: front = +x (the face flip is already applied)
        th_in = -pitch_gain * acc - math.degrees((rf - rr) / wheelbase)  # acc toward the front -> nose up; braking -> nose down; front wheel on a hump -> nose up
        om += (-wp * wp * (th - th_in) - 2 * zeta * wp * om) * dt; th += om * dt
        y_in = (rf + rr) / 2; v += (-wh * wh * (y - y_in) - 2 * zeta * wh * v) * dt; y += v * dt
    moving = since < dur
    if moving and chat:  # sett chatter: too fast for the springs, it shakes the whole car a little (tyres)
        xm = X(since); y += chat * (math.sin(xm * 2 * math.pi / .13) * .6 + math.sin(xm * 2 * math.pi / .21 + 1.3) * .4)
    return max(-max_deg, min(max_deg, th)), y


def ic_tank(c, t, o):
    """Generic Soviet medium tank of the 1960s (T-54/55 type, simplified, after the user's reference): low hull with a sloped
    front glacis, five spoked road wheels (gap behind the first), toothed rear sprocket, front idler, track links, fender
    boxes, two fuel drums at the rear, dome turret forward of centre with a mantlet and a long gun (bore evacuator near the
    muzzle), commander cupola. Front = +x. ~6 m hull at real scale.
    o: color, drive, face, stripe (white identification stripe - check the fact sheet), hatch (open), turret (gun angle, + = up),
    drums (True), dust (True when moving)."""
    if o.get('view') in ('front', 'rear'): return _tank_end(c, t, o)
    col = o.get('color', '#525640'); dk = shade(col, .7); lt = shade(col, 1.12); moving, dist = _drive(c, t, o, VEH_K['tank'])
    c.drawOval(skia.Rect(-540, -22, 540, 26), fp((0, 0, 0), 95, blur=16))
    if moving and o.get('dust', True):
        for k in range(5):
            ph = (t * 1.3 + k / 5) % 1; c.drawCircle(-520 - ph * 220, -30 - ph * 60, 30 + ph * 50, fp('#B8AE98', int(110 * (1 - ph)), blur=8))
    # track: outer belt with links (top run + ground run), drawn behind the wheels
    tr = skia.Path(); tr.moveTo(-520, -96); tr.cubicTo(-520, -150, -470, -142, -440, -142); tr.lineTo(470, -142); tr.cubicTo(520, -142, 530, -110, 512, -80)
    tr.lineTo(450, -6); tr.lineTo(-420, -6); tr.cubicTo(-480, -6, -520, -40, -520, -96); tr.close(); shape(c, tr, '#3A3A34', LW)
    off = (dist * .9) % 22
    for i in range(46):
        x = -430 + i * 20 - off
        if -430 < x < 450: c.drawLine(x, -142, x, -130, ink(4, '#56564E')); c.drawLine(x + 4, -6, x + 4, -18, ink(4, '#56564E'))
    rot = dist / 69.0
    for x in (370, 180, 20, -140, -300):  # road wheels (front first, gap behind it)
        circ(c, x, -72, 70, shade(col, .92), LW * .8); circ(c, x, -72, 52, shade(col, .84), LW * .45); circ(c, x, -72, 16, dk, LW * .4)
        for j in range(6):
            a_ = rot + j * math.pi / 3; c.drawCircle(x + 34 * math.cos(a_), -72 + 34 * math.sin(a_), 7, fp(dk))
    circ(c, 470, -104, 38, shade(col, .86), LW * .6); circ(c, 470, -104, 12, dk, LW * .4)  # front idler
    sp_ = skia.Path(); n = 12  # toothed drive sprocket (rear)
    for j in range(n * 2):
        a_ = rot + j * math.pi / n; r_ = 50 if j % 2 == 0 else 40; (sp_.moveTo if j == 0 else sp_.lineTo)(-462 + r_ * math.cos(a_), -96 + r_ * math.sin(a_))
    sp_.close(); shape(c, sp_, shade(col, .82), LW * .6); circ(c, -462, -96, 16, dk, LW * .4)
    # hull: sloped glacis at the front, flat deck, fenders with stowage boxes
    hull = skia.Path(); hull.moveTo(-528, -160); hull.lineTo(540, -160); hull.lineTo(392, -262); hull.lineTo(-500, -262); hull.lineTo(-528, -200); hull.close()
    shape(c, hull, col, LW); c.save(); c.clipPath(hull, doAntiAlias=True); c.drawRect(skia.Rect(-600, -262, 600, -244), fp(lt, 160)); c.restore()
    c.drawRect(skia.Rect(-540, -172, 548, -158), fp(dk)); c.drawLine(-540, -172, 548, -172, ink(LW * .6))  # fender edge
    for (x0, x1) in ((-430, -250), (-220, -40), (60, 240)): rect(c, x0, -222, x1, -172, shade(col, .95), LW * .5, r=3); c.drawLine(x0 + 8, -210, x1 - 8, -210, ink(LW * .25, dk))
    if o.get('drums', True):  # two external fuel drums across the rear (seen end-on as one ribbed drum)
        rect(c, -560, -330, -430, -262, shade(col, .9), LW * .7, r=24)
        for k in range(3): c.drawLine(-540 + k * 45, -326, -540 + k * 45, -266, ink(LW * .4, dk))
    # turret: low dome forward of centre, mantlet, long gun, cupola
    tt = skia.Path(); tt.moveTo(-90, -262); tt.cubicTo(-110, -360, 20, -398, 130, -398); tt.cubicTo(250, -398, 330, -350, 336, -262); tt.close(); shape(c, tt, col, LW)
    c.save(); c.clipPath(tt, doAntiAlias=True); c.drawOval(skia.Rect(-40, -410, 200, -330), fp(lt, 120, blur=10)); c.drawRect(skia.Rect(-120, -290, 360, -262), fp(dk, 110)); c.restore()
    for (x0, x1) in ((-30, 60), (150, 250)): c.drawLine(x0, -330, x1, -334, ink(LW * .4, dk))  # hand rails
    ga = float(o.get('turret', 3))
    c.save(); c.translate(320, -316); c.rotate(-ga)
    rect(c, 0, -14, 600, 14, col, LW * .8, r=6); rect(c, 430, -21, 500, 21, shade(col, .94), LW * .6, r=10); rect(c, 590, -17, 616, 17, dk, LW * .6, r=4)
    c.restore(); rect(c, 300, -350, 346, -284, shade(col, .9), LW * .6, r=14)  # mantlet
    circ(c, 70, -404, 26, shade(col, .95), LW * .6)  # commander cupola
    if o.get('hatch'): poly(c, [(46, -420), (94, -420), (104, -470), (52, -462)], shade(col, 1.05), LW * .6)
    else: c.drawOval(skia.Rect(46, -436, 94, -418), fp(dk)); c.drawOval(skia.Rect(46, -436, 94, -418), ink(LW * .45))
    if o.get('stripe'):  # white band over the turret and down the hull side (check the fact sheet for the episode)
        c.save(); c.clipPath(tt, doAntiAlias=True); c.drawRect(skia.Rect(100, -420, 140, -250), fp('#EDEBE4')); c.restore()
        hp = skia.Path(); hp.addRect(skia.Rect(100, -262, 140, -172)); c.drawPath(hp, fp('#EDEBE4'))


def ic_tram(c, t, o):
    """Prague tram of the 1960s (Tatra T3 type, ~14 m, after the user's reference): cream skirt, red belt band, cream window band,
    grey roof, three double folding doors with narrow windows, bogies with wheels, diamond pantograph, mirror and bumpers.
    Front = +x. o: drive, face, lit (warm windows), number (route sign text)."""
    if o.get('view') in ('front', 'rear'): return _tram_end(c, t, o)
    red, cream, roof = o.get('color', '#B8392E'), o.get('cream', '#E6DBBE'), o.get('roof', '#7E7C76')
    moving, dist = _drive(c, t, o, VEH_K['tram']); L = 1400; win = '#F2D58A' if o.get('lit') else '#8A9498'
    c.drawOval(skia.Rect(-L - 20, -18, L + 20, 22), fp((0, 0, 0), 80, blur=14))
    for bx in (-840, 840):  # bogies + wheels (behind the skirt)
        rect(c, bx - 170, -110, bx + 170, -60, '#3A3A36', LW * .6, r=8)
        for wx in (bx - 110, bx + 110):
            circ(c, wx, -42, 40, '#4A4A44', LW * .7); circ(c, wx, -42, 12, '#7A7A70', LW * .4); a_ = dist / 40.0
            c.drawLine(wx, -42, wx + 28 * math.cos(a_), -42 + 28 * math.sin(a_), ink(4, '#2A2A26'))
    pt_, hv_ = suspension(dict(o, road=o.get('road', 'smooth')), t, wheelbase=8.4, pitch_gain=.06, f_pitch=1.1, f_heave=1.3, max_deg=.25)  # 3. 12.: the car body rides on the bogies (rails: smooth; 14 m long - it may dip a few cm at the ends, no more)
    c.translate(0, -hv_ * 400.0 / VEH_K['tram']); c.rotate(pt_, 0, -90)
    for sx in (-1, 1): c.drawLine(sx * L, -96, sx * (L + 70), -96, ink(8, '#2A2A26'))  # couplers
    body = skia.Path(); body.moveTo(-L + 40, -80); body.lineTo(L - 40, -80); body.quadTo(L, -80, L, -130); body.lineTo(L - 10, -480)
    body.quadTo(L - 30, -600, L - 180, -600); body.lineTo(-L + 160, -600); body.quadTo(-L + 10, -600, -L, -480); body.lineTo(-L, -130); body.quadTo(-L, -80, -L + 40, -80); body.close()
    shape(c, body, cream, LW); c.save(); c.clipPath(body, doAntiAlias=True)
    c.drawRect(skia.Rect(-L - 20, -310, L + 20, -170), fp(red)); c.drawLine(-L - 20, -310, L + 20, -310, ink(LW * .6)); c.drawLine(-L - 20, -170, L + 20, -170, ink(LW * .6))
    c.drawRect(skia.Rect(-L - 20, -620, L + 20, -556), fp(roof)); c.drawLine(-L - 20, -556, L + 20, -556, ink(LW * .6))
    c.drawRect(skia.Rect(-L - 20, -560, L + 20, -540), fp((255, 255, 255), 30)); c.restore()
    doors = (-1150, -110, 900); dw = 200
    for d0 in doors:
        rect(c, d0, -536, d0 + dw, -84, shade(cream, .96), LW * .7, r=6); c.drawLine(d0 + dw / 2, -536, d0 + dw / 2, -84, ink(LW * .5))
        for j in range(4):
            x0 = d0 + 16 + j * 46 + (8 if j >= 2 else 0)
            for (y0, y1) in ((-516, -330), (-300, -110)): rect(c, x0, y0, x0 + 26, y1, win, LW * .35, r=10)
    x = -920
    for seg_end in (-110, 900):  # passenger windows between the doors
        while x + 260 <= seg_end - 30:
            rect(c, x, -516, x + 250, -330, win, LW * .6, r=12); c.drawLine(x, -470, x + 250, -470, ink(LW * .35)); x += 280
        x = seg_end + dw + 30
    rect(c, -L + 30, -516, -1180, -330, win, LW * .6, r=18)  # rear window
    fw = skia.Path(); fw.moveTo(1120, -516); fw.lineTo(L - 40, -516); fw.lineTo(L - 16, -330); fw.lineTo(1120, -330); fw.close(); shape(c, fw, win, LW * .6)  # cab
    rect(c, -700, -590, -300, -562, '#E8E4D8', LW * .4, r=6)  # destination board
    if o.get('number'): rect(c, L - 210, -594, L - 110, -560, '#F6F2E6', LW * .5, r=4); label(c, str(o['number']), L - 160, -566, 28, INK, align='center', skew=0)
    mr = skia.Path(); mr.moveTo(L - 30, -470); mr.quadTo(L + 40, -500, L + 50, -440); c.drawPath(mr, ink(5, '#2A2A26')); rect(c, L + 36, -440, L + 64, -396, '#4A4A44', LW * .4, r=6)
    for sx in (-1, 1): rect(c, sx * L - (40 if sx > 0 else -10), -150, sx * L + (10 if sx > 0 else -40), -110, '#3A3A36', LW * .4, r=4)  # bumpers
    # diamond pantograph on the roof centre
    rect(c, -90, -620, 90, -600, '#3A3A36', LW * .4); pg = skia.Path()
    pg.moveTo(-60, -620); pg.lineTo(-130, -720); pg.lineTo(-40, -820); pg.moveTo(60, -620); pg.lineTo(130, -720); pg.lineTo(40, -820)
    pg.moveTo(-130, -720); pg.lineTo(130, -720); c.drawPath(pg, ink(6, '#2A2A26')); c.drawLine(-80, -822, 80, -822, ink(10, '#2A2A26'))


def _track_face(c, x0, x1, y0, y1, t, moving, col='#3A3A34'):
    """A track seen end-on: a dark block with links scrolling down when moving."""
    rect(c, x0, y0, x1, y1, col, LW * .8, r=10); off = (t * 60 % 22) if moving else 0
    y = y0 + off
    while y < y1 - 4:
        c.drawLine(x0 + 6, y, x1 - 6, y, ink(5, '#56564E')); c.drawLine((x0 + x1) / 2, y, (x0 + x1) / 2, y + 10, ink(3, '#2A2A26')); y += 22


def _tank_end(c, t, o):
    """Tank seen straight from the front (gun toward the camera) or the rear (two fuel drums, engine grille). After the user's
    references. Real size: 3.3 m wide, 2.35 m high. o: view ('front' / 'rear'), color, moving (tracks roll), hatch, stripe."""
    col = o.get('color', '#525640'); dk = shade(col, .7); lt = shade(col, 1.12); front = o.get('view') == 'front'
    if o.get('face', 1) == -1: c.scale(-1, 1)
    c.scale(VEH_K['tank'], VEH_K['tank']); mv = bool(o.get('moving', o.get('approach')))
    c.drawOval(skia.Rect(-300, -18, 300, 20), fp((0, 0, 0), 100, blur=14))
    for sx in (-1, 1): _track_face(c, sx * 266 - 58, sx * 266 + 58, -140, 0, t, mv)  # tracks
    for sx in (-1, 1):  # fenders over the tracks
        poly(c, [(sx * 330, -140), (sx * 206, -140), (sx * 206, -176), (sx * 322, -176)], shade(col, .95), LW * .6)
    hull = skia.Path(); hull.moveTo(-210, -40); hull.lineTo(210, -40); hull.lineTo(232, -262); hull.lineTo(-232, -262); hull.close(); shape(c, hull, col, LW)
    c.drawRect(skia.Rect(-232, -262, 232, -248), fp(lt, 150))
    if front:  # sloped glacis (lighter), splash board, two headlights on the fenders
        poly(c, [(-196, -84), (196, -84), (214, -240), (-214, -240)], shade(col, 1.06), LW * .5)
        c.drawRect(skia.Rect(-208, -84, 208, -40), fp(dk, 150))  # lower front plate in shadow
        vb = skia.Path(); vb.moveTo(-170, -214); vb.lineTo(0, -170); vb.lineTo(170, -214); c.drawPath(vb, ink(LW * .7, dk))  # V splash board
        for sx in (-1, 1): rect(c, sx * 120 - 16, -78, sx * 120 + 16, -54, dk, LW * .4, r=4)  # tow hooks
        for sx in (-1, 1): rect(c, sx * 160 - 30, -236, sx * 160 + 30, -222, shade(col, .9), LW * .35, r=3)  # driver's periscope / plates
        for sx in (-1, 1): circ(c, sx * 286, -196, 15, '#D8D4C0', LW * .5)
    else:  # rear plate: engine grille, exhausts, two horizontal fuel drums on brackets
        rect(c, -170, -252, 170, -220, dk, LW * .5, r=4)
        for k in range(10): c.drawLine(-160 + k * 35, -250, -160 + k * 35, -222, ink(3, '#2A2A26'))
        for sx in (-1, 1):
            x0, x1 = (-200, -16) if sx < 0 else (16, 200); rect(c, x0, -200, x1, -128, shade(col, .92), LW * .7, r=32)
            for k in range(3): xx = sx * (60 + k * 45); c.drawLine(xx, -202, xx, -126, ink(LW * .4, dk))
        for sx in (-1, 1): circ(c, sx * 120, -80, 12, '#2A2A26', LW * .4)
    # turret seen end-on: a low, wide dome on top of the hull
    tt = skia.Path(); tt.moveTo(-190, -262); tt.cubicTo(-200, -340, -110, -396, 0, -396); tt.cubicTo(110, -396, 200, -340, 190, -262); tt.close(); shape(c, tt, col, LW)
    c.save(); c.clipPath(tt, doAntiAlias=True); c.drawOval(skia.Rect(-130, -404, 20, -340), fp(lt, 110, blur=12)); c.restore()
    for sx in (-1, 1): c.drawArc(skia.Rect(sx * 120 - 36, -352, sx * 120 + 36, -316), 200, 140, False, ink(LW * .4, dk))  # hand rails
    if front:
        rect(c, -52, -344, 52, -276, shade(col, .92), LW * .6, r=16)  # mantlet
        ga = float(o.get('turret', 3)); my = -310 - ga * 4
        circ(c, 0, my, 30, shade(col, .9), LW * .7); circ(c, 0, my, 19, '#1E1E1A', LW * .4)  # muzzle facing us
        circ(c, -86, -342, 12, '#D8D4C0', LW * .4)  # searchlight
    else: rect(c, -40, -340, 40, -300, shade(col, .9), LW * .5, r=10)  # turret bustle box
    circ(c, 60, -400, 24, shade(col, .95), LW * .6)
    if o.get('hatch'): poly(c, [(40, -416), (80, -416), (90, -462), (44, -456)], shade(col, 1.05), LW * .6)
    if o.get('stripe'):
        c.save(); c.clipPath(tt, doAntiAlias=True); c.drawRect(skia.Rect(-20, -400, 20, -262), fp('#EDEBE4')); c.restore()


def _tram_end(c, t, o):
    """Tatra T3 tram seen straight from the front or the rear (after the user's references): 2.5 m wide, 3.1 m high + pantograph.
    Front: big split windscreen, three headlights in the red apron, route board; rear: rear window, red apron, coupler."""
    red, cream = o.get('color', '#B8392E'), o.get('cream', '#E6DBBE'); front = o.get('view') == 'front'
    if o.get('face', 1) == -1: c.scale(-1, 1)
    c.scale(VEH_K['tram'], VEH_K['tram']); lit = o.get('lit', False)
    c.drawOval(skia.Rect(-280, -16, 280, 20), fp((0, 0, 0), 90, blur=12))
    for sx in (-1, 1): rect(c, sx * 150 - 30, -90, sx * 150 + 30, -10, '#3A3A36', LW * .6, r=6)  # bogie / wheels
    body = skia.Path(); body.moveTo(-230, -90); body.lineTo(230, -90); body.lineTo(250, -470); body.quadTo(240, -612, 120, -614); body.lineTo(-120, -614)
    body.quadTo(-240, -612, -250, -470); body.close(); shape(c, body, cream, LW)
    c.save(); c.clipPath(body, doAntiAlias=True); c.drawRect(skia.Rect(-260, -330, 260, -120), fp(red)); c.drawLine(-260, -330, 260, -330, ink(LW * .6))
    c.drawRect(skia.Rect(-260, -620, 260, -575), fp('#7E7C76')); c.restore()
    win = '#F2D58A' if lit else '#8A9498'
    ws = skia.Path(); ws.moveTo(-200, -350); ws.lineTo(200, -350); ws.lineTo(212, -540); ws.quadTo(0, -556, -212, -540); ws.close(); shape(c, ws, win, LW * .7)
    c.drawLine(0, -350, 0, -548, ink(LW * .6)) if front else c.drawLine(-200, -440, 200, -440, ink(LW * .4))
    c.save(); c.clipPath(ws, doAntiAlias=True); c.drawLine(-160, -360, -60, -540, ink(10, '#FFFFFF', 50)); c.restore()
    rect(c, -110, -598, 110, -560, '#E8E4D8', LW * .5, r=6)  # route / destination board
    if front:
        for (x, r) in ((-150, 24), (150, 24), (0, 20)): circ(c, x, -240 if x else -200, r, '#F6F0D8' if lit or o.get('lights', True) else '#C8C2B0', LW * .6)
        rect(c, -230, -140, 230, -112, '#3A3A36', LW * .5, r=6)  # bumper
    else:
        for x in (-170, 170): rect(c, x - 22, -230, x + 22, -200, '#B83A2E', LW * .5, r=6)  # tail lamps
        rect(c, -230, -140, 230, -112, '#3A3A36', LW * .5, r=6)
    rect(c, -26, -110, 26, -80, '#2A2A26', LW * .4, r=4)  # coupler
    rect(c, -90, -634, 90, -614, '#3A3A36', LW * .4); pg = skia.Path()  # diamond pantograph (seen end-on: narrow frame)
    pg.moveTo(-70, -634); pg.lineTo(-120, -730); pg.lineTo(-60, -840); pg.moveTo(70, -634); pg.lineTo(120, -730); pg.lineTo(60, -840)
    c.drawPath(pg, ink(6, '#2A2A26')); c.drawLine(-140, -842, 140, -842, ink(10, '#2A2A26'))


def ic_tube_radio(c, t, o):
    """1960s tube radio as an icon (centred). o: on (warm dial)."""
    CS.tube_radio(c, 0, 90, 1.2, o.get('on', False), t)


def ic_newspaper68(c, t, o):
    """Folded newspaper, special edition: generic masthead, big headline, photo block, columns. o: title (masthead, default
    unreadable bars), text (headline; default unreadable), special (red 'special edition' bar, default True)."""
    c.save(); c.rotate(-4)
    rect(c, -230, -300, 230, 300, '#ECE6D4', LW); c.drawRect(skia.Rect(-230, 240, 230, 300), fp('#D8D0BA')); c.drawLine(-230, 240, 230, 240, ink(LW * .4, '#B8B09A'))
    if o.get('title'): label(c, o['title'], 0, -238, fit_size(o['title'], 56, 400, MARKER), INK, font=MARKER, align='center', skew=0)
    else: c.drawRect(skia.Rect(-170, -272, 170, -236), fp('#3A3632'))
    c.drawLine(-210, -222, 210, -222, ink(4)); c.drawLine(-210, -212, 210, -212, ink(2))
    if o.get('special', True): c.drawRect(skia.Rect(-210, -200, 210, -176), fp('#B8392E', 220))
    if o.get('text'): label(c, o['text'], 0, -118, fit_size(o['text'], 64, 410, MARKER), INK, font=MARKER, align='center', skew=0)
    else:
        for k in range(2): c.drawRect(skia.Rect(-200, -160 + k * 46, 200 - k * 90, -126 + k * 46), fp('#2A2622'))
    rect(c, -200, -50, 20, 120, '#9A968A', LW * .5)
    for k in range(9): c.drawLine(40, -46 + k * 20, 200 - (k % 3) * 20, -46 + k * 20, ink(5, '#8E8878'))
    for k in range(3): c.drawLine(-200, 140 + k * 22, 200 - k * 40, 140 + k * 22, ink(5, '#8E8878'))
    c.restore()


def ic_flag_cs(c, t, o):
    """Czechoslovak flag on a wooden pole, gently waving (origin = hand height on the pole). o: wave (True)."""
    line(c, 0, 360, 0, -420, 16, INK); line(c, 0, 360, 0, -420, 9, '#8A6A44'); circ(c, 0, -424, 12, '#C9A04A', LW * .5)
    w, h = 420, 280; ph = t * 3.0 if o.get('wave', True) else 0.0
    def wy(x): return 16 * math.sin(ph + x / 90) * (x / w)
    def side(y0, y1, n=24):
        p = skia.Path(); p.moveTo(0, y0)
        for i in range(1, n + 1): x = w * i / n; p.lineTo(x, y0 + wy(x))
        for i in range(n, -1, -1): x = w * i / n; p.lineTo(x, y1 + wy(x))
        p.close(); return p
    top, bot = -410, -410 + h
    c.drawPath(side(top, top + h / 2), fp('#F2F0EA')); c.drawPath(side(top + h / 2, bot), fp('#B8392E'))
    tri = skia.Path(); n = 12
    tri.moveTo(0, top)
    for i in range(1, n + 1): x = w * .5 * i / n; tri.lineTo(x, top + h / 2 * i / n + wy(x))
    for i in range(n, -1, -1): x = w * .5 * i / n; tri.lineTo(x, bot - h / 2 * i / n + wy(x))
    tri.close(); c.drawPath(tri, fp('#2E4E8A'))
    c.drawPath(side(top, bot), ink(LW * .8))


def ic_bouquet(c, t, o):
    """Small bouquet of flowers wrapped in paper (e.g. laid on a tank or a pavement). o: colors (list), paper."""
    cols = o.get('colors', ['#C8433A', '#E8D06A', '#F2EDE0', '#B86A9A'])
    for k in range(9):
        a_ = math.radians(-120 + k * 7.5); L = 170 + (k % 3) * 30
        c.drawLine(0, 120, L * math.cos(a_) * .6, 120 + L * math.sin(a_) * 1.1, ink(5, '#4E6A3A'))
    for k in range(9):
        a_ = math.radians(-120 + k * 7.5); L = 170 + (k % 3) * 30; fx, fy = L * math.cos(a_) * .6, 120 + L * math.sin(a_) * 1.1
        cc = cols[k % len(cols)]
        for j in range(5): circ(c, fx + 18 * math.cos(j * 1.256), fy + 18 * math.sin(j * 1.256), 14, cc, LW * .4)
        circ(c, fx, fy, 9, '#E8B83A', LW * .3)
    poly(c, [(-90, -10), (90, -10), (30, 200), (-30, 200)], o.get('paper', '#E8E0CC'), LW * .7)
    c.drawLine(-40, 60, 40, 60, ink(LW * .5, '#B8392E'))


ICONS.update(tank=ic_tank, tram=ic_tram, tube_radio=ic_tube_radio, newspaper68=ic_newspaper68, flag_cs=ic_flag_cs, bouquet=ic_bouquet)
GROUND.update({'tank', 'tram'})


def ic_field_map(c, t, o):
    """Folded paper road map (no readable names): creased panels, faint roads, a river line. Held or on its own."""
    w, h = 300, 210; c.save()
    for i in range(3):
        x0 = -w / 2 + i * w / 3; col = '#E8E0C8' if i % 2 == 0 else '#DCD2B6'
        poly(c, [(x0, -h / 2 + (6 if i == 1 else 0)), (x0 + w / 3, -h / 2 + (0 if i == 1 else 6)), (x0 + w / 3, h / 2 + (0 if i == 1 else -6)), (x0, h / 2 + (-6 if i == 1 else 0))], col, LW * .5)
    for (a, b, cc, d, col) in ((-140, -60, 130, 40, '#B86A4A'), (-120, 70, 140, -80, '#B86A4A'), (-150, 10, 150, 0, '#7A98B0')):
        p = skia.Path(); p.moveTo(a, b); p.cubicTo(-40, b - 40, 40, d + 40, cc, d); c.drawPath(p, ink(4 if col != '#7A98B0' else 6, col, 200))
    for k in range(-2, 3): c.drawLine(k * 50, -h / 2 + 10, k * 50 + 6, h / 2 - 10, ink(1, '#9A9078', 120))
    c.restore()


def ic_loaf(c, t, o):
    """Round Czech loaf (bread), optionally half wrapped in paper (paper: true)."""
    oval(c, -110, -70, 110, 20, '#A8743E', LW * .7)
    for k in (-1, 0, 1): c.drawLine(k * 46 - 14, -54, k * 46 + 14, -6, ink(3, '#7A5028'))
    c.drawOval(skia.Rect(-70, -60, 0, -34), fp('#F2D8A8', 70, blur=4))
    if o.get('paper'): poly(c, [(-130, 0), (130, 0), (110, 40), (-110, 40)], '#EEE8D8', LW * .5)


ICONS.update(field_map=ic_field_map, loaf=ic_loaf)


# ---------------------------------------------------------------- 8. 12. 2026 (Melouch): the electrician's things
def ic_ladder(c, t, o):
    """Wooden A-frame step ladder, side-on. Origin = ground under the middle (GROUND). o: h (px, default 520), col."""
    h = float(o.get('h', 520)); w = h * .42; col = o.get('col', '#B88A52'); d = shade(col, .78) if 'shade' in globals() else '#8E6A3E'
    c.drawOval(skia.Rect(-w * .75, -10, w * .75, 12), fp((0, 0, 0), 45, blur=8))
    poly(c, [(w * .08, -h), (w * .2, -h), (w * .62, 0), (w * .48, 0)], d, LW * .6)  # back leg
    poly(c, [(-w * .2, -h), (w * .2, -h), (w * .2, -h + 26), (-w * .2, -h + 26)], col, LW * .6)  # top
    poly(c, [(-w * .14, -h + 20), (-w * .02, -h + 20), (-w * .5, 0), (-w * .64, 0)], col, LW * .7)  # front stiles (one seen)
    for k in range(1, 5):
        y = -h + 20 + (h - 20) * k / 5; xl = -w * .08 - (w * .5) * k / 5
        rect(c, xl - 34, y - 9, xl + 30, y + 9, col, LW * .5)  # treads
    c.drawLine(-w * .3, -h * .45, w * .36, -h * .45, ink(3, '#6E6A60'))  # spreader


def ic_toolbox(c, t, o):
    """Metal cantilever toolbox with a handle; open: true shows trays with tools. Origin = centre of the base (GROUND)."""
    col = o.get('col', '#B8473A'); w, h = 300, 130
    c.drawOval(skia.Rect(-w * .55, -8, w * .55, 10), fp((0, 0, 0), 50, blur=6))
    rect(c, -w / 2, -h, w / 2, 0, col, LW * .7); rect(c, -w / 2, -h, w / 2, -h + 24, shade(col, .85), LW * .5)
    c.drawLine(-w / 2 + 10, -h * .45, w / 2 - 10, -h * .45, ink(3, shade(col, .7)))
    if o.get('open'):
        rect(c, -w / 2 - 30, -h - 46, -10, -h - 10, '#8A8E8A', LW * .5); rect(c, 10, -h - 46, w / 2 + 30, -h - 10, '#8A8E8A', LW * .5)
        line(c, -w / 2 - 10, -h - 40, -60, -h - 70, 9, '#3A3A36'); oval(c, -64, -h - 82, -40, -h - 60, '#C8B23A', LW * .4)  # screwdriver
        line(c, 40, -h - 40, 120, -h - 64, 8, '#7A7E80'); line(c, 120, -h - 64, 150, -h - 54, 14, '#C24A3A')  # pliers
    else:
        p = skia.Path(); p.moveTo(-60, -h); p.lineTo(-50, -h - 40); p.lineTo(50, -h - 40); p.lineTo(60, -h); c.drawPath(p, ink(LW * .8))
    rect(c, -18, -h + 30, 18, -h + 48, '#C8C8C0', LW * .3)  # latch


def ic_cable_coil(c, t, o):
    """A coil of grey insulated cable with a loose end. Origin = centre."""
    col = o.get('col', '#5E6468')
    for k in range(5):
        r = 90 - k * 9; c.drawOval(skia.Rect(-r, -r * .62 + k * 3, r, r * .62 + k * 3), ink(16, col))
        c.drawOval(skia.Rect(-r, -r * .62 + k * 3, r, r * .62 + k * 3), ink(2, shade(col, .7)))
    p = skia.Path(); p.moveTo(80, 10); p.cubicTo(140, 30, 150, 80, 200, 70); c.drawPath(p, ink(16, col))
    for xx in (198, 206): c.drawLine(xx, 70, xx + 18, 64 + (xx - 198), ink(4, '#C87A3A'))  # copper ends


ICONS.update(ladder=ic_ladder, toolbox=ic_toolbox, cable_coil=ic_cable_coil)
GROUND.update({'ladder', 'toolbox'})


def ic_biscuit_tin(c, t, o):
    """Round biscuit tin (savings box), lid on or off (open: true shows folded notes). Origin = centre of the base."""
    col = o.get('col', '#2E6A8E'); w, h = 220, 110
    rect(c, -w / 2, -h, w / 2, 0, col, LW * .7); c.drawLine(-w / 2, -h * .5, w / 2, -h * .5, ink(10, '#E2B84A'))
    for k in range(5): circ(c, -w / 2 + 22 + k * 44, -h * .5, 7, '#F4E2B0', 0)
    if o.get('open'):
        for k in range(4): rect(c, -80 + k * 38, -h - 26 + (k % 2) * 6, -40 + k * 38, -h + 4, '#8C9A7E', LW * .4)
        rect(c, w / 2 - 10, -h - 120, w / 2 + 14, -h + 10, shade(col, 1.1), LW * .6)  # lid leaning
    else:
        rect(c, -w / 2 - 8, -h - 16, w / 2 + 8, -h + 4, shade(col, 1.1), LW * .7)


ICONS.update(biscuit_tin=ic_biscuit_tin)
GROUND.update({'biscuit_tin'})


def _hand_look(o):
    """Sleeve and skin colour for a detail hand: explicit coat / skin, else the cast member "who" (colors.cloth)."""
    coat, skin = o.get('coat'), o.get('skin')
    if o.get('who') and (coat is None or skin is None):
        from . import render as R
        lk = (R._G.get('cast') or {}).get(o['who']) or {}
        if isinstance(lk, dict):
            coat = coat or (lk.get('colors') or {}).get('cloth') or lk.get('color')
            sk = lk.get('skin'); skin = skin or (sk if isinstance(sk, str) and sk.startswith('#') else None)
    return coat or '#6E705E', skin or '#E0C2A0'


def ic_door_hand(c, t, o):
    """10. 12. (audit 4c): full-frame insert - a hand takes a door handle, presses the lever down, (open: the door gives
    a dark crack), holds, lets go and leaves. Use with x 960, y 540, s 1, pop false and "change_at": "<cue word>" = the
    moment the hand closes on the handle (it reaches in 0.8 s before). o: hold (s on the handle, 2.0), open (bool),
    color (door wood), metal, coat / skin or who (cast id -> sleeve colour), time ("night" = dark blue), side (1 = hand
    from the right, -1 = from the left)."""
    u = float(o.get('since', 99)) + .35  # seconds since the grip cue
    hold = float(o.get('hold', 2.0)); sd = -1 if o.get('side', 1) == -1 else 1
    wood = o.get('color', '#7A5A3A'); metal = o.get('metal', '#77736A'); coat, skin = _hand_look(o)
    press = ease(K(u, 0.05, .35)) * (1 - ease(K(u, hold - .1, .3)))  # the lever goes down, then back up
    gap = ease(K(u, .4, 1.0)) if o.get('open') else 0.0
    reach = ease(K(u, -.8, .8)) * (1 - ease(K(u, hold + .15, .7)))  # hand in / out
    c.save(); c.scale(sd, 1)  # side -1 mirrors the whole detail (hand from the left, hinge on the right)
    # door leaf: vertical planks; the jamb on the left, the crack opens between them
    jx = -760
    c.drawRect(skia.Rect(-1000, -600, 1000, 600), fp(shade(wood, .55)))
    c.drawRect(skia.Rect(-1000, -600, jx, 600), fp('#3E3A34'))  # jamb / wall
    c.drawRect(skia.Rect(jx, -600, jx + 8 + 70 * gap, 600), fp('#0C0C10'))  # the dark crack
    x0 = jx + 8 + 70 * gap
    c.drawRect(skia.Rect(x0, -600, 1000, 600), fp(wood))
    for k in range(1, 8):
        px = x0 + k * 230; c.drawLine(px, -600, px, 600, ink(5, shade(wood, .7)))
        for yy in (-380, 140, 470): c.drawLine(px - 120, yy, px - 110, yy + 30, ink(3, shade(wood, .82)))  # grain marks
    c.drawLine(x0, -600, x0, 600, ink(LW, INK))
    # handle plate + keyhole, lever on a pivot - drawn big (a detail shot), local units x2.1
    c.save(); c.translate(x0 + 400, -150); c.scale(2.1, 2.1)
    rect(c, -48, -70, 48, 260, metal, LW * .5, r=16)
    c.drawPath(_keyhole(0, 150), fp('#1A1A1C'))
    a = math.radians(26 * press); ca, sa = math.cos(a), math.sin(a)
    L, th = 300, 40
    c.save(); c.rotate(26 * press)
    rect(c, -26, -th / 2, L, th / 2, shade(metal, 1.08), LW * .5, r=th / 2); circ(c, 0, 0, 34, shade(metal, .9), LW * .45)
    c.restore()
    gx, gy = 215 * ca, 215 * sa  # the grip point on the lever
    if reach > 0:
        hx = gx + (1 - reach) * 520; hy = gy + 18 + (1 - reach) * 300 + 1.0 * math.sin(t * 1.3)
        sl = skia.Path(); sl.moveTo(hx + 40, hy - 66); sl.lineTo(hx + 560, hy + 190); sl.lineTo(hx + 420, hy + 420); sl.lineTo(hx + 66, hy + 76); sl.close()
        shape(c, sl, coat, LW * .55)  # coat sleeve out of the frame, bottom right
        c.drawLine(hx + 50, hy - 62, hx + 72, hy + 74, ink(5, shade(coat, .7)))  # cuff
        oval(c, hx - 95, hy - 70, hx + 70, hy + 62, skin, LW * .5)  # back of the hand over the lever
        for j in range(4):  # fingertips curled under the lever
            fx = hx - 80 + j * 40; oval(c, fx - 20, hy + 34, fx + 20, hy + 74, skin, LW * .4)
        for j in range(3): c.drawLine(hx - 58 + j * 40, hy - 50, hx - 52 + j * 40, hy + 10, ink(2.5, shade(skin, .8)))
    c.restore()
    c.restore()
    if o.get('time') == 'night': c.drawRect(skia.Rect(-1000, -600, 1000, 600), fp('#0E1A33', 120))


def _keyhole(x, y):
    p = skia.Path(); p.addCircle(x, y, 13); p.moveTo(x - 8, y + 4); p.lineTo(x + 8, y + 4); p.lineTo(x + 12, y + 44); p.lineTo(x - 12, y + 44); p.close(); return p


ICONS.update(door_hand=ic_door_hand)
GROUND.update({'door_hand'})


# ---------------------------------------------------------------- 11. 12. 2026: things held by a mocap hand (engine/bvh.py)
def ic_bottle(c, t, o):
    """Plain glass bottle (soda / beer / milk, no label text), upright. Origin = the grip point (lower middle of the body), so a
    hand can hold it there and the engine can tip it toward the mouth. o: col (glass), fill (0..1 liquid), liquid (colour), cap."""
    g = o.get('col', '#7FA88A'); liq = o.get('liquid', '#C9843A'); fl = max(0.0, min(1.0, float(o.get('fill', .7))))
    w, h0, h1 = 46, 150, -150  # body half-width, bottom, shoulder (y); the neck goes up to -270
    body = skia.Path(); body.moveTo(-w, h1); body.lineTo(-w, h0 - 14); body.quadTo(-w, h0, -w + 14, h0); body.lineTo(w - 14, h0)
    body.quadTo(w, h0, w, h0 - 14); body.lineTo(w, h1); body.cubicTo(w, -200, 20, -210, 18, -240); body.lineTo(18, -268)
    body.lineTo(-18, -268); body.lineTo(-18, -240); body.cubicTo(-20, -210, -w, -200, -w, h1); body.close()
    c.drawPath(body, fp(g, 205))
    c.save(); c.clipPath(body, doAntiAlias=True)
    ty = h0 - (h0 - h1) * fl; c.drawRect(skia.Rect(-w - 2, ty, w + 2, h0 + 2), fp(liq, 215))  # (stays level in the bottle's own frame - fine for a sip)
    c.drawRect(skia.Rect(-w * .62, h1 + 10, -w * .36, h0 - 24), fp('#FFFFFF', 70))  # highlight down the glass
    c.restore()
    c.drawPath(body, ink(LW * .6))
    if o.get('cap', True): rect(c, -22, -284, 22, -264, o.get('cap_col', '#C8C2B0'), LW * .45)


def ic_handset(c, t, o):
    """Bakelite telephone receiver (1950s-80s desk phone), lying along x: earpiece at -x, mouthpiece at +x, the curled cord
    leaving the mouthpiece end. Origin = the grip (middle of the handle). o: col."""
    col = o.get('col', '#2A2A2C'); hi = shade(col, 1.9) if col != '#2A2A2C' else '#5A5A60'
    hd = skia.Path(); hd.moveTo(-150, -22); hd.cubicTo(-60, -40, 60, -40, 150, -22); hd.lineTo(150, 20); hd.cubicTo(60, 4, -60, 4, -150, 20); hd.close()
    for sx in (-1, 1):  # ear / mouth cups
        cup = skia.Path(); cup.addRRect(skia.RRect.MakeRectXY(skia.Rect(sx * 150 - 52, -8, sx * 150 + 52, 70), 30, 30)); hd = skia.Op(hd, cup, skia.PathOp.kUnion_PathOp) or hd
    c.drawPath(hd, fp(col)); c.drawPath(hd, ink(LW * .6))
    c.drawLine(-110, -24, 100, -24, ink(5, hi, 150))  # sheen along the handle
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 150 - 38, 56, sx * 150 + 38, 74), fp(shade(col, .6)))  # the grilles face down
    p = skia.Path(); p.moveTo(190, 40)
    for k in range(6): p.cubicTo(205 + k * 14, 30, 214 + k * 14, 70, 200 + k * 14, 66)
    c.drawPath(p, ink(5, col))  # the curled cord


ICONS.update(bottle=ic_bottle, handset=ic_handset)

# how a mocap hand holds each thing (engine/shots.py): scale, the angle in a lowered hand (deg), the angle at the mouth / ear (deg,
# for a figure facing right in profile; front views tip 35 %); the hand closes round it (engine/bvh.py hand_shape)
MOCAP_HELD = {'bottle': (.26, 0.0, -115.0), 'soda_glass': (.22, 0.0, -70.0), 'coffee': (.2, 0.0, -60.0), 'cup': (.2, 0.0, -70.0),
              'thermos_cup': (.22, 0.0, -70.0), 'handset': (.26, 35.0, 80.0)}
# 14. 12. (his "Ano" 19:14): weapons in a mocap clip's hands - the existing drawings (engine/curtain_wall.rifle / pistol), placed by
# engine/shots.py: a rifle through both hands (grip in the trigger hand, handguard toward the other), a pistol along the forearm.
# name -> (length in m, fist point on the drawing, support point on the drawing or None). RM_BVHGUN_OLD=1 = not held (as before).
MOCAP_WEAPONS = {'rifle': (.88, (129.0, 22.0), (220.0, -5.0)), 'pistol': (.19, (-20.0, -35.0), None)}
MOCAP_WEAPON_LEN = {'rifle': 325.0, 'pistol': 136.0}  # drawing units of that length
