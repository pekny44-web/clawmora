# OVLADANI: engine control sheet (11 Dec 2026)

Everyday control; read this instead of the long docs. Rules: comradeyou/B-KANAL.md, comradeyou/A-OBRAZ.md. Numbers: comradeyou/gates.json. Run from the repo root: `python3 -m engine <cmd> P` (P = comradeyou/episodes/<slug>). A gate refusal exits 3 and says what is missing; `python3 -m engine status P` gives the next allowed action. `RM_GATE_OLD=1` only on scratch projects.
Drafted by Fable (docs/fable/FABLE-POKRYTI-OVLADANI-2026-12-11.md), every command and key checked against engine/__main__.py, recipes.py, shots.py, camx.py, bvh.py, gate.py, gates.json.

## Commands in episode order
| Step | Command | Read only this |
|---|---|---|
| any | `status P` | stage, next action |
| 2 | `lint-script P` | errors (rest: script-check.md) |
| 3 | `python3 scripts/vo_kokoro.py P`; `align P` | the `aligned ... matched=` line |
| A2 | `approve P G2 --quote "<his words>"` | |
| 4 | `sentences P` | once, for the `sents` column |
| 4 | `lint-shots P` | errors |
| 4 | cast in story.json, `build P` | ERROR / LACK lines and the `gcheck:` line (0 ERRORs) = the lacks list |
| 4 | `build P --keys <IDs>` | `gcheck:` line; keys.json is never typed |
| 4 | `stills P --keys --rulers` | sheets in P/work/keys/work/ |
| 4 | `animatic P --keys --mix` | out/pilot.mp4 (pilot ≤ 45 s, gates.json `pilot`) |
| A3 | `approve P G3 --quote "…"` | also pins the engine |
| 5 | `plan P` (also gcheck) | filter below |
| 5 | `stills P --rulers [--shots 3,8]` | sheets in P/work/ |
| 5 | `animatic P`; `report P` | ERROR / WARN rows of animatic-check.md |
| 5 | `jumps P` | must be 0 |
| 5 | official selftest (below), never on an episode | failures in report.txt |
| 5 | `render P --res 720`; `audio P`; `final P --res 720`; `report P --video <copy>` | only the `_vo<sha>_` copy goes to him |
| A4 | `approve P G4 --quote "…"` | |
| 6 | `render P`; `final P`; `check P`; `report P --delivery`; `approve P G5 --quote "…"`; `bash scripts/backup.sh P` | |

Fixing shots: `render P --shots 12,13` (story indices, row ID − 1). Hearing the mix: `listen P --from S --to S`.
Official selftest: `PYTHONHASHSEED=0 python3 -m engine selftest /tmp/st --official --strips none` (scenes from `selftest-baseline.json`, ~6 min, background).

## Keeping output short
- `plan P --quiet`: blocking lines in full, one count per other prefix, full text in `P/work/plan.txt` (grep that). Old filter: `plan P 2>&1 | grep -E "^(ERROR|WARNING|CHECK|SCALE|COMPOSE|EDIT|GRAMMAR|LINT: ERROR|quality)"`. Shot table: `grep "^#"`. PERIOD list (before A3 only): `grep "^PERIOD"`.
- Grammar and coverage detail: P/work/grammar.json, not the terminal.
- `render`, `animatic`, selftest: in the background, `> P/work/x.log 2>&1`, then `tail -n 1`.
- `report`: `grep -E "WARN|ERROR" P/animatic-check.md`.
- `mocap-find "<words>" | head -8` (prints up to 40).
- `build P | tail -n 2`; skip `--dry` (prints the shots as JSON).
- `report` on an episode rewrites animatic-check.md: test on a copy in /tmp.

## Stills while building (14 Dec, b59 windows 4–5)
- Before G3 the engine refuses `stills --shots` on the episode: make stills on a /tmp copy with `RM_GATE_OLD=1`.
- `--shots` takes story indices (row ID − 1).
- Per-row check = full `build` on the copy + `stills --shots <idx> --fracs`. `build --keys` stills run on pilot time, so cues and text cannot be judged there.
- Check a prop icon on a still before a period scene (`news`, `phone` draw modern things); a `*s` prop floats unless it sits on a drawn surface; a sheet "in a pocket" is not drawable yet. sub62 sets: a standing figure in medium loses its head; use mlong or close.
- A SCENE `scale` cell needs metres and px. A `works` camera stops at the plate edge and its frame foreground can hide an edge prop; a pov `looks=` reaches it.

## Movement vocabulary
Shot-list recipe column first; what recipes lack goes on the lacks list (never story.json by hand: `build` rewrites recipe rows).

Recipes (full list: docstring of engine/recipes.py):
- `act <id>[,<id2>[,<id3>]] [clip=cmu:<n>|mixamo:<Name> from= to=] [clip2= from2= to2=] [clip3= gap3= holding3=none] (references/t78.md "Window 8") [loop=1] [hit=<s>] [inplace=1] [holding=] [hand=r|l] [hands=fist] [turn=0] [depth=0]`: a library mocap clip drives the figure. First choice when someone argues, explains, reacts or moves; without clip= the act verb's vetted clip, several clip verbs = segments. Find clips: `python3 -m engine mocap-find "angry gestures"`. `loop=1` = walks or runs on. `hit=` = the clip second that lands on the cue word (the table gives it for its verbs). New clips and verbs: references/mocap-verbs.md.
- `works <id> holding= poses=`: lone figure, a pose on every cue (a pose verb of the act cell gives it).
- `walk_in <id> from=left|right to=`; `across <ids> [ground=<y>] [hide=<id> hx=]`: entrances and crossings (ground = a farther line, hide = one lies still in front; 12 Dec).
- `deal <a>,<b> hand=<icon> [give=N] [poses=explain,b:reach_l]`: a hands the object to b on cue N (give=0 = a keeps it).
- `sit <id> to=` (`seated=1` = seated from the cut; with `poses=` a beat on each cue, 16 Dec; `at_desk=1` on bunker_hall = at the duty desk on its platform, references/p83.md); `close <id> poses=` (side, turn, third from the framing cell; cell ots = his back over the shoulder, cell pov = no figure, `looks="x,y; x,y"` one per cue); `pair <a>,<b> type=give|hands|hug|shoulder`; `file title= lines= strike= verdict= counter= order=`.
- `empty pops="icon@x,y; ..."`: no figure, a prop on each cue (12 Dec); `map center= span= names="country:CSSR; text:X@lon/lat" move= zoom="FRG:600"`: paper_map, a layer per cue (12 Dec, references/border53.md).
- Text over the scene (13 Dec, engine/ontext.py): optional column `text` after `recipe`, items split by `;`, the status / role line after ` / ` (never `|`, it splits the table): `place Berlin 1961` (top right, from the cut), `name Pavel Kral / courier` (bottom left, first appearance), `num 592 m / water rose @"592"` (callout on the empty side, ≤3 words + ≤6-word status), `line THE ICE SPLIT @"split"` (verdict bar ≤5 words). num and line need their cue word; the text appears 0.2 s before the word and stays 5 s; cut short by the cut it carries into the next shot only when that shot is on the same set (16 Dec, `RM_CARRYSET_OLD=1` = any set), so put the cue where the text gets 2 s in its own shot. ≤2 items, one num, never name + line in one row (lint-shots). `-` = none. `RM_TEXT_OLD=1` = column ignored.
- Sound column (14. 12., engine/soundcol.py): optional column `sound` after `text`, items split by `;`: `sfx sonar_ping @"word"` (`@+1.2` = seconds in; `x5` = a burst 0.45 s apart), `amb sub_silent+ocean` (replaces the set's place sound; `amb none` = none), `music drop|stop|swell @"word"` (no cue = the cut). `-` = none (set default). Every recorded file needs its credits.md line. lint-shots checks the cue words. `RM_SOUNDCOL_OLD=1` = column ignored.
- Cut column (18 Dec, engine/cutcol.py): optional column `cut` = the transition INTO this row, drawn by the engine inside the shot (render.py `trans`): `dissolve` (14 frames), `slow` (36, a jump in time), `dip` (10 + 10 via black), `-` = the engine's own (hard cut, whip on a change of place; a whip is dropped where a transition is). Needs a voice pause between the two rows' sentences of at least 0.47 / 1.2 / 0.33 s (lint-shots). `RM_CUTCOL_OLD=1` = column ignored. Columns after `recipe` are read by their header name, in any order.
- Overlay column (18 Dec, engine/overcol.py): optional column `over` after `sound`, one item: `chart TITLE = label value F#, label value F# @"word"` (values from FACT rows of fakta.md), `pill 00:15 · 26 SEP 1983 @"word"` (<= 4 words), `inset <row> crop=x,y [frame=s] @"word"` (another row's shot small, a mini map); `hold=` 2-8 s, `at=` only to fix a corner (normally chosen from the framing, alternating). Drawn by OpenFilm only (film.sh), not in the animatic. `-` = none. `RM_OVER_OLD=1` = column ignored. references/openfilm.md.
- Silent closing lines (14 Dec, b59): a last row with sents `-` and the recipe `card lines="LINE ONE; LINE TWO" [hold=5] [gap=1.2] [size=84] [dim=0.5]` plus the set's own options: world `SCENE` with a set = white Oswald lines fade in over that silent scene, dimmed (INSTRUKCE allows no text-only card: report refuses world `CARD` at `shots.card_pct_max` 0); `plan` checks the reading time. `RM_CARDROW_OLD=1` = such a row is a lint error, as before.
- Eye line and hands (15 Dec, his "Ano" 18:40): a lone figure (`works`, `close`, `sit`, `act`; not ots / pov) needs `look=<x>[,<y>]` = the set x of the drawn person or thing he looks at, or `look=camera` (the only way a `front` cell passes); build refuses a face pointing away from it. `works` / `close` need `poses=`, `holding=` or a drawing act verb, never stand alone (lint-shots; `RM_LIFE_OLD=1` = off, `RM_LOOK_OLD=1` = key ignored). Asymmetric poses: `tell`, `argue`, `plead`, `recoil` (`_r` / `_l` as reach; act verbs tells, explains to, argues, pleads, recoils), `phone` (handset at the ear); `RM_LIFEPOSE_OLD=1` = gone.
- Any recipe: `shake=word,word` = a camera jolt on those cue words (references/sub62.md "A4 fix round").
- Any row: `prop=icon@x` (or `icon@x,y@cue`: acts on that cue word), `time=`. Heights come from the scale cell, third and face from the framing cell (`x=` only a starting place, `face=` and `m=` ignored), movement from the act verbs (engine/data/verbs.json).

story.json keys:
- Mocap on a character: `"mocap": {"clip": "cmu:18_10", "from": 8, "to": 15, "loop": true, "at": "<cue>", "hand": "r"}`.
- Acts: `"acts": [{"do": "walk", "to": 900, "at": "<cue>"}]`; do = walk, sit, stand, wait, coat_off, stoke, mail, pour.
- Door or shaft: `"pass": {"at": "<cue>", "kind": "door"|"shaft", "dir": "in"|"out"}`.
- Interactions, shot level: `"interact": [{"type": "give", "a": "<id>", "b": "<id>", "at": "<cue>", "prop": "<icon>"}]`; types give, hug, shoulder, hands, look, approach.
- Poses: beat `{"at": "<cue>", "pose": "think"}`. Common: think, explain, point, hold, reach_r, reach_l, lean, lean_l, idle, stressed, head_in_hands, facepalm, shrug, arms_crossed; `{"flinch": true}`. All: `kit.POSES`.
- Camera: `"cam": {"move": "push"}`; moves push, pull, pan_left, pan_right, rise, sink, push_face, pull_face, slow, push_soft. Or `"cam": {"keys": [{"at": "<cue>", "zoom": 1.3, "focus": "<id>"}]}`. `handheld`: `plan` warns unless the shot has `"mode": "fear"|"pov"|"chaos"|"dream"`. Big moves (vertigo, push_face / pull_face, keys ≥ 25 % in < 1.5 s): 3 per period episode.

Cues are words from the shot's own sentences.

## Coverage
`plan` prints `GRAMMAR: coverage …`: what the story writes against what the engine has. A "never:" item is a prompt only where a row gives a reason (a hand-over in the script → `deal hand=`). Never forced. Below a per-format floor (gates.json `grammar.coverage`) it prints `GRAMMAR: C<n> …: rows … give a reason` or `no row gives a reason`; `report` WARN: fix the row (A-OBRAZ §7).

## Look only when needed
- story.json keys: references/story-format.md; figures: char-format.md, adult-rig.md.
- Gates and refusals: references/gates.md.
- Camera: references/camera.md. FILE sheets: file-mode.md.
- What exists (sets, icons, vehicles) and `RM_*_OLD` switches: STAV-ENGINE.md.
- Install: STAV-ENGINE.md, first table.
