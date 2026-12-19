"""Full-body skeleton for data-driven characters (charfmt, 7. 12. 2026): real proportions, real gait, feet that stay put.

Nothing here is invented - it is the standard biomechanics recipe:
- Segment lengths as fractions of stature H (Drillis & Contini 1966, as tabulated in Winter, Biomechanics and Motor Control
  of Human Movement): shoulder height .818H, hip joint .530H, knee .285H, ankle .039H, thigh .245H, shank .246H, foot
  length .152H, foot breadth .055H, hip breadth .191H. muz_a: head 234 units = .134H -> H = 1750 units (~ mm), and the
  shoulders already sit at .818H (local y 212) - the bust was drawn to these proportions without knowing it.
- Walking = sagittal joint angles over the gait cycle (heel strike 0 %, toe off ~60 %, swing 60-100 %), the clinical
  normal curves: hip 25-30 deg flexion at heel strike, ~10 deg extension at 50 %; knee ~5 -> 15-20 (loading) -> ~5 ->
  35-40 at toe off -> 60-65 in early swing -> straight; ankle 0 -> ~7 PF -> ~10 DF late stance -> ~20 PF at toe off -> 0
  (PMC555760 table 3; Perry; Winter). Animation side: Richard Williams' contact / down / passing / up poses fall out of
  these curves by themselves (both feet down at the longest stride = contact; the pelvis lowest just after = down ...).
- The pelvis height is NOT animated: each frame it is put where the lowest foot point touches the floor, so the ~5 cm
  bob of the centre of mass (and its timing) comes from the legs, as in a real walk (J Biomech 2014, Gard & Childress).
- Feet don't slide: the walk phase is a function of the distance travelled, through a table built from the stance
  foot's contact point (the root moves exactly as much as the planted foot moves back relative to the hips) - the
  'foot locking' of procedural locomotion.
- The engine's own locomotion (engine/locomotion.py: x(t), start / stop ramps, walk_slow, gait per emotion) is reused;
  this file only turns "how far has the body walked" into leg geometry.

Units: character-local (1 unit ~ 1 mm), x forward (facing right), y down, floor at FLOOR.
"""
import math, os
import numpy as np

H = 1750.0                      # stature (head top local -110 -> floor 1640)
TOP = -110.0
FLOOR = TOP + H                 # 1640
HIP_Y = FLOOR - .530 * H        # 712.5  hip joint centre (greater trochanter level)
THIGH = .245 * H                # 428.8
SHANK = .246 * H                # 430.5 knee -> ankle
ANKLE_H = .039 * H              # 68.3  ankle -> sole
FOOT_L = .152 * H               # 266   bare foot; the shoe adds ~25
LEG_K = [1.0]                   # 19. 12. (tester, a child): thigh + shank length factor while one figure's legs are posed
                                # (charfmt.draw_spec sets it for "age": "child", CHILD_LEG_K); RM_CHILDLEG_OLD=1 = always 1.0
def _th(): return THIGH * LEG_K[0]
def _sh(): return SHANK * LEG_K[0]
HIP_HALF = 88.0                 # hip joint centres ~17.5 cm apart (inside the .191H hip breadth)

# clinical normal gait, sagittal plane (deg): flexion / dorsiflexion positive; key = % of the gait cycle
GAIT = {
    'hip':   [(0, 27), (12, 24), (30, 8), (50, -10), (60, -3), (70, 13), (87, 29), (100, 27)],
    'knee':  [(0, 4), (15, 18), (40, 4), (60, 38), (72, 62), (86, 28), (97, 3), (100, 4)],
    'ankle': [(0, 0), (7, -6), (16, -1), (45, 10), (55, 3), (62, -18), (75, -3), (87, 2), (100, 0)],
}
# shoe in the foot frame (f forward from the ankle, v down from the ankle): heel, sole, toe, upper, collar
SHOE = [(-58, -26), (-66, 6), (-68, 44), (-54, 68), (0, 72), (150, 72), (214, 68), (236, 54), (234, 34), (210, 18),
        (150, 0), (70, -18), (10, -40), (-40, -42)]
SHOE_W = 48.0                   # half-width of the shoe (foot breadth .055H ~ 96 + leather)
STAND = {'hip': 2.0, 'knee': 4.0, 'ankle': 2.0}   # a soft knee even when standing (locked knees read as stiff)


def _curve(pts):
    from scipy.interpolate import CubicSpline
    x = np.array([p[0] for p in pts], float) / 100.0; y = np.array([p[1] for p in pts], float)
    return CubicSpline(x, y, bc_type='periodic')


_C = {k: _curve(v) for k, v in GAIT.items()}


def angles(p, amp=1.0):
    """Joint angles (hip, knee, ankle) in degrees at gait phase p (0..1, wraps). amp scales the excursion around the
    standing pose (shorter, slower steps: smaller angles - step length falls with speed)."""
    p = p % 1.0
    return tuple(STAND[k] + (float(_C[k](p)) - STAND[k]) * amp for k in ('hip', 'knee', 'ankle'))


PELVIC_TILT = 10.0              # clinical hip angles are measured against the pelvis, which tilts ~10 deg forward in walking
                                # (Perry; Winter): thigh-to-vertical = hip angle - tilt. Without it the trailing foot ends up
                                # ~8 cm below the leading heel at heel strike - with it both feet meet the floor together.


def leg(hip, th, tk, ta, tilt=None):
    """Forward kinematics in the sagittal plane. hip = (x, y). Hip angle against the pelvis (tilt applied here), knee
    flexion, ankle dorsiflexion. Returns hip, knee, ankle, foot angle (rad, 0 = foot level; positive = toes up)."""
    th = th - (PELVIC_TILT if tilt is None else tilt)
    a1 = math.radians(th); a2 = math.radians(th - tk)
    T_, S_ = _th(), _sh()
    kn = (hip[0] + T_ * math.sin(a1), hip[1] + T_ * math.cos(a1))
    an = (kn[0] + S_ * math.sin(a2), kn[1] + S_ * math.cos(a2))
    return hip, kn, an, a2 + math.radians(ta)


BALL = 150.0                    # ball of the foot (metatarsal heads) ~.7 of the foot length from the heel: the shoe flexes here


def foot_pts(an, fa):
    """Shoe outline points (sagittal) for ankle an and foot angle fa (toes up positive). When the foot pitches toes-down
    (push-off) the toe box bends up at the ball (MTP extension, up to ~55 deg) - the foot rolls over the ball, not the tip."""
    ca, sa = math.cos(fa), math.sin(fa)
    tb = min(math.radians(55), max(0.0, -fa))
    bx, by = an[0] + BALL * ca + 72 * sa, an[1] - BALL * sa + 72 * ca  # ball on the sole
    ct, st = math.cos(fa + tb), math.sin(fa + tb)
    out = []
    for f, v in SHOE:
        if f <= BALL: out.append((an[0] + f * ca + v * sa, an[1] - f * sa + v * ca))
        else:
            df, dv = f - BALL, v - 72
            out.append((bx + df * ct + dv * st, by - df * st + dv * ct))
    return out


def _low(an, fa):
    """The lowest point of the shoe (contact with the floor)."""
    return max(foot_pts(an, fa), key=lambda q: q[1])


STANCE_END = .60                # toe off at ~60 % of the cycle


def _pose(p, amp):
    """Both legs from a hip at (0, 0): leg A at phase p, leg B half a cycle later. A swinging foot never dips below the
    stance foot (toe clearance): if it would, its knee bends a little more and the hip follows by half - the usual fix
    for a rigid pelvis (no pelvic list), worth ~1-6 cm right after toe off."""
    out = []; ph = (p % 1.0, (p + .5) % 1.0); tl = PELVIC_TILT * min(1.0, amp)  # the pelvis tilts forward as the walk opens
    for q in ph:
        th, tk, ta = angles(q, amp)
        out.append([th, tk, ta, leg((0.0, 0.0), th, tk, ta, tl)])
    # support = the lower foot among those that can bear weight (stance window 0-60 %, or landing after 90 %): the handover
    # happens where both feet touch, so the pelvis never pops
    ok = [q < STANCE_END or q > .9 for q in ph]
    lows = [_low(o[3][2], o[3][3])[1] if ok[i] else -1e9 for i, o in enumerate(out)]
    sup = 0 if lows[0] >= lows[1] else 1
    floor = lows[sup]
    for i, q in enumerate(ph):
        if ok[i]: continue
        m = 8.0 * min(1.0, amp) * (1.0 - min(1.0, max(0.0, (q - .8) / .1)))  # clearance margin fades out before landing (and with the stride)
        th, tk, ta, L = out[i]
        for _ in range(60):
            if _low(L[2], L[3])[1] <= floor - m: break
            tk += .5; th += .25; ta = min(ta + .2, 5.0); L = leg((0.0, 0.0), th, tk, ta, tl)
        out[i] = [th, tk, ta, L]
    return [o[3] for o in out], sup


_TAB = {}


def table(amp=1.0, n=400):
    """Distance table for foot locking: dist[i] = how far the hips have travelled at phase i/n (one cycle). The planted
    point = the lowest point of the lower foot; the root moves by exactly as much as that point moves back."""
    key = (round(amp, 2), round(LEG_K[0], 3))
    if key in _TAB: return _TAB[key]
    d = [0.0]; prev = None
    for i in range(n + 1):
        L, sup = _pose(i / n, amp)
        P = [foot_pts(l[2], l[3]) for l in L]
        if prev is not None:  # the material point on the floor (heel, sole or toe) of the support foot at the previous sample
            pP, j = prev; k = max(range(len(pP[j])), key=lambda m: pP[j][m][1])
            d.append(d[-1] + max(0.0, pP[j][k][0] - P[j][k][0]))
        prev = (P, sup)
    d = np.array(d); _TAB[key] = d
    return d


def stride(amp=1.0):
    """Stride length (two steps) in units for this amplitude."""
    return float(table(amp)[-1])


def phase_at(dist, amp=1.0, p0=.3):
    """Gait phase after walking dist units. p0 = phase at the first frame (~mid-stance: feet almost together, so the
    first frame is the standing pose)."""
    d = table(amp); S = d[-1]
    base = float(np.interp(p0, np.linspace(0, 1, len(d)), d))
    q = (base + dist) % S; k = math.floor((base + dist) / S)
    return k + float(np.interp(q, d, np.linspace(0, 1, len(d)))) - 0.0


def walk(dist, amp=1.0, ramp=1.0, p0=.3):
    """Legs while walking. dist = units walked, ramp 0..1 = into the walk (0 at the first and last foot: the engine's
    walkw), amp = stride amplitude (gait per emotion). Returns dict(legs=[near, far], pelvis_dy, phase)."""
    p = phase_at(dist, amp, p0)
    a = amp * ramp                    # 0 at the first and last foot = exactly the standing pose (no pop into / out of a walk)
    L, sup = _pose(p, a)
    return _finish(L, p, sup)


def _finish(L, p=None, sup=None):
    lows = [_low(l[2], l[3])[1] for l in L]
    hy = FLOOR - (lows[sup] if sup is not None else max(lows))  # hip joint height that puts the support foot on the floor
    legs = [tuple((q[0], q[1] + hy) if isinstance(q, tuple) else q for q in l) for l in L]
    return {"legs": legs, "hip_y": hy, "pelvis_dy": hy - HIP_Y, "phase": p}


def stand(weight=0.0):
    """Standing: soft knees, feet under the hips. weight -1..1 shifts the hips over one foot (contrapposto, small)."""
    L = [leg((0.0, 0.0), STAND['hip'], STAND['knee'], STAND['ankle'], tilt=0.0) for _ in range(2)]
    r = _finish(L); r["weight"] = weight
    return r


def ik2(a, b, l1, l2, bend=1.0):
    """2-bone IK in the plane: joint between a and b; bend +1 = the joint goes toward +x of the a->b direction's left."""
    dx, dy = b[0] - a[0], b[1] - a[1]; D = math.hypot(dx, dy) or 1e-6
    D2 = min(l1 + l2 - 1e-3, max(abs(l1 - l2) + 1e-3, D)); ux, uy = dx / D, dy / D
    x = (l1 * l1 - l2 * l2 + D2 * D2) / (2 * D2); h = math.sqrt(max(0.0, l1 * l1 - x * x))
    return (a[0] + ux * x - uy * h * bend, a[1] + uy * x + ux * h * bend), (a[0] + ux * D2, a[1] + uy * D2)


def knee_fwd(hip, an):
    """2-bone IK hip -> ankle with the knee always on the front (+x) side of the hip -> ankle line - the side a human knee
    bends to. Continuous: the two solutions only meet when the leg is straight, where they are the same point."""
    dx, dy = an[0] - hip[0], an[1] - hip[1]; nx, ny = dy, -dx  # normal of hip -> ankle pointing forward (+x when the shin hangs down)
    best = None
    for b in (1.0, -1.0):
        kn, a2 = ik2(hip, an, _th(), _sh(), bend=b)
        sc = (kn[0] - hip[0]) * nx + (kn[1] - hip[1]) * ny
        if best is None or sc > best[0]: best = (sc, kn, a2)
    return best[1], best[2]


def sit(seat_y, foot_x=None):
    """Seated on a chair whose seat surface is at local y seat_y: hip joint ~9 cm above the seat (buttock), thighs
    forward, feet flat on the floor (2-bone IK hip -> ankle, knee up and forward)."""
    hy = seat_y - 90.0; hip = (0.0, hy)
    fx = _th() * .95 if foot_x is None else foot_x
    an_t = (fx, FLOOR - ANKLE_H - 4)
    if os.environ.get('RM_SITKNEE_OLD') == '1':
        kn, an = ik2(hip, an_t, _th(), _sh(), bend=1.0)
        if kn[0] < an[0] - 5 or kn[1] > an[1]:  # the knee must point forward / up
            kn, an = ik2(hip, an_t, _th(), _sh(), bend=-1.0)
    else:
        kn, an = knee_fwd(hip, an_t)
    l = (hip, kn, an, 0.0)
    return {"legs": [l, l], "hip_y": hy, "pelvis_dy": hy - HIP_Y, "phase": None, "seated": True}


def _sm(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def sit_blend(k, seat_y):
    """Sitting down / standing up, k = the engine's hip progress (engine/motion.py sit_phases / stand_phases: 0 standing,
    1 on the seat). The engine keeps the hips over the chair, so the feet step forward to where the seated feet rest
    (near foot first, the far one a little later, each lifted a touch) while the hips go back and down; the knees follow
    by 2-bone IK. k = 0 is exactly stand(), k = 1 exactly sit()."""
    S0 = stand(); S1 = sit(seat_y)
    if k <= 0: return S0
    if k >= 1: return S1
    h0, h1 = S0['hip_y'], S1['hip_y']; F = S1['legs'][0][2][0]
    hy = h0 + (h1 - h0) * _sm(k); hip = (0.0, hy)
    legs = []
    for u0 in (0.0, .22):
        u = _sm((k - u0) / .55)
        an = (F * u, FLOOR - ANKLE_H - 4 * u - 30.0 * math.sin(math.pi * u))
        if os.environ.get('RM_SITKNEE_OLD') == '1':
            kn, an2 = ik2(hip, an, _th(), _sh(), bend=1.0)
            if kn[0] < hip[0] - 1e-6 and kn[0] < an2[0]:  # keep the knee in front
                kn, an2 = ik2(hip, an, _th(), _sh(), bend=-1.0)
        else:  # 7. 12. (user: "the leg flickers sitting down / standing up"): the test above flipped the knee backwards for
            kn, an2 = knee_fwd(hip, an)  # ~7 frames (bird leg) and back; a knee is always on the front side of hip -> ankle
        legs.append((hip, kn, an2, 0.0))
    return {"legs": legs, "hip_y": hy, "pelvis_dy": hy - HIP_Y, "phase": None, "seated": k > .5, "sit_k": k}


if __name__ == '__main__':
    for a in (1.0, .85, .7):
        S = stride(a); print(f"amp {a}: stride {S:.0f} units = {S / 1000:.2f} m, step {S / 2000:.2f} m")
    bob = [walk(i * 5.0)["hip_y"] for i in range(int(stride() / 5))]
    print(f"pelvis bob (amp 1): {max(bob) - min(bob):.0f} units")
