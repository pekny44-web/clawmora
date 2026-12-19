"""Behind the Curtain ep. 3 (30. 11. 2026): a child riding on an adult's shoulders, after the user's Flow references
(zip ref3: 022/023 mother with a child on her shoulders, 029 the same in a crowd).

Story: give the child "on": "<bearer id>" (no x / y / s needed - it follows the bearer), e.g.
  {"id": "ewa", "x": 760, "y": 980, "face": 0.15},
  {"id": "kasia", "on": "ewa", "pose": "wave", "emotion": "happy"}
The bearer is seen from the front (view front): her hands hold the child's shins in front of her chest, her head is in
front of the child's hips, the child's knees and skirt lie over her shoulders, the shins and socks hang down her chest.
How: the child's body (standing drawing, recorded once per frame) is drawn above the bearer's shoulder line, then the
bearer, then the child's legs, then the bearer's fists over the shins. Measured on the rig (not guessed):
neck base of a standing adult = feet - 540 * s; child hem to feet = 165 * s; child legs 22 wide, 40 apart.
o (on the child): carry_dx (screen units * s, default 0), carry_dy (default 0), socks (colour, default white knee socks),
shoes (default black), legs_apart (default 52: knee distance from the bearer's centre line).
"""
import math
import skia
from .kit import *
from . import kit as KT
from . import shots as SH

_orig_draw = SH.Actor.draw
NECK = 540.0      # feet -> neck base of a standing adult (s = 1)
HEM = 165.0       # child: dress hem -> feet (s = 1)


def _rider(a):
    if '_rider_c' not in a.__dict__:
        a._rider_c = next((b for b in a.sh.actors if b.d.get('on') == a.d.get('id')), None)
    return a._rider_c


def _carry_char(self, r, c, t):
    """11. 12. 2026: the same for full-body rm-char figures (engine/charfmt.py, body.py). The child sits astride: its
    seated pose with the thighs out over the bearer's shoulders (charfmt draw_spec legs_lat) and the shins down the chest;
    seat = the bearer's shoulder line. 12. 12.: at any angle and while walking - the bearer is first drawn off-screen to
    find its head (charfmt.DRAWN: the ears, the body angle); the seat rides 155 units below the ears (measured: 153-160 at
    0 / 35 / 90 deg) and the child turns with the bearer. Front to profile: the whole child; the bearer (only its head
    band covers the child's lap); the child again outside that band; the bearer's fists again over the shins. Turned away
    (no mouth drawn): the child's legs, the bearer, the child above the shoulders. RM_CHARCARRY_OLD=1 = the old-rig drawing
    above; RM_CARRYTURN_OLD=1 = the 11. 12. version (front, the standing shoulder line)."""
    import os, math
    from . import charfmt as CF, body as B
    s = self.s; bx = self.__dict__.get('cur_x', self.x); by = self.y
    lb = self.look; lc = r.look
    csb = s * KT.fig_px(dict(lb, rig='adult')) / B.H; dyb = B.stand()['pelvis_dy']
    Yb = lambda ly: by + csb * (ly + dyb - B.FLOOR)          # bearer body-local y -> screen (standing)
    csc = s * KT.fig_px(dict(lc, rig='adult')) / B.H
    dx = float(r.d.get('carry_dx', 0.0)) * s; dy = float(r.d.get('carry_dy', 0.0)) * s
    keep = self.sh.dark_ok; self.sh.dark_ok = False
    try:
        ab = 0.0; hx = bx; seat = Yb(float(r.d.get('carry_seat', 176.0))); back = False
        if os.environ.get('RM_CARRYTURN_OLD') != '1':
            rec = skia.PictureRecorder(); _orig_draw(self, rec.beginRecording(skia.Rect(-9000, -9000, 9000, 9000)), t); rec.finishRecordingAsPicture()
            D = CF.DRAWN.get(id(lb)) or {}; fp = D.get('face') or {}; ab = float(D.get('body') or 0.0)
            ears = [fp[k] for k in ('ear', 'ear2') if k in fp]
            if ears:
                ex = sum(e[0] for e in ears) / len(ears); ey = sum(e[1] for e in ears) / len(ears)
                hx = ex - 19.0 * math.sin(math.radians(ab)) * csb  # in profile the ear is ~19 units ahead of the body axis
                seat = ey + (155.0 + float(r.d.get('carry_seat', 176.0)) - 176.0) * csb
            back = 'mouth' not in fp
        seat += dy; cxx = hx + dx
        sit_ = csc * (B.ANKLE_H + 4 + B.SHANK - 90)
        sp_ = dict(lc, rig='adult'); K_ = KT.hip_h(sp_) - KT.rig_geo(sp_)[2] - 8
        yc = seat + K_ * s                                       # draw_spec: the seat lands at y - K * s
        head_hw = 92.0 * csb
        kn_ = (150.0 * csb) / csc + float(r.d.get('legs_apart', 0.0))  # knees over the bearer's shoulders (child units)
        lat = [(B.HIP_HALF, kn_, kn_), (-B.HIP_HALF, -kn_, -kn_)]
        arms_c = tuple(r.d.get('carry_arms', ('down', 'down')))
        fc_ = max(-1.543, min(1.543, ab * .6 / 35.0))  # the bearer's body angle as a face value (charfmt.engine_pose; a char_turn would
        def child(cv):                                 # dissolve two drawings and leave the legs see-through)
            CF.draw_spec(cv, cxx, yc, s, lc, face=fc_, view='front', arms=arms_c, sit=sit_, legs_lat=lat)
        shin_y = seat - 90 * csc + (70.0 + .55 * B.SHANK) * csc
        # wrist target, bearer body-local: out (front) / forward (profile), and the shin's height below the shoulder line
        CF.CARRY_HANDS[id(lb)] = ((kn_ + 12.0) * csc / csb, float(r.d.get('carry_seat', 176.0)) + (shin_y - (seat - dy)) / csb, 70.0)
        if back:
            lo = skia.Path(); lo.addRect(skia.Rect(-9000, seat, 9000, 9000))
            c.save(); c.clipPath(lo); child(c); c.restore()
            _orig_draw(self, c, t)
            hi = skia.Path(); hi.addRect(skia.Rect(-9000, -9000, 9000, seat + 6 * s))
            c.save(); c.clipPath(hi); child(c); c.restore()
            return
        child(c)
        _orig_draw(self, c, t)
        band = skia.Path(); band.addRect(skia.Rect(hx - head_hw, -9000, hx + head_hw, seat + 4 * s))
        c.save(); c.clipPath(band, skia.ClipOp.kDifference, True); child(c); c.restore()
        hs_ = CF.HANDS.get(id(lb)) or []
        if hs_:
            cl = skia.Path()
            for h_ in hs_: cl.addCircle(h_["pos"][0], h_["pos"][1], (34.0 if os.environ.get("RM_CARRYTURN_OLD") != "1" else 70.0) * csb)  # the fist only (70 hid the shins in profile)
            c.save(); c.clipPath(cl, doAntiAlias=True); _orig_draw(self, c, t); c.restore()
    finally:
        self.sh.dark_ok = keep; CF.CARRY_HANDS.pop(id(lb), None)


def _carry_draw(self, r, c, t):
    import os
    if self.look.get('char') and r.look.get('char') and os.environ.get('RM_CHARCARRY_OLD') != '1': return _carry_char(self, r, c, t)
    s = self.s; bx = self.__dict__.get('cur_x', self.x); by = self.y
    dx = float(r.d.get('carry_dx', 0.0)) * s; dy = float(r.d.get('carry_dy', 0.0)) * s
    neck = by - NECK * s + dy
    apart = float(r.d.get('legs_apart', 60.0)) * s
    # the child: virtual feet so that the dress hem sits on the shoulders
    r.s = s; r.x = bx + dx; r.y = neck + (HEM + 4) * s
    keep = self.sh.dark_ok; self.sh.dark_ok = False  # no floor shadows under the child's virtual feet
    rec = skia.PictureRecorder(); rc = rec.beginRecording(skia.Rect(-6000, -6000, 8000, 8000))
    try: _orig_draw(r, rc, t)
    finally: self.sh.dark_ok = keep
    pic = rec.finishRecordingAsPicture()
    c.save(); c.clipRect(skia.Rect(-6000, -6000, 8000, neck + 6 * s)); c.drawPicture(pic); c.restore()
    # the bearer's arms: upper arms hang from the shoulders to the elbows (rig), the forearms rise to the shins (drawn here)
    grip_y = neck + 58 * s
    for i_ in (0, 1): KT.ARM['_carry%d_%s' % (i_, id(self))] = ((-90, -235), (-91, -238), False)
    self._carry_arms = ('_carry0_%s' % id(self), '_carry1_%s' % id(self))
    _orig_draw(self, c, t)
    # the legs over her chest: knee (skin), white knee socks, small black shoes; the skirt drapes over the knees
    lk = r.look; skin = lk.get('skin', '#F1CFA8'); sock = r.d.get('socks', '#EEE9DE'); shoe = r.d.get('shoes', '#26201C')
    dress = lk.get('color', '#2E3A5E'); w = 14 * s
    sw_ = 1.5 * math.sin(t * 1.9 + r.__dict__.get('ph', 0.0))  # the legs swing a little (she bounces with joy)
    for sx in (-1, 1):
        kx = bx + dx + sx * apart; ky = neck + 4 * s; ax = kx + sx * 4 * s + sw_ * s * sx; ay = neck + 92 * s
        leg = skia.Path(); leg.moveTo(kx - w, ky); leg.lineTo(kx + w, ky); leg.lineTo(ax + w * .8, ay); leg.lineTo(ax - w * .8, ay); leg.close()
        shape(c, leg, skin, LW * .5 * s)
        sk = skia.Path(); sk.moveTo(kx - w * .98 + (ax - kx) * .18, ky + 26 * s); sk.lineTo(kx + w * .98 + (ax - kx) * .18, ky + 26 * s)
        sk.lineTo(ax + w * .82, ay); sk.lineTo(ax - w * .82, ay); sk.close(); shape(c, sk, sock, LW * .45 * s)
        sh_ = skia.Path(); sh_.addRoundRect(skia.Rect(ax - w * 1.05, ay - 2 * s, ax + w * 1.05 + sx * 6 * s, ay + 17 * s), 8 * s, 8 * s); shape(c, sh_, shoe, LW * .45 * s)
        # skirt over the knee and the thigh lying on the shoulder
        dr = skia.Path(); x0 = kx - sx * 34 * s; x1 = kx + sx * 22 * s
        dr.moveTo(x0, neck - 8 * s); dr.quadTo((x0 + x1) / 2, neck - 18 * s, x1, neck - 4 * s); dr.quadTo(x1 + sx * 4 * s, neck + 12 * s, x1 - sx * 6 * s, neck + 16 * s)
        dr.quadTo((x0 + x1) / 2, neck + 22 * s, x0, neck + 10 * s); dr.close(); shape(c, dr, dress, LW * .5 * s)
    # her forearms (sleeves) from the elbows up to the shins, then the hands wrapped round them
    wk = float(self.look.get('width', 1.24)); sl = self.look.get('color', '#C8B8A0'); ey = by - 338 * s
    for sx in (-1, 1):
        ex_ = bx + sx * 95 * s * wk / 1.24; hx = bx + dx + sx * (apart + 4 * s)
        c.drawLine(ex_, ey, hx + sx * 6 * s, grip_y + 8 * s, ink(44 * s + LW * s, INK)); c.drawLine(ex_, ey, hx + sx * 6 * s, grip_y + 8 * s, ink(44 * s, sl))
    # her hands wrapped round the shins (fingers in front), drawn over the socks
    skin_b = self.look.get('skin', '#E8C4A0'); skin_d = self.look.get('skin_d', shade(skin_b, .82))
    for sx in (-1, 1):
        hx = bx + dx + sx * (apart + 4 * s); hy = grip_y
        hand = skia.Path(); hand.addRoundRect(skia.Rect(hx - 19 * s, hy - 13 * s, hx + 19 * s, hy + 15 * s), 12 * s, 12 * s); shape(c, hand, skin_b, LW * .5 * s)
        for k in range(1, 4): c.drawLine(hx - 19 * s + k * 9.5 * s, hy - 4 * s, hx - 19 * s + k * 9.5 * s, hy + 12 * s, ink(1.6 * s, skin_d))
        th = skia.Path(); th.addOval(skia.Rect(hx + sx * 10 * s, hy - 17 * s, hx + sx * 26 * s, hy - 1 * s)); shape(c, th, skin_b, LW * .4 * s)  # thumb on top

def draw(self, c, t):
    if self.d.get('on'):
        if any(b.d.get('id') == self.d['on'] for b in self.sh.actors if b is not self): return None  # drawn by the bearer
        return _orig_draw(self, c, t)
    r = _rider(self)
    if r is None: return _orig_draw(self, c, t)
    return _carry_draw(self, r, c, t)


SH.Actor.draw = draw
