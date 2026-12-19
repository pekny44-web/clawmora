"""28. 11. 2026: depth for 2D shots.
- Foreground overlay ("fg" in a shot): dark, soft shapes in front of the figures (door frame, wall edge, chair back,
  curtain, shelf edge, banister). Drawn after everything with a STRONGER camera (parallax x1.6): they slide faster than
  the room when the camera pushes or pans -> depth.
- Background parallax for closeup / medium / ots: the blurred room moves at half the camera move (the figure is in
  front of it; no floor contact in these framings, so nothing slides under the feet).
Usage in story.json:  "fg": ["frame_left", {"type": "chair_back", "x": 1700}, "curtain_right"]
"""
import skia

W, H = 1920, 1080
FG_PARALLAX = 1.6
BG_PARALLAX = .5
DARK = (34, 30, 30)


def _p(col, a=255, blur=0):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(col[0], col[1], col[2], a))
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def _frame(c, side):  # a door frame / wall edge cutting into the frame
    x0 = 0 if side == "left" else W - 150; w = 150
    c.drawRect(skia.Rect(x0 - 40, -60, x0 + w + 40, H + 60), _p(DARK, 255, 6))
    edge = x0 + w - 26 if side == "left" else x0 + 26  # a thin lit edge on the inner side of the frame
    c.drawRect(skia.Rect(edge - 5, -60, edge + 5, H + 60), _p((96, 84, 74), 200, 3))


def _curtain(c, side):
    x0 = 0 if side == "left" else W - 210
    pth = skia.Path(); pth.moveTo(x0, -40)
    for i in range(7):
        y = -40 + i * 190; dx = 18 if i % 2 else -10
        pth.lineTo(x0 + (210 if side == "left" else 0) + dx * (1 if side == "left" else -1), y)
    pth.lineTo(x0 + (210 if side == "left" else 0), H + 40); pth.lineTo(x0 if side == "left" else W, H + 40)
    pth.lineTo(x0 if side == "left" else W, -40); pth.close()
    c.drawPath(pth, _p((58, 52, 48), 235, 8))


def _chair_back(c, x):  # the back of a wooden chair rising from the bottom edge
    c.drawRect(skia.Rect(x - 24, 640, x + 24, H + 60), _p((52, 38, 30), 255, 6))
    c.drawRect(skia.Rect(x + 150, 700, x + 194, H + 60), _p((52, 38, 30), 255, 6))
    c.drawRoundRect(skia.Rect(x - 40, 610, x + 210, 690), 18, 18, _p((62, 46, 36), 255, 6))


def _shelf(c, side):  # the corner of a shelf / table top in the near corner
    y = 940
    pth = skia.Path()
    if side == "left": pth.moveTo(-40, y); pth.lineTo(520, y + 30); pth.lineTo(520, H + 60); pth.lineTo(-40, H + 60)
    else: pth.moveTo(W + 40, y); pth.lineTo(W - 520, y + 30); pth.lineTo(W - 520, H + 60); pth.lineTo(W + 40, H + 60)
    pth.close(); c.drawPath(pth, _p((48, 40, 36), 250, 7))


def _banister(c, x):  # stairwell banister rods in the foreground
    for i in range(5):
        xx = x + i * 120; c.drawRect(skia.Rect(xx - 9, 520, xx + 9, H + 60), _p((40, 34, 30), 255, 5))
    c.drawRect(skia.Rect(x - 60, 500, x + 600, 540), _p((54, 42, 34), 255, 5))


SHAPES = dict(frame_left=lambda c, d: _frame(c, "left"), frame_right=lambda c, d: _frame(c, "right"),
              curtain_left=lambda c, d: _curtain(c, "left"), curtain_right=lambda c, d: _curtain(c, "right"),
              chair_back=lambda c, d: _chair_back(c, float(d.get("x", 1600))),
              shelf_left=lambda c, d: _shelf(c, "left"), shelf_right=lambda c, d: _shelf(c, "right"),
              banister=lambda c, d: _banister(c, float(d.get("x", 1300))))


def draw_fg(c, spec):
    for it in spec.get("fg") or ():
        d = {"type": it} if isinstance(it, str) else dict(it)
        fn = SHAPES.get(d.get("type"))
        if fn: fn(c, d)


def fg_cam(z, fx, fy):
    """camera for the foreground layer: the push / pan is stronger than for the room."""
    return 1 + (z - 1) * FG_PARALLAX, W / 2 + (fx - W / 2) * FG_PARALLAX, H / 2 + (fy - H / 2) * FG_PARALLAX


def bg_cam(z, fx, fy):
    return 1 + (z - 1) * BG_PARALLAX, W / 2 + (fx - W / 2) * BG_PARALLAX, H / 2 + (fy - H / 2) * BG_PARALLAX
