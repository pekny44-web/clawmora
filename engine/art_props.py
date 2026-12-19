"""P14 (5. 12. 2026): code-drawn props in an `art` shot, placed by real height and sorted in depth with the rig characters.

Item in an art shot:  {"code": "qz", "x": 900, "ground_y": 900, "part": "dome", ...}
  - no assets.json entry; the scale comes from the plate (px per metre at ground_y), like a rig character
  - `depth`, `par`, `at` / `until`, `move` work as for cut-out items
Drawn in metres (origin = centre of the base on the ground, y up = negative), outline 0.015 m = the rig's LW at 1.7 m / 680 px,
flat fills + soft cel shadow on the side away from the light (`light`: 1 = light from the left, -1 = from the right).

qz  - Albanian QZ bunker (ep. 5). Sizes from the episode fact sheet (rezie D): dome outer diameter 3 m, cylinder inner 1.8 m,
      walls ~0.3 m, height ~2.1 m in all. Fields:
      part   "dome" (cast concrete cap with slit) | "mould" (steel bowl, upside down) | "unit" (dome on its cylinder) | "sunk" (dome in the ground)
      turn   slit direction in degrees around the vertical axis (0 = facing the camera; 90 = slit at the right edge, hidden behind at 180)
      turn_to, turn_at, turn_dur   the slit turns (a worker rotates the dome)
      lift   metres above the ground (hanging from the crane hook); lift_to, lift_at, lift_dur lower or raise it
      hook   true = cable, hook and four chains up out of the frame; sway = swing in degrees (default 1.2 while hanging)
      wet    0..1 fresh concrete: darker, moving sheen
      seam   true (default) = the mould seam along the rim
      thumb  true = a thumbprint in the rim (visible only in big sizes)
      tone   brightness (1 = as drawn)
"""
def FPS_():
    from .kit import FPS
    return FPS
import math
import skia
from .kit import INK, LW, hx, shade, K, ease, lerp

M_LW = LW / 400.0  # 6 px at 400 px/m (the rig's 1.7 m = 680 px)
CONCRETE = "#A3A49C"; CONCRETE_WET = "#7F817C"; STEEL = "#5C6466"; SLIT = "#1C1D20"; EARTH = "#6B6550"


def _ink(w=M_LW, a=255):
    return skia.Paint(Color=skia.Color(INK[0], INK[1], INK[2], a), Style=skia.Paint.kStroke_Style, StrokeWidth=w, AntiAlias=True,
                      StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kRound_Cap)


def _fill(col, a=255, blur=0.0):
    p = skia.Paint(Color=hx(col, a), AntiAlias=True)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def _cue(shot, v, default):
    if v is None: return default
    try: return shot.cue(v, 0.0)
    except Exception: return default


def _anim(shot, it, key, t, default):
    v0 = float(it.get(key, default))
    if it.get(key + "_to") is None: return v0
    t0 = _cue(shot, it.get(key + "_at"), shot.t0); d = float(it.get(key + "_dur", 2.0))
    return lerp(v0, float(it[key + "_to"]), ease(K(t, t0, d)))


# ---------------------------------------------------------------- QZ bunker
R_DOME = 1.5; H_DOME = 1.25; R_CYL = 1.2; H_CYL = 0.95; ELL = .17  # base ellipse: minor / major (camera slightly above)


def _cap_path(R, H, e):
    p = skia.Path(); p.moveTo(-R, 0)
    p.cubicTo(-R, -H * .78, -R * .56, -H, 0, -H); p.cubicTo(R * .56, -H, R, -H * .78, R, 0)
    p.arcTo(skia.Rect(-R, -R * e, R, R * e), 0, 180, False); p.close(); return p


def _front_arc(R, e, y, a0=0, a1=180):
    """points of the front half of an ellipse at height y (angles in degrees, 0 = right edge)"""
    return [(R * math.cos(math.radians(a)), y + R * e * math.sin(math.radians(a))) for a in range(int(a0), int(a1) + 1, 6)]


def _polyline(pts):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    return p


def _dome(c, t, it, light, wet, steel=False, slit_deg=0.0, seam=True, thumb=False, tone=1.0):
    R, H, e = R_DOME, H_DOME, ELL
    base = STEEL if steel else (CONCRETE_WET if wet > .5 else CONCRETE)
    base = shade(base, tone) if abs(tone - 1) > 1e-3 else base
    body = _cap_path(R, H, e)
    c.drawPath(body, _fill(base))
    # soft cel shadow on the side away from the light
    c.save(); c.clipPath(body, skia.ClipOp.kIntersect, True)
    sh = skia.Path(); sx = light * R * 1.45  # the shadow sits on the side away from the light (light 1 = from the left)
    sh.addOval(skia.Rect(sx - R * 1.0, -H * 1.35, sx + R * 1.0, R * e + .3))
    c.drawPath(sh, _fill(shade(base, .78), 255, blur=.05))
    # lit crown
    c.drawOval(skia.Rect(-R * .55 + light * -R * .25, -H * 1.02, R * .25 + light * -R * .25, -H * .62), _fill(shade(base, 1.12), 140, blur=.12))
    if steel:  # bolted segments: vertical seams following the curve + rivets, a flanged rim
        for a in (35, 70, 110, 145):
            x = R * math.cos(math.radians(a)) * .98
            k = x / R; q = skia.Path(); q.moveTo(x * .18, -H * .98); q.quadTo(x * .82, -H * (1 - .55 * k * k), x, R * e * math.sin(math.radians(a)) - .04)
            c.drawPath(q, _ink(M_LW * .6, 235))
            for u in (.25, .5, .75):
                bx = lerp(x * .18, x, u); by = lerp(-H * .98, R * e * math.sin(math.radians(a)) - .04, u) - .1 * math.sin(math.pi * u) * H * .3
                c.drawCircle(bx + .05, by, .022, _fill(shade(base, 1.25)))
    if wet > 0:  # moving sheen on fresh concrete
        ph = (t * .35) % 1.0
        for k, (u, w) in enumerate(((.3, .5), (.62, .3))):
            x = lerp(-R * .7, R * .7, (u + ph * .2) % 1.0)
            c.drawOval(skia.Rect(x - w * .5, -H * .9 + k * .25, x + w * .5, -H * .78 + k * .25), _fill("#E6E8E4", int(70 * wet), blur=.05))
    c.restore()
    # rim band + seam
    band = skia.Path(); top = _front_arc(R + .03, e, -.14); bot = list(reversed(_front_arc(R + .03, e, 0.0)))
    band.moveTo(*top[0])
    for q in top[1:] + bot: band.lineTo(*q)
    band.close(); c.drawPath(band, _fill(shade(base, .9))); c.drawPath(band, _ink(M_LW * .7))
    if seam: c.drawPath(_polyline(_front_arc(R + .01, e, -.17, 8, 172)), _ink(M_LW * .45, 170))
    # slit: a curved dark band on the front, follows the dome's turn
    if not steel:
        a = math.radians(slit_deg); vis = math.cos(a)
        if vis > .05:
            yc = -.44; Rs = R * .93; w = .6; hh = .06
            cx = Rs * math.sin(a); hw = w * vis
            us = [i / 12 - 1 for i in range(25)]
            pts_t = [(cx + u * hw, yc - hh * (1 - u ** 4) + .09 * (u * u)) for u in us]
            pts_b = [(cx + u * hw, yc + hh * (1 - u ** 4) + .09 * (u * u)) for u in us]
            s = skia.Path(); s.moveTo(*pts_t[0])
            for q in pts_t[1:] + list(reversed(pts_b)): s.lineTo(*q)
            s.close(); c.drawPath(s, _fill(SLIT)); c.drawPath(s, _ink(M_LW * .8))
            lip = _polyline([(x, y + .035) for (x, y) in pts_b[3:-3]]); c.drawPath(lip, _ink(M_LW * .5, 120))
    if thumb:
        tx = -R * .45; ty = -.05
        c.drawOval(skia.Rect(tx - .028, ty - .018, tx + .028, ty + .018), _fill(shade(base, .7)))
        for k in range(3): c.drawArc(skia.Rect(tx - .012 - k * .007, ty - .008 - k * .004, tx + .012 + k * .007, ty + .008 + k * .004), 200, 140, False, _ink(.004, 160))
    c.drawPath(body, _ink())


def _cylinder(c, light, wet, tone=1.0):
    R, h, e = R_CYL, H_CYL, ELL
    base = shade(CONCRETE, .95 * tone)
    p = skia.Path(); p.moveTo(-R, -h); p.lineTo(-R, 0); p.arcTo(skia.Rect(-R, -R * e, R, R * e), 180, -180, False); p.lineTo(R, -h); p.close()
    c.drawPath(p, _fill(base))
    c.save(); c.clipPath(p, skia.ClipOp.kIntersect, True)
    x0 = R * .25 if light > 0 else -R
    c.drawRect(skia.Rect(x0, -h - 1, x0 + R * .75, 1), _fill(shade(base, .76), 255, blur=.06))
    c.restore(); c.drawPath(p, _ink())


def _hook(c, t, sway_deg, top_y):
    # cable from far above to the hook, four chains to lifting eyes on the dome
    hy = -H_DOME - .9
    c.drawLine(0, top_y, 0, hy - .18, _ink(M_LW * 1.1))
    hk = skia.Path(); hk.moveTo(0, hy - .2); hk.lineTo(0, hy); hk.quadTo(0, hy + .12, -.1, hy + .1); c.drawPath(hk, _ink(M_LW * 1.6))
    c.drawRect(skia.Rect(-.06, hy - .34, .06, hy - .16), _fill(STEEL)); c.drawRect(skia.Rect(-.06, hy - .34, .06, hy - .16), _ink(M_LW * .7))
    for ex, ey in ((-.62, -H_DOME * .9), (.62, -H_DOME * .9), (-.3, -H_DOME * .99), (.3, -H_DOME * .99)):
        n = 9; pts = []
        for i in range(n + 1):
            u = i / n; pts.append((lerp(-.02, ex, u), lerp(hy + .06, ey, u) + .05 * math.sin(math.pi * u)))
        c.drawPath(_polyline(pts), _ink(M_LW * .6, 220))
        c.drawCircle(ex, ey, .045, _ink(M_LW * .6))


def draw_qz(c, shot, it, t, x, y, ppm, alpha=1.0):
    light = float(it.get("light", 1)); part = it.get("part", "dome"); wet = float(it.get("wet", 0)); tone = float(it.get("tone", 1.0))
    turn = _anim(shot, it, "turn", t, 0.0); lift = _anim(shot, it, "lift", t, 0.0)
    hanging = bool(it.get("hook")) or lift > 1e-3
    sway = float(it.get("sway", 1.2 if hanging else 0.0)) * math.sin(t * 2 * math.pi / 2.6)
    if alpha < 1: c.saveLayerAlpha(None, int(255 * alpha))
    c.save(); c.translate(x, y); c.scale(ppm, ppm)
    # ground shadow: sharper and darker the lower the load
    k = max(0.0, 1.0 - lift / 4.0); r = (R_DOME if part != "unit" else R_DOME) * (1.0 + .25 * (1 - k))
    if part == "sunk":
        c.drawOval(skia.Rect(-R_DOME * 1.25, -R_DOME * ELL * 1.3, R_DOME * 1.25, R_DOME * ELL * 1.3 + .05), _fill(EARTH, 235, blur=.04))
    c.drawOval(skia.Rect(-r, -r * ELL, r, r * ELL), _fill("#0E0C0A", int((60 + 50 * k) * (1 if part != "sunk" else .6)), blur=.08 + .25 * (1 - k)))
    top_anchor = -12.0
    c.save(); c.translate(0, -lift)
    if hanging:
        c.translate(0, top_anchor + lift); c.rotate(sway); c.translate(0, -(top_anchor + lift))
    if part == "unit":
        _cylinder(c, light, wet, tone); c.save(); c.translate(0, -H_CYL); _dome(c, t, it, light, wet, False, turn, it.get("seam", True), it.get("thumb", False), tone); c.restore()
    elif part == "mould":
        _dome(c, t, it, light, 0.0, True, 0.0, False, False, tone)
    else:
        if part == "sunk": c.save(); c.translate(0, .25)
        _dome(c, t, it, light, wet, False, turn, it.get("seam", True), it.get("thumb", False), tone)
        if part == "sunk":  # earth packed against the base, in front of the rim
            c.restore(); f = skia.Path(); pts = _front_arc(R_DOME * 1.18, ELL * 1.15, .02)
            f.moveTo(-R_DOME * 1.18, -.02)
            for q in pts[::-1]: f.lineTo(q[0], q[1])
            f.lineTo(R_DOME * 1.18, -.02); f.quadTo(0, -.2, -R_DOME * 1.18, -.02); f.close()
            c.drawPath(f, _fill(EARTH)); c.drawPath(_polyline([(q[0], q[1]) for q in pts]), _ink(M_LW * .6, 160))
    if it.get("hook"): _hook(c, t, sway, top_anchor + lift - (H_CYL if part == "unit" else 0))
    c.restore(); c.restore()
    if alpha < 1: c.restore()


CODE = {"qz": draw_qz}


def height_m(it):
    p = it.get("part", "dome")
    return {"unit": H_CYL + H_DOME, "sunk": H_DOME - .25}.get(p, H_DOME)


# ---------------------------------------------------------------- Jiefang CA-10 lorry (ep. 5; reference ref6 č. 28)
# Sizes (CA-10 / ZIS-150 class): length ~6.7 m, wheelbase ~4.0 m, cab roof ~2.2 m, wheels ~1.0 m, bed floor ~1.15 m.
# Fields: view side|front, face R|L (side: R = drives to the right), load "qz" (a dome on the bed), driver true,
# wheels turn from the item's `move` (distance travelled), a small body bounce while moving, exhaust puffs while moving.
OLIVE = "#7C7E69"; WOOD = "#A39E88"; FRAME = "#2E3133"; TYRE = "#2A2A2A"; GLASS = "#5E6A70"


def _wheel(c, x, r, rot):
    c.drawCircle(x, -r, r, _fill(TYRE)); c.drawCircle(x, -r, r, _ink())
    c.drawCircle(x, -r, r * .55, _fill("#55585A")); c.drawCircle(x, -r, r * .55, _ink(M_LW * .7))
    c.drawCircle(x, -r, r * .16, _fill("#3A3C3E"))
    for k in range(6):
        a = rot + k * math.pi / 3; c.drawCircle(x + r * .36 * math.cos(a), -r + r * .36 * math.sin(a), r * .045, _fill("#2B2D2F"))
    for k in range(10):  # tread blocks so the turning reads
        a = rot * .999 + k * math.pi / 5
        c.drawLine(x + r * .82 * math.cos(a), -r + r * .82 * math.sin(a), x + r * .98 * math.cos(a), -r + r * .98 * math.sin(a), _ink(M_LW * .5, 150))


def _lorry_side(c, t, shot, it, moving, dist, light):
    r = .5; rot = dist / r; bob = (.012 * math.sin(t * 9.0) + .008 * math.sin(t * 5.3)) if moving else 0.0
    _wheel(c, -2.1, r, rot); _wheel(c, 1.9, r, rot)
    c.save(); c.translate(0, bob)
    c.drawRect(skia.Rect(-3.35, -.98, 2.95, -.78), _fill(FRAME)); c.drawRect(skia.Rect(-3.35, -.98, 2.95, -.78), _ink(M_LW * .7))
    c.drawRect(skia.Rect(-1.55, -.92, -.75, -.6), _fill(shade(OLIVE, .7))); c.drawRect(skia.Rect(-1.55, -.92, -.75, -.6), _ink(M_LW * .7))  # fuel tank
    # bed (a dome load sits on the floor inside, behind the side boards)
    if it.get("load") == "qz":
        c.drawRect(skia.Rect(-3.45, -1.9, -.25, -1.08), _fill(shade(WOOD, .7))); c.drawRect(skia.Rect(-3.45, -1.9, -.25, -1.08), _ink(M_LW * .6))
        c.save(); c.clipRect(skia.Rect(-4, -4, 0, -1.08)); c.translate(-1.85, -1.12); c.scale(.92, .92)
        _dome(c, t, it, light, 0.0, False, float(it.get("turn", 25)), True, False, 1.0); c.restore()
    bed = skia.Rect(-3.45, -1.78, -.25, -1.08); c.drawRect(bed, _fill(WOOD)); c.drawRect(bed, _ink())
    for y in (-1.6, -1.42, -1.25): c.drawLine(-3.45, y, -.25, y, _ink(M_LW * .45, 170))
    for x in (-3.25, -2.45, -1.65, -.85): c.drawRect(skia.Rect(x - .05, -1.82, x + .05, -1.06), _fill(shade(WOOD, .8))); c.drawRect(skia.Rect(x - .05, -1.82, x + .05, -1.06), _ink(M_LW * .5))
    # bonnet
    h = skia.Path(); h.moveTo(.95, -1.72); h.lineTo(2.55, -1.62); h.quadTo(3.0, -1.6, 3.0, -1.35); h.lineTo(3.0, -.95); h.lineTo(.95, -.95); h.close()
    c.drawPath(h, _fill(OLIVE)); c.drawPath(h, _ink())
    for k in range(4): c.drawLine(1.55, -1.5 + k * .08, 2.1, -1.5 + k * .08, _ink(M_LW * .45, 190))
    # front fender (big rounded wing) + rear mudguard
    f = skia.Path(); f.moveTo(.95, -.75); f.cubicTo(1.05, -1.35, 2.6, -1.45, 2.95, -.85); f.lineTo(2.95, -.72); f.lineTo(2.6, -.72); f.cubicTo(2.45, -1.15, 1.35, -1.15, 1.2, -.72); f.close()
    c.drawPath(f, _fill(shade(OLIVE, .9))); c.drawPath(f, _ink())
    g = skia.Rect(2.93, -1.5, 3.06, -.92); c.drawRect(g, _fill("#3B3E3C")); c.drawRect(g, _ink(M_LW * .6))
    c.drawRect(skia.Rect(2.9, -.82, 3.15, -.68), _fill(FRAME)); c.drawRect(skia.Rect(2.9, -.82, 3.15, -.68), _ink(M_LW * .6))  # bumper
    # cab
    cab = skia.Path(); cab.moveTo(-.2, -.95); cab.lineTo(-.2, -2.05); cab.quadTo(-.2, -2.22, .05, -2.22); cab.lineTo(.6, -2.22); cab.quadTo(.9, -2.2, 1.0, -1.72); cab.lineTo(1.0, -.95); cab.close()
    c.drawPath(cab, _fill(OLIVE))
    c.save(); c.clipPath(cab, skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect(-.2 + (.85 if light > 0 else 0), -2.4, -.2 + (1.4 if light > 0 else .35), 0), _fill(shade(OLIVE, .8), 255, blur=.04)); c.restore()
    c.drawPath(cab, _ink())
    w = skia.Path(); w.moveTo(.1, -1.75); w.lineTo(.1, -2.08); w.lineTo(.6, -2.08); w.quadTo(.8, -2.06, .88, -1.75); w.close()
    c.drawPath(w, _fill(GLASS))
    if it.get("driver", True):  # the driver sits (rule): head and shoulder in the window
        c.save(); c.clipPath(w, skia.ClipOp.kIntersect, True)
        c.drawCircle(.52, -1.93, .1, _fill("#2D2F30")); c.drawRect(skia.Rect(.36, -1.85, .7, -1.7), _fill("#2D2F30")); c.restore()
    c.drawPath(w, _ink(M_LW * .8))
    c.drawPath(_polyline([(.05, -1.0), (.05, -1.68), (.92, -1.68)]), _ink(M_LW * .5, 190)); c.drawLine(.7, -1.45, .82, -1.45, _ink(M_LW * .8))  # door, handle
    c.restore()
    if moving:  # exhaust puffs behind the cab, under the bed
        for k in range(3):
            u = ((t * 1.4 + k / 3) % 1.0); x = -3.4 - u * 1.2; y = -.55 - u * .35
            c.drawCircle(x, y, .08 + u * .25, _fill("#8E908C", int(110 * (1 - u)), blur=.06))


def _lorry_front(c, t, shot, it, moving, dist, light):
    bob = (.012 * math.sin(t * 9.0)) if moving else 0.0
    c.drawRect(skia.Rect(-.75, -.62, .75, -.2), _fill("#1E1F20"))  # underbody shadow between the wheels
    for sx in (-1, 1):
        tr = skia.RRect.MakeRectXY(skia.Rect(sx * .9 - .17, -.98, sx * .9 + .17, 0), .06, .06); c.drawRRect(tr, _fill(TYRE)); c.drawRRect(tr, _ink())
    c.save(); c.translate(0, bob)
    bed = skia.Rect(-1.15, -1.8, 1.15, -1.0); c.drawRect(bed, _fill(shade(WOOD, .85))); c.drawRect(bed, _ink())
    if it.get("load") == "qz":
        c.save(); c.translate(0, -1.78); c.scale(.92, .92); _dome(c, t, it, light, 0.0, False, 90.0, True, False, 1.0); c.restore()
    cab = skia.Path(); cab.moveTo(-.98, -1.0); cab.lineTo(-.98, -2.08); cab.quadTo(-.95, -2.22, -.75, -2.22); cab.lineTo(.75, -2.22); cab.quadTo(.95, -2.22, .98, -2.08); cab.lineTo(.98, -1.0); cab.close()
    c.drawPath(cab, _fill(OLIVE)); c.save(); c.clipPath(cab, skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect(.3 * light, -2.4, 1.2 * light if light > 0 else -1.2, 0) if light > 0 else skia.Rect(-1.2, -2.4, -.3, 0), _fill(shade(OLIVE, .82), 255, blur=.04)); c.restore()
    c.drawPath(cab, _ink())
    for wp in (skia.Rect(-.86, -2.1, -.05, -1.8), skia.Rect(.05, -2.1, .86, -1.8)): c.drawRect(wp, _fill(GLASS)); c.drawRect(wp, _ink(M_LW * .8))
    if it.get("driver", True): c.drawCircle(-.45, -1.9, .11, _fill("#2D2F30"))
    for sx in (-1, 1):  # wings reach down over the tyres, round headlamps on top
        f = skia.Path(); f.moveTo(sx * .55, -.45); f.lineTo(sx * .55, -1.05); f.cubicTo(sx * .6, -1.32, sx * 1.18, -1.32, sx * 1.2, -1.0); f.lineTo(sx * 1.2, -.45); f.close()
        c.drawPath(f, _fill(shade(OLIVE, .92))); c.drawPath(f, _ink())
        c.drawCircle(sx * .88, -1.12, .12, _fill("#C9CCC6")); c.drawCircle(sx * .88, -1.12, .12, _ink(M_LW * .7))
    b = skia.Path(); b.moveTo(-.5, -.62); b.lineTo(-.5, -1.55); b.quadTo(0, -1.72, .5, -1.55); b.lineTo(.5, -.62); b.close()
    c.drawPath(b, _fill(OLIVE)); c.drawPath(b, _ink())
    gr = skia.Rect(-.38, -1.45, .38, -.72); c.drawRect(gr, _fill("#3B3E3C"))
    for k in range(7): x = -.3 + k * .1; c.drawLine(x, -1.42, x, -.75, _ink(M_LW * .6))
    c.drawRect(gr, _ink(M_LW * .6))
    bp = skia.Rect(-1.22, -.56, 1.22, -.42); c.drawRect(bp, _fill(FRAME)); c.drawRect(bp, _ink(M_LW * .7))
    c.restore()


def draw_lorry(c, shot, it, t, x, y, ppm, alpha=1.0):
    light = float(it.get("light", 1)); view = it.get("view", "side")
    mv = it.get("_mv"); moving = False; dist = 0.0
    if mv:
        dt = 1.0 / FPS_(); x0 = shot.item_pos(it, t - dt)[0]; moving = abs(x - x0) > .05 or abs(shot.item_pos(it, t)[1] - shot.item_pos(it, t - dt)[1]) > .05
        dist = (shot.item_pos(it, t)[0] - float(it.get("x", 960))) / max(ppm, 1e-3)
    if alpha < 1: c.saveLayerAlpha(None, int(255 * alpha))
    c.save(); c.translate(x, y); c.scale(ppm, ppm)
    w = 3.4 if view == "side" else 1.3
    c.drawOval(skia.Rect(-w, -.12, w, .12), _fill("#0E0C0A", 90, blur=.08))
    if view == "side":
        if it.get("face", "R") == "L": c.scale(-1, 1); dist = -dist
        _lorry_side(c, t, shot, it, moving, dist, light if it.get("face", "R") == "R" else -light)
    else: _lorry_front(c, t, shot, it, moving, dist, light)
    c.restore()
    if alpha < 1: c.restore()


# ---------------------------------------------------------------- television (ep. 5; reference ref5 č. 21)
# A 1970s-80s set: cabinet 0.62 x 0.48 m, screen 0.40 x 0.30 m, knobs + speaker grille on the right, rabbit-ear aerial.
# Fields: elev (m, the cabinet bottom above the floor row ground_y), screen: {"set": plate id, "pan": [u0, u1], "zoom": 1.6,
#   "from": cue, "dur": s} drawn black-and-white with scan lines and a flicker; states by cue: "on_at", "snow_at", "img2": {...}
#   with "at" (second picture), "off_at" (picture collapses to a dot), "can_at" (tin can on the aerial), "dial_at" (knob turns).
CAB = "#6E6552"


def _tv_image(c, shot, it, t, rect, spec):
    from .art import find, file_of, load_image
    e = find("sets", spec.get("set"), shot.story) if spec.get("set") else None
    fn = file_of(e) if e else None
    import os
    if not fn or not os.path.exists(fn): c.drawRect(rect, _fill("#808582")); return
    im, w, h = load_image(fn); z = float(spec.get("zoom", 1.5))
    t0 = _cue(shot, spec.get("from"), shot.t0); d = float(spec.get("dur", max(.5, shot.t1 - t0)))
    p0, p1 = spec.get("pan", [.3, .7]); u = lerp(p0, p1, K(t, t0, d))
    sw = w / z; sh = sw * rect.height() / rect.width(); sh = min(sh, h); sx = (w - sw) * u; sy = (h - sh) * float(spec.get("v", .5))
    g = .299, .587, .114; k = float(spec.get("gain", 1.0))
    p = skia.Paint(AntiAlias=True); p.setColorFilter(skia.ColorFilters.Matrix([g[0] * k, g[1] * k, g[2] * k, 0, 0] * 3 + [0, 0, 0, 1, 0]))
    c.drawImageRect(im, skia.Rect(sx, sy, sx + sw, sy + sh), rect, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), p)


def draw_tv(c, shot, it, t, x, y, ppm, alpha=1.0):
    elev = float(it.get("elev", 0.0)); cue = lambda k: _cue(shot, it.get(k), None) if it.get(k) is not None else None
    on_at, snow_at, off_at, can_at, dial_at = cue("on_at"), cue("snow_at"), cue("off_at"), cue("can_at"), cue("dial_at")
    if alpha < 1: c.saveLayerAlpha(None, int(255 * alpha))
    c.save(); c.translate(x, y); c.scale(ppm, ppm); c.translate(0, -elev)
    W_, H_ = .62, .48
    body = skia.RRect.MakeRectXY(skia.Rect(-W_ / 2, -H_, W_ / 2, 0), .035, .035)
    c.drawRRect(body, _fill(CAB)); c.save(); c.clipRRect(body, skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect(W_ * .18, -H_, W_ / 2, 0), _fill(shade(CAB, .82), 255, blur=.02)); c.restore(); c.drawRRect(body, _ink())
    scr = skia.Rect(-.27, -.42, .13, -.1); rr = skia.RRect.MakeRectXY(scr, .04, .04)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-.29, -.44, .15, -.08), .05, .05), _fill("#3C3A34"))
    # picture
    state = "off" if on_at is None and it.get("screen") is None else "on"
    if on_at is not None and t < on_at: state = "off"
    if snow_at is not None and t >= snow_at: state = "snow"
    if it.get("img2") and t >= _cue(shot, it["img2"].get("at"), 1e9): state = "img2"
    c.save(); c.clipRRect(rr, skia.ClipOp.kIntersect, True)
    fl = 1.0 + .06 * math.sin(t * 17.0) + .04 * math.sin(t * 7.3)
    if state == "off" or (off_at is not None and t >= off_at + .5): c.drawRect(scr, _fill("#2B2C2A"))
    elif state == "snow":
        c.drawRect(scr, _fill("#8D918E")); import random; rnd = random.Random(int(t * 30))
        for _ in range(260):
            px = rnd.uniform(scr.left(), scr.right()); py = rnd.uniform(scr.top(), scr.bottom()); v = rnd.randint(30, 235)
            c.drawRect(skia.Rect(px, py, px + .006, py + .003), skia.Paint(Color=skia.Color(v, v, v)))
    else:
        spec = it["img2"] if state == "img2" else (it.get("screen") or {})
        _tv_image(c, shot, it, t, scr, spec)
        c.drawRect(scr, _fill("#FFFFFF", int(18 * fl)))
        if off_at is not None and t >= off_at:  # the picture collapses to a line, then a dot
            u = K(t, off_at, .5); c.drawRect(scr, _fill("#2B2C2A", int(255 * min(1, u * 1.6))))
            cy = (scr.top() + scr.bottom()) / 2; cx = (scr.left() + scr.right()) / 2; lw = scr.width() * (1 - u) * .5
            c.drawRect(skia.Rect(cx - lw, cy - .003, cx + lw, cy + .003), _fill("#E8ECEA", int(255 * (1 - u * .5))))
            c.drawCircle(cx, cy, .006 * (1 - u) + .002, _fill("#FFFFFF", int(255 * (1 - u))))
    y_ = scr.top()  # scan lines
    while y_ < scr.bottom(): c.drawLine(scr.left(), y_, scr.right(), y_, skia.Paint(Color=skia.Color(0, 0, 0, 38), StrokeWidth=.0018)); y_ += .006
    c.drawOval(skia.Rect(-.25, -.41, -.05, -.33), _fill("#FFFFFF", 26, blur=.01))  # glass reflection
    c.restore(); c.drawRRect(rr, _ink(M_LW * .8))
    # right panel: speaker grille + two knobs
    for k in range(6): c.drawLine(.17, -.42 + k * .022, .28, -.42 + k * .022, _ink(M_LW * .35, 200))
    da = (K(t, dial_at, .8) * 2.4) if dial_at is not None else 0.0
    for ky, rot in ((-.22, da), (-.13, 0.0)):
        c.drawCircle(.225, ky, .032, _fill("#2E2D29")); c.drawCircle(.225, ky, .032, _ink(M_LW * .5))
        c.drawLine(.225, ky, .225 + .026 * math.sin(rot - .6), ky - .026 * math.cos(rot - .6), _ink(M_LW * .5, 230))
    # rabbit ears (+ tin can)
    for sx in (-1, 1): c.drawLine(0, -H_, sx * .28, -H_ - .42, _ink(M_LW * .45))
    c.drawOval(skia.Rect(-.05, -H_ - .03, .05, -H_ + .005), _fill("#3A3A36"))
    if can_at is not None and t >= can_at:
        a = int(255 * K(t, can_at, .3)); cx, cy = .2, -H_ - .3
        c.drawRect(skia.Rect(cx - .035, cy - .05, cx + .035, cy + .05), _fill("#9AA0A0", a)); c.drawRect(skia.Rect(cx - .035, cy - .05, cx + .035, cy + .05), _ink(M_LW * .45, a))
        c.drawLine(cx, cy + .05, .3, 0.0, _ink(M_LW * .3, a))
    c.restore()
    if alpha < 1: c.restore()


CODE.update(lorry=draw_lorry, tv=draw_tv)
_HEIGHT = {"lorry": 2.25, "tv": .9}
_h_qz = height_m


def height_m(it):
    return float(it.get("k", 1.0)) * _height_m0(it)


def _height_m0(it):
    return _HEIGHT[it["code"]] + (float(it.get("elev", 0)) if it["code"] == "tv" else 0) if it.get("code") in _HEIGHT else _h_qz(it)
from . import art_props2  # noqa: E402,F401  P15 (5. 12.): small ep. 5 props
