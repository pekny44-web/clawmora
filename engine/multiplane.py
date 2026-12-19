"""3. 12. 2026 (P5): multiplane sets - the far plane (sky, the view through a window, the far skyline) moves slower than
the room when the camera moves. Skill kamera-strih-efekty par. 3: "never move a scene as one flat plate".

Planes of a world shot:  far (this module, parallax k, default .4)  ->  room + figures (camera 1.0)
                         ->  foreground overlay "fg" (depth.py, 1.6).
Turned on by story or shot "multiplane": true | number (k, 0.2-0.9) | false.

How the far plane is found (no set has to be redrawn):
- prepare() draws the set a second time onto a KeyCanvas (a proxy of the skia canvas). The sky helpers call sky_hit(c):
  inside a window (a clip smaller than ~70 % of the plate) the far region closes by itself at the c.restore() that ends
  the clip - everything drawn there (sky, the tenement opposite, the city view) is painted in the key colour.
- Outdoor sets mark the end of their far content with far_end(c) (after sky + far houses). A set without far_end has no
  far plane outdoors (plan says so); windows still work.
- far alpha = how close a pixel of the key pass is to the key colour (soft, so grain / haze on top do not cut holes).
- far image = the finished (lit) plate, extended past the far region by push-pull fill, so a moved far plane never
  shows a hole at the window edge.
- Per frame the far plane is moved relative to the shot's own middle camera: at the middle frame the picture is exactly
  the old one (stills / contact sheets do not change), toward the ends the far plane lags the room by (1 - k).
"""
import numpy as np, skia

KEY = (255, 0, 255)  # symmetric -> the same in RGBA and BGRA
K_DEFAULT = .4  # 3. 12. user: "a bit stronger" (was .55)
T0, T1 = 50.0, 120.0  # distance to the key colour: <= T0 fully far, >= T1 not far
AUTO_CLIP = .7  # an open far region closes at restore only inside a clip smaller than this share of the plate


class KeyCanvas:
    """Forwards everything to the real canvas; restore() closes an open window-sized far region (paints the key)."""
    def __init__(self, real, plate_wh):
        self._c = real; self._open = []; self._pa = float(plate_wh[0] * plate_wh[1]); self.hits = 0

    def __getattr__(self, n): return getattr(self._c, n)

    def _key(self):
        self._c.drawPaint(skia.Paint(Color=skia.Color(*KEY), BlendMode=skia.BlendMode.kSrc)); self.hits += 1

    def sky_hit(self):
        b = self._c.getDeviceClipBounds(); a = max(0, b.width()) * max(0, b.height())
        if a < AUTO_CLIP * self._pa: self._open.append(self._c.getSaveCount())

    def restore(self):
        n = self._c.getSaveCount()
        while self._open and n - 1 < self._open[-1]:
            self._open.pop(); self._key()
        return self._c.restore()

    def restoreToCount(self, k):
        while self._c.getSaveCount() > max(1, k): self.restore()


def sky_hit(c):
    """Called by every sky helper (sets.sky, curtain_sets._sky, ...). No-op on a normal canvas."""
    if isinstance(c, KeyCanvas): c.sky_hit()


def far_end(c):
    """Outdoor sets: everything drawn so far (inside the current clip) is the far plane. No-op on a normal canvas."""
    if isinstance(c, KeyCanvas): c._key()


def is_key(c): return isinstance(c, KeyCanvas)


def k_of(shot):
    st = shot.tl.story if hasattr(shot.tl, "story") else {}
    v = shot.spec.get("multiplane", st.get("multiplane", False))
    if v is False or v is None: return None
    k = K_DEFAULT if v is True else float(v)
    return min(.9, max(.2, k))


def alpha_of(key_rgb):
    d = np.sqrt(((key_rgb.astype(np.float32) - np.array(KEY, np.float32)) ** 2).sum(-1))
    return np.clip((T1 - d) / (T1 - T0), 0, 1)


GAP = 160  # design px: narrow gaps (a mullion, a lamp cord, the lace band) are bridged line by line, not blurred


def _bridge(rgb, known, axis):
    """for every row (axis 1) / column (axis 0): straight-line colour across gaps up to GAP between two known pixels,
    so the cornice of the house opposite continues behind a window bar instead of turning into a grey smudge."""
    R = rgb if axis == 1 else rgb.transpose(1, 0, 2); K = known if axis == 1 else known.T
    out = R.copy(); got = K.copy(); xs = np.arange(R.shape[1])
    for y in np.flatnonzero(K.any(1) & ~K.all(1)):
        k = np.flatnonzero(K[y])
        if len(k) < 2: continue
        gaps = np.flatnonzero(np.diff(k) > 1)
        for g in gaps:
            a, b = k[g], k[g + 1]
            if b - a - 1 > GAP: continue
            t = (xs[a + 1:b] - a) / (b - a)
            out[y, a + 1:b] = R[y, a] * (1 - t)[:, None] + R[y, b] * t[:, None]; got[y, a + 1:b] = True
        a0, b0 = k[0], k[-1]  # past the outer edges: the edge colour continues (the far plane lags by at most MAX_SHIFT)
        e0 = max(0, a0 - GAP // 2); out[y, e0:a0] = R[y, a0]; got[y, e0:a0] = True
        e1 = min(R.shape[1], b0 + 1 + GAP // 2); out[y, b0 + 1:e1] = R[y, b0]; got[y, b0 + 1:e1] = True
    return (out, got) if axis == 1 else (out.transpose(1, 0, 2), got.T)


def fill(rgb, a):
    """bridge narrow gaps, then push-pull: colour where a > 0 spreads into the rest (smoothly), so the far plane has no
    edge when it moves."""
    import cv2
    kn = a > .5
    if kn.any():
        rgb, k1 = _bridge(rgb, kn, 1); rgb, k2 = _bridge(rgb, k1, 0); a = np.maximum(a, k2.astype(np.float32))
    c = rgb * a[..., None]; w = a.copy(); lv = []
    while min(w.shape) > 6:
        lv.append((c, w)); h_, w_ = w.shape
        c = cv2.resize(c, ((w_ + 1) // 2, (h_ + 1) // 2), interpolation=cv2.INTER_AREA)
        w = cv2.resize(w, ((w_ + 1) // 2, (h_ + 1) // 2), interpolation=cv2.INTER_AREA)
    est = c / np.maximum(w, 1e-4)[..., None]
    for (cl, wl) in reversed(lv):
        up = cv2.resize(est, (wl.shape[1], wl.shape[0]), interpolation=cv2.INTER_LINEAR)
        wn = np.clip(wl * 4, 0, 1)[..., None]  # a coarse-level weight is an average: trust it once a quarter is covered
        est = np.where(wn > 0, (cl / np.maximum(wl, 1e-4)[..., None]) * wn + up * (1 - wn), up)
    return est


MAX_SHIFT = 60.0  # 3. 12. user: stronger (was 40); design px: the most the far plane may lag the room anywhere on screen (more shows the filled edge)


def _lag(cam, fc, pts):
    z, fx, fy = cam; zf, fxf, fyf = fc; m = 0.0
    for (sx, sy) in pts:  # a screen point -> the world point under the room camera -> where the far camera puts it
        px, py = (sx - 960) / z + fx, (sy - 540) / z + fy
        m = max(m, abs((px - fxf) * zf + 960 - sx), abs((py - fyf) * zf + 540 - sy))
    return m


def far_cam(cam, ref, k, max_shift=MAX_SHIFT, pts=((0, 0), (1920, 0), (0, 1080), (1920, 1080), (960, 540))):
    """camera of the far plane: the room camera's change from the reference (middle of the shot) scaled by k;
    the lag is capped at max_shift design px (pts = where on screen it is measured, e.g. the window corners)."""
    z, fx, fy = cam; z0, fx0, fy0 = ref
    fc = (z0 + (z - z0) * k, fx0 + (fx - fx0) * k, fy0 + (fy - fy0) * k)
    lag = _lag(cam, fc, pts)
    if lag > max_shift:
        s = max_shift / lag; fc = (z + (fc[0] - z) * s, fx + (fc[1] - fx) * s, fy + (fc[2] - fy) * s)
    return fc


def same(a, b): return abs(a[0] - b[0]) < 1e-5 and abs(a[1] - b[1]) < .01 and abs(a[2] - b[2]) < .01
