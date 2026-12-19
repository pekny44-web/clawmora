"""28. 11. 2026: motion constants (from gait / sit-to-stand research) + an automatic smoothness check.

Sources (channel fact sheet for motion):
- comfortable walking: 1.32 m/s, 118 steps/min, gait cycle 1.02 s, step 0.67 m (J NeuroEng Rehabil 2007, PMC1866234)
- standing up: 1.5-2.4 s for healthy young adults, 3 phases: weight shift + trunk flexion, knee extension, rise and upright
  (arXiv 2207.01487 review); fast repeated descent alone ~0.47 s (PMC8276699) - everyday sitting down is slower
- animation: slow in / slow out on every transition, arcs, follow-through of clothes and hair (12 principles)
"""
import json, math, os, subprocess
import numpy as np

# ---- constants (seconds, metres) -------------------------------------------------
WALK_MPS = 1.0           # calm walking on screen (measured comfortable pace is 1.32 m/s - too hurried in a quiet film; user 28. 11.)
PX_PER_M = 400.0         # adult rig at s 1
# 8. 12. (user: the walk is too fast - "tak nikdo nechodí"): a charfmt figure is 636 px = 1.59 m tall at s 1. 1.0 m/s with
# its step was 1.1 m/s and 108 steps / min scaled to a 1.75 m person. A calm stroll is ~0.9 m/s at ~98 steps / min with a
# 0.55 m step: on the 1.59 m figure 0.82 m/s and the stride at 86 % (0.88 gave a 1.6 % apron-hem jump at one walk phase
# in char_zena_zastera_sit - a latent hem issue, not the stride; 0.86 and 0.9 are clean). Old rigs unchanged. RM_WALKSPEED_OLD=1.
CHAR_WALK_MPS = 0.82
CHAR_STRIDE = 0.86


def walk_mps(look=None):
    """Calm walking speed (m/s) for this cast look: charfmt figures walk at CHAR_WALK_MPS, old rigs at WALK_MPS."""
    if look and look.get('char') and os.environ.get('RM_WALKSPEED_OLD') != '1': return CHAR_WALK_MPS
    return WALK_MPS


def char_stride():
    return 1.0 if os.environ.get('RM_WALKSPEED_OLD') == '1' else CHAR_STRIDE
STEPS_PER_S = 1.95       # ~118 steps/min
STEP_M = .67
SIT_DOWN_S = 1.9         # whole sit-down (lean -> descent -> settle), unhurried
STAND_UP_S = 2.0         # whole stand-up (lean -> rise -> upright), unhurried
TURN_S = .8              # turning on the spot through 3/4 (about-turn 1.2 s)
ACT_GAP_S = .8           # a breath between two actions (arrive -> sit, stand -> walk)
# sit-down phases as fractions of SIT_DOWN_S
SIT_LEAN_END = .40       # trunk reaches max forward lean
SIT_HIP_START = .12      # hips start travelling back + down
SIT_HIP_END = .82        # hips touch the seat
SIT_SETTLE_END = 1.0     # trunk back upright, weight settled
SIT_MAX_LEAN = 26.0      # degrees of forward trunk lean


# emotion -> tempo of whole-body actions (walk speed, sit / stand duration): low muscle tension = slower, heavier
EMO_TEMPO = dict(sad=.78, tired=.72, sleepy=.7, relieved=.9, calm=.95, worried=1.05, nervous=1.18, shocked=1.15, excited=1.15, happy=1.06)


def smooth(u):  # smootherstep: zero velocity AND acceleration at both ends (no snap)
    u = min(max(u, 0.0), 1.0); return u * u * u * (u * (u * 6 - 15) + 10)


def sit_phases(p):
    """p 0..1 along the sit-down -> (hip progress 0..1, lean 0..1). Stand-up uses 1-p."""
    hip = smooth((p - SIT_HIP_START) / (SIT_HIP_END - SIT_HIP_START))
    if p < SIT_LEAN_END: lean = smooth(p / SIT_LEAN_END)
    else: lean = 1.0 - smooth((p - SIT_LEAN_END) / (SIT_SETTLE_END - SIT_LEAN_END))
    if p > .78:  # settle: the trunk rocks a touch past upright as the weight lands, then comes to rest (overshoot + settle)
        v = (p - .78) / .22; lean -= .13 * math.sin(math.pi * v) ** 2
    return hip, lean


def stand_phases(u):
    """u 0..1 along the stand-up -> (hip on the seat 1..0, lean 0..1): lean forward first, then rise, upright at the end."""
    hip = 1.0 - smooth((u - .22) / .58)
    lean = smooth(u / .35) if u < .35 else 1.0 - smooth((u - .35) / .55)
    if u < .14: lean -= .10 * math.sin(math.pi * u / .14) ** 2  # anticipation: a small rock back before leaning forward to rise
    return hip, lean


def walk_frac(el, D, r=None):
    """fraction of the distance walked after el seconds of a D-second walk: speed ramps up over the first step and
    down over the last one (trapezoid velocity, smoothed) - no sliding start, no hard stop."""
    if D <= 0: return 1.0
    r = min(.55, D / 3) if r is None else r; el = min(max(el, 0.0), D); vmax = 1.0 / (D - r)
    def acc(x):  # distance covered while speeding up for x seconds (smoothstep velocity 0 -> vmax over r)
        u = x / r; return vmax * r * (u ** 3 - .5 * u ** 4)
    if el < r: return acc(el)
    if el > D - r: return 1.0 - acc(D - el)
    return acc(r) + vmax * (el - r)


def step_times(t0, D, dist_px, s, st=None):
    """times of the foot contacts of a walk of dist_px in D seconds starting at t0 (adult rig stride: a contact every 156.4 px * s;
    st = px between two contacts for another rig, e.g. a charfmt figure)."""
    out = []; st = 156.4 * s if st is None else st; k = 0; n = max(2, int(D * 120))
    prev = 0.0
    for i in range(1, n + 1):
        d = walk_frac(D * i / n, D) * dist_px
        while (k + .5) * st <= d and (k + .5) * st > prev - 1e-9:
            out.append(t0 + D * i / n); k += 1
        prev = d
    return out


# ---- smoothness check -------------------------------------------------------------
def check(P, video=None, thr=3.2, floor_=2.2):
    """Decode the draft video small + grey, measure frame-to-frame change, flag single-frame pops
    (a change much bigger than the frames around it). Cuts between shots are skipped."""
    video = video or os.path.join(P, "work", "video.mp4")
    W, H = 320, 180
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
    fps = 30.0
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", video], capture_output=True, text=True).stdout.strip()
        a, b = out.split("/"); fps = float(a) / float(b)
    except Exception: pass
    cuts = []
    try:
        from .timeline import Timeline, FPS as _F
        tl = Timeline(json.load(open(os.path.join(P, "story.json"))), json.load(open(os.path.join(P, "timing.json"))))
        cuts = [sh["f0"] / _F for sh in tl.shots]
    except Exception: pass
    B = 20  # 16x9 blocks of 20 px: a pop in one figure shows up in its block, not diluted by the whole frame
    D = np.abs(np.diff(F, axis=0)).reshape(len(F) - 1, H // B, B, W // B, B).mean(axis=(2, 4))
    d = D.reshape(len(D), -1).max(axis=1)  # d[i]: the biggest local change from frame i to i+1
    bad = []
    for i in range(len(d)):
        t = (i + 1) / fps
        if any(-.12 < t - c < .45 for c in cuts): continue  # a cut, and the settle of the figures right after it
        nb = np.concatenate([d[max(0, i - 6):max(0, i - 1)], d[i + 2:i + 7]])
        if len(nb) < 4: continue
        base = max(np.median(nb), .05)
        if d[i] > floor_ and d[i] > thr * base: bad.append((round(t, 2), round(float(d[i] / base), 1), "pop"))
        if 1 <= i < len(d) - 1:  # abrupt start / stop: a big motion that begins or ends within one frame (no slow in / slow out)
            q = 1.6  # still-frame noise level
            if d[i] > 4.0 and d[i + 1] < q * 1.3 and d[i] > 2.6 * max(d[i + 1], q): bad.append((round(t, 2), round(float(d[i] / max(d[i + 1], q)), 1), "hard stop"))
            if d[i] > 4.0 and d[i - 1] < q * 1.3 and d[i] > 2.6 * max(d[i - 1], q): bad.append((round(t, 2), round(float(d[i] / max(d[i - 1], q)), 1), "hard start"))
    return bad


if __name__ == "__main__":
    import sys
    B_ = check(sys.argv[1])
    for t, k, kind in B_: print(f"{kind.upper():10s} at {t:6.2f} s  ({k}x)")
    print("motion: OK" if not B_ else f"motion: {len(B_)} problem(s)")
