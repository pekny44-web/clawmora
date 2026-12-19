"""BVH -> charfmt test strip (11. 12. 2026): one clip, three views side by side (front 0, 3/4 35, profile 90).

python3 scripts/bvh_test.py CLIP.bvh OUT.mp4 [--char muz_a] [--t0 0 --t1 6] [--views 0,35,90] [--stills DIR]
Prints per view: foot slide while planted (units/frame), largest joint jump between frames (px), head yaw range.
"""
import argparse, math, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('PYTHONHASHSEED', '0')
import numpy as np, skia
from engine import bvh, charfmt as CF, body as B

ap = argparse.ArgumentParser()
ap.add_argument('clip'); ap.add_argument('out')
ap.add_argument('--char', default='muz_a'); ap.add_argument('--t0', type=float, default=0.0); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--views', default='0,35,90'); ap.add_argument('--fps', type=float, default=25.0)
ap.add_argument('--stills', default=None); ap.add_argument('--w', type=int, default=1280); ap.add_argument('--h', type=int, default=540)
a = ap.parse_args()

mo = bvh.load(a.clip, a.fps, a.t0, a.t1)
ch = CF.get(a.char)
views = [float(v) for v in a.views.split(',')]
W, H = a.w, a.h; cw = W / len(views); s = (H * .72) / B.H; fy = H * .9
# keep the walk inside each cell: centre the clip's hip travel
travel = [mo.root(i) for i in range(mo.n)]
ff = np.array([t[0] for t in travel]); rr = np.array([t[1] for t in travel])
ff_mid, rr_mid = (ff.min() + ff.max()) / 2, (rr.min() + rr.max()) / 2
FOLLOW = max(np.ptp(ff), np.ptp(rr)) * s > cw * .8  # long travel: the camera follows the hips, the floor marks show foot slide

proc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(a.fps), '-i', '-',
                         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', a.out], stdin=subprocess.PIPE)
font = skia.Font(None, 22)
prev = [None] * len(views); jump = [0.0] * len(views); jump_at = [0] * len(views)
if a.stills: os.makedirs(a.stills, exist_ok=True)
for i in range(mo.n):
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.Color(236, 230, 218))
    pt = skia.Paint(Color=skia.Color(90, 80, 70), StrokeWidth=2, AntiAlias=True)
    c.drawLine(0, fy, W, fy, pt)
    for v, ab in enumerate(views):
        a_ = math.radians(ab); flip = ab < 0
        if FOLLOW: f_, r_ = mo.root(i)
        else: f_, r_ = ff_mid, rr_mid
        sx_ = (f_ * math.sin(a_) + CF.NS * r_ * math.cos(a_)) * s
        x0 = cw * v + cw / 2 - sx_
        c.save(); c.clipRect(skia.Rect(cw * v, 0, cw * (v + 1), H))
        for m in range(-40, 41):  # floor marks every 0.5 m along the walking line
            mx = x0 + m * 500.0 * math.sin(a_) * s
            if abs(math.sin(a_)) > .05 and cw * v <= mx <= cw * (v + 1): c.drawLine(mx, fy, mx, fy + 14, pt)
        ps = bvh.draw_frame(c, ch, mo, i, ab, x0, fy, s)
        c.restore()
        c.drawString(f'{int(ab)} deg', cw * v + 12, 30, font, skia.Paint(Color=skia.Color(60, 50, 40)))
        # jump metric: the drawn hands and feet (local) frame to frame, in px
        BG = ps['body_geo']; pts = [ps['arm_near'][2], ps['arm_far'][2]] + [l[2] for l in BG['legs']]
        if prev[v] is not None:
            d = max(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(pts, prev[v])) * s
            if d > jump[v]: jump[v], jump_at[v] = d, i
        prev[v] = pts
    img = surf.makeImageSnapshot()
    if a.stills and i % int(a.fps) == 0: img.save(os.path.join(a.stills, f'f{i:04d}.png'), skia.kPNG)
    proc.stdin.write(img.tobytes())
proc.stdin.close(); proc.wait()
print(f'frames {mo.n} @ {a.fps} fps, scale k {mo.k:.1f}, neutral foot pitch {math.degrees(mo.foot0):.0f} deg')
for v, ab in enumerate(views): print(f'view {ab:>4.0f}: largest hand/foot move per frame {jump[v]:.1f} px (frame {jump_at[v]})')
# planted foot slide (world, independent of view)
for side in 'rl':
    A_ = mo.J[side + '_ankle']; hgt = (A_ @ mo.up - mo.floor) * mo.k  # world ankle (the clip's turns do not count as slide)
    hz_ = (A_ - np.outer(A_ @ mo.up, mo.up)) * mo.k
    pl = hgt < B.ANKLE_H + 25
    sl = np.linalg.norm(np.diff(hz_, axis=0), axis=1)[pl[1:] & pl[:-1]]
    print(f'{side} foot planted {pl.mean() * 100:.0f} % of frames, slide while planted median {np.median(sl) if len(sl) else 0:.1f} units/frame, max {sl.max() if len(sl) else 0:.1f}')
hy = [mo.head(i)[0] for i in range(mo.n)]
print(f'head yaw vs body {min(hy):.0f}..{max(hy):.0f} deg')
