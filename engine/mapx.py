"""3. 12. 2026 (P4, skill kamera-strih-efekty sec. 8: maps and charts; ComradeYou camera profile: period paper maps in
English, big -> small, max 3 labels, 1 moving element, hold >= 3 s; charts in-world: plan vs reality, zero baseline,
sourced). Data: engine/data/geo_coldwar.json (Natural Earth 1:10m, public domain + the Berlin Wall 1989 of the Senate of
Berlin, dl-de/zero-2.0), built by scripts/build_geo.py - see references/maps.md.

Two shot kinds:

"kind": "paper_map"  - a folded period atlas page; the borders are the real 1949-1990 ones.
  "year": 1968                      (or story "year"): city names of that year (Gottwaldov, Karl-Marx-Stadt, Leningrad ...)
  "views": [{"at": "+0", "center": "CSSR", "span": 1900},          center = country id, city name or [lon, lat];
            {"at": "Prague", "center": "Prague", "span": 260, "ease": "inout"}]   span = frame width in km
           big -> small (a map that zooms out gets a plan warning). Between two views the map zooms INTO the target
           point (it slides toward the centre as the zoom grows), log-scale zoom.
  "layers": ["rivers", "graticule", "iron_curtain", "wall"]   (default rivers + graticule; "wall" draws when span < 400 km)
  "accent": "CSSR" | "Prague"       one country or city in the warm accent (the goal / the place of the story)
  "names": [{"country": "CSSR"}, {"city": "Prague", "at": "Prague"}, {"text": "WEST BERLIN", "at": [13.28, 52.49]}]
           ("names", not "labels": those are the engine's hand-written stickers) max 3 (plan: ERROR above 3); text defaults to the English name of that year; "at" = word / fraction cue;
           a label at a point takes "pos": [lon, lat]
  "move": {"draw": "iron_curtain" | "wall" | "route", "route": ["Prague", "Vienna"], "at": word, "dur": 2.5}
           ONE moving element (a list = LINT ERROR): a line drawn on (the curtain north to south, the wall, a route)
  "fold": true, "stain": true, "time": "day"
  plan: LINT warning when the map holds less than 3 s after its last move (view or line).

"kind": "plan_chart" - an official typed report on a desk: plan (hatched) next to reality (solid ink), always from zero.
  "chart": {"title": "TRACTORS DELIVERED", "unit": "tractors",
            "groups": [{"label": "1975", "plan": 60000, "real": 21000}, ...]   (max 4)
            "at": word (plan bars), "real_at": word (reality bars - the reveal), "accent": "real" | "plan" | null,
            "source": "Polish statistical yearbook 1976, p. 211"}   REQUIRED (plan: LINT ERROR without it), never drawn
  A non-zero baseline ("min" / "baseline") is refused (LINT ERROR) - bars always start at 0.
"""
import json
import math
import os

import numpy as np
import skia

from .kit import W, H, FPS, ease, ease_out, K, lerp, fp, ink, np_surface, np_image, shade, hx
from . import shots as SH
from .shots import Shot, PADX, PADY

DATA_F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "geo_coldwar.json")
R_KM = 6371.0
LON0, LAT0 = math.radians(15.0), math.radians(52.0)
PAPER = '#E4D8BC'; SEA = '#D9D6C2'; COAST = '#4E4234'; BORDER = '#5A4632'; RIVER = '#5A86A2'; WARM = '#C2703C'
TINTS = ['#DDCDA2', '#CDCBA2', '#DCC3A6', '#C8C8B2', '#D6C396', '#CBC0A4']  # faded atlas tints: beige, olive, sand, grey
ERA_FONT = None


def _font(bold=False, italic=False):
    st = skia.FontStyle(skia.FontStyle.kBold_Weight if bold else skia.FontStyle.kNormal_Weight, skia.FontStyle.kCondensed_Width,
                        skia.FontStyle.kItalic_Slant if italic else skia.FontStyle.kUpright_Slant)
    tf = skia.Typeface.MakeFromName("DejaVu Serif", st)
    return tf or skia.Typeface.MakeDefault()


def _mono(bold=False):
    tf = skia.Typeface.MakeFromName("Courier 10 Pitch", skia.FontStyle.Bold() if bold else skia.FontStyle.Normal())
    return tf or skia.Typeface.MakeFromName("DejaVu Sans Mono", skia.FontStyle.Normal())


# ---- projection (Lambert azimuthal equal-area, centred on 15 E 52 N: central Europe keeps its true shape) -----------
def proj(lon, lat):
    lam = np.radians(np.asarray(lon, float)) - LON0; ph = np.radians(np.asarray(lat, float))
    k = np.sqrt(2.0 / (1 + math.sin(LAT0) * np.sin(ph) + math.cos(LAT0) * np.cos(ph) * np.cos(lam)))
    return R_KM * k * np.cos(ph) * np.sin(lam), R_KM * k * (math.cos(LAT0) * np.sin(ph) - math.sin(LAT0) * np.cos(ph) * np.cos(lam))


_D = {}


def data():
    """the geo file, projected once into km paths (skia, y up -> drawn with a flipped matrix)."""
    if _D: return _D
    raw = json.load(open(DATA_F, encoding="utf-8"))

    def path(g, close):
        p = skia.Path()
        if not g: return p
        t = g["type"]; cs = g["coordinates"]
        rings = [cs] if t == "LineString" else cs if t in ("MultiLineString", "Polygon") else [r for poly in cs for r in poly] if t == "MultiPolygon" else []
        for r in rings:
            if len(r) < 2: continue
            a = np.asarray(r, float); x, y = proj(a[:, 0], a[:, 1])
            p.addPoly([skia.Point(float(u), float(v)) for u, v in zip(x, y)], close)
        return p
    lod = lambda d, close: {k: path(v, close) for k, v in (d or {}).items()}
    _D["countries"] = {c: dict(name=v["name"], pact=v["pact"], label=v.get("label"), path=lod(v["geo"], True)) for c, v in raw["countries"].items()}
    _D["lakes"] = lod(raw["lakes"], True); _D["borders"] = lod(raw["borders"], False); _D["iron_curtain"] = lod(raw["iron_curtain"], False)
    _D["rivers"] = {n: lod(v, False) for n, v in raw["rivers"].items()}
    _D["berlin"] = path(raw["berlin"], True); _D["wall"] = path(raw["berlin_wall"], False)
    _D["cities"] = raw["cities"]
    # the curtain drawn north -> south: contours sorted by their northernmost point
    ic = raw["iron_curtain"].get("fine") or raw["iron_curtain"].get("coarse")
    parts = [ic["coordinates"]] if ic["type"] == "LineString" else ic["coordinates"]
    parts = sorted(parts, key=lambda r: -max(p[1] for p in r))
    ordered = []
    for r in parts: ordered.append(r if r[0][1] >= r[-1][1] else r[::-1])
    _D["curtain_ns"] = path({"type": "MultiLineString", "coordinates": ordered}, False)
    return _D


def era_name(city, year):
    c = data()["cities"].get(city)
    if not c: return city
    for a, b, n in c.get("era", []):
        if year is not None and a <= int(year) <= b: return n
    return city


def where(v):
    """a centre: country id -> centre of its bounds (+ a fitting span), city -> point, [lon, lat] -> point. km."""
    D = data()
    if isinstance(v, (list, tuple)): x, y = proj(v[0], v[1]); return float(x), float(y), None
    if v in D["cities"]: c = D["cities"][v]; x, y = proj(c["lon"], c["lat"]); return float(x), float(y), None
    if v in D["countries"]:
        p = D["countries"][v]["path"].get("fine") or D["countries"][v]["path"]["coarse"]; b = p.computeTightBounds()
        return (b.left() + b.right()) / 2, (b.top() + b.bottom()) / 2, max(b.width(), b.height() * W / H) * 1.25
    raise ValueError(f"unknown map place '{v}' (a country id: {', '.join(sorted(D['countries']))[:200]}..., a city or [lon, lat])")


# ---- the paper ---------------------------------------------------------------------------------------------------
def paper_image(seed, fold=True, stain=True, tooth_only=False):
    """the sheet (PW x PH incl. padding): tooth, fibres, a darker rim, two fold creases and a couple of old stains.
    tooth_only: the same texture around white - drawn with multiply over the printed map, so land and sea share it."""
    PW, PH = W + 2 * PADX, H + 2 * PADY; rng = np.random.default_rng(seed)
    from scipy.ndimage import gaussian_filter
    base = np.array(hx(PAPER)[:3] if False else [int(PAPER[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    n = rng.standard_normal((PH // 2, PW // 2)).astype(np.float32)
    tooth = gaussian_filter(n, .7) * 3.2 + gaussian_filter(n, 6) * 9 + gaussian_filter(n, 40) * 22
    tooth = np.kron(tooth, np.ones((2, 2), np.float32))[:PH, :PW]
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32); cx, cy = PW / 2, PH / 2
    rim = np.clip(((xx - cx) / (W * .62)) ** 2 + ((yy - cy) / (H * .66)) ** 2 - .55, 0, None) * 26
    lum = tooth - rim
    if stain:
        for _ in range(3):
            sx, sy, r = rng.uniform(PADX, PADX + W), rng.uniform(PADY, PADY + H), rng.uniform(90, 260)
            d = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2) / r; ring = np.exp(-((d - 1) / .05) ** 2) * 10 + np.clip(1 - d, 0, 1) * 4
            lum -= ring
    if tooth_only: base = np.array([255, 255, 255], np.float32)
    rgb = base[None, None, :] + lum[..., None] * np.array([1.0, .97, .86], np.float32)
    if fold:  # creases: a valley (dark line + light edge) at about a third and two thirds
        for fx in (PADX + W * .37, ):
            d = xx - fx; rgb -= (np.exp(-(d / 2.2) ** 2) * 26 - np.exp(-((d - 4) / 3) ** 2) * 10 + np.clip(1 - np.abs(d) / 160, 0, 1) * 6)[..., None]
        for fy in (PADY + H * .55, ):
            d = yy - fy; rgb -= (np.exp(-(d / 2.0) ** 2) * 22 - np.exp(-((d - 4) / 3) ** 2) * 8 + np.clip(1 - np.abs(d) / 140, 0, 1) * 5)[..., None]
    a, surf = np_surface(PW, PH)
    from .kit import BGR
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    a[..., :3] = rgb[..., ::-1] if BGR else rgb; a[..., 3] = 255
    return np_image(a)


def crease_overlay(seed):
    """the folds also crease the printed ink: a multiply line + a light edge drawn over the map."""
    def fn(c):
        for (x0, y0, x1, y1) in ((W * .37, -40, W * .37, H + 40), (-40, H * .55, W + 40, H * .55)):
            c.drawLine(x0, y0, x1, y1, ink(3.0, '#8A7A60', 60)); c.drawLine(x0 + 3, y0 + 3, x1 + 3, y1 + 3, ink(3.0, '#FFF8E6', 50))
    return fn


def palette(cid):
    h = sum(ord(ch) * (i + 3) for i, ch in enumerate(cid)); return TINTS[h % len(TINTS)]


_LENS = {}


def contour_part(p, u):
    """the first fraction u (0..1) of all contours of path p (by length, in order)."""
    key = id(p)
    if key not in _LENS:  # contour lengths once per path (PathMeasure walks the contours in order)
        m = skia.PathMeasure(p, False, 1.0); ls = []
        while True:
            ls.append(m.getLength())
            if not m.nextContour(): break
        _LENS[key] = (p, ls)
    ls = _LENS[key][1]; tot = sum(ls) or 1.0; left = tot * max(0.0, min(1.0, u)); out = skia.Path(); head = None
    m = skia.PathMeasure(p, False, 1.0)
    for L_ in ls:
        if left <= 0: break
        L = min(left, L_)
        if L > 0: tmp = skia.Path(); m.getSegment(0, L, tmp, True); out.addPath(tmp); head = m.getPosTan(L)  # (skia-python's getSegment overwrites dst)
        left -= L
        if not m.nextContour(): break
    return out, head


# ---- the map shot ---------------------------------------------------------------------------------------------------
class PaperMap(Shot):
    kind = "paper_map"; vig = .45

    def __init__(self, *a):
        super().__init__(*a)
        self.setname = None; self.time = self.spec.get("time", "day"); self.night = False; self.dark_ok = False
        self.drift = False; st = self.tl.story if hasattr(self.tl, "story") else {}
        self.year = self.spec.get("year", st.get("year"))
        D = data(); k = self.sh.get("k", 0)
        vs = self.spec.get("views") or [{"center": self.spec.get("center", "CSSR"), "span": self.spec.get("span")}]
        self.views = []
        for n, v in enumerate(vs):
            x, y, sp = where(v.get("center", "CSSR")); span = float(v.get("span") or sp or 1200)
            self.views.append(dict(t=self.cue(v.get("at"), 0.0 if n == 0 else .5) if v.get("at") is not None else (self.t0 if n == 0 else self.cue(.5)),
                                   x=x, y=y, span=span, ease=v.get("ease", "inout"), dur=float(v.get("dur", 2.6))))
        self.views.sort(key=lambda v: v["t"])
        self.layers = set(self.spec.get("layers", ["rivers", "graticule"]))
        self.accent = self.spec.get("accent")
        self.lbls = []
        for i, L in enumerate(self.spec.get("names", [])):
            L = dict(L); t = self.cue(L.get("at"), .15 + .12 * i) if not isinstance(L.get("at"), list) else self.cue(None, .15 + .12 * i)
            if L.get("country"):
                c = D["countries"].get(L["country"]); txt = L.get("text") or (c["name"] if c else L["country"]); x, y, _ = where(c["label"] if c and c.get("label") else L["country"]) if c else (0, 0, 0)
                if L.get("pos"): x, y, _ = where(L["pos"])
                self.lbls.append(dict(kind="country", text=txt.upper(), x=x, y=y, t=t, size=L.get("size")))
            elif L.get("city"):
                if L.get("pos") and os.environ.get("RM_MAPPIN_OLD") != "1":  # 15. 12. (Tempelhof 78): a place the data lacks
                    # (an airport, a ferry port) gets its dot at "pos" [lon, lat], named as written; RM_MAPPIN_OLD=1 = no dot
                    x, y, _ = where(L["pos"]); txt = L.get("text") or L["city"]; cap = False
                else:
                    x, y, _ = where(L["city"]); txt = L.get("text") or era_name(L["city"], self.year)
                    cap = D["cities"].get(L["city"], {}).get("cap", False)
                self.lbls.append(dict(kind="city", text=txt, x=x, y=y, t=t, cap=cap, side=L.get("side", "right"), size=L.get("size")))
            else:
                pos = L.get("pos") or (L.get("at") if isinstance(L.get("at"), list) else None)
                if not pos: self.tl.warn.append(f"shot {k}: map label '{L.get('text')}' needs \"pos\": [lon, lat]"); continue
                x, y, _ = where(pos); self.lbls.append(dict(kind="area", text=str(L.get("text", "")).upper(), x=x, y=y, t=t, size=L.get("size")))
            self.events.append(("paper", t))
        for L in self.lbls:  # a name outside the 5 % safe area (EBU R95, as LINT L1) when it appears or at the end of the shot
            for tt in (L["t"] + .35, self.t1 - .05):
                cx_, cy_, sp_ = self.view(tt); s_ = W / sp_; sx, sy = W / 2 + (L["x"] - cx_) * s_, H / 2 - (L["y"] - cy_) * s_
                x0, x1, y0, y1 = self.name_box(L, sx, sy)
                if x0 < .05 * W or x1 > .95 * W or y0 < .05 * H or y1 > .95 * H:
                    self.tl.warn.append(f"shot {k}: map name '{L['text']}' leaves the safe area at {tt - self.t0:.1f} s (box {x0:.0f}-{x1:.0f} x {y0:.0f}-{y1:.0f}); move it (\"pos\", \"side\") or change the view"); break
        mv = self.spec.get("move")
        self.mv = None
        if isinstance(mv, dict):
            t = self.cue(mv.get("at"), .3); dur = float(mv.get("dur", 2.5)); what = mv.get("draw", "route")
            if what == "route":
                pts = [where(p) for p in mv.get("route", [])]
                p = skia.Path()
                if len(pts) >= 2:
                    p.moveTo(pts[0][0], pts[0][1])
                    for (x, y, _) in pts[1:]: p.lineTo(x, y)
            elif what == "iron_curtain": p = D["curtain_ns"]
            elif what == "wall": p = D["wall"]
            else: self.tl.warn.append(f"shot {k}: map move draw '{what}' unknown (iron_curtain, wall, route)"); p = skia.Path()
            self.mv = dict(t=t, dur=dur, what=what, path=p); self.events.append(("scribble", t))
        self.seed = 1000 + (k if isinstance(k, int) else 0)

    def light_on(self): return False
    def extra_lights(self): return []

    def build_bg(self, c):
        self.info = {}
        c.drawRect(skia.Rect(-PADX, -PADY, W + PADX, H + PADY), fp(PAPER))  # the sea / unprinted paper; the texture comes last
        self.tooth = paper_image(self.seed, self.spec.get("fold", True), self.spec.get("stain", True), tooth_only=True)

    def camera(self, u): return 1.0, 960.0, 540.0, 0.0

    # the view: zoom INTO the target point, log scale
    def view(self, t):
        vs = self.views
        if t <= vs[0]["t"] or len(vs) == 1: v = vs[0] if t <= vs[0]["t"] else vs[-1]; return v["x"], v["y"], v["span"]
        for a, b in zip(vs, vs[1:]):
            if t < b["t"] + b["dur"]:
                if t < b["t"]: return a["x"], a["y"], a["span"]
                u = (t - b["t"]) / b["dur"]; e = {"inout": ease, "out": ease_out, "linear": lambda q: q}.get(b["ease"], ease)(u)
                s = math.exp(lerp(math.log(a["span"]), math.log(b["span"]), e))
                f = e if abs(a["span"] - b["span"]) < 1 else (a["span"] - s) / (a["span"] - b["span"]) if a["span"] > b["span"] else e
                return lerp(a["x"], b["x"], f), lerp(a["y"], b["y"], f), s
        v = vs[-1]; return v["x"], v["y"], v["span"]

    def last_move_end(self):
        e = self.views[-1]["t"] + self.views[-1]["dur"] if len(self.views) > 1 else self.t0
        if self.mv: e = max(e, self.mv["t"] + self.mv["dur"])
        return e

    def world(self, c, t):
        self.draw_bg(c); D = data()
        cx, cy, span = self.view(t); s = W / span; lv = "coarse" if span > 1400 else "fine"
        px = lambda w: w / s  # a screen width in km
        c.save(); c.translate(W / 2, H / 2); c.scale(s, -s); c.translate(-cx, -cy)
        # 1. the sea lining (atlas water lines along the coast), 2. land tints, 3. lakes, rivers
        cs_ = [(cid, cc["path"].get(lv) or cc["path"].get("coarse")) for cid, cc in D["countries"].items() if cid != "WB"]; cs_ = [(a, p) for a, p in cs_ if p is not None]
        for k_, (w_, a_) in enumerate(((26, 26), (14, 40), (6, 70))):  # the water lining along the coast (a halo; the land covers its inner half)
            pt = ink(px(w_), '#8C9EA2', a_)
            for cid, p in cs_: c.drawPath(p, pt)
        for cid, p in cs_: c.drawPath(p, ink(px(3.0), COAST, 230))  # outlines at twice the coast width: the opaque land covers the inner half,
        for cid, p in cs_:                                               # so only the coast keeps a line - land borders are drawn dash-dot below
            c.drawPath(p, fp(WARM if self.accent == cid else palette(cid)))
        wb_a = 1.0 if self.accent == "WB" or ("wall" in self.layers and not (self.mv and self.mv["what"] == "wall")) else \
            ease((t - self.mv["t"]) / self.mv["dur"]) if self.mv and self.mv["what"] == "wall" else 0.0
        if wb_a > 0 and span < 1400:  # West Berlin: its own tint once the wall is there (it fades in as the wall is drawn)
            c.drawPath(D["countries"]["WB"]["path"]["fine"], fp(WARM if self.accent == "WB" else '#CFCBB8', 255 * wb_a))
        for p in [D["lakes"].get(lv)]:
            if p is not None: c.drawPath(p, fp(SEA)); c.drawPath(p, ink(px(1.2), COAST, 160))
        if "rivers" in self.layers and span <= 2000:  # above that a simplified river reads as a border
            for n, rv in D["rivers"].items():
                p = rv.get(lv) or rv.get("coarse")
                if p is not None: c.drawPath(p, ink(px(2.6 if span < 900 else 1.8), RIVER, 240))
        if "graticule" in self.layers:
            stp = 5 if span > 1200 else 1 if span > 250 else None
            if stp:
                g = skia.Path()
                for lon in range(-30, 66, stp):
                    a_ = np.linspace(30, 75, 60); x, y = proj(np.full_like(a_, lon), a_); g.addPoly([skia.Point(float(u), float(v)) for u, v in zip(x, y)], False)
                for lat in range(30, 76, stp):
                    a_ = np.linspace(-30, 65, 120); x, y = proj(a_, np.full_like(a_, lat)); g.addPoly([skia.Point(float(u), float(v)) for u, v in zip(x, y)], False)
                c.drawPath(g, ink(px(1.0), '#6E6250', 70))
        # 4. land borders (dash-dot)
        bp = D["borders"].get(lv) or D["borders"].get("coarse")
        if bp is not None:
            dash = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=px(2.2), Color=skia.Color4f.FromColor(hx(BORDER, 235)),
                              PathEffect=skia.DashPathEffect.Make([px(16), px(5), px(3), px(5)], 0))
            c.drawPath(bp, dash)
        if self.accent in D["countries"]:  # the accent country: its border in warm ink
            p = D["countries"][self.accent]["path"].get(lv) or D["countries"][self.accent]["path"]["coarse"]; c.drawPath(p, ink(px(3.2), shade(WARM, .62), 235))
        # 5. the curtain, Berlin
        if "iron_curtain" in self.layers and not (self.mv and self.mv["what"] == "iron_curtain"):
            p = D["iron_curtain"].get(lv) or D["iron_curtain"]["coarse"]; self.curtain(c, p, px)
        if span < 400:
            c.drawPath(D["berlin"], skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=px(2), Color=skia.Color4f.FromColor(hx(BORDER, 200)),
                                               PathEffect=skia.DashPathEffect.Make([px(9), px(6)], 0)))
            if "wall" in self.layers and not (self.mv and self.mv["what"] == "wall"): self.wall(c, D["wall"], px)
        # 6. the moving element
        if self.mv and t >= self.mv["t"]:
            u = ease((t - self.mv["t"]) / self.mv["dur"]); part, head = contour_part(self.mv["path"], u)
            if self.mv["what"] == "iron_curtain": self.curtain(c, part, px)
            elif self.mv["what"] == "wall": self.wall(c, part, px)
            else:
                c.drawPath(part, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=px(5), StrokeCap=skia.Paint.kRound_Cap,
                                            Color=skia.Color4f.FromColor(hx('#5A2E22', 235)), PathEffect=skia.DashPathEffect.Make([px(18), px(12)], 0)))
                if head is not None and u < .999:
                    c.drawCircle(head[0].x(), head[0].y(), px(9), fp('#5A2E22'))
        # 7. cities with labels / accent: dots
        dots = [L for L in self.lbls if L["kind"] == "city"]
        if self.accent in D["cities"] and not any(L.get("text") and where(self.accent)[:2] == (L["x"], L["y"]) for L in dots):
            x, y, _ = where(self.accent); dots = dots + [dict(x=x, y=y, t=self.t0, cap=True, accent=True)]
        for L in dots:
            a_ = min(1.0, max(0.0, (t - L["t"]) / .3))
            if a_ <= 0: continue
            acc = L.get("accent") or (self.accent in D["cities"] and (L["x"], L["y"]) == where(self.accent)[:2])
            r = px(11 if L.get("cap") else 8); col = shade(WARM, .8) if acc else '#2E241C'
            if L.get("cap"): c.drawRect(skia.Rect(L["x"] - r, L["y"] - r, L["x"] + r, L["y"] + r), fp(col, 255 * a_)); c.drawCircle(L["x"], L["y"], r * .45, fp(PAPER, 255 * a_))
            else: c.drawCircle(L["x"], L["y"], r, fp(col, 255 * a_))
        c.restore()
        tp = skia.Paint(); tp.setBlendMode(skia.BlendMode.kMultiply); c.drawImage(self.tooth, -PADX, -PADY, skia.SamplingOptions(), tp)  # the paper's tooth over the print
        # 8. labels in screen space (the type keeps its size while the map zooms)
        for L in self.lbls:
            a_ = min(1.0, max(0.0, (t - L["t"]) / .35))
            if a_ <= 0: continue
            sx, sy = W / 2 + (L["x"] - cx) * s, H / 2 - (L["y"] - cy) * s
            f, sp_ = self.name_font(L); x0, x1, y0, y1 = self.name_box(L, sx, sy)
            if L["kind"] == "city": self.text(c, L["text"], sx + 26 if L.get("side", "right") == "right" else x0, sy + 16, f, a_, spacing=0)
            else: self.text(c, L["text"], x0, sy + f.getSize() * .35, f, a_, spacing=sp_)
        crease_overlay(self.seed)(c)

    def name_font(self, L):
        if L["kind"] == "city": return skia.Font(_font(bold=L.get("cap", False)), L.get("size") or 46), 0.0
        f = skia.Font(_font(bold=L["kind"] == "country"), L.get("size") or (54 if L["kind"] == "country" else 42)); return f, f.getSize() * .32

    def name_box(self, L, sx, sy):
        """screen box of a name (x0, x1, y0, y1) for the dot / centre at (sx, sy)."""
        f, sp_ = self.name_font(L); w = sum(f.measureText(ch) for ch in L["text"]) + sp_ * max(0, len(L["text"]) - 1) if sp_ else f.measureText(L["text"])
        h = f.getSize()
        if L["kind"] == "city":
            x0 = sx + 26 if L.get("side", "right") == "right" else sx - 26 - w; return min(x0, sx - 12), max(x0 + w, sx + 12), sy + 16 - h * .8, sy + 16 + h * .25
        return sx - w / 2, sx + w / 2, sy + h * .35 - h * .8, sy + h * .35 + h * .25

    def text(self, c, s, x, y, f, a, spacing=0.0):
        halo = ink(9, PAPER, int(200 * a)); halo.setStrokeJoin(skia.Paint.kRound_Join); col = fp('#2A2018', 255 * a)
        if not spacing:
            c.drawString(s, x, y, f, halo); c.drawString(s, x, y, f, col); return
        for pass_ in (halo, col):
            xx = x
            for ch in s: c.drawString(ch, xx, y, f, pass_); xx += f.measureText(ch) + spacing

    def curtain(self, c, p, px):
        c.drawPath(p, ink(px(9), '#E8DFC8', 200))  # a paper gap under it: the line reads over any tint
        c.drawPath(p, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=px(5.5), StrokeCap=skia.Paint.kRound_Cap, Color=skia.Color4f.FromColor(hx('#2A1E18', 245))))
        tick = skia.Path(); tick.moveTo(-px(1.2), -px(7)); tick.lineTo(px(1.2), -px(7)); tick.lineTo(px(1.2), px(7)); tick.lineTo(-px(1.2), px(7)); tick.close()
        c.drawPath(p, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, Color=skia.Color4f.FromColor(hx('#2A1E18', 245)),
                                 PathEffect=skia.Path1DPathEffect.Make(tick, px(16), 0, skia.Path1DPathEffect.Style.kRotate_Style)))

    def wall(self, c, p, px):
        c.drawPath(p, ink(px(8), '#E8DFC8', 210)); c.drawPath(p, ink(px(4.5), '#3A3430', 245))

    def default_zoom(self): return 1.0


# ---- the in-world chart: an official typed report -------------------------------------------------------------------
class PlanChart(Shot):
    kind = "plan_chart"; vig = .55

    def __init__(self, *a):
        super().__init__(*a)
        self.setname = None; self.time = self.spec.get("time", "day"); self.night = False; self.dark_ok = False
        self.ch = dict(self.spec.get("chart") or {}); self.pt = self.cue(self.ch.get("at"), .1); self.rt = self.cue(self.ch.get("real_at"), .5)
        if self.rt < self.pt: self.rt = self.pt + .8
        self.groups = list(self.ch.get("groups") or [])[:4]; self.events += [("paper", self.pt), ("scribble", self.rt)]

    def light_on(self): return False
    def extra_lights(self): return []

    def build_bg(self, c):
        self.info = {}
        c.drawRect(skia.Rect(-PADX, -PADY, W + PADX, H + PADY), fp('#5A4636'))  # the desk
        for k in range(-20, 40): c.drawLine(-PADX, k * 46 + (k % 3) * 7, W + PADX, k * 46 + 30 + (k % 5) * 6, ink(3, '#4E3C2E', 90))
        c.save(); c.translate(960, 545); c.rotate(-1.6)
        sh = skia.Rect(-780, -470, 780, 470); c.drawRect(sh.makeOffset(14, 18), fp('#000000', 70, blur=18))
        img = paper_image(77, fold=False, stain=True); c.save(); c.clipRect(sh); c.drawImage(img, -W / 2 - PADX, -H / 2 - PADY); c.restore()
        c.drawRect(sh, ink(2, '#8A7C60', 160)); c.restore()

    def world(self, c, t):
        self.draw_bg(c); ch = self.ch; inkc = '#22201C'
        c.save(); c.translate(960, 545); c.rotate(-1.6)
        ft = skia.Font(_mono(True), 54); fs = skia.Font(_mono(), 40); fv = skia.Font(_mono(True), 44)
        title = str(ch.get("title", "")).upper(); w = ft.measureText(title); c.drawString(title, -w / 2, -380, ft, fp(inkc, 235))
        c.drawLine(-700, -350, 700, -350, ink(3, inkc, 200)); c.drawLine(-700, -342, 700, -342, ink(1.5, inkc, 160))
        unit = str(ch.get("unit", ""));
        if unit: c.drawString(unit, -700, -300, fs, fp(inkc, 200))
        for i, (lab, hatch) in enumerate((("PLAN", True), ("ACTUAL", False))):  # the legend
            x0 = 230 + i * 240; r = skia.Rect(x0, -334, x0 + 38, -296); self.bar(c, r, hatch, 1.0, inkc, accent=self.acc(hatch)); c.drawString(lab, x0 + 46, -300, fs, fp(inkc, 220))
        gx0, gx1, gy0, gy1 = -640, 680, -240, 330
        c.drawLine(gx0, gy1, gx1, gy1, ink(4, inkc, 230))  # the zero line
        c.drawString("0", gx0 - 40, gy1 + 10, fs, fp(inkc, 200))
        vals = [float(g.get(k, 0) or 0) for g in self.groups for k in ("plan", "real")]; vmax = max(vals + [1e-9]) * 1.1
        n = max(1, len(self.groups)); gw = (gx1 - gx0) / n; bw = min(150, gw * .3)
        for i, g in enumerate(self.groups):
            cx_ = gx0 + (i + .5) * gw
            for j, (k, hatch, t_) in enumerate((("plan", True, self.pt + i * .15), ("real", False, self.rt + i * .15))):
                v = float(g.get(k, 0) or 0); u = ease_out(K(t, t_, .8))
                if u <= 0: continue
                h = (gy1 - gy0) * v / vmax * u; x0 = cx_ - bw - 8 + j * (bw + 16)
                self.bar(c, skia.Rect(x0, gy1 - h, x0 + bw, gy1), hatch, 1.0, inkc, accent=self.acc(hatch))
                if u > .6:
                    s_ = f"{v:,.0f}".replace(",", " ") if v >= 1000 or v == int(v) else f"{v:g}"
                    ws = fv.measureText(s_); c.drawString(s_, x0 + bw / 2 - ws / 2, gy1 - h - 16, fv, fp(inkc, 255 * min(1, (u - .6) / .4)))
            lab = str(g.get("label", "")); wl = fs.measureText(lab); c.drawString(lab, cx_ - wl / 2, gy1 + 50, fs, fp(inkc, 220))
        c.restore()

    def acc(self, hatch):
        a = self.ch.get("accent")
        return (a == "plan" and hatch) or (a == "real" and not hatch)

    def bar(self, c, r, hatch, a, inkc, accent=False):
        col = WARM if accent else inkc
        if hatch:
            c.save(); c.clipRect(r)
            for k in range(int(r.left()) - int(r.height()) - 20, int(r.right()) + 20, 14): c.drawLine(k, r.bottom(), k + r.height(), r.top(), ink(2.4, col, 200))
            c.restore(); c.drawRect(r, ink(3, col, 235))
        else:
            c.drawRect(r, fp(shade(col, 1.0) if accent else '#2C2A26', 235)); c.drawRect(r, ink(2, col, 235))

    def camera(self, u):
        z, fx, fy, r = super().camera(u); return z, fx, fy, 0.0

    def default_zoom(self): return 1.04


def lint(story, tl):
    """plan lines for maps and charts (profile: max 3 labels, 1 moving element, hold >= 3 s, big -> small; zero baseline, source)."""
    out = []
    for i, s in enumerate(tl.shots):
        sp = s["spec"]; kind = sp.get("kind")
        if kind == "paper_map":
            if len(sp.get("names", [])) > 3: out.append(f"shot {i}: ERROR map has {len(sp['names'])} names (profile max 3)")
            if sp.get("labels"): out.append(f"shot {i}: map uses \"labels\" (hand-written stickers); place names on a map are \"names\"")
            if isinstance(sp.get("move"), list): out.append(f"shot {i}: ERROR map has {len(sp['move'])} moving elements (profile: one - \"move\" is a single object)")
            vs = sp.get("views") or []
            spans = [float(v.get("span", 0) or 0) for v in vs]
            if any(b > a * 1.05 for a, b in zip(spans, spans[1:]) if a and b): out.append(f"shot {i}: map zooms out ({' -> '.join(f'{x:g}' for x in spans)} km); maps go big -> small")
            try:
                ends = [tl.cue(s, v.get("at"), 0) + float(v.get("dur", 2.6)) for v in vs[1:]]
                if isinstance(sp.get("move"), dict): ends.append(tl.cue(s, sp["move"].get("at"), .3 * (s["t1"] - s["t0"])) + float(sp["move"].get("dur", 2.5)))
                for L in sp.get("names", []):
                    if not isinstance(L.get("at"), list): ends.append(tl.cue(s, L.get("at"), .15 * (s["t1"] - s["t0"])) + .35)
                hold = s["t1"] - max(ends + [s["t0"]])
                if hold < 3.0: out.append(f"shot {i}: map holds {hold:.1f} s after its last move (profile >= 3 s: let the viewer read it)")
            except Exception: pass
        if kind == "plan_chart":
            ch = sp.get("chart") or {}
            if not ch.get("source"): out.append(f"shot {i}: ERROR chart has no \"source\" (every number on screen must be sourced; it is not drawn)")
            if any(k in ch for k in ("min", "baseline", "ymin")) and float(ch.get("min", ch.get("baseline", ch.get("ymin", 0))) or 0) != 0:
                out.append(f"shot {i}: ERROR chart baseline is not zero (bars always start at 0)")
            gs = ch.get("groups") or []
            if not gs: out.append(f"shot {i}: chart has no groups")
            if len(gs) > 4: out.append(f"shot {i}: chart has {len(gs)} groups (max 4, the rest are not drawn)")
            if any(float(g.get(k, 0) or 0) < 0 for g in gs for k in ("plan", "real")): out.append(f"shot {i}: ERROR negative value in a plan / reality chart")
    return out


SH.KINDS.update(paper_map=PaperMap, plan_chart=PlanChart)
