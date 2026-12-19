"""zena_a (7. 12. 2026; approved by the user 7. 12. evening, then: shaped cardigan): woman A built from muz_a on the same rig (engine/body.py legs, arms, hand_lib).
No user reference yet - the user asked Claude to design her (7. 12. evening); first draft for approval.
Changes against muz_a: narrower face and neck, rounder chin, smaller nose, thinner arched brows, lashes, coloured lips,
brown hair pulled back into a low bun, narrower shoulders, a cardigan to the hips over a white blouse, knee-length
skirt (legs.skirt, drawn from the leg geometry), stockings, smaller hands. Height comes from the cast ("height": .94).
    python3 postavy-vozidla/zena_build.py   -> engine/data/chars/zena_a.json
"""
import copy, json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = json.load(open(os.path.join(ROOT, 'engine/data/chars/muz_a.json')))
ch = copy.deepcopy(src)
ch['name'] = 'zena_a'
ch['note'] = ("Woman A (7. 12. 2026, designed by Claude on the user's request - no reference yet). Built from muz_a by "
              "postavy-vozidla/zena_build.py: same keyforms 0/35/90, rig, arms and hands; own head shape, hair with a low bun, "
              "lashes, lips, cardigan over a blouse, skirt (legs.skirt) and stockings.")
ch['palette'].update({
    'B': '#5a3e2a',   # hair, brown
    'Eh': '#7a5a40',   # hair sheen
    'C': '#6f8592',   # cardigan, faded blue
    'C2': '#4d5f6b',  # cardigan shade
    'Ms': '#5e4e44',   # skirt, brown
    'Ms2': '#4a3d35',  # skirt shade
    'Ns': '#b39a84',   # stockings
    'Ns2': '#9c8470',  # stockings, far leg
    'Rl': '#a8655c',   # lips
})
P = {p['id']: p for p in ch['parts']}


def each(p, fn):
    for k, v in p['keys'].items(): p['keys'][k] = [fn(q, k) for q in v]
    for sn, sk in (p.get('shapes') or {}).items():
        for k, v in sk.items(): sk[k] = [fn(q, k) for q in v]


def pt(x, y, q):
    return [round(x, 1), round(y, 1)] + list(q[2:])


# ---- head: a touch narrower, rounder chin --------------------------------------------------------------------------
for p in ch['parts']:
    if p['group'] != 'head' or p['id'] in ('hair', 'sheen1', 'sheen2'): continue
    each(p, lambda q, k: pt(q[0] * .93, 50 + (q[1] - 50) * .97, q))
hd = P['head']['keys']
hd['0'][5:9] = [[48, 84], [18, 118], [-18, 118], [-48, 84]]
hd['35'][5:9] = [[54, 82], [24, 120], [2, 119], [-58, 66]]
hd['90'][5:9] = [[60, 74], [42, 116], [10, 116], [-28, 60]]
for nid in ('noseF', 'noseS', 'noseL'):  # smaller nose (around its top point)
    p = P[nid]
    for k, v in p['keys'].items():
        x0, y0 = v[0][0], v[0][1]; p['keys'][k] = [pt(x0 + (q[0] - x0) * .75, y0 + (q[1] - y0) * .8, q) for q in v]
for bid in ('brow1', 'brow2'):  # thinner, arched
    p = P[bid]
    for k, v in p['keys'].items():
        cy = sum(q[1] for q in v) / len(v); cx = sum(q[0] for q in v) / len(v)
        p['keys'][k] = [pt(cx + (q[0] - cx) * .78, cy + (q[1] - cy) * .45 - 14 - (6 if i == 1 else 0), q) for i, q in enumerate(v)]  # shorter (no bridge), higher, thin, arched
P['lip']['fill'] = 'Rl'
each(P['lip'], lambda q, k: q)
for k, v in P['lip']['keys'].items():
    cx = sum(q[0] for q in v) / 3; P['lip']['keys'][k] = [pt(cx + (q[0] - cx) * 1.25, q[1] + 1, q) for q in v]
for sn, sk in P['lip']['shapes'].items():
    for k, v in sk.items():
        cx = sum(q[0] for q in v) / 3; sk[k] = [pt(cx + (q[0] - cx) * 1.25, q[1] + 1, q) for q in v]

# lashes: a small dark wedge at the outer upper corner of each eye
ef, en = P['eyeF']['keys'], P['eyeN']['keys']
def lash(e, side):  # e = [x, y, sx]; side -1 = far eye (outer corner on the left), +1 near eye
    x, y, sx = e[0]; ox = x + side * 23 * max(sx, .05)
    if sx < .05: return [[x, y], [x, y], [x, y]]
    return [[round(ox - side * 12 * sx, 1), y - 7], [round(ox + side * 5 * sx, 1), y - 14], [round(ox + side * 1 * sx, 1), y - 3]]  # a small flick up off the upper lid
ch['parts'].insert(ch['parts'].index(P['eyeN']) + 1, {
    'id': 'lash1', 'group': 'head', 'drive': 'head', 'fill': 'K', 'ink': 1, 'mirror': 'lash2',
    'keys': {k: lash(ef[k], -1) for k in ('0', '35', '90')}, 'show': {'0': 1, '35': 1, '90': 0}})
ch['parts'].insert(ch['parts'].index(P['eyeN']) + 2, {
    'id': 'lash2', 'group': 'head', 'drive': 'head', 'fill': 'K', 'ink': 1, 'mirror': 'lash1',
    'keys': {k: lash(en[k], 1) for k in ('0', '35', '90')}, 'show': {'0': 1, '35': 1, '90': 1}})

# hair: pulled back, side part (mirror none: facing left draws it mirrored, as cartoons do), low bun behind the head
P['hair']['fill'] = 'B'; P['hair']['mirror'] = 'none'
P['hair']['keys'] = {
    '0': [[-66, 12], [-76, -40], [-74, -86], [-54, -112], [-20, -126], [14, -126], [48, -116], [72, -88], [76, -40], [66, 12],
          [60, 10], [58, -30], [46, -62], [12, -72], [-16, -80], [-20, -72], [-38, -64], [-56, -38], [-60, 10]],
    '35': [[-72, 30], [-90, -40], [-88, -88], [-62, -116], [-18, -130], [20, -126], [54, -106], [70, -80], [70, -50], [62, -22],
           [58, -26], [54, -60], [28, -76], [0, -80], [-6, -74], [-22, -66], [-38, -40], [-48, 0], [-58, 26]],
    '90': [[-58, 40], [-82, -30], [-82, -86], [-56, -116], [-12, -128], [28, -118], [54, -94], [64, -66], [62, -50], [56, -42],
           [50, -50], [38, -72], [14, -78], [-2, -70], [-14, -48], [-20, -20], [-24, 10], [-30, 32], [-42, 40]]}
for sid in ('sheen1', 'sheen2'): P[sid]['fill'] = 'Eh'
def ring(cx, cy, r, ry=None):
    ry = ry or r; return [[round(cx + r * math.sin(a), 1), round(cy - ry * math.cos(a), 1)] for a in [i * math.pi / 4 for i in range(8)]]
bun = {'id': 'bun', 'group': 'head', 'drive': 'head', 'fill': 'B', 'ink': 3, 'mirror': 'self',
       'keys': {'0': ring(0, 10, 36, 32), '35': ring(-84, 22, 38, 34), '90': ring(-92, 14, 42, 36)},
       # 7. 12. evening: seen from behind (charfmt._back_hair) the bun sits on the hair; keys = the drawn angle (180 - head angle)
       'back': {'0': ring(0, 34, 38, 33), '35': ring(-44, 30, 38, 34), '90': ring(-92, 14, 42, 36)}}
ch['parts'].insert(ch['parts'].index(P['head']), bun)  # behind the head

# ---- body: narrower shoulders and neck, cardigan to the hips over a white blouse ----------------------------------
HEM = 730.0
def body_xy(q, k):
    x, y = q[0], q[1]
    if y > 180: y = 180 + (y - 180) * (HEM - 180) / (908 - 180)
    taper = 1.0 - .12 * min(1.0, max(0.0, (y - 180) / (HEM - 180)))  # a little narrower down to the hips
    return pt(x * .8 * taper, y, q)
for pid in ('torso', 'torso_sh', 'torso_sh2', 'collar', 'collar2', 'lapel'): each(P[pid], body_xy)
each(P['neck'], lambda q, k: pt(q[0] * .8, q[1], q))
for pid in ('torso', 'collar', 'collar2'): P[pid]['fill'] = 'C'
for pid in ('torso_sh', 'torso_sh2'): P[pid]['fill'] = 'C2'; P[pid]['clip'] = 'torso'  # shading stays inside the shaped cardigan

# 7. 12. (open point "boxy cardigan"): the 6-point jacket box -> a woman's cardigan outline: round sloping shoulders, bust,
# waist taken in, hips, a softly rounded hem. Built from each key's own box (left / right edge lines), so 0 / 35 / 90 keep
# their turn; the width is scaled about the box's centre line at each height. Key 0 stays symmetric (mirror self).
PROF = [(240, 1.0), (330, .97), (470, .84), (640, 1.08)]   # (y, width factor) from the armpit down to the hips
BUST = {'0': 0.0, '35': 10.0, '90': 18.0}                 # the bust shows on the front edge once the body turns
def cardigan(v, k):
    hl, sl, nl, nr, sr, hr = v
    def edge(a, b, y): u = (y - a[1]) / ((b[1] - a[1]) or 1.0); return a[0] + (b[0] - a[0]) * u
    L, R = [], []
    for y, f in PROF:
        xl, xr = edge(sl, hl, y), edge(sr, hr, y); cx = (xl + xr) / 2
        bump = BUST[k] if y == 330 else 0.0
        L.append([round(cx + (xl - cx) * f, 1), y]); R.append([round(cx + (xr - cx) * f + bump, 1), y])
    def sh(s, n):  # round shoulder: a point down the arm side and one on the slope
        return [[round(s[0] * .99, 1), round(s[1] + 22, 1)], [round(s[0] * .9, 1), round(s[1] - 8, 1)], [round(n[0] + (s[0] - n[0]) * .55, 1), round(n[1] + (s[1] - n[1]) * .3, 1)]]
    cx_h = (hl[0] + hr[0]) / 2; hy_ = max(hl[1], hr[1])
    hem = [[round(cx_h + (hr[0] - cx_h) * .5, 1), round(hy_ + 6, 1)], [round(cx_h, 1), round(hy_ + 8, 1)], [round(cx_h + (hl[0] - cx_h) * .5, 1), round(hy_ + 6, 1)]]
    shl = sh(sl, nl); shr = sh(sr, nr)
    hl2 = [round(cx_h + (hl[0] - cx_h) * 1.06, 1), hl[1]]; hr2 = [round(cx_h + (hr[0] - cx_h) * 1.06, 1), hr[1]]
    return [hl2] + L[::-1] + shl + [nl, nr] + shr[::-1] + R + [hr2] + hem
P['torso']['keys'] = {k: cardigan(v, k) for k, v in P['torso']['keys'].items()}
P['lapel']['fill'] = 'W'
A = ch['arm']
A.update(near=[round(A['near'][0] * .8), A['near'][1]], far=[round(A['far'][0] * .8), A['far'][1]], w=[42, 35, 29],
         fill='C', shade='C2', hand_k=.85)
ch['legs'] = dict(ch['legs'], w=[70, 44, 34], fill='Ns', fill_far='Ns2', shade='H', shoe_k=.82,
                  skirt={'fill': 'Ms', 'shade': 'Ms2', 'waist': 110.0, 'len': 450.0, 'flare': 130.0, 'ink': 2.5})

out = os.path.join(ROOT, 'engine/data/chars/zena_a.json')
ch['coat_tokens'] = {'C': 'O', 'C2': 'E'}  # 8. 12.: the cardigan takes a coat / outfit preset's cloth
ch['coat_lower'] = {'flare': 108.0, 'flare_f': 124.0, 'len_min': 455.0}  # 8. 12.: the knee coat on this body (covers the skirt)
json.dump(ch, open(out, 'w'), indent=None, separators=(',', ':'))
print('wrote', out)
