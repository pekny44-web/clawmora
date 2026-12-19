"""4. 12. 2026 (P9): `python3 -m engine ingest <P>` - raw illustrations -> plates, cut-outs and a registry.

Input (the folder of the episode or of the shared library; P/art/raw/):
  sets/*.jpg|png   plates (finished illustrations of a place, no people, no text) -> art/sets/<id>.jpg
  cast/*.jpg|png   figures and things on a plain light background (or already with alpha) -> art/cast/<id>.png
  fg/*.png         full-frame foreground layers with alpha -> art/fg/<id>.png
  ingest.json      per file options: {"anna_sit": {"holes": true, "blue": false, "box": [x0, y0, x1, y1], "tol": 30}}
Output: art/assets.json (new entries are added with h_m / horizon = null, existing entries are never overwritten),
  art/ingest_sheet.jpg = every cut-out on a dark and a light background + a halo / tone report (look at it).
The cut-out is the pilot's: flood fill from the corners with a fixed range, shadow on the floor removed when it touches
the background, holes kept (holes: true), soft 1 px edge, then the edge colour is bled in from the inside (no light halo).
"""
import json, os, glob
import numpy as np, cv2

EXT = (".jpg", ".jpeg", ".png", ".webp")


def key(im, tol=30, blue=False, holes=False):
    """BGR image on a plain light background -> BGRA cut-out (the pilot's method, claude/pilot_cutout.py)."""
    h, w = im.shape[:2]; mask = np.zeros((h + 2, w + 2), np.uint8)
    for (x, y) in [(1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)]:
        if mask[y + 1, x + 1] == 0:
            cv2.floodFill(im.copy(), mask, (x, y), 0, (tol,) * 3, (tol,) * 3, cv2.FLOODFILL_MASK_ONLY | cv2.FLOODFILL_FIXED_RANGE | (255 << 8) | 8)
    bg = (mask[1:-1, 1:-1] > 0).astype(np.uint8)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    cand = ((hsv[..., 1] < 22) & (hsv[..., 2] > 105) & (hsv[..., 2] < 235) & (bg == 0)).astype(np.uint8)
    if blue: cand |= ((hsv[..., 0] >= 95) & (hsv[..., 0] <= 130) & (hsv[..., 1] >= 12) & (hsv[..., 1] <= 70) & (hsv[..., 2] > 115) & (bg == 0)).astype(np.uint8)
    if holes: bg[((hsv[..., 1] < 22) & (hsv[..., 2] > 185))] = 1
    n, lab = cv2.connectedComponents(cand, connectivity=8); touch = cv2.dilate(bg, np.ones((5, 5), np.uint8))
    for i in range(1, n):
        m = lab == i
        if touch[m].any() and m.sum() > 30: bg[m] = 1  # a shadow on the floor touching the background
    a = (1 - bg).astype(np.uint8) * 255
    a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(a)
    if n < 2: raise ValueError("nothing left after keying (is the background plain and light?)")
    keep = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); a = np.where(lab == keep, 255, 0).astype(np.uint8)
    if holes: sil = a.copy()
    else:
        cs, _ = cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); sil = np.zeros_like(a); cv2.drawContours(sil, cs, -1, 255, -1)
    sil = cv2.erode(sil, np.ones((3, 3), np.uint8)); sil = cv2.GaussianBlur(sil, (3, 3), 0)
    return np.dstack([im, sil])


def decontaminate(rgba, r=3):
    """Bleed the colour of the solid inside into the soft edge (no light fringe from the old background)."""
    a = rgba[..., 3]; inner = (cv2.erode((a > 245).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    if not inner.any(): return rgba
    w = inner.astype(np.float32); out = rgba.copy().astype(np.float32); k = 2 * r + 1
    for ch in range(3):
        num = cv2.GaussianBlur(rgba[..., ch].astype(np.float32) * w, (k, k), 0); den = cv2.GaussianBlur(w, (k, k), 0)
        fill = np.where(den > 1e-3, num / np.maximum(den, 1e-3), rgba[..., ch])
        out[..., ch] = np.where(inner, rgba[..., ch], fill)
    out = np.clip(out, 0, 255).astype(np.uint8); out[..., 3] = a; return out


def crop(rgba, pad=2):
    ys, xs = np.where(rgba[..., 3] > 10)
    if not len(ys): raise ValueError("empty alpha")
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(rgba.shape[0], ys.max() + 1 + pad), max(0, xs.min() - pad), min(rgba.shape[1], xs.max() + 1 + pad)
    return rgba[y0:y1, x0:x1]


def stats(rgba):
    """luma of the solid part and a halo score: edge pixels much lighter than the solid inside the edge = a light fringe."""
    a = rgba[..., 3]; solid = a > 245; luma = cv2.cvtColor(rgba[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    inner = float(luma[solid].mean()) if solid.any() else 0.0
    edge = (a > 40) & (a < 215); ring = cv2.dilate(solid.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~cv2.erode(solid.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    e = float(luma[ring & (a > 40)].mean()) if (ring & (a > 40)).any() else inner
    return dict(luma=round(inner, 1), halo=round(e - inner, 1), size=list(rgba.shape[1::-1]))


def ingest(P, only=None):
    root = os.path.join(P, "art"); raw = os.path.join(root, "raw")
    if not os.path.isdir(raw): print(f"no {raw}; put raw files in raw/sets, raw/cast, raw/fg"); return 1
    opts = json.load(open(os.path.join(raw, "ingest.json"))) if os.path.exists(os.path.join(raw, "ingest.json")) else {}
    reg_f = os.path.join(root, "assets.json"); reg = json.load(open(reg_f, encoding="utf-8")) if os.path.exists(reg_f) else {}
    for k in ("sets", "cast", "fg", "archive"): reg.setdefault(k, {})
    rep = []; sheet = []
    for kind, sub in (("sets", "sets"), ("cast", "cast"), ("fg", "fg")):
        os.makedirs(os.path.join(root, sub), exist_ok=True)
        for f in sorted(glob.glob(os.path.join(raw, sub, "*"))):
            if os.path.splitext(f)[1].lower() not in EXT: continue
            i = os.path.splitext(os.path.basename(f))[0]
            if only and i not in only: continue
            o = opts.get(i, {}); im = cv2.imread(f, cv2.IMREAD_UNCHANGED)
            if im is None: rep.append(f"{kind}/{i}: cannot read"); continue
            if o.get("box"): x0, y0, x1, y1 = o["box"]; im = im[y0:y1, x0:x1]
            try:
                if kind == "sets":
                    h, w = im.shape[:2]; out = f"sets/{i}.jpg"; cv2.imwrite(os.path.join(root, out), im[..., :3], [cv2.IMWRITE_JPEG_QUALITY, 95])
                    e = reg["sets"].setdefault(i, {}); e.setdefault("file", out); e.setdefault("horizon", None); e.setdefault("ref", None)
                    e["size"] = [w, h]
                    if w < 1920: rep.append(f"sets/{i}: {w}x{h} px - below 1920 wide; a camera move or a crop will be soft (ideal 2560x1440)")
                    if abs(w / h - 16 / 9) > .02: rep.append(f"sets/{i}: aspect {w / h:.3f} is not 16:9 (it is cover-cropped)")
                elif kind == "fg":
                    if im.ndim < 3 or im.shape[2] < 4: rep.append(f"fg/{i}: no alpha channel"); continue
                    out = f"fg/{i}.png"; cv2.imwrite(os.path.join(root, out), im); e = reg["fg"].setdefault(i, {}); e.setdefault("file", out)
                else:
                    has_a = im.ndim == 3 and im.shape[2] == 4 and (im[..., 3] < 250).mean() > .02
                    rgba = im if has_a else key(im[..., :3], int(o.get("tol", 30)), bool(o.get("blue")), bool(o.get("holes")))
                    rgba = crop(decontaminate(rgba)); out = f"cast/{i}.png"; cv2.imwrite(os.path.join(root, out), rgba)
                    st = stats(rgba); e = reg["cast"].setdefault(i, {}); e.setdefault("file", out); e.setdefault("h_m", None); e.setdefault("facing", None); e.setdefault("pose", None)
                    e["size"] = st["size"]; e["luma"] = st["luma"]
                    if st["halo"] > 28: rep.append(f"cast/{i}: light edge (halo score {st['halo']}); try tol / holes in raw/ingest.json")
                    if rgba.shape[0] < 400: rep.append(f"cast/{i}: only {rgba.shape[0]} px tall; soft when large")
                    sheet.append((i, rgba, st))
            except Exception as ex:
                rep.append(f"{kind}/{i}: {type(ex).__name__}: {ex}")
    json.dump(reg, open(reg_f, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if sheet: contact_sheet(os.path.join(root, "ingest_sheet.jpg"), sheet)
    for k in ("sets", "cast"):
        miss = [i for i, e in reg[k].items() if (k == "sets" and e.get("horizon") is None and not e.get("ref")) or (k == "cast" and not e.get("h_m"))]
        if miss: rep.append(f"assets.json {k}: set {'horizon (or ref)' if k == 'sets' else 'h_m'} for: {', '.join(miss)}")
    print(f"ingest: {len(reg['sets'])} plates, {len(reg['cast'])} cut-outs, {len(reg['fg'])} foregrounds -> {reg_f}")
    for r in rep: print("NOTE:", r)
    return 0


def contact_sheet(path, items, th=360):
    tiles = []
    for i, rgba, st in items:
        h, w = rgba.shape[:2]; s = th / h; im = cv2.resize(rgba, (max(1, int(w * s)), th), interpolation=cv2.INTER_AREA); a = im[..., 3:] / 255.0
        row = []
        for bgc in ((55, 55, 55), (235, 235, 235)):
            b = np.full(im.shape[:2] + (3,), bgc, np.float32); row.append((im[..., :3] * a + b * (1 - a)).astype(np.uint8))
        t = np.hstack(row); t = cv2.copyMakeBorder(t, 28, 6, 6, 6, cv2.BORDER_CONSTANT, value=(40, 40, 40))
        cv2.putText(t, f"{i}  halo {st['halo']}  luma {st['luma']}", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, .5, (230, 230, 230), 1, cv2.LINE_AA); tiles.append(t)
    rows = []; cur = []; wsum = 0
    for t in tiles:
        if wsum + t.shape[1] > 2200 and cur: rows.append(cur); cur = []; wsum = 0
        cur.append(t); wsum += t.shape[1]
    if cur: rows.append(cur)
    out = []
    for r in rows:
        hh = max(t.shape[0] for t in r); r = [cv2.copyMakeBorder(t, 0, hh - t.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(40, 40, 40)) for t in r]; out.append(np.hstack(r))
    ww = max(o.shape[1] for o in out); out = [cv2.copyMakeBorder(o, 0, 0, 0, ww - o.shape[1], cv2.BORDER_CONSTANT, value=(40, 40, 40)) for o in out]
    cv2.imwrite(path, np.vstack(out), [cv2.IMWRITE_JPEG_QUALITY, 90])


def key_sky(im, cut_row, tol=9.0, strip=120, feather=24):
    """5. 12. (P10): BGR plate with a graded sky -> BGRA layer: the sky is keyed out per row (the reference colour of every row is the
    median of the left strip, so a gradient sky does not leave a band), everything below `cut_row` (source px; the ground the
    buildings stand on, which another layer provides) fades out over `feather` rows. Only sky connected to the top edge is removed."""
    h, w = im.shape[:2]; lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    ref = np.median(lab[:, :strip, :], axis=1)                       # (h, 3): one sky colour per row
    ref = cv2.GaussianBlur(ref.reshape(h, 1, 3), (1, 0), 6).reshape(h, 3)
    d = np.sqrt(((lab - ref[:, None, :]) ** 2).sum(2)); cand = (d < tol).astype(np.uint8)
    cand[int(cut_row):] = 0
    n, lb, st, _ = cv2.connectedComponentsWithStats(cand, connectivity=4); top = set(np.unique(lb[0][lb[0] > 0]).tolist())
    big = {i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 1200}  # a pocket of sky closed off by a wire / roof line is sky too
    sky = np.isin(lb, list(top | big)).astype(np.uint8) if (top or big) else np.zeros((h, w), np.uint8)
    sky = cv2.dilate(cv2.morphologyEx(sky, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), np.ones((3, 3), np.uint8))  # +1 px: no light fringe on wires and roof lines
    a = (1 - sky).astype(np.float32); a = cv2.GaussianBlur(a, (3, 3), 0)
    rows = np.arange(h, dtype=np.float32); fade = np.clip((int(cut_row) - rows) / max(1.0, feather), 0, 1)[:, None]
    a = (a * fade * 255).astype(np.uint8)
    return decontaminate(np.dstack([im, a]), 3)
