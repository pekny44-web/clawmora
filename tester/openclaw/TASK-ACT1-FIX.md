# Fix round for the OpenClaw director agent: Tom & Ella, act 1 (rows 1-6, sentences 0-11)

Your repo copy is /sandbox/reachmora; cd there in every exec call. The previous run wrote rows 1-6 in
tester/episodes/tom-ella/shotlist.md and stopped before its final check and report. You may write ONLY
tester/episodes/tom-ella/shotlist.md and tester/episodes/tom-ella/AGENT-LOG.md. Do not edit the engine or any other file.

## Defects a reviewer found on the stills (build on /tmp copy, `stills --rulers --shots 0-5`)
1. Row 2 (pov of the screen): the still shows the laptop from across the room; the progress bar at 41 % is not visible.
2. Row 6 ("he builds"): Tom sits beside the table with his hands in his lap; he is not at the laptop and not typing.
3. All six stills come out as wide (the sheet labels every shot "wide"): the medium / close / pov cells have no effect,
   so neighbouring shots do not differ in size.
4. The kitchen is fully lit, but sentence 0 says the only light in the flat is the laptop (night, cool_night key).

## Do this
1. Find the cause of each defect in the engine before changing a row: read the recipe and framing code it goes through
   (engine/recipes.py, engine/shots.py, references/OVLADANI.md; grep, do not read whole files). Write the cause in
   AGENT-LOG.md, one line each, with the file and line you read.
2. Fix the rows with what the engine already has. If the engine cannot do it, write a LACK line (what, which file)
   instead of a workaround.
3. Check loop: `python3 -m engine lint-shots tester/episodes/tom-ella`; then
   `rm -rf /tmp/te && cp -r tester/episodes/tom-ella /tmp/te && RM_GATE_OLD=1 python3 -m engine build /tmp/te | grep -E "ERROR|LACK|gcheck"`.
   Errors about sentences 12-92 missing and about the last row running to the end of the film are expected; all others
   must be gone. Then `RM_GATE_OLD=1 python3 -m engine stills /tmp/te --rulers --shots 0,1,2,3,4,5` and look at the
   contact sheet /tmp/te/work/sheet_1.jpg once, plus at most one more image. Read the size label under each tile.
4. Stop when the four defects are fixed or logged as LACK.

## Report (also appended to AGENT-LOG.md)
Rows changed (ID: old -> new cell), each defect: cause, fix or LACK, the size labels on the final sheet, lint and build
result lines copied as printed. Never claim a check you did not run.
