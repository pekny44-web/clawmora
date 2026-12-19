"""7. 12. night: walking into depth on an art plate (chars with "to_y", or a walk act {"do": "walk", "to": x, "to_y": y}).

How it works (one idea, no second walk model): the figure keeps walking the engine's ordinary flat walk, in a *virtual* x at
its start scale, so speed (m/s, gait), step timing, feet locking, the stride ramp and the step sounds are the ones that are
already tested. The virtual distance is the real ground distance of the move, in metres. Each frame the figure is then
drawn through one transform: its root (virtual x, start feet row) -> the ground point it has reached, scaled by the
perspective at that point.

The ground is the plate's ground plane (art.py: horizon row, camera height cam_h). The plate's own scale rule
(px per metre = (y - horizon) / cam_h) fixes size but not depth, so a focal length is needed to turn a feet row into a
distance: "focal" (design px) in the shot or the plate entry, default a 50 deg horizontal field of view (2059 px). A
straight line on the screen is a straight line on the ground (perspective keeps lines), so the walk goes along the screen
segment, but evenly in metres - it slows down on screen as it goes away, as a real walk does.

Facing: mostly across the frame -> profile as before; mostly into depth (|depth| > 1.2 x |sideways|) -> "back" walking
away, "front" walking toward the camera. RM_DEPTHWALK_OLD=1 = to_y ignored (flat walk as before).
"""
import math, os

FOV_DEG = 50.0


def on():
    return os.environ.get("RM_DEPTHWALK_OLD") != "1"


class Ground:
    def __init__(self, hz, cam_h, focal, vx=960.0):
        self.hz, self.h, self.F, self.vx = float(hz), float(cam_h), float(focal), float(vx)

    def to_g(self, X, Y):
        """screen feet point (design px) -> ground (sideways m, depth m)"""
        Z = self.F * self.h / max(1.0, Y - self.hz)
        return (X - self.vx) * Z / self.F, Z

    def to_s(self, gx, gz):
        gz = max(.05, gz)
        return self.vx + gx * self.F / gz, self.hz + self.F * self.h / gz

    def dist(self, p, q):
        a, b = self.to_g(*p), self.to_g(*q)
        return math.hypot(b[0] - a[0], b[1] - a[1])


def ground_of(shot):
    """The ground of an art shot with a scaled plate, or (9. 12.) of an engine perspective set (persp.PERSP: estate_street,
    park61, prague_street, ...) with the set's own drawing camera (focal 700, vanishing point vx), else None."""
    pl = getattr(shot, "plate", None)
    if not pl:
        if os.environ.get("RM_DEPTHSET_OLD") == "1": return None
        sp = getattr(shot, "spec", {}) or {}
        try:
            from . import persp as _P
            p = _P.persp_for(sp.get("set"), sp)
        except Exception: p = None
        if not p: return None
        return Ground(p[0], p[1], float(sp.get("focal", 700.0)), float(sp.get("vx", 960.0)))
    from .art import horizon_of, CAM_H
    hz = horizon_of(pl)
    if hz is None: return None
    sp = getattr(shot, "spec", {}) or {}
    F = sp.get("focal", pl.get("focal"))
    F = float(F) if F else 960.0 / math.tan(math.radians(FOV_DEG / 2))
    return Ground(hz, float(pl.get("cam_h", CAM_H)), F)


def wants(d):
    """Does this char spec walk into depth?"""
    if not on(): return False
    if d.get("to_y") is not None or d.get("to_x") is not None: return True
    return any(isinstance(a, dict) and a.get("do") == "walk" and a.get("to_y") is not None for a in (d.get("acts") or []))


def prepare(d):
    """Char-level "to_y" / "to_x" (with or without "walk": [x0, x1]) -> one walk act, so there is a single code path.
    The walk starts at walk[0] (or x) and goes to (walk[1] / to_x / x, to_y / ground_y)."""
    if not on() or d.get("acts") or (d.get("to_y") is None and d.get("to_x") is None): return d
    d = dict(d); w = d.pop("walk", None)
    x0 = float(w[0]) if w else float(d.get("x", 960)); x1 = float(d.pop("to_x", w[1] if w else x0))
    act = {"do": "walk", "to": x1}
    if d.get("to_y") is not None: act["to_y"] = float(d.pop("to_y"))
    if d.get("at") is not None: act["at"] = d.pop("at")
    d["x"] = x0; d["acts"] = [act]
    return d


class Planner:
    """Used by Actor._build_acts: turns each screen walk target into the virtual flat walk target."""
    def __init__(self, gr, x, y, s, face):
        self.gr = gr; self.cur = (float(x), float(y)); self.s = s; self.dir = 1.0 if (face or 0) >= 0 else -1.0

    def plan(self, a, cx):
        from .motion import PX_PER_M
        X1 = float(a.get("to", self.cur[0])); Y1 = float(a.get("to_y", self.cur[1]))
        p0, p1 = self.cur, (X1, Y1); m = self.gr.dist(p0, p1)
        if abs(X1 - p0[0]) > 2: self.dir = 1.0 if X1 > p0[0] else -1.0
        g0, g1 = self.gr.to_g(*p0), self.gr.to_g(*p1); dgx, dgz = g1[0] - g0[0], g1[1] - g0[1]
        view = ("back" if dgz > 0 else "front") if abs(dgz) > 1.2 * abs(dgx) and m > .05 else None
        self.cur = p1
        return dict(a, to=cx + self.dir * max(m, .001) * PX_PER_M * self.s), dict(g0=p0, g1=p1, dview=view)


def place(actor, ts, A):
    """-> (X, Y, k, xr): the screen feet point reached at (slowmo) time ts, the scale against the start scale and the
    virtual root x it maps from. None before any depth walk."""
    gr = actor.gr; xr = A["x"] if A is not None else actor.x
    g = None
    for h in actor.acts or ():
        if h["do"] == "walk" and h.get("g0") is not None and h["t0"] <= ts: g = h
    if g is None: return None
    span = abs(g["x1"] - g["x0"])
    u = 0.0 if span < 1e-6 else max(0.0, min(1.0, abs(xr - g["x0"]) / span))
    if ts >= g["t1"]: u = 1.0
    a_, b_ = gr.to_g(*g["g0"]), gr.to_g(*g["g1"])
    X, Y = gr.to_s(a_[0] + (b_[0] - a_[0]) * u, a_[1] + (b_[1] - a_[1]) * u)
    k = (Y - gr.hz) / max(1.0, actor.y - gr.hz)
    return X, Y, k, xr


def map_pt(actor, t, x, y):
    """A point of the flat walk (virtual x, rows at the start scale) at raw shot time t -> the screen. Identity without a
    depth walk. Used for what is not drawn inside the figure's transform: the camera's root / head target."""
    if getattr(actor, "gr", None) is None: return x, y
    sm = float(actor.sh.spec.get("slowmo", 1.0) or 1.0); ts = actor.sh.t0 + (t - actor.sh.t0) * sm if sm != 1.0 else t
    P_ = place(actor, ts, actor.act_state(ts) if actor.acts else None)
    if P_ is None: return x, y
    X, Y, k, xr = P_
    return X + k * (x - xr), Y + k * (y - actor.y)
