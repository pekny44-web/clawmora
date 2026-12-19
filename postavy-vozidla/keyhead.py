"""Prototype (7. 12.): head as designed keyforms at 0 / 35 / 90 deg (same point count), blended in between (Live2D style).
35 deg = the 3/4 bust from The_Letter.py; 0 and 90 drawn to match. Negative angle = mirrored (facing left)."""
import math, skia
K, W, G, D, A, F, H, O = (0xFF141922, 0xFFEEE2C8, 0xFF667579, 0xFF34414A, 0xFFFFAC32, 0xFFE4B38B, 0xFFA56B56, 0xFF737653)
KEYS = (0, 35, 90)
P = {  # part: (fill, ink width, {angle: points})
 'head':  (F, 3, {0: [(-74,-60),(-40,-110),(40,-110),(74,-60),(72,10),(56,80),(14,124),(-14,124),(-56,80),(-72,10)],
                 35: [(-78,-64),(-34,-111),(56,-94),(76,-54),(68,20),(60,79),(20,126),(-2,123),(-66,65),(-72,0)],
                 90: [(-70,-60),(-30,-110),(40,-100),(66,-56),(72,10),(66,70),(46,122),(10,120),(-30,62),(-82,0)]}),
 'shade': (H, 0, {0: [(-74,-48),(-58,-30),(-54,28),(-32,62),(-38,88),(-8,124),(-14,124),(-56,80)],
                 35: [(-76,-49),(-45,-29),(-38,29),(-7,62),(-19,86),(19,122),(0,119),(-65,64)],
                 90: [(-74,-48),(-8,-30),(0,30),(24,62),(10,90),(40,122),(10,120),(-30,62)]}),
 'shade2': (H, 0, {0: [(74,-48),(58,-30),(54,28),(32,62),(38,88),(8,124),(14,124),(56,80)], 35: [(72,0)] * 8, 90: [(72,0)] * 8}),
 'hair':  (K, 3, {0: [(-66,30),(-84,-40),(-86,-88),(-62,-106),(-46,-132),(-6,-150),(6,-150),(46,-132),(62,-106),(86,-88),(84,-40),(66,30),(60,28),(56,-10),(30,-64),(0,-46),(-30,-64),(-56,-10),(-60,28)],
                 35: [(-75,38),(-98,-47),(-90,-87),(-65,-95),(-76,-107),(-20,-132),(29,-127),(68,-146),(59,-124),(91,-119),(78,-80),(78,-80),(78,-80),(40,-58),(57,-81),(3,-53),(-43,-57),(-54,9),(-63,35)],
                 90: [(-62,40),(-94,-40),(-90,-88),(-62,-100),(-72,-110),(-12,-132),(36,-124),(72,-140),(62,-118),(86,-110),(70,-72),(70,-72),(70,-72),(48,-60),(56,-78),(22,-56),(-8,-50),(-22,0),(-32,32)]}),
 'sheen1': (G, 0, {0: [(-60,-100),(-26,-124),(-4,-128),(-24,-112)], 35: [(-78,-89),(-31,-116),(16,-111),(-27,-105)], 90: [(-82,-80),(-42,-112),(4,-112),(-38,-102)]}),
 'sheen2': (G, 0, {0: [(24,-112),(4,-128),(26,-124),(60,-100)], 35: [(-30,-74),(12,-89),(46,-110),(26,-86)], 90: [(-52,-70),(-10,-88),(24,-106),(4,-84)]}),
 'ear':   (F, 2, {0: [(-70,6),(-82,-2),(-90,10),(-84,44),(-66,50)], 35: [(-57,14),(-77,1),(-87,11),(-78,43),(-58,51)], 90: [(-8,10),(-26,-4),(-38,8),(-32,44),(-10,52)]}),
 'earin': (None, 2, {0: [(-84,14),(-77,15),(-74,30)], 35: [(-78,17),(-69,18),(-65,32)], 90: [(-28,16),(-20,17),(-18,32)]}),
 'earin2': (None, 2, {0: [(84,14),(77,15),(74,30)], 35: [(66,14)] * 3, 90: [(68,14)] * 3}),
 'ear2':  (F, 2, {0: [(70,6),(82,-2),(90,10),(84,44),(66,50)], 35: [(66,14)] * 5, 90: [(68,14)] * 5}),
 'brow1': (K, 1, {0: [(-54,-14),(-30,-12),(-6,-2),(-10,2),(-46,-6)], 35: [(-43,-15),(-19,-12),(11,-2),(6,2),(-31,-6)], 90: [(52,-6)] * 5}),
 'brow2': (K, 1, {0: [(6,-2),(30,-12),(54,-14),(46,-6),(10,2)], 35: [(30,-2),(48,-10),(64,-18),(66,-10),(31,3)], 90: [(40,-4),(52,-10),(64,-16),(66,-8),(41,4)]}),
 'noseF': (F, 0, {0: [(0,46),(6,50),(-6,50)], 35: [(28,14),(39,47),(23,52)], 90: [(66,12),(88,44),(66,50)]}),
 'noseS': (H, 0, {0: [(0,40),(-6,50),(6,50)], 35: [(23,8),(19,52),(38,49)], 90: [(62,8),(60,48),(80,46)]}),
 'noseL': (None, 2, {0: [(0,46),(6,50),(-6,50)], 35: [(28,14),(39,47),(23,52)], 90: [(66,12),(88,44),(66,50)]}),
 'mouth': (None, 2, {0: [(-20,75),(0,72),(20,75)], 35: [(-6,76),(17,71),(39,73)], 90: [(48,76),(58,72),(66,74)]}),
 'lip':   (H, 0, {0: [(-12,80),(12,80),(0,86)], 35: [(4,80),(30,78),(14,85)], 90: [(52,80),(64,79),(58,85)]}),
 'cheek': (None, 1, {0: [(-40,23),(-40,23)], 35: [(-25,21),(-11,23)], 90: [(8,22),(8,22)]}),
}
EYES = {0: [(-30, 6, 1.0), (30, 6, 1.0)], 35: [(-13, 9, .92), (48, 8, 1.0)], 90: [(30, 7, 0.0), (54, 6, .5)]}  # far, near: x, y, x-scale

def _blend(tab, a):
    a = min(90, max(0, a))
    k0, k1 = (0, 35) if a <= 35 else (35, 90)
    u = (a - k0) / (k1 - k0); u = u * u * (3 - 2 * u) if False else u
    return [(p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u) if len(p) == 2 else tuple(p[i] + (q[i] - p[i]) * u for i in range(len(p))) for p, q in zip(tab[k0], tab[k1])]

def _paint(col, w=0):
    p = skia.Paint(Color=col, AntiAlias=True)
    if w: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeJoin(skia.Paint.kRound_Join); p.setStrokeCap(skia.Paint.kRound_Cap)
    return p

def _poly(c, fill, pts, w, close=True):
    q = skia.Path(); q.moveTo(*pts[0])
    for x in pts[1:]: q.lineTo(*x)
    if close and fill is not None: q.close()
    if fill is not None: c.drawPath(q, _paint(fill))
    if w: c.drawPath(q, _paint(K, w))
    return q

def _eye(c, x, y, sx, g, b):
    if sx < .05: return
    c.save(); c.translate(x, y); c.scale(sx, max(.04, b))
    _poly(c, W, [(-24,-3),(-12,-8),(13,-5),(23,0),(5,6),(-13,4)], 2)
    c.drawCircle(g, 0, 6, _paint(K)); c.drawCircle(g + 2, -2, 1, _paint(W)); c.restore()

def body(c, a=35):  # the 3/4 bust body from The_Letter; the neck top follows the head angle
    dx = (a - 35) * .3; nw = 1 - abs(a - 35) / 300
    _poly(c, O, [(-205,310),(-180,178),(-62,118),(58,120),(152,196),(184,330)], 3)
    _poly(c, D, [(-185,310),(-161,187),(-60,128),(-90,212),(-25,310)], 0)
    _poly(c, F, [(-48*nw+dx,65),(47*nw+dx,66),(42,173),(12,212),(-52,147)], 3)
    _poly(c, H, [(-48*nw+dx,85),(45*nw+dx,98),(39,155),(-45,119)], 0)
    _poly(c, O, [(-98,153),(-65,106),(14,212),(-60,177),(-47,198),(-5,265),(-101,178)], 3)
    _poly(c, K, [(14,212),(47,159),(63,191),(18,290)], 3)

def head(c, ang, gaze=6, blink=1.0, tilt=-5, dy=0.0):
    """ang: -90..90 (negative = facing left). gaze: pupil offset in eye units."""
    a = abs(ang); c.save(); c.translate(0, dy)
    if ang < 0: c.scale(-1, 1)
    c.rotate(tilt)
    if ang < 0: gaze = -gaze
    for name in ('ear2', 'earin2'):
        fill, w, tab = P[name]; _poly(c, fill, _blend(tab, a), w, close=fill is not None)
    hp = None
    for name in ('head', 'shade', 'shade2', 'hair', 'sheen1', 'sheen2', 'ear', 'earin'):
        fill, w, tab = P[name]
        pts = _blend(tab, a)
        if name in ('shade', 'shade2'):
            c.save(); c.clipPath(hp, doAntiAlias=True); _poly(c, fill, pts, 0); c.restore(); continue
        q = _poly(c, fill, pts, w, close=fill is not None)
        if name == 'head': hp = q
    for (x, y, sx), gz in zip(_blend(EYES, a), (gaze, gaze)):
        _eye(c, x, y, sx, gz, blink)
    for name in ('brow1', 'brow2', 'noseF', 'noseS', 'noseL', 'lip', 'mouth', 'cheek'):
        fill, w, tab = P[name]
        _poly(c, fill, _blend(tab, a), w, close=fill is not None)
    c.restore()

if __name__ == "__main__":
    import sys, subprocess
    angs = [0, 15, 35, 60, 90, -35]
    Wc, Hc = 420, 560
    surf = skia.Surface(Wc * len(angs), Hc); c = surf.getCanvas(); c.clear(G)
    for i, a in enumerate(angs):
        c.save(); c.translate(Wc * i + Wc / 2, 230); c.scale(1.0, 1.0)
        if a < 0: c.save(); c.scale(-1, 1); body(c); c.restore()
        else: body(c)
        head(c, a, gaze=6 if a >= 0 else 6); c.restore()
        c.drawString(f"{a}°", Wc * i + 14, 34, skia.Font(skia.Typeface('DejaVu Sans Mono'), 26), _paint(W))
    surf.makeImageSnapshot().save("/tmp/noir/keys.png")
    # turn video 0 -> 90 -> -35 (3 s each leg), 30 fps, 960x540
    s2 = skia.Surface(960, 540); c2 = s2.getCanvas()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "960x540", "-r", "30", "-i", "-", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "/tmp/noir/turn.mp4"], stdin=subprocess.PIPE)
    seq = []; blink = []
    def ease(u): return u * u * (3 - 2 * u)
    def hold(ang, n, drift=4):
        for i in range(n): seq.append(ang + drift * math.sin(i / n * math.pi)); blink.append(1.0)
    dys = []
    def hold(ang, n, drift=4):  # (redefined: keeps dys in step)
        for i in range(n): seq.append(ang + drift * math.sin(i / n * math.pi)); blink.append(1.0); dys.append(0.0)
    def turn(a0, a1, n=5):
        ov = (a1 - a0) * .08  # overshoot 8 %, settles in 4 frames
        for i in range(n):
            u = ease((i + 1) / n); seq.append(a0 + (a1 - a0 + ov) * u)
            blink.append(.1 if 0 < i < n - 1 else .5); dys.append(7 * math.sin(math.pi * (i + 1) / n))  # head dips through the turn
        for i in range(4):
            u = ease((i + 1) / 4); seq.append(a1 + ov * (1 - u)); blink.append(1.0); dys.append(0.0)
    hold(35, 40); turn(35, 90); hold(90, 35, 3); turn(90, 0, 6); hold(0, 35, 3); turn(0, -35, 5); hold(-35, 35); turn(-35, 35, 7); hold(35, 30)
    for a, bl, dy_ in zip(seq, blink, dys):
        c2.clear(G); c2.save(); c2.translate(480, 250); c2.scale(1.25, 1.25)
        body(c2, max(-90, min(90, a)))
        head(c2, a, blink=bl, dy=dy_); c2.restore()
        ff.stdin.write(s2.makeImageSnapshot().toarray().tobytes())
    ff.stdin.close(); ff.wait()
