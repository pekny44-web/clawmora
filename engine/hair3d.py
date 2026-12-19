"""8. 12. 2026: hairstyles and beards for rm-char figures (cast "hairdo", "beard"; data in engine/data/hairs.json).

Why 3-D: a hairstyle drawn as separate key shapes (0 / 35 / 90 deg) and a separate back drawing switches or ghosts during
a turn (the old back hair needed a cross-fade and then a switch at 66-70 deg). 2-D riggers split hair into a front
layer over the face and a back layer behind the head, and a turn works only when both layers come from one consistent
volume (Live2D / Moho practice: front, side and back hair groups; gaps appear at 45 deg when the layers do not share
one shape). Here the hair is a cap on a surface of revolution round the head's vertical axis, fitted to the char's own
head drawing at every angle:
- the skull = unit radius round the vertical axis, ry radii up to the crown (from the head key at 0 deg), straight
  sides below the centre down to ~.6, then tapering to the nape;
- the hair = the part of that surface between a top and a bottom curve (phi round the head, y down), thickened by t;
- turned by the real head angle A (0 = face to camera, 90 = profile, 180 = back) and projected orthographically.
For a surface of revolution the outline (limb) is exactly phi = -A +- 90, so the visible part of the hair is a rectangle
in (phi, s) and its picture is bounded by four curves: no tessellation, no union, no jumps. The half facing the camera
is the front layer (over the face, drawn where the char's hair part is); the other half is the back layer (behind the
head and ears). Both are mapped onto the head drawing of this frame: the skull's centre and half width are measured on
the char's head polygon at the skull centre's height, so the hair sits on the same head at every key angle.
Beards are cut from the char's own head polygon (lower face minus a cheek line from the sideburn to the moustache) so
they follow the jaw drawing exactly; from behind only the part on the visible cheek shows.
RM_HAIRDO_OLD=1 = cast hairdo / beard ignored."""
import json, math, os

import skia

_DATA = None


def data():
    global _DATA
    if _DATA is None: _DATA = json.load(open(os.path.join(os.path.dirname(__file__), 'data', 'hairs.json')))
    return _DATA


def _sm(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def _curve(pts, phi):
    """[[deg, y], ...] for deg 0..180 -> y at |phi| (smoothstep between points)."""
    a = abs((phi + 180.0) % 360.0 - 180.0)
    if a <= pts[0][0]: return pts[0][1]
    for (a0, y0), (a1, y1) in zip(pts, pts[1:]):
        if a <= a1: return y0 + (y1 - y0) * _sm((a - a0) / max(1e-6, a1 - a0))
    return pts[-1][1]


def _cross(pts, y):
    xs = []
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i][:2], pts[(i + 1) % n][:2]
        if y0 != y1 and (y0 - y) * (y1 - y) <= 0: xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return (min(xs), max(xs)) if xs else (-1.0, 1.0)


def fit(ch):
    """Skull centre height yc, radius R0 and crown height ry (radii) from the head key at 0 deg (cached)."""
    from . import charfmt as CF
    kc_ = '_hfit_c' if CF.CHILD_FACE[0] else '_hfit'  # (RM_CHILDBODY_OLD=1: no child face, the old fit)
    if kc_ not in ch:
        hp_ = next(q for q in ch['parts'] if q['id'] == 'head'); hd = hp_['keys']['0']
        if kc_ == '_hfit_c': hd = CF._child_face(hp_, hd)  # 11. 12.: a child's face moves the head down - the skull and hair go with it
        top = min(q[1] for q in hd); bot = max(q[1] for q in hd)
        yc = top + .33 * (bot - top); l, r = _cross(hd, yc); R0 = (r - l) / 2.0
        ch[kc_] = (yc, R0, (yc - top) / R0)
    return ch[kc_]


class Frame:
    """The head of this frame: real angle A (deg), centre x and half width measured on the drawn head polygon."""
    def __init__(self, ch, head_pts, A):
        self.yc, self.R0, self.ry = fit(ch)
        l, r = _cross(head_pts, self.yc)
        self.xm, self.hw, self.A = (l + r) / 2.0, (r - l) / 2.0, A

    def r(self, y, H):
        if y <= 0: return math.sqrt(max(0.0, 1.0 - (y / self.ry) ** 2))
        if H.get('hang'): return 1.0
        return 1.0 - .38 * _sm((y - .6) / .7)

    def pt(self, phi, y, H, t_add=0.0):
        t = H.get('t', .06) + t_add + H.get('flare', 0.0) * _sm(y / 1.4)
        if H.get('curl'):
            n1, n2 = H.get('curl_n', [12, 9])
            t += H['curl'] * math.sin(math.radians(phi) * n1) * math.cos(y * n2)
        k = 1.0 + t
        Y = y * k if y < 0 else y
        return (self.xm + self.hw * k * self.r(y, H) * math.sin(math.radians(phi + self.A)), self.yc + self.R0 * Y)


def _ivals(H):
    d = H.get('domain')
    return [(-180.0, 180.0)] if not d else [(float(d[0]), float(d[1]))]


def _meet(a, b):
    """Intersection of two circular intervals (degrees, lo < hi, length <= 360)."""
    out = []
    for k in (-360.0, 0.0, 360.0):
        lo, hi = max(a[0], b[0] + k), min(a[1], b[1] + k)
        if hi - lo > .05: out.append((lo, hi))
    return out


CHILD_FRINGE = .5  # 11. 12. (user: "moc veliké čela"): a child's front hairline comes down by this many head radii at the face, none from 70 deg


def _bottom(H, phi):
    """The hair's lower edge at phi; on a child (charfmt.CHILD_FACE) a fringe lower on the forehead."""
    from . import charfmt as CF
    b = _curve(H['bottom'], phi)
    if CF.CHILD_FACE[0]:
        a = abs((phi + 180.0) % 360.0 - 180.0); b += CHILD_FRINGE * (1.0 - _sm(a / 70.0))
    return b


def _top(H, F, phi): return _curve(H['top'], phi) if H.get('top') else -F.ry


def _region(F, H, lo, hi, s0=0.0, s1=1.0, t_add=0.0):
    """The picture of the hair surface over phi in [lo, hi], s in [s0, s1] as one closed path."""
    n = max(2, int((hi - lo) / 2.5) + 1); m = 14
    def P(phi, s):
        tp, bt = _top(H, F, phi), _bottom(H, phi)
        return F.pt(phi, tp + s * (bt - tp), H, t_add)
    pts = [P(lo + (hi - lo) * i / (n - 1), s0) for i in range(n)]
    pts += [P(hi, s0 + (s1 - s0) * j / m) for j in range(1, m + 1)]
    pts += [P(hi - (hi - lo) * i / (n - 1), s1) for i in range(1, n)]
    pts += [P(lo, s1 - (s1 - s0) * j / m) for j in range(1, m)]
    q = skia.Path(); q.moveTo(*pts[0])
    for x in pts[1:]: q.lineTo(*x)
    q.close(); return q


def _layer(F, H, front):
    c0 = -F.A - 90.0 if front else -F.A + 90.0
    paths = []
    for iv in _ivals(H):
        for lo, hi in _meet((c0, c0 + 180.0), iv): paths.append(_region(F, H, lo, hi))
    return paths


def _union(paths):
    if not paths: return None
    u = skia.Path(paths[0])
    for q in paths[1:]:
        r_ = skia.Op(u, q, skia.PathOp.kUnion_PathOp); u = r_ if r_ is not None else u
    return u


def _paint(col, w=0.0, alpha=1.0, blur=0.0):
    p = skia.Paint(Color=col, AntiAlias=True)
    if alpha < 1: p.setAlphaf(max(0.0, alpha))
    if w:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeJoin(skia.Paint.kRound_Join); p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def round_head(ch, pts, path):
    """With a hairdo the head's top is the skull's ellipse (the polygon's top corners read as a box under short hair and
    on a bald crown); below the skull centre the char's own drawing."""
    yc, R0, ry = fit(ch); l, r = _cross(pts, yc); xm, hw = (l + r) / 2.0, (r - l) / 2.0
    lo = skia.Path(); lo.addRect(skia.Rect(-4000, yc, 4000, 4000))
    up = skia.Path(); up.addOval(skia.Rect(xm - hw, yc - ry * R0, xm + hw, yc + ry * R0))
    cut = skia.Path(); cut.addRect(skia.Rect(-4000, -4000, 4000, yc + .5))
    a = skia.Op(path, lo, skia.PathOp.kIntersect_PathOp); b = up  # the whole skull (cut at the centre it left a notch where the drawing narrows)
    u = skia.Op(a, b, skia.PathOp.kUnion_PathOp) if a is not None and b is not None else None
    return u if u is not None else path


def back_layer(c, ch, H, head_pts, A, K):
    F = Frame(ch, head_pts, A); col = ch['_col']
    u = _union(_layer(F, H, False))
    if u is None: return
    c.drawPath(u, _paint(col['Hd'])); c.drawPath(u, _paint(K, 3.0))


def front_layer(c, ch, H, head_pts, A, K):
    """Returns the front hair path (local) for the headscarf / later use, or None."""
    F = Frame(ch, head_pts, A); col = ch['_col']
    if H.get('dome'):  # light on the bare crown: fixed to the light (upper left), turns with the head
        hl = [_region(F, {'t': 0.0, 'top': [[0, -.95 * F.ry], [180, -.95 * F.ry]], 'bottom': [[0, -.45], [180, -.45]]}, lo, hi)
              for lo, hi in _meet((-F.A - 62.0, -F.A - 18.0), (-180.0, 180.0))]
        for q in hl: c.drawPath(q, _paint(skia.Color4f(1, 1, 1, 1).toColor(), 0, .22, 3.0))
    ps = _layer(F, H, True); u = _union(ps)
    if u is None: return None
    c.drawPath(u, _paint(col['Hd']))
    c.save(); c.clipPath(u, doAntiAlias=True)
    sh = H.get('sheen', 0.0)
    if sh:  # a sheen patch high on the lit side, fixed to the light, clipped to the hair
        for iv in _ivals(H):
            for lo, hi in _meet((-F.A - 70.0, -F.A - 22.0), iv):
                c.drawPath(_region(F, H, lo, hi, .06, .42), _paint(col.get('Hs', col['Hd']), 0, sh * 1.6, 2.0))
    ns = int(H.get('strands', 0))
    for i in range(ns):  # strands down the meridians (combed hair), fading toward the outline
        phi = -180.0 + 360.0 * (i + .5) / ns
        if not any(lo <= phi + k <= hi for lo, hi in _ivals(H) for k in (-360.0, 0.0, 360.0)): continue
        v = math.cos(math.radians(phi + F.A))
        if v < .15: continue
        tp, bt = _top(H, F, phi), _bottom(H, phi)
        q = skia.Path(); q.moveTo(*F.pt(phi, tp + .06 * (bt - tp), H, -.01))
        for j in range(1, 9):
            s = .06 + .8 * j / 8.0; q.lineTo(*F.pt(phi + 4.0 * s, tp + s * (bt - tp), H, -.01))
        c.drawPath(q, _paint(skia.Color4f(1, 1, 1, 1).toColor(), 3.0, .12 * v * _sm((v - .15) / .25), 1.2))
    if H.get('curls'):  # small curl marks on a grid round the head (a perm), squashed toward the outline
        d2 = col.get('Hd2', K); rr = .085 * F.R0
        for j in range(6):
            s = .1 + .15 * j
            for i in range(20):
                phi = -180.0 + 18.0 * i + (9.0 if j % 2 else 0.0)
                v = math.cos(math.radians(phi + F.A))
                if v < .2: continue
                tp, bt = _top(H, F, phi), _bottom(H, phi)
                x, y = F.pt(phi, tp + s * (bt - tp), H)
                rc = skia.Rect(x - rr * (.25 + .75 * v), y - rr, x + rr * (.25 + .75 * v), y + rr)
                a = skia.Path(); a.addArc(rc, 200.0, 250.0)
                c.drawPath(a, _paint(d2, 2.4, .55 * _sm((v - .2) / .35)))  # fades in from nothing (a pop read as a jump)
    c.restore()
    c.drawPath(u, _paint(K, 3.0))
    return u


def beard(c, ch, B, P, K, back=None):
    """P = {part id: points at this angle} (head, noseF, mouth, ear). The lower face of the head polygon (grown by
    'grow' round the nose base for a full beard) below a cheek line: under the nose (moustache), rising along the cheek
    to the sideburn at the ear's top; not behind the near ear. back = (hcx, hcy, hr, sin_a) from the back view: only the
    part on the visible cheek (the back hair's face cut-out) is drawn."""
    col = ch['_col']; hp = P['head']
    nz = P.get('noseF') or [[0, 46]]; fx = sum(q[0] for q in nz) / len(nz); ny = max(q[1] for q in nz) + 3.0
    yc, R0, ry = fit(ch)
    xl, xr = _cross(hp, ny + 20.0)
    mo = P.get('mouth') or [[fx - 18, 75], [fx + 18, 75]]
    dm = max(abs(q[0] - fx) for q in mo) + 4.0
    if B.get('moustache') and os.environ.get('RM_MOUSTACHE_OLD') != '1':  # 18. 12. (petrov83, Astra's faces): a moustache alone
        _moustache(c, ch, B, hp, fx, ny, mo, dm, K, back); return
    ear = P.get('ear') or [[xl, 0]]
    ef = max(q[0] for q in ear); ey = min(q[1] for q in ear) + 4.0
    lim = ef if ef > xl + 8.0 else -4000.0  # the near ear inside the face outline (3/4, profile): no beard behind it
    de_l = max(dm + 6.0, fx - max(ef, xl)); de_r = max(dm + 6.0, xr - fx)
    def ytop(x):
        d = abs(x - fx); de = de_l if x < fx else de_r
        if d <= dm * .8: return ny
        u = _sm((d - dm * .8) / max(1.0, de - dm * .8))
        return ny + 6.0 * min(1.0, (d - dm * .8) / max(1.0, dm * .4)) * (1 - u) + (ey - ny) * u
    if back is not None:  # from behind: near the profile the front's cheek line, further round the sideburn's top (the ear's top)
        yf_, kb_ = ytop, (_sm((back[3] - .75) / .2) if os.environ.get('RM_BACKBEARD_OLD') == '1' else _sm((back[3] - .93) / .07))  # 8. 12. 2026: the sideburn's top from ~112 deg (at 120-130 the band started below the hair: a skin gap)
        def ytop(x): return ey + (yf_(x) - ey) * kb_
    xs = [xl - 40.0 + (xr - xl + 80.0) * i / 40.0 for i in range(41)]
    m = skia.Path(); m.moveTo(max(lim, xs[0]), 4000.0)
    for x in xs:
        if x >= lim: m.lineTo(x, ytop(x))
    m.lineTo(xs[-1], 4000.0); m.close()
    hpath = skia.Path(); hpath.addPoly([tuple(q[:2]) for q in hp], True)
    g = float(B.get('grow', 1.0))
    if g > 1.0:  # a full beard stands off the jaw and the chin
        big = skia.Path(hpath); mg_ = skia.Matrix(); mg_.setScale(g, g, fx, ny); big.transform(mg_); u_ = skia.Op(hpath, big, skia.PathOp.kUnion_PathOp); hpath = u_ if u_ is not None else hpath
    reg = skia.Op(hpath, m, skia.PathOp.kIntersect_PathOp)
    if reg is None: return
    if back is not None:  # from behind: the visible cheek only (same window as the back hair's face cut-out)
        hcx, hcy, hr, sa = back[:4]
        fxb = hcx + hr * (2.0 - 1.25 * sa); w = skia.Path(); w.addOval(skia.Rect(fxb - .9 * hr, hcy + .15 * hr, fxb + .9 * hr, hcy + 1.3 * hr))
        bw = .38 * hr * min(1.0, 2.2 * sa) + 2.0 * hr * _sm((sa - .9) / .1)  # a band along the face-side outline (cheek and jaw edge), none straight from behind
        if bw < 1.0: return
        sh_ = skia.Path(hpath); sh_.offset(-bw, 0.0)
        r_ = skia.Op(reg, sh_, skia.PathOp.kDifference_PathOp)
        if back[4]:  # under a hairdo: the sideburn's top slants up to the outline at the ear's top (meets the hair)
            w = skia.Path(); w.addRect(skia.Rect(hcx - 6 * hr, hcy - 3 * hr, hcx + 6 * hr, hcy + (.9 + .6 * sa) * hr))
        r_ = skia.Op(r_, w, skia.PathOp.kIntersect_PathOp) if r_ is not None else None
        if r_ is None: return
        reg = r_
    bc = col.get('Bd', col.get('Hd', K))
    if back is not None:  # from behind the cut band's corners read as a pasted slab: rounded like a beard's edge
        rr = skia.Path(); pe = skia.CornerPathEffect.Make(.12 * back[2]); p_ = _paint(bc); p_.setPathEffect(pe); p_.getFillPath(reg, rr); reg = rr
    c.drawPath(reg, _paint(bc, 0, float(B.get('alpha', 1.0))))
    if B.get('ink'): c.drawPath(reg, _paint(K, float(B['ink'])))


def _moustache(c, ch, B, hp, fx, ny, mo, dm, K, back):
    """18. 12. 2026: a moustache without a beard, between the nose base (ny) and the upper lip, on the face at every angle
    (cut by the head outline, so in profile it sits on the face edge); none from behind. B: 'wide' (extra half width),
    'thick' (share of the nose-mouth gap), 'droop' (ends down, px), 'split' (a parting under the nose, px)."""
    if back is not None: return
    my = min(q[1] for q in mo)
    w = dm + float(B.get('wide', 4.0)); y0 = ny - 1.0; gap = max(6.0, my - y0)
    y1 = y0 + gap * float(B.get('thick', .85)); dr = float(B.get('droop', 0.0)); sp = float(B.get('split', 0.0))
    try:
        from . import charfmt as _cf; E_ = _cf.EXPR[0]
    except Exception: E_ = None
    if E_: dr += .78 * E_['corner_y']; y0 -= .2 * E_['mouth_gap']; y1 -= .2 * E_['mouth_gap']  # 18. 12.: tips follow the mouth corners (Astra)
    def half(sg):
        pt = skia.Path(); xs = [i / 12.0 for i in range(13)]
        x_ = lambda u: fx + sg * (sp / 2.0 + u * (w - sp / 2.0))
        pt.moveTo(x_(0), y0 + 1.0)
        for u in xs[1:]: pt.lineTo(x_(u), y0 + 3.0 * u * u)
        for u in reversed(xs): pt.lineTo(x_(u), y1 + dr * u ** 2.5 - (y1 - y0) * .25 * u ** 4)
        pt.close(); return pt
    m = half(1.0); m2 = half(-1.0); u_ = skia.Op(m, m2, skia.PathOp.kUnion_PathOp); m = u_ if u_ is not None else m
    hpath = skia.Path(); hpath.addPoly([tuple(q[:2]) for q in hp], True)
    reg = skia.Op(hpath, m, skia.PathOp.kIntersect_PathOp)
    if reg is None or reg.isEmpty(): return
    col = ch['_col']; bc = col.get('Bd', col.get('Hd', K))
    rr = skia.Path(); pe = skia.CornerPathEffect.Make(3.0); p_ = _paint(bc); p_.setPathEffect(pe); p_.getFillPath(reg, rr)
    c.drawPath(rr, _paint(bc))
    if B.get('ink', 2.0): c.drawPath(rr, _paint(K, float(B.get('ink', 2.0))))


EAR_PHI = 94.0   # 8. 12. 2026: the ear's front edge round the head (deg from the face): matches the profile key (ear centre at -.27 head widths)
EAR_MIN = .3     # below this share of its profile width an ear thins slower (sqrt): a thinner one read as a stick
EAR_W = [[90, -1.0], [100, -.62], [112, 0.0], [124, .46], [145, .55], [180, .6]]  # the near ear's width by head angle (see ear())


def ear(c, ch, head_pts, A, K, side, P, alpha=1.0):
    """8. 12. 2026 (user: the ears from behind looked different every time): an ear from behind placed on the same 3-D head
    as the hair: the char's profile ear drawing (key 90: shape + inner line) laid on a plane at the side of the head, its
    front edge at EAR_PHI, turned out by EAR_OUT, turned with the head and projected - so it narrows, moves and slides
    behind the head continuously. side -1 = the near ear, +1 = the far one (drawn behind the head: it shows only where it
    stands out past the head's outline)."""
    F = Frame(ch, head_pts, A); col = ch['_col']
    e0 = P['ear']; xf = max(q[0] for q in e0)
    ph = math.radians(EAR_PHI); ex, ez = side * math.sin(ph), math.cos(ph)
    ca, sa = math.cos(math.radians(A)), math.sin(math.radians(A))
    # The width the ear shows across the screen (share of its profile length, - = its back edge to the left) is a drawn
    # curve, not the physical plane: the plane turned edge-on right at the over-the-shoulder angles (~145) and read as
    # a stick there. 2-D practice: full profile ear at 90, a quick turn-over mid-turn (~112, where a turn passes and no
    # shot holds), then the back of the ear standing out at the side of the head from ~125 on. The far ear points out
    # the other way and sits behind the head.
    if side < 0: wk = _curve(EAR_W, A)
    else: wk = -EAR_W[-1][1]
    if abs(wk) < EAR_MIN: wk = math.copysign(math.sqrt(abs(wk) * EAR_MIN), wk)  # thins slower near the turn-over
    wx = wk
    x0 = F.xm + F.hw * (ex * ca + ez * sa)
    def M(q):
        k = (xf - q[0]) / F.R0
        return (x0 + F.hw * wk * k, q[1])
    sh = [M(q) for q in e0]
    p = skia.Path(); p.moveTo(*sh[0])
    for q in sh[1:]: p.lineTo(*q)
    p.close()
    if alpha < .01: return
    c.saveLayerAlpha(None, int(255 * alpha))
    c.drawPath(p, _paint(col['F'])); c.drawPath(p, _paint(K, 2.0))
    if P.get('earin'):
        w = abs(F.hw * wx)  # the inner line only while the ear's face is seen (fades as it turns edge-on)
        li = [M(q) for q in P['earin']]; q_ = skia.Path(); q_.moveTo(*li[0])
        for q in li[1:]: q_.lineTo(*q)
        c.drawPath(q_, _paint(K, 2.0, _sm((w / F.hw - .15) / .25)))
    c.restore()


# ---- 12. 12. 2026 (Hranice cast, his "Opravit" 19:09): hats on charfmt figures (cast "hat", data/hairs.json "hat") -------------
# The crown is a solid of revolution with an elliptic cross-section (front-back radius rf, side radius rs per height), turned
# by the head angle A like the hair and drawn as the convex outline of its rings; the camera looks a little down (HAT_TILT),
# so a ring's front dips. Brim, visor, ribbon, fur band, ear flaps and a side cap's crease are drawn on the same solid, so
# a hat stays on the head at every angle without key drawings. RM_CHARHAT_OLD=1 = cast "hat" ignored on charfmt figures.
HAT_TILT = .14


def _hull(pts):
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in pts))
    if len(pts) < 3: return pts
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def _poly(pts):
    q = skia.Path(); q.moveTo(*pts[0])
    for p in pts[1:]: q.lineTo(*p)
    q.close(); return q


class _Hat:
    def __init__(self, ch, T, head_pts, A):
        self.F = Frame(ch, head_pts, A); self.T = T; self.ca, self.sa = math.cos(math.radians(A)), math.sin(math.radians(A))
        self.rows = sorted(T['crown'], key=lambda r: r[0])

    def radii(self, y):
        R = self.rows
        if y <= R[0][0]: return R[0][1], R[0][2]
        for a, b in zip(R, R[1:]):
            if y <= b[0]:
                u = (y - a[0]) / max(1e-6, b[0] - a[0]); return a[1] + u * (b[1] - a[1]), a[2] + u * (b[2] - a[2])
        return R[-1][1], R[-1][2]

    def P(self, phi, y, rf=None, rs=None, dz=0.0, dy=0.0):
        """screen point of the crown surface at phi (0 = the face), height y; dz pushes forward (visor), dy down"""
        if rf is None: rf, rs = self.radii(y)
        ph = math.radians(phi); X = rs * math.sin(ph); Z = rf * math.cos(ph) + dz
        Xc = X * self.ca + Z * self.sa; Zc = -X * self.sa + Z * self.ca
        F = self.F
        return (F.xm + F.hw * Xc, F.yc + F.R0 * (y + dy) + HAT_TILT * F.R0 * Zc), Zc

    def ring(self, y, lo=-180.0, hi=180.0, step=6.0, front_only=False, **kw):
        out = []
        n = max(2, int((hi - lo) / step) + 1)
        for i in range(n):
            phi = lo + (hi - lo) * i / (n - 1); p, z = self.P(phi, y, **kw)
            if not front_only or z > 0: out.append(p)
        return out


def hat(c, ch, T, head_pts, A, K):
    H = _Hat(ch, T, head_pts, A); col = ch['_col']; c1 = col.get('Ht', T.get('col', '#5a5650')); c2 = col.get('Ht2', T.get('col2', '#3a3a30'))
    band = float(T['band']); top = H.rows[0][0]
    ys = [top + (band - top) * i / 8.0 for i in range(9)]
    crown = _poly(_hull([p for y in ys for p in H.ring(y)]))
    def fill(path, colr): c.drawPath(path, _paint(colr)); c.drawPath(path, _paint(K, 3.0))
    if T.get('brim'):  # a brim all round, sloping down a little: behind the crown, its front over the forehead
        rf, rs = H.radii(band); b = float(T['brim'])
        fill(_poly(H.ring(band, rf=rf + b, rs=rs + b, dy=float(T.get('droop', .1)), step=4.0)), c2 if T.get('brim_col2') else c1)
    vis_ = None
    if T.get('peak'):  # the visor: front only, forward and dipping; behind the crown when the face turns away
        rf, rs = H.radii(band); pk = float(T['peak']); dr = float(T.get('droop', .1))
        inner = [H.P(phi, band, rf, rs)[0] for phi in range(-78, 79, 6)]
        outer = [H.P(phi, band, rf, rs, dz=pk * math.cos(math.radians(phi)) ** .6, dy=dr * math.cos(math.radians(phi)) ** .6)[0] for phi in range(78, -79, -6)]
        vis_ = _poly(inner + outer); vz_ = H.P(0.0, band, rf, rs)[1]
        if vz_ <= 0: fill(vis_, c2); vis_ = None
    fill(crown, c1)
    c.save(); c.clipPath(crown, doAntiAlias=True)
    for key_, colr_ in (('ribbon', col.get('Ht3', c2)), ('fur', c2)):  # 18. 12.: Ht3 = a uniform cap's own band colour (charfmt.get, uniform 'cap'); none = c2 as before
        if T.get(key_) is None: continue
        y1 = band - float(T[key_]) if key_ == 'ribbon' else float(T['fur'])
        lo_ = H.ring(band, front_only=True, step=4.0); hi_ = H.ring(y1, front_only=True, step=4.0)
        if len(lo_) > 2 and len(hi_) > 2:
            reg = _poly(lo_ + hi_[::-1]); c.drawPath(reg, _paint(colr_))
            c.drawPath(_poly(hi_ + hi_[::-1]), _paint(K, 2.0, .7))
    if T.get('crease'):  # a side cap: the ridge front to back over the top
        q = skia.Path(); pts_ = [H.P(phi, top + .06)[0] for phi in (0.0, 180.0)]
        q.moveTo(*pts_[0]); q.lineTo(*pts_[1]); c.drawPath(q, _paint(K, 2.4, .8))
    if col.get('Ht4'):  # 18. 12.: a uniform cap's piping round the widest ring of the crown (charfmt.get, uniform 'cap')
        y4_ = sorted(T['crown'], key=lambda r: r[0])[1][0]; r4_ = H.ring(y4_, front_only=True, step=4.0)
        if len(r4_) > 2: q4_ = skia.Path(); q4_.moveTo(*r4_[0]); [q4_.lineTo(*p_) for p_ in r4_[1:]]; c.drawPath(q4_, _paint(col['Ht4'], 5.0))
    c.restore(); c.drawPath(crown, _paint(K, 3.0))
    if vis_ is not None: fill(vis_, c2)
    if T.get('flaps'):  # ear flaps of a fur cap: the one turned to us over the cheek, the far one only past the head's outline
        fl = float(T['flaps'])
        for side in (-1.0, 1.0):
            ph0 = 90.0 * side; _, zc = H.P(ph0, band)
            if zc < -.35: continue
            a_, b_ = (ph0 - 32.0, ph0 + 32.0)
            up = [H.P(phi, band - .05)[0] for phi in range(int(a_), int(b_) + 1, 4)]
            dn = [H.P(phi, fl, *H.radii(band))[0] for phi in range(int(b_), int(a_) - 1, -4)]
            fill(_poly(up + dn), c2)
