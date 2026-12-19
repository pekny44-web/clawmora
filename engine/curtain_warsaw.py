"""Behind the Curtain ep. 3 (30. 11. 2026): Warsaw, May Day 1975 - the parade avenue, after the user's Flow references
(zip ref3: 096/097 arcades and lamps, 107/108 parade, 011 tower far away, 068 reviewing stand, 094 loudspeakers,
045/046 side street, 084 period crowd photo) and the period research (claude/warsaw-1975-dobove-detaily.md):
white-red national flags on the houses, faded red banners and flags in the columns, no giant portraits, no star.
The tall tiered tower is a simplified generic silhouette (no star, no detail).

Set "warsaw_parade" (perspective: horizon 520, camera 1.6 m - give characters / ground props only feet y, no "s"):
  view  persp   - down the wide avenue: socialist-realist sandstone blocks with arcades, lamps, tram rails, crowds on both
                  pavements, flags; the tower far away at the end (palace: True)
        near    - across the avenue: road in front (the float drives across at y ~ 780-900), the far pavement packed with
                  people waving, arcaded facade with flags behind
        tribune - across the avenue at the reviewing stand: low long stand with red drapes, small faceless figures waving,
                  the tower rising behind it (top out of frame)
        side    - the quiet side street round the corner (pre-war houses, a few flags, the avenue far away at the end)
  o: time (dawn | day), crowd (True), density (1.0), seed, palace (True), wave (True = people and flags move), banners (True)
     parade (True: marching columns on the road - across the view behind the float lane in near / tribune, away down the
     avenue from march_from 9 m in persp, the float lane march_lane 3.4 m kept free up to march_lane_z 40 m), march (density 1.0), march_dir (1 | -1), march_banners (True), empty_road
"""
import math
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import look as LK
from . import curtain_sets as CS
from . import persp as P
from .sets import SETS

SAND = ['#E6C27A', '#D9A85E', '#EBD49A', '#DDB884', '#E8CFA0']  # 1. 12.: warm sandstone, ochre and cream in the May sun (user: 'the blocks were loud, not grey')
FASHION = ['#3A6CC8', '#D9782E', '#D8A82A', '#2E8A8A', '#5E9A3E', '#8A5A2E', '#7A4E8A', '#C8506A', '#F0EDE4', '#E2C89A', '#4E7AA8', '#B8862E', '#3E4E7A', '#A8C04A']
PREWAR = ['#E2B04A', '#9CC8A8', '#8EB4D0', '#EAD7A8', '#E8A866', '#C8CC6A', '#D9A4B8', '#7FB8B0']  # 1. 12. (user: 'still too grey'): pre-war houses in faded pastel paint - ochre, cream, sage, pale blue (1. 12. late: loud like the real estates - yellow, mint, sky, apricot, lime, pink; still no red next to the float)
ROAD, PAVE = '#AC9672', '#C8B48E'  # 1. 12.: warmer road and pavements
ASPHALT, SETT = '#46433F', '#9C8C76'  # 1. 12. (user): the avenue is black asphalt, the square and the side street granite setts


def _asphalt(c, cam, x0, x1, z0, z1, sky, seed=3):
    """Dark worn asphalt: tar patches, sealed cracks, lighter wheel-worn bands (no lane paint in 1975)."""
    P._ground(c, cam, x0, x1, z0, z1, ASPHALT, sky, lines=False)
    r = random.Random(seed)
    for _ in range(26):  # repair patches, a shade darker or greyer
        X = r.uniform(x0 * .6, x1 * .6); Z = z0 + (z1 - z0) * r.random() ** 2; w = r.uniform(1.2, 4.0); d = r.uniform(.8, 3.0)
        c.drawPath(cam.quad([(X, .003, Z), (X + w, .003, Z), (X + w, .003, Z + d), (X, .003, Z + d)]), fp(shade(ASPHALT, r.choice((.86, .92, 1.1))), 150))
    for X in (-6.5, -3.5, 3.5, 6.5):  # wheel-worn lighter bands along the road
        c.drawPath(cam.quad([(X - .5, .002, z0), (X + .5, .002, z0), (X + .5, .002, z1), (X - .5, .002, z1)]), fp(shade(ASPHALT, 1.16), 60))
    for _ in range(14):  # sealed cracks (tar lines)
        X = r.uniform(x0 * .5, x1 * .5); Z = z0 + (z1 - z0) * r.random() ** 2.4; p = skia.Path(); p.moveTo(*cam.P(X, .004, Z))
        for k in range(4): X += r.uniform(-.6, .6); Z += r.uniform(.3, 1.2); p.lineTo(*cam.P(X, .004, Z))
        c.drawPath(p, ink(max(.8, 2.2 * min(1, 8 / Z)), '#262422', 160))


def _litter(c, cam, x0, x1, z0, z1, seed=7, n=90):
    """1. 12. (user: the shots felt sterile): what a May Day leaves on the road - paper scraps, a few lost little flags,
    red carnations, a crumpled sweet wrapper. Lies flat (y = 0), only near the camera."""
    r = random.Random(seed)
    for _ in range(n):
        Z = z0 + (z1 - z0) * r.random() ** 1.6; X = r.uniform(max(x0, -1.4 * Z), min(x1, 1.4 * Z)); k = r.random()
        if k < .55:  # paper scrap
            w, d = r.uniform(.06, .16), r.uniform(.04, .1); col = r.choice(('#F0EDE4', '#E8E0C8', '#F2D24A', '#9CC8E0'))
            c.drawPath(cam.quad([(X, .005, Z), (X + w, .005, Z + d * .3), (X + w * .8, .005, Z + d), (X - w * .1, .005, Z + d * .8)]), fp(col, 230))
        elif k < .75:  # a lost little flag on its stick
            a1, a2 = cam.P(X, .005, Z), cam.P(X + .3, .005, Z + .2); c.drawLine(*a1, *a2, ink(max(1, 9 / Z), '#8A7050'))
            q = cam.quad([(X + .3, .005, Z + .2), (X + .5, .005, Z + .2), (X + .5, .005, Z + .33), (X + .3, .005, Z + .33)])
            c.save(); c.clipPath(q, doAntiAlias=True); c.drawPath(q, fp(PL_WHITE)); c.drawPath(cam.quad([(X + .3, .005, Z + .265), (X + .5, .005, Z + .265), (X + .5, .005, Z + .34), (X + .3, .005, Z + .34)]), fp(PL_RED)); c.restore()
        else:  # a red carnation with its stem
            a1, a2 = cam.P(X, .005, Z), cam.P(X + .22, .005, Z + .05); c.drawLine(*a1, *a2, ink(max(1, 7 / Z), '#4E7A3A'))
            fx, fy = cam.P(X, .01, Z); c.drawCircle(fx, fy, max(1.5, 24 / Z), fp('#C8323E')); c.drawCircle(fx, fy, max(1.5, 24 / Z), ink(max(.6, 3 / Z)))


def _setts(c, cam, x0, x1, z0, z1, sky, seed=4, near=14.0):
    """Granite setts (kostka): stone rows in the distance, single stones near the camera."""
    P._ground(c, cam, x0, x1, z0, z1, SETT, sky, dz=.6)
    rnd = random.Random(seed); z = max(z0, 1.6); row = 0; vx = 1.5  # only the stones the camera sees (half-width ~ 1.4 z)
    # 1. 12. (user: the square looked odd - a tile grid): small rounded granite setts in staggered rows on dark joints, each stone a
    # little different in size and tone (grey, ochre, rust), the rows sway a little; they melt into the row texture further away
    c.drawPath(cam.quad([(x0, .001, z0), (x1, .001, z0), (x1, .001, min(z1, near)), (x0, .001, min(z1, near))]), fp(shade(SETT, .62)))
    tones = ('#9C8C76', '#8E8274', '#A89478', '#86786A', '#A08068', '#948A7E')
    while z < min(z1, near):
        dz = .11 + .008 * z; X = max(x0, -vx * z - .5) + (row % 2) * .06 + .03 * math.sin(row * .7); xe = min(x1, vx * z + .5)
        while X < xe:
            w = .12 + rnd.uniform(-.025, .025); g = .014 + .002 * z; dzz = dz * rnd.uniform(.86, 1.0)
            pts = [cam.P(X + g, .002, z + g), cam.P(X + w - g, .002, z + g), cam.P(X + w - g, .002, z + dzz - g), cam.P(X + g, .002, z + dzz - g)]
            r_ = max(.5, (pts[1][0] - pts[0][0]) * .22); rr = skia.Path(); rr.addRoundRect(skia.Rect(min(p_[0] for p_ in pts), min(p_[1] for p_ in pts), max(p_[0] for p_ in pts), max(p_[1] for p_ in pts)), r_, r_)
            c.drawPath(rr, fp(shade(rnd.choice(tones), rnd.uniform(.92, 1.08)))); X += w
        z += dz; row += 1
FLAG_RED = '#A84A3E'      # faded brick red (stays under the episode accent)
PL_RED = '#C04636'
PL_WHITE = '#EEEBE2'
HORIZON = 520.0


def _spring_sky(c, time, y1):
    if time != 'day': return CS._sky(c, time, y1)
    MP_.sky_hit(c)  # 3. 12. (P5)
    c.drawRect(skia.Rect(-900, -600, W + 900, y1), sp(linear(0, -200, 0, y1, [hx('#7FA7C8'), hx('#D8E4E6')])))
    for (x, y, w) in ((260, 90, 460), (980, 50, 600), (1640, 140, 400)): c.drawOval(skia.Rect(x - w / 2, y - 30, x + w / 2, y + 30), fp('#F4F2EA', 150, blur=18))


def _cam(o, vx=960.0): return P.Cam(float(o.get('horizon', HORIZON)), float(o.get('vx', vx)), 700.0, 1.6)


# ---------------------------------------------------------------- pieces ----------------------------------------------
def _arcade(c, cam, Wf, u0, u1, depth, sky, h=5.2, bay=4.0):
    """Ground-floor arcade of the socialist-realist blocks: dark walkway behind square pillars with a plain capital."""
    dkc = P._hexc(P._fog('#4A4438', depth, sky)); pil = P._hexc(P._fog('#CDBE9C', depth, sky)); wl = max(.8, LW * min(1.0, 14 / depth))
    c.drawPath(cam.quad([Wf(u0, 0, 0), Wf(u1, 0, 0), Wf(u1, h, 0), Wf(u0, h, 0)]), fp(dkc))
    n = max(1, int((u1 - u0) / bay))
    for i in range(n + 1):
        uu = u0 + i * (u1 - u0) / n
        q = cam.quad([Wf(uu - .45, 0, .3), Wf(uu + .45, 0, .3), Wf(uu + .45, h, .3), Wf(uu - .45, h, .3)]); c.drawPath(q, fp(pil))
        if depth < 60: c.drawPath(q, ink(wl * .5))
        c.drawPath(cam.quad([Wf(uu - .6, h - .5, .35), Wf(uu + .6, h - .5, .35), Wf(uu + .6, h, .35), Wf(uu - .6, h, .35)]), fp(shade(pil, 1.06)))
    c.drawPath(cam.quad([Wf(u0, h, .32), Wf(u1, h, .32), Wf(u1, h + .6, .32), Wf(u0, h + .6, .32)]), fp(shade(pil, 1.05)))


def _flag_out(c, cam, Wf, u, v, depth, sky, kind, t=0.0, wave=True):
    """A flag on a short pole sticking out of the facade (national white-red, or a faded red one), hanging down
    parallel to the wall, 1.4 x 2.2 m, with a slow ripple along the free edge."""
    p0 = cam.P(*Wf(u, v, 0)); p1 = cam.P(*Wf(u, v + .8, 1.6))
    lw_ = max(.8, 2.4 * 14 / depth); c.drawLine(*p0, *p1, ink(lw_ + 1, INK)); c.drawLine(*p0, *p1, ink(lw_, '#6A6050'))
    ph = (t * 1.4 + u * .37) if wave else 0.0; Lh = 2.2; Wd = 1.4
    top = [cam.P(*Wf(u + a * Wd, v + .8, 1.6)) for a in (0, .5, 1)]
    edge = [cam.P(*Wf(u + Wd + .12 * math.sin(ph * 2 + a * 3) * a, v + .8 - a * Lh, 1.6 + .1 * math.sin(ph * 2 + a * 3) * a)) for a in (0, .25, .5, .75, 1)]
    inner = [cam.P(*Wf(u, v + .8 - a * Lh, 1.6)) for a in (1, .5, 0)]
    path = skia.Path(); path.moveTo(*top[0]); path.lineTo(*top[2])
    for q in edge[1:]: path.lineTo(*q)
    for q in inner: path.lineTo(*q)
    path.close()
    if kind == 'pl':  # white over red (the flag hangs vertically: white on the left, red on the right? no - hung as a banner: white top half)
        c.save(); c.clipPath(path, doAntiAlias=True)
        c.drawPath(path, fp(P._hexc(P._fog(PL_WHITE, depth, sky))))
        lo = cam.quad([Wf(u - .5, v + .8 - Lh * .5, 1.6), Wf(u + Wd + .6, v + .8 - Lh * .5, 1.6), Wf(u + Wd + .6, v - Lh - .5, 1.6), Wf(u - .5, v - Lh - .5, 1.6)])
        c.drawPath(lo, fp(P._hexc(P._fog(PL_RED, depth, sky)))); c.restore()
    else:
        c.drawPath(path, fp(P._hexc(P._fog(FLAG_RED, depth, sky))))
    if depth < 90: c.drawPath(path, ink(max(.6, lw_ * .45)))


def _banner(c, cam, Wf, u, v0, v1, depth, sky):
    """A long faded-red cloth banner hanging down the facade between two window bays."""
    q = cam.quad([Wf(u - .8, v0, .08), Wf(u + .8, v0, .08), Wf(u + .8, v1, .08), Wf(u - .8, v1, .08)])
    c.drawPath(q, fp(P._hexc(P._fog(FLAG_RED, depth, sky))))
    if depth < 80: c.drawPath(q, ink(max(.6, LW * .4 * min(1, 14 / depth))))


def _mdm_block(c, cam, Wf, u0, u1, top, col, time, rnd, lights, sky, depth, flags=True, banners=True, t=0.0):
    P._facade(c, cam, Wf, u0, u1, top, col, time, rnd, lights, sky, 0.0, depth, ground_h=6.0, floor_h=3.4)
    _arcade(c, cam, Wf, u0, u1, depth, sky)
    if banners and depth < 160 and rnd.random() < .6:
        uu = rnd.uniform(u0 + 3, u1 - 3); _banner(c, cam, Wf, uu, 7.0, top - 3.0, depth, sky)


def _person(c, fx, fy, k, col, hc, rnd, facing=True, flag=None, arm=0.0):
    """One crowd figure (shoulders + head, real size via k), optional raised arm (arm 0..1 = wave phase) or small flag."""
    hh = 680 * k; lw_ = max(.6, LW * .9 * k); sw = rnd.uniform(88, 104) * k; top_ = fy - hh * .8
    b = skia.Path(); b.moveTo(fx - sw * .5, top_); b.quadTo(fx - sw * 1.05, top_ + 6 * k, fx - sw, top_ + 70 * k); b.lineTo(fx - sw * .85, fy); b.lineTo(fx + sw * .85, fy)
    b.lineTo(fx + sw, top_ + 70 * k); b.quadTo(fx + sw * 1.05, top_ + 6 * k, fx + sw * .5, top_); b.close(); shape(c, b, col, lw_)
    hy = fy - hh * .88
    circ(c, fx, hy, 44 * k, hc, lw_ * .8)
    if arm:
        ax, ay = fx + sw * .8, top_ + 10 * k; a = math.radians(-20 + 35 * arm)
        hx2, hy2 = ax + math.sin(a) * hh * .42, ay - math.cos(a) * hh * .42
        c.drawLine(ax, ay, hx2, hy2, ink(max(1.2, 30 * k), INK)); c.drawLine(ax, ay, hx2, hy2, ink(max(1, 30 * k - 2 * lw_), col))
        circ(c, hx2, hy2, 18 * k, '#D8B894', lw_ * .7)
    if flag:
        tx, ty = fx + 30 * k, fy - hh * 1.35; line(c, fx + 30 * k, fy - hh * .55, tx, ty, max(1, 10 * k), '#8A7050')
        fw, fh = 150 * k, 100 * k
        if flag == 'pl':
            c.drawRect(skia.Rect(tx, ty, tx + fw, ty + fh / 2), fp(PL_WHITE)); c.drawRect(skia.Rect(tx, ty + fh / 2, tx + fw, ty + fh), fp(PL_RED))
        else: c.drawRect(skia.Rect(tx, ty, tx + fw, ty + fh), fp(FLAG_RED))
        c.drawRect(skia.Rect(tx, ty, tx + fw, ty + fh), ink(max(.5, 3 * k)))


def _crowd_people(rnd, n, xr, zr, avoid=None):
    out = []
    for _ in range(n):
        Z = zr[0] + (zr[1] - zr[0]) * rnd.random() ** 1.5; X = rnd.uniform(*xr)
        if avoid and avoid(X, Z): continue
        out.append((Z, X, rnd.random()))
    return out


def _draw_crowd(c, cam, people, sky, rnd, t=None, wave_p=.12, flag_p=.06):
    cols = FASHION  # 1. 12. (user: 'the fashion was loud too'): 1970s colours - cobalt, orange, mustard, teal, green, brown, plum, pink, white
    for Z, X, r in sorted(people, reverse=True):
        fx, fy = cam.P(X, 0, Z); k = cam.f / Z / 680 * 1.7 * (0.92 + r * .14)
        col = P._hexc(P._fog(cols[int(r * 997) % len(cols)], Z, sky)); hc = P._hexc(P._fog('#D8B894' if r > .45 else '#4A3A2A', Z, sky))
        arm = 0.0; flag = None
        if r < wave_p and t is not None: arm = .5 + .5 * math.sin(t * 5 + r * 60)
        elif wave_p <= r < wave_p + flag_p: flag = 'pl' if int(r * 1000) % 2 else 'red'
        _person(c, fx, fy, k, col, hc, random.Random(int(r * 1e6)), flag=flag, arm=arm)


def _palace(c, cam, X, Z, sky, top_cut=None):
    """Tall tiered tower block, simplified generic silhouette (no star, no ornament). Real-ish size: base 120 m wide,
    tower to 230 m. Drawn in haze."""
    col = P._hexc(P._fog('#B8AC92', Z, sky, 4000)); dk = P._hexc(P._fog('#8E8470', Z, sky, 4000)); lw_ = max(.8, LW * .5 * min(1, 300 / Z))
    tiers = [(60, 0, 32), (40, 32, 60), (26, 60, 100), (20, 100, 140), (14, 140, 170), (9, 170, 190), (5, 190, 205)]
    for hw, y0, y1 in tiers:
        q = cam.quad([(X - hw, y0, Z), (X + hw, y0, Z), (X + hw, y1, Z), (X - hw, y1, Z)]); shape(c, q, col, lw_)
        for k in range(1, 4):  # vertical pilaster lines
            for s_ in (-1, 1):
                a1, a2 = cam.P(X + s_ * hw * k / 4, y0, Z), cam.P(X + s_ * hw * k / 4, y1, Z); c.drawLine(*a1, *a2, ink(max(.6, lw_ * .6), dk, 150))
        for s_ in (-1, 1):  # small corner pinnacles
            sp = skia.Path(); sp.moveTo(*cam.P(X + s_ * hw, y1, Z)); sp.lineTo(*cam.P(X + s_ * (hw - 3), y1, Z)); sp.lineTo(*cam.P(X + s_ * (hw - 1.5), y1 + 7, Z)); sp.close(); shape(c, sp, dk, lw_)
    sp = skia.Path(); sp.moveTo(*cam.P(X - 3, 205, Z)); sp.lineTo(*cam.P(X + 3, 205, Z)); sp.lineTo(*cam.P(X, 232, Z)); sp.close(); shape(c, sp, dk, lw_)


def _tram_wires(c, cam, z0, z1):
    for X in (-2.5, 2.5):
        a1, a2 = cam.P(X, 6.0, z0), cam.P(X, 6.0, z1); c.drawLine(*a1, *a2, ink(1.2, '#3A3A36', 200))


def _loudspeaker(c, cam, X, Z, sgn):
    b0, b1 = cam.P(X, 0, Z), cam.P(X, 7.2, Z); w = max(1.5, .2 * cam.f / Z)
    c.drawLine(*b0, *b1, ink(w + 2, INK)); c.drawLine(*b0, *b1, ink(w, '#4A4A44'))
    for dy, dd in ((6.6, 1), (6.0, -1)):
        hx, hy = cam.P(X, dy, Z); r = .45 * cam.f / Z
        horn = skia.Path(); horn.moveTo(hx, hy - r * .25); horn.lineTo(hx + dd * sgn * r * 1.6, hy - r * .7); horn.lineTo(hx + dd * sgn * r * 1.6, hy + r * .7); horn.lineTo(hx, hy + r * .25); horn.close()
        shape(c, horn, '#7E7E76', max(.8, LW * .4 * min(1, 10 / Z)))


# ---------------------------------------------------------------- views ----------------------------------------------
def _view_persp(c, o):
    time = CS._t(o); cam = _cam(o); rnd = random.Random(int(o.get('seed', 75))); lights, bulbs = [], []
    sky = CS.SKY[time][1]; _spring_sky(c, time, cam.h + 40)
    W2, PW = 15.0, 6.5; XB = W2 + PW; ZB = 420.0
    if o.get('palace', True): _palace(c, cam, 0, 1500, sky)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    P._facade(c, cam, lambda u, v, d=0.0: (u, v, ZB - d), -XB - 10, XB + 10, 26, '#A89A7E', time, rnd, lights, sky, 0.0, ZB, 6.0, 3.4)
    _asphalt(c, cam, -XB, XB, 1.0, ZB, sky)
    if o.get('litter', True): _litter(c, cam, -12, 12, 2.0, 30.0, n=140)
    for sgn in (-1, 1):  # pavements (lighter)
        c.drawPath(cam.quad([(sgn * W2, .01, 1.0), (sgn * XB, .01, 1.0), (sgn * XB, .01, ZB), (sgn * W2, .01, ZB)]), fp(PAVE))
        a1, a2 = cam.P(sgn * W2, 0, 1.0), cam.P(sgn * W2, 0, ZB); c.drawLine(*a1, *a2, ink(2, '#5E5A50'))
    for X in (-2.5, 2.5): P._rail(c, cam, X, 1.0, ZB)
    for sgn in (-1, 1):  # facades with arcades, far first
        z = ZB; segs = []
        while z > 3:
            w = rnd.uniform(40, 70); segs.append((max(3.0, z - w), z)); z -= w
        for z0, z1 in segs:
            Wf = (lambda X: (lambda u, v, d=0.0: (X - (1 if X > 0 else -1) * d, v, u)))(sgn * XB)
            _mdm_block(c, cam, Wf, z0, z1, rnd.choice((24.0, 27.0, 30.0)), rnd.choice(SAND), time, rnd, lights, sky, (z0 + z1) / 2, banners=o.get('banners', True))
    _tram_wires(c, cam, 2.0, ZB)
    anim = []
    if o.get('crowd', True):
        dens = float(o.get('density', 1.0))
        ppl = _crowd_people(rnd, int(900 * dens), (W2 + .3, XB - .6), (5.0, 260.0)) + [(Z, -X, r) for (Z, X, r) in _crowd_people(rnd, int(900 * dens), (W2 + .3, XB - .6), (5.0, 260.0))]
        far = [p for p in ppl if p[0] > 40]; near_ = [p for p in ppl if p[0] <= 40]
        _draw_crowd(c, cam, far, sky, rnd)  # far crowd static (baked), near crowd lives
        if o.get('wave', True): anim.append(lambda c_, t, ppl=near_: _draw_crowd(c_, cam, ppl, sky, random.Random(3), t))
        else: _draw_crowd(c, cam, near_, sky, rnd)
    if o.get('parade', True) and not o.get('empty_road'):  # the column marching away down the avenue (keeps the near road free for the float)
        anim.insert(0, lambda c_, t: _column_persp(c_, cam, sky, t, float(o.get('march_from', 9.0)), 300.0, 11.5, int(1500 * float(o.get('march', 1.0))), 33, lane=float(o.get('march_lane', 3.4)), lane_z=float(o.get('march_lane_z', 40.0))))
    for Z in (14, 44, 74, 104, 140, 180):
        for sgn in (-1, 1): P._lamp(c, cam, sgn * (W2 + .4), Z, time, lights, bulbs)
    for Z in (30, 60, 90, 120, 165, 210):
        for sgn in (-1, 1): P._tree(c, cam, sgn * (W2 - 1.2), Z, sky, rnd)
    for Z in (60, 150): _loudspeaker(c, cam, W2 + .4, Z, 1)
    if o.get('wave', True):  # facade flags flutter (drawn over the crowd: they hang above it)
        def flags(c_, t):
            r2 = random.Random(9)
            for sgn in (-1, 1):
                for Z in (8, 20, 32, 46, 62, 80, 100, 124, 150):
                    Wf = (lambda X: (lambda u, v, d=0.0: (X - (1 if X > 0 else -1) * d, v, u)))(sgn * XB)
                    _flag_out(c_, cam, Wf, Z, 9.5, Z, sky, 'pl' if r2.random() < .65 else 'red', t)
        anim.append(flags)
    c.drawRect(skia.Rect(-900, cam.h - 100, W + 900, cam.h + 20), fp(sky, 50, blur=26))
    return dict(floor=1000, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, horizon=cam.h, cam_h=cam.ch, anim=anim)


def _view_across(c, o, tribune=False):
    """Camera on the near pavement looking across the avenue: road in front, far pavement, facade (or the stand)."""
    time = CS._t(o); cam = _cam(o); rnd = random.Random(int(o.get('seed', 75))); lights, bulbs = [], []
    sky = CS.SKY[time][1]; _spring_sky(c, time, cam.h + 40)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    side = (o.get('street') == 'side') and not tribune  # 1. 12. 2026: across the quiet side street round the corner (ep. 3, ch. 4)
    ZF = 34.0 if not tribune else 60.0  # far facade depth
    if side: ZF = 19.0
    if tribune: _palace(c, cam, 6, 170, sky)
    if side:
        Wf = lambda u, v, d=0.0: (u, v, ZF - d); x = -70.0
        while x < 70:
            w = rnd.uniform(14, 22); P._facade(c, cam, Wf, x, x + w, rnd.choice((18.4, 21.7, 20.0)), rnd.choice(PREWAR), time, rnd, lights, sky, 0.0, ZF); x += w
    elif not tribune:
        Wf = lambda u, v, d=0.0: (u, v, ZF - d)
        x = -80.0
        while x < 80:
            w = rnd.uniform(36, 56); _mdm_block(c, cam, Wf, x, x + w, rnd.choice((24.0, 27.0)), rnd.choice(SAND), time, rnd, lights, sky, ZF, banners=o.get('banners', True)); x += w
    else:
        P._facade(c, cam, lambda u, v, d=0.0: (u, v, ZF - d), -120, -32, 22, '#B2A284', time, rnd, lights, sky, 0.0, ZF, 6.0, 3.4)
        P._facade(c, cam, lambda u, v, d=0.0: (u, v, ZF - d), 40, 130, 22, '#A89676', time, rnd, lights, sky, 0.0, ZF, 6.0, 3.4)
    if tribune or side: _setts(c, cam, -120, 120, 1.0, ZF, sky, near=12.0)  # the square / the side street: setts
    else: _asphalt(c, cam, -120, 120, 1.0, ZF, sky)
    if o.get('litter', True) and not side: _litter(c, cam, -120, 120, 2.0, 14.0, seed=int(o.get('seed', 75)))
    PZ = 24.0 if not side else 15.5  # far kerb
    c.drawPath(cam.quad([(-120, .01, PZ), (120, .01, PZ), (120, .01, ZF), (-120, .01, ZF)]), fp(PAVE))  # far pavement
    a1, a2 = cam.P(-120, 0, PZ), cam.P(120, 0, PZ); c.drawLine(*a1, *a2, ink(2.5, '#5E5A50'))  # kerb
    for X in (-2.5, 2.5):
        pass
    anim = []
    if tribune:
        TZ = 28.0; tx0, tx1 = -16.0, 16.0; H = 2.6
        dr = P._hexc(P._fog(FLAG_RED, TZ, sky)); dk = shade(dr, .75)
        c.drawPath(cam.quad([(tx0 - 1, H, TZ + 3), (tx1 + 1, H, TZ + 3), (tx1 + 1, H + 3.4, TZ + 3), (tx0 - 1, H + 3.4, TZ + 3)]), fp(P._hexc(P._fog('#8E8470', TZ, sky))))  # back wall
        people = []
        r3 = random.Random(11)
        for k in range(26): people.append((TZ + r3.uniform(.6, 2.2), r3.uniform(tx0 + .8, tx1 - .8), r3.random()))
        def stand_people(c_, t, people=people):
            for Z, X, r in sorted(people, reverse=True):
                fx, fy = cam.P(X, H, Z); k = cam.f / Z / 680 * 1.7
                _person(c_, fx, fy, k, P._hexc(P._fog(['#5E605C', '#6A6A64', '#4E504C'][int(r * 3) % 3], Z, sky)), P._hexc(P._fog('#4A4440', Z, sky)), random.Random(int(r * 1e5)), arm=(.5 + .5 * math.sin(t * 2.2 + r * 40)) if r < .45 else 0.0)
            front = cam.quad([(tx0, 0, TZ), (tx1, 0, TZ), (tx1, H + 1.1, TZ), (tx0, H + 1.1, TZ)])
            c_.drawPath(front, fp(dr)); c_.drawPath(front, ink(LW * .6))
            for k in range(1, 16):  # drape folds
                X = tx0 + k * (tx1 - tx0) / 16; b0, b1 = cam.P(X, 0, TZ), cam.P(X, H + 1.1, TZ); c_.drawLine(*b0, *b1, ink(2, dk, 160))
            sw = skia.Path(); sw.moveTo(*cam.P(tx0, H + 1.1, TZ))
            for k in range(1, 9):
                X0 = tx0 + (k - .5) * (tx1 - tx0) / 8; X1 = tx0 + k * (tx1 - tx0) / 8
                sw.quadTo(*cam.P(X0, H + .5, TZ - .05), *cam.P(X1, H + 1.1, TZ))
            c_.drawPath(sw, ink(3, shade(dr, 1.2)))
        anim.append(stand_people)
        for X in (-30, 30): _loudspeaker(c, cam, X, 26.0, 1 if X < 0 else -1)
    if o.get('crowd', True):
        rnd2 = random.Random(int(o.get('seed', 75)) + 1); dens = float(o.get('density', 1.0))
        if tribune: avoid = (lambda X, Z: -18 < X < 18)
        else: avoid = None
        if side: dens = 0.0  # 1. 12.: peg figures read crude this close - extras are real characters from the story instead
        ppl = _crowd_people(rnd2, int(420 * dens), (-90, 90), (PZ + .4, ZF - 1.2), avoid)
        if o.get('wave', True): anim.insert(0, lambda c_, t, ppl=ppl: _draw_crowd(c_, cam, ppl, sky, None, t, .22, .1))
        else: _draw_crowd(c, cam, ppl, sky, rnd2, None)
    for X in ((-40, -12, 16, 44) if not side else (-26, 9, 38)):
        if not (tribune and -20 < X < 20): P._lamp(c, cam, X, PZ - .4, time, lights, bulbs)
    if o.get('parade', True) and not o.get('empty_road') and not side:  # 30. 11. (user: Warsaw must not look empty): marchers crossing behind the float lane
        mz0, mz1 = (9.0, 19.0) if not tribune else (10.0, 22.0)
        anim.append(lambda c_, t: _column(c_, cam, sky, t, -40.0, 40.0, mz0, mz1, int(230 * float(o.get('march', 1.0))), 21, d=int(o.get('march_dir', 1)), banner=o.get('march_banners', True)))
    if not tribune and o.get('wave', True):
        def flags(c_, t):
            r2 = random.Random(5); Wf = lambda u, v, d=0.0: (u, v, ZF - d)
            for X in (range(-70, 75, 9) if not side else (-31, -8, 17, 40)): _flag_out(c_, cam, Wf, X, 9.5 if not side else 8.0, ZF, sky, 'pl' if (side or r2.random() < .65) else 'red', t)
        anim.append(flags)
    return dict(floor=1000, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, horizon=cam.h, cam_h=cam.ch, anim=anim)


def _view_side(c, o):
    """The quiet side street round the corner: narrower, pre-war houses, a couple of national flags, the avenue far away."""
    time = CS._t(o); cam = _cam(o); rnd = random.Random(int(o.get('seed', 76))); lights, bulbs = [], []
    sky = CS.SKY[time][1]; _spring_sky(c, time, cam.h + 40)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    W2, XB, ZB = 5.0, 8.0, 90.0
    P._facade(c, cam, lambda u, v, d=0.0: (u, v, ZB - d), -XB - 10, XB + 10, 24, '#D2B488', time, rnd, lights, sky, 0.0, ZB, 6.0, 3.4)
    _setts(c, cam, -XB, XB, 1.0, ZB, sky, near=10.0)
    for sgn in (-1, 1):
        c.drawPath(cam.quad([(sgn * W2, .01, 1.0), (sgn * XB, .01, 1.0), (sgn * XB, .01, ZB), (sgn * W2, .01, ZB)]), fp(PAVE))
        z = ZB
        while z > 3:
            w = rnd.uniform(16, 24); P.facade_side(c, cam, sgn * XB, max(3.0, z - w), z, rnd.choice((18.4, 21.7)), rnd.choice(PREWAR), time, rnd, lights, sky, 0.0); z -= w
    for Z in (20, 50): P._tree(c, cam, -(W2 + 1.2), Z, sky, rnd)
    anim = []
    rnd2 = random.Random(4)
    far = _crowd_people(rnd2, 120, (-XB, XB), (ZB - 6, ZB - 1))  # the parade still passing at the end of the street
    _draw_crowd(c, cam, far, sky, rnd2, None, 0, .2)
    if o.get('wave', True):
        def flags(c_, t):
            for sgn, Z in ((1, 12), (-1, 30), (1, 46)):
                Wf = (lambda X: (lambda u, v, d=0.0: (X - (1 if X > 0 else -1) * d, v, u)))(sgn * XB)
                _flag_out(c_, cam, Wf, Z, 7.5, Z, sky, 'pl', t)
        anim.append(flags)
    return dict(floor=1000, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, horizon=cam.h, cam_h=cam.ch, anim=anim)



# ---------------------------------------------------------------- the marching columns (30. 11.: "Warsaw must not look empty", user)
MARCH_COLS = FASHION


def _marcher(c, fx, fy, k, col, hc, ph, carry=None, d=1, hat=None, skirt=False):
    """A marching figure in side view, real size via k (k = cam.f / Z / 680 * 1.7): coat or jacket, swinging legs, head,
    optional hat (cap / scarf), optional carried thing: 'flag' (small flag on a stick) | 'pl' | 'banner_l' / 'banner_r'
    (one pole of a long banner) | 'flowers'. Walking phase ph (radians)."""
    hh = 680 * k; lw_ = max(.6, LW * .8 * k); sw = math.sin(ph)
    hip = fy - hh * .48
    for sgn, shade_k in ((-1, .78), (1, 1.0)):  # far leg darker
        a = sgn * sw * .38; kx = fx + math.sin(a) * hh * .48 * d
        c.drawLine(fx, hip, kx, fy - 2 * k, ink(max(1.2, 46 * k) + lw_ * 2, INK)); c.drawLine(fx, hip, kx, fy - 2 * k, ink(max(1, 46 * k), shade(col if skirt else '#3E3C38', shade_k)))
        c.drawOval(skia.Rect(kx - 10 * k + d * 14 * k, fy - 12 * k, kx + 30 * k * d + 10 * k, fy + 4 * k) if d > 0 else skia.Rect(kx - 30 * k - 10 * k, fy - 12 * k, kx + 10 * k - 14 * k, fy + 4 * k), fp('#2A2420'))
    top = fy - hh * .84; bw = 62 * k
    b = skia.Path(); b.moveTo(fx - bw * .55, top); b.quadTo(fx - bw * .8, top + 40 * k, fx - bw * .7, fy - hh * (.32 if skirt else .4)); b.lineTo(fx + bw * .7, fy - hh * (.32 if skirt else .4))
    b.quadTo(fx + bw * .8, top + 40 * k, fx + bw * .55, top); b.close(); shape(c, b, col, lw_)
    arm = -sw * .5 if not carry else -.9
    ax, ay = fx, top + 30 * k; hx2, hy2 = ax + math.sin(arm) * hh * .36 * d * (-1), ay + math.cos(arm) * hh * .36
    if carry: hx2, hy2 = ax + d * hh * .1, ay + hh * .1
    c.drawLine(ax, ay, hx2, hy2, ink(max(1, 30 * k) + lw_ * 2, INK)); c.drawLine(ax, ay, hx2, hy2, ink(max(1, 30 * k), shade(col, .9)))
    hy = top - 44 * k; circ(c, fx + d * 4 * k, hy, 42 * k, hc, lw_ * .8)
    if hat == 'cap': c.drawOval(skia.Rect(fx - 40 * k, hy - 46 * k, fx + 44 * k + d * 14 * k, hy - 18 * k), fp('#3E3C36'))
    elif hat == 'scarf':
        sc = skia.Path(); sc.addArc(skia.Rect(fx - 46 * k, hy - 48 * k, fx + 50 * k, hy + 40 * k), 150, 240); c.drawPath(sc, ink(22 * k, '#B8564A'))
    if carry in ('flag', 'pl', 'red'):
        tx, ty = hx2 + d * 6 * k, hy2 - hh * .75; c.drawLine(hx2, hy2 + 10 * k, tx, ty, ink(max(1, 8 * k), '#8A7050'))
        fw, fh = 140 * k, 92 * k; x0 = tx if d > 0 else tx - fw; flap = 8 * k * math.sin(ph * .7)
        if carry == 'pl':
            c.drawRect(skia.Rect(x0, ty + flap * .3, x0 + fw, ty + fh / 2), fp(PL_WHITE)); c.drawRect(skia.Rect(x0, ty + fh / 2, x0 + fw, ty + fh + flap * .3), fp(PL_RED))
        else: c.drawRect(skia.Rect(x0, ty, x0 + fw, ty + fh + flap * .3), fp(FLAG_RED))
    elif carry == 'flowers':
        for j in range(3): circ(c, hx2 + d * (6 + j * 8) * k, hy2 - (14 + j * 10) * k, 12 * k, ('#D84A4A', '#E8C84A', '#E8E2D8')[j], lw_ * .4)
    return (hx2, hy2)


def _column(c, cam, sky, t, X0, X1, Z0, Z1, n, seed, d=1, speed=1.3, banner=True, flags=.3):
    """A marching column across the view (near / tribune) between depth Z0..Z1, moving in +x (d=1) or -x; wraps round so
    the street never runs empty. A long cloth banner on two poles every ~14 m."""
    rnd = random.Random(seed); span = X1 - X0; ppl = []
    for i in range(n):
        Z = rnd.uniform(Z0, Z1); X = rnd.uniform(X0, X1); r = rnd.random(); ppl.append((Z, X, r))
    out = []
    for Z, X, r in ppl:
        x_ = X0 + ((X - X0 + d * speed * t) % span)
        out.append((Z, x_, r))
    out.sort(key=lambda q: -q[0])
    bz = (Z0 + Z1) / 2
    for Z, X, r in out:
        fx, fy = cam.P(X, 0, Z); k = cam.f / Z / 680 * 1.7 * (0.9 + r * .16)
        col = P._hexc(P._fog(MARCH_COLS[int(r * 997) % len(MARCH_COLS)], Z, sky)); hc = P._hexc(P._fog('#D8B894' if r > .3 else '#C8A07A', Z, sky))
        carry = None
        if r < flags: carry = ('pl', 'red', 'flowers')[int(r * 1000) % 3]
        _marcher(c, fx, fy, k, col, hc, t * 5.4 + r * 40, carry, d, hat=('cap' if r > .8 else 'scarf' if .55 < r < .62 else None), skirt=.4 < r < .55)
    if banner:  # long cloth banners carried on two poles (red, plain - no readable slogan; one white-red)
        for j in range(3):
            xb = X0 + ((j * span / 3 + d * speed * t) % span); bw = 6.0
            p0 = cam.P(xb, 0, bz); p1 = cam.P(xb + bw, 0, bz); top = cam.P(xb, 3.1, bz); top2 = cam.P(xb + bw, 3.1, bz); bot = cam.P(xb, 2.3, bz)
            for pp, tp in ((p0, top), (p1, top2)): c.drawLine(pp[0], pp[1] - 40 * cam.f / bz / 400, tp[0], tp[1], ink(max(1.2, 12 * cam.f / bz / 400), '#7A6040'))
            bn = skia.Path(); sag = 6 * cam.f / bz / 400 * (1 + .3 * math.sin(t * 1.5 + j))
            bn.moveTo(*top); bn.lineTo(*top2); bn.lineTo(top2[0], bot[1]); bn.quadTo((top[0] + top2[0]) / 2, bot[1] + sag, top[0], bot[1]); bn.close()
            if j == 1:
                c.save(); c.clipPath(bn, doAntiAlias=True); c.drawPath(bn, fp(P._hexc(P._fog(PL_WHITE, bz, sky)))); mid = (top[1] + bot[1]) / 2
                c.drawRect(skia.Rect(min(top[0], top2[0]) - 5, mid, max(top[0], top2[0]) + 5, bot[1] + sag + 5), fp(P._hexc(P._fog(PL_RED, bz, sky)))); c.restore()
            else: c.drawPath(bn, fp(P._hexc(P._fog(FLAG_RED, bz, sky))))
            c.drawPath(bn, ink(max(.6, LW * .4 * cam.f / bz / 400)))


def _column_persp(c, cam, sky, t, Z0, Z1, W, n, seed, speed=1.3, lane=0.0, lane_z=0.0):
    """The column marching down the avenue, away from the camera, rows of 6-8 abreast, flags and banners above it."""
    rnd = random.Random(seed); ppl = []
    ZN = min(Z1, 60.0); span = Z1 - ZN
    for i in range(n):  # far part of the column: walks away and wraps (invisible at 60-300 m)
        ppl.append((rnd.uniform(0, span), rnd.uniform(-W, W), rnd.random()))
    out = [(ZN + ((z + speed * t) % span), X, r) for z, X, r in ppl]
    rn2 = random.Random(seed + 7)
    for i in range(int(n * .55)):  # near part (Z0..60 m): dense rows that keep their place and step (no pop-in near the camera)
        Z = Z0 + (ZN - Z0) * rn2.random() ** 1.3; X = rn2.uniform(-W, W); r = rn2.random()
        out.append((Z + .4 * math.sin(t * .6 + r * 9), X, r))
    out.sort(key=lambda q: -q[0])
    for Z, X, r in out:
        if lane and abs(X) < lane and Z < lane_z: continue  # the float's lane stays free; people walk beside it
        fx, fy = cam.P(X, 0, Z); k = cam.f / Z / 680 * 1.7 * (0.9 + r * .16)
        if k < .012: continue
        col = P._hexc(P._fog(MARCH_COLS[int(r * 997) % len(MARCH_COLS)], Z, sky)); hc = P._hexc(P._fog('#4A3A2A' if r > .3 else '#8A6A4A', Z, sky))  # seen from behind: hair
        hh = 680 * k; sw = math.sin(t * 5.4 + r * 40); lw_ = max(.5, LW * .7 * k); pc = P._hexc(P._fog('#3E3C38', Z, sky))
        for sx in (-1, 1):  # legs: the stepping one lifts its heel
            lift = max(0.0, sw * sx) * 22 * k
            c.drawLine(fx + sx * 16 * k, fy - hh * .46, fx + sx * 16 * k, fy - lift, ink(max(1, 34 * k) + lw_ * 2, INK)); c.drawLine(fx + sx * 16 * k, fy - hh * .46, fx + sx * 16 * k, fy - lift, ink(max(1, 34 * k), pc))
        sw_ = rnd.uniform(.9, 1.1) if False else (0.92 + (r * 7 % 1) * .2); bw = 52 * k * sw_; top_ = fy - hh * .82
        b = skia.Path(); b.moveTo(fx - bw * .6, top_); b.quadTo(fx - bw * 1.05, top_ + 6 * k, fx - bw, top_ + 60 * k); b.lineTo(fx - bw * .86, fy - hh * (.36 if .4 < r < .55 else .42))
        b.lineTo(fx + bw * .86, fy - hh * (.36 if .4 < r < .55 else .42)); b.lineTo(fx + bw, top_ + 60 * k); b.quadTo(fx + bw * 1.05, top_ + 6 * k, fx + bw * .6, top_); b.close()
        c.drawPath(b, fp(col)); c.drawPath(b, ink(lw_))
        for sx in (-1, 1):  # arms swinging a little (from behind)
            ay = top_ + 70 * k; c.drawLine(fx + sx * bw * .92, top_ + 20 * k, fx + sx * bw * 1.02, ay + hh * .2, ink(max(1, 24 * k), shade(col, .88)))
        c.drawCircle(fx, fy - hh * .9, 40 * k, fp(hc)); c.drawCircle(fx, fy - hh * .9, 40 * k, ink(lw_ * .8))
        if .8 < r: c.drawOval(skia.Rect(fx - 44 * k, fy - hh * .97, fx + 44 * k, fy - hh * .9), fp(P._hexc(P._fog('#3E3C36', Z, sky))))  # flat cap
        if r < .12:
            tx, ty = fx + 20 * k, fy - hh * 1.5; c.drawLine(fx + 20 * k, fy - hh * .7, tx, ty, ink(max(1, 8 * k), '#8A7050'))
            c.drawRect(skia.Rect(tx, ty, tx + 140 * k, ty + 90 * k), fp(P._hexc(P._fog(FLAG_RED if r < .06 else PL_RED, Z, sky))))


def set_warsaw_parade(c, o):
    v = o.get('view', 'persp')
    if v == 'near': return _view_across(c, o)
    if v == 'tribune': return _view_across(c, o, tribune=True)
    if v == 'side': return _view_side(c, o)
    return _view_persp(c, o)


SETS.update(warsaw_parade=LK._with_extras('warsaw_parade', set_warsaw_parade))
LK.FLOORS.update(warsaw_parade=1000)
P.PERSP.update(warsaw_parade=lambda sp: (float(sp.get('horizon', HORIZON)), 1.6))
