# Movement clips and verbs: how to add one (14 Dec 2026)

Goal: a verb in the shot list's act column plays a library clip on the figure, and the action lands on the cue word.
Parts: clips in `mocap/mixamo/*.bvh.gz`, the verb table `engine/data/verbs.json` (block `mixamo`), the reader `engine/bvh.py`,
the sheet tool `scripts/clip_sheet.py`. General mocap rules: `references/char-format.md` "Pohyb z knihoven".

## What Muse delivers
- One movement per file, Mixamo -> Blender -> BVH, 30 fps, Mixamo bone names (`mixamorig:Hips` ...), file name = the movement
  in English with underscores (`Pulling_Lever.bvh`).
- Walks, runs, creeps, climbs: download WITHOUT "In Place" when Mixamo offers the box. An in-place cycle still works
  (`inplace`), a recorded travel is cleaner. Climbing in place cannot be used: nothing adds the way up.
- Things a clip's hands can hold (`holding=` in the act recipe): bottle, handset, cup, coffee, soda_glass, thermos_cup
  (`MOCAP_HELD` in engine/curtain_props.py) and, since 14 Dec, `rifle` and `pistol` (`MOCAP_WEAPONS`: the engine's own
  drawings from engine/curtain_wall.py, nothing new drawn). A rifle lies through both fists (grip in the right hand, handguard
  toward the left; `hand=l` swaps), a pistol along the right forearm. A clip with any other tool in the hands (spade, sword,
  fishing rod) is no use until that thing is added the same way. `RM_BVHGUN_OLD=1` = weapons not held (the old upright carry).
- Licence (Adobe Mixamo FAQ, read 14 Dec): free for commercial videos; the raw files may be shared inside the project
  team only. They live in this private repo and nowhere public. If the repo is ever made public, remove `mocap/mixamo/`
  from it and from its history first.

## Add a clip (four steps, each ends with something you looked at)
1. Put the file where the engine finds it: `~/rm_mocap/mixamo/<Name>.bvh` while you try it.
2. Sheet: `python3 scripts/clip_sheet.py /tmp/s.png mixamo:<Name>` (several clips = several rows; `--view 90` profile,
   `--t0 --t1` a part, `--inplace 1 --loop 3` for a walk cycle). Open the PNG and read the printed line.
   Take the clip only if all of these hold on the sheet:
   - the movement reads without its prop (no rifle, no spade, no door is drawn);
   - no frame where the drawing breaks (head gone, coat folded inside out, figure flipped): this happens when the body spins
     or goes upside down;
   - "largest hand/foot move" has no spike far above its neighbours (a spike is a snap);
   - a clip marked `IN PLACE` is either a walk you will run with `inplace`, or not a walk at all (then ignore the mark).
3. Read off the sheet: `from` / `to` (seconds of the part that is the action; drop the idle start and end), `hit` (the
   second the action lands: the fist is out, the thing leaves the hand, the body meets the floor). No `hit` for a state
   (kneels, types) or a cycle (sneaks, pulls).
4. Keep it: `gzip -9 -n -c ~/rm_mocap/mixamo/<Name>.bvh > mocap/mixamo/<Name>.bvh.gz`, then add its verb (below). A clip no
   verb uses does not go into the repo.

## Add a word
Edit `engine/data/verbs.json`, block `mixamo.verbs`. The key is the verb as it stands in the act column: third person,
lower case (`punches`, `gets up`). Two-word verbs match before one-word verbs.

```json
"punches": {"clip": "mixamo:Punching", "from": 0.0, "to": 1.04, "hit": 0.56}
```

| key | meaning |
|---|---|
| `clip` | `mixamo:<Name>`, `ual:<Name>`, `cmu:<id>`, `100style:<Style>_<code>` |
| `from`, `to` | seconds of the clip that are played |
| `speed` | 1.5 = one and a half times faster |
| `hit` | clip second the action lands on; the clip starts `(hit - from) / speed` s before the cue word, so the hit falls on the word |
| `loop` | `true`: the best cycle repeats for the whole shot (walks, pulls, waves) |
| `inplace` | `true`: an in-place walk cycle travels as its sliding feet imply; a number = that many m/s |
| `provisional` | `true`: `build` prints "judge it in the video" on every use; remove it after he has seen it in a video and said yes |

Rules for the word itself:
- One verb = one movement everywhere. A verb that means different movements with different objects (`opens` a door / a
  letter, `pushes` a cart / a man) stays out; write the row with a more exact verb instead.
- A synonym gets its own key with the same value (`strikes` = `punches`).
- A verb may bring its thing: `"holding": "rifle"` in the entry puts it in the hands; a `holding=` written in the recipe wins.
- A verb already in `classes` (walk, sit, pair, pose, flinch) keeps its class: a key in `mixamo.verbs` would turn it into
  a clip verb that only the recipe `act` can draw. Do that only on purpose.
- A state (kneels, types, carries) holds from the cut, not from the word: before its cue a figure stands in the clip's
  first frame. Write such a row so the state is already true when the shot starts.
- In a row with several clip verbs the clips follow one another, each from its cue; `loop` works for the first one only.
  A later clip never starts before the earlier action has landed, so two hits closer together than the second clip's
  lead put the second one late: give such actions their own rows.

In the shot list: `| ... | Karel punches at @"shift" and falls at @"six" | ... | act karel x=760 |`. By hand, without the
table: `act karel clip=mixamo:Throw hit=0.9`.

## Check after every change (run them, do not assume)
1. `python3 -c "from engine import gbuild; print(gbuild.verb_table()[0]['<verb>'])"` prints your entry.
2. A row on a copy of `examples/proof` (`RM_GATE_OLD=1`): put the verb with a cue word into row 1's act cell, recipe
   `act karel x=760`, then `build`, read the `mocap` list in story.json (`lead` is there when you gave `hit`), then
   `stills <copy> --shots 0 --fracs <cue time / shot length>` and look: the hit frame is on the cue word.
3. `python3 -m engine selftest ~/rm_st --only char_mix_punch,char_mix_creep,char_mix_dig --strips none` 0 failures, then the
   official list (STAV-ENGINE "Kontrola").

## The first pack (34 clips, 14 Dec) and what was not taken
Taken, 18 clips, 27 verbs: see `mixamo.verbs`. Clear on the sheet: punches, strikes, throws, hurls, gets up, rises, repairs,
fixes. The rest are `provisional`.

Not taken, with the reason (so nobody tries them again without the fix):
- Mma_Kick: the body spins, the drawing breaks for 0.4 s (head gone).
- Block, Pulling_Lever, Hit_Reaction: first judged "too small to read". Wrong for Block: re-tried 14 Dec 20:10 (second pack, below).
- Shoot_Rifle, Rifle_Aiming_Idle, Reloading, Pistol_Idle: refused on 14 Dec because no weapon was held in the clip's hands
  (the arms read as folded). Since the same day `holding=rifle` / `holding=pistol` works: checked on a proof copy with
  Shoot_Rifle (stock at the shoulder, both hands on it), Pistol_Idle, Rifle_Walk (carried across the body), Shooting_Pistol
  (the clip itself turns its back after ~1 s; the verb `shoots` uses `turn: false`). In the verb table since the second pack.
- Climbing_Ladder, Climbing_Up_Wall: in place, no way up.
- Crawling: on hands and knees the trunk is drawn half upright; `crawls` keeps CMU 111_03.
- Walking: the engine's own walk stays (0.82 m/s, his word 8 Dec); this clip walks 1.6 m/s.
- Sitting_Idle: the recipe `sit`. Pointing_Forward: the pose verb `points`.
- Pushing: starts in a crouch and ends standing; reads as getting up. Re-tried 14 Dec 20:10: its middle is taken as `springs up`.
- Opening_Door_Inwards: `opens` is not one movement, and the clip walks 1.7 m through a door that is not drawn.

## The second pack (80 clips = the first 34 + 46 new, 14 Dec, his "ulož ať se používá" 19:26)
Taken, all `provisional` until he has seen them in a video: salutes, phones (handset), drinks (cup), jumps, jumps down,
raises hands / surrenders, staggers back, lunges, picks up (now Picking_Up; the old Lifting_Object entry is `heaves`, because
`lifts` is a pose verb), weeps / cries, limps, writes (seated), drives (seated), plants, claps, bows, laughs, and with a weapon:
aims, fires (one shot on the cue word: Firing_Rifle is 0.3 s, too short for `loop`), reloads, patrols, storms, fires kneeling, fires crouching, aims kneeling (rifle), threatens, shoots, brandishes
(pistol). Checked: each verb in row 1 of an examples/proof copy, built and rendered, frames looked at.

Not taken yet, and why - each is an engine gap, not a rule; say which one to add:
- Lying figure (on the back or the belly) is drawn as a half-upright trunk or a broken box: Lying_Down, Sleeping_Idle,
  Prone_Idle, Prone_Firing_Rifle, Swimming, Crawling, and the first half of Getting_Up.
- Upside down / rolling (salto, roll, vault, fall over forward): Sprinting_Forward_Roll, Vault_Over_Box, Stumbling, Mma_Kick.
- A thing the engine has no drawing of in the hands: Stable_Sword_Outward_Slash (sword), Fishing_Cast (rod), Swinging (rope),
  Box_Walk_Arc (box held out), Opening_A_Lid / Opening_Door_Inwards (no lid / door; `opens` would also need the verb to choose
  the clip by its object).
- Climbing in place (no way up): Climbing_Ladder, Climbing_Up_Wall. Running_Slide leaves the frame in 0.5 s.
- Already a verb with another clip: Getting_Up (`gets up`), Grenade_Throw (`throws`), Sneaking_Forward (`sneaks`),
  Crouching_Idle (`crouches`), Walking (his walk, 8 Dec), Sitting_Idle (`sit`), Pointing_Forward (`points`). Swap on his word.
- The last 8, tried 14 Dec 20:10 on sheets (muz_a, 3/4 view):
  - Taken (provisional): Block -> `blocks` (1.8-2.84 s, hit 2.28: forearm across the chest) and `squares up` (whole clip,
    loop: boxer's guard); Pushing -> `springs up` (1.0-2.8 s, hit 2.12: bursts up out of a crouch, arms flung back; it is
    not a shove, so not `shoves`). Checked on examples/proof copies, row 1, frames at the cue word looked at.
  - Need a drawing: Pulling_Lever (hand to the chest and down: without a lever it reads as reaching into the coat),
    Rummaging (one hand barely moves, 3 px: without a box or drawer it reads as scratching).
  - Drawing breaks: Standing_Idle_02 turns its back at 2.9-4.4 s (only the first 2 s, or turn off); Rifle_Turn_And_Kick
    turns its back and the shoe leaves the leg at 1.56 s (foot slides 103 mm/frame); untried with `holding=rifle` + turn off.
  - Weak alone: Hit_Reaction (0.44 s twitch; `flinches` exists). Standing_Idle: almost still (0 px), unclear gain over the
    engine's own standing; needs a short render to judge.

## World things: a lever, a chest (14 Dec 2026, his "Jj" 20:35; engine/mocap_world.py)
A clip verb may bring a thing that stands in the set and moves with the hands: `"world": "lever" | "chest"` in the verb entry,
or `world=lever` in the act recipe (first clip verb of a row only, not in later segments). Fixed in the set at the feet's start
x, `world_dx` metres in front (lever .42, chest .35); drawn after the figure, the hands drawn again on top.
- `lever`: pedestal 0.55 m, rod 0.75 m from the pivot toward the grip hand (`world_hand`: r default | l), 15-165 deg.
  Verb `switches` (Pulling_Lever 0.4-4.6 s, hit 1.8). Looked at: the fist stays on the red knob all through.
- `chest`: 0.7 x 0.5 m wooden chest, lid hinged on the far edge, opened by the clip's own time:
  `world_open` = [clip second it starts, clip second it is up, degrees] (`world_open=2.6,4.6,85` in a recipe). Verb
  `unpacks` (Opening_A_Lid 0.8-6.4 s, open 2.6-4.6 s, 85 deg): the lid is fully up about 3.8 s after the cue word, so give
  the shot that long after the cue. Looked at: lid shut while he bends, rising with the hands, the hand at its edge when up.
  `opens` stays out (one verb = one movement; `opens` choosing the clip by its object is still a gap).
`RM_BVHWORLD_OLD=1` = nothing drawn (as before).

Seated and raised things (15 Dec 2026, his "Vsechny" 00:48 after the all-verbs check: types / writes / drives sat on air,
climbs ended standing on air, jumps down started in the air). Same key `world`, set in the verb entry:
- `typewriter` (types, Typing): kitchen chair behind him under the clip's hips, table + typewriter with a sheet in front.
- `desk` (writes, Writing): chair, table, a sheet of paper. `wheel` (Driving): a car seat behind, a steering wheel
  on its column (with a stub of dashboard) in front. Not used: `drives` is refused (below).
- `drives` refused (15 Dec, his "Ok" 10:46: a wheel with no car round it in any set): `build` errors with the pointer to a
  vehicle with `driver` (side view, it moves) or the set `car_inside` (references/vehicles.md). Key `"refuse": "<where>"`
  in a clip verb entry (engine/gbuild.py). `RM_DRIVESREFUSE_OLD=1` = the seat and the wheel again.
  The chair sits from the clip's own hips (metres along the clip's forward axis x sin(body angle), engine/mocap_world.SEAT);
  the table top, the typewriter and the wheel sit under / in the hands where they were drawn (charfmt.hand_at), so a 3/4
  figure gets them where its hands are. The chair is drawn BEHIND the figure (the figure is recorded first, engine/shots.py).
- `stairs` (climbs, CMU 01_02): three concrete steps 0.31 / 0.55 / 0.80 m (CMU 1 unit = 0.056 m), the feet end on the top.
- `ledge` (jumps down, Landing): a block 0.78 m behind the start; the clip starts in the air, so with the ledge the first
  frame reads as the jump off it. Before its cue word a state verb shows the first frame: put the cue near the start of
  the shot, or he hangs above the floor until the word.
Looked at: a proof copy per verb (kitchen, row 6, act karel x=640), 11 stills each; the hands on the keys / paper / rim,
the feet on the top step, the jump off the ledge's edge. `RM_BVHWORLD_OLD=1` = none of them (looked at: types on air).

Other fixes in that check (15 Dec): `stands up` = Standing_Up 0-5.2 s like `gets up` (cmu:111_06 7.0-10.5 ended on the
knees, half his height, with a 62 % jump); `brandishes` = Pistol_Idle like `threatens` (Gunplay held the pistol upright at
the chest with the arm over the head). The jumps `jumps` reports in `fires kneeling` are its muzzle flash, not the figure.
Still true of the clip verbs, not defects: walking verbs (hurries, stomps, sneaks, creeps, sprints, limps, patrols, storms)
leave a wide shot in 1-3 s, so start them away from the edge; carries / pulls / drags / picks up hold empty hands; strikes /
punches stay in guard with the fist before the face; slides, backs, backs away are refused loudly by `build` (no clip).

Door (Opening_Door_Inwards), tried 14 Dec 20:50 on a proof copy, NOT taken: with the clip's turning on he ends with his back
to us; with `turn=0` he walks right facing us, but the pushing arm goes out behind him (in the capture he turns into the door),
so no drawn door would sit under the hand. Gap: a door clip that pushes ahead, or the engine's own insert `door_hand`.
Found on the way: `turn=0` in an act recipe was read as the number 0.0 and kept the turning; fixed (`RM_TURNZERO_OLD=1` = as before).

## Batch A3 (14 Dec 2026 night, Muse; his "co si myslíš že za to stojí, zapracuj" 21:21 for the batches)
Not Mixamo: 6 clips from Quaternius UAL (CC0; BVH out of Blender: Z up, Unreal bone names thigh_r / upperarm_r / hand_r,
every joint keyed with position) and 4 from 100STYLE (CC BY 4.0). The engine now reads UAL files: bone aliases in
`bvh.NAMES`, Z up found from head over hips, rest pose keeps each joint's offset (`RM_BVHZUP_OLD=1` = as before). New clip
prefix `ual:<Name>` = `mocap/ual/<Name>.bvh.gz` or `~/rm_mocap/ual/`; `100style:` now also finds `mocap/100style/<Name>.bvh.gz`
before fetching from zenodo (`RM_UAL_OLD=1` = neither).
| verb | clip | from-to, hit | read on the sheet |
|---|---|---|---|
| reaches out | ual:Interact | 0.2-1.9, hit 0.84 | the arm goes out palm up and comes back |
| grabs | ual:PickUp_Table | 0.0-0.8, hit 0.32 | the hand takes from a table at his side, to the hip |
| hurries | 100style:Rushed_FW | 1.4-2.9 loop, turn 0, depth 0 | quick walk, head down |
| stomps | 100style:Angry_FW | 1.6-3.0 loop, turn 0, depth 0 | heavy fast walk, bent forward |
All provisional. The 100STYLE "FW" takes walk round a curve: without `turn 0, depth 0` the figure turned to the camera and
walked into the depth of the set; the parts used are the straightest 1.5 s. A video with stomps / hurries credits 100STYLE.
Not taken: Farm_Watering (the can is not drawn, the hands mean nothing), Idle_FoldArms_Loop and 100STYLE ArmsFolded_ID (the
pose `folded` exists; ArmsFolded_ID even holds one forearm out), HandsInPockets_ID (hands stay outside the coat),
Idle_No_Loop (the head shake is 1 px at sheet size), Pistol_Shoot (two-hand aim, kick hardly moves; `shoots` and `aims` exist).
CMU pairs and Mixamo names in the batch are lists to download, no files. Checked: clip sheets and frame strips in proof copies
(row 1, act karel x=760) looked at, the stored clips read from the repo with the local copies moved away.

## Muzzle flash (14 Dec 2026, his "co si myslíš že za to stojí, zapracuj" 21:21; engine/muzzle.py)
A verb (or an `act` row as `muzzle=`) can carry `"muzzle"`: when the rifle / pistol in the clip's hands fires. The flash is
drawn at the muzzle in the gun's own units (turns and mirrors with it): a forward star in the blast's fire colours and ink
line, 2 frames per shot, a soft screen glow. Works on a chained row (each segment its own `muzzle`).
- `"0.1"` (comma list) = clip seconds; `"every=0.13"` = rapid fire; `"every=0.97@0.05"` = one shot per loop at its kick.
- Set today: fires `0.1` (= its hit), storms `every=0.97@0.05`, fires kneeling `every=1.07@0.07`, fires crouching
  `every=0.13`. Kick times read from the right hand's jerk against the hips (Shoot_Rifle frames 1-5, Fire_Rifle frame 2);
  a loop seam can drift them a little in a long shot.
- Pistol (14 Dec 23:50, his "Jj"): shoots `1.0,1.33,1.63` = three shots while he holds the aim (0.7-1.8 s). Each kick =
  the right hand goes back and then up against the hips, the forearm pitches up ~3 deg; spacing ~0.3 s. The first is the
  weakest. The hand's overall jerk had hidden them: the draw (0.4-0.7) and the lowering (1.8-2.3) are ten times faster.
  threatens (Pistol_Idle) and brandishes (Gunplay) do not fire, no flash.
- shoots plays only 0.7-1.8 s of Shooting_Pistol (15 Dec 00:02, his "Ano"): from 0.0 the clip starts in a ready pose
  with the pistol upright in front of the face, seen from the front, and switches hard to profile at the aim; after 1.8
  it lowers back to that pose. Now he is in profile aiming from the cut, three shots, aim held to the end.
- Checked: proof copies, row 1 "Karel fires at shift and storms at six" / "fires kneeling … fires crouching", frame strips
  around both cue words looked at (flash 0-3 frames after the word, at the muzzle).
- Pistol checked: proof copy, row 1 "Karel shoots at @"starts"" + `act karel x=760`, stills every 0.04 s of shot 0 looked
  at: flashes at 1.5, 1.8 and 2.1 s (= cue 0.48 + 1.0 / 1.33 / 1.63), at the pistol's muzzle, none between.
- Why only this from Muse's VFX batch C: the engine draws blasts, smoke, dust, debris, splashes and sparks in its ink look;
  the batch's flipbooks are painted, 128 px a frame and vinish.dev wants a credit in every video.

## Switches (old behaviour)
`RM_MUZZLE_OLD=1` no muzzle flash. `RM_BVHZUP_OLD=1` Z-up / UAL files read as before (unusable). `RM_UAL_OLD=1` no `ual:` ids, no repo 100STYLE clips.
`RM_MIXVERBS_OLD=1` no Mixamo verbs (the table as on 13 Dec). `RM_MIXAMO_OLD=1` `mixamo:` ids are not resolved.
`RM_MOCAPHIT_OLD=1` a clip starts on its cue word. `RM_BVHINPLACE_OLD=1` an in-place cycle steps on the spot.
