# Audio upgrade (26. 11. 2026)

All automatic, old story.json files work unchanged.

- **Voice polish** (`"voice_fx": false` turns it off): rumble cut 75 Hz, light warmth, presence 1.8-3.8 kHz, de-esser 5-9.5 kHz (zero-phase split), 3:1 compressor. The voice file itself is untouched; only the mix uses the polished copy.
- **Music playlist** (library music, `"music_playlist": false` = old single looped track): after every chapter card a new track starts; inside a segment whole tracks are chained with 3 s crossfades, each level-matched. One track is never looped. Works with `mood_sections` too. The log line lists all tracks used.
- **Music moves per shot**: `"music": "drop"` (down to 15 %, e.g. right before a twist), `"stop"` (silence, a beat before the payoff), `"swell"` (+3 dB). Start on a word with `"music_at": "word"` (default shot start); the music comes back 1.5 s after the shot. Polaroid ending lifts the music +3 dB automatically. `"music_dynamics": false` turns all of it off.
- **Stereo ambience**: mono recordings are made seamless and read from two different places for left and right (wide, natural stereo); each shot starts the loop at a random point, so short loops (clock, ocean) are not heard repeating.
- **Recorded footsteps** if the library or `P/sounds` has `step_wood` (indoors), `step_street` (street, skyline), `step_gravel` (park): a walking loop, made seamless, laid under the walk. Otherwise the old synthetic steps.
- **Typewriter** under silent chapter cards if `typewriter` exists in the library.
- **`listen <P> [--from S --to S]`**: after `audio`, writes `work/listen.mp3`, to hear the mix before the long render (audio needs no rendered picture, ~25 s for 2 min).

Library v2 (26. 11. 2026 evening): 4 zips `mt-sound-library-N-of-4.zip`, unzip all into ~/mt-lib. New: 7 calm tracks, upbeat folder (2), dreamy 3, tense 4; step_wood, step_gravel, single `step` (repeated on the street), typewriter, thunder_far, door_close, light_switch, car_pass, chair_slide, spring, trumpet_hit, whoosh_air, tape_click, bleeps, car_horn, splash_big; amb breathing, winter_wind (auto with snow), fire, longer ocean. Some music needs a credit line in the description, see the library README.

Library wish list (names = file names in `sfx/` or `amb/`): step_wood, step_street, step_gravel, typewriter, breath_in, breath_out, bubble_pop, riser, reverse_swell, soft_hit, traffic, kettle, rewind, tape_stop, record_scratch, chalk, marker, page_turn, pen_click, eraser, clock_tick, door_close, keys, light_switch, zipper, sit_couch, bed_creak, clothes_rustle, spoon_stir, fridge_hum, water_glass, coins, cash_register, gasp, soft_laugh, hmm; amb: thunder_far, owl, dog_far, train_far, crowd_murmur, wind_chimes. Music: 15-20 calm tracks of 3+ min (YouTube Audio Library), 3-4 mystery/tense.

## Paper rustle (18 Dec 2026, his tempelhof78 note 17 Dec 01:57 "u každé mapy šustění ... aspoň 3 verze ... nebo klidně kratší")
Every `paper` event (map labels, file_doc, progress) gets `paper_variant(P, k)`: 0.45-0.9 s with a 20 ms fade-in and a 180 ms fade-out; recordings named paper, paper2 ... paper9 or page_turn rotate, each cut at another place and level; without a recording three synth rustles of different length and colour. Events within 0.5 s of the last rustle (several labels at once) rustle once. `RM_PAPERVAR_OLD=1` = the whole clip on every label. Tested: synth 0.45/0.6/0.8 s, a 4 s test recording cut to 0.53-0.73 s at different places; `engine audio` on the tempelhof78 copy runs (no ~/mt-lib here, so synth only; not heard).
