"""Props + icons in the ink style. draw_prop(c, name, x, y, s, t, **opts) draws centred at x,y.
A prop is about 300 px wide at s=1."""
import math, random
import skia
from .kit import *


def soft_shadow(c, x0, y0, x1, y1):
    """Cheap soft drop shadow (three stacked translucent round rects, no blur filter)."""
    for g, a in ((10, 22), (5, 26), (0, 30)):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x0 - g, y0 - g, x1 + g, y1 + g), 14 + g, 14 + g), fp((40, 28, 8), a))


def textlines(c, x0, y0, x1, n, gap=30, v='#8E8878', w=6):
    r = random.Random(int(x0 * 7 + y0))
    for i in range(n): c.drawLine(x0, y0 + i * gap, x1 - r.uniform(0, (x1 - x0) * .3), y0 + i * gap, ink(w, v))


def bills(c, x, y, rot=0, n=3):
    c.save(); c.translate(x, y); c.rotate(rot)
    for a_ in (-16, -4, 9)[:n]:
        c.save(); c.rotate(a_); rect(c, -130, -70, 130, 70, '#6FA36A', LW); rect(c, -108, -50, 108, 50, '#84B67E', LW * .5)
        circ(c, 0, 0, 26, '#6FA36A', LW * .5); label(c, "$", 0, 14, 40, '#2F5A2E', align='center', skew=0); c.restore()
    c.restore()


def sleeve(c, x0, y0, x1, y1, width, v, cuff='#F4EFE2', skin='#E6BE8E', fingers=True):
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0)); L = math.hypot(x1 - x0, y1 - y0); hr = width * .5
    c.save(); c.translate(x0, y0); c.rotate(ang); circ(c, L + hr * .55, 0, hr, skin, LW)
    if fingers:
        for k in (-.42, 0, .42): c.drawLine(L + hr * 1.2, k * hr, L + hr * 1.52, k * hr * 1.1, ink(LW * .8))
    rect(c, -200, -width / 2, L, width / 2, v, LW); rect(c, L - 34, -width / 2 - 5, L + 6, width / 2 + 5, cuff, LW); c.restore()


# ---------------------------------------------------------------- documents (table items, ~800x600)
def doc_newspaper(c, o, t, ring=0.0):
    soft_shadow(c, -392, -288, 412, 312); rect(c, -400, -300, 400, 300, '#F1EAD6', LW)
    title = o.get('title', 'THE DAILY NEWS'); head = o.get('text', 'BREAKING NEWS')
    label(c, title, 0, -222, fit_size(title, 84, 740, MARKER), INK, font=MARKER, align='center', skew=0)
    c.drawLine(-370, -196, 370, -196, ink(5)); c.drawLine(-370, -184, 370, -184, ink(2.5))
    hs = fit_size(head, 54, 720); label(c, head, 0, -118, hs, INK, align='center', skew=-0.08)
    rect(c, -360, -80, -60, 262, '#E3DAC2', LW * .6)
    poly(c, [(-340, 240), (-260, 60), (-200, 150), (-140, 20), (-80, 240)], '#B9AE90', LW * .5); circ(c, -120, -20, 24, '#D9C27A', LW * .5)
    textlines(c, -20, -62, 360, 11)
    if ring > 0:
        rg = skia.Path(); rg.addArc(skia.Rect(-hs * len(head) * .27 - 40, -176, hs * len(head) * .27 + 40, -92), -170, 356 * ease(ring)); c.drawPath(rg, ink(11, RED))


def doc_letter(c, o, t, ring=0.0):
    soft_shadow(c, -312, -348, 332, 372); rect(c, -320, -360, 320, 360, '#FBFAF2', LW)
    head = o.get('title', 'OFFICIAL LETTER'); blue = o.get('ink', '#2A44A8')
    circ(c, 0, -280, 40, blue, LW * .6); c.drawCircle(0, -280, 22, fp('#FBFAF2'))
    label(c, head, 0, -196, fit_size(head, 46, 560), blue, align='center', skew=0); c.drawLine(-270, -168, 270, -168, ink(3, blue))
    if o.get('text'): label(c, o['text'], -260, -110, fit_size(o['text'], 40, 520), INK, skew=-0.06)
    textlines(c, -260, -60, 270, 8, 38)
    sg = skia.Path(); sg.moveTo(60, 300); sg.cubicTo(100, 240, 130, 330, 170, 280); sg.cubicTo(200, 250, 220, 320, 270, 290); c.drawPath(sg, ink(5, '#1B2A6A'))


def doc_contract(c, o, t, ring=0.0):
    o = dict(o); o.setdefault('title', 'CONTRACT'); o['ink'] = INK; doc_letter(c, o, t, ring)
    c.drawLine(-260, 300, 0, 300, ink(3, INK)); label(c, "SIGN HERE", -250, 336, 30, '#8E8878', skew=0)


def doc_receipt(c, o, t, ring=0.0):
    soft_shadow(c, -182, -392, 202, 412)
    p = skia.Path(); p.moveTo(-190, -400); p.lineTo(190, -400)
    for i in range(12): p.lineTo(190 - (i + .5) * 31.6, 400 - (12 if i % 2 == 0 else 0))
    p.lineTo(-190, 400); p.close(); shape(c, p, '#FFFFFF', LW)
    label(c, o.get('title', 'RECEIPT'), 0, -320, 52, INK, font=MARKER, align='center', skew=0)
    rows = o.get('rows', [["ITEM", "$9.99"], ["ITEM", "$4.50"], ["ITEM", "$12.00"]])
    for i, (a, b) in enumerate(rows[:7]):
        label(c, str(a), -160, -230 + i * 62, 36, '#4A4650', skew=0); label(c, str(b), 160, -230 + i * 62, 36, '#4A4650', align='right', skew=0)
    c.drawLine(-160, 230, 160, 230, ink(3, INK, 160)); label(c, "TOTAL", -160, 300, 46, INK, skew=0)
    label(c, o.get('text', '$26.49'), 160, 300, 50, RED, align='right', skew=0)


def doc_photo(c, o, t, ring=0.0):
    soft_shadow(c, -262, -292, 282, 332); rect(c, -270, -300, 270, 320, '#FBFAF2', LW)
    rect(c, -230, -260, 230, 200, '#8FB5D0', LW * .6)
    poly(c, [(-230, 200), (-120, 20), (-40, 120), (60, -40), (230, 200)], '#5A7A5A', LW * .5); circ(c, 140, -170, 34, '#FFE27A', LW * .5)
    if o.get('text'): label(c, o['text'], 0, 280, fit_size(o['text'], 54, 480), INK, font=FONT_HAND, align='center', skew=0)


def doc_cash(c, o, t, ring=0.0):
    bills(c, -120, -60, 8); bills(c, 120, 80, -10)
    if o.get('text'): label(c, o['text'], 0, 300, fit_size(o['text'], 90, 700), LIME, align='center', stroke=14)


def doc_phone(c, o, t, ring=0.0):
    soft_shadow(c, -182, -352, 202, 372); rect(c, -190, -360, 190, 360, '#1E1E26', LW, r=40)
    rect(c, -166, -320, 166, 320, '#EAF2FA', LW * .5, r=18); rect(c, -40, -344, 40, -332, '#3A3A46', 0, r=6)
    msgs = o.get('messages') or [o.get('text', 'New message')]
    for i, m in enumerate(msgs[:4]):
        y = -270 + i * 140; mine = i % 2 == 1; x0, x1 = (-140, 110) if not mine else (-110, 140)
        rect(c, x0, y, x1, y + 110, '#FFFFFF' if not mine else '#7FD07A', LW * .5, r=22)
        lines = wrap(str(m), 34, x1 - x0 - 30)
        for j, ln in enumerate(lines[:2]): label(c, ln, x0 + 16, y + 44 + j * 40, 34, INK, skew=0)


DOCS = dict(newspaper=doc_newspaper, letter=doc_letter, contract=doc_contract, receipt=doc_receipt, photo=doc_photo, cash=doc_cash, phone=doc_phone)


# ---------------------------------------------------------------- icons (centred, ~300 px)
def ic_bulb(c, t, o):
    for k, a in ((260, 20), (190, 30)): c.drawCircle(0, -40, k, fp('#FFE9A0', a))
    circ(c, 0, -40, 120, '#FFE27A', LW); rect(c, -56, 70, 56, 150, '#A0A4B0', LW, r=10)
    for y in (96, 122): c.drawLine(-56, y, 56, y, ink(LW * .6))
    w = skia.Path(); w.moveTo(-36, 70); w.lineTo(-20, -30); w.lineTo(0, 10); w.lineTo(20, -30); w.lineTo(36, 70); c.drawPath(w, ink(LW * .7, '#B8862A'))


def ic_brain(c, t, o):
    p = skia.Path()
    for (x, y, r) in ((-80, -40, 80), (0, -80, 90), (80, -40, 80), (-60, 40, 80), (60, 40, 80), (0, 10, 80)): p.addCircle(x, y, r)
    p = skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp); shape(c, p, '#F4A0B8', LW)
    for s in ((-90, -60, -30, -10, -70, 40), (20, -110, 60, -40, 10, 20), (90, -20, 60, 30, 110, 70)):
        q = skia.Path(); q.moveTo(s[0], s[1]); q.cubicTo(s[2], s[3], s[4], s[5], s[4] + 20, s[5] + 20); c.drawPath(q, ink(LW * .7, '#B85A78'))
    line(c, 0, -160, 0, 110, LW * .7, '#B85A78')


def ic_clock(c, t, o):
    circ(c, 0, 0, 140, '#F4EFE2', LW * 1.2)
    for i in range(12): a = i * math.pi / 6; c.drawLine(118 * math.cos(a), 118 * math.sin(a), 132 * math.cos(a), 132 * math.sin(a), ink(LW * .7))
    a1 = t * 4; a2 = t * .4
    line(c, 0, 0, 100 * math.sin(a1), -100 * math.cos(a1), LW, RED); line(c, 0, 0, 64 * math.sin(a2), -64 * math.cos(a2), LW * 1.3); c.drawCircle(0, 0, 9, fp(INK))


def ic_moneybag(c, t, o):
    p = skia.Path(); p.moveTo(-50, -90); p.cubicTo(-200, -20, -170, 150, 0, 150); p.cubicTo(170, 150, 200, -20, 50, -90); p.close(); shape(c, p, '#C9A25A', LW)
    poly(c, [(-50, -90), (50, -90), (80, -150), (30, -130), (0, -160), (-30, -130), (-80, -150)], '#C9A25A', LW); rect(c, -60, -102, 60, -82, '#8A6A3A', LW * .8, r=8)
    label(c, "$", 0, 70, 150, '#5E4A20', font=MARKER, align='center', skew=0)


def ic_coins(c, t, o):
    n = int(o.get('n', 5))
    for k in range(3):
        for i in range(n - k * 2):
            x = (k - 1) * 130; y = 120 - i * 26; oval(c, x - 60, y - 22, x + 60, y + 22, '#E8B84A', LW * .8)
    c.drawCircle(-30, 20, 10, fp('#FFFFFF', 200))


def ic_house(c, t, o):
    rect(c, -140, -40, 140, 150, o.get('color', '#E8D6B0'), LW); poly(c, [(-180, -30), (0, -170), (180, -30)], '#C8242C', LW)
    rect(c, -40, 40, 40, 150, '#6A4428', LW); rect(c, 60, 0, 120, 60, '#BFE3F2', LW * .7); rect(c, -120, 0, -60, 60, '#BFE3F2', LW * .7); rect(c, 80, -150, 120, -80, '#8A4A3A', LW * .8)


def ic_trophy(c, t, o):
    p = skia.Path(); p.moveTo(-110, -140); p.lineTo(110, -140); p.cubicTo(110, 0, 50, 40, 0, 40); p.cubicTo(-50, 40, -110, 0, -110, -140); p.close(); shape(c, p, '#F2C14E', LW)
    for sx in (-1, 1):
        h = skia.Path(); h.addArc(skia.Rect(sx * 110 - 50, -130, sx * 110 + 50, -30), -90 if sx > 0 else 90, 180); c.drawPath(h, ink(LW * 1.6))
    rect(c, -20, 40, 20, 100, '#D9A53A', LW); rect(c, -80, 100, 80, 150, '#6A4428', LW, r=8); label(c, "1", 0, -40, 100, '#B8862A', font=MARKER, align='center', skew=0)


def ic_heart(c, t, o):
    b = 1 + .06 * math.sin(t * 7); c.save(); c.scale(b, b)
    p = skia.Path(); p.moveTo(0, 130); p.cubicTo(-220, -10, -130, -190, 0, -80); p.cubicTo(130, -190, 220, -10, 0, 130); p.close(); shape(c, p, o.get('color', '#E8485A'), LW)
    c.drawCircle(-80, -60, 18, fp('#FFFFFF', 200)); c.restore()


def ic_lock(c, t, o):
    sh = skia.Path(); sh.addArc(skia.Rect(-80, -190, 80, -30), 180, 180); c.drawPath(sh, ink(LW * 4)); c.drawPath(sh, ink(LW * 2.4, '#A0A4B0'))
    rect(c, -130, -110, 130, 120, '#F2C14E', LW, r=20); circ(c, 0, -10, 24, INK, 0); rect(c, -9, -10, 9, 50, INK, 0)


def ic_hourglass(c, t, o):
    rect(c, -130, -170, 130, -140, '#8E5C36', LW); rect(c, -130, 140, 130, 170, '#8E5C36', LW)
    g = skia.Path(); g.moveTo(-100, -140); g.lineTo(100, -140); g.lineTo(10, 0); g.lineTo(100, 140); g.lineTo(-100, 140); g.lineTo(-10, 0); g.close(); shape(c, g, '#E8F4FA', LW)
    # 28. 11.: sand stays inside the glass (clipped), runs once and slowly (no loop restart), a heap grows in the bottom bulb
    k = min(.92, .25 + float(o.get('since', t)) * .09); c.save(); c.clipPath(g, doAntiAlias=True)
    yt = -140 + 140 * k; c.drawRect(skia.Rect(-120, yt, 120, 0), fp('#E8C070'))
    hy = 140 - 120 * k; hp = skia.Path(); hp.moveTo(-120, 141); hp.lineTo(-120, hy + 34 * k); hp.quadTo(0, hy - 30 * k, 120, hy + 34 * k); hp.lineTo(120, 141); hp.close(); c.drawPath(hp, fp('#E8C070'))
    c.drawLine(0, 0, 0, hy, ink(4, '#E8C070')); c.restore(); c.drawPath(g, ink(LW))


def ic_warning(c, t, o):
    poly(c, [(0, -170), (190, 150), (-190, 150)], '#F2C14E', LW * 1.3); label(c, "!", 0, 120, 220, INK, font=MARKER, align='center', skew=0)


def ic_laptop(c, t, o):
    rect(c, -200, -170, 200, 80, '#2A2A34', LW, r=14); rect(c, -176, -148, 176, 58, o.get('screen', '#7FD0FF'), LW * .6)
    poly(c, [(-240, 80), (240, 80), (270, 130), (-270, 130)], '#A0A4B0', LW)
    if o.get('text'): label(c, o['text'], 0, -30, fit_size(o['text'], 70, 320), INK, align='center', skew=0)


def ic_gift(c, t, o):
    rect(c, -150, -60, 150, 150, '#C8242C', LW); rect(c, -170, -110, 170, -50, '#E04A4A', LW); rect(c, -24, -110, 24, 150, '#F2C14E', LW * .8)
    for sx in (-1, 1):
        b = skia.Path(); b.addOval(skia.Rect(sx * 10 - (90 if sx < 0 else 0), -170, sx * 10 + (0 if sx < 0 else 90), -110)); shape(c, b, '#F2C14E', LW * .8)


def ic_book(c, t, o):
    poly(c, [(-220, -120), (0, -90), (0, 150), (-220, 120)], '#F4EFE2', LW); poly(c, [(220, -120), (0, -90), (0, 150), (220, 120)], '#F4EFE2', LW)
    for i in range(5):
        c.drawLine(-190, -70 + i * 38, -30, -50 + i * 38, ink(4, '#8E8878')); c.drawLine(30, -50 + i * 38, 190, -70 + i * 38, ink(4, '#8E8878'))
    if o.get('text'): label(c, o['text'], 0, 220, fit_size(o['text'], 70, 480), CREAM, align='center', stroke=12)


def ic_phone(c, t, o): c.save(); c.scale(.5, .5); doc_phone(c, o, t); c.restore()


def ic_chart(c, t, o, up=True):
    rect(c, -200, -160, 200, 160, '#FBFAF2', LW, r=10)
    for i in range(4): c.drawLine(-170, -110 + i * 70, 170, -110 + i * 70, ink(2, '#C8C4B8'))
    pts = [(-160, 110), (-90, 60), (-30, 80), (40, -10), (100, 10), (160, -110)] if up else [(-160, -110), (-90, -40), (-30, -70), (40, 30), (100, 10), (160, 110)]
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    c.drawPath(p, ink(LW * 1.6, '#3E9A56' if up else RED))
    arrow(c, pts[-2], pts[-1], '#3E9A56' if up else RED, 34)


def arrow(c, a, b, v, size=34):
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); ca, sa = math.cos(ang), math.sin(ang)
    tip = (b[0] + ca * size * .6, b[1] + sa * size * .6)
    poly(c, [tip, (b[0] - sa * size * .7, b[1] + ca * size * .7), (b[0] + sa * size * .7, b[1] - ca * size * .7)], v, LW * .6)


def ic_calendar(c, t, o):
    rect(c, -150, -150, 150, 160, '#F7F3E8', LW); rect(c, -150, -150, 150, -70, '#C8242C', LW)
    top, big = o.get('top', 'DAY'), o.get('text', '1')
    label(c, top, 0, -94, fit_size(top, 56, 260), CREAM, align='center', skew=0); label(c, big, 0, 110, fit_size(big, 150, 260), INK, align='center', skew=0, font=MARKER)


def ic_target(c, t, o):
    for r_, v in ((170, '#E8485A'), (120, '#FFFFFF'), (70, '#E8485A'), (26, '#FFFFFF')): circ(c, 0, 0, r_, v, LW * .8)
    line(c, 0, 0, 160, -160, LW * 1.4); poly(c, [(160, -160), (200, -150), (170, -200)], '#F2C14E', LW * .7)


def ic_car(c, t, o):
    v = o.get('color', '#C8242C'); body = skia.Path(); body.moveTo(-250, 60); body.lineTo(-240, -10); body.lineTo(-120, -30); body.lineTo(-60, -110); body.lineTo(110, -110)
    body.lineTo(180, -30); body.lineTo(250, -10); body.lineTo(250, 60); body.close(); shape(c, body, v, LW)
    poly(c, [(-40, -95), (40, -95), (40, -35), (-95, -35)], '#BFE3F2', LW * .7); poly(c, [(60, -95), (100, -95), (150, -35), (60, -35)], '#BFE3F2', LW * .7)
    for x in (-150, 150): circ(c, x, 60, 50, '#2A2A34', LW); circ(c, x, 60, 20, '#A0A4B0', LW * .6)


def ic_money(c, t, o): bills(c, 0, 0, -6)


def ic_marshmallow(c, t, o):
    n = int(o.get('n', 1)); oval(c, -200, 90, 200, 160, '#F4F4F8', LW)
    for k in range(n):
        x = (k - (n - 1) / 2) * 150; rect(c, x - 70, -40, x + 70, 110, '#FFFDF6', LW, r=34); oval(c, x - 70, -66, x + 70, -14, '#FFFFFF', LW)
        c.drawLine(x - 40, 0, x - 40, 80, ink(5, '#E8E2D6'))


def ic_shopping(c, t, o):
    poly(c, [(-130, -60), (130, -60), (110, 160), (-110, 160)], o.get('color', '#E8485A'), LW)
    for sx in (-1, 1):
        h = skia.Path(); h.addArc(skia.Rect(sx * 50 - 40, -130, sx * 50 + 40, -10), 180, 180); c.drawPath(h, ink(LW * 1.2))
    label(c, o.get('text', 'SALE'), 0, 70, 70, '#FFFFFF', font=MARKER, align='center', skew=0)


ICONS = dict(bulb=ic_bulb, brain=ic_brain, clock=ic_clock, moneybag=ic_moneybag, coins=ic_coins, house=ic_house, trophy=ic_trophy,
             heart=ic_heart, lock=ic_lock, hourglass=ic_hourglass, warning=ic_warning, laptop=ic_laptop, gift=ic_gift, book=ic_book,
             phone=ic_phone, chart_up=lambda c, t, o: ic_chart(c, t, o, True), chart_down=lambda c, t, o: ic_chart(c, t, o, False),
             calendar=ic_calendar, target=ic_target, car=ic_car, money=ic_money, marshmallow=ic_marshmallow, shopping=ic_shopping)


def draw_prop(c, name, x, y, s, t, rot=0, **o):
    if name not in ICONS: raise ValueError(f"unknown icon '{name}'. Options: {', '.join(sorted(ICONS))}")
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    if name not in GROUND: c.drawOval(skia.Rect(-170, 150, 170, 200), fp((0, 0, 0), 40, blur=12))  # GROUND props draw their own shadow
    ICONS[name](c, t, o); c.restore()


GROUND = set()  # props whose origin is the ground under them (vehicles): no generic drop shadow
MOVING = set()  # 14. 12. (b59 A4): props that travel the whole shot (ship_pass, keel_pass): gcheck B6 counts them as motion
MOVING_SETS = set()  # 16. 12. (tempelhof78, his 09:40): sets whose own picture moves the whole shot (sky78: clouds, plane, fighters); gcheck B6 / stagecheck count it as motion (RM_SKYMOVE_OLD=1 = none)
IN_SET = set()  # 18. 12. (petrov83): props that are parts of the set (lit СТАРТ panel): drawn behind the figures, with the set's close-up transform (RM_INSET_OLD=1 = as ordinary props)
LIT_OVER = set()  # 14. 12. (b59): light and blast props drawn after the set's light mask (shots.Shot.over), never dimmed by it


# ---------------------------------------------------------------- Mental Tips icons (anxiety episode)
def ic_smoke_detector(c, t, o):
    if o.get('alarm', True):
        for k in range(3):
            ph = (t * 1.6 + k / 3) % 1
            for sx in (-1, 1):
                a = skia.Path(); r = 170 + ph * 120; a.addArc(skia.Rect(-r, -r, r, r), (-35 if sx > 0 else 145), 70)
                c.drawPath(a, ink(LW * 1.1, (232, 72, 90), int(230 * (1 - ph))))
    circ(c, 0, 0, 150, '#F4F1EA', LW * 1.2); circ(c, 0, 0, 104, '#E6E1D6', LW * .7)
    for i in range(8):
        a = i * math.pi / 4; c.drawLine(40 * math.cos(a), 40 * math.sin(a), 82 * math.cos(a), 82 * math.sin(a), ink(LW * .55, '#9A968C'))
    on = (not o.get('alarm', True)) or (t * 2.4) % 1 < .55
    circ(c, 0, 0, 20, '#FF3B4A' if on else '#6A2228', LW * .6)
    if on and o.get('alarm', True): c.drawCircle(0, 0, 60, fp('#FF5A6A', 90, blur=18))


def ic_toast(c, t, o):
    for k in range(3):
        ph = (t * .35 + k / 3) % 1; x = -50 + k * 50 + 20 * math.sin(t * 2 + k); y = -170 - ph * 160
        c.drawCircle(x, y, 34 + 30 * ph, fp('#8E8A90', int(170 * (1 - ph))))
    p = skia.Path(); p.moveTo(-130, 150); p.lineTo(-130, -40); p.cubicTo(-190, -60, -180, -170, -90, -170); p.cubicTo(-40, -200, 40, -200, 90, -170)
    p.cubicTo(180, -170, 190, -60, 130, -40); p.lineTo(130, 150); p.close(); shape(c, p, '#8A5A2E', LW)
    q = skia.Path(p); m = skia.Matrix(); m.setScale(.8, .8); q.transform(m); q.offset(0, 4); c.drawPath(q, fp('#C98A4A'))
    for (x, y, r) in ((-40, -60, 26), (50, 10, 34), (-20, 80, 22), (60, -100, 18)): c.drawCircle(x, y, r, fp('#3A2416'))


def ic_lion(c, t, o):
    for i in range(14):
        a = i * math.tau / 14; circ(c, 128 * math.cos(a), 128 * math.sin(a), 62, '#B5652A', LW * .8)
    circ(c, 0, 0, 118, '#E8B060', LW)
    for sx in (-1, 1): circ(c, sx * 84, -96, 30, '#E8B060', LW * .8); circ(c, sx * 42, -24, 12, INK, 0)
    poly(c, [(-26, 22), (26, 22), (0, 50)], '#5A3424', LW * .7)
    m = skia.Path(); m.moveTo(-36, 64); m.quadTo(0, 96, 36, 64); c.drawPath(m, ink(LW * .7))


def ic_envelope(c, t, o):
    rect(c, -210, -130, 210, 140, '#F7F3E8', LW, r=10)
    f = skia.Path(); f.moveTo(-210, -130); f.lineTo(0, 30); f.lineTo(210, -130); c.drawPath(f, ink(LW * .8))
    if o.get('text'): label(c, o['text'], 0, 250, fit_size(o['text'], 90, 520), RED, align='center', stroke=12)


def ic_coffee(c, t, o):
    for k in range(3):
        s = skia.Path(); x = -60 + k * 60; s.moveTo(x, -130)
        for j in range(4): s.quadTo(x + (24 if j % 2 else -24) + 6 * math.sin(t * 3 + k), -160 - j * 30, x, -190 - j * 30)
        c.drawPath(s, ink(9, (255, 255, 255), 150))
    h = skia.Path(); h.addArc(skia.Rect(90, -70, 190, 50), -90, 180); c.drawPath(h, ink(LW * 2.4)); c.drawPath(h, ink(LW * 1.2, '#F4EFE2'))
    p = skia.Path(); p.moveTo(-130, -110); p.lineTo(130, -110); p.lineTo(110, 130); p.quadTo(0, 150, -110, 130); p.close(); shape(c, p, '#F4EFE2', LW)
    oval(c, -128, -126, 128, -94, '#5A3424', LW * .7)
    if o.get('text'): label(c, o['text'], 0, 70, fit_size(o['text'], 140, 200), RED, font=MARKER, align='center', skew=0)


def ic_news(c, t, o):
    rect(c, -210, -160, 210, 160, '#F2EDE0', LW, r=6); c.drawRect(skia.Rect(-190, -140, 190, -96), fp('#2A2A34'))
    label(c, o.get('top') or 'NEWS', 0, -104, 40, '#F2EDE0', align='center', skew=0)
    txt = o.get('text') or 'BREAKING'; label(c, txt, 0, -28, fit_size(txt, 70, 380), INK, font=MARKER, align='center', skew=0)
    rect(c, -190, 10, -20, 140, '#B9B4A6', LW * .5)
    for i in range(6): c.drawLine(10, 20 + i * 22, 190, 20 + i * 22, ink(5, '#8E8878'))


def ic_almond(c, t, o):
    p = skia.Path(); p.moveTo(0, -170); p.cubicTo(130, -110, 130, 90, 0, 160); p.cubicTo(-130, 90, -130, -110, 0, -170); p.close(); shape(c, p, '#B87A48', LW)
    for i in range(5):
        q = skia.Path(); q.moveTo(-50 + i * 25, -110 + abs(i - 2) * 20); q.quadTo(-44 + i * 22, 0, -50 + i * 25, 110 - abs(i - 2) * 20); c.drawPath(q, ink(5, '#8E5630'))


def ic_bed(c, t, o):
    rect(c, -230, -40, -200, 140, '#6A4428', LW); rect(c, 200, 20, 230, 140, '#6A4428', LW)
    rect(c, -210, 30, 220, 100, '#F4EFE2', LW, r=14); rect(c, -190, -10, -80, 40, '#FFFFFF', LW * .8, r=20)
    rect(c, -70, 0, 220, 80, '#7E9BC8', LW, r=16)
    label(c, 'Z', 120, -60 - 10 * math.sin(t * 2), 70, CREAM, font=MARKER, align='center', skew=0, stroke=10)
    label(c, 'z', 170, -130 - 10 * math.sin(t * 2 + 1), 50, CREAM, font=MARKER, align='center', skew=0, stroke=8)


def ic_shoe(c, t, o):
    p = skia.Path(); p.moveTo(-200, 60); p.lineTo(-190, -60); p.cubicTo(-120, -50, -60, -90, -30, -110); p.cubicTo(40, -40, 160, -20, 210, 40); p.lineTo(210, 80); p.lineTo(-200, 80); p.close()
    shape(c, p, '#5AA0C8', LW); rect(c, -210, 70, 220, 110, '#F4EFE2', LW, r=16)
    for i in range(3): c.drawLine(-80 + i * 34, -70 + i * 10, -40 + i * 34, -40 + i * 10, ink(6))


def ic_talk(c, t, o):
    for (x, y, w, v, flip) in ((-80, -50, 250, '#F4EFE2', 1), (90, 60, 220, '#BFE3F2', -1)):
        rect(c, x - w / 2, y - 80, x + w / 2, y + 60, v, LW, r=50)
        poly(c, [(x - flip * 50, y + 54), (x - flip * 90, y + 120), (x - flip * 10, y + 56)], v, LW * .8)
        for j in range(3): circ(c, x - 50 + j * 50, y - 10, 12, INK, 0)


def ic_tea(c, t, o):
    oval(c, -190, 100, 190, 150, '#F4EFE2', LW)
    h = skia.Path(); h.addArc(skia.Rect(100, -40, 180, 60), -90, 180); c.drawPath(h, ink(LW * 2.2)); c.drawPath(h, ink(LW * 1.1, '#9AC4A8'))
    p = skia.Path(); p.moveTo(-130, -60); p.lineTo(130, -60); p.quadTo(120, 120, 0, 122); p.quadTo(-120, 120, -130, -60); p.close(); shape(c, p, '#9AC4A8', LW)
    c.drawLine(60, -60, 90, -150, ink(4)); rect(c, 70, -190, 120, -140, '#F2C14E', LW * .6)


def ic_candle(c, t, o):
    rect(c, -50, -40, 50, 160, '#F4EFE2', LW, r=8); c.drawLine(0, -40, 0, -70, ink(6))
    fl = 1 + .08 * math.sin(t * 11); c.save(); c.translate(0, -72); c.scale(fl, 1 / fl)
    f = skia.Path(); f.moveTo(0, -90); f.cubicTo(40, -40, 30, 0, 0, 6); f.cubicTo(-30, 0, -40, -40, 0, -90); f.close(); shape(c, f, '#FFB43A', LW * .7)
    c.restore(); c.drawCircle(0, -110, 90, fp('#FFD98A', 60, blur=20))


def ic_lungs(c, t, o):
    mode = o.get('breath', 'cycle'); st = o.get('since', t)
    if mode == 'in': k = min(1, max(0, st / float(o.get('dur', 4))))
    elif mode == 'out': k = 1 - min(1, max(0, st / float(o.get('dur', 6))))
    else:
        per = float(o.get('period', 10)); ph = (t % per) / per; k = ph / .4 if ph < .4 else 1 - (ph - .4) / .6
    k = .5 - .5 * math.cos(math.pi * k); sc = .84 + .22 * k
    c.save(); c.scale(sc, sc)
    line(c, 0, -190, 0, -60, LW * 2.2, '#E8A0A8')
    for sx in (-1, 1):
        p = skia.Path(); p.moveTo(sx * 20, -70); p.cubicTo(sx * 60, -170, sx * 190, -120, sx * 190, 40); p.cubicTo(sx * 190, 150, sx * 60, 160, sx * 30, 120); p.close()
        shape(c, p, '#F4A0B8', LW)
    c.restore()


def ic_bolt(c, t, o):
    poly(c, [(40, -190), (-110, 20), (-10, 20), (-50, 190), (110, -40), (10, -40)], '#F2C14E', LW * 1.1)


ICONS.update(smoke_detector=ic_smoke_detector, toast=ic_toast, lion=ic_lion, envelope=ic_envelope, coffee=ic_coffee, news=ic_news,
             almond=ic_almond, bed=ic_bed, shoe=ic_shoe, talk=ic_talk, tea=ic_tea, candle=ic_candle, lungs=ic_lungs, bolt=ic_bolt)


# ---------------------------------------------------------------- Mental Tips metaphor library (stateful, animated)
# Common options: "level" 0-100 (start), "to" (end level), "dur" (seconds of the change, from the icon's cue).
def _lv(o):
    a = float(o.get('level', 50)); b = float(o.get('to', a)); d = float(o.get('dur', 2.0))
    return max(0.0, min(1.0, lerp(a, b, ease(max(0.0, o.get('since', 0.0)) / d)) / 100))


def ic_battery(c, t, o):
    k = _lv(o); col_ = '#E8485A' if k < .25 else '#F2C14E' if k < .55 else '#5FCB72'
    rect(c, -200, -110, 170, 110, '#F4EFE2', LW * 1.2, r=26); rect(c, 170, -44, 214, 44, '#F4EFE2', LW, r=10)
    if k > .01: rect(c, -176, -86, -176 + 322 * k, 86, col_, LW * .6, r=14)
    if k < .15 and (t * 2) % 1 < .5: label(c, '!', 0, 60, 150, RED, font=MARKER, align='center', skew=0)
    if o.get('charging'): poly(c, [(10, -96), (-50, 10), (0, 10), (-14, 96), (50, -14), (2, -14)], '#FFF3B0', LW * .7)


def ic_cup(c, t, o):  # stress cup: fills up, overflows above 95
    k = _lv(o); fill = o.get('color', '#7FB8E8')
    p = skia.Path(); p.moveTo(-150, -150); p.lineTo(150, -150); p.lineTo(115, 150); p.quadTo(0, 168, -115, 150); p.close()
    c.save(); c.clipPath(p, doAntiAlias=True); top = 150 - 300 * min(k, 1)
    w = skia.Path(); w.moveTo(-170, top)
    for i in range(9): w.quadTo(-170 + i * 42 + 21, top + 8 * math.sin(t * 3 + i), -170 + (i + 1) * 42, top)
    w.lineTo(170, 200); w.lineTo(-170, 200); w.close(); c.drawPath(w, fp(fill)); c.restore(); shape(c, p, fp('#FFFFFF', 0), LW * 1.1)
    if k >= .95:
        for sx in (-1, 1):
            for j in range(3):
                ph = (t * 1.2 + j / 3) % 1; c.drawCircle(sx * (150 + 30 * ph), -150 + 260 * ph * ph, 12, fp(fill, int(255 * (1 - ph))))


def ic_brain_weather(c, t, o):  # "weather" inside the head: storm, rain, cloudy, sun
    mood = o.get('mood', 'storm'); ic_brain(c, t, {})
    if mood in ('storm', 'rain', 'cloudy'):
        v = '#6A7088' if mood == 'storm' else '#9AA0B0'
        for (x, y, r) in ((-60, -190, 60), (10, -215, 72), (80, -190, 56)): c.drawCircle(x, y + 4 * math.sin(t * 1.5), r, fp(v))
        if mood != 'cloudy':
            for i in range(6): yy = -140 + ((t * 300 + i * 37) % 90); c.drawLine(-80 + i * 32, yy, -88 + i * 32, yy + 22, ink(5, '#7FB8E8'))
        if mood == 'storm' and (t * 1.3) % 1 < .12: poly(c, [(30, -170), (-10, -100), (20, -100), (0, -40), (50, -120), (20, -120)], '#FFE27A', LW * .6)
    else:
        for i in range(10):
            a = i * math.pi / 5 + t * .3; c.drawLine(110 * math.cos(a), -210 + 110 * math.sin(a), 150 * math.cos(a), -210 + 150 * math.sin(a), ink(8, '#F2C14E'))
        circ(c, 0, -210, 70, '#FFE27A', LW * .8)


def ic_backpack(c, t, o):  # worries carried: "n" stones (0-6), labels optional
    n = int(o.get('n', 4)); rect(c, -150, -120, 150, 170, o.get('color', '#C8775A'), LW, r=40)
    st = skia.Path(); st.addArc(skia.Rect(-80, -200, 80, -60), 180, 180); c.drawPath(st, ink(LW * 3)); c.drawPath(st, ink(LW * 1.6, '#8A4A2E'))
    rect(c, -110, 40, 110, 140, shade(o.get('color', '#C8775A'), .85), LW * .7, r=20)
    for i in range(min(n, 6)):
        x = -90 + (i % 3) * 90; y = -60 - (i // 3) * 70 - 6 * math.sin(t * 2 + i)
        oval(c, x - 42, y - 32, x + 42, y + 30, '#8E8A90', LW * .7)


def ic_dam(c, t, o):  # held-back feelings: water rises, cracks appear above 70, spills at 100
    k = _lv(o); rect(c, -40, -170, 60, 170, '#A8A29A', LW, r=6)
    wl = 160 - 320 * k; c.drawRect(skia.Rect(-220, wl, -40, 170), fp('#6FA6C8'))
    for i in range(4): c.drawLine(-210, wl + 10 + i * 30, -60, wl + 10 + i * 30, ink(3, '#FFFFFF', 120))
    line(c, -220, wl, -40, wl, LW * .8, '#3F7EA8')
    if k > .7:
        cr = skia.Path(); cr.moveTo(10, -60); cr.lineTo(-10, -10); cr.lineTo(20, 30); cr.lineTo(0, 80); c.drawPath(cr, ink(LW * .7))
    if k >= .98:
        for j in range(4): ph = (t * 1.5 + j / 4) % 1; c.drawCircle(60 + 60 * ph, -170 + 300 * ph * ph, 14, fp('#6FA6C8', int(255 * (1 - ph))))
    c.drawRect(skia.Rect(-230, 170, 230, 180), fp(INK))


def ic_boil(c, t, o):  # anger kettle: level = heat; steam and shake grow, calm below 20
    k = _lv(o); sh = 6 * k * math.sin(t * 40) if k > .8 else 0; c.save(); c.translate(sh, 0)
    for j in range(int(2 + 4 * k)):
        ph = (t * (.4 + k) + j / 6) % 1; c.drawCircle(-150 - 60 * ph, -110 - 140 * ph, 18 + 30 * ph, fp('#FFFFFF', int(200 * (1 - ph) * k)))
    oval(c, -130, 130, 130, 160, '#3A3A46', LW * .6)
    b = skia.Path(); b.moveTo(-120, 140); b.cubicTo(-140, -40, -70, -90, 0, -90); b.cubicTo(70, -90, 140, -40, 120, 140); b.close()
    shape(c, b, lerp_col('#E8E2D6', '#E8485A', k), LW)
    sp_ = skia.Path(); sp_.moveTo(-110, 20); sp_.lineTo(-190, -60); sp_.lineTo(-172, -76); sp_.lineTo(-96, -16); sp_.close(); shape(c, sp_, lerp_col('#E8E2D6', '#E8485A', k), LW * .8)
    h = skia.Path(); h.moveTo(-70, -80); h.cubicTo(-60, -170, 60, -170, 70, -80); c.drawPath(h, ink(LW * 2.6)); c.drawPath(h, ink(LW * 1.2, '#2B2D3C'))
    for i in range(5): fl = 30 + 20 * k * (1 + math.sin(t * 9 + i)); poly(c, [(-80 + i * 40, 170), (-64 + i * 40, 170 - fl * k), (-48 + i * 40, 170)], '#5FA8E8' if k < .5 else '#FF8A3A', 0)
    c.restore()


def lerp_col(a, b, k):
    ra, rb = rgb(a), rgb(b); return '#%02X%02X%02X' % tuple(int(lerp(ra[i], rb[i], k)) for i in range(3))


def ic_mountain(c, t, o):  # progress up a mountain path; level = how far the climber got
    k = _lv(o); poly(c, [(-260, 160), (-40, -170), (40, -90), (110, -150), (260, 160)], '#9DB496', LW)
    poly(c, [(-80, -110), (-40, -170), (0, -110), (-30, -120)], '#FFFFFF', LW * .6)
    pts = [(-220, 150), (-120, 80), (-160, 20), (-70, -40), (-100, -90), (-40, -160)]
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    c.drawPath(p, ink(6, '#E2CFA6')); i = min(len(pts) - 2, int(k * (len(pts) - 1))); f = k * (len(pts) - 1) - i
    x, y = lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f)
    circ(c, x, y - 18, 16, '#E8485A', LW * .6); c.drawLine(x, y - 2, x, y + 14, ink(LW * .8))
    if k >= .99: line(c, -40, -160, -40, -230, LW * .7); poly(c, [(-40, -230), (20, -214), (-40, -198)], '#F2C14E', LW * .5)


def ic_worry_cloud(c, t, o):  # a grey cloud that follows; "level" = size/darkness; rain below 70+
    k = _lv(o) if 'level' in o else .8; v = lerp_col('#C8CCD6', '#5A6070', k); s = .6 + .5 * k
    c.save(); c.scale(s, s)
    for (x, y, r) in ((-110, 10, 70), (-40, -40, 95), (50, -20, 85), (120, 20, 60), (0, 30, 80)): c.drawCircle(x, y + 5 * math.sin(t * 1.4 + x), r, fp(v))
    p = skia.Path()
    for (x, y, r) in ((-110, 10, 70), (-40, -40, 95), (50, -20, 85), (120, 20, 60), (0, 30, 80)): p.addCircle(x, y + 5 * math.sin(t * 1.4 + x), r)
    c.drawPath(skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp), ink(LW * .8))
    if k > .7:
        for i in range(7): yy = 110 + ((t * 260 + i * 41) % 120); c.drawLine(-120 + i * 40, yy, -128 + i * 40, yy + 26, ink(5, '#7FB8E8'))
    c.restore()


def ic_sprout(c, t, o):  # small habit grows: level 0 seed -> 100 flowering plant
    k = _lv(o); oval(c, -150, 120, 150, 170, '#8A5A36', LW); poly(c, [(-110, 40), (110, 40), (90, 150), (-90, 150)], '#C8775A', LW)
    if k < .08: oval(c, -16, 20, 16, 44, '#B87A48', LW * .6); return
    h = 40 + 220 * k; st = skia.Path(); st.moveTo(0, 40); st.quadTo(14 * math.sin(t), 40 - h / 2, 0, 40 - h); c.drawPath(st, ink(10, INK)); c.drawPath(st, ink(5, '#4E8A3E'))
    for i in range(int(1 + 4 * k)):
        y = 30 - (i + 1) * h / 5.5; sx = 1 if i % 2 else -1; lf = skia.Path(); lf.moveTo(0, y); lf.quadTo(sx * 60, y - 40, sx * 90, y - 10); lf.quadTo(sx * 50, y + 10, 0, y); lf.close(); shape(c, lf, '#6EB05A', LW * .6)
    if k > .8:
        for i in range(6): a = i * math.pi / 3 + t * .4; circ(c, 30 * math.cos(a), 40 - h + 30 * math.sin(a), 20, '#F2A0B8', LW * .5)
        circ(c, 0, 40 - h, 18, '#F2C14E', LW * .5)


def ic_scale(c, t, o):  # balance: level 0 = all on the left (give), 100 = all on the right (receive), 50 = balanced
    k = _lv(o) if 'level' in o else .5; ang = (k - .5) * 50
    poly(c, [(-80, 170), (80, 170), (0, 40)], '#C9A04A', LW); line(c, 0, 60, 0, -120, LW * 1.4)
    c.save(); c.translate(0, -120); c.rotate(ang)
    line(c, -220, 0, 220, 0, LW * 1.4)
    for sx in (-1, 1):
        c.save(); c.translate(sx * 200, 0); c.rotate(-ang)
        line(c, -40, 80, 0, 0, LW * .6); line(c, 40, 80, 0, 0, LW * .6); oval(c, -70, 70, 70, 100, '#E8D6B0', LW * .8)
        lab = o.get('left' if sx < 0 else 'right')
        if lab: label(c, lab, 0, 150, fit_size(lab, 50, 260), INK, align='center', skew=0)
        c.restore()
    c.restore()


def ic_knot(c, t, o):  # tension knot that loosens: level 100 = tight, 0 = loose line
    k = _lv(o) if 'level' in o else 1.0; p = skia.Path(); p.moveTo(-260, 0)
    for i in range(1, 61):
        u = i / 60; x = -260 + 520 * u; env = math.exp(-((u - .5) * 6) ** 2) * k
        p.lineTo(x + 70 * env * math.cos(u * 40), 70 * env * math.sin(u * 40) + 6 * math.sin(t * 2 + u * 8) * (1 - k))
    c.drawPath(p, ink(LW * 3.2, INK)); c.drawPath(p, ink(LW * 1.8, '#E8485A' if k > .5 else '#7FB8E8'))


ICONS.update(battery=ic_battery, cup=ic_cup, brain_weather=ic_brain_weather, backpack=ic_backpack, dam=ic_dam, boil=ic_boil,
             mountain=ic_mountain, worry_cloud=ic_worry_cloud, sprout=ic_sprout, scale=ic_scale, knot=ic_knot)


# ---------------------------------------------------------------- Mental Tips icons (money stress episode)
def ic_bill_thief(c, t, o):  # a bill envelope as a cartoon thief: eye mask, shifty eyes, label; "boss": bigger with a hat
    bob = 6 * math.sin(t * 3.1 + len(o.get('text', ''))); c.save(); c.translate(0, bob)
    if o.get('boss'): c.scale(1.18, 1.18)
    col = o.get('color', '#F7F3E8')
    rect(c, -210, -130, 210, 140, col, LW, r=12)
    f = skia.Path(); f.moveTo(-210, -130); f.lineTo(0, 10); f.lineTo(210, -130); c.drawPath(f, ink(LW * .8))
    m = skia.Path(); m.moveTo(-170, -70); m.cubicTo(-120, -112, 120, -112, 170, -70); m.lineTo(170, -10); m.cubicTo(120, 10, 40, 10, 0, -20); m.cubicTo(-40, 10, -120, 10, -170, -10); m.close()
    shape(c, m, '#2B2D3C', LW * .8)
    for sx in (-1, 1):  # mask ties
        tie = skia.Path(); tie.moveTo(sx * 168, -40); tie.quadTo(sx * 230, -70 + 8 * math.sin(t * 5), sx * 250, -20); c.drawPath(tie, ink(LW * 1.6, '#2B2D3C'))
    look = 14 * math.sin(t * 1.7)
    for sx in (-1, 1):
        oval(c, sx * 78 - 26, -66, sx * 78 + 26, -26, '#FFFFFF', LW * .5); c.drawCircle(sx * 78 + look, -44, 10, fp(INK))
    g = skia.Path(); g.moveTo(-50, 70); g.quadTo(0, 100, 50, 70); c.drawPath(g, ink(LW * .8))
    if o.get('boss'):
        rect(c, -120, -200, 120, -150, '#2B2D3C', LW, r=8); rect(c, -170, -158, 170, -130, '#2B2D3C', LW, r=8)
    if o.get('text'): label(c, o['text'], 0, 250, fit_size(o['text'], 86, 560), RED if not o.get('boss') else '#FFD21F', align='center', stroke=12)
    c.restore()


def ic_paycheck(c, t, o):
    rect(c, -250, -120, 250, 120, '#E8F2E0', LW, r=10); rect(c, -230, -100, 230, 100, '#F4FAEE', LW * .4, r=6)
    label(c, 'PAY TO: YOU', -200, -50, 34, '#3E6A3A', align='left', skew=0)
    amt = o.get('text', '$2,400'); label(c, amt, 90, 30, fit_size(amt, 70, 260), '#2F6B45', font=MARKER, align='center', skew=0)
    line(c, -200, 70, -20, 70, 4, '#6E9A5A')
    for k in range(3): c.drawCircle(-170 + k * 40, 40, 6, fp('#6E9A5A'))


def ic_ostrich(c, t, o):  # head in the sand ("hide": true) or head up, looking ("hide": false)
    hide = o.get('hide', True)
    oval(c, -230, 120, 230, 170, '#E2CFA6', LW * .8)
    for sx in (-40, 40): line(c, sx, 60, sx + 6, 140, LW * 1.6); line(c, sx, 60, sx + 6, 140, LW * .7, '#E8B08A')
    b = skia.Path(); b.addOval(skia.Rect(-170, -80, 130, 80)); shape(c, b, '#3A3A46', LW)
    for i in range(4): f = skia.Path(); f.moveTo(-150 + i * 20, -40); f.quadTo(-210 - i * 10, -120 + i * 20, -190, 10 + i * 10); c.drawPath(f, ink(LW * 1.3, '#F4EFE2'))
    n = skia.Path()
    if hide: n.moveTo(100, -20); n.cubicTo(180, -40, 200, 60, 170, 130)
    else: n.moveTo(100, -20); n.cubicTo(140, -80, 150, -150, 160, -200)
    c.drawPath(n, ink(LW * 4.2)); c.drawPath(n, ink(LW * 2.6, '#E8B08A'))
    if not hide:
        circ(c, 170, -215, 34, '#E8B08A', LW * .8); circ(c, 180, -222, 7, INK, 0); poly(c, [(200, -215), (240, -205), (200, -196)], '#E8A040', LW * .5)
    else:
        for k in range(3): ph = (t * .8 + k / 3) % 1; c.drawCircle(150 + 40 * ph, 128 - 20 * ph, 8, fp('#C9B288', int(200 * (1 - ph))))


def ic_tunnel(c, t, o):  # tunnel vision: dark ring, only bills visible at the end
    for i, r in enumerate((220, 180, 140, 100)): circ(c, 0, 0, r, lerp_col('#1C1C26', '#5A5A6E', i / 3), LW * .5)
    circ(c, 0, 0, 70, '#FFF3C8', LW * .7)
    for k in range(3):
        ph = (t * .5 + k / 3) % 1; s = .12 + .2 * ph; c.save(); c.translate(-30 + k * 30, -10 + 6 * math.sin(t * 2 + k)); c.scale(s, s)
        rect(c, -210, -130, 210, 140, '#F7F3E8', LW * 3, r=12); label(c, '$', 0, 70, 180, RED, font=MARKER, align='center', skew=0); c.restore()


def ic_billboard(c, t, o):  # roadside billboard on two poles; text along the bottom
    for sx in (-200, 200): rect(c, sx - 14, 120, sx + 14, 520, '#5A5A66', LW * .8)
    rect(c, -380, -260, 380, 140, '#F6E7C4', LW * 1.2, r=6); rect(c, -360, -240, 360, 120, o.get('bg', '#FFD9C2'), LW * .5)
    for k in range(4): c.drawCircle(-300 + k * 200, -275, 14, fp('#FFE6A0')); line(c, -300 + k * 200, -262, -300 + k * 200, -250, 4)
    for i, w_ in enumerate((o.get('text') or '').split()[:3]): label(c, w_, 190, -70 + i * 90, fit_size(w_, 80, 300), '#C8664A', font=MARKER, align='center', skew=0)


def ic_note(c, t, o):  # a single sheet of paper with a short handwritten line (money date)
    rect(c, -200, -250, 200, 250, '#FBF8EE', LW, r=6)
    for k in range(9): line(c, -170, -180 + k * 50, 170, -180 + k * 50, 3, '#B9C8E0')
    txt = o.get('text', ''); n = o.get('lines', [])
    if txt: label(c, txt, 0, -60, fit_size(txt, 90, 340), INK, font=MARKER, align='center', skew=0)
    for i, s_ in enumerate(n): label(c, s_, -160, -130 + i * 50, 38, INK, font=MARKER, align='left', skew=0)


ICONS.update(bill_thief=ic_bill_thief, paycheck=ic_paycheck, ostrich=ic_ostrich, tunnel=ic_tunnel, billboard=ic_billboard, note=ic_note)
