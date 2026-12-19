"""Neutral household props. Native size at s=1. See references/tom-ella-tester.md."""

from functools import partial
import skia
from ..kit import rect, oval, circ, line, poly, ink, INK, LW, CREAM, GOLD

PIN = (12, -435)


def fridge(c, t, o):
    rect(c, -96, -592, 96, 0, "#91B0BA", LW, 14)
    for y, h in [(-592, 391), (-197, 189)]:
        rect(c, -96, y, 90, y + h, "#E7F1EB", 5, 13)
        line(c, -83, y + 10, 74, y + 10, 5, "#FFFFFF")
        rect(c, -83, y + 55, -70, y + 153, "#A7BBC5", 3, 6)
    circ(c, *PIN, 7, "#E8664A", 2)
    if o.get("drawing"):
        c.save()
        c.translate(*PIN)
        drawing(c, t, o, o["drawing"])
        c.restore()


def drawing(c, t, o, state):
    blue, red = "#3F7A8C", "#E8664A"

    def crayon(points, col=blue, w=1.9):
        for p, q in zip(points, points[1:]):
            line(c, *p, *q, w, col)

    def robot(x, y, s):
        c.save()
        c.translate(x, y)
        c.scale(s, s)
        crayon([(-13, -12), (12, -13), (13, 12), (-12, 13), (-13, -12)])
        crayon([(0, -12), (-2, -18)], red)
        circ(c, -2, -19, 2.4, GOLD, 0.7)
        crayon([(-9, 13), (-10, 30), (10, 31), (9, 13)])
        for i in [-1, 1]:
            circ(c, 6 * i, -3, 1.9, INK, 0)
            crayon([(i * 6, 31), (i * 7, 41), (i * 12, 41)], red)
        crayon([(-6, 4), (0, 7), (6, 3)], red)
        circ(c, 0, 22, 3.8, GOLD, 0)
        c.restore()

    def skillet(x, y):
        crayon([(x - 11, y - 4), (x, y)], INK)
        oval(c, x - 2, y - 3, x + 14, y + 3, INK, 0)
        oval(c, x, y - 4, x + 12, y, GOLD, 0)

    rect(c, -34, 0, 34, 95, "#FFF9E5", 1, 1)
    crayon([(-29, 84), (-14, 82), (9, 85), (30, 80)], "#71A36A", 1.5)
    if state == "family":
        for x, y, h in [(-20, 25, 48), (-4, 39, 34)]:
            circ(c, x, y, 7, "#FFCE92", 1)
            crayon([(x - 7, y - 3), (x - 3, y - 9), (x + 6, y - 6)], "#805236", 3)
            crayon(
                [
                    (x, y + 8),
                    (x, y + h - 10),
                    (x - 6, y + h),
                    (x, y + h - 10),
                    (x + 7, y + h),
                ]
            )
            crayon([(x - 8, y + 18), (x, y + 12), (x + 10, y + 16)], red)
            circ(c, x + 2, y, 1, INK, 0)
        skillet(17, 58)
        robot(22, 70, 0.27)
    else:
        robot(-6, 48, 0.8)
        crayon([(-14, 63), (-23, 69)])
        crayon([(2, 63), (8, 56)])
        skillet(19, 60)
        if state == "bubble":
            crayon([(3, 20), (9, 29), (12, 18)], INK, 1)
            rect(c, -28, 6, 28, 22, "#FFFFFF", 1, 7)
    circ(c, 0, 1, 4, "#E8664A", 1)


def pancakes(c, t, o):
    oval(c, -44, -14, 44, 0, "#8DB1B8", 2)
    oval(c, -46, -18, 46, -4, "#FFF7E6", 2)
    for i, x in enumerate([-3, 2, -1, 4, 0]):
        y = -13 - 5 * i
        oval(c, x - 33, y - 7, x + 33, y + 7, "#B46027", 1.5)
        oval(
            c, x - 31, y - 8, x + 31, y + 4, "#75402A" if i in (1, 4) else "#F7BE5B", 1
        )
    for x, y, w in [(-16, -35, 7), (5, -37, 11), (13, -33, 6)]:
        oval(c, x - w, y - 2, x + w, y + 2, "#38252A", 0)


def cereal(c, t, o):
    rect(c, -32, -96, 32, 0, "#F2B66D", 2.5, 2)
    rect(c, 19, -95, 31, -1, "#C8775A", 1.5)
    rect(c, -31, -83, 18, -55, "#E8664A", 0)
    circ(c, -6, -69, 10, GOLD, 1.5)
    oval(c, -25, -49, 13, -13, "#467A86", 1.8)
    oval(c, -26, -47, 14, -30, CREAM, 1.3)
    for x in range(-19, 12, 7):
        circ(c, x, -40 + x % 3, 2.7, "#D58E35", 0.7)


def cable(c, t, o, plugged):
    # Both versions share the same outlet and the same equipment end.
    rect(c, 143, -111, 177, -77, "#EFE3CF", 2.4, 4)
    circ(c, 160, -94, 12, "#D7C6A7", 1.4)
    for dx in [-5, 5]:
        circ(c, 160 + dx, -94, 2, INK, 0)
    path = skia.Path()
    path.moveTo(0, -7)
    if plugged:
        path.cubicTo(108, 11, 83, -38, 106, -76)
        path.quadTo(118, -96, 151, -94)
        rect(c, 149, -102, 169, -86, "#3A3D4E", 2, 3)
    else:
        path.cubicTo(38, -6, 32, -45, 60, -46)
        path.cubicTo(101, -47, 57, -4, 109, -7)
        path.lineTo(141, -7)
        for y in (-10, -4):
            line(c, 157, y, 167, y, 2, "#535866")
        rect(c, 140, -14, 158, 0, "#3A3D4E", 2, 3)
    c.drawPath(path, ink(4))
    c.drawPath(path, ink(1, "#737A85"))


ICONS = dict(
    te_fridge=fridge,
    te_pancakes=pancakes,
    te_cereal=cereal,
    te_plug_in=partial(cable, plugged=True),
    te_plug_out=partial(cable, plugged=False),
)
for state in ("robot", "bubble", "family"):
    ICONS["te_drawing_" + state] = partial(drawing, state=state)
