# Task for the OpenClaw director agent: Tom & Ella, act 1 (sentences 0-11)

You are the shot-table director for a short animated film rendered by the ReachMora engine.
Your working copy of the repo is the current directory. You may write ONLY these two files:
- tester/episodes/tom-ella/shotlist.md (append the table and rows; keep the header and Places as they are)
- tester/episodes/tom-ella/AGENT-LOG.md (your decisions and checks, newest last)
Do not edit the engine, references, comradeyou/ or any other file. If the engine cannot do something, write it as a LACK in AGENT-LOG.md.

## Read first, in this order (only these)
1. comradeyou/episodes/petrov83/shotlist.md: the standard. Copy its column set and cell style exactly
   (ID | sents | world | set | framing | changes | act | scale | plate | recipe | text | sound). Read rows 1-13 only.
2. references/OVLADANI.md sections "Movement vocabulary" and "Stills while building".
3. comradeyou/A-OBRAZ.md sections 5 and 6, and .claude/skills/cy-grammar/SKILL.md.
4. tester/episodes/tom-ella/shotlist.md (header + Places), obraz.md rows 1-12, script.txt lines 1-12,
   timing.json sentences 0-11, story.json (cast ids: tom, ella, ella_pj).

## What to produce
Rows for sentences 0-11 only (act 1, 31.4 s of voice). Rules that are checked by machine:
- Average shot length 4-7 s (tester/gates.json shots.avg_shot_s), every shot 1-13 s: merge 2-3 sentences into one row
  when they are one action; use the pauses in timing.json. Expect 5-7 rows. `sents` = 0-based sentence indices.
- World SCENE by default. Graphics (progress bar, clock, form, door icon) sit ON a set as props, as petrov83 does on
  desk83; there is no text-only card.
- Neighbouring SCENE rows differ in at least two of size, side, third. No size more than twice in a row.
- At most 3 rows per set+plate; vary the plate (view) of flat_kitchen.
- Every lone figure has look= and busy hands (poses=, holding= or an act verb). Cue words `@"word"` are words of that row's sentences.
- scale cell in metres and px (flat_kitchen 320 px/m): Tom 1.80 m, Ella (ella / ella_pj) 1.22 m.
- sound only from comradeyou/zvuky/ZVUKY-KATALOG.md, as the header's sound signature says.
- Continuity: rows 1-12 are night in flat_kitchen and flat_hall (see Places).

## Check loop (do it, do not describe it)
1. Write the rows. Run `python3 -m engine lint-shots tester/episodes/tom-ella`. Errors about sentences 12-92 having
   no row are expected now; fix every other error.
2. Copy the episode to /tmp and build there (the gates are locked on the real folder):
   `rm -rf /tmp/te && cp -r tester/episodes/tom-ella /tmp/te && RM_GATE_OLD=1 python3 -m engine build /tmp/te | tail -n 30`
   Read ERROR, LACK and the `gcheck:` line. Fix the rows and repeat until the build gives no ERROR for your rows.
3. Make stills of your rows: `RM_GATE_OLD=1 python3 -m engine stills /tmp/te --rulers --shots <story indices>`
   (story index = row ID - 1). Look at two of them with your image tool: the first row and the weakest-looking one.
   A figure that floats, is cut by the frame, faces away from what it looks at, or is out of scale is a defect: fix it.
4. Stop after act 1. Do not start sentence 12.

## Report
End with a short plain report: rows written (ID, sents, set, framing), lint result, build ERROR/LACK count, the gcheck
line, which stills you looked at and what you fixed, and anything you could not fix. Never claim a check you did not run.
