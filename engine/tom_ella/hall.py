"""Apartment corridor, looking across the runner toward Ella's door."""

import os

import skia
from .. import sets as S
from ..kit import LW, INK, rect, circ, oval, poly, line, fp, shade


def set_flat_hall(c, o):
    opened = o.get("door", "half") == "half"
    time = o.get("time", "day")
    wall, stripe = S.WARM["cream"]
    rect(c, -900, -600, 2820, 940, wall, 0)
    for x in range(-900, 2820, 96):
        line(c, x, -600, x, 900, 3, stripe)
    rect(c, -900, 893, 2820, 940, "#EFE3CF", 4)
    rect(c, -900, 940, 2820, 1680, "#A0704A", 0)
    for x in range(-900, 3120, 130):
        line(c, x, 940, x - 260, 1680, 3, "#8C603E")
    line(c, -900, 940, 2820, 940)
    # A runner continues into the overscan.
    rect(c, 140, 1006, 1820, 1166, "#467A86", 5, 48)
    rect(c, 162, 1022, 1798, 1150, "#5897A1", 3, 35)
    for x in range(220, 1780, 97):
        poly(c, [(x, 1037), (x + 31, 1052), (x, 1067), (x - 31, 1052)], "#F2D2A0", 0)
    for x in (-142, 966, 1744):
        main = x == 966
        fill = "#C8775A" if main else "#9DB7A6"
        rect(c, x - 24, 260, x + 376, 940, "#F2ECE0", LW, 6)
        rect(c, x, 284, x + 352, 940, "#FFE9B5" if main and opened else fill)
        c.save()
        if main and opened:
            # Show just the room beyond the jamb. The door leaf stays behind the actor.
            rect(c, x + 162, 287, x + 349, 807, "#F5B28D", 0)
            for dx in (203, 295):
                line(c, x + dx, 290, x + dx, 793, 3, "#E89E7A")
            rect(c, x + 162, 789, x + 349, 813, "#FFEDC3", 3)
            rect(c, x + 162, 814, x + 349, 937, "#DFA264", 0)
            for dx, dy in [(186, 381), (235, 401), (284, 409), (333, 405)]:
                line(c, x + dx - 40, dy - 12, x + dx, dy, 3)
                circ(c, x + dx, dy + 8, 9, "#FFF1A2", 3)
            c.translate(x, 284)
            c.concat(skia.Matrix.MakeAll(0.48255, 0, 0, 0.115, 1, 0, 0.115 / 656, 0, 1))
        else:
            c.translate(x, 284)
        rect(c, 0, 0, 352, 656, fill, LW, 3)
        for t, b in ((31, 297), (353, 623)):
            rect(c, 30, t, 322, b, shade(fill, 1.08), 4, 7)
        circ(c, 299, 327, 16, "#E9B44C", 4)
        rect(c, 248, 320, 305, 334, "#F6CB71", 4, 7)
        c.restore()
    # Bench, school bag, coat pegs and shoes.
    rect(c, 310, 437, 732, 481, "#975D3A", LW, 8)
    for x in (360, 466, 572, 678):
        line(c, x, 459, x, 491, 10)
        circ(c, x, 490, 12, "#DDA867", 4)
    for x in (312, 718):
        rect(c, x, 829, x + 26, 975, "#88562E", 5)
    rect(c, 288, 813, 767, 848, "#C89463", LW, 8)
    S.small_plant(c, 397, 813, 1.08)
    for x in (487, 599):
        rect(c, x, 896, x + 51, 948, "#C8775A", 5, 12)
        rect(c, x, 918, x + 92, 955, "#E8664A", 5, 17)
        rect(c, x - 1, 945, x + 93, 959, "#FFF4DB", 4, 6)
    if os.environ.get("RM_TEHALLBAG_OLD") == "1":  # Astra's 44275ed bag: 176 x 206 px = 0.55 x 0.64 m (an adult's rucksack)
        line(c, 560, 618, 675, 491, 9)
        line(c, 675, 491, 705, 657, 9)
        rect(c, 529, 604, 705, 810, "#365B72", LW, 38)
        rect(c, 543, 618, 691, 795, "#49879A", 4, 30)
        rect(c, 556, 715, 678, 786, "#E6A94E", 5, 18)
        line(c, 562, 735, 672, 735, 4)
        circ(c, 619, 669, 22, "#F2ECE0", 4)
    else:  # 19. 12. (his "Všechno oprav"): a child's school bag 0.33 x 0.39 m (106 x 124 px) on the same peg
        line(c, 588, 566, 675, 491, 7)
        line(c, 675, 491, 650, 566, 7)
        c.save(); c.translate(617, 560); c.scale(.6, .6); c.translate(-617, -604)
        rect(c, 529, 604, 705, 810, "#365B72", LW / .6 * .8, 38)
        rect(c, 543, 618, 691, 795, "#49879A", 4, 30)
        rect(c, 556, 715, 678, 786, "#E6A94E", 5, 18)
        line(c, 562, 735, 672, 735, 4)
        circ(c, 619, 669, 22, "#F2ECE0", 4)
        c.restore()
    S.frame_pic(c, 1437, 333, 171, 210)
    rect(c, 1390, 594, 1438, 659, "#F2ECE0", 4, 5)
    rect(c, 1400, 603, 1428, 644, "#EBDCC0", 3, 4)
    lights = []
    if opened:
        path = skia.Path()
        path.moveTo(1126, 939)
        for p in [(1318, 939), (1672, 1140), (920, 1140)]:
            path.lineTo(*p)
        path.close()
        c.drawPath(path, fp("#FFDA82", 146))
        lights = [
            ("path", path, 0.85, 10),
            ("path", skia.Path().addRect(skia.Rect(1126, 284, 1318, 940)), 0.94, 6),
            ("pool", 1222, 890, 380, 0.53),
        ]
    return dict(
        floor=1050,
        door_x=1222,
        threshold=(1222, 940),
        opening=(1126, 284, 1318, 940) if opened else None,
        spots=[(1222, 940), (864, 1050)],
        exit_x=1222,
        ambient=S.AMBIENT[time],
        lights=lights,
        windows=[],
        bulbs=[],
        outdoor=False,
    )
