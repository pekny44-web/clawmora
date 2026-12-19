"""7. 12. 2026: reference sheet for muz_a arms and hands in the "letter" style (straight lines, flat fills, ink K, shadow H
without outline). Not engine code: a drawn proposal for the user to approve before arms become keyforms in rm-char/1.
python3 postavy-vozidla/hands_ref.py out.png
Hand size: wrist to fingertip ~ face height (chin to hairline) ~ 190 char units; palm ~ half of it."""
import math
import sys

import skia

sys.path.insert(0, __file__.rsplit('/postavy-vozidla/', 1)[0])
from engine import charfmt as CF  # noqa: E402

CH = CF.load(__file__.rsplit('/postavy-vozidla/', 1)[0] + '/engine/data/chars/muz_a.json')
COL = CH['_col']


def paint(tok, ink=0.0):
    p = skia.Paint(AntiAlias=True)
    if ink:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(ink); p.setStrokeJoin(skia.Paint.kRound_Join)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    p.setColor(COL[tok])
    return p


def poly(c, pts, fill, ink=3.0, close=True, clip=None):
    pa = skia.Path(); pa.moveTo(*pts[0])
    for q in pts[1:]: pa.lineTo(*q)
    if close: pa.close()
    if clip is not None: c.save(); c.clipPath(clip, doAntiAlias=True)
    if fill: c.drawPath(pa, paint(fill))
    if clip is not None: c.restore()
    if ink: c.drawPath(pa, paint('K', ink))
    return pa


def xf(pts, ox, oy, rot=0.0, s=1.0, mx=1):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(ox + s * (mx * x * ca - y * sa), oy + s * (mx * x * sa + y * ca)) for x, y in pts]


def sleeve(c, wrist, w0, base, w1, shade=True):
    """Forearm in the jacket from base (off frame) to the wrist; cuff line; dark side as a polygon without ink."""
    (wx, wy), (bx, by) = wrist, base
    dx, dy = wx - bx, wy - by; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    pts = [(bx + nx * w1, by + ny * w1), (wx + nx * w0, wy + ny * w0), (wx - nx * w0, wy - ny * w0), (bx - nx * w1, by - ny * w1)]
    pa = poly(c, pts, 'O', 0)
    if shade: poly(c, [pts[2], pts[3], (bx - nx * w1 * .3, by - ny * w1 * .3), (wx - nx * w0 * .35, wy - ny * w0 * .35)], 'D', 0, clip=pa)
    poly(c, pts, None, 3)
    cu = .82; poly(c, [(wx + nx * w0 - dx / L * 18 * cu, wy + ny * w0 - dy / L * 18 * cu), (wx - nx * w0 - dx / L * 18 * cu, wy - ny * w0 - dy / L * 18 * cu)], None, 2, close=False)


# hands: wrist at (0, 0), fingers toward -y, right hand of the figure seen in 3/4 (thumb toward -x = toward the viewer side)
OPEN = [(-36, 0), (-46, -36), (-84, -96), (-70, -110), (-46, -78), (-44, -98), (-42, -178), (-25, -183), (-21, -108),
        (-17, -194), (1, -197), (4, -110), (10, -184), (27, -182), (25, -104), (33, -152), (48, -148), (43, -86), (40, -36), (30, 0)]
OPEN_SH = [(40, -36), (43, -86), (25, -104), (18, -60), (22, -4), (30, 0)]
OPEN_LN = [[(-46, -78), (-32, -62)], [(-38, -40), (-16, -30)]]  # thumb crease, heel of the palm

POINT = [(-34, 0), (-46, -42), (-76, -70), (-66, -84), (-40, -72), (-40, -100), (-36, -190), (-18, -192), (-20, -104),
         (8, -112), (30, -100), (40, -78), (42, -40), (30, 0)]
POINT_SH = [(42, -40), (40, -78), (30, -100), (14, -78), (20, -10), (30, 0)]
POINT_LN = [[(-20, -104), (-12, -86), (10, -92)], [(-14, -84), (-6, -66), (16, -72)], [(-8, -64), (0, -48), (24, -54)]]  # curled fingers

FIST = [(-34, 0), (-42, -36), (-44, -82), (-30, -100), (8, -104), (34, -94), (44, -66), (42, -30), (30, 0)]
FIST_SH = [(42, -30), (44, -66), (34, -94), (20, -70), (22, -8), (30, 0)]
FIST_LN = [[(-30, -100), (-26, -78)], [(-6, -103), (-4, -80)], [(16, -100), (14, -78)], [(-44, -60), (-12, -64), (-6, -44)]]

PINCH = [(-34, 0), (-44, -40), (-62, -96), (-50, -104), (-28, -64), (-30, -100), (-24, -150), (-8, -152), (-6, -100),
         (16, -104), (34, -92), (44, -62), (42, -28), (30, 0)]
PINCH_SH = [(42, -28), (44, -62), (34, -92), (18, -70), (22, -6), (30, 0)]
PINCH_LN = [[(-6, -100), (2, -82), (20, -86)], [(0, -80), (8, -62), (26, -66)]]


def hand(c, shape, sh, lines, ox, oy, rot, s=1.0, mx=1):
    pa = poly(c, xf(shape, ox, oy, rot, s, mx), 'F', 0)
    poly(c, xf(sh, ox, oy, rot, s, mx), 'H', 0, clip=pa)
    poly(c, xf(shape, ox, oy, rot, s, mx), None, 3)
    for ln in lines: poly(c, xf(ln, ox, oy, rot, s, mx), None, 1.6, close=False)


def panel(c, title, fn):
    c.save(); CF.draw(c, CH, dict(body=35, head=35), 300, 300, .95); fn(c); c.restore()
    p = skia.Paint(AntiAlias=True, Color=skia.Color(238, 226, 200)); c.drawString(title, 14, 30, skia.Font(None, 22), p)


def p_open(c):  # explaining: open palm raised beside the chest
    sleeve(c, (440, 470), 34, (470, 720), 46); hand(c, OPEN, OPEN_SH, OPEN_LN, 440, 470, 12, .95)


def p_point(c):  # pointing out of frame
    sleeve(c, (470, 450), 32, (430, 720), 46); hand(c, POINT, POINT_SH, POINT_LN, 470, 450, 58, .95)


def p_mug(c):  # holding a mug at chest height (mug ~9 x 10 cm = ~85 x 95 units at this scale; head ~23 cm = ~240)
    sleeve(c, (392, 545), 36, (470, 720), 46)
    poly(c, [(352, 420), (440, 420), (436, 520), (356, 520)], 'W'); poly(c, [(352, 420), (440, 420)], None, 3, close=False)
    poly(c, [(440, 440), (466, 446), (464, 492), (437, 500)], None, 3)  # handle (away from the viewer)
    hand(c, FIST, FIST_SH, FIST_LN, 398, 545, -4, 1.0)


def p_paper(c):  # holding a letter, pinched between thumb and fingers
    sleeve(c, (420, 520), 34, (470, 720), 46)
    poly(c, [(330, 360), (470, 352), (478, 470), (338, 478)], 'W'); poly(c, [(350, 390), (440, 386)], None, 1.4, close=False)
    poly(c, [(352, 410), (452, 405)], None, 1.4, close=False); poly(c, [(354, 430), (420, 427)], None, 1.4, close=False)
    hand(c, PINCH, PINCH_SH, PINCH_LN, 420, 520, -6, .9)


def main(out):
    W, H = 600, 600; surf = skia.Surface(W * 4, H); c = surf.getCanvas(); c.clear(skia.Color(0x66, 0x75, 0x79))
    for i, (t, f) in enumerate((("A open palm", p_open), ("B pointing", p_point), ("C mug", p_mug), ("D letter", p_paper))):
        c.save(); c.translate(i * W, 0); c.clipRect(skia.Rect(0, 0, W, H)); panel(c, t, f); c.restore()
    surf.makeImageSnapshot().save(out, skia.kPNG)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'hands_ref.png')
