"""Day shift. Blank cartons and an unobstructed central bay."""

from ..kit import rect, line, poly, shade, LW
from .. import sets as S
from ..look import light_shaft


def set_warehouse(c, o):
    rect(c, -900, -600, 2820, 1680, "#DCEAF0", 0)
    rect(c, -900, 733, 2820, 947, "#9DB7A6", 0)
    line(c, -900, 733, 2820, 733)
    rect(c, -900, 947, 2820, 1680, "#A7B9C1", 4)
    for x in range(-1200, 3200, 256):
        line(c, x, 947, x + (x - 960) * 0.33, 1280, 3, "#8C9EA9")
    for y in (1026, 1130, 1260):
        line(c, -900, y, 2820, y, 3, "#8C9EA9")
    for x in (662, 1230):
        poly(c, [(x, 949), (x + 18, 949), (x + 19, 1170), (x - 4, 1170)], "#F2C14E", 0)
    # Daylight from high factory glazing, using the apartment sky palette.
    for x in range(-900, 2820, 240):
        rect(c, x, 68, x + 240, 242, "#8FCCEF", 5)
        rect(c, x + 3, 145, x + 237, 239, "#BFE3F5", 0)
        line(c, x, 145, x + 240, 145, 5)
        line(c, x + 120, 68, x + 120, 241, 5)
        poly(c, [(x + 6, 117), (x + 56, 73), (x + 78, 73), (x + 6, 139)], "#E9F7FA", 0)
    rect(c, -900, 239, 2820, 260, "#52778A", 5)
    rect(c, 775, 272, 1145, 948, "#446075", LW, 6)
    rect(c, 800, 291, 1120, 947, "#A3BEC7", LW)
    for y in range(310, 930, 50):
        line(c, 804, y, 1116, y, 3, "#7A97A6")
    for x in (819, 969):
        rect(c, x, 495, x + 134, 581, "#36566C", 4, 10)
        rect(c, x + 9, 504, x + 125, 572, "#AFE1EF", 3, 6)
        poly(
            c,
            [(x + 14, 567), (x + 66, 508), (x + 90, 508), (x + 38, 567)],
            "#EBF9FF",
            0,
        )
    rect(c, 893, 852, 1027, 867, "#49647A", 4, 6)
    for x in (749, 1171):
        rect(c, x - 15, 766, x + 15, 980, "#EFAF45", 5, 9)
        for y in (801, 874):
            rect(c, x - 14, y, x + 14, y + 32, "#33374B", 0)
    for bay, x in enumerate((-1130, -536, 58, 1268, 1862, 2456)):
        rect(c, x, 160, x + 594, 1016, "#465E70")
        for level, y in enumerate((370, 678, 986)):
            rect(c, x + 16, y - 200, x + 575, y, "#577587", 0)
            for dx in range(35, 550, 83):
                rect(c, x + dx, y - 24, x + dx + 54, y, "#965E3E", 4)
            rect(c, x + 26, y - 40, x + 568, y - 22, "#CE955D", 4)
            left = x + 33
            widths = [(165, 183, 164), (253, 267), (138, 220, 154)][(bay + level) % 3]
            for i, w in enumerate(widths):
                col = ("#E9B779", "#D89761", "#C88954")[(i + bay + level) % 3]
                top = y - 40 - (145 + (bay * 17 + i * 31 + level * 37) % 85)
                rect(c, left, top, left + w, y - 40, col, 5, 4)
                rect(c, left + 4, top + 4, left + w - 4, top + 20, shade(col, 1.08), 0)
                rect(
                    c, left + w * 0.42, top + 3, left + w * 0.58, top + 51, "#F9D89B", 2
                )
                rect(c, left + 3, y - 59, left + w - 3, y - 43, shade(col, 0.91), 0)
                if i == 1:
                    rect(
                        c,
                        left + w / 2 - 25,
                        top + 66,
                        left + w / 2 + 25,
                        top + 80,
                        "#71452F",
                        3,
                        7,
                    )
                left += w + 9
            rect(c, x, y, x + 594, y + 34, "#DD7246", LW)
            line(c, x + 4, y + 9, x + 590, y + 9, 4, "#F6A467")
        for a in (x, x + 565):
            rect(c, a, 79, a + 29, 1034, "#3F7A8C", LW, 4)
            for y in range(108, 987, 44):
                rect(c, a + 10, y, a + 18, y + 16, "#203748", 0, 3)
            rect(c, a - 9, 955, a + 38, 1034, "#F2B66D", 5, 4)
    light_shaft(c, 670, 75, 1248, 235, 1050, "day", lean=-285)
    return dict(
        floor=1050,
        door_x=960,
        exit_x=960,
        spots=[(960, 1050), (760, 1050), (1160, 1050)],
        shelves=[370, 678, 986],
        ambient=S.AMBIENT["day"],
        lights=[],
        windows=[],
        bulbs=[],
        outdoor=False,
    )
