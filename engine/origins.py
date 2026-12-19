"""Where thoughts come from (Mental Tips, thinking series part 2, 25. 11. 2026): extra icons.

cassette      old tape with a hand-written label: "text" (label), "play": true (reels spin), "tint" (shell colour)
clown         inflatable punching clown (Bandura): "hit": seconds period of a wobble (default 1.6), "sad": true
visual_cliff  glass table over a drop, a baby crawling, mom's face on the far side: "mood" happy/scared,
              "crawl" 0-1 (how far the baby got), "level"/"to"/"dur" animate the crawl (0-100)
tree_layers   tree with roots / trunk / leaves, lit one by one: "level" 0-100 (0 roots .. 100 all), labels
              "labels": ["BELIEFS", "RULES", "THOUGHTS"]
tshirt        a loud T-shirt: "text" (print), "color"
puddle        a shiny puddle on the ground: "splash" true = ripple rings
report_card   school report: "grades": ["A", "A", "A", "B"], "ring": index of the grade to ring in red
"""
import math
import skia
from .kit import *
from .props import ICONS, _lv


def ic_cassette(c, t, o):
    shell = o.get('tint', '#3A3F55')
    rect(c, -250, -150, 250, 150, shell, LW, r=22)
    rect(c, -210, -120, 210, 20, '#F4EFE2', LW * .8, r=10)
    rect(c, -210, -120, 210, -88, o.get('stripe', '#E8485A'), 0, r=6)
    txt = o.get('text', 'AGE 7')
    label(c, txt, 0, -10, fit_size(txt, 70, 380, MARKER), INK, font=MARKER, align='center', skew=0)
    rect(c, -150, 40, 150, 120, shade(shell, .7), LW * .7, r=14)
    spin = t * 4 if o.get('play', True) else 0
    for sx in (-1, 1):
        circ(c, sx * 90, 80, 30, '#F4EFE2', LW * .7)
        for k in range(6):
            a = spin + k * math.pi / 3
            c.drawLine(sx * 90 + 10 * math.cos(a), 80 + 10 * math.sin(a), sx * 90 + 24 * math.cos(a), 80 + 24 * math.sin(a), ink(4))
    poly(c, [(-120, 150), (-90, 118), (90, 118), (120, 150)], shade(shell, .85), LW * .7)


def ic_clown(c, t, o):
    per = float(o.get('hit', 1.6)); ph = (t % per) / per
    ang = 18 * math.sin(ph * math.tau) * math.exp(-ph * 2.5)
    c.save(); c.translate(0, 190); c.rotate(ang); c.translate(0, -190)
    body = skia.Path(); body.moveTo(0, -250); body.cubicTo(140, -250, 170, 40, 150, 140); body.quadTo(0, 220, -150, 140)
    body.cubicTo(-170, 40, -140, -250, 0, -250); body.close(); shape(c, body, '#F4EFE2', LW)
    for i, col in enumerate(('#E8485A', '#5B8DD9', '#F2C14E')):
        circ(c, -60 + i * 60, 60, 24, col, LW * .6)
    circ(c, 0, -150, 80, '#FFFFFF', LW * .8)
    for sx in (-1, 1): circ(c, sx * 30, -170, 9, INK, 0)
    circ(c, 0, -140, 18, '#E8485A', LW * .6)
    m = skia.Path()
    if o.get('sad'): m.moveTo(-30, -100); m.quadTo(0, -120, 30, -100)
    else: m.moveTo(-34, -112); m.quadTo(0, -84, 34, -112)
    c.drawPath(m, ink(LW * .8, '#C0303F'))
    for sx in (-1, 1):
        hair = skia.Path(); hair.addCircle(sx * 82, -198, 30); shape(c, hair, '#E8485A', LW * .7)
    c.restore()
    oval(c, -170, 170, 170, 220, '#C9C2B2', LW * .8)


def ic_visual_cliff(c, t, o):
    mood = o.get('mood', 'happy')
    crawl = _lv(o) if 'level' in o else float(o.get('crawl', .4))
    # floor with a checker drop on the right half, glass top over it
    rect(c, -320, 20, 0, 140, '#D9B98C', LW)
    for i in range(4):
        for j in range(2):
            if (i + j) % 2: rect(c, -320 + i * 80, 20 + j * 60, -240 + i * 80, 80 + j * 60, '#B48A5A', 0)
    rect(c, 0, 120, 320, 240, '#D9B98C', LW)
    for i in range(4):
        if i % 2: rect(c, i * 80, 120, i * 80 + 80, 240, '#B48A5A', 0)
    c.drawRect(skia.Rect(0, 20, 320, 120), fp('#BFE3F2', 90))
    line(c, -320, 20, 320, 20, LW * .7, '#7FB3CC')
    for k in range(3): c.drawLine(40 + k * 90, 40, 70 + k * 90, 30, ink(4, '#FFFFFF', 200))
    # baby
    bx = -230 + crawl * 300; bob = 4 * math.sin(t * 8)
    oval(c, bx - 50, -40 + bob, bx + 40, 10 + bob, '#F2D16B', LW * .8)
    circ(c, bx + 50, -40 + bob, 34, '#F2D2B8', LW * .8)
    circ(c, bx + 60, -46 + bob, 5, INK, 0)
    for k, dx in enumerate((-30, 20)):
        lift = 8 * max(0, math.sin(t * 8 + k * 3))
        line(c, bx + dx, 8 + bob, bx + dx + 6, 20 - lift, LW * 1.4)
    # mom's face on the far side
    mx, my = 270, -150
    circ(c, mx, my, 70, '#F2D2B8', LW)
    hp = skia.Path(); hp.addArc(skia.Rect(mx - 74, my - 76, mx + 74, my + 60), 180, 180); shape(c, hp, '#9C7A4A', LW * .8)
    if mood == 'scared':
        for sx in (-1, 1): circ(c, mx + sx * 24, my + 4, 12, '#FFFFFF', LW * .5); circ(c, mx + sx * 24, my + 4, 5, INK, 0)
        for sx in (-1, 1): c.drawLine(mx + sx * 12, my - 36, mx + sx * 38, my - 24, ink(LW * .6))
        oval(c, mx - 14, my + 26, mx + 14, my + 52, INK, 0)
    else:
        for sx in (-1, 1):
            e = skia.Path(); e.moveTo(mx + sx * 24 - 12, my + 6); e.quadTo(mx + sx * 24, my - 6, mx + sx * 24 + 12, my + 6); c.drawPath(e, ink(LW * .6))
        m = skia.Path(); m.moveTo(mx - 26, my + 26); m.quadTo(mx, my + 52, mx + 26, my + 26); c.drawPath(m, ink(LW * .7))


def ic_tree_layers(c, t, o):
    lvl = _lv(o) * 100 if 'level' in o else 100
    labs = o.get('labels', ['BELIEFS', 'RULES', 'THOUGHTS'])
    lit = [lvl >= 10, lvl >= 45, lvl >= 80]
    dim = lambda col, on: col if on else shade(col, .55)
    line(c, -330, 60, 330, 60, LW * .8, '#6B5A48')
    for k, (dx, dy) in enumerate(((-150, 210), (-60, 240), (40, 230), (140, 200), (0, 170))):
        p = skia.Path(); p.moveTo(0, 60); p.cubicTo(dx * .3, 120, dx * .8, dy - 40, dx, dy)
        c.drawPath(p, ink(LW * (2.2 - k * .2), dim('#8A5A3A', lit[0])))
    tr = skia.Path(); tr.moveTo(-34, 60); tr.lineTo(-24, -110); tr.lineTo(24, -110); tr.lineTo(34, 60); tr.close()
    shape(c, tr, dim('#A8784E', lit[1]), LW)
    sw = 3 * math.sin(t * 1.8)
    for (x, y, r) in ((-110, -170, 80), (0, -230, 95), (110, -170, 80), (-50, -130, 70), (60, -130, 70)):
        circ(c, x + sw, y, r, dim('#8FAE7E', lit[2]), LW * .8)
    for i, (txt, yy) in enumerate(zip(labs, (180, -30, -250))):
        if not lit[i]: continue
        col = ('#F2C14E', '#F4EFE2', '#FFFFFF')[i]
        f = skia.Font(MARKER, 40); w = f.measureText(txt) + 36
        rect(c, 200, yy - 30, 200 + w, yy + 20, '#1F2A44', 0, r=12)
        label(c, txt, 218, yy + 8, 40, col, font=MARKER, skew=0)


def ic_tshirt(c, t, o):
    col = o.get('color', '#F2C14E')
    p = skia.Path(); p.moveTo(-90, -200); p.lineTo(-240, -120); p.lineTo(-190, -20); p.lineTo(-140, -50)
    p.lineTo(-140, 200); p.lineTo(140, 200); p.lineTo(140, -50); p.lineTo(190, -20); p.lineTo(240, -120)
    p.lineTo(90, -200); p.quadTo(0, -130, -90, -200); p.close(); shape(c, p, col, LW)
    txt = o.get('text', 'LOOK AT ME')
    lines = wrap(txt, 54, 250, MARKER)[:3]
    for i, ln in enumerate(lines):
        label(c, ln, 0, 10 + i * 62 - (len(lines) - 1) * 30, fit_size(ln, 54, 250, MARKER), '#E8485A', font=MARKER, align='center', skew=0)


def ic_puddle(c, t, o):
    p = skia.Path(); p.moveTo(-240, 0); p.cubicTo(-220, -60, -40, -70, 40, -50); p.cubicTo(160, -80, 260, -30, 230, 10)
    p.cubicTo(200, 60, -60, 70, -160, 50); p.cubicTo(-240, 40, -250, 20, -240, 0); p.close()
    shape(c, p, '#7FA8C9', LW * .8)
    c.drawLine(-120, -20, -40, -30, ink(6, '#FFFFFF', 200)); c.drawLine(60, -30, 120, -36, ink(5, '#FFFFFF', 160))
    if o.get('splash'):
        for k in range(3):
            a = ((t * .9 + k / 3) % 1)
            c.drawOval(skia.Rect(-60 - 180 * a, -10 - 30 * a, 60 + 180 * a, 10 + 30 * a), ink(4, '#FFFFFF', 220 * (1 - a)))


def ic_report_card(c, t, o):
    rect(c, -220, -260, 220, 260, '#FBF6EA', LW, r=10)
    rect(c, -220, -260, 220, -180, '#5B8DD9', LW * .7, r=10)
    label(c, o.get('title', 'REPORT CARD'), 0, -205, 48, '#FFFFFF', font=MARKER, align='center', skew=0)
    subj = o.get('subjects', ['MATH', 'READING', 'ART', 'SCIENCE'])
    grades = o.get('grades', ['A', 'A', 'A', 'B'])
    for i, (sj, g) in enumerate(zip(subj, grades)):
        y = -120 + i * 90
        label(c, sj, -180, y + 14, 40, INK, font=MARKER, skew=0)
        c.drawLine(-180, y + 30, 180, y + 30, ink(2, '#C9C2B2'))
        label(c, g, 140, y + 18, 60, '#1F2A44' if g != 'B' else '#C0303F', font=MARKER, align='center', skew=0)
        if o.get('ring') == i:
            k = min(1, max(0, (t - .3) / .5))
            c.drawArc(skia.Rect(100, y - 44, 180, y + 40), -90, 360 * k, False, ink(6, '#E8485A'))


ICONS.update(cassette=ic_cassette, clown=ic_clown, visual_cliff=ic_visual_cliff, tree_layers=ic_tree_layers,
             tshirt=ic_tshirt, puddle=ic_puddle, report_card=ic_report_card)
