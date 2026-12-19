# Task for the OpenClaw director agent: Tom & Ella, act 4 (sentences 42-51)

Your repo copy is /sandbox/reachmora; cd there in every exec call. You may write ONLY
tester/episodes/tom-ella/shotlist.md (append rows after row 23; do not change rows 1-23, the header or Places) and
tester/episodes/tom-ella/AGENT-LOG.md (append a section "## Act 4"). Do not edit the engine or any other file.
If the engine cannot do something, write a LACK line (what, which file) instead of a workaround.

## Read (only these; you have not seen them in this session)
1. comradeyou/episodes/petrov83/shotlist.md rows 1-13: the standard for columns and cell style.
2. references/OVLADANI.md sections "Movement vocabulary" and "Stills while building".
3. comradeyou/A-OBRAZ.md sections 5 and 6; .claude/skills/cy-grammar/SKILL.md.
4. references/tom-ella-tester.md, all of it: it lists the props and the keys added on 19 Dec (te_laptop_bar icons,
   flat_kitchen lamp=off with screen_x/screen_y, the pose verb `codes`, `close` for a seated close-up).
5. tester/episodes/tom-ella/AGENT-LOG.md: your act 1-3 decisions, causes and LACKs.
6. tester/episodes/tom-ella/shotlist.md (header, Places, rows 1-23), obraz.md rows 43-52 (the # column, 1-based),
   timing.json sentences 42-51 (0-based), story.json (cast ids tom, ella, ella_pj).

## What to produce
Rows for sentences 42-51 only (27.2 s of voice), continuing the IDs after 23. Checked by machine:
- Average shot 4-7 s, every shot 1-13 s; merge 2-3 sentences that are one action. Expect 5-7 rows.
- SCENE by default; graphics as props on a set. Neighbours differ in at least two of size, side, third; no size more
  than twice in a row; at most 3 rows per set+plate. Lone figures: look= and busy hands. Cue words from the row's sentences.
- A `line` text bar states what is true in the film. Never put a character's mistaken belief in it (reviewer note on
  act 3 row 22 "A GOOD SIGN").
- scale in metres and px (320 px/m): Tom 1.80 m, Ella 1.22 m. Sound only from comradeyou/zvuky/ZVUKY-KATALOG.md.
- Places in the header say where each obraz row happens. Act 4 light key: the screen's blue warming to imagined
  Saturday gold on obraz row 48 (dreamy). Ella's drawing is te_drawing_robot / te_drawing_bubble (references/tom-ella-tester.md).
- Row 23 is the last row of act 3 and still runs to the end of the film; that is why it looks empty on a late still.

## Check loop
1. `python3 -m engine lint-shots tester/episodes/tom-ella`: errors about sentences 52-92 and the last row running to the
   end of the film are expected; fix every other error.
2. `rm -rf /tmp/te && cp -r tester/episodes/tom-ella /tmp/te && RM_GATE_OLD=1 python3 -m engine build /tmp/te | grep -E "ERROR|LACK|gcheck"`
   Fix your rows until no ERROR is left except the last row's.
3. `RM_GATE_OLD=1 python3 -m engine stills /tmp/te --rulers --shots <story indices of your rows>` (index = ID - 1).
   Look at the contact sheet /tmp/te/work/sheet_1.jpg once and at most one more image. Read each tile's size label.
   A figure that floats, is cut, faces away from what it looks at, or is out of scale is a defect: fix it.

## Working rule
First call create_goal with the objective "Finish act 4 of tester/episodes/tom-ella: rows for sentences 42-51, the check
loop passed, the ## Act 4 report in AGENT-LOG.md" and token_budget 800000. Work until the report is written, then
call update_goal to mark the goal complete. Every message before the report should contain a tool call.

## Report (always, also if you stop early; append it to AGENT-LOG.md under "## Act 4")
Rows written (ID, sents, set, framing), which 19 Dec keys you used and where, lint and build lines copied as printed,
the size labels on the sheet, defects fixed, LACKs. Never claim a check you did not run.
