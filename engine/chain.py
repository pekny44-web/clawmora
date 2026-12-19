"""3. 12. 2026 (plan etapa 1, claude/PLAN-ENGINE-COMRADEYOU.md): Verlet chains for things that hang and swing -
the end of a knitted scarf, the tied ends of a headscarf, a net bag in the hand.

Physics (metres, seconds, y down): Verlet integration with a fixed step of 1/120 s, gravity, linear air drag (a scarf end
trails behind a walking body: tan(angle) = drag * speed / g), velocity damping, exact segment lengths (8 relaxation passes),
a soft bend limit (node i to i+2 at least `bend` x 2 L) and a half-plane collision against the body (the scarf end rests
ON the chest, the headscarf ends stay behind the neck).

Determinism (STAV-ENGINE rule 29): a chain is always simulated from the start of its shot on the same time grid, whatever
frame is asked for first - every render, every segment, every worker gets exactly the same numbers. It starts 1.5 s before
the shot, already moving with the body (anchor extrapolated with its velocity at the first frame), so a shot that opens in
the middle of a walk opens with the scarf already trailing. Between two grid steps the positions are interpolated.

The anchor is the BODY's path in the world (engine/shots.py Actor._chain_body), not the drawn point: a constant offset
between the body and the drawn root changes nothing in the motion. The drawing code adds the chain's offsets (world px,
see offsets_px) to its own root point and maps them into its local frame with to_local() - so the body's lean, the
head's tilt, a turn's squeeze or the figure's width never bend gravity.

RM_CHAIN_OLD=1 = the old stiff drawings (scarf end, headscarf ends, net bag on a sine).
RM_NETBAG_OLD=1 = the first chain net bag of 3. 12. (small bag, short fast pendulum, stiff hand).
"""
import math
import os

import skia

DT = 1.0 / 120.0
G = 9.81
PRE = 1.5          # seconds simulated before the shot starts
PX_PER_M = 400.0   # engine/motion.py: 400 px per metre at s 1

OLD = os.environ.get("RM_CHAIN_OLD") == "1"
OLD_NB = os.environ.get("RM_NETBAG_OLD") == "1"   # 3. 12.: the first net bag pendulum (.21 m, stiff hand)

# name: (nodes, segment m, drag 1/s, damping per step, bend 0..1 (1 = straight), collide)
KINDS = {
    "scarf": (6, .062, 1.7, .012, .78, "front"),       # knitted end ~0.31 m, heavy: trails ~10 deg at 1 m/s
    "headscarf": (4, .032, 4.2, .03, .55, "back"),     # light cotton ends ~0.1 m at the nape: they flutter back
    "net_bag": (2, .36, .35, .03, 0.0, None),           # string bag: a pendulum from the hand (pivot - centre of mass); 3. 12. (user: slower): .21 -> .36 m
}
SOFT = {"net_bag": .18}
if OLD_NB: KINDS["net_bag"] = (2, .21, .35, .022, 0.0, None)  # 3. 12.: the hand gives (a soft arm, time constant s): a start or a stop no longer kicks the bag up


class Chain:
    def __init__(self, kind, body, t0):
        """body(t) -> (x m, y m, facing -1/0/1 for the collision); t0 = first frame of the shot."""
        self.kind = kind; self.n, self.L, self.drag, self.damp, self.bend, self.coll = KINDS[kind]
        self.body = body; self.ts = t0 - PRE; self.t0 = t0
        bx, by, _f = body(t0); bx2, by2, _ = body(t0 + DT); self.v0 = ((bx2 - bx) / DT, (by2 - by) / DT)
        ax, ay = self._anchor(self.ts)
        self.p = [(ax, ay + i * self.L) for i in range(self.n)]
        self.pp = [(px - self.v0[0] * DT, py - self.v0[1] * DT) for (px, py) in self.p]
        self.k = 0; self.prev = list(self.p); self.tau = SOFT.get(kind) if not OLD_NB else None; self.sa = (ax, ay)

    def _anchor(self, t):
        if t < self.t0:
            bx, by, _f = self.body(self.t0); return bx + self.v0[0] * (t - self.t0), by + self.v0[1] * (t - self.t0)
        bx, by, _f = self.body(t); return bx, by

    def _facing(self, t):
        return self.body(max(t, self.t0))[2]

    def _step(self):
        t = self.ts + (self.k + 1) * DT; ax, ay = self._anchor(t); d = self._facing(t)
        if self.tau:  # the soft arm: the pendulum hangs from a point that follows the hand a little late
            a_ = DT / (self.tau + DT); ax, ay = self.sa[0] + (ax - self.sa[0]) * a_, self.sa[1] + (ay - self.sa[1]) * a_; self.sa = (ax, ay)
        kd = 1.0 - self.damp; dr = self.drag * DT; g2 = G * DT * DT
        np_ = [(ax, ay)]; npp = [(ax, ay)]
        for i in range(1, self.n):
            x, y = self.p[i]; px, py = self.pp[i]; vx, vy = (x - px) * kd, (y - py) * kd
            vx -= vx * dr; vy -= vy * dr  # linear air drag on the world velocity
            np_.append((x + vx, y + vy + g2)); npp.append((x, y))
        hit = [False] * self.n
        for _ in range(8):  # relax: exact segment lengths, a soft bend limit, the body
            for i in range(self.n - 1):
                (x0, y0), (x1, y1) = np_[i], np_[i + 1]; dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1e-9; e = (L - self.L) / L
                if i == 0: np_[1] = (x1 - dx * e, y1 - dy * e)
                else: np_[i] = (x0 + dx * e * .5, y0 + dy * e * .5); np_[i + 1] = (x1 - dx * e * .5, y1 - dy * e * .5)
            if self.bend > 0:
                m = 2 * self.L * self.bend
                for i in range(self.n - 2):
                    (x0, y0), (x2, y2) = np_[i], np_[i + 2]; dx, dy = x2 - x0, y2 - y0; L = math.hypot(dx, dy) or 1e-9
                    if L < m:
                        e = (L - m) / L * (.25 if i else .5)
                        if i: np_[i] = (x0 + dx * e, y0 + dy * e)
                        np_[i + 2] = (x2 - dx * e, y2 - dy * e)
            if self.coll and d:  # |d| ramps in / out with the walk (engine/shots.py _chain_body): the body never pops the chain
                sd = 1.0 if d > 0 else -1.0; kd_ = min(1.0, abs(d))
                for i in range(1, self.n):
                    x, y = np_[i]; f = (x - ax) * sd; dn = y - ay
                    if self.coll == "front":  # the chest below the knot: up to ~4.5 cm in front of the throat, reached 12 cm down
                        lim = .045 * kd_ * min(1.0, max(0.0, dn) / .12)
                        if f < lim: np_[i] = (ax + sd * lim, y); hit[i] = True
                    elif f > -.004 * kd_: np_[i] = (ax - sd * .004 * kd_, y); hit[i] = True  # the headscarf ends stay behind the nape
        for i in range(1, self.n):  # a node pushed out by the body keeps no velocity into it (Verlet would turn the push into a fling)
            if hit[i]: npp[i] = (np_[i][0] - (ax - self.p[0][0]), npp[i][1])  # ... it moves on with the body
        self.prev = self.p; self.pp = npp; self.p = np_; self.k += 1

    def at(self, t):
        """node offsets from the anchor (metres) at time t."""
        kt = (t - self.ts) / DT
        if kt < self.k - 1:  # asked for an earlier time: start again (same grid -> same numbers)
            self.__init__(self.kind, self.body, self.t0)
        while self.k < kt: self._step()
        w = 1.0 - (self.k - kt)  # between prev (k - 1) and p (k)
        w = min(1.0, max(0.0, w)); ax0, ay0 = self.prev[0]; ax1, ay1 = self.p[0]
        return [((p1[0] - ax1) * w + (p0[0] - ax0) * (1 - w), (p1[1] - ay1) * w + (p0[1] - ay0) * (1 - w)) for p0, p1 in zip(self.prev, self.p)]


# ---- handing the state to the drawing code (kit.py, views.py, shots.py) ----------------------------------------------
_CUR = {}            # kind -> offsets in world px for the figure being drawn now
_M = [None]          # canvas matrix at the figure's level (world -> device), set by shots.py before draw_char


def offsets_px(offs, s):
    return [(ox * PX_PER_M * s, oy * PX_PER_M * s) for (ox, oy) in offs]


def to_local(c, vx, vy):
    """a world-px vector -> the current local frame of canvas c (linear part only)."""
    if _M[0] is None: return vx, vy
    p = _M[0].mapVector(vx, vy); inv = skia.Matrix()
    if not c.getTotalMatrix().invert(inv): return vx, vy
    q = inv.mapVector(p.x(), p.y()); return q.x(), q.y()


def local_pts(c, kind, x0, y0):
    """the chain of `kind` for the figure being drawn, as points in the local frame starting at (x0, y0); None = no chain."""
    o = _CUR.get(kind)
    if not o or OLD: return None
    out = []
    for (vx, vy) in o:
        lx, ly = to_local(c, vx, vy); out.append((x0 + lx, y0 + ly))
    return out


def smooth(pts, sub=4):
    """Catmull-Rom through the nodes (a knitted band bends, it has no corners)."""
    if len(pts) < 3: return list(pts)
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(sub):
            u = k / sub; u2, u3 = u * u, u * u * u
            out.append(tuple(.5 * (2 * p1[j] + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u3) for j in (0, 1)))
    out.append(pts[-1]); return out


def ribbon(pts, w0, w1):
    """a closed path of a band along pts, width w0 at the root narrowing / widening to w1 at the end."""
    n = len(pts); left, right = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]; tx, ty = b[0] - a[0], b[1] - a[1]; L = math.hypot(tx, ty) or 1e-9
        nx, ny = -ty / L, tx / L; w = (w0 + (w1 - w0) * i / max(1, n - 1)) / 2
        left.append((x + nx * w, y + ny * w)); right.append((x - nx * w, y - ny * w))
    p = skia.Path(); p.moveTo(*left[0])
    for q in left[1:]: p.lineTo(*q)
    for q in reversed(right): p.lineTo(*q)
    p.close(); return p, left, right
