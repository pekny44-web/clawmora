"""Behind the Curtain, Czechoslovakia 1970s-80s (29. 11. 2026): housing estate (sídliště) and a state grocery shop.
Drawn after the user's Flow references (grey prefab panel blocks, empty wooden shelves, queues).

Sets:
  "estate_street"  housing estate of prefab panel blocks (paneláky).
                   view "persp" (default): one-point perspective street (real camera, like prague_street: give feet "y",
                       leave out "s"): 5- and 8-storey panel blocks both sides, loggias, entrance canopies, grass strips,
                       young bare trees, tall lamps, boxy cars parked on the right, a block closing the street far away.
                       o: time, horizon (560), vx (960), lit, cars (True), trees (True), seed.
                   view "near" (side-on, floor y 1050, 320 px per metre like the Berlin sets): ground floor of a block -
                       panel seams, pale green and beige panels with weathering, raised ground-floor windows, plinth with
                       basement vents, entrance with a concrete canopy, glass double door (mailboxes and stairs inside),
                       steps, bike rack, concrete bin, grass strip, pavement. Walking shots. o: time, entrance (x of the door
                       centre, 1180; None = no entrance), seed.
                   view "block" (side-on, small scale): the whole 5-storey block across the road, parked cars, a lamp,
                       a bare tree. info["scale"] = s for a 1.7 m person on the pavement (feet y 905). o: time, cars, seed.
  "state_shop"     state grocery shop (potraviny).
                   view "inside" (default, side-on, floor y 1050, 320 px per metre): wooden shelves with a few identical jars,
                       cans and loaves and long empty gaps, the counter in FRONT of the shop assistant (x 940 -> right edge,
                       drawn over the figures: keep customers at x < 900, the assistant behind it at x 1200-1800), mechanical
                       scale and cash register, fluorescent tubes, shop window and door on the left, plastic bottle crates.
                       o: time, stock ("sparse" | "empty" | "full"), crate ("bananas" | "oranges" | None: a crate on the counter,
                       the episode's warm accent), counter_x (940), seed.
                   view "outside" (side-on, floor y 1050): older house with the shop on the ground floor: blank sign board,
                       shop window with a pyramid of identical cans, glass door, drainpipe, pavement. o: time,
                       queue (number of people waiting along the wall from the door (x 1340-1640) to the left, past
                       the shop window, 0-10: real adult figures that breathe and glance; uneven gaps and heights),
                       window ("cans" | "empty" | "bananas"), seed. The hero characters stand on the pavement at y 1050.
Props (icons): banana_crate, orange_crate (ground, wooden crate ~0.6 m), net_bag (string shopping net, o: full; also
"holding": "net_bag" hangs it from the hand like the suitcase), shop_scale, cash_register.
Everything generic: no brands, no readable signs, no insignia."""
import math
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import look as LK
from . import curtain_sets as CS
from . import curtain_berlin as CB
from . import persp as P
from .props import ICONS, GROUND
from .sets import SETS

OLD_NETBAG = __import__('os').environ.get('RM_NETBAG_OLD') == '1'  # 3. 12.: the old small net bag

FLOOR = 1050
PXM = 320.0
PANEL = ['#B8B2A2', '#B0AC9C', '#ACB0A0', '#BCB4A2', '#A8A898']  # beige-grey concrete, one with a green cast
PANEL_GREEN = '#A6B09C'
# 29. 11. (user + Martin: "too grey"): estates of the 70s-80s had coloured loggia parapets, entrance surrounds and stair-tower
# stripes - one colour per block. RM_ESTATE_GREY=1 = the old all-grey look.
ACC = ['#C8964A', '#B8673E', '#5E86A8', '#7A9A5E', '#C8B058', '#9A6A8A']
ACC = ['#%02X%02X%02X' % tuple(int(int(a[i:i + 2], 16) * .72 + int('A8A49A'[i - 1:i + 1], 16) * .28) for i in (1, 3, 5)) for a in ACC]  # sun-faded paint, never fresh


def weather(c, x0, y0, x1, y1, col, rnd, k=1.0):
    """29. 11. (user: colourful but never sterile): faded patches, damp / rust streaks from the seams and sills, grime at the
    bottom, a few flakes of paint showing the grey concrete. Works for any painted panel or door."""
    w, h = x1 - x0, y1 - y0
    if w < 4 or h < 4: return
    c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
    for _ in range(int(3 + 4 * k)):  # uneven fading
        x = rnd.uniform(x0 - w * .2, x1); y = rnd.uniform(y0 - h * .2, y1); c.drawOval(skia.Rect(x, y, x + w * rnd.uniform(.3, .8), y + h * rnd.uniform(.2, .5)), fp(shade(col, rnd.uniform(1.05, 1.14)), 70, blur=max(2, w * .06)))
    for _ in range(int(2 + 4 * k)):  # streaks running down
        x = rnd.uniform(x0, x1); c.drawRect(skia.Rect(x, y0 + rnd.uniform(0, h * .3), x + max(1.5, w * rnd.uniform(.015, .04)), y0 + h * rnd.uniform(.5, 1.0)), fp(rnd.choice(('#5E5448', '#6E5A42', '#4E4E48')), 80, blur=max(1, w * .01)))
    c.drawRect(skia.Rect(x0, y1 - h * .22, x1, y1), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, y1 - h * .22), (0, y1)], [skia.Color(70, 62, 50, 0), skia.Color(70, 62, 50, 120)])))  # grime
    for _ in range(int(1 + 3 * k)):  # flaked paint
        x = rnd.uniform(x0, x1); y = rnd.uniform(y0, y1); r_ = max(2, min(w, h) * rnd.uniform(.03, .08))
        p = skia.Path(); p.moveTo(x, y)
        for j in range(6): a = j / 6 * 6.283; p.lineTo(x + r_ * math.cos(a) * rnd.uniform(.5, 1.2), y + r_ * .7 * math.sin(a) * rnd.uniform(.5, 1.2))
        p.close(); c.drawPath(p, fp('#A8A498', 220)); c.drawPath(p, ink(max(1, r_ * .15), shade(col, .7), 160))
    c.restore()


def _colour_on():
    import os
    return os.environ.get('RM_ESTATE_GREY') != '1'


def blue_sky(c, time, y_hz):
    """29. 11.: a day sky with some blue in it (the old one was flat grey); clouds stay pale."""
    if time != 'day' or not _colour_on(): return
    c.drawRect(skia.Rect(-900, -600, W + 900, y_hz), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, -100), (0, y_hz)], [skia.Color(120, 156, 190, 170), skia.Color(200, 210, 214, 0)])))
    rr = random.Random(5)
    for _ in range(6):
        x = rr.uniform(-100, W); y = rr.uniform(40, max(60, y_hz * .5)); c.drawOval(skia.Rect(x, y, x + rr.uniform(260, 520), y + rr.uniform(40, 80)), fp('#EEEEEA', 150, blur=18))


def grass():
    return '#7C8A58' if _colour_on() else '#7E7C6A'
CARS = ['#8E8A5A', '#D2C6A2', '#9A5A42', '#7E8E96', '#C8C0AC', '#6A7458']
SHELF = '#9C7A54'


# ---------------------------------------------------------------- props
def banana_crate(c, x, y, s=1.0, shadow=True):
    """Wooden crate ~0.6 x 0.3 m with a heap of bananas (x, y = ground / counter under the middle). The one bright thing."""
    c.save(); c.translate(x, y); c.scale(s, s)
    if shadow: c.drawOval(skia.Rect(-110, -8, 110, 8), fp((0, 0, 0), 70, blur=8))
    rnd = random.Random(7)
    for k in range(9):  # hands of bananas heaped above the rim
        bx = -78 + k * 19 + rnd.uniform(-6, 6); by = -100 - (12 if k % 3 == 1 else 0) - rnd.uniform(0, 10); r_ = rnd.uniform(-25, 25)
        c.save(); c.translate(bx, by); c.rotate(r_)
        b = skia.Path(); b.moveTo(-34, 6); b.quadTo(0, 34, 34, 4); b.quadTo(36, -4, 30, -4); b.quadTo(0, 18, -30, -6); b.close()
        shape(c, b, '#E8C64A', LW * .4); c.drawLine(-30, -4, -38, -12, ink(5, '#5A4A2A')); c.drawLine(10, 14, 22, 10, ink(2, '#B89A34'))
        c.restore()
    _crate_body(c, '#9A7A52')
    c.restore()


def orange_crate(c, x, y, s=1.0, shadow=True):
    """Wooden crate ~0.6 x 0.3 m heaped with oranges (x, y = ground / counter under the middle)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    if shadow: c.drawOval(skia.Rect(-110, -8, 110, 8), fp((0, 0, 0), 70, blur=8))
    rnd = random.Random(9)
    for row, yy in enumerate((-96, -114)):
        for k in range(6 - row):
            ox = -80 + k * 32 + row * 16 + rnd.uniform(-3, 3); circ(c, ox, yy + rnd.uniform(-3, 3), 17, '#E0882E', LW * .35)
            c.drawCircle(ox - 5, yy - 6, 4, fp('#F6C07A', 200))
    _crate_body(c, '#9A7A52')
    c.restore()


def _crate_body(c, col):
    rect(c, -100, -96, 100, 0, col, LW * .55)
    for yy in (-96, -62, -30):
        rect(c, -100, yy, 100, yy + 26, shade(col, 1.08), LW * .35)
    for xx in (-100, 88): rect(c, xx, -100, xx + 12, 0, shade(col, .82), LW * .35)


def net_bag(c, x, y, s=1.0, full=True, shadow=False):
    """String shopping net (síťovka): two loop handles, diamond mesh; full = a loaf and two cans inside.
    x, y = bottom of the bag (grip at y - 210 unscaled)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    if OLD_NETBAG:  # RM_NETBAG_OLD=1: the 2. 12. bag (small loaf, two cans, dense light mesh)
        if full:
            oval(c, -40, -110, 36, -56, '#B07E4A', LW * .4); rect(c, -2, -62, 26, -10, '#B8B4A8', LW * .35, r=4); rect(c, -28, -54, -2, -8, '#A8A49A', LW * .35, r=4)
        bag = skia.Path(); bag.moveTo(-30, -150); bag.quadTo(-62, -60, -36, 0); bag.lineTo(36, 0); bag.quadTo(62, -60, 30, -150); bag.close()
        c.save(); c.clipPath(bag, doAntiAlias=True)
        for k in range(-10, 11):  # diamond mesh
            c.drawLine(k * 16 - 60, -160, k * 16 + 60, 10, ink(2.2, '#C8B890')); c.drawLine(k * 16 + 60, -160, k * 16 - 60, 10, ink(2.2, '#C8B890'))
        c.restore(); c.drawPath(bag, ink(2.4, '#8A7A58'))
    else:  # 3. 12. (user: bigger, so you can see what is inside): simple shapes only - a loaf, three round fruits, a bottle; open mesh
        bag = skia.Path(); bag.moveTo(-30, -150); bag.cubicTo(-58, -120, -72, -40, -44, -2); bag.quadTo(0, 10, 44, -2); bag.cubicTo(72, -40, 58, -120, 30, -150); bag.close()
        if full:
            c.save(); c.clipPath(bag, doAntiAlias=True); c.drawPath(bag, fp('#6A5E48', 46)); c.restore()  # the inside, a touch darker than the world
            bt_ = skia.Path(); bt_.moveTo(16, -4); bt_.lineTo(16, -86); bt_.quadTo(16, -104, 24, -112); bt_.lineTo(24, -150); bt_.lineTo(36, -150); bt_.lineTo(36, -112); bt_.quadTo(44, -104, 44, -86); bt_.lineTo(44, -4); bt_.close()
            shape(c, bt_, '#C9D2C6', LW * .38); rect(c, 23, -160, 37, -148, '#B8B2A4', LW * .3, r=3)  # a bottle, its neck above the rim
            c.drawLine(22, -84, 22, -14, ink(3, '#EEF2EA', 190))
            lf_ = skia.Path(); lf_.addRRect(skia.RRect.MakeRectXY(skia.Rect(-58, -124, 14, -74), 25, 25)); c.save(); c.rotate(-12, -22, -99); shape(c, lf_, '#A66A38', LW * .4)
            for k in range(3): c.drawLine(-40 + k * 18, -116, -46 + k * 18, -94, ink(2.4, '#8A5630'))  # the cuts on the crust
            c.restore()
            for (fx_, fy_, fr_) in ((-30, -36, 21), (4, -26, 20), (-14, -64, 19)):  # three round fruits
                circ(c, fx_, fy_, fr_, '#D88E2E', LW * .35); c.drawCircle(fx_ - fr_ * .35, fy_ - fr_ * .35, fr_ * .28, fp('#E2AE62', 200))
        c.save(); c.clipPath(bag, doAntiAlias=True)
        for k in range(-8, 9):  # diamond mesh, open (22 px) and thin, so the shopping shows through
            c.drawLine(k * 22 - 70, -160, k * 22 + 70, 12, ink(1.7, '#D8CCA6', 225)); c.drawLine(k * 22 + 70, -160, k * 22 - 70, 12, ink(1.7, '#D8CCA6', 225))
        c.restore(); c.drawPath(bag, ink(2.6, '#8A7A58'))
    for sx in (-1, 1):  # two handles meeting in the hand
        h = skia.Path(); h.moveTo(sx * 30, -150); h.quadTo(sx * 26, -200, 0, -210); c.drawPath(h, ink(4, '#8A7A58'))
    c.restore()


def shop_scale(c, x, y, s=1.0):
    """Mechanical counter scale with a round dial and a pointer (x, y = counter under the middle)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    rect(c, -90, -36, 90, 0, '#B8BCB8', LW * .5, r=6); rect(c, -100, -46, 20, -36, '#C8CCC8', LW * .4, r=3)  # pan
    poly(c, [(20, -36), (60, -36), (48, -150), (32, -150)], '#C4C8C4', LW * .45)
    circ(c, 40, -190, 50, '#D4D6D0', LW * .55); circ(c, 40, -190, 40, '#F2F0E6', LW * .3)
    for k in range(11):
        a = math.radians(200 + k * 14); c.drawLine(40 + 34 * math.cos(a), -190 + 34 * math.sin(a), 40 + 40 * math.cos(a), -190 + 40 * math.sin(a), ink(2, '#5A5A54'))
    c.drawLine(40, -190, 40 + 30 * math.cos(math.radians(262)), -190 + 30 * math.sin(math.radians(262)), ink(3, '#B83A2E')); circ(c, 40, -190, 5, '#5A5A54', 0)
    c.restore()


def cash_register(c, x, y, s=1.0):
    """Grey mechanical cash register with a crank (x, y = counter under the middle)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    rect(c, -80, -30, 80, 0, '#6A5A48', LW * .5); poly(c, [(-74, -30), (74, -30), (64, -120), (-60, -150)], '#C8C2B0', LW * .5)
    rect(c, -48, -146, 44, -116, '#B8B2A0', LW * .4); rect(c, -40, -142, 4, -124, '#3A3A36', LW * .2)
    for r_ in range(3):
        for k in range(5): circ(c, -50 + k * 22, -100 + r_ * 20, 6, '#E8E4D8', LW * .25)
    c.drawLine(74, -70, 100, -60, ink(5, INK)); circ(c, 102, -60, 7, '#3A3A36', LW * .3)
    c.restore()


def ic_banana_crate(c, t, o): banana_crate(c, 0, 150, 1.4)
def ic_orange_crate(c, t, o): orange_crate(c, 0, 150, 1.4)
def ic_net_bag(c, t, o): net_bag(c, 0, 210, 1.3, bool(o.get('full', True)))
def ic_shop_scale(c, t, o): shop_scale(c, -20, 170, 1.3)
def ic_cash_register(c, t, o): cash_register(c, -10, 140, 1.4)


# ---------------------------------------------------------------- perspective panel block
def panel_facade(c, cam, Wf, u0, u1, floors, col, time, rnd, lights, sky, lit_p, depth, out=1.0, entrances=(), loggia=None, acc=None):
    """A prefab panel block on any plane: Wf(u, v, d) -> world, u along the facade (m), v height, d out of the wall.
    Plinth 1 m with basement vents, floors of 2.8 m, bays of 3.6 m (one window each), panel seams, loggia columns,
    entrance canopies at the given u, flat roof with a lift house and TV aerials."""
    def Q(pts, d=0.0): return cam.quad([Wf(u, v, d) for (u, v) in pts])
    def L(ua, va, ub, vb, w, colr, a=255, d=0.0):
        p1, p2 = cam.P(*Wf(ua, va, d)), cam.P(*Wf(ub, vb, d)); c.drawLine(*p1, *p2, ink(w, colr, a))
    near = depth < 60; mid = depth < 110
    cf = P._hexc(P._fog(shade(col, out), depth, sky)); dk = shade(cf, .8); lt = shade(cf, 1.08)
    ac = P._hexc(P._fog(shade(acc, out), depth, sky)) if (acc and _colour_on()) else lt
    wl = max(.8, LW * min(1.0, 14 / depth))
    top = 1.0 + floors * 2.8 + .4
    shape(c, Q([(u0, 0), (u1, 0), (u1, top), (u0, top)]), cf, wl)
    if mid:  # weathering: rust / damp streaks under the seams, a few panels in a greenish tone
        for _ in range(rnd.randint(3, 7)):
            uu = rnd.uniform(u0, u1 - 3.6); vv = 1.0 + rnd.randrange(floors) * 2.8
            c.drawPath(Q([(uu, vv), (uu + 3.6, vv), (uu + 3.6, vv + 2.8), (uu, vv + 2.8)], .01), fp(P._hexc(P._fog(PANEL_GREEN, depth, sky)), 120))
        for _ in range(rnd.randint(3, 8)):
            uu = rnd.uniform(u0, u1); vv = rnd.uniform(2, top - 1)
            c.drawPath(Q([(uu, vv), (uu + .25, vv), (uu + .2, vv - rnd.uniform(1, 3)), (uu + .05, vv - rnd.uniform(1, 3))], .01), fp(dk, 70, blur=2))
    c.drawPath(Q([(u0, 0), (u1, 0), (u1, 1.0), (u0, 1.0)], .02), fp(shade(cf, .82)))  # plinth
    n = max(1, int(round((u1 - u0) / 3.6))); bw = (u1 - u0) / n
    pane = dict(night='#232A3A', dawn='#5E6676', dusk='#4A4458', day='#76828C')[time]
    lg = loggia if loggia is not None else set(i for i in range(n) if (i // 2) % (2 if acc and _colour_on() else 3) == 1)
    ent = [int((e - u0) / bw) for e in entrances]
    if acc and _colour_on():  # stair tower above each entrance in the block's colour, full height
        for i in ent:
            ua = u0 + i * bw; c.drawPath(Q([(ua, 1.0), (ua + bw, 1.0), (ua + bw, top - .4), (ua, top - .4)], .01), fp(ac))
            if mid:  # streaks and grime on the painted tower
                for _ in range(5):
                    uu = rnd.uniform(ua, ua + bw); vv = rnd.uniform(3, top - 2); c.drawPath(Q([(uu, vv), (uu + .2, vv), (uu + .16, vv - rnd.uniform(1.5, 4)), (uu + .04, vv - rnd.uniform(1.5, 4))], .02), fp('#5E5448', 60, blur=2))
                c.drawPath(Q([(ua, 1.0), (ua + bw, 1.0), (ua + bw, 2.6), (ua, 2.6)], .02), fp('#5A5040', 50))
    for i in range(n):
        ua = u0 + i * bw; uc = ua + bw / 2
        if mid and i: L(ua, 1.0, ua, top - .4, wl * .35, dk, 200)
        if near:  # basement vent
            c.drawPath(Q([(uc - .4, .3), (uc + .4, .3), (uc + .4, .55), (uc - .4, .55)]), fp('#3A3A36'))
        for f in range(floors):
            v0 = 1.0 + f * 2.8
            if mid and i == 0: L(u0, v0, u1, v0, wl * .35, dk, 200)
            if i in ent and f == 0: continue
            lit = rnd.random() < lit_p; pc = '#E9C77A' if lit else P._hexc(P._fog(pane, depth, sky, 160))
            if i in lg:  # recessed loggia: dark opening, concrete parapet panel in front
                c.drawPath(Q([(ua + .25, v0 + .1), (ua + bw - .25, v0 + .1), (ua + bw - .25, v0 + 2.6), (ua + .25, v0 + 2.6)]), fp(P._hexc(P._fog('#5A5C58', depth, sky))))
                c.drawPath(Q([(ua + .7, v0 + 1.0), (ua + bw - .7, v0 + 1.0), (ua + bw - .7, v0 + 2.5), (ua + .7, v0 + 2.5)], -.3), fp(pc))
                c.drawPath(Q([(ua + .2, v0 + .1), (ua + bw - .2, v0 + .1), (ua + bw - .2, v0 + 1.05), (ua + .2, v0 + 1.05)], .12), fp(shade(ac, rnd.uniform(.88, 1.06)) if ac != lt else lt))
                if near and ac != lt:  # rust / damp under each parapet
                    for _ in range(2): uu = rnd.uniform(ua + .3, ua + bw - .4); c.drawPath(Q([(uu, v0 + .1), (uu + .12, v0 + .1), (uu + .1, v0 - .9), (uu + .02, v0 - .9)], .12), fp('#6E5A42', 70, blur=1))
                if near: c.drawPath(Q([(ua + .2, v0 + .1), (ua + bw - .2, v0 + .1), (ua + bw - .2, v0 + 1.05), (ua + .2, v0 + 1.05)], .12), ink(wl * .5))
                if near and rnd.random() < .2:  # laundry on a line inside the loggia
                    L(ua + .4, v0 + 2.2, ua + bw - .4, v0 + 2.2, max(.8, wl * .3), '#3A3A38', 200, -.1)
                    for k in range(4):
                        u_ = ua + .6 + k * .6; c.drawPath(Q([(u_, v0 + 1.65), (u_ + .35, v0 + 1.65), (u_ + .35, v0 + 2.2), (u_, v0 + 2.2)], -.1), fp(rnd.choice(('#E8E4DA', '#B8C4CC', '#D8C8B8', '#C8C0A8'))))
                if lit and time in ('night', 'dusk', 'dawn'):
                    cx, cy = cam.P(*Wf(uc, v0 + 1.8, 0)); lights.append(('pool', cx, cy, 200 / max(depth, 1), .25))
            else:
                wa, wb = uc - .75, uc + .75; ya, yb = v0 + .9, v0 + 2.35
                q = Q([(wa, ya), (wb, ya), (wb, yb), (wa, yb)]); c.drawPath(q, fp(pc))
                if mid:
                    c.drawPath(q, ink(max(.8, wl * .9), '#E8E6DE')); L(uc, ya, uc, yb, wl * .5, '#E8E6DE')
                    c.drawPath(Q([(wa - .1, ya - .12), (wb + .1, ya - .12), (wb + .1, ya), (wa - .1, ya)], .08), fp(shade(cf, .7)))  # tin sill
                    if lit and rnd.random() < .5: c.drawPath(Q([(wa + .05, ya + .05), (uc - .05, ya + .05), (uc - .05, yb - .05), (wa + .05, yb - .05)], .01), fp('#F6E7C2', 140))
                if lit and time in ('night', 'dusk', 'dawn'):
                    cx, cy = cam.P(*Wf(uc, (ya + yb) / 2, 0)); lights.append(('pool', cx, cy, 200 / max(depth, 1), .25))
    for e in entrances:  # entrance: dark glass door, concrete canopy slab, steps
        c.drawPath(Q([(e - 1.0, .4), (e + 1.0, .4), (e + 1.0, 2.7), (e - 1.0, 2.7)]), fp(P._hexc(P._fog('#4A5058', depth, sky))))
        if mid: L(e, .4, e, 2.7, wl * .5, '#8A8E8C')
        c.drawPath(Q([(e - 1.6, 2.9), (e + 1.6, 2.9), (e + 1.6, 3.1), (e - 1.6, 3.1)], 1.6), fp(ac))
        c.drawPath(Q([(e - 1.6, 2.9), (e + 1.6, 2.9), (e + 1.6, 2.9), (e - 1.6, 2.9)], 0), fp(dk))
        c.drawPath(cam.quad([Wf(e - 1.6, 2.9, 0), Wf(e + 1.6, 2.9, 0), Wf(e + 1.6, 2.9, 1.6), Wf(e - 1.6, 2.9, 1.6)]), fp(shade(cf, .7)))
        c.drawPath(cam.quad([Wf(e - 1.6, 3.1, 1.6), Wf(e + 1.6, 3.1, 1.6), Wf(e + 1.6, 2.9, 1.6), Wf(e - 1.6, 2.9, 1.6)]), fp(ac))
        if near: c.drawPath(cam.quad([Wf(e - 1.6, 3.1, 1.6), Wf(e + 1.6, 3.1, 1.6), Wf(e + 1.6, 2.9, 1.6), Wf(e - 1.6, 2.9, 1.6)]), ink(wl * .5))
        c.drawPath(cam.quad([Wf(e - 1.3, .2, 0), Wf(e + 1.3, .2, 0), Wf(e + 1.3, .2, 1.2), Wf(e - 1.3, .2, 1.2)]), fp(shade(cf, .9)))
        c.drawPath(cam.quad([Wf(e - 1.3, .2, 1.2), Wf(e + 1.3, .2, 1.2), Wf(e + 1.3, 0, 1.2), Wf(e - 1.3, 0, 1.2)]), fp(shade(cf, .75)))
    # roof edge, lift house, aerials
    c.drawPath(Q([(u0, top - .35), (u1, top - .35), (u1, top), (u0, top)], .05), fp(lt)); L(u0, top, u1, top, wl * .7, INK)
    if mid:
        for k in range(rnd.randint(1, 2)):
            uu = rnd.uniform(u0 + 2, u1 - 6); c.drawPath(Q([(uu, top), (uu + 4, top), (uu + 4, top + 2.2), (uu, top + 2.2)], -2.0), fp(lt))
        for k in range(rnd.randint(2, 4)):
            uu = rnd.uniform(u0 + 1, u1 - 1); a1, a2 = cam.P(*Wf(uu, top, -1)), cam.P(*Wf(uu, top + 3.2, -1)); c.drawLine(*a1, *a2, ink(max(1, wl * .4), '#3A3A38'))
            for j in range(3):
                b1, b2 = cam.P(*Wf(uu - .8 + j * .15, top + 2.2 + j * .35, -1)), cam.P(*Wf(uu + .8 - j * .15, top + 2.2 + j * .35, -1)); c.drawLine(*b1, *b2, ink(max(.8, wl * .3), '#3A3A38'))
    L(u0, 0, u0, top, wl * .7, INK); L(u1, 0, u1, top, wl * .7, INK)


def _bare_tree(c, cam, X, Z, sky, rnd, h=4.5):
    """Young estate tree: thin trunk, a few bare branches (late autumn / early spring)."""
    b0, b1 = cam.P(X, 0, Z), cam.P(X, h * .45, Z); w = max(1.2, .14 * cam.f / Z)
    col = P._hexc(P._fog('#4A3E34', Z, sky)); c.drawLine(*b0, *b1, ink(w + 1.5, INK)); c.drawLine(*b0, *b1, ink(w, col))
    def br(x, y, a, L_, d):
        if d == 0 or L_ < .3: return
        x2, y2 = x + L_ * math.cos(a), y + L_ * math.sin(a); p1, p2 = cam.P(X + x, y, Z), cam.P(X + x2, y2, Z)
        c.drawLine(*p1, *p2, ink(max(.8, w * (.25 + .2 * d)), col))
        for s_ in (-1, 1): br(x2, y2, a + s_ * rnd.uniform(.3, .6), L_ * rnd.uniform(.55, .75), d - 1)
    for a in (1.2, 1.57, 1.9): br(0, h * .45, a + rnd.uniform(-.15, .15), h * .3, 3)


def _car_persp(c, cam, X0, X1, Z0, col, sky, wl):
    """Boxy 1980s sedan parked along the road, seen from behind-left: rear face, left side, roof. ~4.2 m long."""
    Z1 = Z0 + 4.2; cf = P._hexc(P._fog(col, Z0, sky)); dk = shade(cf, .72); gl = P._hexc(P._fog('#4E5862', Z0, sky))
    side = cam.quad([(X0, .25, Z0), (X0, .25, Z1), (X0, .85, Z1), (X0, .85, Z0)]); shape(c, side, shade(cf, .9), wl)
    cab_s = cam.quad([(X0 + .12, .85, Z0 + 1.1), (X0 + .12, .85, Z1 - .9), (X0 + .2, 1.38, Z1 - 1.3), (X0 + .2, 1.38, Z0 + 1.5)]); shape(c, cab_s, gl, wl * .7)
    c.drawPath(cam.quad([(X0 + .2, 1.38, Z0 + 1.5), (X1 - .2, 1.38, Z0 + 1.5), (X1 - .2, 1.38, Z1 - 1.3), (X0 + .2, 1.38, Z1 - 1.3)]), fp(shade(cf, 1.05)))
    rear = cam.quad([(X0, .25, Z0), (X1, .25, Z0), (X1, .85, Z0), (X0, .85, Z0)]); shape(c, rear, cf, wl)
    rw = cam.quad([(X0 + .12, .85, Z0 + 1.1), (X1 - .12, .85, Z0 + 1.1), (X1 - .2, 1.38, Z0 + 1.5), (X0 + .2, 1.38, Z0 + 1.5)]); shape(c, rw, gl, wl * .7)
    c.drawPath(cam.quad([(X0, .85, Z0), (X1, .85, Z0), (X1 - .12, .85, Z0 + 1.1), (X0 + .12, .85, Z0 + 1.1)]), fp(shade(cf, 1.08)))  # boot lid
    for xx in (X0 + .12, X1 - .42):  # tail lamps
        c.drawPath(cam.quad([(xx, .6, Z0 - .01), (xx + .3, .6, Z0 - .01), (xx + .3, .75, Z0 - .01), (xx, .75, Z0 - .01)]), fp('#A8442E'))
    c.drawPath(cam.quad([(X0, .18, Z0 - .02), (X1, .18, Z0 - .02), (X1, .3, Z0 - .02), (X0, .3, Z0 - .02)]), fp('#3A3A38'))  # bumper
    for zz in (Z0 + .8, Z1 - .8):  # wheels on the near side
        cx, cy = cam.P(X0 - .02, .3, zz); r = .3 * cam.f / zz; c.drawOval(skia.Rect(cx - r * .45, cy - r, cx + r * .45, cy + r), fp('#242422')); c.drawOval(skia.Rect(cx - r * .2, cy - r * .45, cx + r * .2, cy + r * .45), fp('#8A8A84'))
    c.drawOval(skia.Rect(*cam.P(X0, 0, Z0 + .3), *cam.P(X1, 0, Z1)), fp((0, 0, 0), 60, blur=3))


def set_estate_persp(c, o):
    time = CS._t(dict(o, time=o.get('time', 'day'))); hz = float(o.get('horizon', 560)); cam = P.Cam(hz, float(o.get('vx', 960)), 700, float(o.get('cam_h', 1.6)))
    rnd = random.Random(int(o.get('seed', 31))); lights, bulbs = [], []
    lit_p = o.get('lit') if o.get('lit') is not None else dict(night=.35, dawn=.18, dusk=.45, day=0)[time]
    sky = CS.SKY[time][1]; CS._sky(c, time, hz + 40); blue_sky(c, time, hz + 40); ZF = 190.0
    for (X, Zb) in ((-60, 260), (30, 300), (80, 240)):  # blocks far beyond the street end
        panel_facade(c, cam, lambda u, v, d=0.0, Zb=Zb: (u, v, Zb - d), X, X + 36, 8, rnd.choice(PANEL), time, rnd, lights, sky, lit_p * .6, Zb, acc=rnd.choice(ACC))
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    panel_facade(c, cam, lambda u, v, d=0.0: (u, v, ZF - d), -30, 30, 5, PANEL[1], time, rnd, lights, sky, lit_p, ZF, acc=ACC[2])
    for (Xb, sgn) in ((-46.0, -1), (48.0, 1)):  # second row of blocks set back from the street (seen in the gaps)
        z = ZF
        while z > 20:
            ln = rnd.choice((43.2, 57.6)); z0 = max(18.0, z - ln)
            panel_facade(c, cam, lambda u, v, d=0.0, X=Xb, sgn=sgn: (X - sgn * d, v, u), z0, z, rnd.choice((5, 8, 8)), rnd.choice(PANEL), time, rnd, lights, sky, lit_p, (z0 + z) / 2 + 30, acc=rnd.choice(ACC))
            z = z0 - rnd.uniform(6, 12)
    P._ground(c, cam, -60, 60, 1.0, ZF, grass(), sky, lines=False)  # grass between everything
    for _ in range(26):  # worn patches and trodden paths in the grass
        X = rnd.choice((-1, 1)) * rnd.uniform(9, 30); Z = rnd.uniform(3, 60); w_ = rnd.uniform(1, 4)
        c.drawPath(cam.quad([(X, .01, Z), (X + w_, .01, Z), (X + w_ * .8, .01, Z + w_ * 1.5), (X - w_ * .2, .01, Z + w_ * 1.2)]), fp(rnd.choice(('#8E8A74', '#6E7258', '#9A927A')), 160))
    c.drawPath(cam.quad([(-4, .01, 1.0), (4, .01, 1.0), (4, .01, ZF), (-4, .01, ZF)]), fp('#5E5E5A'))  # asphalt road
    c.drawPath(cam.quad([(4, .01, 1.0), (6.6, .01, 1.0), (6.6, .01, ZF), (4, .01, ZF)]), fp('#646460'))  # parking strip
    for (xa, xb) in ((-8.6, -5.2), (8.2, 11.0)):  # concrete pavements
        c.drawPath(cam.quad([(xa, .12, 1.0), (xb, .12, 1.0), (xb, .12, ZF), (xa, .12, ZF)]), fp('#A4A298'))
        z = 1.0
        while z < ZF: a1, a2 = cam.P(xa, .12, z), cam.P(xb, .12, z); c.drawLine(*a1, *a2, ink(1.1, '#86847A', int(160 * math.exp(-z / 50)))); z += 1.2
    for Xc in (-4, 6.6):  # curbs
        c.drawPath(cam.quad([(Xc, 0, 1.0), (Xc, .12, 1.0), (Xc, .12, ZF), (Xc, 0, ZF)]), fp('#8E8C84'))
    for _ in range(14):  # cracks and patches in the asphalt
        X = rnd.uniform(-3.6, 3.6); Z = rnd.uniform(2, 40); a1, a2 = cam.P(X, .02, Z), cam.P(X + rnd.uniform(-.8, .8), .02, Z + rnd.uniform(.5, 3)); c.drawLine(*a1, *a2, ink(1.2, '#3E3E3A', 160))
    for z in range(4, int(ZF), 6):  # parking bay lines
        a1, a2 = cam.P(4.1, .02, z), cam.P(6.5, .02, z); c.drawLine(*a1, *a2, ink(max(1, 20 / z), '#C8C8C0', 170))
    lstart = rnd.uniform(0, 8); blocks = []
    for (X, sgn) in ((-14.0, -1), (15.0, 1)):
        z = ZF - 10
        while z > 4:
            ln = rnd.choice((36.0, 43.2, 50.4)); z0 = max(2.0, z - ln); fl = rnd.choice((5, 5, 8))
            ents = [z0 + (z - z0) * q for q in (.25, .75) if (z - z0) > 20]
            blocks.append((z, X, sgn, z0, fl, ents)); z = z0 - rnd.uniform(10, 18)
    for (z, X, sgn, z0, fl, ents) in sorted(blocks, key=lambda b: -b[0]):
        sh_ = .84 if sgn > 0 and time != 'night' else 1.0
        panel_facade(c, cam, lambda u, v, d=0.0, X=X, sgn=sgn: (X - sgn * d, v, u), z0, z, fl, rnd.choice(PANEL), time, rnd, lights, sky, lit_p, (z0 + z) / 2, sh_, ents, acc=rnd.choice(ACC))
        for e in ents:  # path from the entrance to the pavement
            xa, xb = (X + sgn * 1.2, (-8.6 if sgn < 0 else 11.0)); c.drawPath(cam.quad([(min(xa, xb), .03, e - 1.0), (max(xa, xb), .03, e - 1.0), (max(xa, xb), .03, e + 1.0), (min(xa, xb), .03, e + 1.0)]), fp('#9C9A90'))
    if o.get('trees', True):
        for Z in (150, 118, 92, 70, 52, 38, 26, 16, 9):
            for X in (-10.2, 12.4): _bare_tree(c, cam, X + rnd.uniform(-.4, .4), Z + rnd.uniform(-3, 3), sky, rnd)
    for Z in (170, 128, 92, 62, 38, 20, 9): P._lamp(c, cam, -5.0, Z, time, lights, bulbs)
    if o.get('cars', True):
        for Z in sorted((rnd.choice((8, 10)), 22, 31, 46, 64, 90, 120), reverse=True):
            if Z < 12 or rnd.random() < .85: _car_persp(c, cam, 4.4, 6.1, Z + rnd.uniform(-1, 1), rnd.choice(CARS), sky, max(.7, LW * min(1, 9 / Z)))
    for X in (-6, 8):  # overhead lines between lamp masts
        a1, a2 = cam.P(X, 7.2, 3), cam.P(X, 7.2, ZF); c.drawLine(*a1, *a2, ink(1.4, '#2A2A2C', 170))
    c.drawRect(skia.Rect(-900, hz - 120, W + 900, hz + 24), fp(sky, 45, blur=30))
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    return dict(floor=980, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, horizon=hz, cam_h=cam.ch,
                spots=[(420, 980), (960, 1000), (1500, 980)])


# ---------------------------------------------------------------- side-on panel block (near, block)
def _panel_wall(c, x0, x1, y_base, pxm, floors, rnd, time, lights, bulbs, ent=None, seam_w=4, near=True, top_cut=None, acc='auto'):
    """Panel facade in elevation: ground at y_base, pxm px per metre. Returns the door rect when an entrance is drawn."""
    bw = 3.6 * pxm; fh = 2.8 * pxm; ytop = y_base - (1.0 + floors * 2.8 + .4) * pxm
    if acc == 'auto': acc = rnd.choice(ACC)
    if not _colour_on(): acc = None
    c.drawRect(skia.Rect(x0, ytop, x1, y_base), fp(PANEL[0])); door = None
    i0 = int(math.floor((x0 - (ent or 0)) / bw)) - 1
    k = i0
    while True:
        bx = (ent or 0) + k * bw - bw / 2
        if bx > x1: break
        for f in range(floors + 1):
            vy1 = y_base - 1.0 * pxm - f * fh
            col = PANEL_GREEN if rnd.random() < .22 else rnd.choice(PANEL)
            kb = int(round((bx + bw / 2 - (ent or 0)) / bw))
            painted = acc and ((ent is not None and kb == 0) or (ent is None and kb % 3 == 1))
            if painted: col = shade(acc, rnd.uniform(.92, 1.06))  # coloured stripe: the stair tower / every third bay, each panel aged differently
            c.drawRect(skia.Rect(bx, vy1 - fh, bx + bw, vy1), fp(col))
            if painted: weather(c, bx, vy1 - fh, bx + bw, vy1, col, rnd, 1.0 if near else .5)
            if near:  # flaking / weathered patches and damp streaks
                for _ in range(rnd.randint(0, 2)):
                    px_ = bx + rnd.uniform(.1, .8) * bw; py_ = vy1 - rnd.uniform(.1, .9) * fh; w_ = rnd.uniform(.25, .7) * pxm
                    p = skia.Path(); p.moveTo(px_, py_)
                    for j in range(7): a = j / 7 * 2 * math.pi; p.lineTo(px_ + w_ * math.cos(a) * rnd.uniform(.6, 1.1), py_ + w_ * .6 * math.sin(a) * rnd.uniform(.6, 1.1))
                    p.close(); c.drawPath(p, fp(shade(col, 1.07))); c.drawPath(p, ink(1.4, shade(col, .72), 200))
                c.drawRect(skia.Rect(bx + bw * .2, vy1 - fh * .2, bx + bw * .2 + 18, vy1), fp(shade(col, .8), 60, blur=6))
        k += 1
    # seams
    k = i0
    while True:
        bx = (ent or 0) + k * bw - bw / 2
        if bx > x1: break
        c.drawLine(bx + seam_w, ytop, bx + seam_w, y_base - .9 * pxm, ink(seam_w * .6, '#D8D4C8', 160)); c.drawLine(bx, ytop, bx, y_base - .9 * pxm, ink(seam_w, '#5E5A52'))
        k += 1
    for f in range(floors + 1):
        vy = y_base - 1.0 * pxm - f * fh; c.drawLine(x0, vy + seam_w, x1, vy + seam_w, ink(seam_w * .6, '#D8D4C8', 160)); c.drawLine(x0, vy, x1, vy, ink(seam_w, '#5E5A52'))
    # plinth with vents
    rect(c, x0 - 10, y_base - 1.0 * pxm, x1 + 10, y_base, '#8E8A80', LW * (.7 if near else .4))
    pane = dict(night='#232A3A', dawn='#5E6676', dusk='#4A4458', day='#6E7A84')[time]
    k = i0
    while True:
        bx = (ent or 0) + k * bw
        if bx - bw > x1: break
        is_ent = ent is not None and abs(bx - ent) < 1
        if not is_ent:
            rect(c, bx - .45 * pxm, y_base - .62 * pxm, bx + .45 * pxm, y_base - .36 * pxm, '#3A3A36', LW * .3)
            if near:
                for j in range(1, 6): c.drawLine(bx - .45 * pxm + j * .15 * pxm, y_base - .62 * pxm, bx - .45 * pxm + j * .15 * pxm, y_base - .36 * pxm, ink(2, '#6A6A64'))
        for f in range(floors):
            if is_ent and f == 0: continue
            v0 = y_base - 1.0 * pxm - f * fh
            lit = rnd.random() < dict(night=.35, dawn=.15, dusk=.4, day=0)[time]
            wx0, wx1, wy0, wy1 = bx - .78 * pxm, bx + .78 * pxm, v0 - 2.35 * pxm, v0 - .9 * pxm
            if top_cut is not None and wy1 < top_cut: continue
            rect(c, wx0 - .06 * pxm, wy0 - .06 * pxm, wx1 + .06 * pxm, wy1 + .06 * pxm, '#E8E6DE', LW * (.6 if near else .3))
            rect(c, wx0, wy0, wx1, wy1, '#E9C77A' if lit else pane, LW * (.4 if near else .2))
            c.drawLine(bx, wy0, bx, wy1, ink(max(2, .06 * pxm), '#E8E6DE'))
            if near:
                c.drawLine(wx0, wy0 + .45 * pxm, bx, wy0 + .45 * pxm, ink(max(2, .05 * pxm), '#E8E6DE'))
                c.drawRect(skia.Rect(wx0 + 6, wy0 + 6, wx0 + (bx - wx0) * .6, wy1 - 6), fp('#F2EEE2', 70))  # net curtain
                if not lit: c.drawLine(bx + 10, wy1 - 10, wx1 - 30, wy0 + 20, ink(3, '#FFFFFF', 40))
            rect(c, wx0 - .12 * pxm, wy1 + .02 * pxm, wx1 + .12 * pxm, wy1 + .1 * pxm, '#8E8A82', LW * .25)  # tin sill
            if lit and time != 'day': lights.append(('pool', bx, (wy0 + wy1) / 2, 2.2 * pxm, .3))
        k += 1
    if ent is not None:  # entrance
        dx0, dx1 = ent - .95 * pxm, ent + .95 * pxm; dy0, fl = y_base - 2.75 * pxm, y_base - .45 * pxm
        rect(c, dx0 - .12 * pxm, dy0 - .12 * pxm, dx1 + .12 * pxm, fl, '#8E9294', LW * .7)
        rect(c, dx0, dy0, dx1, fl, '#56606A', LW * .6)
        if near:  # inside: mailboxes and the first stairs, seen through the glass
            for r_ in range(3):
                for j in range(4): rect(c, dx0 + .15 * pxm + j * .22 * pxm, dy0 + .9 * pxm + r_ * .2 * pxm, dx0 + .33 * pxm + j * .22 * pxm, dy0 + 1.06 * pxm + r_ * .2 * pxm, '#7A7E76', LW * .2)
            for j in range(5): c.drawLine(ent + .2 * pxm + j * .12 * pxm, fl - .1 * pxm - j * .16 * pxm, dx1 - .05 * pxm, fl - .1 * pxm - j * .16 * pxm, ink(3, '#3E444A'))
            c.drawRect(skia.Rect(dx0, dy0, dx1, fl), fp('#C8D2DA', 50))
            for xx in (dx0 + .08 * pxm, ent, dx1 - .08 * pxm): c.drawLine(xx, dy0, xx, fl, ink(max(4, .07 * pxm), '#8E9294'))
            c.drawLine(dx0, dy0 + 1.0 * pxm, dx1, dy0 + 1.0 * pxm, ink(max(4, .06 * pxm), '#8E9294'))
            for xx in (ent - .12 * pxm, ent + .12 * pxm): line(c, xx, fl - 1.15 * pxm, xx, fl - .85 * pxm, max(4, .04 * pxm), '#B8BCBC')  # door bars
            rect(c, dx1 + .3 * pxm, dy0 + 1.0 * pxm, dx1 + .55 * pxm, dy0 + 1.5 * pxm, '#B8B4A8', LW * .3)  # bell panel
            for j in range(5): circ(c, dx1 + .425 * pxm, dy0 + 1.06 * pxm + j * .085 * pxm, 4, '#3A3A36', 0)
        cy0 = dy0 - .35 * pxm  # canopy slab
        poly(c, [(dx0 - .7 * pxm, cy0), (dx1 + .7 * pxm, cy0), (dx1 + .78 * pxm, cy0 + .14 * pxm), (dx0 - .78 * pxm, cy0 + .14 * pxm)], '#A8A69C', LW * .6)
        c.drawRect(skia.Rect(dx0 - .7 * pxm, cy0 + .14 * pxm, dx1 + .7 * pxm, cy0 + .3 * pxm), fp('#000000', 50, blur=10))
        lamp_on = time != 'day'; oval(c, ent - .18 * pxm, cy0 + .12 * pxm, ent + .18 * pxm, cy0 + .22 * pxm, '#F2E2B0' if lamp_on else '#D8D6CE', LW * .3)
        if lamp_on: bulbs.append((ent, cy0 + .2 * pxm, 1.4 * pxm, '#FFE2A0', 80)); lights.append(('pool', ent, fl, 1.6 * pxm, .45))
        for j in range(3):  # steps up to the door
            sy = y_base - (j + 1) * .15 * pxm; w_ = (1.5 - j * .12) * pxm
            rect(c, ent - w_, sy, ent + w_, sy + .15 * pxm, shade('#A4A298', 1 - j * .03), LW * .45)
        door = (dx0, dy0, dx1, fl)
    c.drawLine(x0, ytop, x1, ytop, ink(LW * .6))
    return door, ytop


def set_estate_near(c, o):
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 33))); lights, bulbs = [], []
    CS._sky(c, time, 200); blue_sky(c, time, 200)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    ent = o.get('entrance', 1180); ent = None if ent is None else float(ent)
    yb = 1004.0  # foot of the wall (a strip of grass between wall and pavement)
    door, _ = _panel_wall(c, -900, W + 900, yb, PXM, 2, rnd, time, lights, bulbs, ent=ent, top_cut=-200)
    c.drawRect(skia.Rect(-900, yb - 4, W + 900, yb + 14), fp('#7A7C5E'))  # grass strip
    for _ in range(40): x_ = rnd.uniform(-60, W + 60); c.drawLine(x_, yb + 6, x_ + rnd.uniform(-4, 4), yb - rnd.uniform(4, 14), ink(2, '#5E6448'))
    c.drawRect(skia.Rect(-900, yb + 12, W + 900, H + 10), fp('#A8A69C')); c.drawLine(-900, yb + 12, W + 900, yb + 12, ink(LW * .5, '#7E7C74'))  # pavement
    for k in range(-1, 9):
        xx = k * 260 + 40; c.drawLine(xx, yb + 12, xx - 30, H, ink(2, '#86847A'))
    for _ in range(5):  # cracks, a few dry leaves
        x_ = rnd.uniform(0, W); c.drawLine(x_, yb + rnd.uniform(30, 70), x_ + rnd.uniform(-60, 60), yb + rnd.uniform(40, 76), ink(1.5, '#7E7C72'))
        circ(c, rnd.uniform(0, W), rnd.uniform(yb + 30, H - 4), 5, '#9A7A4A', 0)
    if ent is not None:  # bike rack + concrete bin by the entrance
        rx = ent - 2.1 * PXM
        for j in range(3):
            p = skia.Path(); p.moveTo(rx + j * 50, yb + 20); p.lineTo(rx + j * 50, yb - 70); p.quadTo(rx + j * 50 + 20, yb - 96, rx + j * 50 + 40, yb - 70); p.lineTo(rx + j * 50 + 40, yb + 20)
            c.drawPath(p, ink(9, INK)); c.drawPath(p, ink(5, '#8E9294'))
        bx = ent + 2.0 * PXM; rect(c, bx - 55, yb - 120, bx + 55, yb + 20, '#A8A69C', LW * .6); c.drawRect(skia.Rect(bx - 55, yb - 120, bx + 55, yb - 104), fp('#8A887E'))
    amb = ('#E0DACE' if _colour_on() else '#B4BAC2') if time == 'day' else CS.AMB[time]
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    return dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, outdoor=True, windows=[],
                spots=[(300, FLOOR), ((ent or 960), FLOOR), (1600, FLOOR)], doors=[door] if door else [], exit_x=W + 120)


def _car_side(c, x, y, s, col, d=1):
    """Boxy 1980s sedan in side view (~4.2 m), x = middle, y = road under the wheels, s px per metre / 100."""
    c.save(); c.translate(x, y); c.scale(d * s, s)
    body = skia.Path(); body.moveTo(-210, -30); body.lineTo(-212, -78); body.lineTo(-150, -86); body.lineTo(-95, -136); body.lineTo(70, -138)
    body.lineTo(120, -90); body.lineTo(205, -84); body.lineTo(210, -30); body.close(); shape(c, body, col, LW * .7)
    for (a, b) in ((-88, -6), (2, 64)):
        g = skia.Path(); g.moveTo(a, -92); g.lineTo(a + (8 if a < 0 else 0), -128); g.lineTo(b - (0 if b < 60 else 34), -128); g.lineTo(b + (0 if b < 60 else 40), -92); g.close(); shape(c, g, '#5E6A74', LW * .4)
    c.drawLine(-210, -62, 210, -62, ink(2.5, shade(col, .7)))
    rect(c, -214, -46, -170, -34, '#3A3A38', LW * .3); rect(c, 170, -46, 214, -34, '#3A3A38', LW * .3)
    for wx in (-130, 130): circ(c, wx, -26, 30, '#242422', LW * .5); circ(c, wx, -26, 14, '#9A9A94', LW * .3)
    c.restore()


def set_estate_block(c, o):
    """Whole panel block across the road (elevation), small scale like the reference: cars, lamp, bare tree."""
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 35))); lights, bulbs = [], []
    pxm = 46.0; yb = 880.0
    CS._sky(c, time, yb); blue_sky(c, time, yb)
    for (bx0, bx1, hh) in ((-100, 520, 23), (1350, 2050, 20)):  # taller blocks behind, in haze
        c.drawRect(skia.Rect(bx0, yb - hh * pxm, bx1, yb), fp(P._hexc(P._fog('#A8A698', 160, CS.SKY[time][1]))))
        for r_ in range(int(hh / 2.8)):
            for k in range(int((bx1 - bx0) / (3.6 * pxm))): c.drawRect(skia.Rect(bx0 + 40 + k * 3.6 * pxm, yb - hh * pxm + 40 + r_ * 2.8 * pxm, bx0 + 100 + k * 3.6 * pxm, yb - hh * pxm + 90 + r_ * 2.8 * pxm), fp('#8E949A', 90))
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    _panel_wall(c, 40, W - 40, yb, pxm, 4, rnd, time, lights, bulbs, ent=None, seam_w=2, near=False)
    for ex in (480, 1440):  # entrances with canopies at small scale
        rect(c, ex - .95 * pxm, yb - 2.75 * pxm, ex + .95 * pxm, yb - .45 * pxm, '#56606A', LW * .3)
        poly(c, [(ex - 1.6 * pxm, yb - 3.1 * pxm), (ex + 1.6 * pxm, yb - 3.1 * pxm), (ex + 1.6 * pxm, yb - 2.95 * pxm), (ex - 1.6 * pxm, yb - 2.95 * pxm)], '#A8A69C', LW * .3)
    c.drawRect(skia.Rect(-900, yb, W + 900, yb + 14), fp('#7A7C5E'))
    c.drawRect(skia.Rect(-900, yb + 14, W + 900, yb + 40), fp('#A8A69C')); c.drawLine(-900, yb + 40, W + 900, yb + 40, ink(LW * .4))
    c.drawRect(skia.Rect(-900, yb + 46, W + 900, H + 10), fp('#5E5E5A'))
    for k in range(9): c.drawLine(100 + k * 230, yb + 70, 100 + k * 230, yb + 110, ink(3, '#C8C8C0', 160))
    _tree_flat(c, 1120, yb + 24, pxm, rnd)
    lx = 120; line(c, lx, yb + 30, lx, yb - 8 * pxm, 8, INK); line(c, lx, yb - 8 * pxm, lx + 1.4 * pxm, yb - 8.2 * pxm, 6, INK)
    oval(c, lx + 1.0 * pxm, yb - 8.35 * pxm, lx + 1.9 * pxm, yb - 8.0 * pxm, '#F2D58A' if time != 'day' else '#C8C2B0', LW * .3)
    if o.get('cars', True):
        for (cx, col) in ((520, CARS[0]), (1260, CARS[1])): _car_side(c, cx, yb + 96, pxm * 1.15 / 100, col)
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    s_ = 1.7 * pxm * 1.05 / P.adult_px()
    return dict(floor=yb + 26, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, scale=s_, spots=[(300, yb + 26), (960, yb + 26), (1600, yb + 26)])


def _tree_flat(c, x, y, pxm, rnd):
    def br(x0, y0, a, L_, d):
        if d == 0: return
        x1, y1 = x0 + L_ * math.cos(a), y0 - L_ * math.sin(a); c.drawLine(x0, y0, x1, y1, ink(max(1.5, d * 1.6), '#4A3E34'))
        for s_ in (-1, 1): br(x1, y1, a + s_ * rnd.uniform(.3, .6), L_ * rnd.uniform(.55, .75), d - 1)
    line(c, x, y, x, y - 2.2 * pxm, 7, '#4A3E34')
    for a in (1.2, 1.57, 1.95): br(x, y - 2.2 * pxm, a, 1.6 * pxm, 4)


def set_estate_street(c, o):
    v = o.get('view', 'persp')
    if v == 'near': return set_estate_near(c, o)
    if v == 'block': return set_estate_block(c, o)
    return set_estate_persp(c, o)


# ---------------------------------------------------------------- state grocery shop
def _shelves(c, x0, x1, y_top, y_bot, stock, rnd):
    """Wooden shelf units against the back wall; stock: sparse (a few identical items, long gaps) | empty | full."""
    uw = 1.0 * PXM; n = int((x1 - x0) / uw)
    for i in range(n):
        ux = x0 + i * uw
        rect(c, ux, y_top, ux + uw, y_bot, shade(SHELF, 1.15), LW * .6)
        c.drawRect(skia.Rect(ux + 10, y_top + 10, ux + uw - 10, y_bot), fp(shade(SHELF, .78)))
        for k in range(6):
            sy = y_top + 30 + k * (y_bot - y_top - 40) / 5.5
            rect(c, ux + 6, sy, ux + uw - 6, sy + 12, SHELF, LW * .4)
            if stock == 'empty': continue
            p_fill = .9 if stock == 'full' else .3
            if rnd.random() > p_fill and stock != 'full': continue
            kind = rnd.choice(('jar', 'can', 'box', 'loaf') if k > 3 else ('jar', 'can', 'box'))
            m = rnd.randint(2, 5) if stock != 'full' else 8; x_ = ux + 20 + rnd.uniform(0, 60) if stock != 'full' else ux + 16
            for j in range(m):
                if kind == 'jar': rect(c, x_, sy - 46, x_ + 26, sy, '#B8B4A0', LW * .3, r=4); c.drawRect(skia.Rect(x_, sy - 50, x_ + 26, sy - 42), fp('#8A8676')); c.drawRect(skia.Rect(x_ + 4, sy - 34, x_ + 22, sy - 12), fp('#9A6E4A', 160)); x_ += 32
                elif kind == 'can': rect(c, x_, sy - 34, x_ + 24, sy, '#B4B2AA', LW * .3, r=2); c.drawRect(skia.Rect(x_, sy - 24, x_ + 24, sy - 12), fp('#C8BC96')); x_ += 28
                elif kind == 'box': rect(c, x_, sy - 40, x_ + 30, sy, '#C8B89A', LW * .3); x_ += 34
                else: oval(c, x_, sy - 26, x_ + 50, sy, '#A8784A', LW * .3); c.drawLine(x_ + 14, sy - 22, x_ + 20, sy - 6, ink(2, '#7A5434')); x_ += 54
                if x_ > ux + uw - 30: break


def set_shop_inside(c, o):
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 41))); lights, bulbs = [], []
    stock = o.get('stock', 'sparse'); cx0 = float(o.get('counter_x', 940))
    c.drawRect(skia.Rect(-900, -600, W + 900, FLOOR), fp('#D4CCB4'))
    c.drawRect(skia.Rect(-900, 640, W + 900, FLOOR), fp('#A8A88E')); c.drawLine(-900, 640, W + 900, 640, ink(LW * .5, '#7A7A62'))
    CB._plaster(c, 0, 80, W, 600, rnd, 3)
    # shop window + glass door to the street on the left
    wx0, wx1, wy0, wy1 = -60, 460, 120, 860
    c.save(); c.clipRect(skia.Rect(wx0, wy0, wx1, wy1)); CS._sky(c, time, wy1)
    CS.tenement(c, wx0 - 300, wx1 + 300, wy1 + 120, .8, CS.FACADES[3], time, 51, floors=3); c.drawRect(skia.Rect(wx0, 760, wx1, wy1), fp('#9A988E'))
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), fp('#E8ECEE', 40)); c.restore()
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), ink(LW * .8)); line(c, 200, wy0, 200, wy1, 12, '#8E9294'); line(c, wx0, 300, wx1, 300, 10, '#8E9294')
    c.drawLine(80, wy1 - 20, 360, wy0 + 40, ink(4, '#FFFFFF', 60))
    rect(c, wx0, wy1, wx1 + 20, wy1 + 26, '#B8B4A8', LW * .5)
    for k in range(2):  # plastic bottle crates under the window
        rect(c, 40 + k * 190, FLOOR - 120 - k * 0, 210 + k * 190, FLOOR, ('#B89A3A', '#8A4A3A')[k], LW * .5)
        for j in range(4): c.drawLine(60 + k * 190 + j * 40, FLOOR - 112, 60 + k * 190 + j * 40, FLOOR - 8, ink(3, shade(('#B89A3A', '#8A4A3A')[k], .7)))
    # shelves behind the counter
    _shelves(c, cx0 - 120, W + 260, 120, 1000, stock, rnd)
    if stock == 'sparse':  # wire baskets, empty
        for bx in (cx0 + 900,):
            for k in range(2): c.drawRect(skia.Rect(bx, 660 + k * 110, bx + 260, 740 + k * 110), ink(LW * .35)); [c.drawLine(bx + j * 26, 660 + k * 110, bx + j * 26, 740 + k * 110, ink(1.5, '#6A6A66')) for j in range(11)]
    # fluorescent tubes
    for tx in (500, 1300):
        rect(c, tx - 260, 20, tx + 260, 46, '#E8E8E0', LW * .5); c.drawRect(skia.Rect(tx - 250, 30, tx + 250, 42), fp('#F8FAF2'))
        bulbs.append((tx, 36, 420, '#EEF4EC', 60))
    # floor tiles
    c.drawRect(skia.Rect(-900, FLOOR, W + 900, H + 10), fp('#B8B2A0'))
    for k in range(-2, 14): c.drawLine(k * 160, FLOOR, k * 160 - 60, H, ink(2, '#9A9484'))
    c.drawLine(-900, FLOOR + 20, W + 900, FLOOR + 20, ink(2, '#9A9484'))
    crate = o.get('crate')

    def front(c, t):  # the counter in front of the shop assistant, with the scale, the register and the crate
        ctop = FLOOR - .92 * PXM
        rect(c, cx0, ctop + 16, W + 60, FLOOR + 6, '#A88A62', LW * .8)
        for k in range(1, 5): c.drawLine(cx0 + k * 230, ctop + 16, cx0 + k * 230, FLOOR, ink(2.5, '#8A6E4C'))
        c.drawRect(skia.Rect(cx0 + 10, ctop + 60, W + 60, ctop + 70), fp('#8A6E4C'))
        rect(c, cx0 - 14, ctop, W + 80, ctop + 18, '#D8CCAE', LW * .6)
        shop_scale(c, cx0 + 180, ctop, 1.0); cash_register(c, cx0 + 780, ctop, 1.0)
        rect(c, cx0 + 430, ctop - 14, cx0 + 560, ctop, '#B8B8B4', LW * .3)  # tin tray
        for k in range(3): poly(c, [(cx0 + 600 + k * 40, ctop), (cx0 + 630 + k * 40, ctop), (cx0 + 626 + k * 40, ctop - 70), (cx0 + 604 + k * 40, ctop - 70)], '#C8A878', LW * .3)  # paper bags
        if crate == 'bananas': banana_crate(c, cx0 + 360, ctop, .9, shadow=False)
        elif crate == 'oranges': orange_crate(c, cx0 + 360, ctop, .9, shadow=False)
    amb = '#E6EAE2'
    return dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, outdoor=False, windows=[(wx0, wy0, wx1, wy1)],
                spots=[(400, FLOOR), (760, FLOOR), (1400, FLOOR)], front=front, exit_x=-200)


COATS = ['#6E705E', '#5A564C', '#7A6E5C', '#4E524E', '#8A7E66', '#6A5E52', '#7E8274', '#5E5448', '#8A5A4A', '#4E6A7A', '#9A8A4A', '#6A4E5E', '#5E7A6A']


def _extra_look(rnd, i):
    """A waiting shopper: women in coats and headscarves, men in caps; varied colours and heights (never a uniform row)."""
    woman = rnd.random() < .6
    d = dict(rig='adult', skin=rnd.choice(('fair', 'light')), outfit='coat', belt=False, color=rnd.choice(COATS),
             hair=rnd.choice(('low_bun', 'waves')) if woman else 'crew', hair_col=rnd.choice(('#5A4632', '#8A8478', '#A8A498', '#3A2E24')))
    if woman:
        d.update(skirt=shade(d['color'], .8), lashes=True)
        if rnd.random() < .6: d.update(hat='headscarf', hat_col=rnd.choice(('#A89A7C', '#8E7A6A', '#B8AC94', '#7A6E5E', '#9A8A8A')))
    else:
        d.update(pants='#4A4640')
        if rnd.random() < .6: d.update(hat='flatcap', hat_col=rnd.choice(('#5A5448', '#4A4A44', '#6A6052')))
    d['height'] = rnd.uniform(.94, 1.04) * (1.0 if not woman else .96)
    return d


def _queue_anim(ppl):
    from . import kit as KT
    looks = sorted([(x, KT.make_look(lk), ph, fc, y) for (x, lk, ph, fc, y) in ppl], key=lambda q: q[4])  # far ones first

    def f(c, t):
        for (x, lk, ph, fc, y) in looks:
            s0 = P.auto_s(y, (538.0, 1.6))
            br = math.sin(t * 2 * math.pi / 4.4 + ph)  # constant breathing rate per figure (rule 29)
            g = math.sin(t * .23 + ph * 3); face = fc - (.9 if g > .93 else 0.0) * (g - .93) / .07  # they face the door; now and then a glance back down the line
            KT.draw_char(c, x, y, s0 * lk.get('height', 1.0), lk, face=face, eyes='dot', mouth='flat', breath=br, sway=math.sin(t * .9 + ph),
                         emotion='tired', view='front')
            c.drawRect(skia.Rect(x - 120, y - 620, x + 120, y + 10), fp('#B4B8BE', 26))  # a touch of distance haze
    return f


def set_shop_outside(c, o):
    time = CS._t(dict(o, time=o.get('time', 'day'))); rnd = random.Random(int(o.get('seed', 43))); lights, bulbs = [], []
    CS._sky(c, time, 200)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    rect(c, -900, -600, W + 900, FLOOR, '#C8B48E' if _colour_on() else '#B4AE9C', LW * .8)
    c.drawRect(skia.Rect(-900, -600, 120, FLOOR), fp('#A8A48E')); c.drawLine(120, -600, 120, FLOOR, ink(LW * .6))  # neighbouring house
    CB._plaster(c, 140, 80, 1900, 900, rnd, 6, '#D4C29C' if _colour_on() else '#C2BCA8')
    for _ in range(6):
        x = rnd.uniform(140, 1800); c.drawRect(skia.Rect(x, rnd.uniform(0, 300), x + rnd.uniform(40, 140), FLOOR - rnd.uniform(0, 200)), fp('#8A8676', rnd.randint(25, 50), blur=16))
    for wx in (400, 1500):  # first-floor windows at the top
        rect(c, wx - 110, -120, wx + 110, 130, '#6E7A84', LW * .6); c.drawLine(wx, -120, wx, 130, ink(LW * .5)); rect(c, wx - 130, 130, wx + 130, 150, '#9A968A', LW * .4)
    c.drawRect(skia.Rect(-900, 190, W + 900, 214), fp('#9A968A')); c.drawLine(-900, 214, W + 900, 214, ink(LW * .4))
    # sign board (blank), shop window, door
    rect(c, 420, 250, 1680, 380, '#E4DCC6', LW * .7); c.drawRect(skia.Rect(440, 270, 1660, 360), fp('#C8BCA0', 60))
    dx0, dx1, dy0 = 1340, 1340 + .95 * PXM, FLOOR - 2.2 * PXM
    rect(c, dx0 - 20, dy0 - 20, dx1 + 20, FLOOR, '#7E8284', LW * .7); rect(c, dx0, dy0, dx1, FLOOR - 20, '#4A6A64' if _colour_on() else '#4E5660', LW * .6)
    if _colour_on(): weather(c, dx0, dy0, dx1, FLOOR - 20, '#4A6A64', rnd, 1.2)
    c.drawRect(skia.Rect(dx0 + 20, dy0 + 20, dx1 - 20, FLOOR - 300), fp('#C8D2DA', 40)); line(c, dx1 - 50, FLOOR - 400, dx1 - 50, FLOOR - 330, 8, '#B8BCBC')
    wx0, wx1, wy0, wy1 = 470, 1220, 430, 900
    rect(c, wx0 - 20, wy0 - 20, wx1 + 20, wy1 + 20, '#7E8284', LW * .7); rect(c, wx0, wy0, wx1, wy1, '#5A626A', LW * .5)
    c.drawRect(skia.Rect(wx0, wy0 + 240, wx1, wy0 + 252), fp('#9C7A54'))  # display shelf
    win = o.get('window', 'cans')
    if win == 'cans':
        for r_ in range(5):
            for j in range(5 - r_): cxx = 735 + r_ * 22 + j * 44; rect(c, cxx, wy1 - 40 - r_ * 40, cxx + 38, wy1 - r_ * 40, '#C4C0B4', LW * .3, r=3); c.drawRect(skia.Rect(cxx, wy1 - 28 - r_ * 40, cxx + 38, wy1 - 16 - r_ * 40), fp('#C8BC96'))
    elif win == 'bananas': banana_crate(c, 845, wy1 - 6, 1.1, shadow=False)
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), fp('#DDE4EA', 45)); c.drawLine(wx0 + 60, wy1 - 20, wx0 + 340, wy0 + 30, ink(5, '#FFFFFF', 55))
    if time in ('dusk', 'night', 'dawn'):  # the shop is lit inside (cold fluorescent light spills onto the pavement)
        c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), fp('#E8F0E0', 70)); lights.append(('oval', (wx0 + wx1) / 2, FLOOR + 10, 520, 90, .35)); bulbs.append(((wx0 + wx1) / 2, wy0 + 60, 380, '#EEF4EC', 50))
    rect(c, wx0 - 40, wy1 + 20, wx1 + 40, wy1 + 40, '#9A968A', LW * .4)
    rect(c, wx0 + 260, FLOOR - 80, wx0 + 440, FLOOR - 30, '#4A4A46', LW * .3)  # cellar vent
    line(c, 1760, -600, 1760, FLOOR - 10, 22, INK); line(c, 1760, -600, 1760, FLOOR - 10, 14, '#8E8E86')  # drainpipe
    rect(c, dx0 - 30, FLOOR - 26, dx1 + 30, FLOOR + 4, '#9A9890', LW * .5)  # step
    # pavement and street
    c.drawRect(skia.Rect(-900, FLOOR - 10, W + 900, H + 10), fp('#A6A49A')); c.drawLine(-900, FLOOR - 10, W + 900, FLOOR - 10, ink(LW * .5, '#7E7C74'))
    for k in range(-1, 10): c.drawLine(k * 240 + 70, FLOOR - 10, k * 240 + 40, H, ink(2, '#86847A'))
    nq = int(o.get('queue', 0)); anim = []
    if nq:  # people waiting along the wall from the door to the left (real adult figures, breathing, an occasional glance)
        qr = random.Random(int(o.get('seed', 43)) + 7); x = dx0 - 70; ppl = []
        for i in range(nq):
            ppl.append((x, _extra_look(qr, i), qr.uniform(0, 6.28), qr.uniform(.3, .6), FLOOR - 22 - qr.uniform(0, 26))); x -= qr.uniform(165, 260)
        anim.append(_queue_anim(ppl))
    if time == 'dawn': c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp('#C8CCD2', 40))
    amb = ('#DAD4C8' if _colour_on() else '#AEB4BC') if time == 'day' else CS.AMB[time]
    return dict(floor=FLOOR, ambient=amb, lights=lights, bulbs=bulbs, outdoor=True, windows=[], anim=anim,
                spots=[(260, FLOOR), (900, FLOOR), (1600, FLOOR)], doors=[(dx0, dy0, dx1, FLOOR)], exit_x=W + 200)


def set_state_shop(c, o):
    return set_shop_outside(c, o) if o.get('view') == 'outside' else set_shop_inside(c, o)


ICONS.update(banana_crate=ic_banana_crate, orange_crate=ic_orange_crate, net_bag=ic_net_bag, shop_scale=ic_shop_scale, cash_register=ic_cash_register)
GROUND.update({'banana_crate', 'orange_crate'})
CB.CARRY.update(net_bag=(lambda c, x, y, s=1.0, shadow=False: net_bag(c, x, y, s, True), .62 if OLD_NETBAG else .86, 210.0, 5.0))  # 3. 12.: ~1.4x bigger
SETS.update(estate_street=LK._with_extras('estate_street', set_estate_street), state_shop=LK._with_extras('state_shop', set_state_shop))
LK.FLOORS.update(estate_street=FLOOR, state_shop=FLOOR)
P.PERSP.update(estate_street=lambda sp: (float(sp.get('horizon', 560)), 1.6) if sp.get('view', 'persp') == 'persp' else ((538.0, 1.6) if sp.get('view') == 'near' else None),
               state_shop=lambda sp: (538.0, 1.6))
