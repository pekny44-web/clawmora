"""Window light ("gobo") on a shot, 14. 12. 2026.

Light through a window that is NOT in the frame (behind the camera or to the side) lands on the set as a soft, slanted
window shape with its bars: the classic film way to say "a room, a time of day, someone outside". The set is not changed;
the patch is drawn in world space under the camera (it moves with pans and zooms) and added with a screen blend, so it
only ever brightens.

Shot spec:
  "gobo": true                      defaults below
  "gobo": {"x": 420, "y": 560,      centre of the patch in set px (default 30 % / 45 % of the frame)
           "w": 520, "h": 640,      size in set px
           "lean": -0.25,           slant: the top edge moves by lean * h sideways (minus = light from the right)
           "panes": [2, 2],         columns, rows of glass (bars between them)
           "bar": 0.07,             bar width as a part of w
           "strength": 0.4,         0..1
           "colour": "#AFC4FF",     default by the shot's time: night / dusk / evening cool, otherwise warm
           "soft": 14}              edge blur in px
Why: Muse's light batch B (14 Dec) - of the light leaks, LUTs and sprites only the window shape added something the
engine did not already have (grades, film, grain and paper are there). RM_GOBO_OLD=1 = no gobo drawn.
"""
import os
import skia
from .kit import W, H, fp

COOL = ('night', 'dusk', 'evening')
DEF = dict(w=520, h=640, lean=-.25, panes=[2, 2], bar=.07, strength=.4, soft=14)


def spec_of(shot):
    g = shot.spec.get("gobo") if hasattr(shot, "spec") else None
    if not g or os.environ.get("RM_GOBO_OLD") == "1" or getattr(shot, "card", False): return None
    o = dict(DEF, **(g if isinstance(g, dict) else {}))
    o.setdefault("x", W * .30); o.setdefault("y", H * .45)
    if "colour" not in o: o["colour"] = '#AFC4FF' if getattr(shot, "time_word", "night") in COOL else '#FFE0A8'
    return o


def _pane_path(o):
    """Path of the glass panes (bars left out), sheared by lean."""
    x0, y0 = float(o["x"]) - o["w"] / 2, float(o["y"]) - o["h"] / 2
    cols, rows = int(o["panes"][0]), int(o["panes"][1]); bw = o["bar"] * o["w"]
    pw = (o["w"] - bw * (cols - 1)) / cols; ph = (o["h"] - bw * (rows - 1)) / rows
    sh = float(o["lean"]); yb = y0 + o["h"]
    P = lambda x, y: (x + sh * (yb - y), y)  # bottom edge stays, higher points move sideways
    path = skia.Path()
    for i in range(cols):
        for j in range(rows):
            ax, ay = x0 + i * (pw + bw), y0 + j * (ph + bw)
            pts = [P(ax, ay), P(ax + pw, ay), P(ax + pw, ay + ph), P(ax, ay + ph)]
            path.moveTo(*pts[0]); [path.lineTo(*p) for p in pts[1:]]; path.close()
    return path


def draw(shot, c):
    """c is already under the shot's camera. Returns True if something was drawn."""
    o = spec_of(shot)
    if o is None: return False
    a = max(0.0, min(1.0, float(o["strength"])))
    c.drawPath(_pane_path(o), fp(o["colour"], int(255 * a), blur=float(o["soft"]), blend=skia.BlendMode.kScreen))
    return True
