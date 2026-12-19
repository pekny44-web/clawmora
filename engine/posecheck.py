"""29. 11. (research): python3 -m engine.posecheck <P> [shots]. Fast pose scan (no rasterizing): records every figure's draw_char/draw_view arguments per frame and flags jumps
(a value changes much more in one frame than around it). usage: posescan.py P [shots]"""
import sys, os, collections, math, numpy as np
P = sys.argv[1]
from . import render as R, shots as SH, kit as K, views as V
import skia
REC = []
def rec(kind):
    def f(c, x, y, s, spec, **kw):
        m = c.getTotalMatrix(); X, Y = m.mapXY(x, y)
        d = dict(X=X, Y=Y, s=s * m.getScaleX())
        for k, v in kw.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool): d[k] = float(v)
            if k == 'sit' and v is not None: d['sit'] = float(v) if isinstance(v, (int, float)) else 1.0
        REC.append((kind, id(spec), d))
    return f
K.draw_char = rec('front')
for mn, m in list(sys.modules.items()):
    if mn.startswith('engine') and hasattr(m, 'draw_char') and m is not K: m.draw_char = K.draw_char
V.draw_view = rec('view')
R.setup(P); tl = R._G["tl"]
ids = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(len(tl.shots))
SKIPF = R.finish
class Null:
    def __getattr__(self, k): return lambda *a, **k: None
for i in ids:
    sp = tl.shots[i]["spec"]
    if sp.get("kind", "wide") not in ("wide", "closeup", "medium", "ots", "walk", "pov"): continue
    try: shot = SH.build(tl.shots[i], tl, R._G["cast"], R._G["env"])
    except Exception as e: print("skip", i, e); continue
    tracks = collections.defaultdict(list); surf = skia.Surface(64, 64); c = surf.getCanvas()
    for f in range(shot.f0, shot.f1):
        REC.clear(); t = f / 30.0; z, fx, fy, rot = shot.camera((f - shot.f0) / max(shot.f1 - shot.f0 - 1, 1))
        c.save(); c.scale(R.OS, R.OS); c.translate(960, 540); c.scale(z, z); c.rotate(rot); c.translate(-fx, -fy)
        try: shot.draw_layer(c, t)
        except Exception as e: pass
        c.restore()
        seen = collections.Counter()
        for kind, sid, d in REC:
            key = (sid, seen[sid]); seen[sid] += 1; tracks[key].append((f, kind, d))
    for key, tr in tracks.items():
        if len(tr) < 8: continue
        names = sorted(set().union(*[set(d) for _, _, d in tr]))
        for n in [n for n in names if n in ('bob', 'tilt', 'sway', 'shoulders_up', 'head_drop', 'squash', 'breath', 'Y')]:
            v = np.array([d.get(n, np.nan) for _, _, d in tr]); fr = np.array([f for f, _, _ in tr])
            if np.isnan(v).any(): continue
            dv = np.abs(np.diff(v)); 
            for j in range(len(dv)):
                nb = np.concatenate([dv[max(0, j - 5):j], dv[j + 1:j + 6]]); base = max(np.median(nb) if len(nb) else 0, 1e-3)
                scale = {'Y': 2.0}.get(n, 1.2)
                if dv[j] > scale and dv[j] > 6 * base:
                    print(f"shot {i:3d} t={fr[j + 1] / 30:7.2f}s frame {fr[j + 1] - shot.f0:4d}/{shot.f1 - shot.f0} {tr[j][1]}->{tr[j + 1][1]} {n}: {v[j]:.2f} -> {v[j + 1]:.2f} (x{dv[j] / base:.0f})")
