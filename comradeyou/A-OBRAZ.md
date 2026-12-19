# ComradeYou A: the picture (ReachMora)
v1, 17 Dec 2026. Replaces INSTRUKCE "Visual system", POSTUP windows 4–9 and cy-direct.
Tags: (F#) VYZKUM finding · (kept) v27 rule kept after a fault seen on real frames · (safety) · (tool) engine limit, STAV-ENGINE · (taste) the owner's choice · (craft) untested.
Syntax: references/OVLADANI.md. Movement: cy-grammar. Words, sound rules, OpenFilm: B-KANAL.md.

## 1. Load
Every picture window loads OKNO.md, notes.md, this file, B §9, cy-grammar, OVLADANI, its act's rows of obraz.md, `engine sentences` and timing.json. fakta.md only by grep for one name, date, form or stamp. Never brief.md, chain.md or another episode. The words are locked; a script problem is one line in notes.md. (kept)

## 2. What the picture is for
1. Show the hidden mechanism with the whole vocabulary. Each act uses at least three different kinds from STAV-ENGINE "Druhy záběrů" beside its scenes (map, chart, counter, meter, versus, split, progress, clock, file_doc …), never the same kind twice in a row; each mechanism picture returns in another kind or with a new layer. OpenFilm overlays (a chart or a mini map in a corner over a live scene, a time pill) count as kinds. (F2, F13; craft, untested; his yes 18 Dec)
2. Show the real case as acts. Every sentence gets a drawn scene: who, where, doing what. With the sound off, the case can still be followed. (kept)
3. Keep the promise. The thumbnail's image appears in the first 15 s. (F11, F12)

## 3. One still at a time
Make one still, open it, look at it at phone size, then write the next row. (kept)
A still is done when, without the voice, it shows who (told apart), where (a place, not a backdrop) and doing what the sentence says, with every named thing drawn. If it needs a caption to be understood, it is not done.
When drawing is hard: try another recipe, size or set; grep STAV-ENGINE and references/. After three tries, write the sentence under Lacks in OKNO.md and go on. Engine work is its own window, on the owner's word. (kept)

## 4. Window 4: places, people, cold open
1. `status`, `sentences`. Header of shotlist.md, ≤10 lines: first impression in one sentence; the mechanism pictures and where they return; one light key per act, neighbours different; sound signature.
2. Places, one line each: place, sentence ranges, time, weather, who is there. Existing sets first. (tool)
3. A new or redrawn set is measured before it is drawn: references marked FACT or estimate; body measures in set px (320 px/m, floor 1050); a line sketch to the owner; only then the drawing, behind its own `RM_<SET>_OLD` switch. (kept: cockpit78)
4. Cast in story.json. Each main person has an own silhouette, colour, held thing and `face_id`. (kept)
5. One still per place with `--rulers`. Fix until it reads as lived in: depth, and people at true scale against the door.
6. Rows, stills and motion for the cold open (§5).
7. The thumbnail image as one 1080p still, without words. (F11)
8. Pilot = the cold open through OpenFilm, with sound (B §8), within gates.json `pilot`. To the owner: place sheet, pilot, thumbnail still, weakest spot first. This is A4.

## 5. Act windows, one act each
Per sentence, or two or three sentences that are one action:
1. Take the sentence's obraz.md row. Do not remake it.
2. Write the shot row (columns and recipes: OVLADANI). `act` says who does what on which `@"word"`; `scale` is in metres; `recipe` is required; `text` carries only what the drawing cannot say; `sound` carries the cues.
3. `build`; read ERROR, LACK and the gcheck line; `stills --rulers` for that row; look.
4. Done by §3? Different from the last two stills in size or side? Person legible, held thing readable?
5. Not done: fix it now. Done: next sentence.

When the act's stills are done, add motion by cy-grammar: a checked clip for the verb, walk-ins at the cut, hand-overs with `deal`, contact on the cue word. Look at a strip of every moved shot for frozen figures, sliding feet, a head over the edge, a held thing that vanishes. A verb with no checked clip: pick another documented act, or log a Lack. (kept; tool)

End of window: `lint-shots` 0 errors, gcheck 0. Send the act sheet with the three weakest tiles named. No stop; the owner's notes are fixed in the next window. (craft: A4 approved the look)

## 6. Rules for every shot
- Drawn scene is the default. Flat comic look, even dark outlines, bright palette; period truth from objects, clothes, vehicles and buildings. (taste; F13: no evidence either way)
- Weather or air in every shot. Each act has its own light. (kept)
- People act with hands and props. They face 3/4 toward what they look at (`look=`), never into the lens at nothing. Hands never hang. (kept)
- A named thing is drawn. If the voice says dog, tower or reactor, it is in the picture. A label never stands in for a drawing. (kept)
- Real people: the figure is an illustration, never a likeness, never a copied photo face. The first appearance carries `name` with the real name and role. An unnamed person carries the role only. (F3; safety)
- Facts ride on the scene as `text`: `place` and year, `name`, `num` with its status, `line`. At most two items, about five words, never over a face. Fonts: Special Elite and Oswald; Special Elite has no Cyrillic. (kept; tool)
- Paper only for a real document or a number the scene cannot carry, first as an object in the scene. Full-screen paper: never twice in a row, never in the cold open or the decisive scene, never opening blank. Every date, form name and stamp on paper has a fakta.md row. (kept)
- Maps: a pin with place and date, a route, a split; real borders for the year. (kept; F2)
- Camera mostly locked. A slow push-in only for tension. (kept)
- Cuts: hard cut by default (the engine whips on a change of place). A transition only where the row's `cut` cell asks for one, in a voice pause: `dissolve`, `slow` for a jump in time, `dip` (OVLADANI). (taste; his "2" 18 Dec 22:05, replaces "Crossfade by default, hard cut for shock")
- No burned-in subtitles, no black screens, no text-only cards. (kept)
- Safety (B §9) on every frame: no blood, wounds or bodies; aftermath on places and things; no insignia on uniforms or vehicles; no child in a danger shot; nothing cute or toy-like. (safety)
- The film ends on one What Happened Next sheet, ≤12 s, no voice: real names, documented fates. (taste)
- One object passing from hand to hand only when the real case has one. (taste; F3)

## 7. Picture checks in the assembly window
1. `plan --quiet`: no open ERROR; SCALE lines fixed, or accepted with a reason.
2. `report` 0 errors, `jumps` 0. An error you believe is wrong goes to the owner with the frame.
3. After the OpenFilm render: `film look --full` clean, then a frame walk: one frame every 2 s on contact sheets, read in order. Log `tc | seen | fix` wherever the case is unreadable, nothing moves, the picture repeats, or a spoken number, name or place is not on screen. (kept: Hranice, 13 Dec)
4. When the checks reach 0, stop tuning them. The frame walk decides. (kept)
