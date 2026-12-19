"""Behind the Curtain ep. 4 (2. 12. 2026): Barbed Wire Sunday, Berlin 1961 - after the user's Flow references (zip ze_ref:
park path / gate / rain / bench, border street with wire on X-trestles, chalk squares, crossing booth with queue, first block
wall, thermos, radio, parcel, handbag) and the episode fact sheet (claude/berlin-1961-brief.md).
User 2. 12.: NOT the grey Gemini look - summer sun, faded but warm colours (pastel pre-war houses, green lawns, ochre gravel),
never sterile (sparrows, sun flecks, leaves, chalk, litter). The one strong warm colour is the red thermos.

Set "park61" (perspective: horizon 520, camera 1.6 m - give characters / ground props only feet y, no "s"):
  view  path  - down the gravel path between linden rows, green benches on the right, lamps, pastel houses far away
        bench - across the path at THE bench (seat 0.45 m, the worn green spot on the left end): sit characters on it
                with "sit": seat px from bench_seat in the info, "chair": false. Bench centre x 960 (o: bench_x), feet y ~ 1000
        gate  - from inside the park through the open iron gate to the cobbled street with tram rails and tenements
  o: time (day | dusk), season (summer | autumn), weather (rain), seed, worn (True), sparrows (True), empty (True = no tram
     comes: the rails stay empty - it is only a flag for the story)
Set "border61" (same camera):
  view  persp - down a side street to the sector line: rolls of new barbed wire on wooden X-trestles across the setts,
                fresh concrete posts, the empty strip, the same street going on beyond it (the East side)
        near  - side-on along the wire from the West pavement: trestles across the frame at ~6 m, the empty cobbled strip,
                the far pavement and the facades on the East side (characters there: y ~ 640-700)
  o: time, chalk (hopscotch on the near pavement up to the wire), booth (crossing point: guard booth + barrier instead of
     the wire in the middle of the street, queue space on the near pavement), wall (0..1: the first block wall, 1 = finished
     row of blocks with wire on angled posts on top, 0.5 = half built, block stacks and mortar tubs), wire_front (near: draw
     the wire over the characters - True when the family stands behind it), seed
"""
import math
import random
import skia
from .kit import *
from . import multiplane as MP_
from . import look as LK
from . import curtain_sets as CS
from . import persp as P
from . import weather as WX
from .sets import SETS
from .props import ICONS
from . import curtain_warsaw as CW

HORIZON = 520.0
PREWAR = ['#E2B04A', '#9CC8A8', '#8EB4D0', '#EAD7A8', '#E8A866', '#C8CC6A', '#D9A4B8', '#7FB8B0', '#D8C49A', '#B8C8DC']
GRAVEL, GRAVEL_W = '#D9C08E', '#A89670'
GRASS, GRASS_DK = '#8EB05A', '#6A8E44'
BENCH_G, WORN = '#4E8A5E', '#B48A5A'
PAVE = '#CDB894'


def _cam(o, vx=960.0): return P.Cam(float(o.get('horizon', HORIZON)), float(o.get('vx', vx)), 700.0, 1.6)


def _sky(c, o, y1):
    time = CS._t(o)
    if time == 'day' or o.get('weather') == 'rain': MP_.sky_hit(c)  # 3. 12. (P5): far plane (other times: CS._sky hits)
    if o.get('weather') == 'rain':
        c.drawRect(skia.Rect(-900, -600, W + 900, y1), sp(linear(0, -200, 0, y1, [hx('#8C99A6'), hx('#CBCBC0')])))
        for (x, y, w) in ((200, 120, 700), (900, 60, 900), (1600, 160, 600)): c.drawOval(skia.Rect(x - w / 2, y - 50, x + w / 2, y + 50), fp('#7E8A96', 90, blur=30))
        return
    if time != 'day': return CS._sky(c, time, y1)
    c.drawRect(skia.Rect(-900, -600, W + 900, y1), sp(linear(0, -200, 0, y1, [hx('#79A9D2'), hx('#E4ECE4')])))
    for (x, y, w) in ((300, 110, 420), (1000, 60, 560), (1620, 150, 380)):
        c.drawOval(skia.Rect(x - w / 2, y - 28, x + w / 2, y + 28), fp('#F6F4EC', 170, blur=16)); c.drawOval(skia.Rect(x - w / 3, y - 50, x + w / 4, y + 4), fp('#FBFAF4', 150, blur=14))


def _linden(c, cam, X, Z, sky, rnd, season='summer', h=6.4, r_m=3.1):
    """Linden at real size: dark trunk, a big leafy crown, sun on the top-left clumps (autumn: olive-yellow, thinner)."""
    aut = season == 'autumn'
    hc = h - r_m * .78  # crown centre: the leafy crown starts ~2 m above the ground, like a real park linden
    b0, b1 = cam.P(X, 0, Z), cam.P(X, hc, Z); w = max(1.5, .4 * cam.f / Z)
    c.drawLine(*b0, *b1, ink(w + 2, INK)); c.drawLine(*b0, *b1, ink(w, P._hexc(P._fog('#5E4A38', Z, sky))))
    for sx in (-1, 1):  # two main limbs into the crown
        a2 = cam.P(X + sx * r_m * .35, hc + r_m * .3, Z); c.drawLine(*b1, *a2, ink(w * .55 + 2, INK)); c.drawLine(*b1, *a2, ink(w * .55, P._hexc(P._fog('#5E4A38', Z, sky))))
    cx, cy = cam.P(X, hc, Z); r = r_m * cam.f / Z; lw_ = max(.6, LW * .6 * min(1, 12 / Z))
    crown = None; blobs = []
    for k in range(18 if not aut else 13):
        a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(0, .72); rr = r * rnd.uniform(.26, .4)
        bx, by = cx + r * d * math.cos(a), cy + r * .8 * d * math.sin(a); blobs.append((bx, by, rr)); q = skia.Path(); q.addCircle(bx, by, rr)
        crown = q if crown is None else skia.Op(crown, q, skia.PathOp.kUnion_PathOp)
    base, dk, lt = (('#C8B04A', '#9A8A3A', '#E8CC62') if aut else ('#6E9A48', '#4E7636', '#A2C462'))
    c.drawPath(crown, fp(P._hexc(P._fog(base, Z, sky)))); c.save(); c.clipPath(crown, doAntiAlias=True)
    for (bx, by, rr) in blobs: c.drawCircle(bx + rr * .35, by + rr * .4, rr * .8, fp(P._hexc(P._fog(dk, Z, sky)), 150))
    for (bx, by, rr) in blobs[:10]: c.drawCircle(bx - rr * .32, by - rr * .4, rr * .34, fp(P._hexc(P._fog(lt, Z, sky)), 80, blur=max(1, rr * .12)))
    if r > 40:  # leaf texture: small clusters of darker and lighter leaves (only where the crown is big enough to see them)
        for _ in range(int(min(140, r * .5))):
            a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(0, .95); lx, ly = cx + r * d * math.cos(a), cy + r * .8 * d * math.sin(a); lr = max(1.5, r * .035)
            up = ly < cy - r * .1 and lx < cx + r * .2
            c.drawOval(skia.Rect(lx - lr, ly - lr * .6, lx + lr, ly + lr * .6), fp(P._hexc(P._fog(lt if up else dk, Z, sky)), 95))
    c.restore(); c.drawPath(crown, ink(lw_))
    return (cx, cy, r)


def _lawn(c, cam, x0, x1, z0, z1, sky, season, rnd, wet=False):
    col = '#9AA85A' if season == 'autumn' else GRASS
    c.drawPath(cam.quad([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]), fp(col))
    for _ in range(260):  # tufts and darker patches, bigger near the camera
        Z = z0 + (z1 - z0) * rnd.random() ** 2.2; X = rnd.uniform(x0, x1); fx, fy = cam.P(X, 0, Z); s_ = 26 / Z
        if s_ < .6: continue
        c.drawOval(skia.Rect(fx - 9 * s_, fy - 2 * s_, fx + 9 * s_, fy + 2 * s_), fp(GRASS_DK if season != 'autumn' else '#7E8A48', 110))
        if Z < 7: c.drawLine(fx, fy, fx + rnd.uniform(-3, 3) * s_, fy - 6 * s_, ink(max(.8, s_ * .5), '#5A7E3A', 160))
    if season != 'autumn':  # 2. 12. (user: the lawn a bit more alive): dandelions here and there - yellow heads, a few white clocks
        for _ in range(120):
            Z = z0 + (min(z1, 30) - z0) * rnd.random() ** 1.7; X = rnd.uniform(x0, x1); fx, fy = cam.P(X, 0, Z); s_ = 22 / Z
            if s_ < .5: continue
            hy_ = fy - 7 * s_; c.drawLine(fx, fy, fx, hy_, ink(max(.6, s_ * .5), '#5A7E3A'))
            if rnd.random() < .82: c.drawCircle(fx, hy_, max(1.2, 3.2 * s_), fp('#F2C832')); c.drawCircle(fx, hy_, max(1.2, 3.2 * s_), ink(max(.4, s_ * .35), '#B8901E'))
            else: c.drawCircle(fx, hy_, max(1.4, 4.2 * s_), fp('#F6F4EC', 220)); c.drawCircle(fx, hy_, max(1.4, 4.2 * s_), ink(max(.4, s_ * .3), '#C8C4B8'))
    if season == 'autumn':  # fallen leaves
        for _ in range(220):
            Z = z0 + (z1 - z0) * rnd.random() ** 1.8; X = rnd.uniform(x0, x1); fx, fy = cam.P(X, 0, Z); s_ = 14 / Z
            if s_ < .5: continue
            c.drawOval(skia.Rect(fx - 4 * s_, fy - 1.6 * s_, fx + 4 * s_, fy + 1.6 * s_), fp(rnd.choice(('#E2B23A', '#D8962E', '#C8C04A', '#B8782A')), 220))


def _gravel_path(c, cam, X0, X1, z0, z1, sky, rnd, season='summer', wet=False):
    col = GRAVEL_W if wet else GRAVEL
    c.drawPath(cam.quad([(X0, .002, z0), (X1, .002, z0), (X1, .002, z1), (X0, .002, z1)]), fp(col))
    for X in (X0, X1):  # edge: a thin darker strip where the lawn starts
        c.drawPath(cam.quad([(X - .06, .003, z0), (X + .06, .003, z0), (X + .06, .003, z1), (X - .06, .003, z1)]), fp(shade(col, .8), 200))
    for _ in range(700):  # pebbles near the camera
        Z = z0 + (min(z1, 12) - z0) * rnd.random() ** 1.6; X = rnd.uniform(X0, X1); fx, fy = cam.P(X, 0, Z); s_ = 10 / Z
        if s_ < .5: continue
        c.drawCircle(fx, fy, max(.6, 1.4 * s_), fp(rnd.choice(('#BCA478', '#E8D6AE', '#A8906A', '#F0E2C0')), 200))
    if wet:  # puddles with a sky reflection
        for (X, Z, w) in ((-.6, 3.2, 1.1), (.9, 6.0, .8), (-.3, 11.0, 1.3), (.5, 19.0, 1.0)):
            q = skia.Path(); a, b = cam.P(X - w / 2, 0, Z - .25), cam.P(X + w / 2, 0, Z + .25); q.addOval(skia.Rect(a[0], b[1], b[0], a[1]))
            c.drawPath(q, fp('#A8B4C0', 200)); c.drawPath(q, ink(max(.6, 6 / Z), '#7E8A92', 160))
    if season == 'autumn':
        for _ in range(160):
            Z = z0 + (z1 - z0) * rnd.random() ** 2; X = rnd.uniform(X0, X1); fx, fy = cam.P(X, 0, Z); s_ = 14 / Z
            if s_ < .5: continue
            c.drawOval(skia.Rect(fx - 4 * s_, fy - 1.5 * s_, fx + 4 * s_, fy + 1.5 * s_), fp(rnd.choice(('#E2B23A', '#D8962E', '#C8A04A')), 230))


def bench_persp(c, cam, X, Z, sky, along=True, worn=True, wet=False, L=1.8):
    """Green-slatted park bench with cast-iron ends. along=True: its length runs along the path (seen from the path end),
    False: it faces the camera (length along X). Seat 0.45 m, back up to 0.85 m. The green paint is worn to bare wood
    on the left end of the seat (the mother's spot)."""
    g = BENCH_G if not wet else shade(BENCH_G, .82); iron = '#2E2E2A'; lw_ = max(.8, LW * .7 * min(1, 4 / Z))
    sg_ = 1 if X > 0 else -1  # 2. 12. (user, 7:45: the benches had their backs to the path): along the path the seat faces the path, the back is on the lawn side
    def Pt(u, y, d):  # u along the bench length, d depth (0 front edge .. .42 back)
        return (X + u, y, Z + d) if not along else (X + sg_ * d, y, Z + u)
    def Q(pts): return cam.quad([Pt(*p) for p in pts])
    sh = Q([(-L / 2 - .1, .001, -.15), (L / 2 + .1, .001, -.15), (L / 2 + .1, .001, .6), (-L / 2 - .1, .001, .6)]); c.drawPath(sh, fp((0, 0, 0), 60, blur=6))
    for u in (-L / 2 + .12, L / 2 - .12):  # cast-iron ends: front leg, back leg, arm
        for (a, b) in (((u, 0, .02), (u, .45, .04)), ((u, 0, .42), (u, .85, .46)), ((u, .45, .02), (u, .62, .1)), ((u, .62, .1), (u, .62, .4))):
            p0, p1 = cam.P(*Pt(*a)), cam.P(*Pt(*b)); w = max(1.2, .06 * cam.f / Z)
            c.drawLine(*p0, *p1, ink(w + 2, INK)); c.drawLine(*p0, *p1, ink(w, iron))
    for k, d in enumerate((.04, .14, .24, .34)):  # seat slats
        q = Q([(-L / 2, .45, d), (L / 2, .45, d), (L / 2, .45, d + .085), (-L / 2, .45, d + .085)]); c.drawPath(q, fp(shade(g, 1.0 + .04 * (k % 2)))); c.drawPath(q, ink(lw_ * .7))
        fr = Q([(-L / 2, .45, d), (L / 2, .45, d), (L / 2, .42, d), (-L / 2, .42, d)]); c.drawPath(fr, fp(shade(g, .7)))
    if worn:  # the worn spot: bare wood showing through on the left end
        for d in (.04, .14, .24):
            q = Q([(-L / 2 + .14, .452, d + .01), (-L / 2 + .55, .452, d + .01), (-L / 2 + .5, .452, d + .075), (-L / 2 + .18, .452, d + .075)]); c.drawPath(q, fp(WORN, 235))
    for k, y in enumerate((.58, .7, .8)):  # back slats
        q = Q([(-L / 2, y, .44), (L / 2, y, .44), (L / 2, y + .08, .46), (-L / 2, y + .08, .46)]); c.drawPath(q, fp(shade(g, .92 + .05 * k))); c.drawPath(q, ink(lw_ * .7))


def _sparrows(cam, spots, sky, pigeon=False):
    """A few sparrows hopping and pecking on the ground (life in an empty shot). pigeon=True (2. 12., Marta feeds the
    pigeons): the same birds in town-pigeon colours - blue-grey body, darker head, a green-violet sheen on the neck."""
    body, head, wing, tail = (('#9AA2AE', '#6E7684', '#B8BEC6', '#4E5460') if pigeon else ('#8A6A4A', '#7A5A3E', '#C8B090', '#5A4430'))
    def draw(c, t):
        for i, (X, Z) in enumerate(spots):
            ph = (t * .7 + i * .37) % 3.0; hop = max(0.0, math.sin(min(1, ph) * math.pi)) * .08 if ph < 1 else 0.0
            dx = .25 * math.floor((t * .7 + i * .37) / 3.0) % 2 * (1 if i % 2 else -1)
            fx, fy = cam.P(X + dx, hop, Z); k = 1.0 / Z * 9; peck = (ph > 1.6 and (ph * 4) % 1 < .5)
            if k < .4: continue
            c.save(); c.translate(fx, fy); c.scale(k * (1 if i % 2 else -1), k)
            c.drawOval(skia.Rect(-6, -9, 7, -1), fp(body)); c.drawOval(skia.Rect(-6, -9, 7, -1), ink(1.1))
            hy = -8 if not peck else -4; c.drawCircle(7, hy, 3.6, fp(head)); c.drawCircle(7, hy, 3.6, ink(1)); c.drawLine(10, hy, 13, hy + 1, ink(1.2, '#3A2A1A'))
            if pigeon: c.drawOval(skia.Rect(3.5, hy + 1.5, 8.5, hy + 5.5), fp('#6E9A7E', 200))  # neck sheen
            c.drawLine(-6, -5, -11, -8, ink(1.6, tail)); c.drawOval(skia.Rect(-3, -8, 4, -4), fp(wing))
            c.restore()
    return draw


def _sun_flecks(cam, area, n=60, seed=3):
    """Sunlight through the leaves: soft warm flecks on the ground, breathing slowly in the wind."""
    r = random.Random(seed); fl = [(r.uniform(area[0], area[1]), area[2] + (area[3] - area[2]) * r.random() ** 1.6, r.uniform(.15, .45), r.random() * 6) for _ in range(n)]
    def draw(c, t):
        for (X, Z, s, ph) in fl:
            a = int(70 + 50 * math.sin(t * .9 + ph)); fx, fy = cam.P(X + .04 * math.sin(t * .6 + ph), .004, Z); w = s * cam.f / Z
            c.drawOval(skia.Rect(fx - w, fy - w * .22, fx + w, fy + w * .22), fp('#FFF2C0', max(0, a), blur=max(1, w * .15)))
    return draw


def _shade_pools(c, cam, trees):
    for (X, Z) in trees:  # tree shadows on the ground (summer sun from the left)
        a, b = cam.P(X - .5, 0, Z - 1.6), cam.P(X + 3.2, 0, Z + 1.6); c.drawOval(skia.Rect(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), fp('#3E5A2E', 45, blur=10))


def _sun_shafts(c, n=4, seed=2, a=40):
    """Soft warm light shafts falling from the top left through the leaves (summer morning)."""
    r = random.Random(seed)
    for k in range(n):
        x0 = r.uniform(-200, 900); w0 = r.uniform(40, 110); dx = 700; p = skia.Path()
        p.moveTo(x0, -40); p.lineTo(x0 + w0, -40); p.lineTo(x0 + w0 * 3 + dx, H + 40); p.lineTo(x0 + dx, H + 40); p.close()
        c.drawPath(p, fp('#FFF0C0', a, blur=30))


def _falling_leaves(seed=5, n=26):
    r = random.Random(seed); L = [(r.uniform(-200, W + 200), r.random(), r.uniform(.6, 1.4), r.random() * 6, r.choice(('#E2B23A', '#D8962E', '#C8C04A'))) for _ in range(n)]
    def draw(c, t):
        for (x, v, k, ph, col) in L:
            y = (v * (H + 200) + t * 60 * k) % (H + 200) - 100; xx = x + 40 * math.sin(t * 1.1 + ph) * k
            c.save(); c.translate(xx, y); c.rotate(40 * math.sin(t * 2 + ph)); c.drawOval(skia.Rect(-9 * k, -4 * k, 9 * k, 4 * k), fp(col, 235)); c.restore()
    return draw


def _rain_layers(c, t):
    WX.rain(c, t, -200, -100, W + 200, H, .6, 70, 1100, .16, 1.4, 30)
    WX.rain(c, t * 1.3 + 7, -200, -100, W + 200, H, .5, 110, 1400, .18, 2.2, 44)
    WX.rain(c, t * 1.6 + 3, -200, -100, W + 200, H, .25, 150, 1800, .2, 3.2, 70)


def _bush(c, cam, X, Z, sky, rnd, season='summer', h=1.3, w=2.2, flowers=None):
    """Rounded shrub / hedge clump at real size; flowers = a colour for blossom dots (summer)."""
    cx, cy = cam.P(X, h * .55, Z); r = w * .5 * cam.f / Z; lw_ = max(.6, LW * .6 * min(1, 10 / Z))
    shp = None; bl = []
    for k in range(7):
        bx = cx + rnd.uniform(-.75, .75) * r; by = cy + rnd.uniform(-.35, .3) * r; rr = r * rnd.uniform(.38, .55); bl.append((bx, by, rr))
        q = skia.Path(); q.addCircle(bx, by, rr); shp = q if shp is None else skia.Op(shp, q, skia.PathOp.kUnion_PathOp)
    gy = cam.P(X, 0, Z)[1]; cut = skia.Path(); cut.addRect(skia.Rect(cx - 3 * r, gy, cx + 3 * r, gy + 4 * r)); shp = skia.Op(shp, cut, skia.PathOp.kDifference_PathOp)
    base, dk, lt = (('#A89A48', '#857838', '#C8B85A') if season == 'autumn' else ('#5E8E44', '#46703A', '#86AE58'))
    c.drawPath(shp, fp(P._hexc(P._fog(base, Z, sky)))); c.save(); c.clipPath(shp, doAntiAlias=True)
    for (bx, by, rr) in bl: c.drawCircle(bx + rr * .3, by + rr * .45, rr * .75, fp(P._hexc(P._fog(dk, Z, sky)), 150)); c.drawCircle(bx - rr * .3, by - rr * .4, rr * .4, fp(P._hexc(P._fog(lt, Z, sky)), 170))
    if flowers and season != 'autumn':
        for _ in range(22): c.drawCircle(cx + rnd.uniform(-1, 1) * r * .9, cy + rnd.uniform(-.7, .4) * r, max(1.2, .07 * cam.f / Z), fp(P._hexc(P._fog(flowers, Z, sky))))
    c.restore(); c.drawPath(shp, ink(lw_))


def _flowerbed(c, cam, X, Z, w, d, sky, rnd, cols=('#D8505A', '#F2D24A', '#F4F0E6', '#C87AB8')):
    q = cam.quad([(X - w / 2, .01, Z), (X + w / 2, .01, Z), (X + w / 2, .01, Z + d), (X - w / 2, .01, Z + d)]); c.drawPath(q, fp('#7A5A3E'))
    for _ in range(int(140 * w * d / 4)):
        X_ = X + rnd.uniform(-w / 2, w / 2) * .95; Z_ = Z + rnd.uniform(0, d); fx, fy = cam.P(X_, .25, Z_); r = max(1, .06 * cam.f / Z_)
        g0 = cam.P(X_, 0, Z_); c.drawLine(*g0, fx, fy, ink(max(.6, r * .4), '#4E7A3A')); c.drawCircle(fx, fy, r, fp(rnd.choice(cols)))


# ---------------------------------------------------------------- park61
def _towers_far(c, cam, Z, xs, time, rnd, lights, sky):
    """2. 12. (user: far in the background high-rise blocks - one side was pretty, the other empty): a few new slab and
    point blocks of the late 1950s (West Berlin, Hansaviertel 1957) far behind the old houses, pale and hazy."""
    for (x, w, h, col) in xs: P.facade_front(c, cam, Z, x, x + w, h, col, time, rnd, lights, sky, 0.0)


def _houses_far(c, cam, Z, x0, x1, time, rnd, lights, sky, cols=PREWAR):
    x = x0
    while x < x1:
        w = rnd.uniform(14, 22); P.facade_front(c, cam, Z, x, x + w, rnd.choice((17.0, 18.4, 20.0)), rnd.choice(cols), time, rnd, lights, sky, 0.0); x += w


def _park_path(c, o):
    time = CS._t(o); cam = _cam(o); rnd = random.Random(int(o.get('seed', 61))); lights, bulbs = [], []
    rain = o.get('weather') == 'rain'; season = o.get('season', 'autumn' if rain else 'summer')
    sky = CS.SKY[time][1] if not rain else '#C2C4BC'; _sky(c, o, cam.h + 40)
    if rain:  # 2. 12. (user: in the rain the end of the path looked empty - the outlines of houses behind make it fuller): nearer, so the haze keeps them
        _towers_far(c, cam, 170, [(-110, 20, 46.0, '#9A9E9A'), (-62, 14, 54.0, '#A4A49C'), (48, 22, 42.0, '#989C9A'), (92, 14, 50.0, '#A29E94')], time, rnd, lights, '#B8BAB2')
        _houses_far(c, cam, 95, -120, 120, time, rnd, lights, '#B8BAB2', ['#A89C88', '#949A94', '#A49684', '#9C988C'])
    else: _towers_far(c, cam, 320, [(-200, 30, 52.0, '#D8D4C8'), (-120, 20, 64.0, '#E2DCCC'), (90, 34, 46.0, '#D2D8D4'), (170, 20, 60.0, '#E0D8C4')], time, rnd, lights, sky)
    if not rain: _houses_far(c, cam, 150, -200, 200, time, rnd, lights, sky)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    for X in (-60, -40, -22, -9, 9, 22, 40, 60):  # far trees in front of the houses
        _linden(c, cam, X + rnd.uniform(-3, 3), 110 + rnd.uniform(-10, 10), sky, rnd, season, 9.5, 4.6)
    _lawn(c, cam, -40, 40, 1.0, 140, sky, season, rnd)
    back = []  # second tree rows and shrubs on the lawns, far first
    for Z in (90, 70, 52, 38, 26, 17, 10):
        for sgn in (-1, 1):
            back.append(('t', sgn * rnd.uniform(9, 13), Z + rnd.uniform(-3, 3)))
            back.append(('b', sgn * rnd.uniform(6.2, 7.6), Z + rnd.uniform(-2, 2)))
    for (k, X, Z) in sorted(back, key=lambda a: -a[2]):
        if k == 't': _linden(c, cam, X, Z, sky, rnd, season, 8.0, 3.6)
        else: _bush(c, cam, X, Z, sky, rnd, season, 1.4, 2.6, rnd.choice((None, '#F2F0E8', '#E8A0B8', None)))
    if season != 'autumn': _flowerbed(c, cam, -5.2, 8.5, 2.4, 3.0, sky, rnd)
    PW = 2.1; _gravel_path(c, cam, -PW, PW, .8, 140, sky, rnd, season, rain)
    trees = [(sgn * 3.4, Z) for Z in (5.5, 13, 21, 29, 37, 46, 56, 68, 82, 100) for sgn in (-1, 1)]
    if not rain and time == 'day': _shade_pools(c, cam, trees[:10])
    for Z in (40, 26, 15.5, 7.2): bench_persp(c, cam, PW + .55, Z, sky, along=True, worn=False, wet=rain)
    for Z in (30,): bench_persp(c, cam, -PW - .55 - .42, Z, sky, along=True, worn=False, wet=rain)
    for Z in (48, 24): P._lamp(c, cam, PW + .5, Z, time, lights, bulbs)
    for (X, Z) in sorted(trees, key=lambda a: -a[1]): _linden(c, cam, X, Z, sky, rnd, season)
    anim = []
    if not rain and time == 'day': anim.append(_sun_flecks(cam, (-PW, PW, 2.0, 30.0)))
    if o.get('sparrows', not rain): anim.append(_sparrows(cam, [(-.5, 4.2), (-.2, 4.6), (.7, 6.5)], sky))
    if season == 'autumn': anim.append(_falling_leaves())
    if rain: anim.append(_rain_layers)
    c.drawRect(skia.Rect(-900, cam.h - 80, W + 900, cam.h + 20), fp(sky, 40, blur=24))
    if not rain and time == 'day' and season != 'autumn': _sun_shafts(c)
    return dict(floor=1000, ambient=CS.AMB[time] if not rain else '#C8CCD2', lights=lights, bulbs=bulbs, outdoor=True, horizon=cam.h, cam_h=cam.ch, anim=anim)


def _park_bench(c, o):
    """Across the path at the bench: path in front (feet y ~ 1000 = 2.3 m), the bench on the far edge of the path."""
    time = CS._t(o); cam = _cam(o); rnd = random.Random(int(o.get('seed', 62))); lights, bulbs = [], []
    rain = o.get('weather') == 'rain'; season = o.get('season', 'autumn' if rain else 'summer')
    sky = CS.SKY[time][1] if not rain else '#C2C4BC'; _sky(c, o, cam.h + 40)
    _towers_far(c, cam, 210, [(-150, 26, 46.0, '#D8D4C8'), (-92, 18, 58.0, '#E2DCCC'), (60, 30, 40.0, '#D2D8D4'), (118, 18, 54.0, '#E0D8C4')], time, rnd, lights, sky)
    _houses_far(c, cam, 90, -150, 150, time, rnd, lights, sky)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    for X in (-46, -30, -12, 8, 26, 44): _linden(c, cam, X + rnd.uniform(-2, 2), 60 + rnd.uniform(-8, 8), sky, rnd, season, 9.0, 4.4)
    ZB = float(o.get('bench_z', 2.6)); bx = (float(o.get('bench_x', 960)) - cam.vx) * ZB / cam.f
    _lawn(c, cam, -60, 60, ZB + .5, 60, sky, season, rnd)
    for (X, Z) in ((-14, 30), (12, 26), (-6, 18), (20, 40)): _linden(c, cam, X, Z, sky, rnd, season, 8.0, 3.6)
    for X in (-9, -5.5, 5, 8.5): _bush(c, cam, X, ZB + 5.5 + rnd.uniform(-.5, .8), sky, rnd, season, 1.3, 2.6, rnd.choice((None, '#E8A0B8', '#F2F0E8')))
    _gravel_path(c, cam, -60, 60, .8, ZB + .6, sky, rnd, season, rain)
    if not rain and time == 'day': _shade_pools(c, cam, [(bx - 3.2, ZB + 2.2)])
    for X in (bx - 3.4, bx + 3.8):
        _linden(c, cam, X, ZB + 2.2, sky, rnd, season, 7.2, 3.0)
    P._lamp(c, cam, bx + 5.5, ZB + 7.0, time, lights, bulbs)
    bench_persp(c, cam, bx, ZB, sky, along=False, worn=o.get('worn', True), wet=rain)
    seat_y = cam.P(bx, .45, ZB + .2)[1]; feet_y = cam.P(bx, 0, ZB - .25)[1]
    anim = []
    if not rain and time == 'day': anim.append(_sun_flecks(cam, (bx - 4, bx + 4, 1.2, ZB + .5), 30, 7))
    if o.get('sparrows', not rain): anim.append(_sparrows(cam, [tuple(b) for b in o.get('birds', ())] or [(bx + 1.6, 1.9), (bx + 1.9, 2.1)], sky, o.get('pigeons', False)))  # birds: [[X, Z], ...] metres (2. 12.: where Marta feeds them)
    if season == 'autumn': anim.append(_falling_leaves(8, 18))
    if rain: anim.append(_rain_layers)
    return dict(floor=int(feet_y), ambient=CS.AMB[time] if not rain else '#C8CCD2', lights=lights, bulbs=bulbs, outdoor=True, horizon=cam.h, cam_h=cam.ch, anim=anim,
                seat=int(seat_y), bench_seat=int(feet_y - seat_y), bench_feet=int(feet_y))


def _iron_fence(c, cam, x0, x1, Z, sky, h=1.5, gap=None, gate_open=.0):
    """Wrought-iron railing along X at depth Z with spear tips; gap = (xa, xb) for the gateway, gate wings swung open inward."""
    col = '#2E302C'; lw_ = max(1, .035 * cam.f / Z)
    def rail(xa, xb):
        for y in (.15, h - .15):
            a, b = cam.P(xa, y, Z), cam.P(xb, y, Z); c.drawLine(*a, *b, ink(lw_ * 1.6 + 2, INK)); c.drawLine(*a, *b, ink(lw_ * 1.6, col))
        X = xa
        while X <= xb + 1e-6:
            a, b = cam.P(X, 0, Z), cam.P(X, h, Z); c.drawLine(*a, *b, ink(lw_ + 1.5, INK)); c.drawLine(*a, *b, ink(lw_, col))
            tp = cam.P(X, h + .12, Z); c.drawPath(_spear(b, tp, lw_), fp(col)); X += .14
    if gap: rail(x0, gap[0]); rail(gap[1], x1)
    else: rail(x0, x1)
    if gap:
        for (xa, sgn) in ((gap[0], 1), (gap[1], -1)):  # stone gate posts
            for dx in (-.25, .25):
                pass
            q = cam.quad([(xa - .25 * sgn, 0, Z), (xa + .15 * sgn, 0, Z), (xa + .15 * sgn, h + .5, Z), (xa - .25 * sgn, h + .5, Z)]); c.drawPath(q, fp('#C8B894')); c.drawPath(q, ink(max(1, lw_)))
            cap = cam.quad([(xa - .32 * sgn, h + .5, Z), (xa + .22 * sgn, h + .5, Z), (xa + .22 * sgn, h + .62, Z), (xa - .32 * sgn, h + .62, Z)]); c.drawPath(cap, fp('#B8A884')); c.drawPath(cap, ink(max(1, lw_)))
        gw = (gap[1] - gap[0]) / 2
        for (xa, sgn) in ((gap[0] + .15, 1), (gap[1] - .15, -1)):  # open wings: swung into the park (towards the camera)
            ang = math.radians(52); ex, ez = xa + sgn * gw * math.cos(ang), Z - gw * math.sin(ang)
            for k in range(9):
                u = k / 8; X_, Z_ = xa + (ex - xa) * u, Z + (ez - Z) * u
                a, b = cam.P(X_, .05, Z_), cam.P(X_, h + .1, Z_); c.drawLine(*a, *b, ink(lw_ + 1.5, INK)); c.drawLine(*a, *b, ink(lw_, col))
            for y in (.15, h * .55, h):
                a, b = cam.P(xa, y, Z), cam.P(ex, y, ez); c.drawLine(*a, *b, ink(lw_ * 1.6 + 2, INK)); c.drawLine(*a, *b, ink(lw_ * 1.6, col))


def _spear(b, tp, w):
    p = skia.Path(); p.moveTo(tp[0], tp[1]); p.lineTo(b[0] - w * 1.6, b[1]); p.lineTo(b[0] + w * 1.6, b[1]); p.close(); return p


def _park_gate(c, o):
    time = CS._t(o); cam = _cam(o); rnd = random.Random(int(o.get('seed', 63))); lights, bulbs = [], []
    sky = CS.SKY[time][1]; _sky(c, o, cam.h + 40); season = o.get('season', 'summer')
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    ZF = 30.0  # tenements across the street
    x = -70.0
    while x < 70:
        w = rnd.uniform(13, 20); P.facade_front(c, cam, ZF, x, x + w, rnd.choice((18.4, 20.0, 21.7)), rnd.choice(PREWAR), time, rnd, lights, sky, 0.0); x += w
    c.drawPath(cam.quad([(-90, .01, ZF - 4), (90, .01, ZF - 4), (90, .01, ZF), (-90, .01, ZF)]), fp(PAVE))
    CW._setts(c, cam, -90, 90, 11.0, ZF - 4, sky, seed=5, near=16.0)
    for Zr in (17.0, 19.6):  # tram rails across the street
        for dz in (-.72, .72):
            a, b = cam.P(-90, .003, Zr + dz), cam.P(90, .003, Zr + dz); c.drawLine(*a, *b, ink(max(1.5, 60 / Zr), '#4A4640')); c.drawLine(a[0], a[1] - 1, b[0], b[1] - 1, ink(1, '#C8C4B8'))
    for X in (-24, 6, 34):  # tram wire poles
        a, b = cam.P(X, 0, ZF - 3.6), cam.P(X, 7.5, ZF - 3.6); c.drawLine(*a, *b, ink(4, INK)); c.drawLine(*a, *b, ink(2.4, '#4E4E48'))
    for Y in (6.2, 6.3): a, b = cam.P(-90, Y, 18.3), cam.P(90, Y, 18.3); c.drawLine(*a, *b, ink(1.2, '#2A2A26'))
    c.drawPath(cam.quad([(-90, .01, 9.0), (90, .01, 9.0), (90, .01, 11.0), (-90, .01, 11.0)]), fp(PAVE))  # pavement outside the park
    _lawn(c, cam, -40, 40, 1.0, 8.2, sky, season, rnd)
    _gravel_path(c, cam, -1.8, 1.8, .8, 9.0, sky, rnd, season)
    P._lamp(c, cam, -4.0, 10.2, time, lights, bulbs)
    _iron_fence(c, cam, -30, 30, 8.2, sky, gap=(-1.8, 1.8))
    for X in (-12, -8.5, -5, 4.6, 8, 11.5): _bush(c, cam, X, 7.4, sky, rnd, season, 1.2, 2.8, rnd.choice((None, '#E8A0B8', '#F2F0E8')))
    for (X, Z) in ((-5.5, 6.0), (5.2, 5.0), (-9, 3.4), (8.6, 2.6)): _linden(c, cam, X, Z, sky, rnd, season, 6.8, 3.0)
    anim = []
    if time == 'day': anim.append(_sun_flecks(cam, (-2, 2, 1.5, 8.5), 30, 9))
    if o.get('sparrows', True): anim.append(_sparrows(cam, [(-1.0, 3.0), (1.2, 4.5)], sky))
    if o.get('birds'): anim.append(_sparrows(cam, [tuple(b) for b in o['birds']], sky, o.get('pigeons', True)))  # 2. 12.: pigeons on the empty lawn
    return dict(floor=1000, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, horizon=cam.h, cam_h=cam.ch, anim=anim)


def set_park61(c, o):
    v = o.get('view', 'path')
    if v == 'bench': return _park_bench(c, o)
    if v == 'gate': return _park_gate(c, o)
    return _park_path(c, o)


# ---------------------------------------------------------------- border61
def trestle(c, cam, X, Z, sky, along_x=True, s=1.0):
    """X-shaped wooden trestle (Spanischer Reiter, ~1.3 m): two crossed pairs of rough beams joined by a long rail."""
    wood, dk = '#C8A472', '#8A6A44'; L = 1.2 * s; w = max(2.0, .13 * cam.f / Z)
    def pt(u, y, d): return (X + u, y, Z + d) if along_x else (X + d, y, Z + u)
    for u in (-L / 2, L / 2):
        for (a, b) in (((u, 0, -.55), (u, 1.25, .55)), ((u, 0, .55), (u, 1.25, -.55))):
            p0, p1 = cam.P(*pt(*a)), cam.P(*pt(*b)); c.drawLine(*p0, *p1, ink(w + 2.5, INK)); c.drawLine(*p0, *p1, ink(w, wood)); c.drawLine(p0[0] + w * .2, p0[1], p1[0] + w * .2, p1[1], ink(max(1, w * .25), dk, 160))
    p0, p1 = cam.P(*pt(-L / 2 - .1, .62, 0)), cam.P(*pt(L / 2 + .1, .62, 0)); c.drawLine(*p0, *p1, ink(w + 2.5, INK)); c.drawLine(*p0, *p1, ink(w, wood))


def wire_coil(c, cam, X0, X1, Z, Y, sky, r=.38, along_x=True, t=0.0, a=255):
    """Rolled barbed wire (new, still shiny): a run of loops along X (or Z) at height Y, with barbs."""
    n = int(abs(X1 - X0) / .3) + 2; p = skia.Path(); barbs = []
    for k in range(n * 12 + 1):
        u = k / 12.0; ang = u * 2 * math.pi; X = X0 + (X1 - X0) * k / (n * 12)
        rr = r * (1 + .12 * math.sin(u * 1.7) + .08 * math.sin(u * 4.3))  # hand-unrolled: loops not all the same
        dx, dy, dz = .09 * math.sin(ang), rr * math.cos(ang) - .06 * abs(math.sin(u * .9)), rr * .9 * math.sin(ang)
        q = (X + dx, Y + dy, Z + dz) if along_x else (Z + dz, Y + dy, X + dx); pp = cam.P(*q)
        (p.moveTo if k == 0 else p.lineTo)(*pp)
        if k % 7 == 0: barbs.append(pp)
    lw_ = max(.9, .02 * cam.f / Z)
    c.drawPath(p, ink(lw_ * 1.5 + 1.6, '#1E1E1C', a)); c.drawPath(p, ink(lw_ * .9, '#E4E8EC', a))
    for (x, y) in barbs: c.drawLine(x - lw_ * 3, y - lw_ * 2, x + lw_ * 3, y + lw_ * 2, ink(max(.6, lw_ * .8), '#3A3A38', a))


def _concrete_post(c, cam, X, Z, h=1.9):
    a, b = cam.P(X - .07, 0, Z), cam.P(X + .07, h, Z); q = skia.Path(); q.addRect(skia.Rect(a[0], b[1], b[0], a[1])); c.drawPath(q, fp('#D8D2C4')); c.drawPath(q, ink(max(1, LW * .5 * min(1, 8 / Z))))
    for y in (.5, 1.0, 1.5): p0, p1 = cam.P(X - .07, y, Z), cam.P(X + .07, y, Z); c.drawLine(*p0, *p1, ink(max(.6, 4 / Z), '#2A2A28'))


def _wire_line(c, cam, X0, X1, Z, sky, t=0.0, a=255, gap=None, part=None):
    """The barrier across the street: trestles every ~1.6 m with coils on and between them, a coil on the ground, posts.
    part (2. 12., depth layers): 'posts' (Z + .9), 'ground' (the low coil, Z + .6), 'trestles' (trestles + top coil, Z - .55
    .. Z + .55); None = all, far to near."""
    segs = [(X0, X1)] if not gap else [(X0, gap[0]), (gap[1], X1)]
    if part in (None, 'posts'):
        for (a0, a1) in segs:
            X = a0
            while X < a1: _concrete_post(c, cam, X, Z + .9); X += 4.0
    if part in (None, 'ground'):
        for (a0, a1) in segs: wire_coil(c, cam, a0, a1, Z + .6, .36, sky, .34, t=t, a=a)
    if part in (None, 'trestles'):
        X = X0
        while X < X1:
            if not (gap and gap[0] < X < gap[1]): trestle(c, cam, X, Z, sky)
            X += 2.2
        for (a0, a1) in segs: wire_coil(c, cam, a0, a1, Z - .1, .95, sky, .4, t=t, a=a)


def _barrier_layers(cam, ZW, draw):
    """2. 12. (user: be careful who stands in front of / behind the fence): the barrier as depth layers - (feet y, fn).
    A character whose feet are lower on screen than a layer (nearer the camera) is drawn over it, farther ones under it."""
    def L(part): return lambda c_, t: draw(c_, t, part)
    return [(cam.P(0, 0, ZW + .9)[1], L('posts')), (cam.P(0, 0, ZW + .6)[1], L('ground')), (cam.P(0, 0, ZW - .5)[1], L('trestles'))]


def _hopscotch(c, cam, X, Z0, sky):
    """Children's chalk hopscotch squares on the pavement, running towards the wire."""
    cells = [(0, 0), (0, 1), (-.5, 2), (.5, 2), (0, 3), (-.5, 4), (.5, 4), (0, 5)]; s = .55
    for (dx, k) in cells:
        q = cam.quad([(X + dx - s / 2, .006, Z0 + k * s), (X + dx + s / 2, .006, Z0 + k * s), (X + dx + s / 2, .006, Z0 + (k + 1) * s), (X + dx - s / 2, .006, Z0 + (k + 1) * s)])
        c.drawPath(q, ink(max(1, 30 / (Z0 + k * s)), '#F4F2EC', 220))
    fx, fy = cam.P(X, .006, Z0 + 6.4 * s); c.drawCircle(fx, fy, max(2, 50 / (Z0 + 6.4 * s)), ink(max(1, 24 / Z0), '#F2D24A', 200))  # a yellow chalk circle


def _block_wall(c, cam, X0, X1, Z, sky, prog=1.0, t=0.0):
    """The first wall (from 15 Aug 1961): grey hollow concrete blocks with fresh mortar, wire on angled posts on top (when done)."""
    rows = 6; bh, bw = .3, .5; rnd = random.Random(19)
    for r_ in range(rows):
        y = r_ * bh; X = X0 + (r_ % 2) * bw / 2
        while X < X1:
            u = (X - X0) / max(.1, X1 - X0)
            if r_ / rows > prog + .15 * math.sin(u * 7) - .02 and r_ > 0: X += bw; continue
            q = cam.quad([(X, y, Z), (X + bw - .02, y, Z), (X + bw - .02, y + bh - .02, Z), (X, y + bh - .02, Z)])
            c.drawPath(q, fp(shade(rnd.choice(('#BDB8AE', '#C8C2B6', '#B2AEA4', '#C4BEB0')), 1.0))); c.drawPath(q, ink(max(.6, 6 / Z), '#8A867E'))
            X += bw
    if prog >= .99:
        X = X0
        while X < X1:
            a, b = cam.P(X, rows * bh, Z), cam.P(X - .35, rows * bh + .55, Z + .2); c.drawLine(*a, *b, ink(max(1.2, 9 / Z), '#3A3A36')); X += 2.5
        for k in range(3):
            a, b = cam.P(X0, rows * bh + .2 + k * .15, Z + .07 * k), cam.P(X1, rows * bh + .2 + k * .15, Z + .07 * k); c.drawLine(*a, *b, ink(max(.8, 4 / Z), '#4A4A46'))
    else:
        for (X, k) in ((X0 + (X1 - X0) * .62, 0), (X0 + (X1 - X0) * .3, 1)):  # stacks of blocks and a mortar tub
            for j in range(3): q = cam.quad([(X, j * bh, Z - 1.4), (X + bw, j * bh, Z - 1.4), (X + bw, (j + 1) * bh - .02, Z - 1.4), (X, (j + 1) * bh - .02, Z - 1.4)]); c.drawPath(q, fp('#C4BEB0')); c.drawPath(q, ink(max(.6, 6 / Z), '#8A867E'))
        a, b = cam.P(X0 + (X1 - X0) * .45, 0, Z - 1.0), cam.P(X0 + (X1 - X0) * .45 + .8, .35, Z - 1.0); c.drawRect(skia.Rect(a[0], b[1], b[0], a[1]), fp('#6A6A62')); c.drawRect(skia.Rect(a[0], b[1], b[0], a[1]), ink(1.5))


def _booth(c, cam, X, Z, sky):
    """Small wooden guard booth with a window, and a red-white barrier pole across the road (no signs, no emblems)."""
    w, d, h = 1.3, 1.3, 2.4; lw_ = max(1, LW * .6)
    # 2. 12. (user: fix the physics of the booth): a closed box - the side we can see is the one turned to the camera axis
    # (right side when the booth stands left of the centre), drawn BEFORE the front; door + window on the front, a flat roof
    # slab with an overhang drawn as top + front edge, a little step, the shadow on the setts.
    sx = X + w / 2 if cam.P(X, 0, Z)[0] < cam.vx else X - w / 2
    c.drawPath(cam.quad([(X - w / 2 - .1, .004, Z - .1), (X + w / 2 + .6, .004, Z - .1), (X + w / 2 + .6, .004, Z + d + .3), (X - w / 2 - .1, .004, Z + d + .3)]), fp((0, 0, 0), 55, blur=8))
    sd = cam.quad([(sx, 0, Z), (sx, 0, Z + d), (sx, h, Z + d), (sx, h, Z)]); c.drawPath(sd, fp('#6E7A62')); c.drawPath(sd, ink(lw_))
    sw = cam.quad([(sx, 1.2, Z + .35), (sx, 1.2, Z + .95), (sx, 1.8, Z + .95), (sx, 1.8, Z + .35)]); c.drawPath(sw, fp('#AEC0C4')); c.drawPath(sw, ink(lw_ * .8))
    fr = cam.quad([(X - w / 2, 0, Z), (X + w / 2, 0, Z), (X + w / 2, h, Z), (X - w / 2, h, Z)]); c.drawPath(fr, fp('#8E9A7E')); c.drawPath(fr, ink(lw_))
    for k in range(1, 6): a_, b_ = cam.P(X - w / 2 + k * w / 6, .05, Z - .005), cam.P(X - w / 2 + k * w / 6, h - .05, Z - .005); c.drawLine(*a_, *b_, ink(max(.6, lw_ * .3), '#76826A'))  # planks
    dr = cam.quad([(X - w / 2 + .12, 0, Z - .01), (X - .02, 0, Z - .01), (X - .02, 2.0, Z - .01), (X - w / 2 + .12, 2.0, Z - .01)]); c.drawPath(dr, fp('#7E8A6E')); c.drawPath(dr, ink(lw_ * .8))
    kn = cam.P(X - .1, 1.0, Z - .02); c.drawCircle(*kn, max(1.5, .04 * cam.f / Z), fp('#3A3A36'))
    win = cam.quad([(X + .1, 1.1, Z - .01), (X + w / 2 - .1, 1.1, Z - .01), (X + w / 2 - .1, 1.8, Z - .01), (X + .1, 1.8, Z - .01)]); c.drawPath(win, fp('#C8D8DC')); c.drawPath(win, ink(lw_ * .8))
    st = cam.quad([(X - w / 2 + .05, 0, Z - .25), (X + .05, 0, Z - .25), (X + .05, .15, Z - .25), (X - w / 2 + .05, .15, Z - .25)]); c.drawPath(st, fp('#B8B0A0')); c.drawPath(st, ink(lw_ * .7))
    top = cam.quad([(X - w / 2 - .15, h + .12, Z - .15), (X + w / 2 + .15, h + .12, Z - .15), (X + w / 2 + .15, h + .12, Z + d + .15), (X - w / 2 - .15, h + .12, Z + d + .15)]); c.drawPath(top, fp('#4E5248')); c.drawPath(top, ink(lw_ * .8))
    edge = cam.quad([(X - w / 2 - .15, h, Z - .15), (X + w / 2 + .15, h, Z - .15), (X + w / 2 + .15, h + .12, Z - .15), (X - w / 2 - .15, h + .12, Z - .15)]); c.drawPath(edge, fp('#5A5E52')); c.drawPath(edge, ink(lw_ * .8))
    # barrier pole: striped, horizontal at 1 m across the lane
    x0 = X + w / 2 + .2; x1 = x0 + 4.5; n = 9
    for k in range(n):
        a, b = cam.P(x0 + (x1 - x0) * k / n, 1.0, Z + .3), cam.P(x0 + (x1 - x0) * (k + 1) / n, 1.0, Z + .3)
        c.drawLine(*a, *b, ink(max(2, .1 * cam.f / Z) + 2, INK)); c.drawLine(*a, *b, ink(max(2, .1 * cam.f / Z), '#C8463A' if k % 2 == 0 else '#F2EEE4'))
    a, b = cam.P(x0, 0, Z + .3), cam.P(x0, 1.1, Z + .3); c.drawLine(*a, *b, ink(max(2, .12 * cam.f / Z) + 2, INK)); c.drawLine(*a, *b, ink(max(2, .12 * cam.f / Z), '#4A4A44'))  # pivot post
    cw_ = cam.quad([(x0 - .45, .92, Z + .3), (x0 - .05, .92, Z + .3), (x0 - .05, 1.08, Z + .3), (x0 - .45, 1.08, Z + .3)]); c.drawPath(cw_, fp('#3E3E3A')); c.drawPath(cw_, ink(1.2))  # counterweight
    a, b = cam.P(x1, 0, Z + .3), cam.P(x1, .95, Z + .3); c.drawLine(*a, *b, ink(max(2, .08 * cam.f / Z) + 2, INK)); c.drawLine(*a, *b, ink(max(2, .08 * cam.f / Z), '#4A4A44'))  # the rest the pole lies on


def _street_life(c, cam, rnd, sky, zr=(5, 14), side=1):
    """Things on the pavement so the street is not sterile: a dropped newspaper page, a bicycle on the wall, a bucket."""
    a, b = cam.P(side * 5.6, 0, 9.0), cam.P(side * 5.6, 1.0, 9.0)
    for dz in (0, 1.1):  # bicycle leaning on the house: two wheels
        p = cam.P(side * 5.5, .34, 8.6 + dz); r = .34 * cam.f / (8.6 + dz); c.drawCircle(*p, r, ink(max(1, 3 * 8 / (8.6 + dz)), '#2A2A28')); c.drawCircle(*p, r * .15, fp('#5A5A54'))
    p0, p1 = cam.P(side * 5.5, .34, 8.6), cam.P(side * 5.5, .8, 9.3); c.drawLine(*p0, *p1, ink(max(1.5, 3.5), '#3E6A8A')); p2 = cam.P(side * 5.5, .34, 9.7); c.drawLine(*p1, *p2, ink(3.5, '#3E6A8A'))
    q = cam.quad([(-side * 3.0, .005, 6.0), (-side * 2.6, .005, 6.1), (-side * 2.7, .005, 6.5), (-side * 3.1, .005, 6.4)]); c.drawPath(q, fp('#EEE8D6', 230))


def _window_watcher(cam, X, Y, Z, col='#E8E2D2', skin='#E8C4A4', hair='#5A4632', ph=0.0, scarf=None):
    """2. 12. (user: more small life, not the stereotype of a dead East): an open window on the far facade with a
    neighbour leaning on a cushion, watching the street; now and then she turns her head / lifts a hand to the people
    below. Real size: window 1.1 x 1.4 m, the person from the chest up."""
    def draw(c, t):
        a_, b_ = cam.P(X - .55, Y, Z), cam.P(X + .55, Y + 1.4, Z); x0, y1, x1, y0 = a_[0], a_[1], b_[0], b_[1]; k = (x1 - x0) / 1.1
        c.drawRect(skia.Rect(x0, y0, x1, y1), fp('#3A3A40')); c.drawRect(skia.Rect(x0, y0, x1, y1), ink(max(.8, k * .04)))
        for sx in (0, 1):  # window wings swung open
            wx = x0 if sx == 0 else x1; d_ = -1 if sx == 0 else 1
            c.drawRect(skia.Rect(min(wx, wx + d_ * k * .32), y0, max(wx, wx + d_ * k * .32), y1), fp('#C8D4DA', 220)); c.drawRect(skia.Rect(min(wx, wx + d_ * k * .32), y0, max(wx, wx + d_ * k * .32), y1), ink(max(.6, k * .03)))
        cx = (x0 + x1) / 2; turn = math.sin(t * .35 + ph); hx_ = cx + k * .06 * turn
        c.drawRoundRect(skia.Rect(cx - k * .34, y1 - k * .62, cx + k * .34, y1 + k * .05), k * .12, k * .12, fp(col)); c.drawRoundRect(skia.Rect(cx - k * .34, y1 - k * .62, cx + k * .34, y1 + k * .05), k * .12, k * .12, ink(max(.6, k * .03)))
        c.drawCircle(hx_, y1 - k * .78, k * .17, fp(skin)); c.drawCircle(hx_, y1 - k * .78, k * .17, ink(max(.6, k * .03)))
        if scarf: c.drawArc(skia.Rect(hx_ - k * .19, y1 - k * .98, hx_ + k * .19, y1 - k * .62), 180, 180, True, fp(scarf))
        else: c.drawArc(skia.Rect(hx_ - k * .18, y1 - k * .97, hx_ + k * .18, y1 - k * .7), 180, 180, True, fp(hair))
        c.drawRect(skia.Rect(x0 - k * .05, y1 - k * .04, x1 + k * .05, y1 + k * .1), fp('#D8D0C0'))  # sill with a cushion
        c.drawRoundRect(skia.Rect(cx - k * .38, y1 - k * .1, cx + k * .38, y1 + k * .02), k * .05, k * .05, fp('#B8564A'))
        wv = max(0.0, math.sin(t * .5 + ph * 2)) ** 6  # a small wave now and then
        if wv > .05: c.drawLine(cx + k * .25, y1 - k * .5, cx + k * .32, y1 - k * (.5 + .45 * wv), ink(max(1.5, k * .08), skin))
    return draw


def _laundry(cam, X0, X1, Y, Z, cols=('#F2EEE4', '#8EB4D0', '#E8A866', '#F2EEE4', '#C87AB8')):
    """Washing on a line across a balcony, swaying (Sunday: life goes on behind the wire)."""
    def draw(c, t):
        a_, b_ = cam.P(X0, Y, Z), cam.P(X1, Y, Z); c.drawLine(*a_, *b_, ink(1, '#4A4A46'))
        n = len(cols); k = (b_[0] - a_[0]) / max(.1, X1 - X0)
        for i, col in enumerate(cols):
            x = a_[0] + (b_[0] - a_[0]) * (i + .5) / n; sw = math.sin(t * 1.3 + i) * k * .05; w = k * .32; h = k * (.5 if i % 2 else .7)
            p = skia.Path(); p.moveTo(x - w / 2, a_[1]); p.lineTo(x + w / 2, a_[1]); p.lineTo(x + w / 2 + sw, a_[1] + h); p.lineTo(x - w / 2 + sw, a_[1] + h); p.close()
            c.drawPath(p, fp(col)); c.drawPath(p, ink(max(.6, k * .02)))
    return draw


def _post_bird(cam, X, Z, top=1.9):
    """A pigeon sitting on top of a fresh concrete post - it does not care about the border."""
    def draw(c, t):
        fx, fy = cam.P(X, top, Z); k = 9.0 / Z; ph = t * .4 % 5
        c.save(); c.translate(fx, fy); c.scale(k, k)
        if ph > 4.2: c.translate(0, -2 * math.sin((ph - 4.2) / .8 * math.pi))
        c.drawOval(skia.Rect(-7, -10, 7, 0), fp('#9AA2AE')); c.drawOval(skia.Rect(-7, -10, 7, 0), ink(1.1))
        hx = 7 if (t * .7) % 3 < 2 else 6; c.drawCircle(hx, -11, 3.6, fp('#6E7684')); c.drawCircle(hx, -11, 3.6, ink(1)); c.drawLine(hx + 3, -11, hx + 6, -10, ink(1.2, '#3A2A1A'))
        c.drawLine(-7, -5, -12, -3, ink(1.8, '#4E5460')); c.restore()
    return draw


def _border_life(cam, o, ZW, ZF, persp=False):
    if o.get('life') is False: return []
    if persp:
        return [_post_bird(cam, -3.2, ZW + .9), _post_bird(cam, 4.8, ZW + .9)]
    L = [_post_bird(cam, -8.0, ZW + .9), _post_bird(cam, 12.0, ZW + .9)]
    L += [_window_watcher(cam, -9.5, 7.0, ZF - .05, '#8EB4D0', ph=0.0, scarf='#C8A04A'), _window_watcher(cam, 6.5, 10.3, ZF - .05, '#E8E2D2', ph=2.1),
          _window_watcher(cam, 17.0, 7.0, ZF - .05, '#C89AA0', ph=4.0, hair='#2E2420'), _laundry(cam, -3.5, -.5, 9.2, ZF - .3)]
    return L


def _border_persp(c, o):
    time = CS._t(o); cam = _cam(o); rnd = random.Random(int(o.get('seed', 64))); lights, bulbs = [], []
    sky = CS.SKY[time][1]; _sky(c, o, cam.h + 40)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    W2, XB, ZB = 5.0, 8.2, 120.0; ZW = float(o.get('wire_z', 10.0))
    P.facade_front(c, cam, ZB, -XB - 14, XB + 14, 20.0, '#D2B488', time, rnd, lights, sky, 0.0)
    CW._setts(c, cam, -XB, XB, 1.0, ZB, sky, near=12.0)
    for sgn in (-1, 1):
        c.drawPath(cam.quad([(sgn * W2, .01, 1.0), (sgn * XB, .01, 1.0), (sgn * XB, .01, ZB), (sgn * W2, .01, ZB)]), fp(PAVE))
        a1, a2 = cam.P(sgn * W2, 0, 1.0), cam.P(sgn * W2, 0, ZB); c.drawLine(*a1, *a2, ink(2, '#6E6656'))
        z = ZB
        while z > 2:
            w = rnd.uniform(14, 20); P.facade_side(c, cam, sgn * XB, max(2.0, z - w), z, rnd.choice((18.4, 21.7)), rnd.choice(PREWAR), time, rnd, lights, sky, 0.0); z -= w
    for (Z, sgn) in ((ZW + 30, -1), (ZW + 14, 1), (ZW - 6, -1), (5.0, 1)): _linden(c, cam, sgn * (W2 + .9), Z, sky, rnd, o.get('season', 'summer'), 7.0, 2.6)
    # the strip behind the barrier: setts ripped up here and there (piles of stones), empty
    for (X, Z) in (((-2.0, ZW + 3), (1.5, ZW + 5.5), (3.5, ZW + 2)) if not o.get('open') else ()):
        for k in range(14): fx, fy = cam.P(X + rnd.uniform(-.5, .5), rnd.uniform(0, .25), Z + rnd.uniform(-.3, .3)); c.drawCircle(fx, fy, max(1.5, 50 / Z), fp(rnd.choice(('#9C8C76', '#86786A', '#A89478')))); c.drawCircle(fx, fy, max(1.5, 50 / Z), ink(.8))
    if time == 'day':  # the morning sun from the right: the left houses throw their shadow over half the street
        c.drawPath(cam.quad([(-XB, .008, 1.0), (-.6, .008, 1.0), (-.6, .008, ZB), (-XB, .008, ZB)]), fp('#2E3A5A', 46))
        c.drawPath(cam.quad([(-.6, .008, 1.0), (XB, .008, 1.0), (XB, .008, ZB), (-.6, .008, ZB)]), fp('#FFE8B0', 30))
    if o.get('chalk'): _hopscotch(c, cam, W2 + 1.0, ZW - 4.2, sky)  # the squares run right up to the wire
    _street_life(c, cam, rnd, sky, side=-1)
    anim = []
    wall = float(o.get('wall', 0) or 0)
    def barrier(c_, t, part=None):
        if wall > 0 and part in (None, 'posts'): _block_wall(c_, cam, -XB, XB, ZW + .8, sky, wall, t)
        if o.get('booth') and part in (None, 'posts'): _booth(c_, cam, -2.6, ZW + .2, sky)
        _wire_line(c_, cam, -XB + .3, XB - .3, ZW, sky, t, gap=(-1.6, 3.6) if o.get('booth') else None, part=part)
    c.drawRect(skia.Rect(-900, cam.h - 80, W + 900, cam.h + 20), fp(sky, 40, blur=24))
    anim.append(_sparrows(cam, [(W2 + .8, 4.2), (W2 + 1.1, 4.9)], sky))
    info = dict(floor=1000, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, horizon=cam.h, cam_h=cam.ch, anim=anim)
    if not o.get('open'):  # 2. 12.: open = the same street before 13 August (no wire, no posts, no ripped-up setts drawn over)
        if o.get('flat_wire'): barrier(c, 0.0)
        else: info['layers'] = _barrier_layers(cam, ZW, barrier); anim.extend(_border_life(cam, o, ZW, ZB, persp=True))
    return info


def _border_near(c, o):
    """Side-on along the wire: West pavement + setts in front, the trestles across the frame at ZW, the empty strip,
    the far (East) pavement at ZF-4..ZF and the East facades."""
    time = CS._t(o); cam = _cam(o); rnd = random.Random(int(o.get('seed', 65))); lights, bulbs = [], []
    sky = CS.SKY[time][1]; _sky(c, o, cam.h + 40)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    ZW = float(o.get('wire_z', 6.0)); ZF = float(o.get('far_z', 22.0))
    x = -70.0
    while x < 70:
        w = rnd.uniform(13, 19); P.facade_front(c, cam, ZF, x, x + w, rnd.choice((18.4, 20.0, 21.7)), rnd.choice(PREWAR), time, rnd, lights, sky, 0.0); x += w
    c.drawPath(cam.quad([(-90, .01, ZF - 3.5), (90, .01, ZF - 3.5), (90, .01, ZF), (-90, .01, ZF)]), fp(PAVE))
    CW._setts(c, cam, -90, 90, 1.0, ZF - 3.5, sky, near=14.0)
    for X in (-22, -6, 12, 30): _linden(c, cam, X, ZF - 1.6, sky, rnd, o.get('season', 'summer'), 7.0, 2.8)
    for (X, Z) in ((-6, ZW + 4), (4, ZW + 7), (11, ZW + 3)):  # ripped-up setts piled in the strip
        for k in range(16): fx, fy = cam.P(X + rnd.uniform(-.6, .6), rnd.uniform(0, .3), Z + rnd.uniform(-.3, .3)); c.drawCircle(fx, fy, max(1.5, 60 / Z), fp(rnd.choice(('#9C8C76', '#86786A', '#A89478')))); c.drawCircle(fx, fy, max(1.5, 60 / Z), ink(.8))
    c.drawPath(cam.quad([(-90, .01, 1.0), (90, .01, 1.0), (90, .01, 2.4), (-90, .01, 2.4)]), fp(PAVE))  # the West kerb strip in front
    if o.get('chalk'): _hopscotch(c, cam, -1.0, 1.4, sky)
    wall = float(o.get('wall', 0) or 0)
    gap = (-2.6, 2.4) if o.get('booth') else None
    def barrier(c_, t, part=None):
        if wall > 0 and part in (None, 'posts'): _block_wall(c_, cam, -40, 40, ZW + .8, sky, wall, t)
        if o.get('booth') and part in (None, 'posts'): _booth(c_, cam, -2.0, ZW + .3, sky)  # 2. 12.: the crossing point seen side-on (queue on the West pavement)
        _wire_line(c_, cam, -40, 40, ZW, sky, t, gap=gap, part=part)
    anim = [_sparrows(cam, [(-2.4, 1.8), (2.2, 2.1)], sky)] + _border_life(cam, o, ZW, ZF)
    info = dict(floor=1000, ambient=CS.AMB[time], lights=lights, bulbs=bulbs, outdoor=True, horizon=cam.h, cam_h=cam.ch, anim=anim)
    if o.get('flat_wire'): barrier(c, 0.0)  # old behaviour: the wire baked into the set (everyone in front of it)
    elif o.get('wire_front') == 'soft':  # close-up through the wire: the wire is the out-of-focus foreground (never a "beard" over the mouth)
        def soft(c_, t):
            pt = skia.Paint(Alpha=150, ImageFilter=skia.ImageFilters.Blur(5, 5)); c_.saveLayer(None, pt); barrier(c_, t); c_.restore()
        info['front'] = soft
    elif o.get('wire_front') == 'hint':  # 2. 12. (user: on the guards the fence came up to half the body - only suggest it): the low
        def hint(c_, t):  # ground coil and the foot of the trestles, soft, in the bottom of the frame - never over the chest or face
            pt = skia.Paint(Alpha=175, ImageFilter=skia.ImageFilters.Blur(4, 4)); c_.saveLayer(None, pt)
            _wire_line(c_, cam, -40, 40, ZW, sky, t, gap=gap, part='ground'); c_.restore()
        info['front'] = hint
    elif o.get('wire_front'): info['front'] = barrier  # medium / close-up of someone on the East side: the whole wire over them
    else: info['layers'] = _barrier_layers(cam, ZW, barrier)  # 2. 12.: depth-sorted with the characters (wire_front no longer needed)
    return info


def set_border61(c, o):
    if o.get('view') == 'near': return _border_near(c, o)
    return _border_persp(c, o)


SETS.update(park61=LK._with_extras('park61', set_park61), border61=LK._with_extras('border61', set_border61))
LK.FLOORS.update(park61=1000, border61=1000)
P.PERSP.update(park61=lambda sp: (float(sp.get('horizon', HORIZON)), 1.6), border61=lambda sp: (float(sp.get('horizon', HORIZON)), 1.6))


# ---------------------------------------------------------------- props
RED = '#C8322E'


def thermos61(c, x, y, s=1.0, open_=False, t=0.0, dent=True):
    """Red enamelled metal thermos flask, ~30 cm: chrome base ring and shoulder, ribbed bands, cup-lid on top (open: lid off,
    chrome stopper and steam). x, y = bottom centre; at s 1 it is 300 px tall (icon scale)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawOval(skia.Rect(-58, -10, 58, 10), fp((0, 0, 0), 60, blur=6))
    rect(c, -52, -26, 52, 0, '#C8CCD0', LW * .6, r=6)  # chrome foot
    body = skia.Path(); body.addRoundRect(skia.Rect(-50, -232, 50, -22), 10, 10); c.drawPath(body, fp(RED)); c.save(); c.clipPath(body, doAntiAlias=True)
    c.drawRect(skia.Rect(-50, -232, -24, -22), fp(shade(RED, 1.18), 200)); c.drawRect(skia.Rect(26, -232, 50, -22), fp(shade(RED, .78), 200))  # cylinder shading
    for y_ in (-70, -60, -190, -180): c.drawLine(-50, y_, 50, y_, ink(3, shade(RED, .7)))  # ribbed bands
    if dent: c.drawOval(skia.Rect(-30, -58, 0, -36), fp(shade(RED, .72), 220)); c.drawOval(skia.Rect(-26, -55, -8, -44), fp(shade(RED, 1.25), 160))
    for k in range(5): c.drawCircle(-40 + k * 19, -120 + 9 * math.sin(k), 2.5, fp('#E8C4B8', 120))  # chipped enamel specks
    c.restore(); c.drawPath(body, ink(LW * .8))
    rect(c, -46, -250, 46, -232, '#C8CCD0', LW * .6, r=4)  # chrome shoulder
    if not open_:
        lid = skia.Path(); lid.addRoundRect(skia.Rect(-48, -312, 48, -250), 8, 8); c.drawPath(lid, fp(RED)); c.drawRect(skia.Rect(-48, -312, -20, -250), fp(shade(RED, 1.15), 160)); c.drawPath(lid, ink(LW * .8))
        c.drawLine(-48, -262, 48, -262, ink(3, shade(RED, .7)))
    else:
        rect(c, -26, -282, 26, -250, '#B8BCC0', LW * .6, r=6); circ(c, 0, -288, 8, '#9A9EA2', LW * .4)
        for k in range(3):
            ph = (t * .5 + k / 3) % 1; p = skia.Path(); p.moveTo(-10 + k * 10, -296); p.cubicTo(-30 + k * 10, -340 - 80 * ph, 20 + k * 6, -380 - 80 * ph, -6 + k * 10, -440 - 90 * ph)
            c.drawPath(p, ink(7, '#FFFFFF', int(120 * (1 - ph))))
    c.restore()


def cup61(c, x, y, s=1.0, col='#F2EFE6', rim='#3E5A8A', steam=False, t=0.0, red=False):
    """Enamel mug (or the red thermos cup-lid with red=True). x, y = bottom centre; ~9 cm = 90 px at s 1."""
    c.save(); c.translate(x, y); c.scale(s, s)
    body_col = RED if red else col
    p = skia.Path(); p.moveTo(-40, -90); p.lineTo(40, -90); p.lineTo(34, 0); p.lineTo(-34, 0); p.close(); c.drawPath(p, fp(body_col)); c.drawPath(p, ink(LW * .7))
    c.drawOval(skia.Rect(-40, -98, 40, -82), fp(shade(body_col, .6))); c.drawOval(skia.Rect(-40, -98, 40, -82), ink(LW * .6, rim if not red else shade(RED, .6)))
    if not red: c.drawArc(skia.Rect(28, -76, 64, -24), -90, 180, False, ink(10, INK)); c.drawArc(skia.Rect(28, -76, 64, -24), -90, 180, False, ink(6, col))
    if steam:
        for k in range(2):
            ph = (t * .5 + k / 2) % 1; q = skia.Path(); q.moveTo(-8 + k * 14, -100); q.cubicTo(-24, -140 - 40 * ph, 18, -170 - 40 * ph, -4 + k * 10, -210 - 50 * ph); c.drawPath(q, ink(6, '#FFFFFF', int(110 * (1 - ph))))
    c.restore()


def ic_thermos61(c, t, o): thermos61(c, 0, 150, 1.0, o.get('open', False), t, o.get('dent', True))


def ic_thermos_cup(c, t, o): cup61(c, 0, 50, 1.4, red=True, steam=o.get('steam', False), t=t)


def ic_cups4(c, t, o):
    """Four enamel mugs in a row on a short wooden shelf board (the evening after) - n: how many (default 4)."""
    n = int(o.get('n', 4)); rect(c, -260, 0, 260, 22, '#9A7A52', LW * .6)
    for k in range(n): cup61(c, -195 + k * 130, 0, 1.15, col=('#F2EFE6', '#E8E2D2', '#F2EFE6', '#ECE6D8')[k % 4])


def ic_radio61(c, t, o):
    """Portable transistor radio of the late 1950s in a brown leather case with a strap, round dial, speaker grille."""
    rect(c, -170, -120, 170, 110, '#8A5A34', LW, r=18); c.drawRect(skia.Rect(-170, -120, -120, 110), fp(shade('#8A5A34', 1.12), 120))
    for k in range(6): c.drawCircle(-140 + k * 8, 100, 2.2, fp('#E8D2A8'))  # stitching
    rect(c, -140, -86, 70, 80, '#D8D2C0', LW * .6, r=8)
    for k in range(9): c.drawLine(-128, -72 + k * 17, 58, -72 + k * 17, ink(3, '#8A867A'))
    circ(c, 116, -10, 42, '#E8D8A8', LW * .6); c.drawLine(116, -10, 140, -30, ink(3, '#B8392E')); circ(c, 116, 70, 14, '#3A3A36', LW * .4)
    p = skia.Path(); p.moveTo(-150, -118); p.cubicTo(-120, -240, 120, -240, 150, -118); c.drawPath(p, ink(16, INK)); c.drawPath(p, ink(10, '#6A4428'))
    if o.get('on', True):
        for k in range(3):
            ph = (t * .8 + k / 3) % 1; r_ = 60 + 90 * ph; c.drawArc(skia.Rect(-20 - r_, -r_, -20 + r_, r_), 200, 50, False, ink(4, '#F2E8C8', int(140 * (1 - ph))))


def ic_cake_bundle(c, t, o):
    """Plum cake wrapped in a red-white checked tea towel, the corners knotted on top."""
    oval(c, -170, -40, 170, 70, '#F2EEE6', LW)
    p = skia.Path(); p.addOval(skia.Rect(-170, -40, 170, 70)); c.save(); c.clipPath(p, doAntiAlias=True)
    for k in range(-8, 9): c.drawLine(k * 22, -60, k * 22, 90, ink(7, '#C86A5A', 150)); c.drawLine(-180, k * 22, 180, k * 22, ink(7, '#C86A5A', 150))
    c.restore(); c.drawOval(skia.Rect(-170, -40, 170, 70), ink(LW))
    for sx in (-1, 1): poly(c, [(0, -40), (sx * 70, -110), (sx * 40, -30)], '#F2EEE6', LW * .7)
    circ(c, 0, -44, 20, '#E8E2D6', LW * .6)


def ic_stockings61(c, t, o):
    """A pair of nylon stockings in a thin clear plastic sleeve with a plain card insert (no lettering)."""
    rect(c, -130, -180, 130, 180, '#EEF2F2', LW * .7, r=8); rect(c, -112, -160, 112, -40, '#E2C8A8', LW * .4)
    for k in range(2):
        p = skia.Path(); p.moveTo(-60 + k * 60, -30); p.cubicTo(-80 + k * 60, 60, -40 + k * 60, 120, -60 + k * 60, 160); c.drawPath(p, ink(34, '#B88E70', 200))
    c.drawLine(-120, -170, 100, 170, ink(6, '#FFFFFF', 90))


def ic_parcel61(c, t, o):
    """Parcel for the East: brown paper, tied with string crosswise, a blank typed address label."""
    poly(c, [(-200, -110), (160, -110), (220, -60), (220, 120), (-140, 120), (-200, 70)], '#C8A47A', LW)
    poly(c, [(-200, -110), (160, -110), (220, -60), (-140, -60)], '#D8B88E', LW * .6); c.drawLine(-140, -60, -140, 120, ink(LW * .6))
    for (a, b) in (((-30, -110), (-30, 120)), ((-200, 10), (220, 30))): c.drawLine(*a, *b, ink(5, '#EEE6D0'))
    rect(c, 10, 30, 190, 104, '#F4F0E4', LW * .5)
    for k in range(3): c.drawLine(24, 48 + k * 18, 160 - k * 22, 48 + k * 18, ink(4, '#5A5A58'))
    p = skia.Path(); p.moveTo(-30, -110); p.cubicTo(-80, -170, -120, -120, -30, -112); p.cubicTo(20, -170, 60, -130, -30, -112); c.drawPath(p, ink(5, '#EEE6D0'))


def ic_handbag61(c, t, o):
    """Woman's handbag of 1961 (stiff, short handle, clasp) with the small grey identity booklet beside it."""
    p = skia.Path(); p.moveTo(-150, -60); p.lineTo(150, -60); p.lineTo(170, 120); p.lineTo(-170, 120); p.close(); c.drawPath(p, fp('#4E3A2A')); c.drawPath(p, ink(LW))
    c.drawRect(skia.Rect(-150, -60, 150, -30), fp('#5E4632')); circ(c, 0, -30, 12, '#C8B070', LW * .4)
    a = skia.Path(); a.moveTo(-80, -60); a.cubicTo(-70, -170, 70, -170, 80, -60); c.drawPath(a, ink(16, INK)); c.drawPath(a, ink(10, '#4E3A2A'))
    if o.get('id', True): c.save(); c.rotate(-8); rect(c, 190, 30, 300, 180, '#8E928C', LW * .6, r=4); c.drawLine(200, 70, 290, 70, ink(3, '#6E726C')); c.restore()


ICONS.update(thermos61=ic_thermos61, thermos_cup=ic_thermos_cup, cups4=ic_cups4, radio61=ic_radio61, cake_bundle=ic_cake_bundle,
             stockings61=ic_stockings61, parcel61=ic_parcel61, handbag61=ic_handbag61)


# ---------------------------------------------------------------- holding the thermos (2. 12.)
# "holding": "thermos61" - standing: held up in the facing fist (lifted high with pose "wave"/arm up via the snack arm);
# walking: hangs from the near hand, swinging a little. Real size ~30 cm (icon 312 units -> scale .38 at s 1).
from . import shots as _SH
from . import curtain_berlin as _CB
_SH.SNACKS.update(thermos61=(.38, 41.0), radio61=(.26, -40.0))  # 2. 12.: the hand round the lower third of the thermos
_SH.WRAP_GRIP.update(thermos61=52.0)  # radio61: held up in the fist by its strap (2. 12.)
_CB.CARRY.update(thermos61=(lambda c, x, y, s, shadow=True: thermos61(c, x, y, s), .38, 170.0, 4.0))
