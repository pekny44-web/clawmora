import cv2, numpy as np, sys
for f in sys.argv[1:]:
    cap = cv2.VideoCapture(f); prev = None; d = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev is not None: d.append(float((np.abs(g - prev) > 30).sum()) / 100)
        prev = g
    d = np.array(d); out = []
    for i in range(2, len(d) - 2):
        loc = np.median(np.r_[d[i-2:i], d[i+1:i+3]])
        if d[i] > 3 * loc + 8: out.append((i + 1, round(float(d[i]), 2), round(float(loc), 2)))
    print(f.split('/')[-1], len(d) + 1, "frames; pops:", out)
