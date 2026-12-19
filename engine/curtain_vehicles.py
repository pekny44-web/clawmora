"""Behind the Curtain (10. 12. 2026): period vehicles drawn from the user's references (postavy-vozidla/ref_vehicles, our own
generic designs - no brand, no badge, no plate text), traced into engine/data/vehicles.json by postavy-vozidla/vehicle_trace.py.

Props (ground props, origin = road under the middle, front = +x, real scale 400 units / m = the characters' scale):
    official_car (black sedan), truck (flatbed), van (delivery van), sidecar (motorcycle with sidecar), tractor, trolleybus,
    family_car (small two-door car; the older "small_car" stays as it was)
    "props": [{"icon": "truck", "x": 960, "y": 1050, "s": .8, "pop": false, "view": "side", "drive": {"from": -2600, "to": 0, "dur": 6}}]
o: view ("side" | "front" | "rear" | "34"), color (body colour, e.g. "#6E7050"; the traced tones are kept relative to it),
   drive / face / road / suspension (as small_car / tram: the wheels turn with the distance, the body rides on its springs),
   engine (idle shake), lit (lamps on).
Drawing: the traced outline is filled with ink, the traced areas (with their light / shadow tones) go on top - the gaps
between them are the drawing's lines. Side view wheels are separate and turn. RM_VEH_OFF=1 = the props draw nothing."""
import json, math, os
import numpy as np
import skia
from .kit import *
from . import curtain_props as CP
from .props import ICONS, GROUND

_D = None
_S = {}
NAMES = dict(official_car='sedan', truck='truck', van='van', sidecar='sidecar', tractor='tractor', trolleybus='trolleybus', family_car='small_car')
WHEELBASE = dict(sedan=2.8, truck=3.6, van=2.4, sidecar=1.4, tractor=2.0, trolleybus=5.6, small_car=2.3)  # (the raw traces, RM_VEHSTYLE_OLD=1)

# 11. 12. 2026 (user: "redraw them more loosely", not near 1:1 to the references): every vehicle is re-proportioned to the
# real dimensions of a typical vehicle of its class in the period (length, wheelbase, height, width; sources in
# references/vehicles.md) and gets its own body proportions (belt line / greenhouse), so the outline no longer follows the
# reference. L, WB, W = metres; v = height knots above the wheel tops (traced m -> drawn m), above the last knot and below
# the wheel tops everything scales with the length (the wheels stay round). glass = the traced glass tones (people sit behind
# them). spoked = wheels drawn by the engine (traced side coords: x, y, r), they turn.
STYLE = {
    'small_car': dict(L=3.56, WB=2.02, W=1.51, seats=4, v=[(1.00, .90), (1.48, 1.44)], glass=[(228, 229, 229)]),             # Trabant 601 class
    'sedan': dict(L=4.80, WB=2.70, W=1.85, seats=5, v=[(1.04, 1.02), (1.58, 1.60)], glass=[(96, 106, 111), (146, 147, 135)]),  # GAZ-21 class
    'truck': dict(L=5.72, WB=3.30, W=2.28, seats=2, v=[(1.86, 1.55), (2.61, 2.13)], glass=[(225, 224, 220), (133, 140, 142)]), # GAZ-51 class
    'van': dict(L=4.40, WB=2.40, W=1.80, seats=2, v=[(1.47, 1.22), (2.30, 1.95)], glass=[(194, 193, 180), (197, 197, 190)]),   # Barkas B 1000 class (bonneted here)
    'sidecar': dict(L=2.50, WB=1.47, W=1.65, v=[(1.14, 1.08)], spoked=[(-315.0, -133.0, 133.0), (271.0, -133.0, 133.0)], seats=2,
                    ride=[(-150.0, -335.0, -120.0), (75.0, -150.0, -115.0)], tub=(-140.0, 300.0, -290.0, -150.0),
                    # 12. 12.: riders in the other views (drawn coords: rider (x, seat), passenger (x, seat), the tub edge that hides him)
                    ride_v=dict(front=((-179.0, -320.0), (129.0, -208.0 if os.environ.get('RM_SIDECARSEAT_OLD') == '1' else -148.0), -416.0),
                                rear=((-176.0, -320.0), (124.0, -208.0 if os.environ.get('RM_SIDECARSEAT_OLD') == '1' else -148.0), -418.0),
                                # 8. 12. 2026 (open point): the passenger sat ~60 higher from the front / rear than from the side and 3/4 (his
                                # head above the rider's shoulder line); now the 3/4 seat (-148): the same head height in every view
                                **{'34': ((-125.0, -320.0), (95.0, -148.0), -306.0)})),
    # rider on the saddle (x, seat, footpeg), passenger in the tub beside him (user 11. 12.: the sidecar sits beside the rider); tub = the
    # sidecar body behind the bike (x0, x1, rim, bottom) - the reference shows only its nose past the front wheel  # Ural / M-72 class
    'tractor': dict(L=3.20, WB=1.90, W=1.82, seats=1, v=[(1.40, 1.28), (2.15, 2.30)], glass=[(222, 222, 222)]),               # Zetor 25 class + cab
    'trolleybus': dict(L=11.0, WB=5.40, W=2.50, v=[(2.14, 1.78), (3.64, 3.02)], glass=[(221, 221, 221)], glass_below=3.3, driver_door=True),  # Skoda 9Tr class
}


def _herm(xk, yk, dk):
    """Monotone-ish cubic Hermite map through the knots, straight lines (end slopes) outside."""
    xk = np.asarray(xk, float); yk = np.asarray(yk, float); dk = np.asarray(dk, float)
    def f(x):
        x = np.asarray(x, float); out = np.empty_like(x)
        lo = x <= xk[0]; hi = x >= xk[-1]
        out[lo] = yk[0] + (x[lo] - xk[0]) * dk[0]; out[hi] = yk[-1] + (x[hi] - xk[-1]) * dk[-1]
        m = ~(lo | hi)
        if m.any():
            i = np.clip(np.searchsorted(xk, x[m]) - 1, 0, len(xk) - 2); h = xk[i + 1] - xk[i]; u = (x[m] - xk[i]) / h
            h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
            out[m] = h00 * yk[i] + h10 * h * dk[i] + h01 * yk[i + 1] + h11 * h * dk[i + 1]
        return out
    return f


def _knots(xk, yk, fixed):
    """Slopes at the knots: the fixed ones as given, the others the mean of the neighbouring segments."""
    sl = [(yk[i + 1] - yk[i]) / (xk[i + 1] - xk[i]) for i in range(len(xk) - 1)]
    d = []
    for i in range(len(xk)):
        if fixed.get(i) is not None: d.append(fixed[i])
        elif i == 0: d.append(sl[0])
        elif i == len(xk) - 1: d.append(sl[-1])
        else: d.append(.5 * (sl[i - 1] + sl[i]))
    return d


def _chaikin(p, cut=10.0):
    """One corner-cutting pass, at most cut units (~2.5 cm) from each corner: the traced polygons get the engine's own soft
    hand (no pixel-exact corners of the reference) and big panels keep their shape."""
    if len(p) < 4: return p
    q = []
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        ln = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0; f = min(.25, cut / ln)
        q.append([round(a[0] + (b[0] - a[0]) * f, 1), round(a[1] + (b[1] - a[1]) * f, 1)])
        if f < .25: q.append([round(b[0] - (b[0] - a[0]) * f, 1), round(b[1] - (b[1] - a[1]) * f, 1)])
        else: q.append([round(a[0] + (b[0] - a[0]) * .75, 1), round(a[1] + (b[1] - a[1]) * .75, 1)])
    return q


def _style(name, R):
    """The traced vehicle (R) -> the drawn one: real proportions + own body proportions + softened lines."""
    S = STYLE[name]; out = dict(R); kL = S['L'] / R['length_m']
    sv = R['side']; ws = sv['wheels']
    hw = max([2 * max(w['r']) for w in ws] or [0.0])
    hk, tk = [0.0], [0.0]
    if hw > 0: hk.append(hw); tk.append(hw * kL)
    for a, b in S.get('v', []):
        if a * 400 > hk[-1] + 1: hk.append(a * 400); tk.append(b * 400)
    fy = _herm(hk, tk, _knots(hk, tk, {0: kL, 1: kL} if hw > 0 else {0: kL}) if len(hk) > 1 else [kL])
    if len(hk) == 1: fy = lambda h: np.asarray(h, float) * kL
    Y = lambda y: -fy(-np.asarray(y, float))
    out['_k'] = kL
    for view in ('side', 'front', 'rear', '34'):
        V = R[view]; N = dict(V)
        if view == 'side' and len(ws) >= 2:
            xr, xf = sorted(w['c'][0] for w in ws)[:1][0], sorted(w['c'][0] for w in ws)[-1]
            xs = [q[0] for o in V['outline'] for q in o]; x0, x1 = min(xs), max(xs)
            Lt, WBt = S['L'] * 400, S['WB'] * 400; ko = (Lt - WBt) / ((xr - x0) + (x1 - xf))
            xk = [x0, xr, xf, x1]; X0 = -Lt / 2; yk = [X0, X0 + (xr - x0) * ko, X0 + (xr - x0) * ko + WBt, Lt / 2]
            fx = _herm(xk, yk, _knots(xk, yk, {1: kL, 2: kL}))
            if (np.diff(fx(np.linspace(x0 - 50, x1 + 50, 400))) <= 0).any(): fx = _herm(xk, yk, _knots(xk, yk, {}))
        elif view in ('front', 'rear'):
            kx = S.get('W', V['w'] / 400 * kL) * 400 / V['w']; fx = lambda x, k_=kx: np.asarray(x, float) * k_
        else:
            fx = lambda x: np.asarray(x, float) * kL
        def T(pts):
            a = np.asarray(pts, float)
            if len(a) == 0: return []
            return np.round(np.stack([fx(a[:, 0]), Y(a[:, 1])], 1), 1).tolist()
        whs = V['wheels'] if view == 'side' else []
        nw = []
        for w in whs:
            c_ = [float(fx(np.array([w['c'][0]]))[0]), float(Y(np.array([w['c'][1]]))[0])]
            nw.append(dict(c=c_, r=[w['r'][0] * kL, w['r'][1] * kL], c0=w['c']))
        def TW(pts, wi):  # a wheel's own areas: moved with its centre, scaled evenly (stays round)
            w = nw[wi]; c0 = w['c0']
            return [[round(w['c'][0] + (q[0] - c0[0]) * kL, 1), round(w['c'][1] + (q[1] - c0[1]) * kL, 1)] for q in pts]
        regs = []
        for r in V['regions']:
            wi = r['w'] if 0 <= r['w'] < len(nw) else -1
            tf = (lambda p_, wi_=wi: TW(p_, wi_)) if wi >= 0 else T
            regs.append(dict(r, p=_chaikin(tf(r['p'])), s=[dict(sb, p=_chaikin(tf(sb['p']))) for sb in r.get('s', [])]))
        N['regions'] = regs; N['outline'] = [_chaikin(T(o)) for o in V['outline']]
        N['wheels'] = [dict(c=w['c'], r=w['r']) for w in nw]
        ys_ = [q[1] for o in N['outline'] for q in o]; xs_ = [q[0] for o in N['outline'] for q in o]
        N['w'] = round(max(xs_) - min(xs_), 1); N['h'] = round(-min(ys_), 1)
        if view == 'side' and S.get('spoked'):
            N['spoked'] = [dict(c=[float(fx(np.array([x]))[0]), float(Y(np.array([y]))[0])], r=r * kL) for x, y, r in S['spoked']]
            for rg in N['regions']:  # the traced areas wholly inside a wheel (tyre, spokes, drum) give way to the turning wheel
                rg['sk'] = any(all(math.hypot(q[0] - w['c'][0], q[1] - w['c'][1]) < w['r'] * 1.04 for q in rg['p']) for w in N['spoked'])
        if S.get('ride') and view == 'side':
            N['ride'] = [(float(fx(np.array([x]))[0]), float(Y(np.array([y]))[0]), float(Y(np.array([f]))[0])) for x, y, f in S['ride']]
            if S.get('tub'):
                a_, b_, t_, u_ = S['tub']; N['tub'] = [float(fx(np.array([a_]))[0]), float(fx(np.array([b_]))[0]), float(Y(np.array([t_]))[0]), float(Y(np.array([u_]))[0])]
        if S.get('glass'):  # 11. 12.: the glass areas (people sit behind them)
            G_ = S['glass']; lim = S.get('glass_below', 99.0) * 400
            for rg in N['regions']:
                ys__ = [q[1] for q in rg['p']]
                hh_ = N['h']; cy_ = -(min(ys__) + max(ys__)) / 2
                rg['g'] = (rg['w'] < 0 and rg['a'] > 600 and -min(ys__) < lim and cy_ > .45 * hh_
                           and any(max(abs(rg['c'][i] - g[i]) for i in range(3)) < 7 for g in G_))
        out[view] = N
    out['length_m'] = S['L']
    return out


def data(name=None):
    global _D
    if _D is None: _D = json.load(open(os.path.join(os.path.dirname(__file__), 'data', 'vehicles.json')))
    if name is None: return _D
    if os.environ.get('RM_VEHSTYLE_OLD') == '1' or name not in STYLE: return _D[name]
    if name not in _S: _S[name] = _style(name, _D[name])
    return _S[name]


def _path(pts):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    p.close(); return p


def _tone(cl, body, tgt):
    """Keep a traced tone relative to the traced body colour, moved onto the requested body colour (only tones close in hue)."""
    if tgt is None: return skia.Color(*cl)
    d = max(abs(cl[i] - body[i]) for i in range(3)); lb = sum(body) / 3 or 1.0
    if d > 42: return skia.Color(*cl)  # (the grey tyres stay grey)
    k = (sum(cl) / 3) / lb
    tr, tg, tb = [int(tgt[i:i + 2], 16) for i in (1, 3, 5)]
    return skia.Color(*(max(0, min(255, int(v * k))) for v in (tr, tg, tb)))


def _region(c, r, body, tgt, ink_):
    if r.get('w', -1) >= 0: tgt = None  # wheels keep their own tones
    pa = _path(r['p']); c.drawPath(pa, skia.Paint(Color=_tone(r['c'], body, tgt), AntiAlias=True))
    if r.get('s'):
        c.save(); c.clipPath(pa, doAntiAlias=True)
        for sb in r['s']: c.drawPath(_path(sb['p']), skia.Paint(Color=_tone(sb['c'], body, tgt), AntiAlias=True))
        c.restore()


def _spoked(c, w, ang, ink_):
    """11. 12.: a wire-spoked motorcycle wheel drawn by the engine (the traced one was many small areas that could not turn)."""
    cx, cy = w['c']; r = w['r']
    c.drawCircle(cx, cy, r, skia.Paint(Color=ink_, AntiAlias=True))
    c.drawCircle(cx, cy, r * .93, skia.Paint(Color=skia.Color(76, 84, 92), AntiAlias=True))      # tyre
    c.drawCircle(cx, cy, r * .74, skia.Paint(Color=ink_, AntiAlias=True))
    c.drawCircle(cx, cy, r * .71, skia.Paint(Color=skia.Color(186, 190, 194), AntiAlias=True))   # rim
    c.drawCircle(cx, cy, r * .64, skia.Paint(Color=skia.Color(214, 217, 220), AntiAlias=True))   # light seen through the spokes
    sp = skia.Paint(Color=skia.Color(60, 66, 74), AntiAlias=True, StrokeWidth=max(1.5, r * .022), Style=skia.Paint.kStroke_Style)
    for k in range(18):  # crossed (tangential) spokes: rim -> hub flange, alternating sides
        a = ang + k * math.pi / 9; b = a + (.5 if k % 2 else -.5)
        c.drawLine(cx + r * .66 * math.cos(a), cy + r * .66 * math.sin(a), cx + r * .2 * math.cos(b), cy + r * .2 * math.sin(b), sp)
    c.drawCircle(cx, cy, r * .27, skia.Paint(Color=ink_, AntiAlias=True))
    c.drawCircle(cx, cy, r * .24, skia.Paint(Color=skia.Color(130, 136, 140), AntiAlias=True))    # brake drum
    c.drawCircle(cx + r * .1 * math.cos(ang), cy + r * .1 * math.sin(ang), r * .05, skia.Paint(Color=ink_, AntiAlias=True))  # axle nut (shows the turn)


def _look(cid):
    from . import render as R_
    from . import kit as KT_
    lk = ((R_._G.get('cast') or {}).get(cid) or {}) if isinstance(cid, str) else cid
    if not isinstance(lk, dict): lk = getattr(lk, 'look', None) or {}
    return KT_.make_look(lk) if lk else None


def _glass(V):
    """Glass areas of a view -> list of (path, bbox, region)."""
    out = []
    for r in V['regions']:
        if r.get('g'):
            xs = [q[0] for q in r['p']]; ys = [q[1] for q in r['p']]
            out.append((_path(r['p']), (min(xs), min(ys), max(xs), max(ys)), r))
    return out


def _occupants(c, t, o, V, view, moving, body, tgt):
    """11. 12.: driver + passengers (cast ids) seen through the glass. Side: seated in profile (hips on the seat, arms
    forward to the wheel), one per window from the front; front / rear / 3/4: head and shoulders in the windscreen, driver
    on the left-hand-drive side. Clipped to the glass, then the glass goes back over them, a little see-through, with a
    highlight. o: driver, passengers (list), look ("ahead" default | "camera" = faces turn to us in side view)."""
    from . import kit as KT_
    ids = ([o['driver']] if o.get('driver') else []) + list(o.get('passengers') or [])
    ids = ids[:STYLE.get(o.get('_vname'), {}).get('seats', 99)]
    if not ids: return
    G = _glass(V)
    if not G: return
    big = max(g[1][2] - g[1][0] for g in G)
    seats = []
    if view == 'side':
        side = sorted([g for g in G if g[1][2] - g[1][0] > .6 * big], key=lambda g: -(g[1][0] + g[1][2]))  # door windows, front first (not the raked windscreen / back light)
        ids_ = list(ids)
        if o.get('driver') and STYLE.get(o.get('_vname'), {}).get('driver_door') and side and os.environ.get('RM_TBDRIVER_OLD') != '1':
            # 12. 12.: the trolleybus driver sits up front across the aisle from the front door: seen through its glass (the
            # tall narrow panes ahead of the first side window), not in the first passenger window
            fx_ = side[0][1][2]; sh_ = side[0][1][3] - side[0][1][1]
            dg = [g for g in G if g[1][0] >= fx_ - 5 and g[1][3] - g[1][1] > .9 * sh_ and g[1][2] - g[1][0] < .6 * big]
            if dg:
                bx0 = min(g[1][0] for g in dg); bx1 = max(g[1][2] for g in dg); by0 = min(g[1][1] for g in dg); by1 = max(g[1][3] for g in dg)
                seats.append((ids_.pop(0), (bx0 + bx1) / 2 + .05 * (bx1 - bx0), by0 + (by1 - by0) * .42, 'side'))
        for i, cid in enumerate(ids_):
            if i >= len(side): break
            x0, y0, x1, y1 = side[i][1]; hd = y0 + (y1 - y0) * .45         # head centre a little above the window's middle
            seats.append((cid, (x0 + x1) / 2 + 30, hd, 'side'))
    else:
        x0 = min(g[1][0] for g in G); x1 = max(g[1][2] for g in G); y0 = min(g[1][1] for g in G); y1 = max(g[1][3] for g in G)
        if view == '34':
            g0 = max(G, key=lambda g: (g[1][2] - g[1][0]) * (g[1][3] - g[1][1])); x0, y0, x1, y1 = g0[1]
        wd = x1 - x0; hd = y0 + (y1 - y0) * .5
        sgn = {'front': 1, 'rear': -1, '34': 1}[view]                     # LHD: the driver is on our right from the front
        offs = [.26 * sgn, -.26 * sgn] if wd > 320 else [0.0]
        for i, cid in enumerate(ids[:len(offs)]):
            seats.append((cid, (x0 + x1) / 2 + offs[i] * wd, hd, view))
    if not seats: return
    clip = skia.Path()
    for g in G: clip.addPath(g[0])
    c.save(); c.clipPath(clip, doAntiAlias=True)
    for gp, bb, r in G:  # the cabin's dark inside behind the people
        c.drawPath(gp, skia.Paint(Color=skia.Color(58, 62, 68), AntiAlias=True))
    for i, (cid, x, hy, vw) in enumerate(seats):
        lk = _look(cid)
        if lk is None: continue
        br = math.sin(t * 2 * math.pi / 4.2 + i * 1.3); bump = (1.5 * math.sin(t * 2 * math.pi * 3.1 + i)) if moving else 0.0
        s_ = 1.0
        if vw == 'side':
            fc = .35 if o.get('look') == 'camera' else 1.0; v_ = 'front' if o.get('look') == 'camera' else 'profile'
            y_ = hy - KT_.head_cy(lk) * s_ + bump
            KT_.draw_char(c, x, y_, s_, lk, face=fc, view=v_, arms=('table', 'table'), eyes='dot', mouth='flat', breath=br, emotion='calm')
            if i == 0 and o.get('driver') and os.environ.get('RM_WHEEL_OLD') != '1':  # 12. 12.: the steering wheel in front of the driver
                # seen nearly edge-on from the side: a tilted dark ring, its top above the belt line (the rim, then the column)
                bus_ = STYLE.get(o.get('_vname'), {}).get('driver_door'); rw_ = 70.0 if bus_ else 46.0
                wx_, wy_ = x + (72.0 if not bus_ else 80.0), hy + (95.0 if not bus_ else 150.0) + bump
                c.save(); c.translate(wx_, wy_); c.rotate(-62.0 if bus_ else -32.0)
                ink_w = skia.Color(30, 32, 38)
                c.drawLine(0, 0, 0, rw_ * 1.9, skia.Paint(Color=ink_w, AntiAlias=True, StrokeWidth=9, StrokeCap=skia.Paint.kRound_Cap))  # column
                c.drawOval(skia.Rect(-14, -rw_, 14, rw_), skia.Paint(Color=ink_w, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=9))
                c.restore()
        else:
            fc = {'front': 0.0, 'rear': 0.0, '34': .6}[vw]
            y_ = hy - KT_.head_cy(lk) * s_ + bump
            KT_.draw_char(c, x, y_, s_, lk, face=fc, view='back' if vw == 'rear' else 'front', arms=('table', 'table'), eyes='dot', mouth='flat', breath=br, emotion='calm')
    c.restore()
    for gp, bb, r in G:  # the glass back over them: its own tone, see-through, and one soft highlight
        c.drawPath(gp, skia.Paint(Color=_tone(r['c'], body, None), Alpha=72, AntiAlias=True))
        c.save(); c.clipPath(gp, doAntiAlias=True)
        x0, y0, x1, y1 = bb; hl = skia.Path(); w_ = x1 - x0
        hl.moveTo(x0 + .55 * w_, y0); hl.lineTo(x0 + .75 * w_, y0); hl.lineTo(x0 + .45 * w_, y1); hl.lineTo(x0 + .25 * w_, y1); hl.close()
        c.drawPath(hl, skia.Paint(Color=skia.Color(255, 255, 255), Alpha=46, AntiAlias=True)); c.restore()


def _riders(c, t, o, V, moving, which):
    """11. 12.: motorcycle with sidecar, side view: the rider seated on the saddle (feet on the pegs, hands forward on the
    bars), the passenger seated in the tub. o: driver (rider), passengers[0] (in the sidecar)."""
    from . import kit as KT_
    ids = [o.get('driver')] + list(o.get('passengers') or [None])
    for i in which:
        if i >= len(ids) or not ids[i] or i >= len(V['ride']): continue
        lk = _look(ids[i])
        if lk is None: continue
        x, sy, fy = V['ride'][i]
        y_ = sy + (KT_.hip_h(lk) - KT_.rig_geo(lk)[2] - 8)
        br = math.sin(t * 2 * math.pi / 4.2 + i); bump = (1.4 * math.sin(t * 2 * math.pi * 3.3 + i)) if moving else 0.0
        c.save(); c.translate(0, bump)
        if i == 1:  # in the tub: his lap, knees and feet are under the tub's front cowl (nothing forward of his chest shows)
            c.save(); c.clipRect(skia.Rect(-1e4, -1e4, x + 62, 1e4), doAntiAlias=True)
        KT_.draw_char(c, x, y_, 1.0, lk, face=1, view='profile', sit=max(10.0, fy - sy), arms=('table', 'table') if i == 0 else ('down', 'down'),
                      eyes='dot', mouth='flat', breath=br, emotion='calm')
        if i == 1: c.restore()
        c.restore()
    if 1 in which and V.get('tub'):  # 11. 12.: the sidecar body beside the bike, in front of the passenger, behind the bike
        x0, x1, ty, by = V['tub']; ink_ = skia.Color(*V['ink'])
        tb = skia.Path(); r_ = (by - ty) * .5
        tb.moveTo(x1, ty); tb.lineTo(x0 + r_, ty); tb.quadTo(x0 - r_ * .2, ty, x0 - r_ * .2, ty + r_)
        tb.quadTo(x0 - r_ * .2, by, x0 + r_ * .8, by); tb.lineTo(x1, by); tb.close()
        c.drawPath(tb, skia.Paint(Color=skia.Color(88, 98, 107), AntiAlias=True))
        c.save(); c.clipPath(tb, doAntiAlias=True)
        c.drawRect(skia.Rect(x0 - 50, ty, x1, ty + 14), skia.Paint(Color=skia.Color(151, 151, 131), AntiAlias=True))   # the rim
        c.drawRect(skia.Rect(x0 - 50, ty + (by - ty) * .62, x1, by), skia.Paint(Color=skia.Color(76, 86, 95), AntiAlias=True))  # shade low on the side
        c.restore()
        c.drawPath(tb, skia.Paint(Color=ink_, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=6))


def _riders_v(c, t, o, V, view, moving, which):
    """12. 12.: motorcycle with sidecar seen from the front, rear or 3/4. The rider sits behind the headlamp and bars (front,
    3/4: drawn first, the bike over him) or with his back to us over the bars (rear: drawn after, his hips hidden by the
    saddle). The passenger sits in the tub: only what rises above its edge shows (front: the nose, rear: the seat back,
    3/4: through the windscreen, which goes back over him). which: 'pre' (before the bike) | 'post'."""
    from . import kit as KT_
    R_ = (STYLE['sidecar'].get('ride_v') or {}).get(view)
    if not R_: return
    ids = [o.get('driver')] + list(o.get('passengers') or [None])
    vw = 'back' if view == 'rear' else 'front'; fc = {'front': 0.0, 'rear': 0.0, '34': -.55}[view]
    for i in (0, 1):
        if i >= len(ids) or not ids[i]: continue
        pre = (i == 0 and view != 'rear')
        if (which == 'pre') != pre: continue
        lk = _look(ids[i])
        if lk is None: continue
        (x, sy) = R_[i]
        y_ = sy + (KT_.hip_h(lk) - KT_.rig_geo(lk)[2] - 8)
        br = math.sin(t * 2 * math.pi / 4.2 + i); bump = (1.4 * math.sin(t * 2 * math.pi * 3.3 + i)) if moving else 0.0
        c.save(); c.translate(0, bump)
        cut = R_[2] if i == 1 else (sy - 5 if view == 'rear' else -270.0)  # rider: the saddle hides his hips from behind; from the front / 3/4 the tank and engine hide his legs
        if cut is not None: c.clipRect(skia.Rect(-1e4, -1e4, 1e4, cut), doAntiAlias=True)
        KT_.draw_char(c, x, y_, 1.0, lk, face=fc, view=vw, sit=200.0 if i == 0 else 40.0,
                      arms=('bars', 'bars') if i == 0 else ('down', 'down'), eyes='dot', mouth='flat', breath=br, emotion='calm')
        c.restore()
    if which == 'post' and view == '34' and len(ids) > 1 and ids[1]:  # the tub's windscreen back over the passenger, see-through
        for r in V['regions']:
            if r['w'] < 0 and min(r['c']) > 200 and r['a'] > 2000:
                c.drawPath(_path(r['p']), skia.Paint(Color=skia.Color(*r['c']), Alpha=80, AntiAlias=True))


def draw_vehicle(c, t, o, name):
    """12. 12.: the sidecar's front view is mirrored - the Ural / M-72 tub is on the rider's right, so on our left from the
    front (the trace had it on our right; the rear and 3/4 views were right). RM_SIDECAR_FRONT_OLD=1 = as traced."""
    flip = (name == 'sidecar' and o.get('view') == 'front' and os.environ.get('RM_VEHSTYLE_OLD') != '1'
            and os.environ.get('RM_SIDECAR_FRONT_OLD') != '1')
    c.save()
    if flip: c.scale(-1, 1)
    try: _draw_vehicle(c, t, o, name)
    finally: c.restore()


def _draw_vehicle(c, t, o, name):
    if os.environ.get('RM_VEH_OFF') == '1': return
    D = data(name); view = o.get('view', 'side'); V = D.get(view) or D['side']
    tgt = o.get('color'); body = D['body']
    moving, dist = CP._drive(c, t, o, 1.0)
    if o.get('engine', bool(o.get('drive'))):
        c.translate(0, 1.4 * math.sin(t * 2 * math.pi * 9) + (1.2 * math.sin(t * 2 * math.pi * 1.6) if moving else 0))
    w2 = V['w'] / 2
    c.drawOval(skia.Rect(-w2 - 30, -18, w2 + 30, 18), fp((0, 0, 0), 80, blur=14))  # contact shadow
    ink_ = skia.Color(*V['ink'])
    whs = V['wheels'] if view == 'side' else []
    pt_, hv_ = CP.suspension(o, t, wheelbase=(STYLE[name]['WB'] if name in STYLE and os.environ.get('RM_VEHSTYLE_OLD') != '1' else WHEELBASE.get(name, 2.5))) if view == 'side' else (0.0, 0.0)
    ay_ = sum(w['c'][1] for w in whs) / len(whs) if whs else -V['h'] * .2
    c.save(); c.translate(0, -hv_ * 400.0); c.rotate(pt_ * .45, 0, ay_)  # the body pitches about the axle line (a whole-body pitch moved the arches off the wheels)
    if V.get('ride') and os.environ.get('RM_VEHPEOPLE_OFF') != '1':  # 11. 12.: the sidecar passenger sits in the tub, behind the bike (all of it drawn over him)
        _riders(c, t, o, V, moving, which=(1,))
    rv_ = (name == 'sidecar' and view != 'side' and os.environ.get('RM_VEHPEOPLE_OFF') != '1' and os.environ.get('RM_VEHSTYLE_OLD') != '1')
    if rv_: _riders_v(c, t, o, V, view, moving, 'pre')
    for ol in V['outline']: c.drawPath(_path(ol), skia.Paint(Color=ink_, AntiAlias=True))
    spk = V.get('spoked') if view == 'side' else None
    if spk:  # 11. 12.: the motorcycle's wheels turn (drawn by the engine, under the frame, fork, exhaust and mudguards)
        c.restore()  # wheels stay on the road (the body above pitches on its springs)
        for w in spk: _spoked(c, w, (dist / max(1.0, w['r'])), ink_)
        c.save(); c.translate(0, -hv_ * 400.0); c.rotate(pt_ * .45, 0, ay_)
    for r in V['regions']:
        if r['w'] >= 0 and r['w'] < len(whs): continue
        if spk and r.get('sk'): continue
        _region(c, r, body, tgt, ink_)
    if os.environ.get('RM_VEHPEOPLE_OFF') != '1':
        o['_vname'] = name
        if V.get('ride'): _riders(c, t, o, V, moving, which=(0,))  # the rider straddles the bike: drawn over it
        elif rv_: _riders_v(c, t, o, V, view, moving, 'post')
        else: _occupants(c, t, o, V, view, moving, body, tgt)
    if o.get('lit'):
        for r in V['regions']:
            if r['w'] < 0 and min(r['c']) > 200 and r['a'] < V['h'] * V['h'] * .02:
                c.drawPath(_path(r['p']), skia.Paint(Color=skia.Color(255, 226, 150), AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6)))
    c.restore()
    for wi, w in enumerate(whs):  # the wheels stay on the road and turn: angle = distance / radius
        cx, cy = w['c']; rr = max(w['r'])
        c.save(); c.translate(cx, cy); c.rotate(math.degrees(dist / max(1.0, rr)) * (1 if o.get('face', 1) != -1 else 1)); c.translate(-cx, -cy)
        c.drawCircle(cx, cy, rr * 1.02, skia.Paint(Color=ink_, AntiAlias=True))
        for r in V['regions']:
            if r['w'] == wi: _region(c, r, body, tgt, ink_)
        c.restore()


def _mk(nm):
    def ic(c, t, o): draw_vehicle(c, t, o, NAMES[nm])
    ic.__name__ = 'ic_' + nm; return ic


for _n in NAMES:
    ICONS[_n] = _mk(_n); GROUND.add(_n)
