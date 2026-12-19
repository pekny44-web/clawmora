"""10. 12. 2026 evening (Tunnel 57, his notes 18:00-18:08: "zamysli se u všech scén ... častější vysvětlení v obraze").
Props for showing the work and the story in the picture (draw_prop; s = 1 at 320 px/m; origin = the ground point).
Animated ones read o['since'] (seconds since their cue; FILE icons: t - o['t']).

  "clay_sack"     a filled jute sack of tunnel clay, tied at the top.
  "pickaxe"       a pickaxe lying or held (rot), wooden haft.
  "friends_photo" a small black-and-white photo pinned with a tack: two invented young men (generic, no real faces).
  "floor_hole"    a ragged hole broken into the concrete floor; grows over 1.4 s from its cue, chips fly.
  "rubble_pour"   loose earth and dust pouring down into an opening and filling it over ~2 s (a tunnel blown shut).
  "torch_beam"    a hand-lamp cone (o: rot, len), sweeping a few degrees; light, drawn additive-looking.
  Held (CARRY): "holding": "pickaxe" (haft in the near hand, head up), "holding": "pistol" (in the hand).
  "t57_section"   FILE diagram, a cut through the ground (~900 x 520): street level, the Wall, the house with its cellar,
                  the yard outhouse; the tunnel line grows from the left at depth, turns up, misses the cellar and ends
                  under the outhouse (dashed: the planned cellar). o: grow (s, 4.0).
Generic drawings, no insignia, no real people. New names only (no RM_*_OLD switch needed)."""
import math
import random
import skia
from .kit import *
from .props import ICONS


def _tf(n):
    from .filex import tf
    return tf(n)


def _since(t, o):
    s = o.get('since')
    return float(s) if s is not None else max(0.0, t - float(o.get('t', t)))


def clay_sack(c, t, o):
    p = skia.Path(); p.moveTo(-46, 0); p.quadTo(-58, -70, -30, -118); p.lineTo(30, -118); p.quadTo(58, -70, 46, 0); p.close()
    shape(c, p, '#C2A878', LW * .6)
    c.drawLine(-28, -108, 28, -108, ink(4, '#7A6444')); c.drawCircle(0, -124, 9, fp('#A88E60'))
    for k in range(4): c.drawLine(-34 + k * 22, -90 + (k % 2) * 30, -24 + k * 22, -84 + (k % 2) * 30, ink(2, '#9A845C'))
    c.drawOval(skia.Rect(-30, -150, 30, -126), fp('#B07A46'))  # clay spilling at the neck


def pickaxe(c, t, o):
    c.save(); c.rotate(float(o.get('tilt', 0)))
    rect(c, -6, -300, 6, 0, '#8A5E36', LW * .5, r=4)
    p = skia.Path(); p.moveTo(-120, -282); p.quadTo(0, -330, 120, -282); p.lineTo(120, -270); p.quadTo(0, -306, -120, -270); p.close()
    shape(c, p, '#5A5E62', LW * .5)
    c.restore()


def friends_photo(c, t, o):
    c.save(); c.rotate(float(o.get('tilt', -5)))
    rect(c, -90, -120, 90, 0, '#F2EEE4', LW * .5)
    rect(c, -76, -108, 76, -18, '#8E8E86', 0)
    for hx, hc in ((-30, '#5A5A54'), (32, '#4E4E48')):  # two young men, simple tones only
        c.drawOval(skia.Rect(hx - 26, -46, hx + 26, -18), fp('#6E6E66'))      # shoulders
        c.drawCircle(hx, -66, 17, fp('#C8C4B8')); c.drawRect(skia.Rect(hx - 17, -86, hx + 17, -72), fp(hc))  # face + hair
        c.drawCircle(hx - 6, -66, 2.2, fp('#2A2A28')); c.drawCircle(hx + 6, -66, 2.2, fp('#2A2A28'))
    c.drawCircle(0, -114, 7, fp('#C83A2A')); c.drawCircle(-2, -116, 2.5, fp('#F6B0A0'))  # tack
    c.restore()


def floor_hole(c, t, o):
    """Side-on: a pit broken into the floor reads as a dark gap with broken slabs tipped up and rubble beside it."""
    g = float(o.get('grow', 1.4)); sn = _since(t, o); u = max(0.0, min(1.0, sn / g))
    if sn <= 0: return
    w = 70 + 150 * u; rnd = random.Random(5)
    c.drawOval(skia.Rect(-w, -16 - 22 * u, w, 16 + 22 * u), fp('#140E0A')); c.drawOval(skia.Rect(-w, -16 - 22 * u, w, 16 + 22 * u), ink(LW * .4, '#3A2A1E'))
    for k, (dx, a) in enumerate(((-w - 30, -18), (w + 20, 24))):  # broken slabs tipped up at the rim
        if u < .3 + .3 * k: continue
        c.save(); c.translate(dx, 0); c.rotate(a); rect(c, -40, -22, 40, 0, '#9A948A', LW * .4); c.restore()
    for k in range(int(10 * u)):  # rubble beside it
        x = w + 50 + rnd.uniform(0, 90); c.drawCircle(x, -rnd.uniform(4, 30), rnd.uniform(6, 13), fp(rnd.choice(('#9A948A', '#8A5A30', '#B07A46'))))
    if sn < g + .4:
        for k in range(9):  # chips thrown up while it breaks
            ph = (sn * 2.2 + k * .37) % 1.0; x = rnd.uniform(-w, w); y = -110 * math.sin(ph * math.pi)
            c.drawRect(skia.Rect(x - 6, y - 6, x + 6, y + 6), fp('#9A948A'))


def rubble_pour(c, t, o):
    s = _since(t, o); u = max(0.0, min(1.0, s / float(o.get('dur', 2.0))))
    if s <= 0: return
    w = float(o.get('w', 300)); rnd = random.Random(11)
    for k in range(70):  # falling clods
        x = rnd.uniform(-w / 2, w / 2); ph = (s * 1.6 + rnd.random()) % 1.0
        y = -260 + ph * 420
        if y > 0 and rnd.random() < u: continue
        c.drawCircle(x, y, rnd.uniform(4, 11), fp(rnd.choice(('#8A5A30', '#B07A46', '#6E4A2A')), 230))
    h = 300 * u  # the fill rising in the opening (seen from above the floor line it reads as the shaft closing)
    p = skia.Path(); p.moveTo(-w / 2, 0); p.quadTo(0, -h * .9 - 40 * u, w / 2 + 40 * u, 0); p.close(); c.drawPath(p, fp('#8A5A30')); c.drawPath(p, ink(LW * .4, '#5A3A20'))
    c.drawOval(skia.Rect(-w * .8, -200 - 60 * u, w * .8, 40), fp('#C9B08A', int(190 * (1 - u * .4))))  # dust cloud


def torch_beam(c, t, o):
    s = _since(t, o); L = float(o.get('len', 900))
    c.save(); c.rotate(float(o.get('rot', 0)) + 6 * math.sin(s * 2.1))
    p = skia.Path(); p.moveTo(0, 0); p.lineTo(L, -L * .16); p.lineTo(L, L * .16); p.close()
    sh = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(L, 0)], [skia.Color(255, 246, 200, 150), skia.Color(255, 246, 200, 0)])
    pt = skia.Paint(Shader=sh, AntiAlias=True); c.drawPath(p, pt)
    c.drawCircle(0, 0, 14, fp('#FFF6C8')); c.restore()


def t57_section(c, t, o):
    """FILE diagram: dig blind and come up in the wrong place."""
    s = _since(t, o); g = max(0.0, min(1.0, s / float(o.get('grow', 4.0))))
    dk = '#2E2E2C'; rd = '#B8342A'
    c.drawLine(-460, -200, 460, -200, ink(3, dk))                      # street level
    rect(c, -250, -330, -228, -200, '#8E8C84', LW * .4)                # the Wall
    c.drawLine(-239, -330, -239, -350, ink(2, dk))
    rect(c, 60, -420, 300, -200, '#E4DCC8', LW * .5)                   # the house
    c.drawRect(skia.Rect(60, -200, 300, -120), fp('#D0C6AE')); c.drawRect(skia.Rect(60, -200, 300, -120), ink(LW * .5, dk))  # its cellar
    rect(c, 360, -290, 440, -200, '#C8B89A', LW * .5)                  # the outhouse in the yard
    for x0, txt in ((-430, 'WEST'), (-200, 'EAST')):
        f = skia.Font(_tf('Oswald-var.ttf'), 30); c.drawString(txt, x0, -216, f, fp(dk))
    f = skia.Font(_tf('Oswald-var.ttf'), 28); c.drawString('CELLAR', 110, -150, f, fp(dk)); c.drawString('OUTHOUSE', 340, -305, f, fp(dk))
    # planned route (dashed) to the cellar
    pe = skia.DashPathEffect.Make([14, 10], 0); pd = ink(3, '#6E6A60'); pd.setPathEffect(pe)
    c.drawLine(160, 140, 160, -120, pd)
    # the real route grows: along at depth, then up - and comes up under the toilet
    pts = [(-440, 140), (330, 140), (400, 140), (400, -200)]
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(3)]; tot = sum(segs); L = g * tot
    p = skia.Path(); p.moveTo(*pts[0]); x, y = pts[0]
    for i in range(3):
        if L <= 0: break
        k = min(1.0, L / segs[i]); x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k; y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k
        p.lineTo(x, y); L -= segs[i]
    c.drawPath(p, ink(9, rd)); c.drawCircle(x, y, 9, fp(rd))
    if g >= 1.0 and o.get('mark', True):  # the miss, marked
        u = min(1.0, (s - float(o.get('grow', 4.0))) / .4)
        c.drawLine(140, -100, 180, -60, ink(6, rd, int(255 * u))); c.drawLine(180, -100, 140, -60, ink(6, rd, int(255 * u)))


def _carry_pickaxe(c, x, y, s=1.0, shadow=False):
    c.save(); c.translate(x, y); c.scale(s, s); pickaxe(c, 0, {}); c.restore()


def _carry_pistol(c, x, y, s=1.0, shadow=False):
    from .curtain_wall import pistol
    pistol(c, x, y, s)


from . import curtain_berlin as _CB
_CB.CARRY.update(pickaxe=(_carry_pickaxe, .9, 170.0, 3.0), pistol=(_carry_pistol, .8, 52.0, 1.0))
ICONS.update(clay_sack=clay_sack, pickaxe=pickaxe, friends_photo=friends_photo, floor_hole=floor_hole,
             rubble_pour=rubble_pour, torch_beam=torch_beam, t57_section=t57_section)
