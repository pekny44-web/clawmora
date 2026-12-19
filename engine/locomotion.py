"""One source of locomotion (audit P4, step 4; 7. 12. 2026).

The root path of a figure in a shot - x(t), stepping or not, where the current walk started (wx0), the travel direction -
from all four ways a story can move a figure: "acts" walks, "walk": [x0, x1], "enter" / "exit", and interaction "moves".
Drawing (Actor._draw), the chain anchor (Actor._chain_body -> scarf, net bag, headscarf, camera follow), the stepping test
(Actor._walking_at -> breathlessness) and the footstep sounds (Shot.sfx_events) all read this one function, so the chain,
the camera and the foley can no longer drift away from the drawn body.

The body of at() is the code that used to sit inline in _draw (same order, same numbers): drawing is byte-identical.
RM_LOCO_OLD=1 restores the old separate copies in _chain_body / _walking_at / sfx_events (drawing never changes).
"""
import os
from .kit import W, K, lerp, ease, ease_out
from . import motion as _MOT


def old():
    return os.environ.get("RM_LOCO_OLD") == "1"


def speed(a, emotion, A):
    """Walking speed in px/s for this figure (calm walk from engine/motion.py, story walk_slow, the person's gait)."""
    adult = a.look.get('rig') == 'adult'
    spd = _MOT.walk_mps(a.look) * _MOT.PX_PER_M * a.s / float(getattr(getattr(a.sh, "tl", None), "story", {}).get("walk_slow", 1.0))
    G_ = a._gait(emotion, A) if adult else None
    if G_: spd *= G_["speed"]
    return spd, G_


def at(a, t, A=None, emotion=None):
    """Root motion of actor a at time t (after slowmo). A = a.act_state(t) or None. emotion = the emotion that drives the gait
    (_draw passes the performed one; other callers the story one). Returns dict(x, walking, wx0, mv_dir, t0, G, spd, adult)."""
    t0, t1 = a.sh.t0, a.sh.t1
    x = a.x; walking = False; wx0 = x; mv_dir = None
    if a.moves and not (a.walk or a.enter or a.exit):
        x, walking = a.pos_x(t)
        if walking: t0 = a.moves[0][0]
        mseg_ = a.move_seg(t)
        if mseg_ is not None: wx0 = mseg_[0]; mv_dir = 1.0 if mseg_[1] > mseg_[0] else -1.0
    if A is not None:
        x = A["x"]; walking = A["walking"]
    if a.walk:
        u = K(t, t0 + .1, max(.5, (t1 - t0) - .4)); walking = 0 < u < 1
        if a.look.get('rig') == 'adult': u = lerp(u, ease(u), .4)  # the first step speeds up, the last one slows down
        x = lerp(a.walk[0], a.walk[1], u)
        st_w = (a.sh.info or {}).get("stairs")
        if st_w and walking:  # slower on the stairs (each px of stairs costs 1.9x the flat floor)
            def cost(xx): return xx + .9 * (min(max(xx, st_w[0]), st_w[1]) - st_w[0])
            ca, cb = cost(a.walk[0]), cost(a.walk[1]); want = lerp(ca, cb, u); lo, hi = min(a.walk), max(a.walk)
            for _ in range(30):
                mid = (lo + hi) / 2
                if (cost(mid) < want) == (a.walk[1] > a.walk[0]): lo = mid
                else: hi = mid
            x = (lo + hi) / 2
    adult = a.look.get('rig') == 'adult'
    spd, G_ = speed(a, emotion, A)
    if A is not None and A["walking"]: wx0 = A["wx0"]
    elif a.walk: wx0 = a.walk[0]
    elif a.enter:
        x0 = -260 if a.enter == "left" else W + 260; wx0 = x0
        if adult:
            dur = min(max(1.1, abs(a.x - x0) / spd), max(1.1, (t1 - t0) * .8)); u = K(t, t0, dur)
            x = lerp(x0, a.x, u if u < .85 else .85 + .15 * ease_out((u - .85) / .15)); walking = u < .995
        else:
            u = K(t, t0, 1.1); x = lerp(x0, a.x, ease_out(u)); walking = u < .97
    if a.exit:
        x1 = -300 if a.exit == "left" else W + 300
        if adult:
            dur = min(max(1.1, abs(x1 - x) / spd), max(1.1, (t1 - t0) * .8)); u = K(t, t1 - dur, dur)
            if u > 0: wx0 = x; mv_dir = 1.0 if x1 > x else -1.0; u = lerp(u, u * u, .35); x = lerp(x, x1, u); walking = True  # sets off gently
        else:
            u = K(t, t1 - 1.1, 1.0)
            if u > 0: mv_dir = 1.0 if x1 > x else -1.0; x = lerp(x, x1, u * u); walking = True
    return dict(x=x, walking=walking, wx0=wx0, mv_dir=mv_dir, t0=t0, G=G_, spd=spd, adult=adult)


def stride_px(a, L):
    """Distance between two foot contacts (px), as the drawn legs: ph = |x - wx0| * pi / (2 * 46 * 1.7 * s * stride)."""
    return 2 * 46 * 1.7 * a.s * (L["G"]["stride"] if L.get("G") else 1.0)


def story_emotion(a, t):
    """The emotion the story gives the figure at t (without the performance layer) - for callers outside _draw."""
    try: return a.state(t)[0]["emotion"]
    except Exception: return a.d.get("emotion")


def hip_reach(a, t, A, walking):
    """Sitting down / standing up: the hips reach back toward the seat (as _draw: x -= dd * 26 * s * sin(pi * hip_k)).
    Returns the x offset in px (0 outside a sit transition)."""
    import math
    from .kit import K
    sit = (A["sit_p"] is not None) if A is not None else a.d0.get("sit")
    if not sit or walking: return 0.0
    sd_at, su_at = (None, None) if A is not None else (a.d0.get("sit_down"), a.d0.get("stand_up"))
    act_p = A["sit_p"] if A is not None else None
    if not (sd_at is not None or su_at is not None or (act_p is not None and act_p < 1)): return 0.0
    p_ = act_p if act_p is not None else K(t, a.sh.cue(sd_at), .95) if sd_at is not None else 1 - K(t, a.sh.cue(su_at), .85)
    if not 0 < p_ < 1: return 0.0
    from .motion import sit_phases, stand_phases
    hip_k = sit_phases(p_)[0] if not (A is not None and A.get("stand_u") is not None) else stand_phases(A["stand_u"])[0]
    f_ = A.get("face") if A is not None and A.get("face") is not None else story_face(a, t)
    dd = 1 if f_ >= 0 else -1
    return -dd * 26 * a.s * math.sin(math.pi * hip_k)


def story_face(a, t):
    try: return a.state(t)[0]["face"]
    except Exception: return a.face
