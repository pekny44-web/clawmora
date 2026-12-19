"""Clip contact sheet (14. 12. 2026): one PNG per call, a row of stills per clip on the real charfmt figure - for vetting a
library clip before its verb goes into engine/data/verbs.json (references/mocap-verbs.md).

python3 scripts/clip_sheet.py OUT.png CLIP [CLIP ...] [--view 35] [--n 8] [--t0 0 --t1 6] [--char muz_a] [--cell 240x400]
                               [--inplace 1|<m/s>] [--loop <s>]   (as the story keys: an in-place cycle travels / run mode)
CLIP = a clip id (mixamo:Digging, cmu:79_04, 100style:Neutral_FW) or a path. --t0 / --t1 apply to every clip of the call.
Prints per clip: length, hip travel (m), "in place" when a walking clip does not travel (the speed its feet imply), the
largest hand / foot move between frames (px at the sheet's scale; a spike = a snap to look at), planted-foot slide.
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('PYTHONHASHSEED', '0')
import numpy as np, skia
from engine import bvh, charfmt as CF, body as B

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('clips', nargs='+')
ap.add_argument('--view', type=float, default=35.0); ap.add_argument('--n', type=int, default=8)
ap.add_argument('--t0', type=float, default=0.0); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--inplace', default=None); ap.add_argument('--loop', type=float, default=None)
ap.add_argument('--char', default='muz_a'); ap.add_argument('--cell', default='240x400'); ap.add_argument('--fps', type=float, default=25.0)
a = ap.parse_args()

cw, chh = [int(v) for v in a.cell.split('x')]; LBL = 150
W, H = LBL + cw * a.n, chh * len(a.clips)
surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.Color(236, 230, 218))
tf = skia.Typeface.MakeFromFile(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine', 'fonts', 'Oswald-var.ttf'))
font = skia.Font(tf, 20); small = skia.Font(tf, 16)
ink = skia.Paint(Color=skia.Color(60, 50, 40), AntiAlias=True); line = skia.Paint(Color=skia.Color(150, 140, 128), StrokeWidth=2, AntiAlias=True)
ch = CF.get(a.char); ab = a.view; a_ = math.radians(ab)
s = (chh * .74) / B.H

for row, cid in enumerate(a.clips):
    ip = None if a.inplace in (None, '0') else True if a.inplace in ('1', 'true') else float(a.inplace)
    mo = bvh.load(bvh.resolve(cid), a.fps, a.t0, a.t1, loop=a.loop, inplace=ip)
    fy = row * chh + chh * .93
    tr = np.array([mo.root(i) for i in range(mo.n)]); ff, rr = tr[:, 0], tr[:, 1]
    travel = math.hypot(ff[-1] - ff[0], rr[-1] - rr[0]) / 1000.0; span = max(np.ptp(ff), np.ptp(rr)) / 1000.0
    follow = span * 1000.0 * s > cw * .5  # a clip that travels: every cell is centred on its own hips
    f_mid, r_mid = (ff.min() + ff.max()) / 2, (rr.min() + rr.max()) / 2
    # the feet's own stride tells a walk from a stand: ankles that swing > 25 cm fore-aft while the hips stay = in place
    # a walk cycle on the spot: both feet slide back under hips that stay (the speed the feet imply, engine/bvh.travel_speed)
    spd = bvh.travel_speed(mo.J, mo.ui, a.fps)[0] * mo.k / 1000.0
    sw = [float(np.ptp((mo.J[sd + '_ankle'] - mo.J['hips']) @ bvh.travel_speed(mo.J, mo.ui, a.fps)[1])) * mo.k / 1000.0 for sd in 'rl']
    in_place = span < .15 and min(sw) > .3 and spd > .3
    name = os.path.basename(cid).replace('.bvh', '')
    c.drawString(name[:17], 8, row * chh + 30, font, ink)
    c.drawString(f'{mo.n / a.fps:.1f} s', 8, row * chh + 56, small, ink)
    c.drawString(f'travel {travel:.2f} m', 8, row * chh + 78, small, ink)
    if in_place: c.drawString(f'IN PLACE {spd:.1f} m/s', 8, row * chh + 100, small, skia.Paint(Color=skia.Color(190, 40, 30), AntiAlias=True))
    c.drawLine(LBL, fy, W, fy, line)
    prev = None; jump = 0.0; jump_at = 0
    idx = sorted(set(int(round(v)) for v in np.linspace(0, mo.n - 1, a.n)))
    for i in range(mo.n):
        draw = i in idx
        cell = idx.index(i) if draw else 0
        f_, r_ = (ff[i], rr[i]) if follow else (f_mid, r_mid)
        x0 = LBL + cw * cell + cw / 2 - (f_ * math.sin(a_) + CF.NS * r_ * math.cos(a_)) * s
        if draw:
            c.save(); c.clipRect(skia.Rect(LBL + cw * cell, row * chh, LBL + cw * (cell + 1), (row + 1) * chh))
            ps = bvh.draw_frame(c, ch, mo, i, ab, x0, fy, s)
            c.restore()
            c.drawString(f'{a.t0 + i / a.fps:.2f}', LBL + cw * cell + 6, row * chh + 20, small, ink)
        else:
            off = skia.Surface(8, 8); ps = bvh.draw_frame(off.getCanvas(), ch, mo, i, ab, 0, 0, s)
        BG = ps['body_geo']; pts = [ps['arm_near'][2], ps['arm_far'][2]] + [l[2] for l in BG['legs']]
        if prev is not None:
            d = max(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(pts, prev)) * s
            if d > jump: jump, jump_at = d, i
        prev = pts
    slide = 0.0
    for sd in 'rl':  # world slide of a foot while it bears weight (as scripts/bvh_test.py)
        A_ = mo.J[sd + '_ankle']; hgt = (A_ @ mo.up - mo.floor) * mo.k; hz_ = (A_ - np.outer(A_ @ mo.up, mo.up)) * mo.k
        pl = hgt < B.ANKLE_H + 25; sl = np.linalg.norm(np.diff(hz_, axis=0), axis=1)[pl[1:] & pl[:-1]]
        if len(sl): slide = max(slide, float(sl.max()))
    print(f'{name}: {mo.n / a.fps:.2f} s, travel {travel:.2f} m (span {span:.2f} m){f", IN PLACE (feet imply {spd:.2f} m/s: inplace=1)" if in_place else ""}, '
          f'largest hand/foot move {jump:.0f} px at {a.t0 + jump_at / a.fps:.2f} s, planted-foot slide max {slide:.0f} mm/frame')
surf.makeImageSnapshot().save(a.out, skia.kPNG); print('->', a.out, f'{W}x{H}')
