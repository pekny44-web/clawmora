"""Explosions for set shots (9. 12. 2026, user: "efekt, výbuch ... budeme využívat i nadále").

story.json, any set shot:  "blast": {"at": "word", "x": 1200, "y": 1050, "size_m": 2.5, "dist": "mid"}  (or a list of them)

  at      cue word (default 0.5 s into the shot)
  x, y    ground point in set px (y default = the set's floor, else 1050)
  size_m  fireball radius in metres (default 1.5 mid, 6 far); converted with the set's px/m (engine/scale.py).
          "r" (px) overrides; without px/m and without "r" the radius is 280 px and `plan` says so.
  dist    "mid"  full sequence in the set: flash, fireball, shock ring, ground surge, smoke that breaks up, debris, scorch mark, wisps
          "far"  on the horizon: small flash and fire, a smoke column that stays to the end of the shot, sound later (343 m/s)
          "near" off screen (tunnel, cellar, room next door): light from one side, haze, grit and dust falling from above
  indoor  sound tail (default: the set is not outdoor)
  side    near only: "left" / "right" = a flash of light through an opening on that side (default none: underground)
  ceiling near only: y the dust falls from (default the set's info "ceiling", else the top of the frame);
          x0, x1 the span, streams (6), grit (70), flicker (true: the bulbs dip and flicker)
  layer   "back" (default for mid / far: behind the figures) or "front" (over them); near is always front
  debris  number of chunks (mid, default 10), fire (default true), mark (scorch, default true), wisps (default true)
  dist_m  far only: distance for the sound delay (default 600 m; "delay" in s overrides)
  shake   true = one short camera jolt like the stamp's (default false: INSTRUKCE Camera "no shake")
  seed    variation (default from the shot number)

Craft (research 9. 12.): an explosion = flash, fire, smoke, debris; fire lives inside the smoke only briefly;
first hits on ones, the rest on twos; smoke breaks up through holes that grow; dark ink outline around the smoke
(the channel's "letter" look), self-traced darker outline on the fire. Violence stays implied: `plan` checks that
no figure stands inside the blast (CHECK line). One flash only (photosensitivity)."""
import math
import numpy as np
import skia
from .kit import W, H, FPS, INK, LW, C, fp, ink, rgb, ease, ease_out, lerp, K

G = 9.81
TWOS = FPS / 2.0
SMOKE = ('#5A4E47', '#8C7F74')      # base, light side
SMOKE_FAR = ('#7D7570', '#A39A92')
DUST = ('#9E8A74', '#C2B19A')
FIRE = ('#FFF6CC', '#FFD447', '#FF8A2B', '#D9461E')
FIRE_LINE = '#8A2E12'
FLASH = '#FFF3D6'


def _h(*k):
    """Deterministic 0..1 noise (no Python hash: renders must repeat exactly)."""
    s = 0.0
    for i, v in enumerate(k): s += float(v) * (12.9898 + 31.7 * i)
    x = math.sin(s) * 43758.5453; return x - math.floor(x)


def _mixc(a, b, k):
    ra, rb = rgb(a), rgb(b); k = min(max(k, 0.0), 1.0)
    return tuple(int(ra[i] + (rb[i] - ra[i]) * k) for i in range(3))


def _drawn(tau, ones=.15):
    """Hold the drawing on twos after the first hits (classic FX timing)."""
    if tau < ones: return tau
    return ones + math.floor((tau - ones) * TWOS) / TWOS


class Blast:
    def __init__(self, shot, d, i):
        self.d = d; self.i = i; self.dist = d.get("dist", "mid")
        if self.dist not in ("mid", "far", "near"):
            shot.tl.warn.append(f"shot {shot.sh.get('k')}: blast dist '{self.dist}' unknown (mid, far, near) -> mid"); self.dist = "mid"
        self.t = shot.cue(d.get("at"), .5)
        self.seed = int(d.get("seed", (shot.sh.get("k", 0) or 0) * 97 + i * 13 + 7))
        self.layer = "front" if self.dist == "near" else d.get("layer", "back")
        self.indoor = d.get("indoor")
        self.R = None; self._geo = False; self.ppm = None; self.src = None
        self._deb = None

    # ---- geometry (lazy: the set's info is known only after prepare)
    def geo(self, shot):
        if self._geo: return
        self._geo = True
        info = getattr(shot, "info", None) or {}
        self.y = float(self.d.get("y", info.get("floor") or 1050)); self.x = float(self.d.get("x", W * .6))
        try:
            from . import scale as _S
            self.ppm, self.src = _S.px_per_m(shot)
        except Exception: self.ppm = None
        if self.d.get("r"): self.R = float(self.d["r"])
        elif self.ppm: self.R = float(self.d.get("size_m", 6.0 if self.dist == "far" else 1.5)) * self.ppm
        else: self.R = 280.0
        self.gpx = G * (self.ppm or self.R / 2.5)   # gravity in px/s^2
        if self.indoor is None:
            atmo = getattr(shot, "atmo", None); self.indoor = not (atmo is not None and atmo.outdoor)

    def sound(self, shot):
        """(name, time) for the mix. "sound": false = silent (e.g. clay trickling from the roof while digging)."""
        if self.d.get("sound", True) is False: return []
        if self.dist == "far":
            dl = float(self.d.get("delay", float(self.d.get("dist_m", 600)) / 343.0)); return [("blast_far", self.t + dl)]
        if self.dist == "near": return [("blast_near", self.t)]
        out = [("blast_in" if self._indoor_guess(shot) else "blast", self.t)]
        if int(self.d.get("debris", 10)) > 0: out.append(("debris", self.t + .55))
        return out

    def _indoor_guess(self, shot):
        if self.indoor is not None: return bool(self.indoor)
        return shot.setname not in ("street", "skyline", "estate_street", "estate_court", "prague_street", "park", "park61",
                                    "border61", "yard64", "square68", "square68_flat", "petrol_station", "bus_stop", "forest", "warsaw_parade", "garage_row")

    # ---- drawing
    def draw(self, shot, c, t, layer):
        tau = t - self.t
        if tau < 0: return
        self.geo(shot)
        if self.dist == "near":
            if layer == "front": self._near(shot, c, tau)
            return
        if layer == "front": self._light(shot, c, tau)
        if layer != self.layer: return
        if self.dist == "far": self._far(shot, c, tau)
        else: self._mid(shot, c, tau)

    # light on everything (front pass): one flash + warm glow while the fire lives
    def _light(self, shot, c, tau):
        R, x, y = self.R, self.x, self.y; cy = y - R * .8
        if self.dist == "mid" and tau < .14:
            a = (0.9 if shot.night else 0.72) * (1 - tau / .14) ** 1.6
            c.drawRect(skia.Rect(-2000, -2000, W + 2000, H + 2000), fp(FLASH, 255 * a))
        g = (1 - K(tau, .05, .9 if self.dist == "mid" else .6)) * (1.0 if self.dist == "mid" else .55) * (1.3 if shot.night else 1.0)
        if g > 0:
            rr = R * (3.2 if self.dist == "mid" else 4.0)
            p = skia.Paint(AntiAlias=True); p.setBlendMode(skia.BlendMode.kScreen)
            p.setShader(skia.GradientShader.MakeRadial(skia.Point(x, cy), rr, [C((255, 170, 80), int(150 * min(g, 1))), C((255, 120, 40), 0)], [0.0, 1.0]))
            c.drawCircle(x, cy, rr, p)

    # ---- puffs: union outline, fills, light side clipped to each puff
    def _puffs(self, c, P, base, light, lw, alpha=1.0, holes=()):
        if not P: return
        lay = alpha < .999 or holes
        if lay: c.saveLayer(None, fp('#000000', 255 * alpha) if alpha < .999 else None)
        for (px, py, r, _) in P: c.drawCircle(px, py, r + lw * .5, fp(INK) if lw else fp(base))
        for (px, py, r, tint) in P: c.drawCircle(px, py, r - lw * .5 if lw else r, fp(tint or base))
        for (px, py, r, _) in P:
            c.save(); pth = skia.Path(); pth.addCircle(px, py, max(r - lw * .5, 1)); c.clipPath(pth, doAntiAlias=True)
            c.drawCircle(px - r * .2, py - r * .24, r * .78, fp(light)); c.restore()
        for (hx_, hy_, hr) in holes:
            if hr <= 1: continue
            if lw:
                pr = fp(INK); pr.setBlendMode(skia.BlendMode.kSrcATop); c.drawCircle(hx_, hy_, hr + lw * .5, pr)  # ring only where smoke is
            p = skia.Paint(AntiAlias=True); p.setBlendMode(skia.BlendMode.kClear); c.drawCircle(hx_, hy_, hr - lw * .5 if lw else hr, p)
        if lay: c.restore()

    def _mid(self, shot, c, tau):
        R, x, y, s = self.R, self.x, self.y, self.seed; d = self.d; lw = LW
        cy = y - R * .7; tq = _drawn(tau); dn = int(tq * TWOS)
        smoke_s = float(d.get("smoke_s", 3.6))
        # scorch mark (stays)
        if d.get("mark", True) and tau > .25:
            c.drawOval(skia.Rect(x - R * 1.15, y - R * .17, x + R * 1.15, y + R * .17), fp('#2A2420', 170 * K(tau, .25, .5)))
        # ground ring (shock)
        if tau < .4:
            u = ease_out(tau / .4); rx = R * (.4 + 2.7 * u); ry = rx * .18
            c.drawOval(skia.Rect(x - rx, y - ry, x + rx, y + ry), ink(max(1.0, 11 * (1 - u)), '#F3E9D2', 230 * (1 - u)))
        if tau < .28:
            u = ease_out(tau / .28); rr = R * (.6 + 1.9 * u)
            c.drawCircle(x, cy, rr, ink(max(1.0, 7 * (1 - u)), '#FFFFFF', 160 * (1 - u)))
        # ground surge: low dust rolling out to both sides
        P = []
        for k in range(16):
            tb = .05 + .15 * _h(s, k, 1); ta = tq - tb
            if ta <= 0: continue
            sg = -1 if k % 2 else 1; v = (1.5 + 1.8 * _h(s, k, 2)) * R; kd = 2.2
            life = 2.0 + .8 * _h(s, k, 3); r = R * (.12 + .12 * _h(s, k, 4)) * ease_out(ta / .3) * (1 - ease(K(ta, life * .4, life * .6)))
            px = x + sg * (R * .3 + v * (1 - math.exp(-kd * ta)) / kd); py = y - r * .7 - R * .08 * ta
            r *= 1 + .03 * (_h(s, k, dn) - .5)
            if r > 2: P.append((px, py, r, None))
        self._puffs(c, P, DUST[0], DUST[1], lw * .8)
        # debris (behind the cloud while in the air, rubble stays)
        if int(d.get("debris", 10)) > 0: self._debris(c, tq if tau > .15 else tau)
        # smoke cluster
        P = []; holes = []
        for k in range(22):
            a = math.radians(-175 + 170 * _h(s, k, 5)); tb = .03 + .14 * _h(s, k, 6); ta = tq - tb
            if ta <= 0: continue
            sp_ = (.6 + .8 * _h(s, k, 7)) * R; kd = 3.0; trav = sp_ * (1 - math.exp(-kd * ta)) / kd
            rise = (.12 + .14 * _h(s, k, 8)) * R * ta; wind = float(d.get("wind", .12)) * R * ta
            brk = 1.2 + .6 * _h(s, k, 9); L = smoke_s * (.7 + .3 * _h(s, k, 10))
            sep = R * .35 * ease(K(ta, brk, L - brk)) ** 1.5
            ox, oy = math.cos(a), math.sin(a)
            px = x + ox * (R * .25 + trav + sep) + wind; py = cy + oy * (R * .25 + trav + sep) - rise
            r = R * (.28 + .18 * _h(s, k, 11)) * ease_out(ta / .3) * (1 - ease(K(ta, brk, L - brk)))
            r *= 1 + .035 * (_h(s, k, dn, 2) - .5)
            if r <= 2: continue
            tint = _mixc('#B5562A', SMOKE[0], K(ta, .15, .6))   # underside lit by the fire at first
            P.append((px, py, r, tint))
        for k in range(4):   # holes: weak spots from the peak on, growing until the cloud falls apart
            ta = tq - (.9 + .3 * _h(s, k, 12))
            if ta <= 0: continue
            a = math.radians(-150 + 120 * _h(s, k, 13)); dd = R * (.25 + .3 * _h(s, k, 14))
            holes.append((x + math.cos(a) * dd + float(d.get("wind", .12)) * R * tq, cy + math.sin(a) * dd - .18 * R * tq, R * .3 * ease(K(ta, 0, smoke_s - 1.0))))
        if d.get("fire", True) and .22 <= tau < .9: self._fire(c, tau)   # from here the soot is over the fire
        fade = 1 - K(tau, smoke_s * .82, smoke_s * .18)
        if fade > 0: self._puffs(c, P, SMOKE[0], SMOKE[1], lw, fade, holes)
        if d.get("fire", True) and tau < .22: self._fire(c, tau)
        # sparks on ones
        if tau < .35:
            for k in range(8):
                a = math.radians(-175 + 170 * _h(s, k, 19)); v = R * (4 + 3 * _h(s, k, 20)); tt = tau
                x1 = x + math.cos(a) * v * tt; y1 = cy + math.sin(a) * v * tt + .5 * self.gpx * tt * tt
                x0 = x + math.cos(a) * v * max(tt - .05, 0); y0 = cy + math.sin(a) * v * max(tt - .05, 0)
                c.drawLine(x0, y0, x1, y1, ink(3.0, '#FFE08A', 255 * (1 - tau / .35)))
        # lingering wisps from the crater
        if d.get("wisps", True) and tau > 1.0: self._wisps(c, tq, x, y - R * .1, R * .13, SMOKE, start=1.2)

    def _fire(self, c, tau):
        R, x, y, s = self.R, self.x, self.y, self.seed; cy = y - R * .7
        if tau < .1:   # starburst on ones
            u = tau / .1; ro = R * (1.5 - .5 * u); ri = R * .55; pth = skia.Path(); n = 11
            for j in range(2 * n):
                rr_ = ro * (.75 + .25 * _h(s, j, 15)) if j % 2 == 0 else ri; aa = math.pi * j / n + .3
                (pth.moveTo if j == 0 else pth.lineTo)(x + math.cos(aa) * rr_, cy + math.sin(aa) * rr_)
            pth.close(); c.drawPath(pth, fp(FIRE[0], 255 * (1 - u * .5)))
        F = []
        for k in range(9):
            a = 2 * math.pi * _h(s, k, 16); ta = tau - .02 * _h(s, k, 17)
            if ta <= 0: continue
            trav = (1.8 * R) * (1 - math.exp(-6 * ta)) / 6
            r = R * (.3 + .15 * _h(s, k, 18)) * ease_out(ta / .1) * (1 - ease(K(ta, .15, .4)))
            if r > 2: F.append((x + math.cos(a) * (R * .15 + trav), cy + math.sin(a) * (R * .15 + trav) - R * .15 * ta, r))
        hot = K(tau, .05, .45)
        outer = _mixc(FIRE[1], FIRE[3], hot); inner = _mixc(FIRE[0], FIRE[2], hot)
        for (px, py, r) in F: c.drawCircle(px, py, r + 2.5, fp(FIRE_LINE))
        for (px, py, r) in F: c.drawCircle(px, py, r - 1.5, fp(outer))
        for (px, py, r) in F: c.drawCircle(px - r * .12, py + r * .1, r * .62, fp(inner))

    def _wisps(self, c, tq, x, y, size, cols, start=1.0, every=.6, life=2.4, lw=LW * .45, rise=1.0):
        """Thin smoke still leaving the crater: small separate puffs that rise, drift and fade (not one column)."""
        s = self.seed; n0 = int(max(0.0, tq - start - life) / every)
        for e in range(n0, int((tq - start) / every) + 1):
            ta = tq - start - e * every
            if ta <= 0 or ta > life: continue
            r = size * (.5 + .5 * ease_out(ta / .8)) * (1 - .5 * K(ta, life * .5, life * .5))
            px = x + (_h(s, e, 21) - .5) * size * 3 + .9 * size * ta; py = y - rise * size * 3 * ta
            a = .75 * (1 - K(ta, life * .35, life * .65)) * K(ta, 0, .3)
            if r > 1.5 and a > .02: self._puffs(c, [(px, py, r, None)], cols[0], cols[1], lw, a)

    def _debris(self, c, tau):
        if self._deb is None:
            s = self.seed; R = self.R; n = int(self.d.get("debris", 10)); dt = 1 / 240.; T = 6.0; ppm = self.ppm or R / 2.5
            self._deb = []
            for k in range(n):
                a = math.radians(-160 + 140 * _h(s, k, 22)); v = (4 + 7 * _h(s, k, 23)) * ppm
                px, py = self.x + math.cos(a) * R * .3, self.y - R * .8 + math.sin(a) * R * .3; vx, vy = math.cos(a) * v, math.sin(a) * v
                rot = 0.0; w = (_h(s, k, 24) - .5) * 14; tr = []; bounces = 0
                for _ in range(int(T / dt)):
                    vy += self.gpx * dt; px += vx * dt; py += vy * dt; rot += w * dt
                    if py >= self.y and vy > 0:
                        py = self.y; bounces += 1; vy = -vy * .3 if bounces < 2 else 0.0; vx *= .5 if bounces < 2 else 0.0; w = w * .5 if bounces < 2 else 0.0
                    tr.append((px, py, rot))
                sz = R * (.035 + .05 * _h(s, k, 25)); nv = 5 + int(2 * _h(s, k, 26))
                shp = [(math.cos(2 * math.pi * j / nv) * sz * (.6 + .4 * _h(s, k, j, 27)), math.sin(2 * math.pi * j / nv) * sz * (.6 + .4 * _h(s, k, j, 28))) for j in range(nv)]
                self._deb.append((tr, shp, sz))
        i = min(int(tau * 240), int(6.0 * 240) - 1)
        for tr, shp, sz in self._deb:
            px, py, rot = tr[i]; cs, sn = math.cos(rot), math.sin(rot); pth = skia.Path()
            for j, (u, v) in enumerate(shp): (pth.moveTo if j == 0 else pth.lineTo)(px + u * cs - v * sn, py - sz * .55 + u * sn + v * cs)
            pth.close(); c.drawPath(pth, fp('#3B332E')); c.drawPath(pth, ink(3.0))

    def _far(self, shot, c, tau):
        R, x, y, s = self.R, self.x, self.y, self.seed; tq = _drawn(tau); lw = LW * .5
        if tau < .12:   # small local flash
            u = tau / .12; c.drawCircle(x, y - R * .4, R * (1.2 - .4 * u), fp(FIRE[0], 255 * (1 - u)))
        P = []; every = .12
        for e in range(int(tq / every) + 1):   # the column: fast at first, then slow, spreading at the top
            tb = e * every if e * every < 2.0 else 2.0 + (e * every - 2.0) * 3.0
            ta = tq - tb
            if ta <= 0: continue
            up = R * (2.2 * (1 - math.exp(-.8 * ta)) / .8 + .25 * ta)
            spread = R * (.4 + .9 * min(ta / 4, 1)) * (1 - math.exp(-.5 * ta)) * (1 if _h(s, e, 30) > .5 else -1) * _h(s, e, 31)
            px = x + spread + float(self.d.get("wind", .25)) * R * ta; py = y - R * .3 - up
            r = R * (.35 + .8 * (1 - math.exp(-.5 * ta))) * (1 + .04 * (_h(s, e, int(tq * TWOS)) - .5))
            P.append((px, py, r, None))
        if tau < .8:
            for (px, py, r, _) in P[:5]: c.drawCircle(px, py, r * .8, fp(_mixc(FIRE[1], FIRE[3], tau / .8)))
        cols = SMOKE_FAR if shot.time == "day" else ('#3E3739', '#5E5557')
        self._puffs(c, P, cols[0], cols[1], lw, .95)

    def _near(self, shot, c, tau):
        """Off screen: the lights flicker, dust trickles from the ceiling in thin streams, grit falls, a haze hangs.
        Light from one side only when "side" is left / right (through an opening); underground there is none."""
        d = self.d; s = self.seed; side = d.get("side"); ppm = self.ppm or 320.0; info = getattr(shot, "info", None) or {}
        floor = float(info.get("floor") or 1050); top = float(d.get("ceiling", info.get("ceiling", -40)))
        x0, x1 = float(d.get("x0", -100)), float(d.get("x1", W + 100))
        if d.get("flicker", True) and tau < .9:   # the bulbs dip and flicker (dark frames), on ones
            fl = [0, .55, .2, .7, 0, .35, 0, .5, .15, 0, .3, 0, 0, .2, 0, 0, .1, 0, 0, 0][min(int(tau * FPS), 19)] if FPS else 0
            if fl: c.drawRect(skia.Rect(-2000, -2000, W + 2000, H + 2000), fp('#000000', 255 * fl * (1 - tau / .9)))
        if side in ("left", "right") and tau < .35:   # light through an opening on that side
            a = (1 - tau / .35) ** 1.4 * (.75 if shot.night else .55)
            pts = {"left": ((-200, H / 2), (W * .7, H / 2)), "right": ((W + 200, H / 2), (W * .3, H / 2))}[side]
            p = skia.Paint(AntiAlias=True); p.setBlendMode(skia.BlendMode.kScreen)
            p.setShader(skia.GradientShader.MakeLinear([skia.Point(*pts[0]), skia.Point(*pts[1])], [C(rgb('#FFD9A0'), int(255 * a)), C((255, 200, 140), 0)], [0.0, 1.0]))
            c.drawRect(skia.Rect(-2000, -2000, W + 2000, H + 2000), p)
        hz = 60 * K(tau, .15, .6) * (1 - K(tau, 1.8, 3.5))   # dust haze hangs, then settles
        if hz > 0: c.drawRect(skia.Rect(-2000, -2000, W + 2000, H + 2000), fp('#9A8670', hz))
        span = floor - top
        for k in range(int(d.get("streams", 6))):   # thin streams of dust trickling down between the boards
            tb = .05 + .35 * _h(s, k, 46); ta = tau - tb; dur = 1.2 + 1.4 * _h(s, k, 47)
            if ta <= 0 or ta > dur: continue
            px = lerp(x0 + 120, x1 - 120, _h(s, k, 48)); head = min(top + .5 * G * ppm * ta * ta, floor)
            tail = top if ta < dur * .6 else min(top + .5 * G * ppm * (ta - dur * .6) ** 2, floor)
            wd = (18 + 14 * _h(s, k, 49)) * (1 - .5 * K(ta, 0, dur)); a = 150 * (1 - K(ta, dur * .7, dur * .3))
            if head - tail > 2:
                p = skia.Paint(AntiAlias=True)
                p.setShader(skia.GradientShader.MakeLinear([skia.Point(px, tail), skia.Point(px, head)], [C(rgb(DUST[1]), int(a)), C(rgb(DUST[1]), int(a * .35))], [0.0, 1.0]))
                pth = skia.Path(); pth.moveTo(px - wd * .5, tail); pth.lineTo(px + wd * .5, tail); pth.lineTo(px + wd * .8, head); pth.lineTo(px - wd * .8, head); pth.close()
                c.drawPath(pth, p)
            if head >= floor - 1:   # a small puff where it lands
                tl = ta - math.sqrt(2 * span / (G * ppm)); r = 26 * ease_out(tl / .4) * (1 - K(tl, .6, 1.2))
                if r > 2: self._puffs(c, [(px - r * .9, floor - r * .35, r * .6, None), (px, floor - r * .5, r * .75, None), (px + r * .8, floor - r * .3, r * .55, None)], DUST[0], DUST[1], LW * .45, .8)
        for k in range(int(d.get("grit", 70))):   # grit and pebbles, on ones (they are fast)
            tb = .05 + 1.3 * _h(s, k, 43) ** 1.5; ta = tau - tb
            if ta <= 0: continue
            px = lerp(x0, x1, _h(s, k, 44)); py = top + .5 * G * ppm * ta * ta
            if py > floor: continue
            big = _h(s, k, 45) > .85; sz = 6 if big else 2.5
            if big: c.drawCircle(px, py, sz, fp('#3B332E')); c.drawCircle(px, py, sz, ink(2.0))
            else: c.drawLine(px, py - 14 * min(ta * 4, 1), px, py, ink(sz, '#6E6152', 200))


class Flashes:
    """9. 12.: gunfire as light only (channel: violence implied; Tunnel 57 colour script "red-orange flashes only as light").
    "flashes": {"at": "word", "n": 4, "every": .3, "side": "left", "color": "#FF7A3A", "sfx": "gunshot"} - each flash 2 frames
    of warm light from that side over the whole frame, uneven spacing; "sfx" (optional) = a library sound per flash."""
    layer = "front"

    def __init__(self, shot, d, i):
        self.d = d; self.i = i; t0 = shot.cue(d.get("at"), .5); n = int(d.get("n", 4)); ev = float(d.get("every", .3))
        self.ts = [t0 + k * ev * (.7 + .6 * _h(i, k, 50)) for k in range(n)]
        self.side = d.get("side", "left"); self.col = rgb(d.get("color", "#FF7A3A")); self.x = 0.0; self.R = 0.0; self.dist = "flash"

    def sound(self, shot):
        return [(self.d["sfx"], t) for t in self.ts] if self.d.get("sfx") else []

    def draw(self, shot, c, t, layer):
        if layer != "front": return
        for k, tf in enumerate(self.ts):
            u = (t - tf) / (2.5 / FPS)
            if 0 <= u < 1:
                a = (1 - u) * (.55 + .25 * _h(self.i, k, 51)) * (1.2 if shot.night else 1.0)
                pts = {"left": ((-300, H / 2), (W * .8, H / 2)), "right": ((W + 300, H / 2), (W * .2, H / 2)), "top": ((W / 2, -300), (W / 2, H * .8))}.get(self.side, ((-300, H / 2), (W * .8, H / 2)))
                p = skia.Paint(AntiAlias=True); p.setBlendMode(skia.BlendMode.kScreen)
                p.setShader(skia.GradientShader.MakeLinear([skia.Point(*pts[0]), skia.Point(*pts[1])], [C(self.col, int(255 * min(a, 1))), C(self.col, 0)], [0.0, 1.0]))
                c.drawRect(skia.Rect(-2000, -2000, W + 2000, H + 2000), p)
                q = skia.Paint(AntiAlias=True); q.setBlendMode(skia.BlendMode.kPlus)  # 9. 12.: screen alone read as +16 % brightness on the night yard - too faint on a phone
                q.setShader(skia.GradientShader.MakeLinear([skia.Point(*pts[0]), skia.Point(*pts[1])], [C(self.col, int(200 * min(a, 1))), C(self.col, 0)], [0.0, 1.0]))
                c.drawRect(skia.Rect(-2000, -2000, W + 2000, H + 2000), q)


def setup(shot):
    """Blasts of a shot from spec "blast" (dict or list); sound events go into shot.events."""
    b = shot.spec.get("blast"); fl = shot.spec.get("flashes")
    if not b and not fl: return []
    out = [Blast(shot, d, i) for i, d in enumerate((b if isinstance(b, list) else [b]) if b else [])]
    for bl in out:
        shot.events.extend(bl.sound(shot))
        if bl.d.get("shake"): shot.shakes.append(bl.t + (0 if bl.dist != "far" else float(bl.d.get("delay", float(bl.d.get("dist_m", 600)) / 343.0))))
    for i, d in enumerate((fl if isinstance(fl, list) else [fl]) if fl else []):
        f_ = Flashes(shot, d, i); shot.events.extend(f_.sound(shot)); out.append(f_)
    return out


def draw(shot, c, t, layer):
    for bl in getattr(shot, "blasts", None) or ():
        bl.draw(shot, c, t, layer)


def check(tl, built):
    """plan: figures inside a mid blast (violence is implied only), radius without px/m, blast too late in the shot."""
    out = []
    for i, sh in built.items():
        for bl in getattr(sh, "blasts", None) or ():
            if isinstance(bl, Flashes): continue
            bl._geo = False; bl.geo(sh); k = sh.sh.get("k", i)
            if not bl.ppm and not bl.d.get("r"): out.append(f"shot {k}: blast {bl.i} - set has no px/m, radius 280 px (give \"r\" or \"size_m\" on a measured set)")
            if bl.t > sh.t1 - .4: out.append(f"shot {k}: blast {bl.i} at {bl.t:.2f}s is in the last 0.4 s of the shot - the flash will look like a glitch")
            if bl.dist == "mid":
                for a in getattr(sh, "actors", []) or []:
                    ax = getattr(a, "cur_x", None) or getattr(a, "x", None)
                    if ax is not None and abs(float(ax) - bl.x) < bl.R * 1.6:
                        out.append(f"shot {k}: blast {bl.i} - figure '{(getattr(a, 'd', None) or {}).get('id', '?')}' stands {abs(float(ax) - bl.x) / (bl.ppm or 320):.1f} m from it (inside 1.6 radius): violence is implied only, move the blast or the figure")
    return out
