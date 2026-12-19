"""28. 11. 2026: "film": "orwo" - the look of a memory shot on East German ORWO colour reversal film (8 / 16 mm home movie).
Grain that moves every frame, a soft flicker of exposure, gate weave (the frame wanders by a pixel or two), lifted blacks
and low contrast, an earthy warm-green cast, softer edges, rare dust specks and a faint scratch. Used to tell the viewer
"this is the past / a memory" without a caption (flashback grammar: grading + grain + flicker).
story: "film_sections": [[shot_index, "orwo" | null], ...]  or a shot's own "film": "orwo" (null / "none" = clean).
"""
import math
import numpy as np

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None

_NOISE = {}
import os
FAST = os.environ.get("RM_FILM_FAST", "1") != "0"  # 29. 11.: uint8 + cached noise (orwo ~2x, paper ~6x faster, same look)


def _rng(f): return np.random.default_rng(1234567 + f * 7919)


def orwo(buf, f, strength=1.0):
    if FAST and buf.shape[2] == 4: return _orwo_fast(buf, f, strength)
    """buf: HxWx4 uint8 frame (in place). f: frame number (deterministic per frame)."""
    if cv2 is None: return
    H, W = buf.shape[:2]; r = _rng(f); s = float(strength)
    x = buf[..., :3].astype(np.float32)
    # low contrast, lifted blacks, earthy warm-green cast (B, G, R order is irrelevant for the grey parts; skia N32 is BGRA here)
    x = x * (1 - .11 * s) + 17 * s
    x[..., 0] *= 1 - .05 * s   # less blue
    x[..., 1] *= 1 + .005 * s   # a touch of green
    x[..., 2] *= 1 + .04 * s   # warm
    # flicker: exposure breathes from frame to frame (+-3 %)
    x *= 1 + .03 * s * (r.random() - .5) * 2
    # grain: luminance noise at half resolution, new every frame
    gh, gw = H // 2, W // 2
    g = r.normal(0, 7 * s, (gh, gw)).astype(np.float32)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    x += g[..., None]
    np.clip(x, 0, 255, out=x); out = x.astype(np.uint8)
    # gate weave: the whole frame wanders slowly by ~1-2 px (plus a tiny per-frame jitter)
    dx = 1.4 * s * math.sin(f * .21) + .5 * s * (r.random() - .5); dy = 1.0 * s * math.sin(f * .13 + 1.3) + .4 * s * (r.random() - .5)
    M = np.float32([[1.003, 0, dx - W * .0015], [0, 1.003, dy - H * .0015]])
    out = cv2.warpAffine(out, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    # softer, darker edges of the projected frame
    k = _NOISE.get(('vig', W, H))
    if k is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        k = np.clip(1.06 - .22 * d ** 2.2, .72, 1.0).astype(np.float32); _NOISE[('vig', W, H)] = k
    out = (out.astype(np.float32) * k[..., None]).astype(np.uint8)
    # dust specks (most frames none) and a faint vertical scratch now and then
    if r.random() < .22:
        for _ in range(int(r.integers(1, 4))):
            cx, cy = int(r.integers(0, W)), int(r.integers(0, H)); rad = int(r.integers(1, 4) * max(1, W // 1280))
            col = (20, 20, 20) if r.random() < .7 else (230, 230, 220)
            cv2.circle(out, (cx, cy), rad, col, -1, lineType=cv2.LINE_AA)
    if (f // 9) % 7 == 3:
        sx = int((math.sin(f * .07) * .35 + .5) * W); cv2.line(out, (sx, 0), (sx + 3, H), (200, 200, 195), 1, lineType=cv2.LINE_AA)
    buf[..., :3] = out


def paper(buf, f, strength=1.0):
    if FAST and buf.shape[2] == 4: return _paper_fast(buf, f, strength)
    """28. 11.: hand-made feel - a paper tooth that 'boils': soft luminance texture, redrawn every 3rd frame (on threes),
    over a fixed fibre pattern. Very subtle (about +-2 % brightness); for shots without the ORWO look."""
    if cv2 is None: return
    H, W = buf.shape[:2]; key = ('fib', W, H)
    if key not in _NOISE:
        r0 = np.random.default_rng(77); g = r0.normal(0, 1, (H // 3, W // 3)).astype(np.float32)
        g = cv2.GaussianBlur(g, (0, 0), 1.2); _NOISE[key] = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    r = _rng(f // 3); b = r.normal(0, 1, (H // 6, W // 6)).astype(np.float32); b = cv2.GaussianBlur(b, (0, 0), 1.0)
    tex = _NOISE[key] * 2.2 + cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR) * 3.0
    x = buf[..., :3].astype(np.float32) + (tex * float(strength))[..., None]
    np.clip(x, 0, 255, out=x); buf[..., :3] = x.astype(np.uint8)


def look_of(shot):
    sp = shot.spec
    if "film" in sp: return sp["film"] if sp["film"] not in (None, "none", False) else None
    st = shot.tl.story if hasattr(shot.tl, "story") else {}; m = st.get("film"); k = shot.sh.get("k", 0)
    for (i0, mm) in st.get("film_sections", []):
        if k >= i0: m = mm
    return m if m not in (None, "none", False) else None


# ---- 29. 11. fast paths (speed research): same look, uint8 maths, grain/boil textures cached
_C = {}


def _pm(g):  # float noise -> (pos, neg) uint8 3-channel for saturating add/subtract
    pos = np.clip(np.rint(g), 0, 255).astype(np.uint8); neg = np.clip(np.rint(-g), 0, 255).astype(np.uint8)
    return cv2.merge([pos, pos, pos]), cv2.merge([neg, neg, neg])

def _orwo_fast(buf, f, strength=1.0):
    H, W = buf.shape[:2]; r = _rng(f); s = float(strength)
    fl = 1 + .03 * s * (r.random() - .5) * 2
    k = ('lut', round(s, 3), round(fl, 5))
    v = np.arange(256, dtype=np.float32) * (1 - .11 * s) + 17 * s
    lut = np.stack([np.clip(v * m * fl, 0, 255) for m in (1 - .05 * s, 1 + .005 * s, 1 + .04 * s)], 1)  # B, G, R (native BGRA)
    x = cv2.LUT(cv2.cvtColor(buf, cv2.COLOR_BGRA2BGR), np.rint(lut).astype(np.uint8).reshape(256, 1, 3))
    gk = ('g', f % 48, round(s, 3), W, H)  # 48 grain frames cycle (1.6 s), regenerated per process
    if gk not in _C:
        if len([q for q in _C if q[0] == 'g']) > 64: [_C.pop(q) for q in [q for q in _C if q[0] == 'g'][:16]]
        g = np.random.default_rng(99 + f % 48).normal(0, 7 * s, (H // 2, W // 2)).astype(np.float32)
        _C[gk] = _pm(g)
    pos, neg = _C[gk]
    pos = cv2.resize(pos, (W, H), interpolation=cv2.INTER_LINEAR); neg = cv2.resize(neg, (W, H), interpolation=cv2.INTER_LINEAR)
    x = cv2.subtract(cv2.add(x, pos), neg)
    dx = 1.4 * s * math.sin(f * .21) + .5 * s * (r.random() - .5); dy = 1.0 * s * math.sin(f * .13 + 1.3) + .4 * s * (r.random() - .5)
    M = np.float32([[1.003, 0, dx - W * .0015], [0, 1.003, dy - H * .0015]])
    x = cv2.warpAffine(x, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    vk = ('vig', W, H)
    if vk not in _C:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        kk = np.clip(1.06 - .22 * d ** 2.2, .72, 1.0); m = np.rint(kk * 255).astype(np.uint8); _C[vk] = cv2.merge([m, m, m])
    x = cv2.multiply(x, _C[vk], scale=1 / 255)
    if r.random() < .22:
        for _ in range(int(r.integers(1, 4))):
            cx, cy = int(r.integers(0, W)), int(r.integers(0, H)); rad = int(r.integers(1, 4) * max(1, W // 1280))
            col = (20, 20, 20) if r.random() < .7 else (230, 230, 220)
            cv2.circle(x, (cx, cy), rad, col, -1, lineType=cv2.LINE_AA)
    if (f // 9) % 7 == 3:
        sx = int((math.sin(f * .07) * .35 + .5) * W); cv2.line(x, (sx, 0), (sx + 3, H), (200, 200, 195), 1, lineType=cv2.LINE_AA)
    cv2.cvtColor(x, cv2.COLOR_BGR2BGRA, dst=buf)

def _paper_fast(buf, f, strength=1.0):
    H, W = buf.shape[:2]; key = ('fib', W, H)
    if key not in _C:
        r0 = np.random.default_rng(77); g = r0.normal(0, 1, (H // 3, W // 3)).astype(np.float32)
        g = cv2.GaussianBlur(g, (0, 0), 1.2); _C[key] = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    bk = ('boil', f // 3, round(float(strength), 3), W, H)
    if bk not in _C:
        [_C.pop(q) for q in [q for q in _C if q[0] == 'boil']]
        r = _rng(f // 3); b = r.normal(0, 1, (H // 6, W // 6)).astype(np.float32); b = cv2.GaussianBlur(b, (0, 0), 1.0)
        tex = (_C[key] * 2.2 + cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR) * 3.0) * float(strength)
        pos = np.clip(np.rint(tex), 0, 255).astype(np.uint8); neg = np.clip(np.rint(-tex), 0, 255).astype(np.uint8)
        a = np.full((H, W), 0, np.uint8); _C[bk] = (cv2.merge([pos, pos, pos, a]), cv2.merge([neg, neg, neg, a]))
    pos, neg = _C[bk]
    cv2.subtract(cv2.add(buf, pos, dst=buf), neg, dst=buf)
