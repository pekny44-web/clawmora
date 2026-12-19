import os
"""Profile and back views of the channel rig (Mental Tips, 26. 11. 2026).

In story.json a character (or a beat) takes  "view": "profile"  or  "view": "back"  ("front" = the normal rig).
  profile: the face looks right when "face" >= 0, left when "face" < 0 (walking sets the direction itself).
  back:    seen from behind (Mia's mane falls over her back, the bun / Leo's locks from behind, ears, no face).
Everything else works as in the front rig: emotion (profile face), pose, walk, breath, sway, light, outline.
Used by kit.draw_char(..., view=...). Look v5.1 characters (Mia loose / bun, Leo) get their own hair; other puppets get
a simple cap in their hair colour.
"""
import math
import skia
from . import kit
from .kit import (fp, ink, shade, hx, linear, radial, shape, oval, _cel, _tube, _arm, ARM_V3, _arm_v2, _eye_v4, _brow_v4, _eye_wing,
                  BODY_TOP, BODY_BOT, HEAD_CY, SHOULDER, HIP2, SH2, HS2, NECK2, TX2, HEGG, LEGW, LEGK, ARMUP, HEAD_R, INK, EXPR, EMOTIONS)


def _rounded(path, r):
    out = skia.Path()
    if skia.CornerPathEffect.Make(r).filterPath(out, path, skia.StrokeRec(skia.StrokeRec.kFill_InitStyle), path.getBounds()): return out
    return path


def _poly(pts, d=1):
    p = skia.Path(); p.moveTo(d * pts[0][0], pts[0][1])
    for (x, y) in pts[1:]: p.lineTo(d * x, y)
    p.close(); return p


def _smooth(pts, d=1, close=True):
    from .thumbface import smooth
    p = skia.Path(); smooth(p, [(d * x, y) for (x, y) in pts])
    if close: p.close()
    return p


def _lit(c, path, base, dark, light, key, lw, dx=22, a=230):
    c.drawPath(path, fp(base)); c.save(); c.clipPath(path, doAntiAlias=True)
    if key:
        _cel(c, path, dark, light * dx, -4, a)
        if key['rim_a'] > 0: _cel(c, path, key['rim'], -light * 6, 2, 255 * key['rim_a'], skia.BlendMode.kScreen)
    c.restore()


def _hair_fill(c, path, hc, R):
    c.drawPath(path, skia.Paint(AntiAlias=True, Shader=linear(0, -R * 1.5, 0, R * 2.6, [hx(shade(hc, 1.16)), hx(hc), hx(shade(hc, .84))], [0, .45, 1])))


# ---------------------------------------------------------------- body (shared by both views)

def _body_path(build, prof, d, adult=False, spec=None):
    T, B = BODY_TOP, BODY_BOT; body = skia.Path()
    if prof:  # side torso: flat back, soft chest (feminine build) or straight front
        f = build == 'f'; st_ = str((spec or {}).get('somatotype', 'meso'))[:4] if adult and not kit._SH_OLD else 'meso'
        dp = {'endo': 12, 'ecto': -5}.get(st_, 0)  # 29. 11.: front depth (belly, chest)
        pts = [(-30, T + 2), (8, T), (34, T + 18), (44 + dp * .5 if f else 40 + dp * .5, T + 70), (40 + dp if f else 42 + dp, T + 118), (36 + dp * 1.2, B - 70), (44 + dp * .7 if f else 42 + dp * .7, B - 26),
               (40, B), (-40, B), (-44, B - 30), (-40, B - 80), (-42, T + 120), (-44, T + 60), (-40, T + 20)]
        return _rounded(_poly(pts, d), 22)
    if adult and not kit._SH_OLD: return kit.torso_front(build, spec)
    if build == 'f':
        body.moveTo(-28, T); body.lineTo(28, T); body.cubicTo(56, T + 2, 74, T + 20, 76, T + 62)
        body.cubicTo(78, T + 100, 64, T + 130, 66, B - 70); body.cubicTo(68, B - 40, 88, B - 30, 86, B - 12); body.quadTo(86, B, 68, B)
        body.lineTo(-68, B); body.quadTo(-86, B, -86, B - 12); body.cubicTo(-88, B - 30, -68, B - 40, -66, B - 70)
        body.cubicTo(-64, T + 130, -78, T + 100, -76, T + 62); body.cubicTo(-74, T + 20, -56, T + 2, -28, T); body.close()
    else:
        body.moveTo(-32, T); body.lineTo(32, T); body.cubicTo(66, T - 2, 88, T + 14, 90, T + 56)
        body.cubicTo(92, T + 120, 82, B - 50, 84, B - 14); body.quadTo(86, B, 68, B); body.lineTo(-68, B); body.quadTo(-86, B, -84, B - 14)
        body.cubicTo(-82, B - 50, -92, T + 120, -90, T + 56); body.cubicTo(-88, T + 14, -66, T - 2, -32, T); body.close()
    return body


_DBG = []
_STANCE = [0.0]  # 28. 11.: 0..1 relaxed stance (weight on one leg: feet staggered) - set per figure by shots.Actor
_SIDE = [0.0]  # 28. 11.: -1..1 contrapposto in the front view: weight on the right (+) / left (-) leg; hips shift, shoulders counter-tilt
_HEMX = [0.0]  # extra hem drag from the body spring (skirt / coat trail behind a start, swing past a stop)
_ARM_T = [None, None]  # 28. 11.: (time, actor key) of the figure being drawn - arm snaps are smoothed per actor
_ARM_ST = {}
_FOOT_DY = [0.0]
_CURVE = [0.0]  # 29. 11.: line of action in profile - the upper body bends at the waist (+ = hunched forward, - = arched back), degrees
_FOOTX = [0.0]  # seated: the near foot slides forward (+) / tucks back (-)
_SWING = [1.0, 1.0]  # arm swing while walking: (near arm, far arm)
_WALKW = [0.0]  # 7. 12. (P1): 0..1 how far into a walk the figure is (shots.Actor; 0 standing, eases in over the first step and out over the last)
_HEM = [0.0]  # 28. 11.: hem swing of a coat / skirt while walking (local x offset of the bottom)
_DRAPE = [0.0, None]
_LEGSK = [None]  # 29. 11.: the legs (hip, knee, foot) in skirt space - a walking skirt / coat hem spans the legs instead of the legs piercing its sides  # 28. 11.: (0..1 how seated, knee in skirt space) - a coat / skirt drapes over the thighs in profile


def _skirt(c, spec, outfit, prof, d, lw):
    sc = prof and .64 or 1.0; off = prof and -d * 4 or 0
    def sk(w0, w1, top, bot, col):
        k_ = kit.skirt_k(spec); w0, w1 = w0 * kit.skirt_top_k(spec), w1 * k_  # 29. 11.: skirts start at the somatotype's hips
        p = skia.Path()
        ws, kn = _DRAPE
        if prof and ws > 0 and kn is not None:  # 28. 11. v2: seated - skirt lies on the thigh, rounds the knee, hem a little below it, underside covers the thigh
            def L(a, b): return (a[0] + (b[0] - a[0]) * ws, a[1] + (b[1] - a[1]) * ws)
            hd = max(36.0, (bot - BODY_BOT) - 110.0)  # skirt ~40 below the knee, mid-calf coat lower
            kx, ky = kn; t0 = w0 * sc * .62; hx = off - d * t0  # 28. 11. v3: back edge stays on the back line of the torso (no bump behind)
            bt, ft = (off - d * t0, top), (off + d * t0, top)
            fbH, bbH = (off + d * w1 * sc, bot), (off - d * (w1 * sc if os.environ.get('RM_SKIRT_OLD') == '1' else max(t0 + 2, w1 * sc - abs(_LEAN[0]) * 1.4)), bot)  # 29. 11.: bending forward, the back hem stays on the legs (no wedge behind the hips)
            mH = ((ft[0] + fbH[0]) / 2, (ft[1] + fbH[1]) / 2)
            A = L(mH, (kx - d * 4, ky - 27)); B = L(fbH, (kx + d * 30, ky - 10)); C = L(fbH, (kx + d * 28, ky + hd * .8))  # 29. 11.: hugs the knee (it used to stick out ~45 past it like a paddle)
            E = L(((fbH[0] + bbH[0]) / 2, bot + 6), (kx - d * 30, ky + hd * .8 + 2)); F = L(bbH, (hx, BODY_BOT + 22))
            p.moveTo(*bt); p.lineTo(*ft); p.quadTo(ft[0] + d * 6 * ws, A[1], *A)
            p.quadTo(B[0] - d * 4 * ws, A[1], *B); p.lineTo(*C); p.quadTo((C[0] + E[0]) / 2, C[1] + 6, *E); p.lineTo(*F); p.close()
        else:
            hm = (_HEM[0] + _HEMX[0]) if prof else _HEMX[0] * .5
            if prof:  # 28. 11. v2: profile skirt as narrow as the waist (no corners sticking out behind the cardigan), soft A-line, hem trails the stride
                t0 = w0 * sc * .62; t1 = w1 * sc * .86; ym = top + (bot - top) * .45
                fu, bu = t1 + d * hm * .6, t1 - d * hm  # hem front / back reach (in the facing direction)
                mf, mb = t0 + 6, t0 + 6  # reach at mid-height (where the skirt passes the thighs)
                if _LEGSK[0] is not None:  # 29. 11.: walking - the fabric lies on the thighs and falls from the knees; the legs never pierce its sides
                    lg_, hw_ = _LEGSK[0]; us = []; ms = []
                    for sg in lg_:
                        def at(yy):  # the leg's x at height yy (between hip and knee, or knee and foot)
                            for (ax, ay), (bx, by) in zip(sg[:-1], sg[1:]):
                                if (ay - yy) * (by - yy) <= 0 and ay != by: return d * (ax + (bx - ax) * (yy - ay) / (by - ay) - off)
                            return None
                        ku = d * (sg[1][0] - off); xu = at(bot); xu = ku if xu is None else xu
                        us.append(ku + .4 * (xu - ku)); mu_ = at(ym)
                        if mu_ is not None: ms.append(mu_)
                    fu0, bu0, mf0, mb0 = fu, bu, mf, mb
                    if us:
                        cap = 70 if outfit == 'coat' else 999  # a coat opens at the split instead of ballooning
                        fu = max(t1 + d * hm * .2, min(t1 + cap, max(us) + hw_ - 4)); bu = max(t1 - d * hm * .3, min(t1 + cap, -min(us) + hw_ - 4))
                    if ms: mf = max(mf, max(ms) + hw_ + 2); mb = max(mb, -min(ms) + hw_ + 2)
                    if _SITB[0] is not None and len(_SITB[0]) > 2 and os.environ.get('RM_SITSKIRT_OLD') != '1':  # 3. 12. (selftest chain: the skirt flicked in the frame she finished standing up): while sitting down / standing up the
                        wl_ = min(1.0, max(_SITB[0][0], _SITB[0][2]) * 4.0)  # leg-following skirt blends in from the standing skirt as the hips move (it switched in one frame)
                        fu, bu, mf, mb = (fu0 + (fu - fu0) * wl_, bu0 + (bu - bu0) * wl_, mf0 + (mf - mf0) * wl_, mb0 + (mb - mb0) * wl_)
                if _LEAN[0] and _DRAPE[0] < .5 and os.environ.get("RM_SKIRT_OLD") != "1": bu = max(t0 + 2, bu - abs(_LEAN[0]) * 1.4 * (1 - 2 * _DRAPE[0]))  # 29. 11.: bending forward, the back hem stays on the legs (no wedge behind the hips)
                def side(u0, um, u1):  # quad control so the edge passes through (um, ym)
                    return 2 * um - (u0 + u1) / 2
                cf, cb = side(t0, mf, fu), side(t0, mb, bu)
                p.moveTo(off - d * t0, top); p.lineTo(off + d * t0, top)
                p.quadTo(off + d * cf, ym, off + d * fu, bot); p.quadTo(off + d * (fu - bu) / 2, bot + 10, off - d * bu, bot)
                p.quadTo(off - d * cb, ym, off - d * t0, top)
                p.close()
            else:
                p.moveTo(off - w0 * sc, top); p.lineTo(off + w0 * sc, top); p.lineTo(off + w1 * sc + hm, bot); p.quadTo(off + hm, bot + 12, off - w1 * sc + hm, bot); p.close()
        shape(c, p, col, lw); return p
    if outfit == 'dress': sk(70, 122, BODY_BOT - 70, BODY_BOT + 62, spec['suit'])  # 27. 11.: knee-length flared party dress
    AD = spec.get('rig') == 'adult'; cl = 210 if AD else 96; kl = 150 if AD else 44  # adult rig: mid-calf coat, knee-length skirt
    if outfit == 'coat':
        sk(80, 98, BODY_BOT - 70, BODY_BOT + cl, spec['suit'])
        c.drawLine(off + (d * 30 if prof else 4), BODY_BOT + 10, off + (d * 34 if prof else 6), BODY_BOT + cl + 4, ink(lw * .55))
    elif outfit == 'blouse_skirt' or (AD and spec.get('skirt') and outfit in ('cardigan', 'sweater', 'jacket', 'uniform')): sk(80, 90, BODY_BOT - 66, BODY_BOT + kl, spec.get('skirt', '#2E3A4F'))


def _body_details(c, spec, outfit, prof, d, lw):
    T, B = BODY_TOP, BODY_BOT
    if outfit == 'blouse_skirt':
        c.drawRect(skia.Rect(-92, B - 66, 92, B + 10), fp(spec.get('skirt', '#2E3A4F'))); c.drawLine(-92, B - 66, 92, B - 66, ink(lw * .7))
    if prof:  # buttons / placket near the front edge, neckline at the front
        if outfit in ('pajamas', 'blouse_skirt', 'coat'):
            for yy in (T + 80, T + 130, T + 180) if outfit != 'blouse_skirt' else (T + 70, T + 112, T + 154):
                c.drawCircle(d * 30, yy, 4.5, fp(shade(spec['suit'], 1.15 if outfit != 'coat' else .6)))
            col = skia.Path(); col.moveTo(d * 4, T - 2); col.quadTo(d * 26, T + 26, d * 38, T + 22); c.drawPath(col, ink(lw * .6))
        elif outfit in ('tshirt', 'sweater', 'dress'):
            nk = skia.Path(); nk.moveTo(d * 10, T); nk.quadTo(d * 26, T + 22, d * 38, T + 16); c.drawPath(nk, ink(lw * .6))
        if outfit == 'hoodie':
            hd = skia.Path(); hd.moveTo(-d * 6, T - 8); hd.quadTo(-d * 56, T - 4, -d * 44, T + 60); hd.quadTo(-d * 20, T + 30, -d * 6, T - 8); hd.close()
            shape(c, hd, shade(spec['suit'], .9), lw * .7)
        if outfit == 'coat':
            by = B - 74; c.drawRect(skia.Rect(-48, by - 13, 48, by + 13), fp(shade(spec['suit'], .82)))
        fo = skia.Path(); fo.moveTo(d * 20, B - 60); fo.quadTo(d * 2, B - 48, -d * 10, B - 56); c.drawPath(fo, ink(lw * .32, shade(spec['suit'], .72)))
    else:  # back: shoulder-blade folds, centre seam on coats, hood on hoodies, collar band on shirts
        fc = shade(spec['suit'], .72)
        for sx in (-1, 1):
            fo = skia.Path(); fo.moveTo(sx * 18, T + 70); fo.quadTo(sx * 40, T + 84, sx * 50, T + 116); c.drawPath(fo, ink(lw * .32, fc))
            fo = skia.Path(); fo.moveTo(sx * 70, B - 96); fo.quadTo(sx * 52, B - 84, sx * 44, B - 92); c.drawPath(fo, ink(lw * .32, fc))
        if outfit == 'coat':
            c.drawLine(0, T + 130, 0, B, ink(lw * .5)); by = B - 74; c.drawRect(skia.Rect(-90, by - 14, 90, by + 14), fp(shade(spec['suit'], .82)))
        if outfit == 'hoodie':
            hd = skia.Path(); hd.moveTo(-58, T - 4); hd.quadTo(0, T - 16, 58, T - 4); hd.quadTo(56, T + 70, 0, T + 92); hd.quadTo(-56, T + 70, -58, T - 4); hd.close()
            shape(c, hd, shade(spec['suit'], .92), lw * .7); c.drawLine(0, T + 30, 0, T + 88, ink(lw * .35, fc))
        if outfit in ('pajamas', 'blouse_skirt', 'suit', 'coat'):
            cb = skia.Path(); cb.moveTo(-34, T - 2); cb.quadTo(0, T + 14, 34, T - 2); c.drawPath(cb, ink(lw * .55))


# ---------------------------------------------------------------- heads

def _head_profile_real(R, d):
    """P13 (4. 12.): realistic adult profile - skull + a face line with brow ridge, nose, lips, chin and jaw angle."""
    sk = skia.Path(); sk.addOval(skia.Rect(-R * 1.02, -R * 1.02, R * .9, R * .72))
    f = [(.86, -72), (.95, -40), (1.0, -16), (.95, -4), (1.08, 16), (1.2, 32), (1.06, 40), (1.0, 44), (1.04, 56), (.99, 64), (1.02, 72),
         (.96, 82), (.99, 98), (.86, 114), (.55, 120), (.2, 112), (-.25, 84), (-.4, 40), (-.2, -20), (.3, -70)]
    pts = [(d * R * x, y) for (x, y) in f]; fp_ = skia.Path(); fp_.moveTo(*pts[0])
    for i in range(1, len(pts) - 1):
        mx_, my_ = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2; fp_.quadTo(pts[i][0], pts[i][1], mx_, my_)
    fp_.lineTo(*pts[-1]); fp_.close()
    return skia.Op(sk, fp_, skia.PathOp.kUnion_PathOp) or sk


def _head_profile(R, d, spec):
    """Round skull with a small nose, a soft chin and a flat-ish face plane on the side it looks to."""
    if spec.get('face') == 'real' and spec.get('rig') == 'adult' and spec.get('age') != 'child': return _head_profile_real(R, d)
    chin = float(spec.get('chin', .085 if spec.get('lashes') else .11)); p = skia.Path()
    for i in range(145):
        th = i / 144 * 2 * math.pi; x, y = math.cos(th), math.sin(th)
        fx = x * d  # >0 = the face side
        thc = math.atan2(.78, .62 * 1.0)  # chin direction (down-front)
        dc = math.atan2(math.sin(th - (thc if d > 0 else math.pi - thc)), math.cos(th - (thc if d > 0 else math.pi - thc)))
        r_ = R * (1 + chin * 1.4 * math.exp(-(dc / .42) ** 2) - .05 * max(0, fx) * math.exp(-((y + .1) / .5) ** 2))
        (p.moveTo if i == 0 else p.lineTo)(r_ * x, r_ * y)
    p.close()
    n = skia.Path(); n.moveTo(d * (R * .9), 2); n.cubicTo(d * (R + 14), 10, d * (R + 16), 26, d * (R * .93), 32); n.lineTo(d * R * .8, 30); n.close()
    return skia.Op(p, n, skia.PathOp.kUnion_PathOp) or p


def _ear(c, x, spec, lw, d=1):
    er = skia.Path(); er.addOval(skia.Rect(x - 14, -2, x + 14, 40)); shape(c, er, spec['skin'], lw * .8)
    ei = skia.Path(); ei.moveTo(x + d * 3, 8); ei.quadTo(x - d * 6, 18, x + d * 1, 30); c.drawPath(ei, ink(lw * .4, shade(spec['skin_d'], .7)))


def _face_profile(c, R, d, spec, eyes, mouth, brow, brow_tilt, pupil, lw, xtra, key):
    ex, eyy = d * 52, 0; sq = .62; out = d
    FA = kit._FACE[0] if spec.get('rig') == 'adult' else None
    if FA:
        brow, brow_tilt = FA['brow'] + FA.get('asym', 0.0) * .3, FA['tilt']
        if FA.get('mouth') and mouth not in ('open', 'mid', 'o'): mouth = FA['mouth']
        XF_ = FA.get('x') or {}
        kit._eye_adult(c, ex, eyy, sq, spec, lw, pupil, d * .9, out, 0.0 if eyes == 'closed' else FA['open'], FA.get('py', 0.0), XF_.get('cheek', 0.0), XF_.get('crow', 0.0))
    elif eyes in ('dot', 'wide', 'half'):
        if eyes == 'wide': _eye_v4(c, ex, eyy - 2, sq, spec, lw, pupil, d * .9, out, lid=False, k=1.2)
        elif eyes == 'dot': _eye_v4(c, ex, eyy, sq, spec, lw, pupil, d * .9, out)
        else:
            c.save(); c.clipRect(skia.Rect(ex - 26, eyy - 1, ex + 26, eyy + 26)); _eye_v4(c, ex, eyy, sq, spec, lw, pupil, d * .9, out, lid=False); c.restore()
            lid = skia.Path(); lid.moveTo(ex - 10, eyy + 1); lid.quadTo(ex, eyy - 5, ex + 10, eyy + 1); c.drawPath(lid, ink(lw * 1.2))
    elif eyes == 'closed':
        e = skia.Path(); e.moveTo(ex - 9, eyy); e.quadTo(ex, eyy + 8, ex + 9, eyy); c.drawPath(e, ink(lw * .8))
        if spec.get('lashes'): c.drawLine(ex + d * 7, eyy + 4, ex + d * 13, eyy + 10, ink(lw * .5))
    elif eyes == 'joy':
        e = skia.Path(); e.moveTo(ex - 10, eyy + 5); e.quadTo(ex, eyy - 12, ex + 10, eyy + 5); c.drawPath(e, ink(lw * .95))
    by = eyy - 31 - brow * 10; _brow_v4(c, ex - d * 2, by, .7, out, brow_tilt * 10, spec, lw, not spec.get('lashes'))
    bl = spec.get('blush', '#F08C8C' if spec.get('lashes') else '#E8907C')
    c.drawOval(skia.Rect(d * 34 - 20, 18, d * 34 + 20, 38), fp(bl, 190 if xtra.get('blushing') else (105 if spec.get('lashes') else 45), blur=6))
    REAL_ = spec.get('face') == 'real' and spec.get('rig') == 'adult' and spec.get('age') != 'child'
    mx, my = (d * 92, 64) if REAL_ else (d * 74, 52); lc = spec.get('lips'); mc = shade(lc, .42) if lc else INK
    mouth = {'beam': 'open', 'shout': 'grin', 'pressed': 'flat'}.get(mouth, mouth)  # 1. 12.: new front mouths -> nearest profile shape
    if mouth in ('smile', 'soft'):
        m = skia.Path(); m.moveTo(d * 62, my - 3); m.quadTo(d * 72, my + 5, d * 82, my - 1); c.drawPath(m, ink(lw * .62, mc))
        if lc: c.drawOval(skia.Rect(mx - 6, my + 3, mx + 6, my + 9), fp(lc, 150, blur=1.2))
    elif mouth in ('grin', 'open', 'mid', 'o'):
        w_ = {'grin': 14, 'open': 12, 'mid': 9, 'o': 7}[mouth]; h_ = {'grin': 20, 'open': 18, 'mid': 12, 'o': 13}[mouth]
        mp = skia.Path(); mp.moveTo(d * (82 - w_ * 1.6), my - 4); mp.lineTo(d * 84, my - 6)
        mp.cubicTo(d * 84, my + h_ * .7, d * (82 - w_), my + h_, d * (82 - w_ * 1.6), my - 4); mp.close()
        c.drawPath(mp, fp('#5A1A1E'))
        if mouth in ('grin', 'open'):
            c.save(); c.clipPath(mp, doAntiAlias=True); c.drawRect(skia.Rect(-200, my - 8, 200, my + 1), fp('#FAFAF4')); c.restore()
        c.drawPath(mp, ink(lw * .6))
    elif mouth == 'frown':
        m = skia.Path(); m.moveTo(d * 64, my + 6); m.quadTo(d * 72, my - 2, d * 82, my + 4); c.drawPath(m, ink(lw * .62, mc))
    elif mouth == 'wavy':
        m = skia.Path(); m.moveTo(d * 62, my + 2); m.quadTo(d * 68, my - 4, d * 72, my + 2); m.quadTo(d * 77, my + 7, d * 82, my); c.drawPath(m, ink(lw * .6, mc))
    elif REAL_:  # P13: closed lips meeting at the face line, a short corner
        c.drawLine(d * 84, my + 1, d * 100, my, ink(lw * .62, mc)); c.drawLine(d * 84, my + 1, d * 80, my + 4, ink(lw * .5, mc))
    else:  # flat, pout, smirk
        c.drawLine(d * 64, my + 2, d * 82, my + (0 if mouth != 'smirk' else -4), ink(lw * .62, mc))
    if xtra.get('tears'):
        tx_, ty_ = ex - d * 4, eyy + 26; t_ = skia.Path(); t_.moveTo(tx_, ty_ - 10); t_.cubicTo(tx_ + 7, ty_, tx_ + 6, ty_ + 7, tx_, ty_ + 7)
        t_.cubicTo(tx_ - 6, ty_ + 7, tx_ - 7, ty_, tx_, ty_ - 10); t_.close(); shape(c, t_, '#A9D8F2', lw * .45)
    if xtra.get('bags'):
        bg = skia.Path(); bg.moveTo(ex - 8, eyy + 19); bg.quadTo(ex, eyy + 24, ex + 8, eyy + 19); c.drawPath(bg, ink(lw * .45, shade(spec['skin_d'], .82)))
    nc = shade(spec['skin_d'], .66); n2 = skia.Path()
    if REAL_: n2.moveTo(d * (R * 1.0), 40); n2.quadTo(d * (R * .9), 38, d * (R * .93), 28)  # P13: nostril wing
    else: n2.moveTo(d * (R * .86), 26); n2.quadTo(d * (R * .8), 22, d * (R * .82), 16)
    c.drawPath(n2, ink(lw * .45, nc))


# ---- hair, profile (d = facing direction); all in head units, head centre 0, 0, radius R

def _mia_prof_back(R, d):  # the mane behind the head, falling down the back to the waist
    return _smooth([(10, -R * .86), (-40, -R * .94), (-R * .86, -R * .74), (-R * 1.2, -R * .1), (-R * 1.12, R * .6), (-R * 1.3, R * 1.2),
                    (-R * 1.14, R * 1.8), (-R * 1.34, R * 2.3), (-R * 1.0, R * 2.6), (-R * .7, R * 2.35), (-R * .5, R * 2.5),
                    (-R * .36, R * 1.9), (-R * .42, R * 1.2), (-R * .2, R * .7), (0, R * .2), (R * .4, -R * .4)], d)


def _mia_prof_front(R, d):  # crown + the curtain in front of the ear down over the shoulder
    return _smooth([(R * .72, -R * .58), (R * .42, -R * .98), (0, -R * 1.1), (-R * .62, -R * .96), (-R * 1.02, -R * .42), (-R * 1.06, R * .3),
                    (-R * .86, R * .9), (-R * .74, R * 1.5), (-R * .5, R * 2.05), (-R * .18, R * 2.2), (-R * .02, R * 1.86), (R * .08, R * 1.4),
                    (-R * .02, R * .9), (R * .08, R * .36), (R * .2, -R * .1), (R * .44, -R * .42)], d)


def _mia_bun_prof(R, d):
    return _smooth([(R * .74, -R * .56), (R * .44, -R * .98), (0, -R * 1.08), (-R * .62, -R * .94), (-R * 1.02, -R * .4), (-R * 1.04, R * .14),
                    (-R * .9, R * .5), (-R * .62, R * .5), (-R * .32, R * .2), (-R * .16, -R * .06), (R * .12, -R * .18), (R * .3, -R * .3), (R * .5, -R * .44)], d)


LEO_PROF = [(86, -58), (66, -72), (90, -98), (60, -106), (58, -134), (28, -130), (12, -156), (-14, -140), (-44, -152), (-58, -128),
            (-92, -124), (-92, -98), (-114, -76), (-102, -56), (-110, -24), (-98, -6), (-100, 28), (-80, 26), (-56, 4), (-30, -16),
            (0, -24), (4, 10), (16, 8), (22, -38), (54, -58)]  # alternating lock tips / valleys from the fringe tip, then nape, ear gap, sideburn


def _leo_prof(R, d, sway):
    k = R / 100.0; pts = []
    for i, (x, y) in enumerate(LEO_PROF):
        a = .02 * math.sin(sway * 2 + i) if i < 16 and i % 2 == 0 else 0.0
        pts.append(((x * math.cos(a) - (y + 40) * math.sin(a)) * k * d, (x * math.sin(a) + (y + 40) * math.cos(a) - 40) * k))
    p = skia.Path(); p.moveTo(*pts[0])
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        if i < 16:
            nx, ny = (x0 + x1) / 2, (y0 + y1) / 2 + 40 * k; dd = math.hypot(nx, ny) or 1; nx, ny = nx / dd, ny / dd; L = math.hypot(x1 - x0, y1 - y0); dx, dy = x1 - x0, y1 - y0
            if i % 2: p.cubicTo(x0 + dx * .2 + nx * .3 * L, y0 + dy * .2 + ny * .3 * L, x0 + dx * .75 + nx * .26 * L, y0 + dy * .75 + ny * .26 * L, x1, y1)  # round lock back
            else: p.cubicTo(x0 + dx * .3 - nx * .06 * L, y0 + dy * .3 - ny * .06 * L, x0 + dx * .7 + nx * .02 * L, y0 + dy * .7 + ny * .02 * L, x1, y1)
        else: p.lineTo(x1, y1)
    p.close(); return _rounded(p, 9 * k)


def _strands(c, pts_list, R, d, w, colr, a=255):
    for pts in pts_list:
        c.drawPath(_smooth([(x * R, y * R) for (x, y) in pts], d, close=False), ink(w, colr, a))


def _hair_profile(c, head, R, d, spec, light, key, lw, sway, behind):
    hc = spec['hair_col']; hair = spec.get('hair')
    if spec.get('mia5') and hair == 'wavy':
        p = _mia_prof_back(R, d) if behind else _mia_prof_front(R, d)
        if behind:
            _hair_fill(c, p, shade(hc, .9), R); c.save(); c.clipPath(p, doAntiAlias=True)
            if key: _cel(c, p, shade(hc, .76), light * 18, -4, 230)
            _strands(c, [[(-1.0, .2), (-1.1, .9), (-1.0, 1.6), (-1.1, 2.2)], [(-.6, .5), (-.7, 1.2), (-.6, 1.8), (-.7, 2.3)]], R, d, lw * .42, shade(hc, .62))
            c.restore(); c.drawPath(p, ink(lw)); return
        if key: c.save(); c.clipPath(head, doAntiAlias=True); cs_ = skia.Path(p); cs_.offset(-light * 3, 9); c.drawPath(cs_, fp(spec['skin_d'], 200, blur=3)); c.restore()
        _hair_fill(c, p, hc, R); c.save(); c.clipPath(p, doAntiAlias=True)
        if key:
            _cel(c, p, shade(hc, .78), light * 14, 6, 220)
            if key['rim_a'] > 0: _cel(c, p, key['rim'], -light * 5, 2, 255 * key['rim_a'], skia.BlendMode.kScreen)
        _strands(c, [[(.5, -.8), (0, -1.0), (-.6, -.8), (-.95, -.2)], [(.3, -.5), (-.2, -.7), (-.7, -.4), (-.86, .4), (-.6, 1.4)],
                     [(.06, .2), (-.2, .7), (-.3, 1.3), (-.2, 1.9)], [(-.5, .4), (-.62, 1.0), (-.5, 1.7)]], R, d, lw * .42, shade(hc, .64))
        sh = _smooth([(.36, -.86), (0, -1.0), (-.5, -.86)], d, close=False); sh = skia.Path(); sh.moveTo(d * .3 * R, -.86 * R); sh.quadTo(d * -.1 * R, -1.04 * R, d * -.5 * R, -.86 * R)
        c.drawPath(sh, ink(lw * 1.5, shade(hc, 1.4), 150)); c.drawPath(sh, ink(lw * .45, '#FFF0C0', 150))
        c.restore(); c.drawPath(p, ink(lw))
        fl = skia.Path(); fl.moveTo(-d * R * 1.04, -R * .1); fl.quadTo(-d * R * 1.2, -R * .02, -d * R * 1.22, R * .14); c.drawPath(fl, ink(lw * .4, shade(hc, .62)))
    elif spec.get('mia5') and hair == 'wavy_bun':
        bx, by, rx, ry = -d * R * .56, -R * 1.0 + 2 * math.sin(sway), 50, 46
        b = skia.Path(); b.addOval(skia.Rect(bx - rx, by - ry, bx + rx, by + ry))
        if behind and spec.get('pony'):  # 27. 11. 2026: high ponytail from the crown, falling behind the neck past the shoulder
            sw = 12 * math.sin(sway * 1.2); bx, by = -d * R * .62, -R * .92
            ctrl = [(bx, by), (-d * R * 1.3, -R * .9), (-d * R * 1.5 + sw * .4, R * .2), (-d * R * 1.12 + sw, R * 1.6)]
            tail = kit._tube(kit._bezier(ctrl), 0, 1, 72, 12, 22)
            kit._pony_draw(c, tail, hc, light, key, lw, [kit._strand_along(ctrl, d * 4), kit._strand_along(ctrl, -d * 10), kit._strand_along(ctrl, d * 14)])
            sc = skia.Path(); sc.addRRect(skia.RRect.MakeRectXY(skia.Rect(bx - 18, by - 26, bx + 18, by + 26), 10, 10)); shape(c, sc, spec.get('scrunchie', '#D9737A'), lw * .7)
            return
        if behind:
            c.drawPath(b, skia.Paint(AntiAlias=True, Shader=radial(bx - light * 16, by - 18, rx * 1.5, [hx(shade(hc, 1.2)), hx(hc), hx(shade(hc, .78))], [0, .55, 1])))
            c.save(); c.clipPath(b, doAntiAlias=True)
            for k_, (s0, sw_, f) in enumerate(((160, 230, .82), (190, 200, .55))):
                a_ = skia.Path(); a_.addArc(skia.Rect(bx - rx * f, by - ry * f + 4, bx + rx * f, by + ry * f + 4), s0, sw_); c.drawPath(a_, ink(lw * .45, shade(hc, .6)))
            c.restore(); c.drawPath(b, ink(lw)); return
        p = _mia_bun_prof(R, d); _hair_fill(c, p, hc, R); c.save(); c.clipPath(p, doAntiAlias=True)
        if key: _cel(c, p, shade(hc, .78), light * 14, 6, 220)
        _strands(c, [[(.6, -.6), (.1, -.86), (-.4, -.9)], [(.3, -.3), (-.2, -.5), (-.5, -.8)], [(-.8, .3), (-.7, -.2), (-.6, -.7)]], R, d, lw * .42, shade(hc, .64))
        c.restore(); c.drawPath(p, ink(lw))
        for k_ in (0, 1):  # baby hairs at the temple instead of a tendril
            bh = skia.Path(); bh.moveTo(d * R * (.3 - .08 * k_), -R * (.36 - .04 * k_)); bh.quadTo(d * R * (.38 - .08 * k_), -R * (.2 - .04 * k_), d * R * (.3 - .08 * k_), -R * (.1 - .04 * k_))
            c.drawPath(bh, ink(lw * .45, shade(hc, .66)))
    elif spec.get('leo5') and hair == 'messy':
        if behind: return
        p = _leo_prof(R, d, sway)
        if key: c.save(); c.clipPath(head, doAntiAlias=True); cs_ = skia.Path(p); cs_.offset(-light * 3, 9); c.drawPath(cs_, fp(spec['skin_d'], 200, blur=3)); c.restore()
        _hair_fill(c, p, hc, R); c.save(); c.clipPath(p, doAntiAlias=True)
        if key:
            _cel(c, p, shade(hc, .74), light * 18, 6, 230)
            if key['rim_a'] > 0: _cel(c, p, key['rim'], -light * 6, 2, 255 * key['rim_a'], skia.BlendMode.kScreen)
        _strands(c, [[(-.3, -1.5), (0, -1.3), (.4, -1.0), (.8, -.6)], [(-.7, -1.3), (-.4, -1.1), (0, -.8), (.4, -.6)],
                     [(-1.0, -1.0), (-.9, -.6), (-.86, -.2), (-.9, .2)], [(.1, -1.6), (.36, -1.4), (.6, -1.1), (.76, -.8)]], R, d, lw * .45, shade(hc, .6))
        gl = skia.Path(); gl.moveTo(d * -.3 * R, -1.34 * R); gl.quadTo(d * 0 * R, -1.42 * R, d * .3 * R, -1.26 * R); c.drawPath(gl, ink(lw * 1.2, shade(hc, 1.4), 140))
        c.restore(); c.drawPath(p, ink(lw))
    elif not behind and spec.get('rig') == 'adult' and hair in ('waves', 'crew', 'side_part', 'low_bun'):
        # 29. 11. (user: "the hair is a different height from the side than from the front"): the crown matches the front
        # view of kit._hair_adult (crew -R-10, side_part -R-22, low_bun ~-R-24, waves ~-R-32); waves keep their volume at the back
        top = {'crew': R + 10, 'side_part': R + 22, 'low_bun': R + 24, 'waves': R + 32}[hair]
        if hair == 'waves':
            pts = [(R * .62, -R * .52), (R * .42, -top * .9), (0, -top), (-R * .62, -top * .92), (-R - 22, -R * .45), (-R - 16, R * .2),
                   (-R * .7, R * .42), (-R * .42, R * .22), (-R * .3, -R * .1), (R * .1, -R * .42)]
        elif hair == 'low_bun':
            pts = [(R * .6, -R * .55), (R * .3, -top * .92), (-R * .2, -top), (-R * .82, -R * .8), (-R - 6, -R * .1), (-R * .9, R * .38),
                   (-R * .55, R * .2), (-R * .3, -R * .15), (R * .15, -R * .45)]
        elif spec.get('face') == 'real' and hair in ('side_part', 'crew'):  # P13: real short hair from the side - low crown, forehead hairline, sideburn
            pts = [(R * .66, -R * .52), (R * .5, -R - 8), (R * .05, -R - 14), (-R * .55, -R - 6), (-R * .95, -R * .62), (-R - 6, -R * .05),
                   (-R * .9, R * .38), (-R * .6, R * .3), (-R * .3, R * .02), (R * .02, R * .08), (R * .1, -R * .25), (R * .3, -R * .46)]
        else:
            pts = [(R * .58, -R * .6), (R * .3, -top * .95), (-R * .25, -top), (-R * .85, -R * .78), (-R - 4, -R * .15), (-R * .88, R * .22),
                   (-R * .55, R * .05), (-R * .32, -R * .25), (R * .15, -R * .5)]
        p = _smooth(pts, d); _hair_fill(c, p, hc, R); c.drawPath(p, ink(lw))
        if spec.get('face') == 'real' and hair in ('side_part', 'crew'):
            for (x0, y0, x1, y1, x2, y2) in ((.5, -1.0, .1, -1.05, -.5, -.9), (.4, -.85, -.1, -.95, -.7, -.6), (.2, -.65, -.3, -.7, -.8, -.25)):
                st = skia.Path(); st.moveTo(d * R * x0, R * y0); st.quadTo(d * R * x1, R * y1, d * R * x2, R * y2); c.drawPath(st, ink(lw * .35, shade(hc, 1.7)))
        if hair == 'waves':
            for k in range(3): st = skia.Path(); st.moveTo(d * (-R * (.1 + .3 * k)), -top * (.86 - .08 * k)); st.quadTo(d * (-R * (.3 + .3 * k)), -R * (.3 - .1 * k), d * (-R * (.5 + .25 * k)), R * .05 * k); c.drawPath(st, ink(lw * .3, shade(hc, .65)))
    elif not behind and hair not in ('bald', 'none'):  # any other puppet: a simple cap
        p = _smooth([(R * .6, -R * .7), (0, -R * 1.08), (-R * .8, -R * .8), (-R * 1.06, -R * .1), (-R * .9, R * .4), (-R * .5, R * .2),
                     (-R * .1, -R * .2), (R * .3, -R * .4)], d)
        shape(c, p, hc, lw)


# ---- hair, back view

def _nape_cap(R, grow, short=False):
    """Hair seen from behind: covers the whole back of the head down behind the ears, with a soft hairline dipping to the nape,
    so only a narrow strip of neck skin shows (no blank 'face' under a fringe)."""
    rr = R + grow; low = R * (.86 if short else .92); mid = R * (.7 if short else .78)
    p = skia.Path(); p.moveTo(-rr * .98, -R * .1)
    p.arcTo(skia.Rect(-rr, -rr, rr, rr), 186, 168, False)
    p.cubicTo(rr * 1.0, R * .3, rr * .86, low * .9, R * .62, low)
    p.cubicTo(R * .36, low + 4, R * .2, mid - 6, 0, mid)
    p.cubicTo(-R * .2, mid - 6, -R * .36, low + 4, -R * .62, low)
    p.cubicTo(-rr * .86, low * .9, -rr * 1.0, R * .3, -rr * .98, -R * .1); p.close(); return p


def _hair_back_view(c, R, spec, light, key, lw, sway):
    hc = spec['hair_col']; hair = spec.get('hair')
    if spec.get('mia5') and hair == 'wavy':
        c.save(); c.scale(.74, 1); kit._hair5_back(c, R, 0, hc, light, key, lw, sway, back_view=True); c.restore()
        # crown seen from behind: soft whorl of strands meeting at the back of the head, no part line
        c.save(); c.scale(.74, 1)
        for sx in (-1, 1):
            st = skia.Path(); st.moveTo(sx * 8, -R * 1.2); st.cubicTo(sx * R * .5, -R * 1.1, sx * R * .8, -R * .4, sx * R * .7, R * .6)
            c.drawPath(st, ink(lw * .45, shade(hc, .66)))
        c.restore()
    elif spec.get('mia5') and hair == 'wavy_bun':
        cap = _nape_cap(R, 9)
        _lit(c, cap, hc, shade(hc, .78), light, key, lw); c.save(); c.clipPath(cap, doAntiAlias=True)
        for k_ in range(-3, 4):
            if k_ == 0: continue
            st = skia.Path(); st.moveTo(k_ * R * .26, R * .78); st.quadTo(k_ * R * .32, -R * .3, k_ * 6, -R * 1.0); c.drawPath(st, ink(lw * .42, shade(hc, .64)))
        c.restore(); c.drawPath(cap, ink(lw))
        if spec.get('pony'):  # 27. 11. 2026: ponytail seen from behind, down the middle of the back
            sw = 10 * math.sin(sway * 1.2); ctrl = [(0, -R * .9), (R * .2, -R * .2), (-R * .15 + sw * .5, R * .8), (R * .05 + sw, R * 1.7)]
            tail = kit._tube(kit._bezier(ctrl), 0, 1, 80, 14, 22)
            kit._pony_draw(c, tail, hc, light, key, lw, [kit._strand_along(ctrl, -6), kit._strand_along(ctrl, 12), kit._strand_along(ctrl, -16)])
            sc = skia.Path(); sc.addRRect(skia.RRect.MakeRectXY(skia.Rect(-30, -R * .98, 30, -R * .74), 10, 10)); shape(c, sc, spec.get('scrunchie', '#D9737A'), lw * .7)
        else: kit._bun5_back(c, R, hc, light, key, lw, sway)
        for sx in (-1, 1):  # baby hairs at the nape
            n = skia.Path(); n.moveTo(sx * 26, R * .74); n.quadTo(sx * 30, R * .86, sx * 24, R * .96); c.drawPath(n, ink(lw * .4, shade(hc, .66)))
    elif spec.get('leo5') and hair == 'messy':
        sil, _ = kit._leo5_paths(R, 0, sway); cap = _nape_cap(R, 5, short=True)
        hair_p = skia.Op(sil, cap, skia.PathOp.kUnion_PathOp) or sil
        _hair_fill(c, hair_p, hc, R); c.save(); c.clipPath(hair_p, doAntiAlias=True)
        if key:
            _cel(c, hair_p, shade(hc, .74), light * 18, 6, 230)
            if key['rim_a'] > 0: _cel(c, hair_p, key['rim'], -light * 6, 2, 255 * key['rim_a'], skia.BlendMode.kScreen)
        for k_ in (-2.6, -1.3, 1.3, 2.6):  # a few locks curling from the crown whorl down to the nape
            st = skia.Path(); st.moveTo(k_ * 8, -R * .86); st.cubicTo(k_ * R * .18, -R * .5, k_ * R * .34, -R * .1, k_ * R * .26, R * .62); c.drawPath(st, ink(lw * .45, shade(hc, .62)))
        wh = skia.Path(); wh.addArc(skia.Rect(-22, -R * .98, 22, -R * .62), 200, 260); c.drawPath(wh, ink(lw * .45, shade(hc, .62)))
        c.restore(); c.drawPath(hair_p, ink(lw))
    elif hair not in ('bald', 'none'):
        shape(c, _nape_cap(R, 4, short=True), hc, lw)


def _extras_view(c, R, d, spec, lw, prof):
    """27. 11. 2026: side-character extras the profile / back views were missing: a bun, a beanie, glasses (profile)."""
    hc = spec.get('hair_col', '#1C1B22')
    if spec.get('hair') == 'bun' and not spec.get('mia5'):
        bx, by = (-d * R * .62, -R * .86) if prof else (0, -R * .9)
        b = skia.Path(); b.addCircle(bx, by, 42); shape(c, b, hc, lw)
        c.drawArc(skia.Rect(bx - 26, by - 26, bx + 26, by + 26), 200, 120, False, ink(lw * .4, shade(hc, .7)))
    if spec.get('hair') == 'low_bun':  # adult rig: low bun at the nape
        bx, by = (-d * R * .8, R * .3) if prof else (0, R * .62)
        b = skia.Path(); b.addCircle(bx, by, 36); shape(c, b, hc, lw)
        c.drawArc(skia.Rect(bx - 22, by - 22, bx + 22, by + 22), 200, 120, False, ink(lw * .4, shade(hc, .6)))
    hat_ = spec.get('hat')
    if hat_ == 'headscarf':  # adult rig hats in profile / back (27. 11. 2026)
        hc_ = spec.get('hat_col', '#6E6A58'); fo = skia.Path(); fo.moveTo(-R - 14, 30)
        fo.cubicTo(-R - 22, -R - 10, -50, -R - 34, 0, -R - 34); fo.cubicTo(50, -R - 34, R + 22, -R - 10, R + 14, 30)
        fo.cubicTo(R + 6, 70, 40, R + 6, 0, R + 10); fo.cubicTo(-40, R + 6, -R - 6, 70, -R - 14, 30); fo.close()
        if prof:  # 2. 12. (user, ep. 4: walking left she looked turned backwards): the face opening mirrors with d (it stayed on the right)
            xa_, xb_ = sorted((d * -.52 * R, d * 1.18 * R)); op_ = skia.Path(); op_.addOval(skia.Rect(xa_, -R * .62, xb_, R * 1.04)); fo = skia.Op(fo, op_, skia.PathOp.kDifference_PathOp)
            from . import chain as _CHN; cp_ = _CHN.local_pts(c, "headscarf", -d * R * .62, R * .62)
            if cp_:  # 3. 12.: the two tied ends on a Verlet chain - they trail back while she walks and swing when she stops
                for k_, (dx_, col_) in enumerate(((R * .1, shade(hc_, .8)), (0.0, shade(hc_, .9)))):
                    pts_ = _CHN.smooth([(px_ - d * dx_ * (i_ / max(1, len(cp_) - 1)), py_ + dx_ * .3 * (i_ / max(1, len(cp_) - 1))) for i_, (px_, py_) in enumerate(cp_)])
                    tl_, _l, _r = _CHN.ribbon(pts_, R * .34, R * .16); shape(c, tl_, col_, lw * .7)
            else:
                tl_ = skia.Path(); tl_.moveTo(-d * R * .55, R * .55); tl_.quadTo(-d * R * 1.05, R * .9, -d * R * .95, R * 1.35); tl_.lineTo(-d * R * .6, R * 1.2); tl_.quadTo(-d * R * .55, R * .9, -d * R * .3, R * .7); tl_.close()
                shape(c, tl_, shade(hc_, .9), lw * .7)  # the tied ends hang at the nape
        shape(c, fo, hc_, lw)
        if prof: c.save(); c.clipPath(fo, doAntiAlias=True); [c.drawCircle(k * 26 + (j % 2) * 13, j * 24, 3.2, fp(shade(hc_, 1.3), 150)) for k in range(-5, 6) for j in range(-6, 3)]; c.restore()
        if not prof: kit.poly(c, [(-12, -R * .2), (12, -R * .2), (0, R * .4)], shade(hc_, .85), lw * .6)
    elif hat_ == 'pilotka':  # profile / back: boat cap, star on the front edge (profile only)
        hc_ = spec.get('hat_col', '#7A7A52'); hc_ = '#7A7A52' if hc_ == '#2E2E38' else hc_; pk = skia.Path(); pk.moveTo(-R - 8, -40); pk.quadTo(-R, -R - 20, d * R * .2, -R - 34)
        pk.quadTo(R, -R - 20, R + 8, -40); pk.quadTo(0, -52, -R - 8, -40); pk.close(); shape(c, pk, hc_, lw)
        if prof: kit._star5(c, d * (R - 6), -R * .5 - 30, 12, spec.get('star_col', '#B8392E'))
    elif hat_ == 'tankcap':
        hc_ = spec.get('hat_col', '#2E2A26'); fo = skia.Path(); fo.moveTo(-R - 12, 46)
        fo.cubicTo(-R - 20, -R - 6, -50, -R - 30, 0, -R - 30); fo.cubicTo(50, -R - 30, R + 20, -R - 6, R + 12, 46); fo.close()
        if prof: xa_, xb_ = sorted((d * -.4 * R, d * 1.3 * R)); op_ = skia.Path(); op_.addOval(skia.Rect(xa_, -R * .5, xb_, R * 1.1)); fo = skia.Op(fo, op_, skia.PathOp.kDifference_PathOp)
        shape(c, fo, hc_, lw); c.save(); c.clipPath(fo, doAntiAlias=True)
        for xx in (-R * .5, 0, R * .5): c.drawLine(xx, -R - 30, xx * .7, -40, ink(lw * .8, shade(hc_, 1.5)))
        c.restore()
    elif hat_ in ('flatcap', 'helmet', 'peaked'):
        hc_ = spec.get('hat_col', {'flatcap': '#5A5446', 'helmet': '#5C6244', 'peaked': '#5E6650'}[hat_]); cr = skia.Path()
        if hat_ == 'flatcap': cr.moveTo(-R - 6, -44); cr.cubicTo(-R - 4, -R - 30, R + 10, -R - 34, R + 8, -44); cr.close()
        elif hat_ == 'helmet': cr.moveTo(-R - 22, -14); cr.cubicTo(-R - 18, -R - 52, R + 18, -R - 52, R + 22, -14); cr.quadTo(0, -34, -R - 22, -14); cr.close()
        else: cr.moveTo(-R - 4, -46); cr.lineTo(-R - 26, -R - 24); cr.quadTo(0, -R - 44, R + 26, -R - 24); cr.lineTo(R + 4, -46); cr.close()
        shape(c, cr, hc_, lw)
        if prof and hat_ != 'helmet':  # brim / visor toward the face
            br = skia.Path(); br.moveTo(d * 40, -48); br.quadTo(d * (R + 40), -50, d * (R + 46), -34); br.lineTo(d * 40, -38); br.close(); shape(c, br, '#2A2824' if hat_ == 'peaked' else shade(hc_, .86), lw * .8)
        if hat_ == 'peaked': kit.rect(c, -R - 2, -66, R + 2, -40, shade(hc_, .7), lw * .7, r=4)
    if spec.get('hat') == 'beret':  # 30. 11. (ep. 3, harcerze, refs soda.rar 01/02): soft beret low on the forehead, the crown pulled back over the crown of the head
        hc_ = spec.get('hat_col', '#3E4E36'); hc_ = '#3E4E36' if hc_ in ('#2E2E38', None) else hc_; sd_ = -d if prof else 1
        br = skia.Path(); br.moveTo(-sd_ * (R - 2), -R * .42); br.cubicTo(-sd_ * (R + 14), -R - 22, sd_ * R * .55, -R - 40, sd_ * (R + 26), -R * .58); br.quadTo(sd_ * R * .2, -R * .3, -sd_ * (R - 2), -R * .42); br.close(); shape(c, br, hc_, lw)
        c.drawLine(-sd_ * (R - 6), -R * .46, sd_ * (R + 10), -R * .56, ink(lw * .5, shade(hc_, .7))); kit.line(c, sd_ * 6, -R - 10, sd_ * 9, -R - 24, 7, shade(hc_, .8))
    if spec.get('hat') == 'beanie':
        hc_ = spec.get('hat_col', '#C8775A')
        bn = skia.Path(); bn.moveTo(-R - 6, -24); bn.cubicTo(-R - 8, -R - 72, R + 8, -R - 72, R + 6, -24); bn.close(); shape(c, bn, hc_, lw)
        rb = skia.Path(); rb.addRRect(skia.RRect.MakeRectXY(skia.Rect(-R - 10, -58, R + 10, -20), 16, 16)); shape(c, rb, shade(hc_, .86), lw)
        for k in range(-7, 8): c.drawLine(k * 14, -54, k * 14, -24, ink(lw * .3, shade(hc_, .66)))
        kit.circ(c, -d * 20 if prof else 0, -R - 60, 22, spec.get('pompom', '#F6EBD9'), lw * .7)
    if prof and spec.get('glasses'):
        ex = d * 52; c.drawCircle(ex, 0, 24, ink(lw * .7)); c.drawLine(ex - d * 24, -4, -d * 20, -10, ink(lw * .6))


# ---------------------------------------------------------------- the figure
_SITB = [None]  # (w 0..1, seated drop in local units): standing legs morph into the seated shape (sit_down / stand_up)
_LEAN = [0.0]  # degrees, set by the caller for one figure (shots.Actor), reset after drawing

def draw_view(c, x, y, s, spec, view, face=0.0, eyes='dot', mouth='smile', brow=0.0, brow_tilt=0.0, arms=('down', 'down'), tilt=0.0,
              bob=0.0, squash=0.0, light=-1, legs=None, pupil=0.0, breath=0.0, sway=0.0, sit=None, head_drop=0.0, shoulders_up=0.0,
              key=None, emotion=None, **_):
    AD = spec.get('rig') == 'adult'; _HS, _DH, _LL = kit.rig_geo(spec); _HE = HEGG * (1.16 if AD else 1.0); _HW = .92 if AD else 1.0; _NW = 19 if AD else 13; _NW = kit.neck_w(spec, _NW) if AD else _NW
    if sit is not None: _LL = 0.0
    lw = (3.4 / s) if AD else max(5.2, 4.0 / s); R = HEAD_R; outfit = spec.get('outfit', 'suit'); prof = view == 'profile'; d = 1 if face >= 0 else -1  # 29. 11. (user: outline every figure the same): adult ink is a constant ~3.4 px on screen at any size
    if key: key = dict(key, skin_d=spec['skin_d']); light = key['dir']
    kit._TT[0] = bool(key) and key.get('two_tone', False); ol = (key or {}).get('outline', 0) if key else 0
    if AD: ol *= .5
    kit._HK[0] = .84 if AD else 1.22
    if AD and emotion in kit.ADULT_FACES:
        e_ = kit.ADULT_FACES[emotion]
        d_ = EMOTIONS.get(emotion, ('dot', 'smile'))  # the caller's eyes/mouth: default for the emotion -> replace; blink / talking -> keep
        if eyes == d_[0] or eyes != 'closed': eyes = e_[0]
        if mouth == d_[1] or mouth not in ('open', 'mid'): mouth = e_[1]
        brow, brow_tilt = e_[2], e_[3]
    xtra = {}
    if emotion in EXPR and not AD:
        e_ = EXPR[emotion]; xtra = e_[4]
        if not (eyes == 'closed' and EMOTIONS.get(emotion, ('dot',))[0] != 'closed'): eyes = e_[0]
        if mouth not in ('open', 'mid'): mouth = e_[1]
        brow, brow_tilt = e_[2], e_[3]
    build = spec.get('build', 'f' if spec.get('lashes') else 'm'); pants = spec.get('pants') or spec['skin']
    ch = spec.get('age') == 'child'; s = s * float(spec.get('height', .74 if AD and ch else 1.0)); wk = float(spec.get('width', (1.06 if ch else 1.24) if AD else 1.0))
    c.save(); c.translate(x, y); c.scale(s, s)
    if wk != 1.0: c.scale(wk, 1)
    _lay = ol > 0 or kit._RIM[0] is not None
    if _lay: c.saveLayer(skia.Rect(-340, -880, 340, 90), skia.Paint(ImageFilter=kit.char_filter(c, ol)))  # 29. 11.: + the light rim
    # legs (profile: both under the hip, the far one darker; walking swings them along the facing direction)
    hip = HIP2 - _LL; lk = LEGK
    if sit is not None:
        drop = sit / s; segs = [[(-6, hip - 10), (d * 96 - 6, hip - 2), (d * 86 - 6, hip + 8 + drop + _FOOT_DY[0])], [(6, hip - 10), (d * 96 + 6, hip - 2), (d * (100 + _FOOTX[0]) + 6, hip + 8 + drop + _FOOT_DY[0])]] if prof else \
               [[(sx * 27, hip - 10), (sx * 27, hip + 30), (sx * 27, hip - 6 + drop)] for sx in (-1, 1)]
    else:
        k_st = _STANCE[0] if (AD and legs is None) else 0.0
        L_ = legs or ((-24, -7 * k_st, 0), (24, 6 * k_st, 0))  # relaxed stance: one foot a little ahead (fades in / out around actions - no pop)
        if prof:  # 28. 11.: a knee joint - a lifted or tucked foot bends the knee forward (thigh = shin, same leg length)
            segs = []
            for (hx0, fx, lift) in L_:
                H_ = (d * 4, hip - 8); F_ = (d * fx * lk * 1.0 + d * 4, -lift * lk); Lh = abs(hip - 8) / 2 * 1.012  # a touch longer: a soft knee even when standing
                vx, vy = F_[0] - H_[0], F_[1] - H_[1]; dist = math.hypot(vx, vy)
                if dist < 2 * Lh - .5:
                    hh = math.sqrt(max(0.0, Lh * Lh - (dist / 2) ** 2)); px_, py_ = -vy / dist, vx / dist
                    if px_ * d < 0: px_, py_ = -px_, -py_
                    segs.append([H_, ((H_[0] + F_[0]) / 2 + px_ * hh, (H_[1] + F_[1]) / 2 + py_ * hh), F_])
                else: segs.append([H_, ((H_[0] + F_[0]) / 2, (H_[1] + F_[1]) / 2), F_])
                if _SITB[0] and _SITB[0][0] > 0:  # 28. 11. v2: blend toward EXACTLY the seated leg (same hip, knee, foot as the seated drawing - no pop)
                    wb, dropb = _SITB[0][0], _SITB[0][1]; o_ = -6 if len(segs) == 1 else 6
                    Hs = (o_, hip - 10); kt = (d * 96 + o_, hip - 2); ft = (d * (86 if o_ < 0 else 100 + _FOOTX[0] * wb) + o_, hip + 8 + dropb + _FOOT_DY[0])  # far foot a little further back (no twinning)
                    sg = segs[-1]; H2 = (H_[0] + (Hs[0] - H_[0]) * wb, H_[1] + (Hs[1] - H_[1]) * wb)
                    segs[-1] = [H2, (sg[1][0] + (kt[0] - sg[1][0]) * wb, sg[1][1] + (kt[1] - sg[1][1]) * wb), (sg[2][0] + (ft[0] - sg[2][0]) * wb, sg[2][1] + (ft[1] - sg[2][1]) * wb)]
        elif AD and legs is None and abs(_SIDE[0]) > .003:  # contrapposto: feet stay where they are, the hips ride over the engaged leg (its hip a touch higher), the free leg relaxes with a soft knee and the foot a little out
            kS = _SIDE[0]; dxl = 15.0 * kS; segs = []
            for hx0 in (-24, 24):
                eng = (hx0 > 0) == (kS > 0); a_ = abs(kS)
                if eng: segs.append([(hx0, hip - 8 - 4 * a_), (hx0 - dxl, 0.0)])
                else:
                    out_ = (1 if hx0 > 0 else -1); fx_ = hx0 - dxl + out_ * 12 * a_
                    segs.append([(hx0, hip - 8 + 3 * a_), ((hx0 + fx_) / 2 + out_ * 10 * a_, (hip - 8) / 2 + 2 * a_), (fx_, 0.0)])
        else: segs = [[(hx0, hip - 8), (hx0 + (fx * .25) * lk, -lift * lk)] for (hx0, fx, lift) in L_]
    if os.environ.get('RM_DEBUG_SEGS') and prof and spec.get('lashes'):
        M_ = c.getTotalMatrix(); _DBG.append([[tuple(M_.mapXY(*q)) for q in sg] for sg in segs])
    for i, pts in enumerate(segs):
        far = prof and i == 0
        lp = skia.Path(); lp.moveTo(*pts[0])
        for q in pts[1:]: lp.lineTo(*q)
        pc = shade(pants, .82) if far else pants
        LW_ = LEGW * (1.2 if AD else 1.0) * (.8 if spec.get('stockings') else 1.0)
        NEWB = AD and not kit._SH_OLD
        if NEWB: kit.shape(c, kit.leg_path(pts, spec, not spec.get('stockings') and pants != spec.get('skin')), pc, lw)  # 29. 11.: tapered leg by somatotype
        else: c.drawPath(lp, ink(LW_, INK)); c.drawPath(lp, ink(LW_ - 2 * lw, pc))
        if NEWB and spec.get('shorts') and sit is None: kit.shorts_over(c, pts, spec, lw, shade(spec['shorts'] if isinstance(spec['shorts'], str) else '#4E5A44', .82) if far else None)
        fx_, fy_ = pts[-1]; shoe = spec.get('shoes', shade(pc, .55)) if not (outfit == 'pajamas' and not spec.get('shoes')) else spec['skin']
        if NEWB: kit.draw_shoe(c, fx_, fy_, spec, shade(shoe, .85) if far else shoe, lw, 'profile' if prof else 'front', d, max(0.0, -fy_) if (prof and sit is None) else 0.0)
        elif prof: oval(c, fx_ - 16 + d * 12, fy_ - 12, fx_ + 16 + d * 18, fy_ + 6, shoe, lw * .7)
        else: oval(c, fx_ - 20, fy_ - 12, fx_ + 20, fy_ + 4, shoe, lw * .7)
    _HEM[0] = (-d * 10 * min(1.0, (abs(L_[0][1]) + abs(L_[1][1])) / 30.0) + .22 * (L_[0][1] - L_[1][1]) * d) if (prof and legs and sit is None) else 0.0  # (29. 11.: the trail grows with the stride - it used to snap by 10 px when the legs came to rest)  # trails behind, swings with the stride
    _DRAPE[0] = 0.0
    if prof and sit is not None: _DRAPE[0] = 1.0
    elif prof and _SITB[0] and segs and len(segs[-1]) >= 3:  # 28. 11. v3: the skirt follows the real thigh - drapes exactly as far as the knee has come forward
        (hx_, hy_), (kx_, ky_) = segs[-1][0], segs[-1][1]; Lt_ = max(1.0, math.hypot(kx_ - hx_, ky_ - hy_))
        u_ = min(1.0, max(0.0, d * (kx_ - hx_) / Lt_ / .55)); _DRAPE[0] = u_ * u_ * (3 - 2 * u_) * min(1.0, 6.0 * max(_SITB[0][0], _SITB[0][2] if len(_SITB[0]) > 2 else 0.0))  # (29. 11.: fades out with the sit - the soft standing knee alone left a tail on the skirt that vanished in one frame)
    _LEGSK[0] = None
    if prof and legs and sit is None and segs and all(len(sg) >= 3 for sg in segs) and os.environ.get("RM_SKIRT_OLD") != "1":
        def _tosk(q):
            qx, qy = q
            if _LEAN[0]:
                a_ = math.radians(-d * _LEAN[0]); px_, py_ = 0.0, hip - 8; dx_, dy_ = qx - px_, qy - py_
                qx, qy = px_ + dx_ * math.cos(a_) - dy_ * math.sin(a_), py_ + dx_ * math.sin(a_) + dy_ * math.cos(a_)
            return (qx / TX2, qy + _LL + bob - SH2)
        _LEGSK[0] = ([[_tosk(q) for q in sg] for sg in segs], LEGW * (1.2 if AD else 1.0) / 2 / TX2)
    if _DRAPE[0] > 0 and segs and len(segs[-1]) >= 3:  # near knee, converted from leg space to skirt space (scale TX2, body offsets)
        kx_, ky_ = max((sg[1] for sg in segs if len(sg) >= 3), key=lambda q: d * q[0])
        if _LEAN[0]:  # the skirt is drawn inside the leaning trunk: bring the knee into that frame
            a_ = math.radians(-d * _LEAN[0]); px_, py_ = 0.0, hip - 8; dx_, dy_ = kx_ - px_, ky_ - py_
            kx_, ky_ = px_ + dx_ * math.cos(a_) - dy_ * math.sin(a_), py_ + dx_ * math.sin(a_) + dy_ * math.cos(a_)
        _DRAPE[1] = (kx_ / TX2, ky_ + _LL + bob - SH2)  # the knee that is furthest forward
    else: _DRAPE[1] = None
    if _SIDE[0] and not prof and AD and legs is None and sit is None: c.rotate(3.4 * _SIDE[0], 0, hip - 8)  # shoulders tilt against the hips; the head ends up over the engaged foot
    if _LEAN[0] and prof: c.rotate(d * _LEAN[0], 0, hip - 8)  # 28. 11.: upper body leans forward from the hips (sitting down / standing up, setting off)
    if _LL: c.translate(0, -_LL)
    c.translate(0, -bob); c.scale(1 + squash * .6, 1 - squash)
    if breath: c.translate(0, BODY_BOT); c.scale(1 + .006 * breath, 1 + .016 * breath); c.translate(0, -BODY_BOT)
    c.translate(0, SH2)

    CV = _CURVE[0] if (prof and AD) else 0.0; WY = BODY_BOT - 74  # line of action: everything above the waist turns round the waist
    def ub_on():
        if CV: c.save(); c.rotate(d * CV, 0, WY)
    def ub_off():
        if CV: c.restore()

    def arm_list():
        out = []
        for side, a in ((-1, arms[0]), (1, arms[1])):
            if sit is not None and prof and a == 'down' and 'thigh' in kit.ARM: a = 'thigh'  # 28. 11.: seated profile hands rest on the thighs
            e, h, show = _arm(a, ARM_V3); m = 1 if side < 0 else -1; sy0 = SHOULDER[1]; fd, fu = (2.1, ARMUP * 1.25) if AD else (1.35, ARMUP)
            e = (e[0] * .85, sy0 + (e[1] - sy0) * (fd if e[1] > sy0 else fu)); h = (h[0] * .85, sy0 + (h[1] - sy0) * (fd if h[1] > sy0 else fu))
            tw_ = 0.0
            dw_ = kit._down_w(a)  # 11. 12. (B2/B3): the hanging-hand stance fades over a blend away from 'down' (it used to switch off in one frame at a pose beat)
            if a == '_sit_tr' and _SITB[0] is not None and os.environ.get('RM_SITTWIN_OLD') != '1': tw_ = (1.0 if os.environ.get('RM_SITTW_OLD') != '1' else 1.0 - _SITB[0][0]) if (AD and side > 0) else 0.0  # 7. 12. (P1): full the whole way - standing and seated both rest the second hand back (it faded to 0 and snapped back to 1 in the frame she sat down / got up). 3. 12. (selftest chain: the second hand snapped as she finished standing up): while sitting down / standing up the anti-twinning offset blends with the legs (full when standing, none when seated) instead of switching on in the one frame the stride is zero
            elif AD and (legs is None or (os.environ.get('RM_TURN_OLD') != '1' and all(abs(l_[1]) < 1e-6 for l_ in legs))) and side > 0 and (dw_ > 0.0 or (isinstance(arms[0], str) and arms[0] == arms[1] and arms[0] not in ('hold', 'read', 'folded', 'cup', 'lapc'))): tw_ = dw_ if dw_ > 0.0 else 1.0
            if AD and os.environ.get('RM_TURN_OLD') != '1' and legs is not None and side > 0 and a != '_sit_tr' and (dw_ > 0.0 or (isinstance(arms[0], str) and arms[0] == arms[1] and arms[0] not in ('hold', 'read', 'folded', 'cup', 'lapc'))):
                tw_ = (1.0 - _WALKW[0]) * (dw_ if dw_ > 0.0 else 1.0)  # 7. 12. (P1): the rest offset of the second hand fades with the walk (it switched on in the one frame the stride was zero - a 12 px hand skip at every start / stop, hidden by the order-dependent arm smoother)  # 28. 11.: no twinning - the second hand rests a little lower and further back
            if tw_: e = (e[0] - 4 * tw_, e[1] + 3 * tw_); h = (h[0] - 12 * tw_, h[1] + 9 * tw_)
            if _ARM_T[0] is not None and _ARM_T[1] is not None and os.environ.get('RM_ARMSMOOTH_OLD') == '1':  # 7. 12. (P1): off - it remembered the previous drawn frame, so a frame drawn alone differed from the same frame in sequence (the snaps it hid are fixed at the source: selftest 0 jumps without it). 28. 11.: a pose that jumps between two frames glides there in ~0.25 s (no snap)
                sk_ = (_ARM_T[1], side, view); st_ = _ARM_ST.get(sk_); t_ = _ARM_T[0]
                if st_ is not None and t_ == st_[0]: e, h = st_[1], st_[2]; out.append((m, e, h, show, a)); continue  # same frame drawn again
                if st_ is not None and 0 < t_ - st_[0] <= .06:
                    _, pe, ph, pte, pth, oe, oh = st_
                    jump = max(abs(e[0] - pte[0]) + abs(e[1] - pte[1]), abs(h[0] - pth[0]) + abs(h[1] - pth[1])) > 12
                    if jump: oe, oh = (pe[0] - e[0], pe[1] - e[1]), (ph[0] - h[0], ph[1] - h[1])
                    k_ = math.exp(-(t_ - st_[0]) / .085); oe, oh = (oe[0] * k_, oe[1] * k_), (oh[0] * k_, oh[1] * k_)
                else: oe = oh = (0.0, 0.0)
                te, th_ = e, h; e, h = (e[0] + oe[0], e[1] + oe[1]), (h[0] + oh[0], h[1] + oh[1])
                _ARM_ST[sk_] = (t_, e, h, te, th_, oe, oh)
            out.append((m, e, h, show, a))
        if os.environ.get('RM_DEBUG_ARMS') and spec.get('lashes'): _DBG.append([tuple(round(v,1) for v in c.getTotalMatrix().mapXY(*o[2])) for o in out] + [tuple(round(v,1) for v in c.getTotalMatrix().mapXY(0, 0))])
        return out

    def draw_arm_front_back(m, e, h, show, a):
        ex, ey, hx_, hy_ = e[0] * m, e[1] - shoulders_up, h[0] * m, h[1] - shoulders_up * .6
        _arm_v2(c, spec, outfit, m, ex, ey, hx_, hy_, show, lw, light, key, kit.hand_shape(a))

    def draw_arm_profile(m, e, h, show, a, far):
        # outward reach of the front pose becomes forward reach; the shoulder sits on the side line
        sxp = -d * 4; T_ = kit.shoulder_x(spec) * d  # _arm_v3 puts the shoulder at -62*m (m = -d here): shift so it lands on sxp
        fwd = lambda px: d * (abs(px) - 50) * .9 + sxp
        swing = 0.0
        if legs and (_SITB[0] is None or os.environ.get('RM_SITSWING_OLD') == '1'): swing = -(legs[1][1] if far else legs[0][1]) * .7 * d * _SWING[1 if far else 0]  # 3. 12. (selftest sit / chain: the hands snapped ~20 px as she landed): sitting down / standing up / crouching bends the legs, it is not a stride - no arm swing from it
        ex, ey = fwd(e[0]) + swing * .4, e[1] - shoulders_up; hx_, hy_ = fwd(h[0]) + swing, h[1] - shoulders_up * .6
        if kit._downish(a) and kit._ARMSW[0] and sit is None: hx_ += kit._ARMSW[0] * (.7 if far else 1.0); ex += kit._ARMSW[0] * .35
        c.save(); c.translate(sxp - T_, 0)
        _rc = kit.rgb(spec.get('suit', '#808080')) if isinstance(spec.get('suit'), str) else (128, 128, 128)
        near_ = (not far) and AD and outfit in ('suit', 'jacket', 'coat', 'cardigan', 'sweater', 'uniform') and (.3 * _rc[0] + .59 * _rc[1] + .11 * _rc[2]) < 140  # dark sleeves only
        if far:
            c.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, .16).toColor(), skia.BlendMode.kSrcATop)))
        elif near_:  # 1. 12. (user: Wojcik's grey sleeve vanished on the grey suit - only the hand read): the near sleeve a touch lighter than the body
            c.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Blend(skia.Color4f(1, .98, .94, .13).toColor(), skia.BlendMode.kSrcATop)))
        kit._CAPMODE[0] = 1
        try: _arm_v2(c, spec, outfit, -d, ex - (sxp - T_), ey, hx_ - (sxp - T_), hy_, show, lw * (1.25 if near_ else 1.0), light, key, kit.hand_shape(a))
        finally: kit._CAPMODE[0] = 0
        if far or near_: c.restore()
        c.restore()
        held = a if isinstance(a, str) else (a[0] if a[2] <= .5 else a[1]) if isinstance(a, tuple) else ''
        if held in ('cup', 'sip') or (isinstance(a, tuple) and ('sip' in a[:2] or 'cup' in a[:2])):  # (29. 11.: the mug stays in the hand all the way down to the table - it used to vanish for the second half of the put-down)  # 28. 11.: the mug travels with the hand (sip)
            kk = 0.0 if isinstance(a, str) else (a[2] if a[1] == 'sip' else 1 - a[2] if a[0] == 'sip' else 0.0)
            kk = max(0.0, min(1.0, kk))
            c.save(); c.translate(hx_, hy_ + 22 - 8 * kk); c.rotate(-d * 38 * kk); c.scale(1 / max(wk, .01), 1)
            sc_ = .62 / max(s, .1) * .8
            hp = skia.Path(); hp.addArc(skia.Rect(-d * 50 * sc_ - 14 * sc_, -50 * sc_, -d * 50 * sc_ + 14 * sc_, -20 * sc_), 90 if d > 0 else -90, 180)
            c.drawPath(hp, ink(kit.LW * 1.6 * sc_)); c.drawPath(hp, ink(kit.LW * .7 * sc_, '#E8E4DA'))
            kit.rect(c, -26 * sc_ - d * 10 * sc_, -60 * sc_, 26 * sc_ - d * 10 * sc_, 0, "#E8E4DA", kit.LW * .8, r=8 * sc_)
            c.restore()
            if held != 'sip' and not isinstance(a, tuple): pass

    def _has_cup(a): return a in ('cup', 'sip') if isinstance(a, str) else isinstance(a, tuple) and ('cup' in a[:2] or 'sip' in a[:2])
    if prof and sit is not None:  # 28. 11.: the hand holding the mug is always the near one
        fi = 1 if d > 0 else 0
        if _has_cup(arms[fi]) and not _has_cup(arms[1 - fi]): arms = (arms[1], arms[0])
    AL = arm_list(); kit._TORSO[0] = None
    if prof:  # far arm behind the body (the pose of the arm on the far side)
        far_i = 1 if d > 0 else 0
        ub_on(); draw_arm_profile(*AL[far_i], True); ub_off()
    # skirts behind / under the torso
    c.save()
    if _LEAN[0] and prof: c.rotate(-d * _LEAN[0] * (.8 if os.environ.get('RM_SKIRT_OLD') == '1' else .45) * (1 - _DRAPE[0]), 0, (hip - 8) - SH2 + bob + _LL)  # 29. 11.: .8 left a wedge sticking out behind the hips when she bent forward  # (a skirt over bent thighs follows the thighs)  # 28. 11.: a coat / skirt keeps hanging down while the trunk leans
    c.scale(TX2, 1); _skirt(c, spec, outfit, prof, d, lw); c.restore()
    # mane behind (profile) – drawn before the body so it falls behind the back
    head_tf = lambda: (c.translate(0, HEAD_CY + head_drop - shoulders_up * .5), c.rotate(tilt), c.translate(0, -NECK2 + _DH), c.scale(_HS / wk * _HW * kit._HXC[0], _HS * _HE))
    if prof:
        ub_on(); c.save(); head_tf(); _hair_profile(c, None, R, d, spec, light, key, lw / _HS, sway, True); c.restore(); ub_off()
    body = _body_path(build, prof, d, AD, spec)
    for part in ((0, 1) if CV else (None,)):  # with a curve: the hips part stays, the chest part bends (drawn as two overlapping halves)
        c.save()
        if part == 0: c.clipRect(skia.Rect(-400, WY - 5, 400, 400), doAntiAlias=True)
        elif part == 1: c.rotate(d * CV, 0, WY); c.clipRect(skia.Rect(-400, -2000, 400, WY + 5), doAntiAlias=True)
        c.scale(TX2, 1)
        if part in (None, 1) and AD and not kit._SH_OLD: kit._TORSO[0] = skia.Path(body); kit._TORSO[0].transform(c.getTotalMatrix())
        _lit(c, body, spec['suit'], spec['suit_d'], light, key, lw, 34 if not prof else 20, 235)
        c.save(); c.clipPath(body, doAntiAlias=True); _body_details(c, spec, outfit, prof, d, lw); c.restore()
        c.drawPath(body, ink(lw)); c.restore()
    if CV > 3.5:  # a soft fold in the cloth where the body bends
        fx_ = d * 30 * TX2; f_ = skia.Path(); f_.moveTo(fx_, WY - 4); f_.quadTo(fx_ - d * 16, WY + 2, fx_ - d * 34, WY - 2); c.drawPath(f_, ink(lw * .5, shade(spec['suit_d'], .8)))
    ub_on()
    # neck
    nx = d * 4 if prof else 0
    nk = skia.Path(); nk.addRect(skia.Rect(nx - _NW, HEAD_CY - NECK2 + 40, nx + _NW, BODY_TOP + 8))
    c.drawPath(nk, fp(spec['skin'])); c.save(); c.clipPath(nk, doAntiAlias=True)
    c.drawRect(skia.Rect(nx - 14, HEAD_CY - NECK2 + 30, nx + 14, HEAD_CY - NECK2 + 92), fp(spec['skin_d'], 235, blur=2.5)); c.restore()
    c.drawLine(nx - _NW, HEAD_CY - NECK2 + 40, nx - _NW, BODY_TOP + 4, ink(lw * .8)); c.drawLine(nx + _NW, HEAD_CY - NECK2 + 40, nx + _NW, BODY_TOP + 4, ink(lw * .8))
    if spec.get('scarf'):
        sc_ = spec['scarf']; wr = skia.Path(); wr.addRRect(skia.RRect.MakeRectXY(skia.Rect(nx - 40, BODY_TOP - 30, nx + 40, BODY_TOP + 18), 22, 22)); shape(c, wr, sc_, lw * .8)
        from . import chain as _CHN; cp_ = _CHN.local_pts(c, "scarf", nx + d * 28, BODY_TOP + 8) if prof else None
        if cp_:  # 3. 12.: in profile the end hangs down the chest (it used to vanish when she turned) and swings on a Verlet chain
            sp_ = _CHN.smooth(cp_); tl_, le_, ri_ = _CHN.ribbon(sp_, 20, 22); shape(c, tl_, shade(sc_, .94), lw * .8)
            for k in range(1, 4):
                i_ = int(len(sp_) * k / 4.2); c.drawLine(*le_[i_], *ri_[i_], ink(lw * .35, shade(sc_, .78)))
            (ex_, ey_), (qx_, qy_) = sp_[-1], sp_[-2]; tx_, ty_ = ex_ - qx_, ey_ - qy_; L_ = math.hypot(tx_, ty_) or 1.0
            for k in range(3):
                f_ = (k + .5) / 3; bx_, by_ = le_[-1][0] + (ri_[-1][0] - le_[-1][0]) * f_, le_[-1][1] + (ri_[-1][1] - le_[-1][1]) * f_
                c.drawLine(bx_, by_, bx_ + tx_ / L_ * 16, by_ + ty_ / L_ * 16, ink(lw * .45, sc_))
    if spec.get('neckerchief') and prof:  # 30. 11. (ep. 3, harcerze): neckerchief in profile - band round the collar, the triangle down the back, the knot and two tails at the throat
        nc_ = spec['neckerchief'] if isinstance(spec['neckerchief'], str) else '#B8392E'
        bd = skia.Path(); bd.addRRect(skia.RRect.MakeRectXY(skia.Rect(nx - 36, BODY_TOP - 16, nx + 36, BODY_TOP + 8), 10, 10)); shape(c, bd, nc_, lw * .6)
        tr = skia.Path(); tr.moveTo(nx - d * 30, BODY_TOP - 6); tr.lineTo(nx - d * 50, BODY_TOP + 6); tr.lineTo(nx - d * 40, BODY_TOP + 78); tr.close(); shape(c, tr, nc_, lw * .6)
        for k_, (ox, oy) in enumerate(((10, 70), (22, 64))):
            tl = skia.Path(); tl.moveTo(nx + d * 24, BODY_TOP + 2); tl.lineTo(nx + d * (24 + ox - 8), BODY_TOP + oy); tl.lineTo(nx + d * (24 + ox + 4), BODY_TOP + oy - 4); tl.close(); shape(c, tl, shade(nc_, .9 if k_ else 1.0), lw * .5)
        kit.circ(c, nx + d * 26, BODY_TOP + 4, 11, shade(nc_, 1.05), lw * .5)
    if not prof:  # back view: arms over the mane at the sides are drawn after the head
        pass
    else:
        draw_arm_profile(*AL[1 - far_i], False)
    ub_off()
    # head (bends with the chest, and a little more on its own: the neck continues the line)
    if CV: c.save(); c.rotate(d * CV * 1.25, 0, WY)
    c.save(); head_tf(); lwh = lw / _HS
    if prof:
        head = _head_profile(R, d, spec)
        c.drawPath(head, fp(spec['skin'])); c.save(); c.clipPath(head, doAntiAlias=True)
        if key:
            sh_ = skia.Path(); sh_.addCircle(-light * 26, -10, R * 1.05); band = skia.Op(head, sh_, skia.PathOp.kDifference_PathOp)
            if band is not None: c.drawPath(band, fp(spec['skin_d'], 225, blur=1.6))
            c.drawOval(skia.Rect(d * 20 - 30, -R * .6, d * 20 + 30, -R * .3), fp('#FFF6E8', 45, blur=10))
        c.restore(); c.drawPath(head, ink(lwh))
        hidden_ear = spec.get('mia5') and spec.get('hair') == 'wavy'
        if not hidden_ear: _ear(c, -d * 10, spec, lwh, d)
        _face_profile(c, R, d, spec, eyes, mouth, brow, brow_tilt, pupil, lwh, xtra, key)
        _hair_profile(c, head, R, d, spec, light, key, lwh, sway, False); _extras_view(c, R, d, spec, lwh, True)
    else:
        head = skia.Path(); head.addCircle(0, 0, R)
        c.drawPath(head, fp(spec['skin'])); c.save(); c.clipPath(head, doAntiAlias=True)
        c.drawRect(skia.Rect(-R, R * .5, R, R), fp(spec['skin_d'], 200, blur=4)); c.restore(); c.drawPath(head, ink(lwh))
        _hair_back_view(c, R, spec, light, key, lwh, sway); _extras_view(c, R, d, spec, lwh, False)
        if not (spec.get('mia5') and spec.get('hair') == 'wavy'):
            for sx in (-1, 1): _ear(c, sx * (R + 2), spec, lwh, -sx)
    c.restore()
    if CV: c.restore()
    if not prof:
        for (m, e, h, show, a) in AL: draw_arm_front_back(m, e, h, show, a)
    if _lay: c.restore()
    c.restore()
