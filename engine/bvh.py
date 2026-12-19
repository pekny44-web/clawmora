"""Motion capture (BVH) -> charfmt figure (11. 12. 2026).

Library clips (CMU, 100STYLE, Rokoko ... ; licences: docs/muse/VYZKUM-POHYB-2026-12-11.md) drive the full-body charfmt
figure. The clip is read as a 3-D skeleton in world space and every frame is projected into the figure's own view:

- Body frame: the clip's heading (forward = up x right, right = right hip - left hip, shoulders averaged in), smoothed
  over ~0.4 s so the pelvis wobble stays in the legs and does not turn the whole drawing.
- Projection per view (Cartoon Animator practice, Reallusion Motion Link: one projection angle per drawn view): a point
  (forward f, right r, height) is seen at body angle ab as screen x = f * sin(ab) + NS * r * cos(ab) - the same rule
  charfmt already uses for the legs, now applied to every joint. Front, 3/4 and profile come from the same clip.
- Legs: hip, knee and ankle in the figure's sagittal plane plus their own sideways offsets (BG['lat']), so a leg that
  steps out, crosses or kicks sideways is drawn that way (charfmt._draw_legs; before, only the fixed hip width).
- Root motion: the figure moves by the clip's own hip travel; the floor is the clip's planted-ankle level, so the feet
  stand on the drawn floor and the pelvis height (and its bob) is the clip's.
- Arms: the clip's upper arm and forearm directions, projected, at the character's own bone lengths, hung on the
  character's drawn shoulders. An arm pointing at the camera comes out short (true foreshortening).
- Head: yaw against the body turns the drawn head (pose 'head'), pitch and roll tilt it on screen.
- Trunk: forward lean from the spine (BG['lean']).

Units: character local (body.py: 1 unit ~ 1 mm, floor 1640). Bone lengths are rescaled from the clip's leg length.
RM_BVHLEG_OLD=1 = charfmt ignores BG['lat'] (fixed hip width). RM_BVHLOCK_OLD=1 = no foot locking.
RM_BVHARM_OLD=1 = no hand-to-drawn-head IK and no bigger hand toward the camera.
"""
import math, os
import numpy as np
from . import body as B


# ---------- parsing and forward kinematics ----------
def parse(path):
    """-> dict(joints=[{name, parent, offset, ch:[...]}], frames=np.array (n, channels), dt)."""
    if str(path).endswith('.gz'):  # 14. 12.: clips kept in the repo are gzipped (mocap/mixamo/*.bvh.gz)
        import gzip
        txt = gzip.open(path, 'rt', encoding='utf-8', errors='replace').read().split()
    else: txt = open(path, encoding='utf-8', errors='replace').read().split()
    i = 0; joints = []; stack = []; cur = None
    while i < len(txt):
        t = txt[i]
        if t in ('ROOT', 'JOINT'):
            cur = {'name': txt[i + 1], 'parent': stack[-1] if stack else None, 'offset': None, 'ch': []}
            joints.append(cur); i += 2
        elif t == 'End':  # End Site: a leaf with an offset, no channels
            cur = {'name': (joints[stack[-1]]['name'] + '_end'), 'parent': stack[-1], 'offset': None, 'ch': [], 'end': True}
            joints.append(cur); i += 2
        elif t == '{': stack.append(len(joints) - 1); i += 1
        elif t == '}': stack.pop(); i += 1
        elif t == 'OFFSET': cur['offset'] = np.array([float(x) for x in txt[i + 1:i + 4]]); i += 4
        elif t == 'CHANNELS':
            n = int(txt[i + 1]); cur['ch'] = txt[i + 2:i + 2 + n]; i += 2 + n
        elif t == 'MOTION':
            nf = int(txt[i + 2]); dt = float(txt[i + 5]); vals = np.array([float(x) for x in txt[i + 6:]])
            nc = sum(len(j['ch']) for j in joints)
            return {'joints': joints, 'frames': vals[:nf * nc].reshape(nf, nc), 'dt': dt}
        else: i += 1
    raise ValueError(f'{path}: no MOTION section')


def _rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); n = len(a)
    R = np.zeros((n, 3, 3)); o, z = np.ones(n), np.zeros(n)
    if axis == 'X': R[:] = np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], 1)
    elif axis == 'Y': R[:] = np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], 1)
    else: R[:] = np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], 1)
    return R


def _rest_row(clip):
    """One frame of the rest pose: rotations 0; position channels = the joint's own offset (14. 12. night: files that key
    every joint's position, as Quaternius UAL out of Blender, collapsed into one point with all channels 0). RM_BVHZUP_OLD=1
    = all 0 as before."""
    row = np.zeros((1, clip['frames'].shape[1])); col = 0
    for j in clip['joints']:
        for chn in j['ch']:
            if chn.endswith('position') and j['parent'] is not None and os.environ.get('RM_BVHZUP_OLD') != '1':
                row[0, col] = j['offset']['XYZ'.index(chn[0])]
            col += 1
    return row


def fk(clip):
    """World positions and rotations of every joint, all frames: (pos dict name -> (n, 3), rot dict name -> (n, 3, 3))."""
    F = clip['frames']; n = len(F); col = 0; P, R = {}, {}
    for j in clip['joints']:
        loc = np.repeat(j['offset'][None], n, 0); Rl = np.repeat(np.eye(3)[None], n, 0)
        for chn in j['ch']:
            v = F[:, col]; col += 1
            if chn.endswith('position'): loc[:, 'XYZ'.index(chn[0])] = v
            else: Rl = Rl @ _rot(chn[0], v)
        if j['parent'] is None: P[j['name']] = loc; R[j['name']] = Rl
        else:
            pn = clip['joints'][j['parent']]['name']
            P[j['name']] = P[pn] + np.einsum('nij,nj->ni', R[pn], loc); R[j['name']] = R[pn] @ Rl
    return P, R


# CMU / cgspeed names first; Mixamo-style and 100STYLE-style aliases after; Unreal-style (Quaternius UAL: thigh_r, calf_r,
# upperarm_r, lowerarm_r, hand_r, neck_01 ...) last, 14. 12. night (Muse batch A3)
NAMES = {
    'hips': ['Hips', 'hip', 'pelvis', 'mixamorig:Hips'],
    'r_hip': ['RightUpLeg', 'RightHip', 'rThigh', 'mixamorig:RightUpLeg', 'thigh_r'], 'l_hip': ['LeftUpLeg', 'LeftHip', 'lThigh', 'mixamorig:LeftUpLeg', 'thigh_l'],
    'r_knee': ['RightLeg', 'RightKnee', 'rShin', 'mixamorig:RightLeg', 'calf_r'], 'l_knee': ['LeftLeg', 'LeftKnee', 'lShin', 'mixamorig:LeftLeg', 'calf_l'],
    'r_ankle': ['RightFoot', 'RightAnkle', 'rFoot', 'mixamorig:RightFoot', 'foot_r'], 'l_ankle': ['LeftFoot', 'LeftAnkle', 'lFoot', 'mixamorig:LeftFoot', 'foot_l'],
    'r_toe': ['RightToeBase', 'RightToe', 'mixamorig:RightToeBase', 'ball_r'], 'l_toe': ['LeftToeBase', 'LeftToe', 'mixamorig:LeftToeBase', 'ball_l'],
    # (100STYLE / XSens: RightCollar = clavicle, RightShoulder = the upper arm joint - last, CMU's RightShoulder is its clavicle)
    'r_sh': ['RightArm', 'RightShoulder2', 'rShldr', 'mixamorig:RightArm', 'upperarm_r', 'RightShoulder'], 'l_sh': ['LeftArm', 'LeftShoulder2', 'lShldr', 'mixamorig:LeftArm', 'upperarm_l', 'LeftShoulder'],
    'r_el': ['RightForeArm', 'RightElbow', 'rForeArm', 'mixamorig:RightForeArm', 'lowerarm_r'], 'l_el': ['LeftForeArm', 'LeftElbow', 'lForeArm', 'mixamorig:LeftForeArm', 'lowerarm_l'],
    'r_wr': ['RightHand', 'RightWrist', 'rHand', 'mixamorig:RightHand', 'hand_r'], 'l_wr': ['LeftHand', 'LeftWrist', 'lHand', 'mixamorig:LeftHand', 'hand_l'],
    'neck': ['Neck', 'neck', 'mixamorig:Neck', 'neck_01'], 'head': ['Head', 'head', 'mixamorig:Head'],
    'head_top': ['Head_end', 'head_end', 'HeadTop_End', 'mixamorig:HeadTop_End', 'Head_Nub'],
    'r_fing': ['RightHandIndex1', 'RightFingerBase', 'RightHandMiddle1', 'mixamorig:RightHandMiddle1', 'RightHand_end', 'middle_01_r'],
    'l_fing': ['LeftHandIndex1', 'LeftFingerBase', 'LeftHandMiddle1', 'mixamorig:LeftHandMiddle1', 'LeftHand_end', 'middle_01_l'],
}
OPTIONAL = {'head_top': 'head', 'r_fing': 'r_wr', 'l_fing': 'l_wr'}  # missing -> copy of this joint (+ 20 cm up, set in load)


def _pick(P, key):
    for nm in NAMES[key]:
        if nm in P: return nm
    raise KeyError(f'BVH: no joint for {key} (tried {NAMES[key]})')


def hn_of(P): return _pick(P, 'head')


def _smooth(x, sig):
    if sig <= 0: return x
    r = int(3 * sig) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    xp = np.concatenate([np.repeat(x[:1], r), x, np.repeat(x[-1:], r)])
    return np.convolve(xp, k, 'valid')


# ---------- foot contact ----------
def _ik_knee(hip, an, knee0, L1, L2):
    """Knee for a hip and a moved ankle, bones L1 / L2, bending toward the old knee (vectors, all frames)."""
    d = an - hip; D = np.linalg.norm(d, axis=1, keepdims=True); D = np.maximum(D, 1e-6)
    Dc = np.clip(D, np.abs(L1 - L2)[:, None] + 1e-6, (L1 + L2)[:, None] - 1e-6); u = d / D
    a = (L1[:, None] ** 2 - L2[:, None] ** 2 + Dc ** 2) / (2 * Dc); h = np.sqrt(np.maximum(0.0, L1[:, None] ** 2 - a * a))
    pole = knee0 - hip; pole = pole - (pole * u).sum(1, keepdims=True) * u
    pn = np.linalg.norm(pole, axis=1, keepdims=True); pole = np.where(pn > 1e-6, pole / np.maximum(pn, 1e-6), 0.0)
    return hip + u * a + pole * h


def _lock_feet(J, up, floor, k, fps):
    """Foot locking (11. 12.): while a foot bears weight (low and slow) its ankle stays on one spot of the floor, at the
    drawn ankle height; the toe moves with it, the knee follows by 2-bone IK at the clip's own bone lengths. In and out
    over 3 frames, so the foot does not snap. Removes mocap creep and a foot that hovers ~1 cm (marker offset)."""
    J = dict(J); ramp = 3
    for sd in 'rl':
        a, t, kn, hp = J[sd + '_ankle'], J[sd + '_toe'], J[sd + '_knee'], J[sd + '_hip']
        h = (a @ up - floor) * k; v = np.linalg.norm(np.gradient(a, axis=0), axis=1) * fps * k
        pl = (h < B.ANKLE_H + 45) & (v < 350)
        runs, i = [], 0
        while i < len(pl):  # runs of planted frames, at least 3 long
            if pl[i]:
                j = i
                while j < len(pl) and pl[j]: j += 1
                if j - i >= 3: runs.append((i, j))
                i = j
            else: i += 1
        if not runs: continue
        tgt = a.copy(); w = np.zeros(len(a))
        for (i0, i1) in runs:
            c = np.median(a[i0:i1], axis=0); c = c - (c @ up) * up + (floor + B.ANKLE_H / k) * up
            for f in range(max(0, i0 - ramp), min(len(a), i1 + ramp)):
                wf = 1.0 if i0 <= f < i1 else (1.0 - (i0 - f) / (ramp + 1) if f < i0 else 1.0 - (f - i1 + 1) / (ramp + 1))
                wf = wf * wf * (3 - 2 * wf)
                if wf > w[f]: w[f] = wf; tgt[f] = c
        dlt = (tgt - a) * w[:, None]
        L1 = np.linalg.norm(kn - hp, axis=1); L2 = np.linalg.norm(a - kn, axis=1)
        a2 = a + dlt
        J[sd + '_ankle'] = a2; J[sd + '_toe'] = t + dlt; J[sd + '_knee'] = _ik_knee(hp, a2, kn, L1, L2)
    return J


# ---------- retarget ----------
def load(path, fps=25.0, t0=0.0, t1=None, up='Y', loop=None, inplace=None):
    """Read a clip and resample it to fps. Returns a Motion (all frames in the body frame, character units).
    loop (11. 12., W2.1): True / seconds = run mode, the clip's best cycle repeated with the root carried on (loop_tracks)."""
    return Motion(*_load_raw(path, fps, t0, t1, up, loop, inplace))


def _load_raw(path, fps=25.0, t0=0.0, t1=None, up='Y', loop=None, inplace=None):
    """load() up to the Motion: (J, Rh, clip, ui, fps, P, R)"""
    clip = parse(path)
    F = clip['frames']
    if len(F) > 2 and np.abs(F[0, 6:] - F[1, 6:]).max() > 20.0:  # cgspeed CMU files start with a T-pose frame: skip it
        clip['frames'] = F[1:]
    P, R = fk(clip)
    n = len(clip['frames']); T = np.arange(n) * clip['dt']
    t1 = T[-1] if t1 is None else min(t1, T[-1]); tq = np.arange(t0, t1 + 1e-9, 1.0 / fps)
    ui = 'XYZ'.index(up)
    if up == 'Y' and os.environ.get('RM_BVHZUP_OLD') != '1':  # 14. 12. night: Z-up files (Quaternius UAL out of Blender)
        try:
            d_ = np.abs(P[_pick(P, 'head')][0] - P[_pick(P, 'hips')][0])
            if d_[2] > 2.0 * d_[1]: ui = 2
        except KeyError: pass
    def res(a):  # resample a (n, 3) track
        return np.stack([np.interp(tq, T, a[:, k]) for k in range(3)], -1)
    J = {}
    for k_ in NAMES:
        try: J[k_] = res(P[_pick(P, k_)])
        except KeyError:
            if k_ not in OPTIONAL: raise
            J[k_] = None
    clip['_up'] = ui
    hn = _pick(P, 'head'); Rh = R[hn]
    idx = np.clip(np.round(tq / clip['dt']).astype(int), 0, n - 1); Rh = Rh[idx]
    if inplace and os.environ.get('RM_BVHINPLACE_OLD') != '1': J = add_travel(J, ui, fps, inplace)
    if loop: J, Rh = loop_tracks(J, Rh, ui, fps, loop)
    return J, Rh, clip, ui, fps, P, R


# ---------- an in-place cycle made to travel (14. 12. 2026) ----------
def _stance_vel(J, ui, fps):
    """Per frame: minus the horizontal velocity (clip units / s) of the foot that bears weight, against the hips - what the
    body would move at if that foot stood; NaN rows where no foot clearly bears weight (flight, double support)."""
    _yaw, _hc, up = _heading(J, ui)
    def hz(v): return v - np.multiply.outer(v @ up, up)
    o = .5 * (J['r_hip'] + J['l_hip'])
    kj = 'toe' if J.get('r_toe') is not None and J.get('l_toe') is not None else 'ankle'  # the ball of the foot: a creep walks on it, heel up
    hr, hl = J['r_' + kj] @ up, J['l_' + kj] @ up
    vr = hz(np.gradient(J['r_' + kj] - o, axis=0)) * fps; vl = hz(np.gradient(J['l_' + kj] - o, axis=0)) * fps
    legw = np.median(np.linalg.norm(J['r_knee'] - J['r_hip'], axis=1) + np.linalg.norm(J['r_ankle'] - J['r_knee'], axis=1))
    gap = .02 * legw; low = min(hr.min(), hl.min()) + .05 * legw  # "bears weight": clearly the lower ankle and within ~4 cm of the floor
    v = np.full((len(hr), 3), np.nan)
    mr = (hr < hl - gap) & (hr < low); ml = (hl < hr - gap) & (hl < low)
    v[mr] = -vr[mr]; v[ml] = -vl[ml]
    return v, legw


def travel_speed(J, ui, fps):
    """(clip units per second, unit direction) an in-place walk / run / creep cycle would cover: the median of what the
    weight-bearing foot implies (_stance_vel). The direction is the stride's own: a creep with the pelvis turned still goes
    where the feet walk, not where the pelvis points."""
    v, _l = _stance_vel(J, ui, fps); v = v[~np.isnan(v[:, 0])]
    if len(v) < 3: return 0.0, Motion._ax(ui, 1)
    m = np.median(v, axis=0); n = float(np.linalg.norm(m))
    return (n, m / n) if n > 1e-9 else (0.0, Motion._ax(ui, 1))


def add_travel(J, ui, fps, inplace):
    """14. 12.: Mixamo "In Place" cycles (Walking, Running, Crouched_Walking ...) keep the hips on one spot and the feet
    slide. "inplace": true gives the hips the travel the sliding feet imply, frame by frame (the weight-bearing foot stands;
    gaps filled, smoothed over 0.1 s, kept on the stride's straight line), a number = that many m/s at an even speed along
    the same line. Foot locking and run mode ("loop") then work as with a recorded walk.
    RM_BVHINPLACE_OLD=1 = the key is ignored (the figure steps on the spot)."""
    spd, f0 = travel_speed(J, ui, fps); n = len(J['hips'])
    if inplace is True:
        v, _l = _stance_vel(J, ui, fps); a = v @ f0; ok = ~np.isnan(a)
        if ok.sum() >= 3:
            a = np.interp(np.arange(n), np.flatnonzero(ok), a[ok]); a = np.maximum(_smooth(a, .1 * fps), 0.0)
            a = a * (spd / (a.mean() or 1.0))  # the cycle covers what the median speed says
        else: a = np.full(n, spd)
        dist = np.concatenate([[0.0], np.cumsum(.5 * (a[1:] + a[:-1]) / fps)])
    else:
        legw = np.median(np.linalg.norm(J['r_knee'] - J['r_hip'], axis=1) + np.linalg.norm(J['r_ankle'] - J['r_knee'], axis=1))
        dist = np.arange(n) / fps * float(inplace) * 1000.0 * legw / (B.THIGH + B.SHANK)
    d = np.outer(dist, f0)
    return {k: (v_ + d if v_ is not None else None) for k, v_ in J.items()}


# ---------- run mode: a looped clip (11. 12. 2026, W2.1) ----------
LOOP_S = 60.0  # "loop": true = this many seconds of motion (a number = that many)


def _heading(J, ui):
    """Raw heading (rad) and the horizontal hip centre of every frame, as Motion measures them (unsmoothed)."""
    up = np.zeros(3); up[ui] = 1.0
    def hz(v): return v - np.multiply.outer(v @ up, up)
    right = hz(J['r_hip'] - J['l_hip']) + .5 * hz(J['r_sh'] - J['l_sh']); fwd = np.cross(up, right)
    a0, a1 = Motion._ax(ui, 0), Motion._ax(ui, 1)
    return np.unwrap(np.arctan2(fwd @ a0, fwd @ a1)), hz(.5 * (J['r_hip'] + J['l_hip'])), up


def loop_seam(J, ui, fps, min_s=.5):
    """The best loop in a clip: frames i < j (j - i >= min_s) whose body poses (every joint against the hips, in the heading frame,
    plus its velocity) match most closely. Returns (i, j, cost in mm per joint at character scale)."""
    yaw, hc, up = _heading(J, ui); n = len(yaw); keys = [k for k in NAMES if J.get(k) is not None]
    a0, a1 = Motion._ax(ui, 0), Motion._ax(ui, 1)
    f = np.sin(yaw)[:, None] * a0 + np.cos(yaw)[:, None] * a1; r = np.cross(f, up)
    o = .5 * (J['r_hip'] + J['l_hip'])
    feat = np.stack([np.stack([((J[k] - o) * f).sum(1), ((J[k] - o) * r).sum(1), J[k] @ up], -1) for k in keys], 1)  # (n, joints, 3)
    vel = np.gradient(feat, axis=0)
    legw = np.median(np.linalg.norm(J['r_knee'] - J['r_hip'], axis=1) + np.linalg.norm(J['r_ankle'] - J['r_knee'], axis=1))
    k = (B.THIGH + B.SHANK) / legw; m = max(2, int(round(min_s * fps)))
    best = None
    for i in range(0, n - m):
        d = np.linalg.norm(feat[i + m:] - feat[i], axis=2).mean(1) + 3.0 * np.linalg.norm(vel[i + m:] - vel[i], axis=2).mean(1)
        jj = int(np.argmin(d)); c = float(d[jj]) * k
        if best is None or c < best[2] - 1e-9: best = (i, i + m + jj, c)
    if best is None: raise SystemExit(f'mocap loop: the clip is shorter than {2 * min_s:.1f} s - no loop to find')
    return best


def loop_tracks(J, Rh, ui, fps, loop):
    """Run mode: the clip up to frame j, then the cycle i..j-1 again and again, each copy moved on by the hips' travel over
    one cycle (the root carries on: the figure keeps walking / running). Each copy moves on straight along frame 0's
    heading and keeps frame i's turn, so the path does not curve (CMU 02_01 drifts ~8 deg off its heading, ~1 deg a cycle:
    looped as recorded it walks a circle and toward the camera); the small pose difference at the seam (and that sideways
    drift) is spread linearly over each copy and the feet are locked again afterwards (Motion), so there is no jump. Length: LOOP_S seconds, or `loop` seconds. RM_BVHLOOP_OLD=1 = the clip as it is."""
    if os.environ.get('RM_BVHLOOP_OLD') == '1': return J, Rh
    tot = int(round((LOOP_S if loop is True else float(loop)) * fps))
    i, j, _ = loop_seam(J, ui, fps); L = j - i
    yaw, hc, _ = _heading(J, ui); ck = hc[j] - hc[i]  # one cycle's travel,
    y0 = _smooth(yaw, .4 * fps)[0]  # the heading Motion.root measures the travel against (smoothed as Motion.yaw)
    f0 = math.sin(y0) * Motion._ax(ui, 0) + math.cos(y0) * Motion._ax(ui, 1); ck = (ck @ f0) * f0  # along the first frame's heading
    keys = [k for k in J if J[k] is not None]
    res = {k: J[k][i] + ck - J[k][j] for k in keys}  # a copy's first frame against frame j (small)
    w = (1.0 - np.arange(L) / L)[:, None]
    out = {k: [J[k][:j]] for k in keys}; outR = [Rh[:j]]; n_, c_ = j, ck
    while n_ < tot:
        for k in keys: out[k].append(J[k][i:j] + c_ - w * res[k])
        outR.append(Rh[i:j]); n_ += L; c_ = c_ + ck
    m = max(tot, j)
    return {k: (np.concatenate(out[k])[:m] if k in out else None) for k in J}, np.concatenate(outR)[:m]


class Motion:
    def __init__(s, J, Rh, clip, ui, fps, P, R):
        s.fps = fps; s.n = len(J['hips']); up = np.zeros(3); up[ui] = 1.0; s.up = up
        if J.get('head_top') is None:  # no head end site: the top of the head ~ 20 cm above the head joint (in clip units, from the leg)
            lw_ = np.median(np.linalg.norm(J['r_knee'] - J['r_hip'], axis=1) + np.linalg.norm(J['r_ankle'] - J['r_knee'], axis=1))
            J['head_top'] = J['head'] + up * lw_ * 200.0 / (B.THIGH + B.SHANK)
        for sd in 'rl':  # no hand bone: the hand continues the forearm
            if J.get(sd + '_fing') is None: J[sd + '_fing'] = J[sd + '_wr'] + (J[sd + '_wr'] - J[sd + '_el']) * .3
        def hz(v): return v - np.multiply.outer(v @ up, up)
        right = hz(J['r_hip'] - J['l_hip']) + .5 * hz(J['r_sh'] - J['l_sh'])
        fwd = np.cross(up, right)
        yaw = np.unwrap(np.arctan2(fwd @ s._ax(ui, 0), fwd @ s._ax(ui, 1)))
        s.yaw = _smooth(yaw, .4 * fps)  # heading (rad), smoothed
        # 11. 12.: shoulder twist against the heading (the trunk turns over the hips: reaching across, looking back, a swing of
        # the shoulders in a gesture), deg, lightly smoothed, kept within +-35 (the drawing has one torso angle)
        rs = hz(J['r_sh'] - J['l_sh']); fs = np.cross(up, rs); rp = hz(J['r_hip'] - J['l_hip']); fp = np.cross(up, rp)
        ysh = np.arctan2(fs @ s._ax(ui, 0), fs @ s._ax(ui, 1)); yp = np.arctan2(fp @ s._ax(ui, 0), fp @ s._ax(ui, 1))
        tw = (ysh - yp + np.pi) % (2 * np.pi) - np.pi  # shoulders against the pelvis (not against the smoothed heading, which lags in a turn)
        s.twist = np.degrees(_smooth(tw, .08 * fps))  # (minus the skeleton's own rest twist and clipped below, once the rest pose is known)
        # leg length -> character units
        legw = np.median(np.linalg.norm(J['r_knee'] - J['r_hip'], axis=1) + np.linalg.norm(J['r_ankle'] - J['r_knee'], axis=1))
        s.k = (B.THIGH + B.SHANK) / legw
        # floor: the planted ankle level (5th percentile of the lower ankle) minus the drawn ankle height
        low = np.minimum(J['l_ankle'] @ up, J['r_ankle'] @ up)
        s.floor = np.percentile(low, 5) - B.ANKLE_H / s.k
        s.lock = os.environ.get('RM_BVHLOCK_OLD') != '1'
        if s.lock: J = _lock_feet(J, up, s.floor, s.k, fps)
        s.J = J; s.Rh = Rh; s.ui = ui; s.y0 = s.yaw[0]
        # rest pose (all rotations zero): the skeleton's own neutral - the drawing is neutral there. Head forward / right in the
        # head's own frame, the trunk's built-in lean and the foot's built-in pitch are measured on it, not on the first frame
        if clip is None:  # 11. 12.: joint positions only (video pose, engine/bvh.load_positions): no rest skeleton. The head frame
            # Rh is built as columns (right, up, forward), so its own forward is +z; the trunk is upright and the foot pitch is the
            # clip's median (a standing / walking clip), the shoulders square to the hips at rest
            s.hf = np.array([0.0, 0.0, 1.0]); s.hr = np.array([1.0, 0.0, 0.0]); s.lean0 = 0.0
            ft = []
            for i_ in range(s.n):
                f_, r_ = s.frame(i_)
                for sd in 'rl':
                    d = J[sd + '_toe'][i_] - J[sd + '_ankle'][i_]; ft.append(math.atan2(d @ up, d @ f_))
            s.foot0 = float(np.median(ft)) if ft else 0.0; tw0 = 0.0
        else:
            c0 = dict(clip); c0['frames'] = _rest_row(clip); P0, R0 = fk(c0)
            J0 = {k: P0[_pick(P0, k)][0] for k in NAMES if k not in OPTIONAL}
            r0 = hz(J0['r_hip'] - J0['l_hip']) + .5 * hz(J0['r_sh'] - J0['l_sh']); r0 /= np.linalg.norm(r0); f0 = np.cross(up, r0)
            Rh0 = R0[hn_of(P0)][0]
            s.hf = Rh0.T @ f0; s.hr = Rh0.T @ r0
            sp0 = J0['neck'] - .5 * (J0['r_hip'] + J0['l_hip']); s.lean0 = math.degrees(math.atan2(sp0 @ f0, sp0 @ up))
            ft = []
            for sd in 'rl':
                d = J0[sd + '_toe'] - J0[sd + '_ankle']; ft.append(math.atan2(d @ up, d @ f0))
            s.foot0 = float(np.mean(ft))
            rs0, rp0 = hz(J0['r_sh'] - J0['l_sh']), hz(J0['r_hip'] - J0['l_hip'])
            tw0 = math.degrees(math.atan2(np.cross(rp0, rs0) @ up, rp0 @ rs0))
        s.twist = np.clip(s.twist - tw0, -35.0, 35.0)

    @staticmethod
    def _ax(ui, k):  # the two horizontal axes for a given up axis
        h = [a for a in range(3) if a != ui]; v = np.zeros(3); v[h[k]] = 1.0; return v

    def frame(s, i, turn=True):
        """Body frame at sample i: (forward, right) unit vectors (horizontal). turn=False: the heading of frame 0."""
        y = s.yaw[i] if turn else s.y0
        a0, a1 = s._ax(s.ui, 0), s._ax(s.ui, 1)
        f = math.sin(y) * a0 + math.cos(y) * a1
        r = np.cross(f, s.up)
        return f, r

    def local(s, i, turn=True):
        """Every joint at sample i in body coordinates relative to the hips: (forward, right, height above floor) x k."""
        f, r = s.frame(i, turn); o = .5 * (s.J['r_hip'][i] + s.J['l_hip'][i])  # origin = between the hip joints (body.py's pelvis)
        out = {}
        for k_, p in s.J.items():
            d = p[i] - o
            out[k_] = np.array([d @ f, d @ r, (p[i] @ s.up - s.floor)]) * s.k
        return out

    def root(s, i, turn=False):
        """Hip travel since sample 0 in the frame-0 body frame (forward, right) x k (screen motion of the whole figure)."""
        f, r = s.frame(0, False); d = .5 * (s.J['r_hip'][i] + s.J['l_hip'][i] - s.J['r_hip'][0] - s.J['l_hip'][0])
        return float(d @ f * s.k), float(d @ r * s.k)

    def head(s, i):
        """Head yaw against the body (deg, + = to the character's left), pitch (+ = up), roll (+ = toward its right)."""
        f, r = s.frame(i); hf = s.Rh[i] @ s.hf; hr = s.Rh[i] @ s.hr
        yaw = math.degrees(math.atan2(np.cross(f, hf) @ s.up, hf @ f))
        pitch = math.degrees(math.asin(max(-1.0, min(1.0, hf @ s.up))))
        roll = math.degrees(math.asin(max(-1.0, min(1.0, -(hr @ s.up)))))
        return yaw, pitch, roll

    def pose(s, i, ab, ns=-1.0, turn=False, mir=False):
        """Body geometry for charfmt at sample i, drawn at body angle ab (deg). Returns dict(BG, arms3d, head, lean, root).
        mir (11. 12.): the actor's mirror image (left and right swapped, sideways coordinates negated) - drawn on charfmt's
        mirrored canvas (a figure facing left) it gives the actor's TRUE handedness: the right hand stays the right hand when
        the figure turns through the front (else the mirrored canvas swapped the hands there, ~60 % of the outline in a frame)."""
        L = s.local(i)
        if mir:
            sw = {'r': 'l', 'l': 'r'}
            L = {(sw[k[0]] + k[1:] if k[:2] in ('r_', 'l_') else k): v * np.array([1.0, -1.0, 1.0]) for k, v in L.items()}
        legs, lat = [], []
        for side in 'rl':  # near = the character's right side (front view: screen left, charfmt NS)
            h, kn, an, to = L[side + '_hip'], L[side + '_knee'], L[side + '_ankle'], L[side + '_toe']
            def sg(q): return (float(q[0]), float(B.FLOOR - q[2]))  # sagittal: x forward, y down
            d = to - an; fa = math.atan2(d[2], d[0]) - s.foot0
            legs.append((sg(h), sg(kn), sg(an), fa)); lat.append([float(h[1]), float(kn[1]), float(an[1])])
        hy = .5 * (legs[0][0][1] + legs[1][0][1])
        sp = L['neck'] - .5 * (L['r_hip'] + L['l_hip'])
        lean = math.degrees(math.atan2(sp[0], sp[2])) - s.lean0
        BG = {'legs': legs, 'lat': lat, 'hip_y': hy, 'pelvis_dy': hy - B.HIP_Y, 'phase': None, 'lean': lean, 'bvh': True}
        arms = {}
        for side in 'rl':
            sh, el, wr = L[side + '_sh'], L[side + '_el'], L[side + '_wr']
            arms[side] = (el - sh, wr - el)
        yaw = 0.0
        if turn: yaw = math.degrees(s.yaw[i] - s.y0)
        tw = float(s.twist[i]) if os.environ.get('RM_BVHTWIST_OLD') != '1' else 0.0
        hd = s.head(i)
        if mir: tw = -tw; hd = (-hd[0], hd[1], -hd[2])
        return {'BG': BG, 'arms': arms, 'head': hd, 'root': s.root(i), 'turn': yaw, 'L': L, 'twist': tw}


def _head_centre(ch, ab, ah, ps):
    """Centre of the drawn head (the head part's box) in the arms' coordinates at body angle ab, head angle ah."""
    from . import charfmt as CF
    b_, h_ = abs(ab), abs(ah)
    if b_ > 90: b_ = 180.0 - b_
    if h_ > 90: h_ = 180.0 - h_
    p = next(q for q in ch['parts'] if q['id'] == 'head')
    pts, mir = CF._part_points(ch, p, b_, h_)
    xs = [q[0] for q in pts]; ys = [q[1] for q in pts]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    if mir:
        px = ch['groups'][p['group']].get('pivot', [0, 0])[0]; cx = 2 * px - cx
    return cx, cy + float(ps.get('dip', 0.0))


def _part_centre(ch, pid, ab, ah, ps):
    """11. 12.: centre of a drawn head part (mouth, ear, ear2) in the arms' coordinates, as _head_centre; None if the char has
    no such part."""
    from . import charfmt as CF
    b_, h_ = abs(ab), abs(ah)
    if b_ > 90: b_ = 180.0 - b_
    if h_ > 90: h_ = 180.0 - h_
    p = next((q for q in ch['parts'] if q['id'] == pid), None)
    if p is None: return None
    pts, mir = CF._part_points(ch, p, b_, h_, ps.get('mouth'))
    if not pts: return None
    cx = sum(q[0] for q in pts) / len(pts); cy = sum(q[1] for q in pts) / len(pts)
    if mir:
        px = ch['groups'][p['group']].get('pivot', [0, 0])[0]; cx = 2 * px - cx
    return cx, cy + float(ps.get('dip', 0.0))


SIP = os.environ.get('RM_BVHSIP_OLD') != '1'  # 11. 12.: a bottle hand stays below / forward of the drawn mouth, a receiver hand between ear and mouth
MUG_DX, MUG_DY0, MUG_DY1, MUG_DYF = 230.0, 45.0, 60.0, 70.0  # tuned on CMU 13_09 frames (face .6, -.6, 1, 0)
MOUTHX = os.environ.get('RM_BVHMOUTHX_OLD') != '1'  # 11. 12. (W1.3): the hand at the mouth has a forward limit too (mirrored figures)
MUG = os.environ.get('RM_BVHMUG_OLD') != '1'  # 11. 12. (W1.3): a mug (cup / coffee) hand sits beside the drawn mouth, not above it


def proj(v, ab, ns=-1.0):
    """A body-frame vector (forward, right, up) -> charfmt local screen (x, y down) at body angle ab."""
    a = math.radians(ab)
    return (float(v[0] * math.sin(a) + ns * v[1] * math.cos(a)), float(-v[2]))


HANDED = os.environ.get('RM_BVHHANDED_OLD') != '1'  # 11. 12.: a figure facing left keeps the actor's handedness (Motion.pose mir)
TURN = os.environ.get('RM_BVHTURN_OLD') != '1'  # 11. 12.: the clip's own turning turns the drawn figure (story "turn": false = off)


DEPTH = os.environ.get('RM_BVHDEPTH_OLD') != '1'  # 11. 12.: walking toward / away from the camera changes the figure's size


def depth_scale(mo, i, ab, depth=None):
    """11. 12.: weak perspective for the clip's travel toward the camera. depth = None (camera 6 m away), a number (metres), a
    dict {"cam": m, "horizon": px} or False / 0 = off. -> (size factor, horizon px or None). The camera looks along the figure's
    view: a body at angle ab faces the camera at 0 deg, so its forward travel at 0 deg comes straight at the lens."""
    if not DEPTH or depth is False or depth == 0: return 1.0, None
    cam = 6.0; hor = None
    if isinstance(depth, (int, float)) and not isinstance(depth, bool): cam = float(depth)
    elif isinstance(depth, dict): cam = float(depth.get('cam', 6.0)); hor = depth.get('horizon')
    fx, rx = mo.root(i); a = math.radians(abs(ab))
    from . import charfmt as CF
    z = (fx * math.cos(a) - CF.NS * rx * math.sin(a)) / 1000.0  # metres toward the camera
    return max(.55, min(1.6, cam / max(.5, cam - z))), hor


def hand_shape(spec, side, t, grip=None, blend=.2):
    """11. 12.: the drawn hand shape for clip side 'r' / 'l' at t seconds of the clip. CMU has no fingers, so the shape comes from
    the story: spec = "fist" (both hands), {"r": "fist", "l": "open"}, or a list of spans [{"from": s, "to": s, "r": ..., "l": ...,
    "both": ...}] in clip seconds (outside the spans: relaxed), blended over `blend` s at each edge. A hand that holds something
    (grip = its side) is a fist unless a span says otherwise. -> shape name or (a, b, k) for charfmt's blend."""
    dflt = 'fist' if grip == side else 'relaxed'
    if not spec: return dflt
    if isinstance(spec, str): return spec
    if isinstance(spec, dict): return spec.get(side) or spec.get('both') or dflt
    best = None
    for sp in spec:
        a, b = float(sp.get('from', 0.0)), float(sp.get('to', 1e9)); sh = sp.get(side) or sp.get('both')
        if not sh: continue
        if a - blend <= t <= b + blend:
            k = 1.0 if a <= t <= b else max(0.0, 1.0 - (a - t if t < a else t - b) / blend)
            if best is None or k > best[1]: best = (sh, k)
    if best is None: return dflt
    sh, k = best
    return sh if k >= .999 else (dflt, sh, k)


def active_hand(mo):
    """11. 12.: the clip side ('r' / 'l') whose wrist comes closest to the head (the hand that drinks, phones, smokes)."""
    if getattr(mo, '_active', None) is None:
        hc = .5 * (mo.J['head'] + mo.J['head_top'])
        d = {sd: np.percentile(np.linalg.norm(mo.J[sd + '_wr'] - hc, axis=1), 10) for sd in 'rl'}
        mo._active = min(d, key=d.get)
    return mo._active


MIRROR_W = 5.0  # deg: a turn through the front (0) or the back (180) dissolves between the two mirrored drawings over +-this


def draw_frame(c, ch, mo, i, ab, x, y, s, base_pose=None, along=None, turn=None, depth=None, hands=None, grip=None, grip_kind=None):
    """See _draw_frame. 11. 12.: when the clip's turning carries the body through the front or the back, the drawing changes
    side there (the unmirrored and the mirrored front differ: near arm, hair parting, shoes - one frame flipped ~60 % of the
    outline). As charfmt.draw_spec does for an engine turn (front_side), the two drawings dissolve over +-MIRROR_W deg:
    the side being left underneath, opaque, the side being entered on top at k. RM_BVHMIRROR_OLD=1 = hard switch."""
    tn = TURN if turn is None else bool(turn)
    if tn and os.environ.get('RM_BVHMIRROR_OLD') != '1':
        abd = ((ab + math.degrees(mo.yaw[i] - mo.y0)) + 180.0) % 360.0 - 180.0; W = MIRROR_W
        if abs(abd) < W: k = (W - abd) / (2 * W)  # +W: the right-hand drawing (k 0), -W: the mirrored one (k 1)
        elif abs(abd) > 180.0 - W: e = (abd % 360.0) - 180.0; k = (W + e) / (2 * W)  # 180-W (+) -> 0, -(180-W) -> 1
        else: k = None
        if k is not None:
            k = max(0.0, min(1.0, k)); k = k * k * (3 - 2 * k)
            a_ = dict(c=c, ch=ch, mo=mo, i=i, ab=ab, x=x, y=y, s=s, base_pose=base_pose, along=along, turn=tn, depth=depth, hands=hands, grip=grip, grip_kind=grip_kind)
            if k < .01: return _draw_frame(**a_, sgf=1.0)
            if k > .99: return _draw_frame(**a_, sgf=-1.0)
            under, over = (1.0, -1.0) if k <= .5 else (-1.0, 1.0); ko = k if k <= .5 else 1.0 - k
            from . import charfmt as CF
            n0 = len(CF._REC[0]['hands']) if CF._REC[0] is not None else 0
            ps = _draw_frame(**a_, sgf=under)
            c.saveLayerAlpha(None, int(round(255 * ko)))
            _draw_frame(**a_, sgf=over)
            c.restore()
            if CF._REC[0] is not None: del CF._REC[0]['hands'][n0 + len(CF._REC[0]['hands'][n0:]) // 2:]  # (the faint copy's hands are not the held ones)
            return ps
    return _draw_frame(c, ch, mo, i, ab, x, y, s, base_pose, along, tn, depth, hands, grip, grip_kind=grip_kind)


def _draw_frame(c, ch, mo, i, ab, x, y, s, base_pose=None, along=None, turn=None, depth=None, hands=None, grip=None, sgf=None, grip_kind=None):
    """Draw sample i of Motion mo with charfmt character ch at body angle ab; (x, y) = the feet of frame 0 on screen, s =
    scale (character units -> px). The figure moves with the clip's hip travel. Returns the pose used.
    11. 12.: turn (default on, RM_BVHTURN_OLD=1 off): the body angle follows the clip's heading since its first frame, so an
    actor who turns round is drawn turning (past 90 deg the back view, past 0 the mirrored side); the shoulders turn over the
    hips by the clip's twist (RM_BVHTWIST_OLD=1 off): the torso, shoulders and head base are drawn at the shoulder angle, the
    legs at the heading."""
    from . import charfmt as CF
    ns = CF.NS; tn = TURN if turn is None else bool(turn)
    abd = ab + (math.degrees(mo.yaw[i] - mo.y0) if tn else 0.0)
    if tn:  # the figure looks the way it faces: keep within -180..180 (a full turn comes back to the start drawing)
        abd = (abd + 180.0) % 360.0 - 180.0
    sg = -1.0 if abd < 0 or (abd == 0 and math.copysign(1.0, abd) < 0) else 1.0
    if sgf is not None and sgf != sg:  # drawn as the other side's drawing (the dissolve through the front / back, draw_frame)
        sg = sgf; abd = 0.0 * sgf if abs(abd) < 90 else 180.0 * sgf
    mir = sg < 0 and HANDED
    fr = mo.pose(i, ab, ns, turn=tn, mir=mir)
    yaw, pitch, roll = fr['head']
    AB = abs(abd)  # facing left = the mirrored drawing of the clip (charfmt.draw flips the canvas):
    # all geometry at |angle|, the mirror does the rest
    a = math.radians(AB); sa, ca = math.sin(a), math.cos(a)
    tw = fr.get('twist', 0.0)  # the heading weighs hips 1 : shoulders .5, so the shoulders sit 2/3 of the twist off it, the hips 1/3
    ABt = max(0.0, min(180.0, AB + tw * 2 / 3)); ABl = max(0.0, min(180.0, AB - tw / 3))
    at_ = math.radians(ABt)
    ps = dict(CF.DEF_POSE); ps.update(base_pose or {})
    ps['body'] = sg * ABt if ABt > 0 else (-0.0 if sg < 0 else 0.0)
    if tw: ps['legs_body'] = sg * ABl if ABl > 0 else (-0.0 if sg < 0 else 0.0)
    ps['head'] = sg * (AB + max(-70.0, min(70.0, yaw)))
    ps['tilt'] = -5.0 + max(-40.0, min(40.0, -pitch * sa + roll * ca))
    ps['body_geo'] = fr['BG']
    # arms: the character's own shoulders at the torso's angle (charfmt's mapping), the clip's bone directions at its bone lengths
    near0, far0 = CF.arms_local(ch, ('down', 'down'), 1.0, ang=ABt)
    A = ch.get('arm') or {}; U, Fo = float(A.get('upper', 300)), float(A.get('fore', 260))
    L = fr['L']; hc_clip = .5 * (L['head'] + L['head_top'])
    hc_draw = _head_centre(ch, ABt, AB + max(-70.0, min(70.0, yaw)), ps)
    tcam = np.array([math.cos(a), -ns * math.sin(a), 0.0])  # toward the camera in the body frame (forward, right, up)
    chest = .5 * (L['r_sh'] + L['l_sh'])
    ps['_near_side'] = 'l' if mir else 'r'  # the clip side drawn as charfmt's near arm (charfmt.hand_at near=True)
    for key, side, base in (('arm_near', 'r', near0), ('arm_far', 'l', far0)):
        if base is None: continue
        up_, fo_ = fr['arms'][side]
        def unit(v): n = np.linalg.norm(v) or 1.0; return v / n
        e = proj(unit(up_) * U, AB, ns); h = proj(unit(fo_) * Fo, AB, ns)
        sh = base[0]; el = (sh[0] + e[0], sh[1] + e[1]); hd = (el[0] + h[0], el[1] + h[1])
        hs = base[3]
        if os.environ.get('RM_BVHHAND_OLD') != '1' and (hands or grip):  # 11. 12.: closed hands (fist, point, pinch ...) from the story
            hsh = hand_shape(hands, ({'r': 'l', 'l': 'r'}[side] if mir else side), i / mo.fps, grip)  # (the actor's own side)
            if isinstance(hsh, tuple): hs = CF._HS(hsh[1]); hs.mix = hsh
            else: hs = hsh
        wcs = 0.0
        if os.environ.get('RM_BVHARM_OLD') != '1':
            # a hand at the face (drink, phone, chin, head in hands): the drawn head is not where the actor's head was relative
            # to the shoulders, so the hand goes to the same spot relative to the DRAWN head, the arm by 2-bone IK
            wr = L[side + '_wr']; dist = float(np.linalg.norm(wr - hc_clip))
            wc = min(1.0, max(0.0, (520.0 - dist) / 160.0))  # within ~36 cm of the head centre: fully relative to the drawn head, gone by 52 cm; wc = wc * wc * (3 - 2 * wc)
            wcs = wc
            if wc > 0:
                off = proj(wr - hc_clip, AB, ns); tg = (hc_draw[0] + off[0], hc_draw[1] + off[1])
                if grip is not None and grip == ({'r': 'l', 'l': 'r'}[side] if mir else side) and grip_kind != 'ear':  # 11. 12.: a hand holding a bottle /
                    # cup / receiver at the face stays forward of and below the mouth (the thing reaches the lips, the fist does not
                    # cover the face - in 3/4 the actor's hand projected straight onto the drawn face)
                    tg = (tg[0] + 120.0 * wc * max(.45, sa), tg[1] + 120.0 * wc)
                    mo_ = _part_centre(ch, 'mouth', ABt, AB + max(-70.0, min(70.0, yaw)), ps) if SIP else None
                    if mo_ is not None:  # the actor tipping the head back lifts the hand above the drawn mouth (the bottle lay over
                        # the forehead, CMU 13_09): the fist stays forward of the lips, at most a little above them (bottom up)
                        if MOUTHX:  # 11. 12.: also no further forward than a hand's width past that line: a figure facing left (the
                            # actor's handedness kept, HANDED) mirrors the hand's sideways offset, which put it a forearm in front of the face
                            lo_ = mo_[0] + (MUG_DX if grip_kind == 'mug' else 210.0) * max(.6, sa); tg = (min(tg[0], lo_ + 40.0), tg[1])
                        if grip_kind == 'mug':  # 11. 12. (W1.3): the handle in the fist, the mug between the fist and the lips: the
                            # wrist beside and below the mouth (the fist over a bottle's neck sat at eye height, a mug there hid the eyes)
                            fy_ = MUG_DYF * max(0.0, 1.0 - sa / .55)  # from the front the forearm is foreshortened: the fist stands higher over the wrist
                            tg = (max(tg[0], mo_[0] + MUG_DX * max(.6, sa)), min(mo_[1] + MUG_DY1 + fy_, max(tg[1], mo_[1] + MUG_DY0 + fy_)))
                        else:
                            tg = (max(tg[0], mo_[0] + 210.0 * max(.6, sa)), min(mo_[1] + 70.0, max(tg[1], mo_[1] - 10.0)))
                elif grip is not None and grip == ({'r': 'l', 'l': 'r'}[side] if mir else side):  # a receiver: the hand under the
                    # drawn ear on its own side of the head (the actor's hand beside the head projected onto the face in front views)
                    ot = 'l' if side == 'r' else 'r'; sx = proj(L[side + '_sh'] - L[ot + '_sh'], AB, ns)[0]; sx = 1.0 if sx >= 0 else -1.0
                    ear = (hc_draw[0] + sx * (40.0 + 50.0 * abs(ca)), hc_draw[1] + 130.0)
                    if SIP:  # 11. 12.: the receiver's grip between the drawn ear on that side and the mouth (it sat above the ear)
                        ah_ = AB + max(-70.0, min(70.0, yaw)); mo_ = _part_centre(ch, 'mouth', ABt, ah_, ps)
                        es_ = [e_ for e_ in (_part_centre(ch, k_, ABt, ah_, ps) for k_ in ('ear', 'ear2')) if e_ is not None]
                        es_ = [e_ for e_ in es_ if (e_[0] - hc_draw[0]) * sx >= 0] or es_
                        if es_ and mo_ is not None:
                            e_ = max(es_, key=lambda q: (q[0] - hc_draw[0]) * sx)
                            ear = (.5 * (e_[0] + mo_[0]) + sx * 25.0, .5 * (e_[1] + mo_[1]) + 80.0)
                    tg = (tg[0] + (ear[0] - tg[0]) * wc, tg[1] + (ear[1] - tg[1]) * wc)
                ehint = el
                if grip_kind == 'ear' and grip is not None and grip == ({'r': 'l', 'l': 'r'}[side] if mir else side):
                    dx_, dy_ = tg[0] - sh[0], tg[1] - sh[1]; dn_ = math.hypot(dx_, dy_) or 1.0; px_, py_ = -dy_ / dn_, dx_ / dn_
                    if py_ < 0: px_, py_ = -px_, -py_
                    ehint = (sh[0] + dx_ * .5 + px_ * U, sh[1] + dy_ * .5 + py_ * U)  # a receiver at the ear: the elbow bends down, not up past the head
                elif SIP and grip is not None and grip == ({'r': 'l', 'l': 'r'}[side] if mir else side):
                    # 11. 12.: a bottle at the lips: the elbow bends down in front of the chest (the actor's raised elbow, head tipped
                    # back, drew the upper arm straight up across the face)
                    dx_, dy_ = tg[0] - sh[0], tg[1] - sh[1]; dn_ = math.hypot(dx_, dy_) or 1.0; px_, py_ = -dy_ / dn_, dx_ / dn_
                    if py_ < 0: px_, py_ = -px_, -py_
                    ehint = (sh[0] + dx_ * .5 + px_ * U, sh[1] + dy_ * .5 + py_ * U)
                el2, hd2 = CF._ik2(sh, ehint, tg, U, Fo, keep=1.0)
                if ehint is not el and grip_kind == 'ear':  # the hand at the ear is only a hand-span above the shoulder: full-length bones in the picture plane
                    # put the elbow above the head. The real elbow points forward and down and the bones are foreshortened, so draw it
                    # so: the elbow out and down from the shoulder (3/4 of the upper arm), the forearm straight up to the hand
                    sxo = -1.0 if (tg[0] - hc_draw[0]) < 0 else 1.0
                    el2 = (sh[0] + sxo * U * .32, sh[1] + U * .62); hd2 = tg
                el = (el[0] + (el2[0] - el[0]) * wc, el[1] + (el2[1] - el[1]) * wc); hd = (hd[0] + (hd2[0] - hd[0]) * wc, hd[1] + (hd2[1] - hd[1]) * wc)
            # a hand reaching at the camera is drawn bigger (weak perspective, camera ~2.5 m) and its fingers foreshortened
            z = float((wr - chest) @ tcam); sz = max(.85, min(1.4, 2500.0 / max(1200.0, 2500.0 - z)))
            fl = float(np.hypot(*h)) / Fo
            mx_ = getattr(hs, 'mix', None); hs = CF._HS(str(hs)); hs.sz = sz
            if mx_: hs.mix = mx_
            hs.sz = sz; hs.fs = max(.5, min(1.0, .35 + .65 * fl)) if z > 150 else 1.0
            hv = proj(L[side + '_fing'] - wr, AB, ns); hn = math.hypot(*hv)
            if hn > 1e-3: hs.dir = (hv[0] / hn, hv[1] / hn)  # the hand's own direction (wrist bend) from the clip
        ps[key] = (sh, el, hd, hs, base[4]); ps.setdefault('_face_w', {})[{'r': 'l', 'l': 'r'}[side] if mir else side] = wcs
    fx, rx = fr['root']
    sg0 = -1.0 if ab < 0 else 1.0; a0 = math.radians(abs(ab))  # the root moves in the frame of the first frame's facing
    if along is not None:  # a pair captured together: both figures move along the same world line (A -> B at the start) =
        # screen x, so they keep their real distance (each is still drawn at its own cheated 3/4 angle; depth is dropped)
        d_ = .5 * (mo.J['r_hip'][i] + mo.J['l_hip'][i] - mo.J['r_hip'][0] - mo.J['l_hip'][0])
        dx = float(d_ @ np.asarray(along, float)) * mo.k * s
    elif tn: dx = sg0 * (fx * math.sin(a0) + ns * rx * math.cos(a0)) * s
    else: dx = sg * (fx * sa + ns * rx * ca) * s
    sc, hor = depth_scale(mo, i, ab, depth) if along is None else (1.0, None)  # (a pair moves along its line = screen x, no depth)
    if sc != 1.0:  # the figure and its sideways travel scale about the feet; with a horizon (perspective set) the feet also climb
        # toward it as the figure goes away (camera at eye height), else they stay on the drawn floor line
        if hor is not None: y = float(hor) + (y - float(hor)) * sc
        dx *= sc; s = s * sc
    CF.draw(c, ch, ps, x + dx, y - B.FLOOR * s, s)
    return ps


# ---------- story.json: a cast member driven by a clip (11. 12. 2026) ----------
# In a shot's "chars" entry:  "mocap": {"clip": "cmu:18_10", "from": 8.0, "to": 15.0, "at": "<cue word>", "speed": 1.0}
#   "along": [x, y, z] (set by the recipe "act" for a pair): the world line that is screen +x for both figures
#   clip  "cmu:<id>" = CMU clip (downloaded once into ~/rm_mocap/cmu/, outside the repo) or a path to a .bvh file
#   "loop": true | <seconds> (11. 12., W2.1, RM_BVHLOOP_OLD=1 = ignored): run mode - from / to pick the stretch, the engine
#   finds its best cycle (two matching steps), repeats it and the figure walks / runs on for 60 s (or the seconds given)
#   from / to  seconds of the clip; at = cue word where the clip starts (default: shot start); before it the first frame
#   holds, after it the last. The figure's facing ("face" / "view") gives the body angle; the clip's root moves it.
# Eyes, blinks, mouth (lip sync) and gaze come from the engine as for any figure; arms, legs, trunk and head from the clip.
CMU_URL = 'https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/{s:03d}/{id}.bvh'
_MO = {}


S100_DIR = '~/rm_mocap/100style'  # 11. 12.: 100STYLE clips (CC BY 4.0, credit "The 100STYLE Dataset - Ian Mason"), files <Style>_<Code>.bvh


S100_ZIP = 'https://zenodo.org/api/records/8127870/files/100STYLE.zip/content'  # 100STYLE.zip, 1,468,515,354 B (read 12. 12. 2026)


def _s100_fetch(p):
    """12. 12.: one 100STYLE clip out of the zenodo zip by HTTP range requests (central directory + that one member), into p.
    On any failure it leaves no file and returns: resolve() then stops with the by-hand message."""
    import io, urllib.request, zipfile
    name = os.path.basename(p); member = f'100STYLE/{name.rsplit("_", 1)[0]}/{name}'

    class _Range(io.RawIOBase):
        def __init__(self):
            r = urllib.request.urlopen(urllib.request.Request(S100_ZIP, method='HEAD'), timeout=60)
            self.n, self.p = int(r.headers['Content-Length']), 0
        def readable(self): return True
        def seekable(self): return True
        def tell(self): return self.p
        def seek(self, o, w=0):
            self.p = o if w == 0 else (self.p + o if w == 1 else self.n + o); return self.p
        def readinto(self, b):
            if self.p >= self.n: return 0
            e = min(self.p + len(b), self.n) - 1
            d = urllib.request.urlopen(urllib.request.Request(S100_ZIP, headers={'Range': f'bytes={self.p}-{e}'}), timeout=120).read()
            if len(d) > e - self.p + 1: d = d[self.p:e + 1]  # (a server that ignores Range sends the whole file)
            b[:len(d)] = d; self.p += len(d); return len(d)
    try:
        z = zipfile.ZipFile(io.BufferedReader(_Range(), 1 << 20))
        data = z.read(member)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p + '.part', 'wb').write(data); os.replace(p + '.part', p)
        print(f'mocap: {name} fetched from zenodo (100STYLE, CC BY 4.0; credit "The 100STYLE Dataset - Ian Mason")')
    except KeyError: print(f'mocap: {member} is not in 100STYLE.zip')
    except Exception as e: print(f'mocap: cannot fetch {name} from zenodo ({e}) - is zenodo.org allowed in the network settings?')


MIX_DIR = '~/rm_mocap/mixamo'  # 14. 12.: Mixamo clips (BVH through Blender, 30 fps, file name = the movement): here or in the repo
MIX_REPO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'mocap', 'mixamo')  # <name>.bvh.gz


def mix_path(name):
    for d in (os.path.expanduser(MIX_DIR), MIX_REPO):
        for ext in ('.bvh', '.bvh.gz'):
            if os.path.exists(os.path.join(d, name + ext)): return os.path.join(d, name + ext)
    return None


def resolve(clip):
    if clip.startswith('mixamo:') and os.environ.get('RM_MIXAMO_OLD') != '1':  # 14. 12.: "mixamo:Digging" (references/mocap-verbs.md)
        nm = clip[7:]
        for ext in ('.bvh.gz', '.bvh'):
            if nm.endswith(ext): nm = nm[:-len(ext)]
        p = mix_path(nm)
        if p is None: raise SystemExit(f'mocap: {clip} is not here - put {nm}.bvh (Mixamo clip as BVH) into {MIX_DIR} or '
                                       f'{nm}.bvh.gz into mocap/mixamo/ of the repo (Adobe licence: private repo only, CREDITS.md)')
        return p
    if clip.startswith('ual:') and os.environ.get('RM_UAL_OLD') != '1':  # 14. 12. night: Quaternius Universal Animation Library
        # (CC0, quaternius.com, read 14. 12.), BVH out of Blender (Z up, Unreal bone names): mocap/ual/<Name>.bvh.gz or ~/rm_mocap/ual
        nm = clip[4:].replace('.bvh.gz', '').replace('.bvh', '')
        for d in (os.path.expanduser('~/rm_mocap/ual'), os.path.join(os.path.dirname(MIX_REPO), 'ual')):
            for ext in ('.bvh', '.bvh.gz'):
                if os.path.exists(os.path.join(d, nm + ext)): return os.path.join(d, nm + ext)
        raise SystemExit(f'mocap: {clip} is not here - put {nm}.bvh into ~/rm_mocap/ual or {nm}.bvh.gz into mocap/ual/ of the repo')
    if clip.startswith('100style:'):  # 12. 12.: fetched on first use from zenodo (one clip ~0.9 MB read out of the 1.5 GB zip by
        # HTTP range requests; needs zenodo.org allowed in the session's network settings). RM_S100FETCH_OLD=1 = file by hand only
        p = os.path.join(os.path.expanduser(S100_DIR), clip[9:] + ('' if clip.endswith('.bvh') else '.bvh'))
        q = os.path.join(os.path.dirname(MIX_REPO), '100style', os.path.basename(p) + '.gz')  # 14. 12. night: clips kept in the
        if not os.path.exists(p) and os.path.exists(q) and os.environ.get('RM_UAL_OLD') != '1': return q  # repo (Muse batch A3)
        if not os.path.exists(p) and os.environ.get('RM_S100FETCH_OLD') != '1': _s100_fetch(p)
        if not os.path.exists(p): raise SystemExit(f'mocap: {clip} is not downloaded - put {os.path.basename(p)} from the 100STYLE dataset '
                                                    f'(www.ianxmason.com/100style, zenodo.org/record/8127870) at {p}')
        return p
    if not clip.startswith('cmu:'): return os.path.expanduser(clip)
    cid = clip[4:]; d = os.path.expanduser('~/rm_mocap/cmu'); p = os.path.join(d, cid + '.bvh')
    if not os.path.exists(p):
        import urllib.request
        os.makedirs(d, exist_ok=True); url = CMU_URL.format(s=int(cid.split('_')[0]), id=cid)
        try: urllib.request.urlretrieve(url, p + '.part'); os.replace(p + '.part', p)
        except Exception as e: raise SystemExit(f'mocap: cannot get {clip} from {url} ({e}); put the .bvh at {p}')
    return p


POS_KEYS = ('hips', 'r_hip', 'l_hip', 'r_knee', 'l_knee', 'r_ankle', 'l_ankle', 'r_toe', 'l_toe', 'r_sh', 'l_sh', 'r_el', 'l_el',
            'r_wr', 'l_wr', 'neck', 'head', 'head_top', 'r_fing', 'l_fing')


def load_positions(path, fps=25.0, t0=0.0, t1=None, loop=None):
    """11. 12.: a clip of joint POSITIONS (scripts/video_mocap.py: MediaPipe Pose from a phone video) -> Motion. .npz with
    pos (n, len(POS_KEYS), 3) metres, Y up, the person's right = their own right; head (n, 3, 3) head frames as columns
    (right, up, forward); fps. Same projection, foot locking, turn and depth as a BVH clip."""
    z = np.load(path); P_ = z['pos']; Hd = z['head']; f0 = float(z['fps']); n = len(P_)
    T = np.arange(n) / f0; t1 = T[-1] if t1 is None else min(t1, T[-1]); tq = np.arange(t0, t1 + 1e-9, 1.0 / fps)
    J = {k: np.stack([np.interp(tq, T, P_[:, j, a]) for a in range(3)], -1) for j, k in enumerate(POS_KEYS)}
    idx = np.clip(np.round(tq * f0).astype(int), 0, n - 1); Hd = Hd[idx]
    if loop: J, Hd = loop_tracks(J, Hd, 1, fps, loop)
    return Motion(J, Hd, None, 1, fps, None, None)


# ---------- segments: several clips in one shot, one after another (12. 12. 2026, Fable grammar task 6) ----------
SEQ = {}       # "seq:<sha>" -> [(seg dict, start s from the first segment's start)]
SEQ_BLEND = .3  # s: the last pose of a segment blends into the next one's first frames (no snap)


def seq_register(segs, starts):
    """segs: mocap dicts (clip, from, to, speed); starts: seconds after the first segment's start. -> "seq:<sha>" clip id"""
    import hashlib, json as _j
    key = 'seq:' + hashlib.sha1(_j.dumps([[{k: v for k, v in g.items() if k in ('clip', 'from', 'to', 'speed', 'inplace')}, round(float(t), 3)] for g, t in zip(segs, starts)], sort_keys=True).encode()).hexdigest()[:12]
    SEQ[key] = list(zip(segs, starts)); return key


def _yaw_of(J, i, up):
    def hz(v): return v - (v @ up) * up
    right = hz(J['r_hip'][i] - J['l_hip'][i]) + .5 * hz(J['r_sh'][i] - J['l_sh'][i]); f = np.cross(up, right)
    return f / (np.linalg.norm(f) or 1.0)


def motion_seq(key, fps):
    """One Motion from the segments of a "seq:" id: each next clip is scaled to the first one's legs, put on the same floor,
    turned to the heading and moved to the hips where the previous one stopped; gaps hold the last frame; the first SEQ_BLEND s
    of a segment blend from the held pose. The rest skeleton is the first clip's."""
    segs = SEQ[key]; raws = []
    for g, _t in segs:
        sp = float(g.get('speed', 1.0)); p_ = resolve(g['clip'])
        if p_.endswith('.npz'): raise SystemExit(f'mocap segments: {g["clip"]} - only BVH clips can be chained')
        raws.append(_load_raw(p_, fps / sp, float(g.get('from', 0.0)), None if g.get('to') is None else float(g['to']), inplace=g.get('inplace')))
    J0, Rh0, clip0, ui, _f, P0, R0 = raws[0]; up = np.zeros(3); up[ui] = 1.0
    def legs(J): return float(np.median(np.linalg.norm(J['r_knee'] - J['r_hip'], axis=1) + np.linalg.norm(J['r_ankle'] - J['r_knee'], axis=1)))
    def floor(J): return float(np.percentile(np.minimum(J['l_ankle'] @ up, J['r_ankle'] @ up), 5))
    L0, F0 = legs(J0), floor(J0)
    keys = [k for k in J0 if J0[k] is not None]
    out = {k: [J0[k]] for k in keys}; outR = [Rh0]; n = len(J0['hips'])
    for (g, t), (J, Rh, _c, ui_, _f2, _P, _R) in zip(segs[1:], raws[1:]):
        if ui_ != ui: raise SystemExit('mocap segments: clips with different up axes')
        st = max(1, int(round(float(t) * fps)))
        if st < n:  # the next segment starts before the previous ended: cut the previous
            for k in keys: out[k][-1] = out[k][-1][:len(out[k][-1]) - (n - st)]
            outR[-1] = outR[-1][:len(outR[-1]) - (n - st)]; n = st
        last = {k: out[k][-1][-1] for k in keys}; lastR = outR[-1][-1]
        if st > n:  # hold the last frame until the next cue
            for k in keys: out[k].append(np.repeat(last[k][None], st - n, 0))
            outR.append(np.repeat(lastR[None], st - n, 0)); n = st
        sc = L0 / (legs(J) or L0); m_ = len(J['hips'])
        J = {k: (J[k] * sc if J.get(k) is not None else None) for k in keys}
        J = {k: (v if v is not None else np.repeat(J['head'][:1] * 0 + last[k], m_, 0)) for k, v in J.items()}  # a joint this clip lacks: held
        fl_ = floor(J); J = {k: v + up * (F0 - fl_) for k, v in J.items()}  # same floor
        prevJ = {k: np.stack([last[k]]) for k in keys}
        fa = _yaw_of(prevJ, 0, up); fb = _yaw_of(J, 0, up)
        ang = math.atan2(np.cross(fb, fa) @ up, fb @ fa)  # turn the new clip so it starts facing where the old one ended
        c_, s_ = math.cos(ang), math.sin(ang)
        K = np.array([[0, -up[2], up[1]], [up[2], 0, -up[0]], [-up[1], up[0], 0]]); Rm = np.eye(3) + s_ * K + (1 - c_) * (K @ K)
        h0 = .5 * (J['r_hip'][0] + J['l_hip'][0]); hp = .5 * (last['r_hip'] + last['l_hip'])
        sh = (hp - h0) - ((hp - h0) @ up) * up  # horizontal: start where the hips stopped
        J = {k: ((v - h0) @ Rm.T + h0 + sh) for k, v in J.items()}
        Rh = np.einsum('ij,njk->nik', Rm, Rh)
        nb = min(len(J['hips']), max(1, int(round(SEQ_BLEND * fps))))
        for i in range(nb):  # blend from the held pose
            w = (i + 1) / (nb + 1); w = w * w * (3 - 2 * w)
            for k in keys: J[k][i] = last[k] + (J[k][i] - last[k]) * w
            if w < .5: Rh[i] = lastR
        for k in keys: out[k].append(J[k])
        outR.append(Rh); n += len(J['hips'])
    Jc = {k: np.concatenate(out[k], 0) for k in keys}
    for k in J0:
        if J0[k] is None: Jc[k] = None
    return Motion(Jc, np.concatenate(outR, 0), clip0, ui, fps, P0, R0)


def motion_for(mc, fps):
    if str(mc.get('clip', '')).startswith('seq:'):  # 12. 12. (task 6): chained segments
        key = (mc['clip'], fps)
        if key not in _MO: _MO[key] = motion_seq(mc['clip'], fps)
        return _MO[key]
    lp = mc.get('loop') if os.environ.get('RM_BVHLOOP_OLD') != '1' else None  # 11. 12. (W2.1): run mode
    ip = mc.get('inplace') or None  # 14. 12.: an in-place cycle made to travel (add_travel)
    key = (mc['clip'], float(mc.get('from', 0.0)), mc.get('to'), float(mc.get('speed', 1.0)), fps, lp) + ((ip,) if ip else ())
    if key not in _MO:
        sp = float(mc.get('speed', 1.0))
        p_ = resolve(mc['clip']); npz_ = p_.endswith('.npz')
        a_ = (p_, fps / sp, float(mc.get('from', 0.0)), None if mc.get('to') is None else float(mc['to']))
        _MO[key] = load_positions(*a_, loop=lp) if npz_ else load(*a_, loop=lp, inplace=ip)
    return _MO[key]


def hold_side(mc, mo, holding):
    """The clip side holding the cast member's thing: mocap "hand": "r" / "l", else the hand that comes to the head; None when
    nothing is held or the thing is not one a mocap hand carries (engine/curtain_props.MOCAP_HELD)."""
    from .curtain_props import MOCAP_HELD
    if os.environ.get('RM_BVHHOLD_OLD') == '1': return None
    if is_weapon(holding): return mc.get('hand') if mc.get('hand') in ('r', 'l') else 'r'  # 14. 12.: the trigger hand (Mixamo: right)
    if holding not in MOCAP_HELD: return None
    return mc.get('hand') if mc.get('hand') in ('r', 'l') else active_hand(mo)


def is_weapon(holding):
    """14. 12.: a rifle / pistol held by a clip's hands (engine/curtain_props.MOCAP_WEAPONS); RM_BVHGUN_OLD=1 = never."""
    from .curtain_props import MOCAP_WEAPONS
    return holding in MOCAP_WEAPONS and os.environ.get('RM_BVHGUN_OLD') != '1'


def frame_index(t_rel, fps):
    """16. 12. (tempelhof78 window 7, jumps: Mixamo Talking 'outline changed' every second frame in shots 86 and 98): the clip
    sample for t_rel. A cue word that falls half a frame between two video frames puts t_rel * fps on k + 0.5, and round()
    rounds half to even, so 55.5 -> 56, 56.5 -> 56, 57.5 -> 58: the pose stood still one frame and jumped two the next (the
    figure moved at 15 poses a second). Now half rounds up, always one sample per frame. RM_MOCAPROUND_OLD=1 = round()."""
    if os.environ.get('RM_MOCAPROUND_OLD') == '1': return int(round(max(0.0, t_rel) * fps))
    return int(math.floor(max(0.0, t_rel) * fps + 0.5 + 1e-6))


def feet_offset(s, spec, mc, t_rel, fps, face=0.0, view='front', y=0.0):
    """12. 12.: where the clip has moved the feet at t_rel, without drawing: (dx, dy, k) = screen offset of the feet from the
    actor's x / y and the depth scale - the floor shadows are drawn before the figure and at its start x without this (the
    shadow stayed behind a walking clip figure). Same root math as _draw_frame (its non-dissolve side)."""
    from . import charfmt as CF, kit
    mo = motion_for(mc, fps); i = min(mo.n - 1, frame_index(t_rel, fps))
    cs = s * kit.fig_px(dict(spec, rig='adult')) / B.H
    ab = CF.engine_pose(face, view, 'dot', 0.0, 0.0, 0.0, None)['body']
    along = mc.get('along'); tn = TURN if mc.get('turn') is None else bool(mc.get('turn')); ns = CF.NS
    if along is not None:
        d_ = .5 * (mo.J['r_hip'][i] + mo.J['l_hip'][i] - mo.J['r_hip'][0] - mo.J['l_hip'][0])
        return float(d_ @ np.asarray(along, float)) * mo.k * cs, 0.0, 1.0
    fx, rx = mo.root(i)
    if tn: sg0 = -1.0 if ab < 0 else 1.0; a0 = math.radians(abs(ab)); dx = sg0 * (fx * math.sin(a0) + ns * rx * math.cos(a0)) * cs
    else:
        sg = -1.0 if ab < 0 or (ab == 0 and math.copysign(1.0, ab) < 0) else 1.0; a = math.radians(abs(ab))
        dx = sg * (fx * math.sin(a) + ns * rx * math.cos(a)) * cs
    sc, hor = depth_scale(mo, i, ab, mc.get('depth'))
    dy = 0.0
    if sc != 1.0:
        if hor is not None: dy = (float(hor) + (y - float(hor)) * sc) - y
        dx *= sc
    return dx, dy, sc


def draw_actor(c, x, y, s, spec, mc, t_rel, fps, face=0.0, view='front', eyes='dot', mouth=None, pupil=0.0, holding=None):
    """Draw a charfmt cast member from its mocap clip at t_rel seconds after the clip's start; (x, y) = feet, s = the
    engine's figure scale (as kit.draw_char)."""
    from . import charfmt as CF, kit
    mo = motion_for(mc, fps)
    i = frame_index(t_rel, fps); i = min(mo.n - 1, i)
    ch = CF.get(spec['char'], spec.get('coat'), spec.get('colors'), spec.get('hairdo'), spec.get('beard'), spec.get('hat'), spec.get('face_id'))
    cs = s * kit.fig_px(dict(spec, rig='adult')) / B.H
    bp = CF.engine_pose(face, view, eyes, 0.0, 0.0, pupil, mouth)
    ab = bp['body']
    base = {k: bp[k] for k in ('blink', 'mouth', 'gaze')}
    import skia
    inv_ = skia.Matrix(); c.getTotalMatrix().invert(inv_); CF._REC[0] = {'inv': inv_, 'hands': []}
    grip = hold_side(mc, mo, holding); ps_ok_ = [None]
    hands_, grip_ = mc.get('hands'), grip
    if is_weapon(holding):  # 14. 12.: closed hands round the weapon; no bottle / receiver reach to the face
        hands_ = hands_ or ({'both': 'fist'} if holding == 'rifle' else {grip: 'fist'}); grip_ = None
    try: ps = ps_ok_[0] = draw_frame(c, ch, mo, i, ab, x, y, cs, base, mc.get('along'), mc.get('turn'), mc.get('depth'), hands_, grip_,
                             'ear' if holding == 'handset' else 'mug' if MUG and holding in ('cup', 'coffee') else 'mouth')
    finally:  # where the hands were drawn, for a held thing (as charfmt.draw_spec records it)
        rec_ = CF._REC[0]['hands']; CF.FACE[id(spec)] = CF._REC[0].get('face', {}); CF._REC[0] = None
        if ps_ok_[0] is not None and ps_ok_[0].get('_near_side') == 'l':  # 11. 12.: recorded 'near' = the actor's RIGHT hand in every
            # view (a figure facing left is drawn with the actor's mirror image), so a carried bag stays in one hand through a turn
            for h_ in rec_: h_['near'] = not h_['near']
        ai_ = (1, 0) if face >= 0 else (0, 1)
        for h_ in rec_: h_['idx'] = ai_[0] if h_['near'] else ai_[1]
        CF.HANDS[id(spec)] = rec_; CF.HANDS_TOK[id(spec)] = CF.TOK[0]; kit._CHARHAND[0] = rec_ if rec_ else None
    return ps


# ---------- finding clips by words (11. 12. 2026) ----------
CMU_INDEX = 'https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/cmu-mocap-index-text.txt'


S100_STYLES = ('Aeroplane Akimbo Angry ArmsAboveHead ArmsBehindBack ArmsBySide ArmsFolded Balance BeatChest BentForward BentKnees '
               'BigSteps BouncyLeft BouncyRight Cat Chicken CrossOver Crouched CrowdAvoidance Depressed Dinosaur DragLeftLeg DragRightLeg '
               'Drunk DuckFoot Elated FairySteps Flapping FlickLegs Followed GracefulArms HandsBetweenLegs HandsInPockets Heavyset '
               'HighKnees InTheDark KarateChop Kick LawnMower LeanBack LeanLeft LeanRight LeftHop LegsApart LimpLeft LimpRight LookUp '
               'Lunge March Monk Morris Neutral Old OnHeels OnPhoneLeft OnPhoneRight OnToesBentForward OnToesCrouched PendulumHands '
               'Penguin PigeonToed Proud Punch Quail RaisedLeftArm RaisedRightArm RightHop Roadrunner Robot Rocket Rushed ShieldedLeft '
               'ShieldedRight Skip SlideFeet SpinAntiClock SpinClock Star StartStop Stiff Strutting Superman Swat Sweep Swimming '
               'SwingArmsRound SwingShoulders Teapot Tiptoe TogetherStep TwoFootJump WalkingStickLeft WalkingStickRight Waving WhirlArms '
               'WideLegs WiggleHips WildArms WildLegs Zombie').split()  # www.ianxmason.com/100style (read 11. 12. 2026)
S100_MOVES = {'FW': 'walk forwards', 'BW': 'walk backwards', 'SW': 'sidestep walk', 'FR': 'run forwards', 'BR': 'run backwards',
              'SR': 'sidestep run', 'ID': 'idle standing', 'TR1': 'transitions'}  # (TR2 / TR3 exist for some styles only: not listed)


def catalogue():
    """11. 12.: clips beyond CMU that mocap-find knows: 100STYLE (100 styles x 8 movements, BVH, CC BY 4.0). Quaternius UAL and
    Rokoko's free packs are FBX / GLB only and their hosts are not reachable from the sandbox: not listed (docs/muse/VYZKUM-POHYB)."""
    import re
    out = []
    for st in S100_STYLES:
        words = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', st).lower()
        for code, mv in S100_MOVES.items(): out.append((f'100style:{st}_{code}', f'{words} - {mv} (100STYLE, ' + ('put the file in ' + S100_DIR if os.environ.get('RM_S100FETCH_OLD') == '1' else 'fetched from zenodo on first use') + ')'))
    if os.environ.get('RM_MIXAMO_OLD') != '1':  # 14. 12.: the Mixamo clips that are here (file name = the movement)
        seen = set()
        for d in (os.path.expanduser(MIX_DIR), MIX_REPO):
            for fn in (sorted(os.listdir(d)) if os.path.isdir(d) else []):
                nm = fn[:-7] if fn.endswith('.bvh.gz') else fn[:-4] if fn.endswith('.bvh') else None
                if nm and nm not in seen: seen.add(nm); out.append((f'mixamo:{nm}', nm.replace('_', ' ').lower() + ' (Mixamo, local file)'))
    return out


def find(words, n=20):
    """Clips whose description contains all the words (case-insensitive): CMU (index cached in ~/rm_mocap/cmu), then 100STYLE."""
    p = os.path.expanduser('~/rm_mocap/cmu/index.txt')
    if not os.path.exists(p):
        import urllib.request
        os.makedirs(os.path.dirname(p), exist_ok=True); urllib.request.urlretrieve(CMU_INDEX, p)
    ws = [w.lower() for w in words.split()]; out = []
    for ln in open(p, encoding='utf-8', errors='replace'):
        if '\t' not in ln: continue
        cid, desc = ln.rstrip('\n').split('\t', 1)
        if re_ok(cid) and all(w in desc.lower() for w in ws): out.append((cid, desc))
    if os.environ.get('RM_MOCAPCAT_OLD') != '1':
        out += [(cid, d) for cid, d in catalogue() if all(w in d.lower() for w in ws)]
    return out[:n] if n else out


def re_ok(cid):
    import re
    return bool(re.fullmatch(r'\d+_\d+', cid.strip()))


def pair_line(A, B):
    """Unit world vector (floor) from A's hips to B's at the first sample: screen +x for a pair."""
    pa = .5 * (A.J['r_hip'][0] + A.J['l_hip'][0]); pb = .5 * (B.J['r_hip'][0] + B.J['l_hip'][0]); d = pb - pa; d = d - (d @ A.up) * A.up
    return [round(float(v), 4) for v in d / (np.linalg.norm(d) or 1.0)]


def pair_gap(A, B):
    """Two clips of one capture (shared world): metres between their hips at the first sample, along the floor."""
    pa = .5 * (A.J['r_hip'][0] + A.J['l_hip'][0]); pb = .5 * (B.J['r_hip'][0] + B.J['l_hip'][0]); d = pb - pa; d = d - (d @ A.up) * A.up
    return float(np.linalg.norm(d) * A.k / 1000.0)


def pair_swap(A, B, min_m=.35):
    """Seconds into the clips where B is less than min_m ahead of A along their starting line (they cross / swap sides), else None."""
    n = min(A.n, B.n); u = np.asarray(pair_line(A, B))
    pa = .5 * (A.J['r_hip'][:n] + A.J['l_hip'][:n]); pb = .5 * (B.J['r_hip'][:n] + B.J['l_hip'][:n])
    sep = ((pb - pa) @ u) * A.k / 1000.0; bad = np.where(sep < min_m)[0]
    return float(bad[0] / A.fps) if len(bad) else None
