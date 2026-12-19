"""Data-driven characters (style 'letter', 7. 12. 2026): JSON file -> validator -> generic renderer.
Format: references/char-format.md. Style rules: references/styl.md.

  python3 -m engine.charfmt validate <char.json>
  python3 -m engine.charfmt sheet <char.json> out.png [--angles 0,15,35,60,90,-35]
  python3 -m engine.charfmt turn <char.json> out.mp4      (test turn 35 -> 90 -> 0 -> -35 -> 35)
  --body follow   body turns with the head (sheet: body = angle; turn: body trails the head, follow())
"""
import json, math, os, sys
import skia
from . import hair3d
from . import motion as _MOTION

SCHEMA = "rm-char/1"
DEF_POSE = {"body": 35.0, "head": 35.0, "tilt": -5.0, "dip": 0.0, "gaze": 6.0, "blink": 1.0, "mouth": None}
MOUTHS = ("mid", "open", "o")  # mouth states from the engine's lip sync (loudness + letter), swapped not blended (2D lip-sync practice)


# ---------- loading + validation ----------
def _hex(s):
    s = s.lstrip('#')
    return (0xFF << 24) | int(s, 16)


def load(path):
    ch = json.load(open(path)) if isinstance(path, str) else path
    errs, warns = validate(ch)
    if errs:
        raise ValueError(f"{ch.get('name', path)}: " + "; ".join(errs))
    ch['_col'] = {t: _hex(v) for t, v in ch['palette'].items()}
    ch['_keys'] = sorted(int(a) for a in ch['keys'])
    if os.environ.get('RM_TORSOSH_OLD') == '1':  # 9. 12.: muz_a torso shadow panels went from the blue-grey 'D' to the cloth's own darker 'E'
        for q in ch['parts']:
            if q['id'] in ('torso_sh', 'torso_sh2') and q.get('fill') == 'E' and 'D' in ch['_col']: q['fill'] = 'D'
    return ch


def _pts_of(p, a):
    return p['keys'][str(a)]


def _mirror_set(pts, px):
    return sorted((round(2 * px - q[0], 1), round(q[1], 1)) + tuple(q[2:]) for q in pts)


def _same_set(a, b, tol):
    return len(a) == len(b) and all(all(abs(u - v) <= tol for u, v in zip(p, q)) for p, q in zip(sorted(a), sorted(b)))


def validate(ch):
    """Returns (errors, warnings). Errors make load() fail."""
    E, Wn = [], []
    if ch.get('schema') != SCHEMA: E.append(f"schema must be '{SCHEMA}'")
    pal = ch.get('palette', {})
    for t, v in pal.items():
        try: _hex(v)
        except Exception: E.append(f"palette {t}: bad colour {v!r}")
    ink = ch.get('ink', 'K')
    if ink not in pal: E.append(f"ink token {ink!r} not in palette")
    keys = [str(a) for a in ch.get('keys', [])]
    if '0' not in keys or '90' not in keys: E.append("keys must contain 0 and 90")
    groups = ch.get('groups', {})
    for g, gd in groups.items():
        if gd.get('parent') and gd['parent'] not in groups: E.append(f"group {g}: unknown parent {gd['parent']}")
        if len(gd.get('pivot', [0, 0])) != 2: E.append(f"group {g}: pivot must be [x, y]")
    seen, ids = set(), {p.get('id') for p in ch.get('parts', [])}
    tol = ch.get('mirror_tol', 0.6)
    byid = {p.get('id'): p for p in ch.get('parts', [])}
    for p in ch.get('parts', []):
        pid = p.get('id', '?'); P = f"part {pid}"
        if pid in seen: E.append(f"{P}: duplicate id")
        if p.get('group') not in groups: E.append(f"{P}: unknown group {p.get('group')}")
        for c in ('fill',):
            if p.get(c) is not None and p[c] not in pal: E.append(f"{P}: {c} token {p[c]!r} not in palette")
        w = p.get('ink', 0)
        if w > 4: Wn.append(f"{P}: ink {w} > 4 (style: 2-4, 1 for fine detail)")
        pk = list(p.get('keys', {}))
        if not pk: E.append(f"{P}: no keys"); continue
        if len(pk) > 1 and sorted(pk, key=int) != sorted(keys, key=int):
            E.append(f"{P}: keys {pk} must be all of {keys} or a single static key")
        n = {len(v) for v in p['keys'].values()}
        if len(n) != 1: E.append(f"{P}: point count differs between keys {sorted(n)}")
        dim = 3 if p.get('type') == 'eye' else 2
        if any(len(q) != dim for v in p['keys'].values() for q in v): E.append(f"{P}: every point needs {dim} numbers")
        drv = p.get('drive', 'body')
        if drv not in ('body', 'head', 'mix'): E.append(f"{P}: drive must be body/head/mix")
        if drv == 'mix' and len(p.get('mix', [])) != next(iter(n)): E.append(f"{P}: mix needs one weight per point")
        for s in p.get('ink_segs', []):
            if not (0 <= s[0] < s[1] < next(iter(n))): E.append(f"{P}: ink_segs {s} out of range")
        if p.get('clip'):
            if p['clip'] not in seen: E.append(f"{P}: clip part {p['clip']!r} must be drawn earlier")
        sh = p.get('show')
        if sh and sorted(sh, key=int) != sorted(pk, key=int): E.append(f"{P}: show needs the same angles as keys")
        for mn, mk in (p.get('shapes') or {}).items():  # 7. 12.: replacement keys per mouth state
            if mn not in MOUTHS: E.append(f"{P}: shape {mn!r} unknown (use {', '.join(MOUTHS)})"); continue
            if sorted(mk, key=int) != sorted(pk, key=int): E.append(f"{P}: shape {mn} needs the same angles as keys")
            elif {len(v) for v in mk.values()} != n: E.append(f"{P}: shape {mn} point count differs from keys")
            elif p.get('mirror') == 'self' and len(pk) > 1:
                px_ = groups.get(p.get('group'), {}).get('pivot', [0, 0])[0]
                if not _same_set(_mirror_set(mk['0'], px_), sorted(tuple(q) for q in mk['0']), tol): E.append(f"{P}: shape {mn} at 0 deg not mirror-symmetric")
        # 0 deg = mirror-symmetric (negative angles are drawn mirrored, so 0 must look the same both ways)
        if len(pk) > 1:
            m = p.get('mirror')
            px = groups.get(p.get('group'), {}).get('pivot', [0, 0])[0]
            if m is None: E.append(f"{P}: missing 'mirror' (self / partner id / none)")
            elif m == 'self':
                if not _same_set(_mirror_set(_pts_of(p, 0), px), sorted(tuple(q) for q in _pts_of(p, 0)), tol):
                    E.append(f"{P}: at 0 deg not mirror-symmetric")
            elif m != 'none':
                o = byid.get(m)
                if o is None: E.append(f"{P}: mirror partner {m!r} missing")
                elif o.get('mirror') != pid: E.append(f"{P}: partner {m} does not point back")
                elif not _same_set(_mirror_set(_pts_of(p, 0), px), sorted(tuple(q) for q in _pts_of(o, 0)), tol):
                    E.append(f"{P}: at 0 deg is not the mirror of {m}")
                elif (p.get('show') or {}).get('0', 1) != (o.get('show') or {}).get('0', 1):
                    E.append(f"{P}: show at 0 differs from partner {m}")
        seen.add(pid)
    if not ch.get('parts'): E.append("no parts")
    return E, Wn


# ---------- pose evaluation ----------
def _seg(keys, a):
    a = min(keys[-1], max(keys[0], a))
    for k0, k1 in zip(keys, keys[1:]):
        if a <= k1: return k0, k1, (a - k0) / (k1 - k0)
    return keys[-2], keys[-1], 1.0


def _lerp(p, q, u):
    return [x + (y - x) * u for x, y in zip(p, q)]


CHILD_FACE = [0.0]  # 11. 12.: > 0 while draw() draws a child (pose head_k): _part_points reshapes the face (_child_face)
CF_EYE, CF_CHIN, CF_LOW, CF_NOSE, CF_BROW, CF_MOUTH = 6.0, 124.0, .80, .70, .45, .85  # eye line y; lower face, nose, brow slant, mouth width


def _child_face(p, pts):
    """11. 12. (child, Muse's reference dite_front): a shorter, rounder lower face (everything below the eye line comes up
    to CF_LOW of its distance), a smaller nose, flatter and higher brows, a narrower mouth; eyes bigger in _eye. Head-local
    y only (x only for nose / mouth), so it holds at every angle."""
    id_ = p['id']; D_ = (CF_CHIN - CF_EYE) * (1.0 - CF_LOW)  # the whole head comes down by D_: the chin stays on the neck
    def low(y): return (CF_EYE + (y - CF_EYE) * CF_LOW if y > CF_EYE else y) + D_
    if p.get('type') == 'eye': return [[q[0], low(q[1])] + list(q[2:]) for q in pts]
    if id_ in ('noseF', 'noseS', 'noseL'):
        cx_ = sum(q[0] for q in pts) / len(pts); cy_ = low(sum(q[1] for q in pts) / len(pts)); y0_ = sum(q[1] for q in pts) / len(pts)
        return [[cx_ + (q[0] - cx_) * CF_NOSE, cy_ + (q[1] - y0_) * CF_NOSE] for q in pts]
    if id_ in ('brow1', 'brow2'):
        cy_ = sum(q[1] for q in pts) / len(pts)
        return [[q[0], cy_ - 5 + D_ + (q[1] - cy_) * CF_BROW] for q in pts]
    if id_ in ('mouth', 'lip', 'mouth_in'):
        cx_ = sum(q[0] for q in pts) / len(pts)
        return [[cx_ + (q[0] - cx_) * CF_MOUTH, low(q[1])] for q in pts]
    return [[q[0], low(q[1])] + list(q[2:]) for q in pts]


FACE_AX = [None]  # 13. 12. (Hranice, Muse's NAVRH_TVARI): the drawn figure's face axes (cast face_id -> data/faces.json) while draw() runs
FACE_OFF = os.environ.get('RM_FACE_OLD') == '1'
FACE_EYE, FACE_CHIN, FACE_BROW, FACE_MOUTH = 6.0, 124.0, -20.0, 70.0  # head-local lines (muz_a: crown -110, eye line 6, chin 124)


def faces():
    """13. 12.: named face presets (engine/data/faces.json): axis -> value, 1.0 / 0 = muz_a as drawn."""
    if '_F' not in _FACES:
        try: _FACES['_F'] = json.load(open(os.path.join(os.path.dirname(__file__), 'data', 'faces.json')))
        except Exception: _FACES['_F'] = {}
    return _FACES['_F']


_FACES = {}
FACE_ONE = ('lid_heavy', 'ear_out', 'age_lines', 'asym', 'eye_size')  # 0..1 axes and the eye size (no gain: x2.2 eyes read as a cartoon)
FACE_ADD = ('brow_y', 'brow_slant')                         # additive axes (0 = as drawn)


def _face_gain(A, G):
    """13. 12.: faces.json "_gain" widens every preset's distance from muz_a (the stylised head needs more than a real face:
    the first sheet at gain 1 read as one man). Multiplicative axes 1 + (v - 1) * G, additive v * G, 0..1 axes as written."""
    out = {}
    for k, v in A.items():
        if k.startswith('_'): continue
        v = float(v); out[k] = v if k in FACE_ONE else (v * G if k in FACE_ADD else 1.0 + (v - 1.0) * G)
    return out


def _face_axes(ch, p, pts, ab, ah, A):
    """13. 12.: one man's face differs from another's by number axes on the head parts (as _child_face: head-local points,
    every key angle, mocap and turns). x changes fade with the turn (cos of the head angle: in profile x is depth), y changes
    hold at every angle. Axes: jaw_w cheek_w chin_len forehead_h nose_len nose_w brow_y brow_thick brow_slant eye_gap
    mouth_w lip_thick ear_out asym (eye_size, lid_heavy in _eye; age_lines drawn in draw())."""
    g = lambda k, d=1.0: float(A.get(k, d))
    id_ = p['id']; hp_ = next((q for q in ch['parts'] if q['id'] == 'head'), None)
    hr_ = _part_points_raw(ch, hp_, ab, ah)[0] if hp_ else pts
    cx = sum(q[0] for q in hr_) / max(1, len(hr_)); kx = max(0.0, math.cos(math.radians(min(90.0, abs(ah)))))
    def sx(x, f, c0=None): c0_ = cx if c0 is None else c0; return c0_ + (x - c0_) * (1.0 + (f - 1.0) * kx)
    def vy(y):  # chin below the mouth line, forehead above the brow line
        if y > FACE_MOUTH: return FACE_MOUTH + (y - FACE_MOUTH) * g('chin_len')
        if y < FACE_BROW: return FACE_BROW + (y - FACE_BROW) * g('forehead_h')
        return y
    if p.get('type') == 'eye': return [[sx(q[0], g('eye_gap')), q[1]] + list(q[2:]) for q in pts]
    if id_ in ('head', 'cheek', 'chin_sh', 'shade', 'shade2', 'hair', 'sheen1', 'sheen2'):
        out = []
        for q in pts:
            x, y = q[0], q[1]
            t_ = min(1.0, max(0.0, (y - FACE_EYE) / (FACE_CHIN - FACE_EYE))); b_ = max(0.0, 1.0 - abs(y - 20.0) / 60.0)
            f_ = 1.0 + (g('jaw_w') - 1.0) * t_ + (g('cheek_w') - 1.0) * b_
            out.append([sx(x, f_), vy(y)] + list(q[2:]))
        return out
    if id_ in ('noseF', 'noseS', 'noseL'):
        n_ = len(pts); c0 = sum(q[0] for q in pts) / n_; c1 = sum(q[1] for q in pts) / n_
        fx_ = g('nose_w') * kx + g('nose_len') * (1.0 - kx); fy_ = g('nose_len'); dx_ = 3.0 * g('asym', 0.0) * kx
        return [[c0 + dx_ + (q[0] - c0) * fx_, c1 + (q[1] - c1) * fy_] + list(q[2:]) for q in pts]
    if id_ in ('brow1', 'brow2'):
        n_ = len(pts); c0 = sum(q[0] for q in pts) / n_; c1 = sum(q[1] for q in pts) / n_
        hw_ = max(8.0, max(abs(q[0] - c0) for q in pts)); inw_ = 1.0 if cx > c0 else -1.0
        up_ = g('brow_y', 0.0) - (5.0 * g('asym', 0.0) if id_ == 'brow2' else 0.0)
        return [[q[0], c1 + up_ + (q[1] - c1) * g('brow_thick') + g('brow_slant', 0.0) * 6.0 * (q[0] - c0) * inw_ / hw_ * kx] + list(q[2:]) for q in pts]
    if id_ in ('mouth', 'lip', 'mouth_in'):
        n_ = len(pts); c0 = sum(q[0] for q in pts) / n_; c1 = sum(q[1] for q in pts) / n_
        fy_ = g('lip_thick') if id_ == 'lip' else 1.0
        return [[sx(q[0], g('mouth_w'), c0), vy(c1) + (q[1] - c1) * fy_] + list(q[2:]) for q in pts]
    if id_ in ('ear', 'ear2', 'earin', 'earin2'):
        n_ = len(pts); c0 = sum(q[0] for q in pts) / n_; sg_ = 1.0 if c0 > cx else -1.0
        return [[q[0] + sg_ * 10.0 * g('ear_out', 0.0) * kx, q[1]] + list(q[2:]) for q in pts]
    return pts


def _age_lines(c, ch, ab, ah, k, K):
    """13. 12.: age lines in head-local points: two forehead lines and the nose-to-mouth folds; k 0..1 = their length and
    ink. They follow the face axes (forehead_h, nose, mouth) and narrow with the turn."""
    by = {q['id']: q for q in ch['parts']}
    hp_ = by.get('head'); nz_ = by.get('noseF'); mo_ = by.get('mouth')
    if not (hp_ and mo_): return
    hr_ = _part_points_raw(ch, hp_, ab, ah)[0]; cx = sum(q[0] for q in hr_) / len(hr_)
    kx = max(0.0, math.cos(math.radians(min(90.0, abs(ah)))))
    A = FACE_AX[0] or {}; fh_ = float(A.get('forehead_h', 1.0))
    mp_ = _part_points(ch, mo_, ab, ah)[0]; my_ = sum(q[1] for q in mp_) / len(mp_); mx0_ = min(q[0] for q in mp_); mx1_ = max(q[0] for q in mp_)
    np_ = _part_points(ch, nz_, ab, ah)[0] if nz_ else [[cx, my_ - 26]]; ny_ = sum(q[1] for q in np_) / len(np_); nx_ = sum(q[0] for q in np_) / len(np_)
    pt = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2.2, StrokeCap=skia.Paint.kRound_Cap, Color=K)
    pt.setAlphaf(min(.75, .25 + .5 * k))
    for i_, y0 in enumerate((-58.0, -44.0)):  # forehead
        y_ = FACE_BROW + (y0 - FACE_BROW) * fh_; w_ = (18.0 + 18.0 * k - 6 * i_) * max(.35, kx)
        pa = skia.Path(); pa.moveTo(cx - w_, y_ + 2); pa.quadTo(cx, y_ - 3, cx + w_, y_ + 2); c.drawPath(pa, pt)
    near_ = 1.0 if cx > nx_ + 4.0 else (-1.0 if cx < nx_ - 4.0 else 0.0)  # turned: only the fold on the wide (near) cheek
    for sg_ in (-1.0, 1.0):  # nose-to-mouth folds; none in profile (the nose stands out past the face line)
        if kx < .55 or (near_ and sg_ != near_): continue
        x0_ = nx_ + sg_ * 12.0 * max(.3, kx); x1_ = (mx0_ if sg_ < 0 else mx1_) + sg_ * 6.0 * max(.3, kx)
        y0_ = ny_ + 2.0; y1_ = y0_ + (my_ + 4.0 - y0_) * (.55 + .45 * k)
        pa = skia.Path(); pa.moveTo(x0_, y0_); pa.quadTo(x0_ + sg_ * 5.0 * kx, (y0_ + y1_) / 2, x1_, y1_); c.drawPath(pa, pt)


EXPR = [None]  # 18. 12. (petrov83, Astra's mimika): the drawn figure's expression values while draw() runs (None = none)
MIMI_OFF = os.environ.get('RM_MIMIKA_OLD') == '1'
MIMI_KEYS = ('brow_lift', 'brow_tilt', 'lid_top', 'lid_bottom', 'eye_size', 'gaze', 'mouth_w', 'corner_y')
MIMI_X = ('brow_asym', 'mouth_gap', 'gaze_y')
_MIMI = {}


def mimika():
    """18. 12.: emotion -> expression values (engine/data/mimika.json, Astra's docs/astra/petrov83-mimika)."""
    if '_M' not in _MIMI:
        try: _MIMI['_M'] = json.load(open(os.path.join(os.path.dirname(__file__), 'data', 'mimika.json')))
        except Exception: _MIMI['_M'] = {}
    return _MIMI['_M']


def _mimi_one(emo):
    M = mimika(); e = M.get(emo) if emo and not str(emo).startswith('_') else None
    if e is None and emo: e = M.get((M.get('_alias') or {}).get(emo, 'neutral'))
    if e is None: e = M.get('neutral')
    if not e: return None
    d = {k: float(e.get(k, 1.0 if k in ('eye_size', 'mouth_w') else 0.0)) for k in MIMI_KEYS}
    d.update({k: float((e.get('extras') or {}).get(k, 0.0)) for k in MIMI_X}); d['mouth'] = e.get('mouth', 'closed')
    return d


def expr_values(emotion, FA=None):
    """18. 12.: the expression of this frame. With the acting layer's face (kit._FACE: e_from -> e_to, kb brows, kl lids,
    km mouth) the two emotions blend in its stages (brows lead, lids follow, the mouth last); otherwise the emotion as is."""
    if MIMI_OFF or not mimika(): return None
    if FA and FA.get('e_to'):
        a, b = _mimi_one(FA.get('e_from') or FA['e_to']), _mimi_one(FA['e_to'])
        if not (a and b): return b or a
        kb, kl = float(FA.get('kb', 1.0)), float(FA.get('kl', 1.0)); out = {}
        for k in MIMI_KEYS + MIMI_X:
            w = kb if k in ('brow_lift', 'brow_tilt', 'brow_asym') else kl
            out[k] = a[k] + (b[k] - a[k]) * w
        out['mouth'] = b['mouth'] if FA.get('km', True) else a['mouth']
        return out
    return _mimi_one(emotion or 'neutral')


def _expr_pts(ch, p, pts, ab, ah, E):
    """18. 12.: brows (lift, tilt: inner ends down for +, outer up 0.7x; asym lifts the viewer's left brow), mouth (width,
    corners down for + corner_y, pressed lips thinner). Head-local px after the face axes, every head angle."""
    id_ = p['id']
    if id_ in ('brow1', 'brow2'):
        hp_ = next((q for q in ch['parts'] if q['id'] == 'head'), None)
        hr_ = _part_points_raw(ch, hp_, ab, ah)[0] if hp_ else pts; cx = sum(q[0] for q in hr_) / max(1, len(hr_))
        n_ = len(pts); c0 = sum(q[0] for q in pts) / n_
        hw_ = max(8.0, max(abs(q[0] - c0) for q in pts)); inw_ = 1.0 if cx > c0 else -1.0
        left_ = (c0 < cx) != bool(E.get('_flip'))
        up_ = E['brow_lift'] + .65 * E['brow_asym'] * (1.0 if left_ else -1.0); tl_ = E['brow_tilt']
        out = []
        for q in pts:
            u = max(-1.0, min(1.0, (q[0] - c0) * inw_ / hw_))
            out.append([q[0], q[1] - up_ + tl_ * (u if u > 0 else .7 * u)] + list(q[2:]))
        return out
    if id_ in ('mouth', 'lip', 'mouth_in'):
        n_ = len(pts); c0 = sum(q[0] for q in pts) / n_; c1 = sum(q[1] for q in pts) / n_
        hw_ = max(6.0, max(abs(q[0] - c0) for q in pts)); mw_ = E['mouth_w']; cy_ = E['corner_y']
        sq_ = .55 if (E.get('mouth') == 'pressed' and id_ != 'mouth') else 1.0
        return [[c0 + (q[0] - c0) * mw_, c1 + (q[1] - c1) * sq_ + cy_ * min(1.0, abs(q[0] - c0) / hw_) ** 1.6] + list(q[2:]) for q in pts]
    return pts


def _part_points(ch, p, ab, ah, mouth=None):
    """ab/ah >= 0 after the global flip; returns (points, mirrored)."""
    pts, mir = _part_points_raw(ch, p, ab, ah, mouth)
    if CHILD_FACE[0] and ch['groups'].get(p.get('group'), {}) is ch['groups'].get('head'):
        pts = [[0.0, 0.0]] * len(pts) if p['id'] in ('cheek', 'lash1', 'lash2') else _child_face(p, pts)  # the line under the eye and a woman's lash wing are an adult's (a point = not drawn)
    if FACE_AX[0] and not FACE_OFF and ch['groups'].get(p.get('group'), {}) is ch['groups'].get('head'):
        pts = _face_axes(ch, p, pts, ab, ah, FACE_AX[0])
    if EXPR[0] and ch['groups'].get(p.get('group'), {}) is ch['groups'].get('head'):
        pts = _expr_pts(ch, p, pts, ab, ah, EXPR[0])
    return pts, mir


def _part_points_raw(ch, p, ab, ah, mouth=None):
    tab = (p.get('shapes') or {}).get(mouth) or p['keys']
    if len(tab) == 1:
        return [list(q) for q in next(iter(tab.values()))], False
    keys = ch['_keys']
    drv = p.get('drive', 'body')
    if drv == 'mix':
        mir = ah < 0
        out = []
        for i, w in enumerate(p['mix']):
            a = w * abs(ah) + (1 - w) * ab
            k0, k1, u = _seg(keys, a)
            out.append(_lerp(tab[str(k0)][i], tab[str(k1)][i], u))
        return out, mir
    a = ah if drv == 'head' else ab
    k0, k1, u = _seg(keys, abs(a))
    return [_lerp(x, y, u) for x, y in zip(tab[str(k0)], tab[str(k1)])], a < 0


BACK_KEEP = ('head', 'ear', 'ear2', 'earin', 'earin2')         # head parts still drawn from behind
BACK_HIDE_BODY = ('lapel', 'collar', 'collar2', 'chin_sh')      # front-only body parts
BACK_HIDE_BODY2 = ('torso_sh', 'torso_sh2')  # 9. 12. (back reference): the front's shading panels read as a coat front from behind
BACK_EARS = ('ear', 'ear2', 'earin', 'earin2')
BACK_FACE_TOP = .15  # 9. 12.: top of the face cut-out in the back hair (head half widths below the centre; the old cut started at -.25)
def _sm(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


BACK_HL = (.12, .5)  # 9. 12.: hairline from behind (of the way from the head's middle to its bottom): at the ears, at the nape
BACK_NECK = .56     # 9. 12.: from behind only the neck shows below the hairline (half width / head half width)


def _back_hair(c, ch, hp_, gm, path, ab, ah, ps, mats, base, K):
    """7. 12. evening: the back of the head. Hair = (head outline + the file's hair shape) above the nape, minus the cheek and
    jaw on the face side, which grows from nothing (straight from behind) to the front half of the face (profile, 90 deg) - so
    the turn through 90 does not jump. Parts with a 'back' key table (the bun) are drawn on top."""
    hair = next((q for q in ch['parts'] if q['id'] == 'hair'), None)
    b = path.computeTightBounds(); cx, cy = (b.left() + b.right()) / 2, (b.top() + b.bottom()) / 2; r = (b.right() - b.left()) / 2; nb_ = b.bottom() - cy
    face = skia.Path(); u = math.sin(math.radians(abs(ah)))
    fx = cx + r * (2.0 - 1.25 * u); face.addOval(skia.Rect(fx - .9 * r, cy - .25 * r, fx + .9 * r, cy + 1.3 * r)); face.transform(gm)
    face2 = skia.Path(); face2.addOval(skia.Rect(fx - .9 * r, cy + BACK_FACE_TOP * r, fx + .9 * r, cy + 1.3 * r)); face2.transform(gm)  # 9. 12.: the new hair keeps the temple (only cheek and jaw show)

    def _old():  # 7. 12.: head outline + the file's hair shape, hairline at ear-bottom level
        reg = skia.Path(path); reg.transform(gm)
        if hair is not None:
            hp, mir = _part_points(ch, hair, ab, ah)
            hm = skia.Matrix.Concat(base, _group_matrix(ch, hair['group'], ps, mats))
            if mir:
                px = ch['groups'][hair['group']].get('pivot', [0, 0])[0]; hm.preTranslate(2 * px, 0); hm.preScale(-1, 1)
            q = _path(hp, True); q.transform(hm); r_ = skia.Op(reg, q, skia.PathOp.kUnion_PathOp); reg = r_ if r_ is not None else reg
        kp = skia.Path(); kp.addRect(skia.Rect(cx - 4 * r, cy - 6 * r, cx + 4 * r, cy + .6 * nb_)); kp.transform(gm)
        return reg, kp

    def _new():  # 9. 12. (reference 02, 03, 06): a round skull (the head polygon and the front quiff read as a box with spikes
        # from behind) and short hair tapering into the nape: high behind the ears, a soft point in the middle; the neck below
        hw_ = r * 1.1; reg = skia.Path(); reg.addOval(skia.Rect(cx - hw_, b.top() - 12, cx + hw_, b.bottom() - .1 * (b.bottom() - b.top()))); reg.transform(gm)
        kp = skia.Path(); kp.moveTo(cx - 4 * r, cy - 6 * r); kp.lineTo(cx + 4 * r, cy - 6 * r); kp.lineTo(cx + 4 * r, cy + BACK_HL[0] * nb_); kp.lineTo(cx + 1.05 * r, cy + BACK_HL[0] * nb_)
        kp.quadTo(cx + .7 * r, cy + BACK_HL[1] * nb_, cx, cy + BACK_HL[1] * nb_); kp.quadTo(cx - .7 * r, cy + BACK_HL[1] * nb_, cx - 1.05 * r, cy + BACK_HL[0] * nb_)
        kp.lineTo(cx - 4 * r, cy + BACK_HL[0] * nb_); kp.close(); kp.transform(gm)
        return reg, kp

    kn_ = 0.0 if os.environ.get('RM_BACKREF_OLD') == '1' else 1.0 - _sm((abs(ah) - 40.0) / 40.0)  # new look straight from behind, the old (= the drawing at 90) toward the profile
    if os.environ.get('RM_BACKREF_OLD') != '1' and os.environ.get('RM_HAIRFADE_OLD') != '1':
        # 9. 12. (reference 08, over the shoulder at ~120 deg): the 40-80 deg cross-fade drew both hair shapes half see-through
        # (a grey ghost of the profile quiff over the round back hair). Now a switch over 66-70 (body 110-114 deg): a turn
        # passes it in 1-2 frames like the front / profile drawing switch, and every held angle shows one clean drawing
        kn_ = 1.0 - _sm((abs(ah) - 66.0) / 4.0)
    col = ch['_col']; hcol = col[hair['fill'] if hair else 'B']
    sc_on_ = bool((ch.get('_coat') or {}).get('headscarf')) and 'Sc' in col  # 8. 12.: from behind the headscarf covers the whole back of the head
    if sc_on_: hcol = col['Sc']
    c.save(); c.setMatrix(skia.Matrix())  # regions are in device space (gm already applied)
    sc_ = math.sqrt(abs(gm.getScaleX() * gm.getScaleY() - gm.getSkewX() * gm.getSkewY()))  # ink in device px = the part's ink at this scale
    for mk, al in ((_old, 1.0 - kn_), (_new, kn_)):
        if al < .01: continue
        region, keep = mk()
        fc_ = face2 if (mk is _new and os.environ.get('RM_HAIRFADE_OLD') != '1') else face
        for q, op in ((keep, skia.PathOp.kIntersect_PathOp), (fc_, skia.PathOp.kDifference_PathOp)):
            r_ = skia.Op(region, q, op); region = r_ if r_ is not None else region
        c.drawPath(region, _paint(hcol, 0, al))
        if mk is _new and sc_on_:  # 8. 12.: the scarf from behind: a fold line across the crown and the knot's point at the nape
            c.save(); c.clipPath(region, doAntiAlias=True)
            if 'Sc3' in col and (ch.get('_coat') or {}).get('dots', True) and os.environ.get('RM_SCARFDOTS_OLD') != '1':
                # 8. 12. 2026 (open point "headscarf without dots from behind"): the same printed dots as from the front (28 units
                # apart, rows 24, every other row shifted), laid in the head's own coordinates so they turn with it
                c.save(); c.concat(gm); y_ = cy - 1.6 * r; j_ = 0
                while y_ < cy + 1.6 * max(r, nb_):
                    x_ = cx - 1.6 * r + (14 if j_ % 2 else 0)
                    while x_ < cx + 1.6 * r: c.drawCircle(x_, y_, 4.2, _paint(col['Sc3'], 0, .85 * al)); x_ += 28
                    y_ += 24; j_ += 1
                c.restore()
            fl_ = skia.Path(); fl_.moveTo(cx - 1.2 * r, cy - .2 * r); fl_.quadTo(cx, cy + .15 * r, cx + 1.2 * r, cy - .2 * r); fl_.transform(gm)
            c.drawPath(fl_, _paint(col.get('Sc2', K), 6.0 * sc_, .6 * al)); c.restore()
            tp_ = skia.Path(); tp_.moveTo(cx - .42 * r, cy + .3 * nb_); tp_.lineTo(cx + .42 * r, cy + .3 * nb_); tp_.lineTo(cx + .05 * r, cy + 1.05 * nb_); tp_.close(); tp_.transform(gm)
            c.drawPath(tp_, _paint(hcol, 0, al)); c.drawPath(tp_, _paint(K, 2.0 * sc_, al))
        if mk is _new and not sc_on_:  # strands combed down and back, catching the light on the crown
            c.save(); c.clipPath(region, doAntiAlias=True)
            for k_ in range(5):
                st_ = skia.Path(); x0_ = cx - .62 * r + k_ * .3 * r; st_.moveTo(x0_, cy - .9 * r); st_.quadTo(x0_ + .1 * r, cy - .35 * r, x0_ + .05 * r * (k_ - 2), cy + .1 * nb_); st_.transform(gm)
                pk_ = _paint(skia.Color4f(1, 1, 1, 1).toColor(), 3.0 * sc_, .13 * al); pk_.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.5 * sc_)); c.drawPath(st_, pk_)
            c.restore()
        c.drawPath(region, _paint(K, (hair.get('ink', 2.5) if hair else 2.5) * sc_, al))
    c.restore()
    for p in ch['parts']:
        if not p.get('back') or p['id'] in (ch.get('_hide') or ()): continue
        keys = ch['_keys']; k0, k1, uu = _seg(keys, abs(ah)); tab = p['back']
        pts = [_lerp(x, y, uu) for x, y in zip(tab[str(k0)], tab[str(k1)])]
        pm = skia.Matrix.Concat(base, _group_matrix(ch, p['group'], ps, mats))
        c.save(); c.setMatrix(pm); pa = _path(pts, True)
        c.drawPath(pa, _paint(col[p['fill']])); c.drawPath(pa, _paint(K, p.get('ink', 2.5))); c.restore()


GLASS = {'round': (21.0, 19.0, 3.2, 'oval'), 'rect': (25.0, 13.0, 2.0, 'rect'), 'boxy': (27.0, 18.0, 4.2, 'rect')}  # half width, half height, rim, form


def _glasses(c, ch, eyes, hgm, P, K):
    """18. 12. 2026 (petrov83, Astra's faces): spectacles over the eyes at every head angle. eyes = [(device x, y, eye sx)];
    each lens is drawn round its eye (narrowed with the eye's own turn), a bridge joins two lenses, and on a turned head the
    temple arm runs from the near lens to the ear. Shapes: round (Ustinov), rect = thin wire (Savin), boxy (press1)."""
    G = ch['_glasses']; hw, hh, rim, form = GLASS.get(G.get('shape'), GLASS['round'])
    inv = skia.Matrix(); hgm.invert(inv)
    L = []
    E_ = EXPR[0]; gdy_ = (-.16 * E_['brow_lift'] + .9 * E_['lid_bottom']) if E_ else 0.0  # 18. 12.: Astra's attachment rule
    for dx, dy, sx in eyes:
        q = inv.mapXY(dx, dy); L.append((q.x(), q.y() + 1.0 + gdy_, max(.18, min(1.0, sx))))
    if not L: return
    L.sort(key=lambda e: e[0])
    gc_ = _hex(G['col']) if isinstance(G.get('col'), str) else K
    ink = _paint(gc_, rim); glass = _paint(_hex('#dfeff4'), 0, .16)
    def lens(x, y, k):
        r = skia.Rect(x - hw * k, y - hh, x + hw * k, y + hh)
        pth = skia.Path()
        if form == 'oval': pth.addOval(r)
        else: pth.addRRect(skia.RRect.MakeRectXY(r, 5.0 * k, 5.0))
        c.drawPath(pth, glass); c.drawPath(pth, ink)
    for x, y, k in L: lens(x, y, k)
    if len(L) == 2:  # the bridge over the nose
        (x0, y0, k0), (x1, y1, k1) = L
        br = skia.Path(); br.moveTo(x0 + hw * k0, y0 - .25 * hh); br.quadTo((x0 + x1) / 2, min(y0, y1) - .55 * hh, x1 - hw * k1, y1 - .25 * hh)
        c.drawPath(br, ink)
    ear = P.get('ear')
    near = max(L, key=lambda e: e[2])
    if ear and near[2] < .92:  # a turned head: the arm from the near lens's outer edge back to the ear
        ex_ = sum(q[0] for q in ear) / len(ear); ey_ = min(q[1] for q in ear) + .3 * (max(q[1] for q in ear) - min(q[1] for q in ear))
        side = 1.0 if ex_ > near[0] else -1.0
        arm = skia.Path(); arm.moveTo(near[0] + side * hw * near[2], near[1] - .3 * hh); arm.lineTo(ex_, ey_)
        c.drawPath(arm, _paint(gc_, max(2.0, rim * .8)))


def _head_at(ch, ab, ah, ps, mats, base):
    """8. 12. 2026: the head group's matrix (mirrored like the head parts) and the head polygon at this angle."""
    hp = next(q for q in ch['parts'] if q['id'] == 'head')
    pts, mir = _part_points(ch, hp, ab, ah)
    gm = skia.Matrix.Concat(base, _group_matrix(ch, hp['group'], ps, mats))
    if mir:
        px = ch['groups'][hp['group']].get('pivot', [0, 0])[0]; gm.preTranslate(2 * px, 0); gm.preScale(-1, 1)
    return gm, pts


def _face_pts(ch, ab, ah):
    by = {q['id']: q for q in ch['parts']}
    return {k: _part_points(ch, by[k], ab, ah)[0] for k in ('head', 'noseF', 'mouth', 'ear') if k in by}


def _back_collar(c, ch, gm, pts, K, ab=180.0):
    ys = [q[1] for q in pts]; xs = [q[0] for q in pts]
    y0 = min(ys) + .62 * (max(ys) - min(ys)); w = (max(xs) - min(xs)) * .62
    tor = next((q for q in ch['parts'] if q['id'] == 'torso'), None)
    c.save(); c.setMatrix(gm)
    yb = max(ys) + 4  # the cardigan covers the rest of the neck below the band (the front drawing's neck runs down into a V)
    band = _path([(-w, y0 - 6), (0, y0 + 6), (w, y0 - 6), (w * 1.2, yb), (-w * 1.2, yb)], True)
    CB_ = ch.get('_coat') if os.environ.get('RM_COATDET_OLD') != '1' else None
    tdc_ = bool(_tunic(CB_) and (CB_.get('collar') or {}).get('type') == 'closed_turn_down')  # 18. 12.: turn-down collar from behind = a lower band
    if CB_ and (CB_.get('collar') in ('stand', 'knit') or tdc_):  # 10. 12.: the stand / knitted collar from behind - a tall band, no shirt collar
        knit = CB_['collar'] == 'knit'; h_ = 52.0 if knit else 38.0 if tdc_ else 46.0
        bd_ = skia.Path(); bd_.moveTo(-w * 1.25, y0 - h_ + 34); bd_.quadTo(0, y0 - h_ - 8, w * 1.25, y0 - h_ + 34)
        bd_.lineTo(w * 1.35, yb); bd_.lineTo(-w * 1.35, yb); bd_.close()
        c.drawPath(bd_, _paint(ch['_col'].get('R', ch['_col'].get('E')) if knit else ch['_col'].get('O')))
        c.save(); c.clipPath(bd_, doAntiAlias=True)
        if knit:
            x_ = -w * 1.3
            while x_ < w * 1.3: c.drawLine(x_, y0 - h_, x_, yb, _paint(K, 1.0, .35)); x_ += 8.0
        else: c.drawLine(-w * 1.3, (y0 - h_ + 24 + yb) / 2, w * 1.3, (y0 - h_ + 24 + yb) / 2, _paint(K, 1.0, .35))
        ol_ = skia.Path(); ol_.moveTo(-w * 1.35, yb); ol_.lineTo(-w * 1.25, y0 - h_ + 34); ol_.quadTo(0, y0 - h_ - 8, w * 1.25, y0 - h_ + 34); ol_.lineTo(w * 1.35, yb)
        c.restore(); c.drawPath(ol_, _paint(K, 2.5)); c.restore(); return  # no line along the bottom: the collar grows out of the coat
    if os.environ.get('RM_BACKREF_OLD') != '1' and ch['_col'].get('W') is not None:  # 9. 12.: the white shirt collar shows above the coat collar
        sc_ = _path([(-w * .9, y0 - 22), (0, y0 - 12), (w * .9, y0 - 22), (w, y0 - 4), (0, y0 + 8), (-w, y0 - 4)], True)
        c.drawPath(sc_, _paint(ch['_col']['W'])); c.drawPath(sc_, _paint(K, 2.0))
    c.drawPath(band, _paint(ch['_col'][tor['fill'] if tor else 'C']))
    c.drawPath(_path([(-w * 1.05, y0 - 7), (0, y0 + 6), (w * 1.05, y0 - 7)], False), _paint(K, 2.5))
    c.drawPath(_path([(-w * .9, y0 + 16), (0, y0 + 26), (w * .9, y0 + 16)], False), _paint(K, 1.5))
    CO_ = ch.get('_coat') if os.environ.get('RM_COATDET_OLD') != '1' else None
    if CO_ and CO_.get('fur'):  # 10. 12.: the fur collar goes round the back of the neck
        _fur(c, _path([(-w * 1.1, y0 - 10), (0, y0 - 2), (w * 1.1, y0 - 10), (w * 1.25, y0 + 30), (0, y0 + 40), (-w * 1.25, y0 + 30)], True), ch['_col'], K, alpha=_fur_k(ab))
    c.restore()


def _back_coat(c, ch, gm, path, ab, K, hem=None):
    """9. 12. (muz_a back reference): the back of a coat / cardigan - one soft shadow down the far side (instead of the front's
    two panels), the centre back seam from the collar to the hem and a short vent at the hem; the seam moves off-centre in 3/4."""
    col = ch['_col']; b = path.computeTightBounds(); x0, x1, y0, y1 = b.left(), b.right(), b.top(), b.bottom(); w = x1 - x0
    if hem is not None: y1 = min(y1, hem)  # 10. 12.: a short coat
    tor = next((q for q in ch['parts'] if q['id'] == 'torso'), None); sh = col.get('C2' if 'C2' in col else 'D', col.get('D'))
    for q in ch['parts']:
        if q['id'] == 'torso_sh' and q.get('fill'): sh = col[q['fill']]
    c.save(); c.setMatrix(gm); c.clipPath(path, doAntiAlias=True)
    if hem is not None: c.clipRect(skia.Rect(x0 - 200, y0 - 200, x1 + 200, hem))
    p_ = _paint(sh, 0, .55); p_.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)); c.drawRect(skia.Rect(x1 - w * .2, y0 - 50, x1 + 40, y1 + 50), p_)
    sx = (x0 + x1) / 2 - .2 * w * math.sin(math.radians(ab)); top = y0 + .2 * (y1 - y0)
    if _coat(ch.get('legs')) or hem is not None: c.drawPath(_path([(sx, top), (sx - 1, y1 + 4)], False), _paint(K, 1.6, .75))  # 9. 12.: the coat goes on below - seam and vent continue there
    else:
        c.drawPath(_path([(sx, top), (sx - 2, y1 - 120), (sx, y1 + 4)], False), _paint(K, 1.6, .75))
        c.drawPath(_path([(sx, y1 - 120), (sx + 16, y1 - 100), (sx + 18, y1 + 4)], False), _paint(K, 1.4, .6))  # the vent
    c.restore()


def _plain_part(c, ch, p, ab, ah, ps, mats, base, K, k=1.0):
    """9. 12.: one part drawn plainly (fill + ink) - the ears again over the back-of-head hair."""
    al = _show(ch, p, ab, ah) * k
    if al < .02: return
    pts, mir = _part_points(ch, p, ab, ah, ps.get('mouth'))
    if _tiny(pts): return
    gm = skia.Matrix.Concat(base, _group_matrix(ch, p['group'], ps, mats))
    if mir:
        px = ch['groups'][p['group']].get('pivot', [0, 0])[0]; gm.preTranslate(2 * px, 0); gm.preScale(-1, 1)
    c.save(); c.setMatrix(gm); pa = _path(pts, p.get('close', True) and p.get('fill') is not None)
    if p.get('fill') is not None: c.drawPath(pa, _paint(ch['_col'][p['fill']], 0, al))
    if p.get('ink'): c.drawPath(pa, _paint(K, p['ink'], al))
    c.restore()


def _show(ch, p, ab, ah):
    sh = p.get('show')
    if not sh: return 1.0
    a = abs(ah if p.get('drive') == 'head' else ab)
    ks = sorted(int(x) for x in sh)
    if len(ks) == 1: return sh[str(ks[0])]
    k0, k1, u = _seg(ks, a)
    return sh[str(k0)] + (sh[str(k1)] - sh[str(k0)]) * u


def _group_matrix(ch, g, pose, cache):
    if g in cache: return cache[g]
    gd = ch['groups'][g]
    m = skia.Matrix() if not gd.get('parent') else _cp(_group_matrix(ch, gd['parent'], pose, cache))
    px, py = gd.get('pivot', [0, 0])
    for kind, val in gd.get('pose', {}).items():  # e.g. {"rotate": "tilt", "dy": "dip"}
        v = pose.get(val, 0.0)
        if kind == 'dy': m.preTranslate(0, v)
        elif kind == 'dx': m.preTranslate(v, 0)
        elif kind == 'rotate': m.preRotate(v, px, py)
    hb_ = float(pose.get('head_big') or 1.0)
    if g == 'head' and hb_ != 1.0:  # 15. 12. (look "bold", his 20:29 "4 a 16"): an adult head a little bigger, grown from the chin, adult face kept
        m.preScale(hb_, hb_, px, _chin_y(ch))
    hk_ = float(pose.get('head_k') or 1.0)
    if g == 'head' and hk_ != 1.0 and os.environ.get('RM_CHILDNECK_OLD') != '1':  # 19. 12. (tester tom-ella): a child's neck is short;
        m.preTranslate(0, CHILD_NECK_DY * (hk_ - 1.0) / .6)  # the head sits lower on it (at head_k 1.6 by CHILD_NECK_DY units)
    if g == 'head' and hk_ != 1.0:  # 11. 12. (child): a bigger head, grown from the chin (the neck join stays put)
        m.preScale(hk_, hk_ * CHILD_HEAD_KY, px, _chin_y(ch))  # taller than wide: the shorter child face (_child_face) keeps the head's height
    cache[g] = m
    return m


def _chin_y(ch):
    """Lowest point of the head outline in the front key (muz_a: 124)."""
    if '_chin' not in ch:
        hp_ = next((p for p in ch['parts'] if p['id'] == 'head'), None)
        ch['_chin'] = max(q[1] for q in hp_['keys']['0']) if hp_ and 'keys' in hp_ else HEAD_H + TOP_LOCAL
    return ch['_chin']


TOP_LOCAL = -110.0  # head top in local units (muz_a)
CHILD_HEAD_KY = 1.09  # 11. 12. evening: extra height (the child face brings the skull down 23.6 units: 7.1 heads -> 6.5)
CHILD_HEAD_K = 1.25  # 11. 12.: head 234 -> 292 units on a ~1810 figure = 6.2 heads (child ~8-10 years; adult 7.5)


CHILD_NECK_DY = 22.0  # 19. 12.: head lowered onto the neck for a child (local units ~ mm at head_k 1.6)
CHILD_LEG_K = .90  # 19. 12. (tester tom-ella, his "Všechno oprav"): thigh + shank of a child = .90 of the adult's (hip ~.46 of the
# stature with head_k 1.6 instead of .53 = the adult's; a 7-year-old ~.46-.48, Snyder 1977 anthropometry of US children)


def child_leg_k(spec):
    """19. 12.: leg length factor for a child full-body char: spec "leg_k", else CHILD_LEG_K; 1.0 for adults or RM_CHILDLEG_OLD=1."""
    if not spec or spec.get('age') != 'child' or os.environ.get('RM_CHILDLEG_OLD') == '1': return 1.0
    return float(spec.get('leg_k', CHILD_LEG_K))


def child_k(spec):
    """Head scale for a child on a full-body char: spec "head_k", else CHILD_HEAD_K; 1.0 for adults or RM_CHILDBODY_OLD=1."""
    if not spec or spec.get('age') != 'child' or os.environ.get('RM_CHILDBODY_OLD') == '1': return 1.0
    return float(spec.get('head_k', CHILD_HEAD_K))


def _cp(m): return skia.Matrix.Concat(m, skia.Matrix())


def _bold_cool(ch):
    """15. 12. look "bold": shadow tones toward blue-violet, skin light a little warmer (temperature, not just darker)."""
    ch2 = dict(ch); col = dict(ch['_col']); ch2['_col'] = col
    def mix(cv, t, k):
        r, g, b = (cv >> 16) & 255, (cv >> 8) & 255, cv & 255
        return skia.Color(int(r + (t[0] - r) * k), int(g + (t[1] - g) * k), int(b + (t[2] - b) * k), (cv >> 24) & 255)
    for tk in ('H', 'E', 'D', 'T', 'Q'):
        if tk in col: col[tk] = mix(col[tk], (70, 66, 130), BOLD_COOL)
    if 'F' in col: col['F'] = mix(col['F'], (255, 214, 160), .12)
    return ch2


def _paint(col, w=0, alpha=1.0):
    p = skia.Paint(Color=col, AntiAlias=True)
    if alpha < 1: p.setAlphaf(alpha)
    if w:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w)
        p.setStrokeJoin(skia.Paint.kRound_Join); p.setStrokeCap(skia.Paint.kRound_Cap)
    return p


def _path(pts, close):
    if BOLD[0] and BOLD[0].get('round') and BOLD[0].get('now') and len(pts) >= 4:
        return _round_path(pts, close, BOLD[0]['round'])
    q = skia.Path(); q.moveTo(*pts[0][:2])
    for x in pts[1:]: q.lineTo(*x[:2])
    if close: q.close()
    return q


def _round_path(pts, close, k):
    """15. 12. look "bold": the same points as a soft curve (Catmull-Rom as cubic Beziers, tension k): round shape language
    instead of the angular polygons, every key and blend unchanged."""
    P = [tuple(x[:2]) for x in pts]; n = len(P)
    q = skia.Path(); q.moveTo(*P[0])
    segs = range(n) if close else range(n - 1)
    for i in segs:
        p0 = P[i - 1] if (close or i > 0) else P[i]; p1 = P[i]; p2 = P[(i + 1) % n]
        p3 = P[(i + 2) % n] if (close or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 6, p1[1] + (p2[1] - p0[1]) * k / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 6, p2[1] - (p3[1] - p1[1]) * k / 6)
        q.cubicTo(*c1, *c2, *p2)
    if close: q.close()
    return q


def _tiny(pts):
    xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
    return max(xs) - min(xs) < .6 and max(ys) - min(ys) < .6


_BACKNOW = [False]


def _bold_face_shadows(c, drawn):
    """15. 12. look "bold" (his plasticity notes 21:41): the small shadow shapes that make the skull round, cast from the key
    light (char-local +x, from above): hair on the forehead, brows on the eyes, under the nose, the head on the neck.
    Each is the casting part's own path, moved away from the light and clipped to the receiving part - so they turn with
    every key, blend and mocap pose. Cool colour (the shadow goes blue, not just darker)."""
    hg_, hp_ = drawn['head']
    sh_ = skia.Paint(AntiAlias=True, Color=BOLD_SHADOW); sh_.setAlphaf(.34)
    m0_ = c.getTotalMatrix()
    def moved(gm, ux, uy):  # gm shifted by (ux, uy) head-local units, in screen space (mirrored parts move the same way)
        v_ = hg_.mapVector(ux, uy); m_ = skia.Matrix.Translate(v_.x(), v_.y()); return skia.Matrix.Concat(m_, gm)
    def cast(src, dst, ux, uy, stroke=0.0, alpha=.34, minus=True):
        if src not in drawn or dst not in drawn: return
        sg_, sp_ = drawn[src]; dg_, dp_ = drawn[dst]
        c.save(); c.setMatrix(dg_); c.clipPath(dp_, doAntiAlias=True)
        if minus: c.setMatrix(sg_); c.clipPath(sp_, skia.ClipOp.kDifference, True)
        c.setMatrix(moved(sg_, ux, uy)); p_ = skia.Paint(sh_); p_.setAlphaf(alpha)
        if stroke: p_.setStyle(skia.Paint.kStrokeAndFill_Style); p_.setStrokeWidth(stroke); p_.setStrokeJoin(skia.Paint.kRound_Join)
        c.drawPath(sp_, p_); c.restore()
    cast('hair', 'head', -5, 11, alpha=.36)            # hair on the forehead
    for b_ in ('brow1', 'brow2'): cast(b_, 'head', -2, 6, stroke=7, alpha=.30, minus=False)  # brows on the eyes
    cast('noseF', 'head', -7, 9, alpha=.30)            # under the nose
    cast('head', 'neck', -4, 16, alpha=.42)            # the head on the neck
    c.setMatrix(m0_)


# 15. 12. 2026 (his 20:29 "4 a 16", 20:58 "postavy ... aby fungovaly i šablony na pohyb"): cast "look": "bold" = the style of
# references 04 / 16 on the same rig (all motion, clips and turns unchanged): a heavy silhouette line and a light halo round the
# whole figure (layer filter, so inner lines stay thin), a slightly bigger head, heavier brows / nose / mouth. RM_BOLDLOOK_OLD=1 = ignored.
BOLD = [None]
BOLD_LINES = {'brow1': 1.5, 'brow2': 1.5, 'noseL': 1.4, 'mouth': 1.5, 'cheek': 1.6, 'mouth_in': 1.2}
BOLD_HEAD = 1.2
BOLD_ROUND = .55  # curve tension of the round outlines (0 = the polygons)
BOLD_ROUND_BODY = ('collar', 'collar2', 'neck')
BOLD_SHADOW = skia.Color(58, 58, 112)
BOLD_COOL = .22  # shadow tokens pulled toward blue-violet by this share
BOLD_RIM = 7.0   # lit-edge width, figure units
BOLD_TEX = .07   # painted mottling over the figure (alpha)
BOLD_INK = 6.0    # silhouette line, figure units (H 1750 = 1.75 m: ~6 mm)
BOLD_HALO = 5.0   # halo beyond it, figure units


def draw(c, ch, pose=None, x=0.0, y=0.0, s=1.0):
    """Draw the character on skia canvas c with its origin at (x, y), scale s."""
    ps = dict(DEF_POSE); ps.update(pose or {})
    ab, ah = ps['body'], ps['head']
    CHILD_FACE[0] = float(ps.get('head_k') or 1.0) - 1.0  # 11. 12.: child face while this figure is drawn
    FACE_AX[0] = ch.get('_face')  # 13. 12.: this figure's face axes (None = muz_a as drawn)
    EXPR[0] = dict(ps['expr'], _flip=ps['body'] < 0) if ps.get('expr') and not MIMI_OFF else None  # 18. 12.: expression (mimika.json)
    flip = ab < 0 or (ab == 0 and math.copysign(1.0, ab) < 0)  # -0.0 = front, mirrored (draw_spec front_side)
    if flip: ab, ah = -ab, -ah
    # 7. 12. evening (open point "back view"): past 90 deg the figure turns away. A body at angle a > 90 is the front drawing
    # at 180 - a, same facing direction (the silhouette is mirrored in depth, not on screen, and the camera keeps seeing the
    # same side, so the near arm stays near): no jump at 90. Head past 90: the face parts go, hair covers the head (_back_hair).
    # Body and head decide separately (a head can look back over a turned-away body). RM_CHARBACK_OLD=1 = profile as before.
    back_b = back_h = False
    _BACKNOW[0] = False
    if os.environ.get('RM_CHARBACK_OLD') != '1':
        if ab > 90: ab, back_b = 180.0 - ab, True
        if abs(ah) > 90: ah, back_h = math.copysign(180.0 - abs(ah), ah), True
    else: ab = min(ab, 90.0); ah = math.copysign(min(abs(ah), 90.0), ah)
    _BACKNOW[0] = back_b  # 8. 12. 2026: _draw_skirt needs it (the seated apron is not seen from behind)
    col, K = ch['_col'], ch['_col'][ch.get('ink', 'K')]
    c.save(); c.translate(x, y); c.scale(-s if flip else s, s)
    mats, drawn = {}, {}
    BG = ps.get('body_geo')  # 7. 12. full body (engine/body.py): legs in floor coordinates, the upper body rides on the pelvis
    dy = BG['pelvis_dy'] if BG else 0.0
    sw0_ = _sway(BG, ab)[0]
    if ps.get('arm_far'):  # 7. 12.: behind the torso (and behind the legs: it hangs on the far side)
        c.save(); c.translate(sw0_, dy)
        if BG and BG.get('lean'): c.rotate(BG['lean'] * math.sin(math.radians(ab)), 0, BG['hip_y'] - dy)
        if VOL and ps.get('contact_far'): _contact(c, ch, ps['arm_far'], ps['contact_far'])
        if VOL: c.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, .14).toColor(), skia.BlendMode.kSrcATop)))  # 8. 12.: the far arm a shade darker (in the shadow of the body)
        _draw_arm(c, ch, *ps['arm_far'], near=False)
        if VOL: c.restore()
        c.restore()
    nb_seat_ = bool(back_b and BG and (BG.get('seated') or (BG.get('sit_k') or 0) > .5) and ps.get('arm_near') and os.environ.get('RM_SITBACK_OLD') != '1')
    if nb_seat_:  # 10. 12. (reference 07, seated with the back to the camera): the hands rest on the thighs in front of the body,
        # so from behind the near arm goes behind the coat as well (it was drawn over the back, palm and all); the elbows
        # still stand out at the sides
        c.save(); c.translate(sw0_, dy)
        if BG.get('lean'): c.rotate(BG['lean'] * math.sin(math.radians(ab)), 0, BG['hip_y'] - dy)
        _draw_arm(c, ch, *ps['arm_near'], near=True); c.restore()
    m_legs_ = c.getTotalMatrix()
    lab_ = ab
    if BG and ps.get('legs_body') is not None:  # 11. 12. (engine/bvh.py twist): the legs at the hips' angle, the torso at the shoulders'
        la_ = -ps['legs_body'] if flip else ps['legs_body']
        if os.environ.get('RM_CHARBACK_OLD') != '1' and la_ > 90: la_ = 180.0 - la_
        lab_ = max(0.0, min(90.0, la_)) if back_b == (abs(ps['legs_body']) > 90) else ab  # (a twist across 90 deg keeps the torso's angle)
    if BG: _draw_legs(c, ch, BG, lab_)
    if dy or sw0_: c.translate(sw0_, dy)
    if BG and BG.get('lean'):  # sitting down / standing up: the trunk leans forward from the hips (side views)
        c.rotate(BG['lean'] * math.sin(math.radians(ab)), 0, BG['hip_y'] - dy)
    base = c.getTotalMatrix()
    lw0_ = _lapw(_elev(BG, math.cos(math.radians(ab))), math.cos(math.radians(ab))) if BG else 0.0
    if lw0_ > 0 and ps.get('arm_far'):  # 7. 12. night: seated toward the camera the far hand lies on the far thigh, in front of the
        c.saveLayerAlpha(None, int(255 * lw0_))  # legs (faded in with _lapw: no order switch when turning)
        if VOL: c.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Blend(skia.Color4f(0, 0, 0, .14).toColor(), skia.BlendMode.kSrcATop)))
        _draw_arm(c, ch, *ps['arm_far'], near=False)
        if VOL: c.restore()
        c.restore()
    c.save()
    CO_ = ch.get('_coat') if os.environ.get('RM_COATDET_OLD') != '1' else None  # 10. 12.: coat preset (data/coats.json)
    HEM_ = float(CO_['hem']) if CO_ and CO_.get('hem') else None; cuts_ = []
    if BG and (BG.get('seated') or BG.get('sit_k')):  # the jacket hem lies on the lap: nothing of the trunk below the seat
        ca_ = math.cos(math.radians(ab))  # 7. 12. night: from the front the hem lies on the foreshortened lap, about a third of
        lw_ = _lapw(_elev(BG, ca_), ca_)   # the way to the knee - at +95 it hid the whole lap and the knee tops (RM_LAP_OLD=1 = off)
        rc_ = skia.Rect(-2000, -2000, 2000, BG['hip_y'] + 95 - LAP_HEM * lw_ + (1 - BG.get('sit_k', 1.0)) * 600 - dy)
        c.clipRect(rc_); cuts_.append((_cp(c.getTotalMatrix()), rc_))
    hide_ = set(ch.get('_hide') or ())  # 8. 12.: parts an outfit preset hides (the bun under a headscarf)
    newb_ = os.environ.get('RM_BACKREF_OLD') != '1'
    if back_b: hide_ |= set(ch.get('back_hide_body', BACK_HIDE_BODY)) | (set(BACK_HIDE_BODY2) if newb_ and 'back_hide_body' not in ch else set())
    ears_ = [q for q in ch['parts'] if q['id'] in BACK_EARS and q['id'] not in hide_] if back_h and newb_ else []  # 8. 12.: not under a headscarf
    band_ = bool(CO_ and CO_.get('collar') in ('stand', 'knit'))
    if band_: hide_ |= {'lapel', 'collar', 'collar2'}  # 10. 12.: a stand / knitted collar instead of the jacket's lapels
    tdc_ = bool(_tunic(CO_) and (CO_.get('collar') or {}).get('type') == 'closed_turn_down')  # 18. 12. (petrov83): closed turn-down collar
    odc_ = bool(_tunic(CO_) and (CO_.get('collar') or {}).get('type') == 'open_turn_down')  # 18. 12.: open collar with shirt (and tie)
    if back_h: hide_ |= {p['id'] for p in ch['parts'] if p['group'] == 'head' and p['id'] not in ch.get('back_keep', BACK_KEEP) and not p.get('back')}
    HD_ = ch.get('_hairdo'); BD_ = ch.get('_beard'); hd_back_ = False  # 8. 12. 2026: hairdo / beard (engine/hair3d.py)
    GL_ = [] if ch.get('_glasses') else None  # 18. 12. (petrov83): spectacles (face preset _style.glasses), RM_GLASSES_OLD=1 = none
    A_ = (180.0 - abs(ah)) if back_h else abs(ah)
    ear3d_ = None  # 8. 12. 2026: ears from behind on the 3-D head (hair3d.ear); RM_EAR3D_OLD=1 = the old key ears
    if back_h and newb_ and os.environ.get('RM_EAR3D_OLD') != '1' and not ({'ear', 'earin'} & hide_):
        by_ = {q['id']: q for q in ch['parts']}
        if 'ear' in by_: ear3d_ = {k: by_[k]['keys']['90'] for k in ('ear', 'earin') if k in by_}
    # 8. 12. 2026 (user): from behind the ears show only on a bald head; under hair they go behind it - the near ear fades
    # out over the first 12 deg past the profile (no pop at 90), the far ear is not drawn
    ear_bald_ = bool(HD_ and HD_.get('dome')) or os.environ.get('RM_EARHIDE_OLD') == '1'
    ear_k_ = 1.0 if ear_bald_ else 1.0 - _sm((A_ - 90.0) / 12.0)
    for p in ch['parts']:
        if HD_ and not hd_back_ and p['id'] in ('ear2', 'head'):  # the back hair layer: behind the head and the far ear
            hd_back_ = True; hgm_, hpts_ = _head_at(ch, ab, ah, ps, mats, base)
            c.save(); c.setMatrix(hgm_); hair3d.back_layer(c, ch, HD_, hpts_, A_, K); c.restore()
        if ear3d_ and ear_bald_ and p['id'] == 'head':  # 8. 12. 2026: from behind the far ear sits behind the head (shows past its outline only)
            hgm_, hpts_ = _head_at(ch, ab, ah, ps, mats, base)
            c.save(); c.setMatrix(hgm_); hair3d.ear(c, ch, hpts_, A_, K, 1, ear3d_); c.restore()
        if HD_ and p['id'] == 'hair' and not back_h and 'head' in drawn:  # the front hair layer in place of the char's hair
            hgm_, hpts_ = _head_at(ch, ab, ah, ps, mats, base)
            c.save(); c.setMatrix(hgm_); fp_ = hair3d.front_layer(c, ch, HD_, hpts_, A_, K); c.restore()
            if fp_ is not None: drawn['hair'] = (hgm_, fp_)
        if BD_ and p['id'] == 'ear' and not back_h and 'head' in drawn:  # beard: over the hair's sideburn, under the near ear and the mouth
            hgm_, _ = _head_at(ch, ab, ah, ps, mats, base)
            c.save(); c.setMatrix(hgm_); hair3d.beard(c, ch, BD_, _face_pts(ch, ab, ah), K); c.restore()
        if band_ and not back_b and p['group'] != 'body' and p['id'] != 'chin_sh' and 'neck' in drawn:
            _band_collar(c, ch, drawn['neck'], CO_, ab, K); band_ = False  # over the neck and the trunk, under the head
        if odc_ and not back_b and p['id'] in ('lapel', 'collar2', 'collar') and 'neck' in drawn:
            _tunic_shirt(c, ch, drawn['neck'], CO_, K); odc_ = False  # 18. 12.: shirt and tie in the open collar, under the collar flaps
        if tdc_ and not back_b and p['group'] != 'body' and p['id'] != 'chin_sh' and 'neck' in drawn:
            _turn_collar(c, ch, drawn['neck'], CO_, ab, K); tdc_ = False  # 18. 12.: the uniform's turn-down collar, same place
        if p['id'] in hide_ or (back_h and p.get('back')) or p in ears_: continue
        al = _show(ch, p, ab, ah)
        if al < .02: continue
        pts, mir = _part_points(ch, p, ab, ah, ps.get('mouth'))
        if BOLD[0]: BOLD[0]['now'] = p['group'] == 'head' or p['id'] in BOLD_ROUND_BODY  # round shapes on the head and the coat's top, not on details
        gm = skia.Matrix.Concat(base, _group_matrix(ch, p['group'], ps, mats))
        if mir:
            px = ch['groups'][p['group']].get('pivot', [0, 0])[0]
            gm.preTranslate(2 * px, 0); gm.preScale(-1, 1)
        c.save(); c.setMatrix(gm)
        if _REC[0] is not None and p['id'] in ('mouth', 'ear', 'ear2') and pts and os.environ.get('RM_BVHSIP_OLD') != '1':
            # 11. 12.: where the mouth / the near ear were drawn (caller's coordinates): a held bottle's neck goes to the lips,
            # a receiver to the ear and the mouth (engine/shots.py, engine/bvh.py)
            qx_ = sum(q[0] for q in pts) / len(pts); qy_ = sum(q[1] for q in pts) / len(pts)
            dv_ = gm.mapXY(qx_, qy_); pr_ = _REC[0]['inv'].mapXY(dv_.x(), dv_.y())
            _REC[0].setdefault('face', {})[p['id']] = (pr_.x(), pr_.y())
        if p['id'] == 'mouth' and FACE_AX[0] and not FACE_OFF and float(FACE_AX[0].get('age_lines', 0.0)) > .02 and not back_h:
            _age_lines(c, ch, ab, ah, float(FACE_AX[0]['age_lines']), K)  # 13. 12.: an older face (forehead, nose-to-mouth lines)
        if p.get('type') == 'eye':
            ex, ey, sx = pts[0]
            if GL_ is not None and not back_h:  # 18. 12.: where each eye is (device), for the spectacles drawn after the face
                dv_ = gm.mapXY(ex, ey); GL_.append((dv_.x(), dv_.y(), abs(sx)))
            _eye(c, ch, ex, ey, sx, ps['gaze'], ps['blink'], K)
            c.restore(); continue
        if _tiny(pts): c.restore(); continue
        close = p.get('close', True)
        path = _path(pts, close and p.get('fill') is not None)
        if HD_ and p['id'] == 'head': path = hair3d.round_head(ch, pts, path)  # 8. 12. 2026: a round skull under the hairdo
        if p.get('clip') in drawn:
            cm, cp = drawn[p['clip']]
            c.setMatrix(cm); c.clipPath(cp, doAntiAlias=True); c.setMatrix(gm)
        if HEM_ is not None and p['id'] in ('torso', 'torso_sh', 'torso_sh2'):  # 10. 12.: a short coat - the trunk ends at the hem
            c.clipRect(skia.Rect(-4000, -4000, 4000, HEM_))
            if p['id'] == 'torso': cuts_.append((_cp(gm), skia.Rect(-4000, -4000, 4000, HEM_)))
        if back_h and p['id'] == 'head' and newb_:  # 9. 12.: from behind, below the hairline only the neck shows (no jaw / chin outline)
            hb_ = path.computeTightBounds(); hcx_, hcy_ = (hb_.left() + hb_.right()) / 2, (hb_.top() + hb_.bottom()) / 2; hr_ = (hb_.right() - hb_.left()) / 2
            u_ = 1.0 - _sm((abs(ah) - 40.0) / 40.0)  # fades out toward the profile (same curve as _back_hair: the drawing at 90 is the old one)
            cl_ = skia.Path(); cl_.addRect(skia.Rect(hb_.left() - 400, hb_.top() - 400, hb_.right() + 400, hcy_ + (BACK_HL[0] + .02) * (hb_.bottom() - hcy_)))
            nw_ = hr_ * (BACK_NECK + (1 - BACK_NECK) * (1 - u_)); cl_.addRect(skia.Rect(hcx_ - nw_, hb_.top(), hcx_ + nw_, hb_.bottom() + 400))
            if HD_:  # 8. 12. 2026: under a hairdo the skin from behind = the round skull, the cheek on the face side and the neck
                # (the old hairline rectangles left square skin corners beside the narrower 3-D hair)
                uu_ = math.sin(math.radians(abs(ah)))
                yc2_, R2_, ry2_ = hair3d.fit(ch); l2_, r2_ = hair3d._cross(pts, yc2_)
                sd2_ = skia.Path(); sd2_.addOval(skia.Rect(l2_, yc2_ - ry2_ * R2_, r2_, yc2_ + ry2_ * R2_))  # the skull, round all round
                tp2_ = skia.Path(); tp2_.addRect(skia.Rect(hb_.left() - 400, hb_.top() - 400, hb_.right() + 400, yc2_))
                nk_ = skia.Path(); nk_.addRect(skia.Rect(hcx_ - nw_, yc2_, hcx_ + nw_, hb_.bottom() + 400))  # from the skull centre (from hcy it left a notch toward the profile)
                bt_ = hb_.bottom() - yc2_; wg_ = []
                for sx_, g_ in ((-1, 0.0), (1, uu_)):  # from the skull's side down to the neck: a wedge behind the ear; on the face
                    # side it grows with the turn toward the profile into the cheek and jaw (bounded by the head drawing itself)
                    w_ = skia.Path(); xn_ = hcx_ + sx_ * nw_; xo_ = hcx_ + sx_ * 6 * hr_
                    w_.addPoly([(xn_, yc2_), (xo_, yc2_), (xo_, yc2_ + 1.25 * g_ * bt_), (xn_, yc2_ + (.35 + .9 * g_) * bt_)], True); wg_.append(w_)
                fo_ = _union(wg_)
                hd_skin_ = _union([tp2_, sd2_, nk_] + wg_); c.clipPath(hd_skin_, doAntiAlias=True)
            else: c.clipPath(cl_, doAntiAlias=True)
            if abs(ah) < 70.0 and os.environ.get('RM_HAIRFADE_OLD') != '1' and not HD_:  # 9. 12.: with the round back hair the head skin keeps to the
                # skull, the face side and the neck (the head polygon's forehead corner stuck out above the cheek as a skin square)
                sk_ = skia.Path(); hw2_ = hr_ * 1.1; sk_.addOval(skia.Rect(hcx_ - hw2_, hb_.top() - 12, hcx_ + hw2_, hb_.bottom() - .1 * (hb_.bottom() - hb_.top())))
                uu_ = math.sin(math.radians(abs(ah))); fx_ = hcx_ + hr_ * (2.0 - 1.25 * uu_)
                fo_ = skia.Path(); fo_.addOval(skia.Rect(fx_ - .9 * hr_, hcy_ + BACK_FACE_TOP * hr_, fx_ + .9 * hr_, hcy_ + 1.3 * hr_))
                nk_ = skia.Path(); nk_.addRect(skia.Rect(hcx_ - 4 * hr_, hcy_, hcx_ + 4 * hr_, hb_.bottom() + 400))
                c.clipPath(_union([sk_, fo_, nk_]), doAntiAlias=True)
        if p.get('fill') is not None: c.drawPath(path, _paint(col[p['fill']], 0, al))
        w = p.get('ink', 0)
        if BOLD[0] and w: w *= BOLD[0]['lines'].get(p['id'], 1.0)  # 15. 12. look "bold": heavier brows, nose, mouth (the readable face)
        if back_b and newb_ and p['id'] == 'neck': w = 0
        if back_h and newb_ and p['id'] == 'head':  # 9. 12.: below the hairline only the neck's two sides are lined (the jaw outline read as a chin)
            if u_ > .01:
                if HD_: c.save(); c.clipPath(fo_, skia.ClipOp.kDifference, True)  # 8. 12. 2026: not across the visible cheek
                ny0_ = hcy_ + .5 * (hb_.bottom() - hcy_) if HD_ else hcy_  # 8. 12. 2026: under a hairdo from the nape down (above it the line ran past the ear)
                for sx_ in (-1, 1): c.drawPath(_path([(hcx_ + sx_ * nw_, ny0_), (hcx_ + sx_ * nw_ * 1.04, hb_.bottom())], False), _paint(K, w * .8, u_))
                if HD_: c.restore()
            al = al * (1.0 - u_)  # the jaw outline fades in toward the profile  # 9. 12.: the front neck's V lines read as a chin from behind
        if w:
            if p.get('ink_segs'):
                for a0, a1 in p['ink_segs']: c.drawPath(_path(pts[a0:a1 + 1], False), _paint(K, w, al))
            else: c.drawPath(path, _paint(K, w, al))
        drawn[p['id']] = (gm, path)
        if BOLD[0]: BOLD[0]['now'] = False
        c.restore()
        if back_h and p['id'] == 'head':
            if BD_:  # 8. 12. 2026: from behind the beard shows on the visible cheek only, under the back hair
                hb2_ = path.computeTightBounds(); c.save(); c.setMatrix(gm)
                if HD_ and newb_: c.clipPath(hd_skin_, doAntiAlias=True)
                hair3d.beard(c, ch, BD_, _face_pts(ch, ab, ah), K, back=((hb2_.left() + hb2_.right()) / 2, (hb2_.top() + hb2_.bottom()) / 2, (hb2_.right() - hb2_.left()) / 2, math.sin(math.radians(abs(ah))), bool(HD_ and newb_)))
                c.restore()
            if HD_:
                if ear3d_: c.save(); c.setMatrix(gm); hair3d.ear(c, ch, pts, A_, K, -1, ear3d_, ear_k_); c.restore()  # under the hair (its notch shows it)
                c.save(); c.setMatrix(gm); fp_ = hair3d.front_layer(c, ch, HD_, pts, A_, K); c.restore()
            else:
                _back_hair(c, ch, p, gm, path, ab, ah, ps, mats, base, K)
                if ear3d_: c.save(); c.setMatrix(gm); hair3d.ear(c, ch, pts, A_, K, -1, ear3d_, ear_k_); c.restore()
            for q_ in ([] if ear3d_ else ears_):  # 9. 12.: the far ear (…2) only near straight-from-behind (in 3/4 it stuck out of the cheek as a skin square)
                k_ = _sm((32.0 - abs(ah)) / 12.0) if q_['id'].endswith('2') and os.environ.get('RM_HAIRFADE_OLD') != '1' else 1.0
                _plain_part(c, ch, q_, ab, ah, ps, mats, base, K, k_)  # 9. 12.: ears stand out over the hair (reference)
        if back_b and newb_ and p['id'] == 'torso': _back_coat(c, ch, gm, path, ab, K, HEM_)
        if CO_ and CO_.get('fur') and p['id'] == 'collar' and not back_b:  # 10. 12.: fur collar over both collar flaps
            fc_ = [drawn[q_] for q_ in ('collar', 'collar2') if q_ in drawn]
            un_ = []
            for (gq_, pq_) in fc_:
                q2_ = skia.Path(pq_); q2_.transform(gq_); un_.append(q2_)
            if un_:
                fu_ = _union(un_); ib_ = skia.Matrix()
                if base.invert(ib_): fu_.transform(ib_)
                c.save(); c.setMatrix(base); _fur(c, fu_, col, K, alpha=_fur_k(ab)); c.restore()
        if back_b and p['id'] == 'neck':  # from behind the neck goes into the collar: a collar band across its base
            _back_collar(c, ch, gm, pts, K, ab)
    if BOLD[0] and 'head' in drawn and not back_h: _bold_face_shadows(c, drawn)
    if CO_ and CO_.get('headscarf') and 'head' in drawn and not back_h:  # 8. 12.: headscarf over the hair, tied under the chin
        _headscarf(c, ch, drawn, ah, CO_, K)
    if GL_ and 'head' in drawn and not back_h:
        hgm_, hpts_ = _head_at(ch, ab, ah, ps, mats, base)
        c.save(); c.setMatrix(hgm_); _glasses(c, ch, GL_, hgm_, _face_pts(ch, ab, ah), K); c.restore()
    if ch.get('_hat') and 'head' in drawn:  # 12. 12. 2026 (Hranice cast): the hat over hair and head at every angle (hair3d.hat)
        hgm_, hpts_ = _head_at(ch, ab, ah, ps, mats, base)
        c.save(); c.setMatrix(hgm_); hair3d.hat(c, ch, ch['_hat'], hpts_, A_, K); c.restore()
    c.restore()  # 7. 12. night: the hem clip ends here - the near hand on the lap lies below the hem
    st_ = bool(BG and _skirt_top(ch))
    if BG and (_coat(ch.get('legs')) or st_) and 'torso' in drawn:  # 9. 12. (reference 01: knee-length coat): the coat below the jacket
        # hem, from the trunk's own hem corners down past the thighs - drawn over the trunk's hem line so it reads as one coat
        low_ = _coat_lower(c, ch, BG, ab, drawn, m_legs_, ps, back=back_b and os.environ.get('RM_BACKREF_OLD') != '1', panels=not st_)
        if st_: low_ = None  # 8. 12.: the skirt is not part of the coat (buttons and the front edge stay on the trunk)
    else: low_ = None
    if CO_ and 'torso' in drawn:  # 10. 12.: buttons, pockets, belt, quilting, zip ... (over the coat, under the near arm)
        _coat_details(c, ch, BG, ab, drawn, m_legs_, low_, back_b and newb_, CO_, cuts_)
    if _tunic(CO_) and (CO_.get('collar') or {}).get('type') == 'open_turn_down' and not back_b:  # 18. 12.: tie, collar tabs / embroidery
        _tunic_collar(c, ch, drawn, CO_, K)
    if ps.get('arm_near') and VOL and 'torso' in drawn and not back_b:  # 8. 12.: the near arm's shadow on the body - the key light
        # comes from the facing side and above, so it falls a little toward -x and down; soft, clipped to the torso
        an_ = ps['arm_near']; tm_, tp_ = drawn['torso']; m0_ = c.getTotalMatrix()
        c.save(); c.setMatrix(tm_); c.clipPath(tp_, doAntiAlias=True); c.setMatrix(m0_)
        c.translate(-26.0, 22.0)
        c.drawPath(_sleeve(ch, an_[0], an_[1], an_[2]), skia.Paint(AntiAlias=True, Color=skia.Color4f(0, 0, 0, .36).toColor(), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8)))
        c.restore()
    if ps.get('arm_near') and VOL and ps.get('contact_near') and not nb_seat_: _contact(c, ch, ps['arm_near'], ps['contact_near'])
    if ps.get('arm_near') and not nb_seat_: _draw_arm(c, ch, *ps['arm_near'], near=True)  # 7. 12.: in front of the torso (3/4: the near arm overlaps its edge)
    if _tunic(CO_) and isinstance(CO_.get('shoulder_boards'), dict) and 'torso' in drawn:  # 18. 12. (petrov83): on top of the shoulders
        _shoulder_boards(c, ch, ps, base, drawn, ab, back_b, CO_, K)
    c.restore()
    CHILD_FACE[0] = 0.0; FACE_AX[0] = None; EXPR[0] = None


# ---------- arms (7. 12.): the engine's own arm poses (kit.ARM, POSES, blends, hand shapes) drawn in the letter style ----------
HAND_ALIAS = {'open': 'open', 'spread': 'open', 'tense': 'open', 'flat': 'flat', 'point': 'point', 'fist': 'fist', 'grip': 'fist',
              'cradle': 'fist', 'clasp': 'fist', 'pinch': 'pinch', 'relaxed': 'relaxed', 'limp': 'relaxed'}


def _quad(a, b, wa, wb):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1.0; nx, ny = -dy / L, dx / L
    return [(a[0] + nx * wa, a[1] + ny * wa), (b[0] + nx * wb, b[1] + ny * wb), (b[0] - nx * wb, b[1] - ny * wb), (a[0] - nx * wa, a[1] - ny * wa)], (nx, ny), (dx / L, dy / L)


# 8. 12. (user: "it mixes up which hand is in front of the body and which behind"): the keyforms put the far half of the
# body on +x (35 deg: the far ear is hidden there, the shade panel of the near flank is on -x, the collar V sits right of
# the middle). The arms and legs had it the other way round: the +x arm / leg was drawn in front. NS = the screen side of
# the near arm and leg (-1 = left when facing right). RM_CHARSIDE_OLD=1 = the old +x near.
NS = 1.0 if os.environ.get('RM_CHARSIDE_OLD') == '1' else -1.0


VOL = os.environ.get('RM_CHARVOL_OLD') != '1'  # 8. 12.: volume pass (far arm a shade darker, the near arm's shadow on the
# body, a lit edge on the sleeves / trousers, contact shadows under hands that rest on a table or the lap). The light keeps the
# engine's convention: the key comes from the side the figure faces (+x local) and from above.


def _sleeve(ch, sh, el, hd):
    """8. 12.: the sleeve outline as in _draw_arm (upper arm + forearm + round elbow + shoulder cap), for the cast shadow."""
    A = ch.get('arm') or {}; wu, we, ww = A.get('w', [46, 44, 34])
    q1, n1, u1 = _quad(sh, el, wu, we); q2, n2, u2 = _quad(el, hd, we, ww)
    eb = skia.Path(); eb.addCircle(el[0], el[1], we)
    cp = skia.Path(); cp.addCircle(sh[0] + u1[0] * wu * .3, sh[1] + u1[1] * wu * .3, wu * .9)
    hb = skia.Path(); hb.addCircle(hd[0] + u2[0] * 45 * float(A.get('hand_k', 1.0)), hd[1] + u2[1] * 45 * float(A.get('hand_k', 1.0)), ww * 1.15)  # the hand, roughly
    return _union([_path(q1, True), _path(q2, True), eb, cp, hb])


def _contact(c, ch, arm, k=1.0):
    """8. 12.: a soft shadow under a hand that rests on something (table top, lap): drawn before the arm, so the hand lies on it."""
    sh, el, hd = arm[0], arm[1], arm[2]; hk = float((ch.get('arm') or {}).get('hand_k', 1.0))
    ux, uy = hd[0] - el[0], hd[1] - el[1]; L = math.hypot(ux, uy) or 1.0; ux, uy = ux / L, uy / L
    px, py = hd[0] + ux * 55 * hk, hd[1] + uy * 55 * hk + 44
    p = skia.Paint(AntiAlias=True, Color=skia.Color4f(0, 0, 0, .40 * max(0.0, min(1.0, k))).toColor(), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
    c.drawOval(skia.Rect(px - 70 * hk, py - 12, px + 70 * hk, py + 12), p)


def _draw_arm(c, ch, sh, el, hd, hshape, wrist, near=True):
    """Upper arm shoulder -> elbow, forearm elbow -> wrist (sleeves, flat fill, dark side without ink), hand from the
    character's hand library rotated along the forearm. Character-local units, facing right; near = screen-right arm."""
    A = ch.get('arm') or {}; col = ch['_col']; K = col[ch.get('ink', 'K')]; wu, we, ww = A.get('w', [46, 44, 34])
    fill, shade = col[A.get('fill', 'O')], col[A.get('shade', 'D')]
    m = (1 if near else -1) * NS  # mirrored for the arm on the -x shoulder
    def seg(a, b, wa, wb, cap=None):
        q, (nx, ny), (ux, uy) = _quad(a, b, wa, wb)
        pts = [(a[0] - ux * wa * .6, a[1] - uy * wa * .6)] + q if cap else q  # rounded-ish start (shoulder / elbow)
        path = _path(pts, True); c.drawPath(path, _paint(fill))
        c.save(); c.clipPath(path, doAntiAlias=True)
        s_ = -m  # the dark side faces the body
        c.drawPath(_path([(a[0] + s_ * nx * wa, a[1] + s_ * ny * wa), (b[0] + s_ * nx * wb, b[1] + s_ * ny * wb),
                          (b[0] + s_ * nx * wb * .3, b[1] + s_ * ny * wb * .3), (a[0] + s_ * nx * wa * .35, a[1] + s_ * ny * wa * .35)], True), _paint(shade))
        c.restore(); c.drawPath(path, _paint(K, A.get('ink', 3)))  # (7. 12.: ink 2.5 on the arms - softer than the body outline)
        return (nx, ny), (ux, uy)
    if os.environ.get('RM_ARMJOIN_OLD') == '1':
        seg(sh, el, wu, we)
        (nx, ny), (ux, uy) = seg(el, hd, we, ww, cap=True)
    else:  # 7. 12. night (user: "soften the arm joints"): one sleeve outline - upper arm + forearm + a round elbow and a round
        # shoulder cap unioned (as the trouser legs), so the elbow has no notch and the shoulder no square end; the dark side
        # runs on through the bend; a short crease on the inside of a bent elbow
        q1, n1, u1 = _quad(sh, el, wu, we); q2, n2, u2 = _quad(el, hd, we, ww)
        eb = skia.Path(); eb.addCircle(el[0], el[1], we)
        cp = skia.Path(); cp.addCircle(sh[0] + u1[0] * wu * .3, sh[1] + u1[1] * wu * .3, wu * .9)  # (smaller and lower: a full-size cap puffed the sleeve top)
        sl = _union([_path(q1, True), _path(q2, True), eb, cp])
        c.drawPath(sl, _paint(fill))
        c.save(); c.clipPath(sl, doAntiAlias=True)
        s_ = -m
        if os.environ.get('RM_SLEEVE_OLD') == '1': ia, ib, ek, er = .35, .3, .68, .36
        else:  # 9. 12. (reference 01: the sleeve is the coat cloth with a narrow shadow of the same cloth along the body side):
            # the dark side covers the outer ~quarter of the sleeve (was ~2/3) in the arm's own 'shade2' tone (a darker olive),
            # not the blue-grey torso shadow 'D'
            ia, ib, ek, er = .55, .55, .8, .25; shade = col[A['shade2']] if A.get('shade2') in col else shade
        for (a, b, wa, wb, (nx_, ny_)) in ((sh, el, wu, we, n1), (el, hd, we, ww, n2)):
            c.drawPath(_path([(a[0] + s_ * nx_ * wa * 1.05, a[1] + s_ * ny_ * wa * 1.05), (b[0] + s_ * nx_ * wb * 1.05, b[1] + s_ * ny_ * wb * 1.05),
                              (b[0] + s_ * nx_ * wb * ib, b[1] + s_ * ny_ * wb * ib), (a[0] + s_ * nx_ * wa * ia, a[1] + s_ * ny_ * wa * ia)], True), _paint(shade))
        dk = skia.Path(); dk.addCircle(el[0] + s_ * (n1[0] + n2[0]) * .5 * we * ek, el[1] + s_ * (n1[1] + n2[1]) * .5 * we * ek, we * er)
        c.drawPath(dk, _paint(shade))  # the dark side carried round the elbow
        if VOL:  # 8. 12.: the lit edge - a narrow light strip along the side opposite the dark one (one flat tone, no gradient);
            # brighter where the sleeve faces the key light (+x and up), gone where it turns away
            for (a, b, wa, wb, (nx_, ny_)) in ((sh, el, wu, we, n1), (el, hd, we, ww, n2)):
                ln_ = -s_ * (nx_ * .55 + ny_ * -.83)  # how much the lit side's normal faces the light (.55, -.83)
                al_ = max(0.0, min(1.0, .35 + ln_)) * .22
                if al_ > .01:
                    c.drawPath(_path([(a[0] - s_ * nx_ * wa * 1.05, a[1] - s_ * ny_ * wa * 1.05), (b[0] - s_ * nx_ * wb * 1.05, b[1] - s_ * ny_ * wb * 1.05),
                                      (b[0] - s_ * nx_ * wb * .62, b[1] - s_ * ny_ * wb * .62), (a[0] - s_ * nx_ * wa * .62, a[1] - s_ * ny_ * wa * .62)], True),
                               _paint(skia.Color4f(1, 1, 1, 1).toColor(), 0, al_))
        CQ_ = ch.get('_coat') if os.environ.get('RM_COATDET_OLD') != '1' else None
        if CQ_ and CQ_.get('cuffs'):  # 10. 12.: ribbed knitted cuffs at the wrist (zip jacket)
            ux2_, uy2_ = u2; L2_ = math.hypot(hd[0] - el[0], hd[1] - el[1]) or 1.0; cw_ = min(46.0, L2_ * .25)
            a0_ = (hd[0] - ux2_ * cw_, hd[1] - uy2_ * cw_)
            cq_, _n, _u = _quad(a0_, (hd[0] + ux2_ * 4, hd[1] + uy2_ * 4), ww * 1.15, ww * 1.05)
            cp_ = _path(cq_, True); c.drawPath(cp_, _paint(col.get('R', shade)))
            for j_ in range(-3, 4):
                f_ = j_ / 3.5; c.drawLine(a0_[0] + n2[0] * ww * f_, a0_[1] + n2[1] * ww * f_, hd[0] + n2[0] * ww * f_, hd[1] + n2[1] * ww * f_, _paint(K, 1.0, .35))
            c.drawLine(cq_[0][0], cq_[0][1], cq_[3][0], cq_[3][1], _paint(K, 1.6, .9))
        if CQ_ and CQ_.get('stripes') and os.environ.get('RM_STRIPES_OLD') != '1':  # 14. 12.: telnyashka - stripe bands round the sleeve
            d_ = float(CQ_['stripes'].get('d', 34)); sc2_ = skia.Color4f(*[int(CQ_['stripes'].get('col', '#2c4a8a')[i:i + 2], 16) / 255 for i in (1, 3, 5)], 1).toColor()
            for (a, b, wa, wb, (nx_, ny_)) in ((sh, el, wu, we, n1), (el, hd, we, ww, n2)):
                L_ = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0; ux_, uy_ = (b[0] - a[0]) / L_, (b[1] - a[1]) / L_; k_ = 0
                while k_ * d_ < L_:
                    u0_, u1_ = k_ * d_, k_ * d_ + d_ * .42; w_ = max(wa, wb) * 1.3
                    q_ = [(a[0] + ux_ * u0_ + nx_ * w_, a[1] + uy_ * u0_ + ny_ * w_), (a[0] + ux_ * u1_ + nx_ * w_, a[1] + uy_ * u1_ + ny_ * w_),
                          (a[0] + ux_ * u1_ - nx_ * w_, a[1] + uy_ * u1_ - ny_ * w_), (a[0] + ux_ * u0_ - nx_ * w_, a[1] + uy_ * u0_ - ny_ * w_)]
                    c.drawPath(_path(q_, True), _paint(sc2_)); k_ += 1
        if CQ_ and (CQ_.get('quilt') or {}).get('sleeve'):  # 10. 12.: quilted sleeves - stitched rings round the arm
            dq_ = float(CQ_['quilt']['sleeve'])
            for (a, b, wa, wb, (nx_, ny_)) in ((sh, el, wu, we, n1), (el, hd, we, ww, n2)):
                L_ = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0; ux_, uy_ = (b[0] - a[0]) / L_, (b[1] - a[1]) / L_
                k_ = 1
                while k_ * dq_ < L_ - 12:
                    u_ = k_ * dq_ / L_; cx_, cy_ = a[0] + (b[0] - a[0]) * u_, a[1] + (b[1] - a[1]) * u_; w_ = (wa + (wb - wa) * u_) * 1.1
                    rg_ = skia.Path(); rg_.moveTo(cx_ + nx_ * w_, cy_ + ny_ * w_); rg_.quadTo(cx_ + ux_ * 9, cy_ + uy_ * 9, cx_ - nx_ * w_, cy_ - ny_ * w_)
                    c.drawPath(rg_, _paint(K, 1.3, .5)); k_ += 1
        c.restore(); c.drawPath(sl, _paint(K, A.get('ink', 3)))
        bend = math.degrees(math.acos(max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))))
        if bend > 25:  # the crease on the inside of the bend (the side the forearm folds toward)
            cr = u1[0] * u2[1] - u1[1] * u2[0]; sd = 1.0 if (n1[0] * u2[0] + n1[1] * u2[1]) > 0 else -1.0
            ix, iy = el[0] + sd * n1[0] * we * .55, el[1] + sd * n1[1] * we * .55
            L_ = we * .5 * min(1.0, (bend - 25) / 40)
            c.drawPath(_path([(ix - u1[0] * L_, iy - u1[1] * L_), (ix + u2[0] * L_ * .6, iy + u2[1] * L_ * .6)], False), _paint(K, A.get('ink', 3) * .7, .8))
        (nx, ny), (ux, uy) = n2, u2
    c.drawPath(_path([(hd[0] + nx * ww - ux * 15, hd[1] + ny * ww - uy * 15), (hd[0] - nx * ww - ux * 15, hd[1] - ny * ww - uy * 15)], False), _paint(K, 2))
    _draw_hand(c, ch, hd, (ux, uy), hshape, wrist, near)


class _HS(str):
    """11. 12.: a hand shape name carrying a foreshortening (fs = drawn length / real length along the fingers) and a size (sz)."""
    fs = 1.0
    sz = 1.0
    dir = None


def _draw_hand(c, ch, hd, u, hshape, wrist, near, record=True):
    """The hand at wrist hd, along the forearm direction u. Records where it was drawn (for things held in it).
    11. 12.: a hand lying on a thigh that points at the camera is foreshortened along the fingers (hshape.fs)."""
    fs_ = float(getattr(hshape, 'fs', 1.0))
    if getattr(hshape, 'dir', None) is not None: u = hshape.dir; wrist = 0.0  # 11. 12.: a mocap hand points where the clip's hand points (engine/bvh.py)
    A = ch.get('arm') or {}; col = ch['_col']; K = col[ch.get('ink', 'K')]; ux, uy = u; m = (1 if near else -1) * NS
    lib = ch.get('hand_lib') or {}; H = lib.get(HAND_ALIAS.get(hshape, 'relaxed')) or lib.get('relaxed')
    if not H: return
    r = math.atan2(ux, -uy) - math.radians(wrist) * m; ca, sa = math.cos(r), math.sin(r); hk = A.get('hand_k', 1.0) * float(getattr(hshape, 'sz', 1.0))  # 11. 12.: sz = a mocap hand reaching at the camera drawn bigger (engine/bvh.py)
    if record and _REC[0] is not None:  # 7. 12.: palm centre (~45 % of the hand along the forearm) in the caller's coordinates
        pc = (hd[0] + hk * (-(-80) * sa), hd[1] + hk * (-80) * ca)
        M = c.getTotalMatrix(); dev = M.mapXY(*pc); inv = _REC[0]['inv']; par = inv.mapXY(dev.x(), dev.y())
        d2_ = inv.mapXY(*[(q.x(), q.y()) for q in [M.mapXY(pc[0] + ux * 100.0, pc[1] + uy * 100.0)]][0])  # 14. 12.: forearm direction (a held pistol aims along it)
        _REC[0]['hands'].append(dict(near=near, shape=hshape, pos=(par.x(), par.y()), dev=(dev.x(), dev.y()), dir=(d2_.x() - par.x(), d2_.y() - par.y()),
                                     mat=_cp(M), args=(hd, u, hshape, wrist, near), ch=ch))
    def X(pts): return [(hd[0] + hk * (m * x * ca - y * fs_ * sa), hd[1] + hk * (m * x * sa + y * fs_ * ca)) for x, y in pts]
    mx_ = getattr(hshape, 'mix', None); lines_ = [(ln, 1.0) for ln in H.get('lines', ())]
    if mx_ and os.environ.get('RM_WRISTBLEND_OLD') != '1':  # 10. 12. (audit 4a, closeup jumps): the outline switched shape in one
        # frame at k = .5 (a whole hand in a close-up, 2.7 %). Both outlines resampled by length from the wrist and blended
        Ha, Hb = lib.get(HAND_ALIAS.get(mx_[0], 'relaxed')) or H, lib.get(HAND_ALIAS.get(mx_[1], 'relaxed')) or H; k_ = max(0.0, min(1.0, float(mx_[2])))
        if Ha is not Hb:
            H = dict(H, hand=_morph(Ha['hand'], Hb['hand'], k_), sh=_morph(Ha['sh'], Hb['sh'], k_) if Ha.get('sh') and Hb.get('sh') else H.get('sh'))
            lines_ = [(ln, 1 - k_) for ln in Ha.get('lines', ())] + [(ln, k_) for ln in Hb.get('lines', ())]
    hp = _path(X(H['hand']), True); c.drawPath(hp, _paint(col[A.get('skin', 'F')]))
    if H.get('sh'):
        c.save(); c.clipPath(hp, doAntiAlias=True); c.drawPath(_path(X(H['sh']), True), _paint(col[A.get('skin_sh', 'H')])); c.restore()
    c.drawPath(hp, _paint(K, A.get('ink', 3)))
    for ln, al_ in lines_:
        if al_ <= .02: continue
        p_ = _paint(K, 1.4)
        if al_ < 1: p_.setAlphaf(al_)
        c.drawPath(_path(X(ln), False), p_)


def _resample(pts, n=72):
    """10. 12.: a closed outline as n points evenly spaced by length, starting at its first point"""
    P = list(pts) + [pts[0]]; seg = [math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]) for i in range(len(P) - 1)]
    L = sum(seg) or 1.0; out = []; i = 0; acc = 0.0
    for j in range(n):
        d = L * j / n
        while i < len(seg) - 1 and acc + seg[i] < d: acc += seg[i]; i += 1
        u = (d - acc) / (seg[i] or 1.0); out.append((P[i][0] + (P[i + 1][0] - P[i][0]) * u, P[i][1] + (P[i + 1][1] - P[i][1]) * u))
    return out


def _morph(a, b, k):
    ra, rb = _resample(a), _resample(b); return [(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k) for (x0, y0), (x1, y1) in zip(ra, rb)]


def _union(paths):
    out = paths[0]
    for q in paths[1:]:
        r = skia.Op(out, q, skia.PathOp.kUnion_PathOp)
        if r is not None: out = r
    return out


SIT_ELEV = .26  # 7. 12.: the camera looks down a little - seated, what is forward of the hips (toward the camera from the front) lands lower


def _elev(BG, ca):
    """7. 12. (open point "front-seated full body reads as standing"): seated and seen from the front / 3/4, the thighs point
    at the camera. With the legs drawn in the sagittal plane alone the knee sat at hip height and the figure read as standing.
    The camera is a little above: a point d units forward of the hip is drawn d * SIT_ELEV * cos(angle) lower, scaled by how
    far the figure has sat down (0 standing / walking: nothing changes; profile: cos = 0, nothing changes).
    Returns the factor (multiply by the forward coordinate). RM_SITFRONT_OLD=1 = off."""
    if not BG or os.environ.get('RM_SITFRONT_OLD') == '1': return 0.0
    w = float(BG['sit_k']) if BG.get('sit_k') is not None else (1.0 if BG.get('seated') else 0.0)
    return SIT_ELEV * max(0.0, ca) * w


LAP_HEM = 85.0  # 7. 12. night: how much higher the jacket / cardigan hem ends seated, straight from the front


def _lapw(ev, ca):
    """7. 12. night (open point "front-seated lap drawing"): how much of the drawn lap to add - full straight from the front,
    fading out through 3/4 (cos < ~.45, where the thigh already shows its length) and with standing up. RM_LAP_OLD=1 = off."""
    if ev <= 0 or os.environ.get('RM_LAP_OLD') == '1': return 0.0
    return min(1.0, ev / SIT_ELEV) * max(0.0, min(1.0, (ca - .45) / .4))


def _front_lap(c, lp, H_, Kn, hem, w0, w1, w2, fw, K, sh_, ink):
    """Seated, seen from the front, the thigh is foreshortened to a short block and the leg read as a standing column. The
    cues an illustrator draws instead: the top of the thigh (the lap) faces up into the light, the knee cap is a rounded end
    toward the viewer (its lower edge overlaps the shin), and the shin just under it is in the knee's shadow."""
    top = H_[1] - 70
    c.save(); c.clipPath(lp, doAntiAlias=True)
    c.drawRect(skia.Rect(Kn[0] - w0 - 4, top, Kn[0] + w0 + 4, Kn[1]), _paint(skia.Color4f(1, 1, 1, 1).toColor(), 0, .10 * fw))  # lap light
    sd = skia.Path(); sd.addOval(skia.Rect(Kn[0] - w1 * 1.1, Kn[1] - w1 * .1, Kn[0] + w1 * 1.1, Kn[1] + w1 * 1.6))  # shadow under the knee
    c.drawPath(sd, _paint(sh_, 0, .38 * fw))
    c.restore()
    cap = skia.Path(); cap.addOval(skia.Rect(Kn[0] - w1 * .92, Kn[1] - w1 * .75, Kn[0] + w1 * .92, Kn[1] + w1 * .62))  # the knee cap, lit
    c.drawPath(cap, _paint(skia.Color4f(1, 1, 1, 1).toColor(), 0, .08 * fw))
    arc = skia.Path(); arc.addArc(skia.Rect(Kn[0] - w1 * 1.02, Kn[1] - w1 * .7, Kn[0] + w1 * 1.02, Kn[1] + w1 * .62), 15, 150)  # its lower edge
    c.drawPath(arc, _paint(K, ink * .9, fw))


def _sway(BG, ab):
    """9. 12.: seen from the front / back a walk reads by the weight going from foot to foot: the pelvis slides over the
    stance foot (centre of mass +-~2.5 cm, peak at mid-stance) and the swing side of the pelvis drops a little (pelvic
    list ~4 deg). In profile both are across the line of sight (cos(ab) -> 0). -> (lateral shift, hip dy leg 0, leg 1)
    in local units. RM_BACKWALK_OLD=1 = off."""
    import os
    if not BG or BG.get('phase') is None or BG.get('seated') or BG.get('sit_k') or os.environ.get('RM_BACKWALK_OLD') == '1': return 0.0, 0.0, 0.0
    from . import body as B
    ca = math.cos(math.radians(ab)); k = BG.get('ramp', 1.0) * min(1.0, BG.get('amp', 1.0)); w = math.sin(2 * math.pi * BG['phase'])
    sx = .32 * B.HIP_HALF * w * k * NS * ca
    dr = .16 * B.HIP_HALF * w * k * abs(ca)  # leg 0 in stance (w > 0): leg 1's hip drops
    return sx, -.35 * dr, dr


SHOEFRONT = os.environ.get('RM_SHOEFRONT_OLD') != '1'  # 11. 12.: shoe width tapered along the foot (see _draw_legs)
_TAPER = ((-70.0, .72), (0.0, .74), (70.0, .9), (150.0, 1.0), (205.0, .84), (225.0, .66), (236.0, .45))


def _shoe_taper(f):
    """Half-width factor of the shoe at f units along the foot from the ankle (body.SHOE): heel / ankle narrower, ball 1, toe round."""
    if f <= _TAPER[0][0]: return _TAPER[0][1]
    for (f0, w0), (f1, w1) in zip(_TAPER, _TAPER[1:]):
        if f <= f1: return w0 + (w1 - w0) * (f - f0) / (f1 - f0)
    return _TAPER[-1][1]


def _draw_legs(c, ch, BG, ab):
    """7. 12.: trouser legs and shoes from engine/body.py geometry. Sagittal plane -> screen at body angle ab
    (0 = front: the stride shows as lift only, 90 = profile): x = forward * sin(ab) + side * cos(ab). Far leg first and
    a shade darker; trousers = thigh + shin + round knee (one outline), the back of the leg in shadow; the shoe is its
    side outline extruded across the foot's width (right in profile, front and every angle between)."""
    from . import body as B
    G = ch.get('legs') or {}; col = ch['_col']; K = col[ch.get('ink', 'K')]
    a = math.radians(ab); sa, ca = math.sin(a), math.cos(a)
    w0, w1, w2 = G.get('w', [88, 62, 56])
    order = [(1, -1), (0, 1)]  # (leg index, side): far (-1) first, near (+1) on top
    ev = _elev(BG, ca); lps = []; sw_ = _sway(BG, ab)
    for i, side in order:
        hip, kn, an, fa = BG['legs'][i]
        lat = side * NS * B.HIP_HALF * ca
        LT_ = BG.get('lat') if os.environ.get('RM_BVHLEG_OLD') != '1' else None  # 11. 12.: mocap legs (engine/bvh.py) carry each
        # joint's own sideways offset (hip, knee, ankle), so a leg that steps out or crosses is drawn that way; else the fixed hip width
        if LT_: LT_ = {id(hip): NS * LT_[i][0] * ca, id(kn): NS * LT_[i][1] * ca, id(an): NS * LT_[i][2] * ca}; lat = LT_[id(an)]
        def P(q, wt=0.0): return (q[0] * sa + (LT_.get(id(q), lat) if LT_ else lat) + sw_[0] * wt, q[1] + q[0] * ev + sw_[1 + i] * wt)
        far = side < 0
        # shoe
        pts = B.foot_pts(an, fa); ext = B.SHOE_W * ca
        sk_ = float(G.get('shoe_k', 1.0))
        if sk_ != 1.0: pts = [(an[0] + (q[0] - an[0]) * sk_, an[1] + (q[1] - an[1]) * sk_) for q in pts]; ext *= sk_  # 7. 12.: smaller shoes (zena_a)
        shoes = []
        # 11. 12. (open point "a raised shoe seen from the front is an upright block"): the shoe is narrower at the heel and the
        # ankle, widest at the ball and rounded at the toe (plan view). The sweep across the width follows that taper per outline
        # point, so a foot pitched toe-down toward the camera reads as a shoe front (narrow instep at the top, wide ball, round
        # toe at the bottom); a flat foot from the front looks as before (the ball is the widest part either way).
        TP_ = [_shoe_taper(f_) for f_, v_ in B.SHOE] if (SHOEFRONT and len(pts) == len(B.SHOE)) else [1.0] * len(pts)
        for t in (-1, -.5, 0, .5, 1):
            shoes.append(_path([(q[0] * max(sa, .22) + lat + t * ext * TP_[j_], q[1] + an[0] * ev) for j_, q in enumerate(pts)], True))  # the whole shoe moves with the ankle (shearing it per point tore it apart)  # from the front the toe box still shows a little (the camera is above the feet)
        if os.environ.get('RM_SHOESWEEP_OLD') != '1' and ext > 1.0:  # 10. 12.: the shoe's side outline swept across its width
            # (each outline edge joined to its copy on the other side) - five separate copies left their heel and ankle tops as
            # a row of teeth when the foot is seen from the front (seated / standing toward the camera)
            Q = [(q[0] * max(sa, .22) + lat, q[1] + an[0] * ev) for q in pts]
            for k_ in range(len(Q)):
                p0_, p1_ = Q[k_], Q[(k_ + 1) % len(Q)]; e0_, e1_ = ext * TP_[k_], ext * TP_[(k_ + 1) % len(Q)]
                shoes.append(_path([(p0_[0] - e0_, p0_[1]), (p1_[0] - e1_, p1_[1]), (p1_[0] + e1_, p1_[1]), (p0_[0] + e0_, p0_[1])], True))
        sp = _union(shoes)
        c.drawPath(sp, _paint(col[G.get('shoe_sh' if far else 'shoe', 'K')]))
        c.drawPath(sp, _paint(K, G.get('ink', 2.5)))
        wfr_ = (max(0.0, min(1.0, (ca - .5) / .3)) * max(0.0, min(1.0, (-fa - .35) / .35))) if (SHOEFRONT and len(pts) == len(B.SHOE)) else 0.0
        if wfr_ > .02:  # 11. 12.: a toe-down shoe facing the camera shows its front: the toe-cap seam bowed toward the toe and
            # the lacing down the instep (fade in from ~20 deg of pitch, only in front / 3/4 views)
            def S_(k_, t_): q_ = pts[k_]; return (q_[0] * max(sa, .22) + lat + t_ * ext * TP_[k_], q_[1] + an[0] * ev)
            kb_ = 10; kt_ = 9; ka_ = 12  # (150, 0) top of the ball, (210, 18) top of the toe, (10, -40) top of the instep
            a0_, a1_ = S_(kb_, -.9), S_(kb_, .9); m_ = S_(kt_, 0.0); mid_ = ((a0_[0] + a1_[0]) / 2, (a0_[1] + a1_[1]) / 2)
            sm_ = skia.Path(); sm_.moveTo(*a0_); sm_.quadTo(mid_[0] + (m_[0] - mid_[0]) * .8, mid_[1] + (m_[1] - mid_[1]) * .8, *a1_)
            c.save(); c.clipPath(sp, doAntiAlias=True)
            WH_ = skia.Color4f(1, 1, 1, 1).toColor()  # (a dark line vanished on the dark leather: light leather sheen instead)
            tc_ = skia.Path(); tc_.addOval(skia.Rect(m_[0] - ext * .5, m_[1] - ext * .3, m_[0] + ext * .5, m_[1] + ext * .3))
            c.drawPath(tc_, _paint(WH_, 0, .13 * wfr_))  # the polished toe cap catches the light
            c.drawPath(sm_, _paint(WH_, 2.2, .32 * wfr_))
            l0_, l1_ = S_(ka_, 0.0), S_(11, 0.0)
            c.drawLine(l0_[0], l0_[1], l1_[0], l1_[1], _paint(WH_, 1.6, .28 * wfr_))
            for j_ in (.3, .6):
                lx_, ly_ = l0_[0] + (l1_[0] - l0_[0]) * j_, l0_[1] + (l1_[1] - l0_[1]) * j_; hw_ = ext * .28
                c.drawLine(lx_ - hw_, ly_, lx_ + hw_, ly_, _paint(WH_, 1.4, .25 * wfr_))
            c.restore()
        # trousers: thigh + shin quads + knee disc + hip disc, unioned into one outline; hem just above the shoe top
        H_, Kn, A_ = P(hip, 1.0), P(kn, .5), P(an)  # 9. 12.: the hips sway over the stance foot, the knees half, the feet stay
        dx, dy = A_[0] - Kn[0], A_[1] - Kn[1]; L = math.hypot(dx, dy) or 1.0
        hem = (A_[0] - dx / L * 22, A_[1] - dy / L * 22)
        q1, n1, u1 = _quad((H_[0], H_[1] - 70), Kn, w0, w1)
        q2, n2, u2 = _quad(Kn, hem, w1, w2)
        disc = skia.Path(); disc.addCircle(Kn[0], Kn[1], w1)
        top = skia.Path(); top.addCircle(H_[0], H_[1] - 70, w0)
        lp = _union([_path(q1, True), _path(q2, True), disc, top]); lps.append(lp)
        fill = col[G.get('fill_far' if far else 'fill', 'D')]
        c.drawPath(lp, _paint(fill))
        c.save(); c.clipPath(lp, doAntiAlias=True)  # the back of the leg (away from the walking direction) in shadow
        sh_ = col[G.get('shade', 'K')]; bk = -1.0 if sa > .2 else (1.0 if side > 0 else -1.0)
        for (pa, pb, wa, wb) in ((H_, Kn, w0, w1), (Kn, hem, w1, w2)):
            qq, (nx, ny), _u = _quad(pa, pb, wa, wb)
            s_ = 1.0 if nx * bk > 0 else -1.0
            c.drawPath(_path([(pa[0] + s_ * nx * wa, pa[1] + s_ * ny * wa), (pb[0] + s_ * nx * wb, pb[1] + s_ * ny * wb),
                              (pb[0] + s_ * nx * wb * .35, pb[1] + s_ * ny * wb * .35), (pa[0] + s_ * nx * wa * .4, pa[1] + s_ * ny * wa * .4)], True),
                       _paint(sh_, 0, .55))
            if VOL and not far:  # 8. 12.: the lit edge on the other side of the near leg (front of the leg, toward the key light)
                c.drawPath(_path([(pa[0] - s_ * nx * wa, pa[1] - s_ * ny * wa), (pb[0] - s_ * nx * wb, pb[1] - s_ * ny * wb),
                                  (pb[0] - s_ * nx * wb * .66, pb[1] - s_ * ny * wb * .66), (pa[0] - s_ * nx * wa * .7, pa[1] - s_ * ny * wa * .7)], True),
                           _paint(skia.Color4f(1, 1, 1, 1).toColor(), 0, .07))
        c.restore()
        LS_ = G.get('stripe') if os.environ.get('RM_TUNIC_OLD') != '1' else None
        if isinstance(LS_, dict):  # 18. 12. (Astra trouser_stripe): lampas / piping on the outer seam - at the leg's outer edge from the
            # front, down the middle in profile; seen edge-on from the front it narrows. Real width: count x width_cm + centre piping.
            ls_sg = 1.0 if lat >= 0 else -1.0
            ls_n = int(LS_.get('count', 1)); ls_wc = float(LS_.get('width_cm', .25)); ls_gap = float(LS_.get('centre_piping_cm', 0.0) or 0.0)
            ls_w = max(3.0, 6.2 * (ls_n * ls_wc + (ls_n - 1) * ls_gap) * max(.45, abs(sa)))
            ls_c = LS_.get('colour', '#b23537').lstrip('#'); ls_col = skia.Color4f(*[int(ls_c[i:i + 2], 16) / 255 for i in (0, 2, 4)], 1).toColor()
            ls_p = []
            for (pa, pb, wa, wb) in ((H_, Kn, w0, w1), (Kn, hem, w1, w2)):
                for ls_f in (0.0, 1.0):
                    ls_q = (pa[0] + (pb[0] - pa[0]) * ls_f, pa[1] + (pb[1] - pa[1]) * ls_f); ls_ww = wa + (wb - wa) * ls_f
                    ls_p.append((ls_q[0] + ls_sg * ls_ww * abs(ca) * .82, ls_q[1]))
            ls_p = [ls_p[0], ls_p[1], ls_p[3]]; ls_p[0] = (ls_p[0][0], ls_p[0][1] - 40)
            ls_sp = skia.Path(); ls_sp.moveTo(*ls_p[0]); ls_sp.lineTo(*ls_p[1]); ls_sp.lineTo(*ls_p[2])
            c.save(); c.clipPath(lp, doAntiAlias=True)
            ls_pp = _paint(ls_col, ls_w); ls_pp.setStrokeJoin(skia.Paint.kRound_Join); c.drawPath(ls_sp, ls_pp)
            if ls_gap > 0 and ls_n == 2: c.drawPath(ls_sp, _paint(col[G.get('fill_far' if far else 'fill', 'D')], max(1.5, 6.2 * ls_gap * max(.45, abs(sa)) * 1.6)))
            c.restore()
        c.drawPath(lp, _paint(K, G.get('ink', 2.5)))
        c.drawPath(_path([(hem[0] + n2[0] * w2, hem[1] + n2[1] * w2), (hem[0] - n2[0] * w2, hem[1] - n2[1] * w2)], False), _paint(K, 2))
        if G.get('boot') is not None and os.environ.get('RM_TUNIC_OLD') != '1':  # 18. 12. (petrov83, Astra "black tall boots"): the shaft
            # from just under the knee to the ankle over the trouser leg, in the shoe's leather, open at the bottom (it runs into the shoe)
            f_ = float(G['boot']); Tb = (Kn[0] + (A_[0] - Kn[0]) * f_, Kn[1] + (A_[1] - Kn[1]) * f_)
            wt_ = (w1 + (w2 - w1) * f_) * 1.22; wa_ = w2 * 1.12
            qb, nb, ub = _quad(Tb, (A_[0] + dx / L * 6, A_[1] + dy / L * 6), wt_, wa_)
            bp_ = _path(qb, True); bc_ = col[G.get('shoe_sh' if far else 'shoe', 'K')]
            c.drawPath(bp_, _paint(bc_))
            c.save(); c.clipPath(bp_, doAntiAlias=True)
            sx_ = 1.0 if far else -1.0
            c.drawLine(Tb[0] + sx_ * nb[0] * wt_ * .45, Tb[1] + 14, A_[0] + sx_ * nb[0] * wa_ * .45, A_[1] - 30, _paint(skia.Color4f(1, 1, 1, 1).toColor(), 3.0, .22))  # leather sheen
            c.restore()
            c.drawPath(_path([qb[2], qb[3], qb[0], qb[1]], False), _paint(K, G.get('ink', 2.5)))
        fw = 0.0 if BG.get('straddle') else _lapw(ev, ca)  # 12. 12.: astride a bearer's shoulders the thighs go sideways - no knee cap toward the camera (it read as a see-through bubble)
        if fw > 0:  # 7. 12. night: seated toward the camera the knee points at the viewer - see _lapw
            _front_lap(c, lp, H_, Kn, hem, w0, w1, w2, fw, K, sh_, G.get('ink', 2.5))
    CO_ = ch.get('_coat') if os.environ.get('RM_COATDET_OLD') != '1' else None
    if CO_ and CO_.get('hem') and not G.get('skirt') and not (BG.get('seated') or (BG.get('sit_k') or 0) > .5):
        # 10. 12.: a short coat shows the top of the trousers - the seat between the thighs (two separate tubes left a gap
        # under the hem): the hull of the hip tops and of the thighs a third of the way down, inked only outside the legs
        pts_ = []
        for i, side in order:
            hip, kn, an, fa = BG['legs'][i]; lat = side * NS * B.HIP_HALF * ca
            def P2(q, wt=0.0): return (q[0] * sa + lat + sw_[0] * wt, q[1] + q[0] * ev + sw_[1 + i] * wt)
            H_, Kn = P2(hip, 1.0), P2(kn, .5); t_ = .3
            for (cx_, cy_, r_) in ((H_[0], H_[1] - 70, w0), (H_[0] + (Kn[0] - H_[0]) * t_, H_[1] - 70 + (Kn[1] - H_[1] + 70) * t_, w0 + (w1 - w0) * t_)):
                for k_ in range(12): a_ = k_ * math.pi / 6; pts_.append((cx_ + r_ * math.cos(a_), cy_ + r_ * math.sin(a_)))
        sp_ = _path(_hull(pts_), True)
        c.drawPath(sp_, _paint(col[G.get('fill', 'D')]))
        c.save(); c.clipPath(_union(lps), skia.ClipOp.kDifference, True); c.drawPath(sp_, _paint(K, G.get('ink', 2.5))); c.restore()
    if G.get('skirt') and not _coat(G) and not _skirt_top(ch):
        sk = _draw_skirt(c, ch, BG, sa, ca, G['skirt'])
        fw = _lapw(ev, ca)
        if fw > 0 and sk is not None:  # 7. 12. night: seated toward the camera the hem stands off the knees - its shadow on the shins
            b = sk.computeTightBounds(); sh_ = col[G.get('shade', 'K')]
            for lp in lps:
                c.save(); c.clipPath(lp, doAntiAlias=True); c.clipPath(sk, skia.ClipOp.kDifference, True)
                c.drawRect(skia.Rect(b.left(), b.bottom() - 40, b.right(), b.bottom() + w1 * 1.3), _paint(sh_, 0, .42 * fw))
                c.restore()


def _hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3: return pts
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for q in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], q) <= 0: lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], q) <= 0: up.pop()
        up.append(q)
    return lo[:-1] + up[:-1]


def _coat_lower(c, ch, BG, ab, drawn, m_legs, ps, back=False, panels=True):
    tm, tp = drawn['torso']; inv = skia.Matrix()
    if not m_legs.invert(inv): return
    if not panels and (ch.get('_coat') or {}).get('hem'):  # 8. 12.: a skirt under a cut trunk starts at the cut, not at the drawing's own hem
        rc_ = skia.Path(); rc_.addRect(skia.Rect(-4000, -4000, 4000, float(ch['_coat']['hem'])))
        q_ = skia.Op(tp, rc_, skia.PathOp.kIntersect_PathOp); tp = q_ if q_ is not None and not q_.isEmpty() else tp
    P_ = [inv.mapXY(*(lambda d: (d.x(), d.y()))(tm.mapXY(q.x(), q.y()))) for q in tp.getPoints(tp.countPoints())]
    P_ = [(q.x(), q.y()) for q in P_]
    if len(P_) < 3: return
    ymax = max(q[1] for q in P_); ymin = min(q[1] for q in P_); low = [q for q in P_ if q[1] > ymax - .12 * (ymax - ymin)]
    a_, b_ = min(low, key=lambda q: q[0]), max(low, key=lambda q: q[0])
    if BG.get('seated') or BG.get('sit_k'):  # seated the trunk is cut at the lap (see draw): the coat starts at that cut
        ca0_ = math.cos(math.radians(ab)); lw_ = _lapw(_elev(BG, ca0_), ca0_)
        ycl = BG['hip_y'] + 95 - LAP_HEM * lw_ + (1 - BG.get('sit_k', 1.0)) * 600
        if ycl < min(a_[1], b_[1]):
            xs_ = []
            for i_ in range(len(P_)):
                (x0_, y0_), (x1_, y1_) = P_[i_], P_[(i_ + 1) % len(P_)]
                if (y0_ - ycl) * (y1_ - ycl) <= 0 and y0_ != y1_: xs_.append(x0_ + (x1_ - x0_) * (ycl - y0_) / (y1_ - y0_))
            if len(xs_) >= 2: a_, b_ = (min(xs_), ycl), (max(xs_), ycl)
    top = [a_, b_, (a_[0], a_[1] - 40), (b_[0], b_[1] - 40)]
    yc = min(a_[1], b_[1]) - 14
    sa, ca = math.sin(math.radians(ab)), math.cos(math.radians(ab))
    S = ch['legs']['skirt']; col = ch['_col']; K = col[ch.get('ink', 'K')]
    c.save(); c.setMatrix(m_legs)  # hidden only where the trunk is (seated, the coat over the thighs stands out in front of it)
    c.clipRect(skia.Rect(min(a_[0], b_[0]) - 1, -6000, max(a_[0], b_[0]) + 1, yc), skia.ClipOp.kDifference, os.environ.get('RM_COATDET_OLD') == '1')  # 10. 12.: hard edge (an AA edge let the coat cloth show as a light line between the two shadow panels)
    sk = _draw_skirt(c, ch, BG, sa, ca, S, top=top)
    if sk is not None:
        bb = sk.computeTightBounds(); yh = bb.bottom(); xc = (a_[0] + b_[0]) / 2; k_ = (bb.right() - bb.left()) / max(1.0, b_[0] - a_[0])
        c.save(); c.clipPath(sk, doAntiAlias=True)
        for pid in ('torso_sh', 'torso_sh2'):  # the trunk's shadow panels run on down the coat, spreading with it
            if pid not in drawn or not panels: continue
            gm_, pp_ = drawn[pid]
            Q = [inv.mapXY(*(lambda d: (d.x(), d.y()))(gm_.mapXY(q.x(), q.y()))) for q in pp_.getPoints(pp_.countPoints())]
            Q = [(q.x(), q.y()) for q in Q]
            if len(Q) < 3: continue
            qy = max(q[1] for q in Q); lo_ = [q[0] for q in Q if q[1] > qy - 40]
            if not lo_ or max(lo_) - min(lo_) < 2: continue
            l0, l1 = min(lo_), max(lo_); fl = next((q for q in ch['parts'] if q['id'] == pid), {}).get('fill', 'D')
            c.drawPath(_path([(l0, qy - 40), (l1, qy - 40), (xc + (l1 - xc) * k_, yh + 10), (xc + (l0 - xc) * k_, yh + 10)], True), _paint(col[fl]))
        if back and panels:  # from behind: the far-side shadow and the centre seam carry on down to the new hem, the vent sits at the hem
            tor_ = next((q for q in ch['parts'] if q['id'] == 'torso_sh'), None); shc_ = col[tor_['fill']] if tor_ and tor_.get('fill') else col.get('D')
            w2_ = bb.right() - bb.left(); p_ = _paint(shc_, 0, .55); p_.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
            c.drawPath(_path([(b_[0] - .2 * (b_[0] - a_[0]), yc - 50), (b_[0] + 40, yc - 50), (bb.right() + 40, yh + 50), (bb.right() - .2 * w2_, yh + 50)], True), p_)
            sx = xc - .2 * (b_[0] - a_[0]) * math.sin(math.radians(ab))
            c.drawPath(_path([(sx, yc), (sx - 2, yh - 130), (sx, yh + 4)], False), _paint(K, 1.6, .75))
            c.drawPath(_path([(sx, yh - 130), (sx + 16, yh - 110), (sx + 18, yh + 4)], False), _paint(K, 1.4, .6))
        c.restore()
        c.drawPath(sk, _paint(K, S.get('ink', 2.5)))  # the coat's outline (sides and hem; the top is clipped away)
    c.restore()
    return sk


# ---------- coat details (10. 12., user: "better coats", reference 01 + presets in data/coats.json) ----------
def _span_at(R, y):
    """(x left, x right) of region R at height y, or None."""
    b = skia.Path(); b.addRect(skia.Rect(-9000, y - .75, 9000, y + .75))
    q = skia.Op(R, b, skia.PathOp.kIntersect_PathOp)
    if q is None or q.isEmpty(): return None
    bb = q.computeTightBounds(); return (bb.left(), bb.right())


def _bottom_at(R, x):
    b = skia.Path(); b.addRect(skia.Rect(x - .75, -9000, x + .75, 9000))
    q = skia.Op(R, b, skia.PathOp.kIntersect_PathOp)
    if q is None or q.isEmpty(): return None
    return q.computeTightBounds().bottom()


def _coat_details(c, ch, BG, ab, drawn, m_legs, lower, back, CO, cuts):
    """10. 12.: what makes the trunk + lower coat read as a coat: the front edge from the lapel tip to the hem (or a zip),
    buttons on it, pockets (welt / flap / patch), a belt with buckle, quilted channels, a ribbed waistband, leather sheen and
    the hem line of a cut-short trunk. Placement: the coat is a cylinder - a point at phi deg round the body from the front
    edge sits at x = middle + half width * sin(phi + th) of the coat's span at that height, where th comes from the lapel tip
    (so the front follows the char's own drawing at every angle); it shows while cos(phi + th) > 0. In leg coordinates,
    clipped to the drawn coat (trunk minus its seated / hem cuts, plus the lower coat)."""
    inv = skia.Matrix()
    if not m_legs.invert(inv): return
    def leg(gm, path): q = skia.Path(path); q.transform(skia.Matrix.Concat(inv, gm)); return q
    tm, tp = drawn['torso']; T = leg(tm, tp)
    for (cm_, rc_) in cuts:  # the trunk's own clips (seated lap cut, short-coat hem)
        rp_ = skia.Path(); rp_.addRect(rc_); q_ = skia.Op(T, leg(cm_, rp_), skia.PathOp.kIntersect_PathOp); T = q_ if q_ is not None else T
    R = T
    if lower is not None:
        q_ = skia.Op(T, lower, skia.PathOp.kUnion_PathOp); R = q_ if q_ is not None else R
    if R.isEmpty(): return
    col = ch['_col']; K = col[ch.get('ink', 'K')]; O = col.get('O', K); E = col.get('E', O); N = col.get('N', K)
    RB = R.computeTightBounds(); TB = T.computeTightBounds()
    def Y(yl):  # trunk-local y -> leg y (through the trunk matrix: pelvis bob, lean)
        p_ = skia.Matrix.Concat(inv, tm).mapXY(0.0, yl); return p_.y()
    seat_ = bool(BG and (BG.get('seated') or (BG.get('sit_k') or 0) > .02))
    sa = math.sin(math.radians(ab)); ca = math.cos(math.radians(ab))
    # the front edge: lapel tip -> hem
    if 'lapel' in drawn and not back:
        lb_ = leg(*drawn['lapel']); P_ = [(q.x(), q.y()) for q in lb_.getPoints(lb_.countPoints())]
        xt, yt = max(P_, key=lambda q: q[1])
    elif 'neck' in drawn and not back:  # 10. 12.: stand / knitted collar - the front starts under it, at the neck's front point
        nb_ = leg(*drawn['neck']); P_ = [(q.x(), q.y()) for q in nb_.getPoints(nb_.countPoints())]
        xt, yt = max(P_, key=lambda q: q[1])
    else:
        yt = TB.top() + .16 * (TB.bottom() - TB.top()); xt = None
    s0 = _span_at(R, yt + 2) or (TB.left(), TB.right())
    xc0, hw0 = (s0[0] + s0[1]) / 2, max(1.0, (s0[1] - s0[0]) / 2)
    if back: o = -.4 * sa
    else: o = 0.0 if xt is None else max(-.95, min(.95, (xt - xc0) / hw0))
    th = math.asin(o)
    ybot = TB.bottom() if seat_ else (_bottom_at(R, xc0 + o * hw0) or RB.bottom())
    RS_ = T if seat_ else R  # 10. 12.: seated, the front stays on the trunk (the lower coat over the thighs pulled buttons onto the lap)
    def X(y, phi_deg):
        s_ = _span_at(RS_, y)
        if s_ is None: return None
        return (s_[0] + s_[1]) / 2 + (s_[1] - s_[0]) / 2 * math.sin(math.radians(phi_deg) + th)
    def vis(phi_deg): return math.cos(math.radians(phi_deg) + th)
    def ty(t): return yt + t * (ybot - yt)
    c.save(); c.setMatrix(m_legs); c.clipPath(R, doAntiAlias=True)
    sc_ = math.sqrt(abs(m_legs.getScaleX() * m_legs.getScaleY() - m_legs.getSkewX() * m_legs.getSkewY())) or 1.0
    ink = 2.5
    if CO.get('quilt') and CO['quilt'].get('body'):  # quilted channels: vertical stitch lines round the body
        dq = float(CO['quilt']['body']); ytq = TB.top() + .1 * (TB.bottom() - TB.top())
        for k_ in range(-int(95 // dq) - 1, int(95 // dq) + 2):
            ph_ = k_ * dq + dq / 2; v_ = vis(ph_)
            if v_ < .05: continue
            pts_ = []
            for i_ in range(13):
                yy_ = ytq + (RB.bottom() + 4 - ytq) * i_ / 12; x_ = X(min(yy_, RB.bottom() - 1), ph_)
                if x_ is not None: pts_.append((x_, yy_))
            if len(pts_) < 2: continue
            a_ = _sm((v_ - .05) / .3)
            c.drawPath(_path([(q[0] + 4, q[1]) for q in pts_], False), _paint(skia.Color4f(1, 1, 1, 1).toColor(), 3.0, .07 * a_))
            c.drawPath(_path(pts_, False), _paint(K, 1.3, .5 * a_))
    if CO.get('stripes') and os.environ.get('RM_STRIPES_OLD') != '1':  # 14. 12. (B-59, his "Jj" 00:17): telnyashka - horizontal stripes over the trunk
        d_ = float(CO['stripes'].get('d', 34)); sc2_ = skia.Color4f(*[int(CO['stripes'].get('col', '#2c4a8a')[i:i + 2], 16) / 255 for i in (1, 3, 5)], 1).toColor()
        y_ = TB.top() + d_ * .3; c.save()
        if os.environ.get('RM_STRIPENECK_OLD') != '1':  # 14. 12. (his 15:29 "proužky i přes krk"): no stripes over the neck, its V opening or the lapels
            for k_ in ('neck', 'lapel', 'collar', 'scarf', 'tie'):
                if k_ in drawn and not back: c.clipPath(leg(*drawn[k_]), skia.ClipOp.kDifference, True)
        while y_ < RB.bottom() + d_:
            c.drawRect(skia.Rect(-4000, y_, 4000, y_ + d_ * .42), _paint(sc2_)); y_ += d_
        c.restore()
    if CO.get('sheen'):  # leather: two soft highlights down the cloth on the lit side
        for ph_, w_ in ((-28.0, 22.0), (-8.0, 10.0)):
            v_ = vis(ph_)
            if v_ < .1: continue
            pts_ = [(X(min(y_, RB.bottom() - 1), ph_), y_) for y_ in [RB.top() + (RB.bottom() - RB.top()) * i_ / 10 for i_ in range(11)]]
            pts_ = [q for q in pts_ if q[0] is not None]
            if len(pts_) < 2: continue
            p_ = _paint(skia.Color4f(1, 1, 1, 1).toColor(), w_, CO['sheen'] * _sm(v_ / .4)); p_.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 7))
            c.drawPath(_path(pts_, False), p_)
    if CO.get('waistband') and CO.get('hem'):  # ribbed band at the hem of a short jacket
        yh_ = Y(float(CO['hem'])); y0_ = Y(float(CO['hem']) - float(CO['waistband']))
        s_ = _span_at(R, yh_ - 2)
        if s_:
            c.drawRect(skia.Rect(s_[0] - 10, y0_, s_[1] + 10, yh_ + 4), _paint(col.get('R', E), 0, .95))
            n_ = int((s_[1] - s_[0]) / 11)
            for i_ in range(n_ + 1):
                xr_ = s_[0] + (s_[1] - s_[0]) * i_ / max(1, n_)
                c.drawLine(xr_, y0_ + 4, xr_, yh_ - 2, _paint(K, 1.0, .28))
            c.drawLine(s_[0] - 10, y0_, s_[1] + 10, y0_, _paint(K, 1.6, .8))
    if not back:
        fa_ = _sm((vis(0.0) - .15) / .3)
        if CO.get('zip'):  # zip: a double line with teeth, pull at the top
            pts_ = [(X(y_, 3.0), y_) for y_ in [yt + (ybot - yt) * i_ / 16 for i_ in range(17)]]
            pts_ = [q for q in pts_ if q[0] is not None]
            if len(pts_) > 1 and fa_ > .01:
                c.drawPath(_path(pts_, False), _paint(col.get('M', K), 5.0, .7 * fa_))
                for (x_, y_) in pts_[1:-1]:
                    for d_ in (-.25, .25): c.drawLine(x_ - 4, y_ + d_ * 34, x_ + 4, y_ + d_ * 34, _paint(K, 1.0, .5 * fa_))
                c.drawPath(_path(pts_, False), _paint(K, 1.2, .7 * fa_))
                zx_, zy_ = pts_[0]; zp_ = _path([(zx_ - 6, zy_ + 4), (zx_ + 6, zy_ + 4), (zx_ + 5, zy_ + 30), (zx_ - 5, zy_ + 30)], True)
                c.drawPath(zp_, _paint(col.get('M', K), 0, fa_)); c.drawPath(zp_, _paint(K, 1.2, fa_))
        elif CO.get('buttons') or CO.get('edge') is not None or os.environ.get('RM_OUTFIT_OLD') == '1':  # the front edge of a single-breasted coat (8. 12.: not for accessory presets)
            ed_ = float(CO.get('edge', 1.0))  # 8. 12.: 'edge' < 1 = the opening ends there (a dress's button placket to the waist)
            ye_ = ybot - 50 if ed_ >= 1.0 else yt + ed_ * (ybot - yt)
            ph_e_ = 22.0 if (_tunic(CO) and int(CO.get('button_columns') or 1) == 2) else 5.0  # 18. 12.: a double-breasted front overlaps to the side
            pts_ = [(X(y_, ph_e_), y_) for y_ in [yt + (ye_ - yt) * i_ / 16 for i_ in range(17)]]
            pts_ = [q for q in pts_ if q[0] is not None]
            if pts_ and not seat_ and ed_ >= 1.0: pts_.append((pts_[-1][0] + (pts_[-1][0] - pts_[-2][0]) * 50 / max(1.0, pts_[-1][1] - pts_[-2][1]) if len(pts_) > 1 else pts_[-1][0], ybot + 6))  # straight on through the hem (the span narrows round the hem curve)
            if len(pts_) > 1 and fa_ > .01: c.drawPath(_path(pts_, False), _paint(K, 1.7, .8 * fa_))
        if CO.get('pockets'):
            t0_, t1_ = CO.get('pocket_t', [.26, .47]); pp_ = float(CO.get('pocket_phi', 40))
            for sd_ in (-1.0, 1.0):
                ph_ = sd_ * pp_; v_ = vis(ph_); a_ = _sm((v_ - .12) / .3)
                if a_ < .02 or (seat_ and ty(t0_) > TB.bottom() - 10): continue
                y0_, y1_ = ty(t0_), min(ty(t1_), RB.bottom() - 10)
                kind_ = CO['pockets']
                if kind_ == 'welt':  # a slanted slit, the top further out (reference 01)
                    sl_ = float(CO.get('pocket_slant', 1.0)); xa_, xb_ = X(y0_, ph_ * (1 + .14 * sl_)), X(y1_, ph_ * (1 - .04 * sl_ - .1 * (sl_ < 0)))
                    if xa_ is None or xb_ is None: continue
                    wq_ = 9.0 * max(.4, v_)  # the welt: a narrow strip of the cloth's shadow, lined on the opening side
                    wp_ = _path([(xa_, y0_), (xa_ + wq_, y0_ + 3), (xb_ + wq_, y1_ + 3), (xb_, y1_)], True)
                    c.drawPath(wp_, _paint(E, 0, a_)); c.drawLine(xa_, y0_, xb_, y1_, _paint(K, 2.0, .9 * a_))
                    c.drawLine(xa_ + wq_ + 2, y0_ + 4, xb_ + wq_ + 2, y1_ + 4, _paint(skia.Color4f(1, 1, 1, 1).toColor(), 2.5, .12 * a_))
                else:
                    hw_ = 14.0 if kind_ == 'patch' else 16.0
                    yb_ = y1_ if kind_ == 'patch' else y0_ + 46
                    pts_ = [(X(y0_, ph_ - hw_), y0_), (X(y0_, ph_ + hw_), y0_), (X(yb_, ph_ + hw_ * .96), yb_), (X(yb_, ph_ - hw_ * .96), yb_)]
                    if any(q[0] is None for q in pts_): continue
                    pa_ = _path(pts_, True)
                    if kind_ == 'patch':
                        c.drawPath(pa_, _paint(O, 0, a_)); c.drawPath(pa_, _paint(K, 1.7, a_))
                        st_ = _paint(K, 1.0, .45 * a_); st_.setPathEffect(skia.DashPathEffect.Make([7, 6], 0))
                        ins_ = [((pts_[0][0] * .9 + pts_[2][0] * .1), y0_ + 8), ((pts_[1][0] * .9 + pts_[3][0] * .1), y0_ + 8), ((pts_[2][0] * .9 + pts_[0][0] * .1), yb_ - 7), ((pts_[3][0] * .9 + pts_[1][0] * .1), yb_ - 7)]
                        c.drawPath(_path(ins_, True), st_)
                        c.drawLine(pts_[0][0], y0_ + 16, pts_[1][0], y0_ + 16, _paint(K, 1.2, .55 * a_))
                    else:  # flap: the shadow under it, the flap, its outline
                        c.drawPath(_path([(q[0], q[1] + 7) for q in pts_], True), _paint(E, 0, .9 * a_))
                        c.drawPath(pa_, _paint(O, 0, a_)); c.drawPath(pa_, _paint(K, 1.7, a_))
        if CO.get('buttons'):
            r_ = float(CO.get('button_r', 10))
            cols_ = (-9.0, 13.0) if (_tunic(CO) and int(CO.get('button_columns') or 1) == 2) else (0.0,)  # 18. 12.: two rows of a double-breasted tunic
            for t_, ph_b_ in [(t_, p_) for t_ in CO['buttons'] for p_ in cols_]:
                y_ = ty(t_)
                if seat_ and y_ > TB.bottom() - r_: continue
                x_ = X(y_, ph_b_)
                if x_ is None or fa_ < .02 or vis(ph_b_) < .05: continue
                rx_ = r_ * max(.5, vis(ph_b_))
                ov_ = skia.Rect(x_ - rx_, y_ - r_, x_ + rx_, y_ + r_)
                c.drawOval(ov_, _paint(N, 0, fa_)); c.drawOval(ov_, _paint(K, 1.3, fa_))
                c.drawCircle(x_ + rx_ * .3, y_ - r_ * .35, r_ * .22, _paint(skia.Color4f(1, 1, 1, 1).toColor(), 0, .35 * fa_))
    if _tunic(CO) and int(CO.get('medals') or 0) > 0 and not back and not seat_:  # 18. 12. (Astra parade_A): blank medals on the left chest
        # (wearer's left = +phi), ribbon bars above a round medal each; no real decoration (notes.txt: no inference about recipients)
        c.save(); c.clipPath(R, doAntiAlias=True)
        RIB_ = [skia.Color4f(.70, .21, .22, 1).toColor(), skia.Color4f(.38, .42, .52, 1).toColor(), skia.Color4f(.75, .62, .30, 1).toColor()]
        for j_ in range(int(CO['medals'])):
            ph_ = 22.0 + 13.0 * j_; v_ = vis(ph_); a_ = _sm((v_ - .15) / .3)
            if a_ < .02: continue
            y0_ = yt - 8.0; x_ = X(y0_ + 20.0, ph_)
            if x_ is None: continue
            hw_ = 9.0 * max(.4, v_)
            rb_ = skia.Rect(x_ - hw_, y0_, x_ + hw_, y0_ + 22.0)
            c.drawRect(rb_, _paint(RIB_[j_ % 3], 0, a_)); c.drawRect(rb_, _paint(K, 1.4, a_))
            ov_ = skia.Rect(x_ - hw_ * 1.05, y0_ + 22.0, x_ + hw_ * 1.05, y0_ + 22.0 + 2.1 * hw_ / max(.4, v_) * max(.4, v_) + 4.0)
            c.drawOval(ov_, _paint(N, 0, a_)); c.drawOval(ov_, _paint(K, 1.4, a_))
        c.restore()
    if CO.get('belt'):  # belt round the waist, buckle on the front edge
        yb0_ = Y(float(CO['belt']['y'])); yb1_ = Y(float(CO['belt']['y']) + float(CO['belt'].get('h', 40)))
        s_ = _span_at(R, (yb0_ + yb1_) / 2)
        if s_:
            bw_ = 9.0 * abs(ca) + 3.0; xm_ = (s_[0] + s_[1]) / 2 + (s_[1] - s_[0]) / 2 * math.sin(th)
            bp_ = skia.Path(); bp_.moveTo(s_[0] - 12, yb0_); bp_.quadTo(xm_, yb0_ + 2 * bw_, s_[1] + 12, yb0_)
            bp_.lineTo(s_[1] + 12, yb1_); bp_.quadTo(xm_, yb1_ + 2 * bw_, s_[0] - 12, yb1_); bp_.close()
            c.drawPath(bp_, _paint(col.get('L', E))); c.drawPath(bp_, _paint(K, 1.7))
            if not back and vis(0.0) > .15:
                fb_ = _sm((vis(0.0) - .15) / .3); bx_ = (s_[1] - s_[0]) / 2 * math.sin(th) + (s_[0] + s_[1]) / 2; byc_ = (yb0_ + yb1_) / 2 + bw_
                bwx_ = 24 * max(.5, vis(0.0)); bhy_ = (yb1_ - yb0_) * .72
                bk_ = skia.Rect(bx_ - bwx_, byc_ - bhy_, bx_ + bwx_, byc_ + bhy_)
                c.drawRoundRect(bk_, 5, 5, _paint(col.get('M', K), 0, fb_)); c.drawRoundRect(bk_, 5, 5, _paint(K, 1.5, fb_))
                ib_ = skia.Rect(bx_ - bwx_ * .55, byc_ - bhy_ * .55, bx_ + bwx_ * .55, byc_ + bhy_ * .55)
                c.drawRoundRect(ib_, 3, 3, _paint(col.get('L', E), 0, fb_)); c.drawLine(bx_ - bwx_ * .1, byc_ - bhy_ * .55, bx_ - bwx_ * .1, byc_ + bhy_ * .55, _paint(col.get('M', K), 3, fb_))
    c.restore()
    if CO.get('hem') and not seat_ and lower is None and CO.get('skirt') != 'cloth':  # the hem line of the cut trunk (8. 12.: a dress has none - one cloth)
        yh_ = Y(float(CO['hem'])); s_ = _span_at(T, yh_ - 2)
        if s_:
            c.save(); c.setMatrix(m_legs); c.drawLine(s_[0], yh_, s_[1], yh_, _paint(K, ink)); c.restore()
    if CO.get('apron') and os.environ.get('RM_OUTFIT_OLD') != '1':
        _apron(c, ch, CO['apron'], m_legs, T, Y, th, ab, back, seat_, K)


def _apron(c, ch, A, m_legs, T, Y, th, ab, back, seat, K):
    """8. 12. 2026 (women's clothes, designed by Claude on the user's request - no reference): an apron with a bib. Placed on
    the trunk like the coat details (a cylinder; th = where the front is at this angle): the bib from 'top' to 'waist'
    (trunk-local y) between +-phi deg, the skirt part from the waist 'len' units down between +-phi_w, hanging straight
    (seated: only the bib and the waist band). Ties at the waist; from behind only the band and the bow. Colours Ap / Ap2."""
    col = ch['_col']; F = col.get('Ap', col.get('W', K)); F2 = col.get('Ap2', F)
    yw = Y(float(A.get('waist', 600))); ytp = Y(float(A.get('top', 300)))
    sw = _span_at(T, yw - 2) or _span_at(T, yw - 30)
    if sw is None: return
    def Xc(y, phi):
        s_ = _span_at(T, y) or sw
        u_ = max(-math.pi / 2, min(math.pi / 2, math.radians(phi) + th))
        return (s_[0] + s_[1]) / 2 + (s_[1] - s_[0]) / 2 * math.sin(u_)
    def vis(phi): return math.cos(math.radians(phi) + th)
    c.save(); c.setMatrix(m_legs)
    bh_ = 22.0
    if back:  # waist band round the back and the bow
        c.save(); c.clipPath(T, doAntiAlias=True)
        c.drawRect(skia.Rect(sw[0] - 4, yw - bh_ / 2, sw[1] + 4, yw + bh_ / 2), _paint(F)); c.restore()
        c.drawLine(sw[0], yw - bh_ / 2, sw[1], yw - bh_ / 2, _paint(K, 1.6)); c.drawLine(sw[0], yw + bh_ / 2, sw[1], yw + bh_ / 2, _paint(K, 1.6))
        bx = (sw[0] + sw[1]) / 2 - (sw[1] - sw[0]) / 2 * .35 * math.sin(math.radians(ab))
        for d_ in (-1, 1):
            lp_ = _path([(bx, yw), (bx + d_ * 34, yw - 20), (bx + d_ * 38, yw + 18)], True); c.drawPath(lp_, _paint(F)); c.drawPath(lp_, _paint(K, 1.6))
            tl_ = _path([(bx, yw), (bx + d_ * 14, yw + 70), (bx + d_ * 26, yw + 66)], True); c.drawPath(tl_, _paint(F2)); c.drawPath(tl_, _paint(K, 1.4))
        c.drawCircle(bx, yw, 9, _paint(F2)); c.drawCircle(bx, yw, 9, _paint(K, 1.4))
        c.restore(); return
    ph_, pw_ = float(A.get('phi', 30)), float(A.get('phi_w', 50))
    a_ = _sm((max(vis(-pw_), vis(pw_)) - .02) / .2)
    if a_ < .02: c.restore(); return
    N_ = 8
    bib = [(Xc(ytp + (yw - ytp) * i / N_, -ph_ - (pw_ - ph_) * (i / N_) ** 2), ytp + (yw - ytp) * i / N_) for i in range(N_ + 1)]
    bib += [(Xc(ytp + (yw - ytp) * i / N_, ph_ + (pw_ - ph_) * (i / N_) ** 2), ytp + (yw - ytp) * i / N_) for i in range(N_, -1, -1)]
    bp = _path(bib, True)
    c.save(); c.clipPath(T, doAntiAlias=True); c.drawPath(bp, _paint(F, 0, a_)); c.restore()
    c.drawPath(bp, _paint(K, 2.0, a_))
    xa, xb = Xc(yw, -pw_), Xc(yw, pw_)
    for d_, xq in ((-1, bib[0][0]), (1, bib[-1][0])):  # neck straps from the bib's top corners toward the shoulders
        c.drawLine(xq, ytp, xq + d_ * 6, ytp - 70, _paint(F2, 7.0, .9 * a_))
    if not seat:
        L_ = float(A.get('len', 360)); fl_ = .05 * L_; yb = yw + L_
        sk = _path([(xa, yw), (xb, yw), (xb + fl_ * abs(math.cos(math.radians(ab))), yb), (xa - fl_ * abs(math.cos(math.radians(ab))), yb)], True)
        c.drawPath(sk, _paint(F, 0, a_))
        c.save(); c.clipPath(sk, doAntiAlias=True)  # a soft fold down the middle, darker toward the far side
        xm_ = (xa + xb) / 2
        c.drawPath(_path([(xm_ + .15 * (xb - xa), yw), (xb + 20, yw), (xb + 40, yb), (xm_ + .25 * (xb - xa), yb)], True), _paint(F2, 0, .45 * a_))
        if A.get('pocket', True) and abs(xb - xa) > 60:
            pw2_ = .22 * (xb - xa); py_ = yw + .18 * L_
            pk_ = _path([(xm_ - pw2_, py_), (xm_ + pw2_, py_), (xm_ + pw2_ * 1.02, py_ + .2 * L_), (xm_ - pw2_ * 1.02, py_ + .2 * L_)], True)
            c.drawPath(pk_, _paint(F, 0, a_)); c.drawPath(pk_, _paint(K, 1.4, a_))
        c.restore()
        c.drawPath(sk, _paint(K, 2.0, a_))
    c.save(); c.clipPath(T, doAntiAlias=True)  # the waist band, the ties round the trunk
    c.drawRect(skia.Rect(sw[0] - 4, yw - bh_ / 2, sw[1] + 4, yw + bh_ / 2), _paint(F2, 0, .95)); c.restore()
    c.drawLine(sw[0], yw - bh_ / 2, sw[1], yw - bh_ / 2, _paint(K, 1.4, .8)); c.drawLine(sw[0], yw + bh_ / 2, sw[1], yw + bh_ / 2, _paint(K, 1.4, .8))
    c.restore()


def _headscarf(c, ch, drawn, ah, CO, K):
    """8. 12. 2026 (women's clothes, designed by Claude on the user's request - no reference): a headscarf tied under the
    chin, built from the char's own head and hair at any angle (no new key drawings): head + hair grown by ~9 units, down to
    the jaw, minus the face opening (a rounded window from the hairline down, centred on the face: the middle from the front,
    toward the nose in profile); a band under the chin, a knot and two short ends. Colours Sc / Sc2 (fold), Sc3 = dots."""
    col = ch['_col']; S1 = col.get('Sc', K); S2 = col.get('Sc2', S1)
    gm, hp = drawn['head']
    reg = skia.Path(hp)
    if 'hair' in drawn:
        q_ = skia.Op(reg, drawn['hair'][1], skia.PathOp.kUnion_PathOp); reg = q_ if q_ is not None else reg
    fp_ = skia.Path(); _paint(K, 18.0).getFillPath(reg, fp_); q_ = skia.Op(reg, fp_, skia.PathOp.kUnion_PathOp); reg = q_ if q_ is not None else reg
    b = hp.computeTightBounds(); cx, cy = (b.left() + b.right()) / 2, (b.top() + b.bottom()) / 2; r = (b.right() - b.left()) / 2
    u = math.sin(math.radians(min(90.0, abs(ah))))
    P_ = [(q.x(), q.y()) for q in hp.getPoints(hp.countPoints())]
    chin = max(P_, key=lambda q: q[1])
    fxc = cx * (1 - u) + (cx + .52 * r) * u; hw = r * (.84 * (1 - u) + .56 * u)
    yt = b.top() + .13 * (b.bottom() - b.top()); ylo = cy + .72 * (b.bottom() - cy)
    wr_ = fxc + hw + 2.2 * r * u  # in profile the window opens on past the nose (no scarf strip down the face front)
    win = skia.Path(); win.addRRect(skia.RRect.MakeRectXY(skia.Rect(fxc - hw, yt, fxc + hw, b.bottom() + 300), hw * .9, hw * 1.05))
    if u > .01:  # below the brows only: above them the scarf's front edge stays at the hairline
        ex_ = skia.Path(); ex_.addRect(skia.Rect(fxc, cy - .32 * r, wr_, b.bottom() + 300)); q_ = skia.Op(win, ex_, skia.PathOp.kUnion_PathOp); win = q_ if q_ is not None else win
    cut = skia.Path(); cut.addRect(skia.Rect(cx - 6 * r, ylo, cx + 6 * r, b.bottom() + 600))
    for q, op in ((cut, skia.PathOp.kDifference_PathOp), (win, skia.PathOp.kDifference_PathOp)):
        q2_ = skia.Op(reg, q, op); reg = q2_ if q2_ is not None else reg
    c.save(); c.setMatrix(gm)
    # the band under the chin (behind the scarf's sides), the knot and its two ends
    kx, ky = chin[0] - 4 * u, chin[1] + 5  # the knot right under the chin
    lx = fxc - hw - 8; rx = fxc + hw + 8
    sp_ = _span_at(reg, ylo - 10)  # the band's ends start on the scarf's own sides as drawn (3/4: the far side is narrow)
    if sp_: lx = min(lx, sp_[0] + 6); rx = min(rx, sp_[1] - 6)
    near_ = skia.Path(); near_.moveTo(lx, ylo - 8); near_.quadTo(lx + (kx - lx) * .55, ky + 6, kx, ky)
    c.drawPath(near_, _paint(K, 19.0)); c.drawPath(near_, _paint(S1, 14.0))
    fa_ = max(0.0, 1.0 - 3.0 * u)  # the far half goes round the far side of the jaw: hidden from 3/4 on
    if fa_ > .01:
        far_ = skia.Path(); far_.moveTo(rx, ylo - 8); far_.quadTo(rx + (kx - rx) * .55, ky + 6, kx, ky)
        c.drawPath(far_, _paint(K, 19.0, fa_)); c.drawPath(far_, _paint(S1, 14.0, fa_))
    for d_ in (-1, 1):
        e_ = _path([(kx, ky), (kx + d_ * 12 - 5 * u, ky + 34), (kx + d_ * 1 + 5 * u, ky + 38)], True)
        c.drawPath(e_, _paint(S2)); c.drawPath(e_, _paint(K, 1.8))
    c.drawCircle(kx, ky, 10, _paint(S1)); c.drawCircle(kx, ky, 10, _paint(K, 1.8))
    c.drawPath(reg, _paint(S1))
    c.save(); c.clipPath(reg, doAntiAlias=True)
    if 'Sc3' in col and CO.get('dots', True):  # a small printed pattern (period cotton scarf)
        bb_ = reg.computeTightBounds(); y_ = bb_.top() + 10; j_ = 0
        while y_ < bb_.bottom():
            x_ = bb_.left() + (14 if j_ % 2 else 0)
            while x_ < bb_.right(): c.drawCircle(x_, y_, 4.2, _paint(col['Sc3'], 0, .85)); x_ += 28
            y_ += 24; j_ += 1
    fold_ = skia.Path(); fold_.addRRect(skia.RRect.MakeRectXY(skia.Rect(fxc - hw - 11, yt - 11, fxc + hw + 11, b.bottom() + 311), hw * .9 + 11, hw * 1.05 + 11))
    c.drawPath(fold_, _paint(S2, 9.0, .8))  # the turned-back rim round the face
    c.drawPath(win, _paint(K, 1.6))
    c.restore()
    c.drawPath(reg, _paint(K, 2.5))
    c.restore()


def _band_collar(c, ch, neck, CO, ab, K):
    """10. 12. (references 02 / 05): a stand collar (quilted jacket, buttoned at the neck) or a ribbed knitted collar (zip
    jacket) instead of the lapels: the lower part of the neck grown ~9 units all round, the front opening at the neck's
    front point (a button / the zip), knitted ribs for 'knit'. Drawn in the neck's own matrix, under the head."""
    gm, path = neck; col = ch['_col']; knit = CO.get('collar') == 'knit'
    P_ = [(q.x(), q.y()) for q in path.getPoints(path.countPoints())]
    if len(P_) < 3: return
    xf, yb = max(P_, key=lambda q: q[1]); yt = yb - (82.0 if knit else 88.0)
    r_ = skia.Path(); r_.addRect(skia.Rect(-2000, yt, 2000, yb + 40))
    q_ = skia.Op(path, r_, skia.PathOp.kIntersect_PathOp)
    if q_ is None or q_.isEmpty(): return
    fp_ = skia.Path(); _paint(K, 18.0).getFillPath(q_, fp_); band = skia.Op(q_, fp_, skia.PathOp.kUnion_PathOp) or q_
    c.save(); c.setMatrix(gm)
    fill = col.get('R', col.get('E')) if knit else col.get('O')
    c.drawPath(band, _paint(fill))
    c.save(); c.clipPath(band, doAntiAlias=True); b_ = band.computeTightBounds()
    if knit:
        x_ = b_.left()
        while x_ < b_.right():
            c.drawLine(x_, b_.top(), x_, b_.bottom(), _paint(K, 1.0, .35)); x_ += 8.0
    else:  # the quilting carries on round the collar as two seams
        for f_ in (.38, .7): c.drawLine(b_.left(), b_.top() + f_ * b_.height(), b_.right(), b_.top() + f_ * b_.height(), _paint(K, 1.0, .35))
    fa_ = _sm((88.0 - abs(ab)) / 20.0)
    if fa_ > .01:
        if knit: c.drawLine(xf, b_.top(), xf, b_.bottom() + 4, _paint(col.get('M', K), 4.5, fa_)); c.drawLine(xf, b_.top(), xf, b_.bottom() + 4, _paint(K, 1.1, .7 * fa_))
        else:
            c.drawLine(xf + 6, b_.top() + 4, xf + 6, b_.bottom(), _paint(K, 1.5, .8 * fa_))
            c.drawCircle(xf, b_.top() + .45 * b_.height(), 10, _paint(col.get('N', K), 0, fa_)); c.drawCircle(xf, b_.top() + .45 * b_.height(), 10, _paint(K, 1.3, fa_))
    c.restore()
    c.drawPath(band, _paint(K, 2.5)); c.restore()


def _turn_collar(c, ch, neck, CO, ab, K):
    """18. 12. (petrov83, Astra's sheets *_field_A): the closed turn-down collar of a Soviet field tunic. The lower neck grown
    into a band (as the stand collar), its top rolled over: the fold line, and from the front two collar points that lie down
    on the chest and meet at the top button. The points fade toward the profile (seen edge-on), the far one first.
    Drawn in the neck's own matrix, under the head."""
    gm, path = neck; col = ch['_col']; O = col.get('O', K); E = col.get('E', O)
    P_ = [(q.x(), q.y()) for q in path.getPoints(path.countPoints())]
    if len(P_) < 3: return
    xf, yb = max(P_, key=lambda q: q[1]); yt = yb - 92.0
    r_ = skia.Path(); r_.addRect(skia.Rect(-2000, yt, 2000, yb + 40))
    q_ = skia.Op(path, r_, skia.PathOp.kIntersect_PathOp)
    if q_ is None or q_.isEmpty(): return
    fp_ = skia.Path(); _paint(K, 18.0).getFillPath(q_, fp_); band = skia.Op(q_, fp_, skia.PathOp.kUnion_PathOp) or q_
    b_ = band.computeTightBounds(); h_ = b_.height()
    c.save(); c.setMatrix(gm)
    c.drawPath(band, _paint(O))
    yfold = b_.top() + .36 * h_
    c.save(); c.clipPath(band, doAntiAlias=True)
    c.drawRect(skia.Rect(b_.left(), b_.top(), b_.right(), yfold), _paint(E, 0, .55))  # the stand inside the roll, in shadow
    c.restore()
    c.drawPath(band, _paint(K, 2.5))
    c.drawLine(b_.left() + 6, yfold, b_.right() - 6, yfold, _paint(K, 1.8, .8))
    fa_ = _sm((80.0 - abs(_eff(ab))) / 30.0)
    for side_, hw_ in ((-1.0, xf - b_.left()), (1.0, b_.right() - xf)):
        if hw_ < 8.0: continue
        k_ = fa_ * _sm((hw_ - 8.0) / 40.0)  # the far point shrinks with its half of the collar
        if k_ < .02: continue
        pts_ = [(xf + side_ * 3.0, yfold + 4), (xf + side_ * hw_ * 1.02, yfold - 2), (xf + side_ * hw_ * 1.08, b_.bottom() + 6),
                (xf + side_ * hw_ * .42, b_.bottom() + 40 * k_ + 6), (xf + side_ * 2.0, b_.bottom() + 2)]
        pa_ = _path(pts_, True)
        c.drawPath(_path([(x_ + side_ * 4, y_ + 7) for x_, y_ in pts_], True), _paint(E, 0, .6 * k_))  # its shadow on the chest
        c.drawPath(pa_, _paint(O, 0, k_)); c.drawPath(pa_, _paint(K, 2.2, k_))
    c.restore()


def _tunic_shirt(c, ch, neck, CO, K):
    """18. 12. (petrov83, Astra open_turn_down): in the open collar the shirt and the tie, not the bare neck. The drawing's neck
    runs down into the jacket's V; its part below the shirt collar line is filled with the shirt (token Sh), two shirt collar
    points meet at the knot, the tie hangs from the knot to the bottom of the V. Drawn in the neck's matrix right after the
    neck, so the jacket collar flaps (drawn later) lie over the shirt's edges."""
    gm, path = neck; col = ch['_col']; SH = col.get('Sh', col.get('W', K))
    def hx(v): v = v.lstrip('#'); return skia.Color4f(*[int(v[i:i + 2], 16) / 255 for i in (0, 2, 4)], 1).toColor()
    P_ = [(q.x(), q.y()) for q in path.getPoints(path.countPoints())]
    if len(P_) < 3: return
    xf, yb = max(P_, key=lambda q: q[1]); yc = yb - 112.0
    r_ = skia.Path(); r_.addRect(skia.Rect(-2000, yc, 2000, yb + 40))
    q_ = skia.Op(path, r_, skia.PathOp.kIntersect_PathOp)
    if q_ is None or q_.isEmpty(): return
    s0 = _span_at(q_, yc + 3) or _span_at(q_, yc + 12)
    if s0 is None: return
    xm = (s0[0] + s0[1]) / 2; hw = (s0[1] - s0[0]) / 2
    c.save(); c.setMatrix(gm)
    c.drawPath(q_, _paint(SH))
    c.save(); c.clipPath(q_, doAntiAlias=True)
    if CO.get('tie'):
        ti = hx(CO['tie']); wk = max(6.0, .2 * hw)
        kn_ = _path([(xm - wk, yc + 16), (xm + wk, yc + 16), (xm + wk * .7, yc + 40), (xm - wk * .7, yc + 40)], True)
        bl_ = _path([(xm - wk * .7, yc + 40), (xm + wk * .7, yc + 40), (xf + wk * 1.4, yb + 30), (xf - wk * 1.4, yb + 30)], True)
        c.drawPath(bl_, _paint(ti)); c.drawPath(bl_, _paint(K, 1.4)); c.drawPath(kn_, _paint(ti)); c.drawPath(kn_, _paint(K, 1.4))
    for sd_ in (-1.0, 1.0):  # the shirt collar points
        pt_ = _path([(xm + sd_ * 2.0, yc + 18), (xm + sd_ * hw * 1.05, yc - 4), (xm + sd_ * hw * .7, yc + 40)], True)
        c.drawPath(pt_, _paint(SH)); c.drawPath(pt_, _paint(K, 1.5))
    c.restore()
    c.drawLine(s0[0] - 4, yc, s0[1] + 4, yc, _paint(K, 1.8, .8))
    c.restore()


def _tunic_collar(c, ch, drawn, CO, K):
    """18. 12. (petrov83, Astra open_turn_down): the open collar of a service / parade tunic - the jacket's own lapels with the
    shirt in the V (shirt token Sh, _apply_coat), a tie down the V, and on the collar flaps a dark tab (officers) or gold
    embroidery (generals, a few leaves along the flap). Each in its part's own matrix; parts hidden at an angle are not drawn."""
    col = ch['_col']
    def hx(v): v = v.lstrip('#'); return skia.Color4f(*[int(v[i:i + 2], 16) / 255 for i in (0, 2, 4)], 1).toColor()
    TI = CO.get('tie'); CL = CO.get('collar') or {}
    if TI and 'lapel' in drawn:  # the tie goes on down through the shirt V of the jacket's own lapel part
        gm, path = drawn['lapel']; b_ = path.computeTightBounds()
        P_ = [(q.x(), q.y()) for q in path.getPoints(path.countPoints())]
        xt, yt = max(P_, key=lambda q: q[1])
        s0 = _span_at(path, b_.top() + 2) or (b_.left(), b_.right()); xm = (s0[0] + s0[1]) / 2; w0 = max(6.0, .3 * (s0[1] - s0[0]))
        c.save(); c.setMatrix(gm); c.clipPath(path, doAntiAlias=True)
        bl_ = _path([(xm - w0, b_.top() - 6), (xm + w0, b_.top() - 6), (xt + w0 * .5, yt + 4), (xt - w0 * .5, yt + 4)], True)
        c.drawPath(bl_, _paint(hx(TI))); c.drawPath(bl_, _paint(K, 1.4)); c.restore()
    for pid_ in ('collar', 'collar2'):
        if pid_ not in drawn or not (CL.get('tab') or CL.get('embroidery')): continue
        gm, path = drawn[pid_]; b_ = path.computeTightBounds()
        if b_.width() < 6 or b_.height() < 6: continue
        ins_ = skia.Path(); _paint(K, 14.0).getFillPath(path, ins_); q_ = skia.Op(path, ins_, skia.PathOp.kDifference_PathOp)
        if q_ is None or q_.isEmpty(): continue
        c.save(); c.setMatrix(gm); c.clipPath(q_, doAntiAlias=True)
        y0_ = b_.top() + .5 * b_.height()
        if CL.get('tab'):
            c.drawRect(skia.Rect(b_.left(), y0_, b_.right(), b_.bottom()), _paint(hx(CL['tab'])))
        if CL.get('embroidery'):
            g_ = hx(CL['embroidery'])
            for k_ in range(4):
                f_ = .2 + .2 * k_; cx_ = b_.left() + f_ * b_.width(); cy_ = y0_ + (.15 + .55 * f_) * (b_.bottom() - y0_)
                c.save(); c.translate(cx_, cy_); c.rotate(-35.0 + 25.0 * k_)
                lw_ = max(6.0, .13 * b_.width()); lf_ = skia.Rect(-lw_, -lw_ * .5, lw_, lw_ * .5); c.drawOval(lf_, _paint(g_)); c.drawOval(lf_, _paint(K, 1.0, .6)); c.restore()
        c.restore()
        c.save(); c.setMatrix(gm); c.drawPath(path, _paint(K, 2.0)); c.restore()


def _shoulder_boards(c, ch, ps, base, drawn, ab, back, CO, K):
    """18. 12. (petrov83, Astra's uniforms.json "shoulder_boards"): a board on each shoulder, from the shoulder seam toward the
    collar, plain cloth with lengthwise stripes and a button at the collar end (version A: no stars). A flat plate on the top
    of the shoulder: its length runs across the body (screen x * cos), its width front to back (screen x * sin), so from the
    front it reads long and narrow and from the side short. Laid on the top outline of the trunk and the shoulder cap; drawn
    over the near arm (it sits on top of the shoulder). The far board fades out toward the profile (behind the neck).
    Units: 10 per cm (body.H 1750 = 1.75 m)."""
    SB = CO['shoulder_boards']; col = ch['_col']
    A = ch.get('arm') or {}; wu = float((A.get('w') or [46])[0])
    ib_ = skia.Matrix()
    if not base.invert(ib_): return
    tm_, tp_ = drawn['torso']; T = skia.Path(tp_); T.transform(skia.Matrix.Concat(ib_, tm_))
    ea = _eff(ab); sa, ca = math.sin(math.radians(ea)), math.cos(math.radians(ea))
    UCM = 6.2  # trunk units per cm: muz_a's shoulder joint sits 118 units from the middle ~ 19 cm (half the acromion width, kit.BODY_CM)
    L0 = UCM * float(SB.get('length_cm', 15)); W = UCM * float(SB.get('width_cm', 6))
    nk_ = 45.0  # half the neck at its base (front drawing); the board ends at the collar
    if 'neck' in drawn:
        ng_, np_ = drawn['neck']; Nq_ = skia.Path(np_); Nq_.transform(skia.Matrix.Concat(ib_, ng_)); nb_ = Nq_.computeTightBounds()
        sp_ = _span_at(Nq_, nb_.top() + .7 * nb_.height())
        if sp_ and abs(ca) > .3: nk_ = (sp_[1] - sp_[0]) / 2 / abs(ca)
    def hx(v): v = v.lstrip('#'); return skia.Color4f(*[int(v[i:i + 2], 16) / 255 for i in (0, 2, 4)], 1).toColor()
    F = hx(SB.get('colour') or '#686e4c'); SC = hx(SB.get('stripe_colour') or '#b23537'); N = col.get('N', K)
    for arm_, near_ in ((ps.get('arm_far'), False), (ps.get('arm_near'), True)):
        if not arm_: continue
        al_ = 1.0 if near_ else _sm((70.0 - abs(ea)) / 22.0)
        if al_ < .02: continue
        sh = arm_[0]; m = (1.0 if near_ else -1.0) * NS
        cap_ = skia.Path(); cap_.addCircle(sh[0], sh[1], wu * .9); U_ = skia.Op(T, cap_, skia.PathOp.kUnion_PathOp) or T
        def top_at(x):
            r_ = skia.Path(); r_.addRect(skia.Rect(x - 2, -1e4, x + 2, 1e4)); q_ = skia.Op(U_, r_, skia.PathOp.kIntersect_PathOp)
            return None if q_ is None or q_.isEmpty() else q_.computeTightBounds().top()
        lat_ = abs(sh[0] - (ps['arm_near'][0][0] + ps['arm_far'][0][0]) / 2) / max(.3, abs(ca)) if ps.get('arm_near') and ps.get('arm_far') else 118.0
        L = max(.5 * L0, min(L0, lat_ + 14.0 - nk_ - 14.0))  # from just past the joint to the collar, never over it
        ix = -m * ca  # screen x per unit toward the collar
        x0 = sh[0] + m * ca * 14.0  # the outer end just past the shoulder joint
        def XY(d, v):
            x_ = x0 + ix * d + v * sa; yt_ = top_at(x0 + ix * d)
            if yt_ is None: yt_ = sh[1] - wu * .6
            return (x_, yt_ + 4.0 + (v + W / 2) * .6 * abs(ca))
        def _hull(P):  # monotone chain
            P = sorted(set((round(x_, 3), round(y_, 3)) for x_, y_ in P))
            if len(P) < 3: return P
            def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
            lo, up = [], []
            for p_ in P:
                while len(lo) >= 2 and cr(lo[-2], lo[-1], p_) <= 0: lo.pop()
                lo.append(p_)
            for p_ in reversed(P):
                while len(up) >= 2 and cr(up[-2], up[-1], p_) <= 0: up.pop()
                up.append(p_)
            return lo[:-1] + up[:-1]
        th_ = 22.0 * (1.0 - .45 * abs(ca))  # the plate's thickness / its front edge seen from a little above
        def plate(d0, d1, v0, v1, tip=0.0, t=None):  # the box d0..d1 x v0..v1 with its thickness, projected: its outline (convex hull)
            q_ = [XY(d0, v0), XY(d1, v0), XY(d1, v1), XY(d0, v1)]
            if tip: q_.append(XY(d1 + tip, (v0 + v1) / 2))
            q_ = q_ + [(x_, y_ + (th_ if t is None else t)) for x_, y_ in q_]
            return _path(_hull(q_), True)
        pa_ = plate(0.0, L, -W / 2, W / 2, tip=22.0 * abs(ca) + 1e-3)
        c.save(); c.setMatrix(base)
        if not near_ and al_ < .99: c.saveLayerAlpha(None, int(255 * al_))
        c.drawPath(pa_, _paint(F)); c.save(); c.clipPath(pa_, doAntiAlias=True)
        n_ = int(SB.get('stripes') or 0)
        vs_ = [0.0] if n_ == 1 else [(-.27 + .54 * j_ / (n_ - 1)) * W for j_ in range(n_)] if n_ > 1 else []
        sw_ = .14 * W  # stripe width (real ~1 cm on a 6 cm board)
        for v_ in vs_:  # a strip along the length (seen end-on in profile: a short bar)
            c.drawPath(plate(-6.0, L - 8.0, v_ - sw_ / 2, v_ + sw_ / 2, t=th_ * .35), _paint(SC))  # on the top face: a little of the thickness
        if SB.get('piping'): c.drawPath(pa_, _paint(hx(SB['piping']), 7.0))  # edge piping (generals, parade), inside the clip: a coloured rim
        c.restore()
        c.drawPath(pa_, _paint(K, 2.2))
        bx_, by_ = XY(L - 10.0, 0.0); by_ += th_ * .35
        br_ = 7.0
        c.drawCircle(bx_, by_, br_, _paint(N)); c.drawCircle(bx_, by_, br_, _paint(K, 1.3))
        if not near_ and al_ < .99: c.restore()
        c.restore()


def _fur_k(ab):
    """10. 12.: the fur collar fades toward the side view (the front collar and the back band are different shapes; at
    90 deg the drawing switches between them - the selftest saw a 6 % jump when the fur switched there at full strength)."""
    return .5 + .5 * _sm((90.0 - abs(ab)) / 25.0)  # half strength exactly at the switch, full from 65 deg (profile walks keep the fur)


def _fur(c, path, col, K, scale=1.0, alpha=1.0):
    if alpha < .99:
        if alpha < .01: return
        c.saveLayerAlpha(None, int(255 * alpha)); _fur(c, path, col, K, scale); c.restore(); return
    """10. 12.: a fur collar from a collar outline (in the current matrix): grown by ~13 units, a tufted outline (jittered,
    fixed seed: the same every frame), a darker inner side and short hair strokes."""
    p_ = _paint(K, 26.0 * scale); fp_ = skia.Path(); p_.getFillPath(path, fp_)
    u_ = skia.Op(path, fp_, skia.PathOp.kUnion_PathOp) or path
    U = col.get('U', col.get('O')); V = col.get('V', U)
    c.drawPath(u_, _paint(U))
    c.save(); c.clipPath(u_, doAntiAlias=True)
    b_ = u_.computeTightBounds(); sh_ = _paint(V, 0, .6); sh_.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8 * scale))
    c.drawRect(skia.Rect(b_.left(), b_.top() + .62 * (b_.bottom() - b_.top()), b_.right(), b_.bottom() + 20), sh_)
    hs_ = _paint(V, 1.6 * scale, .7); hs_.setPathEffect(skia.DiscretePathEffect.Make(6 * scale, 4 * scale, 7))
    inner_ = skia.Path(); _paint(K, 14.0 * scale).getFillPath(path, inner_)
    c.drawPath(inner_, hs_)
    c.restore()
    ol_ = _paint(K, 2.2 * scale); ol_.setPathEffect(skia.DiscretePathEffect.Make(7 * scale, 3.2 * scale, 3))
    c.drawPath(u_, ol_)


def _skirt_top(ch):
    """8. 12. (user: the dress gives her a big behind): a real skirt under a trunk cut at the waist (dress, blouse) starts at the
    trunk's own hem corners and widens from there, like the knee coat (_coat_lower) - the skirt's own waist / hip rings stood
    out wider than the trunk as a box. RM_SKIRTTOP_OLD=1 = the skirt from its own rings, under the trunk."""
    CO_ = ch.get('_coat'); G = ch.get('legs') or {}
    return bool(CO_ and CO_.get('hem') and G.get('skirt') and not G['skirt'].get('coat')) and os.environ.get('RM_SKIRTTOP_OLD') != '1' and os.environ.get('RM_COATDET_OLD') != '1'


def _coat(G):
    """9. 12.: legs.skirt with "coat": true = the lower part of a knee-length coat, drawn after the torso from its hem corners."""
    S_ = (G or {}).get('skirt') or {}
    return bool(S_.get('coat')) and os.environ.get('RM_COATLEN_OLD') != '1'


def _draw_skirt(c, ch, BG, sa, ca, S, top=None):
    """7. 12. (zena_a): a skirt from the leg geometry - the convex hull of a ring at the waist / seat and a ring around each
    leg at the hem (`len` units from the hip joint along the thigh and shin). Walking it opens with the stride, seated it
    lies over the lap to the knees, from any angle (x = forward * sin(ab) + side * cos(ab)). legs.skirt = {fill, shade,
    waist (half width), len, flare (hem ring radius), ink}."""
    from . import body as B
    col = ch['_col']; K = col[ch.get('ink', 'K')]
    W, L, R = float(S.get('waist', 120)), float(S.get('len', 520)), float(S.get('flare', 140))
    w_ = float(BG['sit_k']) if BG.get('sit_k') is not None else (1.0 if BG.get('seated') else 0.0)  # 0 standing .. 1 seated, smooth
    hy = BG['legs'][0][0][1]
    def X(f, l): return f * sa + l * ca
    ev = _elev(BG, ca)
    pts = []
    if top:  # 9. 12. coat: the cloth starts at the jacket's hem corners (no waist ring wider than the trunk)
        pts += list(top)
    else:
        for f in (-W * .9, 0.0, W * .9):
            for l in (-W, 0.0, W):
                pts.append((X(f, l), hy - 80 + f * ev))                              # waist
                pts.append((X(f - 40 * w_, l), hy + 40 + 30 * w_ + (f - 40 * w_) * ev))  # seat / hips
    G_ = ch.get('legs') or {}; w0_, w1_ = (G_.get('w') or [88, 62, 56])[:2]
    Rf = float(S.get('flare_f', R)) / R  # 9. 12. coat: the hem ring is narrower front-to-back than side-to-side
    if os.environ.get('RM_SKIRT_OLD') != '1' and not top:  # 7. 12.: the hips: the skirt covers the tops of the legs (front view: no stocking at the sides)
        for f in (-W * .6, W * .6):
            for l in (-(B.HIP_HALF + w0_ + 4), B.HIP_HALF + w0_ + 4):
                pts.append((X(f, l), hy - 75 + f * ev)); pts.append((X(f, l), hy + 10 + f * ev))
    hem_y = []
    HQ = {}
    for i, side in ((1, -1), (0, 1)):
        hip, kn, an, _fa = BG['legs'][i]
        t1 = math.hypot(kn[0] - hip[0], kn[1] - hip[1]) or 1.0
        if L <= t1: u = L / t1; q = (hip[0] + (kn[0] - hip[0]) * u, hip[1] + (kn[1] - hip[1]) * u); bd = ((kn[0] - hip[0]) / t1, (kn[1] - hip[1]) / t1)
        else:
            t2 = math.hypot(an[0] - kn[0], an[1] - kn[1]) or 1.0; u = min(1.0, (L - t1) / t2)
            q = (kn[0] + (an[0] - kn[0]) * u, kn[1] + (an[1] - kn[1]) * u); bd = ((an[0] - kn[0]) / t2, (an[1] - kn[1]) / t2)
        HQ[i] = (q, bd)
    cm_ = top is not None and os.environ.get('RM_COATMOVE_OLD') != '1' and w_ < 1.0
    if cm_:  # 10. 12. (user: cloth motion): a coat hem hangs from the shoulders, not from each knee - the two hem rings are
        # pulled toward their middle (the long back stride no longer pushes a tooth out of the hem, the stride opens it less),
        # and while walking the hem trails the body a little and swings with the steps: back and forth twice per stride
        # (each foot strike), side to side once per stride, lagging the hips. All from the gait phase: no state, no jumps.
        k_ = 1.0 - w_
        (qa, ba), (qb, bb_) = HQ[0], HQ[1]; mx_, my_ = (qa[0] + qb[0]) / 2, (qa[1] + qb[1]) / 2
        df_ = dy_ = dl_ = 0.0
        if BG.get('phase') is not None:
            ph_ = float(BG['phase']); r_ = float(BG.get('ramp', 1.0)) * min(1.0, float(BG.get('amp', 1.0)))
            df_ = (-16.0 + 10.0 * math.sin(4 * math.pi * ph_ - 1.1)) * r_
            dy_ = 6.0 * math.sin(4 * math.pi * ph_ - 2.4) * r_
            dl_ = 12.0 * math.sin(2 * math.pi * ph_ - 1.4) * r_ * NS
        for i in (0, 1):
            q, bd = HQ[i]
            bx_, by_ = bd[0] * (1 - k_), bd[1] * (1 - k_) + k_; bn_ = math.hypot(bx_, by_) or 1.0  # the hem ring level (the cloth hangs), not square to the shin
            ly_ = .75 if os.environ.get('RM_COATHEM_OLD') == '1' else .75 + .22 * abs(ca)  # 11. 12. (open point "walking hem rounded from the
            # front / 3/4"): seen from the front the stepping knee rises on screen, so the two hem rings sat at different heights and the hull
            # between them bowed into a rounded bell; one piece of cloth hangs level from the shoulders - the rings meet in height there
            HQ[i] = ((q[0] + ((mx_ - q[0]) * .5 + df_) * k_, q[1] + ((my_ - q[1]) * ly_ + dy_) * k_), (bx_ / bn_, by_ / bn_))
        HQ['dl'] = dl_ * k_
    for i, side in ((1, -1), (0, 1)):
        hip, kn, an, _fa = BG['legs'][i]
        q, bd = HQ[i]
        lat = side * NS * B.HIP_HALF * 1.1 + HQ.get('dl', 0.0)
        if os.environ.get('RM_SKIRT_OLD') == '1':
            for k in range(8):
                a = k * math.pi / 4; df, dl = R * math.cos(a), R * .8 * math.sin(a)
                pts.append((X(q[0] + df, lat + dl), q[1] + (25 * w_ if df > 0 else 0)))  # seated: the hem hangs over the knee
            hem_y.append(q[1]); continue
        # 7. 12. (open point "skirt drape over the knee when seated"): the cloth wraps the thigh, so its cross-section is
        # perpendicular to the thigh, not flat in y - seated (thigh ~horizontal) it covers the whole thigh thickness instead of
        # a wedge that left the top of the thigh showing. Standing it is the same ring as before.
        th = math.hypot(kn[0] - hip[0], kn[1] - hip[1]) or 1.0; td = ((kn[0] - hip[0]) / th, (kn[1] - hip[1]) / th)
        rs = (w1_ + 14) * w_ + R * (1 - w_)  # seated the cloth lies on the leg; standing it flares to R
        tt = (hip[0], hip[1] - 70.0); tm = ((tt[0] + kn[0]) / 2, (tt[1] + kn[1]) / 2)  # the top of the thigh (legs draw it from hip - 70)
        short_ = L < th * .98 and os.environ.get('RM_SHORTSKIRT_OLD') != '1'  # 11. 12. (divka_ref, skirt above the knee): seated it
        # still ends at its own hem on the thigh - the knee ring and the drape over the shin made it knee-length the moment the
        # figure bent, and it snapped back to its hem when she stood up (a 10.8 % jump). RM_SHORTSKIRT_OLD=1 = the old cover.
        kq_ = q if short_ else kn
        rings = ((q, bd, rs), (kq_, td, rs), (tt, td, w0_ + 10), (tm, td, (w0_ + w1_) / 2 + 12)) if w_ > 0 else ((q, bd, R),)
        ov_ = 0.0 if os.environ.get('RM_SKIRTFRONT_OLD') == '1' else .16 * (1 - w_) * abs(ca)  # 9. 12.: the camera is a little above
        # the figure, so a standing hem is an ellipse seen from above - its near half bows down (a flat hem read as a box)
        for (cq, cd, rr) in rings:
            nx, ny = -cd[1], cd[0]; nk_ = 16 if ov_ else 8
            for k in range(nk_):
                a = k * 2 * math.pi / nk_; dn, dl = rr * math.cos(a) * (1 + (Rf - 1) * (1 - w_)), rr * .8 * math.sin(a)
                pts.append((X(cq[0] + nx * dn, lat + dl), cq[1] + ny * dn + (cq[0] + nx * dn) * ev + ov_ * max(0.0, dn * ca - abs(dl) * .3)))
        if w_ > 0 and not short_:  # seated: past the knee the cloth falls straight down in front of the shin
            fx = kn[0] + w1_ + 10; fy = kn[1] + 30 + 70 * w_ * (1 - .6 * min(1.0, ev / SIT_ELEV))  # from the front the drape is seen end-on: shorter
            ld_ = R * .8 * (1 - .6 * _lapw(ev, ca))  # 7. 12. night: from the front the drape hangs off the round knee, not a wide flat hem
            for l in (-ld_, ld_): pts.append((X(fx, lat + l), fy + fx * ev))
        hem_y.append(q[1] if short_ else max(q[1], kn[1] + 100 * w_))
    if top and w_ < 1.0 and os.environ.get('RM_COATHEM_OLD') != '1':
        # 11. 12. (open point "walking hem rounded from the front / 3/4"): while walking the hem rings swing sideways and in
        # depth, and where they came inside the coat's own width the hull tapered in toward the hem (an egg / bell). A coat
        # hangs straight or flares from its widest point: the hem corners go at least as wide as the cloth above them.
        rp_ = pts[len(top):]
        if rp_:
            lo_ = min(rp_, key=lambda q: q[0]); hi_ = max(rp_, key=lambda q: q[0]); tl_ = min(q[0] for q in top); tr_ = max(q[0] for q in top)
            k2_ = 1.0 - w_
            if lo_[0] > tl_: pts.append((lo_[0] + (tl_ - lo_[0]) * k2_, lo_[1]))
            if hi_[0] < tr_: pts.append((hi_[0] + (tr_ - hi_[0]) * k2_, hi_[1]))
    hp = _hull(pts)
    path = _path(hp, True)
    c.drawPath(path, _paint(col[S.get('fill', 'M')]))
    if S.get('shade'):  # one fold shadow down the back / far side
        c.save(); c.clipPath(path, doAntiAlias=True)
        xs = [q[0] for q in hp]; x0, x1 = min(xs), max(xs); w_ = x1 - x0
        if not top: c.drawRect(skia.Rect(x0, hy - 200, x0 + w_ * (.28 if sa > .3 else .2), max(hem_y) + 400), _paint(col[S['shade']], 0, .7))
        st_ = (1.0 - (float(BG['sit_k']) if BG.get('sit_k') is not None else (1.0 if BG.get('seated') else 0.0))) * abs(ca)
        if st_ > .05 and os.environ.get('RM_SKIRTFRONT_OLD') != '1' and not top:  # 9. 12.: standing, seen from the front: an A-line falls in soft
            # folds from the hips - two shadowed valleys spreading toward the hem, and the panel between them catches the light
            y0_ = hy - 40; y1_ = max(q[1] for q in hp); xm_ = sum(xs) / len(xs)
            for u_ in (-.22, .2):
                xt_ = xm_ + u_ * w_ * .55; xb_ = xm_ + u_ * w_ * 1.05
                v_ = skia.Path(); v_.moveTo(xt_, y0_); v_.quadTo(xt_ + (xb_ - xt_) * .3, (y0_ + y1_) / 2, xb_ - 16, y1_ + 4); v_.lineTo(xb_ + 16, y1_ + 4)
                v_.quadTo(xt_ + (xb_ - xt_) * .3 + 6, (y0_ + y1_) / 2, xt_ + 3, y0_); v_.close()
                pv_ = _paint(col[S['shade']], 0, .55 * st_); pv_.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5)); c.drawPath(v_, pv_)
            pl_ = _paint(skia.Color4f(1, 1, 1, 1).toColor(), 0, .06 * st_); pl_.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 12)); c.drawRect(skia.Rect(xm_ - w_ * .1, y0_, xm_ + w_ * .1, y1_ + 4), pl_)
        c.restore()
    if ev > 0 and os.environ.get('RM_SITFRONT_OLD') != '1':  # seated, seen from the front / 3/4: the lap faces up into the light,
        # and the cloth catches on the two knees - without these the front-seated skirt read as a standing one
        wl = min(1.0, ev / SIT_ELEV)
        lap = []
        for i, side in ((1, -1), (0, 1)):
            hip, kn, an, _fa = BG['legs'][i]; lat = side * NS * B.HIP_HALF * 1.1
            for (f, y) in ((hip[0], hip[1] - 70 - w0_), (kn[0], kn[1] - w1_ - 6)):
                for l in (-w0_, w0_): lap.append((X(f, lat + l), y + f * ev))
        c.save(); c.clipPath(path, doAntiAlias=True)
        c.drawPath(_path(_hull(lap), True), _paint(skia.Color4f(1, 1, 1, 1).toColor(), 0, .13 * wl))
        c.restore()
        for i, side in ((1, -1), (0, 1)):
            hip, kn, an, _fa = BG['legs'][i]; lat = side * NS * B.HIP_HALF * 1.1
            cx_, cy_ = X(kn[0], lat), kn[1] + kn[0] * ev; r_ = w1_ + 12
            arc = skia.Path(); arc.addArc(skia.Rect(cx_ - r_, cy_ - r_ * .7, cx_ + r_, cy_ + r_ * .7), 200, 140)
            c.drawPath(arc, _paint(K, S.get('ink', 2.5) * .8, wl))
        fw = _lapw(ev, ca)
        if fw > 0:  # 7. 12. night: straight from the front the cloth between the knees sinks into the lap - a valley fold from
            # the crotch down to the hem (the strongest cue that the skirt lies on thighs pointing at the viewer)
            (h0, k0), (h1, k1) = [(BG['legs'][i][0], BG['legs'][i][1]) for i in (1, 0)]
            mx = X((h0[0] + h1[0]) / 2, 0); y0 = (h0[1] + h1[1]) / 2 - 20 + (h0[0] + h1[0]) / 2 * ev
            yk = (k0[1] + k1[1]) / 2 + (k0[0] + k1[0]) / 2 * ev
            y1 = max(q[1] for q in hp)
            c.save(); c.clipPath(path, doAntiAlias=True)
            v = skia.Path(); v.moveTo(mx - 6, y0); v.quadTo(mx - 22, yk, mx - 34, y1 + 4); v.lineTo(mx + 34, y1 + 4); v.quadTo(mx + 22, yk, mx + 6, y0); v.close()
            c.drawPath(v, _paint(col[S.get('shade', 'M')], 0, .75 * fw))
            fl = skia.Path(); fl.moveTo(mx, y0 + 30); fl.quadTo(mx - 2, yk, mx - 4, y1)
            c.drawPath(fl, _paint(K, S.get('ink', 2.5) * .7, .8 * fw))
            c.restore()
    AP_ = (ch.get('_coat') or {}).get('apron')
    if AP_ and w_ > .02 and not _BACKNOW[0] and os.environ.get('RM_SITAPRON_OLD') != '1' and os.environ.get('RM_OUTFIT_OLD') != '1':
        # 8. 12. 2026 (open point "seated, the apron shows only the bib"): the apron's skirt part lies on the lap - from the hips
        # along the tops of the thighs, 'len' units from the waist, past the knees it hangs down in front of the shins; clipped to
        # the skirt, it fades in as she sits (the standing apron is drawn by _apron with the trunk)
        F_ = col.get('Ap', col.get('W', K)); F2_ = col.get('Ap2', F_)
        hipf = sum(BG['legs'][i][0][0] for i in (0, 1)) / 2; hipy = sum(BG['legs'][i][0][1] for i in (0, 1)) / 2
        knf = sum(BG['legs'][i][1][0] for i in (0, 1)) / 2; kny = sum(BG['legs'][i][1][1] for i in (0, 1)) / 2
        tl_ = math.hypot(knf - hipf, kny - hipy) or 1.0
        La_ = float(AP_.get('len', 360)) + 80.0  # from the waist band (~80 above the hip joint)
        AW_ = B.HIP_HALF * 1.1 + w0_ * .55; dep_ = .9 * w0_ * abs(sa)  # half width; seen from the side the cloth drapes over the upper half of the thigh
        yt0_, ykt_ = hipy - 70 - w0_, kny - w1_ - 6
        q_ = []
        for l_ in (-AW_, AW_):
            q_.append((X(hipf, l_), yt0_ + hipf * ev)); q_.append((X(hipf, l_), yt0_ + dep_ + hipf * ev))
            if La_ <= tl_:
                u_ = La_ / tl_; fe_ = hipf + (knf - hipf) * u_; ye_ = yt0_ + (ykt_ - yt0_) * u_
                q_.append((X(fe_, l_), ye_ + fe_ * ev)); q_.append((X(fe_, l_), ye_ + dep_ + fe_ * ev))
            else:
                fx_ = knf + w1_ + 10; yd_ = ykt_ + min(La_ - tl_, 420.0) * (1 - .6 * min(1.0, ev / SIT_ELEV))
                q_.append((X(knf, l_), ykt_ + knf * ev)); q_.append((X(fx_, l_ * .92), ykt_ + 20 + fx_ * ev)); q_.append((X(fx_, l_ * .92), yd_ + fx_ * ev))
        ap_ = _path(_hull(q_), True); al_ = _sm((w_ - .02) / .5)
        c.save(); c.clipPath(path, doAntiAlias=True)
        c.drawPath(ap_, _paint(F_, 0, al_))
        c.save(); c.clipPath(ap_, doAntiAlias=True)  # the far side a shade darker (as the standing apron's fold)
        xs_ = [q[0] for q in _hull(q_)]; x0_, x1_ = min(xs_), max(xs_)
        c.drawRect(skia.Rect(x0_, -6000, x0_ + (x1_ - x0_) * .22, 6000), _paint(F2_, 0, .5 * al_)); c.restore()
        c.drawPath(ap_, _paint(K, 2.0, al_))
        c.restore()
    return path


def walk_swing(BG):
    """Arm swing from the legs (opposite arm to leg, ~+-12 deg at the shoulder; the elbow bends a little more as the arm
    comes forward). Returns ((shoulder deg, elbow deg) near, far); positive = forward."""
    from . import body as B
    out = []
    for i in (0, 1):
        p = BG.get('phase')
        if p is None: out.append((0.0, 0.0)); continue
        th = B.angles(p + (.5 if i == 0 else 0.0), BG.get('amp', 1.0))[0]  # the OTHER leg drives this arm
        sw = .55 * (th - 9.0) * BG.get('ramp', 1.0)
        out.append((sw, (8.0 + .6 * max(0.0, sw)) * BG.get('ramp', 1.0)))
    return out


def _rot_arm(arm, sh_deg, el_deg):
    if arm is None or (not sh_deg and not el_deg): return arm
    s0, el, hd, hs_, wr_ = arm
    def rot(p, o, d):
        r = math.radians(-d); cr, sr = math.cos(r), math.sin(r); x, y = p[0] - o[0], p[1] - o[1]
        return (o[0] + x * cr - y * sr, o[1] + x * sr + y * cr)
    el2 = rot(el, s0, sh_deg); hd2 = rot(hd, s0, sh_deg); hd2 = rot(hd2, el2, el_deg)
    return (s0, el2, hd2, hs_, wr_)


def _proj_arm(arm, sh_deg, el_deg, k):
    """9. 12.: _rot_arm seen at body angle (k = |sin|): forward offsets x k, heights as rotated. From the front / back the
    forearm swings toward the camera / away, so the hand rises (2x the elbow bend reads: the forearm is shortened)."""
    if arm is None or (not sh_deg and not el_deg): return arm
    k1 = 1.0 - k; r = _rot_arm(arm, sh_deg, el_deg * (1.0 + 1.5 * k1)); s0, el0, hd0 = arm[0], arm[1], arm[2]
    el = (el0[0] + (r[1][0] - el0[0]) * k, r[1][1]); hd = (hd0[0] + (r[2][0] - hd0[0]) * k, r[2][1])
    if k1 > .01:  # a forward-swinging hand also comes in toward the body's middle line
        inw = .22 * max(0.0, math.hypot(r[2][0] - hd0[0], r[2][1] - hd0[1])) * k1 * (1.0 if sh_deg > 0 else .3)
        hd = (hd[0] - math.copysign(min(inw, abs(hd[0]) * .5), hd[0]), hd[1])
    return (s0, el, hd, arm[3], arm[4])


def _fk_real(sh, el0, hd0, U, F):
    """7. 12.: the pose's joint ANGLES (old rig: shoulder -> elbow, elbow -> hand directions) with real bone lengths
    (upper arm U, forearm F). The old table's own lengths vary from pose to pose; the real arm doesn't."""
    def nd(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1e-6; return dx / L, dy / L
    u = nd(sh, el0); el = (sh[0] + u[0] * U, sh[1] + u[1] * U)
    f = nd(el0, hd0); return el, (el[0] + f[0] * F, el[1] + f[1] * F)


DRAWN = {}  # 12. 12.: id(cast look) -> {'face': mouth / ear points in the caller's coordinates, 'body': angle} of the last draw_spec
CARRY_HANDS = {}  # 11. 12.: id(cast look) -> (x out from the middle, y) body-local wrist target while carrying a child (engine/carry.py)
HOLD_AT = {  # 7. 12.: wrist targets for carrying poses, units from the shoulder: (forward, down, toward the middle of the body)
    'hold': (230.0, 430.0, 120.0),   # a box carried on both forearms in front of the belly
    'read': (300.0, 300.0, 70.0),    # a letter held up in front of the chest to read
    'snack_chest': (260.0, 260.0, 90.0),  # flowers, a thermos, a radio held in front of the chest (not in front of the face)
}
SNACK_STAND = (200.0, 190.0, 80.0)  # 11. 12. (W4.1): a snack held up standing - in front of the chest, below the chin
TALK_AT = {  # 7. 12. (open point "big talk gesture in closeup"): talking gestures of a full-body character, units from the
    # shoulder: ((elbow out, elbow down), (wrist out, wrist down)); out = away from the body's middle (the 3/4 near arm: toward the
    # camera side). The old rig's poses lift the hand above the shoulder - on real-length arms that read as hailing a taxi.
    # Here the elbow stays near the waist and the forearm does the talking. RM_CHARGEST_OLD=1 = the old reach.
    'present': ((70.0, 280.0), (290.0, 250.0)),   # forearm out to the side at the waist, palm up (also the per-phrase talk gesture)
    'gesture': ((50.0, 270.0), (150.0, 70.0)),    # explain: the hand comes up in front of the chest
    'shrug':   ((80.0, 250.0), (270.0, 200.0)),   # both forearms out, elbows in
}
SEAT_AT = {  # 8. 12. (open point "cup / hands_folded raise the arms"): seated table poses of a full-body character, units from
    # the shoulder, ((elbow, elbow down), (wrist, wrist down)) for the FRONT view (x = out, away from the body's middle; negative =
    # toward the middle; drawn as given - foreshortened) and for PROFILE (x = forward; real bone lengths by IK), blended by the
    # body angle. The old rig's table sat at its shoulders
    # (short torso), so its table poses mapped onto a real-length arm lifted the hands above the shoulder (a shrug / a wave).
    # Here the elbow hangs near the waist and the forearm lies forward on the table top (elbow height). RM_CHARSEAT_OLD=1 = old.
    'table':      (((34.0, 286.0), (-40.0, 300.0)), ((34.0, 300.0), (262.0, 328.0))),   # (8. 12.: profile hands down onto the table top - they floated ~25 px above it)
    'folded':     (((30.0, 286.0), (-96.0, 294.0)), ((30.0, 300.0), (250.0, 322.0))),   # wrists meet in front of the body
    'cup':        (((40.0, 284.0), (-10.0, 222.0)), ((46.0, 298.0), (246.0, 262.0))),   # the mug held just above the table
    'sip':        (((40.0, 120.0), (-40.0, -85.0)), ((150.0, 200.0), (140.0, -85.0))),  # the mug up at the mouth (from 'cup')
    'reach_table': (((50.0, 276.0), (60.0, 360.0)), ((80.0, 280.0), (400.0, 326.0))),  # the arm out along the table (pat, hand out)
    'reach_table_low': (((50.0, 280.0), (60.0, 366.0)), ((80.0, 286.0), (400.0, 336.0))),
    'bars':       (((130.0, 210.0), (206.0, 305.0)), ((34.0, 300.0), (262.0, 328.0))),  # 12. 12.: motorcycle grips - from the front out past the shoulders at chest height
}
ELBOW_DOWN = {'chin', 'mouth', 'ear'}  # 15. 12.: 'ear' = a telephone receiver held at the ear (kit pose phone)
_EARX = ELBOW_DOWN  # 9. 12.: the thinking hand under the chin, elbow down in front of the body (charfmt real-length arms, near arm)
CHIN_WRIST = (10.0, 95.0)  # 9. 12.: wrist from the chin point (a little forward, a fist below)
MOUTH_WRIST = (20.0, 85.0)  # 9. 12.: wrist from the mouth (the palm over the lips)
FACE_AT = {'head': (55.0, 115.0), 'cheek': (58.0, 185.0), 'cheek_lean': (45.0, 195.0)}  # 10. 12. (audit 4a stills): wrist (out
# from the chin line toward this arm's side, down from the head centre) for the hand on the temple / cheek. The old rig's reach
# scaled to real arm lengths threw both arms over the head (stressed, head_in_hands read as "hands up") and the lean elbow out of
# the frame; now the elbow hangs in front of the body and the forearm comes up to the face. RM_FACEPOSE_OLD=1 = the old reach
CONTACT = {'ear', 'chin', 'cheek', 'cheek_lean', 'mouth', 'head', 'hair', 'hat', 'chest', 'belly', 'hip', 'cross', 'wring', 'wring2', 'lapc', 'snack'}


def _ik2(sh, el0, hd0, U, F, keep=0.0):
    """7. 12.: real bone lengths. The pose gives the hand direction, how straight the arm is (reach / its own arm length)
    and the side the elbow bends to; the upper arm (U) and forearm (F) keep their measured lengths (2-bone IK)."""
    dx, dy = hd0[0] - sh[0], hd0[1] - sh[1]; D = math.hypot(dx, dy) or 1e-6; ux, uy = dx / D, dy / D
    L0 = math.hypot(el0[0] - sh[0], el0[1] - sh[1]) + math.hypot(hd0[0] - el0[0], hd0[1] - el0[1])
    D = D * keep + (U + F) * D / max(L0, 1e-6) * (1 - keep)  # the pose's straightness (reach / its own arm length) on the real arm
    D = min(U + F - 1e-3, max(abs(U - F) + 1e-3, D))
    a = (U * U - F * F + D * D) / (2 * D); hgt = math.sqrt(max(0.0, U * U - a * a))
    side = max(-1.0, min(1.0, (ux * (el0[1] - sh[1]) - uy * (el0[0] - sh[0])) / (.12 * max(L0, 1e-6))))  # bend toward the pose's elbow; continuous, so a blend that swaps the side passes through a straight arm instead of snapping
    px_, py_ = -uy * side, ux * side
    el = (sh[0] + ux * a + px_ * hgt, sh[1] + uy * a + py_ * hgt)
    return el, (sh[0] + ux * D, sh[1] + uy * D)


def arms_local(ch, arms, face, shoulders_up=0.0, spec=None, ang=None):
    """kit arm poses (names or ('from', 'to', k) blends, exactly what the old adult rig got) -> (arm_near, arm_far) in
    character-local units. Same mapping as views.arm_list for the adult rig (x * .85, below the shoulder x2.1, above x1.75),
    vectors from the rig shoulder scaled by head height (rig head -> HEAD_H) and hung on the character's shoulders."""
    from . import kit
    A = ch.get('arm') or {}
    if not arms or not A: return None, None
    hs, _dh, _L = kit.rig_geo(dict(spec or {}, rig='adult')); k = HEAD_H / (2 * kit.HEAD_R * hs * kit.HEGG * 1.16) * float(A.get('k', 1.0))  # 'k': the character's arm length vs the old rig
    sy0 = kit.SHOULDER[1]; sx0 = kit.SHOULDER[0] * .85; fd, fu = 2.1, kit.ARMUP * 1.25; XK = [1.0]
    def pure(a, sh, far=False):  # one pose name -> (shoulder, elbow, wrist); the far arm already mirrored (8. 12.)
        r = _pure(a, sh, far)
        if r is None or not far or r[3]: return None if r is None else r[:3]
        (sx, sy), e, h, _s = r
        f_ = MF[0]
        if NS < 0 and isinstance(a, str) and a not in CONTACT and not kit._downish(a) and os.environ.get('RM_CHARSIDE_OLD') != '1':
            # 8. 12.: a reach / gesture of the near arm (-x shoulder) turns toward the way the body faces from ~3/4 on (a point,
            # a wave, a reach go to the listener, not back over the near shoulder); a hand on the body and a hanging arm stay
            g_ = min(1.0, abs(ang or 0.0) / 45.0); g_ = g_ * g_ * (3 - 2 * g_); f_ = max(f_, 2 * g_ - 1.0)
        return (sx, sy), (sx + (e[0] - sx) * f_, e[1]), (sx + (h[0] - sx) * f_, h[1])
    def _pure(a, sh, far):
        try: e, h, _show = kit._arm(a, kit.ARM_V3)
        except (KeyError, TypeError, ValueError): return None
        def mp(p_, up): return ((sx0 - p_[0] * .85) * k * XK[0], ((p_[1] - sy0) * (fd if p_[1] > sy0 else fu) - up) * k)
        sx, sy = sh[0], sh[1] - shoulders_up * k
        if a in TALK_AT and A.get('upper') and A.get('fore') and os.environ.get('RM_CHARGEST_OLD') != '1':
            (ex_, ey_), (wx_, wy_) = TALK_AT[a]; ka_ = float(A.get('k', 1.0))
            if far and NS < 0:  # 8. 12.: the near arm (-x shoulder) gestures toward the way the body faces once it turns: out to
                # the side from the front, forward (+x, toward the listener) from ~3/4 on - not back over the near shoulder
                g_ = min(1.0, abs(ang or 0.0) / 45.0); g_ = g_ * g_ * (3 - 2 * g_); q_ = 2 * g_ - 1.0
                el, hd = _ik2((sx, sy), (sx + q_ * ex_ * ka_, sy + ey_ * ka_), (sx + q_ * wx_ * ka_, sy + wy_ * ka_), float(A['upper']), float(A['fore']), keep=1.0)
                return (sx, sy), el, hd, True
            el, hd = _ik2((sx, sy), (sx + ex_ * ka_ * XK[0], sy + ey_ * ka_), (sx + wx_ * ka_ * XK[0], sy + wy_ * ka_), float(A['upper']), float(A['fore']), keep=1.0)
            return (sx, sy), el, hd, False
        if a in SEAT_AT and A.get('upper') and A.get('fore') and os.environ.get('RM_CHARSEAT_OLD') != '1':
            ka_ = float(A.get('k', 1.0)); w_ = min(1.0, abs(ang or 0.0) / 75.0)  # 0 = front .. 1 = profile (58 deg, the seated face 1, ~.8)
            (fe, fh), (pe, ph) = SEAT_AT[a]; so_ = -1.0 if far else 1.0  # out goes the other way on the far arm, forward doesn't
            def fr(p_): return (so_ * p_[0] * (HW[0] / 120.0 if p_[0] < 0 else 1.0) * ka_, p_[1] * ka_)  # toward the middle: as far as this body's half shoulder width
            # front: the drawn points as authored (the arm comes at the camera, so its bones are foreshortened); profile: the
            # real bone lengths (2-bone IK on the fixed profile targets, so the bend side never flips); blended by the body angle
            (fex, fey), (fhx, fhy) = fr(fe), fr(fh)
            pel, phd = _ik2((0.0, 0.0), (pe[0] * ka_, pe[1] * ka_), (ph[0] * ka_, ph[1] * ka_), float(A['upper']), float(A['fore']), keep=1.0)
            el = (sx + fex + (pel[0] - fex) * w_, sy + fey + (pel[1] - fey) * w_)
            hd = (sx + fhx + (phd[0] - fhx) * w_, sy + fhy + (phd[1] - fhy) * w_)
            return (sx, sy), el, hd, True
            return (sx, sy), el, hd, True
        if a in FACE_AT and A.get('upper') and A.get('fore') and os.environ.get('RM_FACEPOSE_OLD') != '1':
            ag_ = min(90.0, abs(ang or 35.0)); f0_ = min(1.0, ag_ / 35.0); f1_ = max(0.0, (ag_ - 35.0) / 55.0)
            cx_ = 14.0 + 6.0 * f0_ + 56.0 * f1_; ox_, oy_ = FACE_AT[a]; sd_ = 1.0 if sx > cx_ else -1.0
            hd = (cx_ + sd_ * ox_ * (1.0 - .5 * f1_), oy_ - shoulders_up * k)
            # the real bones cannot fold this short (wrist ~70 units from the shoulder = upper - fore: the IK laid the arm flat
            # across the face); the upper arm comes forward at the camera, so it is drawn foreshortened, as SEAT_AT does
            el = (sx + (hd[0] - sx) * .3, sy + 175.0)
            return (sx, sy), el, hd, True  # absolute (the face is where it is), like the chin
        ev, hv = mp(e, shoulders_up), mp(h, shoulders_up * .6)
        el, hd = (sx + ev[0], sy + ev[1]), (sx + hv[0], sy + hv[1])
        if A.get('upper') and A.get('fore'):
            w_ = 1.0 if a in CONTACT else 0.0  # a hand ON the body / face reaches that spot (head-scaled), not the pose's reach
            kc_ = 1.0 + (1.0 / float(A.get('k', 1.0)) - 1.0) * w_
            el, hd = (sx + (el[0] - sx) * kc_, sy + (el[1] - sy) * kc_), (sx + (hd[0] - sx) * kc_, sy + (hd[1] - sy) * kc_)
            if a in ELBOW_DOWN and os.environ.get('RM_CHINPOSE_OLD') != '1':  # 9. 12. (real VO test, 10 s): with real arm
                # lengths the hand at the chin left the elbow up and out to the side and the fist ended at the eye (read as rubbing the
                # eye / a punch). The thinking pose: the wrist just under the chin (the file's chin point for this angle), the elbow
                # down in front of the body, the forearm coming up to the chin
                ag_ = min(90.0, abs(ang or 35.0)); f0_ = min(1.0, ag_ / 35.0); f1_ = max(0.0, (ag_ - 35.0) / 55.0)
                if a == 'mouth': cx_, cy_, (ox_, oy_) = 16.0 * f0_ + 42.0 * f1_, 78.0, MOUTH_WRIST  # the yawn: a hand over the mouth
                elif a == 'ear': cx_, cy_, (ox_, oy_) = 2.0 + 6.0 * f0_ + 14.0 * f1_, 62.0, (6.0, 100.0)  # 15. 12.: the fist at the ear, the receiver in it
                else: cx_, cy_, (ox_, oy_) = 14.0 + 6.0 * f0_ + 56.0 * f1_, 125.0 - 15.0 * f1_, CHIN_WRIST  # (profile: the fist forward under the chin, not at the throat)
                hd = (cx_ + ox_, cy_ + oy_ - shoulders_up * k); el = (sx, sy + 400.0)
                el, hd = _ik2((sx, sy), el, hd, float(A['upper']), float(A['fore']), keep=1.0)
                if a == 'chin' and f1_ > 0 and os.environ.get('RM_CHINPROF_OLD') != '1':  # 10. 12.: toward the profile the wrist
                    # is so close to the shoulder that the IK could only fold the forearm back onto the upper arm: the elbow stuck out
                    # forward at shoulder height and the fist pointed back into the throat. Profile: the upper arm hangs 40 deg
                    # forward, the forearm points from the elbow straight at the chin and the fist (about 100 units past the wrist)
                    # ends under it - the thinker's pose
                    U_, F_ = float(A['upper']), float(A['fore']); ex_, ey_ = sx + U_ * math.sin(math.radians(40)), sy + U_ * math.cos(math.radians(40))
                    chx_, chy_ = cx_ - 16.0, cy_ + 10.0 - shoulders_up * k; dx_, dy_ = chx_ - ex_, chy_ - ey_; L_ = math.hypot(dx_, dy_) or 1.0
                    hp_ = (ex_ + dx_ / L_ * min(F_, L_ - 60.0), ey_ + dy_ / L_ * min(F_, L_ - 60.0))
                    w_ = _sm(f1_ / .6)
                    el = (el[0] + (ex_ - el[0]) * w_, el[1] + (ey_ - el[1]) * w_); hd = (hd[0] + (hp_[0] - hd[0]) * w_, hd[1] + (hp_[1] - hd[1]) * w_)
                return (sx, sy), el, hd, True  # absolute (the chin is where it is): not mirrored for the far / -x shoulder
            if w_:  # the old rig's hand point is the middle of the hand: the wrist stops short of it by half a fist
                dx_, dy_ = hd[0] - el[0], hd[1] - el[1]; L_ = math.hypot(dx_, dy_) or 1.0; c_ = float(A.get('hand_mid', 70))
                hd = (hd[0] - dx_ / L_ * c_, hd[1] - dy_ / L_ * c_)
            el, hd = _ik2((sx, sy), el, hd, float(A['upper']), float(A['fore']), keep=w_)
        return (sx, sy), el, hd, False
    def one(a, sh, far=False):
        if isinstance(a, str) and a in HOLD_AT and a not in kit.ARM: a = 'down'  # charfmt-only carrying poses: retargeted in draw_spec
        hs_ = str(kit.hand_shape(a)); wr_ = kit.WRIST.get(hs_, 0.0)
        if isinstance(a, tuple) and len(a) == 3 and os.environ.get('RM_WRISTBLEND_OLD') != '1':  # 10. 12. (audit 4a, closeup jumps 3.2 %):
            # the wrist bend switched in one frame at k = .5 with the hand shape (flat 0 deg -> relaxed 10 deg); now it bends over the move
            k_ = max(0.0, min(1.0, float(a[2]))); wr_ = kit.WRIST.get(str(kit._hs_of(a[0])), 0.0) * (1 - k_) + kit.WRIST.get(str(kit._hs_of(a[1])), 0.0) * k_
            hs0_ = kit.hand_shape(a)
            if getattr(hs0_, 'mix', None): hs_ = hs0_  # and the hand outline morphs from one shape to the other (_draw_hand)
        if isinstance(a, str) or not (A.get('upper') and A.get('fore')):
            if isinstance(a, str): r = pure(a, sh, far)
            else:  # no real lengths: the old blend of the joint positions
                try: e, h, _show = kit._arm(a, kit.ARM_V3)
                except (KeyError, TypeError, ValueError): return None
                r = None
            return None if r is None else (r[0], r[1], r[2], hs_, wr_)
        # 7. 12.: a blend ('from', 'to', k) turns the BONES (angles), with the old timing: the elbow leads, the hand follows
        # and settles (kit._arm). Blending hand positions swept a long real arm through the shoulder (the elbow flipped).
        st_ = (any(isinstance(q, str) and q in SEAT_AT for q in a[:2]) and os.environ.get('RM_CHARSEAT_OLD') != '1') or (far and NS < 0)
        st_ = st_ or (any(isinstance(q, str) and q in FACE_AT for q in a[:2]) and os.environ.get('RM_FACEPOSE_OLD') != '1')  # 10. 12.: the
        # face poses are drawn foreshortened, so the move to and from them blends the drawn bone lengths (real lengths jumped at the end)
        ra, rb = pure(a[0], sh, far and st_), pure(a[1], sh, far and st_)  # 8. 12.: a blend with a seated table pose works on the mirrored far arm (its forward stays forward); any other blend as before (mirrored after)
        if ra is None or rb is None: return None
        k0 = float(a[2])
        if os.environ.get('RM_GESTSPEED_OLD') == '1': ke = kit.back(min(1.0, k0 * 1.3), 1.6); kh = kit.back(max(0.0, (k0 - .12) / .88), 1.6)
        else:  # 9. 12. (real VO test, closeup): the old rig's overshoot curve on top of the caller's already eased k turned the
            # forearm 31-41 deg per frame (a whole real-length forearm popped into a closeup in one frame). Smoothstep on the
            # bones, the elbow still leads and the hand follows; at most ~13 deg per frame with the 0.6 s talk gesture
            ke = _sm(min(1.0, k0 * 1.25)); kh = _sm(max(0.0, (k0 - .1) / .9))
        if any(isinstance(q, str) and q in FACE_AT for q in a[:2]) and os.environ.get('RM_FACEPOSE_OLD') != '1':
            # 10. 12.: to and from the face the forearm turns ~180 deg; turning the bones swung the hand out and back in the last
            # frames (2.2 % jump). The drawn joints travel straight instead (the arm is foreshortened toward the camera anyway)
            L_ = lambda p, q, u: (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)
            return (ra[0], L_(ra[1], rb[1], ke), L_(ra[2], rb[2], kh), hs_, wr_)
        def ang(p, q): return math.atan2(q[1] - p[1], q[0] - p[0])
        def mix(x, y, u): d = (y - x + math.pi) % (2 * math.pi) - math.pi; return x + d * u
        tu = mix(ang(ra[0], ra[1]), ang(rb[0], rb[1]), ke); tf = mix(ang(ra[1], ra[2]), ang(rb[1], rb[2]), kh)
        def bn(p, q): return math.hypot(q[0] - p[0], q[1] - p[1])
        if st_: U = bn(ra[0], ra[1]) + (bn(rb[0], rb[1]) - bn(ra[0], ra[1])) * ke; F = bn(ra[1], ra[2]) + (bn(rb[1], rb[2]) - bn(ra[1], ra[2])) * kh  # the drawn lengths (foreshortened front view)
        else: U, F = float(A['upper']), float(A['fore'])
        s0 = ra[0]
        el = (s0[0] + U * math.cos(tu), s0[1] + U * math.sin(tu)); hd = (el[0] + F * math.cos(tf), el[1] + F * math.sin(tf))
        if far and not st_: el, hd = (s0[0] + (el[0] - s0[0]) * MF[0], el[1]), (s0[0] + (hd[0] - s0[0]) * MF[0], hd[1])
        return (s0, el, hd, hs_, wr_)
    ai_near, ai_far = (1, 0) if face >= 0 else (0, 1)
    shn, shf = A.get('near', [160, 200]), A.get('far', [-150, 190]); mf = -1.0; MF = [-1.0]
    HW = [max(40.0, (shn[0] - shf[0]) / 2.0)]  # half shoulder width (SEAT_AT hands meeting in the middle)
    if ang is not None and abs(ang) > 35.0 and os.environ.get('RM_CHARSHOULDER_OLD') != '1':
        # 7. 12.: past 3/4 the shoulders turn with the body (x = forward * sin + side * cos; the file's 35 deg shoulders give
        # side 158, forward ~19): in profile both hang at the side seam instead of sticking out front and back. The far arm
        # stops mirroring the near one: in profile 'forward' is forward for both arms.
        a_ = math.radians(abs(ang)); c35, s35 = math.cos(math.radians(35)), math.sin(math.radians(35))
        L_ = (shn[0] - shf[0]) / (2 * c35); Xn = (shn[0] - L_ * c35) / s35; Xf = (shf[0] + L_ * c35) / s35
        shn = [Xn * math.sin(a_) + L_ * math.cos(a_), shn[1]]; shf = [Xf * math.sin(a_) - L_ * math.cos(a_), shf[1]]
        u_ = min(1.0, (abs(ang) - 35.0) / 55.0); mf = -math.cos(math.pi * u_)
        MF[0] = mf; XK[0] = 1.0 - .8 * u_  # the front pose's outward reach turns into forward reach, about half of it (old rig: (|x| - 50) * .9)
    if NS < 0:  # 8. 12.: the near pose on the -x shoulder (mirrored mapping), the far pose on +x
        near = one(arms[ai_near], shf, far=True); far = one(arms[ai_far], shn)
        return near, far
    near = one(arms[ai_near], shn)
    far = one(arms[ai_far], shf, far=True)  # the far arm hangs on the far shoulder and reaches the other way (mirror of the near mapping, done per pose in pure since 8. 12.: the seated table poses reach forward with both arms)
    return near, far


def _eye(c, ch, x, y, sx, gaze, blink, K):
    if sx < .05: return
    e = ch.get('eye', {})
    shape = e.get('shape', [[-24, -3], [-12, -8], [13, -5], [23, 0], [5, 6], [-13, 4]])
    ex_, ey_ = 1.0 + .4 * CHILD_FACE[0], 1.0 + 1.6 * CHILD_FACE[0]  # 11. 12.: a child's eyes are rounder (head_k 1.25 -> x1.1 wide, x1.4 tall)
    ch_eye_ = CHILD_FACE[0] > 0 and os.environ.get('RM_CHILDEYE_OLD') != '1'
    if ch_eye_:  # 19. 12. (tester tom-ella): at head_k 1.6 the six-point eye x1.96 wide-and-tall read as spectacles; a child gets a
        ex_ = .82  # near-round oval (narrower than the adult eye, as tall as before) with a bigger pupil
        pk_ = 1.0 + 1.2 * CHILD_FACE[0]
    else: pk_ = 1.0
    if FACE_AX[0] and not FACE_OFF:  # 13. 12.: face axes eye_size, lid_heavy (heavy lids flatten the eye from above)
        es_ = float(FACE_AX[0].get('eye_size', 1.0)); ex_ *= es_; ey_ *= es_ * (1.0 - .35 * float(FACE_AX[0].get('lid_heavy', 0.0)))
    E_ = EXPR[0]; gy_ = 0.0
    if E_:  # 18. 12.: expression - eye size, lids opened past the rest (negative), gaze
        ex_ *= E_['eye_size']; ey_ *= E_['eye_size'] * (1.0 + .45 * max(0.0, -E_['lid_top']) + .3 * max(0.0, -E_['lid_bottom']))
        gaze = gaze + E_['gaze'] * .6; gy_ = E_['gaze_y'] * .6
    c.save(); c.translate(x, y); c.scale(sx * ex_, max(.04, blink) * ey_)
    path = _path(shape, True)
    if ch_eye_:
        x0_, x1_ = min(q[0] for q in shape), max(q[0] for q in shape); y0_, y1_ = min(q[1] for q in shape), max(q[1] for q in shape)
        path = skia.Path(); path.addOval(skia.Rect(x0_ + 2, y0_, x1_ - 2, y1_))
    c.drawPath(path, _paint(ch['_col'][e.get('white', 'W')]))
    if not E_: c.drawPath(path, _paint(K, e.get('ink', 2)))  # as before (no expression): the ink under the pupil
    c.save(); c.clipPath(path, doAntiAlias=True)
    c.drawCircle(gaze, gy_, e.get('pupil', 6) * pk_, _paint(K))
    c.drawCircle(gaze + 2 * pk_, gy_ - 2 * pk_, 1 * pk_, _paint(ch['_col'][e.get('white', 'W')]))
    if E_ and (E_['lid_top'] > .01 or E_['lid_bottom'] > .01):  # the lids close from each edge (skin over the eye, a lid line)
        y0_ = min(q[1] for q in shape); y1_ = max(q[1] for q in shape); h_ = y1_ - y0_; sk_ = _paint(ch['_col'].get('F', ch['_col'][e.get('white', 'W')]))
        lt_, lb_ = max(0.0, E_['lid_top']), max(0.0, E_['lid_bottom'])
        if lt_ > .01:
            yt_ = y0_ + h_ * min(.97, lt_); c.drawRect(skia.Rect(-40, y0_ - 4, 40, yt_), sk_)
            c.drawLine(-40, yt_, 40, yt_, _paint(K, e.get('ink', 2)))
        if lb_ > .01:
            yb_ = y1_ - h_ * min(.97 - lt_, lb_); c.drawRect(skia.Rect(-40, yb_, 40, y1_ + 4), sk_)
    c.restore()
    if E_: c.drawPath(path, _paint(K, e.get('ink', 2)))  # with the lids: the eye outline on top of them
    c.restore()


# ---------- engine bridge (cast field "char", 7. 12.) ----------
_REC = [None]      # 7. 12.: while draw_spec runs: {'inv': parent matrix inverse, 'hands': [...]}
HANDS = {}         # id(cast look) -> the hands of its last drawing (held things go there: shots.hand_world*)
HANDS_TOK = {}     # 9. 12.: id(cast look) -> TOK of that drawing
TOK = [None]       # 9. 12.: (id(actor), t) while shots.Actor.draw runs - hands are read only from the same actor's drawing at the same t
FACE = {}          # 11. 12.: id(cast look) -> {'mouth': (x, y), 'ear': (x, y)} of its last mocap drawing (caller's coordinates)
_CACHE = {}
HEAD_H = 234.0   # muz_a head: top -110 .. chin 124 (local px); head centre at local y 7
HEAD_CY_LOCAL = 7.0
_WARNED = set()
KNEE_LOG = None  # selftest: list -> every drawn full-body leg (hip, knee, ankle) is appended here


def hand_at(look, side=None, near=None):
    """7. 12.: where the charfmt figure's hand was drawn (caller's coordinates): side = arms index 0 / 1, or near=True."""
    hs = HANDS.get(id(look))
    if not hs: return None
    import os
    if TOK[0] is not None and HANDS_TOK.get(id(look)) != TOK[0] and os.environ.get("RM_HANDPURE_OLD") != "1":
        # 9. 12.: not drawn yet in this frame (or drawn by another actor / at another t): the caller falls back to the rig mapping
        if ('stale', id(look)) not in _WARNED:
            _WARNED.add(('stale', id(look))); print("charfmt: hand read before the figure was drawn (rig mapping used):", look.get('char'))
        return None
    if TOK[0] is None and HANDS_TOK.get(id(look)) is not None and os.environ.get("RM_HANDPURE_OLD") != "1": return None
    for h in hs:
        if (side is not None and h['idx'] == side) or (near is not None and h['near'] == near): return h['pos']
    return None


def hand_dir(look, near):
    """14. 12.: forearm direction (caller's coordinates, ~100 px long) of the hand hand_at(look, near=near) returns, or None."""
    if hand_at(look, near=near) is None: return None
    for h in HANDS.get(id(look)) or ():
        if h['near'] == near: return h.get('dir')
    return None


def redraw_hand(c, hx, hy):
    """7. 12.: kit._hand drawn for a held thing (a fist over a stick or a snack) -> the charfmt figure's own hand nearest to
    that point, drawn again on top of the thing (same place and shape as in the figure). True when done."""
    from . import kit
    hs = kit._CHARHAND[0]
    if not hs: return False
    d = c.getTotalMatrix().mapXY(hx, hy)
    h = min(hs, key=lambda q: (q['dev'][0] - d.x()) ** 2 + (q['dev'][1] - d.y()) ** 2)
    if (h['dev'][0] - d.x()) ** 2 + (h['dev'][1] - d.y()) ** 2 > 250.0 ** 2: return False
    c.save(); c.setMatrix(h['mat']); _draw_hand(c, h['ch'], *h['args'], record=False); c.restore()
    return True


def resolve(name):
    import os
    if name.endswith('.json') and os.path.exists(name): return name
    return os.path.join(os.path.dirname(__file__), 'data', 'chars', name + ('' if name.endswith('.json') else '.json'))


def get(name, coat=None, colors=None, hairdo=None, beard=None, hat=None, face_id=None):
    """coat (10. 12.): a preset from data/coats.json laid over the char (palette, coat length / cut, details); None = the
    char file's own "coat" (if any). RM_COATDET_OLD=1 = no presets, no details (the char file as it is).
    colors (8. 12.): the cast's own colours over the preset - see _apply_colors.
    hairdo / beard (8. 12. 2026): presets from data/hairs.json (engine/hair3d.py) - see _apply_hair."""
    if os.environ.get('RM_HAIRDO_OLD') == '1': hairdo = beard = None
    if os.environ.get('RM_CHARHAT_OLD') == '1' or not isinstance(hat, str) or hat not in hair3d.data().get('hat', {}) or hat.startswith('_'): hat = None
    if FACE_OFF or not isinstance(face_id, str) or face_id not in faces(): face_id = None  # 13. 12.: cast face_id (data/faces.json)
    key = (name, coat, json.dumps(colors, sort_keys=True) if colors else None) + ((hairdo, beard) if (hairdo or beard) else ()) + ((hat,) if hat else ()) + ((face_id,) if face_id else ())
    if key not in _CACHE:
        raw = json.load(open(resolve(name)))
        cn = coat or raw.get('coat')
        if cn and os.environ.get('RM_COATDET_OLD') != '1':
            raw = _apply_coat(raw, cn)
        if hairdo or beard:
            raw = _apply_hair(raw, hairdo, beard)
        if hat:  # 12. 12. 2026 (Hranice cast): a hat from data/hairs.json "hat", drawn by hair3d.hat; colors.hat / hat2 recolour it
            raw = json.loads(json.dumps(raw)); T_ = hair3d.data()['hat'][hat]; raw['_hat'] = T_
            raw['palette']['Ht'] = T_.get('col', '#5a5650'); raw['palette']['Ht2'] = T_.get('col2', '#3a3a30')
            CP_ = (raw.get('_coat') or {}).get('cap') if _tunic(raw.get('_coat')) else None
            if isinstance(CP_, dict):  # 18. 12. (petrov83): the uniform's own cap - crown and band colours (Ht3 = band) from uniforms.json
                if CP_.get('crown_colour'): raw['palette']['Ht'] = CP_['crown_colour']
                if CP_.get('band_colour'): raw['palette']['Ht3'] = CP_['band_colour']
                if CP_.get('piping') and CP_.get('piping') != CP_.get('crown_colour'): raw['palette']['Ht4'] = CP_['piping']  # piping round the crown
        if colors and os.environ.get('RM_CASTCOL_OLD') != '1':
            raw = _apply_colors(raw, colors)
        if face_id:
            raw = json.loads(json.dumps(raw)); raw['_face'] = _face_gain(faces()[face_id], float(faces().get('_gain', 1.0)))
            st_ = faces()[face_id].get('_style') or {}
            if st_.get('glasses') and os.environ.get('RM_GLASSES_OLD') != '1':  # 18. 12. (petrov83, Astra's faces): spectacles from the face preset
                raw['_glasses'] = {'shape': st_.get('glasses_shape', 'round'), 'col': st_.get('glasses_color', '#1d1f24')}
        _CACHE[key] = load(raw)
    return _CACHE[key]


def _mul(hx, k):
    """#rrggbb times k per channel (k < 1 darker; k > 1 lighter, clamped)."""
    h_ = hx.lstrip('#'); return '#' + ''.join('%02x' % max(0, min(255, int(round(int(h_[i:i + 2], 16) * k)))) for i in (0, 2, 4))


CAST_COLORS = ('cloth', 'skirt', 'hair', 'legs', 'shoes', 'buttons', 'belt', 'scarf', 'apron', 'fur', 'beard', 'hat', 'hat2')


def _hair_tones(P, v):
    """Hd (hair), Hs (sheen), Hd2 (curl marks) from one hair colour."""
    P['Hd'] = v; dark_ = sum(int(v.lstrip('#')[j:j + 2], 16) for j in (0, 2, 4)) < 150
    P['Hs'] = '#5a606c' if dark_ else _mul(v, 1.35)
    P['Hd2'] = _mul(v, 2.2) if dark_ else _mul(v, .62)


def _apply_hair(raw, hairdo, beard):
    """8. 12. 2026 (user: several hairstyles for men and women, a beard; turning and the back view must not break):
    cast "hairdo" = a hairstyle from data/hairs.json drawn by engine/hair3d.py in place of the char's own hair (the hair,
    its sheen and the bun are hidden; the head's top becomes the skull's ellipse); "beard" = a beard cut from the head
    drawing. Colours: Hd from the char's hair (cast colors.hair changes it), Bd = beard (hair colour, the preset's own
    colour for stubble, or colors.beard). Unknown names: a warning, drawn without."""
    from . import hair3d
    raw = json.loads(json.dumps(raw)); P = raw['palette']; parts = {q['id']: q for q in raw['parts']}
    hf_ = (parts.get('hair') or {}).get('fill') or raw.get('ink', 'K')
    _hair_tones(P, P[hf_])
    if hairdo:
        H = hair3d.data()['hair'].get(hairdo)
        if H is None: print(f"WARN: hairdo {hairdo!r} not in engine/data/hairs.json ({', '.join(hair3d.data()['hair'])}) - the char's own hair", file=sys.stderr)
        else:
            raw['_hairdo'] = H
            raw['_hide'] = sorted(set(raw.get('_hide', [])) | {'hair', 'sheen1', 'sheen2', 'bun'} | set(H.get('hide', [])))
    if beard:
        B = hair3d.data()['beard'].get(beard)
        if B is None: print(f"WARN: beard {beard!r} not in engine/data/hairs.json ({', '.join(hair3d.data()['beard'])})", file=sys.stderr)
        else: raw['_beard'] = B; P['Bd'] = B.get('color') or P['Hd']
    return raw


def _apply_colors(raw, colors):
    """8. 12. 2026 (user: one preset in many colours; two women in one scene must differ): cast "colors" = {name: "#hex"}
    laid over the char + preset. Names: cloth (the coat / dress / cardigan / blouse: O + its shade E, and the char's
    coat_tokens), skirt (a real skirt; a dress's skirt follows cloth), hair (hair, bun and their sheen; a hair drawn in the
    ink colour gets its own token), legs (stockings / trousers, far leg darker), shoes, buttons, belt, scarf (headscarf, Sc +
    Sc2), apron (Ap + Ap2), fur (U + V). Shades are derived (x .72), the sheen lighter (x 1.35). A palette token name
    (e.g. "C2") sets that token directly. Unknown names: a warning, nothing else."""
    raw = json.loads(json.dumps(raw)); P = raw['palette']; G = raw.get('legs') or {}; parts = {q['id']: q for q in raw['parts']}
    for k, v in colors.items():
        try: _hex(v)
        except Exception: print(f"WARN: colors.{k}: bad colour {v!r}", file=sys.stderr); continue
        if k == 'cloth':
            pp_ = (raw.get('_coat') or {}).get('palette') or {}
            if pp_.get('L') and pp_.get('L') == pp_.get('E') and 'belt' not in colors: P['L'] = _mul(v, .72)  # a belt of the dress's own cloth follows it
            P['O'] = v; P['E'] = _mul(v, .72)
            for tc_, tk_ in (raw.get('coat_tokens') or {}).items(): P[tc_] = P[tk_]  # zena_a: the cardigan (or the preset's cloth on it)
        elif k == 'skirt':
            sk_ = G.get('skirt')
            if sk_ and not sk_.get('coat') and sk_.get('fill') not in ('O', 'E'):
                P[sk_['fill']] = v; P[sk_.get('shade', sk_['fill'])] = _mul(v, .72) if sk_.get('shade') else P[sk_['fill']]
        elif k == 'hair':
            if 'Hd' in P:  # 8. 12. 2026: a hairdo / beard from data/hairs.json
                _hair_tones(P, v)
                if raw.get('_beard') and not raw['_beard'].get('color') and 'beard' not in colors: P['Bd'] = v
            hp_ = [parts[i] for i in ('hair', 'bun') if i in parts]
            if hp_ and hp_[0].get('fill') == raw.get('ink', 'K'):
                for q in hp_: q['fill'] = 'Hx'
            for q in hp_:
                P[q['fill']] = v
            for i in ('sheen1', 'sheen2'):
                if i in parts and parts[i].get('fill'):
                    if parts[i]['fill'] in ('G', 'D', 'W'): parts[i]['fill'] = 'Hx2'  # muz_a: the sheen shared a general token
                    P[parts[i]['fill']] = _mul(v, 1.35) if sum(int(v.lstrip('#')[j:j + 2], 16) for j in (0, 2, 4)) > 60 else '#4a4f58'
        elif k == 'legs':
            if G.get('fill'): P[G['fill']] = v
            if G.get('fill_far'): P[G['fill_far']] = _mul(v, .87)
        elif k == 'shoes':
            if G.get('shoe'): P[G['shoe']] = v
            if G.get('shoe_sh'): P[G['shoe_sh']] = _mul(v, .78)
        elif k == 'buttons': P['N'] = v
        elif k == 'belt': P['L'] = v
        elif k == 'scarf': P['Sc'] = v; P['Sc2'] = _mul(v, .76)
        elif k == 'hat': P['Ht'] = v; P.setdefault('Ht2', _mul(v, .7))  # 12. 12. 2026: cast "hat"
        elif k == 'hat2': P['Ht2'] = v
        elif k == 'apron': P['Ap'] = v; P['Ap2'] = _mul(v, .84)
        elif k == 'fur': P['U'] = v; P['V'] = _mul(v, .7)
        elif k == 'beard': P['Bd'] = v
        elif k in P: P[k] = v
        else: print(f"WARN: colors.{k}: unknown (use {', '.join(CAST_COLORS)} or a palette token)", file=sys.stderr)
    return raw


COATS = None


def coats():
    global COATS
    if COATS is None: COATS = json.load(open(os.path.join(os.path.dirname(__file__), 'data', 'coats.json')))['coats']
    return COATS


def _apply_coat(raw, cn):
    """10. 12.: the char json with coat preset cn: palette tokens, the lower coat on / off and its length; the preset itself
    goes to ch['_coat'] for the renderer (_coat_details, trunk hem cut, quilted sleeves, fur collar).
    8. 12. 2026 (women's clothes): cn may join presets with '+' ("halenka+zastera+satek"), applied left to right; the char's
    coat_tokens (zena_a: the cardigan C / C2) take the preset's cloth O / E; a knee coat over a real skirt replaces it with
    the char's coat_lower (hem ring, len_min); "skirt": "cloth" = the skirt in the preset's cloth (dress, suit); "hide" =
    part ids not drawn (bun under a headscarf). RM_OUTFIT_OLD=1 = none of this (one preset, the old token handling)."""
    old_ = os.environ.get('RM_OUTFIT_OLD') == '1'
    if isinstance(cn, str) and '+' in cn and not old_:
        for c1 in [q.strip() for q in cn.split('+') if q.strip()]:
            prev_ = raw.get('_coat'); raw = _apply_coat(raw, c1)
            if prev_ is not None and raw.get('_coat') is not prev_:
                m_ = dict(prev_); m_.update({k: v for k, v in raw['_coat'].items() if k != 'name'}); m_['name'] = prev_.get('name', '') + '+' + raw['_coat'].get('name', c1)
                raw['_coat'] = m_
        return raw
    P = coats().get(cn) if isinstance(cn, str) else cn
    if P is None:
        print(f"WARN: coat {cn!r} not in engine/data/coats.json ({', '.join(coats())}) - drawn without", file=sys.stderr); return raw
    raw = json.loads(json.dumps(raw))
    raw['palette'].update(P.get('palette', {}))
    if not old_:
        for tc_, tk_ in (raw.get('coat_tokens') or {}).items():
            if tk_ in P.get('palette', {}): raw['palette'][tc_] = P['palette'][tk_]
        if P.get('hide'): raw['_hide'] = sorted(set(raw.get('_hide', [])) | set(P['hide']))
        if P.get('shirt'):  # 11. 12. (sako, reference muz_front): the neckline shows a shirt - its own token Sh (cast colors "Sh" changes it)
            raw['palette']['Sh'] = P['shirt']
            for q_ in raw['parts']:
                if q_['id'] == 'lapel': q_['fill'] = 'Sh'
    G = raw.get('legs')
    if G is not None:
        real_ = G.get('skirt') and not G['skirt'].get('coat')
        if P.get('lower'):
            if real_ and not old_:  # a knee coat over a skirt: the coat's own lower part (cloth O / E) on this body's hem ring
                CL_ = raw.get('coat_lower') or {}
                sk = {"fill": "O", "shade": "E", "waist": 190.0, "flare": float(CL_.get('flare', 112.0)), "flare_f": float(CL_.get('flare_f', 135.0)), "ink": 2.5}
                sk['coat'] = True; sk['len'] = max(float(P.get('len', 390.0)), float(CL_.get('len_min', 0.0))); G['skirt'] = sk
            else:
                sk = dict(G.get('skirt') or {"fill": "O", "shade": "E", "waist": 190.0, "flare": 112.0, "flare_f": 135.0, "ink": 2.5})
                sk['coat'] = True; sk['len'] = float(P.get('len', sk.get('len', 390.0))); G['skirt'] = sk
        elif (G.get('skirt') or {}).get('coat') and 'lower' in P:  # 8. 12.: an accessory preset (no 'lower': apron, headscarf) keeps the coat
            G.pop('skirt')
        elif real_ and P.get('skirt') == 'cloth' and not old_:
            G['skirt'] = dict(G['skirt'], fill='O', shade='E')
    if _tunic(P):  # 18. 12. (petrov83, his 12:43 "uniformy ať vypadají jak uniformy a ne jak kabaty"): a uniform tunic after
        # Astra's docs/astra/petrov83-cast/uniforms.json - trousers in the tunic cloth, tall boots, no jacket lapels (the
        # turn-down collar replaces them, _turn_collar). RM_TUNIC_OLD=1 = the preset read as a plain coat preset.
        pal_ = raw['palette']; O_ = pal_.get('O', '#686e4c')
        if P.get('trousers') == 'cloth': pal_['P'] = O_; pal_['Q'] = _mul(O_, .84)
        bt_ = P.get('boots')
        if bt_ and raw.get('legs') is not None:
            pal_['S'] = bt_.get('col', '#141a20'); pal_['T'] = _mul(pal_['S'], .8); raw['legs']['boot'] = float(bt_.get('top', .1))
        if (P.get('collar') or {}).get('type') == 'closed_turn_down':
            raw['_hide'] = sorted(set(raw.get('_hide', [])) | {'lapel', 'collar', 'collar2'})
        if P.get('shoes'): pal_['S'] = P['shoes']; pal_['T'] = _mul(P['shoes'], .8)  # low shoes in their own leather (generals brown)
        if isinstance(P.get('trouser_stripe'), dict) and raw.get('legs') is not None: raw['legs']['stripe'] = P['trouser_stripe']  # lampas / piping
    raw['_coat'] = dict(P, name=cn if isinstance(cn, str) else 'custom')
    return raw


def _tunic(P):
    """18. 12.: a coats.json preset is a uniform tunic when it carries Astra's uniform keys (shoulder_boards or a collar dict)."""
    return isinstance(P, dict) and (isinstance(P.get('shoulder_boards'), dict) or isinstance(P.get('collar'), dict)) and os.environ.get('RM_TUNIC_OLD') != '1'


def full_body(ch, spec):
    """7. 12.: a character file with 'legs' is drawn whole (feet on y); "bust": true in the cast or RM_CHARBODY_OFF=1 = the bust."""
    return bool(ch.get('legs')) and not (spec or {}).get('bust') and os.environ.get('RM_CHARBODY_OFF') != '1'


def _eff(a):
    """Body angle as drawn: past 90 (turned away) the front drawing at 180 - a (see draw)."""
    return math.copysign(180.0 - abs(a), a) if abs(a) > 90 and os.environ.get('RM_CHARBACK_OLD') != '1' else a


def engine_pose(face=0.0, view='front', eyes='dot', tilt=0.0, head_drop=0.0, pupil=0.0, mouth=None):
    """Engine draw_char arguments -> charfmt pose. face -1..1 (0.6 = the usual 3/4) -> +-35 deg; profile -> +-90."""
    if view == 'back' and os.environ.get('RM_CHARBACK_OLD') != '1':  # 7. 12. evening: turned away; face .3 -> 150, the OTS face .35 -> 145
        a = math.copysign(180.0 - min(60.0, 60.0 * abs(face) / .6), face if face else 1.0)
    elif view in ('profile', 'back'):
        a = 90.0 if face >= 0 else -90.0
    else:
        a = max(-90.0, min(90.0, 35.0 * face / .6))  # 7. 12. night: up to 90 (face 1.543), so a turn on the seat ends exactly in profile (was 60)
    bl = {'closed': .05, 'half': .5}.get(eyes, 1.0)
    return {"body": a, "head": a, "tilt": -5.0 + tilt, "dip": head_drop * .5, "gaze": 6.0 + 6.0 * pupil, "blink": bl,
            "mouth": mouth if mouth in MOUTHS else None}


def frame_fit(spec, s, y):
    """7. 12. (auto-framing): in a closeup / medium / ots the engine frames the old rig's head. A full-body figure at real
    proportions has a head ~0.7x that size, so it looked small and low. Returns (s', y') that put the full-body head exactly
    where the bust's head is, at the bust's size (the body below runs out of frame); None when the look is not a full-body
    char. RM_CHARFRAME_OLD=1 / shot "char_frame": false = the old framing."""
    if not spec or not spec.get('char') or os.environ.get('RM_CHARFRAME_OLD') == '1': return None
    ch = get(spec['char'], spec.get('coat'), spec.get('colors'), spec.get('hairdo'), spec.get('beard'), spec.get('hat'), spec.get('face_id'))
    if not full_body(ch, spec): return None
    from . import kit, body as B
    sp_ = dict(spec, rig='adult'); hs, _dh, _L = kit.rig_geo(sp_)
    hgt = float(spec.get('height', .74 if spec.get('age') == 'child' else 1.0))
    cs_b = s * hgt * (2 * kit.HEAD_R * hs * kit.HEGG * 1.16) / HEAD_H       # bust: head scale
    hc_b = y + kit.head_cy(sp_) * s * hgt                                  # bust: head centre
    k = cs_b / (s * kit.fig_px(sp_) / B.H)                                 # full body at s*k has the bust's head scale
    return s * k, hc_b + (B.FLOOR - HEAD_CY_LOCAL) * cs_b


MIRROR_MIX = [False]  # 8. 12. 2026: the last draw_spec dissolved from the mirrored rest drawing (selftest counts it as a drawing switch)


def _bold_cv_begin(c, bbl, ro, rr, lx, K):
    """16. 12. 2026: an offscreen raster for the bold figure, the device box of bbl (local) padded by the line and the lit
    edge, cut to the canvas clip. None (= the Skia filter layer) when RM_BOLDCV_OLD=1, the matrix is not scale + translate,
    or the box is empty."""
    if os.environ.get('RM_BOLDCV_OLD') == '1': return None
    M = c.getTotalMatrix()
    if not M.isScaleTranslate(): return None
    sx, sy = abs(M.getScaleX()), abs(M.getScaleY())
    rd, rx, ry = max(1, int(round(ro * sx))), -lx * rr * sx, rr * .6 * sy
    pad = rd + int(abs(rx) + abs(ry)) + 3
    r = M.mapRect(bbl); cb = c.getDeviceClipBounds()
    # cut to the clip widened by the pad: a part just outside the frame still throws its line into it
    x0, y0 = max(int(math.floor(r.left())) - pad, cb.left() - pad), max(int(math.floor(r.top())) - pad, cb.top() - pad)
    x1, y1 = min(int(math.ceil(r.right())) + pad, cb.right() + pad), min(int(math.ceil(r.bottom())) + pad, cb.bottom() + pad)
    if x1 - x0 < 2 or y1 - y0 < 2: return None
    surf = skia.Surface(skia.ImageInfo.MakeN32Premul(x1 - x0, y1 - y0)); cc = surf.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    m2 = skia.Matrix.Translate(-x0, -y0); m2.preConcat(M); cc.setMatrix(m2)
    return dict(canvas=cc, surf=surf, x0=x0, y0=y0, rd=rd, dx=int(round(rx)), dy=int(round(ry)), K=K)


def _bold_cv_end(c, cv, hands):
    """16. 12. 2026: the Skia filter of the bold look done with OpenCV on the offscreen box: a square dilate of the alpha
    (Skia's Dilate) in the ink colour under the figure, the figure, and the lit edge = the figure minus itself shifted by
    the light offset, in warm white (alpha 150). Drawn back at the box's device place; recorded hands move with it."""
    import numpy as np, cv2
    a = cv['surf'].makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
    src = a.astype(np.float32); A = src[..., 3]
    k = 2 * cv['rd'] + 1; Ad = cv2.dilate(A, cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))
    Kc = skia.Color4f.FromColor(cv['K']); kc = np.array([Kc.fR * Kc.fA, Kc.fG * Kc.fA, Kc.fB * Kc.fA, Kc.fA], np.float32) * 255.0
    out = kc[None, None, :] * (Ad / 255.0)[..., None]
    out = src + out * (1.0 - A / 255.0)[..., None]
    h, w = A.shape; As = cv2.warpAffine(A, np.float32([[1, 0, cv['dx']], [0, 1, cv['dy']]]), (w, h), flags=cv2.INTER_NEAREST, borderValue=0)
    ar = A * (1.0 - As / 255.0) / 255.0; ra = 150.0 / 255.0
    rim = np.array([255 * ra, 236 * ra, 196 * ra, 150.0], np.float32)[None, None, :] * ar[..., None]
    out = rim + out * (1.0 - rim[..., 3:4] / 255.0)
    img = skia.Image.fromarray(np.clip(out + .5, 0, 255).astype(np.uint8), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
    c.save(); c.resetMatrix(); c.drawImage(img, cv['x0'], cv['y0']); c.restore()
    for h_ in hands:  # the hands were recorded in the box's device space
        h_['dev'] = (h_['dev'][0] + cv['x0'], h_['dev'][1] + cv['y0'])
        m_ = skia.Matrix.Translate(cv['x0'], cv['y0']); m_.preConcat(h_['mat']); h_['mat'] = m_


def draw_spec(c, x, y, s, spec, face=0.0, view='front', eyes='dot', tilt=0.0, head_drop=0.0, pupil=0.0, breath=0.0, mouth=None, char_turn=None, arms=None, shoulders_up=0.0, sit=None, char_walk=None, char_sit=None, front_side=None, legs_lat=None, **_):
    """Draw cast look with "char": <name> in place of the old rig. x, y = feet as in kit.draw_char; the head centre and head
    height match the old adult rig, so framing (closeup s ~2.15) stays the same. A bust: nothing below the chest."""
    from . import kit
    ch = get(spec['char'], spec.get('coat'), spec.get('colors'), spec.get('hairdo'), spec.get('beard'), spec.get('hat'), spec.get('face_id'))
    if view == 'back' and os.environ.get('RM_CHARBACK_OLD') == '1' and spec['char'] not in _WARNED:
        _WARNED.add(spec['char']); print(f"WARN: char {spec['char']}: no back view yet, drawn in profile", file=sys.stderr)
    hs, _dh, _L = kit.rig_geo(dict(spec, rig='adult'))
    hgt = float(spec.get('height', .74 if spec.get('age') == 'child' else 1.0))
    he = kit.HEGG * 1.16
    cs = s * hgt * (2 * kit.HEAD_R * hs * he) / HEAD_H
    hc = y + kit.head_cy(dict(spec, rig='adult')) * s * hgt
    pose = engine_pose(face, view, eyes, tilt, head_drop, pupil, mouth)
    if not MIMI_OFF:  # 18. 12. (petrov83, Astra's mimika): the face follows the emotion; a half-lid from the old emotion table gives way to lid_top
        E_ = expr_values(_.get('emotion'), kit._FACE[0])
        if E_:
            pose['expr'] = E_
            if eyes == 'half': pose['blink'] = 1.0
            if pose['mouth'] is None and E_.get('mouth') == 'o': pose['mouth'] = 'o'
    ho_ = _.get('head_out')
    if ho_ and os.environ.get('RM_HEADOUT_OLD') != '1':  # 13. 12. (his 12. 12. 19:48 "dívat se ven"): the head turned toward us by this share, the body keeps its way
        pose['head'] = pose['head'] * (1.0 - float(ho_))
    if child_k(spec) != 1.0: pose['head_k'] = child_k(spec)  # 11. 12.: child proportions (RM_CHILDBODY_OLD=1 = a shrunk adult)
    if full_body(ch, spec):  # 7. 12.: whole figure at real proportions (engine/body.py) - feet on y, as tall as an adult of the old rig
        from . import body as B
        sp_ = dict(spec, rig='adult')
        cs = s * kit.fig_px(sp_) / B.H
        fy = y
        B.LEG_K[0] = child_leg_k(spec)  # 19. 12. (tester tom-ella): a child's legs are shorter than a shrunk adult's (reset below)
        if char_sit is not None:  # sitting down / standing up: feet on the floor, hips over the chair (engine x without the old rig's reach)
            fy = char_sit['floor']; x = char_sit['x0']
            BG = B.sit_blend(char_sit['k'], B.FLOOR - char_sit['full'] / cs); BG['lean'] = char_sit.get('lean', 0.0)
            if arms is not None: arms = tuple('down' if a_ == '_sit_tr' else a_ for a_ in arms)
        elif sit is not None:  # the engine puts a seated figure's y where the old rig's hips land on the seat
            thr_ = .7 if os.environ.get('RM_SITFRONT_OLD') == '1' else .35  # 7. 12. evening: 3/4 seated reads (lap, knees, camera from above, _elev)
            if abs(math.sin(math.radians(engine_pose(face, view)['body']))) < thr_ and (spec['char'], 'sitfront') not in _WARNED:
                _WARNED.add((spec['char'], 'sitfront'))  # straight from the front: drawn lap (_front_lap), still a little boxy
                print(f"WARN: char {spec['char']}: seated straight from the front: lap, knees and both hands are drawn (7. 12. night), the skirt still reads boxy - 3/4 or profile reads best", file=sys.stderr)
            fy = y - (kit.hip_h(sp_) - kit.rig_geo(sp_)[2] - 8) * s + sit
            BG = B.sit(B.FLOOR - sit / cs)
            if legs_lat:  # 11. 12. (engine/carry.py, a child astride the shoulders): the thighs go out sideways over the shoulders
                # (knee a little below the hip and only a little forward - not toward the camera), the shins hang straight down
                hy_ = BG['hip_y']; L_ = []
                for i_ in (0, 1):
                    h_ = (0.0, hy_); k_ = (60.0, hy_ + 70.0); a_ = (k_[0] + 12.0, k_[1] + B.SHANK); L_.append((h_, k_, a_, 0.0))
                BG = dict(BG, legs=L_, lat=legs_lat, straddle=True)
        elif char_walk:
            G_ = char_walk.get('G') or {}; amp = float(G_.get('stride', 1.0)) * float(ch['legs'].get('amp', 1.0)) * _MOTION.char_stride()  # 8. 12.: longer charfmt step (RM_WALKSPEED_OLD)
            du, d1u = char_walk['d'] / cs, char_walk.get('d1', 1e9) / cs; S_ = B.stride(amp)
            r_ = min(1.0, du / (.5 * S_), d1u / (.5 * S_)); r_ = r_ * r_ * (3 - 2 * r_)  # the stride opens over the first step, closes over the last
            BG = B.walk(du, amp, r_); BG['amp'] = amp; BG['ramp'] = r_
        else:
            BG = B.stand()
        B.LEG_K[0] = 1.0
        pose['body_geo'] = BG
        if KNEE_LOG is not None: KNEE_LOG.extend(BG['legs'])
        hc = fy - (B.FLOOR - HEAD_CY_LOCAL) * cs + breath * 2.0 * s
        y = fy
    if char_turn:  # 7. 12.: the approved turn (turn_at) instead of the engine's 0.5 s blend
        pose.update(head=char_turn["head"], body=char_turn["body"], blink=min(pose["blink"], char_turn["blink"]), dip=pose["dip"] + char_turn["dip"])
    fs_mix_ = None
    MIRROR_MIX[0] = False
    if char_turn and front_side is not None and os.environ.get('RM_FRONTSIDE_OLD') != '1' and char_turn.get("from") == 0 and char_turn.get("to") \
            and (char_turn["to"] > 0) != (front_side > 0):  # leaving the front toward the other side than it came from: dissolve, following the head
        # (the body stays at 0 for two frames and then swings 6 -> 18 deg a frame, too fast for a dissolve by body angle)
        al_ = min(1.0, max(abs(pose["head"]) / min(40.0, .9 * abs(char_turn["to"])), abs(pose["body"]) / 6.0))
        fs_mix_ = (math.copysign(0.0, front_side), al_ * al_ * (3 - 2 * al_)) if al_ < 1 else None
    if front_side is not None and front_side < 0 and pose["body"] == 0 and os.environ.get('RM_FRONTSIDE_OLD') != '1':
        # 8. 12. 2026 (selftest char_turn, walk there and back): straight from the front the drawing still has a near side (near
        # arm over the coat, shoes, the dark side); body -0.5 is the mirrored drawing, body 0 the unmirrored one, so a turn from
        # the left to the front jumped 5-7 % in its last frame. A figure that came to the front from the left stays mirrored
        # (-0.0) until it turns again. RM_FRONTSIDE_OLD=1 = always the right-hand drawing at 0.
        pose["body"] = -0.0
    face_arm = face  # the side the arms are drawn for
    if char_turn and face != 0 and os.environ.get('RM_TURNHAND_OLD') != '1':
        # 11. 12. evening (W4.1, his "A"): the approved turn's body angle crosses 0 a few frames before the engine's face; the
        # drawing mirrors with the body, so near / far of the arms follow the body too (the engine's arm indices are the same
        # physical hands either way). RM_TURNHAND_OLD=1 = near / far by face.
        b_ = _eff(pose['body'])
        if b_ != 0 and (b_ > 0) != (face > 0): face_arm = -face
    swap_ = view in ('profile', 'back') and arms is not None and len(arms) == 2 and os.environ.get('RM_CHARPROF_OLD') != '1'
    if swap_: arms = (arms[1], arms[0])  # 7. 12.: in the engine's profile drawing arms[0] is the near arm (views.py far_i); charfmt's near is arms[1] when facing right
    mug_ = None
    if arms is not None and len(arms) == 2 and os.environ.get('RM_CHARMUG_OLD') != '1':  # 8. 12.: the mug (pose cup / sip) is held in the near hand and drawn with it
        ni_ = 1 if face_arm >= 0 else 0
        if _has_cup(arms[1 - ni_]) and not _has_cup(arms[ni_]): arms = (arms[1], arms[0]); swap_ = not swap_
        if _has_cup(arms[ni_]): mug_ = arms[ni_]
    if arms is not None and ch.get('arm') and os.environ.get('RM_CHARARMS_OFF') != '1':  # 7. 12.: the engine's arm poses
        pose['arm_near'], pose['arm_far'] = arms_local(ch, arms, face_arm, shoulders_up, spec, _eff(pose['body']))
        BG_ = pose.get('body_geo')
        if BG_ and BG_.get('seated'):  # 8. 12.: a hand resting on the table gets a contact shadow (VOL)
            RS_ = ('table', 'folded', 'reach_table', 'reach_table_low')
            def _rest(a_):  # how much the hand rests (a blend fades the shadow in / out with the move)
                if isinstance(a_, str): return 1.0 if a_ in RS_ else 0.0
                if isinstance(a_, tuple): k_ = max(0.0, min(1.0, float(a_[2]))); return (1 - k_) * (a_[0] in RS_) + k_ * (a_[1] in RS_)
                return 0.0
            pose['contact_near'] = _rest(arms[1 if face_arm >= 0 else 0]); pose['contact_far'] = _rest(arms[0 if face_arm >= 0 else 1])
        ct_ = CARRY_HANDS.get(id(spec))
        if ct_ is not None:  # 11. 12. (engine/carry.py, a child on the shoulders): the wrists go to the child's shins (body-local x
            U_, F_ = float(ch['arm']['upper']), float(ch['arm']['fore'])  # outward from the middle, y), the elbows out and down
            for key_ in ('arm_near', 'arm_far'):
                am_ = pose.get(key_)
                if am_ is None: continue
                s0_ = am_[0]; sg_ = 1.0 if s0_[0] >= 0 else -1.0
                if os.environ.get('RM_CHARCARRY_OLD') == '1': tg_ = (sg_ * ct_[0], ct_[1])
                else:  # 12. 12.: turned, the shins are in front of the chest: out by cos, forward by sin of the body angle
                    ca_, sa_ = abs(math.cos(math.radians(pose['body']))), abs(math.sin(math.radians(pose['body'])))
                    tg_ = (sg_ * ct_[0] * ca_ + (ct_[2] if len(ct_) > 2 else 70.0) * sa_, ct_[1])
                fk_ = min(1.0, 1.12 * math.hypot(tg_[0] - s0_[0], tg_[1] - s0_[1]) / (U_ + F_))  # seen from the front the elbow comes
                el_, hd_ = _ik2(s0_, (s0_[0] + sg_ * .3 * U_, s0_[1] + .8 * U_), tg_, U_ * fk_, F_ * fk_, keep=1.0)  # toward the camera: foreshortened bones
                pose[key_] = (s0_, el_, hd_, 'fist', am_[4])
        if os.environ.get('RM_CHARHOLD_OLD') != '1':  # 7. 12.: carrying poses go to measured spots in front of the body
            a_ = math.radians(abs(_eff(pose['body']))); sa_, ca_ = math.sin(a_), math.cos(a_); U_, F_ = float(ch['arm']['upper']), float(ch['arm']['fore'])
            HA_ = HOLD_AT
            if not (BG_ and (BG_.get('seated') or BG_.get('sit_k'))) and os.environ.get('RM_SNACKSTAND_OLD') != '1':
                # 11. 12. evening (W4.1): standing, a snack held up ('snack') put the elbow ~280 units forward at shoulder height
                # from 3/4 on (an arm stuck out like a torch); it now goes to a measured spot in front of the chest, elbow down.
                # Seated it is unchanged. RM_SNACKSTAND_OLD=1 = the old pose.
                HA_ = dict(HOLD_AT, snack=SNACK_STAND, snack_nh=SNACK_STAND)
            for key_, sd_, src_ in (('arm_near', NS, arms[1 if face_arm >= 0 else 0] if arms else None), ('arm_far', -NS, arms[0 if face_arm >= 0 else 1] if arms else None)):
                am_ = pose.get(key_); wh_ = 1.0
                if am_ is not None and isinstance(src_, tuple) and len(src_) == 3 and os.environ.get('RM_HOLDBLEND_OLD') != '1':
                    # 10. 12. (audit 4a, jumps 7.4 %): a move into / out of a carrying pose went to the old rig's 'hold' spot and
                    # snapped to the measured spot when it ended; now the measured spot comes in with the move
                    k_ = max(0.0, min(1.0, float(src_[2])))
                    if isinstance(src_[1], str) and src_[1] in HA_: src_, wh_ = src_[1], k_
                    elif isinstance(src_[0], str) and src_[0] in HA_: src_, wh_ = src_[0], 1.0 - k_
                if am_ is None or not isinstance(src_, str) or src_ not in HA_: continue
                fw_, dn_, inw_ = HA_[src_]; s0_ = am_[0]
                tgt_ = (s0_[0] + fw_ * sa_ - sd_ * inw_ * ca_, s0_[1] + dn_)
                el_, hd_ = _ik2(s0_, (s0_[0] - 60 * sa_ + sd_ * 40 * ca_, s0_[1] + U_), tgt_, U_, F_, keep=1.0)
                if wh_ < 1.0: el_, hd_ = tuple((p0[0] + (p1[0] - p0[0]) * wh_, p0[1] + (p1[1] - p0[1]) * wh_) for p0, p1 in ((am_[1], el_), (am_[2], hd_)))
                pose[key_] = (s0_, el_, hd_, am_[3], am_[4])
        if BG_ and (BG_.get('seated') or BG_.get('sit_k')) and os.environ.get('RM_CHARLAP_OLD') != '1':
            # seated (and on the way down / up): a hanging hand comes to rest on the thigh - 2-bone IK to a point ~55 % along
            # the thigh, on top of it (the hand lies along the thigh toward the knee)
            from . import body as B
            w_ = BG_.get('sit_k', 1.0); a_ = math.radians(abs(_eff(pose['body']))); sa_, ca_ = math.sin(a_), math.cos(a_)
            U_, F_ = float(ch['arm']['upper']), float(ch['arm']['fore'])
            for key_, li_, sd_ in (('arm_near', 0, NS), ('arm_far', 1, -NS)):
                am_ = pose.get(key_); src_ = arms[(1, 0)[li_] if face_arm >= 0 else li_] if arms else None
                def _lapk(a_):  # 8. 12.: 'thigh' (the old rig's hands on the thigh) rests on the lap too, and a blend to / from it moves
                    # the hand there gradually (the stand-up from the cup pose went table -> thigh -> down: the hand jumped ~6 % at the end)
                    if isinstance(a_, str): return 1.0 if (kit._downish(a_) or (a_ == 'thigh' and os.environ.get('RM_THIGHLAP_OLD') != '1')) else 0.0
                    if isinstance(a_, tuple) and os.environ.get('RM_THIGHLAP_OLD') != '1':
                        k_ = max(0.0, min(1.0, float(a_[2]))); return (1 - k_) * _lapk(a_[0]) + k_ * _lapk(a_[1])
                    return 0.0
                lk_ = _lapk(src_)
                if am_ is None or lk_ <= 0.0: continue
                hip_, kn_ = BG_['legs'][li_][0], BG_['legs'][li_][1]; lat_ = sd_ * B.HIP_HALF * ca_; dy_ = BG_['pelvis_dy']
                hk_ = float(ch['arm'].get('hand_k', 1.0)); ph_ = math.atan2((kn_[1] - hip_[1]) + (kn_[0] - hip_[0]) * _elev(BG_, ca_), (kn_[0] - hip_[0]) * max(sa_, .2))
                fdx, fdy = math.cos(ph_), math.sin(ph_)  # fingers along the thigh toward the knee
                ev_ = _elev(BG_, ca_); lw_ = _lapw(ev_, ca_); fr_ = .42 + .33 * lw_  # 7. 12. night: from the front the palm sits
                fx_ = hip_[0] + (kn_[0] - hip_[0]) * fr_                              # further out on the lap, below the jacket hem (LAP_HEM)
                px_ = fx_ * sa_ + lat_; py_ = hip_[1] + (kn_[1] - hip_[1]) * fr_ - 84 + 40 * lw_ - dy_ + fx_ * ev_  # palm on top of the thigh
                wx, wy = px_ - 80 * hk_ * fdx, py_ - 80 * hk_ * fdy
                s0_, el0_, hd0_, hs__, wr__ = am_
                tgt_ = (hd0_[0] + (wx - hd0_[0]) * w_, hd0_[1] + (wy - hd0_[1]) * w_)
                el_, hd_ = _ik2(s0_, (s0_[0] - 40 * sa_, s0_[1] + U_), tgt_, U_, F_, keep=1.0)
                ux_, uy_ = hd_[0] - el_[0], hd_[1] - el_[1]; m_ = (1 if key_ == 'arm_near' else -1) * NS
                wr_lap = math.degrees(math.atan2(ux_, -uy_) - (math.pi / 2 + ph_)) * m_
                wr_lap = (wr_lap + 180) % 360 - 180
                if lk_ < 1.0: el_ = (el0_[0] + (el_[0] - el0_[0]) * lk_, el0_[1] + (el_[1] - el0_[1]) * lk_); hd_ = (hd0_[0] + (hd_[0] - hd0_[0]) * lk_, hd0_[1] + (hd_[1] - hd0_[1]) * lk_)
                wl_ = w_ * lk_
                hs_new = 'flat' if wl_ > .5 else hs__
                if os.environ.get('RM_LAPHAND_OLD') != '1' and wl_ > .5:
                    # 11. 12. (open point "the lap hand reads as a palm facing the camera"): from the front the thigh points at us,
                    # so the hand lying on it along the thigh is seen end-on - drawn shorter along the fingers by the thigh's own
                    # foreshortening (projected / real thigh length, as the lap itself), the back of the hand toward the camera
                    tx_, ty_ = kn_[0] - hip_[0], kn_[1] - hip_[1]; tl_ = math.hypot(tx_, ty_) or 1.0
                    pr_ = math.hypot(tx_ * sa_, ty_ + tx_ * ev_) / tl_
                    hs_new = _HS('flat'); hs_new.fs = max(.42, min(1.0, 1.0 - wl_ * (1.0 - pr_)))
                pose[key_] = (s0_, el_, hd_, hs_new, wr__ * (1 - wl_) + wr_lap * wl_)
                kc_ = 'contact_near' if key_ == 'arm_near' else 'contact_far'; pose[kc_] = max(float(pose.get(kc_) or 0.0), wl_)  # 8. 12.: the palm on the thigh
        if pose.get('body_geo') and pose['body_geo'].get('phase') is not None:  # walking: the arms swing against the legs
            (sn, en), (sf, ef) = walk_swing(pose['body_geo']); k_ = abs(math.sin(math.radians(pose['body'])))
            if os.environ.get('RM_BACKWALK_OLD') == '1':
                pose['arm_near'] = _rot_arm(pose['arm_near'], sn * k_, en * k_); pose['arm_far'] = _rot_arm(pose['arm_far'], sf * k_, ef * k_)
            else:  # 9. 12.: the swing is in the body's own forward plane - on screen its forward part shrinks with sin(angle) but
                # the arm's height does not: from the front / back the hand rises as the arm swings (foreshortened) and comes in a little
                pose['arm_near'] = _proj_arm(pose['arm_near'], sn, en, k_); pose['arm_far'] = _proj_arm(pose['arm_far'], sf, ef, k_)
    inv_ = skia.Matrix(); c.getTotalMatrix().invert(inv_); _REC[0] = {'inv': inv_, 'hands': []}
    bold_ = spec.get('look') == 'bold' and os.environ.get('RM_BOLDLOOK_OLD') != '1'
    if bold_:
        BOLD[0] = {'lines': BOLD_LINES, 'round': BOLD_ROUND}; pose['head_big'] = float(spec.get('head_big', BOLD_HEAD))
        ch = _bold_cool(ch)
        ro_ = max(1.0, BOLD_INK * cs); rr_ = max(1.0, BOLD_RIM * cs)
        lx_ = -1.0 if pose.get('body', 0.0) < 0 or (pose.get('body', 0.0) == 0 and math.copysign(1.0, pose.get('body', 0.0)) < 0) else 1.0
        K_ = ch['_col'][ch.get('ink', 'K')]
        if full_body(ch, spec) and char_sit is None and sit is None:  # contact shadow on the floor under the feet
            hp_ = cs * B.H; cp_ = skia.Paint(AntiAlias=True, Color=skia.Color4f(.05, .05, .12, .38).toColor(), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1.0, .01 * hp_)))
            c.drawOval(skia.Rect(x - .16 * hp_, y - .018 * hp_, x + .16 * hp_, y + .018 * hp_), cp_)
        rim_ = skia.ImageFilters.ColorFilter(skia.ColorFilters.Blend(skia.Color(255, 236, 196, 150), skia.BlendMode.kSrcIn),
                                             skia.ImageFilters.Xfermode(skia.BlendMode.kDstOut, None, skia.ImageFilters.Offset(-lx_ * rr_, rr_ * .6, None)))
        f_ = skia.ImageFilters.Merge([
            skia.ImageFilters.ColorFilter(skia.ColorFilters.Blend(K_, skia.BlendMode.kSrcIn), skia.ImageFilters.Dilate(ro_, ro_)),
            None, rim_])  # heavy silhouette line, the figure, a narrow lit edge on the light's side only (no glow round it)
        # 16. 12. 2026 (speed, his "Vše" 13:37: ~70 % of a frame was this layer, filtered over the whole 1920 x 1080 canvas):
        # the layer covers only a box round the figure (RM_BOLDBOUND_OLD=1 = the whole canvas), and the line / lit edge are
        # made with OpenCV on an offscreen copy of that box (_bold_cv; RM_BOLDCV_OLD=1 = the Skia image filter).
        hb_ = cs * B.H; bbl_ = skia.Rect(x - .9 * hb_, y - 1.35 * hb_, x + .9 * hb_, y + .25 * hb_)
        cv_ = _bold_cv_begin(c, bbl_, ro_, rr_, lx_, K_)
        if cv_ is not None:
            c0_ = c; c = cv_['canvas']; inv2_ = skia.Matrix(); c.getTotalMatrix().invert(inv2_); _REC[0]['inv'] = inv2_
        else:
            c.saveLayer(None if os.environ.get('RM_BOLDBOUND_OLD') == '1' else bbl_, skia.Paint(ImageFilter=f_))
    try:
        cw_ = float(spec.get('char_width') or 1.0) if os.environ.get('RM_CHARWIDTH_OLD') != '1' else 1.0
        if cw_ != 1.0:  # 18. 12. (petrov83, his 13:53 "4"): a leaner / broader figure - the whole drawing narrowed round its own
            # middle (x); height, head and feet on the floor stay. The hands are recorded through the scaled matrix, so held things follow.
            c.save(); c.translate(x, 0.0); c.scale(cw_, 1.0); c.translate(-x, 0.0)
        if fs_mix_ is None: draw(c, ch, pose, x, hc - HEAD_CY_LOCAL * cs - breath * 2.0 * s, cs)
        else:  # 8. 12. 2026: the rest drawing (mirrored side) under the turning one, as the engine's 60 / 120 swaps (no see-through)
            b0_, al_ = fs_mix_; p0_ = dict(pose, body=b0_); rec0_ = _REC[0]  # (built here: the arms are in pose by now)
            MIRROR_MIX[0] = True
            for p_, a_, dom_ in ((p0_, 1.0 if al_ < .5 else 2 * (1 - al_), al_ < .5), (pose, min(1.0, 2 * al_), al_ >= .5)):
                if a_ <= .002: continue
                _REC[0] = rec0_ if dom_ else {'inv': inv_, 'hands': []}
                if a_ < .998: c.saveLayerAlpha(None, int(255 * a_))
                draw(c, ch, p_, x, hc - HEAD_CY_LOCAL * cs - breath * 2.0 * s, cs)
                if a_ < .998: c.restore()
            _REC[0] = rec0_
        if cw_ != 1.0: c.restore()
        if mug_ is not None and full_body(ch, spec): _held_mug(c, mug_, _REC[0]['hands'], face_arm, s * kit.fig_px(dict(spec, rig='adult')))
    finally:
        if bold_:
            nz_ = skia.PerlinNoiseShader.MakeFractalNoise(.035 / max(cs, .05) * .05, .02 / max(cs, .05) * .05, 3, 7.0)
            gm_ = skia.ColorFilters.Matrix([.33, .33, .33, 0, 0, .33, .33, .33, 0, 0, .33, .33, .33, 0, 0, 0, 0, 0, 0, BOLD_TEX])
            tp_ = skia.Paint(Shader=nz_, ColorFilter=gm_, BlendMode=skia.BlendMode.kSrcATop)
            c.drawPaint(tp_)  # inside the figure only
            if locals().get('cv_') is not None:
                _bold_cv_end(c0_, cv_, _REC[0]['hands']); c = c0_
            else:
                c.restore()
            BOLD[0] = None
        DRAWN[id(spec)] = {'face': dict(_REC[0].get('face') or {}), 'body': (locals().get('pose') or {}).get('body')}  # 12. 12. (carry)
        rec_ = _REC[0]['hands']; _REC[0] = None
        ai_ = (1, 0) if locals().get('face_arm', face) >= 0 else (0, 1)  # arms[ai_[0]] is the near arm
        if locals().get('swap_'): ai_ = (ai_[1], ai_[0])  # back to the engine's own arm indices
        for h_ in rec_: h_['idx'] = ai_[0] if h_['near'] else ai_[1]
        HANDS[id(spec)] = rec_; HANDS_TOK[id(spec)] = TOK[0]
        from . import kit as _K2; _K2._CHARHAND[0] = rec_ if rec_ else None


def _has_cup(a): return a in ('cup', 'sip') if isinstance(a, str) else isinstance(a, tuple) and ('cup' in a[:2] or 'sip' in a[:2])


def _held_mug(c, a, hands, face, fig_px):
    """8. 12.: the enamel mug in the near fist (the old rig drew it in views.py; the full-body figure had an empty fist).
    ~10 cm tall against the figure; the body forward of the fist, the handle in it; tilted toward the mouth while sipping."""
    from . import look as LK
    h = next((h_ for h_ in hands if h_['near']), None)
    if h is None: return
    kk = 0.0 if isinstance(a, str) else (a[2] if a[1] == 'sip' else 1 - a[2] if a[0] == 'sip' else 0.0)
    kk = 1.0 if a == 'sip' else max(0.0, min(1.0, kk)); d = 1.0 if face >= 0 else -1.0
    sc = fig_px * .055 / 60.0; px, py = h['pos']
    c.save(); c.translate(px, py); c.rotate(-d * 38 * kk); c.scale(-d, 1)  # look.mug has its handle on +x: the handle toward the body
    LK.mug(c, -36 * sc, 30 * sc, '#E8E4DA', sc)
    c.restore()


# ---------- animation helpers (turn rules from 7. 12.) ----------
def _ease(u): return u * u * (3 - 2 * u)


def hold(ang, n, drift=4.0):
    """Held pose: +-drift deg slow sway so the head never freezes."""
    return [{"head": ang + drift * math.sin(i / n * math.pi)} for i in range(n)]


def turn(a0, a1, n=6, over=.08, settle=4, dip=7.0):
    """Fast turn: n frames (5-7), eyes closed in the middle, head dips, 8 % overshoot settling in 4 frames."""
    ov = (a1 - a0) * over; out = []
    for i in range(n):
        u = _ease((i + 1) / n)
        out.append({"head": a0 + (a1 - a0 + ov) * u, "blink": .1 if 0 < i < n - 1 else .5,
                    "dip": dip * math.sin(math.pi * (i + 1) / n)})
    for i in range(settle):
        out.append({"head": a1 + ov * (1 - _ease((i + 1) / settle))})
    return out


def follow(seq, lag=.35, start=None):
    """Body trails the head: each frame the body closes `lag` of the gap (no overshoot of its own)."""
    b = seq[0].get("head", 35.0) if start is None else start; out = []
    for fr in seq:
        b += (fr.get("head", b) - b) * lag
        out.append(dict(fr, body=b))
    return out


def turn_at(a0, a1, f, over=.08, settle=4, dip=7.0, lag=2.0):
    """The approved fast turn (turn()) as a pure function of f = frames since the turn started (float, may be < 0):
    head a0 -> a1 in n = 5-7 frames (by size) with eyes closed in the middle, a dip and 8 % overshoot settling in 4 frames;
    the body follows the same ease `lag` frames later, without the overshoot. -> dict(head, body, blink, dip)."""
    d = a1 - a0; ad = abs(d); n = 5 if ad <= 55 else 6 if ad <= 90 else 7; ov = d * over
    def ez(u): u = min(1.0, max(0.0, u)); return _ease(u)
    if f <= 0: hd = a0
    elif f <= n: hd = a0 + (d + ov) * ez(f / n)
    elif f <= n + settle: hd = a1 + ov * (1 - ez((f - n) / settle))
    else: hd = a1
    bl = .1 if 1 <= f <= n - 1 else (.5 if 0 < f < n else 1.0)
    return {"head": hd, "body": a0 + d * ez((f - lag) / n), "blink": bl, "dip": dip * math.sin(math.pi * f / n) if 0 < f < n else 0.0, "from": a0, "to": a1}


# ---------- CLI ----------
def _sheet(ch, out, angles, body_follow=False):
    Wc, Hc = 420, 600
    surf = skia.Surface(Wc * len(angles), Hc); c = surf.getCanvas(); c.clear(ch['_col'].get('G', 0xFF667579))
    f = skia.Font(skia.Typeface('DejaVu Sans Mono'), 26)
    for i, a in enumerate(angles):
        b = a if body_follow else (35 if a >= 0 else -35)
        draw(c, ch, {"body": b, "head": a}, Wc * i + Wc / 2, 250)
        c.drawString(f"{a}°", Wc * i + 14, 34, f, _paint(ch['_col'].get('W', 0xFFFFFFFF)))
    surf.makeImageSnapshot().save(out)


def _turn_video(ch, out, body_follow=False):
    import subprocess
    seq = hold(35, 40) + turn(35, 90, 5) + hold(90, 35, 3) + turn(90, 0, 6) + hold(0, 35, 3) + turn(0, -35, 5) \
        + hold(-35, 35) + turn(-35, 35, 7) + hold(35, 30)
    seq = follow(seq) if body_follow else [dict(fr, body=35) for fr in seq]
    s2 = skia.Surface(960, 540); c2 = s2.getCanvas()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "960x540", "-r", "30",
                           "-i", "-", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", out],
                          stdin=subprocess.PIPE)
    for fr in seq:
        c2.clear(ch['_col'].get('G', 0xFF667579))
        draw(c2, ch, fr, 480, 230, 1.2)
        ff.stdin.write(s2.makeImageSnapshot().toarray().tobytes())
    ff.stdin.close(); ff.wait()


def main(argv):
    if len(argv) < 2: print(__doc__); return 2
    cmd, path = argv[0], argv[1]
    ch = json.load(open(path))
    E, Wn = validate(ch)
    for w in Wn: print("WARN:", w)
    for e in E: print("ERROR:", e)
    if cmd == 'validate':
        print("OK" if not E else f"{len(E)} errors"); return 1 if E else 0
    if E: return 1
    ch = load(ch)
    bf = '--body' in argv and argv[argv.index('--body') + 1] == 'follow'
    if cmd == 'sheet':
        ang = [0, 15, 35, 60, 90, -35]
        if '--angles' in argv: ang = [float(a) for a in argv[argv.index('--angles') + 1].split(',')]
        _sheet(ch, argv[2], ang, bf)
    elif cmd == 'turn':
        _turn_video(ch, argv[2], bf)
    print("done"); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
