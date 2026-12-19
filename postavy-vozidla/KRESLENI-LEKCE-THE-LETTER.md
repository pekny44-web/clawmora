# Drawing lesson from "The Letter" (benchmark, 25 s, Prague 1984)

Source: user's test film made by ChatGPT on our engine (2026-12-07). Measured from 1080p frames. Use as the drawing bar for engine characters and props.

## 1. Palette (measured, share of frame)
- Skin #e2b189 (14 %), skin shadow #a56b55 (2 %)
- Paper/eye white #eee2c8 (14 %)
- Wall dark #333e49 (13 %), wall mid #647378 (11 %), metal #858f89 (5 %)
- Door/wood #564d45 (10 %), #494038 (6 %)
- Line/hair/black #131820 (9 %)
- Coat olive #717451 (1 %)
- ACCENT only: #fdc456 / #fdaa30 (envelope, lit window) ≈ 2 % of frame
Rule: ≤ 9 flat colours per shot, zero gradients, ONE warm accent reserved for the story object.

## 2. Line
- One near-black (#131820) outline for everything, uniform weight; ≈ 6 px in a medium shot at 1080p and it scales with the camera (12–18 px in close-ups). No thin/thick mix inside one shot.
- Interior detail lines (cheek, eyelid, nose) are short open strokes, not closed shapes.

## 3. Face construction (what makes it look "drawn")
- Head = angular polygon (jaw is 2 straight lines meeting at a chin point), no circles.
- Shadow = ONE flat shape on one side (nose + cheek + under-jaw in skin-shadow colour), same light side in every shot.
- Hair = 1 black mass with 3–5 sharp spikes + 1 grey-blue highlight wedge.
- Eyes = pointed almond, white fill, black pupil + 1 white dot; pupils move to show where he looks.
- Brows = thick black wedge, angled down to the nose = tension. Brows carry the emotion, the mouth is a single short line.
- Side character is built from different base shapes (round grey hair, round glasses, droopy mouth) so she reads in silhouette.

## 4. Composition
- Big shapes: in close-ups the face fills 40–60 % of the frame; crop through the head freely.
- Backgrounds = rectangles in 2–3 wall tones; detail only where the story is (numbered mailboxes, 16 highlighted).
- The accent object is always the brightest thing on screen.
- Text inside the world (labels, diary) in a monospace font, slightly rotated with the paper.

## 5. Shot grammar (8 shots / 25 s)
Establishing (block, one lit window + place/year label) → MS hero at mailbox → ECU eyes + number 16 → reveal neighbour in door gap → her ECU behind glasses → MS hero, she watches in background → insert: her diary logs his day → logo.
Story told with zero VO: the twist is in the last insert.

## 6. Weak spots (do NOT copy)
- The hand: one blob polygon with a pencil, unreadable fingers. Hands need 2–3 finger shapes minimum.
- Almost no character motion; it relies on cuts and small camera moves.
- Audio peaks at −0.6 dB, mean −26 dB (not our spec: gates.json `mix`).

## 7. Checklist for every engine character/prop
1. Only palette colours above (+ episode accent)? 2. One line weight per shot? 3. Angular construction, no default circles for heads? 4. One flat shadow shape, consistent light side? 5. Emotion via brows + pupils? 6. Accent object brightest? 7. Close-up crop fills the frame?
