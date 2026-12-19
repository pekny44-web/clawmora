"""ComradeYou petrov83 (18 Dec 2026, his "Jj super" 12:15): five side-on sets and the episode's look plates for the
Serpukhov-15 false alarm, 26 Sep 1983. Drawn by Astra (his other AI) from Claude's brief, files in engine/p83/ unchanged
except one line per set: chairs are left out unless o chairs=1, because the engine draws a profile chair for every
sitter (Astra's chairs face the camera). Scale: floor line y 1050, 320 px per metre, world x -900..2820.
Facts vs estimates: engine/p83/notes.txt (Astra) and comradeyou/episodes/petrov83/fakta.md.

Sets (every set takes seed)
  "bunker_hall"   main hall of the command post. o: view wide|reverse|side, alarm 0/1 (СТАРТ panel + siren lit),
                  count 0..5 (red launch marks on the upper central monitor map, wide only), chairs.
                  info desk (x, y top), phone (x, y), chair (duty chair x), seats (operator chair x), exit_x.
                  The duty desk stands on a 0.3 m platform: its floor is y 954, not 1050.
  "orbit_limb"    space beside Kosmos-1382: the Earth's edge, stars, the satellite. o: view side|pov, sat 0/1, glint 0/1,
                  dot 0/1. info sat, glint, limb_y. The Earth is drawn near (Eye's view); a far view is not drawn yet.
  "us_field"      Minuteman field from the air, high cloud deck. o: sun_alt (degrees, only shadows), glint 0/1. info glint, sites.
  "moscow_office" ministry office 1983. o: variant office|commission, chairs. info desk, chairs, head_chair.
  "fryazino_flat" Petrov's flat. o: variant room|door, year 1998|2013, chairs. info table, chairs, door_x.
  "look83"        episode plate on its own: o look map|orbit|chart|meter|order|reprimand|findings|kommersant|ieee|bbc and
                  that kind's keys (count, labels, values, value, lines, headline). Not wired to the engine's map / chart /
                  file_doc kinds: a row uses it as a set.
Light: Astra's light is painted in; the engine gets a light ambient per set (AMB), RM_P83AMB_OLD=1 = her dark ones.
Switches: RM_BUNKERHALL_OLD, RM_ORBITLIMB_OLD, RM_USFIELD_OLD, RM_MOSCOWOFFICE_OLD, RM_FRYAZINOFLAT_OLD, RM_LOOK83_OLD = that
name is not registered (as before 18 Dec)."""
import os
import skia
from . import look as LK
from .sets import SETS, SEATS
from .p83 import bunker_hall, orbit_limb, us_field, moscow_office, fryazino_flat, looks

FLOOR = 1050
SEAT_Y = FLOOR - 0.45 * 320  # 906


def _look83(c, o):
    # the shot's own "kind" (wide, closeup ...) would clash: the plate kind comes from o "look"
    # 18. 12. (act 2): a recipe's look= is the eye line, so a row names the plate with look83=<kind> (RM_P83ACT2_OLD=1 = look only)
    k_ = o.get('look83') if os.environ.get('RM_P83ACT2_OLD') != '1' and o.get('look83') else o.get('look', 'map')
    info = looks.draw_look(c, dict(o, kind=k_)) or {}
    return dict(floor=FLOOR, ambient='#071927', lights=[], bulbs=[], outdoor=False, windows=[], spots=[(960, FLOOR)],
                exit_x=-200, **info)


# Astra paints her light into the drawing; the engine multiplies info "ambient" over it again (kit.night). Her dark
# ambients (#27363e, #081528 ...) made the plates near-black in the engine (stills 18 Dec 12:18), so the engine gets a
# light ambient per set here. RM_P83AMB_OLD=1 = Astra's ambients.
AMB = dict(bunker_hall='#C4CDD2', orbit_limb='#E8EDF4', us_field='#F2EEE4', moscow_office='#EEE6D6', fryazino_flat='#EEE6D6')


def _amb(name, f):
    def g(c, o):
        info = f(c, o)
        if info is not None and os.environ.get('RM_P83AMB_OLD') != '1':
            if name in AMB: info['ambient'] = AMB[name]
            elif name == 'look83': info['ambient'] = None
        return info
    g.__name__ = getattr(f, '__name__', name); return g


PLATFORM_Y = 954  # bunker_hall: the duty desk's 0.3 m platform (Astra's notes.txt: platform 608..1312 at 954)


def _desk_seat(f):
    """18. 12. (petrov83 cold open, his 17:55 "Jo"): the duty officer at his desk. Shot key "at_desk": 1 on bunker_hall
    (the recipe `sit ... at_desk=1` sets it and puts his feet on the platform, y 954): the seat is 0.45 m above the
    platform (info "seat"), and the desk with its phone is drawn again over the figures (info "front"), clipped to the
    desk, so a man behind it (view reverse: Astra's chair stands behind the desk) is hidden from the desk top down.
    In view wide her chair is in front of the desk (his back to us): there the desk stays behind him, only the seat moves.
    RM_DESKSEAT_OLD=1 = key ignored (seated on the floor, desk behind him)."""
    def g(c, o):
        info = f(c, o)
        if info is None or not o.get('at_desk') or os.environ.get('RM_DESKSEAT_OLD') == '1': return info
        info['seat'] = PLATFORM_Y - 0.45 * 320
        if o.get('view') == 'reverse':
            X = 800
            def front(c_, t_):
                c_.save(); c_.clipRect(skia.Rect(X - 4, 712, X + 452, PLATFORM_Y + 2)); f(c_, o); c_.restore()
            info['front'] = front
        return info
    return g


SIREN_HZ = 0.8  # beacon turns per second (assumed: a rotating alarm beacon, ~50 rpm; not in fakta.md)


def _siren_pulse(f):
    """18. 12. (petrov83 row 1, his 18:44 "k blikající siréně"): with alarm=1 in view wide the siren lamp (Astra's lamp at
    1673..1751 x 111..165, glow centre 1712, 138) blinks: a set layer drawn every frame behind the figures darkens the lamp in
    the off half of each turn and adds a bright red flare in the on half. Astra's static glow stays. RM_SIRENBLINK_OLD=1 = lit,
    not blinking (as before)."""
    import math
    def g(c, o):
        info = f(c, o)
        if info is None or not o.get('alarm') or o.get('view', 'wide') != 'wide' or os.environ.get('RM_SIRENBLINK_OLD') == '1': return info
        def lamp(c_, t_):
            ph = (t_ * SIREN_HZ) % 1.0; on = .5 + .5 * math.cos(2 * math.pi * ph)
            p = skia.Paint(AntiAlias=True)
            p.setColor(skia.Color(0x61, 0x29, 0x2a, int(255 * (1 - on) * .92))); c_.drawRoundRect(skia.Rect(1673, 111, 1751, 165), 17, 17, p)
            if on > .05:
                sh = skia.GradientShader.MakeRadial((1712, 138), 230, [skia.Color(255, 70, 50, int(200 * on)), skia.Color(255, 40, 30, 0)])
                q = skia.Paint(AntiAlias=True); q.setShader(sh); q.setBlendMode(skia.BlendMode.kScreen); c_.drawCircle(1712, 138, 230, q)
        info['layers'] = list(info.get('layers') or []) + [(0, lamp)]
        return info
    return g


def crew_seats(set_, view='wide'):
    """18. 12. (petrov83, recipe key crew=, engine/recipes._crew): the operator seats of bunker_hall as Astra's set returns
    them (info "seats": four back consoles at floor y 805, scale .66, then two front consoles at y 1050), ordered front row
    first, each row nearest the frame centre first. -> [{x, y, k, row, face, view, poses}] or None for another set.
    Facing: back to us where the seat sits at the console's front (view wide front row, every back row); 3/4 toward the
    console where the seat stands beside it (view reverse front row)."""
    if set_ != 'bunker_hall' or view == 'side': return None
    c = skia.Surface(16, 16).getCanvas()
    s = list((bunker_hall.set_bunker_hall(c, {'view': view, 'seed': 0}) or {}).get('seats') or [])
    rev = view == 'reverse'
    cons_back = [545, 821, 1097, 1373] if rev else [-855, -600, 2090, 2345]
    cons_front = [144, 1456] if rev else [80, 1392]
    out = []
    for x, cx in zip(s[4:], cons_front):
        mid = cx + 192
        if rev: out.append(dict(x=x, y=1050, k=1.0, row='front', face=.65 if mid > x else -.65, view=None,
                               poses=('reach_r', 'think') if mid > x else ('reach_l', 'lean_l')))
        else: out.append(dict(x=x, y=1050, k=1.0, row='front', face=.3 if mid > x else -.3, view='back', poses=('idle', 'think')))
    fr = sorted(out, key=lambda q: abs(q['x'] - 960))
    bk = sorted([dict(x=x, y=805, k=.66, row='back', face=.3, view='back', poses=('idle', 'think')) for x in s[:4]], key=lambda q: abs(q['x'] - 960))
    return fr + bk


CALM_AMB = '#B9C8B6'  # act 6 light key: grey-green (shotlist header "grey-green steady bulb, red gone")


def _calm(f):
    """19. 12. (petrov83 act 6, his "Jo" 01:07): set key calm=1 on bunker_hall = the act 6 light: a grey-green ambient, the
    siren lamp off (grey, no red) and one steady caged bulb hanging from the ceiling on a cord (view wide x 1180, view
    reverse x 1460, view side x 960; bulb centre y 254) with a soft pool; in view wide the СТАРТ panel is dark grey. Use with alarm=0. RM_P83ACT6_OLD=1 = key ignored."""
    def g(c, o):
        info = f(c, o)
        if info is None or not o.get('calm') or os.environ.get('RM_P83ACT6_OLD') == '1': return info
        info['ambient'] = CALM_AMB
        v = o.get('view', 'wide'); bx = 1180 if v == 'wide' else (1460 if v == 'reverse' else 960)
        def bulb(c_, t_):
            p = skia.Paint(AntiAlias=True)
            if v == 'wide':
                p.setColor(skia.Color(0x55, 0x5c, 0x58)); c_.drawRoundRect(skia.Rect(1673, 111, 1751, 165), 17, 17, p)
                p.setColor(skia.Color(0x2e, 0x36, 0x36)); c_.drawRect(skia.Rect(768, 106, 1152, 234), p)  # the СТАРТ panel dark grey, no red
            c_.drawLine(bx, -300, bx, 160, _stroke((0x22, 0x2a, 0x2a), 255, 4))
            _glow(c_, bx, 260, 620, (0xe9, 0xf0, 0xc8), 70); _bulb(c_, bx, 190, 1.0)
        info['layers'] = list(info.get('layers') or []) + [(0, bulb)]
        return info
    g.__name__ = getattr(f, '__name__', 'bunker_hall'); return g


def _bulb(c, x, y0, k):
    """a bare bulb in a wire cage hanging on a short cord from y0, lit steady (centre x, y0 + 60 k)."""
    c.drawLine(x, y0 - 40 * k, x, y0 + 28 * k, _stroke((0x22, 0x2a, 0x2a), 255, 4 * k))
    c.drawRect(skia.Rect(x - 12 * k, y0 + 24 * k, x + 12 * k, y0 + 40 * k), _pc((0x4b, 0x52, 0x4e)))
    _glow(c, x, y0 + 64 * k, 95 * k, (0xf6, 0xf8, 0xd8), 210)
    c.drawCircle(x, y0 + 64 * k, 24 * k, _pc((0xfc, 0xfb, 0xe6)))
    cg = _stroke((0x3a, 0x40, 0x3c), 230, 3 * k)
    for dx in (-30, -12, 12, 30): c.drawLine(x + dx * .4 * k, y0 + 40 * k, x + dx * k, y0 + 70 * k, cg); c.drawLine(x + dx * k, y0 + 70 * k, x + dx * .3 * k, y0 + 98 * k, cg)
    c.drawLine(x - 31 * k, y0 + 70 * k, x + 31 * k, y0 + 70 * k, cg)


_ALL = dict(bunker_hall=('RM_BUNKERHALL_OLD', _calm(_siren_pulse(_desk_seat(bunker_hall.set_bunker_hall)))),
            orbit_limb=('RM_ORBITLIMB_OLD', orbit_limb.set_orbit_limb),
            us_field=('RM_USFIELD_OLD', us_field.set_us_field),
            moscow_office=('RM_MOSCOWOFFICE_OLD', moscow_office.set_moscow_office),
            fryazino_flat=('RM_FRYAZINOFLAT_OLD', fryazino_flat.set_fryazino_flat),
            look83=('RM_LOOK83_OLD', _look83))
_NEW = {k: f for k, (sw, f) in _ALL.items() if os.environ.get(sw) != '1'}
def _goldkey(f):
    """19. 12. (petrov83 act 7, his "Ok dál" 01:34): set key gold=1 = the act 7 light key "low gold sun": a warm gold wash
    from the lower left (screen blend) as a set layer. Any p83 set. RM_P83ACT7_OLD=1 = key ignored."""
    def g(c, o):
        info = f(c, o)
        if info is None or not o.get('gold') or os.environ.get('RM_P83ACT7_OLD') == '1': return info
        def wash(c_, t_):
            q = skia.Paint(AntiAlias=True); q.setBlendMode(skia.BlendMode.kScreen)
            q.setShader(skia.GradientShader.MakeRadial((-150, 1150), 1900, [skia.Color(0xff, 0xb4, 0x50, 95), skia.Color(0xff, 0xc8, 0x6a, 30), skia.Color(0xff, 0xc8, 0x6a, 0)]))
            c_.drawRect(skia.Rect(-900, -300, 2820, 1300), q)
        info['layers'] = list(info.get('layers') or []) + [(0, wash)]
        return info
    g.__name__ = getattr(f, '__name__', 'gold'); return g


SETS.update({k: LK._with_extras(k, _amb(k, _goldkey(f))) for k, f in _NEW.items()})
LK.FLOORS.update({k: FLOOR for k in _NEW})
SEATS.update({k: SEAT_Y for k in _NEW if k in ('bunker_hall', 'moscow_office', 'fryazino_flat')})


# 18. 12. (petrov83, his 13:53 "1,3,4"): Petrov's own thing - Astra's "dark log and amber pen" (docs/astra/petrov83-cast,
# notes.txt line 99, palette #e49f36 "Petrov pen and log edge"; sheets 01_*_A.png). A dark green-black hardback shift log
# with an amber edge band down the spine and an amber pen clipped over the top edge. Icon units: ~250 x 330 (held at s .24 the
# log reads ~22 x 29 cm next to a 1.75 m figure). The grip is the top middle (it hangs from the fist, shots.py HOLDHAND).
# Cast: "holding": "shift_log". RM_SHIFTLOG_OLD=1 = not registered (an unknown icon, as before).
def ic_shift_log(c, t, o):
    import skia
    from .kit import rect, shape, ink
    rect(c, -125, -150, 125, 180, '#38423A', r=10)                    # the cover
    rect(c, -125, -150, -92, 180, '#2A3330', w=0)                      # the spine, darker
    rect(c, -104, -146, -92, 176, '#E49F36', w=0)                      # the amber edge band
    c.drawLine(-92, -146, -92, 176, ink(2.0, '#1A201E'))
    rect(c, -60, -90, 90, -40, '#E8E7DF', w=2.0, r=3)                  # the label, no text (unreadable at any size here)
    p = skia.Path(); p.moveTo(44, -186); p.lineTo(62, -186); p.lineTo(70, 40); p.lineTo(54, 58); p.lineTo(38, 40); p.close()
    shape(c, p, '#E49F36', 2.4)                                        # the pen over the top edge
    rect(c, 36, -150, 72, -128, '#1A201E', w=0)                        # its clip on the cover


if os.environ.get('RM_SHIFTLOG_OLD') != '1':
    from .props import ICONS as _ICONS
    _ICONS['shift_log'] = ic_shift_log


# 18. 12. (petrov83 cold open, his 19:00 "jeď podle sebe"): Astra's inserts (docs/astra/petrov83-coldopen/inserts, copied
# unchanged to engine/p83/inserts) as props "p83_<name>". Each draws her PNG with its pivot at the prop's x, y (clock, hour,
# minute: the dial centre 450, 450; log, entry, hand_pen share one 1240 x 780 sheet: its centre; the rest their centre), so
# props that share x, y, s line up as she drew them. Moving parts, timed from the prop's change_at (else its at):
#   p83_minute  ticks 00:14 -> 00:15 (6 deg) in 0.5 s;  p83_entry  the written line appears left to right in 1.4 s;
#   p83_hand_pen  travels with that line, the nib ends where she drew it;  p83_hand_reach  slides 1.6 s toward the receiver
#   and stops short (her row 11: fingertips in clear air).  The others are still.  No drop shadow.
#   p83_log_r, p83_entry_r, p83_hand_pen_r = the right page only, clipped at the spine (x, y = the spine's middle).
# RM_P83INSERTS_OLD=1 = not registered (unknown icons, as before).
_IMG = {}
_SHEET = ('log', 'entry', 'hand_pen'); _DIAL = ('clock', 'hour', 'minute')


def _img(name):
    if name not in _IMG:
        import numpy as np
        im = skia.Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'p83', 'inserts', name + '.png'))
        a = np.asarray(im.toarray())[:, :, 3]; ys, xs = np.nonzero(a > 8)
        _IMG[name] = (im, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else (0, 0, im.width(), im.height()))
    return _IMG[name]


def _ins(name, page=False):
    def ic(c, t, o):
        im, (x0, y0, x1, y1) = _img(name)
        if page: c.save(); c.clipRect(skia.Rect(-14, -2000, 4000, 2000))  # "_r": only the right page, from the spine (her row 2 clip)
        px, py = (450, 450) if name in _DIAL else (620, 390) if name in _SHEET else (im.width() / 2, im.height() / 2)
        u = float(o.get('since', 0.0)); sm = lambda v: (lambda w: w * w * (3 - 2 * w))(min(1.0, max(0.0, v)))
        c.save()
        if name == 'minute':
            c.rotate(-6.0 * (1 - sm(u / .5)))
        if name == 'hand_reach':
            k = 1 - sm(u / 1.6); c.translate(220 * k, 140 * k)
        if name == 'entry':
            k = sm(u / 1.4); c.clipRect(skia.Rect(-px + x0 - 2, -py + y0 - 4, -px + x0 + (x1 - x0) * k + 2, -py + y1 + 4))
        if name == 'hand_pen':
            ew = _img('entry')[1]; k = sm(u / 1.4); c.translate(-(1 - k) * (ew[2] - ew[0]), 0)
        c.drawImage(im, -px, -py, skia.SamplingOptions(skia.FilterMode.kLinear))
        c.restore()
        if page: c.restore()
    return ic


def _desk83(c, o):
    """the duty desk top from above, for Astra's log and clock inserts (her row 2: close, overhead): wood, a green blotter,
    the red siren light from the wall when alarm=1. Plate 1920 x 1080 = the frame at zoom 1."""
    p = skia.Paint(AntiAlias=True)
    p.setColor(skia.Color(0x59, 0x49, 0x3c)); c.drawRect(skia.Rect(-200, -200, 2120, 1280), p)
    p.setColor(skia.Color(0x46, 0x3c, 0x36))
    for k in range(9): c.drawRect(skia.Rect(-200, 90 + k * 122, 2120, 96 + k * 122), p)
    p.setColor(skia.Color(0x2c, 0x3d, 0x35)); c.drawRoundRect(skia.Rect(330, 120, 1700, 1010), 14, 14, p)
    if o.get('wall') and os.environ.get('RM_P83COLD2_OLD') != '1':  # 18. 12. (row 6): the whole plate is the hall wall (a wall screen in close-up)
        p.setColor(skia.Color(0x36, 0x45, 0x4b)); c.drawRect(skia.Rect(-200, -200, 2120, 1280), p)
        p.setColor(skia.Color(0x2b, 0x39, 0x3f))
        for k in range(-2, 16): c.drawRect(skia.Rect(k * 155 + 3, -200, k * 155 + 152, 1280), p)
    elif o.get('split'):  # her row 2: the wall with the clock on the left half, the desk top on the right (split at x 958)
        p.setColor(skia.Color(0x36, 0x45, 0x4b)); c.drawRect(skia.Rect(-200, -200, 958, 1280), p)
        p.setColor(skia.Color(0x10, 0x1a, 0x21)); c.drawRect(skia.Rect(952, -200, 964, 1280), p)
    a6 = os.environ.get('RM_P83ACT6_OLD') != '1'
    if o.get('ceil') and a6:  # 19. 12. (act 6 row 83): the bunker ceiling seen from below: concrete slabs, a conduit, no window
        p.setColor(skia.Color(0x5c, 0x63, 0x5e)); c.drawRect(skia.Rect(-200, -200, 2120, 1280), p)
        p.setColor(skia.Color(0x4a, 0x51, 0x4d))
        for k in range(-1, 7): c.drawRect(skia.Rect(-200, k * 210 - 4, 2120, k * 210 + 4, ), p)
        for k in range(-1, 6): c.drawRect(skia.Rect(k * 430 + 120, -200, k * 430 + 126, 1280), p)
        c.drawRect(skia.Rect(-200, 744, 2120, 770), _pc((0x3d, 0x44, 0x40))); c.drawRect(skia.Rect(-200, 748, 2120, 752), _pc((0x6e, 0x76, 0x70)))
    if o.get('calm') and a6:  # 19. 12. (act 6): grey-green steady bulb light instead of the red siren
        q = skia.Paint(AntiAlias=True)
        q.setShader(skia.GradientShader.MakeRadial((960, 300), 1500, [skia.Color(0xe4, 0xee, 0xc6, 60), skia.Color(0x6f, 0x80, 0x70, 0)])); c.drawRect(skia.Rect(-200, -200, 2120, 1280), q)
        q2 = _pc((0x3c, 0x52, 0x46), 40); c.drawRect(skia.Rect(-200, -200, 2120, 1280), q2)
    elif o.get('alarm'):
        q = skia.Paint(AntiAlias=True)
        q.setShader(skia.GradientShader.MakeRadial((0, 0), 1500, [skia.Color(252, 72, 59, 70), skia.Color(252, 72, 59, 0)])); c.drawRect(skia.Rect(-200, -200, 2120, 1280), q)
    return dict(floor=FLOOR, ambient=None, lights=[], bulbs=[], outdoor=False, windows=[], spots=[(960, FLOOR)], exit_x=-200)


if os.environ.get('RM_P83INSERTS_OLD') != '1':
    from .props import ICONS as _ICONS2, GROUND as _GROUND
    for _n in ('clock', 'hour', 'minute', 'log', 'entry', 'hand_pen', 'hand_reach', 'hand_rest', 'phone', 'microphone', 'operator_back', 'chair'):
        _ICONS2['p83_' + _n] = _ins(_n); _GROUND.add('p83_' + _n)
    for _n in _SHEET:  # the right page alone (the log open at the spine, the wall and clock beside it)
        _ICONS2['p83_' + _n + '_r'] = _ins(_n, page=True); _GROUND.add('p83_' + _n + '_r')
    SETS['desk83'] = LK._with_extras('desk83', _desk83); LK.FLOORS['desk83'] = FLOOR


def ic_p83_start(c, t, o):
    """18. 12. (petrov83 row 3, Astra's note 03 "Light СТАРТ"): the СТАРТ panel of bunker_hall view wide lit on the prop's
    change_at word (dark before, a 0.3 s flicker on, then steady), drawn over the dark panel of `panel=0`. Place it at
    x 960, y 170 (the panel centre), s 1."""
    import math
    u = float(o.get('since', 0.0)) + .35
    if u < 0: return
    k = 1.0 if u > .3 else (.35 + .65 * (math.sin(u * 70) > 0)) * min(1.0, u / .3 + .3)
    p = skia.Paint(AntiAlias=True); p.setColor(skia.Color(0xdf, 0x21, 0x19, int(255 * k))); c.drawRect(skia.Rect(-192, -64, 192, 64), p)
    q = skia.Paint(AntiAlias=True)
    q.setShader(skia.GradientShader.MakeRadial((0, 0), 300, [skia.Color(252, 72, 59, int(110 * k)), skia.Color(252, 72, 59, 0)])); q.setBlendMode(skia.BlendMode.kScreen)
    c.drawCircle(0, 0, 300, q)
    f = skia.Font(skia.Typeface.MakeFromName('DejaVu Sans', skia.FontStyle.Bold()), 94); tp = skia.Paint(AntiAlias=True); tp.setColor(skia.Color(0xff, 0xf6, 0xdd, int(255 * k)))
    w = f.measureText('СТАРТ'); c.drawString('СТАРТ', -w / 2, 34, f, tp)


if os.environ.get('RM_P83INSERTS_OLD') != '1':
    from .props import IN_SET as _INSET
    _ICONS2['p83_start'] = ic_p83_start; _GROUND.add('p83_start'); _INSET.add('p83_start')


# 18. 12. (petrov83 cold open rows 4-13, Astra's rows.json + notes.txt, his 19:00 "jeď podle sebe"): four more parts of
# the sets, drawn on their cue word (prop="name@x,y@word*s"; since = t - cue - .35, so u = since + .35 is 0 on the word).
#   p83_count12  the launch counter on a hall wall screen (bunker_hall view wide: screen centre x 1364.5, y 619.5, s 1 =
#                the monitor's own bezel and screen): five places, place 1 red from the cut, place 2 lights on the word
#                (her row 05 "Replace 1 with 2 in the same counter");
#   p83_count25  the same counter, 1 and 2 red, places 3 4 5 come up on the word as faint outlines with faint numerals
#                (her row 06); s 2.4 on desk83 split=1 = the close-up of that screen on the wall half;
#   p83_glint    the sunlit glint on the Earth's edge (orbit_limb: view pov x 960, y 705; view side x 1180, y 741) flares
#                on the word (her row 04 "a single glint on the limb"); use it with glint=0 on the set;
#   p83_route    the warning's route (her row 08): the dashed route SERPUKHOV-15 -> MAIN COMMAND faint from the cut, on the
#                word a solid arrow runs 1.0 s from the left end and stops at the gate bar at the prop's x; the onward
#                route stays dashed. x = the gate (Petrov's desk), y = the line's height; spans x-730 .. x+760.
#   p83_hand_rest now settles 0.8 s onto the desk on its cue word (was still).
#   desk83 wall=1: the whole plate is the hall wall (Astra's panel stripes), for a wall screen in close-up (row 6).
# The counter, glint and route are parts of the set (props.IN_SET: behind the figures, with the set's close-up transform).
# RM_P83COLD2_OLD=1 = none of this (the four names unknown, hand_rest still), as before.
_RED = (0xdf, 0x21, 0x19); _MINT = (0x8f, 0xe0, 0xc0)


def _pc(rgb, a=255):
    p = skia.Paint(AntiAlias=True); p.setColor(skia.Color(rgb[0], rgb[1], rgb[2], int(max(0, min(255, a))))); return p


def _counter(lit_from, lit_cue, empty_cue):
    def ic(c, t, o):
        import math
        u = float(o.get('since', 0.0)) + .35
        c.drawRoundRect(skia.Rect(-112.5, -82.5, 141.5, 83.5), 7, 7, _pc((0x43, 0x53, 0x59)))  # Astra's monitor bezel (254 x 166)
        c.drawRoundRect(skia.Rect(-102.5, -73.5, 102.5, 73.5), 18, 18, _pc((0x15, 0x2a, 0x3d)))  # her navy screen (205 x 147)
        f = skia.Font(skia.Typeface.MakeFromName('DejaVu Sans', skia.FontStyle.Bold()), 22)
        for i in range(5):
            x0 = -97 + i * 39.4; r = skia.Rect(x0, -30, x0 + 33, 30); n = str(i + 1)
            if i < lit_from or (i < lit_cue and u >= 0):
                k = 1.0 if i < lit_from or u > .3 else (.35 + .65 * (math.sin(u * 70) > 0))
                c.drawRoundRect(r, 4, 4, _pc(_RED, 255 * k))
                q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeRadial((x0 + 16.5, 0), 40, [skia.Color(252, 72, 59, int(120 * k)), skia.Color(252, 72, 59, 0)])); q.setBlendMode(skia.BlendMode.kScreen); c.drawCircle(x0 + 16.5, 0, 40, q)
                w = f.measureText(n); c.drawString(n, x0 + 16.5 - w / 2, 8, f, _pc((0xff, 0xf6, 0xdd), 255 * k))
            elif i < empty_cue and u >= 0:
                a = min(1.0, u / .6)
                s = _pc(_MINT, 150 * a); s.setStyle(skia.Paint.kStroke_Style); s.setStrokeWidth(2.5); c.drawRoundRect(r, 4, 4, s)
                w = f.measureText(n); c.drawString(n, x0 + 16.5 - w / 2, 8, f, _pc(_MINT, 110 * a))
    return ic


def ic_p83_glint(c, t, o):
    u = float(o.get('since', 0.0)) + .35
    if u < 0: return
    k = min(1.0, u / .4) * (1.0 + .25 * max(0.0, 1 - u / .6))
    q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeRadial((0, 0), 128 * k, [skia.Color(0xff, 0xb8, 0x4c, 247), skia.Color(0xff, 0xb8, 0x4c, 0)])); c.drawCircle(0, 0, 128 * k, q)
    c.drawOval(skia.Rect(-35 * k, -10 * k, 35 * k, 10 * k), _pc((0xff, 0xfa, 0xda)))
    pa = skia.Path(); pa.moveTo(-103 * k, 0); pa.lineTo(0, -6 * k); pa.lineTo(104 * k, 0); pa.lineTo(0, 6 * k); pa.close(); c.drawPath(pa, _pc((255, 255, 255)))


def ic_p83_route(c, t, o):
    u = float(o.get('since', 0.0)) + .35
    from . import ontext as _OT
    f = _OT._font('big', 34)
    x0, x1 = -730.0, 760.0; gate = 0.0
    d = _pc((0xe8, 0xe2, 0xc8), 150); d.setStyle(skia.Paint.kStroke_Style); d.setStrokeWidth(5); d.setPathEffect(skia.DashPathEffect.Make([22, 16], 0))
    c.drawLine(x0, 0, x1 - 30, 0, d)
    head = skia.Path(); head.moveTo(x1, 0); head.lineTo(x1 - 34, -16); head.lineTo(x1 - 34, 16); head.close(); c.drawPath(head, _pc((0xe8, 0xe2, 0xc8), 150))
    c.drawString('SERPUKHOV-15', x0, -26, f, _pc((0xe8, 0xe2, 0xc8), 210)); w = f.measureText('MAIN COMMAND'); c.drawString('MAIN COMMAND', x1 - w, -26, f, _pc((0xe8, 0xe2, 0xc8), 210))
    if u < 0: return
    sm = (lambda v: v * v * (3 - 2 * v))(min(1.0, u / 1.0)); xe = x0 + (gate - 24 - x0) * sm
    s = _pc((0xff, 0xf6, 0xdd)); s.setStyle(skia.Paint.kStroke_Style); s.setStrokeWidth(9); s.setStrokeCap(skia.Paint.kRound_Cap); c.drawLine(x0, 0, xe - 20, 0, s)
    h = skia.Path(); h.moveTo(xe, 0); h.lineTo(xe - 30, -18); h.lineTo(xe - 30, 18); h.close(); c.drawPath(h, _pc((0xff, 0xf6, 0xdd)))
    if sm >= 1.0:
        g = _pc(_RED, 255 * min(1.0, (u - 1.0) / .2)); c.drawRoundRect(skia.Rect(gate - 7, -38, gate + 7, 38), 3, 3, g)


def _hand_rest(c, t, o):
    u = float(o.get('since', 0.0)); k = 1 - (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u / .8)))
    c.save(); c.translate(-140 * k, 40 * k); _ins('hand_rest')(c, t, o); c.restore()


if os.environ.get('RM_P83INSERTS_OLD') != '1' and os.environ.get('RM_P83COLD2_OLD') != '1':
    for _n, _f in (('p83_count12', _counter(1, 2, 2)), ('p83_count25', _counter(2, 2, 5)), ('p83_glint', ic_p83_glint), ('p83_route', ic_p83_route)):
        _ICONS2[_n] = _f; _GROUND.add(_n); _INSET.add(_n)
    _ICONS2['p83_hand_rest'] = _hand_rest


# 18. 12. (petrov83 act 2, rows 14-28, his 22:14 "Jj, jak jsi skončila"): the Eye's diagrams as parts of the sets, each on
# its cue word (u = since + .35 = 0 on the word), plus the plain plate `space83` (black space with stars, no Earth) for them.
#   p83_cone     the Eye's view: a faint cone from the satellite's lens down toward the Earth (orbit_limb side: x 571, y 429)
#   p83_plume    a rocket's heat dot through an infrared filter, with a reticle (orbit_limb pov: x 960, y 603)
#   p83_orbits9  the Earth and nine long orbits (Earth at one focus, 40 deg apart) drawn one after another, a satellite
#                at each apogee (space83: x, y = the Earth; s .6 fits the frame)
#   p83_relay    the watch handed over: Eye 1's line to the US missile fields dims, Eye 2's line comes on (space83 960, 780)
#   p83_apogee   one orbit, the satellite at its far point; the height line from the Earth runs out to it (space83 560, 620)
#   p83_why      a ground radar under the horizon, the satellite far out, a question mark between them (space83 960, 540)
#   p83_bars15 / p83_bars30  warning time on a hall screen: RADAR bar to 15 MIN, then SATELLITES to ~30 MIN (fakta F5)
#                (the counter's bezel; s 3.6 on desk83 wall=1)
#   p83_downlink the signal comes down: a dashed beam from the frame top to a pin SERPUKHOV-15 (orbit_limb pov: the pin)
#   p83_bases9   the nine base lights of Astra's US map lit one after another (look83 map: x 0, y 0, s 1)
#   p83_chain    SERPUKHOV-15 -> MAIN COMMAND boxes; the arrow stops at the CONFIRM gate (space83 960, 540)
# All props.IN_SET. RM_P83ACT2_OLD=1 = none of these, as before.
_W = (0xf4, 0xf4, 0xee)


def _u(o): return float(o.get('since', 0.0)) + .35
def _sm(v): v = min(1.0, max(0.0, v)); return v * v * (3 - 2 * v)
def _stroke(rgb, a, w, dash=None):
    p = _pc(rgb, a); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeCap(skia.Paint.kRound_Cap)
    if dash: p.setPathEffect(skia.DashPathEffect.Make(dash, 0))
    return p
def _txt(c, s, x, y, size, rgb, a=255, center=True):
    from . import ontext as _OT
    f = _OT._font('big', size); w = f.measureText(s) if center else 0; c.drawString(s, x - w / 2, y, f, _pc(rgb, a))
def _glow(c, x, y, r, rgb, a):
    q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeRadial((x, y), r, [skia.Color(rgb[0], rgb[1], rgb[2], int(a)), skia.Color(rgb[0], rgb[1], rgb[2], 0)])); c.drawCircle(x, y, r, q)
def _earth(c, x, y, r):
    c.drawCircle(x, y, r, _pc((0x15, 0x43, 0x63))); c.drawCircle(x, y, r, _stroke((0x87, 0xd5, 0xfc), 255, 4)); _glow(c, x, y, r * 1.25, (0x21, 0x69, 0x91), 90)
def _sat(c, x, y, k=1.0, lit=1.0):
    c.drawRect(skia.Rect(x - 14 * k, y - 4 * k, x + 14 * k, y + 4 * k), _pc((0x33, 0x4e, 0x70), 255 * lit)); c.drawCircle(x, y, 6 * k, _pc((0xe3, 0xd6, 0xb7), 255 * lit))


def ic_p83_cone(c, t, o):
    u = _u(o)
    if u < 0: return
    a = _sm(u / .6) * (.85 + .15 * __import__('math').sin(u * 3)); import math
    th = math.radians(27); L = 900; h = math.radians(7)
    pa = skia.Path(); pa.moveTo(0, 0); pa.lineTo(L * math.cos(th - h), L * math.sin(th - h)); pa.lineTo(L * math.cos(th + h), L * math.sin(th + h)); pa.close()
    q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeLinear([(0, 0), (L * math.cos(th), L * math.sin(th))], [skia.Color(0xff, 0xd8, 0x8c, int(110 * a)), skia.Color(0xff, 0xd8, 0x8c, 0)])); c.drawPath(pa, q)


def ic_p83_plume(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .7)
    q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeRadial((0, 0), 700, [skia.Color(120, 10, 10, int(90 * k)), skia.Color(40, 0, 0, int(140 * k))])); c.drawRect(skia.Rect(-1300, -800, 1300, 800), q)  # the infrared filter
    _glow(c, 0, 0, 110 * k, (0xff, 0x91, 0x47), 255); c.drawCircle(0, 0, 14 * k, _pc((0xff, 0xf6, 0xca)))
    s = _stroke((0xff, 0xf6, 0xdd), 230 * k, 4); r = 70 + 30 * (1 - k)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        c.drawLine(sx * r, sy * r, sx * (r - 26), sy * r, s); c.drawLine(sx * r, sy * r, sx * r, sy * (r - 26), s)


def _ellipse_pts(cx, cy, a, b, rot, n=180, upto=1.0):
    import math
    pts = []
    for i in range(int(n * upto) + 1):
        w = 2 * math.pi * i / n; x, y = a * math.cos(w), b * math.sin(w)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    return pts


def _poly(c, pts, p):
    if len(pts) < 2: return
    pa = skia.Path(); pa.moveTo(*pts[0])
    for q in pts[1:]: pa.lineTo(*q)
    c.drawPath(pa, p)


def ic_p83_orbits9(c, t, o):
    import math
    u = _u(o); a, b = 430.0, 210.0; f = math.sqrt(a * a - b * b)
    _earth(c, 0, 0, 62)
    for k in range(9):
        th = math.radians(-90 + k * 40); cx, cy = f * math.cos(th), f * math.sin(th)
        v = 1.0 if u >= 0 and u > k * .18 + .5 else (0.0 if u < 0 else max(0.0, (u - k * .18) / .5))
        if v <= 0: continue
        _poly(c, _ellipse_pts(cx, cy, a, b, th, upto=v), _stroke(_W, 170, 3))
        if v >= 1.0: _sat(c, (a + f) * math.cos(th), (a + f) * math.sin(th), 1.4)


def ic_p83_relay(c, t, o):
    u = _u(o); _earth(c, 0, 0, 300)
    fx, fy = 0, -300; c.drawCircle(fx, fy, 12, _pc(_MINT)); _txt(c, 'MISSILE FIELDS', fx, fy + 52, 30, _MINT, 220)
    k = _sm(u / .8) if u >= 0 else 0.0
    A, B = (-440, -600), (440, -600)
    _sat(c, *A, 2.2, 1 - .6 * k); _sat(c, *B, 2.2, .4 + .6 * k)
    _txt(c, 'EYE 1', A[0], A[1] - 40, 30, _W, 230 * (1 - .5 * k)); _txt(c, 'EYE 2', B[0], B[1] - 40, 30, _W, 115 + 115 * k)
    c.drawLine(A[0], A[1] + 10, fx, fy - 14, _stroke((0xff, 0xd8, 0x8c), 230 * (1 - k), 4))
    if k > 0: c.drawLine(B[0], B[1] + 10, B[0] + (fx - B[0]) * k, B[1] + 10 + (fy - 14 - B[1] - 10) * k, _stroke((0xff, 0xd8, 0x8c), 230, 4))


def ic_p83_apogee(c, t, o):
    import math
    u = _u(o); a, b = 560.0, 260.0; f = math.sqrt(a * a - b * b)
    _earth(c, 0, 0, 70); _poly(c, _ellipse_pts(f, 0, a, b, 0), _stroke(_W, 150, 3))
    sx = a + f; _sat(c, sx, 0, 2.0); _glow(c, sx, 0, 40, (0xff, 0xd8, 0x8c), 120)
    if u < 0: return
    k = _sm(u / 1.2); c.drawLine(74, 0, 74 + (sx - 100) * k, 0, _stroke((0xff, 0xd8, 0x8c), 255, 5, [18, 12]))
    for x in (74, sx - 26): c.drawLine(x, -22, x, 22, _stroke((0xff, 0xd8, 0x8c), 255 * k, 4))


def ic_p83_why(c, t, o):
    import math
    u = _u(o)
    g = skia.Path(); g.moveTo(-1100, 420); g.quadTo(0, 330, 1100, 420); g.lineTo(1100, 700); g.lineTo(-1100, 700); g.close(); c.drawPath(g, _pc((0x15, 0x43, 0x63)))
    c.drawPath(g, _stroke((0x87, 0xd5, 0xfc), 255, 4))
    rx, ry = -560, 340  # the ground radar: mast and dish
    c.drawLine(rx, ry + 30, rx, ry - 40, _stroke(_W, 255, 6)); d = skia.Path(); d.addArc(skia.Rect(rx - 70, ry - 150, rx + 70, ry - 10), 20, 140); c.drawPath(d, _stroke(_W, 255, 6))
    _sat(c, 600, -380, 2.4)
    c.drawLine(rx + 40, ry - 90, 560, -360, _stroke(_W, 90, 3, [14, 12]))
    if u < 0: return
    k = _sm(u / .5); _txt(c, '?', 30, -40 + 20 * (1 - k), 190 * (.7 + .3 * k), (0xff, 0xd8, 0x8c), 255 * k)


def _bars(n_from, n_to):
    def ic(c, t, o):
        u = _u(o)
        c.drawRoundRect(skia.Rect(-112.5, -82.5, 141.5, 83.5), 7, 7, _pc((0x43, 0x53, 0x59))); c.drawRoundRect(skia.Rect(-102.5, -73.5, 102.5, 73.5), 18, 18, _pc((0x15, 0x2a, 0x3d)))
        f = skia.Font(skia.Typeface.MakeFromName('DejaVu Sans', skia.FontStyle.Bold()), 11)
        rows = (('RADAR', 15, False), ('SATELLITES', 30, True))
        for i, (lab, mins, dashed) in enumerate(rows):
            y = -40 + i * 44
            if i < n_from: k = 1.0
            elif i < n_to and u >= 0: k = _sm(u / 1.0)
            else: continue
            w = 170 * mins / 30 * k; c.drawRect(skia.Rect(-92, y, -92 + w, y + 16), _pc(_RED if i == 0 else (0xff, 0xd8, 0x8c)))
            if dashed and k >= 1: c.drawLine(-92 + w, y - 3, -92 + w, y + 19, _stroke(_W, 255, 2, [3, 3]))
        for i, (lab, mins, dashed) in enumerate(rows):  # the label line above each bar, its minutes once the bar is full
            y = -40 + i * 44; done = i < n_from or (i < n_to and u >= 1.0)
            c.drawString(lab + ('   ' + ('~' if dashed else '') + f'{mins} MIN' if done else ''), -92, y - 6, f, _pc(_MINT, 230))
    return ic


def ic_p83_downlink(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .8); y0 = -900
    c.drawLine(0, y0, 0, y0 + (0 - 30 - y0) * k, _stroke((0xff, 0xd8, 0x8c), 255, 5, [20, 14]))
    if k >= 1:
        p = _sm((u - .8) / .3); c.drawCircle(0, 0, 16 * p, _pc(_RED)); c.drawCircle(0, 0, 16 * p, _stroke(_W, 255, 3)); _txt(c, 'SERPUKHOV-15', 0, 70, 44, _W, 255 * p)


def ic_p83_bases9(c, t, o):
    u = _u(o)
    if os.environ.get('RM_P83BASES_OLD') != '1':  # her nine mint dots sit elsewhere: painted over with her land colour, so only the real bases light
        for i, j in [(21, 16), (30, 24), (39, 18), (43, 29), (34, 39), (26, 45), (45, 51), (56, 44), (64, 56)]: c.drawCircle(261 + i * 13.98, 140 + j * 8.04, 18, _pc((0x12, 0x3c, 0x42)))
    if u < 0: return
    # 18. 12. (his 22:42 "Spravit co nesedí"): the nine 1983 ICBM bases (six Minuteman wings + three Titan II wings; fakta F7b,
    # THEORY: which nine S2 means is not stated) on Astra's map by lon / lat, x% = (lon+125)/58*96+2, y% = (49-lat)/24*90+5;
    # Malmstrom, Minot, Grand Forks, Ellsworth, F. E. Warren, Whiteman, McConnell, Davis-Monthan, Little Rock. RM_P83BASES_OLD=1 = her dots.
    pts = ([(24.8, 10.6), (41.1, 7.3), (47.7, 8.9), (38.2, 23.2), (35.3, 34.4), (54.1, 43.5), (47.9, 47.7), (25.4, 68.1), (56.4, 57.8)] if os.environ.get('RM_P83BASES_OLD') != '1' else [(21, 16), (30, 24), (39, 18), (43, 29), (34, 39), (26, 45), (45, 51), (56, 44), (64, 56)])
    for k, (i, j) in enumerate(pts):
        v = (u - k * .14) / .25
        if v <= 0: continue
        x, y = 261 + i * 13.98, 140 + j * 8.04; v = min(1.0, v)
        _glow(c, x, y, 46 * v, (0xff, 0xd8, 0x8c), 200); c.drawCircle(x, y, 9 * v, _pc((0xff, 0xf6, 0xca)))


def ic_p83_chain(c, t, o):
    u = _u(o)
    for x, lab in ((-430, 'SERPUKHOV-15'), (430, 'MAIN COMMAND')):
        c.drawRoundRect(skia.Rect(x - 200, -60, x + 200, 60), 8, 8, _stroke(_W, 230, 4)); _txt(c, lab, x, 16, 44, _W, 240)
    c.drawLine(-230, 0, 230, 0, _stroke(_W, 110, 4, [18, 14]))
    gx = 0; c.drawRoundRect(skia.Rect(gx - 100, -38, gx + 100, 38), 5, 5, _pc((0x02, 0x05, 0x0a))); c.drawRoundRect(skia.Rect(gx - 100, -38, gx + 100, 38), 5, 5, _stroke(_RED, 255, 5)); _txt(c, 'CONFIRM', gx, 14, 36, _RED, 255)
    if u < 0: return
    k = _sm(u / 1.0); xe = -230 + (gx - 112 + 230) * k
    c.drawLine(-230, 0, xe - 20, 0, _stroke((0xff, 0xf6, 0xdd), 255, 9))
    h = skia.Path(); h.moveTo(xe, 0); h.lineTo(xe - 30, -18); h.lineTo(xe - 30, 18); h.close(); c.drawPath(h, _pc((0xff, 0xf6, 0xdd)))


def ic_p83_desklamp(c, t, o):
    """18. 12. (row 28 "one lit desk"): a warm pool of light on the duty desk (bunker_hall view wide: x 898, y 714), from the cut."""
    q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeRadial((0, 0), 520, [skia.Color(0xff, 0xd3, 0x8a, 120), skia.Color(0xff, 0xd3, 0x8a, 0)])); q.setBlendMode(skia.BlendMode.kScreen)
    c.save(); c.scale(1, .63); c.drawCircle(0, 0, 520, q); c.restore()


def _space83(c, o):
    """plain black space with stars (the act 2 diagrams), no Earth: Astra's orbit_limb star field, seeded."""
    import random
    rng = random.Random(o.get('seed', 15)); p = skia.Paint(AntiAlias=True)
    p.setColor(skia.Color(0x02, 0x05, 0x0a)); c.drawRect(skia.Rect(-200, -200, 2120, 1280), p)
    for _ in range(300):
        x, y = rng.uniform(-200, 2120), rng.uniform(-200, 1280); p.setColor(skia.Color(0xc7, 0xe0, 0xed, int(255 * rng.uniform(.25, .9)))); c.drawCircle(x, y, 1.4, p)
    return dict(floor=FLOOR, ambient=None, lights=[], bulbs=[], outdoor=True, windows=[], spots=[(960, FLOOR)], exit_x=-200)


if os.environ.get('RM_P83INSERTS_OLD') != '1' and os.environ.get('RM_P83ACT2_OLD') != '1':
    for _n, _f in (('p83_cone', ic_p83_cone), ('p83_plume', ic_p83_plume), ('p83_orbits9', ic_p83_orbits9), ('p83_relay', ic_p83_relay),
                   ('p83_apogee', ic_p83_apogee), ('p83_why', ic_p83_why), ('p83_bars15', _bars(0, 1)), ('p83_bars30', _bars(1, 2)),
                   ('p83_downlink', ic_p83_downlink), ('p83_desklamp', ic_p83_desklamp), ('p83_bases9', ic_p83_bases9), ('p83_chain', ic_p83_chain)):
        _ICONS2[_n] = _f; _GROUND.add(_n); _INSET.add(_n)
    SETS['space83'] = LK._with_extras('space83', _goldkey(_space83)); LK.FLOORS['space83'] = FLOOR


# 18. 12. (petrov83 act 3, rows 29-44, his 22:42 "a dál"; obraz rows; his A2 note 10:14: an animated cutaway of how the Eye
# sees and of the physical effect, hedged): white diagram lines on space83, one geometry for the whole act.
#   E = the Earth (centre 1000, 1750, r 1100), S = the Eye far out (1780, 120), T = where its sight line grazes the Earth
#   (the missile fields), Sun0 = the Sun behind the Earth (its glare blocked), Sun1 = the Sun on the line Sun-fields-Eye.
#   p83_e_title (29) the sight line runs from the Eye to the fields;  p83_e_down (30) a straight-down view, crossed out;
#   p83_e_sunlit (31) the rocket's dot drowns in sunlit ground;  p83_e_side (32) the line skims the curve, the far part faint;
#   p83_e_sun (35) the Sun's rays stop at the Earth;  p83_e_weak (36) a red marker on the sight line;
#   p83_e_line (37) the Sun slides into line, the dashed line Sun-fields-Eye lights;  p83_e_bounce (39) a ray from the Sun hits
#   the cloud top at T and runs back up the sight line to the Eye;  p83_e_versus (40) GLINT and LAUNCH, the same dot, "=";
#   p83_e_trace (41) one sensor trace, two identical blips;  p83_fieldmark (33, orbit_limb pov 960, 705) a bracket on the
#   fields;  p83_hotdot (34, orbit_limb pov 960, 700) a hot dot climbing off the limb;  p83_kal (43, space83) the airliner's
#   dashed route ends at a red pin;  p83_dots269 (44, space83) 269 small marks come up one after another.
#   The p83_e_* geometry props sit at x 0, y 0, s 1 on space83; p83_e_versus, p83_e_trace, p83_kal, p83_dots269 are centred
#   (x 960, y 540). RM_P83ACT3_OLD=1 = none of these.
def _geo():
    import math
    E, R, S = (1000.0, 1750.0), 1100.0, (1780.0, 120.0)
    dx, dy = E[0] - S[0], E[1] - S[1]; dd = math.hypot(dx, dy); a = math.asin(R / dd); b = math.atan2(dy, dx) + a  # the tangent ray
    L = math.sqrt(dd * dd - R * R); T = (S[0] + L * math.cos(b), S[1] + L * math.sin(b)); d = (math.cos(b), math.sin(b))
    Sun1 = (T[0] + d[0] * 450, T[1] + d[1] * 450); Sun0 = (50.0, 1050.0)  # Sun0 below the sight line, behind the Earth as the Eye sees it
    return E, R, S, T, d, Sun0, Sun1


def _base(c, sight=0.0, far=False):
    E, R, S, T, d, _, _ = _geo()
    c.drawCircle(E[0], E[1], R, _pc((0x0c, 0x22, 0x33))); c.drawCircle(E[0], E[1], R, _stroke(_W, 255, 4))
    c.drawCircle(T[0], T[1], 9, _pc(_MINT)); _txt(c, 'MISSILE FIELDS', T[0] - 10, T[1] + 52, 30, _MINT, 230)
    _sat(c, S[0], S[1], 2.6); _txt(c, 'EYE', S[0], S[1] - 44, 32, _W, 240)
    if sight > 0: c.drawLine(S[0], S[1], S[0] + (T[0] - S[0]) * sight, S[1] + (T[1] - S[1]) * sight, _stroke(_W, 235, 4))
    if far: c.drawLine(T[0], T[1], T[0] + d[0] * 700, T[1] + d[1] * 700, _stroke(_W, 90, 3, [14, 12]))
    return E, R, S, T, d


def _sun(c, x, y, k=1.0):
    _glow(c, x, y, 120 * k, (0xff, 0xd8, 0x8c), 200); c.drawCircle(x, y, 32 * k, _pc((0xff, 0xe9, 0xb0)))


def ic_p83_e_title(c, t, o):
    u = _u(o); _base(c, _sm(u / 1.2) if u >= 0 else 0.0)


def ic_p83_e_down(c, t, o):
    import math
    u = _u(o); E, R = (960.0, 1650.0), 1050.0
    c.drawCircle(E[0], E[1], R, _pc((0x0c, 0x22, 0x33))); c.drawCircle(E[0], E[1], R, _stroke(_W, 255, 4))
    _sat(c, 960, 170, 2.6); c.drawLine(960, 200, 960, 590, _stroke(_W, 200, 4, [14, 12])); _txt(c, 'AMERICA', 960, 660, 34, _MINT, 230)
    if u < 0: return
    k = _sm(u / .4); s = _stroke(_RED, 255 * k, 12)
    c.drawLine(900, 330, 1020, 450, s); c.drawLine(1020, 330, 900, 450, s)


def ic_p83_e_sunlit(c, t, o):
    u = _u(o); k = _sm(u / 1.2) if u >= 0 else 0.0
    q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeLinear([(0, 380), (0, 1080)], [skia.Color(0xff, 0xe9, 0xb0, int(40 + 200 * k)), skia.Color(0xd8, 0xb8, 0x70, int(60 + 180 * k))])); c.drawRect(skia.Rect(-200, 380, 2120, 1280), q)
    c.drawLine(-200, 380, 2120, 380, _stroke(_W, 255, 4)); _txt(c, 'SUNLIT GROUND', 960, 1000, 36, (0x30, 0x2a, 0x20), 200)
    _glow(c, 960, 660, 60, (0xff, 0x91, 0x47), 230 * (1 - .85 * k)); c.drawCircle(960, 660, 9, _pc((0xff, 0x60, 0x30), 255 * (1 - .8 * k)))


def ic_p83_e_side(c, t, o):
    u = _u(o); _base(c, _sm(u / 3.0) if u >= 0 else 0.0, far=u >= 3.0)


def ic_p83_e_sun(c, t, o):
    import math
    u = _u(o); _, _, _, _, _, Sun0, _ = _geo(); _sun(c, *Sun0); E, R, S, T, d = _base(c, 1.0)
    if u < 0: return
    k = _sm(u / 1.0)
    for ang in (0.0, .05, .10, .15):  # rays toward the Eye and below it, each stopped where it meets the Earth
        vx, vy = S[0] - Sun0[0], S[1] - Sun0[1]; ca, sa = math.cos(ang), math.sin(ang); vx, vy = vx * ca - vy * sa, vx * sa + vy * ca
        n = math.hypot(vx, vy); vx, vy = vx / n, vy / n
        fx, fy = Sun0[0] - E[0], Sun0[1] - E[1]; bq = fx * vx + fy * vy; cq = fx * fx + fy * fy - R * R; disc = bq * bq - cq
        hit = (-bq - math.sqrt(disc)) if disc > 0 and (-bq - math.sqrt(disc)) > 0 else 900
        L = hit * k; c.drawLine(Sun0[0], Sun0[1], Sun0[0] + vx * L, Sun0[1] + vy * L, _stroke((0xff, 0xd8, 0x8c), 220, 4))
        if k >= 1 and hit < 900: c.drawCircle(Sun0[0] + vx * hit, Sun0[1] + vy * hit, 7, _pc((0xff, 0xd8, 0x8c)))


def ic_p83_e_weak(c, t, o):
    u = _u(o); E, R, S, T, d = _base(c, 1.0)
    if u < 0: return
    k = _sm(u / .4); mx, my = (S[0] + T[0]) / 2, (S[1] + T[1]) / 2
    _glow(c, mx, my, 70 * k, _RED, 200); c.drawCircle(mx, my, 20 * k, _pc(_RED)); c.drawCircle(mx, my, 20 * k, _stroke(_W, 255, 3))


def ic_p83_e_line(c, t, o):
    u = _u(o); _, _, _, _, _, Sun0, Sun1 = _geo()
    k = _sm(u / 1.6) if u >= 0 else 0.0
    _sun(c, Sun0[0] + (Sun1[0] - Sun0[0]) * k, Sun0[1] + (Sun1[1] - Sun0[1]) * k); E, R, S, T, d = _base(c, 1.0)
    if k >= 1: c.drawLine(Sun1[0], Sun1[1], S[0], S[1], _stroke((0xff, 0xd8, 0x8c), 255 * _sm((u - 1.6) / .4), 3, [16, 10]))


def ic_p83_e_bounce(c, t, o):
    u = _u(o); _, _, _, _, _, _, Sun1 = _geo(); _sun(c, *Sun1); E, R, S, T, d = _base(c, 1.0); c.drawOval(skia.Rect(T[0] - 70, T[1] - 30, T[0] + 50, T[1] - 4), _pc((0xe9, 0xee, 0xe5), 230))  # the cloud top
    if u < 0: return
    k1 = _sm(u / .8); c.drawLine(Sun1[0], Sun1[1], Sun1[0] + (T[0] - Sun1[0]) * k1, Sun1[1] + (T[1] - 18 - Sun1[1]) * k1, _stroke((0xff, 0xd8, 0x8c), 255, 5))
    if u > .8:
        k2 = _sm((u - .8) / 1.0); c.drawLine(T[0], T[1] - 18, T[0] + (S[0] - T[0]) * k2, T[1] - 18 + (S[1] - T[1] + 18) * k2, _stroke((0xff, 0xd8, 0x8c), 255, 5))
        _glow(c, T[0], T[1] - 18, 80, (0xff, 0xd8, 0x8c), 230)
        if k2 >= 1: _glow(c, S[0], S[1], 110, (0xff, 0xd8, 0x8c), 230 * min(1.0, (u - 1.8) / .3))


def ic_p83_e_versus(c, t, o):
    u = _u(o)
    for x, lab in ((-430, 'GLINT OFF A CLOUD'), (430, "ROCKET'S BURN")):
        c.drawRoundRect(skia.Rect(x - 330, -260, x + 330, 260), 10, 10, _stroke(_W, 200, 4)); _txt(c, lab, x, 220, 36, _W, 235)
        _glow(c, x, -20, 110, (0xff, 0xb8, 0x4c), 240); c.drawCircle(x, -20, 18, _pc((0xff, 0xfa, 0xda)))
    c.drawOval(skia.Rect(-430 - 160, 40, -430 + 160, 100), _pc((0xe9, 0xee, 0xe5), 200))
    rk = skia.Path(); rk.moveTo(430, 150); rk.lineTo(415, 60); rk.lineTo(445, 60); rk.close(); c.drawPath(rk, _pc(_W, 220))
    if u < 0: return
    _txt(c, '=', 0, 30, 140, (0xff, 0xd8, 0x8c), 255 * _sm(u / .4))


def ic_p83_e_trace(c, t, o):
    u = _u(o); k = _sm(u / 1.6) if u >= 0 else 0.0
    c.drawLine(-760, 160, 760, 160, _stroke(_W, 90, 2)); _txt(c, 'HEAT SENSOR', -620, 230, 30, _MINT, 220)
    if k <= 0: return
    import math
    pts = []
    for i in range(301):
        x = -760 + i * 1520 / 300
        if x > -760 + 1520 * k: break
        y = 160 - 300 * (math.exp(-((x + 340) / 34) ** 2) + math.exp(-((x - 340) / 34) ** 2))
        pts.append((x, y))
    _poly(c, pts, _stroke((0xff, 0xd8, 0x8c), 255, 5))
    for x, lab, at in ((-340, 'GLINT', .3), (340, 'LAUNCH', .75)):
        if k > at: _txt(c, lab, x, -190, 38, _W, 255 * min(1.0, (k - at) / .15))


def ic_p83_fieldmark(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .5); s = _stroke(_MINT, 255 * k, 4); r = 90 + 40 * (1 - k)
    for sx in (-1, 1):
        c.drawLine(sx * r, -40, sx * r, 20, s); c.drawLine(sx * r, -40, sx * (r - 24), -40, s); c.drawLine(sx * r, 20, sx * (r - 24), 20, s)
    _txt(c, 'MISSILE FIELDS', 0, 80, 34, _MINT, 255 * k)


def ic_p83_hotdot(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / 2.0); y = -150 * k
    for i in range(6): c.drawCircle(0, y + i * 14 * k, 6 - i, _pc((0xff, 0x91, 0x47), 120 - i * 18))
    _glow(c, 0, y, 60, (0xff, 0x91, 0x47), 255); c.drawCircle(0, y, 9, _pc((0xff, 0xf6, 0xca)))


def ic_p83_kal(c, t, o):
    u = _u(o); k = _sm(u / 2.2) if u >= 0 else 0.0
    import math
    pts = [(-760 + i * 15.2, 120 - 260 * math.sin(i / 100 * math.pi) * .8) for i in range(101)]
    _poly(c, pts, _stroke(_W, 110, 4, [16, 12]))
    n = int(100 * k); _poly(c, pts[:n + 1], _stroke(_W, 255, 4))
    x, y = pts[n]
    if k < 1:
        p = skia.Path(); p.moveTo(x + 22, y); p.lineTo(x - 16, y - 10); p.lineTo(x - 10, y); p.lineTo(x - 16, y + 10); p.close(); c.drawPath(p, _pc(_W))
    else:
        c.drawCircle(x, y, 18, _pc(_RED)); c.drawCircle(x, y, 18, _stroke(_W, 255, 3))


def ic_p83_dots269(c, t, o):
    u = _u(o)
    if u < 0: return
    n = min(269, int(269 * u / 2.0))
    for i in range(n):
        col, row = i % 27, i // 27
        c.drawCircle(-520 + col * 40, -200 + row * 40, 7, _pc(_W, 220))


if os.environ.get('RM_P83INSERTS_OLD') != '1' and os.environ.get('RM_P83ACT3_OLD') != '1':
    for _n, _f in (('p83_e_title', ic_p83_e_title), ('p83_e_down', ic_p83_e_down), ('p83_e_sunlit', ic_p83_e_sunlit), ('p83_e_side', ic_p83_e_side),
                   ('p83_e_sun', ic_p83_e_sun), ('p83_e_weak', ic_p83_e_weak), ('p83_e_line', ic_p83_e_line), ('p83_e_bounce', ic_p83_e_bounce),
                   ('p83_e_versus', ic_p83_e_versus), ('p83_e_trace', ic_p83_e_trace), ('p83_fieldmark', ic_p83_fieldmark), ('p83_hotdot', ic_p83_hotdot),
                   ('p83_kal', ic_p83_kal), ('p83_dots269', ic_p83_dots269)):
        _ICONS2[_n] = _f; _GROUND.add(_n); _INSET.add(_n)


# 18. 12. (petrov83 act 4, rows 45-65, the decisive scene; his 22:14 / 22:42 "a dál"): the count goes on and his checks,
# as parts of the sets, each on its cue word (u = since + .35 = 0 on the word). Light key: red panel + green console glow.
#   p83_count23 / p83_count34 / p83_count45  the hall counter (as p83_count12): places up to n red, place n+1 lights on the word
#   p83_instr    the duty instruction page on desk83 (960, 540): ruled lines, a field TIME TO REPORT with nothing in it; on
#                the word a red outline pulses round the empty field
#   p83_readouts a console strip of six readouts on desk83 (960, 540): each lights red LAUNCH, 0.22 s apart from the word
#   p83_upline   SERPUKHOV-15 -> MAIN COMMAND: his arrow runs the whole way, no gate, the far box lights (space83 960, 540)
#   p83_five     5 REPORTED (five red dots) vs AN ATTACK (hundreds of dots filling from the word) (space83 960, 540)
#   p83_levels   29 check boxes in a row ticked green left to right in 1.6 s from the word, SECURITY LEVELS (space83 960, 540)
#   p83_radar    a round green scope, the sweep turning from the cut, no echo; NO TARGETS on the word (desk83 wall=1 960, 540)
#   p83_checks   WHAT DOES NOT FIT: four lines from the cut, a fifth VISUAL CHANNEL comes in red on the word (space83 960, 540)
#   p83_channels two hall screens: VISUAL (the Earth's edge, nothing) | DATA (a blip, LAUNCH); a red not-equal on the word
#                (desk83 wall=1 960, 540)
#   p83_noattack SERPUKHOV-15 -> MAIN COMMAND, ATTACK on the line struck through on the word, MALFUNCTION under it (space83)
# All props.IN_SET. RM_P83ACT4_OLD=1 = none of these, as before.
_G = (0x7d, 0xe8, 0x9a)


def ic_p83_instr(c, t, o):
    u = _u(o)
    c.drawRect(skia.Rect(-330, -440, 330, 440), _pc((0xe8, 0xe0, 0xc8))); c.drawRect(skia.Rect(-330, -440, 330, 440), _stroke((0x8a, 0x7e, 0x66), 255, 3))
    _txt(c, 'DUTY INSTRUCTION', 0, -360, 40, (0x2a, 0x24, 0x1c))
    for i in range(14):
        y = -300 + i * 38
        if 6 <= i <= 8: continue
        c.drawRect(skia.Rect(-280, y, 280 - (i * 37) % 140, y + 9), _pc((0x7a, 0x70, 0x5e), 200))
    _txt(c, 'TIME TO REPORT:', -120, -40, 30, (0x2a, 0x24, 0x1c))
    c.drawRect(skia.Rect(40, -72, 280, -28), _stroke((0x5a, 0x50, 0x40), 255, 2))
    if u < 0: return
    import math
    k = _sm(u / .4) * (.75 + .25 * math.sin(u * 6))
    c.drawRoundRect(skia.Rect(28, -84, 292, -16), 6, 6, _stroke(_RED, 255 * k, 6))


def ic_p83_readouts(c, t, o):
    u = _u(o)
    c.drawRoundRect(skia.Rect(-820, -150, 820, 150), 10, 10, _pc((0x2f, 0x3b, 0x3a)))
    for i in range(6):
        x = -680 + i * 272; r = skia.Rect(x - 115, -80, x + 115, 80)
        c.drawRoundRect(r, 6, 6, _pc((0x0d, 0x18, 0x16)))
        _txt(c, 'CH %d' % (i + 1), x, 128, 26, _G, 150)
        if u >= i * .22:
            k = _sm((u - i * .22) / .15); _glow(c, x, 0, 170, (252, 72, 59), 120 * k)
            c.drawRoundRect(r, 6, 6, _pc(_RED, 230 * k)); _txt(c, 'LAUNCH', x, 14, 40, (0xff, 0xf6, 0xdd), 255 * k)
        else:
            c.drawRoundRect(r, 6, 6, _stroke(_G, 90, 2))


def _boxes(c, a=230):
    for x, lab in ((-430, 'SERPUKHOV-15'), (430, 'MAIN COMMAND')):
        c.drawRoundRect(skia.Rect(x - 200, -60, x + 200, 60), 8, 8, _stroke(_W, a, 4)); _txt(c, lab, x, 16, 44, _W, a + 10)


def _arrow(c, x0, xe, a=255):
    c.drawLine(x0, 0, xe - 20, 0, _stroke((0xff, 0xf6, 0xdd), a, 9))
    h = skia.Path(); h.moveTo(xe, 0); h.lineTo(xe - 30, -18); h.lineTo(xe - 30, 18); h.close(); c.drawPath(h, _pc((0xff, 0xf6, 0xdd), a))


def ic_p83_upline(c, t, o):
    u = _u(o); _boxes(c); c.drawLine(-230, 0, 230, 0, _stroke(_W, 110, 4, [18, 14]))
    if u < 0: return
    k = _sm(u / 1.2); _arrow(c, -230, -230 + (460 - 2) * k)
    if k >= 1:
        g = _sm((u - 1.2) / .3); c.drawRoundRect(skia.Rect(230, -60, 630, 60), 8, 8, _pc((0xff, 0xf6, 0xdd), 60 * g)); _glow(c, 430, 0, 260, (0xff, 0xf6, 0xdd), 70 * g)


def ic_p83_five(c, t, o):
    u = _u(o)
    for x, lab in ((-470, '5 REPORTED'), (470, 'AN ATTACK?')):
        c.drawRoundRect(skia.Rect(x - 380, -300, x + 380, 300), 10, 10, _stroke(_W, 200, 4)); _txt(c, lab, x, 270, 40, _W, 235)
    for i in range(5): c.drawCircle(-470 - 160 + i * 80, -20, 14, _pc(_RED))
    if u < 0: return
    import random
    rnd = random.Random(83); n = min(400, int(400 * _sm(u / 1.8)))
    for i in range(n): c.drawCircle(470 + rnd.uniform(-340, 340), rnd.uniform(-260, 200), 6, _pc(_RED, 210))


def ic_p83_levels(c, t, o):
    u = _u(o); k = _sm(u / 1.6) if u >= 0 else 0.0
    _txt(c, 'SECURITY LEVELS', 0, -120, 48, _W, 235)
    for i in range(29):
        x = -812 + i * 58; r = skia.Rect(x - 22, -22, x + 22, 22)
        c.drawRoundRect(r, 4, 4, _stroke(_W, 170, 3))
        if k * 29 > i:
            c.drawRoundRect(r, 4, 4, _pc(_G, 200)); ck = skia.Path(); ck.moveTo(x - 11, 0); ck.lineTo(x - 3, 10); ck.lineTo(x + 12, -10)
            p = _stroke((0x06, 0x20, 0x10), 255, 5); c.drawPath(ck, p)
        if i in (27, 28): _txt(c, str(i + 1), x, 70, 30, _W, 220)
    if k >= 1: _txt(c, '28 OR 29: ALL PASSED', 0, 170, 44, _G, 255 * _sm((u - 1.6) / .3))


def ic_p83_radar(c, t, o):
    import math
    u = _u(o); R = 330
    c.drawRoundRect(skia.Rect(-420, -420, 420, 470), 14, 14, _pc((0x43, 0x53, 0x59)))
    c.drawCircle(0, 0, R, _pc((0x06, 0x14, 0x0c)))
    for rr in (110, 220, R): c.drawCircle(0, 0, rr, _stroke(_G, 80, 2))
    c.drawLine(-R, 0, R, 0, _stroke(_G, 60, 2)); c.drawLine(0, -R, 0, R, _stroke(_G, 60, 2))
    a = float(t) * 2.1
    for j in range(14):
        b = a - j * .045; c.drawLine(0, 0, R * math.cos(b), R * math.sin(b), _stroke(_G, 200 - j * 14, 6 if j == 0 else 4))
    _txt(c, 'GROUND RADAR', 0, 440, 40, _G, 220)
    if u >= 0: _txt(c, 'NO TARGETS', 0, -360, 44, _G, 255 * _sm(u / .3))


def ic_p83_checks(c, t, o):
    u = _u(o)
    _txt(c, 'WHAT DOES NOT FIT', 0, -330, 56, _W, 245)
    rows = ['ONLY 5 MISSILES', '28-29 LEVELS: TOO CLEAN', 'GROUND RADARS: NOTHING', 'SATELLITE RADAR: NO MISSILES', 'VISUAL CHANNEL']
    for i, s in enumerate(rows):
        y = -210 + i * 110; a = 255
        if i == 4:
            if u < 0: return
            a = 255 * _sm(u / .4)
        col = _RED if i == 4 else _W
        _txt(c, s, -560, y + 16, 46, col, a, center=False)
        q = _stroke(_RED, a, 7); c.drawLine(-640, y - 18, -600, y + 18, q); c.drawLine(-600, y - 18, -640, y + 18, q)


def ic_p83_channels(c, t, o):
    import math
    u = _u(o)
    for x, lab in ((-450, 'VISUAL'), (450, 'DATA')):
        c.drawRoundRect(skia.Rect(x - 390, -300, x + 390, 300), 14, 14, _pc((0x43, 0x53, 0x59)))
        c.drawRoundRect(skia.Rect(x - 360, -270, x + 360, 230), 18, 18, _pc((0x06, 0x14, 0x0c)))
        _txt(c, lab, x, 280, 36, _G, 230)
    pa = skia.Path(); pa.moveTo(-810, 200); pa.quadTo(-450, 20, -90, 200); c.drawPath(pa, _stroke(_G, 200, 4))
    pts = [(450 - 330 + i * 6.6, 120 - 230 * math.exp(-((i - 50) / 5) ** 2)) for i in range(101)]
    _poly(c, pts, _stroke(_G, 230, 4)); _txt(c, 'LAUNCH', 450, -170, 40, _RED, 255)
    if u < 0: return
    k = _sm(u / .4); q = _stroke(_RED, 255 * k, 12)
    c.drawLine(-50, -20, 50, -20, q); c.drawLine(-50, 20, 50, 20, q); c.drawLine(28, -60, -28, 60, q)


def ic_p83_noattack(c, t, o):
    u = _u(o); _boxes(c, 150); c.drawLine(-230, 0, 230, 0, _stroke(_W, 90, 4, [18, 14]))
    _txt(c, 'ATTACK', 0, -40, 54, _RED, 255)
    if u < 0: return
    k = _sm(u / .5); c.drawLine(-120, -58, -120 + 240 * k, -58, _stroke(_W, 255, 8))
    _txt(c, 'MALFUNCTION', 0, 110, 50, _W, 255 * _sm((u - .5) / .4))


if os.environ.get('RM_P83INSERTS_OLD') != '1' and os.environ.get('RM_P83ACT4_OLD') != '1':
    for _n, _f in (('p83_count23', _counter(2, 3, 3)), ('p83_count34', _counter(3, 4, 4)), ('p83_count45', _counter(4, 5, 5)),
                   ('p83_instr', ic_p83_instr), ('p83_readouts', ic_p83_readouts), ('p83_upline', ic_p83_upline), ('p83_five', ic_p83_five),
                   ('p83_levels', ic_p83_levels), ('p83_radar', ic_p83_radar), ('p83_checks', ic_p83_checks), ('p83_channels', ic_p83_channels),
                   ('p83_noattack', ic_p83_noattack)):
        _ICONS2[_n] = _f; _GROUND.add(_n); _INSET.add(_n)


# 18. 12. (petrov83 act 5, rows 66-76, his 23:32 "Super, pokračuj"): Podvig's reading, light key amber paper.
#   set paper83  a plain amber paper plate (warm paper, faint fibres), for ink diagrams
#   look83 press pages take source= (another paper's name over the headline; Astra's looks.py, one line)
#   p83_onecall  SERPUKHOV-15 -> MOSCOW by one phone line drawn on the word, a question mark 1.2 s later (paper83 960, 540)
#   p83_layers   SERPUKHOV-15 at the bottom, three boxes stack above it 0.5 s apart from the word (paper83 960, 540)
#   p83_layers3  the same stack, the names WARNING ARMY, AIR DEFENCE FORCES, GENERAL STAFF come in 0.9 s apart (fakta F19)
#   p83_nolow    WARNING -> LAUNCH: the arrow runs and stops short, a gap stays before LAUNCH (fakta F20, his reading)
#   p83_ready    WARNING -> READY -> FIRE: the arrow stops at READY, FIRE stays dashed (fakta F20)
#   p83_tree     a decision tree: SIGNAL splits to NOISE | LAUNCH, the path to LAUNCH lights on the word, a red cross on it 2 s later
#   p83_folder   a file folder opens on a blank page, a question mark on it (the record cannot show)
#   p83_underline  red ink drawn under a press headline, left to right 0.8 s (look83 press page: x 950, y 300, s 1)
#   p83_highlight  a yellow marker stroke over one line of a press page, 0.6 s (look83 ieee: x 690, y 560, s 1)
# All props.IN_SET. RM_P83ACT5_OLD=1 = none of these, no paper83, no source=.
_INK = (0x2e, 0x26, 0x1d); _RINK = (0xa8, 0x32, 0x2a)


def _paper83(c, o):
    """amber paper (act 5): warm paper over the whole frame, faint fibres, seeded."""
    import random
    rng = random.Random(o.get('seed', 15)); p = skia.Paint(AntiAlias=True)
    p.setColor(skia.Color(0xe9, 0xd3, 0xa4)); c.drawRect(skia.Rect(-200, -200, 2120, 1280), p)
    q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeRadial((960, 540), 1300, [skia.Color(0xf3, 0xe2, 0xbb, 255), skia.Color(0xc9, 0xa9, 0x72, 255)])); c.drawRect(skia.Rect(-200, -200, 2120, 1280), q)
    for _ in range(900):
        x, y = rng.uniform(-200, 2120), rng.uniform(-200, 1280); p.setColor(skia.Color(0x80, 0x66, 0x44, int(255 * rng.uniform(.05, .16)))); c.drawRect(skia.Rect(x, y, x + rng.uniform(3, 9), y + 1), p)
    return dict(floor=FLOOR, ambient=None, lights=[], bulbs=[], outdoor=False, windows=[], spots=[(960, FLOOR)], exit_x=-200)


def _ibox(c, x, y, w, h, lab, a=255, size=40, col=_INK):
    c.drawRoundRect(skia.Rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), 6, 6, _stroke(col, a, 4))
    if lab: _txt(c, lab, x, y + size * .36, size, col, a)


def _iarrow(c, x0, y0, x1, y1, a=255, col=_INK, w=7):
    import math
    c.drawLine(x0, y0, x1, y1, _stroke(col, a, w)); ang = math.atan2(y1 - y0, x1 - x0)
    h = skia.Path(); h.moveTo(x1 + 14 * math.cos(ang), y1 + 14 * math.sin(ang))
    for d in (2.6, -2.6): h.lineTo(x1 + 22 * math.cos(ang + d), y1 + 22 * math.sin(ang + d))
    h.close(); c.drawPath(h, _pc(col, a))


def ic_p83_onecall(c, t, o):
    u = _u(o); _ibox(c, -520, 0, 380, 110, 'SERPUKHOV-15'); _ibox(c, 520, 0, 300, 110, 'MOSCOW')
    c.drawLine(-330, 0, 370, 0, _stroke(_INK, 70, 3, [14, 12]))
    if u < 0: return
    k = _sm(u / 1.0); xe = -330 + 700 * k
    import math
    pts = [(-330 + i * 7, 10 * math.sin(i * .5)) for i in range(int(100 * k) + 1)]
    _poly(c, pts, _stroke(_INK, 255, 5))
    if u > 1.2: _txt(c, '?', 20, -60, 150, _RINK, 255 * _sm((u - 1.2) / .4))


def _stack(c, u, names):
    _ibox(c, 0, 330, 420, 100, 'SERPUKHOV-15', size=40)
    for i in range(3):
        y = 160 - i * 170; k = _sm((u - i * .5) / .4) if u >= 0 or names else 0.0
        if names: k = 1.0
        if k <= 0: continue
        c.drawLine(0, y + 120 - 40, 0, y + 50, _stroke(_INK, 160 * k, 4))
        lab = ''
        if names and u >= i * .9: lab = names[i]
        _ibox(c, 0, y - 10 * (1 - k), 520, 100, '', 255 * k)
        if lab: _txt(c, lab, 0, y + 15, 42, _INK, 255 * _sm((u - i * .9) / .3))


def ic_p83_layers(c, t, o): _stack(c, _u(o), None)
def ic_p83_layers3(c, t, o): _stack(c, _u(o), ('WARNING ARMY', 'AIR DEFENCE FORCES', 'GENERAL STAFF'))


def ic_p83_nolow(c, t, o):
    u = _u(o); _ibox(c, -560, 0, 320, 110, 'WARNING'); _ibox(c, 560, 0, 300, 110, 'LAUNCH', col=_RINK)
    c.drawLine(-400, 0, 410, 0, _stroke(_INK, 70, 3, [14, 12]))
    if u < 0: return
    k = _sm(u / 1.2); _iarrow(c, -400, 0, -400 + 560 * k, 0)
    if k >= 1:
        g = _sm((u - 1.2) / .3); c.drawLine(230, -50, 230, 50, _stroke(_RINK, 255 * g, 8)); _txt(c, 'NO LAUNCH ON WARNING', 0, 130, 40, _RINK, 255 * g)


def ic_p83_ready(c, t, o):
    u = _u(o)
    for x, lab, col in ((-620, 'WARNING', _INK), (0, 'READY', _INK), (620, 'FIRE', _RINK)):
        _ibox(c, x, 0, 300, 110, lab, 140 if lab == 'FIRE' else 255, col=col)
    c.drawLine(170, 0, 450, 0, _stroke(_RINK, 110, 4, [14, 12]))
    if u < 0: return
    k = _sm(u / 1.0); _iarrow(c, -470, 0, -470 + (-165 + 470) * k, 0)
    if k >= 1: c.drawRoundRect(skia.Rect(-150, -55, 150, 55), 6, 6, _pc(_INK, 50 * _sm((u - 1.0) / .3)))


def ic_p83_tree(c, t, o):
    u = _u(o)
    _ibox(c, 0, -300, 300, 100, 'SIGNAL'); _ibox(c, -420, 250, 320, 100, 'NOISE'); _ibox(c, 420, 250, 320, 100, 'LAUNCH', col=_RINK)
    c.drawLine(-60, -250, -380, 200, _stroke(_INK, 110, 4, [14, 12]))
    c.drawLine(60, -250, 380, 200, _stroke(_RINK, 70, 4, [14, 12]))
    if u < 0: return
    p_ = _sm(u / 1.2); c.drawLine(60, -250, 60 + 320 * p_, -250 + 450 * p_, _stroke(_RINK, 255, 8))
    if u < 2.0: return
    k = _sm((u - 2.0) / .5); q = _stroke(_RINK, 255 * k, 12); r = 90 * k
    c.drawLine(220 - r, -25 - r, 220 + r, -25 + r, q); c.drawLine(220 - r, -25 + r, 220 + r, -25 - r, q)


def ic_p83_folder(c, t, o):
    u = _u(o); k = _sm(u / 1.0) if u >= 0 else 0.0
    c.drawRoundRect(skia.Rect(-420, -280, 420, 300), 10, 10, _pc((0xc2, 0x8f, 0x4e)))
    c.drawRoundRect(skia.Rect(-420, -320, -160, -270), 8, 8, _pc((0xc2, 0x8f, 0x4e)))
    c.drawRect(skia.Rect(-360, -250, 360, 270), _pc((0xf6, 0xef, 0xdc)))
    c.save(); c.translate(-420, 300); c.scale(1, 1 - 1.9 * k); c.drawRoundRect(skia.Rect(0, -580, 840, 0), 10, 10, _pc((0xd0, 0x9c, 0x5a))); c.restore()
    if k >= 1: _txt(c, '?', 0, 60, 220, _RINK, 255 * _sm((u - 1.0) / .4))


def ic_p83_underline(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .8); c.drawLine(-530, 0, -530 + 1060 * k, 0, _stroke(_RINK, 230, 7))


def ic_p83_highlight(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .6); c.drawRect(skia.Rect(-250, -14, -250 + 500 * k, 14), _pc((0xff, 0xe0, 0x3a), 140))


if os.environ.get('RM_P83INSERTS_OLD') != '1' and os.environ.get('RM_P83ACT5_OLD') != '1':
    for _n, _f in (('p83_onecall', ic_p83_onecall), ('p83_layers', ic_p83_layers), ('p83_layers3', ic_p83_layers3), ('p83_nolow', ic_p83_nolow),
                   ('p83_ready', ic_p83_ready), ('p83_tree', ic_p83_tree), ('p83_folder', ic_p83_folder), ('p83_underline', ic_p83_underline),
                   ('p83_highlight', ic_p83_highlight)):
        _ICONS2[_n] = _f; _GROUND.add(_n); _INSET.add(_n)
    SETS['paper83'] = LK._with_extras('paper83', _paper83); LK.FLOORS['paper83'] = FLOOR


# 19. 12. (petrov83 act 6, rows 77-85, his "Jo" 01:07): the wait. Light key grey-green steady bulb, red gone (shotlist
# header): bunker_hall calm=1 (_calm above), desk83 calm=1, desk83 ceil=1 (the ceiling from below).
#   p83_sweep    a wall clock, time-lapse: the minute hand runs on from 00:17 (2 min per second), the second hand spins (desk83 960, 540)
#   p83_bynow    the clock near 00:30: a dashed red arc from 00:15 (the alarm, F10) ends at a mark BY NOW at 00:30 (his account; where the
#                mark sits is an estimate, not in fakta.md); the minute hand passes it on the word
#   p83_sweep23  the clock: a grey-green wedge opens from 00:15 to 00:38 on the word = 23 minutes (F10 + F17, his account)
#   p83_arcs     faint dotted arcs rise off the top edge of the US map from five northern bases, dashes marching (look83 map 0, 0)
#   p83_arcsfade the same arcs fade out on the word, the five marks last (mechanism 3 ends)
#   p83_bulb     the caged ceiling bulb, steady, dust drifting through its light (desk83 ceil=1, 960, 420)
#   p83_satcrack the Eye (Kosmos-1382, schematic) with a crack running across its body on the word (space83 960, 540)
# All props.IN_SET. RM_P83ACT6_OLD=1 = none of these, desk83 calm / ceil and bunker_hall calm ignored.
_CINK = (0x23, 0x27, 0x24); _CFACE = (0xda, 0xd8, 0xbb)


def _clockface(c, R=300):
    import math
    c.drawCircle(0, 0, R + 26, _pc((0x3a, 0x42, 0x3e))); c.drawCircle(0, 0, R, _pc(_CFACE))
    for j in range(60):
        a = j * math.pi / 30; r0 = R * (.82 if j % 5 == 0 else .9)
        c.drawLine(r0 * math.sin(a), -r0 * math.cos(a), R * .95 * math.sin(a), -R * .95 * math.cos(a), _stroke(_CINK, 255, 9 if j % 5 == 0 else 3))
    for j in range(1, 13):
        a = j * math.pi / 6; _txt(c, str(j), R * .68 * math.sin(a), -R * .68 * math.cos(a) + 22, 62, _CINK)


def _hands(c, minutes, sec=None, R=300):
    import math
    h = (minutes / 60.0) * math.pi / 6; m = minutes * math.pi / 30
    c.drawLine(0, 0, R * .5 * math.sin(h), -R * .5 * math.cos(h), _stroke(_CINK, 255, 22))
    c.drawLine(0, 0, R * .8 * math.sin(m), -R * .8 * math.cos(m), _stroke(_CINK, 255, 13))
    if sec is not None:
        s = sec * math.pi / 30; c.drawLine(-R * .15 * math.sin(s), R * .15 * math.cos(s), R * .86 * math.sin(s), -R * .86 * math.cos(s), _stroke((0x9a, 0x2c, 0x24), 255, 4))
    c.drawCircle(0, 0, 18, _pc(_CINK))


def _arc(c, a0, a1, r, paint):
    c.drawArc(skia.Rect(-r, -r, r, r), a0 * 6 - 90, (a1 - a0) * 6, False, paint)


def ic_p83_sweep(c, t, o):
    u = max(_u(o), -1.0); _clockface(c); _hands(c, 17 + 2.0 * (u + 1.0), ((u + 1.0) * 40) % 60)


def ic_p83_bynow(c, t, o):
    import math
    u = _u(o); _clockface(c)
    _arc(c, 15, 30, 340, _stroke(_RINK, 230, 10, [26, 18]))
    a = 30 * math.pi / 30; c.drawLine(372 * math.sin(a), -372 * math.cos(a), 300 * math.sin(a), -300 * math.cos(a), _stroke(_RINK, 255, 12))
    _txt(c, 'BY NOW', 0, 450, 64, _RINK)
    mn = 29.0 + min(.12 * float(t), .4) if u < 0 else 29.4 + 2.2 * _sm(u / 1.2)
    _hands(c, mn, (float(t) * 6) % 60)


def ic_p83_sweep23(c, t, o):
    u = _u(o); _clockface(c)
    k = _sm(u / 2.2) if u >= 0 else 0.0; mn = 15 + 23 * k
    if k > 0:
        p = _pc((0x6f, 0x93, 0x7c), 150); c.drawArc(skia.Rect(-290, -290, 290, 290), 15 * 6 - 90, 23 * 6 * k, True, p)
        _arc(c, 15, mn, 290, _stroke((0x3c, 0x5a, 0x48), 255, 6))
    _hands(c, mn, (float(t) * 6) % 60)


_ARC_BASES = [(24.8, 10.6), (41.1, 7.3), (47.7, 8.9), (38.2, 23.2), (35.3, 34.4)]  # Malmstrom, Minot, Grand Forks, Ellsworth, F. E. Warren (act 2 F7b)


def _arcs(c, t, a):
    if a <= 0: return
    for k, (i, j) in enumerate(_ARC_BASES):
        x, y = 261 + i * 13.98, 140 + j * 8.04
        pth = skia.Path(); pth.moveTo(x, y); pth.cubicTo(x - 20 + k * 12, y - 260, x + 140 + k * 30, -160, x + 260 + k * 40, -260)
        q = _stroke((0xf0, 0xf2, 0xe6), 255 * a, 7, None); q.setPathEffect(skia.DashPathEffect.Make([6, 18], -float(t) * 40)); c.drawPath(pth, q)
        _glow(c, x, y, 34, _RED, 140 * a); c.drawCircle(x, y, 8, _pc(_RED, 230 * a))


def ic_p83_arcs(c, t, o):
    u = _u(o); _arcs(c, t, .8 * _sm(u / 1.0) if u >= 0 else 0.0)


def ic_p83_arcsfade(c, t, o):
    u = _u(o); _arcs(c, t, .8 * (1 - _sm(u / 1.4)) if u >= 0 else .8)


def ic_p83_bulb(c, t, o):
    import random, math
    _glow(c, 0, 60, 760, (0xe9, 0xf0, 0xc8), 90); _bulb(c, 0, -120, 2.2)
    rng = random.Random(83); tt = float(t)
    for _ in range(46):
        x0, y0, sp = rng.uniform(-620, 620), rng.uniform(-400, 520), rng.uniform(6, 18)
        x = x0 + 30 * math.sin(tt * .4 + x0); y = y0 + sp * tt
        c.drawCircle(x, y, rng.uniform(1.5, 3.2), _pc((0xf4, 0xf4, 0xdc), 110))


def ic_p83_satcrack(c, t, o):
    u = _u(o)
    c.drawRect(skia.Rect(-520, -60, -170, 60), _pc((0x33, 0x4e, 0x70))); c.drawRect(skia.Rect(170, -60, 520, 60), _pc((0x33, 0x4e, 0x70)))
    g = _stroke((0x8a, 0xa6, 0xc4), 200, 3)
    for x in range(-500, -170, 50): c.drawLine(x, -60, x, 60, g)
    for x in range(190, 520, 50): c.drawLine(x, -60, x, 60, g)
    c.drawRect(skia.Rect(-170, -6, 170, 6), _pc((0x7a, 0x80, 0x7c)))
    c.drawRoundRect(skia.Rect(-110, -170, 110, 170), 40, 40, _pc((0xd8, 0xcc, 0xa8))); c.drawRoundRect(skia.Rect(-110, -170, 110, 170), 40, 40, _stroke(_W, 255, 4))
    c.drawCircle(0, 200, 40, _pc((0x2a, 0x30, 0x36))); c.drawCircle(0, 200, 40, _stroke(_W, 255, 4))
    _txt(c, 'THE EYE', 0, -220, 52, _W)
    if u < 0: return
    k = _sm(u / .5); pts = [(-110, -120), (-40, -60), (-70, -10), (20, 40), (-10, 90), (110, 150)]
    n = 1 + int(k * (len(pts) - 1)); _poly(c, pts[:n + 1] if n + 1 <= len(pts) else pts, _stroke((0x14, 0x16, 0x18), 255, 9))
    if u < .5: _glow(c, -40, -60, 140, (0xff, 0xf6, 0xdd), 220 * (1 - u / .5))


if os.environ.get('RM_P83INSERTS_OLD') != '1' and os.environ.get('RM_P83ACT6_OLD') != '1':
    for _n, _f in (('p83_sweep', ic_p83_sweep), ('p83_bynow', ic_p83_bynow), ('p83_sweep23', ic_p83_sweep23), ('p83_arcs', ic_p83_arcs),
                   ('p83_arcsfade', ic_p83_arcsfade), ('p83_bulb', ic_p83_bulb), ('p83_satcrack', ic_p83_satcrack)):
        _ICONS2[_n] = _f; _GROUND.add(_n); _INSET.add(_n)


# 19. 12. (petrov83 act 7, rows 86-93, his "Ok dál" 01:34): what the Eye saw (fakta F18 THEORY: the VO hedges every line).
# Light key low gold sun: set key gold=1 (_goldkey above) on orbit_limb, us_field, look83, space83.
#   p83_g_sight  orbit_limb view side (0, 0): a gold sight line runs from the Eye (463, 374) to the glint place on the limb, a "?" there
#   p83_g_names  look83 ieee (950, 360): the three authors FORDEN  PODVIG  POSTOL (S1) come in 0.4 s apart, a red line under them
#   p83_g_pin    look83 map (0, 0): a pin drops on Malmstrom (act 2 base position), MALMSTROM, a gold ring
#   p83_g_line   space83 (0, 0): the act 3 geometry in gold: SUN, MALMSTROM, KOSMOS-1382; the dashed line through all three lights (mechanism 1)
#   p83_g_ray    us_field (0, 0): a gold ray grazes in from the left to the cloud top at the glint place (1140, 214); use with p83_glint
#   p83_g_plume  orbit_limb pov (960, 705): a cloud flash on the limb stretches up into a plume shape, red launch brackets close on it
#   p83_g_split  space83 (960, 540): left SUN BLOCKED (the chosen angle, the Earth stops the ray), right SUN LET IN (the ray off a cloud into the Eye) on the word
#   p83_g_mirror space83 (960, 540): the Eye's sight line runs down to a cloud and turns back up to itself; a faint mirrored Eye in the glint
# All props.IN_SET. RM_P83ACT7_OLD=1 = none of these, gold= ignored.
_GOLD = (0xff, 0xc8, 0x6a); _GOLDW = (0xff, 0xe9, 0xb0)


def ic_p83_g_sight(c, t, o):
    u = _u(o)
    if u < 0: return
    x0, y0, x1, y1 = 463, 374, 1180, 741; k = _sm(u / 1.0)
    c.drawLine(x0, y0, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, _stroke(_GOLD, 240, 6, [18, 12]))
    if u > 1.0: g = _sm((u - 1.0) / .4); _glow(c, x1, y1, 120, _GOLD, 160 * g); _txt(c, '?', x1 + 10, y1 - 70, 130, _GOLDW, 255 * g)


def ic_p83_g_names(c, t, o):
    u = _u(o); c.drawRect(skia.Rect(-560, -62, 560, 52), _pc((0xf0, 0xee, 0xe3)))
    for i, n in enumerate(('FORDEN', 'PODVIG', 'POSTOL')):
        if u < i * .4: continue
        _txt(c, n, -360 + i * 360, 18, 52, (0x22, 0x1d, 0x17), 255 * _sm((u - i * .4) / .25))
    if u > 1.2: k = _sm((u - 1.2) / .6); c.drawLine(-520, 40, -520 + 1040 * k, 40, _stroke(_RINK, 230, 6))


def ic_p83_g_pin(c, t, o):
    u = _u(o); x, y = 261 + 24.8 * 13.98, 140 + 10.6 * 8.04
    if u < 0: return
    k = _sm(u / .45); py = y - 160 * (1 - k)
    if k >= 1: g = _sm((u - .45) / .5); _glow(c, x, y, 90, _GOLD, 200 * g); c.drawCircle(x, y, 40 + 30 * g, _stroke(_GOLD, 220 * (1 - .5 * g), 5))
    c.drawLine(x, py, x, py - 70, _stroke((0x30, 0x22, 0x18), 255, 6)); c.drawCircle(x, py - 78, 22, _pc(_RED)); c.drawCircle(x - 6, py - 84, 6, _pc((0xff, 0xd0, 0xc8)))
    if k >= 1: _txt(c, 'MALMSTROM', x + 30, y + 62, 44, _GOLDW, 255 * _sm((u - .45) / .4), center=False)


def ic_p83_g_line(c, t, o):
    u = _u(o); E, R, S, T, d, _, Sun1 = _geo()
    c.drawCircle(E[0], E[1], R, _pc((0x1a, 0x24, 0x2a))); c.drawCircle(E[0], E[1], R, _stroke(_GOLD, 255, 4))
    _sun(c, *Sun1, k=1.3); _sat(c, S[0], S[1], 2.6); c.drawCircle(T[0], T[1], 10, _pc(_GOLDW))
    _txt(c, 'SUN', Sun1[0], Sun1[1] - 80, 56, _GOLDW); _txt(c, 'MALMSTROM', T[0] + 60, T[1] + 80, 52, _GOLDW); _txt(c, 'KOSMOS-1382', S[0] - 120, S[1] + 100, 52, _GOLDW)
    q0 = _stroke(_GOLD, 110, 3); q0.setPathEffect(skia.DashPathEffect.Make([16, 12], -float(t) * 40)); c.drawLine(Sun1[0], Sun1[1], S[0], S[1], q0)  # marching from the cut
    if u < 0: return
    k = _sm(u / 1.4); c.drawLine(Sun1[0], Sun1[1], Sun1[0] + (S[0] - Sun1[0]) * k, Sun1[1] + (S[1] - Sun1[1]) * k, _stroke(_GOLDW, 255, 6, [22, 12]))
    if k >= 1: g = _sm((u - 1.4) / .4); _glow(c, T[0], T[1], 90, _GOLD, 200 * g); _glow(c, S[0], S[1], 90, _GOLD, 200 * g)


def ic_p83_g_ray(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .8); x0, y0, x1, y1 = -700, 330, 1140, 214
    q = skia.Paint(AntiAlias=True); q.setBlendMode(skia.BlendMode.kScreen)
    for w, a in ((60, 50), (22, 120), (7, 255)): c.drawLine(x0, y0, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, _stroke(_GOLDW if w == 7 else _GOLD, a, w))


def ic_p83_g_plume(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .5); _glow(c, 0, 0, 170 * k, _GOLD, 230); c.drawOval(skia.Rect(-80 * k, -12, 80 * k, 12), _pc(_GOLDW))
    if u > .5:
        import math
        g = _sm((u - .5) / .9); h = 260 * g * (1 + .08 * math.sin(float(t) * 9))  # the plume flickers
        q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeLinear([(0, 0), (0, -h - 1)], [skia.Color(0xff, 0xf6, 0xdd, 240), skia.Color(0xff, 0x91, 0x47, 0)])); c.drawOval(skia.Rect(-26, -h, 26, 10), q)
    if u > 1.4:
        b = _sm((u - 1.4) / .4); s = _stroke(_RED, 255 * b, 6); r = 150 + 60 * (1 - b); cy = -110
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            c.drawLine(sx * r, cy + sy * r, sx * (r - 40), cy + sy * r, s); c.drawLine(sx * r, cy + sy * r, sx * r, cy + sy * (r - 40), s)


def _mini(c, ox, lit, u):
    """one half of the angle split (panel ox +-450, y -420..420): the Earth's limb, the Eye on the tangent line through the
    grazing point T; the Sun behind the Earth (blocked: its ray toward the Eye stops on the Earth, a red cross) or on the
    tangent line beyond T (let in: its ray hits a cloud at T and runs on up to the Eye)."""
    import math
    ex, ey, R = ox, 520, 360; nx, ny = -.55, -.835; tx, ty = ex + R * nx, ey + R * ny; px, py = -ny, nx  # (.835, -.55) along the tangent
    sx, sy = tx + 700 * px, ty + 700 * py
    c.save(); c.clipRect(skia.Rect(ox - 450, -420, ox + 450, 420))
    c.drawCircle(ex, ey, R, _pc((0x1a, 0x24, 0x2a))); c.drawCircle(ex, ey, R, _stroke(_GOLD, 255, 4)); c.restore()
    q0 = _stroke(_W, 230, 4); q0.setPathEffect(skia.DashPathEffect.Make([18, 10], -float(_T[0]) * 40)); _sat(c, sx, sy, 1.8); c.drawLine(sx, sy, tx, ty, q0)  # the sight line marches from the cut
    if not lit:
        sunx, suny = ox - 400, 380; _sun(c, sunx, suny, .8)  # behind the Earth as the Eye sees it
        vx, vy = sx - sunx, sy - suny; nv = math.hypot(vx, vy); vx, vy = vx / nv, vy / nv
        fx, fy = sunx - ex, suny - ey; bq = fx * vx + fy * vy; cq = fx * fx + fy * fy - R * R; hit = -bq - math.sqrt(max(0.0, bq * bq - cq))
        hx, hy = sunx + vx * hit, suny + vy * hit
        c.drawLine(sunx, suny, hx, hy, _stroke(_GOLD, 240, 5)); c.drawLine(hx, hy, sx, sy, _stroke(_GOLD, 60, 3, [10, 12]))
        x_ = _stroke(_RED, 255, 7); c.drawLine(hx - 20, hy - 20, hx + 20, hy + 20, x_); c.drawLine(hx - 20, hy + 20, hx + 20, hy - 20, x_)
        _txt(c, 'SUN BLOCKED', ox, -340, 52, _GOLDW)
    else:
        sunx, suny = tx - 230 * px, ty - 230 * py; _sun(c, sunx, suny, .8)
        c.drawOval(skia.Rect(tx - 50, ty - 24, tx + 40, ty - 4), _pc((0xe9, 0xee, 0xe5), 230))
        if u >= 0:
            k1 = _sm(u / .6); c.drawLine(sunx, suny, sunx + (tx - sunx) * k1, suny + (ty - 12 - suny) * k1, _stroke(_GOLD, 255, 6))
            if u > .6:
                k2 = _sm((u - .6) / .8); c.drawLine(tx, ty - 12, tx + (sx - tx) * k2, ty - 12 + (sy - ty + 12) * k2, _stroke(_GOLDW, 255, 6)); _glow(c, tx, ty - 12, 80, _GOLD, 220)
                if k2 >= 1: _glow(c, sx, sy, 100, _GOLD, 230)
            _txt(c, 'SUN LET IN', ox, -340, 52, _GOLDW, 255 * _sm(u / .4))


_T = [0.0]


def ic_p83_g_split(c, t, o):
    _T[0] = float(t); u = _u(o); _mini(c, -480, False, -1.0); _mini(c, 480, True, u)
    c.drawLine(0, -420, 0, 420, _stroke(_GOLD, 140, 3))


def ic_p83_g_mirror(c, t, o):
    u = _u(o); sx, sy, cy = 0, -220, 260
    for i in range(-7, 8): c.drawOval(skia.Rect(i * 95 - 70, cy - 22 + 6 * abs(i % 3), i * 95 + 70, cy + 26), _pc((0xe3, 0xe8, 0xdf), 210))
    _sat(c, sx, sy, 2.4); _txt(c, 'THE EYE', sx - 190, sy + 16, 48, _W)
    c.drawLine(sx, sy + 20, sx, cy - 30, _stroke(_W, 220, 4, [16, 10]))
    if u < 0: return
    k = _sm(u / .6); _glow(c, 0, cy - 10, 160 * k, _GOLD, 230)
    c.save(); c.translate(0, cy - 70); c.scale(1, -1); _sat(c, 0, 0, 2.4, lit=.9 * k); c.restore()  # its own image in the glint
    if u > .6:
        g = _sm((u - .6) / .9); pth = skia.Path(); pth.moveTo(30, cy - 40); pth.cubicTo(260, cy - 160, 260, sy + 120, 60, sy + 20)
        q = _stroke(_GOLDW, 255 * g, 6); c.drawPath(pth, q)
        if g >= 1:
            h = skia.Path(); h.moveTo(52, sy + 14); h.lineTo(88, sy + 22); h.lineTo(70, sy + 52); h.close(); c.drawPath(h, _pc(_GOLDW))


if os.environ.get('RM_P83INSERTS_OLD') != '1' and os.environ.get('RM_P83ACT7_OLD') != '1':
    for _n, _f in (('p83_g_sight', ic_p83_g_sight), ('p83_g_names', ic_p83_g_names), ('p83_g_pin', ic_p83_g_pin), ('p83_g_line', ic_p83_g_line),
                   ('p83_g_ray', ic_p83_g_ray), ('p83_g_plume', ic_p83_g_plume), ('p83_g_split', ic_p83_g_split), ('p83_g_mirror', ic_p83_g_mirror)):
        _ICONS2[_n] = _f; _GROUND.add(_n); _INSET.add(_n)
    from .props import MOVING as _MV  # these move from the cut (marching dashes, a flickering plume): gcheck B6 counts them
    for _n in ('p83_g_line', 'p83_g_plume', 'p83_g_split'): _MV.add(_n)


# 19. 12. (petrov83 act 8, rows 94-111, his "Jj" 02:05 to act 8): the aftermath. Light key flat grey office daylight: set key
# grey=1 (_greykey) = a cool grey ambient on the interiors and a partial desaturation + flat grey lift as a set layer, on
# bunker_hall, moscow_office, fryazino_flat, look83, desk83, paper83, space83. Props (all props.IN_SET, each on its cue word):
#   p83_o_order    look83 order (950, 520): ON AN INTERNAL COMMISSION types in, then the minister's signature scrawl (F21)
#   p83_o_find1/2  look83 findings (950, 470 / 600): SATELLITES - UNRELIABLE, GROUND EQUIPMENT - FLAWED type in, red underline (F22)
#   p83_o_repr     bunker_hall reverse, on the duty desk (800, 714): a sheet with ВЫГОВОР and a violet stamp slides onto the desk (F23)
#   p83_o_log      desk83 (960, 540): the open duty log, pencil entries; red circles and crosses come on three of them (F23)
#   p83_o_nolist   paper83 (960, 540): PUNISHED FOR THE MACHINE, three empty numbered lines, NO ONE stamps across (F24)
#   p83_o_noaward  bunker_hall wide: a dashed medal outline over each seat of the shift and the duty desk fades out (F24)
#   p83_o_file     moscow_office commission, on the table (480, 780): the system file OKO slides in
#   p83_o_accept   the same place: ACCEPTED 1985 stamps on the file (F24)
#   p83_o_medals   moscow_office (960, 700): three plain tunic chests, a medal is pinned on each 0.45 s apart (the medal_pin x3 burst) (F24; no insignia)
#   p83_o_geo      space83 (960, 540): the Earth, faint Oko orbits, a dashed ring marching from the cut; a new dot slides onto it and stops (F25, THEORY)
#   p83_o_atlantic space83 (960, 600): the Earth turns under a fixed dot over EASTERN ATLANTIC, a tether line holds (F25)
#   p83_o_two      space83 (960, 540): the fields on the limb; the old grazing line, then a second line from above (F25)
# RM_P83ACT8_OLD=1 = none of these, grey= ignored.
_GREY = (0xb8, 0xbe, 0xc2); _VIO = (0x73, 0x54, 0x83)
GREY_AMB = '#DCDFE0'


def _greykey(f):
    """19. 12. (act 8): set key grey=1 = flat grey office daylight: interiors get the grey ambient GREY_AMB, and a set layer
    takes out part of the colour (saturation blend) and lifts the shadows flat grey. RM_P83ACT8_OLD=1 = key ignored."""
    def g(c, o):
        info = f(c, o)
        if info is None or not o.get('grey') or os.environ.get('RM_P83ACT8_OLD') == '1': return info
        if info.get('ambient'): info['ambient'] = GREY_AMB
        def wash(c_, t_):
            q = skia.Paint(AntiAlias=True); q.setBlendMode(skia.BlendMode.kSaturation); q.setColor(skia.Color(128, 128, 128, 120))
            c_.drawRect(skia.Rect(-900, -300, 2820, 1300), q)
            q2 = skia.Paint(AntiAlias=True); q2.setBlendMode(skia.BlendMode.kScreen); q2.setColor(skia.Color(0x4a, 0x50, 0x56, 60))
            c_.drawRect(skia.Rect(-900, -300, 2820, 1300), q2)
        info['layers'] = list(info.get('layers') or []) + [(0, wash)]
        return info
    g.__name__ = getattr(f, '__name__', 'grey'); return g


def _typed(c, s, x, y, size, rgb, u, cps=28):
    """types s in from the cue (cps letters a second), centred on x; True once the whole line is there."""
    n = max(0, min(len(s), int(u * cps)))
    if n:
        from . import ontext as _OT
        f = _OT._font('big', size); c.drawString(s[:n], x - f.measureText(s) / 2, y, f, _pc(rgb))
    return n >= len(s)


def ic_p83_o_order(c, t, o):
    u = _u(o)
    if u < 0: return
    done = _typed(c, 'ON AN INTERNAL COMMISSION', 0, 0, 58, _INK, u)
    if done:
        import math
        k = _sm((u - 25 / 28) / .9); pth = skia.Path(); pth.moveTo(-180, 150)
        for i in range(1, 41):
            v = i / 40
            if v > k: break
            pth.lineTo(-180 + 360 * v, 150 - 26 * math.sin(v * 19) - 10 * v)
        c.drawPath(pth, _stroke((0x1d, 0x2a, 0x55), 240, 5))
        c.drawLine(-220, 175, 220, 175, _stroke(_INK, 160, 2))


def _find(text):
    def f(c, t, o):
        u = _u(o)
        if u < 0: return
        if _typed(c, text, 0, 0, 50, _INK, u):
            from . import ontext as _OT
            w = _OT._font('big', 50).measureText(text); k = _sm((u - len(text) / 28) / .5)
            c.drawLine(-w / 2, 18, -w / 2 + w * k, 18, _stroke(_RINK, 230, 6))
    return f


def _sheet(c, w, h, rgb=(0xe9, 0xe4, 0xd2)):
    c.drawRect(skia.Rect(-w / 2 + 6, -h / 2 + 6, w / 2 + 6, h / 2 + 6), _pc((0x20, 0x1a, 0x14), 120))
    c.drawRect(skia.Rect(-w / 2, -h / 2, w / 2, h / 2), _pc(rgb))


def ic_p83_o_repr(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .5); c.save(); c.translate(-240 * (1 - k), -30)
    c.rotate(-4 + 4 * k); _sheet(c, 230, 60)
    _txt(c, 'ВЫГОВОР', 0, -6, 26, _INK)
    for i in range(3): c.drawLine(-90, 8 + i * 7, 60 - i * 20, 8 + i * 7, _stroke((0x77, 0x75, 0x6b), 255, 2))
    if u > .7: g = _sm((u - .7) / .2); c.drawCircle(78, 12, 16 + 6 * (1 - g), _stroke(_VIO, 230 * g, 3))
    c.restore()


def ic_p83_o_log(c, t, o):
    import random
    u = _u(o); rng = random.Random(83)
    c.drawRect(skia.Rect(-640, -380, 640, 380), _pc((0x1d, 0x2b, 0x24)))
    for sx in (-1, 1): c.drawRect(skia.Rect(-620 if sx < 0 else 8, -360, -8 if sx < 0 else 620, 360), _pc((0xee, 0xe8, 0xd4)))
    c.drawLine(0, -360, 0, 360, _stroke((0x9a, 0x8f, 0x76), 255, 3))
    marks = (2, 6, 9)
    for i in range(12):
        y = -300 + i * 52; c.drawLine(-600, y + 14, 600, y + 14, _stroke((0x9c, 0xb4, 0xc2), 140, 2))
        _txt(c, '00:%02d' % (15 + i * 2), -560, y + 6, 24, (0x4a, 0x47, 0x40), 255, center=False)
        x = -440
        while x < 560:
            if -30 < x < 30: x += 60; continue
            w = rng.uniform(30, 90); c.drawLine(x, y + 4 + rng.uniform(-3, 3), x + w, y + 2 + rng.uniform(-3, 3), _stroke((0x45, 0x48, 0x50), 230, 3)); x += w + rng.uniform(12, 26)
        if i in marks and u >= 0:
            j = marks.index(i); g = _sm((u - j * .5) / .35)
            if g > 0:
                cx = 120 if i % 2 else -260; pth = skia.Path(); pth.addOval(skia.Rect(cx - 150, y - 26, cx + 150, y + 30))
                q = _stroke(_RINK, 240 * g, 5); c.drawPath(pth, q)
                c.drawLine(cx + 170, y - 18, cx + 200, y + 22, _stroke(_RINK, 240 * g, 5)); c.drawLine(cx + 200, y - 18, cx + 170, y + 22, _stroke(_RINK, 240 * g, 5))


def ic_p83_o_nolist(c, t, o):
    u = _u(o)
    _txt(c, 'PUNISHED FOR THE MACHINE', 0, -230, 64, _INK); c.drawLine(-420, -200, 420, -200, _stroke(_INK, 230, 4))
    for i in range(3):
        y = -110 + i * 110; _txt(c, '%d.' % (i + 1), -380, y, 52, _INK, 230, center=False); c.drawLine(-320, y + 6, 380, y + 6, _stroke(_INK, 140, 3, [14, 10]))
    if u < 0: return
    k = _sm(u / .25); c.save(); c.translate(0, -10); c.rotate(-8); s = 1 + .4 * (1 - k); c.scale(s, s)
    c.drawRoundRect(skia.Rect(-250, -70, 250, 70), 10, 10, _stroke(_RINK, 240 * k, 9)); _txt(c, 'NO ONE', 0, 30, 92, _RINK, 240 * k); c.restore()


def _medal(c, x, y, k=1.0, a=255, dashed=False):
    if dashed:
        c.drawCircle(x, y + 34 * k, 26 * k, _stroke(_W, a, 4, [8, 7])); c.drawLine(x - 16 * k, y - 20 * k, x + 16 * k, y - 20 * k, _stroke(_W, a, 4, [8, 7]))
        c.drawLine(x - 16 * k, y - 20 * k, x - 10 * k, y + 8 * k, _stroke(_W, a, 4, [8, 7])); c.drawLine(x + 16 * k, y - 20 * k, x + 10 * k, y + 8 * k, _stroke(_W, a, 4, [8, 7]))
        return
    rb = skia.Path(); rb.moveTo(x - 18 * k, y - 22 * k); rb.lineTo(x + 18 * k, y - 22 * k); rb.lineTo(x + 12 * k, y + 10 * k); rb.lineTo(x - 12 * k, y + 10 * k); rb.close()
    c.drawPath(rb, _pc((0x9b, 0x2b, 0x2a), a)); c.drawLine(x, y - 22 * k, x, y + 10 * k, _stroke((0xd9, 0xc8, 0x8a), a, 3 * k))
    c.drawCircle(x, y + 34 * k, 26 * k, _pc((0xc9, 0xa2, 0x4a), a)); c.drawCircle(x, y + 34 * k, 26 * k, _stroke((0x5e, 0x48, 0x1f), a, 3)); c.drawCircle(x, y + 34 * k, 13 * k, _stroke((0xf2, 0xdc, 0x95), a, 3))


def ic_p83_o_noaward(c, t, o):
    u = _u(o); a = 230 * (1 - _sm(u / 1.2)) if u >= 0 else 230
    for x, y in ((367, 400), (937, 300), (1489, 400)): _medal(c, x, y, 1.6, a, dashed=True)  # over console2, Petrov, console1 (crew=console1,console2)


def _sysfile(c):
    c.save(); c.rotate(-3); _sheet(c, 300, 80, (0xc9, 0xb2, 0x7c)); _txt(c, 'OKO', -112, -14, 24, _INK); c.restore()


def ic_p83_o_file(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .6); c.save(); c.translate(-420 * (1 - k), 0); _sysfile(c); c.restore()


def ic_p83_o_accept(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .22); c.save(); c.translate(25, -2); c.rotate(-10); s = 1 + .5 * (1 - k); c.scale(s, s)
    c.drawRoundRect(skia.Rect(-118, -30, 118, 30), 6, 6, _stroke(_RINK, 245 * k, 5)); _txt(c, 'ACCEPTED 1985', 0, 11, 30, _RINK, 245 * k); c.restore()


def ic_p83_o_medals(c, t, o):
    u = _u(o)
    for i, x in enumerate((-460, 0, 460)):
        p = skia.Path(); p.moveTo(x - 185, 250); p.lineTo(x - 190, -150); p.quadTo(x - 185, -200, x - 120, -210); p.lineTo(x - 55, -225); p.lineTo(x, -150)
        p.lineTo(x + 55, -225); p.lineTo(x + 120, -210); p.quadTo(x + 185, -200, x + 190, -150); p.lineTo(x + 185, 250); p.close(); c.drawPath(p, _pc((0x6b, 0x6c, 0x4e))); c.drawPath(p, _stroke((0x2a, 0x2a, 0x1e), 255, 5))  # square shoulders, open collar
        c.drawLine(x, -150, x, 250, _stroke((0x3c, 0x3d, 0x2b), 255, 4))
        for j in range(3): c.drawCircle(x + 2, -90 + j * 120, 9, _pc((0xb7, 0xa3, 0x6a)))
        if u >= i * .45:
            k = _sm((u - i * .45) / .3); _medal(c, x - 95, -120 - 60 * (1 - k), 1.2, 255 * k)


def _ring_earth(c, R=230):
    _earth(c, 0, 0, R)


def ic_p83_o_geo(c, t, o):
    u = _u(o); _ring_earth(c)
    for i in range(9):
        pts = _ellipse_pts(0, -200, 260, 520, i * 40)
        _poly(c, pts, _stroke((0x87, 0xd5, 0xfc), 70, 2))
    q0 = _stroke(_W, 120, 3); q0.setPathEffect(skia.DashPathEffect.Make([14, 10], -float(t) * 30)); c.drawCircle(0, 0, 420, q0)  # the ring marches from the cut
    if u < 0: return
    import math
    k = _sm(u / 1.4); ang = math.radians(-160 + 100 * k); x, y = 420 * math.cos(ang), 420 * math.sin(ang)
    _sat(c, x, y, 2.4); _glow(c, x, y, 70, _GOLDW, 140 * k)
    if k >= 1: _txt(c, 'A NEW EYE', x, y - 60, 46, _W, 255 * _sm((u - 1.4) / .4))


def ic_p83_o_atlantic(c, t, o):
    import math
    u = _u(o); R = 300; c.drawCircle(0, 0, R, _pc((0x15, 0x43, 0x63)))
    rot = float(t) * 18  # the Earth turns under the fixed dot
    c.save(); c.clipPath(skia.Path().addCircle(0, 0, R))
    for i in range(-6, 7):
        lon = (i * 30 + rot) % 360 - 180; x = R * math.sin(math.radians(lon))
        if abs(lon) < 90: c.drawOval(skia.Rect(-abs(x), -R, abs(x), R), _stroke((0x87, 0xd5, 0xfc), 60, 2))
    for lat in (-60, -30, 0, 30, 60): y = R * math.sin(math.radians(lat)); c.drawLine(-R, y, R, y, _stroke((0x87, 0xd5, 0xfc), 50, 2))
    c.drawRect(skia.Rect(-70, -R, 70, R), _pc((0x2f, 0x7b, 0xa8), 140)); c.restore()
    c.drawCircle(0, 0, R, _stroke((0x87, 0xd5, 0xfc), 255, 4))
    _txt(c, 'EASTERN ATLANTIC', 0, 30, 40, _W)
    c.drawCircle(0, 0, 520, _stroke(_W, 90, 3, [14, 10]))
    sy = -520; _sat(c, 0, sy, 2.4)
    if u >= 0:
        k = _sm(u / .8); c.drawLine(0, sy + 20, 0, sy + 20 + (-R - sy - 20) * k, _stroke(_GOLDW, 230, 4, [12, 8]))
        if k >= 1: _txt(c, 'FIXED ORBIT', 170, sy + 16, 42, _GOLDW, 255 * _sm((u - .8) / .4), center=False)


def ic_p83_o_two(c, t, o):
    u = _u(o); ex, ey, R = 0, 700, 600
    c.drawCircle(ex, ey, R, _pc((0x15, 0x43, 0x63))); c.drawCircle(ex, ey, R, _stroke((0x87, 0xd5, 0xfc), 255, 4))
    fx, fy = -330, ey - (R * R - 330 * 330) ** .5; c.drawCircle(fx, fy, 12, _pc(_RED)); _txt(c, 'MISSILE FIELDS', fx - 40, fy + 70, 38, _W)
    q0 = _stroke(_W, 200, 4); q0.setPathEffect(skia.DashPathEffect.Make([18, 10], -float(t) * 40))
    gx, gy = 780, -360; _sat(c, gx, gy, 2.2); c.drawLine(gx, gy, fx, fy, q0); _txt(c, 'FROM THE SIDE', gx - 40, gy - 50, 38, _W)
    if u < 0: return
    k = _sm(u / .9); tx, ty = fx + 60, -470; _sat(c, tx, ty, 2.2)
    c.drawLine(tx, ty + 20, tx + (fx - tx) * k, ty + 20 + (fy - ty - 20) * k, _stroke(_GOLDW, 255, 6, [22, 12]))
    if k >= 1: _txt(c, 'FROM ABOVE', tx + 60, ty + 10, 38, _GOLDW, 255 * _sm((u - .9) / .4), center=False)


if os.environ.get('RM_P83ACT8_OLD') != '1':
    for _k in ('bunker_hall', 'moscow_office', 'fryazino_flat', 'look83', 'desk83', 'paper83', 'space83'):
        if _k in SETS: SETS[_k] = _greykey(SETS[_k])
    if os.environ.get('RM_P83INSERTS_OLD') != '1':
        for _n, _f in (('p83_o_order', ic_p83_o_order), ('p83_o_find1', _find('SATELLITES - UNRELIABLE')), ('p83_o_find2', _find('GROUND EQUIPMENT - FLAWED')),
                       ('p83_o_repr', ic_p83_o_repr), ('p83_o_log', ic_p83_o_log), ('p83_o_nolist', ic_p83_o_nolist), ('p83_o_noaward', ic_p83_o_noaward),
                       ('p83_o_file', ic_p83_o_file), ('p83_o_accept', ic_p83_o_accept), ('p83_o_medals', ic_p83_o_medals), ('p83_o_geo', ic_p83_o_geo),
                       ('p83_o_atlantic', ic_p83_o_atlantic), ('p83_o_two', ic_p83_o_two)):
            _ICONS2[_n] = _f; _GROUND.add(_n); _INSET.add(_n)
        from .props import MOVING as _MV8  # the Earth turns / the old line marches from the cut (gcheck B6)
        for _n in ('p83_o_atlantic', 'p83_o_two', 'p83_o_geo'): _MV8.add(_n)


# 19. 12. (petrov83 act 9, rows 112-121, his "Jo" 02:39 to act 9): after the army. Light key warm tungsten flat: set key warm=1
# (_warmkey) = a warm tungsten ambient on the interiors (WARM_AMB) and an even warm wash as a set layer, on fryazino_flat,
# paper83, desk83, look83. Props (all props.IN_SET, each on its cue word):
#   p83_w_tunic    fryazino_flat door (x on the wall, y 520): a coat hook; the uniform tunic on a hanger and the cap drop onto it (F26)
#   p83_w_calendar fryazino_flat room (wall): a tear-off wall calendar, its year runs 1984 -> 1998 over 4 s and greys, pages flying off (F26, F27)
#   p83_w_secret   below the calendar's year (x, y + 120, s .8): a grey tape SECRET across the sheet (F27: kept silent)
#   p83_w_life     paper83 (960, 540): a timeline 1983 - 1998 - 2013 - 2017 in ink, the line runs to its end mark, 19 MAY 2017 (F29); the end mark breathes slowly
#   p83_w_kom      fryazino_flat room, on the table (569, 780): a folded newspaper KOMMERSANT 1998 drops onto the table (F27)
#   p83_w_paper    the same: a folded newspaper dated SEPTEMBER 2017 (F29)
# RM_P83ACT9_OLD=1 = none of these, warm= ignored.
WARM_AMB = '#F2DEC0'


def _warmkey(f):
    """19. 12. (act 9): set key warm=1 = warm tungsten flat: interiors get WARM_AMB, an even warm wash (screen, low alpha)
    as a set layer. RM_P83ACT9_OLD=1 = key ignored."""
    def g(c, o):
        info = f(c, o)
        if info is None or not o.get('warm') or os.environ.get('RM_P83ACT9_OLD') == '1': return info
        if info.get('ambient'): info['ambient'] = WARM_AMB
        def wash(c_, t_):
            q = skia.Paint(AntiAlias=True); q.setBlendMode(skia.BlendMode.kScreen); q.setColor(skia.Color(0xff, 0xa8, 0x55, 42))
            c_.drawRect(skia.Rect(-900, -300, 2820, 1300), q)
        info['layers'] = list(info.get('layers') or []) + [(0, wash)]
        return info
    g.__name__ = getattr(f, '__name__', 'warm'); return g


_OLIVE = (0x6b, 0x6c, 0x4e)


def ic_p83_w_tunic(c, t, o):
    u = _u(o)
    c.drawRect(skia.Rect(-60, -14, 60, 14), _pc((0x5a, 0x3e, 0x2c))); c.drawCircle(0, 0, 9, _pc((0xb9, 0x9a, 0x5c)))
    if u < 0: return
    k = _sm(u / .45); dy = -120 * (1 - k); c.save(); c.translate(0, dy)
    c.drawLine(0, 0, 0, 30, _stroke((0x40, 0x30, 0x24), 255, 5)); c.drawLine(-120, 60, 0, 30, _stroke((0x40, 0x30, 0x24), 255, 6)); c.drawLine(120, 60, 0, 30, _stroke((0x40, 0x30, 0x24), 255, 6))
    p = skia.Path(); p.moveTo(-125, 60); p.lineTo(-40, 48); p.lineTo(0, 110); p.lineTo(40, 48); p.lineTo(125, 60); p.lineTo(120, 420); p.lineTo(-120, 420); p.close()
    c.drawPath(p, _pc(_OLIVE)); c.drawPath(p, _stroke((0x2a, 0x2a, 0x1e), 255, 5)); c.drawLine(0, 110, 0, 420, _stroke((0x3c, 0x3d, 0x2b), 255, 4))
    for j in range(4): c.drawCircle(4, 150 + j * 70, 8, _pc((0xb7, 0xa3, 0x6a)))
    c.restore()
    if u > .3:
        g = _sm((u - .3) / .45); cy = -40 - 140 * (1 - g); c.drawOval(skia.Rect(-80, cy - 30, 80, cy + 4), _pc(_OLIVE)); c.drawRect(skia.Rect(-62, cy - 2, 62, cy + 16), _pc((0x2a, 0x2a, 0x1e)))


def ic_p83_w_calendar(c, t, o):
    u = _u(o); k = 0.0 if u < 0 else _sm(u / 4.0); yr = int(round(1984 + 14 * k))
    c.drawRect(skia.Rect(-110, -150, 110, 150), _pc((0xf1, 0xeb, 0xda))); c.drawRect(skia.Rect(-110, -150, 110, -95), _pc((0xa8, 0x32, 0x2a)))
    g = int(0x2e + (0x8a - 0x2e) * k)
    _txt(c, str(yr), 0, 30, 92, (g, g, g)); c.drawLine(-80, 80, 80, 80, _stroke((0x9a, 0x8f, 0x76), 255, 3)); c.drawLine(-80, 110, 50, 110, _stroke((0x9a, 0x8f, 0x76), 255, 3))
    if 0 < k < 1:  # a page flying off
        a = 255 * (1 - (u * 3.5) % 1); c.drawRect(skia.Rect(-110 + 60 * ((u * 3.5) % 1), -95, 110, 140), _pc((0xf6, 0xf1, 0xe4), a))


def ic_p83_w_secret(c, t, o):
    u = _u(o)
    if u < 0: return
    k = _sm(u / .3); c.save(); c.rotate(-12); c.drawRect(skia.Rect(-150, -26, 150, 26), _pc((0x3a, 0x3a, 0x3a), 220 * k)); _txt(c, 'SECRET', 0, 14, 38, (0xe8, 0xe3, 0xd3), 255 * k); c.restore()


def ic_p83_w_life(c, t, o):
    u = _u(o); x0, x1 = -700, 700; yrs = ((1983, -700), (1998, 100), (2013, 520), (2017, 700))
    c.drawLine(x0, 0, x1, 0, _stroke(_INK, 90, 4, [14, 10]))
    for y, x in yrs[:3]: c.drawLine(x, -24, x, 24, _stroke(_INK, 230, 5)); _txt(c, str(y), x, 80, 46, _INK)
    if u < 0: k = 0.0
    else: k = _sm(u / 1.2)
    c.drawLine(x0, 0, x0 + (x1 - x0) * k, 0, _stroke(_INK, 255, 7))
    if k >= 1:
        import math
        g = _sm((u - 1.2) / .5); _glow(c, x1, 0, 70 + 10 * math.sin(float(t) * 2.2), _RINK, 90 * g)  # breathes: gcheck B6 sees motion
        c.drawLine(x1, -50, x1, 50, _stroke(_RINK, 255 * g, 8))
        _txt(c, '19 MAY 2017', x1, -90, 54, _RINK, 255 * g); _txt(c, 'FRYAZINO', x1, 130, 42, _INK, 255 * g)


def _newspaper(label):
    def f(c, t, o):
        u = _u(o)
        if u < 0: return
        k = _sm(u / .5); c.save(); c.translate(0, -90 * (1 - k)); c.rotate(-6 + 4 * k)
        _sheet(c, 300, 170, (0xe8, 0xe3, 0xd3)); c.drawLine(-140, -48, 140, -48, _stroke(_INK, 230, 3))
        _txt(c, label, 0, -58, 30, _INK)
        for i in range(5): c.drawLine(-130, -20 + i * 20, 130 - (i % 2) * 50, -20 + i * 20, _stroke((0x77, 0x75, 0x6b), 255, 4))
        c.restore()
    return f


if os.environ.get('RM_P83ACT9_OLD') != '1':
    for _k in ('fryazino_flat', 'paper83', 'desk83', 'look83'):
        if _k in SETS: SETS[_k] = _warmkey(SETS[_k])
    if os.environ.get('RM_P83INSERTS_OLD') != '1':
        for _n, _f in (('p83_w_tunic', ic_p83_w_tunic), ('p83_w_calendar', ic_p83_w_calendar), ('p83_w_secret', ic_p83_w_secret), ('p83_w_life', ic_p83_w_life), ('p83_w_kom', _newspaper('KOMMERSANT 1998')), ('p83_w_paper', _newspaper('SEPTEMBER 2017'))):
            _ICONS2[_n] = _f; _GROUND.add(_n); _INSET.add(_n)
        from .props import MOVING as _MV9
        _MV9.add('p83_w_life')
