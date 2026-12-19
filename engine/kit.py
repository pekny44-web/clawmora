import os
"""ReachMora 2D long-form kit: helpers, lighting, grade, puppet characters.
Flat cel-shaded round-head puppets with one uniform ink line, navy night lighting,
bloom, vignette. Everything is drawn with skia-python."""
import math, os, random, weakref
import numpy as np, skia

W, H, FPS = 1920, 1080, int(os.environ.get("RM_FPS", "30"))  # 9. 12.: RM_FPS=24 = film rate (tested: references/selftest.md). design space: everything is drawn in 1920x1080 coordinates
RES = int(os.environ.get("RM_RES", "1080"))  # output height: 1080 (final) or 720 (2.25x faster)
OW, OH = {480: (854, 480), 720: (1280, 720), 1440: (2560, 1440), 2160: (3840, 2160)}.get(RES, (1920, 1080))  # 1440 (29. 11.): YouTube serves VP9 at a higher bitrate; 2160 (29. 11., v8): 4K source for sharp 9:16 Shorts  # 29. 11.: 1440 = YouTube serves VP9 at a higher bitrate (sharper even on 1080p screens)
OS = OW / W  # design -> output scale
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FD = os.environ.get("RM_FONTS", os.path.join(ROOT, "fonts")) + os.sep


def _font(name):
    tf = skia.Typeface.MakeFromFile(FD + name)
    if tf is None: raise SystemExit(f"font missing: {FD + name}")
    return tf


FONT_HAND = _font("CaveatBrush-Regular.ttf")
KALAM = _font("Kalam-Bold.ttf")
MARKER = _font("PermanentMarker-Regular.ttf")
INK = (24, 22, 27); LW = 6.0
GOLD = '#F2C14E'; RED = '#C8242C'; LIME = '#B8F04A'; CREAM = '#FFF6DC'; SKY = '#7FC8F8'; PINK = '#FF6FA0'
NAMED = dict(lime=LIME, cream=CREAM, red=RED, gold=GOLD, sky=SKY, pink=PINK, white='#FFFFFF', green='#5FCB72', orange='#FF9A3C')


# ---------------------------------------------------------------- colour + easing
def C(rgb, a=255): return skia.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(max(0, min(255, a))))
def hx(h, a=255):
    h = NAMED.get(h, h).lstrip('#'); return C((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)), a)
def col(v, a=255): return hx(v, a) if isinstance(v, str) else C(v, a)
def rgb(h):
    h = NAMED.get(h, h).lstrip('#'); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
def shade(h, k):  # k<1 darker, k>1 lighter
    r, g, b = rgb(h)
    if k <= 1: r, g, b = r * k, g * k, b * k
    else: r, g, b = r + (255 - r) * (k - 1), g + (255 - g) * (k - 1), b + (255 - b) * (k - 1)
    return '#%02X%02X%02X' % (int(min(255, r)), int(min(255, g)), int(min(255, b)))
def radial(cx, cy, r, colors, pos=None): return skia.GradientShader.MakeRadial(center=(cx, cy), radius=r, colors=colors, positions=pos)
def linear(x0, y0, x1, y1, colors, pos=None): return skia.GradientShader.MakeLinear(points=[(x0, y0), (x1, y1)], colors=colors, positions=pos)
def ease(u): u = min(max(u, 0), 1); return 0.5 - 0.5 * math.cos(math.pi * u)
def ease_out(u): u = min(max(u, 0), 1); return 1 - (1 - u) ** 3
def pop(u):  # 0 -> 1.15 -> 1
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    return 1.15 * ease_out(u / 0.6) if u < 0.6 else 1.15 - 0.15 * ease((u - 0.6) / 0.4)
def back(u, k=1.9):  # snappy overshoot for pose changes
    u = min(max(u, 0.0), 1.0) - 1; return 1 + (k + 1) * u ** 3 + k * u ** 2
def lerp(a, b, k): return a + (b - a) * k
def K(t, t0, d): return min(max((t - t0) / d, 0.0), 1.0)
def blink(t, period=2.7, phase=0.0): return ((t + phase) % period) < 0.1
def blink_irr(t, phase=0.0):
    """Natural blinking: one blink every 2.5-5.5 s at an irregular moment, sometimes a double blink."""
    u = t + phase * 7.3; i = int(u // 4.0); o = u - i * 4.0; h = (i * 2654435761 + int(phase * 1000)) % 997
    b = .4 + (h % 100) / 100 * 3.0
    return b <= o < b + .12 or (h % 6 == 0 and b + .28 <= o < b + .38)


# ---------------------------------------------------------------- paints + shapes
# 15. 12. 2026 (his 22:09 "myslel jsem spíš tvary, že to není tak ostré"): while a set is drawn with story "set_soft",
# every fill and stroke made here gets a corner path effect, so set shapes have rounded, softer corners (the shape
# language of the look "bold" figures). SOFT[0] = radius in px, 0 = off (default). Set by Shot._call_set only.
SOFT = [0.0]
INKS = [None]  # 15. 12.: dict id -> paint of kit.ink strokes while a set is drawn with "set_line_var" (Shot._call_set)
_SOFT_PE = {}
def _soft(p):
    r = SOFT[0]
    if r > 0:
        pe = _SOFT_PE.get(r)
        if pe is None: pe = _SOFT_PE[r] = skia.CornerPathEffect.Make(r)
        p.setPathEffect(pe)
    return p
def fp(v, a=255, blur=0, blend=None):
    p = skia.Paint(AntiAlias=True, Color=col(v, a))
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if blend: p.setBlendMode(blend)
    return _soft(p)
def sp(shader, blend=None, blur=0):
    p = skia.Paint(AntiAlias=True); p.setShader(shader)
    if blend: p.setBlendMode(blend)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return _soft(p)
def ink(w=LW, v=INK, a=255):
    p = skia.Paint(AntiAlias=True, Color=col(v, a)); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w)
    p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if INKS[0] is not None: INKS[0][id(p)] = p  # 15. 12. (his 22:36): set lines of varying width (engine/softline.py)
    return _soft(p)
def shape(c, path, fill, w=LW, v=INK):
    c.drawPath(path, fill if isinstance(fill, skia.Paint) else fp(fill))
    if w: c.drawPath(path, ink(w, v))
def rect(c, x0, y0, x1, y1, fill, w=LW, r=0, v=INK):
    p = skia.Path()
    if r: p.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), r, r))
    else: p.addRect(skia.Rect(x0, y0, x1, y1))
    shape(c, p, fill, w, v); return p
def circ(c, x, y, r, fill, w=LW, v=INK): p = skia.Path(); p.addCircle(x, y, r); shape(c, p, fill, w, v); return p
def oval(c, x0, y0, x1, y1, fill, w=LW, v=INK): p = skia.Path(); p.addOval(skia.Rect(x0, y0, x1, y1)); shape(c, p, fill, w, v); return p
def _star5(c, x, y, r, col, a=255):
    """Small filled five-point star (cap badge)."""
    p = skia.Path()
    for i in range(10):
        rr = r if i % 2 == 0 else r * .42; an = -math.pi / 2 + i * math.pi / 5; px, py = x + rr * math.cos(an), y + rr * math.sin(an)
        p.moveTo(px, py) if i == 0 else p.lineTo(px, py)
    p.close(); c.drawPath(p, fp(col, a)); c.drawPath(p, ink(1.6, shade(col, .6)))


def line(c, x0, y0, x1, y1, w=LW, v=INK, a=255): c.drawLine(x0, y0, x1, y1, ink(w, v, a))
def poly(c, pts, fill, w=LW, v=INK):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    p.close(); shape(c, p, fill, w, v); return p
def text_w(s, size, font=None): return skia.Font(font or KALAM, size).measureText(s)
def label(c, s, x, y, size, color, font=None, align='left', stroke=0, stroke_col=INK, skew=-0.16, alpha=1.0, rot=0.0):
    f = skia.Font(font or KALAM, size); w = f.measureText(s)
    ox = -w / 2 if align == 'center' else -w if align == 'right' else 0
    c.save(); c.translate(x, y); c.rotate(rot); c.skew(skew, 0)
    if stroke: c.drawString(s, ox, 0, f, ink(stroke, stroke_col, 255 * alpha))
    c.drawString(s, ox, 0, f, fp(color, 255 * alpha)); c.restore(); return w
def fit_size(s, size, max_w, font=None):
    w = text_w(s, size, font); return size if w <= max_w else size * max_w / w
def wrap(s, size, max_w, font=None):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if cur and text_w(t, size, font) > max_w: lines.append(cur); cur = w_
        else: cur = t
    if cur: lines.append(cur)
    return lines


# ---------------------------------------------------------------- lighting + grade
def night(c, lights, ambient='#4C5CA0'):
    """Multiply darkness over everything drawn so far, with soft holes for lights.
    lights: ('pool',x,y,r,a) | ('oval',x,y,rx,ry,a) | ('path',skia.Path,a,blur)"""
    p = skia.Paint(); p.setBlendMode(skia.BlendMode.kMultiply); c.saveLayer(None, p); c.drawPaint(fp(ambient))
    for L in lights:
        if L[0] == 'pool':
            _, x, y, r, a = L
            c.drawCircle(x, y, r, sp(radial(x, y, r, [C((0, 0, 0), 255 * a), C((0, 0, 0), 255 * a * .75), C((0, 0, 0), 0)], [0, .5, 1]), blend=skia.BlendMode.kDstOut))
        elif L[0] == 'oval':
            _, x, y, rx, ry, a = L; c.save(); c.translate(x, y); c.scale(1, ry / rx)
            c.drawCircle(0, 0, rx, sp(radial(0, 0, rx, [C((0, 0, 0), 255 * a), C((0, 0, 0), 255 * a * .7), C((0, 0, 0), 0)], [0, .55, 1]), blend=skia.BlendMode.kDstOut)); c.restore()
        else:
            _, path, a, blur = L; c.drawPath(path, fp((0, 0, 0), 255 * a, blur=blur, blend=skia.BlendMode.kDstOut))
    c.restore()
def add_light(c, x, y, r, v, a):
    c.drawCircle(x, y, r, sp(radial(x, y, r, [col(v, a), col(v, a * .4), col(v, 0)], [0, .5, 1]), blend=skia.BlendMode.kPlus))
def cone_path(x, y, top_w, bot_w, length, lean=0):
    p = skia.Path(); p.moveTo(x - top_w / 2, y); p.lineTo(x + top_w / 2, y); p.lineTo(x + lean + bot_w / 2, y + length); p.lineTo(x + lean - bot_w / 2, y + length); p.close(); return p
def blur_begin(c, sigma):  # depth blur for everything until c.restore()
    p = skia.Paint(); p.setImageFilter(skia.ImageFilters.Blur(sigma, sigma)); c.saveLayer(None, p)
def vignette(c, strength=0.64, inner=.42):
    if strength <= 0: return
    c.drawRect(skia.Rect(0, 0, W, H), sp(radial(W / 2, H / 2, W * .74, [C((0, 0, 0), 0), C((0, 0, 0), 0), C((2, 3, 12), 255 * strength)], [0, inner, 1])))
def _sat(s, contrast, lift):
    lr, lg, lb = 0.2126, 0.7152, 0.0722
    m = [lr * (1 - s) + s, lg * (1 - s), lb * (1 - s), lr * (1 - s), lg * (1 - s) + s, lb * (1 - s), lr * (1 - s), lg * (1 - s), lb * (1 - s) + s]
    out = []
    for r in range(3): out += [m[r * 3 + i] * contrast for i in range(3)] + [0, lift]
    return out + [0, 0, 0, 1, 0]
# ---------------------------------------------------------------- frame buffers + numpy post (fast on every platform)
# Full-screen gradients, blend modes and colour filters are very slow in CPU skia on some builds, so every
# full-frame pass (lighting multiply, glow add, grade, bloom, vignette, whip blur) runs in numpy instead.
# Surfaces are premultiplied native-format (N32) numpy buffers: drawing is zero-copy and image blits stay fast.
N32 = skia.kN32_ColorType
BGR = N32 == skia.kBGRA_8888_ColorType
PIX_FMT = 'bgra' if BGR else 'rgba'
LUM = np.array([0.0722, 0.7152, 0.2126] if BGR else [0.2126, 0.7152, 0.0722], np.float32)
LINEAR = skia.SamplingOptions(skia.FilterMode.kLinear)


def np_surface(w=None, h=None):
    w = OW if w is None else w; h = OH if h is None else h
    a = np.zeros((h, w, 4), np.uint8); return a, skia.Surface(a, colorType=N32, alphaType=skia.kPremul_AlphaType)


def np_image(a): return skia.Image.fromarray(np.ascontiguousarray(a), colorType=N32, alphaType=skia.kPremul_AlphaType)


def multiply_into(buf, m):
    x = buf[..., :3].astype(np.uint16); x *= m[..., :3]; x += 127; x //= 255; buf[..., :3] = x


def add_into(buf, g):
    x = buf[..., :3].astype(np.uint16); x += g[..., :3]; np.minimum(x, 255, out=x); buf[..., :3] = x


_VIG = {}


def _vig_map(strength, inner=.42):
    k = (round(strength, 3), inner)
    if k not in _VIG:
        yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32); r = np.hypot(xx - OW / 2, yy - OH / 2) / (OW * .74)
        _VIG[k] = (strength * np.clip((r - inner) / (1 - inner), 0, 1))[..., None].astype(np.float32)
    return _VIG[k]


VCOL = (np.array([12, 3, 2] if BGR else [2, 3, 12], np.float32) / 255)
_POST = {}
BLOOM_OLD = os.environ.get("RM_BLOOM_OLD") == "1"  # 4. 12. 2026: the old bloom state, keyed by the buffer's address only


def _bloom_state(buf):
    """Bloom state of one frame buffer (the bloom image is refreshed every 2nd frame drawn into that buffer).
    4. 12. 2026: the state was keyed by id(buf) alone. A new Frame() often gets the address of a freed one and inherited its
    counter and bloom image: stills showed the glow of another shot (different from run to run) and render could start a shot
    with one frame of the previous shot's bloom. The state now belongs to the live buffer and is dropped with it."""
    k = ('bl', id(buf))
    if BLOOM_OLD: return _POST.setdefault(k, {'n': 0, 'img': None})
    st = _POST.get(k)
    if st is None or st['ref']() is not buf:
        def _drop(r_, k=k):
            s_ = _POST.get(k)
            if s_ is not None and s_.get('ref') is r_: del _POST[k]
        st = _POST[k] = {'n': 0, 'img': None, 'ref': weakref.ref(buf, _drop)}
    return st


_LUT = {}


def _lut(contrast, lift):
    k = (contrast, lift)
    if k not in _LUT: _LUT[k] = np.clip((np.arange(256) / 255 * contrast + lift) * 255 + .5, 0, 255).astype(np.uint8)
    return _LUT[k]


def _vig16(strength):
    k = ('v16', round(strength, 3))
    if k not in _VIG: _VIG[k] = np.round((1 - _vig_map(strength)) * 256).astype(np.uint16)
    return _VIG[k]


# colour grades: per-channel gain (r, g, b), lift (r, g, b), contrast
GRADES = dict(neutral=((1, 1, 1), (0, 0, 0), 1.0), warm_evening=((1.05, 1.0, .9), (.02, .01, 0), .98),
              cool_night=((.93, .98, 1.08), (0, .006, .025), .98), morning=((1.03, 1.03, .97), (.02, .02, .015), .95),
              dreamy=((1.02, .98, 1.04), (.04, .035, .05), .9), soft_gloom=((.95, .97, 1.0), (.01, .01, .02), .93))


def _glut(name, contrast, lift):
    k = ('g', name, contrast, lift)
    if k not in _LUT:
        gn, lf, ct = GRADES.get(name, GRADES['neutral']); v = np.arange(256) / 255; chans = []
        for ch in ((2, 1, 0) if BGR else (0, 1, 2)):
            chans.append(np.clip((((v * contrast + lift) - .5) * ct + .5 + lf[ch]) * gn[ch] * 255 + .5, 0, 255))
        _LUT[k] = np.concatenate(chans).astype(np.uint8)
    return _LUT[k]


_OFF = np.array([0, 256, 512], np.uint16)


def _tables(grade, contrast, lift):
    """Per-channel grade + contrast/lift tables in logical R, G, B order (skia ColorFilter)."""
    k = ('tab', grade, contrast, lift)
    if k not in _LUT:
        v = np.arange(256) / 255
        if grade and grade != 'neutral' and grade in GRADES:
            gn, lf, ct = GRADES[grade]
            tabs = [np.clip((((v * contrast + lift) - .5) * ct + .5 + lf[ch]) * gn[ch] * 255 + .5, 0, 255).astype(np.uint8) for ch in (0, 1, 2)]
        else: tabs = [_lut(contrast, lift)] * 3
        _LUT[k] = skia.TableColorFilter.MakeARGB(np.arange(256, dtype=np.uint8), *[np.ascontiguousarray(t, np.uint8) for t in tabs])
    return _LUT[k]


def _vig_img(strength):
    k = ('vimg', round(strength, 3))
    if k not in _VIG:
        m = np.clip(_vig16(strength), 0, 255).astype(np.uint8); a = np.empty((OH, OW, 4), np.uint8); a[..., :3] = m[..., None] if m.ndim == 2 else m[..., :1]; a[..., 3] = 255
        _VIG[k] = np_image(a)
    return _VIG[k]


FAST_FINISH = os.environ.get("RM_FAST_FINISH", "1") != "0"
_CV2 = [None]


def _lut4(grade, contrast, lift):
    k = ('lut4', grade, contrast, lift)
    if k not in _LUT:
        if grade and grade != 'neutral' and grade in GRADES: t3 = _glut(grade, contrast, lift).reshape(3, 256)
        else: t3 = np.stack([_lut(contrast, lift)] * 3)
        _LUT[k] = np.ascontiguousarray(np.concatenate([t3, np.arange(256, dtype=np.uint8)[None]], 0).T.reshape(1, 256, 4))
    return _LUT[k]


def _vig4(strength):
    k = ('v4', round(strength, 3))
    if k not in _VIG:
        m = np.clip(_vig16(strength), 0, 255).astype(np.uint8)[..., 0]; a = np.empty((OH, OW, 4), np.uint8); a[..., :3] = m[..., None]; a[..., 3] = 255
        _VIG[k] = a
    return _VIG[k]


def finish_cv(buf, bloom=0.40, vig=0.64, contrast=0.97, lift=0.012, grade=None):
    """OpenCV path (26. 11. 2026): same grade / bloom / vignette as finish_np, ~4x faster; bloom refreshed every 2nd frame."""
    cv2 = _CV2[0]; st = _bloom_state(buf)
    if bloom > 0 and (st['img'] is None or st['n'] % 2 == 0):
        sm = cv2.resize(buf, (OW // 4, OH // 4), interpolation=cv2.INTER_LINEAR)
        q = sm[..., :3].astype(np.float32) * (1.7 / 255) - .78; np.clip(q, 0, 1, out=q)
        q = cv2.GaussianBlur(q, (0, 0), 5 * OS, borderType=cv2.BORDER_REFLECT)
        if q.max() * 255 * bloom >= 1:
            b = np.zeros((OH // 4, OW // 4, 4), np.uint8); b[..., :3] = np.clip(q * (255 * bloom), 0, 255)
            st['img'] = cv2.resize(b, (OW, OH), interpolation=cv2.INTER_LINEAR)
        else: st['img'] = None
    st['n'] += 1
    x = cv2.LUT(buf, _lut4(grade, contrast, lift))
    if bloom > 0 and st['img'] is not None:  # screen: x + b - x*b/255
        b = st["img"]; x = cv2.add(x, cv2.subtract(b, cv2.multiply(x, b, scale=1 / 255)))  # b*(1-x/255) never overflows
    if vig > 0: x = cv2.multiply(x, _vig4(vig), scale=1 / 255)
    buf[..., :3] = x[..., :3]


def finish(buf, bloom=0.40, vig=0.64, contrast=0.97, lift=0.012, grade=None):
    """Grade + bloom + vignette. Fast path (26. 11. 2026): skia table colour filter, bloom image drawn with screen blend and a
    vignette image with modulate, all in place on the frame (~3x faster than the numpy path); bloom is refreshed every 2nd frame."""
    if not FAST_FINISH: return finish_np(buf, bloom, vig, contrast, lift, grade)
    if _CV2[0] is None:
        try: import cv2; cv2.setNumThreads(1); _CV2[0] = cv2
        except Exception: _CV2[0] = False
    if _CV2[0]: return finish_cv(buf, bloom, vig, contrast, lift, grade)
    from scipy.ndimage import gaussian_filter
    surf = skia.Surface(buf, colorType=N32, alphaType=skia.kPremul_AlphaType); c = surf.getCanvas()
    st = _bloom_state(buf)
    if bloom > 0 and (st['img'] is None or st['n'] % 2 == 0):
        if 'small' not in _POST: _POST['small'] = np_surface(OW // 4, OH // 4)
        sa, ss = _POST['small']; sc_ = ss.getCanvas(); sc_.save(); sc_.scale(.25, .25); sc_.drawImage(surf.makeImageSnapshot(), 0, 0, LINEAR); sc_.restore()
        q = sa[..., :3].astype(np.float32) * (1.7 / 255) - .78; np.clip(q, 0, 1, out=q); q = gaussian_filter(q, (5 * OS, 5 * OS, 0))
        q = (q * (255 * bloom)).astype(np.uint16)
        if q.any():  # numpy bilinear 4x upscale (skia's scaled draw is ~8x slower on the CPU), then drawn 1:1 with screen blend
            b = np.empty((OH, OW, 4), np.uint8); b[..., :3] = np.minimum(up4(q)[:OH, :OW], 255); b[..., 3] = 255; st['img'] = np_image(b)
        else: st['img'] = None
    st['n'] += 1
    snap = surf.makeImageSnapshot()
    c.drawImage(snap, 0, 0, skia.SamplingOptions(), skia.Paint(ColorFilter=_tables(grade, contrast, lift), BlendMode=skia.BlendMode.kSrc))
    if bloom > 0 and st['img'] is not None:
        c.drawImage(st['img'], 0, 0, skia.SamplingOptions(), skia.Paint(BlendMode=skia.BlendMode.kScreen))
    if vig > 0: c.drawImage(_vig_img(vig), 0, 0, skia.SamplingOptions(), skia.Paint(BlendMode=skia.BlendMode.kModulate))
    surf.flushAndSubmit() if hasattr(surf, 'flushAndSubmit') else None


def finish_np(buf, bloom=0.40, vig=0.64, contrast=0.97, lift=0.012, grade=None):
    """Grade (contrast/lift LUT) + quarter-res bloom (screen blend) + vignette, in place, integer math (~90 ms at 1080p)."""
    from scipy.ndimage import gaussian_filter
    if 'small' not in _POST: _POST['small'] = np_surface(OW // 4, OH // 4); _POST['up'] = np_surface(OW, OH)
    if bloom > 0:
        sa, ss = _POST['small']; sc_ = ss.getCanvas(); sc_.save(); sc_.scale(.25, .25); sc_.drawImage(np_image(buf), 0, 0, LINEAR); sc_.restore()
        s = sa[..., :3].astype(np.float32) * (1.7 / 255) - .78; np.clip(s, 0, 1, out=s); s = gaussian_filter(s, (5 * OS, 5 * OS, 0))
        q = (s * (255 * bloom)).astype(np.uint16)
    if grade and grade != 'neutral' and grade in GRADES:
        i3 = buf[..., :3].astype(np.uint16); i3 += _OFF; x = _glut(grade, contrast, lift)[i3].astype(np.uint16); del i3
    else: x = _lut(contrast, lift)[buf[..., :3]].astype(np.uint16)
    if bloom > 0 and q.any():
        b = up4(q)[:OH, :OW]; xb = x * b; xb += 255; xb >>= 8; x += b; x -= xb  # screen: x + b - x*b/255
    if vig > 0: x *= _vig16(vig); x >>= 8
    np.minimum(x, 255, out=x); buf[..., :3] = x


def up4(q):
    """Bilinear 4x upscale of a small (h, w, c) uint16 image in numpy (the skia scaled draw costs ~60 ms at 1080p)."""
    p = np.concatenate([q[:, :1], q, q[:, -1:]], 1); L, M, Rr = p[:, :-2], p[:, 1:-1], p[:, 2:]
    h = np.stack([(5 * M + 3 * L) >> 3, (7 * M + L) >> 3, (7 * M + Rr) >> 3, (5 * M + 3 * Rr) >> 3], 2).reshape(q.shape[0], -1, q.shape[2])
    p = np.concatenate([h[:1], h, h[-1:]], 0); L, M, Rr = p[:-2], p[1:-1], p[2:]
    return np.stack([(5 * M + 3 * L) >> 3, (7 * M + L) >> 3, (7 * M + Rr) >> 3, (5 * M + 3 * Rr) >> 3], 1).reshape(-1, h.shape[1], q.shape[2])


def hblur(buf, sig):
    """Fast horizontal motion blur for whip pans (box blur ~ gaussian sigma)."""
    k = max(1, int(sig * 1.2 * OS)); x = buf[..., :3].astype(np.float32); w = buf.shape[1]
    pad = np.concatenate([np.repeat(x[:, :1], k + 1, 1), x, np.repeat(x[:, -1:], k, 1)], 1)
    cs = np.cumsum(pad, axis=1); out = (cs[:, 2 * k + 1:] - cs[:, :-2 * k - 1]) / (2 * k + 1)
    buf[..., :3] = np.clip(out[:, :w], 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- puppet character
BODY_TOP, BODY_BOT, HEAD_R = -345, -128, 100
HEAD_CY = BODY_TOP - 74
SHOULDER = (-56, BODY_TOP + 54)
# rig v2 (default): webcomic proportions ~4.5 heads tall: smaller head on a neck, narrower torso, long legs and arms
# rig v3 proportions (24. 11. 2026, user's reference): big round head (~3.2 heads tall), thin neck, narrow sloped shoulders, slim torso
HIP2 = -190; SH2 = HIP2 - BODY_BOT; HS2 = 1.0; NECK2 = 51; TX2 = .9; HEGG = 1.04; LEGW = 40; LEGK = 1.4; ARMUP = 1.4


def is_v2(spec): return (spec or {}).get('rig', 'v2') != 'v1'
def rig_geo(spec):  # 27. 11. 2026 rig 'adult' (Behind the Curtain): smaller head (~4.5 heads tall), longer legs, wider shoulders
    spec = spec or {}
    if spec.get('rig') != 'adult': return HS2, 0.0, 0.0
    ch = spec.get('age') == 'child'  # child: bigger head, shorter legs (scale the figure with height ~.7)
    k = float(spec.get('head', .7 if ch else .54)); return HS2 * k, float(spec.get('neck_drop', 46.0)), float(spec.get('legs', 96 if ch else 134))  # P13: neck_drop = shorter neck (real look)  # head scale, head drop toward the neck, extra leg length
def head_cy(spec):
    if not is_v2(spec): return HEAD_CY
    hs, dh, L = rig_geo(spec); return HEAD_CY - NECK2 + SH2 + dh - L
def fig_px(spec):
    """P12: drawn height (px at s 1) from the soles to the top of the head, for this cast look (head scale, legs, height)."""
    if not is_v2(spec): return float(-(HEAD_CY - HEAD_R))
    hs, dh, L = rig_geo(spec); he = HEGG * (1.16 if (spec or {}).get('rig') == 'adult' else 1.0)
    return float(-(head_cy(spec) - HEAD_R * hs * he)) * float((spec or {}).get('height', .74 if (spec or {}).get('age') == 'child' else 1.0))
def hip_h(spec): return (-HIP2 + rig_geo(spec)[2]) if is_v2(spec) else -BODY_BOT
ARM = {  # left arm: (elbow, hand, show_hand); the right arm is mirrored
    'down': ((-90, -235), (-96, -168), True), 'pocket': ((-96, -232), (-70, -176), False),
    'hip': ((-128, -238), (-84, -190), True), 'present': ((-128, -306), (-208, -338), True),
    'gesture': ((-136, -262), (-152, -352), True), 'chin': ((-128, -262), (-62, -322), True),
    'hat': ((-140, -400), (-104, -482), True), 'hold': ((-96, -236), (-44, -214), True),
    'push': ((-120, -270), (-190, -262), True), 'up': ((-138, -392), (-150, -500), True),
    'shrug': ((-132, -246), (-184, -312), True), 'cross': ((-70, -236), (40, -262), True),
    'wave': ((-150, -330), (-176, -446), True), 'head': ((-150, -380), (-86, -470), True),
    'point': ((-150, -300), (-236, -306), True),
    'chest': ((-118, -236), (-16, -282), True), 'belly': ((-116, -212), (-14, -196), True), 'mouth': ((-132, -280), (-22, -398), True),
    'cheek': ((-140, -300), (-64, -412), True), 'stretch': ((-160, -420), (-130, -540), True), 'hug': ((-100, -236), (36, -228), True),
    'reach': ((-128, -262), (-222, -276), True), 'reach_low': ((-112, -222), (-176, -186), True),
    'shoulder': ((-136, -320), (-226, -350), True), 'embrace': ((-140, -268), (-236, -262), True),
    'shoulder_low': ((-140, -270), (-232, -262), True), 'aimhead': ((-142, -276), (-234, -304), True), 'hair': ((-170, -380), (-104, -486), True),
    'cheek_lean': ((-156, -232), (-86, -384), True), 'knees': ((-112, -268), (-30, -300), True), 'lap': ((-112, -200), (-120, -150), True), 'lap_front': ((-124, -226), (-30, -150), True), 'carry2': ((-122, -232), (-62, -268), False), 'hold2': ((-97, -236), (-102, -226), False)}  # 27. 11.: hands meet in the lap, elbows bent (straight arms on the knees read as standing)
POSES = dict(idle=('down', 'down'), present=('down', 'present'), explain=('gesture', 'down'), think=('down', 'chin'),
             pockets=('pocket', 'pocket'), celebrate=('up', 'up'), shrug=('shrug', 'shrug'), point=('down', 'point'),
             hips=('hip', 'hip'), hold=('hold', 'hold'), tiphat=('down', 'hat'), wave=('down', 'wave'), arms_crossed=('cross', 'cross'),
             facepalm=('down', 'head'), stressed=('head', 'head'), push=('down', 'push'), present_left=('present', 'down'),
             chest=('down', 'chest'), breathe=('chest', 'belly'), belly=('belly', 'belly'), yawn=('down', 'mouth'),
             head_in_hands=('cheek', 'cheek'), hands_hair=('hair', 'hair'), stretch=('stretch', 'stretch'), hug=('hug', 'hug'),
             lean=('down', 'cheek_lean'), lean_l=('cheek_lean', 'down'), hug_knees=('knees', 'knees'),
             # two-character moments: _r = partner on the right, _l = partner on the left
             reach_r=('down', 'reach'), reach_l=('reach', 'down'), hand_r=('down', 'reach_low'), hand_l=('reach_low', 'down'),
             shoulder_r=('down', 'shoulder'), shoulder_l=('shoulder', 'down'),
             shoulder_low_r=('down', 'shoulder_low'), shoulder_low_l=('shoulder_low', 'down'),
             embrace_r=('hug', 'embrace'), embrace_l=('embrace', 'hug'),
             aimhead_r=('down', 'aimhead'), aimhead_l=('aimhead', 'down'))  # 15. 12. (Tempelhof 78): a pistol held at the partner's head
# 29. 11.: hands that act - held together in the lap (seated profile), wringing in front of the belly (standing)
ARM.update(lapc=((-100, -236), (-150, -221), True), wring=((-112, -214), (-22, -204), True), wring2=((-108, -220), (-10, -196), True))
ARM.update(snack=((-118, -246), (-104, -292), True))
ARM.update(snack_high=((-146, -388), (-138, -500), True))  # 2. 12. (ep. 4): the hand raised above the head, holding something up to be seen  # 30. 11. (ep. 3): forearm up, the hand at chest height holding a snack
ARM.update(knee_f=((-118, -240), (-58, -200), True))
ARM.update(bars=((-130, -250), (-210, -280), True))  # 12. 12.: hands on motorcycle grips (rm-char figures: charfmt.SEAT_AT 'bars')  # seated, seen from the front: the hands rest on the thighs (they used to hang down to the shins)
POSES.update(lap=('lapc', 'lapc'), wring=('wring', 'wring'))
# 15. 12. (Tempelhof 78 row 71, his "akt 2 ať je 100%"): a telephone receiver at the ear - the near hand at the ear, the other down;
# only a held handset may go to the face (shots.py draws it upright in that hand). RM_PHONEPOSE_OLD=1 = the pose does not exist
if os.environ.get("RM_PHONEPOSE_OLD") != "1":
    ARM.update(ear=((-128, -268), (-6, -396), True)); POSES.update(phone=('down', 'ear'), phone_l=('ear', 'down'))
# 15. 12. (his "Ano" 18:40, Submarine diagnosis: one symmetric idle stance): asymmetric mid-action poses, _r / _l as reach_r / reach_l.
# tell = explains with one hand, the other on the hip; argue = points, hand on hip; plead = one hand open and low toward the other, one at the chest; recoil = a
# hand up to stop, the other to the chest. RM_LIFEPOSE_OLD=1 = these poses do not exist
if os.environ.get("RM_LIFEPOSE_OLD") != "1":
    POSES.update(tell_r=('hip', 'gesture'), tell_l=('gesture', 'hip'), argue_r=('hip', 'point'), argue_l=('point', 'hip'),
                 plead_r=('chest', 'reach_low'), plead_l=('reach_low', 'chest'), recoil_r=('chest', 'push'), recoil_l=('push', 'chest'))
# 12. 12. (Fable grammar task 4, RM_HELDPOSE_OLD): where each pose puts each hand. A held thing must not end at the face: the
# pose is mirrored when only the holding hand goes there; a two-hand face pose with a held thing is a build ERROR.
FACE_ARMS = {'chin', 'head', 'mouth', 'cheek', 'cheek_lean', 'hair'}
def arm_zone(a):
    """'face' | 'up' | 'chest' | 'low' | 'out' for an ARM key (hand point in design px, y up = negative)"""
    if a in FACE_ARMS: return 'face'
    if a not in ARM: return 'low'
    (hx, hy) = ARM[a][1]
    if hy < -420: return 'up'
    if hx < -170: return 'out'
    return 'chest' if hy < -240 else 'low'
POSE_HANDS = {p: (arm_zone(a), arm_zone(b)) for p, (a, b) in POSES.items()}
FACE_BOTH = sorted(p for p, z in POSE_HANDS.items() if z == ('face', 'face'))
def hold_index(poses):
    """the arm (0 / 1, as in POSES) that holds a thing through a shot whose figure takes these poses: never one that goes to the
    face, preferably one that acts (chest / out: reach, present, point); None = no preference (or both reach the face)"""
    best, bs = None, -1
    for i in (0, 1):
        zs = [POSE_HANDS[p][i] for p in poses if p in POSE_HANDS]
        if 'face' in zs: continue
        sc = sum(z in ('chest', 'out') for z in zs)
        if sc > bs: best, bs = i, sc
    if best is None or bs == 0:
        return None if best is None or all('face' not in POSE_HANDS[p] for p in poses if p in POSE_HANDS) else best
    return best
_ARMSW = [0.0]  # hanging arms drag behind a start and swing past a stop (set per figure from the body spring)
# body language per emotion: (head_drop px, shoulders_up px, breath depth x, breath rate x)
POSTURE = dict(sad=(12, -4, 1.0, .8), tired=(10, -6, 1.0, .7), sleepy=(14, -6, 1.2, .6), worried=(4, 10, 1.1, 1.6), nervous=(4, 12, 1.1, 1.8),
               shocked=(-6, 14, 1.2, 1.5), embarrassed=(8, 6, 1.0, 1.3), angry=(2, 8, 1.3, 1.4), relieved=(-2, -8, 1.8, .7),
               calm=(0, -4, 1.4, .8), happy=(-4, 0, 1.0, 1.0), excited=(-6, 4, 1.0, 1.3), confident=(-4, -2, 1.0, 1.0))
EMOTIONS = {  # eyes, mouth, brow, brow_tilt, extras
    'neutral': ('dot', 'smile', 0.0, 0.0, {}), 'calm': ('dot', 'soft', 0.15, -0.2, {}),
    'sleepy': ('half', 'soft', -0.1, -0.35, {}), 'relieved': ('closed', 'soft', 0.35, -0.35, {}),
    'happy': ('closed', 'open', 0.3, 0.0, {}), 'smile': ('dot', 'smile', 0.2, 0.0, {}),
    'smug': ('half', 'smirk', 0.9, 0.0, {}), 'shocked': ('wide', 'o', 1.0, 0.0, {}),
    'nervous': ('wide', 'flat', 1.0, -0.8, {'sweat': True}), 'sad': ('half', 'flat', 0.0, -0.9, {}),
    'angry': ('dot', 'flat', 0.2, 0.9, {}), 'thinking': ('dot', 'flat', 0.5, -0.3, {'pupil': -1}),
    'excited': ('wide', 'open', 1.0, 0.0, {'sparkle': True}), 'tired': ('half', 'flat', -0.2, -0.5, {}),
    'confident': ('half', 'smile', 0.5, 0.0, {}), 'worried': ('dot', 'o', 0.8, -0.8, {}),
    'embarrassed': ('half', 'flat', 0.0, -0.9, {'sweat': True}), 'greedy': ('half', 'smirk', 0.9, 0.3, {'sparkle': True})}
# expressive faces (char_light look, 26. 11. 2026): emotion -> (eyes, mouth, brow, brow_tilt, extras)
EXPR = {'happy': ('joy', 'grin', .35, 0.0, {}), 'excited': ('wide', 'grin', 1.0, 0.0, {'sparkle': True}),
        'sad': ('half', 'frown', .1, -1.25, {'tears': True}), 'angry': ('dot', 'frown', .1, 1.35, {'flush': True}),
        'nervous': ('wide', 'wavy', 1.0, -1.0, {'sweat': True}), 'embarrassed': ('half', 'wavy', .2, -.9, {'sweat': True, 'blushing': True, 'pupil_x': 1}),
        'tired': ('half', 'flat', -.2, -.5, {'bags': True}), 'sleepy': ('half', 'soft', -.1, -.35, {'bags': True}),
        'worried': ('dot', 'wavy', .9, -1.15, {}), 'thinking': ('dot', 'pout', .5, -.3, {'pupil': -1}),
        'shocked': ('wide', 'o', 1.25, 0.0, {'small_pupil': True}), 'smug': ('half', 'smirk', .9, .2, {})}
ADULT_FACES = {  # adult rig (Behind the Curtain): emotion -> eyes, mouth, brow lift, brow tilt (- = inner ends up)
    'neutral': ('dot', 'flat', 0.0, 0.0), 'calm': ('dot', 'soft', .1, -.15), 'smile': ('dot', 'soft', .2, 0.0), 'happy': ('dot', 'smile', .35, 0.0),
    'excited': ('wide', 'smile', .8, 0.0), 'relieved': ('closed', 'soft', .3, -.4), 'worried': ('dot', 'wavy', .75, -1.15),
    'nervous': ('wide', 'wavy', .9, -1.0), 'shocked': ('wide', 'o', 1.3, 0.0), 'sad': ('half', 'frown', .05, -1.3),
    'angry': ('dot', 'frown', -.1, 1.4), 'tired': ('half', 'flat', -.2, -.5), 'sleepy': ('half', 'soft', -.1, -.35),
    'thinking': ('dot', 'flat', .45, -.3), 'confident': ('half', 'soft', .4, 0.0), 'embarrassed': ('half', 'wavy', .1, -.9),
    'smug': ('half', 'smirk', .6, .2), 'greedy': ('half', 'smirk', .7, .3)}
# 1. 12. 2026 (user: "work on the faces and the mimicry", refs mimika.zip 01-14): richer adult faces. A 5th item = extras,
# blended by the performance layer: cheek (0..1 the cheeks push the lower lids up - a real smile squints), lines (smile lines
# nose -> mouth corners), crow (crow's feet at the outer eye corners), forehead (worry / surprise lines), knit (two frown
# lines between the brows), blush (red cheeks), bags (tired). New emotions: laugh, shout, surprised, proud, tender, hold.
ADULT_FACES.update({
    'smile': ('dot', 'smile', .2, 0.0, dict(cheek=.3, lines=.45)),
    'happy': ('dot', 'beam', .35, 0.0, dict(cheek=.55, lines=.8, crow=.4)),
    'laugh': ('joy', 'grin', .45, 0.0, dict(cheek=1.0, lines=1.0, crow=1.0)),
    'excited': ('wide', 'grin', .9, 0.0, dict(cheek=.25, lines=.8, forehead=.55)),
    'proud': ('half', 'smile', .3, 0.0, dict(cheek=.35, lines=.5)),
    'tender': ('half', 'soft', .35, -.35, dict(cheek=.35, lines=.3)),
    'relieved': ('closed', 'soft', .3, -.4, dict(lines=.35)),
    'surprised': ('wide', 'mid', 1.15, 0.0, dict(forehead=.85)),
    'shocked': ('wide', 'o', 1.3, 0.0, dict(forehead=1.0)),
    'worried': ('dot', 'wavy', .75, -1.15, dict(forehead=.8)),
    'nervous': ('wide', 'wavy', .9, -1.0, dict(forehead=.6)),
    'angry': ('dot', 'frown', -.1, 1.4, dict(knit=1.0)),
    'shout': ('dot', 'shout', -.05, 1.3, dict(knit=1.0, lines=.7)),
    'embarrassed': ('half', 'wavy', .1, -.9, dict(blush=1.0)),
    'tired': ('half', 'flat', -.2, -.5, dict(bags=1.0)),
    'hold': ('wide', 'pressed', .7, -.25, dict(forehead=.35)),
})
EMOTIONS.update({'laugh': ('joy', 'grin', 0.4, 0.0, {}), 'shout': ('dot', 'open', 0.1, 0.9, {}), 'surprised': ('wide', 'o', 1.0, 0.0, {}),
                 'proud': ('half', 'smile', 0.4, 0.0, {}), 'tender': ('half', 'soft', 0.3, -0.3, {}), 'hold': ('wide', 'flat', 0.6, -0.2, {})})
POSTURE.update(laugh=(-6, 4, 1.4, 1.4), shout=(-2, 8, 1.2, 1.3), proud=(-6, -2, 1.0, .9), surprised=(-3, 6, 1.0, 1.2), hold=(0, 6, .3, .4), tender=(4, -3, 1.0, .8))
SKINS = dict(light=('#F1CFA8', '#D6AE84'), fair=('#EBC79C', '#CFA677'), tan=('#E6BE8E', '#C99F70'),
             olive=('#C99C6E', '#A97E52'), brown=('#A8754D', '#8A5C38'), dark=('#7A4E32', '#603B24'))


def make_look(d):
    """Fill a cast look with defaults. Keys: skin (preset or hex), outfit suit|hoodie|tshirt|dress|sweater,
    color, shirt, tie, bowtie, hair slick|short|bun|long|curly|bald|none, hair_col, glasses, moustache,
    beard, hat fedora|cap|none, hat_col."""
    d = dict(d or {}); sk = d.get('skin', 'tan')
    if sk in SKINS:
        d.setdefault('skin_d', SKINS[sk][1]); d['skin'] = SKINS[sk][0]
    else:
        d['skin'] = sk; d.setdefault('skin_d', shade(sk, .84))
    d.setdefault('outfit', 'suit'); d.setdefault('color', d.get('suit', '#3B4660'))
    d['suit'] = d['color']; d.setdefault('suit_d', shade(d['color'], .74))
    d.setdefault('shirt', '#F4EFE2'); d.setdefault('tie', '#A8232B'); d.setdefault('hair', 'short')
    d.setdefault('hair_col', '#1C1B22'); d.setdefault('hat_col', '#2E2E38'); d.setdefault('hat_band', '#7E1C24')
    if d.get('hat') is True: d['hat'] = 'fedora'
    if d['hair'] == 'ponytail': d['hair'] = 'wavy_bun'; d['pony'] = True  # 27. 11. 2026: Mia's high ponytail = the v5 up-do front + a swinging tail
    if d['outfit'] == 'pajamas' and 'pants' not in d: d['pants'] = d['color']
    if d.get('rig') == 'adult':  # period outfits (27. 11. 2026): sleeves of overalls show the shirt; uniforms/overalls get matching trousers
        if d['outfit'] == 'overalls': d.setdefault('sleeve', d.get('shirt', '#C9BFA6'))
        fem_ = d.get('skirt') or d['outfit'] == 'dress' or (d['outfit'] in ('coat', 'cardigan') and d.get('lashes'))
        if 'pants' not in d and fem_ and d.get('tights', 'nylon') != 'dark':  # 28. 11.: a woman in a skirt has nylon stockings, not trousers
            sk_ = d['skin'].lstrip('#'); st_ = '7E6A5C'; mixc = ''.join('%02X' % int(int(sk_[i:i + 2], 16) * .5 + int(st_[i:i + 2], 16) * .5) for i in (0, 2, 4))
            d['pants'] = '#' + mixc; d['stockings'] = True; d.setdefault('shoes', '#3A2E26')
        if 'pants' not in d:
            d['pants'] = d['color'] if d['outfit'] in ('suit', 'overalls', 'uniform') else '#3E3D3A' if fem_ else '#4A4844'
        if not _SH_OLD:  # 29. 11. (user): shoes are leather, never the colour of the trousers - work boots, black uniform boots, dark street shoes
            d.setdefault('shoes', {'uniform': '#1F1D1B', 'overalls': '#4E3B2A'}.get(d['outfit'], '#3A2E26' if fem_ else '#2E2824'))
    if is_v2(d) and 'pants' not in d:  # v2 legs are always filled limbs
        d['pants'] = d['skin'] if d['outfit'] in ('dress', 'blouse_skirt') else d['color'] if d['outfit'] == 'suit' else '#3F5878'
    return d


ARM_V3 = {'hair': ((-188, -318), (-116, -440), True), 'chin': ((-128, -262), (-46, -356), True), 'cheek': ((-150, -300), (-114, -398), True)}  # cheek: hands cup the face sides  # rig v3: the bigger head sits higher, so the hand reaches the chin


def _arm(spec, over=None):  # 'name' or ('from', 'to', k) blended: the elbow leads, the hand follows (overlap), no overshoot
    T = dict(ARM, **over) if over else ARM
    if isinstance(spec, str): return T[spec]
    a, b, k0 = spec; ea, ha, sa = T[a]; eb, hb, sb = T[b]
    if os.environ.get('RM_ARMEASE_OLD') == '1': ke = back(min(1.0, k0 * 1.3), 1.6); kh = back(max(0.0, (k0 - .12) / .88), 1.6)  # old: overshoot
    else: ke = ease(min(1.0, k0 * 1.3)); kh = ease(max(0.0, (k0 - .12) / .88))  # RM_ARMEASE_OLD=1 = back(). 11. 12. (B1): was back() overshoot - it put ~80% of a long
    # hand travel into the first 2-3 frames of the blend (facepalm -> celebrate: 111 px in 1 frame, and with ease() the
    # decelerating edge still jumped). ease() gives a smooth bell velocity, so the travel reads as one continuous throw.
    # The elbow/hand stagger stays; the blend LENGTH for long travels is set in shots.py (pose travel speed).
    hx_, hy_ = lerp(ha[0], hb[0], kh), lerp(ha[1], hb[1], kh)
    dx_, dy_ = hb[0] - ha[0], hb[1] - ha[1]; dist = math.hypot(dx_, dy_)
    if dist > 40 and 0 < k0 < 1:  # 29. 11.: the hand travels on an arc (out from the body and up), never on a ruler line
        nx_, ny_ = -dy_ / dist, dx_ / dist
        if nx_ * 1.0 + ny_ * .6 > 0: nx_, ny_ = -nx_, -ny_  # the bulge goes outward (the left arm's outside is -x) and up
        bg = .13 * dist * math.sin(math.pi * min(1.0, max(0.0, kh))); hx_ += nx_ * bg; hy_ += ny_ * bg
    return (lerp(ea[0], eb[0], ke), lerp(ea[1], eb[1], ke)), (hx_, hy_), (sb if kh > .5 else sa)


def _hair_cap(c, R, face, colr, lw, fringe=-62):
    fs = face * 14; hp = skia.Path(); hp.moveTo(-R - 4, -14)
    hp.arcTo(skia.Rect(-R - 4, -R - 6, R + 4, R + 4), 188, 164, False)
    hp.cubicTo(R - 8, -44, 46 + fs, fringe - 8, fs, fringe); hp.cubicTo(-44 + fs, fringe + 4, -R + 6, -40, -R - 4, -14); hp.close()
    shape(c, hp, colr, lw); return hp


def _hair_adult(c, R, face, hair, hc, lw, light, key):
    """Adult hair, front view: side_part (men), low_bun (middle part, hair pulled back), waves (short 60s waves)."""
    fs = face * 16; p = skia.Path()
    if _REAL and hair in ('side_part', 'crew'):  # P13 real look: short men's hair with volume, an uneven top, temples and sideburns
        top = -R - (9 if hair == 'side_part' else 4); j_ = lambda i: 5 * math.sin(i * 2.3 + 1.1)
        p.moveTo(-R + 3, 2)  # left sideburn bottom (ear top)
        p.cubicTo(-R - 7, -30, -R - 4, -R + 14, -60 + fs, top + 10)
        for i, xx in enumerate((-30, 0, 30, 58)):  # uneven locks along the top
            p.quadTo(xx - 16 + fs, top - 4 + j_(i), xx + fs, top + 3 + j_(i + 1))
        p.cubicTo(R - 4 + fs * .5, top + 14, R + 7, -R + 16, R - 3, 2)  # right side down to the sideburn
        p.lineTo(R - 7, 2); p.cubicTo(R - 8, -22, R - 12, -40, R - 30 + fs * .3, -50)  # right temple, receding a little
        p.cubicTo(36 + fs, -60, 14 + fs, -72, -6 + fs, -70)  # M-shaped hairline: the middle lower than the temples
        p.cubicTo(-30 + fs, -72, -48 + fs, -58, -62 + fs, -52); p.cubicTo(-R + 12, -40, -R + 8, -22, -R + 7, 2); p.close()
        part = ((-36 + fs, top + 8), (-30 + fs, -66)) if hair == 'side_part' else None
    elif hair in ('side_part', 'crew'):  # men 1950s-80s: always short (long hair was persecuted), ears and temples free
        top = -R - (22 if hair == 'side_part' else 10)
        p.moveTo(-R + 2, -26); p.cubicTo(-R - 6, -R + 4, -44 + fs, top - 4, 10 + fs, top)
        p.cubicTo(64 + fs, top + 2, R + 8, -R + 6, R - 2, -26); p.lineTo(R - 12, -30)
        if hair == 'side_part': p.cubicTo(R - 22, -70, 30 + fs, -84, -22 + fs, -80); p.cubicTo(-34 + fs, -70, -66 + fs, -70, -R + 12, -36)
        else: p.cubicTo(R - 20, -70, 40 + fs, -80, fs, -80); p.cubicTo(-40 + fs, -80, -R + 20, -70, -R + 12, -30)
        p.close()
        part = ((-30 + fs, top + 6), (-24 + fs, -78)) if hair == 'side_part' else None
    elif hair == 'low_bun':
        p.moveTo(-R - 2, 14); p.cubicTo(-R - 22, -40, -R - 4, -R - 4, -50 + fs, -R - 20); p.quadTo(fs, -R - 30, 50 + fs, -R - 20)
        p.cubicTo(R + 4, -R - 4, R + 22, -40, R + 2, 14); p.quadTo(R - 4, 18, R - 8, 8)
        p.cubicTo(R - 8, -30, 48 + fs, -60, fs, -70); p.cubicTo(-48 + fs, -60, -R + 8, -30, -R + 8, 8); p.quadTo(-R + 4, 18, -R - 2, 14); p.close()
        part = ((fs, -R - 12), (fs, -68))
    else:  # waves: soft scalloped volume, chin-length sides
        p.moveTo(-R - 6, 26)
        pts = [(-R - 22, -40), (-R + 4, -R - 14), (-30 + fs, -R - 30), (30 + fs, -R - 30), (R - 4, -R - 14), (R + 22, -40), (R + 6, 26)]
        px_, py_ = -R - 6, 26
        for (x_, y_) in pts:
            mx_, my_ = (px_ + x_) / 2, (py_ + y_) / 2; nx_, ny_ = mx_ * 1.12, my_ * 1.12 + (6 if my_ > 0 else 0); p.quadTo(nx_, ny_, x_, y_); px_, py_ = x_, y_
        p.lineTo(R - 10, 26); p.cubicTo(R - 4, -30, 50 + fs, -54, 10 + fs, -66); p.cubicTo(-30 + fs, -50, -R + 4, -30, -R + 10, 26); p.close()
        part = None
    shape(c, p, hc, lw)
    c.save(); c.clipPath(p, doAntiAlias=True)  # two-tone: shadow side + a soft sheen on the lit side
    c.drawRect(skia.Rect(-light * 10 if light < 0 else -R - 40, -R - 60, R + 40 if light < 0 else -light * 10 + 0, 60), fp(shade(hc, .8), 160))
    c.drawOval(skia.Rect(light * 46 - 26, -R - 10, light * 46 + 26, -R + 20), fp(shade(hc, 1.35), 90, blur=6)); c.restore()
    c.drawPath(p, ink(lw))
    if part: c.drawLine(part[0][0], part[0][1], part[1][0], part[1][1], ink(lw * .5, shade(hc, .55)))
    for k in (-1, 1):  # a few strand lines
        st = skia.Path(); st.moveTo(k * 22 + fs, -R - 8); st.quadTo(k * 52 + fs, -R + 8, k * (R - 20), -40); c.drawPath(st, ink(lw * .3, shade(hc, .65)))
    if _REAL and hair in ('side_part', 'crew'):  # P13: locks combed from the part, a lighter sheen on a few of them
        for (x0, y0, x1, y1, x2, y2) in ((-30, -R - 12, 0, -R - 2, 34, -78), (-24, -R - 2, 10, -86, 52, -60), (-40, -R - 6, -70, -88, -84, -40), (10, -R - 16, 50, -R - 6, 80, -70)):
            st = skia.Path(); st.moveTo(x0 + fs, y0); st.quadTo(x1 + fs, y1, x2 + fs, y2); c.drawPath(st, ink(lw * .35, shade(hc, 1.7)))


def _eye_v2(c, ex, eyy, sq, spec, lw, pupil=0.0, face=0.0, lid=True, k=1.0):
    """Rig v2 eye: white, coloured iris, dark pupil, two highlights, upper lid line (webcomic look)."""
    w, h = 12.5 * sq * k, 15.5 * k; px = pupil * 3 + face * 3
    c.drawOval(skia.Rect(ex - w, eyy - h, ex + w, eyy + h), fp('#FFFFFF'))
    c.save(); p = skia.Path(); p.addOval(skia.Rect(ex - w, eyy - h, ex + w, eyy + h)); c.clipPath(p, doAntiAlias=True)
    ir = 10.5 if k <= 1 else 8.5; ix, iy = ex + px, eyy + 2 - (4 if pupil < -.5 else 0)
    c.drawCircle(ix, iy, ir, fp(spec.get('eye_col', '#7A4A2A'))); c.drawCircle(ix, iy + 3, ir * .7, fp(shade(spec.get('eye_col', '#7A4A2A'), 1.25), 120))
    c.drawCircle(ix, iy, 5.2, fp((20, 16, 18))); c.drawCircle(ix + 3.5, iy - 4, 3.0, fp('#FFFFFF')); c.drawCircle(ix - 3, iy + 4, 1.4, fp('#FFFFFF', 200))
    c.restore(); c.drawOval(skia.Rect(ex - w, eyy - h, ex + w, eyy + h), ink(lw * .45))
    if lid:
        lp = skia.Path(); lp.addArc(skia.Rect(ex - w - 1, eyy - h - 1, ex + w + 1, eyy + h + 1), 200, 140); c.drawPath(lp, ink(lw * .95))


def _eye_v4(c, ex, eyy, sq, spec, lw, pupil=0.0, face=0.0, out=1, lid=True, k=1.0):
    """Face v4 (26. 11. 2026, closer to the channel reference art): taller eye, big iris with lid shadow and ring,
    two highlights, no outline round the white; thick upper lid (winged with lashes), thin lower lid at the outer side."""
    if spec.get('rig') == 'adult':  # adult rig (27. 11. 2026, Behind the Curtain refs): small almond eye, small dark iris, one lid line
        w = 12.5 * sq * k; h = 7.5 * k; px = pupil * 2.5 + face * 3; ec = spec.get('eye_col', '#4A3426')
        al = skia.Path(); al.moveTo(ex - w, eyy + 1); al.quadTo(ex - w * .1, eyy - 2.1 * h, ex + w, eyy); al.quadTo(ex + w * .1, eyy + 1.5 * h, ex - w, eyy + 1); al.close()
        c.drawPath(al, fp('#F2EDE2')); c.save(); c.clipPath(al, doAntiAlias=True)
        c.drawCircle(ex + px, eyy - 1, 6.6 * min(k, 1.15), fp(ec)); c.drawCircle(ex + px, eyy - 1, 2.8, fp((20, 16, 14)))
        c.drawCircle(ex + px + 2, eyy - 4, 1.5, fp('#FFFFFF', 200)); c.restore()
        up = skia.Path(); up.moveTo(ex - w - 1, eyy + 1); up.quadTo(ex - w * .1, eyy - 2.1 * h, ex + w + 1, eyy); c.drawPath(up, ink(lw * .75))
        lo = skia.Path(); lo.moveTo(ex - w * .5, eyy + h * .7); lo.quadTo(ex, eyy + h * .85, ex + w * .6, eyy + h * .5); c.drawPath(lo, ink(lw * .3, shade(spec['skin_d'], .7)))
        return
    m5 = 1.22 if spec.get('mia5') else 1.14 if spec.get('leo5') else .66 if spec.get('rig') == 'adult' else 1.0  # look v5: bigger, rounder eyes; adult rig: smaller, calmer eyes
    w, h = 13.5 * sq * k * m5 * (1.06 if m5 > 1 else 1), 17.5 * k * (1.06 if m5 > 1 else 1); px = pupil * 3 + face * 3
    ec = spec.get('eye_col', '#7A4A2A'); eo = skia.Path(); eo.addOval(skia.Rect(ex - w, eyy - h, ex + w, eyy + h))
    c.drawPath(eo, fp('#FFFDF8')); c.save(); c.clipPath(eo, doAntiAlias=True)
    ir = (12.6 if k <= 1 else 9.0) * m5; ix, iy = ex + px, eyy + (0.5 if k <= 1 else 2) - (4 if pupil < -.5 else 0)
    c.drawCircle(ix, iy, ir, fp(ec)); c.drawCircle(ix, iy + 4, ir * .72, fp(shade(ec, 1.35), 140, blur=2))
    c.drawCircle(ix, iy, ir, ink(lw * .32, shade(ec, .5)))
    c.drawCircle(ix, iy, (5.8 if k <= 1 else 4.2) * m5, fp((22, 16, 16)))
    if lid: c.drawRect(skia.Rect(ex - w - 2, eyy - h - 2, ex + w + 2, eyy - h + 6), fp(shade(ec, .45), 95, blur=2))
    c.drawOval(skia.Rect(ix + 1 * m5, iy - 9 * m5, ix + 8.5 * m5, iy - 1.5 * m5), fp('#FFFFFF')); c.drawCircle(ix - 4.5 * m5, iy + 4.5 * m5, 1.9 * m5, fp('#FFFFFF', 220))
    c.restore()
    c.drawArc(skia.Rect(ex - w, eyy - h, ex + w, eyy + h), 70 if out > 0 else 50, 60, False, ink(lw * .38, shade(spec['skin_d'], .62)))
    if not lid:
        if k > 1: c.drawArc(skia.Rect(ex - w, eyy - h, ex + w, eyy + h), 200, 140, False, ink(lw * .7))  # wide open: thin lid
        return
    lp = skia.Path(); lp.addArc(skia.Rect(ex - w - .5, eyy - h - .5, ex + w + .5, eyy + h + .5), 192, 156); c.drawPath(lp, ink(lw * (1.2 if spec.get('lashes') else .95)))
    _eye_wing(c, ex, eyy, w, h, out, spec, lw)


_FACE = [None]  # 28. 11. (night): performance layer (engine/acting.py) - phased face of the adult rig: dict(brow, tilt, open, asym, mouth, py, masym)


def _eye_adult(c, ex, eyy, sq, spec, lw, pupil, face, out, op=1.0, py=0.0, cheek=0.0, crow=0.0):
    """Adult eye with a CONTINUOUS lid (op: 0 closed .. .56 heavy .. 1 open .. 1.28 wide): blinks close and open in stages,
    the lids follow the brows (one 'eye mask'), half blinks and slow blinks are possible.
    1. 12.: cheek 0..1 = a real smile pushes the lower lid up (squint); laughing (op small + cheek) = an upward crescent;
    crow = crow's feet at the outer corner (refs mimika 01/02/07)."""
    if crow > .05:
        for k in (-1, 0, 1):
            x0 = ex + out * 15 * sq; y0 = eyy + 1 + k * 5
            c.drawLine(x0, y0, x0 + out * 9 * sq, y0 + k * 4 - 1, ink(lw * .38, shade(spec['skin_d'], .72), int(200 * min(1.0, crow))))
    if op < .45 and cheek > .55:  # laughing: the eye a crescent arching up, a little lid line under it
        e = skia.Path(); e.moveTo(ex - 12 * sq, eyy + 4); e.quadTo(ex, eyy - 9, ex + 12 * sq, eyy + 4); c.drawPath(e, ink(lw * 1.0))
        l_ = skia.Path(); l_.moveTo(ex - 8 * sq, eyy + 10); l_.quadTo(ex, eyy + 6, ex + 8 * sq, eyy + 10); c.drawPath(l_, ink(lw * .35, shade(spec['skin_d'], .7)))
        if spec.get('lashes'): c.drawLine(ex + out * 11 * sq, eyy + 1, ex + out * 17 * sq, eyy - 3, ink(lw * .5))
        return
    if op < .12:
        e = skia.Path(); e.moveTo(ex - 11 * sq, eyy + 1); e.quadTo(ex, eyy + 8, ex + 11 * sq, eyy + 1); c.drawPath(e, ink(lw * .8))
        if spec.get('lashes'):
            for k in (0, 1): c.drawLine(ex + out * (4 + 6 * k) * sq, eyy + 6 - k * 2, ex + out * (9 + 7 * k) * sq, eyy + 13 - k, ink(lw * .5))
        return
    wd = max(0.0, op - 1.0); w = 12.5 * sq * (1 + .35 * wd) * (.86 if _REAL else 1.0); h = 7.5 * (.85 if _REAL else 1.0); up = 2.1 * h * min(op, 1.0) + 9 * wd; lo = 1.5 * h * min(1.0, .25 + .75 * op) + 3 * wd
    if cheek > 0: lo *= 1 - .7 * min(1.0, cheek); up *= 1 - .18 * min(1.0, cheek)  # the cheek lifts the lower lid
    px = pupil * 2.5 + face * 3; ec = spec.get('eye_col', '#4A3426')
    al = skia.Path(); al.moveTo(ex - w, eyy + 1); al.quadTo(ex - w * .1, eyy - up, ex + w, eyy); al.quadTo(ex + w * .1, eyy + lo, ex - w, eyy + 1); al.close()
    c.drawPath(al, fp('#F2EDE2')); c.save(); c.clipPath(al, doAntiAlias=True)
    iy = eyy - 1 + py * 2.6
    c.drawCircle(ex + px, iy, 6.6, fp(ec)); c.drawCircle(ex + px, iy, 2.8 - .5 * min(1.0, wd * 4), fp((20, 16, 14)))
    c.drawCircle(ex + px + 2, iy - 3, 1.5, fp('#FFFFFF', 200)); c.restore()
    u_ = skia.Path(); u_.moveTo(ex - w - 1, eyy + 1); u_.quadTo(ex - w * .1, eyy - up, ex + w + 1, eyy); c.drawPath(u_, ink(lw * (.75 + .5 * max(0.0, 1 - op))))  # a heavy lid reads darker
    if _REAL:  # P13: the upper lid fold and a little socket shadow above the eye
        cr = skia.Path(); cr.moveTo(ex - w * .8, eyy - up * .55 - 4); cr.quadTo(ex, eyy - up - 7, ex + w * 1.05, eyy - up * .4 - 3); c.drawPath(cr, ink(lw * .35, shade(spec['skin_d'], .72)))
        c.drawOval(skia.Rect(ex - w * 1.1, eyy - up - 12, ex + w * 1.1, eyy - up + 2), fp(spec['skin_d'], 70, blur=4))
    l_ = skia.Path(); l_.moveTo(ex - w * .5, eyy + lo * .62); l_.quadTo(ex, eyy + lo * .76, ex + w * .6, eyy + lo * .45); c.drawPath(l_, ink(lw * .3, shade(spec['skin_d'], .7)))
    if op < .8 and spec.get('lashes'): c.drawLine(ex + out * 11 * sq, eyy, ex + out * 17 * sq, eyy + 3, ink(lw * .5))


EYE_OPEN = dict(wide=1.28, dot=1.0, half=.56, closed=0.0, joy=.3)  # 1. 12.: joy = laughing, the lids nearly shut (crescents)


def _eye_wing(c, ex, eyy, w, h, out, spec, lw, ty=None):
    """Outer corner flick of the upper lid: a long tapered wing + one lash with lashes, a short tick without."""
    ox = ex + out * w * .97; oy = (eyy - h * .26) if ty is None else ty
    g = skia.Path(); g.moveTo(ox - out * 6, oy - 5)
    if spec.get('lashes'):
        g.quadTo(ox + out * 7, oy - 6, ox + out * 13, oy - 14); g.quadTo(ox + out * 7, oy + 1, ox - out * 2, oy + 3); g.close(); c.drawPath(g, fp(INK))
        l2 = skia.Path(); l2.moveTo(ox - out * 7, oy - 9); l2.quadTo(ox - out * 1, oy - 15, ox + out * 3, oy - 22); c.drawPath(l2, ink(lw * .45))
    else:
        g.moveTo(ox - out * 3, oy - 3); g.quadTo(ox + out * 1, oy - 3, ox + out * 3, oy - 5); c.drawPath(g, ink(lw * .55))


def _brow_v4(c, ex, by, sq, out, tilt_px, spec, lw, male):
    """Tapered brow: thick at the inner end, thin at the outer tip, arched."""
    t0 = 7.5 if male else 5.2; t1 = 2.2 if male else 1.4
    if spec.get('rig') == 'adult': t0, t1 = t0 * 1.3, t1 * 1.25  # 1. 12. (refs mimika): bolder brows carry the expression
    if _REAL: t0, t1 = t0 * .62, t1 * 1.2  # P13: real look - straighter, thinner brows
    if spec.get('leo5'): t0, t1, by = 10.5, 3.6, by + 3  # look v5: Leo's thick, straighter brows
    xi, xo = ex - out * 14 * sq, ex + out * 15 * sq; yi, yo = by + tilt_px, by - tilt_px * .6 + 2
    cx, cy = ex + out * 3 * sq, min(yi, yo) - (3 if _REAL else 7)
    b = skia.Path(); b.moveTo(xi, yi - t0 / 2); b.quadTo(cx, cy - t0 / 2, xo, yo - t1 / 2)
    b.lineTo(xo, yo + t1 / 2); b.quadTo(cx, cy + t0 * .55, xi, yi + t0 / 2); b.close()
    c.drawPath(b, fp(spec.get('brow_col') or shade(spec.get('hair_col', '#3A2A20'), .5 if male else .58)))


SLEEVE = dict(cardigan=1.0, jacket=1.0, overalls=1.0, uniform=1.0, coat=1.0, tshirt=.42, dress=.3, suit=1.0, hoodie=1.0, sweater=1.0, pajamas=1.0, blouse_skirt=1.0)


def _tube(pt, a, b, w0, w1, n=14):
    """Filled limb along a curve pt(t) from t=a to t=b, width w0 -> w1, rounded ends."""
    L, R_ = [], []
    for i in range(n + 1):
        t = a + (b - a) * i / n; x, y = pt(t); x2, y2 = pt(min(1, t + .01)); x1, y1 = pt(max(0, t - .01))
        dx, dy = x2 - x1, y2 - y1; d = math.hypot(dx, dy) or 1; nx, ny = -dy / d, dx / d; w = lerp(w0, w1, i / n) / 2
        L.append((x + nx * w, y + ny * w)); R_.append((x - nx * w, y - ny * w))
    p = skia.Path(); p.moveTo(*L[0])
    for q in L[1:]: p.lineTo(*q)
    ex_, ey_ = pt(b); p.arcTo(skia.Rect(ex_ - w1 / 2, ey_ - w1 / 2, ex_ + w1 / 2, ey_ + w1 / 2), math.degrees(math.atan2(L[-1][1] - ey_, L[-1][0] - ex_)), 180, False)
    for q in reversed(R_): p.lineTo(*q)
    p.close(); sx_, sy_ = pt(a); cap = skia.Path(); cap.addCircle(sx_, sy_, w0 / 2)
    return skia.Op(p, cap, skia.PathOp.kUnion_PathOp) or p


_OLF = {}


def _ol_q(dev):
    """Resolution of the outline blur (29. 11. quality fix): the old rule (.5 / (dev / 1.1), down to 1/8 in closeups) left the
    ~4 px closeup contour under one low-res pixel, so it came out scalloped. 1/2 in wides, 3/8 in closeups: smooth, ~+40 ms per closeup.
    RM_OL_OLDQ=1 = the old rule."""
    if os.environ.get("RM_OL_OLDQ") == "1": return max(.12, min(.5, round(.5 / max(1.0, dev / 1.1) * 8) / 8))
    return .5 if dev <= 1.6 else .375


def _outline_filter(r, dev=1.0):
    """Ink contour of radius ~r around everything drawn in the layer: blurred alpha, hard threshold (much cheaper than Dilate).
    dev: device scale of the layer (27. 11. 2026): in closeups the blur ran on a huge half-res layer (~75 ms per character);
    it now runs at a resolution that keeps ~the same device-pixel detail as a wide shot (closeup ~2x faster, same contour)."""
    q = _ol_q(dev); key_ = (r, q)
    if key_ not in _OLF:
        th = skia.ColorFilters.Compose(skia.ColorFilters.Blend(C(INK), skia.BlendMode.kSrcIn),
                                       skia.ColorFilters.Matrix([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, -.6]))
        dn = skia.ImageFilters.MatrixTransform(skia.Matrix.Scale(q, q), skia.SamplingOptions(skia.FilterMode.kLinear), None)
        bl = skia.ImageFilters.Blur(r * .56 * q, r * .56 * q, skia.TileMode.kDecal, dn)
        up = skia.ImageFilters.MatrixTransform(skia.Matrix.Scale(1 / q, 1 / q), skia.SamplingOptions(skia.FilterMode.kLinear), bl)
        _OLF[key_] = skia.ImageFilters.Merge([skia.ImageFilters.ColorFilter(th, up), None])
    return _OLF[key_]


_RIM = [None]  # speed (29. 11.): the soft light rim of the current figure (sigma in device px, colour); applied inside the figure's own tight layer
_RIMF = {}


def char_filter(c, ol):
    """Image filter of a figure's tight layer: the ink outline (ol > 0) and, when the caller set _RIM, the soft light rim around it.
    The rim used to be a DropShadow on a full-frame layer around the whole figure (the single biggest cost of a frame). Here it shares the
    low-resolution blurred alpha of the outline: one downscale, two small blurs, then upscale. RM_RIM_FAST=0 = the old full-frame path."""
    m = c.getTotalMatrix(); dx_, dy_ = abs(m.getScaleX()) or 1.0, abs(m.getScaleY()) or 1.0
    rim = _RIM[0]
    if rim is None: return _outline_filter(ol, dx_) if ol > 0 else None
    sig, col = rim
    q = _ol_q(dx_) if ol > 0 else .25
    key_ = (ol, q, round(dx_, 3), round(dy_, 3), round(sig, 2), col)
    if key_ not in _RIMF:
        lin = skia.SamplingOptions(skia.FilterMode.kLinear)
        dn = skia.ImageFilters.MatrixTransform(skia.Matrix.Scale(q, q), lin, None)
        if ol > 0:
            th = skia.ColorFilters.Compose(skia.ColorFilters.Blend(C(INK), skia.BlendMode.kSrcIn),
                                           skia.ColorFilters.Matrix([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, -.6]))
            bl = skia.ImageFilters.Blur(ol * .56 * q, ol * .56 * q, skia.TileMode.kDecal, dn)
            inked = skia.ImageFilters.ColorFilter(th, bl)  # the ink silhouette at low resolution
            ink_up = skia.ImageFilters.MatrixTransform(skia.Matrix.Scale(1 / q, 1 / q), lin, inked)
            shadow_src = inked
        else: ink_up = None; shadow_src = dn
        sh = skia.ImageFilters.DropShadowOnly(0, 0, sig / dx_ * q, sig / dy_ * q, col, shadow_src)
        rim_up = skia.ImageFilters.MatrixTransform(skia.Matrix.Scale(1 / q, 1 / q), lin, sh)
        _RIMF[key_] = skia.ImageFilters.Merge([rim_up, ink_up, None] if ink_up is not None else [rim_up, None])
    return _RIMF[key_]


_TT = [False]  # look v5: two-tone shadows (set per character by draw_char from the key light)


CEL_SOFT = os.environ.get("RM_CEL_SOFT", "0") == "1"  # soft (blurred) inner edge of the two-tone core band


def _cel(c, path, colr, dx, dy=0.0, a=255, blend=None):
    """Hard cel shadow / rim band: the part of path NOT covered by path shifted by (dx, dy).
    Look v5 (two_tone): a second, darker core band inside the shadow, with a softened inner edge."""
    sh_ = skia.Path(path); sh_.offset(dx, dy); band = skia.Op(path, sh_, skia.PathOp.kDifference_PathOp)
    if band is None: return
    if _TT[0] and blend is None and isinstance(colr, str) and len(colr) == 7:  # 28. 11.: shadows lean cool (never plain darker grey-brown)
        r_, g_, b_ = int(colr[1:3], 16), int(colr[3:5], 16), int(colr[5:7], 16)
        if (r_ * .3 + g_ * .59 + b_ * .11) < 150: colr = '#%02X%02X%02X' % (int(r_ * .9), int(g_ * .93), min(255, int(b_ * 1.06 + 6)))
    c.drawPath(band, fp(colr, a, blend=blend))
    if _TT[0] and blend is None and a >= 150 and isinstance(colr, str):
        sh2 = skia.Path(path); sh2.offset(dx * .42, dy * .42); core = skia.Op(path, sh2, skia.PathOp.kDifference_PathOp)
        if core is not None: c.drawPath(core, fp(shade(colr, .86), min(255, a), blur=.9 if CEL_SOFT else 0))  # blur here cost ~50 ms/closeup


# hand shapes (body v4, 26. 11. 2026): fingers as (y across the palm, angle deg, length); y > 0 = thumb side; thumb (angle, length, in_front)
HAND_SHAPES = {
    'relaxed': ([(5.5, 3, 15), (0, 1, 17), (-5.5, -1, 16), (-10.5, -3, 12)], (34, 11, False)),
    'open':    ([(7, 14, 18), (1, 4, 20), (-5, -8, 19), (-11, -22, 15)], (62, 15, False)),
    'flat':    ([(6.5, 2, 17), (0, 1, 19), (-6.5, -1, 18), (-12, -3, 14)], (30, 13, False)),
    'point':   ([(6.5, 0, 22), (0, 40, 7), (-6.5, 44, 7), (-12, 48, 6)], (24, 10, True)),
    'fist':    ([(6.5, 30, 7), (0, 34, 8), (-6.5, 38, 8), (-12, 42, 6)], (-62, 10, True)),
    'grip':    ([(7, 20, 16), (1, 7, 18), (-5, -6, 17), (-11, -19, 13)], (44, 8, False)),
    # 29. 11.: hands that act - limp (grief, tiredness), clasp (hands held together in the lap, wringing), pinch (a sheet of paper)
    'limp':    ([(5.5, 9, 16), (0, 11, 18), (-5.5, 13, 17), (-10.5, 16, 13)], (18, 10, False)),
    'clasp':   ([(6.5, 22, 12), (0, 25, 13), (-6.5, 28, 13), (-12, 31, 10)], (-40, 11, True)),
    'pinch':   ([(6.5, 26, 15), (0, 5, 16), (-6.5, 3, 15), (-12, 1, 12)], (8, 15, True)),
    'tense':   ([(6, 16, 12), (0, 19, 13), (-6, 22, 12), (-11, 25, 9)], (40, 9, False)),      # nervous: fingers half curled
    'spread':  ([(8, 26, 19), (1.5, 8, 21), (-5, -10, 20), (-11, -28, 16)], (74, 16, False)),  # shock: fingers wide apart
    'cradle':  ([(6.5, 12, 15), (0, 15, 17), (-6.5, 18, 16), (-12, 21, 12)], (50, 13, False))} # something small held in the palm  # fingers spread into the hair (27. 11. 2026: 'fist' read as knobs on the head)
HAND_OF = dict(present='open', gesture='open', shrug='open', wave='open', up='open', push='open', stretch='open', reach='open',
               reach_low='open', embrace='flat', shoulder='flat', shoulder_low='flat', aimhead='fist', point='point', chin='fist', hold='fist',
               cross='flat', cheek='flat', cheek_lean='fist', head='flat', chest='flat', belly='flat', mouth='fist', hug='flat', hat='fist',
               knees='flat', hip='fist', lap='relaxed', hair='grip')


HAND_OF.update(cup='fist', sip='fist', table='relaxed', thigh='relaxed', folded='fist', reach_table='flat', reach_table_low='flat', lapc='clasp', wring='clasp', wring2='clasp', read='pinch', knee_f='relaxed', bars='fist', hold='cradle', carry2='grip')  # 28. 11.: fingers close round the mug


class _HS(str):
    """A hand shape name that also carries the blend it comes from (29. 11.): ('from shape', 'to shape', k)."""
    mix = None


def _downish(a):
    """3. 12. (selftest breath: the hand snapped 7 px when the idle drift ended): the idle drift ('_drift<id>', shots.py) is the
    hanging hand on its way to the belly and back - it keeps the hanging hand's stance / anti-twinning / swing offsets, which
    used to switch off for the drift and on again in one frame. RM_DRIFT_OLD=1 = old."""
    return a == 'down' or (isinstance(a, str) and a.startswith('_drift') and os.environ.get('RM_DRIFT_OLD') != '1')


def _down_w(a):
    """0..1: how much hanging-hand stance an arm spec still has. 1 for 'down' (and the idle drift), fading out over a
    blend away from it and in over a blend back to it. A blend tuple used to read as not-down from its very first frame,
    so the stance offsets switched off in one frame at every pose beat (hands: 18 px at the onset, 17 px at the release;
    hug: 16 px) - the same snap class the drift fix above already handled for strings. RM_DOWNW_OLD=1 = 1 or 0 (old switch)."""
    if isinstance(a, tuple) and os.environ.get('RM_DOWNW_OLD') != '1':
        a0, b0, k0 = a
        if _downish(a0): return max(0.0, 1.0 - k0)
        if _downish(b0): return min(1.0, k0)
        return 0.0
    return 1.0 if _downish(a) else 0.0


def _hs_of(n):
    if n in ('down', 'thigh') and _HAND_DOWN[0]: return _HAND_DOWN[0]  # 29. 11.: hanging hands show the mood (limp / clenched)
    return HAND_OF.get(n, 'relaxed')


def hand_shape(a):
    """Hand shape for an arm pose name or a blended ('from', 'to', k) pose."""
    if isinstance(a, str): return _hs_of(a)
    sa, sb = _hs_of(a[0]), _hs_of(a[1]); out = _HS(sb if a[2] > .5 else sa)
    if sa != sb and os.environ.get("RM_HANDS_OLD") != "1": out.mix = (sa, sb, float(a[2]))
    return out


_HAND_DOWN = [None]
WRIST = dict(tense=6.0, spread=-10.0, cradle=-12.0, relaxed=10.0, limp=20.0, open=-16.0, point=-5.0, flat=0.0, fist=4.0, clasp=14.0, pinch=-8.0, grip=0.0)  # 29. 11.: the hand bends at the wrist (deg, + = droops inward)


def _finger(c, y0, ang, L, wd, skin, lw, m, x0=7.0):
    c.save(); c.translate(x0, y0 * m); c.rotate(ang * m)
    f = skia.Path(); f.addRRect(skia.RRect.MakeRectXY(skia.Rect(-4, -wd / 2, L, wd / 2), wd / 2, wd / 2)); shape(c, f, skin, lw * .42); c.restore()


_REAL = False  # P13: realistic adult face on (set per drawn figure in draw_char)
_HXC = [1.0]  # 28. 11.: head x-compensation while the body is squeezed in a turn (a head is round: it keeps its width)
_HK = [1.22]  # hand scale; adult rig 0.84 (smaller, natural hands)
_CHARHAND = [None]  # 7. 12.: the hands of the charfmt figure drawn last (engine/charfmt.py) - a fist over a held thing is its own hand


def _hand(c, hx_, hy_, ang, m, skin, lw, key, hs='relaxed'):
    """Hand with fingers (body v4): palm, four fingers and a thumb in one of HAND_SHAPES."""
    if _CHARHAND[0] is not None:
        from . import charfmt as _CFh
        if _CFh.redraw_hand(c, hx_, hy_): return
    if key is not None and hs != 'mitten' and _HK[0] < 1 and os.environ.get("RM_HANDS_OLD") != "1":
        return _hand_adult(c, hx_, hy_, ang, m, skin, lw, key, hs)
    if key is not None and hs != 'mitten':
        fing, (ta, tl_, tfront) = HAND_SHAPES.get(hs, HAND_SHAPES['relaxed']); sd = key['skin_d']
        c.save(); c.translate(hx_, hy_); c.rotate(math.degrees(ang))
        if _HK[0] < 1: c.translate(-12, 0); c.rotate(WRIST.get(hs, 0.0) * m); c.translate(12, 0)  # adult rig: a wrist joint hk_ = _HK[0]; c.scale(hk_, hk_ * (1.0 if hk_ > 1 else 1.12)); lw = lw / hk_
        if not tfront: _finger(c, 11, ta, tl_ + 5, 9.5, skin, lw, m, x0=-3)
        for (fy, fa, fl) in fing: _finger(c, fy, fa, fl + 2, 8.6, skin, lw, m)
        pm = skia.Path(); pm.addRRect(skia.RRect.MakeRectXY(skia.Rect(-12, -15, 10, 13), 10, 10)); pm.offset(0, -1.5 * m)
        c.drawPath(pm, fp(skin)); c.save(); c.clipPath(pm, doAntiAlias=True); _cel(c, pm, sd, -4, 6 * m, 190); c.restore(); c.drawPath(pm, ink(lw * .58))
        if hs == 'fist':  # knuckle line
            kp = skia.Path(); kp.moveTo(6, -12 * m); kp.quadTo(10, 0, 6, 10 * m); c.drawPath(kp, ink(lw * .35, shade(sd, .8)))
        if tfront: _finger(c, 11, ta, tl_ + 3, 9.5, skin, lw, m, x0=-3)
        c.restore(); return
    c.save(); c.translate(hx_, hy_); c.rotate(math.degrees(ang))
    th = skia.Path(); th.addOval(skia.Rect(-8, -7, 10, 7)); th.offset(-2, 13 * m)
    shape(c, th, skin, lw * .7)
    pm = skia.Path(); pm.addOval(skia.Rect(-14, -15, 24, 15)); c.drawPath(pm, fp(skin))
    c.save(); c.clipPath(pm, doAntiAlias=True); _cel(c, pm, key['skin_d'], -4, 7 * m, 200); c.restore()
    c.drawPath(pm, ink(lw * .8)); c.drawLine(10, -3 * m, 20, -2 * m, ink(lw * .45))
    c.restore()


# ---- 29. 11.: adult hand (research: AnimSchool hand posing, successive breaking of joints) --------------------------------
# Relaxed hands are never straight: the fingers curl at the middle knuckle, the middle / ring / little finger stay together
# while the index floats a little apart, the wrist bends a little, and the palm tapers from the knuckles to the wrist.
# Shape changes are interpolated, not swapped: the little finger closes first and opens last, the wrist leads and the
# fingers trail (a small wrist break in the middle of a move). RM_HANDS_OLD=1 = the old glove hand.
CURL = dict(relaxed=18.0, open=6.0, flat=4.0, grip=20.0, limp=26.0, tense=30.0, spread=3.0, cradle=26.0, pinch=12.0, point=0.0, fist=0.0, clasp=0.0)


def _shape_params(name):
    fing, (ta, tl_, tf) = HAND_SHAPES.get(name, HAND_SHAPES['relaxed']); out = []
    mid_a = fing[1][1]
    for i, (fy, fa, fl) in enumerate(fing):
        if i >= 1: fa = mid_a + (fa - mid_a) * .55; fy = fing[1][0] + (fy - fing[1][0]) * .86  # middle, ring, little finger together
        else: fa = fa + 3.0  # the index floats a little apart
        out.append([fy, fa, fl + (3.0 if i == 1 else 2.0 if i == 2 else 1.0 if i == 0 else 0.0)])  # middle finger longest
    return out, [ta, tl_, 1.0 if tf else 0.0], CURL.get(name, 14.0), WRIST.get(name, 0.0)


def _hand_hang(c, hx_, hy_, ang, m, skin, lw, key):
    """P13 (real look): a hand hanging at the side seen edge-on - back of the hand out, thumb to the front, fingers loosely
    curled (refs ref5 01/04). Local x runs along the forearm."""
    sd = key['skin_d']; c.save(); c.translate(hx_, hy_); c.rotate(math.degrees(ang)); hk_ = _HK[0] * 1.2; c.scale(hk_, hk_ * 1.05); lw = lw / hk_  # a real hand ~ the face length
    p = skia.Path(); p.moveTo(-12, -9 * m); p.lineTo(18, -11 * m); p.quadTo(34, -11 * m, 40, -2 * m)  # back of the hand to the knuckles
    p.quadTo(44, 8 * m, 34, 12 * m); p.quadTo(26, 13 * m, 22, 8 * m)  # curled finger tips toward the palm
    p.quadTo(10, 12 * m, -12, 10 * m); p.close()
    c.drawPath(p, fp(skin)); c.save(); c.clipPath(p, doAntiAlias=True); _cel(c, p, sd, -4, 6 * m, 170); c.restore(); c.drawPath(p, ink(lw * .55))
    for k_ in (0, 1, 2):  # finger joints
        x0 = 24 + k_ * 5; c.drawLine(x0, -6 * m, x0 + 3, 2 * m, ink(lw * .3, shade(sd, .8)))
    th = skia.Path(); th.moveTo(0, 9 * m); th.quadTo(12, 17 * m, 22, 11 * m); th.quadTo(14, 9 * m, 4, 6 * m); th.close()  # thumb in front
    c.drawPath(th, fp(skin)); c.drawPath(th, ink(lw * .5)); c.restore()


def _hand_adult(c, hx_, hy_, ang, m, skin, lw, key, hs):
    if _REAL and str(hs) == 'relaxed' and getattr(hs, 'mix', None) is None and abs(math.degrees(ang) - 90) < 40:  # P13: hanging arm
        return _hand_hang(c, hx_, hy_, ang, m, skin, lw, key)
    sd = key['skin_d']; mix = getattr(hs, 'mix', None)
    fA, tA, cA, wA = _shape_params(str(hs) if mix is None else mix[0])
    if mix is not None:
        fB, tB, cB, wB = _shape_params(mix[1]); k = mix[2]
        closing = (cB + sum(f[1] for f in fB) / 4) > (cA + sum(f[1] for f in fA) / 4)
        fing = []
        for i in range(4):  # little finger first when closing, last when opening
            dl = (.3 - .1 * i) if closing else (.1 * i)
            ki = min(1.0, max(0.0, (k - dl) / .7)); ki = ki * ki * (3 - 2 * ki)
            fing.append([fA[i][j] + (fB[i][j] - fA[i][j]) * ki for j in range(3)] + [cA + (cB - cA) * ki])
        kt = k * k * (3 - 2 * k); th = [tA[j] + (tB[j] - tA[j]) * kt for j in range(3)]
        wr = wA + (wB - wA) * kt + 9.0 * math.sin(math.pi * k)  # the wrist breaks while the hand travels (fingers trail)
    else:
        fing = [f + [cA] for f in fA]; th = tA; wr = wA
    c.save(); c.translate(hx_, hy_); c.rotate(math.degrees(ang))
    c.translate(-12, 0); c.rotate(wr * m); c.translate(12, 0)
    hk_ = _HK[0]; c.scale(hk_, hk_ * 1.12); lw = lw / hk_
    def finger(x0, y0, a, L, wd, curl):
        a1 = math.radians(a * m); a2 = math.radians((a + curl) * m); L1, L2 = L * .56, L * .46
        x1, y1 = x0 + math.cos(a1) * L1, y0 * m + math.sin(a1) * L1; x2, y2 = x1 + math.cos(a2) * L2, y1 + math.sin(a2) * L2
        p = skia.Path(); p.moveTo(x0 - 3, y0 * m); p.lineTo(x1, y1); p.lineTo(x2, y2)
        st = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        st.setStrokeWidth(wd + 2 * lw * .42); st.setColor(fp(INK).getColor()); c.drawPath(p, st)
        st.setStrokeWidth(wd); st.setColor(fp(skin).getColor()); c.drawPath(p, st)
    ta, tl_, tf = th
    # wrist: skin from the cuff into the palm (no step between sleeve and hand)
    wp = skia.Path(); wp.moveTo(-13, 0); wp.lineTo(-4, 0)
    st = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kButt_Cap); st.setStrokeWidth(17 + 2 * lw * .5); st.setColor(fp(INK).getColor()); c.drawPath(wp, st)
    st.setStrokeWidth(17); st.setColor(fp(skin).getColor()); c.drawPath(wp, st)
    if tf < .5: finger(-2, 10, ta, tl_ + 6, 9.0, 10.0)
    for i in (3, 2, 1, 0) if m > 0 else (0, 1, 2, 3):
        fy, fa, fl, cu = fing[i]; finger(7, fy, fa, fl + 3, 8.2 - .5 * (i == 3), cu)
    # palm: tapers from the knuckles (wide) to the wrist (narrow)
    pm = skia.Path(); pm.moveTo(-13, -10 * m); pm.quadTo(-2, -15 * m, 10, -14 * m); pm.quadTo(14, -1 * m, 10, 12 * m)
    pm.quadTo(-2, 14 * m, -13, 9 * m); pm.quadTo(-16, 0, -13, -10 * m); pm.close()
    c.drawPath(pm, fp(skin)); c.save(); c.clipPath(pm, doAntiAlias=True); _cel(c, pm, sd, -4, 6 * m, 170); c.restore(); c.drawPath(pm, ink(lw * .55))
    wf = skia.Path(); wf.moveTo(-14, 0); wf.lineTo(-7, 0); st = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kButt_Cap)
    st.setStrokeWidth(17 - lw * .6); st.setColor(fp(skin).getColor()); c.drawPath(wf, st)  # no ink line across the wrist (it read as a glove cuff)
    if tf >= .5: finger(-2, 10, ta, tl_ + 4, 9.0, 8.0)
    c.restore()


_SH_OLD = os.environ.get('RM_SHOULDER_OLD') == '1'  # 29. 11.: 1 = old square shoulders, arm tubes on the outer corners
_CAPMODE = [0]  # 0 front/back view, 1 profile (views.py sets it around the profile arms)


# 29. 11. (user: "they look like they have no shoulders - read the anatomy"; then: ecto / meso / endomorph, also for women).
# Half-widths in cm, clothed (+~1.5 cm a side), from anthropometry: bideltoid breadth (the widest point of the upper body =
# the outside of the deltoids on the upper arms) men ~48 cm, women ~41 cm; biacromial (bony shoulder points) men ~40-41,
# women ~35-36; then ribcage, waist and hem/hips; arm = upper-arm thickness. Somatotypes (Sheldon / Heath-Carter):
# ecto = narrow shoulders and hips, thin limbs; meso = broad shoulders over narrower hips (women: hourglass);
# endo = rounder, wider waist and hips than shoulders. spec "somatotype": "ecto" | "meso" (default) | "endo".
# Legs (29. 11., full breadths, cm): thigh, knee, calf, ankle (bare / stocking leg; trousers hang straight from the thigh),
# foot = shoe length (feet ~15 % of stature: men ~26-27 cm, women ~23-24), footw = shoe breadth, nk = half neck breadth.
BODY_CM = {
    ('m', 'meso'): dict(thigh=18.0, knee=13.5, calf=13.5, ankle=8.0, foot=27.0, footw=10.5, nk=6.3, bidelt=25.5, acrom=21.5, chest=17.0, waist=17.0, hip=18.5, arm=11.0, neck=8.4),
    ('m', 'ecto'): dict(thigh=15.0, knee=11.5, calf=11.5, ankle=7.0, foot=27.0, footw=9.5, nk=5.6, bidelt=22.5, acrom=19.5, chest=15.0, waist=15.0, hip=16.5, arm=9.0, neck=7.6),
    ('m', 'endo'): dict(thigh=21.5, knee=15.0, calf=15.0, ankle=9.0, foot=27.5, footw=11.5, nk=7.4, bidelt=26.0, acrom=21.0, chest=19.5, waist=21.5, hip=21.5, arm=12.5, neck=9.0),
    ('f', 'meso'): dict(thigh=17.0, knee=11.0, calf=12.0, ankle=6.6, foot=24.5, footw=9.0, nk=5.2, bidelt=22.0, acrom=19.0, chest=15.0, waist=14.5, hip=19.5, arm=9.0, neck=7.0),
    ('f', 'ecto'): dict(thigh=14.5, knee=9.8, calf=10.4, ankle=6.0, foot=24.5, footw=8.4, nk=4.8, bidelt=20.0, acrom=17.5, chest=13.5, waist=13.5, hip=17.0, arm=8.0, neck=6.6),
    ('f', 'endo'): dict(thigh=20.5, knee=12.5, calf=13.5, ankle=7.4, foot=25.0, footw=9.8, nk=5.8, bidelt=23.0, acrom=19.0, chest=17.0, waist=18.5, hip=22.5, arm=10.5, neck=7.4),
}
CM = 3.345  # rig units per cm in arm space (figure 1.7 m, adult width x1.24); torso space = arm / TX2


def body_cm(spec):
    spec = spec or {}; bd = spec.get('build', 'f' if spec.get('lashes') else 'm'); st = str(spec.get('somatotype', 'meso'))[:4]
    st = {'ekto': 'ecto', 'mezo': 'meso'}.get(st, st)
    return BODY_CM.get((bd, st), BODY_CM[(bd if bd in ('m', 'f') else 'm', 'meso')])


def skirt_k(spec):
    """Width factor for skirts / coat skirts (drawn for a hem of 80 at the waist): they start at the somatotype's hips."""
    if _SH_OLD or not spec or spec.get('rig') != 'adult': return 1.0
    return body_cm(spec)['hip'] * CM / TX2 / 82.0


def skirt_top_k(spec):
    """Factor for the waistband of a skirt / coat skirt (drawn as 80): it starts at the somatotype's waist, under the top."""
    if _SH_OLD or not spec or spec.get('rig') != 'adult': return 1.0
    return (body_cm(spec)['waist'] * CM / TX2 - 3) / 80.0


def _lap_skirt(c, col, lw, k_, kt_, top, face=0.0, hem=124):
    """2. 12. (ep. 4, user: on the bench they looked like standing): a skirt / dress seen from the front while seated -
    the cloth runs from the waist over the foreshortened lap, over the two round knees (BODY_BOT + ~55) and then falls
    straight down in front of the shins to a soft hem (BODY_BOT + hem); the shins come out below. Body coords (x already
    scaled by TX2); the knees follow the leg drawing (front_lap)."""
    d = face * 11; hb = BODY_BOT + hem; sk = skia.Path(); sk.moveTo(-80 * kt_, top); sk.lineTo(80 * kt_, top)
    sk.cubicTo(98 * k_, BODY_BOT - 24, 104 * k_ + d, BODY_BOT + 20, 92 + d, BODY_BOT + 50)  # hip -> outer knee
    sk.cubicTo(90 + d, BODY_BOT + 80, 96 + d, hb - 20, 100 + d, hb)  # the cloth falls from the knee
    for k in range(4): sk.quadTo(100 - 50 * k - 25 + d, hb + (10 if k % 2 == 0 else -2), 100 - 50 * (k + 1) + d, hb)  # soft wavy hem
    sk.cubicTo(-96 + d, hb - 20, -90 + d, BODY_BOT + 80, -92 + d, BODY_BOT + 50)
    sk.cubicTo(-104 * k_ + d, BODY_BOT + 20, -98 * k_, BODY_BOT - 24, -80 * kt_, top); sk.close()
    c.drawOval(skia.Rect(-100 + d, hb - 8, 100 + d, hb + 22), fp((30, 20, 24), 60, blur=6))  # shadow of the skirt on the shins
    shape(c, sk, col, lw); c.save(); c.clipPath(sk, doAntiAlias=True)
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 48 - 30 + d, BODY_BOT + 22, sx * 48 + 30 + d, BODY_BOT + 62), fp(shade(col, 1.12), 170))  # light on the knees
    c.drawRect(skia.Rect(-120, BODY_BOT + 66, 120, hb + 20), fp(shade(col, .86), 120))  # the falling part is in the knees' shade
    c.restore()
    fo = skia.Path(); fo.moveTo(-72, BODY_BOT + 4); fo.quadTo(d, BODY_BOT + 18, 72, BODY_BOT + 4); c.drawPath(fo, ink(lw * .35, shade(col, .72)))  # lap fold
    for fx_ in (-60, 0, 60):  # folds falling from the knees
        fo = skia.Path(); fo.moveTo(fx_ * .8 + d, BODY_BOT + 62 if fx_ else BODY_BOT + 40); fo.lineTo(fx_ + d, hb - 4); c.drawPath(fo, ink(lw * .3, shade(col, .7)))


def arm_w(spec):
    """Upper-arm (sleeve) thickness in arm units; the old rig used 30 for everybody."""
    if _SH_OLD or not spec or spec.get('rig') != 'adult': return 30.0
    return body_cm(spec)['arm'] * CM


def neck_w(spec, old):
    """Half neck breadth (arm units) - men ~12-13 cm, women ~10-11 cm; thicker for endo, thinner for ecto."""
    if _SH_OLD or not spec or spec.get('rig') != 'adult': return old
    return body_cm(spec)['nk'] * CM


def _leg_profile(spec, pants_on):
    """Widths (units) along the leg at t = 0 hip, .5 knee, .66 calf, .96 ankle."""
    b = body_cm(spec)
    if pants_on:  # trousers: straight from the thigh, a little narrower at the hem, never shaped to the calf
        return [(0, b['thigh']), (.5, b['thigh'] * .8), (.96, b['thigh'] * .74)]
    k = .92  # stocking / bare leg: shaped - thigh, slim knee, calf, slim ankle
    return [(0, b['thigh'] * k), (.42, b['knee'] * 1.08), (.5, b['knee']), (.66, b['calf']), (.84, b['ankle'] * 1.15), (.96, b['ankle'])]


def leg_path(pts, spec, pants_on):
    """29. 11.: a leg as a tapered limb along hip -> knee -> foot (it used to be one stroke of constant width)."""
    prof = _leg_profile(spec, pants_on)
    seg = list(zip(pts[:-1], pts[1:])); lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in seg]; tot = sum(lens) or 1
    def at(t):
        u = t * tot
        for (a, b), l in zip(seg, lens):
            if u <= l or (a, b) == seg[-1]:
                f = 0 if l == 0 else min(1, u / l); return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            u -= l
        return pts[-1]
    def wid(t):
        for (t0, w0), (t1, w1) in zip(prof[:-1], prof[1:]):
            if t <= t1: f = (t - t0) / (t1 - t0); f = f * f * (3 - 2 * f); return (w0 + (w1 - w0) * f) * CM
        return prof[-1][1] * CM
    L, R = [], []; n = 30
    for i in range(n + 1):
        t = i / n; x, y = at(t); x1, y1 = at(max(0, t - .02)); x2, y2 = at(min(1, t + .02)); dx, dy = x2 - x1, y2 - y1; d_ = math.hypot(dx, dy) or 1
        w = wid(min(t, .96)) / 2; nx, ny = -dy / d_, dx / d_; L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    p = skia.Path(); p.moveTo(*L[0])
    for q in L[1:]: p.lineTo(*q)
    p.lineTo(*R[-1])
    for q in reversed(R[:-1]): p.lineTo(*q)
    p.close(); return p


def draw_shoe(c, fx, fy, spec, col, lw, view, d=1, lift=0.0, dx=0.0):
    """29. 11.: a real-size shoe (feet ~15 % of stature). Profile: heel behind the ankle, toe ~3/4 of the length in front,
    sole flat, instep sloping to the ankle; a lifted foot pitches toe-down. Front: a foreshortened toe cap as wide as the foot."""
    b = body_cm(spec); fem = spec.get('build', 'f' if spec.get('lashes') else 'm') == 'f'
    if view == 'profile':
        Lf = b['foot'] * CM; ys = fy + 6; xh = fx - d * .24 * Lf; xt = fx + d * .76 * Lf; h = (26 if fem else 31) * (1.7 if spec.get('boots') else 1.0)  # P13: work boots - a high shaft
        p = skia.Path(); p.moveTo(xh + d * 8, ys)
        p.quadTo(xh - d * 3, ys, xh - d * 2, ys - h * .45); p.quadTo(xh - d * 1, ys - h, xh + d * .14 * Lf, ys - h)  # rounded heel counter up to the collar
        p.lineTo(fx + d * .1 * Lf, ys - h * .98)  # ankle opening
        p.quadTo(fx + d * .32 * Lf, ys - h * .78, fx + d * .56 * Lf, ys - h * .52)  # instep / laces
        p.quadTo(xt - d * .01 * Lf, ys - h * .56, xt, ys - h * .3); p.quadTo(xt + d * 2, ys, xt - d * .07 * Lf, ys)  # round toe box
        p.close()
        c.save()
        if lift > 1: c.rotate(d * min(24.0, lift * .4), fx, fy - 6)
        shape(c, p, col, lw * .7)
        c.drawLine(xh + d * 2, ys - 4, xt - d * .1 * Lf, ys - 4, ink(lw * .6, shade(col, .6)))  # welt / sole edge
        c.drawLine(xh + d * .2 * Lf, ys - 4, xh + d * .2 * Lf, ys, ink(lw * .6, shade(col, .6)))  # heel block
        c.restore()
    else:
        W = b['footw'] * CM; h = (22 if fem else 25) * (1.45 if spec.get('boots') else 1.0); x0 = fx + dx  # P13: boots
        if _SH_OLD or os.environ.get('RM_SHOE_OLD') == '1':
            p = skia.Path(); p.moveTo(x0 - W / 2, fy + 4); p.cubicTo(x0 - W / 2 - 1, fy - h * .55, x0 - W * .3, fy - h, x0, fy - h)
            p.cubicTo(x0 + W * .3, fy - h, x0 + W / 2 + 1, fy - h * .55, x0 + W / 2, fy + 4); p.close()  # toe cap seen from the front
            shape(c, p, col, lw * .7); c.drawLine(x0 - W / 2 + 3, fy + 3, x0 + W / 2 - 3, fy + 3, ink(lw * .8, shade(col, .55))); return
        # 2. 12. (user: the feet from the front): seen from eye height the foot points at us, so the toe reaches LOWER than
        # the ankle - the shoe is the instep + toe box widening down from the ankle to a round toe, on a darker sole rim.
        # Women: a low 1960s pump - the stocking shows over the vamp. RM_SHOE_OLD=1 = the old dome.
        ya = fy - h * .4; yt = fy + h * .9; Wt = W * 1.22; Wa = W * 1.0
        p = skia.Path(); p.moveTo(x0 - Wa / 2, ya)
        p.cubicTo(x0 - Wa / 2 - 2, ya + h * .5, x0 - Wt / 2 - 2, yt - h * .55, x0 - Wt / 2 + 1, yt - h * .2)
        p.quadTo(x0 - Wt / 2 + 3, yt + 2, x0, yt + 2); p.quadTo(x0 + Wt / 2 - 3, yt + 2, x0 + Wt / 2 - 1, yt - h * .2)
        p.cubicTo(x0 + Wt / 2 + 2, yt - h * .55, x0 + Wa / 2 + 2, ya + h * .5, x0 + Wa / 2, ya); p.close()
        c.drawOval(skia.Rect(x0 - Wt * .62, yt - 4, x0 + Wt * .62, yt + 8), fp((20, 12, 20), 70, blur=4))  # contact shadow under the toe
        shape(c, p, col, lw * .7)
        sole = skia.Path(); sole.moveTo(x0 - Wt / 2 + 1, yt - h * .2); sole.quadTo(x0 - Wt / 2 + 3, yt + 2, x0, yt + 2); sole.quadTo(x0 + Wt / 2 - 3, yt + 2, x0 + Wt / 2 - 1, yt - h * .2)
        c.drawPath(sole, ink(lw * 1.1, shade(col, .5)))  # the sole rim round the toe
        if fem:  # pump: the stocking over the instep, a soft curved vamp edge
            v = skia.Path(); v.moveTo(x0 - Wa / 2 + 2, ya + 1); v.quadTo(x0, ya + h * .95, x0 + Wa / 2 - 2, ya + 1); v.close()
            c.drawPath(v, fp(spec.get('pants') or spec.get('skin', '#E8C8A8'))); c.drawPath(v, ink(lw * .5))
        else:  # laced shoe: a tongue and two lace marks
            c.drawLine(x0 - W * .16, ya + h * .45, x0 + W * .16, ya + h * .45, ink(lw * .45, shade(col, .55)))
            c.drawLine(x0 - W * .14, ya + h * .75, x0 + W * .14, ya + h * .75, ink(lw * .45, shade(col, .55)))
            if spec.get('boots'):  # P13: more lace rungs up the shaft, a scuffed toe
                for k_ in (.15, -.05): c.drawLine(x0 - W * .17, ya + h * k_, x0 + W * .17, ya + h * k_, ink(lw * .45, shade(col, .55)))
                c.drawOval(skia.Rect(x0 - W * .3, yt - h * .35, x0 + W * .1, yt - h * .1), fp(shade(col, 1.3), 60, blur=3))
        c.drawOval(skia.Rect(x0 - Wt * .28, yt - h * .62, x0 + Wt * .08, yt - h * .3), fp('#FFFFFF', 45))  # shine on the toe


def shoulder_x(spec):
    """Arm pivot x (arm units). Anatomy: the outside of the deltoid (= outer edge of the upper arm just below the shoulder
    point) is the widest point of the upper body; the arm hangs BESIDE the ribcage, not on top of the torso."""
    if _SH_OLD or not spec or spec.get('rig') != 'adult': return 62
    b = body_cm(spec); return b['bidelt'] * CM - arm_w(spec) / 2


def shoulder_y(spec):
    if _SH_OLD or not spec or spec.get('rig') != 'adult': return BODY_TOP + 50
    return BODY_TOP + (44 if spec.get('build', 'f' if spec.get('lashes') else 'm') == 'm' else 46)


_TORSO = [None]  # 29. 11.: the torso outline in device space, recorded when the torso is drawn (for the shoulder patch)


def _deltoid_erase(c, spec, sx, sy, lw):
    """29. 11.: shoulder joint (cut-out method, Toon Boom patch / Character Animator colour patch): the arm pivots INSIDE the
    torso; inside the torso near the pivot the arm is erased from its own layer, so the torso (its sloped shoulder line,
    shading, lapels) shows over the arm's round top and the arm appears from under the shoulder. Needs an open layer."""
    tp = _TORSO[0]
    if tp is None: return
    inv = skia.Matrix()
    if not c.getTotalMatrix().invert(inv): return
    loc = skia.Path(tp); loc.transform(inv)
    edge = skia.Path(); skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=lw * 1.1).getFillPath(loc, edge)
    grown = skia.Op(loc, edge, skia.PathOp.kUnion_PathOp) or loc
    r = arm_w(spec) / 2 + 9
    cap = skia.Path(); cap.addCircle(sx, sy - 4, r)
    zone = skia.Op(grown, cap, skia.PathOp.kIntersect_PathOp)
    if zone is None: return
    c.drawPath(zone, skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kDstOut, Color=skia.ColorBLACK))
    _SEAM[0] = (sx, sy - 4, r, loc)


_SEAM = [None]


def _sleeve_seam(c, pt, sleeve, lw, prof):
    """29. 11.: the arm comes out from under the shoulder along a set-in sleeve seam (the edge of the erased circle):
    a thin line from the arm's inner edge up over the shoulder to the torso outline. Front: inner side only;
    profile: both sides (the seam runs round the shoulder)."""
    if _SEAM[0] is None: return
    cx, cy, r, loc = _SEAM[0]; _SEAM[0] = None
    a_ = pt(0); b_ = pt(.2); a0 = math.degrees(math.atan2(b_[1] - a_[1], b_[0] - a_[0]))
    o = 1 if cx >= 0 else -1; want = o if prof else -o  # profile: the front of the shoulder; front view: the inner side
    if prof: sg = 1 if (270 - a0) % 360 <= (a0 - 270) % 360 else -1  # profile: the way that reaches the top of the shoulder first
    else: t_ = math.radians(a0 + 60); sg = 1 if (math.cos(t_) * want) > 0 else -1
    sweep = 150 if prof else 62  # front: a short seam that stops before the collar / lapels
    c.save(); c.clipPath(loc, doAntiAlias=True)
    q = skia.Path(); started = False; n = 0
    for i in range(0, 200):
        th = a0 + sg * (42 + i * 1.0)
        if i > sweep: break
        x = cx + r * math.cos(math.radians(th)); y = cy + r * math.sin(math.radians(th))
        inside = loc.contains(x, y)
        if not started:
            if inside: q.moveTo(x, y); started = True
            continue
        q.lineTo(x, y); n += 1
        if not inside: break
    if started and n > 3: c.drawPath(q, ink(lw * (.5 if prof else .6), shade(sleeve, .55)))
    c.restore()


def _circ_path(x, y, r):
    q = skia.Path(); q.addCircle(x, y, r); return q


def _arm_v3(c, spec, outfit, m, ex, ey, hx_, hy_, show, lw, key, hs='relaxed'):
    """Arm with light (char_light): tapered limb, sleeve crease at the elbow, cel shadow + rim, mitten hand."""
    sx, sy = -shoulder_x(spec) * m, shoulder_y(spec); qx, qy = 1.35 * ex - .175 * (sx + hx_), 1.35 * ey - .175 * (sy + hy_)
    def pt(t): return ((1 - t) ** 2 * sx + 2 * t * (1 - t) * qx + t * t * hx_, (1 - t) ** 2 * sy + 2 * t * (1 - t) * qy + t * t * hy_)
    sl = SLEEVE.get(outfit, 1.0); sleeve = spec.get('sleeve', spec['suit']); skin = spec['skin']; d = key['dir']
    def lit(path, base, dark):
        c.drawPath(path, fp(base)); c.save(); c.clipPath(path, doAntiAlias=True)
        _cel(c, path, dark, d * 7, 0, 200)
        if key['rim_a'] > 0: _cel(c, path, key['rim'], -d * 4, 0, 255 * key['rim_a'] * .7, skia.BlendMode.kScreen)
        c.restore(); c.drawPath(path, ink(lw))
    _lay_ = not _SH_OLD and spec.get('rig') == 'adult' and _TORSO[0] is not None
    if _lay_: c.saveLayer(None, None)
    if sl < 1:
        kw_ = arm_w(spec) / 30.0
        lit(_tube(pt, .05, .9, 27 * kw_, 21 * kw_), skin, spec['skin_d'])
        lit(_tube(pt, 0, sl, 36 * kw_, 33 * kw_), sleeve, spec['suit_d'])
    else:
        if outfit == 'suit':  # shirt cuff peeking out of the jacket sleeve
            lit(_tube(pt, .78, .9, 24, 24, 4), spec.get('shirt', '#F4EFE2'), shade(spec.get('shirt', '#F4EFE2'), .8))
        aw_ = arm_w(spec); lit(_tube(pt, 0, .86 if outfit == 'suit' else .9, aw_, aw_ * .8 if aw_ != 30 else 25), sleeve, shade(sleeve, .74) if 'sleeve' in spec else spec['suit_d'])
        if hs != 'mitten':  # body v4: two small creases at the inner elbow
            for t_, k_ in ((.46, 1.0), (.53, .7)):
                a_, b_ = pt(t_ - .02), pt(t_ + .02); an = math.atan2(b_[1] - a_[1], b_[0] - a_[0]); nx, ny = -math.sin(an), math.cos(an); px_, py_ = pt(t_)
                cr = skia.Path(); cr.moveTo(px_ + nx * 12 * k_, py_ + ny * 12 * k_); cr.quadTo(px_ + nx * 3 + math.cos(an) * 5, py_ + ny * 3 + math.sin(an) * 5, px_ - nx * 2, py_ - ny * 2)
                c.drawPath(cr, ink(lw * .34, shade(sleeve, .66)))
        if outfit != 'suit':  # knitted cuff: one band line
            a_, b_ = pt(.8), pt(.84); ang = math.atan2(b_[1] - a_[1], b_[0] - a_[0]); nx, ny = -math.sin(ang), math.cos(ang)
            c.drawLine(a_[0] - nx * 11, a_[1] - ny * 11, a_[0] + nx * 11, a_[1] + ny * 11, ink(lw * .5, shade(sleeve, .6)))
    if _lay_: _deltoid_erase(c, spec, sx, sy, lw); c.restore(); _sleeve_seam(c, pt, sleeve, lw, bool(_CAPMODE[0]))
    if show:
        tx, ty = pt(.9)
        if hs != 'mitten':  # body v4: the hand grows out of the wrist along the forearm (no gap at raised arms)
            ux, uy = pt(.84); ang = math.atan2(ty - uy, tx - ux); hx_, hy_ = tx + math.cos(ang) * 13, ty + math.sin(ang) * 13
        else: ang = math.atan2(hy_ - ty, hx_ - tx)
        _hand(c, hx_, hy_, ang, m, skin, lw, key, hs)
        return (hx_, hy_, ang, m, skin, lw, hs)


def _arm_v2(c, spec, outfit, m, ex, ey, hx_, hy_, show, lw, light, key=None, hs='relaxed'):
    """Rig v2 arm: a filled limb with a sleeve (short or long by outfit), cuff and a hand with a thumb."""
    if key: return _arm_v3(c, spec, outfit, m, ex, ey, hx_, hy_, show, lw, key, hs if spec.get('hands', 'v4') != 'mitten' else 'mitten')
    sx, sy = -shoulder_x(spec) * m, shoulder_y(spec); qx, qy = 1.35 * ex - .175 * (sx + hx_), 1.35 * ey - .175 * (sy + hy_)
    def pt(t): return ((1 - t) ** 2 * sx + 2 * t * (1 - t) * qx + t * t * hx_, (1 - t) ** 2 * sy + 2 * t * (1 - t) * qy + t * t * hy_)
    def seg(a, b, n=10):
        p = skia.Path(); p.moveTo(*pt(a))
        for i in range(1, n + 1): p.lineTo(*pt(a + (b - a) * i / n))
        return p
    W_ = 26; sl = SLEEVE.get(outfit, 1.0); sleeve = spec['suit']; skin = spec['skin']
    full = seg(0, .96); c.drawPath(full, ink(W_ + 2 * lw, INK)); c.drawPath(full, ink(W_, skin if sl < 1 else sleeve))
    if sl < 1:
        sp_ = seg(0, sl, 6); c.drawPath(sp_, ink(W_ + 8, INK)); c.drawPath(sp_, ink(W_ + 8 - 2 * lw, sleeve))
    else:
        a, b = pt(.80), pt(.86); cf = seg(.80, .9, 3); c.drawPath(cf, ink(W_ + 4, INK)); c.drawPath(cf, ink(W_ + 4 - 2 * lw, spec.get('shirt', '#F4EFE2') if outfit == 'suit' else shade(sleeve, .88)))
    if show:
        tx, ty = pt(.9); ang = math.atan2(hy_ - ty, hx_ - tx); ca, sa = math.cos(ang), math.sin(ang)
        thx, thy = hx_ - sa * 13 * m + ca * 4, hy_ + ca * 13 * m + sa * 4
        circ(c, thx, thy, 7, skin, lw * .7); circ(c, hx_ + ca * 6, hy_ + sa * 6, 17, skin, lw * .8)


def _hair_back_lit(c, bh, hc, R, cy, bot, light, key, lw, sway):
    """Long back hair with depth: dark underlayer behind the neck, cel shadow side, rim, flowing wavy strands."""
    c.save(); c.clipPath(bh, doAntiAlias=True)
    c.drawOval(skia.Rect(-R * .78, cy + 10, R * .78, bot + 40), fp(shade(hc, .62), 255, blur=14))
    _cel(c, bh, shade(hc, .78), light * 26, -4, 235)
    if key['rim_a'] > 0: _cel(c, bh, key['rim'], -light * 8, 0, 255 * key['rim_a'], skia.BlendMode.kScreen)
    c.restore()
    for sx in (-1, 1):
        for k, (x0, w0) in enumerate(((R + 4, 22), (R - 22, 16), (R + 24, 18))):
            st = skia.Path(); y0 = cy + 40 + k * 22; w_ = w0 + 3 * math.sin(sway + k)
            st.moveTo(sx * x0, y0); st.cubicTo(sx * (x0 - w_), y0 + 45, sx * (x0 + w_), y0 + 90, sx * (x0 - 4), bot - 30 - k * 12)
            c.drawPath(st, ink(lw * (.5 - .08 * k), shade(hc, .66)))
    c.drawPath(bh, ink(lw))


# look v5.1 (26. 11. 2026, "not a helmet"): the video mane drapes over the temples, has a rounder crown with a dip at the
# part, a thin soft part line and a few flyaway strands (the thumbnail keeps thumbface.CUR_IN / CUR_OUT / BACK_R)
# look v5.2 (27. 11. 2026, "more natural hair"): both edges of a curtain wave IN PHASE (a lock that bends, not a zigzag column),
# the curtain tapers a little and ends in two uneven tips; softer honey-golden colour, fewer and shorter glossy streaks
MIA5_IN = [(0, -206), (60, -194), (124, -150), (164, -72), (178, 40), (204, 150), (190, 260), (228, 370), (216, 470)]
MIA5_OUT = [(0, -284), (118, -308), (246, -240), (312, -92), (302, 70), (330, 170), (306, 270), (340, 370), (316, 470)]
MIA5_BACK = [(0, -284), (70, -302), (184, -284), (284, -200), (320, -74), (312, 40), (338, 150), (322, 262), (352, 364), (338, 466), (366, 566)]


def _v5pts(pts, R, cy, sx=1, fs=0.0, fk=None, long_=.6):
    """Thumbnail-art coordinates (head radius 205, head centre 0, 0) -> rig units; optional face-turn shift fs (fades with fk).
    long_: how much of the length below the chin is kept (.6 front curtains: mid-chest; .8 back mane: near the waist)."""
    k = R / 205.0; out = []
    for i, (x, y) in enumerate(pts):
        sh = fs * (fk[i] if fk else 0.0)
        if y > 190: y = 190 + (y - 190) * long_  # the rig's torso is shorter than the reference art
        out.append((sx * x * k + sh, cy + y * k))
    return out


def _hair5_back(c, R, cy, hc, light, key, lw, sway, back_view=False):
    """Mia look v5 (26. 11. 2026, from the user's Flow references): big wavy golden mane behind the body."""
    from .thumbface import smooth
    BACK_R = MIA5_BACK
    tips = [(346, 606), (300, 562), (262, 604), (222, 556), (180, 590)]
    r = BACK_R + tips; r = [(x * (1 + .012 * math.sin(sway * 2 + i)), y) for i, (x, y) in enumerate(r)]
    L5 = .8  # look v5 check (26. 11. 2026): the reference mane reaches the waist
    bh = skia.Path(); smooth(bh, _v5pts(r, R, cy, long_=L5)); bh.lineTo(*_v5pts([(-180, 590)], R, cy, long_=L5)[0])
    smooth(bh, _v5pts([(-x, y) for (x, y) in reversed(r)], R, cy, long_=L5), move=False); bh.close()
    top, bot = cy - R * 1.5, cy + R * 2.6
    c.drawPath(bh, skia.Paint(AntiAlias=True, Shader=linear(0, top, 0, bot, [hx(shade(hc, 1.12)), hx(shade(hc, .92)), hx(shade(hc, .8))], [0, .4, 1])))
    c.save(); c.clipPath(bh, doAntiAlias=True)
    if not back_view: c.drawOval(skia.Rect(-R * .7, cy + R * .4, R * .7, bot + 40), fp(shade(hc, .62), 255, blur=14))  # shadow behind the neck
    if key:
        _cel(c, bh, shade(hc, .8), light * 22, -4, 235)
        if key['rim_a'] > 0: _cel(c, bh, key['rim'], -light * 7, 0, 255 * key['rim_a'], skia.BlendMode.kScreen)
    for sx in (-1, 1):
        for t in (.06, .16, .27):
            c.drawPath(smooth(skia.Path(), _v5pts([(x * (1 - t), y) for (x, y) in BACK_R[4:]], R, cy, sx, long_=L5)), ink(lw * .42, shade(hc, .66)))
        dome = skia.Path(); d_ = _v5pts([(40, -276), (140, -262), (226, -206), (258, -120)], R, cy, sx); dome.moveTo(*d_[0]); dome.cubicTo(*d_[1], *d_[2], *d_[3])
        c.drawPath(dome, ink(lw * 1.9, shade(hc, 1.26), 100)); c.drawPath(dome, ink(lw * .35, '#FFF3D6', 110))
    c.restore(); c.drawPath(bh, ink(lw))
    for (pts_, w_) in (([(300, -30), (330, -6), (334, 24)], .4), ([(-306, 120), (-338, 150), (-340, 184)], .4)):  # flyaway strands
        fl = skia.Path(); q_ = _v5pts(pts_, R, cy); fl.moveTo(*q_[0]); fl.quadTo(*q_[1], *q_[2]); c.drawPath(fl, ink(lw * w_, shade(hc, .62)))


def _hair5_front(c, head, R, hc, skin_d, fs, light, key, lw):
    """Mia look v5: two curtains framing the face from a middle part down over the shoulders, glossy streaks, strand lines."""
    from .thumbface import smooth, lerp_pts
    CUR_IN, CUR_OUT = MIA5_IN, MIA5_OUT
    fk = [1.0, .9, .7, .5, .35, .25, .15, .1, .05]; outl = []
    k_ = R / 205.0; x0, x1 = sorted((fs * .45, fs * 1.05))  # part bridge: fills the slit between the curtains of a turned head
    br = skia.Path(); br.moveTo(x0 - lw, -279 * k_); br.lineTo(x1 + lw, -279 * k_); br.lineTo(x1 + lw, -216 * k_); br.lineTo(fs, -207 * k_)
    br.lineTo(x0 - lw, -216 * k_); br.close()
    c.drawPath(br, skia.Paint(AntiAlias=True, Shader=linear(0, -R * 1.5, 0, R * 2.6, [hx(shade(hc, 1.02)), hx(shade(hc, .88)), hx(shade(hc, .76))], [0, .45, 1])))
    for sx in (-1, 1):
        far = fs * sx > 0  # the curtain on the side the face turns to rides out with the cheek bulge, so it never covers the far eye
        cin = [(x * (1.07 if y > -140 else 1.0), y) for (x, y) in CUR_IN]
        p = skia.Path(); smooth(p, _v5pts(cin, R, 0, sx, fs * (1.05 if far else .45), fk))
        e = _v5pts([(226, 520), (244, 572), (262, 548), (284, 532), (304, 590), (326, 520)], R, 0, sx)  # two uneven tips
        p.quadTo(*e[0], *e[1]); p.quadTo(*e[2], *e[3]); p.quadTo(*e[4], *_v5pts([(316, 470)], R, 0, sx, fs * (.75 if far else .4), fk[-1:])[0])
        smooth(p, list(reversed(_v5pts(CUR_OUT, R, 0, sx, fs * (.75 if far else .4), fk))), move=False); p.close()
        c.save(); c.clipPath(head, doAntiAlias=True)
        cs_ = skia.Path(p); cs_.offset(-light * 3, 10); c.drawPath(cs_, fp(skin_d, 200, blur=3)); c.restore()
        c.drawPath(p, skia.Paint(AntiAlias=True, Shader=linear(0, -R * 1.5, 0, R * 2.6, [hx(shade(hc, 1.18)), hx(hc), hx(shade(hc, .86))], [0, .45, 1])))
        c.save(); c.clipPath(p, doAntiAlias=True)
        if key:
            _cel(c, p, shade(hc, .78), (light if sx == light else -light) * 0 + light * 12, 8, 220)
            if key['rim_a'] > 0: _cel(c, p, key['rim'], -light * 5, 2, 255 * key['rim_a'], skia.BlendMode.kScreen)
        lit = (sx == light) or not key
        for t, i0, i1, a_ in ((.52, 1, 4, 1.0), (.4, 5, 7, .6)):  # look v5.2: a soft sheen, not plastic stripes
            st = smooth(skia.Path(), _v5pts(lerp_pts(CUR_IN, CUR_OUT, t)[i0:i1], R, 0, sx, fs * .7, fk[i0:i1]))
            c.drawPath(st, ink(lw * (2.2 if lit else 1.5), shade(hc, 1.28), int((120 if lit else 70) * a_)))
            c.drawPath(st, ink(lw * .35, '#FFF3D6', int((140 if lit else 70) * a_)))
        for t, j0, j1 in ((.2, 3, 9), (.46, 2, 7), (.7, 4, 9), (.86, 3, 6)):  # strands of different lengths, following the wave
            pts = lerp_pts(CUR_IN, CUR_OUT, t)[j0:j1]
            c.drawPath(smooth(skia.Path(), _v5pts(pts, R, 0, sx, fs * .5, fk[j0:j1])), ink(lw * .34, shade(hc, .7), 200))
        c.restore(); outl.append(p)
    # look v5.1 fix (26. 11. 2026): the curtains' two outlines doubled into a dark seam at the part in closeups (and a slit when the
    # head turns): bridge the part with hair fill and ink ONE outline around both curtains + bridge
    u = skia.Op(outl[0], outl[1], skia.PathOp.kUnion_PathOp) or outl[0]
    u = skia.Op(u, br, skia.PathOp.kUnion_PathOp) or u
    c.drawPath(u, ink(lw))
    pt = skia.Path(); a_ = _v5pts([(0, -278), (7, -240), (0, -208)], R, 0, 1, fs, [1, 1, 1]); pt.moveTo(*a_[0]); pt.quadTo(*a_[1], *a_[2])
    c.drawPath(pt, ink(lw * .45, shade(hc, .5)))  # soft part line in dark hair colour, not ink


def _bun5_back(c, R, hc, light, key, lw, sway):
    """Mia look v5 up-do (26. 11. 2026): one big round, glossy bun on the crown, behind the head, with wrapped strands."""
    bx, by, rx, ry = 2 * math.sin(sway), -R - 34, 56, 50
    b = skia.Path(); b.addOval(skia.Rect(bx - rx, by - ry, bx + rx, by + ry))
    c.drawPath(b, skia.Paint(AntiAlias=True, Shader=radial(bx - light * 18, by - 22, rx * 1.5, [hx(shade(hc, 1.2)), hx(hc), hx(shade(hc, .78))], [0, .55, 1])))
    c.save(); c.clipPath(b, doAntiAlias=True)
    if key:
        _cel(c, b, shade(hc, .8), light * 14, 4, 220)
        if key['rim_a'] > 0: _cel(c, b, key['rim'], -light * 6, 0, 255 * key['rim_a'], skia.BlendMode.kScreen)
    for k, (s0, sw_, f) in enumerate(((160, 230, .82), (190, 200, .55), (120, 150, .3))):  # the wrap: strands spiralling round the bun
        a_ = skia.Path(); a_.addArc(skia.Rect(bx - rx * f - 8 * (k == 2), by - ry * f + 4, bx + rx * f, by + ry * f + 4), s0, sw_); c.drawPath(a_, ink(lw * .45, shade(hc, .6)))
    g = skia.Path(); g.addArc(skia.Rect(bx - rx * .72, by - ry * .72, bx + rx * .72, by + ry * .72), 205 if light < 0 else 290, 46)
    c.drawPath(g, ink(lw * 1.8, shade(hc, 1.4), 170)); c.drawPath(g, ink(lw * .5, '#FFF0C0', 170))
    c.restore(); c.drawPath(b, ink(lw))
    for sx in (-1, 1):  # a loose end tucked out of the bun
        w = skia.Path(); w.moveTo(sx * 40, by + ry * .55); w.quadTo(sx * 66, by + ry * .9 + 6, sx * 62 + 2 * math.sin(sway + sx), by + ry + 18)
        c.drawPath(w, ink(lw * .45, shade(hc, .6)))


def _pony_path(pts_fn, w0, w1):
    return _tube(pts_fn, 0, 1, w0, w1, 22)


def _pony_draw(c, tail, hc, light, key, lw, strands):
    """Fill, cel shade, sheen and strand lines of a ponytail tube."""
    b = tail.getBounds()
    c.drawPath(tail, skia.Paint(AntiAlias=True, Shader=linear(b.left(), b.top(), b.right(), b.bottom(), [hx(shade(hc, 1.14)), hx(hc), hx(shade(hc, .8))], [0, .5, 1])))
    c.save(); c.clipPath(tail, doAntiAlias=True)
    if key:
        _cel(c, tail, shade(hc, .78), light * 12, 4, 220)
        if key['rim_a'] > 0: _cel(c, tail, key['rim'], -light * 5, 0, 255 * key['rim_a'], skia.BlendMode.kScreen)
    for k, st in enumerate(strands): c.drawPath(st, ink(lw * (.9 if k == 0 else .38), shade(hc, 1.3) if k == 0 else shade(hc, .64), 150 if k == 0 else 220))
    c.restore(); c.drawPath(tail, ink(lw))


def _bezier(ctrl):
    def P(t):
        u = 1 - t; return (u ** 3 * ctrl[0][0] + 3 * u * u * t * ctrl[1][0] + 3 * u * t * t * ctrl[2][0] + t ** 3 * ctrl[3][0],
                           u ** 3 * ctrl[0][1] + 3 * u * u * t * ctrl[1][1] + 3 * u * t * t * ctrl[2][1] + t ** 3 * ctrl[3][1])
    return P


def _strand_along(ctrl, off):
    P = _bezier([(x + off, y) for (x, y) in ctrl]); st = skia.Path(); st.moveTo(*P(.08))
    for i in range(1, 13): st.lineTo(*P(.08 + .84 * i / 12))
    return st


def _pony5_back(c, R, hc, light, key, lw, sway, face=0.0):
    """Mia high ponytail (27. 11. 2026), front view: a gathered tuft peeking over the crown and a thick wavy tail swinging out behind
    the head on the side away from the face turn, down past the shoulder. Drawn behind the head."""
    sx = -1 if face >= 0 else 1; sw = 16 * math.sin(sway * 1.2)
    ctrl = [(sx * 30, -R - 20), (sx * (R * 1.25), -R * 1.25), (sx * (R * 1.75) + sw * .4, -R * .05), (sx * (R * 1.3) + sw, R * 1.85)]
    tail = _pony_path(_bezier(ctrl), 84, 12)
    _pony_draw(c, tail, hc, light, key, lw, [_strand_along(ctrl, -sx * 6), _strand_along(ctrl, sx * 14), _strand_along(ctrl, -sx * 20), _strand_along(ctrl, sx * 26)])
    lock = skia.Path(); lock.moveTo(sx * (R * 1.62) + sw * .5, R * .7); lock.quadTo(sx * (R * 1.86) + sw * .8, R * 1.2, sx * (R * 1.56) + sw, R * 1.7)
    c.drawPath(lock, ink(lw * .5, shade(hc, .66)))
    tuft = skia.Path(); tuft.addOval(skia.Rect(-58 + sx * 14, -R - 40, 58 + sx * 14, -R + 30))
    c.drawPath(tuft, skia.Paint(AntiAlias=True, Shader=radial(sx * 14 - light * 14, -R - 30, 80, [hx(shade(hc, 1.2)), hx(hc), hx(shade(hc, .8))], [0, .55, 1])))
    for k in (-1, 1): c.drawArc(skia.Rect(-40 + sx * 14, -R - 30, 40 + sx * 14, -R + 20), 200 + k * 30, 50, False, ink(lw * .4, shade(hc, .64)))
    c.drawPath(tuft, ink(lw))


def _bun5_front(c, head, R, hc, skin_d, fs, light, key, lw, sway):
    """Mia look v5.1 up-do: hair swept back loosely from a middle part (uneven hairline with baby hairs), two soft wavy tendrils."""
    from .thumbface import smooth
    hl = [(100, 24), (96, -14), (84, -44), (60, -64), (30, -74), (0, -70), (-30, -76), (-62, -64), (-84, -46), (-96, -14), (-100, 24)]
    k_ = R / 100.0; outer = [(-102, 24), (-110, -20), (-110, -62), (-88, -98), (-48, -116), (0, -112), (48, -118), (90, -96), (112, -60), (110, -20), (102, 24)]
    cap = skia.Path(); smooth(cap, [(x * k_ + 2 * math.sin(sway + i) * (i % 2), y * k_) for i, (x, y) in enumerate(outer)])  # a soft puffy outline, not a shell
    smooth(cap, [(x + fs * .6, y) for (x, y) in hl], move=False); cap.close()
    if key:
        c.save(); c.clipPath(head, doAntiAlias=True); cs_ = skia.Path(cap); cs_.offset(-light * 3, 7); c.drawPath(cs_, fp(skin_d, 180, blur=3)); c.restore()
    c.drawPath(cap, skia.Paint(AntiAlias=True, Shader=linear(0, -R, 0, R * .2, [hx(shade(hc, 1.1)), hx(hc), hx(shade(hc, .86))], [0, .55, 1])))
    c.save(); c.clipPath(cap, doAntiAlias=True)
    if key:
        _cel(c, cap, shade(hc, .78), light * 12, 6, 220)
        if key['rim_a'] > 0: _cel(c, cap, key['rim'], -light * 5, 2, 255 * key['rim_a'], skia.BlendMode.kScreen)
    for sx in (-1, 1):
        for k in range(3):  # combed-back strand lines from the hairline towards the bun, slightly wavy
            st = skia.Path(); x0 = fs * .6 + sx * (16 + 26 * k); st.moveTo(x0, -72 + k * 4); st.cubicTo(x0 + sx * 8, -90, sx * (34 + 14 * k), -R + 2, sx * (22 + 8 * k), -R - 6)
            c.drawPath(st, ink(lw * .4, shade(hc, .64)))
        lit = sx == light or not key
        g = skia.Path(); g.addArc(skia.Rect(-R * .84 + fs * .3, -R * .9, R * .84 + fs * .3, R * .76), 212 if sx < 0 else 292, 32)
        c.drawPath(g, ink(lw * (1.5 if lit else 1.0), shade(hc, 1.4), 160 if lit else 90)); c.drawPath(g, ink(lw * .4, '#FFF0C0', 160 if lit else 80))
    c.restore(); c.drawPath(cap, ink(lw))
    pt = skia.Path(); pt.moveTo(fs * .6, -R - 6); pt.quadTo(fs * .6 + 3, -86, fs * .6, -70); c.drawPath(pt, ink(lw * .45, shade(hc, .5)))
    for sx in (-1, 1):  # baby hairs at the temples
        bh_ = skia.Path(); bh_.moveTo(sx * 78 + fs * .6, -50); bh_.quadTo(sx * 70 + fs * .6, -36, sx * 76 + fs * .6, -26); c.drawPath(bh_, ink(lw * .3, shade(hc, .62)))
    for sx in (-1, 1):  # tendrils: thin wavy tapered strands from the temple to below the jaw
        far = fs * sx > 0; x0 = sx * 82 + fs * (.9 if far else .5); y0 = -48; sw = 3 * math.sin(sway * 1.3 + sx)
        ctrl = [(x0, y0), (x0 + sx * 30 + sw, y0 + 44), (x0 - sx * 6 + sw, y0 + 90), (x0 + sx * 14 + sw * 1.4, y0 + 132)]
        def P(t):
            u = 1 - t; return (u ** 3 * ctrl[0][0] + 3 * u * u * t * ctrl[1][0] + 3 * u * t * t * ctrl[2][0] + t ** 3 * ctrl[3][0],
                               u ** 3 * ctrl[0][1] + 3 * u * u * t * ctrl[1][1] + 3 * u * t * t * ctrl[2][1] + t ** 3 * ctrl[3][1])
        td = _tube(P, 0, 1, 10, 2.5, 18)
        c.drawPath(td, fp(shade(hc, 1.04))); c.save(); c.clipPath(td, doAntiAlias=True)
        if key: _cel(c, td, shade(hc, .74), light * 4, 0, 220)
        c.restore(); c.drawPath(td, ink(lw * .55))


# Leo look v5 (26. 11. 2026, from the user's Flow references): tall tousled brown hair of pointed locks,
# a fringe swooping from the crown to the right temple, short sideburn locks over the ears. Rig units (R = 100, head centre 0, 0).
LEO5_SIL = [(-92, 18), (-104, -18), (-122, -40), (-110, -66), (-128, -96), (-102, -116), (-96, -152), (-66, -140),
            (-50, -170), (-14, -152), (30, -178), (52, -152), (94, -150), (98, -118), (126, -92), (110, -66), (122, -34),
            (106, -18), (102, 6)]  # alternating tip / valley, clockwise from the left sideburn tip (look v5.1: softer, closer to the head at the sides)
LEO5_WIN = [(-60, 170), (-92, 60), (-92, 0), (-88, -40), (-76, -70), (-58, -86), (-44, -74), (-30, -90), (-6, -96), (16, -88),
            (30, -82), (42, -70), (64, -46), (80, -18), (86, 0), (100, 4), (108, 50), (60, 170)]  # face left free: forehead line with
            # one lock dipping onto the forehead (-44, -74) + the swoop tip (86, 0)


def _leo5_paths(R, fs, sway):
    k = R / 100.0; pts = []
    for i, (x, y) in enumerate(LEO5_SIL):
        a = .02 * math.sin(sway * 2 + i) if i % 2 == 0 else 0.0  # the tips sway a little
        x_, y_ = x * math.cos(a) - (y + 40) * math.sin(a), x * math.sin(a) + (y + 40) * math.cos(a) - 40
        pts.append((x_ * k + fs * .4, y_ * k))
    sil = skia.Path(); sil.moveTo(*pts[0])
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]; mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        nx, ny = mx, my + 40 * k; d = math.hypot(nx, ny) or 1; nx, ny = nx / d, ny / d; L = math.hypot(x1 - x0, y1 - y0); dx, dy = x1 - x0, y1 - y0
        if i % 2:  # valley -> tip: the full rounded back of a lock
            sil.cubicTo(x0 + dx * .2 + nx * .3 * L, y0 + dy * .2 + ny * .3 * L, x0 + dx * .75 + nx * .26 * L, y0 + dy * .75 + ny * .26 * L, x1, y1)
        else:  # tip -> valley: a soft S back into the mass
            sil.cubicTo(x0 + dx * .3 - nx * .06 * L, y0 + dy * .3 - ny * .06 * L, x0 + dx * .7 + nx * .02 * L, y0 + dy * .7 + ny * .02 * L, x1, y1)
    sil.lineTo(90 * k + fs * .4, 30 * k); sil.lineTo(-86 * k + fs * .4, 30 * k); sil.close()
    rs = skia.Path()  # round the lock tips: soft points, not spikes
    if skia.CornerPathEffect.Make(7 * k).filterPath(rs, sil, skia.StrokeRec(skia.StrokeRec.kFill_InitStyle), sil.getBounds()): sil = rs
    from .thumbface import smooth
    win = skia.Path(); smooth(win, [(x * k + fs * (1.0 if y > -120 else .6), y * k) for (x, y) in LEO5_WIN]); win.close()
    return sil, win


def _leo5_hair(c, head, R, hc, skin_d, fs, light, key, lw, sway):
    sil, win = _leo5_paths(R, fs, sway); hair = skia.Op(sil, win, skia.PathOp.kDifference_PathOp) or sil
    if key:  # soft cast shadow of the fringe on the forehead
        c.save(); c.clipPath(head, doAntiAlias=True); cs_ = skia.Path(hair); cs_.offset(-light * 3, 9); c.drawPath(cs_, fp(skin_d, 210, blur=3)); c.restore()
    top, bot = -R * 2.1, R * .3
    c.drawPath(hair, skia.Paint(AntiAlias=True, Shader=linear(0, top, 0, bot, [hx(shade(hc, 1.16)), hx(hc), hx(shade(hc, .86))], [0, .5, 1])))
    c.save(); c.clipPath(hair, doAntiAlias=True)
    if key:
        _cel(c, hair, shade(hc, .74), light * 18, 6, 230)
        if key['rim_a'] > 0: _cel(c, hair, key['rim'], -light * 6, 2, 255 * key['rim_a'], skia.BlendMode.kScreen)
    k = R / 100.0; f = fs
    def crv(pts, w, colr, a=255):
        p = skia.Path(); p.moveTo(pts[0][0] * k + f * pts[0][2], pts[0][1] * k)
        p.cubicTo(*(v for (x, y, ff) in pts[1:] for v in (x * k + f * ff, y * k))); c.drawPath(p, ink(w, colr, a)); return p
    dk = shade(hc, .6)
    for i in range(1, len(LEO5_SIL) - 1, 2):  # lock partings: from every valley a short curve into the mass, so the outline reads as locks
        vx, vy = LEO5_SIL[i]; ex_, ey_ = vx * .62 + 8, (vy + 40) * .62 - 40 + 6
        if ey_ > -60: continue
        mx_, my_ = (vx + ex_) / 2 + (vy + 40) * .12, (vy + ey_) / 2 - vx * .12
        lp = skia.Path(); lp.moveTo(vx * k + f * .4, vy * k); lp.quadTo(mx_ * k + f * .45, my_ * k, ex_ * k + f * .5, ey_ * k); c.drawPath(lp, ink(lw * .5, dk))
    for st in (((-6, -160, .5), (30, -140, .7), (66, -90, .9), (84, -10, 1)), ((-26, -140, .5), (6, -128, .6), (36, -104, .8), (52, -76, 1)),
               ((-58, -138, .5), (-82, -112, .6), (-94, -70, .8), (-96, 10, 1)), ((40, -190, .4), (70, -170, .5), (100, -130, .5), (112, -60, .6)),
               ((-30, -186, .4), (-60, -170, .5), (-100, -130, .5), (-118, -70, .6))):
        crv(st, lw * .45, dk)
    on = light < 0  # gloss on the lit side: short soft light streaks like the reference art
    for st, lit in ((((-86, -120, .5), (-80, -134, .5), (-70, -142, .5), (-58, -146, .5)), on), ((((-2, -136, .6), (10, -138, .6), (22, -134, .7), (32, -126, .7))), True),
                    ((((74, -136, .5), (86, -132, .5), (96, -124, .5), (102, -114, .5))), not on)):
        crv(st, lw * (1.3 if lit else .9), shade(hc, 1.4), 140 if lit else 70)
        if lit: c.drawCircle(st[1][0] * k + f * st[1][2], st[1][1] * k - 1, lw * .35, fp('#FFF3E0', 210))
    c.restore(); c.drawPath(hair, ink(lw))


def _lock_lit(c, head, lock, hc, skin_d, sx, fs, R, light, key, lw, messy=False):
    """Front hair lock with a soft cast shadow on the face, cel shadow, a glossy highlight band and strand lines."""
    c.save(); c.clipPath(head, doAntiAlias=True)
    cs_ = skia.Path(lock); cs_.offset(-light * 3, 10); c.drawPath(cs_, fp(skin_d, 200, blur=3)); c.restore()
    c.drawPath(lock, fp(hc)); c.save(); c.clipPath(lock, doAntiAlias=True)
    lit_side = (sx == 0) or (sx == light)  # the lock on the key-light side gets the bigger shine
    _cel(c, lock, shade(hc, .76), light * (18 if messy else 14), 8, 230)
    if key['rim_a'] > 0: _cel(c, lock, key['rim'], -light * 6, 2, 255 * key['rim_a'], skia.BlendMode.kScreen)
    hl = shade(hc, 1.5); rr = R * (.86 if messy else .8); cx_ = fs * .5
    segs = [(222, 30), (258, 22), (288, 30)] if messy else ([(204, 30), (238, 9)] if sx < 0 else [(306, 30), (293, 9)])
    for k, (a0, sw_) in enumerate(segs):  # a glossy ring following the skull, broken into dashes (webcomic shine)
        on = lit_side if not messy else ((a0 < 270) == (light < 0))
        arc = skia.Path(); arc.addArc(skia.Rect(cx_ - rr, -4 - rr, cx_ + rr, -4 + rr), a0, sw_ if on else sw_ * .7)
        c.drawPath(arc, ink(lw * (2.3 if on else 1.6), hl, 190 if on else 120))
    if not messy:
        for k in range(2):
            st = skia.Path(); x0 = fs + sx * (14 + 22 * k)
            st.moveTo(x0, -R + 12); st.cubicTo(x0 + sx * 30, -60, sx * (R - 34 + 8 * k), -30, sx * (R - 16 + 6 * k), 30 - 10 * k)
            c.drawPath(st, ink(lw * .42, shade(hc, .66)))
    c.restore(); c.drawPath(lock, ink(lw))


def torso_front(build, spec=None):
    """29. 11. v2 (anatomy): the trapezius slopes ~20-25 deg from the neck to the bony shoulder point (acromion), the torso
    then turns down into the ribcage, which is NARROWER than the shoulders - the arms hang beside it and their deltoid caps
    make the outer shoulder line. Waist and hem follow the somatotype (spec "somatotype")."""
    sp = dict(spec or {}); sp.setdefault('build', build); sp['rig'] = 'adult'; b = body_cm(sp)
    T, B = BODY_TOP, BODY_BOT; k = CM / TX2
    n = b['neck'] * k * .92; A = b['acrom'] * k; R = b['chest'] * k; Wd = b['waist'] * k; H = b['hip'] * k
    Ay = shoulder_y(sp) - arm_w(sp) / 2 - 1  # the shoulder point sits at the top of the deltoid cap
    body = skia.Path(); body.moveTo(-n, T); body.lineTo(n, T)
    def side(sg):
        pts = [((n + (A - n) * .4), T + 3), ((n + (A - n) * .8), Ay - 7), (A, Ay),  # trapezius slope
               (A + 7, Ay + 10), (R + 6, Ay + 34), (R, Ay + 58),  # round over the shoulder joint into the ribcage
               (R - 1, T + 140), (Wd, B - 96), (Wd, B - 66),  # ribcage -> waist
               (Wd, B - 38), (H, B - 30), (H, B - 12)]  # waist -> hem
        return [(sg * x, y) for (x, y) in pts]
    r_ = side(1); body.cubicTo(*r_[0], *r_[1], *r_[2]); body.cubicTo(*r_[3], *r_[4], *r_[5]); body.cubicTo(*r_[6], *r_[7], *r_[8]); body.cubicTo(*r_[9], *r_[10], *r_[11])
    body.quadTo(H, B, H - 18, B); body.lineTo(-H + 18, B); body.quadTo(-H, B, -H, B - 12)
    l_ = side(-1); body.cubicTo(*l_[10], *l_[9], *l_[8]); body.cubicTo(*l_[7], *l_[6], *l_[5]); body.cubicTo(*l_[4], *l_[3], *l_[2]); body.cubicTo(*l_[1], *l_[0], -n, T)
    body.close(); return body


def shorts_over(c, pts, spec, lw, col=None):
    """30. 11. (ep. 3, harcerze): shorts + bare knees over a leg drawn in the sock colour (pants = socks). Clipped to the
    leg shape: shorts from the hip to ~40 % of the leg, bare skin to ~55 %, the knee sock below."""
    sh = spec.get('shorts')
    if not sh: return
    col = col or (sh if isinstance(sh, str) else '#4E5A44')
    lp = leg_path(pts, spec, True) if spec.get('rig') == 'adult' else None
    if lp is None: return
    y0 = min(q[1] for q in pts) - 30; y1 = max(q[1] for q in pts); L = y1 - (y0 + 30)
    c.save(); c.clipPath(lp, doAntiAlias=True)
    c.drawRect(skia.Rect(-400, y0 - 60, 400, y0 + 30 + L * .42), fp(col))
    c.drawRect(skia.Rect(-400, y0 + 30 + L * .42, 400, y0 + 30 + L * .56), fp(spec.get('skin', '#E8C4A0')))
    c.drawLine(-400, y0 + 30 + L * .56, 400, y0 + 30 + L * .56, ink(lw * .6, shade(spec.get('pants', '#4A4A40'), .8)))  # sock top
    c.restore(); c.drawPath(lp, ink(lw))


def draw_char(c, x, y, s, spec, face=0.0, eyes='dot', mouth='smile', brow=0.0, brow_tilt=0.0, arms=('down', 'down'),
              tilt=0.0, bob=0.0, squash=0.0, sweat=-1.0, light=-1, rim=None, hat=None, legs=None, pupil=0.0, sparkle=0.0,
              breath=0.0, sway=0.0, sit=None, head_drop=0.0, shoulders_up=0.0, key=None, emotion=None, sit_style=None, view='front', char_turn=None, char_walk=None, char_sit=None, front_side=None, head_out=None):
    """x,y = feet. s=1 -> head radius 100 px (s=1 wide shot, s~2.15 close-up with feet at y~1390).
    face -1..1 = 3/4 turn. light -1 = key from left. eyes: dot/half/wide/closed. mouth: smile/smirk/flat/o/mid/open.
    view: 'front' (default) | 'profile' (looks right if face >= 0) | 'back' -> engine/views.py (26. 11. 2026)."""
    global _REAL; _REAL = False  # P13: set below for this figure; never leaks from the previous one
    _CHARHAND[0] = None  # 7. 12.: a new figure - the last charfmt figure's hands are not this one's
    if spec and spec.get('char') and not os.environ.get('RM_CHARFMT_OFF'):  # 7. 12.: data-driven character (engine/charfmt.py); no field = old rig
        from . import charfmt
        return charfmt.draw_spec(c, x, y, s, spec, face=face, view=view, eyes=eyes, tilt=tilt, head_drop=head_drop, pupil=pupil, breath=breath, mouth=mouth, char_turn=char_turn, arms=arms, shoulders_up=shoulders_up, sit=sit, char_walk=char_walk, char_sit=char_sit, front_side=front_side, head_out=head_out, emotion=emotion)  # 18. 12.: emotion -> charfmt expressions (mimika.json)
    if view in ('profile', 'back') and spec.get('rig', 'v2') != 'v1' and spec.get('kind') != 'ghost':
        from .views import draw_view
        return draw_view(c, x, y, s, spec, view, face=face, eyes=eyes, mouth=mouth, brow=brow, brow_tilt=brow_tilt, arms=arms, tilt=tilt, bob=bob,
                         squash=squash, light=light, legs=legs, pupil=pupil, breath=breath, sway=sway, sit=sit, head_drop=head_drop,
                         shoulders_up=shoulders_up, key=key, emotion=emotion)
    lw = (3.4 / s) if (spec or {}).get('rig') == 'adult' else max(5.2, 4.0 / s); R = HEAD_R;  # adult rig: thinner ink like the reference art  # 29. 11.: constant screen ink for adults
    outfit = spec.get('outfit', 'suit'); v2 = spec.get('rig', 'v2') != 'v1'
    if key and not v2: key = None
    if key: key = dict(key, skin_d=spec['skin_d']); light = key['dir']
    _TT[0] = bool(key) and key.get('two_tone', False); ol = (key or {}).get('outline', 0) if key else 0
    if spec.get('rig') == 'adult': ol *= .5
    _HK[0] = .84 if spec.get('rig') == 'adult' else 1.22
    if spec.get('rig') == 'adult' and emotion in ADULT_FACES:  # adult rig: calm, readable faces (no grins, no cartoon blush)
        e_ = ADULT_FACES[emotion]
        d_ = EMOTIONS.get(emotion, ('dot', 'smile'))  # the caller's eyes/mouth: default for the emotion -> replace; blink / talking -> keep
        if eyes == d_[0] or eyes != 'closed': eyes = e_[0]
        if mouth == d_[1] or mouth not in ('open', 'mid'): mouth = e_[1]
        brow, brow_tilt = e_[2], e_[3]
    FA = _FACE[0] if spec.get('rig') == 'adult' else None
    XF = (FA.get('x') if FA else None) or ((ADULT_FACES.get(emotion, ())[4:5] or [{}])[0] if spec.get('rig') == 'adult' else {})  # 1. 12.: face extras
    if spec.get('rig') == 'adult' and XF and spec.get('age') == 'child': XF = {k_: v_ for k_, v_ in XF.items() if k_ in ('cheek', 'blush')}  # a child's face has no lines
    elif spec.get('rig') == 'adult' and XF and spec.get('lashes'): XF = dict(XF, lines=XF.get('lines', 0.0) * .55, crow=XF.get('crow', 0.0) * .6)  # women: softer lines
    if FA:  # phased face from the performance layer: brows lead, lids follow, the mouth last
        brow, brow_tilt = FA['brow'], FA['tilt']
        if FA.get('mouth') and mouth not in ('open', 'mid', 'o'): mouth = FA['mouth']
    xtra = {}
    if key and emotion in EXPR and spec.get('rig') != 'adult':  # richer face (adult rig keeps the calmer classic faces) for the emotion (keeps closed blinks and lip-sync mouths from the caller)
        e_ = EXPR[emotion]; xtra = e_[4]
        if not (eyes == 'closed' and EMOTIONS.get(emotion, ('dot',))[0] != 'closed'): eyes = e_[0]  # a blink stays a blink
        if mouth not in ('open', 'mid') or mouth == EMOTIONS.get(emotion, ('', ''))[1]: mouth = e_[1]  # talking mouths stay
        brow, brow_tilt = e_[2] + (brow - EMOTIONS.get(emotion, (0, 0, brow))[2]), e_[3]  # keep the caller's talking lift
        if xtra.get('pupil'): pupil = xtra['pupil']
        if xtra.get('pupil_x'): pupil = 1.6 * xtra['pupil_x'] * (1 if face >= 0 else -1)
    f4 = bool(key) and v2 and spec.get('face', 'v4') != 'classic'  # face v4 (26. 11. 2026), "face": "classic" = old face
    _REAL = f4 and spec.get('rig') == 'adult' and spec.get('face') == 'real'  # P13 (4. 12.): realistic adult face (Betonarka refs)
    if _REAL and spec.get('age') != 'child' and not XF: XF = {'lines': .25 if not spec.get('lashes') else .1}
    hat = spec.get('hat') if hat is None else hat
    s = s * float(spec.get('height', .74 if spec.get('age') == 'child' else 1.0)); wk = float(spec.get('width', (1.06 if spec.get('age') == 'child' else 1.24) if spec.get('rig') == 'adult' else 1.0))
    _HS, _DH, _LL = rig_geo(spec) if v2 else (HS2, 0.0, 0.0); _HE = HEGG * (1.16 if spec.get('rig') == 'adult' else 1.0) * (1.0 if _REAL else 1.0); _HW = (.82 if _REAL else .92) if spec.get('rig') == 'adult' else 1.0; _NW = 19 if spec.get('rig') == 'adult' else 13; _NW = neck_w(spec, _NW)  # adult: a longer face (P13: a real head is ~3/4 as wide as long)
    if sit is not None: _LL = 0.0  # seated: the seat height already places the hips  # 27. 11. 2026: body build (wider / slimmer side characters), head stays round
    c.save(); c.translate(x, y); c.scale(s, s)
    if wk != 1.0: c.scale(wk, 1)
    _lay = ol > 0 or _RIM[0] is not None
    if _lay:  # look v5: thicker outer contour (ink dilation of the whole figure), inner lines stay thin (+ the light rim, 29. 11.)
        olp = skia.Paint(ImageFilter=char_filter(c, ol))
        c.saveLayer(skia.Rect(-340, -880, 340, 90), olp)  # measured extent of every pose/view: x +-236, y -734..19
    pants = spec.get('pants'); dirn = 1 if face >= 0 else -1; hip = (HIP2 - _LL) if v2 else BODY_BOT; lk = LEGK if v2 else 1.0
    knees_legs = None; front_lap = None; _sitw = 1.0; _sitblend = False  # 11. 12.: blend weight of the seated legs (0 = facing us, 1 = turned to the side); 1 outside the blend band; _sitblend = the blended branch below ran
    if 'cheek_lean' in arms: tilt += 8 if arms[1] == 'cheek_lean' else -8  # head rests on the hand
    if sit is not None and spec.get('rig') == 'adult' and sit_style not in ('cross', 'knees'): arms = tuple('knee_f' if a_ in ('down', 'thigh', 'lapc', 'lap_front') else a_ for a_ in arms)
    if sit is not None and sit_style in ('cross', 'knees'): arms = tuple(('lap' if sit_style == 'cross' else 'knees') if a_ == 'down' else a_ for a_ in arms)  # hands rest on / hug the knees
    if sit is not None and sit_style in ('cross', 'knees') and v2:  # body v4: cross-legged / knees pulled up (legs rest on the seat)
        segs = []
        if sit_style == 'cross':
            for sx in ((1, -1) if face >= 0 else (-1, 1)):  # back leg first; the front shin crosses over
                segs.append([(sx * 26, hip - 8), (sx * 104, hip + 14), (-sx * 30, hip + 40)])
        else:
            knees_legs = [[(sx * 30, hip - 4), (sx * 32 + face * 22, hip - 158), (sx * 36 + face * 10, hip + 4)] for sx in (-1, 1)]
    elif sit is not None and v2 and key and pants and abs(face) < .55 and os.environ.get("RM_SITBLEND_OLD") == "1":  # old behaviour (RM_SITBLEND_OLD=1): facing us on a sofa/bench, a foreshortened lap, knees, shins down - the pose switches in one frame at |face| = .55
        drop = sit / s; segs = []; front_lap = (hip, drop)
        for sx in (-1, 1): segs.append([(sx * 42 + face * 10, hip + 60), (sx * 42 + face * 10, hip + 61), (sx * 46 + face * 12, hip - 6 + drop)])
        arms = tuple('lap_front' if a_ == 'down' else a_ for a_ in arms)
    elif sit is not None and v2 and key and pants and abs(face) < .65 and os.environ.get("RM_SITBLEND_OLD") != "1":  # 11. 12. (R01c finding 2): seated legs, facing us <-> turned to the side. The two poses used to switch in a single frame at |face| = .55, so a seated figure turning through the camera teleported a foot ~150 px, twice per turn (face 1 -> -.7 crosses .55 twice); both legs now walk across instead: both poses are computed and blended over |face| in [.35, .65] (the top edge is the engine's default seated face, so a resting seated pose is bit-identical).
        _sitblend = True; drop = sit / s; th = 34 + 62 * min(1.0, abs(face) * 1.25)  # thighs come toward the camera when the body faces us
        _fl = [[(sx * 42 + face * 10, hip + 60), (sx * 42 + face * 10, hip + 61), (sx * 46 + face * 12, hip - 6 + drop)] for sx in (-1, 1)]  # facing us: foreshortened lap, knees, shins down (paired by body side, left leg first: hx0 -27 is the screen-left leg facing us, so it pairs with sx -1; pairing by nearest instead made the legs scissor through each other mid-blend and fooled the jump tracker into swapping them)
        _sd = []
        for hx0 in (-27, 24):
            _kx = hx0 + dirn * th; _sd.append([(hx0, hip - 10), (_kx, hip - 2), (_kx + dirn * 6, hip - 6 + drop)])  # turned to the side: thighs out, shins down from the knees
        _u = min(1.0, max(0.0, (abs(face) - .35) / .3)); _sitw = _u  # linear, not smoothstep: the face crosses the band in ~2 frames and a smoothstep would pile ~70 % of the travel into a single middle frame (a 113 px step); linear splits it evenly over the two frames, which the eye reads as a swing, not a teleport
        segs = [[tuple(a_ + (b_ - a_) * _sitw for a_, b_ in zip(p, q)) for p, q in zip(f_, s_)] for f_, s_ in zip(_fl, _sd)]
        front_lap = (hip, drop) if abs(face) < .55 else None
        arms = tuple(('lap_front' if _sitw < .5 else 'lap') if a_ == 'down' else a_ for a_ in arms)
    elif sit is not None:  # sitting: x,y = hips on the seat; sit = distance seat -> floor (design px)
        drop = sit / s; segs = []; th = 96 if v2 else 78
        if v2 and key: arms = tuple('lap' if a_ == 'down' else a_ for a_ in arms)  # 27. 11.: hands rest on the thighs, not hanging; th = 96 if v2 else 78
        if key: th = 34 + 62 * min(1.0, abs(face) * 1.25)  # thighs come toward the camera when the body faces us
        for hx0 in ((-18, 16) if v2 else (-26, 22)):
            if key: hx0 = hx0 * 1.5
            kx = hx0 + dirn * th; segs.append([(hx0, hip - 10), (kx, hip - 2), (kx + dirn * 6, hip - 6 + drop)])
    else:
        segs = [[(hx0 * (1.0 if v2 else 1), hip - 8), (hx0 * (1.0 if v2 else 1) + fx * lk, -lift * lk)] for (hx0, fx, lift) in (legs or ((-24, 0, 0), (24, 0, 0)))]
    for pts in segs:
        lp = skia.Path(); lp.moveTo(*pts[0])
        for q in pts[1:]: lp.lineTo(*q)
        if pants:
            lwid = (LEGW * (1.2 if spec.get('rig') == 'adult' else 1.0) * (.8 if spec.get('stockings') else 1.0)) if v2 else 38
            if key and sit is not None: lwid = 50 if (_SH_OLD or os.environ.get('RM_SHOE_OLD') == '1') else 42  # 2. 12.: real shin width (the seated shins were fatter than the thighs)
            if spec.get('rig') == 'adult' and not _SH_OLD and not (key and sit is not None): shape(c, leg_path(pts, spec, not spec.get('stockings') and pants != spec.get('skin')), pants, lw)
            else: c.drawPath(lp, ink(lwid, INK)); c.drawPath(lp, ink(lwid - 2 * lw, pants))
            if spec.get('shorts') and sit is None: shorts_over(c, pts, spec, lw)
            if key and sit is not None and sit_style == 'cross':
                kx_, ky_ = pts[1]; c.drawCircle(kx_, ky_, lwid / 2 - lw, fp(pants))
            elif key and sit is not None:  # knee cap + shadow under the thigh
                kx_, ky_ = pts[1]; c.drawCircle(kx_, ky_ + 4, lwid / 2 - lw, fp(pants))
                c.drawLine(kx_ - light * 10, ky_ + 16, kx_ - light * 10, pts[2][1] - 24, ink(lwid * .22, shade(pants, .86)))
            elif key:
                if spec.get('rig') == 'adult' and not _SH_OLD:  # shade side inside the shaped leg only
                    lgp_ = leg_path(pts, spec, not spec.get('stockings') and pants != spec.get('skin')); c.save(); c.clipPath(lgp_, doAntiAlias=True)
                    sh_ = skia.Path(lgp_); sh_.offset(-light * 9, 0); c.drawPath(skia.Op(lgp_, sh_, skia.PathOp.kDifference_PathOp) or lgp_, fp(shade(pants, .84)))
                    if _REAL and not spec.get('lashes'):  # P13: worn work trousers - knee crease, folds bunching over the boots, a little dust
                        (x0_, y0_), (x1_, y1_) = pts[0], pts[-1]; fc_ = shade(pants, .66)
                        for k_, (yy_, w_, cv_) in enumerate(((y1_ - 26, 20, 7), (y1_ - 44, 18, -6), (y1_ - 62, 15, 5))):
                            xx_ = x0_ + (x1_ - x0_) * ((yy_ - y0_) / max(1.0, y1_ - y0_)); f_ = skia.Path(); f_.moveTo(xx_ - w_, yy_); f_.quadTo(xx_, yy_ + cv_, xx_ + w_, yy_ - 2); c.drawPath(f_, ink(lw * .35, fc_))
                        km_ = (y0_ + y1_) / 2; xm_ = (x0_ + x1_) / 2; kc = skia.Path(); kc.moveTo(xm_ - 10, km_ - 6); kc.quadTo(xm_, km_ + 4, xm_ + 12, km_ - 4); c.drawPath(kc, ink(lw * .32, fc_))
                        c.drawOval(skia.Rect(xm_ - 18, km_ - 14, xm_ + 16, km_ + 16), fp(shade(pants, 1.18), 45, blur=6))  # worn knee
                    c.restore(); c.drawPath(lgp_, ink(lw))
                else: c.drawLine(pts[0][0] - light * 9, pts[0][1] + 20, pts[-1][0] - light * 9, pts[-1][1] - 16, ink(10, shade(pants, .8)))
            fx_, fy_ = pts[-1]; shc_ = spec['skin'] if sit_style == 'cross' and outfit == 'pajamas' else spec.get('shoes', shade(pants, .55))
            if spec.get('rig') == 'adult' and not _SH_OLD: draw_shoe(c, fx_, fy_, spec, shc_, lw, 'front', dx=(dirn * 8 * _sitw if _sitblend else (dirn * 8 if sit is not None and not front_lap else 0)))  # 2. 12.: facing us the shoe sits under the shin (11. 12.: the offset blends with the seated legs instead of snapping with the pose)
            else: oval(c, fx_ - 20 + dirn * 8, fy_ - 10, fx_ + 20 + dirn * 8, fy_ + 6, shc_, lw * .7)
        else: c.drawPath(lp, ink(lw))
    if front_lap or (_sitblend and _sitw < 1.0):  # the thighs come straight at the camera: two foreshortened thighs widening to round knees over the shins (11. 12.: in the blend they fade out with the front-lap pose instead of vanishing in one frame)
        if _sitblend and _sitw > 0.0: c.saveLayerAlpha(None, int(255 * (1.0 - _sitw)))
        for sx in (-1, 1):
            th_ = skia.Path(); th_.moveTo(sx * 6 + face * 6, hip - 20); th_.cubicTo(sx * 70 + face * 6, hip - 26, sx * 86 + face * 9, hip + 20, sx * 74 + face * 10, hip + 58)
            th_.cubicTo(sx * 60 + face * 10, hip + 74, sx * 16 + face * 10, hip + 74, sx * 6 + face * 10, hip + 58); th_.close(); shape(c, th_, pants, lw)
            kx_ = sx * 42 + face * 10; c.drawOval(skia.Rect(kx_ - 26, hip + 30, kx_ + 26, hip + 64), fp(shade(pants, 1.12)))
            c.drawLine(kx_ - sx * 18, hip + 2, kx_ - sx * 24, hip + 40, ink(lw * .4, shade(pants, .8)))
        c.drawLine(-70 + face * 6, hip + 72, 70 + face * 10, hip + 72, ink(lw * .45, shade(pants, .62), 160))  # shadow under the knees
        if _sitblend and _sitw > 0.0: c.restore()
    if _LL: c.translate(0, -_LL)
    c.translate(0, -bob); c.scale(1 + squash * .6, 1 - squash)
    if breath: c.translate(0, BODY_BOT); c.scale(1 + .006 * breath, 1 + .016 * breath); c.translate(0, -BODY_BOT)
    if v2: c.translate(0, SH2); c.save(); c.scale(TX2, 1)
    if outfit == 'dress' and not (front_lap and spec.get('rig') == 'adult'):  # (2. 12.: seated facing us -> _lap_skirt)  27. 11. 2026: a flared knee-length skirt with a soft wavy hem and two folds (party dress)
        hb = BODY_BOT + 62; sk = skia.Path(); sk.moveTo(-70, BODY_BOT - 70); sk.lineTo(70, BODY_BOT - 70); sk.cubicTo(96, BODY_BOT - 10, 116, BODY_BOT + 30, 122, hb)
        for k in range(4): sk.quadTo(122 - 61 * k - 30, hb + (14 if k % 2 == 0 else -2), 122 - 61 * (k + 1), hb)
        sk.cubicTo(-116, BODY_BOT + 30, -96, BODY_BOT - 10, -70, BODY_BOT - 70); sk.close()
        shape(c, sk, spec['suit'], lw)
        for fx_ in (-44, 40): fo = skia.Path(); fo.moveTo(fx_ * .6, BODY_BOT - 40); fo.quadTo(fx_ * 1.1, BODY_BOT + 10, fx_ * 1.5, hb - 4); c.drawPath(fo, ink(lw * .4, shade(spec['suit'], .72)))
    AD_ = spec.get('rig') == 'adult'
    if outfit == 'coat':  # trench coat skirt down to the knees, with a centre split (adult rig: to mid-calf)
        cl = 210 if AD_ else 96
        k_ = skirt_k(spec); kt_ = skirt_top_k(spec); sk = skia.Path(); sk.moveTo(-80 * kt_, BODY_BOT - 70); sk.lineTo(80 * kt_, BODY_BOT - 70); sk.lineTo((98 + (8 if AD_ else 0)) * k_, BODY_BOT + cl); sk.quadTo(0, BODY_BOT + cl + 10, -(98 + (8 if AD_ else 0)) * k_, BODY_BOT + cl); sk.close()
        shape(c, sk, spec['suit'], lw); c.drawLine(4, BODY_BOT + 10, 6, BODY_BOT + cl + 4, ink(lw * .55))
    if outfit == 'blouse_skirt' or (AD_ and spec.get('skirt') and outfit in ('cardigan', 'sweater', 'jacket', 'uniform')):
        kl = 150 if AD_ else 44  # adult rig: knee-length skirt
        k_ = skirt_k(spec); kt_ = skirt_top_k(spec); sk = skia.Path(); sk.moveTo(-80 * kt_, BODY_BOT - 66); sk.lineTo(80 * kt_, BODY_BOT - 66); sk.lineTo((90 + (10 if AD_ else 0)) * k_, BODY_BOT + kl); sk.quadTo(0, BODY_BOT + kl + 10, -(90 + (10 if AD_ else 0)) * k_, BODY_BOT + kl); sk.close()
        if AD_ and front_lap: _lap_skirt(c, spec.get('skirt', '#2E3A4F'), lw, k_, kt_, BODY_BOT - 66, face)  # 2. 12.: seated, facing us
        else: shape(c, sk, spec.get('skirt', '#2E3A4F'), lw)
        if AD_ and not front_lap:
            for fx_ in (-40, 0, 40): fo = skia.Path(); fo.moveTo(fx_ * .7, BODY_BOT - 20); fo.lineTo(fx_ * 1.15, BODY_BOT + kl - 6); c.drawPath(fo, ink(lw * .3, shade(spec.get('skirt', '#2E3A4F'), .75)))
    lw0 = lw
    if v2: c.restore(); c.save(); c.translate(0, HEAD_CY - NECK2 + _DH); c.scale(_HS / wk * _HW * _HXC[0], _HS * _HE); c.translate(0, -HEAD_CY); lw = lw0 / _HS
    if spec.get('hair') == 'wavy':
        c.save(); c.translate(0, HEAD_CY); c.rotate(sway * 1.6 + tilt * .6); c.translate(0, -HEAD_CY)
        if spec.get('mia5'): _hair5_back(c, R, HEAD_CY, spec['hair_col'], light, key, lw, sway)
        else:
            bh = skia.Path(); top = HEAD_CY - R - 12; bot = HEAD_CY + 205
            bh.moveTo(0, top)
            bh.cubicTo(-R - 10, top, -R - 34, HEAD_CY - 40, -R - 22, HEAD_CY + 20)
            bh.cubicTo(-R - 8, HEAD_CY + 60, -R - 44, HEAD_CY + 100, -R - 30, HEAD_CY + 140)
            bh.cubicTo(-R - 18, HEAD_CY + 175, -R - 40, bot - 10, -R + 4, bot)
            bh.cubicTo(-60, bot + 18, -40, bot - 20, 0, bot - 6)
            bh.cubicTo(40, bot - 20, 60, bot + 18, R - 4, bot)
            bh.cubicTo(R + 40, bot - 10, R + 18, HEAD_CY + 175, R + 30, HEAD_CY + 140)
            bh.cubicTo(R + 44, HEAD_CY + 100, R + 8, HEAD_CY + 60, R + 22, HEAD_CY + 20)
            bh.cubicTo(R + 34, HEAD_CY - 40, R + 10, top, 0, top); bh.close()
            shape(c, bh, spec['hair_col'], lw)
            if key: _hair_back_lit(c, bh, spec['hair_col'], R, HEAD_CY, bot, light, key, lw, sway)
            else:
                for sx in (-1, 1):
                    st = skia.Path(); st.moveTo(sx * (R + 6), HEAD_CY + 70); st.cubicTo(sx * (R - 10), HEAD_CY + 110, sx * (R + 22), HEAD_CY + 150, sx * (R + 2), bot - 20)
                    c.drawPath(st, ink(lw * .55, shade(spec['hair_col'], .72)))
        c.restore()
    if spec.get('hair') == 'low_bun':  # adult rig: bun at the back of the neck, peeking out on the far side
        bx_ = (-1 if face >= 0 else 1) * (R * .78); circ(c, bx_, HEAD_CY + 44, 36, spec['hair_col'], lw); c.drawArc(skia.Rect(bx_ - 22, HEAD_CY + 26, bx_ + 22, HEAD_CY + 62), 200, 120, False, ink(lw * .4, shade(spec['hair_col'], .6)))
    if spec.get('hair') == 'long':
        lh = skia.Path(); lh.addRRect(skia.RRect.MakeRectXY(skia.Rect(-R - 14, HEAD_CY - 40, R + 14, HEAD_CY + 150), 60, 60)); shape(c, lh, spec['hair_col'], lw)
    if v2: c.restore(); lw = lw0; c.save(); c.scale(TX2, 1)
    body = skia.Path()
    b4 = bool(key) and v2 and spec.get('body', 'v4') != 'classic'; build = spec.get('build', 'f' if spec.get('lashes') else 'm')
    if b4 and not _SH_OLD and spec.get('rig') == 'adult': body = torso_front(build, spec)
    elif b4 and build == 'f':  # body v4: soft waist, slightly wider hips (feminine, still decent and loose)
        T, B = BODY_TOP, BODY_BOT; body.moveTo(-28, T); body.lineTo(28, T); body.cubicTo(56, T + 2, 74, T + 20, 76, T + 62)
        body.cubicTo(78, T + 100, 64, T + 130, 66, B - 70); body.cubicTo(68, B - 40, 88, B - 30, 86, B - 12); body.quadTo(86, B, 68, B)
        body.lineTo(-68, B); body.quadTo(-86, B, -86, B - 12); body.cubicTo(-88, B - 30, -68, B - 40, -66, B - 70)
        body.cubicTo(-64, T + 130, -78, T + 100, -76, T + 62); body.cubicTo(-74, T + 20, -56, T + 2, -28, T); body.close()
    elif b4:  # body v4: broader squarer shoulders, straighter torso
        T, B = BODY_TOP, BODY_BOT; body.moveTo(-32, T); body.lineTo(32, T); body.cubicTo(66, T - 2, 88, T + 14, 90, T + 56)
        body.cubicTo(92, T + 120, 82, B - 50, 84, B - 14); body.quadTo(86, B, 68, B); body.lineTo(-68, B); body.quadTo(-86, B, -84, B - 14)
        body.cubicTo(-82, B - 50, -92, T + 120, -90, T + 56); body.cubicTo(-88, T + 14, -66, T - 2, -32, T); body.close()
    elif v2:  # v3: narrow sloped shoulders, slim torso with a slight A-line to a rounded hem
        T, B = BODY_TOP, BODY_BOT; body.moveTo(-30, T); body.lineTo(30, T); body.cubicTo(58, T + 2, 76, T + 20, 80, T + 64)
        body.cubicTo(84, T + 120, 78, B - 50, 84, B - 14); body.quadTo(86, B, 68, B); body.lineTo(-68, B); body.quadTo(-86, B, -84, B - 14)
        body.cubicTo(-78, B - 50, -84, T + 120, -80, T + 64); body.cubicTo(-76, T + 20, -58, T + 2, -30, T); body.close()
    else: body.addRRect(skia.RRect.MakeRectXY(skia.Rect(-84, BODY_TOP, 84, BODY_BOT), 66, 72))
    _TORSO[0] = None
    if spec.get('rig') == 'adult' and not _SH_OLD: _TORSO[0] = skia.Path(body); _TORSO[0].transform(c.getTotalMatrix())
    c.drawPath(body, fp(spec['suit'])); c.save(); c.clipPath(body, doAntiAlias=True)
    if key:
        _cel(c, body, spec['suit_d'], light * 34, -6, 235)
        if key['rim_a'] > 0: _cel(c, body, key['rim'], -light * 7, 2, 255 * key['rim_a'], skia.BlendMode.kScreen)
    else: sh = skia.Path(body); sh.offset(light * 16, -5); c.drawPath(skia.Op(body, sh, skia.PathOp.kDifference_PathOp), fp(spec['suit_d']))
    if outfit == 'suit':
        v = skia.Path(); v.moveTo(-34, BODY_TOP - 4); v.lineTo(0, BODY_TOP + 96); v.lineTo(34, BODY_TOP - 4); v.close(); c.drawPath(v, fp(spec['shirt']))
        if spec.get('bowtie'):
            by = BODY_TOP + 40; bt = skia.Path(); bt.moveTo(0, by); bt.lineTo(-24, by - 14); bt.lineTo(-24, by + 14); bt.close()
            bt.moveTo(0, by); bt.lineTo(24, by - 14); bt.lineTo(24, by + 14); bt.close(); shape(c, bt, spec['tie'], lw * .75); circ(c, 0, by, 5, spec['tie'], lw * .7)
        elif spec.get('tie') not in (None, 'none'):
            poly(c, [(-9, BODY_TOP + 24), (9, BODY_TOP + 24), (13, BODY_TOP + 82), (0, BODY_TOP + 98), (-13, BODY_TOP + 82)], spec['tie'], lw * .75)
        for sx in (-1, 1):
            lp = skia.Path(); lp.moveTo(sx * 36, BODY_TOP - 2); lp.lineTo(sx * 2, BODY_TOP + 98); lp.lineTo(sx * 2, BODY_BOT); c.drawPath(lp, ink(lw * .75))
            c.drawLine(sx * 22, BODY_TOP + 58, sx * 40, BODY_TOP + 44, ink(lw * .6))
    elif outfit == 'hoodie':
        hood = skia.Path(); hood.moveTo(-60, BODY_TOP - 2); hood.quadTo(0, BODY_TOP + 44, 60, BODY_TOP - 2); c.drawPath(hood, ink(lw * .8))
        for sx in (-1, 1): c.drawLine(sx * 16, BODY_TOP + 20, sx * 18, BODY_TOP + 84, ink(lw * .55, spec['shirt']))
        pk = skia.Path(); pk.moveTo(-48, BODY_BOT - 6); pk.lineTo(-38, BODY_BOT - 66); pk.lineTo(38, BODY_BOT - 66); pk.lineTo(48, BODY_BOT - 6); c.drawPath(pk, ink(lw * .6))
    lk_ = min(1.0, body_cm(spec)['acrom'] * CM / TX2 / 80.0) if (spec.get('rig') == 'adult' and not _SH_OLD) else 1.0  # 29. 11.: lapels / collars follow the shoulder width
    if False: pass
    elif outfit == 'coat':  # trench: wide lapels, double row of buttons, belt with buckle
        lap = shade(spec['suit'], 1.1)
        for sx in (-1, 1):
            poly(c, [(sx * 4 * lk_, BODY_TOP + 96), (sx * 46 * lk_, BODY_TOP - 6), (sx * 70 * lk_, BODY_TOP + 24), (sx * 40 * lk_, BODY_TOP + 60)], lap, lw * .65)
            for yy in (BODY_TOP + 120, BODY_TOP + 170): circ(c, sx * 26, yy, 6, shade(spec['suit'], .6), lw * .4)
        c.drawLine(4, BODY_TOP + 96, 4, BODY_BOT, ink(lw * .5))
        by = BODY_BOT - 74
        if spec.get('belt', True) is not False: c.drawRect(skia.Rect(-90, by - 14, 90, by + 14), fp(shade(spec['suit'], .82))); c.drawLine(-90, by - 14, 90, by - 14, ink(lw * .5)); c.drawLine(-90, by + 14, 90, by + 14, ink(lw * .5)); rect(c, -14, by - 18, 14, by + 18, '#C9A04A', lw * .5, r=4)
    elif outfit == 'cardigan':  # adult rig: open knitted cardigan over a blouse with a round collar
        T, B = BODY_TOP, BODY_BOT; bl_ = spec.get('shirt', '#ECE6D8')
        op = skia.Path(); op.moveTo(-30, T - 6); op.lineTo(30, T - 6); op.lineTo(14, B - 60); op.lineTo(-14, B - 60); op.close(); c.drawPath(op, fp(bl_))
        for sx in (-1, 1):
            co = skia.Path(); co.moveTo(0, T + 14); co.quadTo(sx * 18, T + 30, sx * 34, T + 8); co.lineTo(sx * 30, T - 4); co.close(); shape(c, co, shade(bl_, 1.04), lw * .5)
            ed = skia.Path(); ed.moveTo(sx * 30, T - 6); ed.lineTo(sx * 14, B - 60); ed.lineTo(sx * 12, B); c.drawPath(ed, ink(lw * .6))
            for yy in (T + 70, T + 120, T + 170): circ(c, sx * 22 - sx * 6 * (yy - T) / 200, yy, 4.5, shade(spec['suit'], .62), lw * .35)
        c.drawLine(-90, B - 16, 90, B - 16, ink(lw * .45, shade(spec['suit'], .6)))
        for k in range(-8, 9): c.drawLine(k * 11, B - 14, k * 11, B - 2, ink(lw * .25, shade(spec['suit'], .62)))
    elif outfit == 'jacket':  # adult rig: short work jacket (collar, button placket, two flap chest pockets, waistband)
        T, B = BODY_TOP, BODY_BOT; sh_ = spec.get('shirt', '#D8CFB8')
        v = skia.Path(); v.moveTo(-26, T - 4); v.lineTo(0, T + 52); v.lineTo(26, T - 4); v.close(); c.drawPath(v, fp(sh_))
        for sx in (-1, 1):
            poly(c, [(sx * 2 * lk_, T + 52), (sx * 30 * lk_, T - 6), (sx * 58 * lk_, T + 22), (sx * 24 * lk_, T + 40)], shade(spec['suit'], 1.08), lw * .55)
            rect(c, sx * 22, T + 74, sx * 64, T + 120, shade(spec['suit'], .96), lw * .45, r=3); c.drawLine(sx * 20, T + 88, sx * 66, T + 88, ink(lw * .4))
        c.drawLine(4, T + 52, 4, B, ink(lw * .5))
        c.drawLine(-90, B - 18, 90, B - 18, ink(lw * .5))
    elif outfit == 'overalls':  # adult rig: work overalls (bib + straps) over a shirt
        T, B = BODY_TOP, BODY_BOT; sh_ = spec.get('shirt', '#C9BFA6')
        c.drawRect(skia.Rect(-100, T - 20, 100, T + 80), fp(sh_)); c.drawRect(skia.Rect(-100, T - 20, 100, T + 80), fp(shade(sh_, .8), 90))
        for sx in (-1, 1): poly(c, [(0, T + 30), (sx * 30, T - 6), (sx * 40, T + 18)], shade(sh_, 1.05), lw * .5)
        bib = skia.Path(); bib.moveTo(-52, T + 80); bib.lineTo(52, T + 80); bib.lineTo(60, B + 4); bib.lineTo(-60, B + 4); bib.close(); shape(c, bib, spec['suit'], lw * .6)
        for sx in (-1, 1):
            c.drawLine(sx * 46, T + 82, sx * 60, T - 10, ink(16, spec['suit'])); c.drawLine(sx * 46, T + 82, sx * 60, T - 10, ink(lw * .35, shade(spec['suit'], .6)))
            circ(c, sx * 44, T + 92, 5, '#B8A880', lw * .35)
        rect(c, -24, T + 104, 24, T + 140, shade(spec['suit'], .92), lw * .4, r=2)
    elif outfit == 'uniform':  # adult rig: plain field / police tunic, closed collar, four pockets, belt; no insignia, no ranks
        T, B = BODY_TOP, BODY_BOT
        for sx in (-1, 1):
            poly(c, [(0, T + 30), (sx * 30, T - 6), (sx * 44, T + 16)], shade(spec['suit'], 1.08), lw * .5)
            rect(c, sx * 20, T + 60, sx * 62, T + 104, shade(spec['suit'], .95), lw * .4, r=3); c.drawLine(sx * 18, T + 74, sx * 64, T + 74, ink(lw * .35))
            rect(c, sx * 22, B - 66, sx * 66, B - 20, shade(spec['suit'], .95), lw * .4, r=3)
        c.drawLine(0, T + 30, 0, B, ink(lw * .5))
        for yy in (T + 60, T + 110, T + 160): circ(c, 0, yy, 4.5, shade(spec['suit'], .62), lw * .35)
        by = B - 86; c.drawRect(skia.Rect(-94, by - 11, 94, by + 11), fp(spec.get('belt_col', '#4A3A2A'))); c.drawLine(-94, by - 11, 94, by - 11, ink(lw * .4)); c.drawLine(-94, by + 11, 94, by + 11, ink(lw * .4))
        rect(c, -12, by - 14, 12, by + 14, '#7A7460', lw * .4, r=2)
    elif outfit == 'pajamas':
        lap = shade(spec['suit'], 1.12)
        for sx in (-1, 1):
            poly(c, [(sx * 2 * lk_, BODY_TOP + 70), (sx * 44 * lk_, BODY_TOP - 4), (sx * 58 * lk_, BODY_TOP + 30), (sx * 30 * lk_, BODY_TOP + 34)], lap, lw * .65)
        c.drawLine(4, BODY_TOP + 70, 4, BODY_BOT, ink(lw * .5))
        for yy in (BODY_TOP + 100, BODY_TOP + 150, BODY_TOP + 200): circ(c, 18, yy, 5, lap, lw * .45)
    elif outfit == 'blouse_skirt':
        c.drawRect(skia.Rect(-90, BODY_BOT - 66, 90, BODY_BOT + 10), fp(spec.get('skirt', '#2E3A4F')))
        c.drawLine(-90, BODY_BOT - 66, 90, BODY_BOT - 66, ink(lw * .7))
        lap = shade(spec['suit'], 1.06)
        for sx in (-1, 1):
            poly(c, [(sx * 2 * lk_, BODY_TOP + 34), (sx * 40 * lk_, BODY_TOP - 6), (sx * 50 * lk_, BODY_TOP + 22)], lap, lw * .6)
        for yy in (BODY_TOP + 70, BODY_TOP + 112, BODY_TOP + 154): circ(c, 0, yy, 5, '#E9D9B8', lw * .4)
    elif outfit in ('tshirt', 'dress', 'sweater'):
        nk = skia.Path(); nk.addArc(skia.Rect(-34, BODY_TOP - 30, 34, BODY_TOP + 26), 20, 140); c.drawPath(nk, ink(lw * .7))
        if outfit == 'dress' and spec.get('rig') == 'adult':  # 1. 12. (user: the short dresses had a 'step'): the skirt flows from the waist over the bodice hem
            hb = BODY_BOT + 62; sk = skia.Path(); sk.moveTo(-70, BODY_BOT - 70); sk.lineTo(70, BODY_BOT - 70); sk.cubicTo(96, BODY_BOT - 10, 116, BODY_BOT + 30, 122, hb)
            for k in range(4): sk.quadTo(122 - 61 * k - 30, hb + (14 if k % 2 == 0 else -2), 122 - 61 * (k + 1), hb)
            sk.cubicTo(-116, BODY_BOT + 30, -96, BODY_BOT - 10, -70, BODY_BOT - 70); sk.close()
            wy_ = BODY_BOT - 76; c.save(); c.clipRect(skia.Rect(-400, wy_, 400, 2000))
            if front_lap: _lap_skirt(c, spec['suit'], lw, 1.08, .88, BODY_BOT - 70, face); c.restore()  # 2. 12.: seated, facing us
            else: shape(c, sk, spec['suit'], lw)
            for fx_ in ((-44, 40) if not front_lap else ()): fo = skia.Path(); fo.moveTo(fx_ * .6, BODY_BOT - 40); fo.quadTo(fx_ * 1.1, BODY_BOT + 10, fx_ * 1.5, hb - 4); c.drawPath(fo, ink(lw * .4, shade(spec['suit'], .72)))
            if not front_lap: c.restore()
        if outfit == 'dress' and spec.get('belt', True):  # a thin waist sash with a little bow
            bc = spec['belt'] if isinstance(spec.get('belt'), str) else shade(spec['suit'], .62); by_ = BODY_BOT - 74
            c.drawRect(skia.Rect(-92, by_ - 9, 92, by_ + 9), fp(bc)); c.drawLine(-92, by_ - 9, 92, by_ - 9, ink(lw * .4)); c.drawLine(-92, by_ + 9, 92, by_ + 9, ink(lw * .4))
            for sx_ in (-1, 1): poly(c, [(30, by_), (30 + sx_ * 22, by_ - 14), (30 + sx_ * 22, by_ + 14)], bc, lw * .45)
        if outfit == 'sweater':
            for yy in (BODY_BOT - 22,): c.drawLine(-84, yy, 84, yy, ink(lw * .6))
    if b4 and outfit != 'suit':  # cloth folds: drag lines at the waist and a soft fold at the hem
        fc = shade(spec['suit'], .72); B = BODY_BOT
        for sx in (-1, 1):
            fo = skia.Path(); fo.moveTo(sx * 70, B - 96); fo.quadTo(sx * 52, B - 84, sx * 44, B - 92); c.drawPath(fo, ink(lw * .38, fc))
            fo = skia.Path(); fo.moveTo(sx * 74, B - 60); fo.quadTo(sx * 58, B - 52, sx * 50, B - 58); c.drawPath(fo, ink(lw * .32, fc))
        if outfit in ('tshirt', 'sweater', 'hoodie'):
            fo = skia.Path(); fo.moveTo(-22, B - 4); fo.quadTo(-14, B - 26, -4, B - 34); c.drawPath(fo, ink(lw * .32, fc))
    if spec.get('hanky'): poly(c, [(30, BODY_TOP + 96), (52, BODY_TOP + 92), (48, BODY_TOP + 76), (40, BODY_TOP + 86), (33, BODY_TOP + 76)], spec['hanky'], lw * .55)
    c.restore()
    if outfit == 'dress' and spec.get('rig') == 'adult': c.save(); c.clipRect(skia.Rect(-400, -2000, 400, BODY_BOT - 76)); c.drawPath(body, ink(lw)); c.restore()  # 1. 12.: no bodice hem line over the skirt
    else: c.drawPath(body, ink(lw))
    if v2:
        c.restore(); nk = skia.Path(); nk.addRect(skia.Rect(-_NW, HEAD_CY - NECK2 + 40, _NW, BODY_TOP + 8))
        if f4:  # lit neck with the chin's cast shadow on top and a shadow side
            c.drawPath(nk, fp(spec['skin'])); c.save(); c.clipPath(nk, doAntiAlias=True)
            c.drawRect(skia.Rect(-14, HEAD_CY - NECK2 + 30, 14, HEAD_CY - NECK2 + 92), fp(spec['skin_d'], 235, blur=2.5))
            c.drawRect(skia.Rect(0 if light < 0 else -14, HEAD_CY - NECK2 + 30, 14 if light < 0 else 0, BODY_TOP + 8), fp(spec['skin_d'], 200, blur=1.5)); c.restore()
        else: c.drawPath(nk, fp(spec['skin_d']))
        c.drawLine(-_NW, HEAD_CY - NECK2 + 40, -_NW, BODY_TOP + 4, ink(lw * .8)); c.drawLine(_NW, HEAD_CY - NECK2 + 40, _NW, BODY_TOP + 4, ink(lw * .8))
        if outfit in ('tshirt', 'sweater', 'dress', 'hoodie'):
            nc = skia.Path(); nc.addArc(skia.Rect(-24, BODY_TOP - 14, 24, BODY_TOP + 18), 15, 150); c.drawPath(nc, ink(lw * .7))
    if spec.get('neckerchief'):  # adult rig: pioneer neckerchief (red triangle, knot under the collar, two tails)
        nc_ = spec['neckerchief'] if isinstance(spec['neckerchief'], str) else '#B8392E'; ky = BODY_TOP + 16
        poly(c, [(-38, BODY_TOP - 4), (38, BODY_TOP - 4), (0, ky + 6)], shade(nc_, .85), lw * .5)
        for sx in (-1, 1): poly(c, [(sx * 4, ky), (sx * 16, ky + 4), (sx * 22, ky + 70), (sx * 8, ky + 64)], nc_, lw * .5)
        circ(c, 0, ky, 9, nc_, lw * .5)
    if spec.get('scarf'):  # knitted scarf: a wrap around the neck and one tail hanging down the front
        sc_ = spec['scarf']; sy_ = BODY_TOP - (0 if v2 else 4); c.save()
        wr = skia.Path(); wr.addRRect(skia.RRect.MakeRectXY(skia.Rect(-44, sy_ - 30, 44, sy_ + 18), 22, 22)); shape(c, wr, sc_, lw * .8)
        for k in range(4): c.drawLine(-30 + k * 20, sy_ - 24, -34 + k * 20, sy_ + 12, ink(lw * .35, shade(sc_, .8)))
        from . import chain as _CHN; cp_ = _CHN.local_pts(c, "scarf", 27, sy_ + 6)
        if cp_:  # 3. 12.: the end hangs on a Verlet chain (engine/chain.py) - it swings on after a stop and settles
            sp_ = _CHN.smooth(cp_); tl_, le_, ri_ = _CHN.ribbon(sp_, 34, 36); shape(c, tl_, sc_, lw * .8)
            n_ = len(sp_)
            for k in range(1, 4):
                i_ = int(n_ * k / 4.2); c.drawLine(*le_[i_], *ri_[i_], ink(lw * .35, shade(sc_, .8)))
            (ex_, ey_), (qx_, qy_) = sp_[-1], sp_[-2]; tx_, ty_ = ex_ - qx_, ey_ - qy_; L_ = math.hypot(tx_, ty_) or 1.0; tx_, ty_ = tx_ / L_, ty_ / L_
            for k in range(4):
                f_ = (k + .5) / 4; bx_, by_ = le_[-1][0] + (ri_[-1][0] - le_[-1][0]) * f_, le_[-1][1] + (ri_[-1][1] - le_[-1][1]) * f_
                c.drawLine(bx_, by_, bx_ + tx_ * 18, by_ + ty_ * 18, ink(lw * .45, sc_))
        else:
            tl_ = skia.Path(); tl_.moveTo(10, sy_ + 4); tl_.lineTo(44, sy_ + 6); tl_.lineTo(52, sy_ + 150); tl_.lineTo(18, sy_ + 152); tl_.close(); shape(c, tl_, sc_, lw * .8)
            for k in range(3): c.drawLine(20, sy_ + 40 + k * 36, 46, sy_ + 42 + k * 36, ink(lw * .35, shade(sc_, .8)))
            for k in range(4): c.drawLine(22 + k * 9, sy_ + 152, 22 + k * 9, sy_ + 170, ink(lw * .45, sc_))
        c.restore()
    if knees_legs:  # knees pulled up to the chest: legs in front of the body, behind the arms
        c.save(); c.translate(0, -SH2 if v2 else 0); lwid = 52; pc = pants or spec['skin']
        for pts in knees_legs:
            lp = skia.Path(); lp.moveTo(*pts[0]); lp.lineTo(*pts[1]); lp.lineTo(*pts[2])
            c.drawPath(lp, ink(lwid, INK)); c.drawPath(lp, ink(lwid - 2 * lw, pc))
            kx_, ky_ = pts[1]; c.drawCircle(kx_, ky_, lwid / 2 - lw, fp(shade(pc, 1.06)))
            if key: c.drawLine(kx_ - light * 12, ky_ + 14, pts[2][0] - light * 12, pts[2][1] - 20, ink(lwid * .25, shade(pc, .84)))
            fx_, fy_ = pts[2]; oval(c, fx_ - 22, fy_ - 10, fx_ + 22, fy_ + 8, spec.get('shoes', shade(pc, .55)) if spec.get('shoes') or outfit != 'pajamas' else spec['skin'], lw * .7)
        c.restore()
    front = []  # hands that touch the face are drawn again over the head and hair (head_in_hands, chin, cheek)
    for side, a in ((-1, arms[0]), (1, arms[1])):
        e, h, show = _arm(a, ARM_V3 if v2 else None); m = 1 if side < 0 else -1
        if v2:
            sy0 = SHOULDER[1]; fd, fu = (2.1, ARMUP * 1.25) if spec.get('rig') == 'adult' else (1.35, ARMUP)  # adult rig: arms reach mid-thigh
            e = (e[0] * .85, sy0 + (e[1] - sy0) * (fd if e[1] > sy0 else fu)); h = (h[0] * .85, sy0 + (h[1] - sy0) * (fd if h[1] > sy0 else fu))
        dw_ = _down_w(a)  # 11. 12. (B2/B3): the hanging-hand offsets fade over a blend away from 'down' (they used to switch off in one frame)
        if spec.get('rig') == 'adult' and (legs is None or (os.environ.get('RM_TURN_OLD') != '1' and all(abs(l_[1]) < 1e-6 for l_ in legs))) and sit is None and dw_ > 0.0:  # 29. 11.: no twinning in the front view either (1. 12.: also during the small step of a turn - the hand jumped 8 px when a turn began)
            from . import views as _VW; kS_ = _VW._SIDE[0]; eng_ = (side > 0) == (kS_ > 0)
            if side > 0: e = (e[0] + 3 * dw_, e[1] + 2 * dw_); h = (h[0] + 7 * dw_, h[1] + 6 * dw_)  # one hand hangs a little closer and lower
            if kS_: sg_ = kS_ * (1 if side > 0 else -1); h = (h[0] + 8.5 * sg_ * dw_, h[1] - 3.5 * sg_ * dw_)  # (signed: smooth through the change of legs)  # weight on one leg: that hand sits at the hip, the other swings free
        sx, sy = SHOULDER[0] * m, SHOULDER[1]; ex, ey, hx_, hy_ = e[0] * m, e[1] - shoulders_up, h[0] * m, h[1] - shoulders_up * .6
        if _downish(a) and _ARMSW[0]: hx_ += _ARMSW[0]; ex += _ARMSW[0] * .4
        if shoulders_up: c.save(); c.translate(0, -shoulders_up * .4)
        if v2:
            hd_ = _arm_v2(c, spec, outfit, m, ex, ey, hx_, hy_, show, lw, light, key, hand_shape(a))
            if hd_ and key and hy_ < SHOULDER[1] - 80 and 70 < abs(hx_) < 150: front.append((hd_, -shoulders_up * .4 if shoulders_up else 0))
        else:
            ap = skia.Path(); ap.moveTo(sx, sy); ap.quadTo(1.35 * ex - .175 * (sx + hx_), 1.35 * ey - .175 * (sy + hy_), hx_, hy_); c.drawPath(ap, ink(lw))
            if show: circ(c, hx_, hy_, 13, spec['skin'], lw * .8)
        if shoulders_up: c.restore()
    c.save(); c.translate(0, HEAD_CY + head_drop - shoulders_up * .5); c.rotate(tilt)
    if v2: c.translate(0, -NECK2 + _DH); c.scale(_HS / wk * _HW * _HXC[0], _HS * _HE); lw = lw / _HS
    head = skia.Path(); head.addCircle(0, 0, R); hair = spec.get('hair', 'short')
    if key and abs(face) > .15:  # 3/4 view: the cheek and jaw bulge out on the side the face turns to
        a_ = min(1.0, abs(face)); thc = math.radians(38 if face > 0 else 142); head = skia.Path()
        for i in range(97):  # smooth radial bump: no seam between skull and cheek
            th = i / 96 * 2 * math.pi; dth = math.atan2(math.sin(th - thc), math.cos(th - thc))
            r_ = R * (1 + .1 * a_ * math.exp(-(dth / .62) ** 2)); (head.moveTo if i == 0 else head.lineTo)(r_ * math.cos(th), r_ * math.sin(th))
        head.close()
    if f4:  # face v4: a soft chin and jaw instead of a ball, the chin follows the turn
        a_ = min(1.0, abs(face)); thc = math.radians(38 if face > 0 else 142); thn = math.radians(90 - face * 28); head = skia.Path()
        for i in range(121):
            th = i / 120 * 2 * math.pi; dth = math.atan2(math.sin(th - thc), math.cos(th - thc)); dn = math.atan2(math.sin(th - thn), math.cos(th - thn))
            r_ = R * (1 + (.1 * a_ * math.exp(-(dth / .62) ** 2) if abs(face) > .15 else 0) + float(spec.get('chin', .085 if spec.get('lashes') else .11)) * math.exp(-(dn / .56) ** 2) - .035 * math.exp(-((abs(dn) - 1.0) / .38) ** 2)
                      - (float(spec.get('jaw', .07)) * math.exp(-((abs(dn) - .72) / .3) ** 2) if _REAL else 0.0))  # P13 real look: a narrower jaw under the cheekbones
            (head.moveTo if i == 0 else head.lineTo)(r_ * math.cos(th), r_ * math.sin(th))
        head.close()
        if _REAL:  # P13 (4. 12., Oehler 1927 / Loomis): crown -R, eyes at 0, brows -.2R, nose base +.4R, lips +.6R, chin +R - never below
            a_ = max(-1.0, min(1.0, face)); fx_ = a_ * 10; head = skia.Path(); head.moveTo(-R, 0)
            head.arcTo(skia.Rect(-R, -R, R, R), 180, 180, False)  # cranium
            head.cubicTo(R, 22, R * .95 - min(0, fx_), 42, R * .8 + fx_ * .4, 60)  # cheek down to the jaw angle
            head.cubicTo(R * .6 + fx_, 82, R * .3 + fx_, R * .98, fx_, R)  # jaw line to the chin
            head.cubicTo(-R * .3 + fx_, R * .98, -R * .6 + fx_, 82, -R * .8 + fx_ * .4, 60)
            head.cubicTo(-R * .95 - max(0, fx_), 42, -R, 22, -R, 0); head.close()
        if hair not in ('wavy', 'wavy_bun', 'long', 'braids') or (hair == 'wavy_bun' and spec.get('mia5')):  # ears (hidden under long hair; shown with the v5 up-do)
            for sx in (-1, 1):
                if abs(face) > .3 and sx == (1 if face > 0 else -1): continue
                exx = sx * (R - 6) - face * 14; er = skia.Path(); er.addOval(skia.Rect(exx - (11 if _REAL else 14), -20 if _REAL else -2, exx + (11 if _REAL else 14), 38 if _REAL else 40)); shape(c, er, spec['skin'], lw * .8)  # P13: ears from the brows to the nose base
                ei = skia.Path(); ei.moveTo(exx + sx * 2, 8); ei.quadTo(exx + sx * 9, 18, exx + sx * 1, 30); c.drawPath(ei, ink(lw * .4, shade(spec['skin_d'], .7)))
    if hair == 'bald':
        for sx in (-1, 1):
            tf = skia.Path(); tf.moveTo(sx * 84, -44)
            for (px, py) in ((112, -34), (98, -18), (118, -4), (100, 10), (112, 26), (86, 34)): tf.lineTo(sx * px, py)
            tf.close(); shape(c, tf, spec.get('hair_col', '#8A8A92'), lw * .8)
    if hair == 'curly':
        for i in range(11):
            a = math.radians(165 + i * 21); circ(c, (R + 4) * math.cos(a), (R + 4) * math.sin(a) + 6, 34, spec['hair_col'], lw * .8)
    if hair == 'wavy_bun' and spec.get('mia5') and spec.get('pony'): _pony5_back(c, R, spec['hair_col'], light, key, lw, sway, face)
    elif hair == 'wavy_bun' and spec.get('mia5'): _bun5_back(c, R, spec['hair_col'], light, key, lw, sway)
    elif hair in ('bun', 'wavy_bun'): circ(c, 0, -R - 26, 44, spec['hair_col'], lw)
    if hair == 'braids':  # two plaits behind the shoulders (little Mia, 25. 11. 2026)
        hc = spec['hair_col']
        for sx in (-1, 1):
            sw_ = 6 * math.sin(sway + sx)
            for k in range(5):
                yy = 6 + k * 34; xx = sx * (R - 2 + k * 3) + sw_ * k / 4
                oval(c, xx - 22, yy - 20, xx + 22, yy + 22, hc, lw * .8)
            ty = 6 + 5 * 34 - 6; tx = sx * (R + 13) + sw_
            circ(c, tx, ty, 11, spec.get('ribbon', '#E8485A'), lw * .6)
            tip = skia.Path(); tip.moveTo(tx - 14, ty + 6); tip.quadTo(tx, ty + 40, tx + 14, ty + 6); tip.close(); shape(c, tip, hc, lw * .7)
    if hair == 'messy' and not spec.get('leo5'):  # fluffy, slightly untidy hair (Leo): a cloud of locks behind the head
        mp = skia.Path(); fs = face * 10
        for i, (ang, rr, d) in enumerate(((178, 30, -4), (200, 40, 6), (224, 46, 16), (250, 50, 24), (276, 50, 26),
                                          (302, 48, 22), (326, 42, 12), (350, 34, 0), (8, 26, -8))):
            a_ = math.radians(ang + 2 * math.sin(sway + i)); mp.addCircle((R - 22 + d) * math.cos(a_) + fs, (R - 22 + d) * math.sin(a_) - 6, rr)
        mp = skia.Op(mp, skia.Path(), skia.PathOp.kUnion_PathOp); shape(c, mp, spec['hair_col'], lw)
        if key:
            c.save(); c.clipPath(mp, doAntiAlias=True); _cel(c, mp, shade(spec['hair_col'], .72), light * 22, -10, 230)
            if key['rim_a'] > 0: _cel(c, mp, key['rim'], -light * 7, 3, 255 * key['rim_a'], skia.BlendMode.kScreen)
            c.restore(); c.drawPath(mp, ink(lw))
    c.drawPath(head, fp(spec['skin'])); c.save(); c.clipPath(head, doAntiAlias=True)
    if key and f4:  # face v4 shading: soft-edged cel shadow hugging the jaw, warm bounce under the chin, lit-cheek glow
        sh_ = skia.Path(); sh_.addCircle(-light * 30, -10, R * 1.05); band = skia.Op(head, sh_, skia.PathOp.kDifference_PathOp)
        c.drawPath(band, fp(spec['skin_d'], 225, blur=1.6)); c.drawPath(band, fp('#D8705E', 34, blur=1.6))  # warm, slightly rosy core
        if _TT[0]:
            sh2 = skia.Path(); sh2.addCircle(-light * 14, -6, R * 1.02); core = skia.Op(head, sh2, skia.PathOp.kDifference_PathOp)
            if core is not None: c.drawPath(core, fp(shade(spec['skin_d'], .9), 210, blur=1.6))
        if not _REAL: c.drawOval(skia.Rect(-R * .55 - light * 10, R * .78, R * .55 - light * 10, R * 1.25), fp(shade(spec['skin'], 1.04), 70, blur=8))
        c.drawOval(skia.Rect(light * 44 - 26, -2, light * 44 + 26, 30), fp('#FFF6E8', 60, blur=9))
        c.drawOval(skia.Rect(light * 20 - 34, -R * .62, light * 20 + 34, -R * .3), fp('#FFF6E8', 45, blur=10))
        if _REAL:  # P13: face planes - shadow under the cheekbone and in the eye socket on the shadow side, temple shadow
            sd_ = -light if light else -1
            c.drawOval(skia.Rect(sd_ * 58 - 22 + face * 20, 30, sd_ * 58 + 22 + face * 20, 78), fp(spec['skin_d'], 150, blur=7))
            c.drawOval(skia.Rect(sd_ * 35 - 20 + face * 40, -22, sd_ * 35 + 20 + face * 40, 6), fp(spec['skin_d'], 110, blur=6))
            c.drawOval(skia.Rect(sd_ * 86 - 18, -60, sd_ * 86 + 18, 0), fp(spec['skin_d'], 120, blur=8))
        if _REAL and not spec.get('lashes') and spec.get('age') != 'child':  # P13: a man's stubble shadow on the jaw and upper lip
            st_ = skia.Path(); st_.addOval(skia.Rect(-R * .7 + face * 20, 46, R * .7 + face * 20, R * 1.05)); c.drawPath(st_, fp(spec.get('hair_col', '#2C2D29'), int(float(spec.get('stubble', .16)) * 255), blur=6))
    elif key:
        sh_ = skia.Path(); sh_.addCircle(-light * 24, -24, R * 1.04); band = skia.Op(head, sh_, skia.PathOp.kDifference_PathOp)
        c.drawPath(band, fp(spec['skin_d'], 210))
        if key['rim_a'] > 0: _cel(c, head, key['rim'], -light * 9, 3, 255 * key['rim_a'], skia.BlendMode.kScreen)
        if xtra.get('flush'): c.drawOval(skia.Rect(-R * .75, -R * .85, R * .75, -R * .2), fp('#E0505A', 60, blur=14))
    else:
        lit = skia.Path(head); lit.offset(light * 7, -17); c.drawPath(skia.Op(head, lit, skia.PathOp.kDifference_PathOp), fp(spec['skin_d']))
        if rim: rm = skia.Path(head); rm.offset(-light * 11, 4); c.drawPath(skia.Op(head, rm, skia.PathOp.kDifference_PathOp), fp(rim, 215))
    c.restore()
    if hair == 'slick':
        hp = skia.Path(); hp.moveTo(-R - 4, -4); hp.arcTo(skia.Rect(-R - 4, -R - 5, R + 4, R + 3), 181, 178, False); fs = face * 14
        hp.cubicTo(R - 6, -40, 56 + fs, -70, 4 + fs, -62); hp.cubicTo(-36 + fs, -58, -78, -44, -R - 4, -4); hp.close()
        shape(c, hp, spec['hair_col'], lw)
        shn = skia.Path(); shn.addArc(skia.Rect(-R + 20, -R + 14, R - 20, R - 14), 208 if light < 0 else 282, 50); c.drawPath(shn, ink(lw * 1.3, (92, 96, 122)))
    elif hair == 'wavy_bun' and spec.get('mia5'):
        c.drawPath(head, ink(lw)); _bun5_front(c, head, R, spec['hair_col'], spec['skin_d'], face * (26 if key else 16), light, key, lw, sway)
    elif hair == 'wavy' and spec.get('mia5'):
        c.drawPath(head, ink(lw)); _hair5_front(c, head, R, spec['hair_col'], spec['skin_d'], face * (26 if key else 16), light, key, lw)
    elif hair in ('wavy', 'wavy_bun', 'braids'):
        fs = face * (26 if key else 16); hc = spec['hair_col']; c.drawPath(head, ink(lw))
        for sx in (-1, 1):
            fh = skia.Path(); fh.moveTo(fs + sx * 3, -R + 2)
            fh.cubicTo(fs + sx * 40, -70, sx * (R - 26), -50, sx * (R - 14), 34)
            fh.cubicTo(sx * (R - 8), 52, sx * (R + 8), 50, sx * (R + 8), 30)
            fh.cubicTo(sx * (R + 12), -64, sx * 56, -R - 12, fs + sx * 3, -R + 2); fh.close()
            if key: _lock_lit(c, head, fh, hc, spec['skin_d'], sx, fs, R, light, key, lw)
            else: shape(c, fh, hc, lw)
        if hair == 'wavy' and spec.get('ribbon'): _kokarda(c, R, fs, spec['ribbon'], lw, sway, float(spec.get('ribbon_s', 1.0)))
    elif hair == 'messy' and spec.get('leo5'):
        c.drawPath(head, ink(lw)); _leo5_hair(c, head, R, spec['hair_col'], spec['skin_d'], face * (24 if key else 16), light, key, lw, sway)
    elif hair == 'messy':
        fs = face * 18; hc = spec['hair_col']; c.drawPath(head, ink(lw))
        cap = skia.Path(); cap.moveTo(-R - 2, 0); cap.arcTo(skia.Rect(-R - 4, -R - 6, R + 4, R + 4), 180, 180, False)
        cap.quadTo(R + 2, -30, R - 12, -26)  # right temple lock
        locks = [(62, -52), (30, -48), (-4, -54), (-38, -48), (-70, -40)]
        px = R - 14
        for (lx, ly) in locks:
            lx += fs; cap.quadTo((px + lx) / 2, ly - 34, lx, ly); cap.quadTo(lx - 6, ly - 8, lx - 2, ly - 16); px = lx
        cap.quadTo(-R + 4, -44, -R - 2, -6); cap.close()
        if key: _lock_lit(c, head, cap, hc, spec['skin_d'], 0, fs, R, light, key, lw, messy=True)
        else: shape(c, cap, hc, lw)
        for (x0, y0, x1, y1) in ((-46, -84, -24, -56), (4, -92, 18, -62), (48, -84, 58, -60)):
            st = skia.Path(); st.moveTo(x0 + fs, y0); st.quadTo(x0 + fs + 14, (y0 + y1) / 2, x1 + fs, y1); c.drawPath(st, ink(lw * .5, shade(hc, .68)))
    elif hair in ('side_part', 'crew', 'low_bun', 'waves'):  # adult rig hair (27. 11. 2026, Behind the Curtain refs)
        _hair_adult(c, R, face, hair, spec['hair_col'], lw, light, key)
    elif hair in ('short', 'bun', 'long', 'curly'):
        _hair_cap(c, R, face, spec['hair_col'], lw, -58 if hair != 'curly' else -66)
    if hair not in ('wavy', 'wavy_bun', 'messy', 'braids', 'side_part', 'crew', 'low_bun', 'waves'): c.drawPath(head, ink(lw))
    if hat == 'fedora':
        crown = skia.Path(); crown.moveTo(-R + 6, -56); crown.cubicTo(-R - 2, -R - 82, R + 2, -R - 82, R - 6, -56); crown.close()
        shape(c, crown, spec['hat_col'], lw); c.save(); c.clipPath(crown, doAntiAlias=True)
        c.drawRect(skia.Rect(-R, -86, R, -56), fp(spec['hat_band'])); c.drawLine(-R, -86, R, -86, ink(lw * .7)); c.restore()
        c.drawPath(crown, ink(lw)); oval(c, -R - 40, -70, R + 40, -40, spec['hat_col'], lw)
    elif hat == 'beret':  # 30. 11. (ep. 3, harcerze): soft dark-green beret, low on the forehead, pulled to one side (refs soda.rar 01/02)
        hc_ = spec.get('hat_col', '#3E4E36'); hc_ = '#3E4E36' if hc_ in ('#2E2E38', None) else hc_
        br = skia.Path(); br.moveTo(-R + 2, -R * .42); br.cubicTo(-R - 14, -R - 22, R * .55, -R - 40, R + 26, -R * .58); br.quadTo(R * .2, -R * .3, -R + 2, -R * .42); br.close(); shape(c, br, hc_, lw)
        c.drawLine(-R + 6, -R * .46, R + 10, -R * .56, ink(lw * .5, shade(hc_, .7))); line(c, 6, -R - 10, 9, -R - 24, 7, shade(hc_, .8))
    elif hat == 'beanie':  # 27. 11. 2026: knitted beanie with a folded rib band and a small pompom
        hc_ = spec['hat_col']; bn = skia.Path(); bn.moveTo(-R - 4, -30); bn.cubicTo(-R - 6, -R - 70, R + 6, -R - 70, R + 4, -30); bn.close(); shape(c, bn, hc_, lw)
        c.save(); c.clipPath(bn, doAntiAlias=True)
        for k in range(-5, 6): c.drawLine(k * 20, -R - 60, k * 20 + face * 8, -40, ink(lw * .35, shade(hc_, .8)))
        c.restore(); rb = skia.Path(); rb.addRRect(skia.RRect.MakeRectXY(skia.Rect(-R - 8, -62, R + 8, -24), 16, 16)); shape(c, rb, shade(hc_, .86), lw)
        for k in range(-7, 8): c.drawLine(k * 14, -58, k * 14, -28, ink(lw * .3, shade(hc_, .66)))
        circ(c, face * 10, -R - 58, 22, spec.get('pompom', '#F6EBD9'), lw * .7)
    elif hat == 'headscarf':  # adult rig: scarf over the hair, framing the face, knot under the chin
        hc_ = spec.get('hat_col', '#6E6A58'); fo = skia.Path(); fo.moveTo(-R - 14, 30)
        fo.cubicTo(-R - 22, -R - 10, -50, -R - 34, 0, -R - 34); fo.cubicTo(50, -R - 34, R + 22, -R - 10, R + 14, 30)
        fo.cubicTo(R + 6, 70, 40, R + 6, 0, R + 10); fo.cubicTo(-40, R + 6, -R - 6, 70, -R - 14, 30); fo.close()
        op_ = skia.Path(); op_.addOval(skia.Rect(-R * .8 + face * 14, -R * .66, R * .8 + face * 14, R * 1.04))
        sc_ = skia.Op(fo, op_, skia.PathOp.kDifference_PathOp); shape(c, sc_, hc_, lw)
        c.save(); c.clipPath(sc_, doAntiAlias=True)
        for k in range(-5, 6):
            for j in range(-6, 3): c.drawCircle(k * 26 + (j % 2) * 13, j * 24, 3.2, fp(shade(hc_, 1.3), 150))
        c.restore(); kn = skia.Path(); kn.moveTo(-14, R + 2); kn.lineTo(14, R + 2); kn.lineTo(24, R + 40); kn.lineTo(4, R + 30); kn.lineTo(-10, R + 44); kn.close(); shape(c, kn, hc_, lw * .7)
    elif hat == 'flatcap':  # adult rig: flat cap (older men, workers)
        hc_ = spec.get('hat_col', '#5A5446'); d = 1 if face >= 0 else -1
        cy_ = -14  # 1. 12. (refs mimika 01): the cap sits higher - the brows show under the peak and carry the face
        cr = skia.Path(); cr.moveTo(-R - 6, -44 + cy_); cr.cubicTo(-R - 4, -R - 30 + cy_, R + 10, -R - 34 + cy_, R + 8, -44 + cy_); cr.close(); shape(c, cr, hc_, lw)
        c.drawLine(-R - 2, -50 + cy_, R + 4, -50 + cy_, ink(lw * .4, shade(hc_, .7)))
        br = skia.Path(); br.addOval(skia.Rect(-R * .72 + face * 30, -56 + cy_, R * .72 + face * 30, -30 + cy_)); shape(c, br, shade(hc_, .86), lw * .8)
    elif hat == 'helmet':  # adult rig: plain steel helmet, no markings
        hc_ = spec.get('hat_col', '#5C6244')
        hm = skia.Path(); hm.moveTo(-R - 22, -14); hm.cubicTo(-R - 18, -R - 52, R + 18, -R - 52, R + 22, -14); hm.quadTo(0, -34, -R - 22, -14); hm.close(); shape(c, hm, hc_, lw)
        c.save(); c.clipPath(hm, doAntiAlias=True); c.drawOval(skia.Rect(-40 - light * 20, -R - 30, 10 - light * 20, -R + 6), fp(shade(hc_, 1.3), 80, blur=6)); c.restore()
    elif hat == 'pilotka':  # 27. 11. 2026 Behind the Curtain: Soviet side cap (pilotka), khaki, small red star at the front
        hc_ = spec.get('hat_col', '#7A7A52'); hc_ = '#7A7A52' if hc_ == '#2E2E38' else hc_; ht = R * .5
        c.save(); c.rotate(-7, 0, -50)
        pk = skia.Path(); pk.moveTo(-R + 2, -46); pk.lineTo(-R + 14, -46 - ht); pk.quadTo(-R * .4, -46 - ht - 10, face * 12, -46 - ht + 14)
        pk.quadTo(R * .4, -46 - ht - 10, R - 14, -46 - ht); pk.lineTo(R - 2, -46); pk.quadTo(0, -40, -R + 2, -46); pk.close(); shape(c, pk, hc_, lw)
        c.drawLine(-R + 8, -46 - ht * .45, R - 8, -46 - ht * .45, ink(lw * .45, shade(hc_, .72)))
        _star5(c, face * 30 - R * .28, -46 - ht * .22, 11, spec.get('star_col', '#B8392E')); c.restore()
    elif hat == 'tankcap':  # 27. 11. 2026: tanker's padded leather helmet (shlemofon), ear flaps, ribbed crown, no badge
        hc_ = spec.get('hat_col', '#2E2A26'); fo = skia.Path(); fo.moveTo(-R - 12, 46)
        fo.cubicTo(-R - 20, -R - 6, -50, -R - 30, 0, -R - 30); fo.cubicTo(50, -R - 30, R + 20, -R - 6, R + 12, 46)
        fo.lineTo(R - 14, 50); fo.quadTo(R - 4, -30, 0, -46); fo.quadTo(-R + 4, -30, -R + 14, 50); fo.close(); shape(c, fo, hc_, lw)
        c.save(); c.clipPath(fo, doAntiAlias=True)
        for xx in (-R * .5, 0, R * .5): c.drawLine(xx + face * 10, -R - 30, xx * .7 + face * 10, -46, ink(lw * .8, shade(hc_, 1.5)))
        c.restore(); circ(c, -R - 2, 20, 12, shade(hc_, 1.3), lw * .5); circ(c, R + 2, 20, 12, shade(hc_, 1.3), lw * .5)
    elif hat == 'peaked':  # adult rig: police / officer peaked cap, plain band, no badge
        hc_ = spec.get('hat_col', '#5E6650'); d = 1 if face >= 0 else -1
        cr = skia.Path(); cr.moveTo(-R - 4, -46); cr.lineTo(-R - 26, -R - 24); cr.quadTo(0, -R - 44, R + 26, -R - 24); cr.lineTo(R + 4, -46); cr.close(); shape(c, cr, hc_, lw)
        rect(c, -R - 2, -66, R + 2, -40, shade(hc_, .7), lw * .7, r=4)
        vz = skia.Path(); vz.addOval(skia.Rect(-R * .7 + face * 26, -48, R * .7 + face * 26, -24)); shape(c, vz, '#2A2824', lw * .7)
    elif hat == 'cap':
        cp = skia.Path(); cp.moveTo(-R - 2, -40); cp.arcTo(skia.Rect(-R - 2, -R - 10, R + 2, R), 182, 176, False); cp.close(); shape(c, cp, spec['hat_col'], lw)
        d = 1 if face >= 0 else -1; br = skia.Path(); br.moveTo(d * 10, -44); br.quadTo(d * (R + 70), -52, d * (R + 76), -30); br.lineTo(d * 10, -34); br.close(); shape(c, br, spec['hat_col'], lw)
    fx = face * 40; eyy = 0 if f4 else -6; EXS = (-35, 35) if f4 else (-30, 30)  # face v4: features re-laid for the chin
    for ex0 in EXS:
        ex = ex0 + fx; far = (face > 0 and ex0 > 0) or (face < 0 and ex0 < 0); sq = 1 - .3 * abs(face) if far else 1.0
        out = -1 if ex0 < 0 else 1
        bro_, btl_ = brow, brow_tilt
        if FA:
            sd_ = FA.get('side', 1) * (1 if ex0 < 0 else -1); bro_ = brow + FA.get('asym', 0.0) * (.55 if sd_ > 0 else -.3); btl_ = brow_tilt * (1 + .25 * FA.get('asym', 0.0) * sd_)
        if FA and f4:
            op_ = 0.0 if eyes == 'closed' else FA['open'] * (1 + .1 * FA.get('asym', 0.0) * sd_)
            _eye_adult(c, ex, eyy, sq, spec, lw, pupil, face, out, op_, FA.get('py', 0.0), XF.get('cheek', 0.0), XF.get('crow', 0.0))
        elif f4 and eyes in ('wide', 'dot', 'half'):
            if eyes == 'wide': _eye_v4(c, ex, eyy - 2, sq, spec, lw, pupil, face, out, lid=False, k=1.25); spec.get('rig') == 'adult' or _eye_wing(c, ex, eyy - 2, 13.5 * sq * 1.25, 17.5 * 1.25, out, spec, lw * .8)
            elif eyes == 'dot': _eye_v4(c, ex, eyy, sq, spec, lw, pupil, face, out)
            else:
                c.save(); c.clipRect(skia.Rect(ex - 26, eyy - 1, ex + 26, eyy + 26)); _eye_v4(c, ex, eyy, sq, spec, lw, pupil, face, out, lid=False); c.restore()
                lid = skia.Path(); lid.moveTo(ex - 14 * sq, eyy + 1); lid.quadTo(ex, eyy - 5, ex + 14 * sq, eyy + 1); c.drawPath(lid, ink(lw * 1.2))
                if spec.get('lashes'):  # heavy lid: the lashes droop at the outer corner instead of flicking up
                    for k_ in (0, 1): c.drawLine(ex + out * (11 + 4 * k_) * sq, eyy, ex + out * (17 + 5 * k_) * sq, eyy + 4 - 3 * k_, ink(lw * .5))
        elif eyes == 'wide' and v2:
            _eye_v2(c, ex, eyy - 2, sq, spec, lw, pupil, face, lid=False, k=1.3)
        elif eyes == 'wide':
            oval(c, ex - 17 * sq, eyy - 17, ex + 17 * sq, eyy + 17, '#FBFBF7', lw * .7)
            c.drawOval(skia.Rect(ex - 5.5 * sq + pupil * 6, eyy - 5.5, ex + 5.5 * sq + pupil * 6, eyy + 5.5), fp(INK))
        elif eyes == 'closed':
            e = skia.Path(); e.moveTo(ex - 11 * sq, eyy); e.quadTo(ex, eyy + 9, ex + 11 * sq, eyy); c.drawPath(e, ink(lw * .8))
        elif eyes == 'joy':  # laughing eyes: upward arcs
            e = skia.Path(); e.moveTo(ex - 13 * sq, eyy + 5); e.quadTo(ex, eyy - 13, ex + 13 * sq, eyy + 5); c.drawPath(e, ink(lw * .95))
        elif eyes == 'half' and v2:
            c.save(); c.clipRect(skia.Rect(ex - 24, eyy - 1, ex + 24, eyy + 24)); _eye_v2(c, ex, eyy, sq, spec, lw, pupil, face, lid=False); c.restore()
            lid = skia.Path(); lid.moveTo(ex - 13 * sq, eyy); lid.quadTo(ex, eyy - 4, ex + 13 * sq, eyy); c.drawPath(lid, ink(lw * 1.0))
        elif eyes == 'half':
            c.save(); c.clipRect(skia.Rect(ex - 20, eyy - 3, ex + 20, eyy + 20)); c.drawOval(skia.Rect(ex - 6.5 * sq, eyy - 9, ex + 6.5 * sq, eyy + 9), fp(INK)); c.restore()
            c.drawLine(ex - 13 * sq, eyy - 4, ex + 13 * sq, eyy - 4, ink(lw * .8))
        elif v2:
            _eye_v2(c, ex, eyy, sq, spec, lw, pupil, face)
        else:
            py = -4 if pupil < 0 and eyes == 'dot' and abs(pupil) > .5 else 0
            c.drawOval(skia.Rect(ex - 5.5 * sq, eyy - 8 + py, ex + 5.5 * sq, eyy + 8 + py), fp(INK)); c.drawCircle(ex + 1.5, eyy - 3 + py, 1.8, fp((255, 255, 255), 220))
        inner = 1 if ex0 < 0 else -1; by = eyy - 29 - bro_ * (12 if key else 9) - (5 if v2 else 0); bk = 10 if key else 7
        if f4:
            _brow_v4(c, ex, by + (13 if _REAL else -2), sq, out, btl_ * bk, spec, lw, not spec.get('lashes'))
        elif v2:  # soft curved brow in a darker hair colour
            b1 = (ex - 14 * sq, by + (brow_tilt * bk if inner < 0 else -brow_tilt * bk)); b2 = (ex + 14 * sq, by + (brow_tilt * bk if inner > 0 else -brow_tilt * bk))
            bp = skia.Path(); bp.moveTo(*b1); bp.quadTo(ex, min(b1[1], b2[1]) - 5, *b2)
            c.drawPath(bp, ink(lw * 1.05, shade(spec.get('hair_col', '#3A2A20'), .55)))
        else:
            c.drawLine(ex - 13 * sq, by + (brow_tilt * 7 if inner < 0 else -brow_tilt * 7), ex + 13 * sq, by + (brow_tilt * 7 if inner > 0 else -brow_tilt * 7), ink(lw * .78))
    if spec.get('lashes'):
        for ex0 in EXS:
            ex = ex0 + fx; far = (face > 0 and ex0 > 0) or (face < 0 and ex0 < 0); sq = 1 - .3 * abs(face) if far else 1.0
            out = -1 if ex0 < 0 else 1
            if FA and f4: continue
            if eyes == 'closed':
                for k in (0, 1): c.drawLine(ex + out * (4 + 6 * k) * sq, eyy + 6 - k * 2, ex + out * (9 + 7 * k) * sq, eyy + 14 - k, ink(lw * .55))
            elif eyes == 'joy':
                for k in (0, 1): c.drawLine(ex + out * (12 + 2 * k) * sq, eyy + 3 - 4 * k, ex + out * (20 + 2 * k) * sq, eyy - 3 - 6 * k, ink(lw * .5))
            elif eyes in ('dot', 'wide', 'half') and not f4:
                ox = (17 if eyes == 'wide' else 12 if v2 else 6) * sq; oy = eyy - (8 if eyes == 'wide' else (1 if eyes == 'half' else 9) if v2 else 3 if eyes == 'half' else 5)
                for k in (0, 1): c.drawLine(ex + out * ox, oy - k * 5, ex + out * (ox + 10 - 2 * k), oy - 5 - k * 7, ink(lw * .5))
        bl = spec.get('blush', '#F08C8C')
        for sx in ((-1, 1) if spec.get('rig') != 'adult' or xtra.get('blushing') else ()):  # adult rig: no cute cheeks
            bx = sx * 50 + face * 34
            if xtra.get('blushing'): c.drawOval(skia.Rect(bx - 24, 8, bx + 24, 32), fp(bl, 190, blur=2))
            elif f4: c.drawOval(skia.Rect(bx - 22 + sx * 5, 16, bx + 22 + sx * 5, 38), fp(bl, 105, blur=6))
            else: c.drawOval(skia.Rect(bx - 16, 14, bx + 16, 28), fp(bl, 110))
    if xtra.get('blushing'):  # embarrassed: little shy hatch lines on the cheeks
        for sx in (-1, 1):
            bx = sx * 50 + face * 34
            for k in (-1, 0, 1): c.drawLine(bx + k * 9 - 3, 24, bx + k * 9 + 4, 13, ink(lw * .4, '#C8505A'))
    if xtra.get('flush'):  # anger: flushed cheeks (the forehead flush is drawn under the hair)
        for sx in (-1, 1): bx = sx * 50 + face * 34; c.drawOval(skia.Rect(bx - 20, 12, bx + 20, 30), fp('#E06060', 130))
    if xtra.get('bags') or xtra.get('tears'):
        for ex0 in EXS:
            ex = ex0 + fx; far = (face > 0 and ex0 > 0) or (face < 0 and ex0 < 0); sq = 1 - .3 * abs(face) if far else 1.0
            if xtra.get('bags'):
                bg = skia.Path(); bg.moveTo(ex - 10 * sq, eyy + 19); bg.quadTo(ex, eyy + 25, ex + 10 * sq, eyy + 19); c.drawPath(bg, ink(lw * .45, shade(spec['skin_d'], .82)))
            if xtra.get('tears'):  # watery eyes: a glint on the lower lid and a small drop under the outer corner
                tg = skia.Path(); tg.moveTo(ex - 11 * sq, eyy + 12); tg.quadTo(ex, eyy + 18, ex + 11 * sq, eyy + 12); c.drawPath(tg, ink(lw * .55, '#BFE3F7'))
                tx_ = ex + (-14 if ex0 < 0 else 14) * sq; ty_ = eyy + 28; d_ = skia.Path(); d_.moveTo(tx_, ty_ - 10)
                d_.cubicTo(tx_ + 7, ty_ - 1, tx_ + 6, ty_ + 7, tx_, ty_ + 7); d_.cubicTo(tx_ - 6, ty_ + 7, tx_ - 7, ty_ - 1, tx_, ty_ - 10); d_.close(); shape(c, d_, '#A9D8F2', lw * .45)
    if spec.get('glasses'):
        for ex0 in EXS:
            ex = ex0 + fx; far = (face > 0 and ex0 > 0) or (face < 0 and ex0 < 0); sq = 1 - .3 * abs(face) if far else 1.0
            g = skia.Path(); g.addOval(skia.Rect(ex - 24 * sq, eyy - 24, ex + 24 * sq, eyy + 24)); c.drawPath(g, fp((225, 240, 255), 55)); c.drawPath(g, ink(lw * .7))
        c.drawLine(fx - 7, eyy - 3, fx + 7, eyy - 3, ink(lw * .7))
    mx, my = face * 34, ((60 if _REAL else 49) if f4 else 42)
    if f4 and not spec.get('lashes') and not xtra.get('blushing') and spec.get('rig') != 'adult':  # faint warm cheeks for everyone else too
        for sx in (-1, 1): bx = sx * 57 + face * 34; c.drawOval(skia.Rect(bx - 20, 18, bx + 20, 38), fp(spec.get('blush', '#E8907C'), 45, blur=7))
    if _REAL:  # P13: a real nose - bridge on the shadow side, a rounded tip, two wings, a soft shadow under it
        d = 1 if face >= 0 else -1; nx = face * 50; ny = 29; nc = shade(spec['skin_d'], .62); sd = -light if light else -1
        br_ = skia.Path(); br_.moveTo(nx + sd * 6, eyy - 6); br_.cubicTo(nx + sd * 9, ny - 18, nx + sd * 10, ny - 8, nx + sd * 9, ny); c.drawPath(br_, ink(lw * .5, nc))
        c.drawOval(skia.Rect(nx - 12, ny + 4, nx + 12, ny + 13), fp(spec['skin_d'], 120, blur=3))
        for sx in (-1, 1):
            wg = skia.Path(); wg.moveTo(nx + sx * 5, ny + 9); wg.quadTo(nx + sx * 14, ny + 9, nx + sx * 12, ny); c.drawPath(wg, ink(lw * .5, nc))
        tp = skia.Path(); tp.moveTo(nx - 6, ny + 8); tp.quadTo(nx, ny + 12, nx + 6, ny + 8); c.drawPath(tp, ink(lw * .45, nc))
        c.drawCircle(nx - sd * 3, ny + 1, 3.0, fp('#FFFFFF', 70, blur=1.5))
    elif f4:  # nose: short bridge line on the shadow side + a small nostril curve
        d = 1 if face >= 0 else -1; nx = face * 48; ny = 28; nc = shade(spec['skin_d'], .66)
        n_ = skia.Path(); n_.moveTo(nx - d * 3, ny - 16); n_.quadTo(nx - d * 6, ny - 4, nx - d * 4, ny + 3); c.drawPath(n_, ink(lw * .42, nc))
        n2 = skia.Path(); n2.moveTo(nx - d * 7, ny + 4); n2.quadTo(nx, ny + 9, nx + d * 7, ny + 3); c.drawPath(n2, ink(lw * .55, nc))
        c.drawCircle(nx + d * 3, ny - 4, 2.6, fp('#FFFFFF', 90, blur=1))
    elif v2:  # small nose: a soft hook turned with the face
        d = 1 if face >= 0 else -1; nx = face * 46; ny = 20
        n_ = skia.Path(); n_.moveTo(nx - d * 2, ny - 12); n_.quadTo(nx + d * 9, ny + 2, nx - d * 3, ny + 6); c.drawPath(n_, ink(lw * .6, shade(spec['skin_d'], .78)))
    if spec.get('beard'):
        bd = skia.Path(); bd.moveTo(-R + 6, 6); bd.quadTo(-R + 4, R - 4, mx, R + 18); bd.quadTo(R - 4, R - 4, R - 6, 6)
        bd.quadTo(R * .5, 40, mx + 26, 30); bd.quadTo(mx, 22, mx - 26, 30); bd.quadTo(-R * .5, 40, -R + 6, 6); bd.close()
        shape(c, bd, spec['hair_col'], lw * .8)
    if spec.get('moustache'):
        mu = skia.Path(); mu.moveTo(mx, my - 20)
        mu.cubicTo(mx - 12, my - 28, mx - 30, my - 22, mx - 40, my - 30); mu.cubicTo(mx - 30, my - 10, mx - 12, my - 12, mx, my - 15)
        mu.cubicTo(mx + 12, my - 12, mx + 30, my - 10, mx + 40, my - 30); mu.cubicTo(mx + 30, my - 22, mx + 12, my - 28, mx, my - 20); mu.close()
        c.drawPath(mu, fp(spec['hair_col']))
    if spec.get('rig') == 'adult' and XF:  # 1. 12.: the face lives - lines, wrinkles, flush (refs mimika 01-14)
        lc_ = shade(spec['skin_d'], .7)
        fh_ = XF.get('forehead', 0.0)
        if fh_ > .05:  # surprise / worry: two or three soft lines across the forehead, bent like the brows
            hl_ = {'crew': -76, 'side_part': -74, 'low_bun': -66, 'waves': -60, 'none': -95}.get(spec.get('hair'), -58) + 6  # stay under the hairline
            if spec.get('hat') and spec.get('hat') != 'none': hl_ = 0  # a hat covers the forehead: no lines
            by_ = eyy - 29 - brow * (12 if key else 9) - (5 if v2 else 0) - 2
            for k in range(3 if fh_ > .6 else 2):
                yy = by_ - 17 - k * 8; w_ = 22 - k * 3
                if yy < hl_: break
                f_ = skia.Path(); f_.moveTo(fx - w_, yy + 2 + brow_tilt * 2); f_.quadTo(fx, yy - 4 - brow_tilt * 3, fx + w_, yy + 2 + brow_tilt * 2); c.drawPath(f_, ink(lw * .4, lc_, int(210 * min(1.0, fh_))))
        if XF.get('knit', 0.0) > .05:  # anger: two short frown lines between the brows
            for sx in (-1, 1): c.drawLine(fx + sx * 5, eyy - 36, fx + sx * 3, eyy - 24, ink(lw * .45, lc_, int(220 * min(1.0, XF['knit']))))
        ln_ = XF.get('lines', 0.0)
        if ln_ > .05 and mouth in ('smile', 'beam', 'grin', 'shout', 'soft', 'open'):  # smile lines from the nose wings to the mouth corners
            wm = {'smile': 19, 'beam': 23, 'grin': 27, 'shout': 24, 'soft': 15, 'open': 22}[mouth]
            for sx in (-1, 1):
                p_ = skia.Path(); p_.moveTo(face * 48 + sx * 15, 30); p_.quadTo(mx + sx * (wm + 9), my - 12, mx + sx * (wm + 5), my + 6)
                c.drawPath(p_, ink(lw * .42, lc_, int(200 * min(1.0, ln_))))
        if XF.get('blush', 0.0) > .05:  # embarrassment: warm red cheeks
            for sx in (-1, 1): bx = sx * 52 + face * 30; c.drawOval(skia.Rect(bx - 22, 10, bx + 22, 34), fp('#E0605A', int(150 * min(1.0, XF['blush'])), blur=5))
        if XF.get('bags', 0.0) > .05:
            for ex0 in EXS:
                ex = ex0 + fx; bg = skia.Path(); bg.moveTo(ex - 10, eyy + 15); bg.quadTo(ex, eyy + 21, ex + 10, eyy + 15); c.drawPath(bg, ink(lw * .4, lc_, int(200 * min(1.0, XF['bags']))))
    if mouth == 'beam':  # 1. 12.: an open smile - the upper teeth show, no tongue (refs mimika 02-2, 07-2, 03-5)
        mp = skia.Path(); mp.moveTo(mx - 22, my - 4); mp.quadTo(mx, my + 1, mx + 22, my - 4); mp.cubicTo(mx + 17, my + 16, mx - 17, my + 16, mx - 22, my - 4); mp.close()
        c.drawPath(mp, fp('#5A1A1E')); c.save(); c.clipPath(mp, doAntiAlias=True); c.drawRect(skia.Rect(mx - 24, my - 6, mx + 24, my + 4), fp('#FAFAF4')); c.restore()
        c.drawPath(mp, ink(lw * .65)); mouth = None
    elif mouth == 'shout':  # 1. 12.: shouting - a wide open square-ish mouth, both rows of teeth, the corners pulled down (ref mimika 01-1)
        mp = skia.Path(); mp.moveTo(mx - 21, my - 4); mp.quadTo(mx, my - 10, mx + 21, my - 4); mp.lineTo(mx + 16, my + 24); mp.quadTo(mx, my + 30, mx - 16, my + 24); mp.close()
        c.drawPath(mp, fp('#4A1418')); c.save(); c.clipPath(mp, doAntiAlias=True)
        c.drawRect(skia.Rect(mx - 24, my - 12, mx + 24, my + 1), fp('#FAFAF4')); c.drawRect(skia.Rect(mx - 24, my + 21, mx + 24, my + 32), fp('#F2F0E6')); c.restore()
        c.drawPath(mp, ink(lw * .7)); mouth = None
    elif mouth == 'pressed':  # 1. 12.: holding the breath - lips pressed tight, the corners dimpled
        c.drawLine(mx - 10, my + 3, mx + 10, my + 3, ink(lw * 1.1))
        for sx in (-1, 1): c.drawLine(mx + sx * 12, my, mx + sx * 13, my + 6, ink(lw * .45))
        mouth = None
    _ma = (FA.get('masym', 0.0) * FA.get('side', 1)) if (FA and mouth not in ('open', 'mid', 'o', 'grin')) else 0.0  # one corner of the mouth sits higher (no mirror-perfect face)
    if _ma: c.save(); c.rotate(-7.0 * _ma, mx, my + 2)
    if f4 and mouth in ('smile', 'soft'):  # gentle closed smile: dark line, soft lower lip, corner ticks
        wd = 17 if mouth == 'smile' else 12; dp = 8 if mouth == 'smile' else 5; lc = spec.get('lips')
        if lc: c.drawOval(skia.Rect(mx - wd * .5, my + dp * .45, mx + wd * .5, my + dp * .45 + 8), fp(lc, 170, blur=1.2))
        m = skia.Path(); m.moveTo(mx - wd, my - 1); m.quadTo(mx, my + dp + 2, mx + wd, my - 1); c.drawPath(m, ink(lw * .62, shade(lc, .42) if lc else INK))
        for sx in (-1, 1): c.drawLine(mx + sx * wd, my - 1, mx + sx * (wd + 3), my - 5, ink(lw * .45, shade(lc, .42) if lc else INK))
    elif mouth == 'smile' and spec.get('lips'):
        m = skia.Path(); m.moveTo(mx - 15, my - 2); m.quadTo(mx, my + 3, mx + 15, my - 2); m.quadTo(mx, my + 15, mx - 15, my - 2); m.close()
        c.drawPath(m, fp(spec['lips'])); c.drawPath(m, ink(lw * .6))
    elif mouth == 'smile': m = skia.Path(); m.moveTo(mx - 17, my - 2); m.quadTo(mx, my + 13, mx + 17, my - 2); c.drawPath(m, ink(lw * .8))
    elif mouth == 'soft':  # small relaxed closed smile (calm, sleepy, relieved)
        m = skia.Path(); m.moveTo(mx - 12, my); m.quadTo(mx, my + 7, mx + 12, my); c.drawPath(m, ink(lw * .75, shade(spec['lips'], .7) if spec.get('lips') else INK))
    elif mouth == 'smirk':
        d = 1 if face >= 0 else -1; m = skia.Path(); m.moveTo(mx - 15 * d, my + 3); m.quadTo(mx + 4 * d, my + 12, mx + 20 * d, my - 6); c.drawPath(m, ink(lw * .8))
    elif mouth == 'flat' and _REAL:  # P13: a closed adult mouth - lip line with corners, lower lip shadow, philtrum
        m = skia.Path(); m.moveTo(mx - 18, my + 3); m.quadTo(mx - 7, my - 1, mx, my + 1); m.quadTo(mx + 7, my - 1, mx + 18, my + 3); c.drawPath(m, ink(lw * .7))
        c.drawOval(skia.Rect(mx - 11, my + 7, mx + 11, my + 14), fp(spec['skin_d'], 150, blur=2.5))
        c.drawLine(mx - 3, my - 16, mx - 2, my - 6, ink(lw * .3, shade(spec['skin_d'], .75)))
    elif mouth == 'flat': c.drawLine(mx - 12, my + 2, mx + 12, my + 2, ink(lw * .8))
    elif mouth == 'frown': m = skia.Path(); m.moveTo(mx - 14, my + 8); m.quadTo(mx, my - 4, mx + 14, my + 8); c.drawPath(m, ink(lw * .8))
    elif mouth == 'wavy':  # nervous / embarrassed wobbly mouth
        m = skia.Path(); m.moveTo(mx - 16, my + 4); m.quadTo(mx - 8, my - 3, mx, my + 3); m.quadTo(mx + 8, my + 9, mx + 16, my + 1); c.drawPath(m, ink(lw * .75))
    elif mouth == 'pout':  # thinking: small mouth pushed to one side
        d = 1 if face >= 0 else -1; m = skia.Path(); m.moveTo(mx + d * 2, my + 4); m.quadTo(mx + d * 10, my - 2, mx + d * 16, my + 3); c.drawPath(m, ink(lw * .75))
    elif mouth == 'grin':  # big laugh: wide open D-shape, teeth and tongue
        mp = skia.Path(); mp.moveTo(mx - 25, my - 6); mp.quadTo(mx, my - 1, mx + 25, my - 6); mp.cubicTo(mx + 22, my + 30, mx - 22, my + 30, mx - 25, my - 6); mp.close()
        c.drawPath(mp, fp('#5A1A1E')); c.save(); c.clipPath(mp, doAntiAlias=True)
        c.drawRect(skia.Rect(mx - 27, my - 8, mx + 27, my + 3), fp('#FAFAF4')); c.drawOval(skia.Rect(mx - 13, my + 11, mx + 13, my + 32), fp('#D05860')); c.restore()
        c.drawPath(mp, ink(lw * .7))
    elif mouth == 'o': oval(c, mx - 8, my - 9, mx + 8, my + 11, '#5A1A1E', lw * .7)
    elif mouth == 'mid': oval(c, mx - 12, my - 4, mx + 12, my + 10, '#5A1A1E', lw * .7)
    elif mouth == 'open':
        mp = skia.Path(); mp.moveTo(mx - 20, my - 5); mp.lineTo(mx + 20, my - 5); mp.cubicTo(mx + 19, my + 24, mx - 19, my + 24, mx - 20, my - 5); mp.close()
        c.drawPath(mp, fp('#5A1A1E')); c.save(); c.clipPath(mp, doAntiAlias=True)
        c.drawRect(skia.Rect(mx - 22, my - 6, mx + 22, my + 2), fp('#FAFAF4')); c.drawOval(skia.Rect(mx - 11, my + 9, mx + 11, my + 26), fp('#D05860')); c.restore()
        c.drawPath(mp, ink(lw * .7))
    if _ma: c.restore()
    if sparkle > 0:
        k = pop(sparkle) * (1 if sparkle < 1 else max(0, 2 - sparkle)); sx_, sy_ = mx + 26 * (1 if face >= 0 else -1), my - 8; st = skia.Path()
        for i in range(8):
            r_ = (20 if i % 2 == 0 else 5) * k; a = i * math.pi / 4; (st.moveTo if i == 0 else st.lineTo)(sx_ + r_ * math.cos(a), sy_ + r_ * math.sin(a))
        st.close(); c.drawPath(st, fp('#FFFFFF'))
    if front:
        c.restore()
        for (hx_, hy_, ang, m, skin, lw_, hs_), dy in front: _hand(c, hx_, hy_ + dy, ang, m, skin, lw_, key, hs_)
        c.save(); c.translate(0, HEAD_CY + head_drop - shoulders_up * .5); c.rotate(tilt)
        if v2: c.translate(0, -NECK2 + _DH); c.scale(_HS / wk * _HW * _HXC[0], _HS * _HE)
    if sweat >= 0:
        sx0, sy0 = (-1 if face > 0 else 1) * 62, -66 + 30 * (sweat % 1.0)
        d = skia.Path(); d.moveTo(sx0, sy0 - 19); d.cubicTo(sx0 + 12, sy0 - 3, sx0 + 11, sy0 + 10, sx0, sy0 + 10); d.cubicTo(sx0 - 11, sy0 + 10, sx0 - 12, sy0 - 3, sx0, sy0 - 19); d.close()
        shape(c, d, '#8FC8EE', lw * .7)
    c.restore()
    if _lay: c.restore()
    c.restore()


def _kokarda(c, R, fs, col, lw, sway=0.0, k=1.0):
    """1. 12. 2026 (ep. 3, Kasia): a big satin hair bow on the crown, a little to one side - the 1970s Polish girl's 'kokarda'."""
    cx, cy = fs * .5 + R * .4, -R + 2; tilt = -14 + 3 * math.sin(sway)
    c.save(); c.translate(cx, cy); c.rotate(tilt); c.scale(1.45 * k, 1.45 * k)  # k (2. 12., spec ribbon_s): a small bow for a grown woman
    dk = shade(col, .78)
    for sx in (-1, 1):  # two loops
        lp_ = skia.Path(); lp_.moveTo(0, 0)
        lp_.cubicTo(sx * 20, -34, sx * 62, -30, sx * 58, -2); lp_.cubicTo(sx * 60, 22, sx * 22, 26, 0, 0); lp_.close()
        shape(c, lp_, col, lw * .7)
        fold = skia.Path(); fold.moveTo(sx * 10, -4); fold.quadTo(sx * 34, -14, sx * 44, -4); c.drawPath(fold, ink(lw * .45, dk))
    for sx in (-1, 1):  # short tails
        t_ = skia.Path(); t_.moveTo(sx * 4, 6); t_.lineTo(sx * 22, 38); t_.lineTo(sx * 12, 34); t_.lineTo(sx * 4, 42); t_.close()
        shape(c, t_, dk, lw * .6)
    oval(c, -10, -10, 10, 10, shade(col, .9), lw * .6)
    c.restore()


def walk_legs(phase, stride=46, lift=20):  # v2 rigs scale these by 1.7 in draw_char  # legs=walk_legs((t-t0)*11) with bob=7*abs(sin(phase))
    a = math.sin(phase)
    return ((-10, a * stride, max(0, math.cos(phase)) * lift), (10, -a * stride, max(0, -math.cos(phase)) * lift))
