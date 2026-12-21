# Tom & Ella | Neutral tester assets

This replaces the previous commission. Apply only this patch on a clean branch from the private development repository at 81889703887ba93dfef36f71b90735a498619412. Do not stack with the earlier flat_kitchen patch. The local branch uses a selected-file snapshot. The two modified tracked files match upstream byte for byte before patching. The archive includes a git-format patch for git am. No push.

## Files
- engine/__init__.py loads engine/curtain_tom_ella.py after existing sets.
- engine/data/sets_scale.json records 320 px/m on flat_hall and warehouse.
- engine/tom_ella/__init__.py, hall.py, warehouse.py and props.py supply the set functions and eight independent icons.
- references/tom-ella-tester.md is this guide.

## Set coordinates

Both new sets use 1920 × 1080 design framing, overscan x −900 to 2820, y −600 to 1680 (3720 × 2280 px painted area, equivalent to 11.625 × 7.125 m at plane scale). The camera covers 6 × 3.375 m. Floor y 1050. Sizes below describe design geometry before outlines.

- flat_hall — empty time=night door=half or empty time=day door=closed. The door opening is 352 × 656 px (1.10 × 2.05 m). Half-open clearance about 192 px (0.60 m). Threshold centre (1222,940), foreground (1222,1050). For a 1.86 m reference, Ella at 74% is 1.3764 m or 440.45 px. Her head at the threshold is at y 499.55, leaving 215.55 px above it. Use the existing divka_ref scale conventions. Width and poses were not tested with an actor.
- warehouse — empty time=day. Side-on storage racks with bays 594 px wide, uprights 955 px high (1.856 × 2.984 m). Shelves at y 370, 678, 986. Centre door x 960, 320 × 656 px (1 × 2.05 m). No lettering. Foreground staging at (960,1050).
- kitchen — reuse the original. The engine converts time=morning to day and dress_kitchen draws a warm window shaft. Keep the same seed, view, framing, kettle and dressing. Floor y 1066. Native kitchen proportions are unchanged. The fridge is a foreground prop in front of the right-hand cabinets.

## Icons at explicit scale *1

| ID | Width × height in px | Width × height in m | Anchor |
|---|---|---|---|
| te_fridge | 192 × 592 | 0.600 × 1.850 | bottom centre |
| te_drawing_robot, te_drawing_bubble, te_drawing_family | 68 × 95 | 0.213 × 0.297 | paper top centre, excluding round magnet |
| te_pancakes | 92 × 41 | 0.288 × 0.128 | bottom centre |
| te_cereal | 64 × 96 | 0.200 × 0.300 | bottom centre |
| te_plug_in, te_plug_out | 177 × 111 | 0.553 × 0.347 | left edge at supporting surface |

Cable dimensions describe its projected envelope including the fixed outlet. The appliance end is at (0,−7) and the socket centre at (+160,−94). Both states share the same socket. The fridge pin at (+12,−435) takes a drawing as a second prop. Keep the fridge first in prop order. The speech bubble is empty.

Example kitchen recipe

```
empty time=morning prop="te_fridge@1747,1066*1;te_drawing_family@1759,631*1;te_cereal@390,784*1;te_pancakes@702,784*1;te_plug_out@1416,759*1"
```

For the night view use time=night, te_drawing_robot and te_plug_in. Use the same coordinates.

## Verification

Run the included proof.py from the patched checkout root. It calls registered SETS and draw_prop, checks the metric registry, opening height and width and unclipped transparent icons. The six PNGs show native set and prop drawings with kit.night applied to night views. The proof uses no cast, shot compiler, episode approvals or final film grading. No changes to characters, rigs, kitchen or locks.

## Claude's fixes, 19 Dec 2026 (his "Všechno oprav", "Aby všechno pasovalo, dokonale")

Checked on full-size stills with rulers (tester/episodes/tom-ella/final_check.jpg). Official selftest 29/0; the child scenes
char_child_chain, char_child_turn, char_child_pair, char_ref_divka, char_ref_family, char_child_carry_walk, char_child_carry 7/0.

- A child no longer reads as a shrunk adult (engine/body.py LEG_K, engine/charfmt.py):
  - legs: thigh + shank x CHILD_LEG_K .90 while a figure with "age": "child" is posed (cast "leg_k" overrides); the pelvis
    still lands where the feet touch the floor, so walk, sit and turn need nothing else. `RM_CHILDLEG_OLD=1` = adult legs.
  - neck: the head sits CHILD_NECK_DY (22 units at head_k 1.6) lower. `RM_CHILDNECK_OLD=1` = as before.
  - eyes: a near-round oval (x .82, as tall as before) with a pupil x(1 + 1.2 (head_k - 1)); the six-point eye grown x1.96
    read as spectacles. `RM_CHILDEYE_OLD=1` = the old eye.
  - Ella's cast: `divka_ref`, head_k 1.6, char_width 1.08, face_id `ella` (engine/data/faces.json: rounder lower face,
    short chin, small nose, no lid, no lines). Height comes from the scale cell: Ella 1.22 m = 390 px (a 7-year-old).
- Pyjamas: char `divka_pyzamo` (= divka_ref without the skirt) + coat `pyzamo` (light blue top over the hips, buttons,
  trousers in the cast "legs" colour). An outfit is its own cast id (`ella_pj`): the act cell and the scale cell name it.
- `feet=y` in any single-figure recipe: the feet on that floor line at the set's own scale (the hall threshold y 940),
  unlike ground= (perspective). `RM_FEETY_OLD=1` = key ignored.
- A seated figure (`sit … seated=1`) keeps `emotion=` without rise= (it was dropped silently). `RM_SEATEMO_OLD=1` = dropped.
- `flat_kitchen` (engine/tom_ella/kitchen.py): the engine kitchen at 320 px/m (sets_scale.json). The kitchen plate is
  drawn at ~278 px/m with a 0.65 m kettle and 17 cm apples; here the kettle is x.4 (0.26 m), the fruit x.5
  (look.dress_kitchen key `fruit_k`, default 1.0 = unchanged), no steam unless `steam=1`. `kitchen` itself is unchanged.
  Seat y 930 = 0.42 m. time=night / time=morning on the same layout.
- New props (320 px/m, anchor bottom centre): `te_table` (1.10 x 0.75 m, side view), `te_chair_r` / `te_chair_l`
  (seat 0.42 m, back 0.90 m; _r = the sitter faces right), `te_laptop_l` / `te_laptop_r` (side view, 0.33 m base, screen
  glow toward the sitter), `te_laptop_l_dark`, `te_laptop_closed`. The engine's `laptop` icon is a front view ~3x life size.
- flat_hall: the school bag 0.33 x 0.39 m (was 0.55 x 0.64 m). `RM_TEHALLBAG_OLD=1` = Astra's bag.

Example rows (tester/episodes/tom-ella):
```
sit tom seated=1 x=860 look=1035,760 poses=think emotion=tired time=night prop="te_chair_r@860,1066*1;te_table@1150,1066*1;te_laptop_l@1035,826*1;te_fridge@1747,1066*1;te_drawing_robot@1759,631*1"
works ella_pj x=1230 poses=hold look=300,700 feet=940 emotion=sad time=night door=half
```
Limits: mocap clips (engine/bvh.py) still give a child adult-length legs; a sitting child on an adult chair keeps the
feet on the floor only if they reach (the IK clamps otherwise).

## 19 Dec 2026, from the OpenClaw agent's LACK list (act 1 fix round, tester/episodes/tom-ella/AGENT-LOG.md)
- `te_laptop_bar<pct>` (0-100), `te_laptop_bar<pct>_saved` (finished steps checked, green), `te_laptop_bar<pct>_err`
  (bar and the current step red): props.ic_laptop front view with the six-step bar, the percent and step numbers on a
  dark screen. Centre-anchored like `laptop` (not in GROUND). A cue word swaps icons:
  `prop="te_laptop_bar38@780,800*0.33; te_laptop_bar41@780,800@Forty-one*0.33"`. `RM_TEBAR_OLD=1` = not registered.
  Proof: tester/openclaw/evidence/2026-12-19_te_laptop_bar_icons.png.
- flat_kitchen `lamp=off` (+ optional `screen_x=` / `screen_y=`): only the window's moonlight stays; the laptop adds a
  cool pool and glow at screen_x/y. `RM_TELAMP_OLD=1` = keys ignored, the lamp always on.
  Proof: tester/openclaw/evidence/2026-12-19_lamp_off_and_bar41_rows1-2.jpg (rows 1-2, /tmp copy).
- Pose verb `codes` = hands on the table top (pose `table`), for a seated coder. `types` stays the Mixamo typewriter
  clip (standing). Finger motion on the keys is not drawn (LACK). `RM_TEVERBS_OLD=1` = `codes` unknown.
- A seated close-up is the `close` recipe (row 4 of act 1: `close tom look=... poses=think`); `sit` frames wide /
  mlong / medium only. No engine change.

## 19 Dec 2026 evening, from the agent's whole-film fix round (LACK rows 18, 40, 47)
- `te_sleeper_tom` / `te_sleeper_tom_r` (head left / right): art_props2.draw_sleeper as a prop, breathing under a blanket.
  Native 100 px per metre, so the prop scale = set px/m / 100 (bedroom `*3.7`); x,y = middle of the body on the mattress
  top (bedroom bed: x 1400, y 860). Centre-anchored. `RM_TESLEEP_OLD=1` = not registered.
- Scale: `home` 495 px/m (measured at the sofa plane: seat top y 822 = 0.45 m), `bedroom` 370 px/m (mattress top y 830
  = 0.55 m), in engine/data/sets_scale.json. At 495 px/m a seated Tom on the sofa is about medium size: mlong is not
  reachable at zoom 1. `RM_TESCALE_OLD=1` = both values ignored.
- `sit a,b [seated=1] x=.. x2=..`: a second seated figure, turned 3/4 toward the first. A chair for the second figure is a
  prop (te_chair_l / te_chair_r). `RM_SIT2_OLD=1` = only the first figure.
- Proof: tester/openclaw/evidence/2026-12-19_sit2_home_scale_rows18-47.jpg (rows 18 and 47 on a /tmp copy);
  the sleeper on row 40 checked on a still of the same copy.
