"""3. 12. 2026 (P3, skill kamera-strih-efekty sec. 5): camera keys, hand-held camera, vertigo (dolly zoom).

"cam": {
  "keys": [{"at": "+0", "zoom": 1.0, "focus": [960, 545]},
           {"at": "window", "zoom": 1.25, "focus": "anna", "ease": "inout"},     # focus = [x, y] or a cast id (its head)
           {"at": .9, "zoom": 1.1, "focus": [900, 560], "ease": "out", "rot": 0}],
  "handheld": 1.0  |  {"amp": 1.0, "at": "knock", "until": .8, "rot": false},
  "vertigo": {"at": "knock", "dur": 2.2, "bg": 1.3, "who": "anna", "ease": "inout"}
}
- keys: any number, times from `at` (word, fraction, "+s", "-s" as in all cues), sorted; before the first key the camera
  holds the first key, after the last it holds the last. `ease` of a key = how the camera ARRIVES at it: inout (default),
  in, out, linear, hold (stays on the previous key and cuts to this one on its word - a jump cut inside the shot).
  A cast id as focus follows that character's head (its x at that moment, eyes a little above the frame centre).
  Keys replace "zoom" / "focus" / "move"; the slow drift still runs (switch off with "drift": false).
- handheld: deterministic (seeded by the shot), sum of three incommensurate sines (~0.8, ~1.7, ~3.9 Hz), about 6 px at
  amp 1 at 1080, 0.3 % breathing zoom, eased in/out over 0.35 s. "rot": true adds +-0.35 deg (slower: rotated draw).
  Profile: only in fear / POV / chaos shots - `plan` warns when a shot without "mode": "fear"|"pov"|"chaos"|"dream" or
  kind pov uses it, or when story "camera" {"handheld": false} forbids it.
- vertigo: the room behind the subject scales from 1 to `bg` (>1 the world closes in, <1 it falls away) around the
  subject's head while the subject keeps its size; the foreground layer ("fg") goes the other way (1/m). Works in every
  shot whose characters are drawn on their own layer (all set shots: wide, walk, pov, closeup, medium, ots).
  Counts as a big move (profile: max 3 per video, turning points only).
"""
import math

from .kit import FPS, W, H, ease, lerp
from . import motion as _MOT

EASES = dict(inout=ease, linear=lambda u: u, in_=lambda u: u * u * u, out=lambda u: 1 - (1 - u) ** 3)


def _ease(name):
    if name == "in": name = "in_"
    return EASES.get(name or "inout", ease)


def actor_x(a, t):
    """x of an actor at time t without drawing (same path as the chains: acts, walk, enter, exit, moves)."""
    try:
        if getattr(a, "gr", None) is not None: return a.root_x(t)  # 7. 12. night: walk into depth (engine/depthwalk.py)
        return a._chain_body(t)[0] * _MOT.PX_PER_M * a.s
    except Exception: return getattr(a, "x", 960)


def head_at(shot, who, t):
    from .kit import head_cy
    a = shot.actor(who) if who else (shot.actors[0] if shot.actors else None)
    if a is None: return 960.0, 545.0
    if getattr(a, "gr", None) is not None:  # 7. 12. night: walk into depth - the head shrinks toward the horizon with the figure
        from .depthwalk import map_pt
        return map_pt(a, t, a._chain_body(t)[0] * _MOT.PX_PER_M * a.s, a.y + head_cy(a.look) * a.s)
    return actor_x(a, t), a.y + head_cy(a.look) * a.s


def keys(shot):
    out = []
    for n, k in enumerate(shot.cam.get("keys") or []):
        t = shot.cue(k.get("at"), 0.0 if n == 0 else 1.0) if k.get("at") is not None else (shot.t0 if n == 0 else shot.t1)
        out.append(dict(k, t=max(shot.t0, min(shot.t1, t)), zoom=float(k.get("zoom", 1.07))))
    out.sort(key=lambda k: k["t"])
    if not out: shot.tl.warn.append(f"shot {shot.sh.get('k')}: cam keys is empty")
    return out


def _focus(shot, k, t):
    f = k.get("focus", [960, 545])
    if isinstance(f, str):
        its = getattr(shot, "items", None)  # P11: in an `art` shot the focus can be a cut-out item id (its head / top)
        if its:
            for it in its:
                if it.get("id") == f:
                    x, y = shot.item_pos(it, t); ph = shot.item_px(it, y) or 300.0
                    return float(x), float(y - ph * .85)
        if f not in [a.d.get("id") for a in shot.actors]:
            shot.tl.warn.append(f"shot {shot.sh.get('k')}: cam key focus '{f}' is not in the shot"); k["focus"] = [960, 545]; return 960.0, 545.0
        hx, hy = head_at(shot, f, t); return hx, hy + 80  # the eyes a little above the frame centre
    return float(f[0]), float(f[1])


def keys_at(shot, ks, t):
    if not ks: return 1.07, 960.0, 545.0, 0.0
    if t <= ks[0]["t"] or len(ks) == 1:
        k = ks[0] if t <= ks[0]["t"] else ks[-1]; fx, fy = _focus(shot, k, t); return k["zoom"], fx, fy, float(k.get("rot", 0))
    for a, b in zip(ks, ks[1:]):
        if t <= b["t"]:
            if b.get("ease") == "hold":
                k = a if t < b["t"] else b; fx, fy = _focus(shot, k, t); return k["zoom"], fx, fy, float(k.get("rot", 0))
            u = (t - a["t"]) / max(1e-6, b["t"] - a["t"]); e = _ease(b.get("ease"))(min(1.0, max(0.0, u)))
            ax, ay = _focus(shot, a, t); bx, by = _focus(shot, b, t)
            return lerp(a["zoom"], b["zoom"], e), lerp(ax, bx, e), lerp(ay, by, e), lerp(float(a.get("rot", 0)), float(b.get("rot", 0)), e)
    k = ks[-1]; fx, fy = _focus(shot, k, t); return k["zoom"], fx, fy, float(k.get("rot", 0))


def handheld(shot, hh, t):
    """(dx px, dy px, dzoom, drot deg) of the hand-held camera at time t."""
    d = hh if isinstance(hh, dict) else {"amp": float(hh) if not isinstance(hh, bool) else 1.0}
    amp = float(d.get("amp", 1.0))
    ta = shot.cue(d.get("at"), 0.0) if d.get("at") is not None else shot.t0
    tb = shot.cue(d.get("until"), 1.0) if d.get("until") is not None else shot.t1
    if t < ta or t > tb: return 0.0, 0.0, 0.0, 0.0
    env = min(1.0, (t - ta) / .35, (tb - t) / .35 if d.get("until") is not None else 1.0); env = env * env * (3 - 2 * env)
    k = shot.sh.get("k", 0); k = k if isinstance(k, int) else 0; p = [(k * 1.618 + i * 2.39) % (2 * math.pi) for i in range(8)]
    w = lambda f, i: math.sin(2 * math.pi * f * t + p[i])
    dx = 6.0 * (.62 * w(.83, 0) + .28 * w(1.71, 1) + .1 * w(3.93, 2)); dy = 4.6 * (.6 * w(.67, 3) + .3 * w(1.49, 4) + .1 * w(4.21, 5))
    dz = .003 * w(.31, 6); dr = .35 * w(.53, 7) if d.get("rot") else 0.0
    a_ = amp * env; return dx * a_, dy * a_, dz * a_, dr * a_


def vertigo_setup(shot, v):
    ta = shot.cue(v.get("at"), .3); dur = max(.4, float(v.get("dur", 2.0))); m1 = float(v.get("bg", 1.3))
    if not .5 <= m1 <= 2.0: shot.tl.warn.append(f"shot {shot.sh.get('k')}: vertigo bg {m1} outside 0.5-2.0"); m1 = max(.5, min(2.0, m1))
    return dict(ta=ta, dur=dur, m1=m1, who=v.get("who"), e=_ease(v.get("ease")))


def vertigo_at(shot, vt, t):
    u = min(1.0, max(0.0, (t - vt["ta"]) / vt["dur"])); m = lerp(1.0, vt["m1"], vt["e"](u))
    hx, hy = head_at(shot, vt["who"], t); return m, hx, hy


def scale_about(z, fx, fy, sx, sy, m):
    """a layer camera (z, fx, fy) scaled by m about the SCREEN point (sx, sy) (design coordinates)."""
    if m == 1.0: return z, fx, fy
    z2 = z * m; return z2, fx - (W / 2 - sx) * (m - 1) / z2, fy - (H / 2 - sy) * (m - 1) / z2


def big_moves(story, tl):
    """(shot, what) for every big camera move: vertigo, push_face / pull_face, keys with >= 25 % zoom change in < 1.5 s."""
    out = []
    for s in tl.shots:
        cm = s["spec"].get("cam") or {}
        if not isinstance(cm, dict): continue
        if cm.get("vertigo"): out.append((s["k"], "vertigo"))
        if cm.get("big"): out.append((s["k"], cm["big"])); continue  # 18. 12.: push_big / pull_big cell (engine/gbuild.camera_empty)
        if cm.get("move") in ("push_face", "pull_face"): out.append((s["k"], cm["move"]))
        ks = cm.get("keys") or []
        for a, b in zip(ks, ks[1:]):
            za, zb = float(a.get("zoom", 1.07)), float(b.get("zoom", 1.07))
            if abs(zb / za - 1) >= .25 and b.get("ease") != "hold":
                try: ta, tb = tl.cue(s, a.get("at"), 0), tl.cue(s, b.get("at"), s["t1"] - s["t0"])
                except Exception: continue
                if tb - ta < 1.5: out.append((s["k"], f"fast zoom {za:.2f}->{zb:.2f} in {tb - ta:.1f} s")); break
    return out


def is_static(cm):
    """3. 12. 2026 (P6): True when a shot's "cam" only locks the camera off ({"zoom": [z, z]}, optionally one fixed focus):
    no preset move, keys, hand-held, vertigo or rotation."""
    if not isinstance(cm, dict) or not cm: return False
    if any(cm.get(k) for k in ("move", "keys", "handheld", "vertigo", "rot")): return False
    z = cm.get("zoom"); f = cm.get("focus")
    if not (isinstance(z, (list, tuple)) and len(z) == 2 and abs(float(z[0]) - float(z[1])) < 1e-6): return False
    return f is None or isinstance(f[0], (int, float)) or list(f[0]) == list(f[1])
