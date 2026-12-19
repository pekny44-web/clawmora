"""Behind the Curtain colour style (27. 11. 2026): one story-level switch for a faded period look.
story.json: "look": "period" (+ optional "accent": "red" | "yellow" | "orange" | "green" | "blue" | "#hex", "film_grain": 1.0, "fade": 1.0).
- every colour is desaturated toward the muted grey / beige / olive palette, except the accent hue (default red: flag, tram, neckerchief),
  which keeps its colour -> one warm accent per video for the central image;
- faded blacks and whites (old print), a slight warm-olive tint;
- moving film grain (6 cycled noise frames, cheap).
A shot can opt out with "look": "none" (e.g. a modern-day epilogue). Old stories without "look" are unchanged."""
import os
import numpy as np
import cv2
from .kit import OW, OH, BGR
from . import render as RND
from . import skia_fx as SFX

HUES = dict(red=0, orange=14, yellow=26, green=55, blue=108)  # OpenCV hue 0..179
_NOISE = {}


def _hue(v):
    if isinstance(v, str) and v.startswith('#') and len(v) == 7:
        px = np.uint8([[[int(v[5:7], 16), int(v[3:5], 16), int(v[1:3], 16)]]]); return int(cv2.cvtColor(px, cv2.COLOR_BGR2HSV)[0, 0, 0])
    return HUES.get(v, 0)


def _noise(i, amt):
    key = (i % 6, round(amt, 2))
    if key not in _NOISE:
        r = np.random.default_rng(100 + key[0]); h, w = OH // 2, OW // 2
        n = cv2.resize(r.normal(0, 3.6 * amt, (h, w)).astype(np.float32), (OW, OH), interpolation=cv2.INTER_LINEAR)
        n = n + cv2.resize(r.normal(0, 2.0 * amt, (OH // 4, OW // 4)).astype(np.float32), (OW, OH), interpolation=cv2.INTER_LINEAR)
        pos = np.clip(n, 0, 255).astype(np.uint8); neg = np.clip(-n, 0, 255).astype(np.uint8)
        _NOISE[key] = (cv2.merge([pos, pos, pos]), cv2.merge([neg, neg, neg]))
    return _NOISE[key]


_CNT = [0]
_SL = {}


def _sat_lut(ah, base=.66):
    """Hue -> saturation factor (x255): accent hue keeps ~100 %, everything else `base` (~66 %; story "period_sat")."""
    if (ah, base) not in _SL:
        h = np.arange(256, dtype=np.float32); d = np.abs(h - ah); d = np.minimum(d, 180 - d)
        keep = np.clip(1.0 - (d - 7.0) / 9.0, 0, 1)  # 1 inside the accent hue band, soft edge
        _SL[(ah, base)] = np.clip(255 * (base + (1 - base) * keep), 0, 255).astype(np.uint8)
    return _SL[(ah, base)]


def period(buf, accent='red', fade=1.0, grain=1.0, sat=.66, tint=True):
    """In place on the RGBA/BGRA frame buffer."""
    x = cv2.cvtColor(buf, cv2.COLOR_BGRA2BGR if BGR else cv2.COLOR_RGBA2RGB)
    hsv = cv2.cvtColor(x, cv2.COLOR_BGR2HSV if BGR else cv2.COLOR_RGB2HSV)
    hh, ss, vv = cv2.split(hsv); ss = cv2.multiply(ss, cv2.LUT(hh, _sat_lut(_hue(accent), sat)), scale=1 / 255)  # sat * factor(hue)
    hsv = cv2.merge([hh, ss, vv])
    x = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR if BGR else cv2.COLOR_HSV2RGB)
    lo, hi = 12 * fade, 255 - 14 * fade  # faded print: lifted blacks, softer whites
    tint = (np.float32([.93, .985, 1.0]) if BGR else np.float32([1.0, .985, .93])) if tint else np.float32([1.0, 1.0, 1.0])  # warm-olive
    lut = np.stack([np.clip(lo + np.arange(256) * (hi - lo) / 255 * k, 0, 255) for k in tint], 1).astype(np.uint8)
    x = cv2.LUT(x, lut.reshape(256, 1, 3))
    if grain > 0:
        pos, neg = _noise(_CNT[0], grain); _CNT[0] += 1; x = cv2.subtract(cv2.add(x, pos), neg)
    cv2.cvtColor(x, cv2.COLOR_BGR2BGRA if BGR else cv2.COLOR_RGB2RGBA, dst=buf)


_ofin = RND.finish


def bright_on(st=None):
    """8. 12. (user: "mnohem jasnější, barevnější všechno"): the bright palette is the default for every story. story "palette":
    "period" or RM_PALETTE_OLD=1 = the old muted look."""
    return os.environ.get('RM_PALETTE_OLD') != '1' and (st or {}).get('palette', 'bright') != 'period'


_BL = {}


def _bright_luts():
    if 's' not in _BL:
        a = np.arange(256, dtype=np.float32) / 255.0
        # saturation: x1.3 overall and the dull colours (beige, olive, grey-green walls) lifted most (vibrance), greys stay grey
        _BL['s'] = np.clip(255 * np.minimum(1.0, a * 1.3 + .55 * a * (1 - a) ** 2), 0, 255).astype(np.uint8)
        # value: gamma .82 (mid-tones up ~10 %, blacks stay black, whites stay white)
        _BL['v'] = np.clip(255 * a ** .82, 0, 255).astype(np.uint8)
    return _BL['s'], _BL['v']


def bright(buf):
    """In place: brighter mid-tones, more colour (vibrance), hues unchanged."""
    x = cv2.cvtColor(buf, cv2.COLOR_BGRA2BGR if BGR else cv2.COLOR_RGBA2RGB)
    hsv = cv2.cvtColor(x, cv2.COLOR_BGR2HSV if BGR else cv2.COLOR_RGB2HSV)
    hh, ss, vv = cv2.split(hsv); ls, lv = _bright_luts()
    hsv = cv2.merge([hh, cv2.LUT(ss, ls), cv2.LUT(vv, lv)])
    x = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR if BGR else cv2.COLOR_HSV2RGB)
    cv2.cvtColor(x, cv2.COLOR_BGR2BGRA if BGR else cv2.COLOR_RGB2RGBA, dst=buf)


def finish(buf, *a, **kw):
    sh = SFX._ST.get('shot')
    st = sh.tl.story if sh is not None else {}
    br = sh is not None and bright_on(st)
    if br and 'vig' in kw: kw['vig'] = kw['vig'] * .5  # 8. 12.: half the vignette (darker corners read as gloom)
    _ofin(buf, *a, **kw)
    if sh is None: return
    lk = sh.spec.get('look', st.get('look'))
    if lk == 'period':
        if br:  # 8. 12.: the period look keeps its grain and a light fade, no desaturation, no olive tint
            period(buf, sh.spec.get('accent', st.get('accent', 'red')), .35 * float(st.get('fade', 1.0)), float(st.get('film_grain', 1.0)), 1.0, tint=False)
        else:
            period(buf, sh.spec.get('accent', st.get('accent', 'red')), float(st.get('fade', 1.0)), float(st.get('film_grain', 1.0)),
                   .66 if os.environ.get('RM_ESTATE_GREY') == '1' else float(st.get('period_sat', .66)))  # 29. 11.: "period_sat" .8 = less grey (episodes from ep. 3 on)
    from . import filmlook as _FL
    if br and lk != 'none' and _FL.look_of(sh) != 'orwo': bright(buf)  # a flashback on ORWO film keeps its own faded look


RND.finish = finish
