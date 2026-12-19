"""15. 12. 2026 (his 22:36 "Zvlnit ne, jenom tu tloušťku trochu měnit"): set lines whose thickness changes a little along
the line (no wobble: the line keeps its exact path). Used only while a set is drawn with story / shot "set_line_var"
(Shot._call_set wraps the canvas in LineCanvas). Every stroke paint made by kit.ink during the set is redrawn as a filled
ribbon: width = w * (1 + amp * smooth noise along the length), round ends, corners from the paint's own path effect
(kit.SOFT corner rounding) kept. Fills, text, images and paints not from kit.ink pass through unchanged.
RM_LINEVAR_OLD=1 = off (Shot._call_set)."""
import math
import random
import skia

STEP = 4.0                # px between samples along a line
L1, L2 = 170.0, 61.0      # wavelengths of the two waves of the width (px)


def _ribbon(path, w, amp, seed):
    """Filled outline of `path` stroked with a width that changes along it. All pieces clockwise, winding fill (union)."""
    out = skia.Path(); out.setFillType(skia.PathFillType.kWinding)
    pm = skia.PathMeasure(path, False); ci = 0
    while True:
        L = pm.getLength()
        if L > 0.5:
            rnd = random.Random(seed * 7919 + ci * 104729 + int(L)); f1 = rnd.uniform(0, 6.283); f2 = rnd.uniform(0, 6.283)
            n = max(2, int(math.ceil(L / STEP))); pts = []
            for i in range(n + 1):
                s = L * i / n; r_ = pm.getPosTan(s)
                if not r_: continue
                pos, tan = r_
                k = .6 * math.sin(6.2832 * s / L1 + f1) + .4 * math.sin(6.2832 * s / L2 + f2)
                pts.append((pos.x(), pos.y(), tan.x(), tan.y(), max(.3, w * (1 + amp * k)) / 2))
            closed = pm.isClosed()
            for j in range(len(pts) - 1):
                x0, y0, tx0, ty0, h0 = pts[j]; x1, y1, tx1, ty1, h1 = pts[j + 1]
                q = [(x0 - ty0 * h0, y0 + tx0 * h0), (x1 - ty1 * h1, y1 + tx1 * h1), (x1 + ty1 * h1, y1 - tx1 * h1), (x0 + ty0 * h0, y0 - tx0 * h0)]
                a = sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
                if a < 0: q.reverse()
                out.addPoly([skia.Point(*p) for p in q], True)
                if j and (tx0 * pts[j - 1][2] + ty0 * pts[j - 1][3]) < .97: out.addCircle(x0, y0, h0)  # a turn: fill its outer side
            if not closed and pts:
                out.addCircle(pts[0][0], pts[0][1], pts[0][4]); out.addCircle(pts[-1][0], pts[-1][1], pts[-1][4])
        ci += 1
        if not pm.nextContour(): break
    return out


class LineCanvas:
    """A stand-in for the set's skia canvas: kit.ink strokes become varying-width ribbons, everything else is forwarded."""

    def __init__(self, c, amp, inks):
        self._c = c; self._amp = float(amp); self._inks = inks; self._n = 0

    def __getattr__(self, name): return getattr(self._c, name)

    def _mine(self, paint):
        return id(paint) in self._inks and paint.getStyle() == skia.Paint.kStroke_Style and paint.getStrokeWidth() > 0

    def _draw(self, path, paint):
        pe = paint.getPathEffect()
        if pe is not None:  # the corner rounding (kit.SOFT) first, as the stroke would have had it
            fp_ = skia.Paint(paint); fp_.setStyle(skia.Paint.kFill_Style); d = skia.Path()
            if fp_.getFillPath(path, d): path = d
        self._n += 1
        rib = _ribbon(path, paint.getStrokeWidth(), self._amp, self._n)
        f = skia.Paint(AntiAlias=True); f.setColor4f(paint.getColor4f()); f.setBlendMode(paint.getBlendMode())
        for g_, s_ in (('getShader', 'setShader'), ('getMaskFilter', 'setMaskFilter'), ('getColorFilter', 'setColorFilter'), ('getImageFilter', 'setImageFilter')):
            v_ = getattr(paint, g_)()
            if v_ is not None: getattr(f, s_)(v_)
        self._c.drawPath(rib, f)

    def drawPath(self, path, paint):
        if self._mine(paint): self._draw(path, paint)
        else: self._c.drawPath(path, paint)

    def drawLine(self, *a):
        paint = a[-1]
        if not self._mine(paint): return self._c.drawLine(*a)
        if len(a) == 5: x0, y0, x1, y1 = a[:4]
        else: x0, y0, x1, y1 = a[0].x(), a[0].y(), a[1].x(), a[1].y()
        p = skia.Path(); p.moveTo(x0, y0); p.lineTo(x1, y1); self._draw(p, paint)

    def drawRect(self, r, paint):
        if not self._mine(paint): return self._c.drawRect(r, paint)
        p = skia.Path(); p.addRect(r); self._draw(p, paint)

    def drawRRect(self, r, paint):
        if not self._mine(paint): return self._c.drawRRect(r, paint)
        p = skia.Path(); p.addRRect(r); self._draw(p, paint)

    def drawOval(self, r, paint):
        if not self._mine(paint): return self._c.drawOval(r, paint)
        p = skia.Path(); p.addOval(r); self._draw(p, paint)

    def drawCircle(self, *a):
        paint = a[-1]
        if not self._mine(paint): return self._c.drawCircle(*a)
        if len(a) == 4: x, y, r = a[:3]
        else: x, y, r = a[0].x(), a[0].y(), a[1]
        p = skia.Path(); p.addCircle(x, y, r); self._draw(p, paint)

    def drawArc(self, oval, start, sweep, use_center, paint):
        if not self._mine(paint) or use_center: return self._c.drawArc(oval, start, sweep, use_center, paint)
        p = skia.Path(); p.addArc(oval, start, sweep); self._draw(p, paint)


class SoftCanvas:
    """15. 12. 2026 (tempelhof78 cockpit78: the windscreen showed wall, not sky): skia's corner path effect (kit.SOFT,
    story "set_soft") turns an even-odd path into a winding one, so holes cut in a set shape (a wall with a window cut
    out) were filled. For fills with a path effect and a non-winding path, this draws the rounded path with the path's
    own fill type kept. Everything else is forwarded. Shot._call_set; RM_SOFTFILL_OLD=1 = off."""

    def __init__(self, c): self._c = c

    def __getattr__(self, name): return getattr(self._c, name)

    def drawPath(self, path, paint):
        ft = path.getFillType()
        if paint.getPathEffect() is None or paint.getStyle() != skia.Paint.kFill_Style or ft == skia.PathFillType.kWinding:
            return self._c.drawPath(path, paint)
        d = skia.Path()
        if not paint.getFillPath(path, d): return self._c.drawPath(path, paint)
        d.setFillType(ft)
        q = _nope(paint); self._c.drawPath(d, q)


def _nope(paint):
    """A copy of a fill paint without its path effect (skia-python cannot set None)."""
    q = skia.Paint(AntiAlias=paint.isAntiAlias()); q.setColor4f(paint.getColor4f()); q.setBlendMode(paint.getBlendMode())
    for g_, s_ in (('getShader', 'setShader'), ('getMaskFilter', 'setMaskFilter'), ('getColorFilter', 'setColorFilter'), ('getImageFilter', 'setImageFilter')):
        v_ = getattr(paint, g_)()
        if v_ is not None: getattr(q, s_)(v_)
    return q
