"""Thoughts-not-facts episode (26. 11. 2026): courtroom set, owl judge, ficus (also holdable), THINK POSITIVE poster
with a sunflower (defense attorney), gavel. All original drawings in the channel ink style."""
import math
import skia
from .kit import *
from .props import ICONS, lerp_col
from . import sets as S
from .sets import SETS, window, AMBIENT

WOOD, WOOD_D, WOOD_L = '#8A5A36', '#6A4228', '#B07A4E'
OWL, OWL_D, OWL_L, ROBE = '#A07B5A', '#7E5C40', '#E9D7B8', '#2E2A3A'


def gavel(c, x, y, ang=0, s=1.0):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    line(c, 0, 0, 0, 150, 22, INK); line(c, 0, 0, 0, 150, 12, WOOD_L)
    rect(c, -70, -40, 70, 30, WOOD, LW, r=14); rect(c, -82, -44, -60, 34, WOOD_D, LW * .7, r=6); rect(c, 60, -44, 82, 34, WOOD_D, LW * .7, r=6)
    c.restore()


def ic_owl(c, t, o):
    """Owl judge. o: glasses (True), robe (colour), gavel (True), asleep (seconds after appearing, or True), bang (seconds after
    appearing: the gavel comes down), mood (calm / stern / surprised)."""
    since = o.get('since', t)
    sl = o.get('asleep'); asleep = sl is True or (isinstance(sl, (int, float)) and since >= sl)
    bob = 4 * math.sin(t * 1.8) if not asleep else 6 * math.sin(t * .9)
    tilt = 10 if asleep else 3 * math.sin(t * .7)
    robe = o.get('robe', ROBE)
    # body + robe
    body = skia.Path(); body.addOval(skia.Rect(-150, -60, 150, 230)); shape(c, body, OWL, LW)
    rb = skia.Path(); rb.moveTo(-150, 90); rb.cubicTo(-150, 20, -90, 0, 0, 40); rb.cubicTo(90, 0, 150, 20, 150, 90)
    rb.cubicTo(150, 170, 120, 230, 0, 232); rb.cubicTo(-120, 230, -150, 170, -150, 90); rb.close(); shape(c, rb, robe, LW)
    poly(c, [(-34, 36), (0, 110), (34, 36), (0, 54)], '#F4EFE2', LW * .7)
    for k in range(3): c.drawLine(-90 + k * 18, 120, -96 + k * 18, 210, ink(LW * .4, shade(robe, 1.35)))
    # wings / gavel
    bang = o.get('bang'); g_ang = -40
    if isinstance(bang, (int, float)) and o.get('gavel', True):
        d = since - bang
        if -0.5 < d < 0: g_ang = -40 - 30 * (1 - abs(d) / .5)
        elif 0 <= d < .25: g_ang = -70 + 110 * (d / .25)
        elif d >= .25: g_ang = 40 - 80 * min(1, (d - .25) / .5)
    if asleep: g_ang = 60
    c.save(); c.translate(0, bob)
    lw_ = skia.Path(); lw_.moveTo(-148, 40); lw_.cubicTo(-200, 90, -190, 170, -140, 190); lw_.cubicTo(-130, 130, -120, 80, -148, 40); lw_.close(); shape(c, lw_, OWL_D, LW * .8)
    if o.get('gavel', True):
        c.save(); c.translate(150, 90); c.rotate(g_ang); gavel(c, 0, -120, 0, .9)
        c.restore()
    rw = skia.Path(); rw.moveTo(148, 40); rw.cubicTo(200, 70, 210, 120, 160, 120); rw.cubicTo(150, 90, 150, 60, 148, 40); rw.close(); shape(c, rw, OWL_D, LW * .8)
    # head
    c.save(); c.translate(0, -60); c.rotate(tilt)
    hd = skia.Path(); hd.moveTo(-150, -40); hd.lineTo(-170, -190); hd.lineTo(-100, -130); hd.cubicTo(-40, -160, 40, -160, 100, -130)
    hd.lineTo(170, -190); hd.lineTo(150, -40); hd.cubicTo(150, 40, 80, 70, 0, 70); hd.cubicTo(-80, 70, -150, 40, -150, -40); hd.close(); shape(c, hd, OWL, LW)
    for sx in (-1, 1):
        oval(c, sx * 62 - 52, -96, sx * 62 + 52, 8, OWL_L, LW * .7)
        if asleep:
            p = skia.Path(); p.moveTo(sx * 62 - 30, -40); p.quadTo(sx * 62, -22, sx * 62 + 30, -40); c.drawPath(p, ink(LW * .8))
        else:
            blink = (t * .37) % 1 < .04
            if blink: line(c, sx * 62 - 28, -44, sx * 62 + 28, -44, LW * .8)
            else:
                surprised = o.get('mood') == 'surprised'; r = 30 if surprised else 26
                c.drawCircle(sx * 62, -44, r, fp('#F6E7B0')); c.drawCircle(sx * 62, -42, r * .55, fp(INK)); c.drawCircle(sx * 62 + 7, -50, 6, fp('#FFFFFF'))
                c.drawCircle(sx * 62, -44, r, ink(LW * .6))
            if o.get('mood') == 'stern' and not asleep:
                line(c, sx * 62 - 34, -88 + (8 if sx < 0 else 0), sx * 62 + 34, -88 + (0 if sx < 0 else 8), LW * .8)
    poly(c, [(-16, -10), (16, -10), (0, 26)], '#E8A23A', LW * .7)
    if o.get('glasses', True):
        for sx in (-1, 1):
            g = skia.Path(); g.addCircle(sx * 62, -30, 40); c.drawPath(g, ink(LW * .7, '#2B2B33'))
        line(c, -22, -34, 22, -34, LW * .6, '#2B2B33')
    c.restore(); c.restore()
    if asleep:
        k = (since * .6) % 1
        for i in range(3):
            u = (k + i / 3) % 1; label(c, 'z', 150 + u * 120, -240 - u * 160, 50 + 30 * u, '#F6EBD9', font=MARKER, align='center', alpha=1 - u, stroke=6)


def ic_ficus(c, t, o):
    """A big potted ficus. Pot sits at the origin; leaves rise high (held in front of Leo it hides his face: the joke).
    o: sway (True), size."""
    sw = 4 * math.sin(t * 1.3) if o.get('sway', True) else 0
    pot = skia.Path(); pot.moveTo(-150, -40); pot.lineTo(150, -40); pot.lineTo(116, 190); pot.lineTo(-116, 190); pot.close(); shape(c, pot, '#C8775A', LW)
    rect(c, -168, -70, 168, -30, '#B5654A', LW, r=8)
    c.save(); c.rotate(sw * .5)
    tr = skia.Path(); tr.moveTo(-10, -60); tr.cubicTo(-30, -400, 40, -700, 0, -1100); c.drawPath(tr, ink(34, INK)); c.drawPath(tr, ink(20, '#7A5A3E'))
    for (bx, by, ex, ey) in ((0, -500, -260, -760), (10, -650, 280, -900), (-5, -850, -220, -1150), (5, -950, 240, -1250)):
        b = skia.Path(); b.moveTo(bx, by); b.quadTo((bx + ex) / 2, by - 40, ex, ey); c.drawPath(b, ink(18, INK)); c.drawPath(b, ink(8, '#7A5A3E'))
    greens = ('#4E8A5E', '#5E9C68', '#3F7650', '#6BAA72')
    import random
    rnd = random.Random(7)
    clumps = [(0, -1150, 330), (-240, -880, 300), (250, -1000, 300), (-200, -1220, 260), (230, -1300, 250), (0, -1450, 260), (-60, -700, 240), (120, -760, 230)]
    for (cx, cy, r) in clumps:
        for _ in range(16):
            a = rnd.uniform(0, math.tau); d = rnd.uniform(0, r * .8); lx, ly = cx + math.cos(a) * d, cy + math.sin(a) * d * .8
            rot = math.degrees(a) + rnd.uniform(-30, 30) + sw * 2
            c.save(); c.translate(lx, ly); c.rotate(rot)
            lf = skia.Path(); lf.moveTo(0, 0); lf.cubicTo(30, -40, 110, -40, 140, 0); lf.cubicTo(110, 40, 30, 40, 0, 0); lf.close()
            shape(c, lf, greens[rnd.randrange(4)], LW * .7); c.drawLine(10, 0, 120, 0, ink(LW * .35, '#2F5A3C'))
            c.restore()
    c.restore()


def ic_poster_positive(c, t, o):
    """Motivational poster on an easel, "THINK POSITIVE" in gold, a grinning sunflower. o: text, exit (seconds after appearing:
    it slides away to the right), wobble."""
    since = o.get('since', t); ex = o.get('exit'); dx = 0
    if isinstance(ex, (int, float)) and since > ex: dx = 1600 * ((since - ex) / 1.6) ** 2
    c.save(); c.translate(dx, 0); c.rotate(2 * math.sin(t * 2.1) if o.get('wobble', True) else 0)
    for (a, b) in ((-150, -230), (150, 230)): line(c, a, 200, b, 520, 18, INK); line(c, a, 200, b, 520, 9, WOOD_L)
    line(c, 0, 200, 0, 520, 18, INK); line(c, 0, 200, 0, 520, 9, WOOD)
    rect(c, -300, -440, 300, 260, '#2E2A3A', LW * 1.2, r=10); rect(c, -270, -410, 270, 230, '#3B3550', LW * .5, r=6)
    for k in range(14):
        a = k / 14 * math.tau + t * .2; c.drawLine(math.cos(a) * 60, -230 + math.sin(a) * 60, math.cos(a) * 240, -230 + math.sin(a) * 240, ink(10, '#4A4466', 160))
    # sunflower
    for k in range(12):
        a = k / 12 * math.tau; c.save(); c.translate(0, -240); c.rotate(math.degrees(a))
        pt = skia.Path(); pt.moveTo(0, 0); pt.cubicTo(20, -50, 20, -100, 0, -130); pt.cubicTo(-20, -100, -20, -50, 0, 0); pt.close(); shape(c, pt, '#F2C14E', LW * .7); c.restore()
    circ(c, 0, -240, 62, '#8A5A36', LW)
    for sx in (-1, 1): c.drawCircle(sx * 22, -254, 7, fp(INK))
    m = skia.Path(); m.moveTo(-30, -226); m.quadTo(0, -196, 30, -226); c.drawPath(m, ink(LW * .7))
    words = (o.get('text') or 'THINK POSITIVE').split()
    for i, w_ in enumerate(words[:2]): label(c, w_, 0, -20 + i * 110, fit_size(w_, 96, 500), '#E8C15A', font=MARKER, align='center', skew=0, stroke=6)
    c.restore()


def ic_gavel(c, t, o): gavel(c, 0, -40, -30)


ICONS.update(owl=ic_owl, ficus=ic_ficus, poster_positive=ic_poster_positive, gavel=ic_gavel)


def ic_rock(c, t, o):
    """A thought that hardens with repetition. level 0-100 (+ to/dur): 0 = a pale thin thought bubble, 100 = a heavy stone
    slab with the words carved in. o: text."""
    from .props import _lv
    k = _lv(o) if 'level' in o else 1.0; txt = o.get('text', '')
    if k < .5:  # thought bubble, getting bolder
        a = int(110 + 290 * k); w_ = LW * (.4 + 1.6 * k)
        b = skia.Path(); b.addRRect(skia.RRect.MakeRectXY(skia.Rect(-300, -150, 300, 130), 120, 120))
        c.drawPath(b, fp('#FFFFFF', min(255, a))); c.drawPath(b, ink(w_, INK, min(255, a)))
        for (x, y, r) in ((-210, 170, 26), (-250, 220, 14)): c.drawCircle(x, y, r, fp('#FFFFFF', min(255, a))); c.drawCircle(x, y, r, ink(w_ * .8, INK, min(255, a)))
        col = INK; fw = 1.0
    else:  # stone slab
        u = (k - .5) * 2; grey = lerp_col('#B9B4AA', '#7E7A74', u)
        st = skia.Path(); st.moveTo(-320, -120); st.cubicTo(-300, -190, 280, -200, 320, -130); st.cubicTo(350, -40, 340, 90, 300, 150)
        st.cubicTo(150, 190, -160, 195, -300, 150); st.cubicTo(-345, 80, -350, -40, -320, -120); st.close()
        c.drawOval(skia.Rect(-330, 150, 330, 215), fp((0, 0, 0), int(60 + 60 * u), blur=12)); shape(c, st, grey, LW * 1.2)
        c.save(); c.clipPath(st, doAntiAlias=True); sh_ = skia.Path(st); sh_.offset(30, 34)
        c.drawPath(skia.Op(st, sh_, skia.PathOp.kDifference_PathOp), fp(shade(grey, .78))); c.restore()
        for (x0, y0, x1, y1) in ((-250, -60, -200, 10), (220, 60, 260, 120), (180, -140, 230, -100)): line(c, x0, y0, x1, y1, LW * .5, shade(grey, .6))
        col = '#3A3632'; fw = 1.0
    words = txt.split(); h_ = (len(words) + 1) // 2; lines_ = [' '.join(words[:h_]), ' '.join(words[h_:])] if len(words) > 3 else [txt]
    for i, ln in enumerate([l for l in lines_ if l]):
        label(c, ln, 0, -10 + i * 80 - (40 if len(lines_) > 1 else 0) + 20, fit_size(ln, 74, 520), col, font=MARKER, align='center', skew=0)


def ic_trail(c, t, o):
    """A path worn into grass by walking: level 0 = untouched meadow, 100 = a clear dirt road. o: walker (True)."""
    from .props import _lv
    k = _lv(o) if 'level' in o else 1.0
    g = skia.Path(); g.addRRect(skia.RRect.MakeRectXY(skia.Rect(-380, -220, 380, 220), 60, 60)); shape(c, g, '#8FB57A', LW)
    c.save(); c.clipPath(g, doAntiAlias=True)
    import random
    rnd = random.Random(3)
    rd = skia.Path(); rd.moveTo(-60, 230); rd.cubicTo(-120, 80, 140, 20, 40, -100); rd.cubicTo(-10, -170, 60, -220, 80, -240)
    c.drawPath(rd, ink(30 + 120 * k, '#C9A27A', int(40 + 215 * k)))
    if k > .6: c.drawPath(rd, ink(6, shade('#C9A27A', .8), int(255 * (k - .6) / .4)))
    for _ in range(70):
        x, y = rnd.uniform(-370, 370), rnd.uniform(-210, 210); line(c, x, y, x + rnd.uniform(-6, 6), y - 18, 4, '#5E8C52')
    c.restore(); c.drawPath(g, ink(LW))
    if o.get('walker', True):  # little footprints walking up the path
        n = int(2 + 6 * k)
        for i in range(n):
            u = i / 8; x = -60 + (40 + 60) * u + 30 * math.sin(u * 6); y = 200 - 420 * u
            c.drawOval(skia.Rect(x - 10 + (i % 2) * 22, y - 14, x + 4 + (i % 2) * 22, y + 8), fp('#6A4E36', 200))


ICONS.update(rock=ic_rock, trail=ic_trail)


def set_courtroom(c, o):
    """Courtroom inside the head: dark wood panels, tall windows, a high judge's bench (owl sits on it as a prop at
    x 960, y ~470), a witness stand left, defendant table right, pendant lamps. Keys: time (dusk default), wall, jury (0..12:
    a jury box on the left instead of the witness stand, 16. 12.)."""
    time = o.get('time', 'dusk')
    wall = o.get('wall', '#5E4A6A')
    c.drawRect(skia.Rect(-900, -600, W + 900, 860), fp(wall))
    for i in range(-6, 18):  # vertical wood panels
        x = i * 160; rect(c, x + 10, 300, x + 150, 840, shade(WOOD, .9 if i % 2 else 1.0), LW * .5, r=4)
    line(c, -900, 300, W + 900, 300, LW); c.drawRect(skia.Rect(-900, 282, W + 900, 300), fp(WOOD_D))
    win1 = window(c, 150, -60, 450, 240, time, frame=WOOD_D, seed=3, curtains=None)
    win2 = window(c, 1470, -60, 1770, 240, time, frame=WOOD_D, seed=8, curtains=None)
    if o.get('scales', True):  # 13. 12. (Hranice 1953, his 12. 12. "kulisy nesedí do roku 1953"): scales=0 = a plain wall, no medallion
        circ(c, 960, 60, 120, '#C9A04A', LW); circ(c, 960, 60, 90, '#E3C27A', LW * .6)
        sc = skia.Path(); sc.moveTo(900, 40); sc.lineTo(1020, 40); c.drawPath(sc, ink(LW * .7)); line(c, 960, 10, 960, 110, LW * .7)
        for sx in (-1, 1): oval(c, 960 + sx * 60 - 22, 60, 960 + sx * 60 + 22, 80, '#C9A04A', LW * .6)
    # judge bench
    rect(c, 640, 560, 1280, 860, WOOD, LW * 1.2, r=6); rect(c, 610, 530, 1310, 572, WOOD_L, LW, r=6)
    for k in range(3): rect(c, 680 + k * 200, 610, 840 + k * 200, 820, shade(WOOD, .88), LW * .5, r=6)
    # floor
    c.drawRect(skia.Rect(-900, 860, W + 900, H + 600), fp('#7A5236'))
    for j in range(6): c.drawLine(-900, 880 + j * 46, W + 900, 880 + j * 46, ink(3, '#6A4630'))
    line(c, -900, 860, W + 900, 860, LW)
    nj = int(o.get('jury', 0) or 0) if __import__('os').environ.get('RM_JURY_OLD') != '1' else 0
    if nj > 0:
        # 16. 12. 2026 (tempelhof78 rows "twelve West Berliners are sworn in", his 10:06 "nebudeme pouštět něco, co víme že
        # umíme líp"): jury=N (1..12) = a jury box on the left instead of the witness stand: two rows of seated jurors behind
        # a wooden rail, the back row raised. Heads and shoulders only (the rail hides the rest), each a different
        # hair / coat colour. RM_JURY_OLD=1 = the key is ignored.
        import random as _rnd
        rj = _rnd.Random(int(o.get('seed', 12)))
        rect(c, -120, 640, 600, 700, shade(WOOD, .8), LW * .6, r=6)  # raised back step
        rows_ = [(670, min(nj, 6)), (745, max(0, nj - 6))]
        if __import__('os').environ.get('RM_JURYFIG_OLD') != '1':
            # 16. 12. 2026 (tempelhof78 act 3, "jurors are simple heads like the cabin passengers"): each juror is a drawn bold
            # figure (kit.draw_char, 240 px/m like the set) with its own face (faces.json juror78_1..12), sex, hair, coat,
            # some with glasses or a beard, turned 3/4 to the bench; the box rail hides them below the chest. Back row raised.
            # RM_JURYFIG_OLD=1 = the round heads below.
            from . import kit as _K
            M_ = [('muz_a', 'sako', 'plesh', '#3A3A3A', '#9A9088', None, True), ('zena_a', 'kostym', 'trvala', '#7A4A3A', '#C99A4E', None, False),
                  ('muz_a', 'bunda', 'kratke', '#4A5A3A', '#5A3A22', 'kratky', False), ('zena_a', 'halenka', 'mikada', '#2E5A8A', '#2A1E16', None, True),
                  ('muz_a', 'sako', 'kratke', '#6A5A4A', '#D8D0C0', None, False), ('zena_a', 'kabat_d', 'trvala', '#8A3A3A', '#9A9088', None, False),
                  ('muz_a', 'kozeny', 'kratke', '#4A3A2E', '#2A1E16', 'strniste', False), ('muz_a', 'sako', 'plesh', '#2E3A4F', '#5A3A22', None, False),
                  ('zena_a', 'kostym', 'mikada', '#5A6A4A', '#8A5A2E', None, False), ('muz_a', 'bunda', 'kratke', '#7A6A4A', '#3A3A3A', None, True),
                  ('zena_a', 'halenka', 'trvala', '#A8783A', '#5A3A22', None, False), ('muz_a', 'sako', 'kratke', '#5A3A4A', '#C99A4E', 'plnovous', False)]
            k_all = 0; c.save(); c.clipRect(skia.Rect(-900, -600, 700, 790))  # the box rail hides them below the chest
            for (hy, n) in rows_:
                hy_ = hy - 50  # head centre: seated, the head ~1.25 m over the box floor
                for k in range(n):
                    ch_, co_, hd_, cl_, hr_, bd_, gl_ = M_[k_all % 12]
                    sp_ = {'char': ch_, 'coat': co_, 'hairdo': hd_, 'colors': {'cloth': cl_, 'hair': hr_}, 'rig': 'adult', 'skin': 'light',
                           'look': 'bold', 'face_id': f'juror78_{k_all % 12 + 1}'}
                    if bd_: sp_['beard'] = bd_
                    if gl_: sp_['glasses'] = True
                    hgt_ = (1.64 if ch_ == 'zena_a' else 1.76) * 240.0; s_ = hgt_ / _K.fig_px(sp_)
                    hx_ = 20 + k * 96 + (44 if hy == 745 else 0)
                    _K.draw_char(c, hx_, hy_ + hgt_ - .13 * 240, s_, sp_, face=.45, eyes='dot', mouth='flat')
                    k_all += 1
            c.restore(); rows_ = []
        for (hy, n) in rows_:
            for k in range(n):
                hx_ = 20 + k * 92 + (30 if hy == 745 else 0)
                coat = rj.choice(['#4A5A6A', '#6A4A3A', '#3A4A3A', '#7A6A4A', '#2E3A4F', '#5A3A4A', '#6A6A62', '#8A5A3A'])
                hair = rj.choice(['#2A1E16', '#5A3A22', '#8A5A2E', '#C99A4E', '#3A3A3A', '#9A9088', '#D8D0C0'])
                skin = rj.choice(['#F1C9A5', '#E8B890', '#F6D5B8', '#D9A07A'])
                rect(c, hx_ - 40, hy + 30, hx_ + 40, hy + 110, coat, LW * .5, r=26)
                c.drawCircle(hx_, hy, 27, fp(skin)); c.drawCircle(hx_, hy, 27, ink(LW * .45))
                hp = skia.Path(); hp.addArc(skia.Rect(hx_ - 27, hy - 27, hx_ + 27, hy + 27), 165, 210); hp.close(); shape(c, hp, hair, LW * .4)
        rect(c, -80, 800, 620, 1000, WOOD, LW, r=6); rect(c, -100, 780, 640, 816, WOOD_L, LW, r=6)  # the box's front rail
        for k in range(4): rect(c, -40 + k * 170, 840, 90 + k * 170, 980, shade(WOOD, .88), LW * .4, r=6)
    else:
        rect(c, -60, 760, 360, 1000, WOOD, LW, r=6); rect(c, -80, 740, 380, 776, WOOD_L, LW, r=6)  # witness stand
    rect(c, 1500, 860, 1980, 900, WOOD_L, LW, r=6); line(c, 1540, 900, 1540, 1040, 16, INK); line(c, 1940, 900, 1940, 1040, 16, INK)  # table
    for x in (380, 1540):
        c.drawLine(x, -600, x, -40, ink(4, INK)); pp = skia.Path(); pp.moveTo(x - 70, 0); pp.cubicTo(x - 60, -70, x + 60, -70, x + 70, 0); pp.close(); shape(c, pp, '#2E3A4F', LW * .9)
        oval(c, x - 22, -12, x + 22, 12, '#FFF3C8', LW * .5)
    lit = [('path', win1, .7, 12), ('path', win2, .7, 12), ('pool', 380, 200, 480, .7), ('pool', 1540, 200, 480, .7), ('pool', 960, 520, 600, .8)]
    return dict(floor=1040, ambient=AMBIENT.get(time, AMBIENT['dusk']), windows=[(150, -60, 450, 240), (1470, -60, 1770, 240)], lights=lit,
                bulbs=[(380, 0, 220, '#FFD98A', 80), (1540, 0, 220, '#FFD98A', 80)], spots=[(300, 1040), (960, 1040), (1700, 1040)], seat=905)


from . import look as LK  # noqa: E402  (wrap the new set like the others: grain + dressing)
SETS['courtroom'] = LK._with_extras('courtroom', set_courtroom)
LK.FLOORS['courtroom'] = 1040
S.SEATS['courtroom'] = 905
