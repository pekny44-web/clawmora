"""W6.2 (11. 12. 2026): shape an rm-char figure loosely after a reference image (docs/W6-NAVRH-REFERENCE-NA-RIG.md).

    python3 scripts/ref_to_char.py REF.png BASE NAME [--profile SIDE.png] [--child [--head-k K]] [--coat C] [--hairdo H] [--sheet OUT.png] [--write]

      REF     one figure, front view, whole body, plain background (Muse's docs/muse/reference/*.png)
      --profile the same figure in exact profile: the trunk's depth in the 90 deg key (35 deg: half width, half depth);
              without it the 90 deg key gets half the front change
      BASE    muz_a / zena_a (the template: part ids, point counts, keys, groups, arms and legs stay, so walking,
              sitting, turning and mocap work unchanged)
      NAME    the new char (engine/data/chars/NAME.json, written only with --write)
      --child the reference is a child: compared against BASE drawn with "age": "child"; --head-k = its head scale
              (default charfmt.CHILD_HEAD_K 1.25 ~ 9 years; 1.4 ~ 6-7 years), written into the printed cast
      --coat, --hairdo  the presets the figure will be cast with (data/coats.json, data/hairs.json)

What it changes (never 1:1, his rule): the trunk's width per height from the shoulders to the waist (torso, its shading, collar, lapel; below the waist the
waist's factor) and the shoulders
follow the reference's silhouette, at most MAX_K (15 %) wider or narrower, smoothed; the legs' widths likewise. The head
is not reshaped (the hairdo and the child face do that). Colours (skin into the char's palette; cloth, legs, shoes and
hair as the cast's "colors") are the reference's median colours, outlines left out. Printed: the factors, the colours and
the cast entry to use. The sheet shows the reference beside the figure at 0 / 35 / 90 / 180 deg.

Limits: the silhouette includes the arms where they touch the body, so the trunk follows the outer outline; the coat's
length, pockets and collar shape are not taken from the reference (choose the coat preset).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MAX_K = .15
TRUNK = ('torso', 'torso_sh', 'torso_sh2', 'lapel', 'collar', 'collar2')


def _mask(img, bg=None):
    import cv2, numpy as np
    if bg is None: bg = np.median(np.r_[img[:12].reshape(-1, 3), img[-12:].reshape(-1, 3)], 0)
    m = (np.abs(img.astype(int) - bg).sum(2) > 40).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    cs_, _ = cv2.findContours(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    f = np.zeros_like(m); cv2.drawContours(f, cs_, -1, 1, -1)  # the silhouette filled: hatching and light patches leave no holes
    return f


def _run(row, x):
    """The run of mask pixels in row that contains column x (or the nearest one): (left, right) or None."""
    import numpy as np
    xs = np.nonzero(row)[0]
    if len(xs) == 0: return None
    x = int(xs[np.argmin(np.abs(xs - x))])
    l = x
    while l > 0 and row[l - 1]: l -= 1
    r = x
    while r < len(row) - 1 and row[r + 1]: r += 1
    return l, r


def _render(spec, W=1400, H=2600, s=2.2, face=0.0, view='front'):
    import numpy as np, skia
    from engine import charfmt as CF
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.Color(220, 220, 220))
    CF.draw_spec(c, W / 2, H - 60, s, spec, face=face, view=view, arms=('down', 'down'))
    return np.array(surf.makeImageSnapshot())[..., :3].copy(), (W / 2, H - 60, s)  # skia N32 = BGRA: already OpenCV order


def _local_to_row(spec, place):
    """Body-group local y -> pixel row of _render (standing, front): the mapping charfmt.draw_spec uses."""
    from engine import kit, body as B
    x, fy, s = place
    cs = s * kit.fig_px(dict(spec, rig='adult')) / B.H; dy = B.stand()['pelvis_dy']
    return (lambda ly: fy + cs * (ly + dy - B.FLOOR)), cs


def _median_col(img, m, rows, cols):
    import numpy as np
    r0, r1 = (int(v) for v in rows); c0, c1 = (int(v) for v in cols)
    px = img[r0:r1, c0:c1].reshape(-1, 3); mk = m[r0:r1, c0:c1].reshape(-1).astype(bool)
    px = px[mk]; px = px[px.max(1) > 70]  # outlines and hatching out
    if len(px) < 20: return None
    b, g, r = np.median(px, 0)
    return '#%02x%02x%02x' % (int(r), int(g), int(b))


def _profile_fac(spec, path, ly_s, row_of):
    """Trunk depth factor per local y: the side reference against the figure drawn in profile (same stature, feet on
    the same row, each silhouette's own middle), smoothed and capped like the width."""
    import cv2, numpy as np
    img, place = _render(spec, face=1.0, view='profile'); cm = _mask(img, np.array([220, 220, 220]))
    ys, xs = np.nonzero(cm); ctop, cbot = ys.min(), ys.max(); H_ = cbot - ctop
    mid = lambda ys_, xs_, t, b: float(np.median(xs_[(ys_ > t + .35 * (b - t)) & (ys_ < t + .5 * (b - t))]))
    cx = mid(ys, xs, ctop, cbot)
    ref = cv2.imread(path); rm = _mask(ref); ys2, xs2 = np.nonzero(rm); rtop, rbot = ys2.min(), ys2.max()
    k = H_ / float(rbot - rtop); rcx = mid(ys2, xs2, rtop, rbot)
    M = np.float32([[k, 0, cx - rcx * k], [0, k, cbot - rbot * k]])
    rm2 = cv2.warpAffine(rm, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_NEAREST)
    fac = []
    for ly in ly_s:
        r = int(round(row_of(ly)))
        a, b = _run(cm[r], cx), _run(rm2[r], cx)
        fac.append((b[1] - b[0]) / max(1.0, a[1] - a[0]) if a and b else 1.0)
    return np.clip(np.convolve(np.pad(fac, 4, mode='edge'), np.ones(9) / 9, 'valid'), 1 - MAX_K, 1 + MAX_K)


def build(ref_path, base, name, child=False, coat=None, hairdo=None, head_k=None, profile=None):
    import cv2, numpy as np
    from engine import charfmt as CF
    spec = {"rig": "adult", "skin": "light", "char": base}
    if coat: spec["coat"] = coat
    if hairdo: spec["hairdo"] = hairdo
    if child: spec["age"] = "child"
    if child and head_k: spec["head_k"] = float(head_k)  # a younger child: a bigger head (charfmt.child_k)
    img, place = _render(spec); cm = _mask(img, np.array([220, 220, 220]))
    ys, xs = np.nonzero(cm); ctop, cbot = ys.min(), ys.max(); cx = place[0]
    ref = cv2.imread(ref_path); rm = _mask(ref); ys2, xs2 = np.nonzero(rm); rtop, rbot = ys2.min(), ys2.max()
    k = (cbot - ctop) / float(rbot - rtop)  # the reference scaled to the figure's stature, feet on the same row
    rcx = float(np.median(xs2[(ys2 > rtop + .35 * (rbot - rtop)) & (ys2 < rtop + .5 * (rbot - rtop))]))
    M = np.float32([[k, 0, cx - rcx * k], [0, k, cbot - rbot * k]])
    ref2 = cv2.warpAffine(ref, M, (img.shape[1], img.shape[0]), borderValue=(220, 220, 220)); rm2 = cv2.warpAffine(rm, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_NEAREST)
    row_of, cs = _local_to_row(spec, place)

    raw = json.load(open(CF.resolve(base)))
    # trunk width factor per local y (outer silhouette, both sides, smoothed and capped)
    ly_s = np.arange(180, 630, 10.0); fac = []  # shoulders to the waist; below it the coat's length differs from the reference's (preset), so the factor holds
    for ly in ly_s:
        r = int(round(row_of(ly)))
        a, b = _run(cm[r], cx), _run(rm2[r], cx)
        fac.append((b[1] - b[0]) / max(1.0, a[1] - a[0]) if a and b else 1.0)
    fac = np.clip(np.convolve(np.pad(fac, 4, mode='edge'), np.ones(9) / 9, 'valid'), 1 - MAX_K, 1 + MAX_K)
    f_at = lambda ly: float(np.interp(ly, ly_s, fac))
    f90 = _profile_fac(spec, profile, ly_s, row_of) if profile else None  # 12. 12.: the depth from Muse's side view
    g_at = (lambda ly: float(np.interp(ly, ly_s, f90))) if f90 is not None else None
    for p in raw['parts']:
        if p['id'] not in TRUNK: continue
        for key, pts in p['keys'].items():
            if g_at is None:
                w_ = 1.0 if key != '90' else .5  # in profile x is depth: half the change
                p['keys'][key] = [[round(q[0] * (1 + (f_at(q[1]) - 1) * w_), 1), q[1]] for q in pts]
            else:  # front key: the width; profile key: the depth; 3/4: half of each
                fk_ = (lambda y_: f_at(y_)) if key == '0' else (lambda y_: g_at(y_)) if key == '90' else (lambda y_: (f_at(y_) + g_at(y_)) / 2)
                p['keys'][key] = [[round(q[0] * fk_(q[1]), 1), q[1]] for q in pts]
    fs = f_at(212.0)
    for side in ('near', 'far'): raw['arm'][side] = [round(raw['arm'][side][0] * fs, 1), raw['arm'][side][1]]
    # legs: mean width of the two leg runs at knee and ankle height (thigh = the knee's factor: a coat often covers it)
    lw = []
    for fr in (.72, .93):
        r = int(round(cbot - (1 - fr) * (cbot - ctop)))
        def legs(row):
            xs_ = np.nonzero(row)[0]
            if len(xs_) == 0: return None
            runs = np.split(xs_, np.nonzero(np.diff(xs_) > 1)[0] + 1); runs = sorted(runs, key=len)[-2:]
            return np.mean([len(q) for q in runs]) if len(runs) == 2 else None
        a, b = legs(cm[r]), legs(rm2[r])
        lw.append(float(np.clip(b / a, 1 - MAX_K, 1 + MAX_K)) if a and b else 1.0)
    w0 = raw['legs']['w']; raw['legs']['w'] = [round(w0[0] * lw[0], 1), round(w0[1] * lw[0], 1), round(w0[2] * lw[1], 1)]
    # colours (in the original reference): skin into the palette, the rest for the cast
    H_ = rbot - rtop; nk = rtop + int(.152 * H_ if child else .122 * H_)
    hw = (_run(rm[rtop + int(.6 * (nk - rtop))], rcx) or (rcx - 50, rcx + 50)); hww = hw[1] - hw[0]
    tw = _run(rm[nk + int(.10 * H_)], rcx) or (rcx - 100, rcx + 100); tww = tw[1] - tw[0]
    col = {
        "skin": _median_col(ref, rm, (rtop + .55 * (nk - rtop), rtop + .75 * (nk - rtop)), (rcx - .12 * hww, rcx + .12 * hww)),
        "hair": _median_col(ref, rm, (rtop + .004 * H_, rtop + .018 * H_), (rcx - .2 * hww, rcx + .2 * hww)),
        "cloth": _median_col(ref, rm, (nk + .06 * H_, nk + .14 * H_), (tw[0] + .08 * tww, tw[0] + .22 * tww)),
        "legs": None, "shoes": _median_col(ref, rm, (rbot - .02 * H_, rbot - .005 * H_), (0, ref.shape[1])),
    }
    lr = int(rtop + .80 * H_); xs_ = np.nonzero(rm[lr])[0]
    if len(xs_):
        runs = sorted(np.split(xs_, np.nonzero(np.diff(xs_) > 1)[0] + 1), key=len)[-1]
        col["legs"] = _median_col(ref, rm, (lr - .03 * H_, lr + .03 * H_), (runs[0] + .25 * len(runs), runs[-1] - .25 * len(runs)))
    if col["skin"]:
        raw['palette']['F'] = col["skin"]; raw['palette']['H'] = CF._mul(col["skin"], .72)
    raw['name'] = name
    if f90 is not None: info_p = f", depth x{float(f90.min()):.2f}-{float(f90.max()):.2f} from {os.path.basename(profile)}"
    else: info_p = ''
    raw['note'] = (f"From {os.path.basename(ref_path)} on {base} (scripts/ref_to_char.py, 11. 12. 2026): trunk width x{fac.min():.2f}-{fac.max():.2f}, "
                   f"shoulders x{fs:.2f}{info_p}, legs x{lw[0]:.2f} / x{lw[1]:.2f}, skin {col['skin']}. " + raw.get('note', ''))
    colors = {k_: v_ for k_, v_ in col.items() if v_ and k_ != 'skin'}
    cast = dict(spec, char=name, colors=colors)
    return raw, cast, dict(trunk=(round(float(fac.min()), 3), round(float(fac.max()), 3)), depth=(None if f90 is None else (round(float(f90.min()), 3), round(float(f90.max()), 3))), shoulders=round(fs, 3), legs=[round(v, 3) for v in lw], colors=col)


def sheet(ref_path, cast, out):
    import cv2, numpy as np
    tiles = []; ref = cv2.imread(ref_path)
    for f, v in ((0.0, 'front'), (.5, 'front'), (1.0, 'profile'), (0.0, 'back')):
        im, _ = _render(cast, face=f, view=v); m = _mask(im, np.array([220, 220, 220])); ys, xs = np.nonzero(m)
        tiles.append(im[max(0, ys.min() - 30): ys.max() + 30, max(0, xs.min() - 60): xs.max() + 60])
    h = 900; rm = _mask(ref); ys, xs = np.nonzero(rm); ref = ref[max(0, ys.min() - 30): ys.max() + 30, max(0, xs.min() - 30): xs.max() + 30]
    row = [cv2.resize(t, (max(1, t.shape[1] * h // t.shape[0]), h)) for t in [ref] + tiles]
    cv2.imwrite(out, np.hstack(row))


def main(argv):
    if len(argv) < 3: print(__doc__); return 2
    ref_path, base, name = argv[:3]; a = argv[3:]
    def opt(k):
        return a[a.index(k) + 1] if k in a else None
    from engine import charfmt as CF
    raw, cast, info = build(ref_path, base, name, '--child' in a, opt('--coat'), opt('--hairdo'), opt('--head-k'), opt('--profile'))
    errs, warns = CF.validate(raw)
    print(json.dumps(info, ensure_ascii=False))
    if errs: print("ERROR:", *errs, sep="\n  "); return 1
    path = os.path.join(os.path.dirname(CF.resolve(base)), name + '.json')
    out = path if '--write' in a else os.path.join('/tmp', name + '.json')  # without --write: a draft in /tmp (cast it by its path)
    json.dump(raw, open(out, 'w'), indent=1, ensure_ascii=False)
    if out != path: cast = dict(cast, char=out)
    print("written:" if out == path else "draft:", out); print("cast:", json.dumps(cast, ensure_ascii=False))
    if opt('--sheet'): sheet(ref_path, cast, opt('--sheet')); print("sheet:", opt('--sheet'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
