"""flat_kitchen (19. 12. 2026, tester tom-ella, his "Všechno oprav"): the engine's kitchen at true scale, 320 px/m.

The kitchen plate (engine/sets.py set_kitchen + look.dress_kitchen) is drawn as it is; only the things that were drawn
far over life size are redrawn smaller: the kettle (0.65 x 0.75 m -> 0.26 x 0.30 m) and the fruit (17 cm apples -> 8 cm).
Counter top y 800 = 0.83 m over the floor line 1066, the fridge (te_fridge, 1.85 m) and a seat at y 930 (0.42 m) fit 320 px/m.
`kitchen` itself is unchanged (Mental Tips scale)."""
import os
import skia
from .. import sets as S
from .. import look as LK

KETTLE_K = .4
FRUIT_K = .5


def set_flat_kitchen(c, o):
    info = S.set_kitchen(c, dict(o, kettle=False))
    c.save(); c.translate(1250, 790); c.scale(KETTLE_K, KETTLE_K); c.translate(-1250, -790)
    st_ = S.kettle(c, 1250, 790); c.restore()
    # steam only when asked (steam=1): a kettle at 3 a.m. is cold; the engine's puffs are sized for the big kettle
    info["steam"] = [(1250 + (st_[0] - 1250) * KETTLE_K, 790 + (st_[1] - 790) * KETTLE_K)] if str(o.get("steam", "0")) in ("1", "1.0") else []
    info["lights"] = [l for l in info["lights"] if not (l[0] == "pool" and l[1] == 1250)] + [("pool", 1250, 760, 170, .5)]
    # 19. 12. (agent LACK "no switch for the kitchen lamp"; sentence 0 "the only light in the flat is a laptop"):
    # lamp=off keeps only the window's moonlight; screen_x / screen_y add the laptop's cool glow there.
    # RM_TELAMP_OLD=1 = lamp= and screen_* ignored (the lamp always on).
    if os.environ.get("RM_TELAMP_OLD") != "1" and str(o.get("lamp", "on")).lower() in ("off", "0", "0.0", "false"):
        info["lights"] = [l for l in info["lights"] if l[0] == "path"]
        info["bulbs"] = []
        if o.get("screen_x") is not None:
            sx, sy = float(o["screen_x"]), float(o.get("screen_y", 760))
            info["lights"].append(("pool", sx, sy, 330, .75))
            info["bulbs"] = [(sx, sy, 240, "#9FCBFF", 55)]
    return info


def dress_flat_kitchen(c, o, info):
    """look.dress_kitchen with the fruit bowl at true size (fruit_k)."""
    return LK.dress_kitchen(c, dict(o, fruit_k=FRUIT_K), info)


# ---- true-scale table and chair (anchor bottom centre, native size at s=1, 320 px/m) ----
from functools import partial as _partial
from ..kit import rect as _rect, line as _line


def table(c, t, o):
    """Kitchen table 1.10 x 0.75 m (352 x 240 px), seen from the side: top 0.04 m, two legs."""
    wood, dark = "#C9955F", "#9A6A3E"
    for x in (-160, 136):
        _rect(c, x, -228, x + 24, 0, dark, 5, 4)
    _rect(c, -150, -222, 150, -196, dark, 4, 3)                       # apron under the top
    _rect(c, -176, -240, 176, -224, wood, 6, 5)                       # top


def chair(c, t, o, o_face=1):
    """Kitchen chair, side view: seat 0.42 m high (134 px), back to 0.90 m (288 px), 0.42 m deep. o_face 1 = the sitter
    faces right (the back on the left), -1 = faces left."""
    f = 1 if o_face >= 0 else -1; wood, dark = "#B98552", "#8A5A36"
    c.save(); c.scale(f, 1)
    for x in (-62, 52):
        _rect(c, x, -126, x + 12, 0, dark, 4, 3)                      # legs
    _rect(c, -70, -138, 70, -124, wood, 5, 4)                         # seat
    _rect(c, -70, -288, -56, -130, dark, 4, 3)                        # back post
    _rect(c, -74, -284, -50, -226, wood, 4, 4)                        # back rest
    c.restore()


from functools import partial as _partial
def laptop_side(c, t, o, o_face=-1, lit=True, closed=False):
    """Laptop seen from the side (320 px/m): base 0.33 m long, 0.02 m thick; lid 0.22 m. o_face -1 = the screen faces
    left (toward a sitter on the left), +1 = right. lit = a soft screen glow on the side the screen faces."""
    import math
    f = 1 if o_face >= 0 else -1; c.save(); c.scale(f, 1)
    if lit and not closed:
        g = skia.Paint(AntiAlias=True, Color=skia.Color(150, 205, 255, 70), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
        c.drawCircle(70, -60, 70, g)
    _rect(c, -53, -7, 53, 0, "#9AA4AE", 4, 2)                       # base
    if closed:
        _rect(c, -53, -13, 53, -7, "#7E8892", 4, 2)
    else:
        a = math.radians(105); L = 70.0                               # lid from the hinge (x -53), opened 105 deg
        x1, y1 = -53 + L * math.cos(math.pi - a) * -1, -7 - L * math.sin(a)
        p = skia.Path(); p.moveTo(-53, -7); p.lineTo(x1, y1); p.lineTo(x1 + 6, y1 + 2); p.lineTo(-47, -6); p.close()
        c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(0x7E, 0x88, 0x92)))
        c.drawPath(p, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=4, Color=skia.Color(0x2B, 0x2D, 0x3C)))
        if lit: _line(c, -50, -10, x1 + 4, y1 + 3, 2, "#BFE3FF")    # the screen edge catching its own light
    c.restore()


ICONS = dict(te_laptop_l=_partial(laptop_side, o_face=-1), te_laptop_r=_partial(laptop_side, o_face=1),
             te_laptop_l_dark=_partial(laptop_side, o_face=-1, lit=False), te_laptop_closed=_partial(laptop_side, closed=True, lit=False),
             te_table=table, te_chair_r=_partial(chair, o_face=1), te_chair_l=_partial(chair, o_face=-1))  # _r: the sitter faces right


# ---- 19. 12. 2026 (his "Jo, hlavně ať máme pořád důkazy" 12:50; agent LACK "no progress bar on the laptop screen"):
# the laptop front view (props.ic_laptop) with the film's six-step progress bar drawn on its screen.
# te_laptop_bar<pct>        plain bar, steps fill in order (pct 0-100)
# te_laptop_bar<pct>_saved  every finished step carries a check mark (the watchman's saved steps)
# te_laptop_bar<pct>_err    the bar and the step it stopped in turn red (the crash, row 25-27)
# A cue word swaps icons (prop="te_laptop_bar38@x,y*s; te_laptop_bar41@x,y@word*s"). RM_TEBAR_OLD=1 = icons not registered.
import os as _os
from .. import props as _P
from ..kit import label as _label, circ as _circ, KALAM as _KALAM

STEPS = 6


def laptop_bar(c, t, o, pct=0, mode=""):
    _P.ic_laptop(c, t, dict(o, screen="#16214A"))               # dark screen; the UI below is the only light on it
    pct = max(0, min(100, int(pct))); red, green, blue, pale = "#E8524A", "#7FD08A", "#7FD0FF", "#DDEBFF"
    _rect(c, -150, -128, 150, -96, "#2A3566", 3, 6)              # bar track
    if pct:
        _rect(c, -150, -128, -150 + 300 * pct / 100, -96, red if mode == "err" else blue, 0, 6)
    _label(c, f"{pct} %", 0, -40, 46, red if mode == "err" else pale, font=_KALAM, align="center", skew=0)
    w, gap = 44, 7.2; x0 = -150; per = 100 / STEPS
    for k in range(STEPS):
        a = x0 + k * (w + gap); done = pct >= (k + 1) * per - 1e-6; part = (pct - k * per) / per if not done else 1
        _rect(c, a, -12, a + w, 22, "#2A3566", 3, 5)
        if part > 0:
            col = red if (mode == "err" and not done) else (green if mode == "saved" and done else blue)
            _rect(c, a, -12, a + w * min(1, part), 22, col, 0, 5)
        if mode == "saved" and done:
            _line(c, a + 10, 5, a + 19, 15, 5, "#FFFFFF"); _line(c, a + 19, 15, a + 35, -6, 5, "#FFFFFF")
        _label(c, str(k + 1), a + w / 2, 44, 17, pale, font=_KALAM, align="center", skew=0)


if _os.environ.get("RM_TEBAR_OLD") != "1":
    for _p in range(101):
        ICONS[f"te_laptop_bar{_p}"] = _partial(laptop_bar, pct=_p)
        ICONS[f"te_laptop_bar{_p}_saved"] = _partial(laptop_bar, pct=_p, mode="saved")
        ICONS[f"te_laptop_bar{_p}_err"] = _partial(laptop_bar, pct=_p, mode="err")


# ---- 19. 12. 2026 evening (his "Jj" 20:18; agent LACK row 40 "no sleeper in a bed from a row"):
# te_sleeper_tom = art_props2.draw_sleeper (breathing figure under a blanket) as a prop icon. Native units 100 px per metre,
# so the prop scale is the set's px/m / 100 (bedroom 370 px/m -> *3.7). Centre-anchored (not in GROUND): x,y = middle of the
# body on the mattress top. RM_TESLEEP_OLD=1 = not registered.
def sleeper_icon(c, t, o, head="L"):
    from ..art_props2 import draw_sleeper
    draw_sleeper(c, {}, {"len": 1.8, "head": head, "hair": "#5A3E2A", "col": "#7C8FA8"}, t, 0, 0, 100.0)


if _os.environ.get("RM_TESLEEP_OLD") != "1":
    ICONS["te_sleeper_tom"] = _partial(sleeper_icon, head="L")
    ICONS["te_sleeper_tom_r"] = _partial(sleeper_icon, head="R")
