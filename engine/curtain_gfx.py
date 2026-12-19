"""Behind the Curtain graphics (27. 11. 2026): period backdrop for graphics shots (icon, counter, list ...).
story.json: "graphics_theme": "archive" (or per shot "theme": "archive") = aged archive paper: warm grey-beige, paper fibres,
faint halftone dots, darker edges; no pastel blobs or doodles. Icon plates turn into a pale paper disc with a thin rust ring.
Clock icon: "hm": "1:30" = fixed hands at that time (no spinning)."""
import math
import random
import skia
from .kit import *
from . import look as LK
from . import props as PR
from .sets import SETS

LK.THEMES['archive'] = dict(bg='#D8CFBA', bg2='#BFB49C', blobs=('#CFC5AE', '#C9BEA4', '#D2C8B2'), doodle='#8A7E66', accent='#9A4A34',
                            plate='#E9E2D0', pill='#3A3630', pill_text='#EDE6D6', text='#2E2A24', number='#9A4A34', mote='#EDE6D6', dark=False)
_FIB = random.Random(68)
FIBRES = [(_FIB.uniform(-100, 2020), _FIB.uniform(-60, 1140), _FIB.uniform(20, 90), _FIB.uniform(0, math.pi), _FIB.randint(18, 50)) for _ in range(260)]
DOTS = [(_FIB.uniform(0, 1920), _FIB.uniform(0, 1080), _FIB.uniform(1.2, 3.4), _FIB.randint(14, 40)) for _ in range(900)]
_void_prev = SETS['void']


def set_void_archive(c, o):
    if o.get('theme') != 'archive' or o.get('color'): return _void_prev(c, o)
    th = LK.THEMES['archive']
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(radial(960, 500, 1300, [hx('#E2DAC6'), hx(th['bg']), hx(th['bg2'])], [0, .55, 1])))
    for (x, y, r, a) in DOTS: c.drawCircle(x, y, r, fp('#6E6450', a))
    for (x, y, l, an, a) in FIBRES: c.drawLine(x, y, x + l * math.cos(an), y + l * math.sin(an), ink(1.4, '#7A6E58', a))
    for (x0, y0, x1, y1) in ((0, 360, 1920, 352), (640, 0, 652, 1080), (1280, 0, 1270, 1080)):  # old fold creases
        c.drawLine(x0, y0, x1, y1, ink(3, '#A89C82', 70)); c.drawLine(x0 + 2, y0 + 2, x1 + 2, y1 + 2, ink(2, '#F2ECDC', 60))
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(radial(960, 540, 1250, [hx('#000000', 0), hx('#000000', 0), hx('#2A2418', 90)], [0, .6, 1])))
    if o.get('floor', True):
        c.drawRect(skia.Rect(-900, 1010, W + 900, H + 700), fp('#B2A890')); line(c, -900, 1010, W + 900, 1010, LW)
    return dict(floor=1010, ambient=None, lights=[], bulbs=[], spots=[(560, 1010), (960, 1010), (1360, 1010)], motes=None, dark=False)


SETS['void'] = set_void_archive

_plate_prev = LK.icon_plate


def icon_plate(c, x, y, r, th, t, t0):
    if th is not LK.THEMES['archive']: return _plate_prev(c, x, y, r, th, t, t0)
    k = back(K(t, t0, .4), 1.4)
    if k <= 0: return
    c.save(); c.translate(x, y); c.scale(k, k)
    c.drawCircle(6, 10, r, fp((40, 30, 20), 40, blur=14)); c.drawCircle(0, 0, r, fp(th['plate'], 240))
    c.drawCircle(0, 0, r + 16, ink(4, th['accent'], 170)); c.drawCircle(0, 0, r - 10, ink(1.5, '#8A7E66', 90))
    c.restore()


LK.icon_plate = icon_plate

_clock_prev = PR.ICONS['clock']


def ic_clock_fixed(c, t, o):
    hm = o.get('hm')
    if not hm: return _clock_prev(c, t, o)
    h, m = (int(v) for v in str(hm).split(':'))
    circ(c, 0, 0, 140, '#F4EFE2', LW * 1.2)
    for i in range(12): a = i * math.pi / 6; c.drawLine(118 * math.cos(a), 118 * math.sin(a), 132 * math.cos(a), 132 * math.sin(a), ink(LW * .7))
    am = m / 60 * 2 * math.pi; ah = (h % 12 + m / 60) / 12 * 2 * math.pi
    line(c, 0, 0, 100 * math.sin(am), -100 * math.cos(am), LW, RED); line(c, 0, 0, 64 * math.sin(ah), -64 * math.cos(ah), LW * 1.3); c.drawCircle(0, 0, 9, fp(INK))


PR.ICONS['clock'] = ic_clock_fixed
