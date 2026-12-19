"""Mental Tips look upgrade (24. 11. 2026): richer backgrounds, new sets, designed graphics backdrops, paper grain, extra grades.

- Graphics themes for icon / counter / list / versus / crowd backdrops: "theme" on a shot, or story "graphics_theme"
  (paper, night, sage, blush, dusk). Default: paper, or night inside a cool_night / soft_gloom grade section.
- New sets: cafe (interior), balcony (city view, string lights), forest (trail, light rays).
- Set dressing: living room, bedroom and kitchen get more props; window light shafts and floating dust by day/dusk;
  park gets hills, bushes, flowers, birds (day) and fireflies (night).
- Paper grain over every set (story "grain": false turns it off).
- Grades: golden_hour, cozy_night.
"""
import math, random
import numpy as np, skia
from .kit import *
from . import multiplane as MP_
from . import sets as S
from .sets import SETS, sky, stars, moon, sun, cloud, far_city, block, window, frame_pic, plant, rug, street_lamp, AMBIENT

# ---------------------------------------------------------------- themes for graphics shots
THEMES = {
    'paper': dict(bg='#F6EBD9', bg2='#EFDDC0', blobs=('#F2C9A8', '#CFE0C3', '#D9D2EC'), doodle='#C9A27A', accent='#E8664A',
                  plate='#FFFFFF', pill='#1F2A44', pill_text='#F6EBD9', text='#1F2A44', number='#E8664A', mote='#FFFFFF', dark=False),
    'night': dict(bg='#1F2A44', bg2='#141C33', blobs=('#2E3C66', '#3A2F5C', '#24405A'), doodle='#F6E7B0', accent='#F2B66D',
                  plate='#2E3C66', pill='#F6EBD9', pill_text='#1F2A44', text='#F6EBD9', number='#F2B66D', mote='#F6E7B0', dark=True),
    'sage': dict(bg='#E6EDDA', bg2='#D3E0C2', blobs=('#C3D6AE', '#F2D4B8', '#E8E0C8'), doodle='#8FAE7E', accent='#4E8A5E',
                 plate='#FFFFFF', pill='#2F4A3A', pill_text='#F6EBD9', text='#2F4A3A', number='#4E8A5E', mote='#FFFFFF', dark=False),
    'blush': dict(bg='#F8E3DC', bg2='#F0CFC4', blobs=('#F2B8AE', '#F6D9A8', '#D9CFEA'), doodle='#D98C86', accent='#C8565A',
                  plate='#FFFFFF', pill='#5A2E3A', pill_text='#FFF1EA', text='#5A2E3A', number='#C8565A', mote='#FFFFFF', dark=False),
    'dusk': dict(bg='#3A2E52', bg2='#271F3A', blobs=('#5A4070', '#7A4A6A', '#3E4A7A'), doodle='#F2B66D', accent='#F2B66D',
                 plate='#4A3C66', pill='#F6EBD9', pill_text='#3A2E52', text='#F6EBD9', number='#F2B66D', mote='#FFD9A0', dark=True),
}
NIGHT_GRADES = ('cool_night', 'soft_gloom', 'cozy_night')


def theme_name(shot):
    sp_ = shot.spec; st = getattr(shot.tl, 'story', {}) or {}
    th = sp_.get('theme') or st.get('graphics_theme')
    if th in THEMES: return th
    return 'night' if getattr(shot, 'grade', None) in NIGHT_GRADES else 'paper'


def theme(shot): return THEMES[theme_name(shot)]


_DOODLE = random.Random(31)
DOODLES = [(_DOODLE.uniform(-120, W + 120), _DOODLE.uniform(-80, H + 80), _DOODLE.choice('s*o~+.'), _DOODLE.uniform(.6, 1.4), _DOODLE.uniform(0, 360))
           for _ in range(46)]


def doodle(c, kind, x, y, s, rot, v, a):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s); p = ink(5, v, a)
    if kind == '*':
        st = skia.Path()
        for i in range(10):
            r = 22 if i % 2 == 0 else 9; an = math.pi / 5 * i - math.pi / 2
            (st.moveTo if i == 0 else st.lineTo)(r * math.cos(an), r * math.sin(an))
        st.close(); c.drawPath(st, p)
    elif kind == 's':  # sparkle
        for an in (0, 90): c.save(); c.rotate(an); c.drawLine(0, -20, 0, 20, p); c.restore()
        c.drawCircle(0, 0, 3, fp(v, a))
    elif kind == 'o': c.drawCircle(0, 0, 14, p)
    elif kind == '~':
        w = skia.Path(); w.moveTo(-34, 0); w.quadTo(-17, -16, 0, 0); w.quadTo(17, 16, 34, 0); c.drawPath(w, p)
    elif kind == '+': c.drawLine(-14, 0, 14, 0, p); c.drawLine(0, -14, 0, 14, p)
    else: c.drawCircle(0, 0, 6, fp(v, a))
    c.restore()


def blob(c, x, y, r, v, a, seed):
    rr = random.Random(seed); p = skia.Path(); n = 9; pts = []
    for i in range(n):
        an = i / n * math.tau; k = rr.uniform(.82, 1.12); pts.append((x + r * k * math.cos(an), y + r * k * math.sin(an)))
    p.moveTo((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)
    for i in range(n):
        a_, b_ = pts[i], pts[(i + 1) % n]; p.quadTo(a_[0], a_[1], (a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2)
    p.close(); c.drawPath(p, fp(v, a))


def set_void2(c, o):
    """Designed backdrop for graphics shots: soft gradient, organic colour blobs, faint doodles, spotlight; floor if needed."""
    th = THEMES.get(o.get('theme')) if o.get('theme') else None
    if th is None or o.get('plain'): return _VOID(c, o)
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(linear(0, -200, 0, H + 200, [hx(th['bg']), hx(th['bg2'])])))
    for i, (x, y, r) in enumerate(((120, 120, 380), (1800, 980, 420), (1760, 80, 260), (160, 1000, 300))):
        blob(c, x, y, r, th['blobs'][i % 3], 150 if th['dark'] else 170, 40 + i)
    for (x, y, kd, s, rot) in DOODLES:
        if 380 < x < 1540 and 180 < y < 900: continue  # keep the centre calm (the graphic lives there)
        doodle(c, kd, x, y, s, rot, th['doodle'], 120 if th['dark'] else 95)
    c.drawCircle(960, 500, 640, sp(radial(960, 500, 640, [hx('#FFFFFF', 60 if not th['dark'] else 26), hx('#FFFFFF', 0)])))
    if o.get('floor', True):
        fl = shade(th['bg2'], .9 if not th['dark'] else .8)
        c.drawRect(skia.Rect(-900, 1010, W + 900, H + 700), fp(fl)); line(c, -900, 1010, W + 900, 1010, LW)
    return dict(floor=1010, ambient=None, lights=[], bulbs=[], spots=[(560, 1010), (960, 1010), (1360, 1010)], motes=th['mote'], dark=th['dark'])


def icon_plate(c, x, y, r, th, t, t0):
    """A soft round plate behind an icon, with a slowly turning dashed ring."""
    k = back(K(t, t0, .4), 1.4)
    if k <= 0: return
    c.save(); c.translate(x, y); c.scale(k, k)
    c.drawCircle(8, 14, r, fp((0, 0, 0), 34 if not th['dark'] else 70, blur=18))
    c.drawCircle(0, 0, r, fp(th['plate'], 235 if not th['dark'] else 200))
    ring = skia.Path(); ring.addCircle(0, 0, r + 22); pe = skia.Paint(AntiAlias=True, Color=hx(th['accent'], 150)); pe.setStyle(skia.Paint.kStroke_Style)
    pe.setStrokeWidth(6); pe.setStrokeCap(skia.Paint.kRound_Cap); pe.setPathEffect(skia.DashPathEffect.Make([2, 26], (t - t0) * 12))
    c.drawPath(ring, pe); c.restore()


def pill(c, text, x, y, size, th, alpha=1.0, font=None, rot=0.0, fill=None, txt=None):
    """Label on a rounded pill (readable on any background). y = text baseline centre line."""
    if alpha <= 0: return
    font = font or KALAM; f = skia.Font(font, size); w = f.measureText(text); ph = size * 1.25; pad = size * .55
    c.save(); c.translate(x, y); c.rotate(rot)
    box = skia.RRect.MakeRectXY(skia.Rect(-w / 2 - pad, -ph * .78, w / 2 + pad, ph * .42), ph * .5, ph * .5)
    c.drawRRect(box, fp((0, 0, 0), 60 * alpha, blur=8)); c.drawRRect(box, fp(fill or th['pill'], 255 * alpha)); c.drawRRect(box, ink(LW * .8, INK, 255 * alpha))
    label(c, text, 0, 0, size, txt or th['pill_text'], font=font, align='center', skew=0, alpha=alpha); c.restore()


def big_number(c, txt, x, y, size, v, rot=-3, k=1.0):
    """Counter number: chunky marker digits with an ink outline and an offset shadow."""
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(k, k)
    label(c, txt, 10, 12, size, (0, 0, 0), font=MARKER, align='center', skew=0, alpha=.22)
    label(c, txt, 0, 0, size, v, font=MARKER, align='center', stroke=size * .09, skew=0); c.restore()


def text_card(c, x0, y0, x1, y1, th, alpha=1.0):
    r = skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), 34, 34)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x0 + 10, y0 + 16, x1 + 10, y1 + 16), 34, 34), fp((0, 0, 0), 40 * alpha, blur=14))
    c.drawRRect(r, fp(th['plate'], 245 * alpha)); c.drawRRect(r, ink(LW, INK, 255 * alpha))


def versus_bg(c, lc, rc):
    """Two-colour split with soft highlights and doodles on each side."""
    for (x0, x1, v) in ((-900, 960, lc), (960, W + 900, rc)):
        c.drawRect(skia.Rect(x0, -700, x1, H + 700), fp(v))
        cx = (max(x0, 0) + min(x1, W)) / 2
        c.drawCircle(cx, 460, 520, sp(radial(cx, 460, 520, [hx('#FFFFFF', 80), hx('#FFFFFF', 0)])))
        for (x, y, kd, s, rot) in DOODLES[::2]:
            if x0 < x < x1 and not (200 < y < 900): doodle(c, kd, x, y, s, rot, shade(v, .78), 120)


# ---------------------------------------------------------------- paper grain (baked into every set)
_GRAIN = {}


def grain(c, amount=1.0):
    if 'img' not in _GRAIN:
        r = np.random.default_rng(5); n = 384; v = r.integers(0, 255, (n, n), dtype=np.uint8)
        a = np.zeros((n, n, 4), np.uint8); a[..., 0] = a[..., 1] = a[..., 2] = v; a[..., 3] = 255
        _GRAIN['img'] = skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType)
    p = skia.Paint(AntiAlias=False); p.setShader(_GRAIN['img'].makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat))
    p.setBlendMode(skia.BlendMode.kOverlay); p.setAlphaf(.075 * amount)
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), p)


# ---------------------------------------------------------------- light shafts, dust (day/dusk interiors)
def light_shaft(c, x0, y0, x1, y1, floor, time, lean=-260):
    """Warm light falling from a window to the floor: soft beam + bright patch."""
    if time == 'night':
        v, a = '#AFC4FF', 26
    else:
        v, a = ('#FFE7B0', 46) if time == 'day' else ('#FFC88A', 52)
    beam = skia.Path(); beam.moveTo(x0, y0); beam.lineTo(x1, y0); beam.lineTo(x1 + lean, floor + 40); beam.lineTo(x0 + lean, floor + 40); beam.close()
    c.drawPath(beam, sp(linear(0, y0, 0, floor + 40, [hx(v, a), hx(v, int(a * .35))]), blur=18))
    patch = skia.Path(); px0, px1 = x0 + lean - 40, x1 + lean + 40
    patch.moveTo(px0 + 60, floor - 10); patch.lineTo(px1 + 60, floor - 10); patch.lineTo(px1 - 20, floor + 110); patch.lineTo(px0 - 20, floor + 110); patch.close()
    c.drawPath(patch, fp(v, int(a * 1.5), blur=16))


# ---------------------------------------------------------------- set dressing props
def mug(c, x, y, v='#E8664A', s=1.0):
    h = skia.Path(); h.addArc(skia.Rect(x + 22 * s, y - 50 * s, x + 50 * s, y - 20 * s), -90, 180); c.drawPath(h, ink(LW * 1.6 * s)); c.drawPath(h, ink(LW * .7 * s, v))
    rect(c, x - 26 * s, y - 60 * s, x + 26 * s, y, v, LW * .8, r=8 * s)


def books(c, x, y, n=3, seed=1, w=110):
    r = random.Random(seed); yy = y
    for i in range(n):
        h = r.uniform(18, 26); dx = r.uniform(-10, 10); bw = w * r.uniform(.8, 1.0)
        rect(c, x - bw / 2 + dx, yy - h, x + bw / 2 + dx, yy, r.choice(['#C8664A', '#3F6E8C', '#E9B44C', '#6E9A5A', '#9A8FBF', '#F4EFE2']), LW * .6, r=4); yy -= h


def frame_art(c, x, y, w, h, kind, seed=0):
    rect(c, x, y, x + w, y + h, '#F4EFE2', LW, r=4); rect(c, x + 12, y + 12, x + w - 12, y + h - 12, '#EADFCB', LW * .5)
    c.save(); c.clipRect(skia.Rect(x + 12, y + 12, x + w - 12, y + h - 12))
    if kind == 'sun':
        c.drawRect(skia.Rect(x, y, x + w, y + h), fp('#F2C9A8')); c.drawCircle(x + w / 2, y + h * .62, w * .26, fp('#E8664A'))
        c.drawRect(skia.Rect(x, y + h * .66, x + w, y + h), fp('#9AA582'))
    elif kind == 'leaf':
        c.drawRect(skia.Rect(x, y, x + w, y + h), fp('#E6EDDA'))
        for i in range(4):
            lf = skia.Path(); cx = x + w / 2; cy = y + h * (.25 + i * .17); sx = 1 if i % 2 else -1
            lf.moveTo(cx, cy); lf.quadTo(cx + sx * w * .3, cy - 30, cx + sx * w * .36, cy + 6); lf.quadTo(cx + sx * w * .2, cy + 18, cx, cy); c.drawPath(lf, fp('#6E9A5A'))
        c.drawLine(x + w / 2, y + 30, x + w / 2, y + h - 24, ink(4, '#4E6E40'))
    elif kind == 'moon':
        c.drawRect(skia.Rect(x, y, x + w, y + h), fp('#2E3C66')); c.drawCircle(x + w * .55, y + h * .42, w * .22, fp('#F6E7B0'))
        c.drawCircle(x + w * .64, y + h * .36, w * .2, fp('#2E3C66'))
        for i in range(5): c.drawCircle(x + 26 + i * (w - 52) / 4, y + h * (.75 + .08 * (i % 2)), 3, fp('#F6E7B0'))
    else:  # abstract waves
        c.drawRect(skia.Rect(x, y, x + w, y + h), fp('#F6EBD9'))
        for i, v in enumerate(('#9A8FBF', '#F2B66D', '#E8664A')):
            wv = skia.Path(); yy = y + h * (.35 + i * .18); wv.moveTo(x, yy); wv.quadTo(x + w / 2, yy - 40, x + w, yy); c.drawPath(wv, ink(14, v))
    c.restore()


def hanging_plant(c, x, y_top, y, s=1.0):
    for dx in (-24, 0, 24): c.drawLine(x, y_top, x + dx * s, y - 40 * s, ink(3, '#6A4428'))
    oval(c, x - 46 * s, y - 50 * s, x + 46 * s, y + 10 * s, '#E3C9A0', LW * .7)
    r = random.Random(int(x))
    for k in range(6):
        vx = x - 40 * s + k * 16 * s; L = r.uniform(80, 190) * s; v = skia.Path(); v.moveTo(vx, y - 10 * s); v.quadTo(vx + r.uniform(-24, 24), y + L / 2, vx + r.uniform(-14, 14), y + L)
        c.drawPath(v, ink(4, '#4E6E40'))
        for j in range(4): oval(c, vx - 10 + r.uniform(-6, 6), y + j * L / 4 + 4, vx + 10 + r.uniform(-6, 6), y + j * L / 4 + 24, '#6EB05A', LW * .4)


def cushion(c, x, y, w, h, v, rot=0):
    c.save(); c.translate(x, y); c.rotate(rot); p = skia.Path()
    p.moveTo(-w / 2, -h / 2); p.quadTo(0, -h / 2 - 12, w / 2, -h / 2); p.quadTo(w / 2 + 10, 0, w / 2, h / 2); p.quadTo(0, h / 2 + 12, -w / 2, h / 2); p.quadTo(-w / 2 - 10, 0, -w / 2, -h / 2); p.close()
    shape(c, p, v, LW * .8); c.drawLine(-w * .3, 0, w * .3, 0, ink(3, shade(v, .78))); c.restore()


def side_table(c, x, y_floor, top=920, v='#9A6A44'):
    line(c, x - 40, top, x - 50, y_floor, 12, INK); line(c, x + 40, top, x + 50, y_floor, 12, INK)
    line(c, x - 40, top, x - 50, y_floor, 6, shade(v, .85)); line(c, x + 40, top, x + 50, y_floor, 6, shade(v, .85))
    oval(c, x - 80, top - 16, x + 80, top + 12, v, LW * .8)


def bush(c, x, y, s=1.0, v='#5E8C4E', seed=1):
    r = random.Random(seed); p = skia.Path()
    for i in range(6): p.addCircle(x + (i - 2.5) * 34 * s + r.uniform(-8, 8), y - r.uniform(30, 60) * s, r.uniform(40, 56) * s)
    p.addRect(skia.Rect(x - 110 * s, y - 40 * s, x + 110 * s, y)); p = skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp)
    shape(c, p, v, LW * .9); c.save(); c.clipPath(p, doAntiAlias=True); hl = skia.Path(p); hl.offset(12 * s, 18 * s)
    c.drawPath(skia.Op(p, hl, skia.PathOp.kDifference_PathOp), fp(shade(v, 1.22))); c.restore(); c.drawPath(p, ink(LW * .9))


def flowers(c, x, y, n=7, seed=1, cols=('#F2A0B8', '#FFFFFF', '#F2C14E', '#9A8FBF')):
    r = random.Random(seed)
    for _ in range(n):
        fx, fy = x + r.uniform(-70, 70), y + r.uniform(-20, 20); h = r.uniform(30, 60)
        c.drawLine(fx, fy, fx + r.uniform(-6, 6), fy - h, ink(4, '#4E8A3E')); v = r.choice(cols)
        for k in range(5): an = k / 5 * math.tau; c.drawCircle(fx + 9 * math.cos(an), fy - h + 9 * math.sin(an), 7, fp(v))
        c.drawCircle(fx, fy - h, 5, fp('#F2C14E' if v != '#F2C14E' else '#E8664A'))


def grass_tufts(c, y0, y1, n, seed, v, skip=None):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.uniform(-100, W + 100), r.uniform(y0, y1)
        if skip and skip(x, y): continue
        for k in (-1, 0, 1): c.drawLine(x + k * 6, y, x + k * 12 + r.uniform(-3, 3), y - r.uniform(14, 26), ink(3.4, v))


def hills(c, y, v1, v2):
    p = skia.Path(); p.moveTo(-900, y + 60)
    for i in range(9): p.quadTo(-900 + i * 420 + 210, y - 120 - 40 * (i % 3), -900 + (i + 1) * 420, y + 10)
    p.lineTo(W + 900, H); p.lineTo(-900, H); p.close(); c.drawPath(p, fp(v1))
    q = skia.Path(); q.moveTo(-900, y + 70)
    for i in range(7): q.quadTo(-900 + i * 560 + 280, y - 50 - 30 * ((i + 1) % 2), -900 + (i + 1) * 560, y + 40)
    q.lineTo(W + 900, H); q.lineTo(-900, H); q.close(); c.drawPath(q, fp(v2))


def birds(c, pts):
    for (x, y, s) in pts:
        b = skia.Path(); b.moveTo(x - 18 * s, y); b.quadTo(x - 8 * s, y - 10 * s, x, y); b.quadTo(x + 8 * s, y - 10 * s, x + 18 * s, y); c.drawPath(b, ink(4, '#3A3A46'))


def string_lights(c, x0, x1, y, n=12, sag=50):
    return S.fairy_lights(c, x0, x1, y, n, sag)


# ---------------------------------------------------------------- dressing of existing sets (drawn over the original set)
def dress_home(c, o, info):
    time = o.get('time', 'night')
    for (x, y, w, h, kd) in ((660, 330, 150, 190, 'sun'), (840, 300, 120, 150, 'leaf'), (990, 340, 150, 120, 'waves')): frame_art(c, x, y, w, h, kd)
    hanging_plant(c, 590, -600, 150, .9)
    k_ = S.SOFA_K; c.save(); c.translate(960, 1045); c.scale(k_, k_); c.translate(-960, -1045)  # cushions + blanket sit on the bigger sofa
    cushion(c, 760, 840, 120, 90, '#F2B66D', -8); cushion(c, 1160, 840, 120, 90, '#9AA582', 8)
    blanket = skia.Path(); blanket.moveTo(1218, 830); blanket.quadTo(1270, 820, 1312, 840); blanket.lineTo(1320, 980); blanket.quadTo(1270, 1000, 1226, 980); blanket.close()
    shape(c, blanket, '#F6EBD9', LW * .8 / k_)
    for k in range(3): c.drawLine(1222 + k * 2, 870 + k * 36, 1316 - k * 2, 878 + k * 36, ink(5 / k_, '#E8664A'))
    c.restore()
    side_table(c, 1640, 1040, 930); mug(c, 1620, 916, '#9AA582', .9); books(c, 1665, 916, 2, 4, 70)
    if time != 'night': light_shaft(c, 1180, 130, 1700, 600, 1030, time, lean=-420)
    return info


def dress_bedroom(c, o, info):
    time = o.get('time', 'night')
    frame_art(c, 760, 220, 130, 160, 'moon'); frame_art(c, 900, 260, 90, 110, 'leaf')
    hanging_plant(c, 1110, -600, 180, .8)
    rug_ = skia.Path(); rug_.addOval(skia.Rect(400, 1010, 980, 1110))
    c.save(); c.clipPath(rug_, doAntiAlias=True)
    for i in range(-6, 12): c.drawLine(380 + i * 60, 1000, 440 + i * 60, 1120, ink(10, '#B98E66'))
    c.restore()
    for (sx, rot) in ((1150, -8), (1220, 6)):  # slippers
        c.save(); c.translate(sx, 1085); c.rotate(rot); oval(c, -26, -18, 26, 18, '#F2B6A0', LW * .7); oval(c, -16, -14, 16, 4, '#F6EBD9', LW * .5); c.restore()
    if time != 'night': light_shaft(c, 170, 150, 640, 620, 1030, time, lean=260)
    return info


def dress_kitchen(c, o, info):
    time = o.get('time', 'dusk')
    rect(c, 382, 154, 588, 376, '#DCEAF0', LW * .6, r=4)
    for k in range(3): mug(c, 420 + k * 70, 260, ('#E8664A', '#9AA582', '#F2B66D')[k], .7)
    rect(c, 390, 266, 580, 274, '#C8775A', LW * .4); books(c, 485, 362, 2, 7, 120)
    fk_ = float(o.get('fruit_k', 1.0))  # 19. 12. (tester flat_kitchen): the fruit bowl at true size; 1.0 = as drawn before
    c.save(); c.translate(240, 788); c.scale(fk_, fk_); c.translate(-240, -788)
    oval(c, 150, 744, 330, 788, '#F4EFE2', LW * .8)
    for (fx, fy, v) in ((190, 744, '#E8664A'), (240, 734, '#F2C14E'), (290, 746, '#9AC45A'), (215, 722, '#E8664A')): circ(c, fx, fy, 24, v, LW * .6)
    c.restore()
    rect(c, 1420, 760, 1600, 786, '#C9A27A', LW * .7, r=10); circ(c, 1590, 773, 7, '#8A5A36', LW * .4)
    mug(c, 1680, 784, '#9A8FBF', .9); mug(c, 1760, 784, '#F2B66D', .9)
    tw = skia.Path(); tw.moveTo(1200, 1000); tw.lineTo(1250, 1000); tw.lineTo(1246, 1046); tw.lineTo(1204, 1046); tw.close()
    c.save(); c.translate(0, -150); shape(c, tw, '#F6EBD9', LW * .6)
    for k in range(2): c.drawLine(1204, 1014 + k * 14, 1246, 1014 + k * 14, ink(4, '#E8664A'))
    c.restore()
    S.wall_clock(c, 664, 470, 30)
    if time != 'night': light_shaft(c, 720, 150, 1120, 500, 1066, time, lean=-160)
    return info


DRESS = dict(home=dress_home, bedroom=dress_bedroom, kitchen=dress_kitchen)


# ---------------------------------------------------------------- park v2 (hills, bushes, flowers, birds, fireflies)
def set_park2(c, o):
    time = o.get('time', 'day'); sky(c, time, 760); autumn = o.get('season') == 'autumn'
    if time == 'night': stars(c); moon(c, 1560, 160, 40)
    elif time == 'day': sun(c, 1600, 150, 56); cloud(c, 420, 190, 1.2, '#FFFFFF', 235); cloud(c, 1150, 260, .9, '#FFFFFF', 220); birds(c, [(520, 300, 1), (570, 280, .8), (610, 310, .7)])
    else: cloud(c, 600, 240, 1.1, '#E58A7A'); cloud(c, 1350, 200, .8, '#E9A07A'); birds(c, [(1180, 330, .9), (1230, 312, .7)])
    h1, h2 = dict(night=('#22384A', '#2A4A44'), dusk=('#7A6A86', '#8A7A6A'), day=('#A9C99A', '#9CC48A'))[time]
    blur_begin(c, 2.4); hills(c, 640, h1, h2); c.restore()
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    far = dict(night='#1E3A3A', dusk='#5A5A6A', day='#8DB48A')[time]
    blur_begin(c, 1.6); r = random.Random(9); x = -300
    while x < W + 300: c.drawCircle(x, 728, r.uniform(50, 90), fp(far)); x += r.uniform(60, 110)
    c.drawRect(skia.Rect(-900, 728, W + 900, 780), fp(far)); c.restore()
    grass = dict(night='#3E5A3A', dusk='#7A8A5A', day='#8EBE6A')[time]
    c.drawRect(skia.Rect(-900, 760, W + 900, H + 600), sp(linear(0, 760, 0, H, [hx(shade(grass, 1.08)), hx(shade(grass, .9))]))); line(c, -900, 760, W + 900, 760, LW)
    pth = skia.Path(); pth.moveTo(900, 760); pth.cubicTo(980, 860, 700, 960, 820, H + 100); pth.lineTo(1500, H + 100); pth.cubicTo(1200, 960, 1160, 860, 1020, 760); pth.close()
    shape(c, pth, '#E2CFA6' if time == 'day' else '#9C8C76', LW * .7)
    leaves = ['#D9823A', '#E0A23C', '#B5552E'] if autumn else ['#6E9A5A', '#5E8C4E', '#7EA864']
    bush_v = shade(leaves[1], .92) if not autumn else '#8A7A3A'
    bush(c, 470, 790, .8, bush_v, 3); bush(c, 1480, 784, .7, bush_v, 5)
    S.tree(c, 260, 800, 1.15, leaves[0], time, 2); S.tree(c, 1720, 790, 1.0, leaves[1], time, 3); S.tree(c, 640, 770, .7, leaves[2], time, 4)
    ponds = []
    if o.get('pond'):
        oval(c, 40, 830, 720, 990, '#6FA6C8' if time == 'day' else '#3A4E7A', LW)
        for i in range(6): c.drawLine(140 + i * 90, 880 + (i % 3) * 30, 200 + i * 90, 880 + (i % 3) * 30, ink(4, '#FFFFFF', 140))
        ponds.append((40, 830, 720, 990))
    gv = shade(grass, .78)
    grass_tufts(c, 790, 1070, 70, 11, gv, skip=lambda x, y: 760 < x < 1480 or (o.get('pond') and x < 760 and y < 1000))
    S.bench(c, 1180, 1640, 905)
    S.street_lamp(c, 1840, 960, 430)
    if not o.get('pond'): flowers(c, 160, 960, 9, 3); flowers(c, 620, 1010, 6, 4)
    flowers(c, 1720, 1040, 7, 5)
    if autumn:
        rr = random.Random(8)
        for _ in range(30):
            lx, ly = rr.uniform(-50, W + 50), rr.uniform(800, 1070); c.drawOval(skia.Rect(lx - 10, ly - 5, lx + 10, ly + 5), fp(rr.choice(leaves), 220))
    cone = S.cone_path(1840, 400, 80, 700, 620, lean=-60)
    if time != 'night':  # low sun rays through the trees
        for k in range(4):
            ray = skia.Path(); x0 = 1450 + k * 70; ray.moveTo(x0, 120); ray.lineTo(x0 + 40, 120); ray.lineTo(x0 - 460, 1080); ray.lineTo(x0 - 540, 1080); ray.close()
            c.drawPath(ray, fp('#FFF1C8' if time == 'day' else '#FFC88A', 22, blur=14))
    return dict(floor=1030, ambient=dict(night='#5A69B6', dusk=AMBIENT['dusk'], day=AMBIENT['day'])[time], outdoor=True, ponds=ponds,
                lights=[('path', cone, .9, 24), ('pool', 960, 600, 900, .55), ('oval', 1400, 1030, 520, 110, .6)],
                bulbs=[(1840, 390, 130, '#FFF0B4', 170)] if time != 'day' else [], spots=[(500, 1030), (960, 1030), (1400, 1030)], seat=882,
                fireflies=time == 'night', motes='#FFF1C8' if time != 'night' else None)


# ---------------------------------------------------------------- new sets
def pendant(c, x, y_top, y, v='#2E3A4F'):
    c.drawLine(x, y_top, x, y - 40, ink(4, INK))
    p = skia.Path(); p.moveTo(x - 70, y + 20); p.cubicTo(x - 60, y - 50, x + 60, y - 50, x + 70, y + 20); p.close(); shape(c, p, v, LW * .9)
    oval(c, x - 22, y + 8, x + 22, y + 32, '#FFF3C8', LW * .5)


def chair(c, x, floor, v='#8A5A36', seat=900, face=1):
    line(c, x - 40, seat, x - 44, floor, 10, INK); line(c, x + 40, seat, x + 44, floor, 10, INK)
    rect(c, x - 56, seat - 14, x + 56, seat + 12, v, LW * .8, r=6)
    bx = x - face * 46; line(c, bx, seat, bx - face * 6, seat - 170, 12, INK); line(c, bx, seat, bx - face * 6, seat - 170, 6, v)
    rect(c, bx - face * 6 - 10, seat - 190, bx - face * 6 + 10, seat - 110, v, LW * .7, r=6)


def set_cafe(c, o):
    """Cozy cafe interior: brick + cream wall, big window, counter with espresso machine, menu board (no words), pendant lamps,
    plants, small round table with two chairs (sit-able), mugs. Keys: time, wall (brick tone), window."""
    time = o.get('time', 'day')
    c.drawRect(skia.Rect(-900, -600, W + 900, 860), fp('#EBDCC0'))
    br = o.get('wall', '#C8775A'); c.drawRect(skia.Rect(-900, -600, 640, 860), fp(br))
    for j in range(-8, 18):
        for i in range(-12, 12):
            x = i * 90 + (j % 2) * 45; c.drawRoundRect(skia.Rect(x + 3, j * 44 + 3, x + 87, j * 44 + 41), 6, 6, fp(shade(br, .9 if (i + j) % 3 else 1.06)))
    line(c, 640, -600, 640, 860, LW)
    win = window(c, 760, 140, 1260, 560, time, frame='#2E3A4F', seed=o.get('seed', 4), curtains=None)
    rect(c, 1330, 640, W + 60, 1060, '#8A5A36', LW); rect(c, 1310, 620, W + 80, 652, '#C9A27A', LW)
    for k in range(4): rect(c, 1360 + k * 150, 700, 1480 + k * 150, 1020, '#9A6A44', LW * .6, r=6)
    rect(c, 1560, 470, 1760, 620, '#B9C2C8', LW, r=14); rect(c, 1590, 500, 1730, 540, '#2E3A4F', LW * .6, r=6)
    for k in range(2): line(c, 1620 + k * 80, 560, 1620 + k * 80, 590, 10, INK)
    mug(c, 1430, 620, '#F6EBD9', .8); mug(c, 1820, 620, '#E8664A', .8)
    rect(c, 1360, 120, 1880, 400, '#2F3A34', LW * 1.2, r=6)
    for k in range(5): c.drawLine(1400, 170 + k * 46, 1400 + (380 - k * 37 % 160), 170 + k * 46, ink(6, '#E8E4D6', 170))
    for k in range(5): c.drawCircle(1820, 172 + k * 46, 6, fp('#E8E4D6', 170))
    pendant(c, 480, -600, 160, '#2E3A4F'); pendant(c, 1060, -600, 90, '#9AA582'); pendant(c, 1620, -600, 60, '#2E3A4F')
    hanging_plant(c, 300, -600, 120, .9); plant(c, 700, 1060, 1.0)
    c.drawRect(skia.Rect(-900, 860, W + 900, H + 600), fp('#B98E66'))
    for i in range(-10, 40): c.drawLine(i * 120, 860, i * 120 - 240, H + 300, ink(3, '#A67C56'))
    line(c, -900, 860, W + 900, 860, LW)
    c.drawOval(skia.Rect(240, 1040, 820, 1080), fp((0, 0, 0), 60, blur=12))
    chair(c, 330, 1060, '#2E3A4F', 900, 1); chair(c, 740, 1060, '#2E3A4F', 900, -1)
    line(c, 530, 820, 530, 1050, 16, INK); line(c, 530, 820, 530, 1050, 8, '#3A3A46'); oval(c, 470, 1040, 590, 1060, '#3A3A46', LW * .6)
    oval(c, 400, 800, 660, 840, '#F4EFE2', LW); mug(c, 500, 812, '#E8664A', .7); mug(c, 580, 812, '#9AA582', .7)
    lit = [('path', win, .85, 12), ('pool', 480, 400, 520, .8), ('pool', 1060, 330, 420, .7), ('pool', 1620, 300, 480, .7), ('oval', 960, 1050, 700, 120, .6)]
    if time != 'night': light_shaft(c, 760, 140, 1260, 560, 1050, time, lean=-300)
    return dict(floor=1050, ambient=AMBIENT[time], windows=[(760, 140, 1260, 560)], lights=lit,
                bulbs=[(480, 180, 240, '#FFD98A', 90), (1060, 110, 200, '#FFD98A', 80), (1620, 80, 200, '#FFD98A', 80)],
                spots=[(330, 1050), (960, 1050), (1200, 1050)], seat=900, motes='#FFF1C8' if time != 'night' else None)


def set_balcony(c, o):
    """Balcony at dusk/night: city view, railing, string lights, potted plants, a chair (sit-able), a small table with tea."""
    time = o.get('time', 'night'); sky(c, time, 780)
    if time == 'night': stars(c); moon(c, 1500, 170, 46)
    elif time == 'day': sun(c, 1560, 160, 56); cloud(c, 600, 220, 1.1, '#FFFFFF', 230)
    else: cloud(c, 700, 230, 1.1, '#E58A7A'); cloud(c, 1300, 180, .8, '#E9A07A')
    blur_begin(c, 2.0); far_city(c, 760, time, o.get('seed', 6)); c.restore()
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    for (x, w, h, sd) in ((-120, 260, 360, 31), (1720, 280, 420, 32)): block(c, x, w, h, 780, sd, time, lit=.4)
    # 27. 11. 2026: the middle was an empty blur: a row of nearer houses with lit windows and rooftop details behind the railing
    t_ = time if time in ('day', 'night') else 'dusk'
    for (x, w, h, sd) in ((330, 230, 300, 41), (580, 200, 380, 42), (1020, 260, 330, 44), (1300, 210, 260, 45), (1530, 190, 350, 46)):
        block(c, x, w, h, 900, sd, t_, lit=.55)
    wt = 1110; line(c, wt - 30, 900 - 330 - 40, wt - 30, 900 - 330 - 120, 6, INK); line(c, wt + 30, 900 - 330 - 40, wt + 30, 900 - 330 - 120, 6, INK)  # water tower
    rect(c, wt - 46, 900 - 330 - 190, wt + 46, 900 - 330 - 110, '#8A5A36' if t_ == 'day' else '#3A2A30', LW * .7, r=8)
    for ax_, top_ in ((660, 900 - 380 - 40), (1600, 900 - 350 - 40)):  # antennas, a red light at night
        line(c, ax_, top_, ax_, top_ - 90, 5, INK)
        if t_ != 'day': c.drawCircle(ax_, top_ - 92, 7, fp('#FF4A4A')); c.drawCircle(ax_, top_ - 92, 22, fp('#FF4A4A', 60, blur=8))
    if t_ != 'day': c.drawRect(skia.Rect(-900, 560, W + 900, 900), fp('#FFB86A', 26, blur=60))  # warm city glow above the roofs
    rect(c, 1780, -600, W + 900, 1100, '#D9B48E', LW); rect(c, 1800, 300, W + 900, 1060, '#5A3A26', LW)
    c.drawRect(skia.Rect(-900, 900, W + 900, H + 600), fp('#B9A48A')); line(c, -900, 900, W + 900, 900, LW)
    for i in range(-10, 40): c.drawLine(i * 140, 900, i * 140 - 160, H + 300, ink(3, '#A6907A'))
    rect(c, -60, 640, 1780, 664, '#3A3A46', LW * .8, r=6)
    for k in range(int(1840 / 60)): line(c, -40 + k * 60, 664, -40 + k * 60, 900, 8, '#3A3A46')
    bulbs = string_lights(c, -40, 1780, 250, 14, 70)
    for (x, s, pot) in ((140, 1.1, '#C8775A'), (300, .8, '#E3C9A0'), (1640, 1.0, '#9AA582')): S.small_plant(c, x, 920, s, pot)
    side_table(c, 960, 1050, 930); mug(c, 960, 916, '#F6EBD9', .9)
    c.save(); c.translate(1200, 1050); c.scale(1.3, 1.3); c.translate(-1200, -1050)  # 27. 11.: chair 1.3x so a sitter fits it (seat ~855)
    chair(c, 1200, 1050, '#C8775A', 900, -1)
    cushion(c, 1196, 880, 100, 40, '#F2B66D')
    bl = skia.Path(); bl.moveTo(1150, 905); bl.quadTo(1200, 896, 1250, 906); bl.lineTo(1244, 1000); bl.quadTo(1200, 1012, 1158, 998); bl.close(); shape(c, bl, '#9A8FBF', LW * .7)  # blanket over the chair
    for k in range(3): c.drawLine(1156 + k * 2, 930 + k * 26, 1246 - k * 2, 934 + k * 26, ink(4, '#F6EBD9'))
    c.restore()
    lx, ly = 760, 640  # a lantern on the railing
    rect(c, lx - 22, ly - 70, lx + 22, ly - 4, '#2E2E38', LW * .7, r=6); rect(c, lx - 14, ly - 60, lx + 14, ly - 14, '#FFE3A0' if time != 'day' else '#E8EEF2', LW * .4, r=4)
    if time != 'day': c.drawCircle(lx, ly - 37, 60, fp('#FFD98A', 70, blur=20))
    return dict(floor=1050, ambient=dict(night='#5A69B6', dusk=AMBIENT['dusk'], day=AMBIENT['day'])[time], outdoor=True,
                lights=[('pool', 900, 400, 900, .7), ('oval', 960, 1050, 700, 120, .6)],
                bulbs=[(x, y, 52, '#FFD98A', 130) for (x, y) in bulbs], spots=[(500, 1050), (900, 1050), (1250, 1050)], seat=852)


def tall_tree(c, x, y, s, v_trunk, v_leaf, seed):
    r = random.Random(seed); tr = skia.Path(); tr.moveTo(x - 30 * s, y); tr.lineTo(x - 18 * s, -400); tr.lineTo(x + 18 * s, -400); tr.lineTo(x + 30 * s, y); tr.close()
    shape(c, tr, v_trunk, LW)
    for k in range(4): c.drawLine(x - 8 * s + k * 5 * s, y - 60 - k * 130, x - 4 * s + k * 5 * s, y - 140 - k * 130, ink(4, shade(v_trunk, .75)))
    cp = skia.Path()
    for (dx, dy, rr) in ((-120, 0, 150), (0, -90, 180), (120, 10, 150), (-60, 90, 130), (70, 100, 130)): cp.addCircle(x + dx * s, 60 + dy * s, rr * s * r.uniform(.9, 1.1))
    cp = skia.Op(cp, skia.Path(), skia.PathOp.kUnion_PathOp); shape(c, cp, v_leaf, LW)


def set_forest(c, o):
    """Forest trail: layered trees, ferns, mossy stones, a log (sit-able), light rays. Keys: time, season (autumn)."""
    time = o.get('time', 'day'); autumn = o.get('season') == 'autumn'; sky(c, time, 700)
    if time == 'night': stars(c); moon(c, 1400, 150, 36)
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    far, mid, near = dict(day=('#A9C99A', '#7FA872', '#5E8C4E'), dusk=('#8A7A96', '#6E6A72', '#4E5A4A'), night=('#22384A', '#1E3036', '#1A2A2A'))[time]
    if autumn and time != 'night': mid, near = '#B5782E', '#9A5A2A'
    blur_begin(c, 3.0); r = random.Random(4)
    for i in range(9):
        x = -260 + i * 280 + r.uniform(-60, 60); cy = r.uniform(200, 380); rr = r.uniform(150, 210)
        c.drawRect(skia.Rect(x - 10, cy, x + 10, 820), fp(shade(far, .8))); c.drawCircle(x, cy, rr, fp(far)); c.drawCircle(x + rr * .5, cy + 40, rr * .7, fp(far))
    c.restore()
    blur_begin(c, 1.2)
    for i in range(5):
        x = 200 + i * 380 + r.uniform(-70, 70); cy = r.uniform(40, 220); rr = r.uniform(170, 230)
        c.drawRect(skia.Rect(x - 20, cy, x + 20, 800), fp(shade(mid, .62))); c.drawCircle(x - rr * .4, cy + 30, rr * .75, fp(shade(mid, .92)))
        c.drawCircle(x, cy, rr, fp(mid)); c.drawCircle(x + rr * .45, cy + 50, rr * .7, fp(shade(mid, 1.06)))
    c.restore()
    ground = dict(day='#7FA05E', dusk='#6A6A4A', night='#2A3A2A')[time]
    c.drawRect(skia.Rect(-900, 780, W + 900, H + 600), fp(ground)); line(c, -900, 780, W + 900, 780, LW)
    pth = skia.Path(); pth.moveTo(860, 780); pth.cubicTo(940, 880, 640, 960, 760, H + 100); pth.lineTo(1460, H + 100); pth.cubicTo(1200, 960, 1120, 880, 1040, 780); pth.close()
    shape(c, pth, '#C9A27A' if time == 'day' else '#7A6A56', LW * .7)
    tall_tree(c, 120, 1060, 1.1, '#6A4428', near, 1); tall_tree(c, 1820, 1050, 1.0, '#6A4428', near, 2)
    for (x, y) in ((380, 900), (560, 1040), (1500, 980), (1640, 870)):
        for k in range(7):
            an = math.radians(-160 + k * 23); f = skia.Path(); f.moveTo(x, y); f.quadTo(x + 60 * math.cos(an), y - 80, x + 110 * math.cos(an), y - 40 * abs(math.sin(an)) - 30)
            c.drawPath(f, ink(16, INK)); c.drawPath(f, ink(8, shade(near, 1.2)))
    for (x, y, w) in ((1250, 1060, 70), (480, 1080, 50)): oval(c, x - w, y - w * .6, x + w, y + 10, '#9A968C', LW * .8); c.drawOval(skia.Rect(x - w * .8, y - w * .62, x + w * .2, y - w * .3), fp('#7FA05E'))
    rect(c, 1100, 880, 1560, 940, '#8A5A36', LW, r=30); oval(c, 1530, 880, 1590, 940, '#C9A27A', LW * .7)
    for k in range(3): c.drawCircle(1560, 910, 8 + k * 7, ink(3, '#8A5A36'))
    if time != 'night':
        for k in range(5):
            ray = skia.Path(); x0 = 700 + k * 150; ray.moveTo(x0, -100); ray.lineTo(x0 + 60, -100); ray.lineTo(x0 - 300, 1080); ray.lineTo(x0 - 420, 1080); ray.close()
            c.drawPath(ray, fp('#FFF1C8' if time == 'day' else '#FFC88A', 26, blur=16))
    return dict(floor=1050, ambient=dict(night='#4A5A96', dusk=AMBIENT['dusk'], day='#E8EEDF')[time], outdoor=True,
                lights=[('pool', 900, 500, 900, .7), ('oval', 960, 1050, 700, 120, .6)], bulbs=[],
                spots=[(500, 1050), (960, 1050), (1350, 1050)], seat=880, fireflies=time != 'day', motes='#FFF1C8' if time == 'day' else None)


def _mushroom(c, x, y, s=1.0, cap='#D9534A'):
    rect(c, x - 7 * s, y - 26 * s, x + 7 * s, y, '#F6EBD9', LW * .5, r=4)
    cp = skia.Path(); cp.moveTo(x - 24 * s, y - 22 * s); cp.quadTo(x, y - 58 * s, x + 24 * s, y - 22 * s); cp.close(); shape(c, cp, cap, LW * .6)
    for (dx, dy) in ((-9, -34), (6, -40), (12, -28)): c.drawCircle(x + dx * s, y + dy * s, 3.4 * s, fp('#FFFFFF'))


def dress_forest(c, o, info):
    """27. 11. 2026: the forest read flat and washed out: mid-distance trees, bushes along the path, flowers, mushrooms by the log, grass."""
    time = o.get('time', 'day'); t_ = time if time in ('day', 'night') else 'dusk'
    near = dict(day='#5E8C4E', dusk='#4E5A4A', night='#1A2A2A')[t_]
    midv = dict(day='#6F9A5E', dusk='#5A6052', night='#1C2E30')[t_]
    for (x, sc, sd) in ((430, .62, 7), (1470, .58, 9)):  # two crisp mid-distance trees: depth between the soft background and the near trees
        tall_tree(c, x, 800, sc, '#7A5434' if t_ == 'day' else '#3A2A22', midv, sd)
    c.drawRect(skia.Rect(-900, 780, W + 900, 860), fp('#000000', 40 if t_ == 'day' else 70, blur=30))  # shade under the canopy line
    grass_tufts(c, 800, 1070, 70, 11, shade(near, 1.25 if t_ == 'day' else .9), skip=lambda x, y: 700 < x < 1300)
    for (x, y, sc, sd) in ((330, 1010, 1.05, 3), (1690, 1000, 1.0, 5), (240, 850, .7, 7), (1760, 845, .65, 9)):
        bush(c, x, y, sc, shade(near, 1.05 if sd < 5 else .95), sd)
    if t_ != 'night':
        flowers(c, 600, 1000, 6, 3, ('#F2A0B8', '#FFFFFF', '#F2C14E')); flowers(c, 1420, 1050, 5, 8, ('#FFFFFF', '#9A8FBF', '#F2C14E'))
    _mushroom(c, 1620, 948, 1.0); _mushroom(c, 1650, 958, .7, '#E8664A'); _mushroom(c, 1060, 948, .8)
    return info


def dress_street(c, o, info):
    """27. 11. 2026: the street had an empty gap in the middle: two houses with lit windows and a shop, flower boxes, plants at the cafe."""
    time = o.get('time', 'night'); t_ = time if time in ('day', 'night') else 'dusk'
    c.save(); c.clipRect(skia.Rect(-900, -900, W + 900, 760))
    S.block(c, 450, 300, 400, 760, 26, t_, lit=.5); S.block(c, 760, 300, 330, 760, 27, t_, lit=.5)
    c.restore(); line(c, -900, 760, W + 900, 760, LW)
    shopc = '#F6DE96' if t_ != 'day' else '#BFE3F2'
    rect(c, 790, 620, 1030, 740, shopc, LW); line(c, 910, 620, 910, 740, LW * .6)  # shop window of the second house
    if t_ != 'day': c.drawRect(skia.Rect(780, 610, 1040, 750), fp('#FFD98A', 40, blur=18))
    for k in range(3): c.drawCircle(830 + k * 30, 715, 12, fp(('#E8664A', '#F2C14E', '#9AA582')[k]))  # goods in the window
    books(c, 975, 735, 3, 5, 80)
    for (x0, x1, y) in ((470, 600, 520), (630, 740, 600)):  # flower boxes under windows
        rect(c, x0, y, x1, y + 22, '#8A5A36', LW * .6, r=4)
        for k in range(5): c.drawCircle(x0 + 14 + k * (x1 - x0 - 28) / 4, y - 6, 10, fp(('#F2A0B8', '#FFFFFF', '#E8664A', '#F2C14E', '#F2A0B8')[k]))
    S.street_lamp(c, 560, 842, 330)
    plant(c, 1100, 760, .45); plant(c, 1640, 760, .45)
    return info


DRESS.update(forest=dress_forest, street=dress_street)


# ---------------------------------------------------------------- register
_VOID = SETS['void']


def _with_extras(name, f):
    def g(c, o):
        info = f(c, o)
        if name in DRESS and not o.get('plain'): info = DRESS[name](c, o, info) or info
        if o.get('grain', True) and name not in ('black', 'map'): grain(c)
        if name in ('home', 'bedroom', 'kitchen', 'office') and o.get('time', 'night') != 'night' and info is not None: info.setdefault('motes', '#FFF1C8')
        return info
    g.__name__ = getattr(f, '__name__', name); return g


SETS.update(park=set_park2, cafe=set_cafe, balcony=set_balcony, forest=set_forest, void=set_void2)
S.SEATS.update(cafe=900, balcony=852, forest=880)
for _n in list(SETS): SETS[_n] = _with_extras(_n, SETS[_n])
FLOORS = dict(cafe=1050, balcony=1050, forest=1050)

GRADES.update(golden_hour=((1.07, 1.0, .86), (.03, .015, 0), .97), cozy_night=((.98, .97, 1.04), (.012, .006, .02), .97))


# ---------------------------------------------------------------- extra icons (sleep / calm channel basics)
from .props import ICONS


def ic_moon(c, t, o):
    for k, a in ((1.9, 22), (1.45, 36)): c.drawCircle(0, 0, 150 * k, fp('#F6E7B0', a))
    m = skia.Path(); m.addCircle(0, 0, 150); cut = skia.Path(); cut.addCircle(70, -50, 130); m = skia.Op(m, cut, skia.PathOp.kDifference_PathOp)
    shape(c, m, '#F6E7B0', LW * 1.1); c.drawCircle(-60, 40, 18, fp('#E2CF94')); c.drawCircle(-20, 100, 11, fp('#E2CF94'))
    for i, (x, y, s) in enumerate(((120, -150, 1.0), (170, 60, .7), (60, 140, .55))):
        tw = .7 + .3 * math.sin(t * 2.2 + i * 2); c.save(); c.translate(x, y); c.scale(s * tw, s * tw); doodle(c, '*', 0, 0, 1.3, 0, '#F2B66D', 255); c.restore()
    if o.get('zzz', True):
        for i in range(3):
            ph = (t * .35 + i / 3) % 1; label(c, 'z', 150 + 60 * ph, -90 - 130 * ph, 40 + 30 * ph, '#FFF6DC', font=MARKER, align='center', skew=0, stroke=8, alpha=1 - ph)


def ic_sun(c, t, o):
    for i in range(12):
        a = i * math.pi / 6 + t * .25; c.drawLine(150 * math.cos(a), 150 * math.sin(a), 200 * math.cos(a), 200 * math.sin(a), ink(18, INK)); c.drawLine(150 * math.cos(a), 150 * math.sin(a), 200 * math.cos(a), 200 * math.sin(a), ink(10, '#F2C14E'))
    circ(c, 0, 0, 120, '#FFE27A', LW * 1.1); circ(c, -40, -30, 9, INK, 0); circ(c, 40, -30, 9, INK, 0)
    m = skia.Path(); m.moveTo(-40, 30); m.quadTo(0, 66, 40, 30); c.drawPath(m, ink(LW * .9))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 70 - 18, 6, sx * 70 + 18, 26), fp('#F2A0A0', 150))


def ic_star(c, t, o):
    st = skia.Path()
    for i in range(10):
        r = 170 if i % 2 == 0 else 72; an = math.pi / 5 * i - math.pi / 2
        (st.moveTo if i == 0 else st.lineTo)(r * math.cos(an), r * math.sin(an))
    st.close(); k = 1 + .04 * math.sin(t * 3); c.save(); c.scale(k, k); shape(c, st, '#F2C14E', LW * 1.1); c.restore()


def ic_cloud_rain(c, t, o):
    p = skia.Path()
    for (x, y, r) in ((-110, 10, 70), (-40, -40, 95), (50, -20, 85), (120, 20, 60)): p.addCircle(x, y, r)
    p.addRect(skia.Rect(-170, 10, 170, 80)); p = skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp); shape(c, p, '#C8CCD6', LW)
    for i in range(6): yy = 110 + ((t * 260 + i * 41) % 110); c.drawLine(-110 + i * 44, yy, -118 + i * 44, yy + 28, ink(7, '#7FB8E8'))


ICONS.update(moon=ic_moon, sun=ic_sun, star=ic_star, cloud_rain=ic_cloud_rain)
