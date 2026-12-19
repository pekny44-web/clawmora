"""1. 12. 2026 (plan etapa 0, claude/PLAN-ENGINE-COMRADEYOU.md): the engine's own test bench.

  python3 -m engine selftest [P] [--only walk,sit] [--res 720] [--thr 1.0] [--switch-thr 0.15] [--budget 180] [--strips all|found|none]
      builds a test project (default ~/rm_selftest) with the standard scenes (walk, turn, sit, stand, breath, net bag,
      two figures, whole chain), measures every frame and writes for each scene a strip of frames 1/FPS s apart around
      every transition (start / end of each action), every jump and every drawing switch: P/work/selftest/<scene>.jpg,
      plus P/work/selftest/report.txt and report.json, both rewritten after EVERY scene (a killed run keeps what it did).
      Exit code 1 when anything failed (see "failures" below), 0 when clean.
  python3 -m engine jumps <P> [--shots 3,7] [--thr 1.0] [--switch-thr 0.15]
      the same measurement on a real episode (no render needed).

Two independent detectors, both measured from what is really drawn (not from the pose arguments, see engine/posecheck.py):
  1. joints  - where the head, the hands and the feet are actually drawn (screen px at 1920x1080): every call of the hand,
               shoe and eye / back-of-head drawing records its canvas point. A jump = one frame whose step is much larger
               than the steps around it (and big in pixels), i.e. a snap, not a fast but smooth move.
  2. mask    - every figure is also recorded on its own and rasterised to a mask (hair, skirt, scarf, shadow included);
               a jump = one frame where much more of the outline changes than in the frames around it.
A blink only changes a few pixels inside the head and never trips either detector.

6. 12. 2026 (audit-pohyb P7) - the selftest is a gate, not just a picture tool:
  failures = jumps + drawing switches over --switch-thr + exceptions while drawing + scenes over the --budget (s per scene).
  - switch: the frame where a figure's drawing changes (front / profile / back). Measured separately: the share of the
            figure's outline that changes around that frame. Joint jumps within 3 frames of a switch are not jumps (two
            different drawings meet there), but the switch itself fails above --switch-thr (default 15 % of the figure).
  - every exception while building, measuring or drawing a strip = a failure of that scene (traceback in the report);
    the run goes on with the next scene.
  - budget: a scene that takes longer than --budget seconds stops measuring / stops its strip and fails as "budget".
  - FPS comes from the engine (kit.FPS), not a constant here.
  - strips: every needed frame is rendered once, in time order, into one reused frame buffer (no duplicates, sequential).
  - order (audit P1): every --order-every frames (default 30, 0 = off) the frame is drawn again ALONE on a freshly built
            shot and its figure masks compared with the same frame drawn in sequence; more than --order-thr of the figure
            (default 0: any pixel) different = failure. Catches hidden per-frame state (springs, arm state, cur_x ...).
  - SIGTERM / Ctrl+C: the report gets a "KILLED" line before the process ends (exit 143 / 130).
"""
import collections
import json
import math
import os
import signal
import sys
import time
import traceback

import numpy as np

K_MEAS = .5          # measuring raster = 960x540 (half of the 1080p world)
SWITCH_THR = .15     # a drawing switch may change at most this share of the figure's outline
LOCO_THR = 0.5      # px: chain / camera anchor vs drawn root x (audit P4)
ORDER_THR = 0.0      # frame drawn alone vs in sequence: share of the figure that may differ (audit P1; drawn alone twice = exactly 0)


def _fps():
    from . import kit as _KT
    return _KT.FPS


# ---------------------------------------------------------------- test scenes ----------------------------------------
CAST = {
    "anna": {"rig": "adult", "skin": "light", "outfit": "cardigan", "color": "#7A8C6A", "skirt": "#5E4E44", "hair": "low_bun",
             "hair_col": "#5A3E2A", "lashes": True, "somatotype": "meso"},
    "novak": {"rig": "adult", "skin": "fair", "outfit": "jacket", "color": "#5E6A7A", "hair": "side_part", "hair_col": "#3A2E24",
              "somatotype": "ecto"},
}
CAST.update({  # 3. 12.: the Verlet chains (engine/chain.py)
    "anna_sc": dict(CAST["anna"], scarf="#9A5A48"),
    "babka": {"rig": "adult", "skin": "fair", "outfit": "coat", "color": "#4E5A72", "skirt": "#4A4440", "hat": "headscarf", "hat_col": "#7E9CC0",
              "lashes": True, "somatotype": "endo", "gait": "old"},
})
CAST["ivan"] = {"rig": "adult", "skin": "light", "outfit": "jacket", "color": "#737653", "hair": "side_part", "hair_col": "#141922", "char": "muz_a"}  # 7. 12.: full-body charfmt figure (engine/body.py)
CAST["eva"] = {"rig": "adult", "skin": "light", "outfit": "cardigan", "color": "#6f8592", "skirt": "#5e4e44", "hair": "low_bun", "hair_col": "#5a3e2a", "lashes": True, "height": .94, "char": "zena_a"}  # 7. 12.: woman on the same rig (skirt from the legs)
for _cn in ("kufajka", "kozeny", "bunda", "zimnik"):  # 10. 12.: the coat presets (engine/data/coats.json) on the same figure
    CAST["ivan_" + _cn] = dict(CAST["ivan"], coat=_cn)
for _cn in ("kabat_d+satek", "saty", "kostym", "plast", "halenka+zastera+satek"):  # 8. 12.: women's clothes on zena_a
    CAST["eva_" + _cn.split('+')[0] + ("_z" if "zastera" in _cn else "")] = dict(CAST["eva"], coat=_cn)
CAST["ivan_tunic"] = dict(CAST["ivan"], coat="ltcol_field_A", hat="furazhka")
# 18. 12. (petrov83, his 13:53 "1,3,4"): the shift cast after Astra's cast.json - heights per sheet (production inputs, not in
# fakta.md), Petrov leaner (char_width) with his shift log, console 03 with lighter hair than Petrov (Astra gave both #3e302b)
CAST["p83_petrov"] = dict(CAST["ivan"], coat="ltcol_field_A", height=186 / 175, char_width=.93, face_id="petrov83", colors={"hair": "#3e302b"})
CAST["p83_console1"] = dict(CAST["ivan"], coat="lt_field_A", height=169 / 175, face_id="console83_1", hairdo="kratke", colors={"hair": "#25272a"})
CAST["p83_console2"] = dict(CAST["ivan"], coat="lt_field_A", height=175 / 175, face_id="console83_2", colors={"hair": "#664433"})
CAST["p83_console3"] = dict(CAST["ivan"], coat="lt_field_A", height=180 / 175, face_id="console83_3", hairdo="kratke", colors={"hair": "#9c7a4e"})
# 18. 12. (petrov83, Astra's faces): spectacles (RM_GLASSES_OLD), moustache alone (RM_MOUSTACHE_OLD), hairdos ustupujici / sceseane
CAST["p83_ustinov"] = dict(CAST["ivan"], coat="marshal_daily_A", height=171 / 175, face_id="ustinov", hairdo="plesh", colors={"hair": "#b5b4aa"})
CAST["p83_votintsev"] = dict(CAST["ivan"], coat="colgen_daily_A", height=178 / 175, face_id="votintsev", hairdo="kratke", beard="knir", colors={"hair": "#58676a"})
CAST["p83_savin"] = dict(CAST["ivan"], coat="sako", height=177 / 175, face_id="savin", hairdo="ustupujici", beard="knir_deleny", colors={"hair": "#67605a", "O": "#38444e", "E": "#283138"})
CAST["p83_varennikov"] = dict(CAST["ivan"], coat="armygen_daily_A", height=181 / 175, face_id="varennikov", hairdo="sceseane", colors={"hair": "#aaa99e"})
CAST["ivan_gen"] = dict(CAST["ivan"], coat="colgen_daily_A", hat="furazhka")  # 18. 12.: general's double-breasted tunic, lampas, brown shoes
CAST["ivan_parade"] = dict(CAST["ivan"], coat="ltcol_parade_A", hat="furazhka")  # 18. 12.: parade tunic, medals, gold belt  # 18. 12. (petrov83): Soviet field tunic after Astra's uniforms.json (charfmt._tunic)
CAST["eva_b"] = dict(CAST["eva"], coat="saty", colors={"cloth": "#3f6b5e", "hair": "#2a2420", "belt": "#2a2a26"})  # 8. 12.: cast colours (charfmt._apply_colors)
CAST["ivan_kr"] = dict(CAST["ivan"], hairdo="kratke", beard="kratky")  # 8. 12. 2026: hairdos and beards (engine/hair3d.py, data/hairs.json)
CAST["ivan_pl"] = dict(CAST["ivan"], coat="kufajka", hairdo="plesh", beard="plnovous", colors={"hair": "#6a6258"})
CAST["eva_tr"] = dict(CAST["eva"], coat="kabat_d", hairdo="trvala")
CAST["eva_mi"] = dict(CAST["eva"], coat="saty", hairdo="mikada", colors={"hair": "#c9a86a", "cloth": "#3f6b5e"})
CAST["kluk"] = dict(CAST["ivan"], age="child", coat="bunda", hairdo="kratke", colors={"cloth": "#c9a23a", "hair": "#6a4a2e"})  # 11. 12.: child on the full-body figure (charfmt.child_k, Muse reference dite_front)
CAST["holka"] = dict(CAST["eva"], age="child", coat="saty", hairdo="mikada", colors={"cloth": "#4f7a9a", "hair": "#7a5230"})
CAST["holka"].pop("height", None)
CAST["muz_ref"] = {"rig": "adult", "skin": "light", "char": "muz_ref", "coat": "sako", "hairdo": "kratke", "colors": {"hair": "#614a3a", "cloth": "#5f6141", "legs": "#72543b", "shoes": "#6a4029"}}  # 11. 12. (W6.2): figures from Muse's references (scripts/ref_to_char.py)
CAST["zena_ref"] = {"rig": "adult", "skin": "light", "char": "zena_ref", "coat": "kabat_r", "hairdo": "mikada", "height": .94, "colors": {"hair": "#624838", "cloth": "#5d6d7c", "legs": "#efc2a1", "shoes": "#7b5137"}}
CAST["divka_ref"] = {"rig": "adult", "skin": "light", "char": "divka_ref", "hairdo": "mikada", "age": "child", "head_k": 1.4, "colors": {"hair": "#705742", "cloth": "#797f59", "legs": "#7c5d44", "shoes": "#775038"}}
CAST["kluk_ref"] = {"rig": "adult", "skin": "light", "char": "kluk_ref", "coat": "bunda", "hairdo": "kratke", "age": "child", "colors": {"hair": "#6d4c37", "cloth": "#e0a437", "legs": "#3f4a62", "shoes": "#7e5940"}}  # (eva is .94 of a man; a child gets the child height .74)
K_SET = dict(set="berlin_kitchen", time="day")
SCENES = [
    ("walk", 7.0, dict(K_SET, chars=[{"id": "anna", "x": 420, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1480}]}])),
    ("turn", 8.5, dict(K_SET, chars=[{"id": "anna", "x": 700, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 1300}, {"do": "walk", "to": 800}, {"do": "wait", "dur": 1}]}])),
    ("sit", 7.0, dict(K_SET, chars=[{"id": "anna", "x": 760, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1}]}])),
    ("stand", 7.5, dict(K_SET, chars=[{"id": "anna", "x": 1240, "y": 1050, "face": 1, "sit": True, "acts": [{"do": "wait", "dur": .6}, {"do": "stand"}, {"do": "walk", "to": 640}]}])),
    ("breath", 5.0, dict(K_SET, chars=[{"id": "anna", "x": 760, "y": 1050, "face": .3, "emotion": "calm"},
                                       {"id": "novak", "x": 1640, "y": 1050, "face": -1, "sit": True, "emotion": "tired"}])),
    ("netbag", 7.0, dict(K_SET, chars=[{"id": "novak", "x": 1500, "y": 1050, "face": -1, "holding": "net_bag", "acts": [{"do": "walk", "to": 520}]}])),
    ("two", 6.5, dict(K_SET, chars=[{"id": "anna", "x": 640, "y": 1050, "face": .6, "emotion": "worried"},
                                    {"id": "novak", "x": 1560, "y": 1060, "face": -1, "acts": [{"do": "walk", "to": 1020}]}])),
    ("scarf", 9.0, dict(K_SET, chars=[{"id": "anna_sc", "x": 360, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1300}, {"do": "wait", "dur": 1.4}, {"do": "walk", "to": 760}]}])),
    ("headscarf", 7.0, dict(K_SET, chars=[{"id": "babka", "x": 1500, "y": 1050, "face": -1, "acts": [{"do": "walk", "to": 640}]}])),
    ("chain", 14.0, dict(K_SET, chars=[{"id": "anna", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                              {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),
    ("approach", 6.0, dict(K_SET, chars=[{"id": "anna", "x": 400, "y": 1050, "face": 1}, {"id": "novak", "x": 1560, "y": 1060, "face": -1}],
                           interact=[{"type": "approach", "a": "anna", "b": "novak"}])),
    ("exit_right", 6.0, dict(K_SET, chars=[{"id": "anna", "x": 700, "y": 1050, "face": -1, "exit": "right"}])),
    # 7. 12. (audit P4): root paths that the chain / camera used to compute on their own (gait speed, "walk": [x0, x1])
    ("enter_old", 6.0, dict(K_SET, chars=[{"id": "babka", "x": 1000, "y": 1050, "face": 1, "enter": "left"}])),
    ("walk_field", 6.0, dict(K_SET, chars=[{"id": "anna_sc", "x": 400, "y": 1050, "face": 1, "walk": [400, 1400]}])),
    # 7. 12. (audit P1 step 5): state another frame used to leave behind - the eyes on a figure walking past (its last drawn
    # x), the mug left on the table once she walks off (remembered only while she stood still)
    ("pass", 6.0, dict(K_SET, chars=[{"id": "anna", "x": 960, "y": 1050, "face": .3, "emotion": "calm"},
                                     {"id": "novak", "x": 1640, "y": 1060, "face": -1, "acts": [{"do": "walk", "to": 300}]}])),
    ("mug", 8.0, dict(K_SET, chars=[{"id": "anna", "x": 1240, "y": 1050, "face": 1, "sit": True, "pose": "cup",
                                     "acts": [{"do": "wait", "dur": .6}, {"do": "stand"}, {"do": "walk", "to": 560}]}])),
    # 7. 12.: the full-body charfmt figure (real proportions, clinical gait, foot locking)
    ("char_turn", 8.5, dict(K_SET, chars=[{"id": "ivan", "x": 700, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 1300}, {"do": "walk", "to": 800}, {"do": "wait", "dur": 1}]}])),  # 8. 12. 2026: walk reversal on a charfmt figure
    ("char_turn2", 10.0, dict(K_SET, chars=[{"id": "ivan_kr", "x": 700, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 1300}, {"do": "wait", "dur": 1.2}, {"do": "walk", "to": 800}, {"do": "wait", "dur": 1.2}, {"do": "walk", "to": 1100}]}])),
    ("char_beats", 7.0, dict(K_SET, chars=[{"id": "eva", "x": 900, "y": 1050, "face": 0, "beats": [{"at": "+1", "face": -.6}, {"at": "+2.5", "face": 0}, {"at": "+4.2", "face": .6}, {"at": "+5.6", "face": 0}]}])),  # 8. 12. 2026: beat turns through the front (front_side)
    ("char_zena_zastera_sit", 12.0, dict(K_SET, chars=[{"id": "eva_halenka_z", "x": 400, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1}, {"do": "wait", "dur": 1.0}, {"do": "stand"}, {"do": "walk", "to": 700}]}])),  # 8. 12. 2026: the apron on the lap, headscarf dots from behind
    ("char_walk", 7.0, dict(K_SET, chars=[{"id": "ivan", "x": 420, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1480}]}])),
    ("char_mocap", 7.0, dict(K_SET, chars=[{"id": "ivan", "x": 960, "y": 1050, "face": .6, "holding": "net_bag", "mocap": {"clip": "cmu:18_10", "from": 8.0, "to": 15.0}}])),  # 11. 12.: a figure driven by a library clip (engine/bvh.py), the bag follows its hand
    # 11. 12.: mocap gaps closed - a bottle tipped to the mouth (CMU 13_09), a receiver at the ear (79_36), fists from the story
    # and the actor's own turning (36_02: walks off, turns round, walks back toward the camera); outside the official list (downloads)
    ("char_mocap_drink", 6.0, dict(K_SET, chars=[{"id": "ivan", "x": 960, "y": 1050, "face": .6, "holding": "bottle", "mocap": {"clip": "cmu:13_09", "from": 1.0, "to": 7.0}}])),
    ("char_mocap_cup", 6.0, dict(K_SET, chars=[{"id": "ivan", "x": 960, "y": 1050, "face": -.6, "holding": "cup", "mocap": {"clip": "cmu:13_09", "from": 1.0, "to": 7.0}}])),  # 11. 12. W1.3: mug, mirrored
    ("char_mocap_phone", 4.2, dict(K_SET, chars=[{"id": "eva", "x": 960, "y": 1050, "face": .6, "holding": "handset", "mocap": {"clip": "cmu:79_36", "from": 0.0, "to": 4.3}}])),
    ("char_mocap_fist", 6.0, dict(K_SET, chars=[{"id": "ivan", "x": 960, "y": 1050, "face": .6, "mocap": {"clip": "cmu:18_10", "from": 8.0, "to": 14.0,
                                                                                                         "hands": [{"from": 1.0, "to": 4.0, "both": "fist"}]}}])),
    ("char_mocap_turn", 10.0, dict(K_SET, chars=[{"id": "ivan", "x": 960, "y": 1050, "face": .3, "mocap": {"clip": "cmu:36_02", "from": 0.0, "to": 10.0}}])),
    # 11. 12. (W2.1): run mode - the clip's best cycle repeated with the root carried on (CMU 09_01 run is 1.2 s, cycle 0.73 s,
    # 02_01 walk 2.9 s, cycle 1.1 s). A run crosses the frame in ~2 s, so a clip has two or three scenes (start on screen /
    # further off it): together every seam of the first 4 / 8 s is drawn in frame (the jump check counts a figure leaving the frame)
    ("char_mocap_run", 4.0, dict(K_SET, chars=[{"id": "ivan", "x": -100, "y": 1050, "face": 1, "view": "profile", "mocap": {"clip": "cmu:09_01", "loop": True}}])),
    ("char_mocap_run2", 4.0, dict(K_SET, chars=[{"id": "ivan", "x": -2000, "y": 1050, "face": 1, "view": "profile", "mocap": {"clip": "cmu:09_01", "loop": True}}])),
    ("char_mocap_run3", 4.0, dict(K_SET, chars=[{"id": "ivan", "x": -2900, "y": 1050, "face": 1, "view": "profile", "mocap": {"clip": "cmu:09_01", "loop": True}}])),
    ("char_mocap_walkloop", 5.0, dict(K_SET, chars=[{"id": "ivan", "x": 200, "y": 1050, "face": 1, "view": "profile", "mocap": {"clip": "cmu:02_01", "loop": True}}])),
    ("char_mocap_walkloop2", 8.0, dict(K_SET, chars=[{"id": "ivan", "x": -1100, "y": 1050, "face": 1, "view": "profile", "mocap": {"clip": "cmu:02_01", "loop": True}}])),
    ("char_mocap_100style", 5.0, dict(K_SET, chars=[{"id": "ivan", "x": 200, "y": 1050, "face": 1, "view": "profile", "mocap": {"clip": "100style:Neutral_FW", "from": 4.5, "to": 6.0, "loop": True}}])),  # 12. 12.: a 100STYLE clip (XSens bones), fetched from zenodo on first use
    # 14. 12. (references/mocap-verbs.md): Mixamo clips from mocap/mixamo/ - a punch whose hit lands on its cue ("lead"), a dig,
    # an in-place creep made to travel ("inplace" + run mode). Outside the official list.
    ("char_mix_punch", 4.0, dict(K_SET, chars=[{"id": "ivan", "x": 900, "y": 1050, "face": .6, "mocap": {"clip": "mixamo:Punching", "from": 0.0, "to": 1.04, "lead": .56, "at": "+2.0"}}])),
    ("char_mix_dig", 5.0, dict(K_SET, chars=[{"id": "ivan", "x": 900, "y": 1050, "face": .6, "mocap": {"clip": "mixamo:Digging", "from": 0.0, "to": 4.84}}])),
    ("char_mix_creep", 5.0, dict(K_SET, chars=[{"id": "ivan", "x": 300, "y": 1050, "face": .6, "mocap": {"clip": "mixamo:Crouched_Walking", "loop": True, "inplace": True}}])),
    ("char_netbag", 7.0, dict(K_SET, chars=[{"id": "ivan", "x": 1500, "y": 1050, "face": -1, "holding": "net_bag", "acts": [{"do": "walk", "to": 520}]}])),
    ("char_chain", 14.0, dict(K_SET, chars=[{"id": "ivan", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                                 {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),
    ("char_eva", 14.0, dict(K_SET, chars=[{"id": "eva", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                              {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),
    # 8. 12.: seated table poses of the full-body figure (SEAT_AT): the mug in the hand, a sip, the mug put down, stand, walk
    ("char_cup", 9.0, dict(K_SET, chars=[{"id": "eva", "x": 1240, "y": 1050, "face": 1, "sit": True, "pose": "cup",
                                          "acts": [{"do": "wait", "dur": 3.0}, {"do": "stand"}, {"do": "walk", "to": 560}]}])),
    ("char_folded", 5.0, dict(K_SET, chars=[{"id": "ivan", "x": 1240, "y": 1050, "face": .6, "sit": True, "pose": "hands_folded"}])),
    # 10. 12.: coats - quilted jacket through walk / sit / stand, leather coat with belt walking, short zip jacket, winter coat
    # with fur collar walking away, and seated with the back to the camera (reference 07)
    ("char_coat_kufajka", 14.0, dict(K_SET, chars=[{"id": "ivan_kufajka", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                                                 {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),
    ("char_coat_kozeny", 7.0, dict(K_SET, chars=[{"id": "ivan_kozeny", "x": 1500, "y": 1050, "face": -1, "acts": [{"do": "walk", "to": 520}]}])),
    ("char_coat_bunda", 7.0, dict(K_SET, chars=[{"id": "ivan_bunda", "x": 420, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1480}]}])),
    ("char_coat_zimnik", 7.0, dict(set="estate_street", time="day", chars=[{"id": "ivan_zimnik", "x": 1180, "y": 1010, "face": .6, "to_x": 1080, "to_y": 690}])),
    ("char_tunic_chain", 14.0, dict(K_SET, chars=[{"id": "ivan_tunic", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                                       {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),  # 18. 12.: outside the official list
    ("char_tunic_turn", 8.5, dict(K_SET, chars=[{"id": "ivan_tunic", "x": 700, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 1300}, {"do": "walk", "to": 800}, {"do": "wait", "dur": 1}]}])),  # 18. 12.: outside the official list
    ("char_tunic_gen", 14.0, dict(K_SET, chars=[{"id": "ivan_gen", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                                    {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),  # 18. 12.: outside the official list
    ("char_p83_mimika", 9.0, dict(K_SET, chars=[{"id": "p83_petrov", "x": 760, "y": 1050, "face": .3, "emotion": "neutral", "beats": [{"at": "+1", "emotion": "worried"}, {"at": "+2.6", "emotion": "shocked"}, {"at": "+4.2", "emotion": "thinking"}, {"at": "+5.6", "emotion": "tired"}, {"at": "+7", "emotion": "relieved"}]},
        {"id": "p83_ustinov", "x": 1300, "y": 1050, "face": -.3, "emotion": "calm", "beats": [{"at": "+1.5", "emotion": "angry"}, {"at": "+3.5", "emotion": "sad"}, {"at": "+6", "emotion": "confident"}]}])),  # 18. 12.: expressions (mimika.json), outside the official list
    ("char_p83_faces", 8.5, dict(K_SET, chars=[{"id": "p83_ustinov", "x": 500, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 1000}, {"do": "walk", "to": 600}, {"do": "wait", "dur": 1}]},
        {"id": "p83_savin", "x": 1400, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 900}, {"do": "walk", "to": 1500}, {"do": "wait", "dur": 1}]}])),  # 18. 12.: outside the official list
    ("char_p83_faces2", 8.5, dict(K_SET, chars=[{"id": "p83_votintsev", "x": 500, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 1000}, {"do": "walk", "to": 600}, {"do": "wait", "dur": 1}]},
        {"id": "p83_varennikov", "x": 1400, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 900}, {"do": "walk", "to": 1500}, {"do": "wait", "dur": 1}]}])),  # 18. 12.: outside the official list
    ("char_tunic_parade", 8.5, dict(K_SET, chars=[{"id": "ivan_parade", "x": 700, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 1300}, {"do": "walk", "to": 800}, {"do": "wait", "dur": 1}]}])),  # 18. 12.: outside the official list
    ("char_p83_shift", 9.0, dict(set="bunker_hall", time="night", chars=[{"id": "p83_console1", "x": 420, "y": 1050, "face": .6},
        {"id": "p83_console2", "x": 1500, "y": 1060, "face": -.6}, {"id": "p83_console3", "x": 1780, "y": 1040, "face": -.6},
        {"id": "p83_petrov", "x": 700, "y": 1055, "face": 1, "holding": "shift_log", "acts": [{"do": "walk", "to": 1150}, {"do": "wait", "dur": 1}]}])),  # 18. 12.: outside the official list
    ("char_sitback", 5.0, dict(K_SET, chars=[{"id": "ivan", "x": 960, "y": 1050, "face": .05, "view": "back", "sit": True}])),
    # 8. 12.: women's clothes (engine/data/coats.json): coat + headscarf through walk / sit / stand, dress seated with a cup,
    # suit and white work coat walking, blouse + apron + headscarf walking away (the bow and the scarf from behind)
    ("char_zena_kabat", 14.0, dict(K_SET, chars=[{"id": "eva_kabat_d", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                                           {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),
    ("char_zena_saty", 9.0, dict(K_SET, chars=[{"id": "eva_saty", "x": 1240, "y": 1050, "face": 1, "sit": True, "pose": "cup",
                                                "acts": [{"do": "wait", "dur": 3.0}, {"do": "stand"}, {"do": "walk", "to": 560}]}])),
    ("char_zena_kostym", 7.0, dict(K_SET, chars=[{"id": "eva_kostym", "x": 420, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1480}]}])),
    ("char_zena_plast", 7.0, dict(K_SET, chars=[{"id": "eva_plast", "x": 1500, "y": 1050, "face": -1, "acts": [{"do": "walk", "to": 520}]}])),
    ("char_colors", 7.0, dict(K_SET, chars=[{"id": "eva_b", "x": 420, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1300}]},
                                             {"id": "eva", "x": 1500, "y": 1075, "face": -1, "acts": [{"do": "walk", "to": 700}]}])),
    ("char_zena_zastera", 7.0, dict(set="estate_street", time="day", chars=[{"id": "eva_halenka_z", "x": 1180, "y": 1010, "face": .6, "to_x": 1080, "to_y": 690}])),
    # 8. 12. 2026: hairdos and beards through a turn (walk there and back), walking away and toward the camera, seated back
    ("char_hair_walk", 7.0, dict(K_SET, chars=[{"id": "ivan_kr", "x": 420, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1300}]},
                                                {"id": "eva_mi", "x": 1500, "y": 1075, "face": -1, "acts": [{"do": "walk", "to": 700}]}])),
    ("char_hair_away", 7.0, dict(set="estate_street", time="day", chars=[{"id": "ivan_pl", "x": 1180, "y": 1010, "face": .6, "to_x": 1080, "to_y": 690}])),
    ("char_hair_toward", 8.0, dict(set="estate_street", time="day", chars=[{"id": "eva_tr", "x": 700, "y": 700, "face": .3, "to_x": 1060, "to_y": 1000}])),
    ("char_hair_sitback", 5.0, dict(K_SET, chars=[{"id": "ivan_kr", "x": 960, "y": 1050, "face": .3, "view": "back", "sit": True}])),
    # 11. 12.: children (bigger head, child face, charfmt.child_k): walk / sit / stand / walk, a turn there and back, beside an adult
    ("char_child_chain", 14.0, dict(K_SET, chars=[{"id": "kluk", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                                 {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),
    ("char_child_turn", 8.5, dict(K_SET, chars=[{"id": "holka", "x": 700, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 1300}, {"do": "walk", "to": 800}, {"do": "wait", "dur": 1}]}])),
    ("char_child_pair", 7.0, dict(K_SET, chars=[{"id": "ivan", "x": 420, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1300}]},
                                                 {"id": "kluk", "x": 260, "y": 1060, "face": 1, "acts": [{"do": "walk", "to": 1140}]},
                                                 {"id": "holka", "x": 1600, "y": 1075, "face": -1, "acts": [{"do": "walk", "to": 900}]}])),
    # 11. 12. (W6.2): the three reference figures - walk / sit / stand / walk, and a family walking past each other
    ("char_ref_chain", 14.0, dict(K_SET, chars=[{"id": "muz_ref", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                                    {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),
    ("char_ref_divka", 14.0, dict(K_SET, chars=[{"id": "divka_ref", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1240}, {"do": "sit", "face": 1},
                                                                                                      {"do": "wait", "dur": 1.2}, {"do": "stand"}, {"do": "walk", "to": 420}]}])),
    ("char_ref_family", 8.5, dict(K_SET, chars=[{"id": "zena_ref", "x": 700, "y": 1050, "face": 0, "acts": [{"do": "walk", "to": 1300}, {"do": "walk", "to": 800}, {"do": "wait", "dur": 1}]},
                                                 {"id": "kluk_ref", "x": 1600, "y": 1075, "face": -1, "acts": [{"do": "walk", "to": 500}]}])),
    ("char_child_carry_walk", 9.0, dict(K_SET, chars=[{"id": "muz_ref", "x": 300, "y": 1050, "face": 1, "acts": [{"do": "walk", "to": 1500}, {"do": "walk", "to": 800}, {"do": "wait", "dur": 1}]},
                                                       {"id": "kluk_ref", "on": "muz_ref"}])),  # 12. 12.: carried while walking, turning there and back (engine/carry.py)
    ("char_child_carry", 5.0, dict(K_SET, chars=[{"id": "ivan", "x": 960, "y": 1050, "face": .15, "view": "front"}, {"id": "kluk", "on": "ivan"}])),  # 11. 12.: a child on the shoulders of a full-body figure (engine/carry.py)
    # 7. 12. night: walking into depth on an art plate (engine/depthwalk.py): away from the camera (back), toward it (front)
    ("depth_away", 7.0, dict(kind="art", set="st_street", time="day", chars=[{"id": "ivan", "x": 760, "ground_y": 1000, "face": .6, "to_x": 1060, "to_y": 790}])),
    ("depth_toward", 7.0, dict(kind="art", set="st_street", time="day", chars=[{"id": "eva", "x": 1080, "ground_y": 800, "face": -.3, "to_x": 860, "to_y": 1000}])),
    # 9. 12.: the same on a real engine perspective set (estate_street, its own camera: focal 700, horizon 560)
    ("depth_set_away", 7.0, dict(set="estate_street", time="day", chars=[{"id": "ivan", "x": 1180, "y": 1010, "face": .6, "to_x": 1080, "to_y": 690}])),
    ("depth_set_toward", 8.0, dict(set="estate_street", time="day", chars=[{"id": "eva", "x": 700, "y": 700, "face": .3, "to_x": 1060, "to_y": 1000}])),
]


def _street_plate(P):
    """A ruled ground plane (cross lines every few metres, lines along the street) for the depth scenes."""
    import math as m_, numpy as np, cv2
    os.makedirs(os.path.join(P, "art", "sets"), exist_ok=True)
    W_, H_, hz = 1920, 1080, 540; F = 960 / m_.tan(m_.radians(25)); ch = 1.6
    img = np.zeros((H_, W_, 3), np.uint8); img[:hz] = (170, 190, 200); img[hz:] = (140, 135, 120)
    for Z in (2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30, 40): y = int(hz + F * ch / Z); cv2.line(img, (0, y), (W_, y), (110, 105, 95), 2)
    for gx in range(-12, 13, 2): cv2.line(img, (int(960 + gx * F / 1.5), int(hz + F * ch / 1.5)), (int(960 + gx * F / 60), int(hz + F * ch / 60)), (110, 105, 95), 2)
    cv2.imwrite(os.path.join(P, "art", "sets", "st_street.jpg"), img)
    json.dump({"sets": {"st_street": {"file": "sets/st_street.jpg", "horizon": hz, "cam_h": ch}}, "cast": {}, "fg": {}},
              open(os.path.join(P, "art", "assets.json"), "w"), indent=1)


def make_project(P, only=None):
    import subprocess
    os.makedirs(P, exist_ok=True)
    sc = [s for s in SCENES if not only or s[0] in only]
    unknown = sorted(set(only or ()) - {s[0] for s in SCENES})
    if unknown: raise SystemExit(f"selftest: unknown scene(s) {', '.join(unknown)}; known: {', '.join(s[0] for s in SCENES)}")
    shots = []
    if any(n_.startswith("depth_") for n_, _h, _s in sc): _street_plate(P)
    for name, hold, sp in sc: shots.append(dict(sp, kind=sp.get("kind", "wide"), hold=hold, name=name, whip=False, trans=None))
    for s in shots: s.pop("trans")
    story = {"title": "ReachMora selftest", "look": "period", "cast": CAST, "shots": shots, "steps": None}
    json.dump(story, open(os.path.join(P, "story.json"), "w"), indent=1)
    open(os.path.join(P, "script.txt"), "w").write("Test.\n")
    json.dump({"sentences": [{"i": 0, "text": "Test.", "start": .1, "end": .4, "words": [{"w": "Test.", "n": "test", "t": .1}]}],
               "duration": 1.0, "method": "manual", "matched": 1.0}, open(os.path.join(P, "timing.json"), "w"))
    if not os.path.exists(os.path.join(P, "voice.wav")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "1", os.path.join(P, "voice.wav")], check=True)
    for f in ("mouth.json",):
        q = os.path.join(P, "work", f)
        if os.path.exists(q): os.remove(q)
    return [s[0] for s in sc]


# ---------------------------------------------------------------- probes ---------------------------------------------
class Probe:
    """Records, per frame, the drawn head / hand / foot points of every figure and every figure's own drawing."""
    def __init__(self):
        from . import kit as KT, views as V, shots as SH
        import skia
        self.skia = skia; self.cur = None; self.pts = []; self.pics = []; self.on = False
        P_ = self
        def wrap(mod, name, kind, xy):
            f = getattr(mod, name)
            def g(c, *a, **k):
                if P_.on and P_.cur is not None:
                    x, y = xy(a); m = c.getTotalMatrix(); X, Y = m.mapXY(x, y); P_.pts.append((P_.cur, kind, X / K_MEAS, Y / K_MEAS))
                return f(c, *a, **k)
            setattr(mod, name, g)
        wrap(KT, "_hand", "hand", lambda a: (a[0], a[1]))
        wrap(KT, "draw_shoe", "foot", lambda a: (a[0], a[1]))
        wrap(KT, "_eye_adult", "head", lambda a: (0.0, 0.0))       # canvas = head coordinates (front and profile)
        wrap(V, "_hair_back_view", "head", lambda a: (0.0, 0.0))   # back view
        self.views = []  # (figure, view) per drawing call: a change = the turn swaps drawings (front / profile / back)
        for mod, name, vk in ((KT, "draw_char", None), (V, "draw_view", 5)):
            f0 = getattr(mod, name)
            def g0(c, *a, _f=f0, _vk=vk, **k):
                if P_.on and P_.cur is not None:
                    v = k.get("view", a[_vk] if _vk is not None and len(a) > _vk else "front")
                    if _vk is None: v = "front" if k.get("view", "front") == "front" else k.get("view")
                    P_.views.append((P_.cur, str(v)))
                r_ = _f(c, *a, **k)
                if P_.on and P_.cur is not None and _vk is None:  # 8. 12. 2026: a charfmt figure dissolving from its mirrored front drawing = a drawing switch
                    from . import charfmt as _CFM
                    if _CFM.MIRROR_MIX[0]: P_.views.append((P_.cur, "mirror")); _CFM.MIRROR_MIX[0] = False
                return r_
            setattr(mod, name, g0)
        for mn, m in list(sys.modules.items()):  # modules that imported draw_char by name
            if mn.startswith("engine") and m is not KT and getattr(m, "draw_char", None) is not None and m is not V: m.draw_char = KT.draw_char
        orig = SH.Actor.draw
        def draw(a, c, t):
            if not P_.on: return orig(a, c, t)
            if getattr(a, "_mug_probe", False):  # 8. 12.: the off-screen drawing shots._mug_at_t makes is not a frame: measure nothing
                P_.on = False
                try: return orig(a, c, t)
                finally: P_.on = True
            rec = skia.PictureRecorder(); rc = rec.beginRecording(skia.Rect(-4000, -4000, 6000, 5000)); rc.setMatrix(c.getTotalMatrix())
            keep = P_.cur; P_.cur = id(a)
            try: r = orig(a, rc, t)
            finally: P_.cur = keep
            pic = rec.finishRecordingAsPicture(); P_.pics.append((id(a), a.d.get("id"), pic))
            c.save(); c.resetMatrix(); c.drawPicture(pic); c.restore(); return r
        SH.Actor.draw = draw


def _head_points(pts):
    """Several eye calls per head (two eyes from the front) -> one head point per figure: the first call (the head origin)."""
    out, seen = [], set()
    for who, kind, X, Y in pts:
        if kind == "head":
            if (who, "head") in seen: continue
            seen.add((who, "head"))
        out.append((who, kind, X, Y))
    return out


def _err(where, e):
    tb = traceback.format_exception(type(e), e, e.__traceback__)
    return dict(where=where, error=f"{type(e).__name__}: {e}", trace="".join(tb[-3:]).rstrip())


KNEE_THR = 5.0  # units (~mm): a knee this far behind the hip -> ankle line counts as bent backwards


def measure_shot(shot, R, probe, keep_masks=False, deadline=None, errors=None, keep_at=(), loco=None):
    """-> dict(actor key -> dict(name, joints: {kind: [frames x list of points]}, xor: [..], area: [..], bbox: [..], view: [..])).
    Exceptions while drawing a frame go to `errors` (list of dicts); past `deadline` (time.monotonic()) it stops and adds
    a "budget" error. Frames not measured stay empty."""
    skia = probe.skia; Wm, Hm = int(1920 * K_MEAS), int(1080 * K_MEAS); FPS = _fps()
    errors = errors if errors is not None else []
    surf = skia.Surface(Wm, Hm); c = surf.getCanvas()
    msurf = skia.Surface(Wm, Hm); mc = msurf.getCanvas()
    A = collections.OrderedDict(); prev = {}
    n = shot.f1 - shot.f0
    for f in range(shot.f0, shot.f1):
        j = f - shot.f0
        if deadline is not None and time.monotonic() > deadline:
            errors.append(dict(where=f"measure frame {j}/{n}", error="budget: measuring stopped (scene over --budget)", trace="", budget=True)); break
        probe.pts = []; probe.pics = []; probe.views = []; probe.on = True
        t = f / FPS; u = j / max(n - 1, 1); z, fx, fy, rot = shot.camera(u)
        c.clear(skia.ColorTRANSPARENT); c.save(); c.scale(K_MEAS, K_MEAS); c.translate(960, 540); c.scale(z, z); c.rotate(rot); c.translate(-fx, -fy)
        from . import charfmt as _CFK
        if loco is not None: _CFK.KNEE_LOG = []
        try: shot.draw_layer(c, t)
        except Exception as e:
            errors.append(_err(f"measure frame {j} (t={t:.2f}s)", e)); print(f"  draw error at frame {j}: {errors[-1]['error']}", flush=True)
        finally: c.restore(); probe.on = False
        if loco is not None and _CFK.KNEE_LOG:  # 7. 12. (user: the leg flickered sitting down): a knee never bends backwards
            for l_ in _CFK.KNEE_LOG:
                h_, k_, a_ = l_[0], l_[1], l_[2]; dx_, dy_ = a_[0] - h_[0], a_[1] - h_[1]; n_ = math.hypot(dx_, dy_) or 1.0
                sc_ = ((k_[0] - h_[0]) * dy_ - (k_[1] - h_[1]) * dx_) / n_
                if sc_ < -KNEE_THR: loco.append((j, "knee", -sc_)); break
        if loco is not None: _CFK.KNEE_LOG = None
        if loco is not None:  # 7. 12. (audit P4): the chain / camera anchor must sit on the drawn body (one locomotion source)
            from . import motion as _MOT
            for a_ in getattr(shot, "actors", ()):
                try: dx_ = abs((a_.root_x(t) if getattr(a_, "gr", None) is not None else a_._chain_body(t)[0] * _MOT.PX_PER_M * a_.s) - a_.cur_x)  # (depth walk: both on the screen)
                except Exception: continue
                if dx_ > LOCO_THR: loco.append((j, a_.d.get("id", "?"), dx_))
        pts = _head_points(probe.pts)
        for key, name, pic in probe.pics:
            a = A.setdefault(key, dict(name=name, joints=collections.defaultdict(lambda: [None] * n), xor=[0] * n, area=[0] * n, bbox=[None] * n,
                                       view=[None] * n, masks=[]))
            mc.clear(skia.ColorTRANSPARENT); mc.drawPicture(pic)
            m = msurf.makeImageSnapshot().toarray()[..., 3] > 40
            area = int(m.sum()); a["area"][j] = area
            if area:
                ys, xs = np.nonzero(m); a["bbox"][j] = (xs.min() / K_MEAS, ys.min() / K_MEAS, xs.max() / K_MEAS, ys.max() / K_MEAS)
            if key in prev: a["xor"][j] = int(np.logical_xor(prev[key], m).sum())
            prev[key] = m
            if keep_masks: a["masks"].append(m)
            if j in keep_at: a.setdefault("kept", {})[j] = m
        for key in A:
            A[key]["view"][j] = "+".join(sorted({v for w, v in probe.views if w == key}))
            for kind in ("head", "hand", "foot"):
                A[key]["joints"][kind][j] = [(X, Y) for (w, k, X, Y) in pts if w == key and k == kind]
    return A


def _tracks(frames):
    """Per-frame point lists -> tracks by nearest-neighbour matching (hands swap order when the body turns)."""
    tracks = []; open_ = []
    for j, P_ in enumerate(frames):
        P_ = list(P_ or []); used = set(); nxt = []
        for tr in open_:
            lx, ly = tr[-1][1], tr[-1][2]
            best = min(((math.hypot(x - lx, y - ly), i) for i, (x, y) in enumerate(P_) if i not in used), default=None)
            if best and best[0] < 160: used.add(best[1]); tr.append((j, *P_[best[1]])); nxt.append(tr)
            else: tracks.append(tr)
        for i, (x, y) in enumerate(P_):
            if i not in used: nxt.append([(j, x, y)])
        open_ = nxt
    return tracks + open_


def _switch_frames(a):
    """Frames where a figure's drawing (front / profile / back) changes from the previous frame."""
    v = a.get("view") or []
    return [k for k in range(1, len(v)) if v[k] and v[k - 1] and v[k] != v[k - 1]]


def find_switches(A, thr=SWITCH_THR):
    """-> list of (frame, figure, "front->profile", share, over_thr): the share of the figure's outline that changes in the
    worst frame of the switch (frames k-1 .. k+1), relative to the figure's area."""
    out = []
    for key, a in A.items():
        x = a["xor"]; ar = a["area"]; v = a["view"]
        for k in _switch_frames(a):
            sh = max((x[j] / max(ar[j], 1) for j in range(max(1, k - 1), min(len(x), k + 2))), default=0.0)
            out.append((k, a["name"], f"{v[k - 1]}->{v[k]}", float(sh), sh > thr))
    out.sort(key=lambda q: (q[0], q[1]))
    return out


def find_jumps(A, thr=1.0, floor_px=6.0):
    """-> list of (frame, figure, what, detail). thr scales both detectors (higher = fewer reports).
    Within 3 frames of a drawing switch the joints are not judged (two drawings meet there) and an outline change is tagged
    "[turn: drawing switch]" - the switch itself is judged by find_switches()."""
    out = []
    for key, a in A.items():
        for kind, frames in a["joints"].items():
            for tr in _tracks(frames):
                if len(tr) < 6: continue
                js = [p[0] for p in tr]; xy = np.array([(p[1], p[2]) for p in tr])
                d = np.hypot(*np.diff(xy, axis=0).T)
                for i in range(len(d)):
                    if js[i + 1] - js[i] != 1: continue
                    nb = np.concatenate([d[max(0, i - 5):i], d[i + 1:i + 6]])
                    base = float(np.median(nb)) if len(nb) else 0.0
                    if d[i] > floor_px * thr and d[i] > 4.0 * thr * max(base, 1.0) and d[i] > 2.2 * max(d[i - 1] if i else 0, d[i + 1] if i + 1 < len(d) else 0):
                        out.append((js[i + 1], a["name"], kind, f"{kind} skipped {d[i]:.0f} px in 1 frame (around: {base:.1f} px/frame)"))
        x = np.array(a["xor"], float); ar = np.array(a["area"], float)
        for j in range(2, len(x)):
            nb = np.concatenate([x[max(1, j - 5):j], x[j + 1:j + 6]]); base = float(np.median(nb)) if len(nb) else 0.0
            sc = max(ar[j], 1.0)
            if x[j] > 4.0 * thr * max(base, .004 * sc) and x[j] > .012 * thr * sc and x[j] > 2.0 * max(x[j - 1], x[j + 1] if j + 1 < len(x) else 0):
                out.append((j, a["name"], "outline", f"outline changed {x[j] / sc:.1%} of the figure in 1 frame (around: {base / sc:.1%})"))
    sw = {}
    for a in A.values(): sw[a["name"]] = _switch_frames(a)
    def _turn(j, who): return any(abs(j - k) <= 3 for k in sw.get(who, ()))
    out = [(f, w, k, d + " [turn: drawing switch]") if _turn(f, w) else (f, w, k, d) for f, w, k, d in out if not (_turn(f, w) and k != "outline")]
    out.sort(key=lambda q: (q[0], q[1]))
    merged = []  # one report per figure and frame (a jump shows in several joints at once)
    for q in out:
        if merged and merged[-1][0] == q[0] and merged[-1][1] == q[1]:
            merged[-1] = (q[0], q[1], merged[-1][2] + "+" + q[2], merged[-1][3] + "; " + q[3]); continue
        merged.append(q)
    return merged


def frame_alone(shot, probe, j):
    """Draw only frame j of a FRESH shot (nothing drawn before) -> {figure name: mask}. With hidden per-frame state
    (springs, arm state, exertion, cur_x - audit P1) this differs from the same frame drawn in sequence."""
    skia = probe.skia; Wm, Hm = int(1920 * K_MEAS), int(1080 * K_MEAS); FPS = _fps(); n = shot.f1 - shot.f0
    surf = skia.Surface(Wm, Hm); c = surf.getCanvas(); msurf = skia.Surface(Wm, Hm); mc = msurf.getCanvas(); out = {}
    probe.pts = []; probe.pics = []; probe.views = []; probe.on = True
    t = (shot.f0 + j) / FPS; z, fx, fy, rot = shot.camera(j / max(n - 1, 1))
    c.save(); c.scale(K_MEAS, K_MEAS); c.translate(960, 540); c.scale(z, z); c.rotate(rot); c.translate(-fx, -fy)
    try: shot.draw_layer(c, t)
    finally: c.restore(); probe.on = False
    for key, name, pic in probe.pics:
        mc.clear(skia.ColorTRANSPARENT); mc.drawPicture(pic); out[name] = msurf.makeImageSnapshot().toarray()[..., 3] > 40
    return out


def order_check(A, build, probe, frames, errors, deadline=None):
    """-> list of (frame, figure, share): the share of the figure that differs between frame j drawn in sequence (A[..]["kept"])
    and frame j drawn alone on a freshly built shot. 0 = the pose is a pure function of time."""
    out = []
    for j in frames:
        if deadline is not None and time.monotonic() > deadline:
            errors.append(dict(where=f"order check frame {j}", error="budget: order check stopped (scene over --budget)", trace="", budget=True)); break
        try: M = frame_alone(build(), probe, j)
        except Exception as e: errors.append(_err(f"order check frame {j}", e)); continue
        for a in A.values():
            m0 = a.get("kept", {}).get(j); m1 = M.get(a["name"])
            if m0 is None and m1 is None: continue
            if m0 is None or m1 is None: out.append((j, a["name"], 1.0)); continue
            out.append((j, a["name"], float(np.logical_xor(m0, m1).sum()) / max(int(m0.sum()), 1)))
    return out


def real_jumps(J): return [q for q in J if "drawing switch" not in q[3]]


# ---------------------------------------------------------------- strips ---------------------------------------------
def _events(shot):
    FPS = _fps(); ev = []
    for a in shot.actors:
        for g in (a.acts or []):
            for k in ("t0", "t1"):
                f = int(round(g[k] * FPS)) - shot.f0
                if 3 <= f < shot.f1 - shot.f0 - 3: ev.append((f, f"{a.d.get('id')} {g['do']} {'start' if k == 't0' else 'end'}"))
            if g.get("tw"):
                f = int(round((g["t0"] + g["tw"]) * FPS)) - shot.f0
                if 3 <= f < shot.f1 - shot.f0 - 3: ev.append((f, f"{a.d.get('id')} turn end"))
    ev.sort(); out = []
    for f, s in ev:  # merge events closer than 6 frames
        if out and f - out[-1][0] < 6: out[-1] = (out[-1][0], out[-1][1] + " / " + s); continue
        out.append((f, s))
    return out


def strip_sheet(shot, R, A, events, jumps, path, title, half=4, tile=(180, 300), switches=(), deadline=None, errors=None):
    """Rows of 2*half+1 frames, 1/FPS s apart, around each event, jump and drawing switch; cropped round the figures;
    jump frames and switches over the threshold red. Every needed frame is rendered ONCE, in time order, into one reused
    frame buffer, and drawn into every tile that shows it."""
    import skia
    FPS = _fps(); n_ = shot.f1 - shot.f0; errors = errors if errors is not None else []
    rows = [(f, s, False) for f, s in events] + [(f, f"JUMP {who}: {what}", True) for f, who, what, _ in jumps]
    rows += [(k, f"SWITCH {who} {vv} {sh:.0%}{' > thr' if bad else ''}", bad) for k, who, vv, sh, bad in switches]
    rows.sort(key=lambda r: (not r[2], r[0])); rows = sorted(rows[:12])  # failures first when there are more than 12 rows
    if not rows: rows = [(n_ // 2, "middle", False)]
    bb = [b for a in A.values() for b in a["bbox"] if b]
    if bb:
        x0 = min(b[0] for b in bb) - 40; x1 = max(b[2] for b in bb) + 40; y0 = min(b[1] for b in bb) - 40; y1 = max(b[3] for b in bb) + 30
    else: x0, y0, x1, y1 = 0, 0, 1920, 1080
    tw, th = tile; n = 2 * half + 1; lab = 34; head = 50
    sheet = skia.Surface(n * tw, head + len(rows) * (th + lab)); c = sheet.getCanvas(); c.clear(skia.Color(22, 22, 28))
    font = skia.Font(None, 18); bfont = skia.Font(None, 24); white = skia.Paint(Color=skia.Color(255, 255, 255))
    c.drawString(title, 10, 34, bfont, white)
    red_frames = {f for f, *_ in jumps} | {k for k, *_, bad in switches if bad}
    need = collections.defaultdict(list)  # frame -> [(src rect in design px, dst rect, label)]
    for r, (fc, txt, isj) in enumerate(rows):
        fs = [min(max(0, fc + k), n_ - 1) for k in range(-half, half + 1)]
        rb = [b for a in A.values() for j in fs for b in [a["bbox"][j]] if b]
        if rb: cx0 = min(b[0] for b in rb) - 50; cx1 = max(b[2] for b in rb) + 50; cy0 = min(b[1] for b in rb) - 40; cy1 = max(b[3] for b in rb) + 30
        else: cx0, cy0, cx1, cy1 = x0, y0, x1, y1
        w_, h_ = cx1 - cx0, cy1 - cy0
        if w_ / h_ < tw / th: d = (h_ * tw / th - w_) / 2; cx0 -= d; cx1 += d
        else: d = (w_ * th / tw - h_) / 2; cy0 -= d; cy1 += d
        y = head + r * (th + lab)
        c.drawString(f"{txt}  (frame {fc}, t={fc / FPS:.2f}s)", 8, y + 24, font, skia.Paint(Color=skia.Color(255, 120, 110) if isj else skia.Color(220, 220, 200)))
        for k, j in enumerate(fs):
            need[j].append(((cx0, cy0, cx1, cy1), skia.Rect(k * tw + 1, y + lab, (k + 1) * tw - 1, y + lab + th), f"{j - fc:+d}"))
    fr_ = R.Frame(); sc = R.OW / 1920.0; done = 0
    for j in sorted(need):
        if deadline is not None and time.monotonic() > deadline:
            errors.append(dict(where=f"strip ({done}/{len(need)} frames)", error="budget: strip stopped (scene over --budget)", trace="", budget=True)); break
        try:
            R.draw_frame(shot, fr_, shot.f0 + j, False, False); img = fr_.image()
        except Exception as e:
            errors.append(_err(f"strip frame {j} (t={j / FPS:.2f}s)", e)); continue
        for (cx0, cy0, cx1, cy1), dst, lb in need[j]:
            c.drawImageRect(img, skia.Rect(cx0 * sc, cy0 * sc, cx1 * sc, cy1 * sc), dst, skia.SamplingOptions(skia.FilterMode.kLinear))
            if j in red_frames: c.drawRect(dst, skia.Paint(Color=skia.Color(255, 60, 50), Style=skia.Paint.kStroke_Style, StrokeWidth=4))
            c.drawString(lb, dst.left() + 5, dst.bottom() - 8, font, white)
        done += 1
    sheet.makeImageSnapshot().save(path, skia.kJPEG)
    return path


# ---------------------------------------------------------------- commands -------------------------------------------
def jumps_cmd(P, shots=None, thr=1.0, verbose=True, switch_thr=SWITCH_THR):
    from . import render as R, shots as SH
    probe = Probe(); R.setup(P); tl = R._G["tl"]; total = []; FPS = _fps(); nsw = nerr = 0
    idx = shots if shots is not None else range(len(tl.shots))
    for i in idx:
        sp = tl.shots[i]["spec"]
        if sp.get("kind", "wide") not in ("wide", "closeup", "medium", "ots", "walk", "pov"): continue
        errs = []
        shot = SH.build(tl.shots[i], tl, R._G["cast"], R._G["env"]); A = measure_shot(shot, R, probe, errors=errs)
        J = real_jumps(find_jumps(A, thr)); S = find_switches(A, switch_thr)
        for f, who, what, det in J:
            total.append((i, f, who, what, det))
            if verbose: print(f"shot {i:3d} t={(shot.f0 + f) / FPS:7.2f}s frame {f:4d}/{shot.f1 - shot.f0} {who}: {det}")
        for k, who, vv, sh, bad in S:
            nsw += bad
            if verbose and bad: print(f"shot {i:3d} t={(shot.f0 + k) / FPS:7.2f}s frame {k:4d}/{shot.f1 - shot.f0} {who}: drawing switch {vv} changed {sh:.0%} of the figure (> {switch_thr:.0%})")
        for e in errs:
            nerr += 1
            if verbose: print(f"shot {i:3d} ERROR {e['where']}: {e['error']}")
    if verbose: print(f"{len(total)} jump(s), {nsw} drawing switch(es) over {switch_thr:.0%}, {nerr} error(s)")
    return total


class _Report:
    """report.txt + report.json, rewritten after every scene (and on SIGTERM), so a killed run keeps what it did."""
    def __init__(self, out, args):
        self.out = out; self.args = args; self.scenes = []; self.running = None; self.t0 = time.monotonic(); self.killed = None
        self.started = time.strftime("%Y-%m-%d %H:%M:%S")

    def fails(self, s): return len(s["jumps"]) + sum(1 for q in s["switches"] if q["over"]) + len(s["errors"]) + len(s.get("order", ())) + (1 if s.get("loco") else 0)

    def write(self, final=False):
        el = time.monotonic() - self.t0; bad = sum(self.fails(s) for s in self.scenes)
        L = [f"ReachMora selftest  started {self.started}  elapsed {el:.0f}s  args {self.args}"]
        if self.killed: L.append(f"KILLED by {self.killed} during scene '{self.running}' after {el:.0f}s - scenes below are the ones that finished")
        elif self.running: L.append(f"RUNNING scene '{self.running}' ...")
        L.append("")
        for s in self.scenes:
            L.append(f"{'FAIL' if self.fails(s) else 'ok  '} {s['name']}: {len(s['jumps'])} jump(s), "
                     f"{sum(1 for q in s['switches'] if q['over'])}/{len(s['switches'])} switch(es) over {self.args['switch_thr']:.0%}, "
                     f"{len(s['order'])} order diff(s) (max {s['order_max'] if s['order_max'] is not None else 0:.1%}), "
                     f"{len(s['errors'])} error(s)  [{s['sec_measure']:.0f}s measure + {s['sec_order']:.0f}s order + {s['sec_strip']:.0f}s strip]  -> {s['strip'] or '-'}")
            for q in s["jumps"]: L.append(f"   JUMP   frame {q['frame']:4d} t={q['t']:5.2f}s {q['who']}: {q['detail']}")
            for q in s["switches"]:
                L.append(f"   {'SWITCH' if q['over'] else 'switch'} frame {q['frame']:4d} t={q['t']:5.2f}s {q['who']}: {q['views']} changed {q['share']:.1%} of the figure"
                         + (" > threshold" if q["over"] else ""))
            if s.get("loco"): L.append(f"   LOCO   {len(s['loco'])} frame(s): chain/camera anchor off the drawn body or a knee bent backwards (who=knee), max {max(q['dx'] for q in s['loco']):.1f} px (first frame {s['loco'][0]['frame']}, {s['loco'][0]['who']})")
            for q in s["order"]: L.append(f"   ORDER  frame {q['frame']:4d} t={q['t']:5.2f}s {q['who']}: drawn alone differs from drawn in sequence by {q['share']:.1%} of the figure")
            for e in s["errors"]:
                L.append(f"   ERROR  {e['where']}: {e['error']}")
                if e.get("trace"): L += ["          " + t_ for t_ in e["trace"].splitlines()]
        if final: L += ["", f"selftest: {len(self.scenes)} scene(s), {bad} failure(s) -> exit {1 if bad else 0}"]
        txt = "\n".join(L) + "\n"
        for name, data in (("report.txt", txt), ("report.json", json.dumps(dict(started=self.started, elapsed=el, args=self.args, running=self.running,
                                                                                    killed=self.killed, final=final, failures=bad, scenes=self.scenes), indent=1))):
            tmp = os.path.join(self.out, name + ".tmp")
            with open(tmp, "w") as fh: fh.write(data); fh.flush(); os.fsync(fh.fileno())
            os.replace(tmp, os.path.join(self.out, name))
        return bad


def selftest(P=None, only=None, thr=1.0, switch_thr=SWITCH_THR, budget=180.0, strips="all", order_every=30, order_thr=ORDER_THR):
    from . import render as R, shots as SH
    FPS = _fps()
    P = os.path.abspath(P or os.path.expanduser("~/rm_selftest")); names = make_project(P, only)
    out = os.path.join(P, "work", "selftest"); os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):  # old strips / reports must not pass for this run's results
        if f.endswith((".jpg", ".txt", ".json")): os.remove(os.path.join(out, f))
    rep = _Report(out, dict(P=P, only=sorted(only) if only else None, thr=thr, switch_thr=switch_thr, budget=budget, strips=strips, fps=FPS,
                            order_every=order_every, order_thr=order_thr))
    def _killed(sig, _frm):
        rep.killed = signal.Signals(sig).name
        try: rep.write()
        finally: print(f"selftest: killed by {rep.killed} during '{rep.running}' - partial report: {os.path.join(out, 'report.txt')}", flush=True)
        sys.exit(128 + sig)
    signal.signal(signal.SIGTERM, _killed); signal.signal(signal.SIGINT, _killed)
    rep.running = "setup"; rep.write()
    R._G.clear(); probe = Probe(); R.setup(P); tl = R._G["tl"]
    for i, name in enumerate(names):
        rep.running = name; rep.write(); t0 = time.monotonic(); deadline = t0 + budget if budget else None
        s = dict(name=name, jumps=[], switches=[], order=[], order_max=None, errors=[], loco=[], strip=None, sec_measure=0.0, sec_strip=0.0, sec_order=0.0, frames=0)
        try:
            shot = SH.build(tl.shots[i], tl, R._G["cast"], R._G["env"]); s["frames"] = shot.f1 - shot.f0
            n_ = shot.f1 - shot.f0; samp = sorted({j for j in range(order_every // 2, n_, order_every)} | {n_ - 1}) if order_every else []
            LC_ = []; A = measure_shot(shot, R, probe, deadline=deadline, errors=s["errors"], keep_at=set(samp), loco=LC_); s["sec_measure"] = time.monotonic() - t0
            s["loco"] = [dict(frame=j, t=j / FPS, who=w, dx=dx) for j, w, dx in LC_]
            if samp:  # audit P1: the same frame drawn alone on a fresh shot must look the same as drawn in sequence
                t2 = time.monotonic()
                O = order_check(A, lambda: SH.build(tl.shots[i], tl, R._G["cast"], R._G["env"]), probe, samp, s["errors"], deadline)
                s["order_max"] = max((q[2] for q in O), default=0.0)
                s["order"] = [dict(frame=j, t=j / FPS, who=who, share=sh) for j, who, sh in O if sh > order_thr]
                s["sec_order"] = time.monotonic() - t2
            J = real_jumps(find_jumps(A, thr)); S = find_switches(A, switch_thr)
            s["jumps"] = [dict(frame=f, t=f / FPS, who=who, what=what, detail=det) for f, who, what, det in J]
            s["switches"] = [dict(frame=k, t=k / FPS, who=who, views=vv, share=sh, over=bool(bad)) for k, who, vv, sh, bad in S]
            failed = bool(J or s["errors"] or any(q[4] for q in S))
            if strips == "all" or (strips == "found" and failed):
                t1 = time.monotonic(); nb = sum(1 for q in S if q[4])
                s["strip"] = strip_sheet(shot, R, A, _events(shot), J, os.path.join(out, f"{i:02d}_{name}.jpg"),
                                         f"selftest {name}: {len(J)} jump(s), {nb}/{len(S)} switch(es) over {switch_thr:.0%}, strips 1/{FPS} s",
                                         switches=S, deadline=deadline, errors=s["errors"])
                s["sec_strip"] = time.monotonic() - t1
        except Exception as e:
            s["errors"].append(_err("scene", e))
        rep.scenes.append(s); rep.running = None; rep.write()
        nsw = sum(1 for q in s["switches"] if q["over"])
        print(f"{'FAIL' if rep.fails(s) else 'ok  '} {name}: {len(s['jumps'])} jump(s), {nsw}/{len(s['switches'])} switch(es) over {switch_thr:.0%}, "
              f"{len(s['order'])} order diff(s) (max {s['order_max'] or 0:.1%}), {len(s['errors'])} error(s)  [{time.monotonic() - t0:.0f}s]", flush=True)
        for q in s["jumps"]: print(f"   JUMP   frame {q['frame']:4d} t={q['t']:5.2f}s {q['who']}: {q['detail']}")
        for q in s["switches"]:
            if q["over"]: print(f"   SWITCH frame {q['frame']:4d} t={q['t']:5.2f}s {q['who']}: {q['views']} {q['share']:.1%}")
        if s["loco"]: print(f"   LOCO   {len(s['loco'])} frame(s) off the drawn body or knee backwards, max {max(q['dx'] for q in s['loco']):.1f} px")
        for q in s["order"][:5]: print(f"   ORDER  frame {q['frame']:4d} t={q['t']:5.2f}s {q['who']}: {q['share']:.1%}")
        for e in s["errors"]: print(f"   ERROR  {e['where']}: {e['error']}")
    bad = rep.write(final=True)
    print(f"selftest: {len(names)} scene(s), {bad} failure(s). Report: {os.path.join(out, 'report.txt')}", flush=True)
    return bad
