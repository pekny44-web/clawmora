"""Build-a-new-belief episode (27. 11. 2026): belief meter (icon + kind "meter"), positive data log notebook (+ bin),
old-belief lawyer (raven in a suit), giant filing cabinet vs. an empty desk (with icons in "versus"), park dog with a stick,
a path worn into grass (icon + kind "grass_path"), a message bubble with no phone. All original drawings in the channel ink style.

Timed changes inside an icon: "keys": [{"at": "word", "to": 45, "dur": .8, "style": "drop"}, ...]. Every "at" (and
"strike", "rewrite.at", "lost.at", "drop_at") is a spoken word of the shot (or seconds from the shot start). They are
resolved when the shot is built (absolute times "T"), so they work in icons, props, holding_opts, icon_opts, versus sides.
Popular sounds are added by themselves: bubble_pop on a message, scribble while writing, soft_hit on a meter drop,
paper on a drawer, whoosh_air on the lost compliment, dog_far for a dog in the park."""
import math, random
import skia
from .kit import *
from .fx import poplabel
from .props import ICONS, lerp_col
from . import shots as SH
from . import look as LK

PAPER, PAPER_D, LINE_B = '#FBF6EA', '#E9DFC8', '#9DB8D8'


# ---------------------------------------------------------------- timed keys
def _keyed(o, t, start, field='to'):
    """Value of a numeric track: starts at `start`, each key moves it to key[field] from its time T over dur."""
    v = start; keys = sorted([k for k in o.get('keys', []) if field in k], key=lambda k: k.get('T', 0))
    for k in keys:
        T = k.get('T')
        if T is None: T = t - o.get('since', 0) + k.get('after', 0)
        if t < T: break
        d = float(k.get('dur', {'drop': .7, 'grow': 3.0}.get(k.get('style'), 1.2))); u = min(1.0, (t - T) / max(d, .01)); a, b = v, float(k[field])
        st = k.get('style', 'ease')
        if st == 'drop':  # falls like a stone: accelerate, hit, small bounce
            if u < .55: v = lerp(a, b, (u / .55) ** 2)
            else: w = (u - .55) / .45; v = b + (a - b) * .07 * math.exp(-4 * w) * abs(math.sin(w * math.pi * 2.2))
        elif st == 'grow': v = lerp(a, b, ease(u))
        elif st == 'linear': v = lerp(a, b, u)
        else: v = lerp(a, b, back(u, 1.3) if abs(b - a) < 25 else ease_out(u))
    return v


def _state(o, t, field, start):
    """Latest discrete state (mood, pose) set by a key whose T has passed."""
    v = start
    for k in sorted(o.get('keys', []), key=lambda k: k.get('T', 0)):
        if field in k and (k.get('T') is None or t >= k['T']): v = k[field]
    return v


def _since_T(t, T): return None if T is None else t - T


# ---------------------------------------------------------------- belief meter
def ic_belief_meter(c, t, o):
    c.save(); c.translate(0, 70); c.scale(.6, .6); _meter(c, t, o); c.restore()


def _meter(c, t, o):
    """A tall gauge 0-100 with the number on top. o: level (start), keys (to/dur/style drop|grow|ease|linear), title (text
    on the tube, e.g. NEW / OLD), color (fill; default goes lavender -> gold with the value), stone (True: a stone icon
    rides the top of a drop)."""
    v = max(0.0, min(100.0, _keyed(o, t, float(o.get('level', 50)))))
    k = v / 100; col = o.get('color') or (lerp_col('#E5261F', '#F28C28', k / .5) if k < .5 else lerp_col('#F28C28', '#F2C14E', (k - .5) / .5))  # red -> orange -> gold
    x0, x1, y0, y1 = -90, 90, -330, 250
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x0 + 14, y0 + 20, x1 + 14, y1 + 20), 70, 70), fp((0, 0, 0), 45, blur=14))
    tube = skia.Path(); tube.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), 70, 70)); shape(c, tube, '#F4EFE2', LW * 1.2)
    c.save(); c.clipPath(tube, doAntiAlias=True)
    top = y1 - (y1 - y0) * k
    c.drawRect(skia.Rect(x0, top, x1, y1), fp(col))
    c.drawRect(skia.Rect(x0, top, x0 + 40, y1), fp(shade(col, 1.18)))  # glossy left strip
    if 2 < v < 98:
        wv = skia.Path(); wv.moveTo(x0, top)
        for i in range(13): xx = x0 + i * 15; wv.lineTo(xx, top + 5 * math.sin(t * 5 + i * .9))
        wv.lineTo(x1, top); c.drawPath(wv, ink(5, shade(col, .8)))
    for i in range(1, 10):  # ticks
        yy = y1 - (y1 - y0) * i / 10; c.drawLine(x1 - (44 if i == 5 else 26), yy, x1 - 4, yy, ink(4 if i == 5 else 3, INK, 150))
    c.restore(); c.drawPath(tube, ink(LW * 1.2))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x0 + 18, y0 + 30, x0 + 34, y0 + 170), 8, 8), fp('#FFFFFF', 150))
    ttl = o.get('title')
    if ttl:
        c.save(); c.translate(0, (y0 + y1) / 2 + 40); c.rotate(-90)
        label(c, ttl, 0, 20, fit_size(ttl, 64, 470, MARKER), INK if k < .55 else '#3A2A10', font=MARKER, align='center', skew=0, alpha=.75); c.restore()
    s_ = str(int(round(v)))
    label(c, s_, 0, y0 - 40, 150, shade(col, .92), font=MARKER, align='center', skew=0, stroke=16)
    if o.get('stone'):  # a stone sits on top of the falling liquid
        st = skia.Path(); st.moveTo(-60, top - 6); st.cubicTo(-70, top - 70, 50, top - 86, 64, top - 20); st.cubicTo(66, top, -50, top + 4, -60, top - 6); st.close()
        shape(c, st, '#9A958C', LW); c.drawLine(-20, top - 52, 10, top - 40, ink(4, '#6E6A63'))


# ---------------------------------------------------------------- notebook + bin
def _pen(c, x, y, ang=-35, s=1.0):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    poly(c, [(0, 0), (16, -18), (16, -190), (-16, -190), (-16, -18)], '#2F6B9A', LW * .8)
    poly(c, [(0, 0), (9, -12), (-9, -12)], INK, 0); rect(c, -16, -190, 16, -160, '#C9A04A', LW * .6, r=4); c.restore()


def ic_notebook(c, t, o):
    c.save(); c.translate(0, 55); c.scale(.92, .92); _notebook(c, t, o); c.restore()


def _notebook(c, t, o):
    """Open lined notebook, "Day N" header, entries written word by word. o: day (3 / "Day 3"), title (header text instead),
    lines [{"text", "at", "dur" (s to write), "strike" (word: crossed out), "rewrite": {"text", "at"}}], pen (True),
    over_bin (True: tilted over a bin), held (set by holding: drawn simple, no text)."""
    if o.get('over_bin'):
        c.save(); c.translate(0, 70); c.scale(.66, .66); c.save(); c.translate(0, 300); ic_bin(c, t, dict(o, n=o.get('bin_n', 3), keys=[])); c.restore(); c.save(); c.translate(0, -200); c.rotate(-8)
    W_, H_ = 300, 230
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-W_ - 18 + 12, -H_ - 12 + 18, W_ + 18 + 12, H_ + 16 + 18), 26, 26), fp((0, 0, 0), 50, blur=14))
    rect(c, -W_ - 18, -H_ - 12, W_ + 18, H_ + 16, o.get('cover', '#3E7C6B'), LW, r=24)
    for sx in (-1, 1):
        pg = skia.Path(); pg.moveTo(0, -H_ + 6); pg.cubicTo(sx * 90, -H_ - 18, sx * 200, -H_ - 4, sx * W_, -H_ + 2); pg.lineTo(sx * W_, H_); pg.cubicTo(sx * 200, H_ - 8, sx * 90, H_ - 16, 0, H_ + 4); pg.close()
        shape(c, pg, PAPER, LW * .8)
        c.save(); c.clipPath(pg, doAntiAlias=True)
        for i in range(8): c.drawLine(sx * 22, -H_ + 70 + i * 50, sx * (W_ - 12), -H_ + 70 + i * 50, ink(2.5, LINE_B, 180))
        c.drawLine(sx * 46, -H_, sx * 46, H_, ink(2.5, '#E8A0A0', 170)) if sx < 0 else None
        c.drawRect(skia.Rect(-14 if sx > 0 else -2, -H_, 2 if sx < 0 else 14, H_), fp((0, 0, 0), 30, blur=6))
        c.restore()
    for k in range(5): c.drawCircle(0, -H_ + 50 + k * 92, 9, fp('#C9C2B2')); c.drawCircle(0, -H_ + 50 + k * 92, 9, ink(3))
    if o.get('held'):  # small in the hands: squiggles only
        for i in range(4):
            for sx in (-1, 1): c.drawLine(sx * 60, -H_ + 64 + i * 50, sx * (60 + 160 - 30 * (i % 2)), -H_ + 64 + i * 50, ink(10, '#4A5A80'))
        if o.get('over_bin'): c.restore(); c.restore()
        return
    day = o.get('day'); head = o.get('title') or (day if isinstance(day, str) else f"Day {day}" if day is not None else None)
    if head: label(c, head, -W_ / 2 - 6, -H_ + 52, fit_size(head, 58, W_ - 80, KALAM), '#C8242C', font=KALAM, align='center', skew=-0.08)
    # entries: line slots on the left page under the header, then the right page; long entries wrap onto more lines
    slots = [(-W_ + 60, -H_ + 120 + i * 50, W_ - 80) for i in range(int(o.get('left_lines', 3)))] + [(30, -H_ + 70 + i * 50, W_ - 50) for i in range(8)]
    SZ = float(o.get('size', 42)); pen_at = None; si = 0

    def write(txt, T, dur, colr_):
        nonlocal si, pen_at
        words = txt.split(); nl = int(o.get('left_lines', 3))

        def rows_from(i0):
            rows = []; cur = ''
            for w in words:  # greedy wrap into the slots it will use
                mw = slots[min(i0 + len(rows), len(slots) - 1)][2]
                if cur and text_w(cur + ' ' + w, SZ, KALAM) > mw: rows.append(cur); cur = w
                else: cur = (cur + ' ' + w).strip()
            return rows + ([cur] if cur else [])
        rows = rows_from(si)
        if si < nl < si + len(rows): si = nl; rows = rows_from(si)  # an entry never breaks across the spine
        used = []; first = si
        for r_ in rows:
            if si >= len(slots): break
            used.append((slots[si], r_)); si += 1
        if T is None or t < T: return used, first
        u = min(1.0, (t - T) / dur); n = len(words) if u >= 1 else int(len(words) * u) + 1; left = n
        for (x, y, mw), r_ in used:
            ws = r_.split(); k = min(left, len(ws)); left -= k
            if k <= 0: break
            sh_ = ' '.join(ws[:k]); sz = min(SZ, fit_size(r_, SZ, mw, KALAM)); label(c, sh_, x, y, sz, colr_, font=KALAM, align='left', skew=-0.06)
            if u < 1: pen_at = (x + text_w(sh_, sz, KALAM), y)
        return used, first
    for ln in o.get('lines', []):
        if si >= len(slots): break
        txt = ln.get('text', ''); T = ln.get('T', t - o.get('since', 0)); dur = float(ln.get('dur', max(.6, .32 * len(txt.split()))))
        used, _f = write(txt, T, dur, '#2C3E6B')
        sT = ln.get('strike_T')
        if sT is not None and t >= sT:
            for j, ((x, y, mw), r_) in enumerate(used):
                sz = min(SZ, fit_size(r_, SZ, mw, KALAM)); u = min(1.0, max(0.0, (t - sT) / .45 * len(used) - j)); w_ = text_w(r_, sz, KALAM) * u
                if u <= 0: continue
                p = skia.Path(); p.moveTo(x - 6, y - sz * .32); p.cubicTo(x + w_ * .3, y - sz * .42, x + w_ * .7, y - sz * .2, x + w_ + 6, y - sz * .34); c.drawPath(p, ink(6, '#C8242C'))
                if u < 1: pen_at = (x + w_, y - sz * .3)
        rw = ln.get('rewrite')
        if rw and rw.get('T') is not None and t >= rw['T']:
            ws = rw.get('text', '').split(); write(rw.get('text', ''), rw['T'], float(rw.get('dur', max(.6, .32 * len(ws)))), '#2E7D5B')
    if o.get('pen', True):
        if pen_at: _pen(c, pen_at[0] + 4, pen_at[1] - 6 + 4 * math.sin(t * 22), -35)
        else: _pen(c, W_ - 30, H_ - 10, -20, .9)
    if o.get('over_bin'): c.restore(); c.restore()


def ic_bin(c, t, o):
    """Wastebasket with crumpled paper balls. o: n (balls already in), drop_T / drop (word): one more ball falls in,
    label (text on the bin)."""
    rnd = random.Random(5)
    n = int(o.get('n', 3)); dT = o.get('drop_T')
    for i in range(min(n, 6)):  # balls peeking out of the top
        bx = -80 + i * 36 + rnd.uniform(-8, 8); by = -150 - (i % 2) * 18; _ball(c, bx, by, 34)
    bp = skia.Path(); bp.moveTo(-150, -150); bp.lineTo(150, -150); bp.lineTo(118, 170); bp.cubicTo(60, 186, -60, 186, -118, 170); bp.close()
    shape(c, bp, o.get('color', '#7E8C9A'), LW * 1.1)
    c.save(); c.clipPath(bp, doAntiAlias=True)
    for k in range(7): x = -130 + k * 44; c.drawLine(x, -150, x * .8, 180, ink(4, shade(o.get('color', '#7E8C9A'), .78)))
    c.restore(); rect(c, -164, -170, 164, -140, shade(o.get('color', '#7E8C9A'), 1.15), LW, r=12)
    if o.get('label'): label(c, o['label'], 0, 40, fit_size(o['label'], 54, 220, MARKER), '#FFFFFF', font=MARKER, align='center', skew=0, stroke=8)
    if dT is not None and t >= dT:
        u = min(1.0, (t - dT) / .6); y = lerp(-620, -150, u * u)
        if u < 1: _ball(c, 10 * math.sin(u * 7), y, 40, rot=u * 400)


def _ball(c, x, y, r, rot=0):
    c.save(); c.translate(x, y); c.rotate(rot); p = skia.Path(); rnd = random.Random(int(r * 7))
    for i in range(10):
        a = i / 10 * math.tau; rr = r * rnd.uniform(.82, 1.08); (p.moveTo if i == 0 else p.lineTo)(math.cos(a) * rr, math.sin(a) * rr)
    p.close(); shape(c, p, PAPER, LW * .7)
    for i in range(3): a = rnd.uniform(0, math.tau); c.drawLine(0, 0, math.cos(a) * r * .7, math.sin(a) * r * .7, ink(3, '#B9AE98'))
    c.restore()


# ---------------------------------------------------------------- the old belief's lawyer (raven in a suit)
RAVEN, RAVEN_L, SUIT, SUIT_D = '#2E3348', '#4A5170', '#7A6E62', '#5E5449'


def ic_lawyer(c, t, o):
    """Raven attorney of the old belief: slim tall silhouette, brown suit, red tie, briefcase. o: mood (smug / stern /
    surprised / sad / calm), pose (briefcase / point / present / shrug), talk (True: beak chatter), keys [{"at", "mood",
    "pose"}], case_open (True: briefcase lid open with papers)."""
    mood = _state(o, t, 'mood', o.get('mood', 'smug')); pose = _state(o, t, 'pose', o.get('pose', 'briefcase'))
    bob = 4 * math.sin(t * 1.9); sad = mood == 'sad'
    c.save(); c.translate(0, bob + (12 if sad else 0))
    # legs
    for sx in (-1, 1):
        line(c, sx * 34, 210, sx * 38, 330, 14, INK); line(c, sx * 34, 210, sx * 38, 330, 7, '#E0A23A')
        for k in (-1, 0, 1): line(c, sx * 38, 330, sx * 38 + k * 26 + sx * 8, 350, 9, INK)
    # tail feathers
    poly(c, [(-50, 150), (50, 150), (64, 232), (-64, 232)], RAVEN, LW)
    # body (suit)
    bd = skia.Path(); bd.moveTo(-96, -40); bd.cubicTo(-120, 60, -112, 170, -70, 220); bd.lineTo(70, 220); bd.cubicTo(112, 170, 120, 60, 96, -40); bd.cubicTo(60, -78, -60, -78, -96, -40); bd.close()
    shape(c, bd, SUIT, LW * 1.1)
    poly(c, [(-40, -62), (0, 60), (40, -62)], '#F4EFE2', LW * .7)
    poly(c, [(-10, -50), (10, -50), (16, 40), (0, 64), (-16, 40)], '#B8323A', LW * .6)
    for sx in (-1, 1): poly(c, [(sx * 42, -66), (sx * 6, 70), (sx * 70, 10), (sx * 80, -40)], SUIT_D, LW * .8)
    for yy in (100, 150): c.drawCircle(-20, yy, 7, fp(INK))
    c.drawLine(-60, 120, -24, 120, ink(4, SUIT_D)); rect(c, 40, -6, 76, 4, '#F4EFE2', 3, r=2)  # pocket square
    # arms (wings in sleeves)
    def sleeve(sx, ex, ey, hx, hy):
        line(c, sx * 92, -20, ex, ey, 40, INK); line(c, sx * 92, -20, ex, ey, 28, SUIT); line(c, ex, ey, hx, hy, 40, INK); line(c, ex, ey, hx, hy, 28, SUIT)
        f = skia.Path(); f.moveTo(hx, hy - 16); f.lineTo(hx + sx * 40, hy + 4); f.lineTo(hx + sx * 30, hy + 12); f.lineTo(hx + sx * 44, hy + 22); f.lineTo(hx, hy + 22); f.close(); shape(c, f, RAVEN, LW * .6)
    case_xy = None
    if pose == 'point': sleeve(1, 150, -100, 170, -230); sleeve(-1, -120, 60, -110, 150); case_xy = (-120, 220)
    elif pose == 'present': sleeve(1, 170, 0, 260, -30); sleeve(-1, -120, 60, -110, 150); case_xy = (-120, 220)
    elif pose == 'shrug': sleeve(1, 150, 20, 200, -60); sleeve(-1, -150, 20, -200, -60)
    else: sleeve(1, 120, 70, 116, 160); sleeve(-1, -120, 60, -110, 150); case_xy = (130, 230)
    if case_xy:
        cx, cy = case_xy; c.save(); c.translate(cx, cy)
        line(c, -24, -10, -24, -40, 8, INK); line(c, 24, -10, 24, -40, 8, INK); line(c, -24, -40, 24, -40, 8, INK)
        rect(c, -80, -10, 80, 100, '#6A4428', LW, r=12); rect(c, -12, 30, 12, 46, '#C9A04A', LW * .5, r=3)
        if o.get('case_open'):
            for k in range(3): rect(c, -60 + k * 30, -70 - k * 10, 10 + k * 30, -6, PAPER, LW * .5, r=3)
        c.restore()
    # head
    c.save(); c.translate(0, -130); c.rotate((-6 if mood == 'smug' else 0) + 2 * math.sin(t * .8) + (10 if sad else 0))
    hd = skia.Path(); hd.addOval(skia.Rect(-82, -96, 82, 70)); shape(c, hd, RAVEN, LW)
    tuft = skia.Path(); tuft.moveTo(-20, -92); tuft.cubicTo(-30, -150, 10, -140, 6, -100); tuft.cubicTo(20, -150, 50, -120, 26, -90); tuft.close(); shape(c, tuft, RAVEN, LW * .8)
    c.drawPath(skia.Path().addOval(skia.Rect(-60, -80, -10, -40)), fp(RAVEN_L, 150))
    talk = o.get('talk'); op = 0
    if talk is True or (isinstance(talk, list) and any(a <= t <= b for a, b in talk)): op = 10 * max(0, math.sin(t * 17))
    bk = skia.Path(); bk.moveTo(-26, 0); bk.cubicTo(-10, -18, 40, -14, 120, 22); bk.lineTo(-26, 24); bk.close(); shape(c, bk, '#5B5F6E', LW * .8)
    bl = skia.Path(); bl.moveTo(-26, 24 + op * .3); bl.lineTo(100, 28 + op); bl.lineTo(-20, 40 + op); bl.close(); shape(c, bl, '#4A4E5C', LW * .7)
    for sx in (-1, 1):
        ex = sx * 36 - 4; ey = -30
        blink = (t * .41 + .3) % 1 < .04
        if blink or sad: c.drawLine(ex - 16, ey + 2, ex + 16, ey + 2, ink(5)); continue
        r = 22 if mood == 'surprised' else 18; circ(c, ex, ey, r, '#F2E9D8', LW * .5)
        c.drawCircle(ex + 4, ey + 2, r * .5, fp(INK)); c.drawCircle(ex + 8, ey - 3, 4, fp('#FFFFFF'))
        if mood == 'smug': c.drawRect(skia.Rect(ex - r - 2, ey - r - 2, ex + r + 2, ey - 2), fp(RAVEN)); c.drawLine(ex - r, ey - 2, ex + r, ey - 2, ink(5))
        if mood == 'stern': c.drawLine(ex - 22, ey - 22 - sx * 6, ex + 22, ey - 22 + sx * 6, ink(7))
    c.restore()
    if sad: label(c, '...', 110, -260, 70, '#FFFFFF', font=MARKER, align='center', skew=0, stroke=8)
    c.restore()


# ---------------------------------------------------------------- giant filing cabinet / empty desk
def ic_cabinet(c, t, o):
    """Giant filing cabinet of old "proof". o: rows (5), cols (2), labels (drawer labels), open_T list or keys
    [{"at": "word", "open": 3}] (drawers that slide out, one after another), level/keys to (0-100: binders stacked on top)."""
    rows, cols = int(o.get('rows', 5)), int(o.get('cols', 2)); w_, h_ = 210, 112
    W_ = cols * w_ + 40; H_ = rows * h_ + 40; x0, y0 = -W_ / 2, 240 - H_
    nopen = int(round(_keyed(dict(o, keys=[dict(k, to=k['open']) for k in o.get('keys', []) if 'open' in k]), t, float(o.get('open', 0)))))
    files = _keyed(o, t, float(o.get('level', 30))) / 100
    c.drawRect(skia.Rect(x0 + 20, y0 + 20, x0 + W_ + 20, 260), fp((0, 0, 0), 45, blur=16))
    rect(c, x0, y0, x0 + W_, 240, '#7E8A78', LW * 1.2, r=10); rect(c, x0, y0, x0 + 30, 240, '#6E7A68', 0, r=0)
    labels = o.get('labels') or ['PROOF', 'MISTAKES', '2009', 'AWKWARD', 'PROOF', 'FAILS', 'PROOF', 'NOPE', 'PROOF', 'MORE']
    order = [(r, cc) for r in range(rows) for cc in range(cols)]; order.sort(key=lambda q: (abs(q[0] - rows // 2), q[1]))
    openset = set(order[:nopen])
    for r in range(rows):
        for cc in range(cols):
            dx, dy = x0 + 20 + cc * w_, y0 + 20 + r * h_; isopen = (r, cc) in openset
            ext = 0
            if isopen:
                i_ = order.index((r, cc)); ext = 26 * min(1.0, max(0.0, nopen - i_))
                for k in range(5): rect(c, dx + 24 + k * 30, dy - 22 - (k % 2) * 8, dx + 50 + k * 30, dy + 20, ['#E8C15A', '#C9D8E8', '#E8A0A0', '#B8D8A8', '#F4EFE2'][k], LW * .45, r=3)
            rect(c, dx + 4, dy + 4 - ext * .2, dx + w_ - 6, dy + h_ - 8 + ext * .3, '#97A391' if not isopen else '#A8B4A2', LW * .8, r=8)
            rect(c, dx + w_ / 2 - 40, dy + 18, dx + w_ / 2 + 40, dy + 48, PAPER, LW * .4, r=4)
            lb = labels[(r * cols + cc) % len(labels)]; label(c, lb, dx + w_ / 2, dy + 42, fit_size(lb, 24, 74, KALAM), INK, font=KALAM, align='center', skew=0)
            rect(c, dx + w_ / 2 - 26, dy + 64, dx + w_ / 2 + 26, dy + 76, '#C9C2B2', LW * .45, r=5)
    nb = int(files * 9)  # binders piling up on top
    for i in range(nb):
        bx = x0 + 30 + (i % 5) * (W_ - 60) / 5; by = y0 - 4 - (i // 5) * 120
        rect(c, bx, by - 110, bx + (W_ - 60) / 5 - 8, by, ['#2F6B9A', '#C8242C', '#3E9A56', '#7A4A8A', '#D0A548'][i % 5], LW * .6, r=4)
        circ(c, bx + ((W_ - 60) / 5 - 8) / 2, by - 30, 10, '#F4EFE2', LW * .4)


def ic_empty_desk(c, t, o):
    c.save(); c.scale(1.3, 1.3); c.translate(0, 30); _desk(c, t, o); c.restore()


def _desk(c, t, o):
    """A plain little desk with nothing on it (no stapler, no files), a cobweb, one sticky sign. o: sign (text, default
    "GOOD STUFF"), lost {"at": "word", "text": "NICE JOB!"}: a compliment sheet flutters toward the desk, then blows away."""
    c.drawOval(skia.Rect(-260, 230, 260, 270), fp((0, 0, 0), 50, blur=12))
    rect(c, -250, -20, 250, 20, '#B07A4E', LW * 1.1, r=8)
    for sx in (-1, 1): rect(c, sx * 210 - 16, 20, sx * 210 + 16, 250, '#8A5A36', LW, r=4)
    rect(c, 40, 20, 190, 100, '#9A6A44', LW * .8, r=6); rect(c, 92, 52, 138, 64, '#C9A04A', LW * .4, r=3)
    sg = o.get('sign', 'GOOD STUFF')
    if sg: rect(c, -210, -130, -10, -24, '#F2E27A', LW * .6, r=4); [label(c, w_, -110, -88 + j * 44, fit_size(w_, 40, 180, KALAM), INK, font=KALAM, align='center', skew=0) for j, w_ in enumerate(sg.split()[:2])]
    web = skia.Path(); web.moveTo(250, -20); web.lineTo(250, -120); web.moveTo(250, -20); web.lineTo(150, -20); web.moveTo(250, -20); web.lineTo(180, -90)
    for r_ in (30, 60, 90): web.moveTo(250, -20 - r_); web.quadTo(250 - r_ * .5, -20 - r_ * .5, 250 - r_, -20)
    c.drawPath(web, ink(2.5, '#FFFFFF', 160))
    lost = o.get('lost')
    if lost and lost.get('T') is not None and t >= lost['T'] - 1.4:
        u = (t - (lost['T'] - 1.4)) / 1.4  # 0..1 floats in, then blows away after T
        if u <= 1: x = lerp(-900, -60, ease_out(u)); y = -180 + 40 * math.sin(u * 7); rot = 20 * math.sin(u * 6)
        else: w = (t - lost['T']) / 1.3; x = -60 + 1300 * w * w; y = -180 - 700 * w + 60 * math.sin(w * 9); rot = 360 * w
        if u <= 1 or (t - lost['T']) < 1.4:
            c.save(); c.translate(x, y); c.rotate(rot); rect(c, -80, -100, 80, 100, PAPER, LW * .7, r=4)
            tx = lost.get('text', 'NICE JOB!'); label(c, tx, 0, 10, fit_size(tx, 40, 140, KALAM), '#2E7D5B', font=KALAM, align='center', skew=0)
            for k in range(2): c.drawLine(-56, 44 + k * 22, 56, 44 + k * 22, ink(3, LINE_B))
            c.restore()


# ---------------------------------------------------------------- dog with a stick
def ic_dog(c, t, o):
    c.save(); c.scale(1.35, 1.35); c.translate(0, -40); _dog(c, t, o); c.restore()


def _dog(c, t, o):
    """Happy sitting dog, tail wags, stick in the mouth, collar tag. o: color, stick (True), tag (text on the tag, e.g.
    "10/10"), wag (speed, 1), mood (happy / calm)."""
    col = o.get('color', '#D9A45E'); dk = shade(col, .78); wag = math.sin(t * 10 * o.get('wag', 1))
    c.save(); c.translate(150, 120); c.rotate(-30 + 28 * wag)
    tl = skia.Path(); tl.moveTo(0, 0); tl.cubicTo(30, -40, 60, -90, 50, -140); tl.cubicTo(70, -100, 40, -30, 18, 8); tl.close(); shape(c, tl, col, LW * .8); c.restore()
    bd = skia.Path(); bd.moveTo(-110, 160); bd.cubicTo(-130, 40, -80, -40, 0, -50); bd.cubicTo(90, -40, 150, 40, 140, 160); bd.cubicTo(60, 180, -40, 180, -110, 160); bd.close(); shape(c, bd, col, LW)
    oval(c, -50, -10, 50, 140, shade(col, 1.18), 0)
    for sx in (-1, 1): rect(c, sx * 40 - 22, 70, sx * 40 + 22, 170, col, LW * .8, r=16); c.drawLine(sx * 40 - 8, 150, sx * 40 - 8, 168, ink(3)); c.drawLine(sx * 40 + 6, 150, sx * 40 + 6, 168, ink(3))
    c.save(); c.translate(0, -100); c.rotate(4 * math.sin(t * 1.3))
    for sx in (-1, 1):  # floppy ears
        e = skia.Path(); e.moveTo(sx * 60, -60); e.cubicTo(sx * 130, -60, sx * 140, 40, sx * 100, 70); e.cubicTo(sx * 80, 40, sx * 70, -10, sx * 50, -30); e.close(); shape(c, e, dk, LW * .8)
    hd = skia.Path(); hd.addOval(skia.Rect(-90, -90, 90, 70)); shape(c, hd, col, LW)
    oval(c, -50, 0, 50, 70, shade(col, 1.2), LW * .6)
    c.drawOval(skia.Rect(-16, 4, 16, 24), fp(INK))
    happy = o.get('mood', 'happy') == 'happy'
    for sx in (-1, 1):
        if happy: a = skia.Path(); a.moveTo(sx * 36 - 14, -22); a.quadTo(sx * 36, -38, sx * 36 + 14, -22); c.drawPath(a, ink(6))
        else: c.drawCircle(sx * 36, -24, 9, fp(INK)); c.drawCircle(sx * 36 + 3, -27, 3, fp('#FFFFFF'))
    if o.get('stick', True):
        c.save(); c.translate(0, 46); c.rotate(-4)
        line(c, -150, 0, 150, 0, 26, INK); line(c, -150, 0, 150, 0, 16, '#9A6A3A'); line(c, 90, 0, 120, -30, 12, INK); line(c, 90, 0, 120, -30, 6, '#9A6A3A')
        c.restore()
    else:
        tg = skia.Path(); tg.moveTo(-6, 40); tg.cubicTo(-6, 74, 14, 74, 14, 50); shape(c, tg, '#E8707A', LW * .5)
    c.restore()
    line(c, -70, -30, 70, -30, 18, INK); line(c, -70, -30, 70, -30, 10, '#C8242C')
    tag = o.get('tag')
    if tag:
        line(c, 0, -26, 0, 4, 4, INK); circ(c, 0, 40, 44, '#F2C14E', LW * .7)
        label(c, tag, 0, 54, fit_size(tag, 36, 76, MARKER), INK, font=MARKER, align='center', skew=0)


# ---------------------------------------------------------------- path worn into grass
def draw_meadow(c, x0, y0, x1, y1, k, leaves, t, seed=7, sky=True):
    """Meadow seen from behind the walker, a path curving to the horizon. k 0..1 = how worn; leaves 0..1 = covered."""
    rnd = random.Random(seed); w, h = x1 - x0, y1 - y0; hz = y0 + h * .34
    if sky:
        c.drawRect(skia.Rect(x0, y0, x1, hz), skia.Paint(Shader=linear(0, y0, 0, hz, [hx('#BFDDF0'), hx('#F4E6C8')]), AntiAlias=True))
        for (cx, cy, r) in ((x0 + w * .2, y0 + h * .12, 50), (x0 + w * .72, y0 + h * .08, 40)): c.drawOval(skia.Rect(cx - r * 2, cy - r * .7, cx + r * 2, cy + r * .7), fp('#FFFFFF', 200))
        hill = skia.Path(); hill.moveTo(x0, hz); hill.cubicTo(x0 + w * .3, hz - h * .1, x0 + w * .6, hz - h * .02, x1, hz - h * .08); hill.lineTo(x1, hz + 2); hill.lineTo(x0, hz + 2); hill.close(); shape(c, hill, '#9CBF7E', LW * .6)
    c.drawRect(skia.Rect(x0, hz, x1, y1), skia.Paint(Shader=linear(0, hz, 0, y1, [hx('#A8C982'), hx('#7FA864')]), AntiAlias=True)); c.drawLine(x0, hz, x1, hz, ink(LW * .6))
    cx = x0 + w * .5
    def pth(u):  # centre of the path at depth u (0 near, 1 horizon)
        return cx + w * .1 * math.sin(u * 3.2) - w * .05 * u, y1 - (y1 - hz) * (1 - (1 - u) ** 1.6)
    if k > .01:
        L = skia.Path(); R = []
        for i in range(31):
            u = i / 30; px, py = pth(u); hw = (w * .11) * (1 - u * .9) * (.45 + .55 * k)
            (L.moveTo if i == 0 else L.lineTo)(px - hw, py); R.append((px + hw, py))
        for (px, py) in reversed(R): L.lineTo(px, py)
        L.close(); a = int(60 + 195 * k)
        c.drawPath(L, fp(lerp_col('#9DBB76', '#CDAE82', k), a))
        if k > .5: c.drawPath(L, ink(3, shade('#C9A27A', .75), int(255 * (k - .5) * 2)))
        for i in range(int(4 + 10 * k)):  # footprints
            u = i / 16; px, py = pth(u); sc = 1 - u * .85; side = -1 if i % 2 else 1
            c.drawOval(skia.Rect(px + side * 16 * sc - 9 * sc, py - 14 * sc, px + side * 16 * sc + 9 * sc, py + 8 * sc), fp('#8A6A4A', int(110 * k)))
    for _ in range(int(w * h / 4200)):  # grass blades (fewer on the path when worn)
        x, y = rnd.uniform(x0, x1), rnd.uniform(hz + 6, y1); u = 1 - (y - hz) / (y1 - hz); px, _p = pth(u); hw = (w * .11) * (1 - u * .9)
        if abs(x - px) < hw * (.3 + .7 * k) and rnd.random() < k: continue
        sc = .35 + .65 * (1 - u); sw = 2 * math.sin(t * 1.3 + x * .02)
        c.drawLine(x, y, x + sw + rnd.uniform(-5, 5) * sc, y - 22 * sc, ink(3.2 * sc, rnd.choice(['#5E8C52', '#6FA05E', '#4E7A44'])))
    if leaves > .01:
        n = int(260 * leaves)
        for i in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(hz + 6, y1); u = 1 - (y - hz) / (y1 - hz); sc = .3 + .7 * (1 - u)
            px, _p = pth(u); hw = (w * .11) * (1 - u * .9)
            if abs(x - px) < hw * .6 and rnd.random() < .55: continue  # the path stays visible under the leaves
            c.save(); c.translate(x, y); c.rotate(rnd.uniform(0, 360)); c.scale(sc, sc)
            lf = skia.Path(); lf.moveTo(-16, 0); lf.quadTo(0, -12, 16, 0); lf.quadTo(0, 12, -16, 0); lf.close()
            shape(c, lf, rnd.choice(['#D9822B', '#C8572E', '#E8B04A', '#A8592A']), 2.5); c.restore()


def ic_grass_path(c, t, o):
    """Card with a meadow and a path worn into it. o: level 0-100 (or 0-1) + keys, leaves (True / 0-1) + keys
    [{"at", "leaves": 1}]."""
    lv = float(o.get('level', 0)); lv = lv * 100 if lv <= 1 and 'level' in o and isinstance(o['level'], float) else lv
    k = max(0.0, min(1.0, _keyed(o, t, lv) / 100))
    lvs = o.get('leaves', 0); lvs = 1.0 if lvs is True else float(lvs or 0)
    lvs = max(0.0, min(1.0, _keyed(dict(o, keys=[dict(q, to=q['leaves'] if q['leaves'] is not True else 1) for q in o.get('keys', []) if 'leaves' in q]), t, lvs)))
    rr = skia.RRect.MakeRectXY(skia.Rect(-400, -260, 400, 260), 50, 50)
    c.save(); c.clipRRect(rr, doAntiAlias=True); draw_meadow(c, -400, -260, 400, 260, k, lvs, t); c.restore(); c.drawRRect(rr, ink(LW * 1.1))


class GrassPath(SH.Shot):
    """kind "grass_path": full-screen meadow, the path wears in on cue. spec: level (0-100), keys [{"at", "to", "dur"},
    {"at", "leaves": 1}], leaves, chars (optional, small, walking up the path is not drawn: use walk/park for that)."""
    kind = "grass_path"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        for d in self.spec.get("chars", []): self.actors.append(SH.Actor(self, d, d.get("x", 1500), d.get("y", 1040), d.get("s", .7), d.get("face", -.6)))

    def build_bg(self, c):
        self.info = dict(floor=1040, ambient=None, lights=[], bulbs=[], motes=None)
        c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), fp('#A8C982'))

    def world(self, c, t):
        self.draw_bg(c); o = dict(self.spec); o["since"] = t - self.t0
        lv = float(o.get("level", 0)); lvs = o.get("leaves", 0); lvs = 1.0 if lvs is True else float(lvs or 0)
        k = max(0.0, min(1.0, _keyed(o, t, lv) / 100))
        lvs = max(0.0, min(1.0, _keyed(dict(o, keys=[dict(q, to=q['leaves'] if q['leaves'] is not True else 1) for q in o.get('keys', []) if 'leaves' in q]), t, lvs)))
        draw_meadow(c, -200, -120, W + 200, H + 120, k, lvs, t, seed=11)
        for a in sorted(self.actors, key=lambda a: a.y): a.draw(c, t)

    def default_zoom(self): return 1.04


# ---------------------------------------------------------------- message bubble (no phone)
def ic_message_bubble(c, t, o):
    """A chat message floating on its own (no phone, no laptop). o: text, side (left / right: tail + colour), typing
    (seconds of "..." before the text), name (small sender line), read (True: two ticks)."""
    txt = o.get('text', 'Can we talk tomorrow?'); since = o.get('since', 0); typ = float(o.get('typing', 0))
    right = o.get('side', 'left') == 'right'; col = o.get('color', '#CFE8C4' if right else '#FFFFFF')
    lines_ = wrap(txt, 64, 560, KALAM)[:3]; sz = min(fit_size(l, 64, 560, KALAM) for l in lines_)
    bw = max(text_w(l, sz, KALAM) for l in lines_) + 90 if since >= typ else 230; bh = len(lines_) * sz * 1.15 + 70 if since >= typ else 110
    x0, y0 = -bw / 2, -bh / 2
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x0 + 10, y0 + 16, x0 + bw + 10, y0 + bh + 16), 46, 46), fp((0, 0, 0), 50, blur=14))
    tl = skia.Path(); tx = x0 + bw - 70 if right else x0 + 70
    tl.moveTo(tx - 30, y0 + bh - 6); tl.quadTo(tx + (40 if right else -40), y0 + bh + 40, tx + (60 if right else -60), y0 + bh + 36); tl.quadTo(tx + (10 if right else -10), y0 + bh + 10, tx + 30, y0 + bh - 6); tl.close()
    bb = skia.Path(); bb.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0, y0, x0 + bw, y0 + bh), 46, 46)); bb = skia.Op(bb, tl, skia.PathOp.kUnion_PathOp) or bb
    shape(c, bb, col, LW * 1.1)
    if since < typ:
        for i in range(3): c.drawCircle(-50 + i * 50, 4 - 10 * max(0, math.sin(t * 8 - i * .8)), 14, fp('#8A8A96'))
        return
    for i, l in enumerate(lines_): label(c, l, 0, y0 + 35 + sz * .9 + i * sz * 1.15, sz, INK, font=KALAM, align='center', skew=0)
    if o.get('name'): label(c, o['name'], x0 + 30, y0 - 18, 34, '#FFFFFF', font=KALAM, align='left', skew=0, stroke=6)
    if o.get('read'):
        for dx in (0, 14): c.drawLine(x0 + bw - 70 + dx, y0 + bh - 26, x0 + bw - 60 + dx, y0 + bh - 16, ink(4, '#4A8AD0')); c.drawLine(x0 + bw - 60 + dx, y0 + bh - 16, x0 + bw - 40 + dx, y0 + bh - 40, ink(4, '#4A8AD0'))


ICONS.update(belief_meter=ic_belief_meter, notebook=ic_notebook, bin=ic_bin, lawyer=ic_lawyer, cabinet=ic_cabinet,
             empty_desk=ic_empty_desk, dog=ic_dog, grass_path=ic_grass_path, message_bubble=ic_message_bubble)


# ---------------------------------------------------------------- kind "meter" (one or two gauges)
class Meter(SH.Icon):
    """kind "meter": "meters": [{"label": "NEW BELIEF", "level": 10, "keys": [...], "title": "NEW", "color": ...}] (1-2).
    Optional chars (one small character on the side) like an icon shot."""
    kind = "meter"

    def __init__(self, sh, tl, cast, env):
        sp = sh["spec"]
        if "meters" in sp and "icons" not in sp:
            ms = sp["meters"]; xs = [960] if len(ms) == 1 else [640, 1280]
            sp["icons"] = [dict(m, name="belief_meter", x=m.get("x", xs[i]), y=m.get("y", 560), s=m.get("s", 1.3), no_plate=True) for i, m in enumerate(ms)]
        super().__init__(sh, tl, cast, env)


# ---------------------------------------------------------------- versus with icons on the sides
class VersusIcons(SH.Versus):
    """versus sides may carry "icon" (+ "icon_opts", "s", "y") instead of / next to "who"."""

    def world(self, c, t):
        self.draw_bg(c); self.atmo_back(c, t)
        for s_ in self.sides:
            if s_.get("icon") and t >= s_["t"]:
                k = back(K(t, s_["t"], .4), 1.5); opts = dict(s_.get("icon_opts") or {}); opts["since"] = t - s_["t"]
                SH.draw_prop(c, s_["icon"], s_["x"], s_.get("y", 640), s_.get("icon_s", .95) * k, t, **opts)
        for a in self.actors:
            side = next(s_ for s_ in self.sides if s_.get("id") == a.d["id"])
            if t >= side["t"] - .05: a.draw(c, t)
        zz = skia.Path(); zz.moveTo(960, -700)
        for i in range(30): zz.lineTo(960 + (24 if i % 2 else -24), -700 + i * 80)
        c.drawPath(zz, ink(LW * 1.4)); u = K(t, self.t0 + .2, .35)
        if u > 0:
            c.save(); c.translate(960, 520); k = back(u, 1.6); c.scale(k, k); circ(c, 0, 0, 92, RED, LW * 1.2); label(c, "VS", 0, 34, 100, '#FFFFFF', font=MARKER, align='center', skew=0); c.restore()
        for s_ in self.sides:
            if s_.get("title"): poplabel(c, s_["title"], s_["x"], 180, t - s_["t"], 100, CREAM if s_["x"] < 960 else LIME, -3 if s_["x"] < 960 else 3)


# ---------------------------------------------------------------- cue resolution + automatic sounds
OWN = ("belief_meter", "notebook", "bin", "lawyer", "cabinet", "empty_desk", "dog", "grass_path", "message_bubble")


def _icon_dicts(sp):
    """(name, opts dict, appear-cue) for every icon-like use in a shot spec."""
    out = []
    for d in sp.get("icons", []): out.append((d.get("name"), d, d.get("at")))
    if "icons" not in sp:
        for d in sp.get("meters", []): out.append(("belief_meter", d, d.get("at")))
    for d in sp.get("props", []): out.append((d.get("icon"), d, d.get("at")))
    if sp.get("icon"): out.append((sp["icon"], sp.setdefault("icon_opts", {}), None))
    for d in sp.get("chars", []):
        if d.get("holding"): out.append((d["holding"], d.setdefault("holding_opts", {}), None))
    for side in ("left", "right"):
        s_ = sp.get(side)
        if isinstance(s_, dict) and s_.get("icon"): out.append((s_["icon"], s_.setdefault("icon_opts", {}), s_.get("at")))
    if sp.get("kind") == "grass_path": out.append(("grass_path", sp, None))
    return out


def resolve(sh, tl):
    """Before the shot is built: every cue word inside icon options -> absolute time T (shared dicts, so copies see it)."""
    sp = sh["spec"]; t0, t1 = sh["t0"], sh["t1"]

    def T(at):
        if at is None: return None
        return tl.cue(sh, at, 0.0)
    for name, d, at in _icon_dicts(sp):
        for k in d.get("keys", []):
            if "at" in k: k["T"] = T(k["at"])
        for ln in d.get("lines", []):
            if "at" in ln: ln["T"] = T(ln["at"])
            if "strike" in ln: ln["strike_T"] = T(ln["strike"])
            if isinstance(ln.get("rewrite"), dict) and "at" in ln["rewrite"]: ln["rewrite"]["T"] = T(ln["rewrite"]["at"])
        if isinstance(d.get("lost"), dict) and "at" in d["lost"]: d["lost"]["T"] = T(d["lost"]["at"])
        if "drop" in d and not isinstance(d["drop"], bool) and d["drop"] is not None: d["drop_T"] = T(d["drop"])


def sounds(shot):
    """After the shot is built: the sounds that go with the new props."""
    sp = shot.spec
    for name, d, at in _icon_dicts(sp):
        t_in = shot.cue(at, 0) if at else shot.t0 + .1
        if name == "message_bubble": shot.events.append(("bubble_pop", t_in + float(d.get("typing", 0))))
        for k in d.get("keys", []):
            if k.get("T") is None: continue
            shot.events.append(("anim", k["T"]))  # silent: counts as a visual change for the rhythm check
            if k.get("style") == "drop": shot.events.append(("soft_hit", k["T"] + .4 * float(k.get("dur", .7))))
            if "open" in k: shot.events.append(("drawer_open", k["T"]))
        pt = None
        if name == "notebook" and not d.get("held") and (d.get("day") is not None or d.get("title")): pt = t_in; shot.events.append(("page_turn", t_in))
        first = True
        for ln in sorted(d.get("lines", []), key=lambda q: q.get("T") or 0):
            if ln.get("T") is not None:
                if first and name == "notebook" and (pt is None or ln["T"] - .3 - pt > 1.0): shot.events.append(("pen_click", ln["T"] - .3))
                first = False
                shot.events.append(("pen_write", ln["T"]))
            if ln.get("strike_T") is not None: shot.events.append(("pen_strike", ln["strike_T"]))
            if isinstance(ln.get("rewrite"), dict) and ln["rewrite"].get("T") is not None: shot.events.append(("pen_write", ln["rewrite"]["T"]))
        if isinstance(d.get("lost"), dict) and d["lost"].get("T") is not None: shot.events.append(("whoosh_air", d["lost"]["T"]))
        if d.get("drop_T") is not None: shot.events.append(("paper", d["drop_T"] + .5))
        if name == "dog" and sp.get("set") == "park": shot.events.append(("dog_far", shot.t0 + .8))
    return shot


def lint(story, tl):
    """plan checks: sitting off the sofa in home, unknown keys words (the cue falls back silently otherwise)."""
    out = []
    for i, s in enumerate(tl.shots):
        sp = s["spec"]
        if sp.get("set") == "home" and sp.get("kind", "wide") in ("wide", "dialogue"):
            for d in sp.get("chars", []):
                if d.get("sit") and not 660 <= d.get("x", 1000) <= 1260: out.append(f"shot {i}: '{d.get('id')}' sits at x {d.get('x')} but the home sofa is x 660-1260")
        if sp.get("kind") == "meter" and not 1 <= len(sp.get("meters", sp.get("icons", []))) <= 2: out.append(f"shot {i}: meter shot needs 1-2 meters")
    return out


def install():
    if getattr(SH, "_belief", False): return
    SH._belief = True
    SH.KINDS["meter"] = Meter; SH.KINDS["grass_path"] = GrassPath; SH.KINDS["versus"] = VersusIcons
    from . import tools as TO
    if isinstance(TO.GRAPHIC_KINDS, tuple): TO.GRAPHIC_KINDS = TO.GRAPHIC_KINDS + ("meter", "grass_path")
    else: TO.GRAPHIC_KINDS |= {"meter", "grass_path"}
    ob = SH.build

    def build(sh, tl, cast, env):
        resolve(sh, tl); return sounds(ob(sh, tl, cast, env))
    SH.build = build


install()
