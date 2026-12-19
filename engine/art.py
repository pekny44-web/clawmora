"""4. 12. 2026 (P9): the `art` shot - an illustrated film shot: a plate (finished illustration of a place), cut-out figures
and things placed by their real height, layers that move against each other with the camera, light and weather on top.

    {"kind": "art", "s": [3, 5], "set": "kitchen_night", "time": "night",
     "items": [{"id": "anna_sit", "x": 820, "ground_y": 900, "h_m": 1.15, "face": "R", "depth": "mid"}],
     "fg": [{"id": "fence_fg", "par": 1.6}], "plate_par": 1.0,
     "glows": [{"x": 1300, "y": 560, "r": 260, "color": "#E9A23B", "a": .5, "flicker": .25}],
     "cam": {"move": null}, "warm": "radio"}

Assets live in P/art/ (and optionally in a shared library folder: story "art_lib" or env RM_ART_LIB) with an `assets.json`
(see references/art.md). What an art shot does NOT do: animate a figure inside its picture, make depth out of one flat
picture, change a pose (that is a cut to another picture).

Scale: a figure of real height h_m standing with its feet at design-pixel row y is (y - horizon) / cam_h * h_m px tall
(ground-plane perspective, the camera at cam_h = 1.6 m by default). `horizon` is stored per plate, or computed from one
reference object in the plate: ref {"y": feet row, "px": its pixel height, "h_m": its real height}.
"""
import json, math, os
import numpy as np, skia, cv2
from .kit import *
from . import shots as SH
from .shots import Shot, PADX, PADY, colr

CAM_H = 1.6
_REG = {}
_IMG = {}


# ---------------------------------------------------------------- registry
def art_dirs(story=None, P=None):
    """Folders searched for assets, project first, then the shared library."""
    if P is None:
        from .render import _G
        P = _G.get("P"); story = story or _G.get("story")
    out = []
    if P: out.append(os.path.join(P, "art"))
    lib = (story or {}).get("art_lib") or os.environ.get("RM_ART_LIB")
    if lib: out.append(os.path.abspath(os.path.expanduser(lib)))
    return [d for d in out if os.path.isdir(d)]


def registry(story=None, P=None):
    """{kind: {id: entry}} merged from all folders (project overrides library); every entry gets "_dir"."""
    ds = art_dirs(story, P); key = tuple(ds) + tuple(os.path.getmtime(os.path.join(d, "assets.json")) if os.path.exists(os.path.join(d, "assets.json")) else 0 for d in ds)
    if key in _REG: return _REG[key]
    reg = {"sets": {}, "cast": {}, "fg": {}, "archive": {}, "layers": {}}
    for d in reversed(ds):  # library first, the project overrides
        f = os.path.join(d, "assets.json")
        if not os.path.exists(f): continue
        j = json.load(open(f, encoding="utf-8"))
        for k in reg:
            for i, e in (j.get(k) or {}).items(): reg[k][i] = dict(e, _dir=d, _id=i)
    _REG[key] = reg; return reg


def find(kind, i, story=None, P=None): return registry(story, P)[kind].get(i)


def file_of(e): return os.path.join(e["_dir"], e["file"]) if e and e.get("file") else None


def horizon_of(e):
    """The horizon row (design px) of a plate entry, or None when the plate has no scale."""
    if e is None: return None
    if e.get("horizon") is not None: return float(e["horizon"])
    r = e.get("ref")
    if r and r.get("px") and r.get("h_m") and r.get("y") is not None: return float(r["y"]) - float(e.get("cam_h", CAM_H)) * float(r["px"]) / float(r["h_m"])
    return None


def px_per_m(e, y):
    """Pixels per metre on the ground line y of a plate (None = no scale)."""
    hz = horizon_of(e)
    if hz is None: return None
    return max(1.0, (float(y) - hz) / float(e.get("cam_h", CAM_H)))


# ---------------------------------------------------------------- images
def _bgra(a):
    """cv2 BGR(A) uint8 -> the kit's native premultiplied array (BGR order is what skia-python on little endian wants)."""
    if a.ndim == 2: a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGR)
    if a.shape[2] == 3: a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    al = a[..., 3:4].astype(np.uint16); out = a.copy()
    out[..., :3] = ((a[..., :3].astype(np.uint16) * al + 127) // 255).astype(np.uint8)
    if not BGR: out[..., :3] = out[..., 2::-1]
    return out


def load_image(path, need_alpha=False):
    key = (path, os.path.getmtime(path))
    if key in _IMG: return _IMG[key]
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if a is None: raise FileNotFoundError(path)
    if need_alpha and (a.ndim < 3 or a.shape[2] < 4): raise ValueError(f"{path} has no alpha channel (not cut out): run `python3 -m engine ingest <P>`")
    h, w = a.shape[:2]; im = np_image(_bgra(a)); _IMG[key] = (im, w, h); return _IMG[key]


SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


# ---------------------------------------------------------------- the shot
DEPTH_RANK = {"back": 0, "far": 0, "mid": 1, "near": 2, "front": 3}


class ArtShot(Shot):
    kind = "art"; vig = .45

    def __init__(self, *a):
        super().__init__(*a)
        sp = self.spec; self.time_word = sp.get("time", "day"); self.time = SH.TIME_ALIAS.get(self.time_word, self.time_word)
        if self.time not in ("night", "dusk", "day"): self.time = "day"
        self.night = self.time == "night"; self.dark_ok = False; self.drift = False
        self.story = self.tl.story if hasattr(self.tl, "story") else {}
        self.reg = registry(self.story); self.k = self.sh.get("k", 0)
        self.setname = sp.get("set"); self.plate = self.reg["sets"].get(self.setname)
        self.layers = [dict(l) for l in sp.get("layers", [])]
        for l in self.layers:
            l["_e"] = self.reg["layers"].get(l.get("id")) or self.reg["sets"].get(l.get("id"))
            if l["_e"] is None: self.tl.warn.append(f"shot {self.k}: art layer '{l.get('id')}' is not in assets.json")
        if self.plate is None and self.layers and not self.setname:  # a composed place: the scale comes from the shot's own horizon row
            self.plate = {"horizon": float(sp.get("horizon", 540)), "_composed": True, "_dir": ""}; self.setname = "composed"
        elif self.plate is not None and sp.get("horizon") is not None: self.plate = dict(self.plate, horizon=float(sp["horizon"]))
        if self.plate is None: self.tl.warn.append(f"shot {self.k}: art plate '{self.setname}' is not in assets.json (a placeholder is drawn)")
        self.items = []
        for n, it in enumerate(sp.get("items", [])):
            it = dict(it); e = self.reg["cast"].get(it.get("id"))
            if e is None and not it.get("code"): self.tl.warn.append(f"shot {self.k}: art item '{it.get('id')}' is not in assets.json (a placeholder is drawn)")
            it["_e"] = e; it["_n"] = n
            it["t_in"] = self.cue(it["at"], 0.0) if it.get("at") is not None else self.t0
            it["t_out"] = self.cue(it["until"], 0.0) if it.get("until") is not None else None
            mv = it.get("move")
            if isinstance(mv, dict):
                it["_mv"] = dict(t=self.cue(mv.get("at"), 0.0) if mv.get("at") is not None else self.t0, dur=float(mv.get("dur", max(.5, self.t1 - self.t0))),
                                 x=float(mv.get("to_x", it.get("x", 960))), y=float(mv.get("to_y", it.get("ground_y", 960))), ease=mv.get("ease", "inout"))
            self.items.append(it)
        self.fgs = []
        for f in sp.get("fg", []):
            f = dict(f); f["_e"] = self.reg["fg"].get(f.get("id"))
            if f["_e"] is None: self.tl.warn.append(f"shot {self.k}: art foreground '{f.get('id')}' is not in assets.json")
            self.fgs.append(f)
        self.glows = [dict(g, t=self.cue(g.get("at"), 0.0) if g.get("at") is not None else self.t0) for g in sp.get("glows", [])]
        for g in self.glows:
            if g.get("at") is not None: self.events.append(("pop", g["t"]))
        self.setup_chars()
        self.plate_par = float(sp.get("plate_par", 1.0))
        if "vig" in sp: self.vig = float(sp["vig"])
        self.info = {}

    # -- P12 (4. 12. 2026): code-drawn rig characters on the plate ("chars", same fields as in a wide shot)
    #    {"id": cast id, "x": feet x, "ground_y": feet row (design px), "h_m": 1.75, "depth": "mid", "par": 1.0, ...walk, acts, beats...}
    #    The scale comes from the plate: 680 px at s 1 is a 1.7 m adult, so s = h_m * px_per_m(ground_y) / 680. "s" overrides (plan notes it).
    RIG_PX_17 = 680.0

    def char_s(self, d, gy):
        if d.get("s") is not None: return float(d["s"]), "manual"
        hm = float(d.get("h_m") or (self.cast.get(d["id"], {}) or {}).get("h_m") or 1.7)
        ppm = px_per_m(self.plate, gy) if self.plate is not None else None
        if ppm is None: return 1.0, "none"
        from .kit import fig_px
        return hm * ppm / fig_px(self.cast.get(d["id"])), "plate"

    def setup_chars(self):
        from .shots import Actor
        chars = self.spec.get("chars", [])
        for n, d in enumerate(chars):
            d = dict(d)
            if d.get("id") not in self.cast: self.tl.warn.append(f"shot {self.k}: art char '{d.get('id')}' is not in the cast"); continue
            from . import depthwalk as _DW; d = _DW.prepare(d)  # 7. 12. night: "to_y" / "to_x" = walk into depth
            gy = float(d.get("ground_y", d.get("y", 960))); s, how = self.char_s(d, gy)
            if how == "none": self.tl.warn.append(f"shot {self.k}: char '{d['id']}' has no scale (plate '{self.setname}' has no horizon / ref): drawn at s 1")
            x = float(d.get("x", 960)); face = d.get("face", .7 if x < 960 else -.7)
            d.pop("y", None); d["s"] = s
            a = Actor(self, d, x, gy, s, face); a.art = dict(depth=d.get("depth", "mid"), par=float(d.get("par", 1.0)), n=1000 + n, how=how)
            self.actors.append(a)
            if d.get("enter") or d.get("walk") or d.get("acts"): self.events.append(("steps", self.t0))
        if self.actors and self.spec.get("interact"): self.setup_interactions()
        for a in self.actors:
            for (tm, _, d_) in a.moves: self.events.append(("steps_n", (tm, d_)))

    def key_light(self, x, y):
        """Rig light on a plate: from the nearest glow, else "light": {"dir": -1 | 1, "src": "#hex"} (default: from the left, soft day light)."""
        if not self.char_light(): return None
        L = self.spec.get("light") or {}; d = L.get("dir"); src = L.get("src")
        if d is None and self.glows:
            g = min(self.glows, key=lambda g: math.hypot(float(g.get("x", 960)) - x, float(g.get("y", 540)) - y))
            d = -1 if float(g.get("x", 960)) < x else 1; src = src or colr(g.get("color"), '#E9A23B')
        d = -1 if d is None else (1 if float(d) > 0 else -1)
        rimc, ra = self.TIME_RIM.get(self.time, self.TIME_RIM['day'])
        if src is None: src = '#FFF0D8' if self.time == 'day' else ('#FFC79E' if self.time == 'dusk' else '#9FB0D0')
        return dict(dir=d, src=src, rim=rimc, rim_a=ra * float(self.spec.get("rim", self.tl.story.get("rim", 1.0))),
                    two_tone=self.spec.get("two_tone", self.tl.story.get("two_tone", True)) is not False,
                    outline=float(self.spec.get("outline", self.tl.story.get("outline", 2.4)) or 0))

    def draw_actor(self, c, a, t):
        dx, dy = self.layer_shift(t, a.art["par"])
        if dx or dy: c.save(); c.translate(dx, dy); a.draw(c, t); c.restore()
        else: a.draw(c, t)

    # -- scale of an item at ground row y
    def item_px(self, it, y):
        e = it["_e"]
        if it.get("px_h"): return float(it["px_h"])
        hm = float(it.get("h_m") or (e or {}).get("h_m") or 0)
        ppm = px_per_m(self.plate, y)
        if not hm or ppm is None: return None
        return hm * ppm

    def light_on(self): return False
    def extra_lights(self): return []
    def default_zoom(self): return 1.0  # static is the default; a move needs a reason (cam.move / cam.zoom)

    # -- plate
    def build_bg(self, c):
        # weather: an art plate is outdoors unless "outdoor": false (then rain would need window rectangles, which a plate has not)
        self.info = {"outdoor": bool(self.spec.get("outdoor", True)), "floor": float(self.spec.get("floor_y", (self.plate or {}).get("floor_y", 1000)))}
        if self.plate is not None and self.plate.get("_composed"): c.drawRect(skia.Rect(-PADX, -PADY, W + PADX, H + PADY), skia.Paint(Color=skia.Color(120, 126, 132))); return
        if self.plate is None or not os.path.exists(file_of(self.plate) or ""):
            from .animatic import _placeholder_set
            _placeholder_set(self.setname or "plate")(c, {}); return
        im, w, h = load_image(file_of(self.plate))
        fl = skia.Paint(AntiAlias=True, ImageFilter=skia.ImageFilters.Blur(18, 18))
        c.drawImageRect(im, skia.Rect(0, 0, w, h), skia.Rect(-PADX - 60, -PADY - 60, W + PADX + 60, H + PADY + 60), SAMP, fl)  # margin: a blurred, stretched copy
        ar = w / h
        if self.plate.get("panorama") and ar > W / H:  # P10: a wide plate is not cropped: height fits the frame, the camera / view_x pans over it
            dw = H * ar; x0 = (W - dw) / 2 - float(self.spec.get("view_x", 0)); c.drawImageRect(im, skia.Rect(0, 0, w, h), skia.Rect(x0, 0, x0 + dw, H), SAMP); return
        sw, sh = (w, w / (W / H)) if ar < W / H else (h * (W / H), h)  # cover-crop to 16:9
        c.drawImageRect(im, skia.Rect((w - sw) / 2, (h - sh) / 2, (w + sw) / 2, (h + sh) / 2), skia.Rect(0, 0, W, H), SAMP)

    # -- camera: parallax of a layer with factor k, relative to the camera of the middle frame
    def _u(self, t): return (t * FPS - self.f0) / max(self.f1 - self.f0 - 1, 1)

    def layer_shift(self, t, k):
        if abs(k - 1.0) < 1e-6: return 0.0, 0.0
        if not hasattr(self, "_ref"): self._ref = self.camera(.5)
        z, fx, fy, _ = self.camera(max(0.0, min(1.0, self._u(t)))); _, fx0, fy0, _ = self._ref
        return -(k - 1.0) * (fx - fx0), -(k - 1.0) * (fy - fy0)

    def item_pos(self, it, t):
        x, y = float(it.get("x", 960)), float(it.get("ground_y", it.get("y", 960))); mv = it.get("_mv")
        if mv:
            u = K(t, mv["t"], mv["dur"]); e = {"inout": ease, "linear": lambda q: q, "out": lambda q: 1 - (1 - q) ** 2, "in": lambda q: q * q}.get(mv["ease"], ease)(u)
            x, y = lerp(x, mv["x"], e), lerp(y, mv["y"], e)
        return x, y

    def draw_item(self, c, it, t):
        if t < it["t_in"] or (it["t_out"] is not None and t >= it["t_out"]): return
        x, y = self.item_pos(it, t); e = it["_e"]; ph = self.item_px(it, y)
        dx, dy = self.layer_shift(t, float(it.get("par", 1.0))); x += dx; y += dy
        a = K(t, it["t_in"], .35) if it.get("fade", it.get("at") is not None) else 1.0
        if it["t_out"] is not None: a = min(a, 1 - K(t, it["t_out"] - .35, .35)) if t >= it["t_out"] - .35 else a
        if it.get("code"):  # P14 (5. 12. 2026): code-drawn prop placed by real size (engine/art_props.py)
            from .art_props import CODE
            ppm = px_per_m(self.plate, self.item_pos(it, t)[1]); fn_ = CODE.get(it["code"])
            if fn_ is None or ppm is None:
                if not getattr(self, "_nowarn_code", False): self.tl.warn.append(f"shot {self.k}: code item '{it['code']}' " + ("unknown" if fn_ is None else "has no scale (plate has no horizon / ref)")); self._nowarn_code = True
                return
            fn_(c, self, it, t, x, y, ppm, a); return
        if ph is None:  # no scale: a dashed placeholder of 300 px so the shot is still readable
            ph = 300.0; self.tl.warn.append(f"shot {self.k}: item '{it.get('id')}' has no scale (plate '{self.setname}' has no horizon / ref, item has no h_m / px_h)") if not getattr(self, "_nowarn", False) else None; self._nowarn = True
        fn = file_of(e)
        if e is None or not os.path.exists(fn or ""):
            r = skia.Rect(x - ph * .2, y - ph, x + ph * .2, y); p = skia.Paint(Color=skia.Color(200, 36, 44, 220), Style=skia.Paint.kStroke_Style, StrokeWidth=5, AntiAlias=True, PathEffect=skia.DashPathEffect.Make([20, 12], 0))
            c.drawRect(r, p); label(c, str(it.get("id")), x, y - ph / 2, 36, '#C8242C', align='center', skew=0); return
        im, w, h = load_image(fn, need_alpha=True); pw = ph * w / h
        flip = bool(it.get("face") and e.get("facing") and it["face"] != e["facing"]) or bool(it.get("flip"))
        if it.get("shadow", e.get("shadow", True)) is not False:
            sw = pw * float(e.get("shadow_w", .6)) * .5; sh_ = max(5.0, ph * .035)
            c.drawOval(skia.Rect(x - sw, y - sh_, x + sw, y + sh_), skia.Paint(Color=skia.Color(14, 12, 10, int(70 * a)), AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(3.0, ph * .02))))
        tone = float(it.get("tone", 1.0)); p = skia.Paint(AntiAlias=True, Alphaf=a)
        tint = it.get("tint")
        if abs(tone - 1.0) > 1e-3 or tint:
            tr, tg, tb = (tone, tone, tone) if not tint else tuple(v / 255.0 * tone for v in (int(tint[1:3], 16), int(tint[3:5], 16), int(tint[5:7], 16)))
            if BGR: pass  # the colour filter works in the canvas colour space (R, G, B), independent of the byte order
            p.setColorFilter(skia.ColorFilters.Matrix([tr, 0, 0, 0, 0, 0, tg, 0, 0, 0, 0, 0, tb, 0, 0, 0, 0, 0, 1, 0]))
        c.save(); c.translate(x, y)
        if it.get("rot"): c.rotate(float(it["rot"]))
        if flip: c.scale(-1, 1)
        c.drawImageRect(im, skia.Rect(0, 0, w, h), skia.Rect(-pw / 2, -ph, pw / 2, 0), SAMP, p); c.restore()

    def draw_layers(self, c, t, over=False):
        """P10: layers of a composed place. Each: {"id", "part": all|above|below, "par", "dy", "x", "scale", "feather", "tone", "over"}.
        The layer's registry `horizon` (its ground / horizon row in a height-fitted 1080 px picture) lands on the shot's horizon row
        (+ dy), so the pieces taken from different pictures meet there. Listed back to front."""
        hz = float(self.plate["horizon"]) if self.plate and self.plate.get("horizon") is not None else 540.0
        for l in self.layers:
            if bool(l.get("over", False)) != over: continue
            e = l["_e"]; fn = file_of(e)
            if e is None or not os.path.exists(fn or ""): continue
            im, w, h = load_image(fn); sc = float(l.get("scale", 1.0)); dw, dh = H * w / h * sc, H * sc
            lh = horizon_of(e); lh = 0.0 if lh is None else lh * sc
            row = hz + float(l.get("dy", 0)); top = row - lh; dx, dy = self.layer_shift(t, float(l.get("par", 1.0)))
            left = (W - dw) / 2 + float(l.get("x", 0)) + dx; part = l.get("part", "all"); fe = max(1.0, float(l.get("feather", 40)))
            p = skia.Paint(AntiAlias=True)
            tone = float(l.get("tone", 1.0))
            if abs(tone - 1.0) > 1e-3: p.setColorFilter(skia.ColorFilters.Matrix([tone, 0, 0, 0, 0, 0, tone, 0, 0, 0, 0, 0, tone, 0, 0, 0, 0, 0, 1, 0]))
            c.save(); c.translate(0, dy)
            if part == "all": c.drawImageRect(im, skia.Rect(0, 0, w, h), skia.Rect(left, top, left + dw, top + dh), SAMP, p)
            else:
                big = 4000.0
                c.saveLayer(None, None)
                c.clipRect(skia.Rect(-big, -big, big, row + fe) if part == "above" else skia.Rect(-big, row - fe, big, big))
                c.drawImageRect(im, skia.Rect(0, 0, w, h), skia.Rect(left, top, left + dw, top + dh), SAMP, p)
                g = skia.GradientShader.MakeLinear(points=[(0, row - fe), (0, row + fe)] if part == "above" else [(0, row - fe), (0, row + fe)],
                                                   colors=[skia.Color(0, 0, 0, 255), skia.Color(0, 0, 0, 0)] if part == "above" else [skia.Color(0, 0, 0, 0), skia.Color(0, 0, 0, 255)])
                c.drawRect(skia.Rect(-big, -big, big, big), skia.Paint(Shader=g, BlendMode=skia.BlendMode.kDstIn)); c.restore()
            c.restore()

    def draw_glows(self, c, t):
        for g in self.glows:
            if t < g["t"]: continue
            fl = float(g.get("flicker", 0.0)); v = 1.0 + fl * (.5 * math.sin(t * 13.1) + .3 * math.sin(t * 7.7 + 1.0) + .2 * math.sin(t * 23.0 + 2.0)) if fl else 1.0
            a = max(0.0, min(1.0, float(g.get("a", .5)) * v)) * K(t, g["t"], .5); r = float(g.get("r", 240)); col = hx(colr(g.get("color"), '#E9A23B'), int(255 * a))
            sh = radial(float(g.get("x", 960)), float(g.get("y", 540)), r, [col, hx(colr(g.get("color"), '#E9A23B'), 0)], [0, 1])
            c.drawCircle(float(g.get("x", 960)), float(g.get("y", 540)), r, skia.Paint(Shader=sh, AntiAlias=True, BlendMode=skia.BlendMode.kScreen if g.get("screen", True) else skia.BlendMode.kSrcOver))

    def world(self, c, t):
        dx, dy = self.layer_shift(t, self.plate_par); c.save(); c.translate(dx, dy); self.draw_bg(c); c.restore()
        self.draw_layers(c, t, False); self.atmo_back(c, t)
        order = sorted(self.items, key=lambda it: (DEPTH_RANK.get(it.get("depth", "mid"), 1), self.item_pos(it, t)[1], it["_n"]))
        ids = {it.get("id"): it for it in order}  # "behind": id - drawn just before that item
        for it in list(order):
            b = it.get("behind")
            if b in ids and order.index(it) > order.index(ids[b]): order.remove(it); order.insert(order.index(ids[b]), it)
        if not self.actors:
            for it in order: self.draw_item(c, it, t)
        else:  # P12: cut-outs and rig characters share one depth order (depth rank, then feet row)
            seq = [((DEPTH_RANK.get(it.get("depth", "mid"), 1), self.item_pos(it, t)[1], it["_n"]), 0, it) for it in order]
            seq += [((DEPTH_RANK.get(a.art["depth"], 1), getattr(a, "cur_y", a.y), a.art["n"]), 1, a) for a in self.actors]
            for (_, isa, o) in sorted(seq, key=lambda r: r[0]):
                if isa: self.draw_actor(c, o, t)
                else: self.draw_item(c, o, t)
            self.world_props(c, t)
        self.draw_layers(c, t, True)
        for f in self.fgs:  # foreground layers: drawn over the items with a stronger camera (par 1.6)
            e = f["_e"]; fn = file_of(e)
            if e is None or not os.path.exists(fn or ""): continue
            im, w, h = load_image(fn, need_alpha=True); dx, dy = self.layer_shift(t, float(f.get("par", 1.6)))
            c.save(); c.translate(dx, dy); c.drawImageRect(im, skia.Rect(0, 0, w, h), skia.Rect(0, 0, W, H), SAMP); c.restore()
        self.draw_wash(c); self.draw_glows(c, t)  # P11: the light of the time of day goes under the glows (a lamp stays bright at night)

    # P11 (4. 12. 2026): `time` day / dusk / night changes the light of the whole picture (plate, items, layers, foreground).
    # day = nothing (as before). "wash": [r, g, b] overrides, "wash": false switches it off, "wash_a" (0..1) is the strength.
    WASH = {"dusk": (236, 186, 150), "night": (92, 108, 152)}

    def draw_wash(self, c):
        w = self.spec.get("wash", None)
        if w is False: return
        col = tuple(w) if isinstance(w, (list, tuple)) and len(w) == 3 else self.WASH.get(self.time)
        if col is None: return
        k = max(0.0, min(1.0, float(self.spec.get("wash_a", 1.0))))
        col = tuple(int(255 + (v - 255) * k) for v in col)
        c.drawRect(skia.Rect(-PADX, -PADY, W + PADX, H + PADY), skia.Paint(Color=skia.Color(col[0], col[1], col[2], 255), BlendMode=skia.BlendMode.kMultiply))


SH.KINDS["art"] = ArtShot


# ---------------------------------------------------------------- plan lint
def lint(story, tl, built=None):
    """CHECK lines for art shots (no scale, size, archive license, plates / items missing)."""
    out = []; reg = registry(story)
    for i, s in enumerate(tl.shots):
        sp = s["spec"]
        if sp.get("kind") != "art": continue
        pl = reg["sets"].get(sp.get("set"))
        for l in sp.get("layers", []):
            le = reg["layers"].get(l.get("id")) or reg["sets"].get(l.get("id"))
            if le is None: out.append(f"shot {i}: art layer '{l.get('id')}' is not in assets.json")
            elif not os.path.exists(file_of(le) or ""): out.append(f"shot {i}: art layer file of '{l.get('id')}' is missing ({le.get('file')})")
            elif horizon_of(le) is None and l.get("part", "all") != "all": out.append(f"shot {i}: layer '{l.get('id')}' has no horizon (needed for part above / below)")
        if pl is None and sp.get("layers") and not sp.get("set"): pl = {"horizon": float(sp.get("horizon", 540)), "_composed": True, "file": ""}
        elif pl is not None and sp.get("horizon") is not None: pl = dict(pl, horizon=float(sp["horizon"]))
        if pl is not None and pl.get("_composed"): pass
        elif pl is None: out.append(f"shot {i}: art plate '{sp.get('set')}' is not in assets.json");
        elif not os.path.exists(file_of(pl) or ""): out.append(f"shot {i}: art plate file of '{sp.get('set')}' is missing ({pl.get('file')})")
        for it in sp.get("items", []):
            if it.get("code"):  # P14: code-drawn prop - scale from the plate, size check against the frame
                from .art_props import CODE, height_m
                if it["code"] not in CODE: out.append(f"shot {i}: code item '{it['code']}' is unknown"); continue
                y = float(it.get("ground_y", it.get("y", 960))); ppm = px_per_m(pl, y) if pl else None
                if ppm is None: out.append(f"shot {i}: no scale: plate '{sp.get('set')}' has no horizon / ref (code item '{it['code']}')"); continue
                ph = height_m(it) * ppm
                if ph < 24: out.append(f"shot {i}: code item '{it['code']}' is only {ph:.0f} px tall at ground_y {y:.0f}; check ground_y / horizon")
                continue
            e = reg["cast"].get(it.get("id"))
            if e is None: out.append(f"shot {i}: art item '{it.get('id')}' is not in assets.json"); continue
            if not os.path.exists(file_of(e) or ""): out.append(f"shot {i}: art item file of '{it.get('id')}' is missing ({e.get('file')})"); continue
            hm = it.get("h_m") or e.get("h_m")
            if not hm and not it.get("px_h"): out.append(f"shot {i}: item '{it['id']}' has no h_m (real height in metres) - no scale"); continue
            y = float(it.get("ground_y", it.get("y", 960))); ppm = px_per_m(pl, y) if pl else None
            if ppm is None and not it.get("px_h"): out.append(f"shot {i}: no scale: plate '{sp.get('set')}' has no horizon / ref (item '{it['id']}')"); continue
            if ppm is not None and not it.get("px_h"):
                ph = float(hm) * ppm
                if ph < 24: out.append(f"shot {i}: item '{it['id']}' is only {ph:.0f} px tall at ground_y {y:.0f} (h_m {hm}); check ground_y / horizon")
                if ph > 1.4 * 1080: out.append(f"shot {i}: item '{it['id']}' is {ph:.0f} px tall (more than 1.4 frames): check ground_y / h_m")
            if it.get("px_h"): out.append(f"shot {i}: item '{it['id']}' uses a manual px_h (not measured against the plate)")
            if it.get("face") and e.get("facing") and it["face"] not in ("L", "R"): out.append(f"shot {i}: item face '{it['face']}' must be L or R")
        for d in sp.get("chars", []):  # P12: rig characters on a plate
            if d.get("id") not in (story.get("cast") or {}): out.append(f"shot {i}: art char '{d.get('id')}' is not in the cast"); continue
            if d.get("s") is not None and d.get("s_ok"): continue  # P15 (5. 12.): deliberate manual size (lying / crouching close to the lens), checked on stills
            if d.get("s") is not None: out.append(f"shot {i}: char '{d['id']}' uses a manual s (not measured against the plate)"); continue
            y = float(d.get("ground_y", d.get("y", 960))); ppm = px_per_m(pl, y) if pl else None
            if ppm is None: out.append(f"shot {i}: no scale: plate '{sp.get('set')}' has no horizon / ref (char '{d['id']}')"); continue
            hm = float(d.get("h_m") or (story.get("cast") or {}).get(d["id"], {}).get("h_m") or 1.7); ph = hm * ppm
            if ph < 40: out.append(f"shot {i}: char '{d['id']}' is only {ph:.0f} px tall at ground_y {y:.0f}; check ground_y / horizon")
            if ph > 1.6 * 1080: out.append(f"shot {i}: char '{d['id']}' is {ph:.0f} px tall (more than 1.6 frames): check ground_y")
            for ty_ in [d.get("to_y")] + [a_.get("to_y") for a_ in (d.get("acts") or []) if isinstance(a_, dict) and a_.get("do") == "walk"]:  # 7. 12. night: walk into depth - the size where it ends
                if ty_ is None: continue
                ph2 = hm * px_per_m(pl, float(ty_))
                if ph2 < 40: out.append(f"shot {i}: char '{d['id']}' walks to to_y {float(ty_):.0f} and is only {ph2:.0f} px tall there; check to_y / horizon")
                if ph2 > 1.6 * 1080: out.append(f"shot {i}: char '{d['id']}' walks to to_y {float(ty_):.0f} and is {ph2:.0f} px tall there (more than 1.6 frames)")
        for f in sp.get("fg", []):
            if reg["fg"].get(f.get("id")) is None: out.append(f"shot {i}: art foreground '{f.get('id')}' is not in assets.json")
        for ar in sp.get("archive", []):
            e = reg["archive"].get(ar.get("id"))
            if e is None or not e.get("license") or not e.get("source"): out.append(f"shot {i}: archive '{ar.get('id')}' has no source / license in assets.json")
    n_arch = sum(len(s["spec"].get("archive", [])) for s in tl.shots if s["spec"].get("kind") == "art")
    if n_arch > 3: out.append(f"story: {n_arch} archive moments (profile: max 3)")
    return out
