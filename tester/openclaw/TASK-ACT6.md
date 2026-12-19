# Task for the OpenClaw director agent: Tom & Ella, act 6 (sentences 69-85)

Your repo copy is /sandbox/reachmora; cd there in every exec call. You may write ONLY
tester/episodes/tom-ella/shotlist.md (append rows after row 36; do not change rows 1-36, the header or Places) and
tester/episodes/tom-ella/AGENT-LOG.md (append a section "## Act 6"). Do not edit the engine or any other file.
If the engine cannot do something, write a LACK line (what, which file) instead of a workaround.

## Read (only these; you have not seen them in this session)
1. comradeyou/episodes/petrov83/shotlist.md rows 1-13: the standard for columns and cell style.
2. references/OVLADANI.md sections "Movement vocabulary" and "Stills while building".
3. comradeyou/A-OBRAZ.md sections 5 and 6; .claude/skills/cy-grammar/SKILL.md.
4. references/tom-ella-tester.md, all of it: it lists the props and the keys added on 19 Dec (te_laptop_bar icons,
   flat_kitchen lamp=off with screen_x/screen_y, the pose verb `codes`, `close` for a seated close-up).
5. tester/episodes/tom-ella/AGENT-LOG.md: your act 1-5 decisions, causes and LACKs.
6. tester/episodes/tom-ella/shotlist.md (header, Places, rows 1-36), obraz.md rows 70-86 (the # column, 1-based),
   timing.json sentences 69-85 (0-based), story.json (cast ids tom, ella, ella_pj).

## What to produce
Rows for sentences 69-85 only (41.1 s of voice), continuing the IDs after 36. Checked by machine:
- Average shot 4-7 s, every shot 1-13 s; merge 2-3 sentences that are one action. Expect 8-10 rows.
- SCENE by default; graphics as props on a set. Neighbours differ in at least two of size, side, third; no size more
  than twice in a row; at most 3 rows per set+plate. Lone figures: look= and busy hands. Cue words from the row's sentences.
- A `line` text bar states what is true in the film. Never put a character's mistaken belief in it (reviewer note on
  act 3 row 22 "A GOOD SIGN").
- scale in metres and px (320 px/m): Tom 1.80 m, Ella 1.22 m. Sound only from comradeyou/zvuky/ZVUKY-KATALOG.md.
- Places in the header say where each obraz row happens. Act 6 light key: obraz 70-77 black with one small pulsing
  light, grey dawn on 77 (flat_kitchen lamp=off at night: the room must read dark, the reviewer found act 5 fully lit);
  obraz 78-86 warm low morning sun. Closed laptop: te_laptop_closed; saved steps te_laptop_bar<pct>_saved; a failed
  step te_laptop_bar<pct>_err; pancakes te_pancakes (references/tom-ella-tester.md).
- Row 36 is the last row of act 5 and still runs to the end of the film; that is why it looks empty on a late still.

## Check loop
1. `python3 -m engine lint-shots tester/episodes/tom-ella`: errors about sentences 86-92 and the last row running to the
   end of the film are expected; fix every other error.
2. `rm -rf /tmp/te && cp -r tester/episodes/tom-ella /tmp/te && RM_GATE_OLD=1 python3 -m engine build /tmp/te | grep -E "ERROR|LACK|gcheck"`
   Fix your rows until no ERROR is left except the last row's.
3. `RM_GATE_OLD=1 python3 -m engine stills /tmp/te --rulers --shots <story indices of your rows>` (index = ID - 1).
   Look at the contact sheet /tmp/te/work/sheet_1.jpg once; no other image (each image costs money). Read each tile's size label.
   A figure that floats, is cut, faces away from what it looks at, or is out of scale is a defect: fix it.

## Working rule
First call create_goal with the objective "Finish act 6 of tester/episodes/tom-ella: rows for sentences 69-85, the check
loop passed, the ## Act 6 report in AGENT-LOG.md" and token_budget 800000. Work until the report is written, then
call update_goal to mark the goal complete. Every message before the report should contain a tool call.

## Report (always, also if you stop early; append it to AGENT-LOG.md under "## Act 6")
Rows written (ID, sents, set, framing), which 19 Dec keys you used and where, lint and build lines copied as printed,
the size labels on the sheet, defects fixed, LACKs. Never claim a check you did not run.
