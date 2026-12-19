# Task for the OpenClaw director agent: Tom & Ella, act 3 (sentences 24-41)

Your repo copy is /sandbox/reachmora; cd there in every exec call. You may write ONLY
tester/episodes/tom-ella/shotlist.md (append rows after row 13; do not change rows 1-13, the header or Places) and
tester/episodes/tom-ella/AGENT-LOG.md (append a section "## Act 3"). Do not edit the engine or any other file.
If the engine cannot do something, write a LACK line (what, which file) instead of a workaround.

## Read (only these; you have not seen them in this session)
1. comradeyou/episodes/petrov83/shotlist.md rows 1-13: the standard for columns and cell style.
2. references/OVLADANI.md sections "Movement vocabulary" and "Stills while building".
3. comradeyou/A-OBRAZ.md sections 5 and 6; .claude/skills/cy-grammar/SKILL.md.
4. references/tom-ella-tester.md, all of it: it lists the props and the keys added on 19 Dec (te_laptop_bar icons,
   flat_kitchen lamp=off with screen_x/screen_y, the pose verb `codes`, `close` for a seated close-up).
5. tester/episodes/tom-ella/AGENT-LOG.md: your act 1 and act 2 decisions, causes and LACKs.
6. tester/episodes/tom-ella/shotlist.md (header, Places, rows 1-13), obraz.md rows 25-42 (the # column, 1-based),
   timing.json sentences 24-41 (0-based), story.json (cast ids tom, ella, ella_pj).

## What to produce
Rows for sentences 24-41 only (48.7 s of voice), continuing the IDs after 13. Checked by machine:
- Average shot 4-7 s, every shot 1-13 s; merge 2-3 sentences that are one action. Expect 8-11 rows.
- SCENE by default; graphics as props on a set. Neighbours differ in at least two of size, side, third; no size more
  than twice in a row; at most 3 rows per set+plate. Lone figures: look= and busy hands. Cue words from the row's sentences.
- scale in metres and px (320 px/m): Tom 1.80 m, Ella 1.22 m. Sound only from comradeyou/zvuky/ZVUKY-KATALOG.md.
- Places in the header say where each obraz row happens. Act 3 light key: error red, then black, the hall deep blue
  with a far glow. The crash (obraz 25-28) uses te_laptop_bar93_err; the restart (obraz 32) te_laptop_bar0.
- Row 13 is the last row of act 2 and still runs to the end of the film; that is why it looks empty on a late still.

## Check loop
1. `python3 -m engine lint-shots tester/episodes/tom-ella`: errors about sentences 42-92 and the last row running to the
   end of the film are expected; fix every other error.
2. `rm -rf /tmp/te && cp -r tester/episodes/tom-ella /tmp/te && RM_GATE_OLD=1 python3 -m engine build /tmp/te | grep -E "ERROR|LACK|gcheck"`
   Fix your rows until no ERROR is left except the last row's.
3. `RM_GATE_OLD=1 python3 -m engine stills /tmp/te --rulers --shots <story indices of your rows>` (index = ID - 1).
   Look at the contact sheet /tmp/te/work/sheet_1.jpg once and at most one more image. Read each tile's size label.
   A figure that floats, is cut, faces away from what it looks at, or is out of scale is a defect: fix it.

## Working rule
Every message you send before the final report must contain a tool call. A message with text only ends your turn
and the task stays unfinished (this happened in act 1 and act 2).

## Report (always, also if you stop early; append it to AGENT-LOG.md under "## Act 3")
Rows written (ID, sents, set, framing), which 19 Dec keys you used and where, lint and build lines copied as printed,
the size labels on the sheet, defects fixed, LACKs. Never claim a check you did not run.
