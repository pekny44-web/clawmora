"""Reusable sets. Each set draws its static background and returns an info dict:
floor (feet y for s=1 characters), lights (for night()), ambient, bulbs (add_light after night)."""
import math, random
import skia
from .kit import *
from . import multiplane as MP_
from . import multiplane as _MP

AMBIENT = dict(night='#4C5CA0', dusk='#9C7FA6', day='#F2EEE8')
_r = random.Random(7)
STARS = [(_r.uniform(-300, W + 300), _r.uniform(-200, 760), _r.choice((1.6, 2.0, 2.6, 3.2)), _r.uniform(0, 6)) for _ in range(130)]
SPECK = [(_r.uniform(-200, W + 200), _r.uniform(-100, H + 100), _r.uniform(1.5, 4.5), _r.uniform(40, 110)) for _ in range(300)]


def sky(c, time, h=860, x0=-2000, x1=W + 2000):
    _MP.sky_hit(c)  # 3. 12. (P5): far plane
    top, bot = dict(night=('#0A1136', '#24338A'), dusk=('#3A2A6A', '#F09A6A'), day=('#5FB2EE', '#CDEBFA'))[time]
    c.drawRect(skia.Rect(x0, -1500, x1, H + 1500), sp(linear(0, 0, 0, h, [hx(top), hx(bot)])))


def stars(c):
    for (sx, sy, r, ph) in STARS: c.drawCircle(sx, sy, r, fp('#E8ECFF', 150 + 90 * math.sin(ph)))


def moon(c, x, y, r=50):
    for k, a in ((3.0, 16), (2.2, 22), (1.55, 30)): c.drawCircle(x, y, r * k, fp('#C9D4FF', a))
    c.drawCircle(x, y, r, fp('#F3EDD3')); c.drawCircle(x - r * .3, y - r * .25, r * .16, fp('#D9D2B4')); c.drawCircle(x + r * .25, y + r * .3, r * .22, fp('#DDD6B8'))


def sun(c, x, y, r=60):
    for k, a in ((3.2, 20), (2.2, 34), (1.5, 60)): c.drawCircle(x, y, r * k, fp('#FFF3B0', a))
    circ(c, x, y, r, '#FFE27A', LW * .8)


def cloud(c, x, y, s, v='#2C3B80', a=255):
    p = skia.Path()
    for dx, dy, r in ((-70, 8, 34), (-30, -14, 46), (22, -6, 40), (64, 10, 30)): p.addCircle(x + dx * s, y + dy * s, r * s)
    p.addRect(skia.Rect(x - 100 * s, y + 8 * s, x + 92 * s, y + 40 * s)); c.drawPath(p, fp(v, a))


def block(c, x, w, h, base, seed, time, lit=.4, lw=LW, body=None, roof=None):
    r = random.Random(seed); top = base - h
    pal = dict(night=('#1C2658', '#131A42', '#263272'), dusk=('#5A4070', '#3E2C55', '#6E5288'), day=('#D9C6A5', '#9E6B4A', '#8FB5D0'))[time]
    body = body or [pal[0], '#C7B08F', '#B8C4CF', '#D7A98A'][seed % 4] if time == 'day' else body or pal[0]
    rect(c, x, top, x + w, base + 600, body, lw)
    poly(c, [(x - 8, top), (x + 16, top - 40), (x + w - 16, top - 40), (x + w + 8, top)], roof or pal[1], lw)
    cols = max(2, int((w - 30) // 46)); rows = int((h - 30) // 62); gap = (w - cols * 22) / (cols + 1)
    for j in range(rows):
        for i in range(cols):
            wx, wy = x + gap + i * (22 + gap), top + 26 + j * 62; on = r.random() < lit and time != 'day'
            rect(c, wx, wy, wx + 22, wy + 36, '#F2D88C' if on else pal[2], lw * .5)
            if on: c.drawRect(skia.Rect(wx - 8, wy - 8, wx + 30, wy + 44), fp('#FFD98A', 34, blur=7))


def far_city(c, base, time, seed=3):
    v = dict(night='#1A2560', dusk='#5C4A7E', day='#9DB8D2')[time]; r = random.Random(seed); x = -400
    while x < W + 400:
        w = r.uniform(90, 200); h = r.uniform(120, 260)
        c.drawRect(skia.Rect(x, base - h, x + w, base + 300), fp(v)); c.drawRect(skia.Rect(x + 10, base - h - 26, x + w - 10, base - h), fp(v))
        if time != 'day':
            for j in range(int(h // 50)):
                for i in range(int(w // 40)):
                    if r.random() < .3: c.drawRect(skia.Rect(x + 12 + i * 40, base - h + 16 + j * 50, x + 24 + i * 40, base - h + 36 + j * 50), fp('#E9CF86', 200))
        x += w + r.uniform(-6, 10)


def city_view(c, x0, y0, x1, y1, time, seed=5):
    c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
    sky(c, time, y1, x0, x1)
    if time == 'night': stars(c); moon(c, x0 + 100, y0 + 84, 30)
    elif time == 'day': sun(c, x1 - 120, y0 + 100, 40); cloud(c, x0 + 230, y0 + 150, .7, '#FFFFFF', 230)
    blur_begin(c, 1.6); c.save(); c.translate(x0, y0 + 160); c.scale(.5, .5); far_city(c, 800, time, seed); c.restore(); c.restore()
    w = x1 - x0
    for k, (fx, fw, fh) in enumerate(((.0, .23, .28), (.26, .2, .4), (.62, .22, .33), (.86, .2, .46))):
        block(c, x0 + fx * w, fw * w, fh * (y1 - y0), y1, seed * 10 + k, time, lw=LW * .7)
    for k in (0, 1):
        px = x0 + 100 + k * 150
        c.drawPath(skia.Path.Polygon([(px, y0), (px + 60 - k * 30, y0), (px - 190 + 60 - k * 30, y1), (px - 190, y1)], True), fp('#FFFFFF', 15))
    c.restore()


def window(c, x0, y0, x1, y1, time, frame='#3B2416', seed=5, curtains='#93222B'):
    city_view(c, x0, y0, x1, y1, time, seed)
    for (a, b, cc, d) in ((x0 - 22, y0 - 22, x1 + 22, y0), (x0 - 22, y1, x1 + 22, y1 + 22), (x0 - 22, y0, x0, y1), (x1, y0, x1 + 22, y1)):
        rect(c, a, b, cc, d, frame, LW * .8)
    mx = (x0 + x1) / 2; my = y0 + (y1 - y0) * .38
    line(c, mx, y0, mx, y1, 14, INK); line(c, mx, y0, mx, y1, 7, frame); line(c, x0, my, x1, my, 14, INK); line(c, x0, my, x1, my, 7, frame)
    rect(c, x0 - 44, y1 + 22, x1 + 44, y1 + 48, shade(frame, 1.3), LW * .8)
    if curtains:
        line(c, x0 - 110, y0 - 36, x1 + 110, y0 - 36, 12, INK); line(c, x0 - 110, y0 - 36, x1 + 110, y0 - 36, 6, '#C9A04A')
        for (cx0, cx1) in ((x0 - 96, x0 - 14), (x1 + 14, x1 + 96)):
            poly(c, [(cx0, y0 - 36), (cx1, y0 - 36), (cx1 + 8, y1 + 60), (cx0 - 10, y1 + 60)], curtains, LW)
            for k in (1, 2, 3): c.drawLine(cx0 + k * (cx1 - cx0) / 4, y0 - 30, cx0 - 6 + k * (cx1 - cx0 + 14) / 4, y1 + 54, ink(4, shade(curtains, .75)))
    p = skia.Path(); p.addRect(skia.Rect(x0, y0, x1, y1)); return p


# ---------------------------------------------------------------- small set dressing
def wall_clock(c, x, y, r=62):
    circ(c, x, y, r, '#F4EFE2', LW); line(c, x, y, x, y - r * .68, LW * .8); line(c, x, y, x + r * .45, y + r * .2, LW * .8); c.drawCircle(x, y, 5, fp(INK))


def calendar(c, x, y, top='MAY', big='12'):
    rect(c, x, y, x + 140, y + 170, '#F7F3E8', LW); rect(c, x, y, x + 140, y + 48, '#C8242C', LW)
    label(c, top, x + 70, y + 38, fit_size(top, 38, 120), CREAM, align='center', skew=-0.1); label(c, big, x + 70, y + 130, fit_size(big, 64, 120), INK, align='center', skew=-0.1)


def frame_pic(c, x, y, w=170, h=210):
    rect(c, x, y, x + w, y + h, '#C39A45', LW); rect(c, x + 18, y + 18, x + w - 18, y + h - 18, '#EFE6CE', LW * .6)
    poly(c, [(x + 26, y + h - 28), (x + 60, y + h - 100), (x + 86, y + h - 60), (x + 114, y + h - 120), (x + w - 26, y + h - 28)], '#9DB7A6', LW * .5)
    c.drawCircle(x + w - 58, y + 54, 13, fp('#E9B44C'))


def banker_lamp(c, x, y):
    oval(c, x - 58, y - 16, x + 58, y + 6, '#D0A548', LW * .8); line(c, x, y - 8, x, y - 118, 12, INK); line(c, x, y - 8, x, y - 118, 6, '#E3BC5C')
    sh = skia.Path(); sh.moveTo(x - 116, y - 112); sh.cubicTo(x - 96, y - 196, x + 96, y - 196, x + 116, y - 112); sh.close(); shape(c, sh, '#2FA25E', LW)
    hl = skia.Path(); hl.moveTo(x - 82, y - 138); hl.quadTo(x - 50, y - 172, x - 4, y - 174); c.drawPath(hl, ink(7, '#8FE0AE'))
    oval(c, x - 104, y - 122, x + 104, y - 100, '#FFF3B8', LW * .7)
    for i in range(6):
        a = math.radians(60 + i * 12); c.drawLine(x + 70 * math.cos(a), y - 96, x + 150 * math.cos(a), y - 96 + 84 * math.sin(a), ink(2.4, '#FFF6D0', 110))


def old_phone(c, x, y):
    oval(c, x - 44, y - 16, x + 44, y + 6, '#1E1E26', LW * .8); line(c, x, y - 8, x, y - 110, 16, INK); line(c, x, y - 8, x, y - 110, 8, '#2C2C38')
    circ(c, x + 4, y - 122, 20, '#2C2C38', LW * .8); circ(c, x + 12, y - 122, 9, '#14141A', LW * .5)
    line(c, x - 6, y - 76, x - 38, y - 86, LW * .8); rect(c, x - 62, y - 128, x - 36, y - 50, '#2C2C38', LW * .8, r=10)


def monitor(c, x, y, glow='#7FD0FF'):
    rect(c, x - 20, y - 70, x + 20, y, '#3A3A46', LW * .8); rect(c, x - 70, y - 10, x + 70, y + 4, '#3A3A46', LW * .8)
    rect(c, x - 170, y - 260, x + 170, y - 60, '#2A2A34', LW, r=10); rect(c, x - 150, y - 244, x + 150, y - 78, glow, LW * .6, r=4)
    for i in range(5): c.drawRect(skia.Rect(x - 130, y - 220 + i * 28, x - 130 + (180 - i * 23) % 240 + 40, y - 208 + i * 28), fp('#FFFFFF', 150))


def plant(c, x, y, s=1.0):
    poly(c, [(x - 46 * s, y - 90 * s), (x + 46 * s, y - 90 * s), (x + 34 * s, y), (x - 34 * s, y)], '#B5653A', LW)
    for a_ in (-70, -35, 0, 30, 60):
        fr = skia.Path(); fr.moveTo(x, y - 90 * s); fr.quadTo(x + a_ * 1.2 * s, y - 250 * s, x + a_ * 2.6 * s, y - (280 - abs(a_)) * s)
        c.drawPath(fr, ink(24 * s, INK)); c.drawPath(fr, ink(13 * s, '#3E9A56'))


def rug(c, x0, y0, x1, y1, v='#7E2A30'):
    oval(c, x0, y0, x1, y1, v, LW * .8); c.drawOval(skia.Rect(x0 + 40, y0 + 14, x1 - 40, y1 - 14), ink(6, '#C39A45'))


def street_lamp(c, x, y_base, y_top):
    line(c, x, y_base, x, y_top, 22, INK); line(c, x, y_base, x, y_top, 11, '#2B2D3C'); rect(c, x - 22, y_base - 26, x + 22, y_base + 4, '#2B2D3C', LW * .8)
    poly(c, [(x - 40, y_top + 4), (x + 40, y_top + 4), (x + 26, y_top - 72), (x - 26, y_top - 72)], '#FFF0B4', LW)
    poly(c, [(x - 48, y_top - 72), (x + 48, y_top - 72), (x, y_top - 112)], '#2B2D3C', LW); line(c, x - 40, y_top + 4, x + 40, y_top + 4, LW)


# ---------------------------------------------------------------- sets
WALLS = dict(green=('#2F5449', '#2A4C42'), blue=('#2E3E66', '#283759'), plum=('#4A2F52', '#412948'), teal=('#22545A', '#1E4A50'),
             sand=('#C9A97A', '#B9986A'), grey=('#4A4E5A', '#41454F'), cream=('#E8DCC0', '#DACDAE'), brick=('#8A4A3A', '#7A3F31'))


def set_office(c, o):
    time = o.get('time', 'night'); wall, stripe = WALLS.get(o.get('wall', 'green'), WALLS['green'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 820), fp(wall))
    for i in range(-14, 48): c.drawLine(i * 62, -600, i * 62, 650, ink(10, stripe))
    c.drawRect(skia.Rect(-900, 650, W + 900, 820), fp('#4E3020'))
    for i in range(-5, 16): rect(c, i * 190 + 24, 676, i * 190 + 170, 796, '#462A1B', LW * .6)
    line(c, -900, 650, W + 900, 650, LW); c.drawRect(skia.Rect(-900, 820, W + 900, H + 600), fp('#6A4429'))
    for i in range(1, 9): c.drawLine(-900, 820 + i * i * 6.5, W + 900, 820 + i * i * 6.5, ink(3, '#553520'))
    line(c, -900, 820, W + 900, 820, LW)
    win = window(c, 150, 96, 800, 640, time, seed=o.get('seed', 5))
    frame_pic(c, 990, 190); wall_clock(c, 1330, 250); calendar(c, 1500, 170, *(o.get('calendar', 'MAY 12').split(' ', 1) + ['12'])[:2])
    rect(c, 1430, 560, 1610, 800, '#7A2228', LW, r=26)
    c.drawOval(skia.Rect(1160, 1030, 1900, 1090), fp((0, 0, 0), 70, blur=14)); rect(c, 1230, 800, 1850, 1062, '#6E4426', LW)
    for (dx0, dx1) in ((1262, 1520), (1560, 1818)):
        rect(c, dx0, 836, dx1, 930, '#7C4E2C', LW * .7); circ(c, (dx0 + dx1) / 2, 883, 9, '#D0A548', LW * .6)
        rect(c, dx0, 956, dx1, 1040, '#7C4E2C', LW * .7); circ(c, (dx0 + dx1) / 2, 998, 9, '#D0A548', LW * .6)
    rect(c, 1196, 770, 1884, 802, '#8E5C36', LW); c.drawRect(skia.Rect(1250, 773, 1830, 782), fp('#2F6B45'))
    banker_lamp(c, 1740, 770)
    if o.get('era', 'modern') == 'old': old_phone(c, 1320, 770)
    elif o.get('era') == 'clean':
        rect(c, 1430, 700, 1500, 770, '#F4EFE2', LW * .8, r=10); c.drawArc(skia.Rect(1490, 712, 1530, 752), -90, 180, False, ink(LW * .8))
        plant(c, 1600, 770, .55)
    else: monitor(c, 1440, 770)
    for k in range(3): rect(c, 1260 + k * 5, 752 - k * 6, 1380 + k * 5, 764 - k * 6, '#F7F3E8', LW * .6)
    plant(c, 60, 1000, .9); rug(c, 560, 930, 1360, 1070)
    spill = skia.Path.Polygon([(190, 700), (760, 700), (1040, 1090), (330, 1090)], True)
    return dict(floor=1024, ambient=AMBIENT[time],
                lights=[('pool', 1740, 720, 600, .95), ('pool', 1000, 560, 430, .92), ('oval', 1000, 1000, 380, 110, .7), ('path', win, .82, 10), ('path', spill, .36, 34)],
                bulbs=[(1740, 690, 430, '#FFD98A', 70), (1740, 664, 120, '#FFF3C8', 150)], spots=[(520, 1024), (1000, 1024), (1300, 1024)])


def set_home(c, o):
    time = o.get('time', 'night'); wall, stripe = WALLS.get(o.get('wall', 'plum'), WALLS['plum'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 840), fp(wall))
    for i in range(-14, 48):
        for j in range(-6, 14): c.drawCircle(i * 70 + (j % 2) * 35, j * 70, 7, fp(stripe))
    c.drawRect(skia.Rect(-900, 760, W + 900, 840), fp(shade(wall, .7))); line(c, -900, 760, W + 900, 760, LW)
    c.drawRect(skia.Rect(-900, 840, W + 900, H + 600), fp('#8A5A36'))
    for i in range(-10, 40): c.drawLine(i * 120, 840, i * 120 - 260, H + 300, ink(3, '#764C2C'))
    line(c, -900, 840, W + 900, 840, LW)
    win = window(c, 1180, 130, 1700, 600, time, frame='#E8E0D0', seed=o.get('seed', 8), curtains='#3F7A8C')
    # bookshelf
    rect(c, 120, 200, 520, 820, '#6A4428', LW)
    r = random.Random(3)
    for k in range(4):
        y = 230 + k * 150; rect(c, 140, y + 128, 500, y + 142, '#5A3824', LW * .6); x = 152
        while x < 480:
            w = r.uniform(22, 40); h = r.uniform(80, 120); rect(c, x, y + 128 - h, x + w, y + 128, r.choice(['#C8242C', '#2F6B9A', '#D0A548', '#3E9A56', '#E8E0D0', '#7A4A8A']), LW * .5); x += w + 4
    # 27. 11. 2026 (user: perspective): the rug lies on the floor and runs UNDER the sofa; the sofa is 1.35x bigger so a seated
    # character's head, hips and feet match it (before, a sitter towered over a doll-size sofa and the rug was drawn over its feet)
    rug(c, 430, 950, 1490, 1130, '#3F6E8C')
    c.save(); c.translate(960, 1045); c.scale(SOFA_K, SOFA_K); c.translate(-960, -1045)
    c.drawOval(skia.Rect(620, 1020, 1300, 1080), fp((0, 0, 0), 70, blur=14))
    rect(c, 640, 760, 1280, 900, '#C2563A', LW / SOFA_K, r=30); rect(c, 610, 840, 700, 1040, '#C2563A', LW / SOFA_K, r=26); rect(c, 1220, 840, 1310, 1040, '#C2563A', LW / SOFA_K, r=26)
    rect(c, 690, 880, 1230, 1000, '#D8694A', LW / SOFA_K, r=20); line(c, 960, 885, 960, 995, LW * .7 / SOFA_K)
    for fx_ in (640, 1280): rect(c, fx_ - 12, 1040, fx_ + 12, 1052, '#5A3824', LW * .6 / SOFA_K, r=3)  # little feet on the rug
    c.restore()
    # floor lamp
    line(c, 1500, 1040, 1500, 640, 14, INK); line(c, 1500, 1040, 1500, 640, 7, '#D0A548'); oval(c, 1440, 1030, 1560, 1052, '#2B2D3C', LW * .7)
    poly(c, [(1430, 640), (1570, 640), (1540, 540), (1460, 540)], '#FFF0C8', LW)
    plant(c, 1800, 1010, 1.0)
    return dict(floor=1030, ambient=AMBIENT[time],
                lights=[('pool', 1500, 640, 640, .95), ('pool', 960, 640, 520, .8), ('path', win, .8, 10), ('oval', 960, 1030, 520, 120, .6)],
                bulbs=[(1500, 600, 360, '#FFD98A', 80)], spots=[(800, 1030), (1120, 1030), (1450, 1030)])


def set_street(c, o):
    time = o.get('time', 'night'); sky(c, time, 760)
    if time == 'night': stars(c); moon(c, 1500, 150, 36); cloud(c, 700, 220, 1.0)
    elif time == 'day': sun(c, 1560, 160); cloud(c, 500, 210, 1.2, '#FFFFFF', 235); cloud(c, 1200, 300, .9, '#FFFFFF', 220)
    else: cloud(c, 700, 260, 1.1, '#E58A7A')
    blur_begin(c, 2.0); far_city(c, 660, time, 8); c.restore()
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    for (x, w, h, sd) in ((-90, 300, 500, 21), (210, 240, 410, 22), (1660, 250, 400, 24), (1900, 260, 470, 25)):
        block(c, x, w, h, 760, sd, time, lit=.34)
    shop = o.get('shop', 'CAFE'); awn = o.get('awning', '#C8242C')
    rect(c, 1090, 470, 1660, 760, '#4A3550' if time != 'day' else '#B9876A', LW)
    rect(c, 1140, 560, 1380, 720, '#F6DE96' if time != 'day' else '#BFE3F2', LW); line(c, 1260, 560, 1260, 720, LW * .7)
    rect(c, 1440, 540, 1580, 760, '#6A4428', LW); circ(c, 1558, 660, 7, '#D0A548', LW * .5)
    aw = poly(c, [(1070, 470), (1680, 470), (1710, 540), (1040, 540)], awn, LW)
    c.save(); c.clipPath(aw, doAntiAlias=True)
    for i in range(0, 14, 2): c.drawPath(skia.Path.Polygon([(1070 + i * 46, 470), (1116 + i * 46, 470), (1092 + i * 48, 540), (1044 + i * 48, 540)], True), fp('#F4EFE2'))
    c.restore(); c.drawPath(aw, ink(LW)); label(c, shop, 1375, 452, fit_size(shop, 60, 520), '#F6DE96', align='center', stroke=8, skew=-0.1)
    pav, road = ('#444B70', '#30365A') if time != 'day' else ('#B8B2A8', '#8C8A90')
    c.drawRect(skia.Rect(-900, 760, W + 900, 840), fp(pav)); line(c, -900, 760, W + 900, 760, LW); line(c, -900, 840, W + 900, 840, LW)
    c.drawRect(skia.Rect(-900, 840, W + 900, H + 600), fp(road)); r = random.Random(4)
    for row in range(7):
        yy = 856 + row * 36 + row * row * 1.5; wd = 84 + row * 8
        for kx in range(-6, 32):
            xx = kx * (wd + 10) + (row % 2) * wd / 2 - 100
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(xx, yy, xx + wd, yy + 24 + row * 2), 10, 10), fp(shade(road, 1.12) if r.random() < .7 else shade(road, 1.25)))
    street_lamp(c, 560, 842, 330); cone = cone_path(560, 300, 80, 760, 780, lean=110)
    return dict(floor=1000, ambient=dict(night='#5A69B6', dusk=AMBIENT['dusk'], day=AMBIENT['day'])[time],
                lights=[('path', cone, .92, 24), ('oval', 690, 1000, 520, 120, .85), ('pool', 1260, 640, 380, .9), ('pool', 960, 560, 420, .5)],
                bulbs=[(560, 290, 130, '#FFF0B4', 170), (1260, 640, 360, '#FFD98A', 44)], cone=cone, spots=[(400, 1000), (860, 1000), (1300, 1000)])


def set_skyline(c, o):
    time = o.get('time', 'night'); sky(c, time, 900)
    if time == 'night': stars(c); moon(c, 1570, 190)
    elif time == 'day': sun(c, 1560, 180, 70)
    for (x, y, s_) in ((380, 250, 1.5), (1250, 360, 1.1), (1760, 470, .9)):
        cloud(c, x, y, s_, dict(night='#2C3B80', dusk='#E58A7A', day='#FFFFFF')[time], 230)
    blur_begin(c, 2.2); far_city(c, 800, time, o.get('seed', 3)); c.restore()
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    if time != 'day': c.drawRect(skia.Rect(-900, 420, W + 900, 870), fp('#FFB070' if time == 'night' else '#FFC0A0', 34, blur=80))  # 27. 11.: city glow
    BL = ((-60, 250, 300, 1), (190, 210, 380, 2), (400, 250, 250, 3), (650, 170, 460, 9), (840, 230, 560, 6), (1090, 190, 420, 7),
          (1330, 190, 260, 8), (1500, 240, 330, 4), (1740, 230, 400, 5))
    for (x, w, h, sd) in BL:
        block(c, x, w, h, 866, sd, time, lit=.55 if time != 'day' else .4)
    for (x, w, h, sd) in BL[3:5] + BL[5:6]:  # 27. 11.: rooftop antennas on the tall towers, a red blink light at night
        ax_ = x + w / 2; top_ = 866 - h - 40; c.drawLine(ax_, top_, ax_, top_ - 110, ink(6, INK))
        if time != 'day': c.drawCircle(ax_, top_ - 112, 7, fp('#FF4A4A')); c.drawCircle(ax_, top_ - 112, 24, fp('#FF4A4A', 60, blur=8))
    water = dict(night=('#16215A', '#0A1034'), dusk=('#6A4A7A', '#3A2A55'), day=('#7FB8DA', '#4F8FB8'))[time]
    c.drawRect(skia.Rect(-900, 866, W + 900, H + 500), sp(linear(0, 866, 0, 1080, [hx(water[0]), hx(water[1])]))); c.drawLine(-900, 866, W + 900, 866, ink(LW))
    for i in range(30):
        yy = 884 + i * 7.5 + (i % 3) * 2; xx = (i * 211) % (W + 500) - 250
        c.drawLine(xx, yy, xx + 50 + (i % 4) * 26, yy, ink(3.5, '#F2D88C' if time != 'day' else '#FFFFFF', 120 - i * 2))
    if time != 'day':  # 27. 11.: broken reflections of the lit towers in the water
        rr = random.Random(7)
        for (x, w, h, sd) in BL:
            for j in range(9):
                yy = 878 + j * 21 + rr.uniform(-4, 4); half = w * (.32 - j * .025) * rr.uniform(.6, 1.0); cx_ = x + w / 2 + rr.uniform(-12, 12)
                c.drawLine(cx_ - half, yy, cx_ + half, yy, ink(5, '#F2D88C', max(20, 110 - j * 11)))
    return dict(floor=1000, ambient=AMBIENT[time] if time != 'night' else '#6A78C0',
                lights=[('pool', 960, 600, 900, .55)], bulbs=[], spots=[(960, 1000)])


def set_board(c, o):
    time = o.get('time', 'day'); wall, stripe = WALLS.get(o.get('wall', 'cream'), WALLS['cream'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 900), fp(wall))
    for i in range(-14, 48): c.drawLine(i * 62, -600, i * 62, 900, ink(8, stripe))
    c.drawRect(skia.Rect(-900, 900, W + 900, H + 600), fp('#7A5236')); line(c, -900, 900, W + 900, 900, LW)
    kind = o.get('board', 'chalk'); bc = '#2F5A46' if kind == 'chalk' else '#F8F8F2'
    rect(c, 240, 110, 1680, 800, '#8E5C36', LW, r=8); rect(c, 270, 140, 1650, 770, bc, LW * .7)
    if kind == 'chalk':
        r = random.Random(2)
        for _ in range(40): c.drawCircle(r.uniform(290, 1630), r.uniform(160, 750), r.uniform(20, 70), fp('#FFFFFF', 6))
    rect(c, 300, 800, 1620, 824, '#A87A50', LW * .7)
    return dict(floor=1060, ambient=AMBIENT[time], lights=[('pool', 960, 460, 1100, .9)], bulbs=[], board=(270, 140, 1650, 770),
                chalk=(kind == 'chalk'), spots=[(160, 1060), (1780, 1060)])


def set_table(c, o):
    paper = o.get('paper', '#F6EED4'); felt = o.get('felt', '#2F6B45')
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(radial(960, 520, 1300, [hx(paper), hx(shade(paper, .94)), hx(shade(paper, .84))], [0, .6, 1])))
    for (sx, sy, r, a) in SPECK: c.drawCircle(sx, sy, r, fp('#9A8F6E', a))
    for (ya, yb) in ((-700, 64), (1016, H + 700)): c.drawRect(skia.Rect(-900, ya, W + 900, yb), fp(felt))
    for yy in (64, 1016): line(c, -900, yy, W + 900, yy, LW)
    return dict(floor=None, ambient=None, lights=[], bulbs=[])


def set_void(c, o):
    v = o.get('color', '#F3E6C8'); c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(radial(960, 520, 1400, [hx(shade(v, 1.08)), hx(v), hx(shade(v, .8))], [0, .55, 1])))
    for (sx, sy, r, a) in SPECK[::2]: c.drawCircle(sx, sy, r, fp(shade(v, .7), a * .6))
    if o.get('floor', True):
        c.drawRect(skia.Rect(-900, 1010, W + 900, H + 700), fp(shade(v, .82))); line(c, -900, 1010, W + 900, 1010, LW)
    return dict(floor=1010, ambient=None, lights=[], bulbs=[], spots=[(560, 1010), (960, 1010), (1360, 1010)])


def set_black(c, o):
    c.drawRect(skia.Rect(-W, -H, 2 * W, 2 * H), fp(o.get('color', '#000000'))); return dict(floor=None, ambient=None, lights=[], bulbs=[])


def set_map(c, o):
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), fp('#0E1840'))
    for i in range(-8, 30): c.drawLine(i * 120, -700, i * 120, H + 700, ink(2, '#1A2658')); c.drawLine(-900, i * 120, W + 900, i * 120, ink(2, '#1A2658'))
    r = random.Random(o.get('seed', 1))

    def blob(cx, cy, rx, ry, n=14, jag=.22):
        p = skia.Path(); pts = []
        for i in range(n):
            a = i * 2 * math.pi / n; k = 1 + r.uniform(-jag, jag); pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
        p.moveTo((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]; p.quadTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        p.close(); return p
    for (cx, cy, rx, ry) in ((380, 640, 620, 520), (1560, 560, 560, 480), (1000, 120, 300, 140)):
        land = blob(cx, cy, rx, ry); c.drawPath(land, fp('#2A3A80')); c.drawPath(land, ink(LW))
        c.save(); c.clipPath(land, doAntiAlias=True)
        for i in range(-6, 26): c.drawLine(i * 120, -700, i * 120, H + 700, ink(2, '#34468E'))
        c.restore()
    for _ in range(4):
        x, y = r.uniform(700, 1250), r.uniform(700, 1000); isl = blob(x, y, r.uniform(30, 70), r.uniform(20, 45), 8); shape(c, isl, '#2A3A80', LW * .7)
    for k in range(18):  # waves
        x, y = r.uniform(820, 1150), r.uniform(250, 1000); w = skia.Path(); w.moveTo(x, y); w.quadTo(x + 14, y - 10, x + 28, y); w.quadTo(x + 42, y + 10, x + 56, y); c.drawPath(w, ink(3, '#2C3C86'))
    return dict(floor=None, ambient=None, lights=[], bulbs=[])


SETS = dict(office=set_office, home=set_home, street=set_street, skyline=set_skyline, board=set_board, table=set_table,
            void=set_void, black=set_black, map=set_map)


# ---------------------------------------------------------------- Mental Tips sets (bedroom, kitchen, park)
WARM = dict(peach=('#E9A07E', '#DE9272'), rose=('#D98C86', '#CC7E78'), sage=('#A9BC98', '#9DB08B'), cream=('#EBDCC0', '#DFCDAE'),
            lavender=('#A99BC4', '#9C8DB8'), blue=('#7E96B8', '#7189AC'))
# 27. 11. 2026: x ranges where a set already has something to sit on; a sitter outside them gets a chair drawn under her
SEAT_SPANS = dict(home=[(600, 1320)], bedroom=[(1060, 1760)], park=[(1180, 1640)], cafe=[(290, 370), (700, 780)], balcony=[(1130, 1270)],
                  forest=[(1120, 1540)])
SOFA_K = 1.35  # home sofa scale (seat cushion top 1045 - 165 * K)
SEATS = dict(bedroom=905, home=870, park=882, kitchen=930)


def table_lamp(c, x, y, shade_col='#F6E7C4'):
    oval(c, x - 34, y - 14, x + 34, y + 4, '#B98A5A', LW * .8); line(c, x, y - 6, x, y - 110, 12, INK); line(c, x, y - 6, x, y - 110, 6, '#C9A04A')
    poly(c, [(x - 72, y - 100), (x + 72, y - 100), (x + 44, y - 200), (x - 44, y - 200)], shade_col, LW)


def desk_clock(c, x, y):
    rect(c, x - 40, y - 76, x + 40, y, '#8A5A36', LW * .8, r=14); circ(c, x, y - 40, 28, '#F7F3E8', LW * .6)
    line(c, x, y - 40, x, y - 58, LW * .5); line(c, x, y - 40, x + 12, y - 34, LW * .5)


def shelf(c, x0, x1, y, wood='#8A5A36'):
    rect(c, x0, y, x1, y + 22, wood, LW * .8)
    for bx in (x0 + 40, x1 - 40): poly(c, [(bx - 8, y + 22), (bx + 8, y + 22), (bx + 8, y + 70), (bx - 30, y + 22)], shade(wood, .85), LW * .6)


def small_plant(c, x, y, s=1.0, pot='#C8775A', leaf='#6E9A5A'):
    for a_ in (-50, -20, 10, 40):
        lf = skia.Path(); lf.moveTo(x, y - 40 * s); lf.quadTo(x + a_ * 1.4 * s, y - 120 * s, x + a_ * 1.9 * s, y - (110 - abs(a_) * .6) * s)
        c.drawPath(lf, ink(22 * s, INK)); c.drawPath(lf, ink(13 * s, leaf))
    poly(c, [(x - 34 * s, y - 50 * s), (x + 34 * s, y - 50 * s), (x + 26 * s, y), (x - 26 * s, y)], pot, LW * .8)


def trailing_plant(c, x, y, s=1.0, leaf='#6E9A5A'):
    r = random.Random(int(x))
    for k in range(5):
        vx = x - 50 * s + k * 25 * s; L = r.uniform(120, 260) * s; v = skia.Path(); v.moveTo(vx, y); v.quadTo(vx + r.uniform(-30, 30), y + L / 2, vx + r.uniform(-20, 20), y + L)
        c.drawPath(v, ink(5, '#4E6E40'))
        for j in range(5): oval(c, vx - 12 + r.uniform(-8, 8), y + j * L / 5 + 10, vx + 12 + r.uniform(-8, 8), y + j * L / 5 + 34, leaf, LW * .45)
    small_plant(c, x, y, s * .8)


def fairy_lights(c, x0, x1, y, n=9, sag=60):
    w = skia.Path(); w.moveTo(x0, y); w.quadTo((x0 + x1) / 2, y + sag * 2, x1, y); c.drawPath(w, ink(4, '#3A3226'))
    bulbs = []
    for i in range(n):
        u = (i + .5) / n; bx = lerp(x0, x1, u); by = (1 - u) ** 2 * y + 2 * u * (1 - u) * (y + sag * 2) + u * u * y + 16
        c.drawLine(bx, by - 16, bx, by - 4, ink(3, '#3A3226')); circ(c, bx, by + 6, 11, '#FFE6A0', LW * .5); bulbs.append((bx, by + 6))
    return bulbs


def set_bedroom(c, o):
    """Cozy bedroom: peach wall, window (rain-ready), bed with headboard + pillows + duvet, nightstand with lamp and clock,
    shelf with plants, fairy lights. Keys: time, wall (peach rose sage cream lavender blue), bed (duvet colour), lamp (false = off)."""
    time = o.get('time', 'night'); wall, stripe = WARM.get(o.get('wall', 'peach'), WARM['peach'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 840), fp(wall))
    for i in range(-14, 48): c.drawLine(i * 96, -600, i * 96, 840, ink(3, stripe))
    c.drawRect(skia.Rect(-900, 800, W + 900, 840), fp('#EFE3CF')); line(c, -900, 800, W + 900, 800, LW * .7)
    c.drawRect(skia.Rect(-900, 840, W + 900, H + 600), fp('#A0704A'))
    for i in range(-10, 40): c.drawLine(i * 130, 840, i * 130 - 220, H + 300, ink(3, '#8C603E'))
    line(c, -900, 840, W + 900, 840, LW)
    win = window(c, 170, 150, 640, 620, time, frame='#5A3A26', seed=o.get('seed', 11), curtains=o.get('curtains', '#D2735A'))
    small_plant(c, 300, 668, .9); small_plant(c, 520, 668, .7, pot='#E3C9A0')
    shelf(c, 1180, 1520, 300); small_plant(c, 1260, 300, .8); small_plant(c, 1420, 300, .6, pot='#E8D6B0')
    frame_pic(c, 1660, 150, 150, 180)
    bulbs = fairy_lights(c, 1450, 1900, 380)
    duvet = o.get('bed', '#C8664A')
    rect(c, 1010, 520, 1780, 860, '#7A4A2C', LW, r=40); rect(c, 1040, 550, 1750, 860, '#8E5A36', LW * .6, r=30)
    rect(c, 1060, 730, 1380, 830, '#F4E6D6', LW, r=34); rect(c, 1410, 730, 1730, 830, '#F4E6D6', LW, r=34)
    rect(c, 1080, 700, 1340, 800, shade(duvet, 1.15), LW, r=30)
    c.drawOval(skia.Rect(990, 1010, 1810, 1060), fp((0, 0, 0), 60, blur=12))
    d = skia.Path(); d.moveTo(1000, 830); d.cubicTo(1200, 805, 1600, 805, 1800, 830); d.lineTo(1812, 1000); d.cubicTo(1600, 1018, 1200, 1018, 988, 1000); d.close()
    shape(c, d, duvet, LW)
    for k in range(4): fold = skia.Path(); fold.moveTo(1080 + k * 190, 840); fold.quadTo(1110 + k * 190, 920, 1090 + k * 190, 990); c.drawPath(fold, ink(4, shade(duvet, .78)))
    rect(c, 990, 990, 1810, 1030, '#7A4A2C', LW, r=10)
    rect(c, 790, 820, 960, 1010, '#9A6A44', LW, r=8); rect(c, 808, 850, 942, 920, '#A8784E', LW * .6); circ(c, 875, 885, 7, '#D0A548', LW * .5)
    rect(c, 770, 800, 980, 826, '#8A5A36', LW * .8); table_lamp(c, 840, 800); desk_clock(c, 930, 800)
    small_plant(c, 80, 1040, 1.4, pot='#B5653A'); rug(c, 380, 1000, 1000, 1120, '#C9A27A')
    lamp_on = o.get('lamp', True)
    lights = [('pool', 1400, 700, 520, .7), ('path', win, .8, 10), ('oval', 900, 1030, 560, 120, .6)]
    if lamp_on: lights = [('pool', 840, 650, 620, .96)] + lights
    lb = [(840, 660, 340, '#FFD98A', 90), (840, 640, 110, '#FFF3C8', 150)] if lamp_on else []
    return dict(floor=1030, ambient=AMBIENT[time], windows=[(170, 150, 640, 620)],
                lights=lights,
                bulbs=lb + [(x, y, 46, '#FFD98A', 120) for (x, y) in bulbs],
                spots=[(560, 1030), (900, 1030), (1300, 1030)], seat=905)


def kettle(c, x, y, v='#E8E2D6'):
    oval(c, x - 90, y - 20, x + 90, y + 4, '#3A3A46', LW * .6)
    b = skia.Path(); b.moveTo(x - 80, y - 8); b.cubicTo(x - 96, y - 120, x - 50, y - 150, x, y - 150); b.cubicTo(x + 50, y - 150, x + 96, y - 120, x + 80, y - 8); b.close(); shape(c, b, v, LW)
    sp_ = skia.Path(); sp_.moveTo(x - 76, y - 70); sp_.lineTo(x - 140, y - 120); sp_.lineTo(x - 128, y - 132); sp_.lineTo(x - 66, y - 100); sp_.close(); shape(c, sp_, v, LW * .8)
    h = skia.Path(); h.moveTo(x - 50, y - 140); h.cubicTo(x - 40, y - 210, x + 40, y - 210, x + 50, y - 140); c.drawPath(h, ink(LW * 2.4)); c.drawPath(h, ink(LW * 1.1, '#2B2D3C'))
    circ(c, x, y - 152, 12, '#2B2D3C', LW * .6)
    return (x - 136, y - 136)


def jar(c, x, y, h=90, lid='#C8775A', fill='#E8C070'):
    rect(c, x - 30, y - h, x + 30, y, '#EAF2F4', LW * .7, r=10); c.drawRect(skia.Rect(x - 24, y - h * .6, x + 24, y - 6), fp(fill, 200)); rect(c, x - 34, y - h - 18, x + 34, y - h + 2, lid, LW * .7, r=6)


def set_kitchen(c, o):
    """Kitchen: cream wall, sage tiles, upper cabinets, window over the sink, stove with a kettle (steam is animated),
    jar shelf, hanging plant, checker floor. Keys: time, wall, cabinets (colour), kettle (true/false)."""
    time = o.get('time', 'dusk'); wall, stripe = WARM.get(o.get('wall', 'cream'), WARM['cream'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 1060), fp(wall))
    c.drawRect(skia.Rect(-900, 560, W + 900, 800), fp('#B9CCB0'))
    for i in range(-20, 60): c.drawLine(i * 64, 560, i * 64, 800, ink(3, '#9DB496'))
    for j in range(4): c.drawLine(-900, 560 + j * 64, W + 900, 560 + j * 64, ink(3, '#9DB496'))
    cab = o.get('cabinets', '#C8775A')
    win = window(c, 720, 150, 1120, 500, time, frame='#F2ECE0', seed=o.get('seed', 6), curtains=None)
    for (x0, x1) in ((90, 340), (360, 610), (1260, 1510)):
        rect(c, x0, 110, x1, 420, cab, LW, r=8); rect(c, x0 + 22, 132, x1 - 22, 398, shade(cab, 1.08), LW * .5, r=6); line(c, x1 - 40, 240, x1 - 40, 290, 8, '#3A3226')
    shelf(c, 1560, 1880, 330); jar(c, 1620, 330); jar(c, 1710, 330, 70, '#6E9A5A', '#D9A0A8'); jar(c, 1800, 330, 100, '#3F6E8C', '#C8A47A')
    trailing_plant(c, 1720, 110, .9)
    c.drawOval(skia.Rect(-100, 1030, W + 100, 1090), fp((0, 0, 0), 50, blur=14))
    rect(c, -60, 800, W + 60, 1050, cab, LW)
    for i in range(8):
        x0 = 20 + i * 240
        if 1130 <= x0 <= 1370: continue
        rect(c, x0, 850, x0 + 210, 1020, shade(cab, 1.06), LW * .6, r=6); line(c, x0 + 90, 880, x0 + 120, 880, 8, '#3A3226')
    rect(c, -60, 784, W + 60, 816, '#C9A27A', LW)
    rect(c, 760, 790, 1080, 812, '#A8B4BC', LW * .6, r=4); line(c, 920, 790, 920, 700, 12, INK); line(c, 920, 700, 970, 700, 12, INK); line(c, 920, 790, 920, 700, 6, '#C8D0D6'); line(c, 920, 700, 966, 700, 6, '#C8D0D6')
    rect(c, 1130, 820, 1370, 1030, '#2B2D3C', LW, r=8); rect(c, 1160, 860, 1340, 980, '#3A3D4E', LW * .6, r=6)
    for k in range(4): circ(c, 1170 + k * 60, 838, 9, '#C8C4B8', LW * .4)
    steam = [kettle(c, 1250, 790)] if o.get('kettle', True) else []
    small_plant(c, 480, 784, .7); jar(c, 600, 784, 80)
    c.drawRect(skia.Rect(-900, 1050, W + 900, H + 600), fp('#E8DCC4'))
    for i in range(-10, 30):
        for j in range(4):
            if (i + j) % 2 == 0: c.drawRect(skia.Rect(i * 110, 1050 + j * 40 + j * j * 4, i * 110 + 110, 1090 + j * 44 + j * j * 4), fp('#BFA889'))
    line(c, -900, 1050, W + 900, 1050, LW)
    return dict(floor=1066, ambient=AMBIENT[time], windows=[(720, 150, 1120, 500)], steam=steam,
                lights=[('path', win, .85, 12), ('pool', 920, 500, 760, .8), ('pool', 1250, 700, 420, .7), ('oval', 960, 1066, 620, 110, .6)],
                bulbs=[(920, 330, 420, '#FFE3B0', 40)], spots=[(500, 1066), (960, 1066), (1500, 1066)], seat=930)


def tree(c, x, y, s=1.0, leaf='#6E9A5A', time='day', seed=1):
    r = random.Random(seed)
    tr = skia.Path(); tr.moveTo(x - 26 * s, y); tr.lineTo(x - 16 * s, y - 260 * s); tr.lineTo(x + 16 * s, y - 260 * s); tr.lineTo(x + 26 * s, y); tr.close(); shape(c, tr, '#7A5236', LW)
    cp = skia.Path()
    for (dx, dy, rr) in ((-90, -300, 110), (0, -380, 130), (90, -300, 110), (-40, -240, 100), (50, -240, 100)):
        cp.addCircle(x + dx * s, y + dy * s, rr * s * r.uniform(.9, 1.08))
    cp = skia.Op(cp, skia.Path(), skia.PathOp.kUnion_PathOp); shape(c, cp, leaf, LW)
    c.save(); c.clipPath(cp, doAntiAlias=True); hl = skia.Path(cp); hl.offset(18 * s, 22 * s)
    c.drawPath(skia.Op(cp, hl, skia.PathOp.kDifference_PathOp), fp(shade(leaf, 1.18))); c.restore(); c.drawPath(cp, ink(LW))


BENCH_K = 1.22  # 27. 11. 2026: the bench was small next to a seated character (same perspective fix as the home sofa)


def bench(c, x0, x1, seat_y, wood='#A8784E', k=None):
    k = BENCH_K if k is None else k; px, py = (x0 + x1) / 2, seat_y + 120
    c.save(); c.translate(px, py); c.scale(k, k); c.translate(-px, -py); _bench(c, x0, x1, seat_y, wood); c.restore()


def _bench(c, x0, x1, seat_y, wood='#A8784E'):
    for bx in (x0 + 40, x1 - 40):
        line(c, bx, seat_y, bx, seat_y + 120, 16, INK); line(c, bx, seat_y, bx, seat_y + 120, 8, '#3A3A46')
        line(c, bx, seat_y, bx + 6, seat_y - 150, 16, INK); line(c, bx, seat_y, bx + 6, seat_y - 150, 8, '#3A3A46')
    for k in range(3): rect(c, x0, seat_y - 150 + k * 42, x1, seat_y - 124 + k * 42, wood, LW * .7, r=6)
    rect(c, x0 - 10, seat_y - 14, x1 + 10, seat_y + 12, wood, LW * .8, r=6)


def set_park(c, o):
    """Park: sky, far tree line, round trees, grass, path, bench (sit-able), lamp post, optional pond. Keys: time, pond, season (summer/autumn)."""
    time = o.get('time', 'day'); sky(c, time, 760); autumn = o.get('season') == 'autumn'
    if time == 'night': stars(c); moon(c, 1560, 160, 40)
    elif time == 'day': sun(c, 1600, 150, 56); cloud(c, 420, 190, 1.2, '#FFFFFF', 235); cloud(c, 1150, 260, .9, '#FFFFFF', 220)
    else: cloud(c, 600, 240, 1.1, '#E58A7A'); cloud(c, 1350, 200, .8, '#E9A07A')
    far = dict(night='#1E3A3A', dusk='#5A5A6A', day='#8DB48A')[time]
    blur_begin(c, 2.0); r = random.Random(9); x = -300
    while x < W + 300: c.drawCircle(x, 720, r.uniform(60, 110), fp(far)); x += r.uniform(60, 110)
    c.drawRect(skia.Rect(-900, 720, W + 900, 780), fp(far)); c.restore()
    MP_.far_end(c)  # 3. 12. (P5): everything above is the far plane
    grass = dict(night='#3E5A3A', dusk='#7A8A5A', day='#8EBE6A')[time]
    c.drawRect(skia.Rect(-900, 760, W + 900, H + 600), fp(grass)); line(c, -900, 760, W + 900, 760, LW)
    pth = skia.Path(); pth.moveTo(900, 760); pth.cubicTo(980, 860, 700, 960, 820, H + 100); pth.lineTo(1500, H + 100); pth.cubicTo(1200, 960, 1160, 860, 1020, 760); pth.close()
    shape(c, pth, '#E2CFA6' if time == 'day' else '#9C8C76', LW * .7)
    leaves = ['#D9823A', '#E0A23C', '#B5552E'] if autumn else ['#6E9A5A', '#5E8C4E', '#7EA864']
    tree(c, 260, 800, 1.15, leaves[0], time, 2); tree(c, 1720, 790, 1.0, leaves[1], time, 3); tree(c, 640, 770, .7, leaves[2], time, 4)
    ponds = []
    if o.get('pond'):
        oval(c, 40, 830, 720, 990, '#6FA6C8' if time == 'day' else '#3A4E7A', LW)
        for i in range(6): c.drawLine(140 + i * 90, 880 + (i % 3) * 30, 200 + i * 90, 880 + (i % 3) * 30, ink(4, '#FFFFFF', 140))
        ponds.append((40, 830, 720, 990))
    bench(c, 1180, 1640, 905)
    street_lamp(c, 1840, 960, 430)
    rr = random.Random(5)
    for _ in range(40):
        fx, fy = rr.uniform(-100, W + 100), rr.uniform(800, 1070)
        if 700 < fx < 1500 or (o.get('pond') and fx < 760 and fy < 1000): continue
        c.drawCircle(fx, fy, 7, fp(rr.choice(['#FFFFFF', '#F2C14E', '#E88AA0']))); c.drawCircle(fx, fy, 3, fp('#F2C14E'))
    cone = cone_path(1840, 400, 80, 700, 620, lean=-60)
    return dict(floor=1030, ambient=dict(night='#5A69B6', dusk=AMBIENT['dusk'], day=AMBIENT['day'])[time], outdoor=True, ponds=ponds,
                lights=[('path', cone, .9, 24), ('pool', 960, 600, 900, .55), ('oval', 1400, 1030, 520, 110, .6)],
                bulbs=[(1840, 390, 130, '#FFF0B4', 170)] if time != 'day' else [], spots=[(500, 1030), (960, 1030), (1400, 1030)], seat=905)


SETS.update(bedroom=set_bedroom, kitchen=set_kitchen, park=set_park)
