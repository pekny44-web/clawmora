"""10. 12. 2026: vehicle references (postavy-vozidla/ref_vehicles, ChatGPT, 4 views each) -> engine/data/vehicles.json.

The references are line art: flat areas separated by dark ink lines. The tracer measures that structure - the vehicle's
outline, every area between the lines (body panels, glass, tyres, lamps, bumpers) as a simplified polygon with its tone,
and the wheels (tyre + the areas inside it) - in real units (400 per metre, ground = 0, front = +x). engine/curtain_vehicles.py
draws them in the engine's own way: the outline filled with ink, the areas on top (the gaps between them are the lines),
the body recoloured by "color", the wheels turning with the distance driven, the body on its springs.

    python3 postavy-vozidla/vehicle_trace.py            (all)        python3 postavy-vozidla/vehicle_trace.py truck
"""
import json, os, sys
import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, 'ref_vehicles')
OUT = os.path.join(HERE, '..', 'engine', 'data', 'vehicles.json')
U = 400.0  # units per metre

# file, real length (m, side view; unverified period-typical sizes), quadrant layout (TL, TR, BL, BR), side view faces left?
VEH = {
    'small_car': ('09-small-car.webp', 3.6, ('side', '34', 'front', 'rear'), False),
    'sedan': ('10-official-sedan.webp', 4.8, ('side', 'front', 'rear', '34'), False),
    'truck': ('11-flatbed-truck.webp', 6.4, ('side', 'front', '34', 'rear'), False),
    'van': ('12-delivery-van.webp', 4.2, ('side', 'front', 'rear', '34'), False),
    'sidecar': ('13-motorcycle-sidecar.webp', 2.4, ('side', 'front', 'rear', '34'), False),
    'tractor': ('14-farm-tractor.webp', 3.3, ('side', 'front', 'rear', '34'), True),
    'trolleybus': ('15-trolleybus.webp', 11.0, ('side', 'front', 'rear', '34'), False),
}


def _regions(img):
    """img RGB uint8 -> (outline polygon, [regions], ink colour, bbox)."""
    a = img.astype(np.int32); lum = a.sum(2)
    bg = np.median(np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)]), 0)
    ink = (lum < 170).astype(np.uint8)
    thick = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((19, 19), np.uint8))  # dark fills (a black body), not lines
    tn, tl, ts, _ = cv2.connectedComponentsWithStats(thick)
    thick = np.isin(tl, [j for j in range(1, tn) if ts[j, 4] > 2500]).astype(np.uint8)  # small blobs = where lines meet: still lines
    thick = cv2.erode(thick, np.ones((5, 5), np.uint8))  # keep the outline round a dark fill
    lines = ink & (1 - thick)
    lines = cv2.morphologyEx(lines, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats((1 - lines).astype(np.uint8), connectivity=4)
    H, W = lines.shape
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])).tolist())
    # whatever touches the frame is background (and the soft ground shadow joined to it); also big regions of bg colour
    keep = []
    for i in range(1, n):
        if i in border or st[i, 4] < 40: continue
        m = lab == i; col = a[m].mean(0)
        if np.abs(col - bg).max() < 10 and st[i, 4] > 4000 and st[i, 1] + st[i, 3] > .72 * H: continue  # an enclosed patch of background low down (between a truck's wheels; white glass higher up stays)
        keep.append(i)
    sil = np.isin(lab, keep).astype(np.uint8)
    sil = cv2.dilate(sil, np.ones((5, 5), np.uint8)) | (lines & cv2.dilate(sil, np.ones((15, 15), np.uint8)))
    sil = cv2.morphologyEx(sil, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cs = [q for q in cs if cv2.contourArea(q) > 2000]
    outl = [cv2.approxPolyDP(q, 1.2, True).reshape(-1, 2).tolist() for q in cs]
    ys, xs = np.nonzero(sil)
    regs = []
    for i in keep:
        m = (lab == i).astype(np.uint8)
        cc, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not cc: continue
        q = max(cc, key=cv2.contourArea)
        p = cv2.approxPolyDP(q, 1.0, True).reshape(-1, 2)
        if len(p) < 3: continue
        mb = m.astype(bool); px = a[mb].astype(np.float32); col = px.mean(0)
        x, y, w, h = cv2.boundingRect(q)
        sub = []
        if len(px) > 600:  # the cel shading inside the area (light / shadow tones not separated by a line): up to 2 more tones
            _c, lb, cen = cv2.kmeans(px, 3, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 2, cv2.KMEANS_PP_CENTERS)
            lb = lb.ravel(); cnt = np.bincount(lb, minlength=3); main = int(cnt.argmax()); col = cen[main]
            for j in range(3):
                if j == main or cnt[j] < max(150, .06 * len(px)) or np.abs(cen[j] - cen[main]).max() < 9: continue
                mm = np.zeros_like(m); mm[mb] = (lb == j).astype(np.uint8)
                mm = cv2.morphologyEx(mm, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
                for qq in cv2.findContours(mm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
                    if cv2.contourArea(qq) < 80: continue
                    pp = cv2.approxPolyDP(qq, 1.2, True).reshape(-1, 2)
                    if len(pp) >= 3: sub.append(dict(p=pp.tolist(), c=[int(v) for v in cen[j]]))
        regs.append(dict(p=p.tolist(), c=[int(v) for v in col], a=int(st[i, 4]), bb=[x, y, w, h], s=sub))
    inkc = a[lines.astype(bool)].mean(0) if lines.any() else np.array([20, 24, 40])
    inkc = a[(lines.astype(bool)) & (lum < 120)].mean(0) if ((lines.astype(bool)) & (lum < 120)).any() else inkc
    return outl, regs, [int(v) for v in inkc], (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def _wheels(regs, bb, view):
    """Tyres: darkish, roughly round regions in the lower part; a wheel = the tyre + the regions whose centre is inside it."""
    x0, y0, x1, y1 = bb; out = []
    for k, r in enumerate(regs):
        x, y, w, h = r['bb']; lum = sum(r['c']) / 3
        if lum > 150 or w < 25 or h < 25 or y + h < y0 + .55 * (y1 - y0): continue
        asp = w / h
        if view == 'side' and not (.75 < asp < 1.3): continue
        if view in ('34',) and not (.35 < asp < 1.3): continue
        if view in ('front', 'rear'): continue  # front / back: tyres are drawn as they are (they do not turn on screen)
        if r['a'] < .25 * w * h: continue  # a ring (tyre) - its own region is the ring only, still dense enough
        cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2, h / 2
        mem = [k]
        for j, s in enumerate(regs):
            if j == k: continue
            sx, sy, sw, sh = s['bb']; mx, my = sx + sw / 2, sy + sh / 2
            if ((mx - cx) / rx) ** 2 + ((my - cy) / ry) ** 2 < .8 and sw < w and sh < h: mem.append(j)
        out.append(dict(c=[cx, cy], r=[rx, ry], m=mem))
    # drop a wheel inside another one (a hub found as its own wheel)
    out = [q for q in out if not any(o is not q and o['r'][0] > q['r'][0] and abs(o['c'][0] - q['c'][0]) < o['r'][0] and abs(o['c'][1] - q['c'][1]) < o['r'][1] for o in out)]
    return out


def _views(img, lay):
    """The four drawings on the sheet: the four biggest blobs that are not background (a view can run past the sheet's middle,
    so no fixed quadrants), each cut out with a margin of background round it; named by where they sit (TL, TR, BL, BR)."""
    a = img.astype(np.int32); H, W = a.shape[:2]
    bg = np.median(np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3)]), 0)
    nb = (np.abs(a - bg).max(2) > 22).astype(np.uint8)
    nb = cv2.dilate(nb, np.ones((31, 31), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(nb)
    big = sorted(range(1, n), key=lambda i: -st[i, 4])[:4]
    out = {}
    for i in big:
        x, y, w, h = st[i, :4]; cx, cy = cen[i]
        k = (1 if cx > W / 2 else 0) + (2 if cy > H / 2 else 0)
        crop = np.empty((h + 40, w + 40, 3), np.uint8); crop[:] = bg.astype(np.uint8)
        m = (lab[y:y + h, x:x + w] == i)
        crop[20:20 + h, 20:20 + w][m] = img[y:y + h, x:x + w][m]
        out[lay[k]] = crop
    return out


def trace(name):
    fn, Lm, lay, left = VEH[name]
    img = np.asarray(Image.open(os.path.join(REF, fn)).convert('RGB'))
    qs = _views(img, lay)
    res = {}; side_px = None; hpx = None
    for v in ('side', 'front', 'rear', '34'):
        outl, regs, inkc, bb = _regions(qs[v])
        x0, y0, x1, y1 = bb
        if v == 'side': k = Lm * U / (x1 - x0); side_px = k; hpx = (y1 - y0) * k
        else: k = hpx / (y1 - y0)  # same height as the side view
        flip = -1.0 if (left and v in ('side', '34')) else 1.0
        cx = (x0 + x1) / 2
        def T(p): return [round(flip * (p[0] - cx) * k, 1), round((p[1] - y1) * k, 1)]
        whs = _wheels(regs, bb, v)
        hh_ = (y1 - y0)  # a turning wheel stands on the ground and is big (spoked wheels split into many areas are left as drawn)
        whs = [w_ for w_ in whs if abs(w_['c'][1] + w_['r'][1] - y1) < .06 * hh_ and w_['r'][1] > .1 * hh_]
        inw = set(j for w_ in whs for j in w_['m'])
        rr = []
        for j, r in enumerate(regs):
            rr.append(dict(p=[T(q) for q in r['p']], c=r['c'], a=round(r['a'] * k * k), w=next((wi for wi, w_ in enumerate(whs) if j in w_['m']), -1),
                           s=[dict(p=[T(q) for q in sb['p']], c=sb['c']) for sb in r['s']]))
        order = sorted(range(len(rr)), key=lambda j: -rr[j]['a'])
        res[v] = dict(outline=[[T(q) for q in o] for o in outl], regions=[rr[j] for j in order], ink=inkc,
                      wheels=[dict(c=T(w_['c']), r=[round(w_['r'][0] * k, 1), round(w_['r'][1] * k, 1)]) for w_ in whs],
                      w=round((x1 - x0) * k, 1), h=round((y1 - y0) * k, 1))
        # the body tone = the largest non-glass, non-tyre region's colour (recoloured by "color")
    big = [r for r in res['side']['regions'] if r['w'] < 0]
    res['body'] = big[0]['c'] if big else [180, 180, 170]
    res['length_m'] = Lm
    return res


if __name__ == '__main__':
    names = sys.argv[1:] or list(VEH)
    data = json.load(open(OUT)) if os.path.exists(OUT) else {"schema": "rm-vehicles/1"}
    data['note'] = ("10. 12. 2026: traced by postavy-vozidla/vehicle_trace.py from postavy-vozidla/ref_vehicles (ChatGPT references, our own "
                    "generic designs). Per vehicle and view: outline polygons, areas (polygon, tone, area, wheel index), wheels "
                    "(centre, radii). Units 400/m, ground 0, front +x. Drawn by engine/curtain_vehicles.py.")
    for nm in names:
        data[nm] = trace(nm)
        print(nm, {v: (len(data[nm][v]['regions']), len(data[nm][v]['wheels'])) for v in ('side', 'front', 'rear', '34')})
    json.dump(data, open(OUT, 'w'), separators=(',', ':'))
    print('->', OUT, os.path.getsize(OUT) // 1024, 'KB')
