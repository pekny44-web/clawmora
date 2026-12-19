"""Ghost character (Mental Tips, 24. 11. 2026): a soft floating original ghost puppet in the channel's cel style.

Cast entry: {"kind": "ghost", "color": "#EDEBF7", ...}. It works everywhere a character works (wide, walk, closeup,
dialogue, icon chars, interactions, presets, beats, talk lip-sync, holding), because it plugs into draw_char.

Options in the cast entry (all optional):
  color     body colour (default soft lavender white #EDEBF7); shadow tone is derived
  glow      glow colour around the body (default #CFC8FF), "glow": false turns it off
  alpha     0-1 body opacity (default .93, slightly see-through)
  eye_col   eye colour (default near-black), blush (cheek colour, default #F4A6B8, false = none)
  hover     float height above the floor in design px (default 70)
  size      body scale vs. a human (default .92)
  tail      "wavy" (default, rippling hem) | "point" (classic curled tail)
  bow       hex colour of a small bow on the head (optional), "freckles": true

Emotions, poses (the little arms follow every pose), blinking, breathing and the mouth flaps work as for Mia and Leo.
The ghost never walks: when a shot moves it, it glides with the tail streaming behind it.
"""
import math
import skia
from . import kit
from .kit import fp, ink, shape, circ, oval, shade, INK

GHOST_HEAD = -395  # head centre above the feet point (design px, before scale); Actor.head / framing use it
_HR = 118          # radius of the round upper body


def is_ghost(spec): return (spec or {}).get('kind') == 'ghost'


def _hand(a):
    """Hand point of an arm pose (string or blend tuple) in v1 rig coordinates."""
    try: return kit._arm(a)[1]
    except Exception: return kit.ARM['down'][1]


def _body(hr, hem_y, w, t, phase, tail, lean):
    """Ghost outline: round top, slightly wider body, rippling scalloped hem (or a curled tail)."""
    p = skia.Path(); top = GHOST_HEAD - hr
    p.moveTo(0, top)
    p.cubicTo(hr * 1.02, top, hr * 1.08, GHOST_HEAD - hr * .2, hr * 1.06, GHOST_HEAD + hr * .25)
    if tail == 'point':
        p.cubicTo(hr * 1.04, hem_y - 90, w * .5 + lean * .3, hem_y - 30, w * .42 + lean * .6, hem_y - 10)
        tx = lean * 1.6 + 70 * math.sin(t * 1.6 + phase); ty = hem_y + 40
        p.cubicTo(w * .3 + lean, hem_y + 20, tx + 60, ty, tx + 10, ty + 6)
        p.cubicTo(tx - 40, ty + 10, tx - 50, ty - 40, tx - 20, ty - 40)
        p.cubicTo(-w * .3 + lean, hem_y - 10, -w * .48, hem_y - 40, -hr * 1.06, GHOST_HEAD + hr * .25)
    else:
        right = (w * .5 + lean * .5, hem_y); left = (-w * .5 + lean * .5, hem_y)
        p.cubicTo(hr * 1.06, GHOST_HEAD + hr * 1.0, right[0] - 14, hem_y - 80, right[0], right[1])
        n = 4; seg = (right[0] - left[0]) / n
        for i in range(n):  # scallops from right to left, each one ripples on its own phase
            x0 = right[0] - i * seg; x1 = x0 - seg; xm = (x0 + x1) / 2
            dip = 34 + 14 * math.sin(t * 2.4 + phase + i * 1.3); up = 8 * math.sin(t * 2.4 + phase + i * 1.3 + 1.5)
            p.quadTo(x0 - seg * .15, hem_y + dip, xm, hem_y + dip * .7 + up)
            p.quadTo(x1 + seg * .15, hem_y - 10 + up, x1, hem_y)
        p.cubicTo(left[0] + 14, hem_y - 80, -hr * 1.06, GHOST_HEAD + hr * 1.0, -hr * 1.06, GHOST_HEAD + hr * .25)
    p.cubicTo(-hr * 1.08, GHOST_HEAD - hr * .2, -hr * 1.02, top, 0, top); p.close()
    return p


_YH = (-560, -419, -319, -291, -128, 0)   # human rig heights: above head, head centre, chin, shoulder, hip, feet
_YG = (-540, GHOST_HEAD, GHOST_HEAD + 62, -245, -130, -40)  # the same places on the ghost


def _gy(y):
    for i in range(len(_YH) - 1):
        a, b = _YH[i], _YH[i + 1]
        if a <= y <= b: return _YG[i] + (_YG[i + 1] - _YG[i]) * (y - a) / (b - a)
    return _YG[0] + (y - _YH[0]) if y < _YH[0] else _YG[-1] + (y - _YH[-1])


def _arm_nub(c, side, a, col, lw, t, phase):
    """A soft rounded ghost arm: from the side of the body to where the human pose puts the hand (mapped onto the ghost)."""
    hx, hy = _hand(a); m = 1 if side < 0 else -1
    bx, by = m * -80, -245
    ex, ey = m * hx, _gy(hy) + 4 * math.sin(t * 2.1 + phase + side)
    p = skia.Path(); p.moveTo(bx, by); p.quadTo((bx + ex) / 2 + m * -18, (by + ey) / 2 + 12, ex, ey)
    W_ = 44
    pe = ink(W_ + 2 * lw, INK); pe.setStrokeCap(skia.Paint.kRound_Cap); c.drawPath(p, pe)
    pf = ink(W_, col); pf.setStrokeCap(skia.Paint.kRound_Cap); c.drawPath(p, pf)


def _eyes(c, eyes, face, pupil, spec, lw, brow, brow_tilt):
    fx = face * 34; ey = GHOST_HEAD - 6; ecol = spec.get('eye_col', '#1E1B2A')
    for ex0 in (-38, 38):
        ex = ex0 + fx; far = (face > 0 and ex0 > 0) or (face < 0 and ex0 < 0); sq = 1 - .3 * abs(face) if far else 1.0
        if eyes == 'closed':
            e = skia.Path(); e.moveTo(ex - 15 * sq, ey); e.quadTo(ex, ey + 13, ex + 15 * sq, ey); c.drawPath(e, ink(lw * .9))
        else:
            k = 1.25 if eyes == 'wide' else 1.0; w, h = 15 * sq * k, 23 * k; px = pupil * 4 + face * 4
            r = skia.Rect(ex - w + px, ey - h, ex + w + px, ey + h)
            if eyes == 'half':
                c.save(); c.clipRect(skia.Rect(ex - 40, ey - 2, ex + 40, ey + 40)); c.drawOval(r, fp(ecol))
                c.drawCircle(ex + px + 5, ey + 6, 4.5, fp('#FFFFFF')); c.restore()
                lid = skia.Path(); lid.moveTo(ex - 18 * sq, ey - 1); lid.quadTo(ex, ey - 6, ex + 18 * sq, ey - 1); c.drawPath(lid, ink(lw * .9))
            else:
                c.drawOval(r, fp(ecol)); c.drawCircle(ex + px + 5 * k, ey - 9 * k, 6.5 * k, fp('#FFFFFF')); c.drawCircle(ex + px - 5, ey + 9 * k, 2.6 * k, fp('#FFFFFF', 210))
        if abs(brow) > .05 or abs(brow_tilt) > .05:
            inner = 1 if ex0 < 0 else -1; by = ey - 40 - brow * 8
            b1 = (ex - 13 * sq, by + (brow_tilt * 7 if inner < 0 else -brow_tilt * 7)); b2 = (ex + 13 * sq, by + (brow_tilt * 7 if inner > 0 else -brow_tilt * 7))
            bp = skia.Path(); bp.moveTo(*b1); bp.quadTo(ex, min(b1[1], b2[1]) - 4, *b2); c.drawPath(bp, ink(lw * .8, shade(spec['g_col'], .55)))
    return fx


def _mouth(c, mouth, fx, lw, spec):
    mx, my = fx * .9, GHOST_HEAD + 46; inside = '#5A3A4E'
    if mouth in ('open', 'mid', 'o'):
        w, h = {'open': (20, 22), 'mid': (15, 12), 'o': (12, 15)}[mouth]; m = skia.Path()
        if mouth == 'open':
            m.moveTo(mx - w, my - 4); m.quadTo(mx, my - 2, mx + w, my - 4); m.quadTo(mx + w * .8, my + h * 1.4, mx, my + h * 1.4)
            m.quadTo(mx - w * .8, my + h * 1.4, mx - w, my - 4); m.close()
        else: m.addOval(skia.Rect(mx - w, my - h * .5, mx + w, my + h * 1.1))
        c.drawPath(m, fp(inside)); c.drawPath(m, ink(lw * .7))
        if mouth == 'open':
            tg = skia.Path(); tg.addOval(skia.Rect(mx - 10, my + h * .7, mx + 10, my + h * 1.35)); c.drawPath(tg, fp('#E8798E'))
    elif mouth == 'smile':
        m = skia.Path(); m.moveTo(mx - 16, my - 2); m.quadTo(mx, my + 16, mx + 16, my - 2); c.drawPath(m, ink(lw * .8))
    elif mouth == 'soft':
        m = skia.Path(); m.moveTo(mx - 11, my); m.quadTo(mx, my + 7, mx + 11, my); c.drawPath(m, ink(lw * .75))
    elif mouth == 'smirk':
        d = 1 if fx >= 0 else -1; m = skia.Path(); m.moveTo(mx - 13 * d, my + 3); m.quadTo(mx + 4 * d, my + 11, mx + 17 * d, my - 5); c.drawPath(m, ink(lw * .8))
    else:
        m = skia.Path(); m.moveTo(mx - 12, my + 3); m.quadTo(mx - 5, my - 1, mx, my + 3); m.quadTo(mx + 5, my + 7, mx + 12, my + 3); c.drawPath(m, ink(lw * .75))


def draw_ghost(c, x, y, s, spec, face=0.0, eyes='dot', mouth='smile', brow=0.0, brow_tilt=0.0, arms=('down', 'down'),
               tilt=0.0, bob=0.0, squash=0.0, sweat=-1.0, light=-1, rim=None, hat=None, legs=None, pupil=0.0, sparkle=0.0,
               breath=0.0, sway=0.0, sit=None, head_drop=0.0, shoulders_up=0.0, **_):
    col = spec.get('g_color') or '#EDEBF7'; spec['g_col'] = col; dark = shade(col, .86)
    k = float(spec.get('size', .92)); lw = max(5.2, 4.0 / (s * k)) * 1.0
    ph = (sum(map(ord, col)) % 13) / 2.0
    now = _NOW[0]
    hover = 182 if sit is not None else float(spec.get('hover', 70))
    gliding = legs is not None; lean = (36 if face >= 0 else -36) if gliding else 0
    fl = 12 * math.sin(now * 1.5 + ph) + (6 * math.sin(now * 6) if gliding else 0)
    clock = now
    c.save(); c.translate(x, y); c.scale(s, s)
    sh_k = 1 - fl / 160
    c.drawOval(skia.Rect(-120 * k * sh_k, -14, 120 * k * sh_k, 12), fp((20, 16, 40), 60, blur=10))
    c.translate(0, -hover + 70 - fl - head_drop * .3); c.scale(k, k)
    c.rotate(tilt * .8 + lean * .12)
    if breath: c.translate(0, GHOST_HEAD); c.scale(1 + .01 * breath, 1 + .014 * breath); c.translate(0, -GHOST_HEAD)
    if squash: c.translate(0, -80); c.scale(1 + squash * .6, 1 - squash); c.translate(0, 80)
    hem = -86; w = 300
    body = _body(_HR, hem, w, clock, ph, spec.get('tail', 'wavy'), -lean)
    g = spec.get('glow', '#CFC8FF')
    if g: c.drawPath(body, fp(g, 120, blur=26)); c.drawCircle(0, GHOST_HEAD + 40, 250, fp(g, 40, blur=40))
    alpha = int(255 * float(spec.get('alpha', .93)))
    c.saveLayer(None, fp((255, 255, 255), alpha))
    front = []
    for side, a in ((-1, arms[0]), (1, arms[1])):
        hx, hy = _hand(a)
        if hx > -40 or (hx > -120 and hy < kit.SHOULDER[1]): front.append((side, a))
        else: _arm_nub(c, side, a, col, lw, clock, ph)
    c.drawPath(body, fp(col))
    c.save(); c.clipPath(body, doAntiAlias=True)
    sh = skia.Path(body); sh.offset(light * 22, -8); c.drawPath(skia.Op(body, sh, skia.PathOp.kDifference_PathOp), fp(dark))
    hl = skia.Path(); hl.addOval(skia.Rect(-70 + light * 20, GHOST_HEAD - 92, -20 + light * 20, GHOST_HEAD - 58)); c.drawPath(hl, fp('#FFFFFF', 170))
    if rim: rm = skia.Path(body); rm.offset(-light * 12, 4); c.drawPath(skia.Op(body, rm, skia.PathOp.kDifference_PathOp), fp(rim, 160))
    c.restore(); c.drawPath(body, ink(lw))
    for side, a in front: _arm_nub(c, side, a, col, lw, clock, ph)
    c.restore()
    c.save(); c.translate(0, -shoulders_up * .3)
    fx = _eyes(c, eyes, face, pupil, spec, lw, brow, brow_tilt)
    bl = spec.get('blush', '#F4A6B8')
    if bl:
        for sx in (-1, 1): bx = sx * 66 + fx; c.drawOval(skia.Rect(bx - 17, GHOST_HEAD + 20, bx + 17, GHOST_HEAD + 34), fp(bl, 150))
    if spec.get('freckles'):
        for sx in (-1, 1):
            for j in range(3): c.drawCircle(sx * 66 + fx + (j - 1) * 9, GHOST_HEAD + 14 + (j % 2) * 5, 2.4, fp(shade(bl or '#C8907A', .7)))
    _mouth(c, mouth, fx, lw, spec)
    if spec.get('bow'):
        bx, by = 40 + fx * .4, GHOST_HEAD - _HR + 6; bc = spec['bow']
        for d in (-1, 1):
            b = skia.Path(); b.moveTo(bx, by); b.lineTo(bx + d * 34, by - 20); b.lineTo(bx + d * 34, by + 20); b.close(); shape(c, b, bc, lw * .7)
        circ(c, bx, by, 9, bc, lw * .6)
    if sweat >= 0:
        u = sweat % 1.2; dy = 30 * u; sx_ = 92 + fx * .3
        d = skia.Path(); d.moveTo(sx_, GHOST_HEAD - 40 + dy); d.quadTo(sx_ + 12, GHOST_HEAD - 18 + dy, sx_, GHOST_HEAD - 12 + dy); d.quadTo(sx_ - 12, GHOST_HEAD - 18 + dy, sx_, GHOST_HEAD - 40 + dy)
        shape(c, d, '#9AD0F2', lw * .5)
    if 0 < sparkle < 1:
        for i in range(4):
            an = i * math.pi / 2 + .4; r0 = _HR + 30 + sparkle * 40
            c.drawLine(r0 * math.cos(an), GHOST_HEAD + r0 * math.sin(an), (r0 + 26) * math.cos(an), GHOST_HEAD + (r0 + 26) * math.sin(an), ink(lw * .7, '#F2C14E', int(255 * (1 - sparkle))))
    c.restore(); c.restore()


# ---------------------------------------------------------------- plug into the engine
_orig_draw = kit.draw_char
_orig_head = getattr(kit, 'head_cy', None)
_orig_hip = getattr(kit, 'hip_h', None)


def draw_char(c, x, y, s, spec, *a, **kw):
    if is_ghost(spec): return draw_ghost(c, x, y, s, spec, *a, **kw)
    return _orig_draw(c, x, y, s, spec, *a, **kw)


def head_cy(spec):
    if is_ghost(spec): return GHOST_HEAD * float(spec.get('size', .92)) - (float(spec.get('hover', 70)) - 70)
    return _orig_head(spec) if _orig_head else kit.HEAD_CY


_NOW = [0.0]
_orig_look = kit.make_look


def make_look(d):
    if is_ghost(d): d = dict(d, g_color=d.get('color', '#EDEBF7'))
    return _orig_look(d)


def install():
    from . import shots, render
    kit.make_look = make_look; render.make_look = make_look
    od = shots.Actor.draw
    if not getattr(od, '_ghost', False):
        def adraw(self, c, t): _NOW[0] = t; return od(self, c, t)
        adraw._ghost = True; shots.Actor.draw = adraw
    kit.draw_char = draw_char; shots.draw_char = draw_char
    if _orig_head: kit.head_cy = head_cy; shots.head_cy = head_cy


install()
