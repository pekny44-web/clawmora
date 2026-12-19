---
name: cy-grammar
description: "ComradeYou: animation grammar that turns locked VO sentences into readable, moving shots (verb, world, size, act, two people, facing, camera, log). Load in the picture windows with comradeyou/A-OBRAZ.md, and whenever a shot reads static, alike or unreadable."
---

# cy-grammar (v5, 13 Dec 2026: world line picture first; movement unchanged)

Decisions: comradeyou/B-KANAL.md and A-OBRAZ.md. Numbers: gates.json, by key, never copied. Recipes, pilot, checks: A-OBRAZ. Syntax: `references/`; what exists: STAV-ENGINE. A disagreement: fix this file, say so. Loaded in the picture windows (B-KANAL §8).

**Cap 1150 words** (`engine status`). A new rule replaces or merges an old one, never sits beside it. No workarounds here: what the engine cannot do goes on the lacks list.

## Now and target
`build` carries the grammar, gcheck refuses a built shot that lost it, nothing is edited by hand after `build`; gaps: STAV-ENGINE "Gramatika do videa – úkoly", a lacks item.

## 0. The failure this skill stops
Clean `jumps`, `plan`, `report`, still static: one size after another, a figure standing while the voice talks. Test: a viewer on a phone sees what changes, who does it and why it matters, on the cue word.

## 1. Per sentence, in this order
One row per sentence (or 2–3 that are one action); each row is checked on its own still before the next (A-OBRAZ §3).
1. **Verb.** What changes on screen and what it means. A place alone fails. Pose verbs (`shots.common.pose_verbs`) never carry a row alone: give the hands a job or the body a move.
2. **World.** SCENE by default, a rule or consequence shown acting on the protagonist. A number rides on it as `text` (A-OBRAZ §6); FILE (number, document) only where the scene cannot carry it, first as an object there; `paper_map`: A-OBRAZ §6. FILE never replaces the protagonist's act; the climax is never a card or a wide where the act cannot be read.
3. **Size.** Section 2; the verb picks it, not the set.
4. **Act.** Who does what on which `@"word"`; something new within `shots.common.cue_every_s`. Section 4.
5. **Two people.** Section 5; a situation, never a mocap clip.
6. **Eye line and hands** (A-OBRAZ §6): `look=x` names the drawn person or thing he looks at; the face points at it (build refuses otherwise), never front at nothing. Hands mid-action (tell, argue, plead, recoil, reach), never hanging; lint-shots refuses a lone figure without both.
7. **Camera.** Locked by default; a move is a sentence, not filler. Locked = equal zooms; no automatic push (his 15:27). A written push only for tension, within `shots.common.push_in_pct_max`, never on two shots in a row, as the `push` / `pull` token of the cell. Walks: `walk_in` / `across`, locked camera, no tracking. Easing: only `cam.keys` inout / in / out / linear / hold; named easings are proposals.
8. **Scale, plate, recipe** (A-OBRAZ §5). Cell: `size, side, third[, push|pull]` (references/camera.md); FILE / PHOTO / CARD `insert|close, <what>`.

## 2. Size is its own axis
The hero's height as a share of the frame, bands `grammar.size_bands`. Until gcheck exists, a `plan` GRAMMAR warning counts as an error.

| Size | Its job | Never |
|---|---|---|
| xwide | world over man, scale, isolation | emotion, hands |
| wide | where, geography, walking, several figures | the default |
| mlong | whole body and place; physical act; two people | a feeling sentence |
| medium | dialogue, decision, the standard sentence | — (working size) |
| close | emotion, reaction, moment of truth | twice in a row on one person; instead of the act |
| insert (FILE / PHOTO row) | the thing that changes the story, on its cue | decoration; no return to the scene |
| ots / pov | relation, power, watching | an equal dialogue from the front |

- **Floor:** the hero at or above `grammar.legible_min_pct` while he is the subject; below only when smallness is the point and the row says so. Plan the end size of a move.
- **Ceiling, runs:** xwide + wide under `grammar.wide_share_max`; one size at most `shots.common.same_frame_run_max` times in a row; neighbouring SCENE shots differ in at least `grammar.neighbour_diff_min` of size, side, third (lint-shots refuses).
- **Aims:** `grammar.size_aims` (first video; rewrite with him after it).
- A size the set cannot reach: lacks list, set named. Never shrink the figure or hand-write a zoom.

## 3. Composition
- One idea, one focal point. The hero on the named third, looking room toward gaze or travel, eyes near the upper third. Nothing essential bottom right or behind text. Who is left looking right stays so.
- Three layers where the size allows; a wide without foreground reads empty. Horizon never through a head.

## 4. Act: movement is chosen, not hoped for
- **One person** who argues, explains, reacts or moves: a clip first (`act clip=`, `mocap-find`) covering the whole shot, checked against the verb on a still strip. A clip not doing the verb is a lacks item. Watch for freezes, head over the edge, sliding feet.
- **Props carry the plot.** A held item stays in one drawn hand, never at the face (a two-hand face pose with it = ERROR: use flinch). `close` holds and passes it on. After a row's verb drops, buries or puts it down, later rows do not hold it. Check on stills and crops: `jumps` tracks hands, not things.
- **Contact**: anticipation, contact on the cue word, settle; hands attach to the partner.
- Below a `grammar.coverage` floor: fix the row (OVLADANI Coverage).
- Grep STAV-ENGINE and `references/` before "the engine cannot". What it cannot draw: Lacks in OKNO.md, shown to him (A-OBRAZ §3).

## 5. Two people
- Interaction (give, hug, shoulder, hands, look, approach): **mlong**. Dialogue, decision: **medium**. Both above `grammar.legible_min_pct`, a readable gap, 3/4 toward each other. Not fitting: wide, and the reaction gets mlong.
- Only give has a recipe (`deal`); check the rest on stills and crops. Check the second figure by eye. Look first, then the thing seen; FILE after a look, never instead of it.

Pilot and picture checks: A-OBRAZ §4, §7; cutting and mix: B-KANAL §8 (OpenFilm).

## 6. Learn from each drawing
After window 6 and after A4, the episode README gets a grammar log (≤10 lines): size mix vs aims, longest run, zoom origins, coverage, the three worst shots with timecodes and their fix, one lacks item, one rule here that was wrong or missing. His correction replaces the rule it corrects.

## 7. Rules from corrections (newest first, ≤5, dated)
- 13 Dec 16:28: paper became the default answer to a fact (Hranice 41 % paper) → SCENE by default, paper the exception.
- 12 Dec 15:27: no automatic push; neighbours differ in two of three; the pilot comes from `build`.
- 15 Dec 18:40 (Submarine lifeless: frontal, arms down, alone): every figure has an eye line and busy hands; fix the drawing, never the cell.
