"""P15 (5. 12. 2026): small code props for ep. 5 inserts and room life, drawn in metres like art_props (outline 0.015 m).

hand      forearm + hand for inserts. Anchor (x, ground_y) = fingertip rest point. Fields:
          side "R" | "L" (the arm comes from that frame edge), angle (deg of the forearm above horizontal, default 18),
          keys [[cue, dx_m, dy_m], ...] fingertip path relative to the anchor (eased), thumb true = thumb pointing down (press),
          hold "pen" | "coupon" | None, scribble [cue0, cue1] = small writing wiggle, sleeve, skin.
print     thumbprint dent in wet concrete: w (m, default .03), appears at `at`.
sleeper   person asleep under a blanket: len (m), head "L" | "R", col, hair, skin, breath period ~4.2 s, turn_at (shifts once).
sack      cement sack: n (stack count, default 1), upright false.
pile      sand heap: w, h (m), h_to / h_at / h_dur animate the height.
desk      office desk seen from the front, 1.4 x 0.76 m, papers on top.
stool     wooden stool 0.45 m.
nailhole  a patch of wall (col) with the hole a removed nail leaves.
"""
import math
import skia
from .kit import INK, hx, shade, K, ease, lerp
from .art_props import _ink, _fill, _cue, _anim, M_LW, CODE, _HEIGHT

SKIN = "#C49C80"; SLEEVE = "#7B7A66"; PAPER = "#C9C2AA"; SAND = "#B5A98A"; WOODD = "#7A6B55"


def _keys_pos(shot, it, t):
    ks = it.get("keys") or []
    if not ks: return 0.0, 0.0
    pts = [(_cue(shot, k[0], shot.t0), float(k[1]), float(k[2])) for k in ks]
    if t <= pts[0][0]: return pts[0][1], pts[0][2]
    for (t0, x0, y0), (t1, x1, y1) in zip(pts, pts[1:]):
        if t < t1:
            u = ease(K(t, t0, max(.01, t1 - t0))); return lerp(x0, x1, u), lerp(y0, y1, u)
    return pts[-1][1], pts[-1][2]


def draw_hand(c, shot, it, t, x, y, ppm, alpha=1.0):
    ppm *= float(it.get('k', 1.0)); y += float(it.get('oy', 0.0))
    dx, dy = _keys_pos(shot, it, t); sd = 1 if it.get("side", "R") == "R" else -1
    ang = math.radians(float(it.get("angle", 18)))
    sc = it.get("scribble")
    if sc:
        s0, s1 = _cue(shot, sc[0], shot.t0), _cue(shot, sc[1], shot.t1)
        if s0 <= t < s1: dx += .012 * math.sin(t * 23) + .02 * ((t - s0) * .35 % 1.0); dy += .006 * math.sin(t * 31)
    if alpha < 1: c.saveLayerAlpha(None, int(255 * alpha))
    c.save(); c.translate(x, y); c.scale(ppm, ppm); c.translate(dx, dy)
    if sd < 0: c.scale(-1, 1)
    c.rotate(-math.degrees(ang))
    skin = it.get("skin", SKIN); sl = it.get("sleeve", SLEEVE)
    # forearm (sleeve) from the hand back to well outside the frame
    arm = skia.RRect.MakeRectXY(skia.Rect(.16, -.055, 1.4, .055), .05, .05)
    c.drawRRect(arm, _fill(sl)); c.drawRect(skia.Rect(.16, .01, 1.4, .055), _fill(shade(sl, .78), 255, blur=.01)); c.drawRRect(arm, _ink())
    cuff = skia.Rect(.15, -.058, .2, .058); c.drawRect(cuff, _fill(shade(sl, .9))); c.drawRect(cuff, _ink(M_LW * .7))
    # hand: palm + fingers pointing left (toward the anchor), thumb under
    palm = skia.Path(); palm.moveTo(.16, -.045); palm.cubicTo(.1, -.055, .04, -.05, .01, -.03); palm.cubicTo(-.01, -.02, -.01, .0, .01, .01)
    palm.cubicTo(.05, .03, .1, .05, .16, .045); palm.close()
    c.drawPath(palm, _fill(skin)); c.drawPath(palm, _ink())
    for k in range(3): c.drawLine(.03 + k * .006, -.03 + k * .016, .08, -.03 + k * .018, _ink(M_LW * .35, 150))
    th = skia.Path()
    if it.get("thumb"):  # thumb pressing down at the anchor point
        th.moveTo(.09, .02); th.cubicTo(.06, .05, .02, .055, .0, .045); th.cubicTo(-.012, .04, -.008, .025, .01, .022); th.close()
    else:
        th.moveTo(.1, .02); th.cubicTo(.08, .045, .05, .05, .035, .04); th.cubicTo(.04, .03, .06, .025, .08, .015); th.close()
    c.drawPath(th, _fill(shade(skin, .95))); c.drawPath(th, _ink(M_LW * .8))
    h = it.get("hold")
    if h == "pen":
        c.drawLine(.02, .0, -.06, .07, _ink(M_LW * 2.2)); c.drawLine(.02, .0, -.06, .07, skia.Paint(Color=hx("#2D3236"), StrokeWidth=M_LW * 1.2, AntiAlias=True))
    elif h == "coupon":
        r = skia.Rect(-.06, -.02, .06, .05); c.drawRect(r, _fill(PAPER)); c.drawRect(r, _ink(M_LW * .6))
        for k in range(3): c.drawLine(-.045, -.005 + k * .015, .045, -.005 + k * .015, _ink(M_LW * .3, 140))
    c.restore()
    if alpha < 1: c.restore()


def draw_print(c, shot, it, t, x, y, ppm, alpha=1.0):
    ppm *= float(it.get('k', 1.0)); y += float(it.get('oy', 0.0))
    w = float(it.get("w", .03)) * ppm
    c.save(); c.translate(x, y)
    c.drawOval(skia.Rect(-w, -w * .6, w, w * .6), _fill("#4A4C49", int(150 * alpha), blur=w * .15))
    for k in range(4):
        r = w * (.35 + k * .18); c.drawArc(skia.Rect(-r, -r * .6, r, r * .6), 200, 140, False, _ink(max(1.0, w * .05), int(110 * alpha)))
    c.drawOval(skia.Rect(-w, -w * .6 + w * .25, w, w * .6 + w * .25), skia.Paint(Color=skia.Color(230, 232, 226, int(40 * alpha)), Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.0, w * .06), AntiAlias=True))
    c.restore()


def draw_sleeper(c, shot, it, t, x, y, ppm, alpha=1.0):
    ppm *= float(it.get('k', 1.0)); y += float(it.get('oy', 0.0))
    L = float(it.get("len", 1.7)); hd = 1 if it.get("head", "L") == "R" else -1
    ph = float(it.get("phase", 0)); br = .5 + .5 * math.sin((t + ph) * 2 * math.pi / 4.2)
    shift = K(t, _cue(shot, it.get("turn_at"), 1e9), .8) if it.get("turn_at") else 0.0
    col = it.get("col", "#8C8A78")
    c.save(); c.translate(x, y); c.scale(ppm, ppm)
    hh = .3 + .035 * br + .06 * shift
    hxp = hd * (L / 2 - .05)
    # pillow, head (face toward camera, eyes closed), then the blanket up to the chin
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(hxp - .26, -.2, hxp + .26, -.02), .06, .06), _fill("#D6D2C4")); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(hxp - .26, -.2, hxp + .26, -.02), .06, .06), _ink(M_LW * .7))
    c.drawCircle(hxp, -.2, .115, _fill(it.get("skin", SKIN))); c.drawCircle(hxp, -.2, .115, _ink())
    hp = skia.Path(); hp.addArc(skia.Rect(hxp - .12, -.325, hxp + .12, -.085), 180, 180); c.drawPath(hp, _fill(it.get("hair", "#2C2D29")))
    for ex in (-.04, .04): c.drawArc(skia.Rect(hxp + ex - .025, -.205, hxp + ex + .025, -.18), 20, 140, False, _ink(M_LW * .45))
    x0 = -L / 2 if hd > 0 else hxp + .08; x1 = hxp - .08 if hd > 0 else L / 2
    b = skia.Path(); b.moveTo(x0, 0); b.cubicTo(x0, -hh * .9, (x0 + x1) / 2 - .3, -hh * 1.08, (x0 + x1) / 2, -hh); b.cubicTo((x0 + x1) / 2 + .3, -hh * .95 - .04 * shift, x1, -hh * .75, x1, 0); b.close()
    c.drawPath(b, _fill(col)); c.save(); c.clipPath(b, skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect(x0, -hh * .4, x1, .05), _fill(shade(col, .78), 230, blur=.04)); c.restore(); c.drawPath(b, _ink())
    c.drawLine(x0 + .15, -hh * .55, x1 - .15, -hh * .6, _ink(M_LW * .4, 120))
    c.restore()


def draw_sack(c, shot, it, t, x, y, ppm, alpha=1.0):
    ppm *= float(it.get('k', 1.0)); y += float(it.get('oy', 0.0))
    n = int(it.get("n", 1)); up = bool(it.get("upright"))
    c.save(); c.translate(x, y); c.scale(ppm, ppm)
    w, h = (.42, .62) if up else (.62, .17)
    for k in range(n):
        ox = (k % 3) * (w * .98) - (min(n, 3) - 1) * w * .49; oy = -(k // 3) * h * .95
        r = skia.RRect.MakeRectXY(skia.Rect(ox - w / 2, oy - h, ox + w / 2, oy), .04, .04)
        c.drawRRect(r, _fill(it.get("col", PAPER))); c.drawRect(skia.Rect(ox - w / 2, oy - h * .35, ox + w / 2, oy), _fill(shade(it.get("col", PAPER), .82), 220, blur=.02))
        c.drawRRect(r, _ink()); c.drawLine(ox - w * .45, oy - h * .55, ox + w * .45, oy - h * .58, _ink(M_LW * .35, 120))
    c.restore()


def draw_pile(c, shot, it, t, x, y, ppm, alpha=1.0):
    ppm *= float(it.get('k', 1.0)); y += float(it.get('oy', 0.0))
    w = float(it.get("w", 2.2)); h = _anim(shot, it, "h", t, .8)
    c.save(); c.translate(x, y); c.scale(ppm, ppm)
    p = skia.Path(); p.moveTo(-w / 2, 0); p.cubicTo(-w * .3, -h * .5, -w * .12, -h, 0, -h); p.cubicTo(w * .14, -h, w * .3, -h * .5, w / 2, 0); p.close()
    c.drawPath(p, _fill(SAND)); c.save(); c.clipPath(p, skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect(0, -h - .1, w, .1), _fill(shade(SAND, .8), 255, blur=.05)); c.restore(); c.drawPath(p, _ink())
    c.restore()


def draw_desk(c, shot, it, t, x, y, ppm, alpha=1.0):
    ppm *= float(it.get('k', 1.0)); y += float(it.get('oy', 0.0))
    c.save(); c.translate(x, y); c.scale(ppm, ppm)
    top = skia.Rect(-.72, -.78, .72, -.72); c.drawRect(top, _fill(WOODD)); c.drawRect(top, _ink())
    front = skia.Rect(-.68, -.72, .68, -.05); c.drawRect(front, _fill(shade(WOODD, .86))); c.drawRect(front, _ink())
    for xx in (-.66, .44):
        c.drawLine(xx, -.05, xx, 0, _ink(M_LW * 2)); c.drawLine(xx + .22, -.05, xx + .22, 0, _ink(M_LW * 2))
    for k in range(3):
        r = skia.Rect(.24, -.68 + k * .21, .64, -.5 + k * .21); c.drawRect(r, _ink(M_LW * .6)); c.drawLine(.4, -.6 + k * .21, .48, -.6 + k * .21, _ink(M_LW * .9))
    for k in range(3):
        r = skia.Rect(-.5 + k * .07, -.81 - k * .008, -.1 + k * .07, -.78 - k * .008); c.drawRect(r, _fill(PAPER)); c.drawRect(r, _ink(M_LW * .4))
    c.restore()


def draw_stool(c, shot, it, t, x, y, ppm, alpha=1.0):
    ppm *= float(it.get('k', 1.0)); y += float(it.get('oy', 0.0))
    c.save(); c.translate(x, y); c.scale(ppm, ppm)
    for xx in (-.16, .16): c.drawLine(xx * .7, -.42, xx, 0, _ink(M_LW * 2.2))
    s = skia.RRect.MakeRectXY(skia.Rect(-.2, -.46, .2, -.4), .02, .02); c.drawRRect(s, _fill(WOODD)); c.drawRRect(s, _ink())
    c.restore()


def draw_nailhole(c, shot, it, t, x, y, ppm, alpha=1.0):
    ppm *= float(it.get('k', 1.0)); y += float(it.get('oy', 0.0))
    r = float(it.get("r", .08)) * ppm
    c.drawOval(skia.Rect(x - r, y - r * 1.2, x + r, y + r * 1.2), _fill(it.get("col", "#8E8C84"), 255, blur=r * .3))
    c.drawCircle(x, y, max(1.5, r * .09), _fill("#1E1D1B"))


CODE.update(hand=draw_hand, print=draw_print, sleeper=draw_sleeper, sack=draw_sack, pile=draw_pile, desk=draw_desk, stool=draw_stool, nailhole=draw_nailhole)
_HEIGHT.update(hand=.12, print=.03, sleeper=.35, sack=.2, pile=.8, desk=.8, stool=.46, nailhole=.1)
