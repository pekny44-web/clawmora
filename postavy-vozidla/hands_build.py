"""7. 12. 2026: writes the letter-style arm look and hand library of muz_a (engine/data/chars/muz_a.json) from the
approved hand drawings in postavy-vozidla/hands_ref.py. The arm POSES are not here: they are the engine's own (kit.ARM, POSES,
blends, hand shapes) - charfmt.arms_local maps them onto the character (user: reuse what already worked).
Hand units: wrist at (0, 0), fingers toward -y, right hand (thumb toward -x)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hands_ref as R  # noqa: E402

CHF = os.path.join(HERE, '..', 'engine', 'data', 'chars', 'muz_a.json')
RELAXED = [(-34, 0), (-42, -40), (-60, -82), (-50, -94), (-36, -76), (-38, -150), (-26, -168), (-4, -172), (16, -162),
           (30, -142), (40, -98), (42, -40), (30, 0)]
RELAXED_SH = [(42, -40), (40, -98), (30, -142), (16, -120), (20, -10), (30, 0)]
RELAXED_LN = [[(-20, -168), (-18, -140)], [(2, -170), (2, -140)], [(20, -158), (18, -132)]]


def h(shape, sh, ln): return {"hand": [list(map(float, q)) for q in shape], "sh": [list(map(float, q)) for q in sh],
                              "lines": [[list(map(float, q)) for q in l] for l in ln]}


def main():
    ch = json.load(open(CHF))
    ch['parts'] = [p for p in ch['parts'] if p.get('group') != 'arm']
    ch['groups'].pop('arm', None); ch.pop('gestures', None)
    # 7. 12. real lengths (char units ~ mm: head 234 units ~ 23 cm): upper arm 304 (30.4 cm, PMC11234801), forearm 240 and
    # hand 188 (Chinese adult men P50 2016, PMC9225906); sleeve widths from arm circumference 29.4 / 25.6 cm + the jacket
    ch['arm'] = {"near": [140, 212], "far": [-118, 192], "k": 1.115, "upper": 304, "fore": 240, "w": [58, 50, 40],
                 "fill": "O", "shade": "D", "skin": "F", "skin_sh": "H", "ink": 2.5, "hand_k": .95}
    ch['hand_lib'] = {"open": h(R.OPEN, R.OPEN_SH, R.OPEN_LN), "flat": h(R.OPEN, R.OPEN_SH, R.OPEN_LN[1:]),
                      "point": h(R.POINT, R.POINT_SH, R.POINT_LN), "fist": h(R.FIST, R.FIST_SH, R.FIST_LN),
                      "pinch": h(R.PINCH, R.PINCH_SH, R.PINCH_LN), "relaxed": h(RELAXED, RELAXED_SH, RELAXED_LN)}
    ch['note'] = ch.get('note', '').split(' Arms 7. 12.')[0] + ' Arms 7. 12.: the engine arm poses (kit.ARM) drawn by charfmt._draw_arm; hands from hand_lib (postavy-vozidla/hands_build.py).'
    json.dump(ch, open(CHF, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('hand_lib:', ', '.join(ch['hand_lib']))


if __name__ == '__main__':
    main()
