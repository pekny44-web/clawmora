# sub62: B-59 sets (13 Dec 2026, his "Zatím můžeš tady" 23:13)

`engine/curtain_sub62.py`, 320 px/m, floor y 1050 (sets_scale.json). New names only; nothing old changes, so no `RM_*_OLD` switch.
Options ride on the recipe as `key=value` (recipes pass leftover keys to the shot spec, the set reads them).

| set | what | options |
|---|---|---|
| sonar62 | sonar room: console, scope, headphones on a hook, stool, battery gauge on the wall, bulkhead door left | `light=amber\|red\|green\|white`, `needle=0..1` (default .12), `haze` |
| control62 | control room: periscope column, chart table 0.9 m, depth gauges, valve wheels, ladder to the hatch right | `light`, `hatch_light=1` |
| radio62 | radio room: two receiver racks, log desk, headset, stool | `light` |
| diesel62 | two diesel blocks, coolers with salt crust, steam | `light` |
| crew62 | three-high bunks, CO2 gauge right | `light`, `co2=0..1` (default .85) |
| torpedo62 | bow: four round tube doors, a torpedo on its rack (plain band, no markings) | `light`, `doors_open=1` |
| shaft62 | the tower stairway: vertical ladder, open hatch above, white light down | – |
| sea62 | outside: `mode=deep` (boat in the water, three destroyers above, `charges=n`), `mode=surface` (night, searchlight, `planes=n`), `mode=dawn` (`dive=0..1`) | as listed |
| tower62 | bridge on the conning tower at night: railing 1.0 m, periscope standards, destroyer with searchlight | `planes=n`, `beam=0` |
| usbridge62 | bridge of a US destroyer: windows over the sea, red lamps, chart table 0.95 m, telegraph, signal lamp | – |
| office62 | Moscow office 1962: desk 0.75 m, green lamp, telephone, wall map, window, safe (no monitor, unlike `office`) | `time` |

Checked: place stills of all 11 on a scratch copy of b59 (13 Dec), official selftest. Lacks: a figure on the ladder (climbs needs `act clip=`), props headphones on the head, signal lamp in hand, echo sounder.

## A4 fix round (14 Dec 2026, his notes 10:34 and 10:38, b59 window 8)
- **Floor**: the 11 sets are registered in `look.FLOORS` at y 1050. Before, a wide shot stood its figures on the default 1010, 12 cm above the drawn floor ("postavy chodí trochu nad podlahou"). `RM_SUB62FLOOR_OLD=1` = 1010.
- **Lighter sea** ("moře trochu míň tmavé, ať tam jsou vidět ty lodě"): sea62 deep / surface and tower62 have a lighter sky, water and ambient; in deep mode each destroyer also shows its keel, rudder and screws under the waterline. `RM_SUB62SEA_OLD=1` = the dark colours, no keels.
- sea62 option `ships=0` (deep): no fixed destroyers; moving ones come as cue props.
- New props (all `icon@x,y@word*s`, drawn after the light mask):

| icon | what | lasts |
|---|---|---|
| `keel_pass`, `keel_pass_l` | a destroyer seen from under the surface, moving right / left the whole shot (~34 units/s), screw wash behind; origin = the waterline (deep: y 170), at x on the cue word; with `ships=0` | whole shot |
| `ship_pass` | a destroyer sliding past on the night surface, bow left, lit windows, bow wave (~70 units/s x `*s`); `*1` = 550 units long | whole shot |
| `plane_pass` | a patrol plane crossing low from the left with a landing light; passes x,y 0.55 s after the word; `*1` = wingspan ~570 units (use it with `planes=0`) | 1.9 s |
| `sweat_drop` | a drop falls onto paper and leaves a wet spot; origin = where it lands | to the cut |
| `dot_sheet`, `dot_sheet1` | Dima's sheet on the desk with two rows / one row of five dots (not a cue prop: there from the cut; origin = its near edge) | – |

- `ship_pass` and the `keel_pass` pair are in `props.MOVING`: gcheck B6 counts them as motion for the whole shot (`RM_MOVINGPROP_OLD=1` = not counted).
- `pair type=shoulder` on rm-char figures uses the low arm (the high pose was a straight arm raised over the partner's head, read as a salute: b59 rows 47, 79), and when nobody walks one beat carries face and pose (the arm jumped in one frame). `RM_SHOULDERCHAR_OLD=1` = as before. With `gap=0.66` the two stand close enough that nobody walks (no profile drawing switch).
- Telnyashka stripes leave the neck, its V opening and the lapels skin / cloth (his 15:29 "proužky i přes krk"; engine/charfmt.py, `RM_STRIPENECK_OLD=1` = stripes over everything).
- Sound: `cannon_burst` (engine/sound_sub62.py) = an aircraft cannon burst over water, 9 rounds, 1.6 s (his 15:29 "přelet stíhaček zvukový efekt střelby").
- Any recipe: `shake=word,word` = the camera jolts on those cue words (a blast felt in the hull; engine/shots.py, `RM_SHAKEKEY_OLD=1` = ignored).

Checked on stills of b59 rows 1, 3, 7, 9, 15, 29, 33, 40, 42, 43, 48, 54, 64, 71, 82, 90, 93, 100 (scratch copy) and the official selftest.

## Sound (14 Dec 2026, his "A" 07:18, b59 window 6)
`engine/sound_sub62.py`: engine-made sounds (no licence line needed); a recorded file of the same name in the library wins.
- Effects (`sfx` in the `sound` column): `sonar_ping`, `hull_groan`, `charge_near`, `charge_far` (a depth charge heard from inside / far), `pencil_tap`, `lamp_shutter` (one clack; a burst = `x5`), `dive_klaxon`, `jet_low`.
- Ambience: `sub_hum`, `sub_silent`, `underwater`, `ship_hum`.
- Default place sound when a row names none: sonar62 / crew62 / torpedo62 `sub_silent`; control62 / radio62 / diesel62 `sub_hum`; shaft62 `sub_hum` + ocean; sea62 deep `underwater`, surface / dawn ocean + wind; tower62 ocean + wind; usbridge62 `ship_hum` + ocean; office62 room + clock. `RM_SUB62SND_OLD=1` = the generic room tone, as before.

## Cue props (14 Dec 2026, his note 07:47 "efekty o výbuchu vypadají spíš jak ohňostroj než exploze", b59 window 7)
`engine/curtain_sub62.py`, new names only (the old `spark` is unchanged). Each acts on its cue word: `prop="icon@x,y@word*s"` (`*s` = size, 1 = as described). No drop shadow. They are drawn in `Shot.over`, after the set's light mask (`props.LIT_OVER`, engine/shots.py `_lit_over`), so white stays white at night and under water; `RM_PROPOVER_OLD=1` = in the world like every other prop (dimmed to the ambient colour).

| icon | what | lasts |
|---|---|---|
| `charge_burst` | a depth charge under water: white pressure flash, shock ring, a white boiling cloud that lifts and thins, bubbles (they rise ~180 units: place it that far under the surface). No fire, rays or embers. `*1` a small signalling charge, `*2.2` a big one by the hull | 3.4 s |
| `lamp_blink` | a signal lamp working its shutter: short, short, long | 1.15 s |
| `glare` | a light that comes on and stays (searchlight, ship's light, hatch) | to the cut |
| `tracer` | six bright dashes crossing fast from the left | 1.3 s |
| `spray` | white water thrown up from a waterline: a low foam mound and drops that fall back | 1.5 s |
| `spray_down` | spray falling from above in a sheet ~600 units wide (origin = top middle) | 1.4 s |
| `flare` | a parachute flare: blooms, hangs, sinks slowly with a smoke trail | to the cut |
| `ping_ring` | a sound signal in the water: three arcs opening upward | 1.5 s |

Checked on strips of b59 rows 1, 6, 10, 29, 33, 43, 60, 61, 64, 65, 73, 75, 77, 78, 84, 87, 90, 91, 93, 95 (scratch copy) and the official selftest. Lacks: a ship or plane that moves across the shot (they are part of the set); the boat does not rock when a charge goes off.
