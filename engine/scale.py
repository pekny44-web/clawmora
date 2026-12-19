"""Scale of figures against the set (8 Dec 2026, Fable workflow item 4).

px_per_m(shot): pixels per metre of the shot's set, in world (design) px:
  1. engine/data/sets_scale.json: side-on sets, one value for the floor ({"px_per_m": 320, "views": [...] optional})
  2. engine/persp.py camera of the set (horizon, camera height) at the figure's feet y
  3. the set's own info["doors"] (median door height / 2.05 m)
  4. None = unknown (lint says so; add the set to sets_scale.json)
stature_m(shot, actor): drawn height of a figure (soles to top of head) in metres = s * kit.fig_px(look) / px_per_m.
check(tl, built): SCALE lines for `plan` (adults outside 1.50-1.95 m, children outside 0.9-1.5 m, feet lifted > 0.3 m above the floor,
  sets with figures and no scale).
draw_rulers(shot, c, t): RM_RULERS=1 (stills --rulers) draws, beside every figure, a ruler from its feet: ticks at 1 m and 1.75 m,
  the door height 2.05 m, and the figure's measured height. Called inside the shot's camera, so it is in world px.
No old behaviour to keep: nothing changes unless `stills --rulers` is used; the lint lines are new output only.
"""
import json, os

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sets_scale.json")
_REG = None
DOOR_M = 2.05


def registry():
    global _REG
    if _REG is None:
        try: _REG = json.load(open(_DATA, encoding="utf-8"))
        except FileNotFoundError: _REG = {}
        if os.environ.get("RM_TESCALE_OLD") == "1":  # 19. 12.: the home / bedroom values measured for tester tom-ella
            for k_ in ("home", "bedroom"): _REG.pop(k_, None)
    return _REG


def px_per_m(shot, a=None):
    """(px per metre, source). Side-on sets (registry): one value for the whole floor, so a lifted figure (ladder, chair)
    keeps the floor scale. Perspective sets: engine/persp.py at the figure's feet y (bigger y = closer)."""
    name = getattr(shot, "setname", None) or (getattr(shot, "spec", {}) or {}).get("set")
    r = registry().get(name or "")
    if r and r.get("px_per_m"):
        v = (getattr(shot, "spec", {}) or {}).get("view")
        if not r.get("views") or (v or r["views"][0]) in r["views"]: return float(r["px_per_m"]), "side-on"
    try:
        from . import persp as _P
        p = _P.persp_for(name, getattr(shot, "spec", {}) or {})
        if p and a is not None: return _P.ppm(float(getattr(a, "y", 1050)), p), "persp"
        if p: return _P.ppm(float((getattr(shot, "info", None) or {}).get("floor") or 1050), p), "persp"
    except Exception: pass
    doors = (getattr(shot, "info", None) or {}).get("doors") or []
    hs = sorted(abs(d[3] - d[1]) for d in doors if len(d) >= 4 and abs(d[3] - d[1]) > 50)
    if hs: return hs[len(hs) // 2] / DOOR_M, "door"
    return None, None


def stature_m(shot, a, ppm=None):
    from .kit import fig_px
    ppm = ppm or px_per_m(shot, a)[0]
    if not ppm: return None
    try: return float(a.s) * fig_px(a.look) / ppm
    except Exception: return None


def _floor(shot):
    return float((getattr(shot, "info", None) or {}).get("floor") or 0) or None


def _child(a):
    lk = a.look if isinstance(getattr(a, "look", None), dict) else {}
    return lk.get("age") == "child" or float(lk.get("height", 1.0) or 1.0) < .85


def check(tl, built):
    out = []; noscale = {}
    for i, s in enumerate(tl.shots):
        sh = built.get(i)
        if sh is None or not getattr(sh, "actors", None) or getattr(sh, "card", False): continue
        fl = _floor(sh)
        for a in sh.actors:
            ppm, src = px_per_m(sh, a)
            if not ppm:
                noscale.setdefault(getattr(sh, "setname", None) or "?", []).append(s["k"]); break
            gk_ = float((getattr(a, "d", None) or {}).get("ground_k") or 1.0) if os.environ.get("RM_GROUND_OLD") != "1" else 1.0
            ppm = ppm * gk_  # 13. 12.: a figure on a farther ground line is measured at that line's scale (plan SCALE, as gcheck B10)
            h = stature_m(sh, a, ppm)
            if h is None: continue
            lo, hi = (.9, 1.5) if _child(a) else (1.5, 1.95)
            if getattr(sh, "kind", "wide") in ("wide", "medium", "walk", "dialogue") and not lo <= h <= hi:  # closeups may enlarge s
                out.append(f"shot {s['k']}: {(getattr(a, 'd', None) or {}).get('id', '?')} is {h:.2f} m tall on '{sh.setname}' ({ppm:.0f} px/m from {src}; "
                           f"door {DOOR_M} m = {DOOR_M * ppm:.0f} px) - expected {lo}-{hi} m: change s")
            if fl and src == "side-on" and getattr(sh, "kind", "wide") in ("wide", "medium") and gk_ == 1.0:  # (on its own ground line the feet are on that line)
                lift = (fl - float(getattr(a, "y", fl))) / ppm
                if lift > .3 and not (getattr(a, "d", None) or {}).get("sit"):
                    out.append(f"shot {s['k']}: {(getattr(a, 'd', None) or {}).get('id', '?')} feet {lift:.2f} m above the floor of '{sh.setname}' - "
                               f"check against stairs / railing / ladder (stills --rulers)")
    for k, v in noscale.items():
        v = list(dict.fromkeys(v))
        out.append(f"set '{k}' has no scale (shots {', '.join(map(str, v[:8]))}{'...' if len(v) > 8 else ''}): "
                   f"add it to engine/data/sets_scale.json")
    return out


def draw_rulers(shot, c, t):
    import skia, os
    from .kit import fig_px
    if os.environ.get("RM_RULERS2_OLD") != "1" and (getattr(shot, "kind", "") not in ("wide", "walk", "dialogue", "art", "pov", "table", "crowd") or not getattr(shot, "actors", None)):
        return  # 9. 12. (proof clip finding 7): close-ups (a 12 m "karel") and FILE sheets ("NO SCALE") have no door to measure against
    ppm, src = px_per_m(shot, (getattr(shot, "actors", None) or [None])[0])
    font = skia.Font(None, 26); f2 = skia.Font(None, 22)
    red = skia.Paint(Color=skia.Color(230, 40, 40), AntiAlias=True)
    if not ppm:
        c.drawString("NO SCALE for this set", 40, 80, skia.Font(None, 44), red); return
    ln = skia.Paint(Color=skia.Color(255, 230, 0), StrokeWidth=5, AntiAlias=True, Style=skia.Paint.kStroke_Style)
    bg = skia.Paint(Color=skia.Color(0, 0, 0, 170))
    txt = skia.Paint(Color=skia.Color(255, 255, 255), AntiAlias=True)
    for a in getattr(shot, "actors", []) or []:
        ppm, src = px_per_m(shot, a)
        if not ppm: continue
        gk_ = float((getattr(a, "d", None) or {}).get("ground_k") or 1.0) if os.environ.get("RM_GROUND_OLD") != "1" else 1.0
        ppm = ppm * gk_  # 13. 12. (Hranice pilot row 71 "pavel 1.11 m"): a figure on a farther ground line is measured at that line's scale
        x = float(getattr(a, "cur_x", a.x)) + 90 * float(getattr(a, "s", 1)); y = float(getattr(a, "cur_y", a.y))
        top = y - DOOR_M * ppm
        c.drawLine(x, y, x, top, ln)
        for m, lab in ((1.0, "1 m"), (1.75, "1.75"), (DOOR_M, "door 2.05")):
            yy = y - m * ppm; c.drawLine(x - 18, yy, x + 18, yy, ln)
            c.drawRect(skia.Rect(x + 22, yy - 20, x + 22 + 12 * len(lab) + 8, yy + 6), bg); c.drawString(lab, x + 26, yy, f2, txt)
        try:
            h = float(a.s) * fig_px(a.look) / ppm
            lab = f"{(getattr(a, 'd', None) or {}).get('id', '?')} {h:.2f} m"
            hy = y - float(a.s) * fig_px(a.look)
            lo_, hi_ = (.9, 1.5) if _child(a) else (1.5, 1.95)
            c.drawLine(x - 60, hy, x - 4, hy, red if not lo_ <= h <= hi_ else ln)
            c.drawRect(skia.Rect(x - 60 - 14 * len(lab), hy - 26, x - 62, hy + 6), bg); c.drawString(lab, x - 58 - 14 * len(lab), hy - 2, font, txt)
        except Exception: pass
    c.drawRect(skia.Rect(30, 40, 520, 80), bg); c.drawString(f"{ppm:.0f} px/m ({src})", 40, 70, font, txt)
