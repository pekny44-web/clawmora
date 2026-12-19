# Sound design system – Mental Tips (26. 11. 2026)

The mix = voice (polished) + music (library playlist) + ambience (per set) + sfx (per event). Most of it is automatic;
the job per video is a short CUE SHEET of deliberate effects. Calm channel: few sounds, each one meaningful.

## 0. Library setup (every session)
```bash
mkdir -p ~/mt-lib
for z in mt-sound-library-*-of-4.zip; do unzip -q -o "$z" -d ~/mt-lib; done   # amb/ sfx/ music/<mood>/ README.txt
unzip -q -o sonniss-doplnek1.zip -d ~/mt-lib                                   # -> ~/mt-lib/sonniss-doplnek/ (searched automatically)
```
Sonniss add-on: commercial use, no credit; never share the files outside the project. Music credits: see ~/mt-lib/README.txt
(calm_4-7, upbeat_1-2, tense_3-4, dreamy_3 need a credit line in the description).

## 1. Automatic layer (write nothing)
| what happens on screen | sound |
|---|---|
| silent chapter card | low boom + typewriter under the title |
| whip pan | whoosh |
| character walks / enters | steps: wood indoors, gravel in the park, street concrete outside |
| thought bubble / stream word | bubble_pop |
| freeze / rewind | tape_click on the freeze, tape rewind under the rewind |
| `"music": "stop"` (silence before a payoff) | riser ending exactly at the silence (`"riser": false` per shot or story turns it off) |
| polaroid ending | sting + music lift |
| lights_off / lights_on | lamp_click |
| set + time + weather | ambience: room/office, clock at night, birds in the morning, park birds/crickets/stream, street cafe+traffic+wind, rain/snow wind |
Missing recordings fall back to a close stand-in (bubble_pop->pop, riser->whoosh, soft_hit->thud ...), never silence.

## 2. Deliberate layer (cue sheet, per shot `"sfx": [{"name": "...", "at": "word"}]`)
Rule of thumb: 1 deliberate effect per 20-30 s, never two within 2 s, never under a key sentence of the voice.
| story moment | effect | notes |
|---|---|---|
| object action we see (cup, tea, coffee) | mug, cup_clink, pour, coffee_pour, coffee_machine, gulp | on the verb |
| home life | door_close, door_creak, knock_soft, curtain, window_open, blanket, pillow, chair_slide, light_switch | |
| body | yawn, sigh, heartbeat (stress), snore, breath_in / breath_out | heartbeat only under anxiety beats |
| twist / reveal | soft_hit on the word, or `"music": "drop"`; big twist: `"music": "stop"` (auto riser) | max 1 per act |
| idea clicks / good news | ding, chime, sparkle | |
| comic beat (understatement, ficus joke) | spring, sheep_boing, trumpet_hit, bleeps, ui_pop | 1-2 per video, upbeat moments only |
| writing / documents | scribble, paper, typewriter, stamp | stamp only with a stamp shot |
| time pressure | alarm, timer_ring, clock (ambience) | |
| calm / exercise start | bowl (`breath_guide.sound: "bowl"`) | |
| guided breathing | `"breath_guide": {..., "breath_sounds": true}` = soft inhale/exhale on every phase | use when the narrator is silent during the count |
| weather / outside | thunder_far, rain_swell, wind_rise, car_pass, car_horn | |
| memory / dream | whoosh_air with `ripple`, soft_whoosh | |

## 3. Music plan (story level)
- `mood` for the whole video, `mood_sections` per act: calm (default), dreamy (night, memories), tense (only light, the worst moment of
  act 2), upbeat (light comic parts), meditate (guided exercise). Exercise always calm/meditate.
- After every chapter card a new track; never a loop. `--music-db -20` for calm videos.
- Per act at least one music move: `"music": "drop"` before a twist, `"stop"` a beat before the payoff, `"swell"` on relief.

## 4. Check before the render
1. `python3 -m engine audio <P>` -> the log shows `music (...)` tracks and levels (music about -3 to -4 dB under the voice).
2. `python3 -m engine listen <P> --from S --to S` on the cold open, one twist and the exercise.
3. Stems are in `<P>/work/stem_*.wav` if one layer needs checking.
