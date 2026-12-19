"""Thumbnail-only Mia bust in the sticker style of the approved AI thumbnail (26. 11. 2026).
Never used by the video renderer: the video face stays locked in kit.py.

draw_bust(c, cx, cy, s=1.0, emotion='shocked', pose='hair', look=None, light=1)
  cx, cy  head centre in canvas px; s scale (1.0 = face ~420 px wide)
  emotion shocked | happy | worried | sad | sleepy | calm | surprised
  pose    hair (fingers in the hair) | cheeks (hands on cheeks) | wave (open palm up) | point (index up) | none
  look    {'hair': '#E9A93A', 'cardigan': '#5E9E3A', 'sweater': '#F3EBDD', 'skin': '#F7D2B2', 'eyes': '#8A4E1E'}
  light   1 = key light from the right (shadow on her left), -1 = from the left
draw_bedroom(c, w=1920, h=1080, blur=7) saturated blue bedroom with a glowing lamp, bed, bookshelf, plants.
"""
import math
import skia

INK = skia.Color(26, 20, 24)


def _c(h, a=255):
    h = h.lstrip('#'); return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def _shade(h, k):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    v = [max(0, min(255, int(x * k if k < 1 else x + (255 - x) * (k - 1)))) for x in v]
    return '#%02X%02X%02X' % tuple(v)


def fill(colr, a=255, blur=0):
    p = skia.Paint(AntiAlias=True, Color=_c(colr, a) if isinstance(colr, str) else colr)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def stroke(w, colr=None, a=255):
    col = INK if colr is None else (_c(colr, a) if isinstance(colr, str) else colr)
    return skia.Paint(AntiAlias=True, Color=col, Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)


def shape(c, p, colr, w=9.0):
    c.drawPath(p, fill(colr)); c.drawPath(p, stroke(w))


def union(*ps):
    out = ps[0]
    for p in ps[1:]:
        r = skia.Op(out, p, skia.PathOp.kUnion_PathOp)
        if r is not None: out = r
    return out


def mirror(p):
    m = skia.Matrix(); m.setScale(-1, 1); q = skia.Path(p); q.transform(m); return q


def shade_inside(c, clip, p, colr, a=255, blur=0):
    c.save(); c.clipPath(clip, doAntiAlias=True); c.drawPath(p, fill(colr, a, blur)); c.restore()


LOOK = {'hair': '#EA9A22', 'hair_light': '#FFC94E', 'hair_dark': '#B8621A', 'cardigan': '#5E9445', 'sweater': '#FFECD4',
        'skin': '#FFCCA1', 'eyes': '#7A4A22', 'brow': '#795034', 'mouth': '#8E2232', 'tongue': '#E5606C', 'blush': '#EB7E69',
        'lip': '#E39A8C'}


def smooth(p, pts, move=True):
    """Catmull-Rom through pts, appended to path p."""
    if move: p.moveTo(*pts[0])
    else: p.lineTo(*pts[0])
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[min(i + 2, len(pts) - 1)]
        p.cubicTo(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, *p2)
    return p


def lerp_pts(a, b, t): return [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for (x0, y0), (x1, y1) in zip(a, b)]


# front curtain (her left = viewer right): inner edge along the face, outer edge, both top to bottom
# look v5.1 (26. 11. 2026): the same hair shape as the video Mia (kit.MIA5_IN / MIA5_OUT / MIA5_BACK): curtains over the temples,
# rounder crown with a dip at the part; the v5 thumbnail shape is kept as CUR_IN_V5 / CUR_OUT_V5 / BACK_R_V5
CUR_IN_V5 = [(0, -204), (66, -186), (136, -134), (184, -52), (200, 70), (196, 196), (222, 306), (214, 404), (248, 512)]
CUR_OUT_V5 = [(0, -302), (152, -292), (264, -210), (300, -60), (284, 90), (322, 200), (304, 310), (350, 420), (326, 520)]
BACK_R_V5 = [(0, -302), (152, -292), (264, -210), (310, -80), (302, 40), (340, 150), (320, 262), (366, 364), (346, 466), (388, 566)]
CUR_IN = [(0, -206), (60, -194), (124, -150), (164, -72), (176, 40), (186, 170), (214, 290), (208, 400), (248, 512)]
CUR_OUT = [(0, -280), (120, -288), (246, -214), (298, -70), (288, 90), (326, 200), (306, 310), (352, 420), (326, 520)]
BACK_R = [(0, -280), (70, -290), (180, -262), (276, -176), (310, -60), (306, 40), (344, 150), (324, 262), (370, 364), (350, 466), (392, 566)]

# ---------------------------------------------------------------- head geometry (local units, head centre = 0, 0)


def head_path():
    p = skia.Path(); p.moveTo(0, -205)
    p.cubicTo(112, -205, 196, -122, 197, -12)
    p.cubicTo(198, 74, 156, 152, 70, 186)
    p.cubicTo(36, 199, -36, 199, -70, 186)
    p.cubicTo(-156, 152, -198, 74, -197, -12)
    p.cubicTo(-196, -122, -112, -205, 0, -205); p.close(); return p


def back_hair():
    r = BACK_R; tips = [(346, 606), (300, 562), (262, 604), (222, 556), (180, 590)]
    p = skia.Path(); smooth(p, r + tips)
    l = [(-x, y) for (x, y) in reversed(r + tips)]
    p.lineTo(-180, 590); smooth(p, l, move=False); p.close(); return p


def curtain():  # right front section (her left); mirrored for the other side
    p = skia.Path(); smooth(p, CUR_IN); p.cubicTo(262, 560, 300, 566, 326, 520); smooth(p, list(reversed(CUR_OUT)), move=False); p.close(); return p


def curtain_strands():
    out = []
    for t in (.22, .42, .62, .82):
        pts = lerp_pts(CUR_IN, CUR_OUT, t)[1 + int(t * 3):]
        pts = [(x + (6 if i % 2 else -6) * (1 - t), y) for i, (x, y) in enumerate(pts)]
        out.append(smooth(skia.Path(), pts))
    return out


def curtain_shine():
    return smooth(skia.Path(), lerp_pts(CUR_IN, CUR_OUT, .5)[1:5])


# ---------------------------------------------------------------- face parts


def eye(c, x, y, side, emo, L, male=False):
    """side: -1 = her right (viewer left), 1 = her left. Wide eye, iris fills the height, two catchlights, thick lash line + wing."""
    if emo in ('happy', 'joy'):  # closed smiling eyes with lashes (^ ^)
        p = skia.Path(); p.moveTo(x - 46, y + 10); p.quadTo(x, y - 34, x + 46, y + 10); c.drawPath(p, stroke(10))
        for k in (0, 1) if not male else ():
            l = skia.Path(); l.moveTo(x + side * (40 + 4 * k), y + 4 - 8 * k); l.lineTo(x + side * (58 + 6 * k), y - 6 - 12 * k); c.drawPath(l, stroke(6 - k))
        return
    big = emo in ('shocked', 'surprised')
    w, h = (54, 60) if big else (52, 53)
    sc = skia.Path(); sc.addOval(skia.Rect(x - w, y - h, x + w, y + h))
    c.drawPath(sc, fill('#FFFFFF'))
    c.save(); c.clipPath(sc, doAntiAlias=True)
    ir = 34 if big else 44
    iy = y + (4 if big else 6); ix = x - side * 3
    c.drawCircle(ix, iy, ir, fill(_shade(L['eyes'], .6)))
    c.drawCircle(ix, iy + 3, ir - 5, fill(L['eyes']))
    c.drawOval(skia.Rect(ix - ir + 10, iy + 4, ix + ir - 10, iy + ir - 2), fill(_shade(L['eyes'], 1.45), 220, 4))
    c.drawCircle(ix, iy, ir * .42, fill('#140A0A'))
    c.drawRect(skia.Rect(x - w, y - h, x + w, y - h + 14), fill('#000000', 60, 5))
    if emo in ('sleepy', 'sad'):
        ly = y - (2 if emo == 'sleepy' else 22)
        c.drawRect(skia.Rect(x - w - 4, y - h - 4, x + w + 4, ly), fill(L['skin'])); c.drawLine(x - w, ly, x + w, ly, stroke(7))
    c.restore()
    if emo != 'sleepy':
        c.drawCircle(ix + 14, iy - 15, 12, fill('#FFFFFF'))
        c.drawCircle(ix - 13, iy + 14, 6, fill('#FFFFFF'))
    c.drawPath(sc, stroke(3.5))
    top = skia.Path(); top.moveTo(x - side * (w + 2), y + 2)
    top.cubicTo(x - side * (w - 4), y - h - 6, x + side * (w - 10), y - h - 8, x + side * (w + 8), y - 10)
    if not male: top.lineTo(x + side * (w + 24), y - 22)
    c.drawPath(top, stroke(11))
    for k, (dx, dy, lx, ly) in enumerate(((w + 2, -18, w + 26, -40), (w - 12, -38, w + 8, -62)) if not male else ()):
        l = skia.Path(); l.moveTo(x + side * dx, y + dy); l.quadTo(x + side * (dx + 14), y + dy - 6, x + side * lx, y + ly)
        c.drawPath(l, stroke(6 - k))
    lo = skia.Path(); lo.moveTo(x + side * (w - 8), y + h - 14); lo.quadTo(x + side * (w - 30), y + h + 2, x - side * 8, y + h)
    c.drawPath(lo, stroke(3, '#6A3A24', 200))


def brows(c, emo, L):
    lift = {'shocked': -26, 'surprised': -26, 'worried': -12, 'sad': -8, 'happy': -10, 'sleepy': 6, 'calm': -2}.get(emo, 0)
    tilt = {'worried': 16, 'sad': 18, 'shocked': 6}.get(emo, 0)
    for side in (-1, 1):
        x = side * 92; y = -82 + lift
        p = skia.Path(); p.moveTo(x - side * 42, y + 10 - tilt); p.quadTo(x - side * 4, y - 12 - tilt * .5, x + side * 40, y + 2 + tilt * .3)
        c.drawPath(p, stroke(L.get('brow_w', 12), L['brow'])); c.drawPath(p, stroke(3, _shade(L['brow'], .7), 160))


def mouth(c, emo, L):
    y = 128
    if emo in ('shocked', 'surprised'):
        w, h = (30, 42) if emo == 'shocked' else (22, 28)
        p = skia.Path(); p.moveTo(0, y - h)
        p.cubicTo(w * 1.2, y - h, w, y + h, 0, y + h); p.cubicTo(-w, y + h, -w * 1.2, y - h, 0, y - h); p.close()
        c.drawPath(p, fill(L['mouth']))
        c.save(); c.clipPath(p, doAntiAlias=True)
        c.drawOval(skia.Rect(-w * .9, y + h * .2, w * .9, y + h * 1.4), fill(L['tongue']))
        c.drawRect(skia.Rect(-w, y - h, w, y - h * .62), fill('#FFFFFF'))
        c.drawLine(-w, y - h * .62, w, y - h * .62, stroke(2.5, '#C9A9A9'))
        c.restore(); c.drawPath(p, stroke(6))
    elif emo == 'happy':
        p = skia.Path(); p.moveTo(-58, y - 18); p.cubicTo(-30, y - 8, 30, y - 8, 58, y - 18); p.cubicTo(50, y + 40, -50, y + 40, -58, y - 18); p.close()
        c.drawPath(p, fill(L['mouth']))
        c.save(); c.clipPath(p, doAntiAlias=True)
        c.drawOval(skia.Rect(-34, y + 6, 34, y + 50), fill(L['tongue'])); c.drawRect(skia.Rect(-60, y - 30, 60, y - 4), fill('#FFFFFF'))
        c.restore(); c.drawPath(p, stroke(6))
    elif emo in ('worried',):
        p = skia.Path(); p.moveTo(-34, y + 6)
        for k in range(1, 7): p.lineTo(-34 + k * 68 / 6, y + 6 + (-7 if k % 2 else 7))
        c.drawPath(p, stroke(6))
    elif emo == 'sad':
        p = skia.Path(); p.moveTo(-28, y + 14); p.quadTo(0, y - 8, 28, y + 14); c.drawPath(p, stroke(6))
    elif emo == 'sleepy':
        c.drawOval(skia.Rect(-12, y - 4, 12, y + 18), fill(L['mouth'])); c.drawOval(skia.Rect(-12, y - 4, 12, y + 18), stroke(5))
    else:  # calm: soft smile with a pink lower lip
        y = 118
        lip = skia.Path(); lip.moveTo(-24, y + 6); lip.quadTo(0, y + 30, 24, y + 6); lip.quadTo(0, y + 16, -24, y + 6); lip.close()
        if L.get('lip'): c.drawPath(lip, fill(L['lip']))
        p = skia.Path(); p.moveTo(-38, y - 6); p.quadTo(0, y + 22, 38, y - 6); c.drawPath(p, stroke(6))
        for sx in (-1, 1): c.drawLine(sx * 38, y - 6, sx * 44, y - 12, stroke(4))


def blush(c, L, lines=False):
    for side in (-1, 1):
        x = side * 128; y = 74
        c.drawCircle(x, y, 34, fill(L['blush'], 150, 12))
        if lines:
            for k in (-1, 0, 1): c.drawLine(x + k * 15 - 6, y + 10, x + k * 15 + 6, y - 10, stroke(3.5, _shade(L['blush'], .7), 220))


def nose(c):
    p = skia.Path(); p.moveTo(-6, 46); p.quadTo(-16, 78, -2, 84); p.quadTo(8, 86, 12, 80); c.drawPath(p, stroke(4.5))


def tears(c):
    for side in (-1, 1):
        p = skia.Path(); x = side * 120; p.moveTo(x, 50); p.cubicTo(x + 16, 80, x + 14, 104, x, 104); p.cubicTo(x - 14, 104, x - 16, 80, x, 50); p.close()
        c.drawPath(p, fill('#8FD3FF')); c.drawPath(p, stroke(4)); c.drawCircle(x - 3, 86, 4, fill('#FFFFFF'))


# ---------------------------------------------------------------- body, arms, hands


def tube(c, pts, w0, w1, colr, lw=9.0, folds=()):
    """Sleeve as a filled tube along a polyline (tapers from w0 to w1); outline + cel shade + fold marks."""
    n = len(pts); left, right = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[min(i + 1, n - 1)]; b = pts[max(i - 1, 0)]
        dx, dy = a[0] - b[0], a[1] - b[1]; d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d; w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        left.append((x + nx * w, y + ny * w)); right.append((x - nx * w, y - ny * w))
    p = skia.Path(); p.moveTo(*left[0])
    for q in left[1:]: p.lineTo(*q)
    for q in reversed(right): p.lineTo(*q)
    p.close()
    c.drawPath(p, fill(colr))
    sh = skia.Path(); sh.moveTo(*left[0])
    for q in left[1:]: sh.lineTo(*q)
    for i in reversed(range(n)): sh.lineTo((left[i][0] * 2 + right[i][0]) / 3, (left[i][1] * 2 + right[i][1]) / 3)
    sh.close(); c.drawPath(sh, fill(_shade(colr, .78)))
    c.drawPath(p, stroke(lw))
    for i in folds:
        i = min(max(i, 1), n - 2); mx = (left[i][0] + right[i][0]) / 2; my = (left[i][1] + right[i][1]) / 2
        f = skia.Path(); f.moveTo(left[i][0] * .7 + mx * .3, left[i][1] * .7 + my * .3); f.quadTo(mx + 8, my + 8, right[i][0] * .8 + mx * .2, right[i][1] * .8 + my * .2)
        c.drawPath(f, stroke(4, _shade(colr, .55)))
    return p


def spline(p0, p1, p2, n=10):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in [i / (n - 1) for i in range(n)]]


def hand(c, x, y, ang, L, kind='spread', mirror_x=1, size=1.0, thumb=58):
    """Open hand: palm + 4 long separate fingers + thumb, fingers point along ang (deg). kind: spread | flat | point.
    Fingers are drawn one by one (ink between them), the palm covers their roots, one outer contour on top (26. 11. 2026)."""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(size, size * mirror_x)
    palm = skia.Path(); palm.addRRect(skia.RRect.MakeRectXY(skia.Rect(-40, -36, 36, 38), 28, 28))
    fist = None
    if kind == 'point':
        fingers = [(-14, 0, 100)]
        fist = skia.Path(); fist.addRRect(skia.RRect.MakeRectXY(skia.Rect(10, -36, 58, 32), 20, 20))
    else:
        spread = 13 if kind == 'spread' else 5
        fingers = [(-25, -spread * 1.6, 88), (-8, -spread * .5, 104), (9, spread * .5, 99), (25, spread * 1.5, 80)]
    fps = []
    for (fy, fa, fl) in fingers:
        f = skia.Path(); f.addRRect(skia.RRect.MakeRectXY(skia.Rect(-6, -10.5, fl, 10.5), 10.5, 10.5))
        m = skia.Matrix(); m.setRotate(fa); m.postTranslate(18, fy); f.transform(m); fps.append(f)
    th = skia.Path(); th.addRRect(skia.RRect.MakeRectXY(skia.Rect(-6, -12.5, 54, 12.5), 12.5, 12.5))
    m = skia.Matrix(); m.setRotate(thumb if kind != 'point' else 70); m.postTranslate(-12, 30); th.transform(m)
    sk = L['skin']; sd = _shade(sk, .82)
    for f in [th] + fps[::-1]:
        c.drawPath(f, fill(sk)); q = skia.Path(f); q.offset(-4, -6); d = skia.Op(f, q, skia.PathOp.kDifference_PathOp)
        if d is not None: c.drawPath(d, fill(sd))
        c.drawPath(f, stroke(5.5))
    core = union(palm, fist) if fist is not None else palm
    c.drawPath(core, fill(sk)); q = skia.Path(core); q.offset(-6, -9); d = skia.Op(core, q, skia.PathOp.kDifference_PathOp)
    if d is not None: c.drawPath(d, fill(sd))
    c.drawPath(union(core, th, *fps), stroke(7))
    for (fy, fa, fl) in fingers if kind != 'point' else []:  # knuckle creases
        a = math.radians(fa); kx = 18 + fl * .55 * math.cos(a); ky = fy + fl * .55 * math.sin(a)
        c.drawLine(kx, ky - 5, kx + 2, ky + 5, stroke(2.5, '#B98466'))
    c.restore()

def body(c, L):
    sw = L['sweater']; cd = L['cardigan']
    neck = skia.Path(); neck.addRect(skia.Rect(-52, 150, 52, 260)); shape(c, neck, L['skin'], 8)
    shade_inside(c, neck, skia.Path.Rect(skia.Rect(-60, 150, 60, 205)), _shade(L['skin'], .8))
    t = skia.Path(); t.moveTo(-250, 600); t.cubicTo(-262, 420, -246, 318, -150, 290); t.lineTo(150, 290)
    t.cubicTo(246, 318, 262, 420, 250, 600); t.close(); shape(c, t, cd, 10)
    v = skia.Path(); v.moveTo(-104, 292); v.lineTo(104, 292); v.lineTo(40, 600); v.lineTo(-40, 600); v.close(); shape(c, v, sw, 7)
    col = skia.Path(); col.addRRect(skia.RRect.MakeRectXY(skia.Rect(-96, 226, 96, 318), 34, 34)); shape(c, col, sw, 8)
    for k in range(-4, 5): c.drawLine(k * 19, 238, k * 19, 306, stroke(3, _shade(sw, .8)))
    for k in range(-1, 2): c.drawLine(k * 16, 340, k * 14, 590, stroke(3, _shade(sw, .82)))
    for side in (-1, 1):
        lap = skia.Path(); lap.moveTo(side * 104, 292); lap.cubicTo(side * 80, 380, side * 60, 480, side * 44, 600)
        c.drawPath(lap, stroke(16, _shade(cd, 1.25))); c.drawPath(lap, stroke(5))
        for yy in (420, 520): c.drawCircle(side * 62 + (0 if side < 0 else -6), yy, 9, fill('#F3E2B8')); c.drawCircle(side * 62 + (0 if side < 0 else -6), yy, 9, stroke(3))


ARMS = {  # (shoulder, elbow, wrist, hand angle, hand kind) for her left arm (viewer right); mirrored for the other
    'hair': ((210, 350), (420, 90), (244, -90), -128, 'spread'),
    'cheeks': ((230, 430), (340, 440), (250, 200), -98, 'flat'),
    'none': None,
}


def arm(c, L, sh, el, wr, ang, kind, side):
    m = lambda p: (p[0] * side, p[1])
    pts = spline(m(sh), m(el), m(wr), 14)
    tube(c, pts[:8], 118, 104, L['cardigan'], 9, folds=(5,))
    tube(c, pts[6:], 104, 86, L['cardigan'], 9, folds=(2, 4))
    cuff = pts[-1]; (x0, y0), (x1, y1) = pts[-2], pts[-1]; a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    c.save(); c.translate(x1, y1); c.rotate(a)  # knitted rib cuff at the wrist
    cf = skia.Path(); cf.addRRect(skia.RRect.MakeRectXY(skia.Rect(-30, -48, 6, 48), 14, 14)); c.drawPath(cf, fill(_shade(L['cardigan'], .92)))
    for k in range(-4, 5): c.drawLine(-26, k * 10, 2, k * 10, stroke(3, _shade(L['cardigan'], .66)))
    c.drawPath(cf, stroke(7)); c.restore(); return cuff


# Leo (look v5, 26. 11. 2026): grey t-shirt, tall tousled brown hair from engine/kit.py (LEO5_SIL, LEO5_WIN, x 2.05)
LEO_LOOK = {'hair': '#5E3B23', 'hair_light': '#9A6A44', 'hair_dark': '#36210F', 'cardigan': '#8E8E94', 'sweater': '#8E8E94',
            'skin': '#F8C7A0', 'eyes': '#6E4220', 'brow': '#3B2415', 'brow_w': 17, 'mouth': '#8E2232', 'tongue': '#E5606C',
            'blush': '#E99A82', 'lip': None}


def body_leo(c, L):
    ts = L['cardigan']
    neck = skia.Path(); neck.addRect(skia.Rect(-60, 150, 60, 250)); shape(c, neck, L['skin'], 8)
    shade_inside(c, neck, skia.Path.Rect(skia.Rect(-60, 150, 60, 215)), _shade(L['skin'], .8))
    c.save(); c.translate(0, -52)
    t = skia.Path(); t.moveTo(-262, 652); t.cubicTo(-276, 420, -262, 308, -160, 284); t.quadTo(0, 266, 160, 284)
    t.cubicTo(250, 312, 272, 420, 262, 652); t.close(); c.drawPath(t, fill(ts))
    shade_inside(c, t, skia.Path.Rect(skia.Rect(150, 260, 300, 620)), _shade(ts, .8))
    c.save(); c.clipPath(t, doAntiAlias=True)
    nk = skia.Path(); nk.addOval(skia.Rect(-70, 236, 70, 318)); c.drawPath(nk, fill(L['skin'])); c.drawPath(nk, stroke(18, _shade(ts, .86)))
    c.drawPath(nk, stroke(5)); sh = skia.Path(); sh.addOval(skia.Rect(-70, 236, 70, 318)); c.clipPath(sh, doAntiAlias=True)
    c.drawRect(skia.Rect(-80, 230, 80, 262), fill(_shade(L['skin'], .78))); c.restore()
    for side in (-1, 1):
        hl = skia.Path(); hl.moveTo(side * -60, 330); hl.quadTo(side * -150, 334, side * -196, 372)
        c.drawPath(hl, stroke(9, _shade(ts, 1.35), 200))
        f = skia.Path(); f.moveTo(side * 70, 430); f.quadTo(side * 90, 500, side * 76, 580); c.drawPath(f, stroke(4, _shade(ts, .6)))
    c.drawPath(t, stroke(10)); c.restore()


def hair_leo(c, L, light=1):
    from .kit import _leo5_paths
    sil, win = _leo5_paths(100, 0.0, 0.0); m = skia.Matrix(); m.setScale(2.05, 2.05)
    sil.transform(m); win.transform(m); hp = skia.Op(sil, win, skia.PathOp.kDifference_PathOp) or sil
    hc = L['hair']; hd = L['hair_dark']; hl = L['hair_light']
    q = skia.Path(hp); q.offset(-light * 6, 18); shade_inside(c, head_path(), q, _shade(L['skin'], .76), 230)
    c.drawPath(hp, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, -400), (0, 60)], [_c(_shade(hc, 1.15)), _c(hc), _c(_shade(hc, .85))], [0, .5, 1])))
    c.save(); c.clipPath(hp, doAntiAlias=True)
    d = skia.Path(hp); d.offset(-light * 26, -10); dd = skia.Op(hp, d, skia.PathOp.kDifference_PathOp)
    if dd is not None: c.drawPath(dd, fill(hd, 200))
    k = 2.05
    for st in (((-6, -160), (30, -140), (66, -90), (84, -10)), ((-26, -140), (6, -128), (36, -104), (52, -76)), ((-58, -138), (-82, -112), (-94, -70), (-96, 10)),
               ((40, -190), (70, -170), (100, -130), (112, -60)), ((-30, -186), (-60, -170), (-100, -130), (-118, -70)), ((10, -176), (40, -150), (70, -120), (88, -80))):
        p = skia.Path(); p.moveTo(st[0][0] * k, st[0][1] * k); p.cubicTo(*(v * k for pt in st[1:] for v in pt)); c.drawPath(p, stroke(5, hd))
    for st, a in ((((-86, -120), (-80, -134), (-70, -142), (-58, -146)), 230 if light < 0 else 140), (((-2, -136), (10, -138), (22, -134), (32, -126)), 230),
                  (((74, -136), (86, -132), (96, -124), (102, -114)), 230 if light > 0 else 140)):
        p = skia.Path(); p.moveTo(st[0][0] * k, st[0][1] * k); p.cubicTo(*(v * k for pt in st[1:] for v in pt))
        c.drawPath(p, stroke(20, hl, a)); c.drawPath(p, stroke(6, '#FFE6C8', a))
    c.restore(); c.drawPath(hp, stroke(10))


# ---------------------------------------------------------------- public


def draw_bust(c, cx, cy, s=1.0, emotion='shocked', pose='hair', look=None, light=1, who='mia'):
    """who: 'mia' (default) or 'leo' (look v5)."""
    if who == 'leo': return _draw_bust_leo(c, cx, cy, s, emotion, pose, look, light)
    L = dict(LOOK); L.update(look or {})
    hc = L['hair']; hd = L['hair_dark']; hl = L['hair_light']
    c.save(); c.translate(cx, cy); c.scale(s, s)
    bh = back_hair(); c.drawPath(bh, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, -300), (0, 600)], [_c(_shade(hc, 1.1)), _c(_shade(hc, .9)), _c(_shade(hc, .78))], [0, .4, 1])))
    c.save(); c.clipPath(bh, doAntiAlias=True)
    for side in (-1, 1):
        for t in (.08, .2):
            pts = [(side * x * (1 - t), y) for (x, y) in BACK_R[4:]]
            c.drawPath(smooth(skia.Path(), pts), stroke(5, hd))
        dome = skia.Path(); dome.moveTo(side * 40, -276); dome.cubicTo(side * 140, -262, side * 226, -206, side * 258, -120)
        c.drawPath(dome, stroke(20, hl, 170)); c.drawPath(dome, stroke(6, '#FFF0C0', 170))  # v5.1: softer gloss
    c.restore(); c.drawPath(bh, stroke(10))
    for (a, b_, e) in (((300, -30), (330, -6), (334, 24)), ((-306, 120), (-338, 150), (-340, 184))):  # v5.1 flyaway strands
        fl = skia.Path(); fl.moveTo(*a); fl.quadTo(*b_, *e); c.drawPath(fl, stroke(4, hd))
    body(c, L)
    hp = head_path(); c.drawPath(hp, fill(L['skin']))
    # two-tone cel shade: wide soft tone + harder core on the side away from the key light
    sh1 = skia.Path(hp); sh1.offset(light * 34, -6); s1 = skia.Op(hp, sh1, skia.PathOp.kDifference_PathOp)
    sh2 = skia.Path(hp); sh2.offset(light * 14, -2); s2 = skia.Op(hp, sh2, skia.PathOp.kDifference_PathOp)
    if s1 is not None: c.drawPath(s1, fill(_shade(L['skin'], .9)))
    if s2 is not None: c.drawPath(s2, fill(_shade(L['skin'], .8)))
    rim = skia.Path(hp); rim.offset(-light * 10, 0); r_ = skia.Op(hp, rim, skia.PathOp.kDifference_PathOp)
    if r_ is not None: c.drawPath(r_, fill('#FFF1E4', 200))
    c.drawPath(hp, stroke(10))
    blush(c, L, emotion in ('shocked', 'surprised', 'worried')); nose(c); brows(c, emotion, L)
    for side in (-1, 1): eye(c, side * 92, 14, side, emotion, L)
    mouth(c, emotion, L)
    if emotion == 'sad': tears(c)
    # fringe shadow on the forehead, then the two curtains
    cr = curtain(); cl = mirror(cr)
    for p in (cr, cl):
        q = skia.Path(p); q.offset(0, 16); shade_inside(c, hp, q, _shade(L['skin'], .78), 230)
    for p, side in ((cr, 1), (cl, -1)):
        c.drawPath(p, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, -300), (0, 540)], [_c(_shade(hc, 1.18)), _c(hc), _c(_shade(hc, .86))], [0, .45, 1])))
        c.save(); c.clipPath(p, doAntiAlias=True)
        for t, y0, y1 in ((.68, 2, 5), (.3, 4, 8)):
            st = smooth(skia.Path(), [(x * (1 if side > 0 else -1), y) for (x, y) in lerp_pts(CUR_IN, CUR_OUT, t)[y0:y1]])
            c.drawPath(st, stroke(14, hl, 170)); c.drawPath(st, stroke(4, '#FFF0C0', 200))
        c.restore()
        inner = skia.Path(p); inner.offset(side * 22, 6); d = skia.Op(p, inner, skia.PathOp.kDifference_PathOp)
        if d is not None and side == -light: c.drawPath(d, fill(hd))
        c.save(); c.clipPath(p, doAntiAlias=True)
        sh = curtain_shine();
        if side < 0: sh = mirror(sh)
        c.drawPath(sh, stroke(26, hl, 230)); c.drawPath(sh, stroke(7, '#FFF4C8', 230))
        c.restore()
        for st in curtain_strands():
            if side < 0: st = mirror(st)
            c.drawPath(st, stroke(4.5, hd))
    u = skia.Op(cr, cl, skia.PathOp.kUnion_PathOp) or cr  # v5.1: one ink outline round both curtains, no dark double seam at the part
    c.drawPath(u, stroke(10))
    part = skia.Path(); part.moveTo(0, -276); part.quadTo(7, -240, 0, -210); c.drawPath(part, stroke(4.5, hd))  # soft part in dark hair colour
    arms = ARMS.get(pose)
    if pose in ('wave', 'point'):
        sh_, el, wr = (220, 420), (430, 300), (330, -40)
        cuff = arm(c, L, sh_, el, wr, 0, 0, light if False else 1)
        hand(c, cuff[0] - 6, cuff[1] - 24, -100, L, 'point' if pose == 'point' else 'spread', -1, 1.4)
    elif arms:
        sh_, el, wr, ang, kind = arms; cuffs = []
        for side in (-1, 1): cuffs.append((side, arm(c, L, sh_, el, wr, ang, kind, side)))
        for side, cuff in cuffs:
            a = ang if side > 0 else 180 - ang
            hand(c, cuff[0] + side * (-24), cuff[1] - 30, a, L, kind, -side, 1.45)
        if pose == 'hair':  # a few strands fall over the fingers
            for side in (-1, 1):
                lk = skia.Path(); lk.moveTo(side * 120, -262); lk.cubicTo(side * 190, -250, side * 230, -190, side * 226, -110)
                lk.cubicTo(side * 222, -70, side * 236, -40, side * 250, -20); lk.cubicTo(side * 214, -40, side * 196, -90, side * 196, -130)
                lk.cubicTo(side * 196, -190, side * 160, -232, side * 120, -262); lk.close()
                c.drawPath(lk, fill(hc)); c.save(); c.clipPath(lk, doAntiAlias=True); q = skia.Path(); q.moveTo(side * 150, -250); q.quadTo(side * 220, -210, side * 216, -120)
                c.drawPath(q, stroke(12, hl)); c.restore(); c.drawPath(lk, stroke(7))
    c.restore()


def _draw_bust_leo(c, cx, cy, s, emotion, pose, look, light):
    L = dict(LEO_LOOK); L.update(look or {})
    c.save(); c.translate(cx, cy); c.scale(s, s)
    body_leo(c, L)
    hp = head_path()
    for side in (-1, 1):  # ears
        er = skia.Path(); er.addOval(skia.Rect(side * 196 - 30, -10, side * 196 + 30, 86)); shape(c, er, L['skin'], 8)
        ei = skia.Path(); ei.moveTo(side * 200, 12); ei.quadTo(side * 216, 36, side * 198, 64); c.drawPath(ei, stroke(4, '#B98466'))
    c.drawPath(hp, fill(L['skin']))
    sh1 = skia.Path(hp); sh1.offset(light * 34, -6); s1 = skia.Op(hp, sh1, skia.PathOp.kDifference_PathOp)
    sh2 = skia.Path(hp); sh2.offset(light * 14, -2); s2 = skia.Op(hp, sh2, skia.PathOp.kDifference_PathOp)
    if s1 is not None: c.drawPath(s1, fill(_shade(L['skin'], .9)))
    if s2 is not None: c.drawPath(s2, fill(_shade(L['skin'], .8)))
    rim = skia.Path(hp); rim.offset(-light * 10, 0); r_ = skia.Op(hp, rim, skia.PathOp.kDifference_PathOp)
    if r_ is not None: c.drawPath(r_, fill('#FFF1E4', 200))
    c.drawPath(hp, stroke(10))
    for side in (-1, 1): c.drawCircle(side * 128, 80, 34, fill(L['blush'], 70, 14))
    nose(c); brows(c, emotion, L)
    for side in (-1, 1): eye(c, side * 92, 14, side, emotion, L, male=True)
    mouth(c, emotion, L)
    if emotion == 'sad': tears(c)
    hair_leo(c, L, light)
    if pose in ('wave', 'point'):
        sh_, el, wr = (220, 368), (430, 260), (330, -40)
        pts = spline(sh_, el, wr, 14); tube(c, pts[:5], 124, 112, L['cardigan'], 9); tube(c, pts[4:], 92, 80, L['skin'], 9)
        hand(c, pts[-1][0] - 6, pts[-1][1] - 24, -100, L, 'point' if pose == 'point' else 'spread', -1, 1.4)
    c.restore()


def leaves(b, x, y, k):
    for i, a in enumerate((-160, -132, -112, -90, -68, -48, -20)):
        b.save(); b.translate(x, y); b.rotate(a); b.scale(k, k)
        lf = skia.Path(); lf.moveTo(0, 0); lf.cubicTo(30, -26, 90, -22, 120, 0); lf.cubicTo(90, 22, 30, 26, 0, 0); lf.close()
        b.drawPath(lf, fill('#3E9C46' if i % 2 else '#56B85A')); b.restore()


def draw_bedroom(c, w=1920, h=1080, blur=7.0, lamp=(1000, 560)):
    """Saturated blue night bedroom for thumbnails (drawn into a layer and blurred for depth)."""
    S = skia.Surface(w, h); b = S.getCanvas()
    b.drawRect(skia.Rect(0, 0, w, h), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, h)], [_c('#2347D8'), _c('#132C9A'), _c('#0B1A6B')], [0, .6, 1])))
    for x in range(0, w, 160): b.drawRect(skia.Rect(x, 0, x + 80, h * .7), fill('#1B3CC4', 90))
    # window with curtains, left
    b.drawRect(skia.Rect(260, 60, 760, 520), fill('#0E1C6A')); b.drawRect(skia.Rect(260, 60, 760, 520), stroke(10, '#0A124A'))
    for xx in (230, 700): b.drawRect(skia.Rect(xx, 40, xx + 90, 600), fill('#1A33A8'))
    # bookshelf top-right
    b.drawRect(skia.Rect(1500, 130, 1920, 160), fill('#7A3A55')); b.drawRect(skia.Rect(1500, 300, 1920, 330), fill('#7A3A55'))
    xx = 1530
    for i, (bw, bh_, col) in enumerate(((44, 150, '#C2386E'), (36, 128, '#E57FA8'), (40, 140, '#5C2E90'), (30, 116, '#F2A6C6'), (46, 150, '#B23A60'))):
        b.drawRect(skia.Rect(xx, 300 - bh_, xx + bw, 300), fill(col)); xx += bw + 6
    b.drawRect(skia.Rect(1830, 250, 1880, 300), fill('#D9773A'))
    leaves(b, 1855, 252, .7)
    # bed
    b.drawRRect(skia.RRect.MakeRectXY(skia.Rect(200, 640, 640, 900), 30, 30), fill('#7C4A86'))
    for xx in (290, 430): b.drawRRect(skia.RRect.MakeRectXY(skia.Rect(xx, 690, xx + 80, 790), 12, 12), fill('#5A2E66'))
    b.drawRRect(skia.RRect.MakeRectXY(skia.Rect(240, 790, 560, 860), 30, 30), fill('#E8D8F0'))
    duv = skia.Path(); duv.moveTo(60, h); duv.cubicTo(80, 880, 300, 820, 620, 840); duv.cubicTo(860, 860, 980, 930, 1040, h); duv.close()
    b.drawPath(duv, fill('#2B3FE0')); b.drawPath(duv, stroke(8, '#1626A0'))
    # nightstand + lamp with a big glow
    lx, ly = lamp
    b.drawRect(skia.Rect(lx - 150, ly + 160, lx + 150, ly + 400), fill('#8C3B3B')); b.drawRect(skia.Rect(lx - 160, ly + 150, lx + 160, ly + 180), fill('#A24848'))
    b.drawRect(skia.Rect(lx - 18, ly + 40, lx + 18, ly + 160), fill('#B05A2A')); b.drawOval(skia.Rect(lx - 60, ly + 120, lx + 60, ly + 165), fill('#9A4A22'))
    b.drawCircle(lx, ly - 20, 420, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial((lx, ly - 20), 420, [_c('#FFD86A', 210), _c('#FFB84A', 90), _c('#FF9A3A', 0)], [0, .45, 1])))
    sh = skia.Path(); sh.moveTo(lx - 70, ly - 120); sh.lineTo(lx + 70, ly - 120); sh.lineTo(lx + 110, ly + 40); sh.lineTo(lx - 110, ly + 40); sh.close()
    b.drawPath(sh, fill('#FFE07A')); b.drawRect(skia.Rect(lx - 110, ly + 20, lx + 110, ly + 40), fill('#F2B640'))
    b.drawCircle(lx, ly - 30, 180, fill('#FFF2B0', 120, 50))
    # plant bottom-left
    b.drawRect(skia.Rect(40, 830, 150, 930), fill('#C8663A'))
    leaves(b, 95, 832, 1.3)
    img = S.makeImageSnapshot()
    c.drawImage(img, 0, 0, skia.SamplingOptions(), skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, blur, skia.TileMode.kClamp)))
    c.drawRect(skia.Rect(0, 0, w, h), skia.Paint(Shader=skia.GradientShader.MakeRadial((w * .55, h * .5), w * .75, [_c('#000000', 0), _c('#050A30', 150)], [.55, 1])))


# ---------------------------------------------------------------- profile / back busts (26. 11. 2026)
# draw_bust(..., view='profile' | 'back'), or look={'view': 'profile', 'dir': -1}; dir -1 = faces left (toward the words), 1 = right.
# The head and hair reuse the video rig shapes from engine/views.py (same look v5.1 hair), scaled up, in the thumbnail palette.

def _bust_spec(who, L):
    from .kit import shade as ksh
    if who == 'leo':
        return dict(skin=L['skin'], skin_d=ksh(L['skin'], .82), hair='messy', hair_col=L.get('hair', '#5E3B23'), leo5=True, brow_col='#3B2415',
                    eye_col=L.get('eyes', '#6A4428'), blush='#E8907C', chin=.13)
    return dict(skin=L['skin'], skin_d=ksh(L['skin'], .82), hair=L.get('hair_style', 'wavy'), hair_col=L['hair'], lashes=True, lips=L.get('lip', '#E39A8C'),
                mia5=True, brow_col=L.get('brow', '#795034'), eye_col=L.get('eyes', '#7A4A22'), blush=L.get('blush', '#EB7E69'), chin=.085)


def _bust_body_view(c, L, who, view, d):
    cd = L['cardigan']; sw = L.get('sweater', cd)
    neck = skia.Path(); nx = d * 14 if view == 'profile' else 0
    neck.addRect(skia.Rect(nx - 50, 150, nx + 50, 270)); shape(c, neck, L['skin'], 8)
    shade_inside(c, neck, skia.Path.Rect(skia.Rect(nx - 60, 150, nx + 60, 215)), _shade(L['skin'], .8))
    t = skia.Path()
    if view == 'profile':
        pts = [(-170, 620), (-182, 420), (-150, 316), (-60, 282), (40, 286), (130, 320), (176, 420), (172, 620)]
        t.moveTo(d * pts[0][0], pts[0][1]); smooth(t, [(d * x, y) for (x, y) in pts], move=False); t.close()
    else:
        t.moveTo(-250, 620); t.cubicTo(-262, 420, -246, 318, -150, 290); t.lineTo(150, 290); t.cubicTo(246, 318, 262, 420, 250, 620); t.close()
    c.drawPath(t, fill(cd)); shade_inside(c, t, skia.Path.Rect(skia.Rect(-d * 300 if view == 'profile' else 150, 260, -d * 60 if view == 'profile' else 300, 640)), _shade(cd, .82))
    c.save(); c.clipPath(t, doAntiAlias=True)
    if view == 'profile':
        if who != 'leo':  # turtleneck + the front edge of the cardigan
            fr = skia.Path(); fr.moveTo(d * 40, 286); fr.lineTo(d * 140, 330); fr.lineTo(d * 190, 640); fr.lineTo(d * 110, 640); fr.close(); shape(c, fr, sw, 7)
            lap = skia.Path(); lap.moveTo(d * 60, 300); lap.cubicTo(d * 100, 400, d * 104, 500, d * 110, 640); c.drawPath(lap, stroke(16, _shade(cd, 1.25))); c.drawPath(lap, stroke(5))
            c.drawCircle(d * 92, 470, 9, fill('#F3E2B8')); c.drawCircle(d * 92, 470, 9, stroke(3))
        sl = skia.Path(); sl.moveTo(d * -20, 330); sl.cubicTo(d * -40, 420, d * -30, 520, d * -10, 640); c.drawPath(sl, stroke(5, _shade(cd, .6)))  # the arm's seam
    else:
        for side in (-1, 1):
            f = skia.Path(); f.moveTo(side * 60, 380); f.quadTo(side * 110, 420, side * 120, 500); c.drawPath(f, stroke(4, _shade(cd, .6)))
    c.restore(); c.drawPath(t, stroke(10))
    if who != 'leo':
        col = skia.Path()
        if view == 'profile': col.addRRect(skia.RRect.MakeRectXY(skia.Rect(nx - 66, 226, nx + 66, 316), 30, 30))
        else: col.addRRect(skia.RRect.MakeRectXY(skia.Rect(-96, 226, 96, 318), 34, 34))
        shape(c, col, sw, 8)
        for k in range(-4, 5): c.drawLine(nx + k * (14 if view == 'profile' else 19), 238, nx + k * (14 if view == 'profile' else 19), 306, stroke(3, _shade(sw, .8)))


def draw_bust_view(c, cx, cy, s, emotion, look, light, who, view):
    from . import views
    L = dict(LEO_LOOK if who == 'leo' else LOOK); L.update(look or {}); d = int(L.get('dir', -1)); spec = _bust_spec(who, L)
    key = dict(dir=-light, rim='#FFE2B8', rim_a=.35, two_tone=True, outline=0, skin_d=spec['skin_d'])
    K = 2.05; lw = 10 / K; R = 100
    c.save(); c.translate(cx, cy); c.scale(s, s)
    if view == 'profile':
        c.save(); c.scale(K, K); views._hair_profile(c, None, R, d, spec, -light, key, lw, 0.0, True); c.restore()
    _bust_body_view(c, L, who, view, d)
    c.save(); c.scale(K, K)
    e_ = views.EXPR.get(emotion, ('dot', 'smile', 0, 0, {}))
    emo_map = {'shocked': ('wide', 'o', 1.25, 0), 'surprised': ('wide', 'open', 1.1, 0), 'calm': ('dot', 'soft', 0, 0)}
    eyes, mouth, brow, btilt = emo_map.get(emotion, e_[:4]); xtra = e_[4] if emotion in views.EXPR else {}
    if view == 'profile':
        head = views._head_profile(R, d, spec); c.drawPath(head, fill(spec['skin'])); c.save(); c.clipPath(head, doAntiAlias=True)
        sh_ = skia.Path(); sh_.addCircle(light * 26, -10, R * 1.05); band = skia.Op(head, sh_, skia.PathOp.kDifference_PathOp)
        if band is not None: c.drawPath(band, fill(spec['skin_d'], 225, 1.6))
        c.restore(); c.drawPath(head, stroke(lw))
        if spec.get('hair') != 'wavy': views._ear(c, -d * 10, spec, lw, d)
        views._face_profile(c, R, d, spec, eyes, mouth, brow, btilt, 0.0, lw, xtra, key)
        views._hair_profile(c, head, R, d, spec, -light, key, lw, 0.0, False)
    else:
        head = skia.Path(); head.addCircle(0, 0, R); c.drawPath(head, fill(spec['skin'])); c.drawPath(head, stroke(lw))
        views._hair_back_view(c, R, spec, -light, key, lw, 0.0)
        if spec.get('hair') != 'wavy':
            for sx in (-1, 1): views._ear(c, sx * (R + 2), spec, lw, -sx)
    c.restore(); c.restore()


_draw_bust_front = draw_bust


def draw_bust(c, cx, cy, s=1.0, emotion='shocked', pose='hair', look=None, light=1, who='mia', view=None):  # noqa: F811
    """who: 'mia' | 'leo'; view: 'front' (default) | 'profile' | 'back' (or look['view'])."""
    view = view or (look or {}).get('view', 'front')
    if view in ('profile', 'back'): return draw_bust_view(c, cx, cy, s, emotion, look, light, who, view)
    return _draw_bust_front(c, cx, cy, s, emotion, pose, look, light, who)
