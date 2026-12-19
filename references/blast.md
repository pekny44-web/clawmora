# Blast (explosion) — `engine/blast.py` (9 Dec 2026)

Any set shot (wide, medium, closeup on a set) can carry one blast or a list:

```json
"blast": {"at": "word", "x": 1450, "dist": "mid"}
```

| key | meaning | default |
|---|---|---|
| `at` | cue word / fraction / "+s" | 0.5 s into the shot |
| `x`, `y` | ground point, set px | x 1152, y = set floor (else 1050) |
| `size_m` | fireball radius in metres (set px/m, engine/scale.py) | 1.5 mid, 6 far |
| `r` | radius in px (overrides size_m) | 280 px if the set has no px/m (plan says so) |
| `dist` | `mid` / `far` / `near` | mid |
| `layer` | `back` (behind figures) / `front` | back (near: always front) |
| `indoor` | sound tail of a room | guessed from the set |
| `debris`, `fire`, `mark`, `wisps` | chunks (count), fire, scorch mark, crater wisps | 10, true, true, true |
| `smoke_s`, `wind` | smoke life (s), drift (radii/s) | 3.6, 0.12 |
| `dist_m` / `delay` | far: sound delay (343 m/s) | 600 m |
| `side` | near: light through an opening, `left` / `right` | none (underground) |
| `ceiling`, `x0`, `x1`, `streams`, `grit`, `flicker` | near: where dust falls from and across, how much, bulbs flicker | set info `ceiling` (tunnel64 = roof) else frame top; whole width; 6; 70; true |
| `shake` | one short camera jolt (like the stamp) | false (INSTRUKCE Camera: no shake) |
| `seed` | variation | from the shot number |

**mid**: one full-frame flash (2 frames), starburst, fireball inside the smoke only briefly (soot over it from 0.22 s), shock ring on the ground, dust surge rolling out, smoke of ink-outlined two-tone puffs (first 0.15 s on ones, then on twos with a small boil), holes that grow until it falls apart, debris on real gravity with one bounce (rubble stays), scorch mark, thin wisps from the crater to the end of the shot. Warm glow lights the figures while the fire lives.
**far**: small flash and fire, a dark column that rises fast, slows and spreads (dusk/night darker), stays to the end of the shot. Put it where sky or horizon shows: it draws over the set, not behind buildings.
**near**: nothing of the blast is seen: bulbs flicker, haze, thin dust streams from the ceiling with small landing puffs, grit.

Sound (engine/audio.py): `blast` (open air), `blast_in` (room: early reflections), `blast_far` (no crack, delayed), `blast_near` (through earth, grit), `debris` (+0.55 s). They go on their own bus: loudest blast peak = voice peak (`BLAST_PEAK`), so other effects keep their level. A recorded file of the same name in the library wins.

`plan` CHECK lines: a figure within 1.6 radii of a mid blast (violence is implied only), no px/m, blast in the last 0.4 s of a shot.
Nothing changes in shots without the key (no `RM_*_OLD` switch needed).

## Flashes (gunfire as light only), 9 Dec
`"flashes": {"at": "word", "n": 4, "every": 0.3, "side": "left", "color": "#FF7A3A", "sfx": "<library sound>"}` - each flash is 2.5 frames of warm light washing in from one side (left / right / top) over the whole frame, spacing a little uneven. Nothing is drawn of a gun or a person. `"sound": false` on a blast = silent (dust trickling while digging).
