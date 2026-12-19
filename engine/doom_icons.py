"""Icons for the doomscrolling episode (24. 11. 2026): lab pigeon in a coat, Skinner box, slot machine, endless feed,
old web page with a NEXT PAGE button, dopamine spike trace, magnifier, stop sign."""
import math, random
import skia
from .kit import *
from .props import ICONS

GREY, GREY_D, NECK_G, NECK_P, ORANGE = '#8C9AB0', '#6F7C92', '#6FA58C', '#9A7FC0', '#E8913A'


def pigeon(c, t, o, x=0, y=0, s=1.0):
    """Original lab pigeon, side view facing right. o: mood (peck/proud/smug/shocked/calm), coat (True), peck_rate."""
    mood = o.get('mood', 'proud'); c.save(); c.translate(x, y); c.scale(s, s)
    if o.get('flip'): c.scale(-1, 1)
    rate = float(o.get('peck_rate', 1.6)); ph = (t * rate) % 1
    peck = mood == 'peck' and ph < .35; dip = math.sin(ph / .35 * math.pi) if peck else 0
    puff = 1.08 if mood in ('proud', 'smug') else 1.0; bob = 3 * math.sin(t * 2.2)
    for lx in (-26, 18):
        line(c, lx, 90, lx - 4, 170, 10, INK); line(c, lx, 90, lx - 4, 170, 5, ORANGE)
        for d in (-18, 0, 18): line(c, lx - 4, 170, lx - 4 + d, 178, 6, INK)
    c.translate(0, bob)
    tail = skia.Path(); tail.moveTo(-90, 30); tail.lineTo(-210, 60); tail.lineTo(-200, 100); tail.lineTo(-80, 80); tail.close(); shape(c, tail, GREY_D, LW)
    body = skia.Path(); body.addOval(skia.Rect(-130, -40 * puff, 110, 120)); shape(c, body, GREY, LW)
    wing = skia.Path(); wing.moveTo(-110, 10); wing.cubicTo(-60, -20, 30, -10, 60, 40); wing.cubicTo(20, 80, -70, 90, -120, 60); wing.close(); shape(c, wing, GREY_D, LW * .8)
    for k in range(2): c.drawLine(-80 + k * 40, 50 + k * 4, -40 + k * 40, 30 + k * 6, ink(LW * .6))
    if o.get('coat', True):
        coat = skia.Path(); coat.moveTo(30, -30 * puff); coat.cubicTo(110, -10, 120, 70, 80, 116); coat.lineTo(-40, 116); coat.cubicTo(-20, 60, -10, 10, 30, -30 * puff); coat.close()
        shape(c, coat, '#FBFAF4', LW * .9)
        lap = skia.Path(); lap.moveTo(30, -26 * puff); lap.lineTo(60, 30); lap.lineTo(40, 40); c.drawPath(lap, ink(LW * .6))
        rect(c, 10, 60, 50, 90, '#F0EEE6', LW * .5, r=4); line(c, 24, 50, 24, 74, 8, '#3F6E8C')
    hx, hy = 70 + 40 * dip, -70 + 110 * dip
    nk = skia.Path(); nk.moveTo(30, -10); nk.quadTo(hx - 10, hy + 40, hx, hy); nk.quadTo(hx + 40, hy + 50, 90, 10); nk.close(); shape(c, nk, NECK_G, LW * .8)
    c.drawPath(nk, fp(NECK_P, 80 + 60 * math.sin(t * 3)))
    shape(c, (lambda p: (p.addCircle(hx, hy, 46), p)[1])(skia.Path()), GREY, LW)
    beak = skia.Path(); beak.moveTo(hx + 36, hy - 6); beak.lineTo(hx + 76, hy + 4); beak.lineTo(hx + 36, hy + 12); beak.close(); shape(c, beak, '#3A3A46', LW * .7)
    circ(c, hx + 34, hy - 12, 6, '#F4EFE2', LW * .3)
    ex, ey = hx + 14, hy - 10
    if mood == 'shocked': circ(c, ex, ey, 15, ORANGE, LW * .6); circ(c, ex + 2, ey, 6, INK, 0)
    elif mood in ('smug', 'proud'):
        circ(c, ex, ey, 12, ORANGE, LW * .6); circ(c, ex + 3, ey + 2, 5, INK, 0)
        c.save(); c.clipRect(skia.Rect(ex - 16, ey - 18, ex + 16, ey - 2)); circ(c, ex, ey, 13, GREY, 0); c.restore(); line(c, ex - 13, ey - 2, ex + 13, ey - 4, LW * .6)
    elif mood == 'calm':
        e = skia.Path(); e.moveTo(ex - 10, ey); e.quadTo(ex, ey + 8, ex + 10, ey); c.drawPath(e, ink(LW * .6))
    else: circ(c, ex, ey, 12, ORANGE, LW * .6); circ(c, ex + 3, ey, 5, INK, 0)
    if o.get('glasses'):
        circ(c, ex, ey, 20, fp('#FFFFFF', 40), LW * .5)
    c.restore()


def ic_pigeon(c, t, o): pigeon(c, t, o, 0, -20, 1.0)


def ic_skinner_box(c, t, o):
    rect(c, -260, -200, 260, 190, '#E8E2D4', LW * 1.2, r=10); rect(c, -240, -180, 240, 170, '#F4EFE2', LW * .5, r=6)
    rate = 1.6; n = int(t * rate); ph = (t * rate) % 1
    lit = ph < .35
    circ(c, 200, -60, 26, '#E8485A' if lit else '#9A3A44', LW * .7)
    rect(c, 150, 100, 240, 130, '#B9B4A6', LW * .7, r=4)
    rnd = random.Random(n * 7 + 3); win = True if o.get('reward', 'random') == 'every' else rnd.random() < .22
    if win and ph < .8:
        for k in range(3): circ(c, 175 + k * 22, 98 - 50 * max(0, .3 - ph) * 3, 9, '#C98A4A', LW * .4)
    pigeon(c, t, dict(o, mood='peck', peck_rate=rate), 40, -10, .62)


def ic_slot_machine(c, t, o):
    rect(c, -200, -230, 200, 180, '#C8664A', LW * 1.2, r=30); rect(c, -170, -120, 170, 20, '#F4EFE2', LW, r=10)
    rect(c, -150, -200, 150, -140, '#F2C14E', LW * .8, r=12); label(c, '777', 0, -152, 54, '#C8664A', font=MARKER, align='center', skew=0)
    syms = ['cherry', 'bar', 'star', 'bell']; spin = o.get('spin', True)
    for i in range(3):
        cx = -110 + i * 110; c.save(); c.clipRect(skia.Rect(cx - 50, -112, cx + 50, 12))
        off = (t * (9 + i * 2) * 60) % 120 if spin and (t % 3) < 2.2 + i * .25 else 0
        for j in range(-1, 2):
            sy = -50 + j * 120 + off; k = (int(t * 3) + i + j) % 4 if spin else 0; sym = syms[k]
            if sym == 'cherry': circ(c, cx - 14, sy + 10, 18, '#E8485A', LW * .6); circ(c, cx + 14, sy + 14, 18, '#E8485A', LW * .6); line(c, cx, sy - 30, cx - 12, sy - 6, 5, '#4E8A3E')
            elif sym == 'bar': rect(c, cx - 36, sy - 16, cx + 36, sy + 16, INK, 0, r=6); label(c, 'BAR', cx, sy + 10, 28, '#F2C14E', align='center', skew=0)
            elif sym == 'star': poly(c, [(cx + 30 * math.cos(math.pi / 5 * q - math.pi / 2) * (1 if q % 2 == 0 else .45), sy + 30 * math.sin(math.pi / 5 * q - math.pi / 2) * (1 if q % 2 == 0 else .45)) for q in range(10)], '#F2C14E', LW * .5)
            else: circ(c, cx, sy, 24, '#F2C14E', LW * .6); circ(c, cx, sy + 22, 6, '#C9A04A', 0)
        c.restore()
        if i < 2: line(c, cx + 55, -112, cx + 55, 12, 4, '#C8C4B8')
    rect(c, -120, 60, 120, 140, '#8A3A2E', LW * .8, r=10)
    pull = .5 + .5 * math.sin(t * 2.4); lx = 240; ly = -160 + 120 * max(0, pull - .5) * 2
    line(c, 210, -20, lx, -20, LW * 2.2, INK); line(c, lx, -20, lx, ly, LW * 2, INK); line(c, lx, -20, lx, ly, LW, '#B9C2C8'); circ(c, lx, ly, 26, '#E8485A', LW * .8)


def _card(c, x, y, w, h, kind, t):
    rect(c, x, y, x + w, y + h, '#FFFFFF', LW * .5, r=12)
    if kind == 'cat':
        c.drawRect(skia.Rect(x + 10, y + 10, x + w - 10, y + h - 34), fp('#F2D4B8'))
        circ(c, x + w / 2, y + h / 2 - 6, 26, '#E0A23C', LW * .5)
        for sx in (-1, 1): poly(c, [(x + w / 2 + sx * 20, y + h / 2 - 22), (x + w / 2 + sx * 26, y + h / 2 - 44), (x + w / 2 + sx * 6, y + h / 2 - 30)], '#E0A23C', LW * .4)
        rect(c, x + w / 2 - 44, y + h / 2 + 4, x + w / 2 + 44, y + h - 36, '#C9A27A', LW * .4)
    elif kind == 'food':
        c.drawRect(skia.Rect(x + 10, y + 10, x + w - 10, y + h - 34), fp('#E6EDDA')); oval(c, x + w / 2 - 50, y + h / 2 - 20, x + w / 2 + 50, y + h / 2 + 20, '#F4EFE2', LW * .4)
        for k in range(3): circ(c, x + w / 2 - 24 + k * 24, y + h / 2 - 2, 10, ('#E8664A', '#9AC45A', '#F2C14E')[k], 0)
    elif kind == 'great':
        c.drawRect(skia.Rect(x + 10, y + 10, x + w - 10, y + h - 34), fp('#FFE7B0'))
        cx, cy = x + w / 2, y + h / 2 - 8; k = 1 + .08 * math.sin(t * 6)
        poly(c, [(cx + 34 * k * math.cos(math.pi / 5 * q - math.pi / 2) * (1 if q % 2 == 0 else .45), cy + 34 * k * math.sin(math.pi / 5 * q - math.pi / 2) * (1 if q % 2 == 0 else .45)) for q in range(10)], '#F2C14E', LW * .5)
        label(c, 'HA HA', x + w / 2, y + h - 40, 26, '#E8664A', font=MARKER, align='center', skew=0)
    elif kind == 'bad':
        c.drawRect(skia.Rect(x + 10, y + 10, x + w - 10, y + 50), fp('#C8323C')); label(c, 'BREAKING', x + w / 2, y + 42, 26, '#FFFFFF', font=MARKER, align='center', skew=0)
        poly(c, [(x + w / 2, y + 66), (x + w / 2 + 30, y + h - 46), (x + w / 2 - 30, y + h - 46)], '#F2C14E', LW * .4)
        label(c, '!', x + w / 2, y + h - 52, 34, INK, font=MARKER, align='center', skew=0)
    elif kind == 'storm':
        c.drawRect(skia.Rect(x + 10, y + 10, x + w - 10, y + h - 34), fp('#5A6070'))
        for (dx, r) in ((-24, 22), (0, 30), (26, 22)): c.drawCircle(x + w / 2 + dx, y + h / 2 - 14, r, fp('#9AA0B0'))
        poly(c, [(x + w / 2 + 4, y + h / 2), (x + w / 2 - 12, y + h / 2 + 24), (x + w / 2 + 2, y + h / 2 + 24), (x + w / 2 - 6, y + h / 2 + 44), (x + w / 2 + 18, y + h / 2 + 14), (x + w / 2 + 4, y + h / 2 + 14)], '#FFE27A', LW * .3)
    else:
        c.drawRect(skia.Rect(x + 10, y + 10, x + w - 10, y + h - 34), fp('#D9D6CF'))
        for k in range(2): line(c, x + 24, y + 30 + k * 26, x + w - 40 - k * 30, y + 30 + k * 26, 8, '#BDB9B0')
    line(c, x + 16, y + h - 24, x + 16 + (w - 60) * .4, y + h - 24, 5, '#C8C4B8')


def ic_feed(c, t, o):
    rect(c, -150, -270, 150, 270, '#2A2A34', LW * 1.2, r=34); scr = skia.Rect(-128, -236, 128, 236)
    c.drawRect(scr, fp('#F3EFE6' if o.get('mode', 'fun') != 'dark' else '#2E3446'))
    c.save(); c.clipRect(scr); h = 150; speed = float(o.get('speed', 120)); off = (t * speed) % h; base = int(t * speed // h)
    for j in range(5):
        idx = base + j; y = -236 - off + j * h + 6
        if o.get('mode') == 'dark': kind = ('bad', 'storm', 'bad', 'grey')[idx % 4]
        else: kind = 'great' if idx % 6 == 4 else ('cat', 'grey', 'food', 'grey', 'grey', 'grey')[idx % 6]
        _card(c, -118, y, 236, h - 12, kind, t)
    c.restore(); rect(c, -40, -258, 40, -246, '#14141C', 0, r=6)
    if o.get('glow', True): c.drawCircle(0, 0, 330, fp('#9AC8FF' if o.get('mode') != 'dark' else '#FF9A9A', 26, blur=40))


def ic_next_page(c, t, o):
    rect(c, -280, -230, 280, 230, '#F7F3E8', LW * 1.2, r=10); c.drawRect(skia.Rect(-268, -218, 268, -176), fp('#B9C8E0'))
    for k in range(3): circ(c, -240 + k * 26, -197, 8, ('#E8485A', '#F2C14E', '#5FCB72')[k], LW * .3)
    gone = o.get('gone'); c.save(); c.clipRect(skia.Rect(-268, -170, 268, 218))
    off = (t * 90) % 40 if gone else 0
    for k in range(8 if gone else 5): line(c, -230, -140 + k * 40 - off, 230 - (k * 37) % 140, -140 + k * 40 - off, 10, '#C8C4B8')
    a = 1 - min(1, max(0, o.get('since', 0) - .3) / .8) if gone else 1
    if a > 0:
        btn = skia.RRect.MakeRectXY(skia.Rect(-150, 100, 150, 180), 20, 20); c.drawRRect(btn, fp('#3F6E8C', 255 * a)); c.drawRRect(btn, ink(LW * .8, INK, 255 * a))
        label(c, 'NEXT PAGE ›', 0, 156, 46, '#FFFFFF', align='center', skew=0, alpha=a)
    c.restore()


def ic_spikes(c, t, o):
    rect(c, -280, -170, 280, 170, '#1F2A44', LW, r=18)
    for k in range(5): c.drawLine(-260, -120 + k * 60, 260, -120 + k * 60, ink(2, '#2E3C66'))
    p = skia.Path(); p.moveTo(-260, 40); since = o.get('since', 0); fire = o.get('fire', True)
    for i in range(1, 105):
        x = -260 + i * 5; y = 40 + 4 * math.sin(i * 1.7 + t * 3)
        if fire and 30 < i < 70 and since > (i - 30) * .03 and (i * 7) % 5 == 0: y = -120
        p.lineTo(x, y)
    c.drawPath(p, ink(6, '#F2B66D' if fire else '#7FB8E8'))


def ic_magnifier(c, t, o):
    c.save(); c.rotate(-20 + 6 * math.sin(t * 1.5))
    line(c, 70, 70, 200, 200, LW * 3.4, INK); line(c, 70, 70, 200, 200, LW * 2, '#8A5A36')
    circ(c, 0, 0, 120, '#DCEAF0', LW * 1.4); c.drawCircle(-40, -40, 30, fp('#FFFFFF', 180)); c.restore()
    label(c, '?', 0, 40, 120, '#3F6E8C', font=MARKER, align='center', skew=0)


def ic_stop_sign(c, t, o):
    pts = [(160 * math.cos(math.pi / 8 + k * math.pi / 4), 160 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    poly(c, pts, '#E8485A', LW * 1.3); poly(c, [(x * .86, y * .86) for x, y in pts], '#E8485A', LW * .5)
    line(c, 0, 160, 0, 300, LW * 2.2, '#8E8A90')
    label(c, o.get('text', 'STOP'), 0, 32, 96, '#FFFFFF', font=MARKER, align='center', skew=0)


ICONS.update(pigeon=ic_pigeon, skinner_box=ic_skinner_box, slot_machine=ic_slot_machine, feed=ic_feed, next_page=ic_next_page,
             spikes=ic_spikes, magnifier=ic_magnifier, stop_sign=ic_stop_sign)
