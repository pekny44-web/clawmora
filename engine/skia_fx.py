"""Skia effects (Mental Tips, 24. 11. 2026): hand-drawn line boil, pencil hatching in shadows, "past" colour grades,
dream ripple, real soft shadows. Everything is off by default: old story.json files render exactly as before.

1. Line boil - story or shot: "boil": true | number (wobble in px, default 1.6) | false.
   Every ink outline drawn per frame (characters, props, world overlays) gets a slight hand-drawn wobble that changes
   8x per second, like hand-made animation drawn "on twos". Cached backgrounds, text and screen overlays stay still.
   Off by default because it changes the channel look; use it for a whole video (story) or for flashback/dream shots.
2. Hatching - story or shot: "hatch": true | number (strength 0-1, default .55) | {"strength": .55, "angle": 45, "gap": 11}.
   Fine pencil lines in the dark parts of lamp-lit rooms (only where the set has a light map: dusk / night / lights).
   Baked into the cached background once per shot: no render cost.
3. Past grades - "grade": "past" (warm sepia, old photo) or "faded" (washed-out, low colour; memories, history).
   Work everywhere a grade works (shot "grade", "grade_sections"). For the "How Did People Actually ___?" format.
4. Dream ripple - any shot: "ripple": "in" | "out" | {"at": "word", "dur": 1.6, "amp": 14}.
   The picture ripples like water: "in" = the shot starts rippled and settles (into a dream / memory, ~1.4 s),
   "out" = it starts rippling at the end (out of a dream), {"at": ...} = a ripple swelling and fading around the word.
   Captions stay sharp. Costs ~0.1 s per rippled frame.
5. Soft shadows - automatic: the polaroid ending and props that use soft_shadow get a real blurred shadow
   (analytic round-rect blur) instead of three stacked rectangles. Story "soft_shadows": false restores the old look.
"""
import math
import numpy as np, skia
from .kit import *
from . import kit as KIT
from . import shots as SHM
from . import render as RND
from . import props as PRP

_ST = {}          # per-frame state: shot, t
_BOIL = {'dev': 0.0, 'seed': 0}
_PE = {}


# ---------------------------------------------------------------- helpers
def _opt(shot, key, default=None):
    """Shot value wins, else story value."""
    if key in shot.spec: return shot.spec[key]
    return shot.tl.story.get(key, default)


def _cue(shot, at, default=0.0):
    if at is None: return shot.t0 + default
    try: return shot.cue(at, default)
    except Exception: return shot.t0 + default


# ---------------------------------------------------------------- 1. line boil
def boil_dev(shot):
    b = _opt(shot, "boil", False)
    if b is True: return 1.6
    if isinstance(b, (int, float)) and not isinstance(b, bool): return max(0.0, min(float(b), 4.0))
    return 0.0


def _boil_effect():
    k = (round(_BOIL['dev'], 2), _BOIL['seed'])
    pe = _PE.get(k)
    if pe is None:
        if len(_PE) > 64: _PE.clear()
        pe = skia.PathEffect.MakeCompose(skia.CornerPathEffect.Make(6), skia.DiscretePathEffect.Make(16, _BOIL['dev'], _BOIL['seed']))
        _PE[k] = pe
    return pe


_oink = KIT.ink


def ink(w=LW, v=INK, a=255):
    p = _oink(w, v, a)
    if _BOIL['dev'] > 0 and w >= 2.5: p.setPathEffect(_boil_effect())
    return p


def _install_ink():
    """Every module did `from .kit import *`, so swap the ink name in each of them."""
    import sys
    for name, mod in list(sys.modules.items()):
        if name.startswith(__package__ + ".") and getattr(mod, "ink", None) is _oink: mod.ink = ink
    KIT.ink = ink


_olabel = KIT.label


def label(c, *a, **kw):  # text never boils (letters would melt)
    d = _BOIL['dev']; _BOIL['dev'] = 0.0
    try: return _olabel(c, *a, **kw)
    finally: _BOIL['dev'] = d


def _install_label():
    import sys
    for name, mod in list(sys.modules.items()):
        if name.startswith(__package__ + ".") and getattr(mod, "label", None) is _olabel: mod.label = label
    KIT.label = label


# ---------------------------------------------------------------- 2. hatching (baked into the background)
def hatch_opts(shot):
    h = _opt(shot, "hatch", False)
    if not h: return None
    o = dict(strength=.55, angle=45, gap=11)
    if isinstance(h, dict): o.update(h)
    elif isinstance(h, (int, float)) and not isinstance(h, bool): o['strength'] = float(h)
    return o


_HP = {}


def _hatch_pattern(h, w, angle, gap):
    """Two layers of anti-aliased pencil lines (main + lighter cross lines), slightly broken like a real pencil."""
    k = (h, w, angle, gap)
    if k not in _HP:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); out = np.zeros((h, w), np.float32)
        rng = np.random.default_rng(11); nz = rng.random((h // 64 + 2, w // 64 + 2)).astype(np.float32)
        nz = np.kron(nz, np.ones((64, 64), np.float32))[:h, :w]                      # coarse pencil pressure
        for ang, g, wd, a in ((angle, gap, 1.5, 1.0), (angle + 90, gap * 1.7, 1.1, .55)):
            r = math.radians(ang); d = xx * math.cos(r) + yy * math.sin(r)
            m = np.abs((d % g) - g / 2); line = np.clip(wd / 2 + .5 - (g / 2 - m), 0, 1)  # distance to the nearest line
            out = np.maximum(out, line * a)
        _HP[k] = out * (.65 + .35 * nz)
        if len(_HP) > 4: _HP.pop(next(iter(_HP)))
    return _HP[k]


def hatch_bg(shot, a, m):
    """a = background RGBA (in place), m = light map (multiply; 255 = full light)."""
    o = hatch_opts(shot)
    if not o: return
    H_, W_ = a.shape[:2]; pat = _hatch_pattern(H_, W_, float(o['angle']), float(o['gap']))
    dark = 1.0 - m[..., :3].astype(np.float32).mean(2) / 255.0               # 0 lit .. 1 dark
    wgt = np.clip((dark - .22) / .45, 0, 1); wgt *= pat; wgt *= float(o['strength']) * .7
    x = a[..., :3].astype(np.float32); ink_ = np.array((34, 30, 40), np.float32)
    if BGR: ink_ = ink_[::-1]
    x += (ink_ - x) * wgt[..., None]; a[..., :3] = np.clip(x, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- 3. past grades (colour mixing before the LUT grade)
MIX = dict(past=dict(sat=.18, tint=(1.10, 1.0, .80)), faded=dict(sat=.45, tint=(1.0, 1.0, 1.0)))
# 28. 11.: colour script for Behind the Curtain chapters (grade_sections): hope -> washed -> cold -> rain -> archive
MIX.update(hope=dict(sat=.9, tint=(1.06, 1.0, .90)), washed=dict(sat=.55, tint=(1.03, 1.0, .94)), cold=dict(sat=.6, tint=(.95, .98, 1.05)),
           rain=dict(sat=.40, tint=(.90, .96, 1.08)), archive=dict(sat=.28, tint=(1.03, 1.03, 1.03)),
           festive=dict(sat=1.45, tint=(1.02, 1.0, .97)))  # 1. 12. (ep. 3, user: 'still too grey'): saturated holiday colours, no lift
for _n, _g in dict(hope=((1.03, 1.0, .95), (.02, .015, .0), .96), washed=((1.0, 1.0, .98), (.05, .05, .05), .86), cold=((.97, 1.0, 1.04), (.03, .035, .05), .92),
                   rain=((.95, .99, 1.05), (.04, .045, .06), .9), archive=((1.04, 1.04, 1.04), (.06, .06, .06), 1.04),
                   festive=((1.02, 1.0, .985), (.0, .0, .0), 1.06)).items():
    KIT.GRADES.setdefault(_n, _g)
KIT.GRADES.setdefault('past', ((1.06, .99, .86), (.05, .035, .01), .86))
KIT.GRADES.setdefault('faded', ((1.0, 1.0, 1.0), (.06, .06, .065), .82))
_CF = {}


def _mix_filter(name):
    if name not in _CF:
        o = MIX[name]; s = o['sat']; lr, lg, lb = .2126, .7152, .0722; tr, tg, tb = o['tint']
        rows = []
        for ch, tn in ((0, tr), (1, tg), (2, tb)):
            row = [lr * (1 - s), lg * (1 - s), lb * (1 - s)]; row[ch] += s
            rows += [v * tn for v in row] + [0, 0]
        rows += [0, 0, 0, 1, 0]
        _CF[name] = skia.ColorFilters.Matrix(rows)
    return _CF[name]


def mix_grade(buf, name):
    s = skia.Surface(buf, colorType=N32, alphaType=skia.kPremul_AlphaType); img = s.makeImageSnapshot()
    p = skia.Paint(); p.setColorFilter(_mix_filter(name)); p.setBlendMode(skia.BlendMode.kSrc)
    s.getCanvas().drawImage(img, 0, 0, skia.SamplingOptions(), p)


# ---------------------------------------------------------------- 4. dream ripple
_RIP_SRC = """
uniform shader img; uniform float amp; uniform float ph; uniform float2 res;
half4 main(float2 p){
  float dx = amp * sin(p.y / 46.0 + ph) + amp * .35 * sin(p.y / 13.0 - ph * 1.7);
  float dy = amp * .45 * sin(p.x / 71.0 + ph * .8);
  float2 q = clamp(p + float2(dx, dy), float2(0.5), res - 0.5);
  half4 c = img.eval(q);
  return half4(c.rgb + half3(amp / 260.0), 1);
}"""
_RIP = {}


def ripple_amount(shot, t):
    r = shot.spec.get("ripple")
    if not r: return 0.0
    if r is True: r = {"mode": "in"}  # 11. 12.: "ripple": true is a flag (references/story-format.md lists ripple with the flags) - same as "in"
    elif r == "in": r = {"mode": "in"}
    elif r == "out": r = {"mode": "out"}
    if not isinstance(r, dict): return 0.0  # any other invalid value: plan already warns (names_lint in tools.py) - never crash the render
    amp = float(r.get("amp", 14)); dur = float(r.get("dur", 1.4 if r.get("mode") else 1.6)); mode = r.get("mode")
    if mode == "in":
        k = (t - shot.t0) / dur
        return amp * (1 - min(max(k, 0), 1)) ** 2 if k < 1 else 0.0
    if mode == "out":
        k = (shot.t1 - t) / dur
        return amp * (1 - min(max(k, 0), 1)) ** 2 if k < 1 else 0.0
    c0 = _cue(shot, r.get("at"), .3); k = (t - c0) / dur
    return amp * math.sin(math.pi * k) if 0 <= k <= 1 else 0.0


def ripple(buf, amp, t):
    if 'eff' not in _RIP: _RIP['eff'] = skia.RuntimeEffect.MakeForShader(_RIP_SRC)
    s = skia.Surface(buf, colorType=N32, alphaType=skia.kPremul_AlphaType); img = s.makeImageSnapshot()
    b = skia.RuntimeEffectBuilder(_RIP['eff']); b.setChild('img', img.makeShader(skia.SamplingOptions(skia.FilterMode.kLinear)))
    b.setUniform('amp', float(amp * OS)); b.setUniform('ph', float(t * 5.0)); b.setUniform('res', skia.V2(buf.shape[1], buf.shape[0]))
    p = skia.Paint(); p.setShader(b.makeShader()); p.setBlendMode(skia.BlendMode.kSrc); s.getCanvas().drawPaint(p)


# ---------------------------------------------------------------- 5. soft shadows
def blur_shadow(c, rect, r=14, sigma=14, alpha=70, dx=0, dy=0, v=(40, 28, 8)):
    p = fp(v, alpha); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(rect.left() + dx, rect.top() + dy, rect.right() + dx, rect.bottom() + dy), r, r), p)


def _soft_on():
    sh = _ST.get('shot')
    return sh is None or sh.tl.story.get("soft_shadows", True) is not False


_osoft = PRP.soft_shadow


def soft_shadow(c, x0, y0, x1, y1):
    if not _soft_on(): return _osoft(c, x0, y0, x1, y1)
    blur_shadow(c, skia.Rect(x0, y0, x1, y1), r=16, sigma=11, alpha=62, dy=6)


# ---------------------------------------------------------------- install
def _install():
    if getattr(RND.draw_frame, '_skfx', False): return
    _install_ink(); _install_label()
    PRP.soft_shadow = soft_shadow
    import sys
    for name, mod in list(sys.modules.items()):
        if name.startswith(__package__ + ".") and getattr(mod, "soft_shadow", None) is _osoft: mod.soft_shadow = soft_shadow
    SHM.HOOKS['bg_lit'] = hatch_bg

    od = RND.draw_frame

    def draw_frame(shot, fr_, f, whip_in, whip_out):
        t = f / FPS; _ST['shot'] = shot; _ST['t'] = t
        _BOIL['dev'] = boil_dev(shot) / (2.4 if shot.kind == 'closeup' else 1.0); _BOIL['seed'] = int(t * 8)  # same wobble on screen
        try: return od(shot, fr_, f, whip_in, whip_out)
        finally: _ST.clear(); _BOIL['dev'] = 0.0
    draw_frame._skfx = True; RND.draw_frame = draw_frame

    osc = SHM.Shot.screen

    def screen(self, c, t):  # screen overlays (labels, cards, captions, polaroid frame) never boil
        _BOIL['dev'] = 0.0; osc(self, c, t)
    SHM.Shot.screen = screen

    ofin = RND.finish

    def finish(buf, *a, **kw):
        g = kw.get('grade'); sh = _ST.get('shot')
        if g in MIX: mix_grade(buf, g)
        ofin(buf, *a, **kw)
        if sh is not None and sh.spec.get("ripple"):
            am = ripple_amount(sh, _ST['t'])
            if am > .3: ripple(buf, am, _ST['t'])
    RND.finish = finish


_install()
