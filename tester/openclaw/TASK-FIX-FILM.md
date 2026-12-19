# Fix round for the OpenClaw director agent: Tom & Ella, whole film (50 rows)

Your repo copy is /sandbox/reachmora; cd there in every exec call. You may write ONLY
tester/episodes/tom-ella/shotlist.md (only the rows listed below) and tester/episodes/tom-ella/AGENT-LOG.md
(append "## Fix round, whole film"). Do not edit the engine or any other file. If the engine cannot do something,
write a LACK line (what, which file) instead of a workaround.

## Working rule
First call create_goal with the objective "Fix rows 9, 11, 18, 22, 25, 40, 41, 45, 47 of tester/episodes/tom-ella,
keep lint-shots OK and gcheck 0, write the fix report in AGENT-LOG.md" and token_budget 800000. Work until the report
is written, then call update_goal to mark the goal complete. Every message before the report should contain a tool call.

## Read (only these)
references/tom-ella-tester.md; references/OVLADANI.md "Movement vocabulary"; tester/episodes/tom-ella/AGENT-LOG.md
(your causes and LACKs); the rows below in shotlist.md and their obraz.md rows (obraz # = the sentence number + 1).

## Defects a reviewer found on the stills (row ID: what is wrong -> what obraz.md asks for)
- 9: no cereal box and no phone are visible; Tom stands by the window -> Tom pours cereal for Ella, his eyes on the phone (obraz 16).
- 11: Tom stands at the table -> he sits at the laptop and answers without looking up while Ella (ella_pj) asks (obraz 19-21).
- 18: Ella is missing -> Ella eats alone at the table, Tom at the laptop (obraz 34).
- 22: the line bar "A GOOD SIGN" states Tom's mistaken belief as a fact -> no line bar that asserts it (a line bar states
  only what is true in the film); the picture alone carries his nod.
- 25: the drawing in Tom's hands is too small to read -> the drawing large enough to read the crooked letters (obraz 45).
- 40: the bedroom has no one in it -> Tom asleep in his bed, the first grey of dawn at the window (obraz 77).
- 41: Tom sits at the table with his arms up, unclear -> the same frame as row 1 in warm morning light (obraz 78).
- 45: "FINISHED, 6 OF 6" with no phone visible -> the phone on the table shows FINISHED, 6 OF 6 (obraz 84).
- 47: set home has no scale ("NO SCALE for this set" on the still) and Ella is missing -> Tom on the sofa reads to Ella,
  the laptop closed in the background (obraz 88). If home cannot be scaled, say so as a LACK with the file.

## Check loop
1. `python3 -m engine lint-shots tester/episodes/tom-ella` must print `lint-shots: OK`.
2. `rm -rf /tmp/te && cp -r tester/episodes/tom-ella /tmp/te && RM_GATE_OLD=1 python3 -m engine build /tmp/te | grep -E "ERROR|LACK|gcheck"`
   must print `gcheck: 0 ERROR(s)`.
3. `RM_GATE_OLD=1 python3 -m engine stills /tmp/te --rulers --shots 8,10,17,21,24,39,40,44,46` and look at
   /tmp/te/work/sheet_1.jpg once (no other image). Tile #N is row ID N+1.

## Report (append to AGENT-LOG.md under "## Fix round, whole film")
Per defect: cause, change (row N: old -> new cell), fixed or LACK. The lint and build lines as printed.
Never claim a check you did not run.
