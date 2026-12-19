"""Muzzle flash on a rifle / pistol held by a mocap clip (14. 12. 2026).

The clip verbs fires, storms, fires kneeling, fires crouching put the engine's rifle in the clip's hands (shots.py,
"holding"), but nothing came out of the barrel. This draws the flash at the muzzle in the weapon's own drawing units,
so it turns and mirrors with the gun: a forward star in the blast's fire colours with its ink line (engine/blast.py,
same look as the explosion), two side spikes and a soft screen glow. Each shot lasts 2 frames (big, then smaller),
held on ones like the blast's starburst.

When (verbs.json or act recipe key "muzzle"):
  "0.1"            clip seconds, comma list ("0.1,0.6"): a shot when the clip passes that second
  "every=0.14"     a shot every 0.14 s of played time, from the clip's start (rapid fire)
  "every=0.97@0.05"  period @ first shot (s): one shot per loop of a looping clip (the clip's kick, found from the
                   right hand's jerk against the hips; a loop seam can make it drift a little over a long shot)
Why: Muse's VFX batch C (14 Dec) - its painted flipbooks do not match the ink look and the engine already draws
blasts, smoke, dust, debris and splashes; only the flash at the gun was missing. RM_MUZZLE_OLD=1 = no flash.
"""
import math, os
import skia
from .kit import FPS, fp, radial, sp, hx
from .blast import FIRE, FIRE_LINE, _h

TIP = {'rifle': (325.0, -6.0, 1.0), 'pistol': (96.0, -79.0, .75)}  # muzzle point in the drawing's units, size factor
LEN = 2  # frames per shot


def _shots(spec):
    if spec is None: return None
    s = str(spec).strip()
    if s.startswith("every="):
        a, _, b = s[6:].partition("@"); return ("every", float(a), float(b or 0.0))
    return ("at", [float(q) for q in s.split(",") if q.strip()])


def phase(mc, tp):
    """Frames since the latest shot (0 or 1) or None. mc = the actor's mocap dict, tp = seconds played since the clip start."""
    if os.environ.get("RM_MUZZLE_OLD") == "1" or tp < 0: return None
    if str(mc.get("clip", "")).startswith("seq:"):  # chained clips (bvh.SEQ): the segment playing now and its own time
        from .bvh import SEQ
        cur = None
        for g, st in SEQ.get(mc["clip"], []):
            if tp >= st: cur = (g, st)
        if cur is None: return None
        mc, tp = cur[0], tp - cur[1]
    w = _shots(mc.get("muzzle"))
    if not w: return None
    fr = 1.0 / FPS
    if w[0] == "every":
        ev = max(2.5 * fr, w[1]); q = tp - w[2]
        if q < 0: return None
        k = int(q / ev); d = q - k * ev
        return (int(d / fr), k) if d < LEN * fr else None
    cs = float(mc.get("from", 0.0)) + tp * float(mc.get("speed", 1.0) or 1.0)  # clip second now
    for k, s in enumerate(w[1]):
        d = (cs - s) / float(mc.get("speed", 1.0) or 1.0)
        if 0 <= d < LEN * fr: return (int(d / fr), k)
    return None


def draw(c, held, ph):
    """c is in the weapon's drawing units (muzzle to +x). ph = (frame 0|1, shot number)."""
    if ph is None or held not in TIP: return
    x, y, sz = TIP[held]; f, k = ph
    L = (95 if f == 0 else 62) * sz * (.85 + .3 * _h(k, 3)); Wd = L * .32; s = k * 7 + 1
    # soft light round the muzzle (screen, only brightens)
    c.drawCircle(x + L * .3, y, L * 1.6, sp(radial(x + L * .3, y, L * 1.6, [hx(FIRE[1], 150 if f == 0 else 80), hx(FIRE[1], 0)]), blend=skia.BlendMode.kScreen))
    j_ = lambda i: 1.0 + .25 * (_h(s, i) - .5)  # small per-shot variation
    tips = [(L * j_(1), 0.0), (L * .55 * j_(2), -Wd * j_(3)), (L * .12, -Wd * 1.25 * j_(4)), (-L * .1, 0.0),
            (L * .12, Wd * 1.25 * j_(5)), (L * .55 * j_(6), Wd * j_(7))]
    p = skia.Path()
    for i, (tx, ty) in enumerate(tips):  # spike, then a notch halfway to the next spike, near the muzzle
        nx, ny = tips[(i + 1) % len(tips)]; mx, my = (tx + nx) * .5, (ty + ny) * .5; d = math.hypot(mx, my) or 1.0
        (p.moveTo if i == 0 else p.lineTo)(x + tx, y + ty); p.lineTo(x + mx / d * Wd * .4, y + my / d * Wd * .4)
    p.close()
    c.drawPath(p, skia.Paint(AntiAlias=True, Color=hx(FIRE_LINE), Style=skia.Paint.kStroke_Style, StrokeWidth=5.0 * sz, StrokeJoin=skia.Paint.kRound_Join))
    c.drawPath(p, fp(FIRE[1] if f == 0 else FIRE[2]))
    c.save(); c.translate(x, y); c.scale(.55, .55); c.translate(-x, -y); c.drawPath(p, fp(FIRE[0])); c.restore()
