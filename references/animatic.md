# 480p animatic (3. 12. 2026, P1, engine/animatic.py)

`python3 -m engine animatic <P> [--jobs 2] [--step 2] [--shots ...] [--mix]` -> `P/out/animatic.mp4`

Skill `kamera-strih-efekty`: camera first, the whole video as an animatic before any full render (render budget: 1 animatic + max 2 full renders + 1 final).

- 854x480. `--res 480` alone now also gives 854x480 (the kit RES map had no 480 and silently fell back to 1080).
- Every `--step`-th frame drawn and repeated (default 2 = 15 fps). Chains, mouths, cues and acts still run on the 30 fps clock, so timing is the real one.
- Off in the animatic: film grain / paper boil (`filmlook`), bloom. On: grade, light, vignette, depth, parallax, camera - they carry the era and the framing.
- x264 ultrafast crf 30 (~7 MB per minute).
- Placeholders for what the engine lacks: unknown set -> neutral floor with a grid + red "[NEW: name]"; unknown icon (props, held things, icon cards) -> dashed red box with its name. The command prints the list; `plan` still reports them (`CHECK: unknown ...`). So the animatic can run before the `[NOVÉ]` assets are drawn.
- Burn-in: top-left `#shot kind set length sentences`, top-right ANIMATIC, bottom the sentence being spoken (review muted on a phone).
- Sound: the bare voice on the video's timeline (holds, cards, pauses as silence) = "radio play" first. `--mix` uses `work/mix.wav` once `audio` has run. Since 10 Dec the muxed file goes through `audio.tp_fix` (true peak ≤ -1 dBTP; the 96k AAC encode had pushed it to +1.4); `RM_ANIMTP_OLD=1` = without it.
- Own folders: segments in `work/segs480a`, picture in `work/animatic_video.mp4` - the animatic never overwrites `video.mp4` or the 720/1080 segments.
- Speed (2 cores, test 3. 12.): the same 5 shots (28 s of video) 119 CPU-s at 720p -> 30 CPU-s in the animatic (~4x). A whole 8:30 episode ~4-5 min with `--jobs 2` (720p ~18-22 min).
- Not done (measured, not worth it now): a cheaper outline - skia path ops are ~9 % of a frame at 480; the figures stay exactly as in the final.
