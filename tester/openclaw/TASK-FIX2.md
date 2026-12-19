# Fix round 2 for the OpenClaw director agent: Tom & Ella, rows 9, 11, 18, 40, 47

Your repo copy is /sandbox/reachmora; cd there in every exec call. You may write ONLY
tester/episodes/tom-ella/shotlist.md (only the rows listed below) and tester/episodes/tom-ella/AGENT-LOG.md
(append "## Fix round 2"), and contact sheets copied to tester/openclaw/agent_sheets/ (so your image tool can see them). Do not edit the engine or any other file. If the engine cannot do something,
write a LACK line (what, which file) instead of a workaround.

## Working rule
First call create_goal with the objective "Fix rows 9, 11, 18, 40, 47 of tester/episodes/tom-ella,
keep lint-shots OK and gcheck 0, write the fix report in AGENT-LOG.md" and token_budget 800000. Work until the report
is written, then call update_goal to mark the goal complete. Every message before the report should contain a tool call.

## Read (only these)
references/tom-ella-tester.md (new tonight: te_sleeper_tom, home 495 / bedroom 370 px/m, `sit a,b x2=`); references/OVLADANI.md "Movement vocabulary"; tester/episodes/tom-ella/AGENT-LOG.md
(your causes and LACKs); the rows below in shotlist.md and their obraz.md rows (obraz # = the sentence number + 1).

## Defects still open after fix round 1 (row ID: what the still shows -> what obraz.md asks for)
- 9: Tom stands by the window, no cereal box visible -> Tom pours cereal for Ella, his eyes on the phone (obraz 16).
- 11: Tom sits at the laptop, but Ella is gone -> Ella (ella_pj) asks him, he answers without looking up (obraz 19-21).
  `sit a,b` cannot stand one and seat the other; if that is what you need, write it as a LACK and choose the best reading.
- 18: both stand (deal) -> Ella eats alone at the table, Tom at the laptop: now `sit tom,ella seated=1 x=.. x2=..`,
  with a chair prop for Ella (te_chair_l / te_chair_r).
- 40: empty bed -> Tom asleep, first grey of dawn: te_sleeper_tom on the bed (bedroom 370 px/m, prop scale *3.7).
- 47: Tom alone, no scale -> Tom reads to Ella on the sofa: `sit tom,ella seated=1`; home is 495 px/m now, so fix the
  scale cell (Tom 1.80 m = 891 px) and choose a size the set can reach (mlong is not reachable at zoom 1).

## Check loop
1. `python3 -m engine lint-shots tester/episodes/tom-ella` must print `lint-shots: OK`.
2. `rm -rf /tmp/te && cp -r tester/episodes/tom-ella /tmp/te && RM_GATE_OLD=1 python3 -m engine build /tmp/te | grep -E "ERROR|LACK|gcheck"`
   must print `gcheck: 0 ERROR(s)`.
3. `RM_GATE_OLD=1 python3 -m engine stills /tmp/te --rulers --shots 8,10,17,39,46`, then
   `mkdir -p tester/openclaw/agent_sheets && cp /tmp/te/work/sheet_1.jpg tester/openclaw/agent_sheets/fix2_sheet.jpg`
   and look at that copy once (tile #N is row ID N+1). Fix what you see, rebuild, and look once more at most.

## Report (append to AGENT-LOG.md under "## Fix round 2")
Per defect: cause, change (row N: old -> new cell), fixed or LACK. The lint and build lines as printed.
Never claim a check you did not run.
