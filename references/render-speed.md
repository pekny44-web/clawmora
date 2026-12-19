# Render speed (26. 11. 2026)

Measured on 2 cores, 1080p, look v5.1: 24 s test video 178 s -> 98 s (1.8x). A 8:15 video ~ 34 min (was ~61 min).
Per frame: wide ~105 ms, two characters ~175 ms, closeup ~205 ms (was 281 / 453 / 386).

What changed (same picture, max pixel difference 2-4 levels):
- OpenCV (`pip install --break-system-packages opencv-python-headless`): the baked background and the light/glow maps are moved
  with the camera by cv2.warpAffine (bilinear, ~10x faster than skia on the CPU); finish (grade LUT, bloom, vignette) runs in cv2
  (76 -> 30 ms); bloom is refreshed every 2nd frame. Without cv2 the engine falls back to the old paths automatically.
- Two-tone core band of the cel shadow is drawn without a 0.9 px blur (~50 ms per closeup character, invisible). `RM_CEL_SOFT=1` = old.
- The outline layer of a character is sized to the measured extent of every pose and view (x +-236, y -734..19 at s=1).
- Switches for A/B tests: `RM_CV=0`, `RM_FAST_FINISH=0`, `RM_CEL_SOFT=1`.

Still the biggest costs: the character outline filter (~40 ms wide, ~70 ms closeup per character) and blurred soft fills on characters.
720p (`--res 720`) is still ~2.25x faster when a render must be quick.

## 29. 11. 2026 (research session, measured on 2 cores, episode 2 scenes)
12 shots / 55 s of video, full `render --shots`: 562 s -> 288 s (1.95x). Same picture except where noted.
- Light rim of adult figures (`rim`) no longer wraps each figure in a full-frame layer with a full-res DropShadow. The rim now lives in the
  figure's own tight layer (`kit.char_filter`) and shares the low-res blurred alpha with the ink outline. Wide shots ~40 % faster per frame.
  Max pixel difference 3-17 levels on edges. `RM_RIM_FAST=0` = old path.
- ORWO film look and the paper boil in uint8 with cached grain/boil textures (`filmlook._orwo_fast`, `_paper_fast`): orwo 70 -> 31 ms,
  paper 38 -> 6 ms per frame. Grain pattern cycles every 48 frames (1.6 s). `RM_FILM_FAST=0` = old path.
- Quality fix: the closeup ink outline was scalloped (the blur ran at 1/8 resolution, under one low-res pixel). `kit._ol_q`: 1/2 in wides,
  3/8 in closeups. `RM_OL_OLDQ=1` = old rule.
- Quality fix: talking no longer lifts the body 3 px in the frame the mouth opens (a jolt on every syllable = "trembling" in closeups).
  `Actor._talk_bob`: smooth lift from the mouth track averaged over ~0.3 s. `RM_TALK_BOB_OLD=1` = old step.
- New check: `python3 -m engine.posecheck <P> [shots]` scans every figure's pose parameters per frame without rasterizing (a few minutes for a
  whole episode) and lists one-frame jumps (body Y, tilt, bob, shoulders, breath). Known finding: climbing stairs lifts the body one full
  step in a single frame (`so = SH_ * min(lv)` in shots.py) - to fix in the next engine session.

## Final file, colour and checks (29. 11. 2026, rm8)
- **BT.709:** segments are now converted RGB -> YUV with the BT.709 matrix and tagged as BT.709. ffmpeg's default was BT.601 untagged, and YouTube / players read HD as BT.709, so colours were slightly shifted (blues bluer, warm accent duller). `RM_BT601=1` = old.
- **Target size:** `final` encodes to at most `RM_MAX_MB` (default 360 MB) with two-pass H.264 when the mux is bigger (the user can upload ~370 MB). `check` does the same for any file over 370 MB (the old crf 23 at 200 MB is gone). Measured on 2 cores (1080p, period grain): both passes together ~6x the video length (8:30 -> ~50 min); preset fast saved only ~20 % at the same SSIM, so medium stays.
- **`check` now also reports:** length outside the format's window (gates.json `script.<format>.duration_s`, upper end + 12 s for the What Happened Next card; since 11 Dec, `RM_CHECKLEN_OLD=1` = old fixed 8:10-8:40), SSML (`<break>` …) or digits in `script.txt`, title over 60 characters, missing BT.709 tag, loudness or true peak outside the mix numbers (gates.json `mix`, their only home). Each miss is a `PROBLEM:` line.
- **1440p:** `--res 1440` renders 2560x1440 (segments in `work/segs1440`). Test (period grain, simulated YouTube): at 1080p / 4 Mbit/s the fine grain is smeared away; a 1440p upload keeps it best, but at the 370 MB cap (~5.5 Mbit/s for 8.5 min) most of it is gone before YouTube re-encodes. A coarser grain at 1080p turns into mottled patches - rejected. So: 1440p only when a bigger upload is possible; render time ~1.7x.
