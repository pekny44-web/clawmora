# Katalog zvuků ComradeYou (stav 1. 12. 2026, 1:15; zdroje doplněny 18. 12. 2026)

Úplný seznam toho, co v projektu je. Engine hledá zvuk podle názvu souboru (bez přípony) ve složkách `~/mt-lib/amb`, `~/mt-lib/sfx`, `~/mt-lib/sonniss-doplnek`, `~/mt-sounds` a `<projekt>/sounds`. Hudbu bere z `~/mt-lib/music/<nálada>/`. Pokud zvuk nenajde, použije vestavěnou syntetiku. Před použitím si každý zvuk poslechni.

**Všechny zdroje na jednom místě (18. 12. 2026, jeho „máme zvuků po kokot, akorát o nich nevíme“ 17:35):** zvuk se vybírá jen odsud, v tomhle pořadí: 1) knihovna projektu (zipy, Rozjezd níže; větev `zvuky`), 2) větev `muse/zvuky-licencovane`, 3) knihovna OpenFilmu, 4) syntéza enginu. Nový zvuk se sem zapíše hned, s licencí.
- **Větev `muse/zvuky-licencovane`** (Muse, 18. 12.): 30 souborů v `comradeyou/zvuky/licencovane/` + `LICENCES.md` (zdroj a licence u každého). Navíc `siren_national_alert_cc0.wav`: BigSoundBank 3257 „National Alert Signal, Rémalard“, CC0, 1:33 (ověřeno na bigsoundbank.com 18. 12.; v LICENCES.md chybí). Soubory zůstávají na větvi (pravidlo níže: zvuky nejsou v `main`); do epizody se zkopírují do `<projekt>/sounds` s řádkem v credits.md. Rozjezd: `git -C /home/claude/reachmora fetch --depth 1 origin muse/zvuky-licencovane && git -C /home/claude/reachmora archive FETCH_HEAD comradeyou/zvuky/licencovane | tar -x -C /tmp/lic`.
- **Knihovna OpenFilmu** (~5 400 efektů, CC0): `npx -y openfilm@0.5.7 media get sfx-search --prompt "<slova>" --limit 6`, převzetí `--take sound/<id>` jen uvnitř projektu (`openfilm open <složka>`; před tím odkaz prohlížeče z references/openfilm.md, krok 1). Potřebuje povolené `openfilm.dev` a `assets.openfilm.dev` (od 18. 12. povoleno). Nemá sirénu (hledáno: air raid, emergency, civil defense, klaxon, rotating alarm).
- **Jedním krokem** (18. 12., jeho „Ok a pokračuj“ 21:39): `python3 scripts/oflib.py search music|sfx "<slova>"`, pak `python3 scripts/oflib.py take <díl> <id> <jméno> [--gain -20]` = převzetí, 48 kHz wav do `<díl>/sounds/` nebo `<díl>/music/`, licence z katalogu OpenFilmu (jen CC0 / CC-BY / MIT / OFL), řádek v credits.md, řádek sem dolů, změřená délka, LUFS a špička. Ruční postup níž platí dál.
- **Hudba z OpenFilmu** (CC0, jeho 20:45 18. 12.): `npx -y openfilm@0.5.7 media get music-search --prompt "<slova>" --limit 6`, soubor do `<díl>/music/` + řádek v credits.md; bez toho engine pustí svůj syntetizovaný podkres (`engine/audio.py` music_bed, stejná melodie v každém videu, jeho 20:41). Hudba z mt-sound-library jen s doloženou licencí.
- **Syntéza enginu** (bez souboru, bez licence): sfx `dog_far pop thud whoosh tick shutter scribble boom ding paper step sting blast*`, amb `room rain rain_out clock kettle birds crickets wind traffic`, k tomu sub62 (`sonar_ping` …, references/sub62.md) a t78 (references/t78.md).
- **Licence knihovny mt-sound-library 1–4:** README u souborů licenci neuvádí; před použitím najít zdroj (LICENCES.md na větvi Muse), jinak zvuk do mixu nepustí kontrola credits.md.
- **Epizoda petrov83** (`episodes/petrov83/sounds`, 18. 12., z OpenFilmu, CC0, credits.md): `bunker_hum` (Tense Server Room Drone, ztlumený o 20 dB: jeho „hukot jenom slabý“), `eye_ping` (Radar sweep ping), `space_hum` (Deep space drone), `clock` (Quiet wall clock ticking); siréna `siren` z knihovny projektu (sfx, Pixabay; jeho „Siréna to první“ 17:43, Musina CC0 druhá v pořadí).

**Kde zvuky jsou (8. 12., opraveno 10. 12. 2026):** celá knihovna leží jako uploady v claude.ai projektu ComradeYou (licence Sonniss, Pixabay a YouTube Audio Library nedovolují soubory dál šířit). Ve větvi `main` soukromého repa nejsou; jen zvuky, které epizody použily, jsou ve větvi `zvuky` (odstavec níže). Rozjezd v session: Projects tool → `project_read <název zipu>` → originál se uloží do lokálního souboru → rozbalit podle odstavce Rozjezd.

**Pravidlo (uživatel 1. 12.): každý zvuk, který uživatel pošle, se vždy přidá do knihovny** – převést (mp3 44,1 kHz, ořezat ticho, špička −1 dB), zkontrolovat řeč (ASR), pojmenovat názvem enginu, zabalit jako další `zvuky-curtain-N.zip`, poslat uživateli k nahrání do projektu a zapsat sem.

**Větev `zvuky` (9. 12.):** zvuky, které epizody opravdu použily, leží v soukromém repu ve větvi `zvuky` (výchozí klon ji nestahuje). Jen pro krok zvuk: `git -C /home/claude/reachmora fetch --depth 1 origin zvuky && git -C /home/claude/reachmora archive FETCH_HEAD | tar -x -C ~/mt-lib`. Licence: credits.md epizody.

**Rozjezd:** do `~/mt-lib` rozbal `mt-sound-library-1..4`, `sonniss-doplnek1` (obsah posuň o úroveň výš), `zvuky-curtain-1-part1..3-of-3`, `zvuky-curtain-2` a `zvuky-curtain-3`. Dobové zvuky ze `zvukHis.zip` a dva samostatné soubory se přejmenují do `<projekt>/sounds` (tabulka níže).

## Dobové zvuky kanálu (zvuky-curtain-1 a -2, BigSoundBank CC0 / Pixabay)
**amb/ (19 smyček, ~90 s, −29 LUFS):**
- Doprava: `tram_inside` (jízda tramvají), `train_inside` (vagon se zastávkou), `train_station` (nádražní hala, francouzská hlášení, jen potichu), `metro_old` (staré metro, cizí hlášení, jen potichu)
- Doma: `stove_burn` (hořící kamna), `clock_pendulum` (kyvadlové hodiny), `tv_old` (stará televize se šumem), `shortwave` (krátké vlny, šum)
- Práce a úřad: `factory`, `factory_night` (továrna zvenku v noci), `fluorescent` (bzučení zářivek)
- Venku a dav: `steps_snow` (kroky ve sněhu), `market` (trh, fronta venku), `crowd_hall` (sál, schůze), `protest_crowd` (demonstrace, Sofie 2013, pokřik), `demo_street` (demonstrace s pokřikem), `marching` (pochodující vojáci), `military_move` (přesun techniky), `band_far` (dechovka v dálce, 1. máj)

**sfx/ (36 efektů, max 30 s):**
- Doprava: `tram_pass` (tramvaj 105N), `tram_bell`, `tram_doors`, `tram_brakes`, `trabant`, `uaz` (sovětská buchanka), `steam_train`, `steam_start`, `steam_whistle`
- Byt: `phone_dial` (otočný číselník), `tv_crt` (pískání obrazovky, jen 0,3 s), `kettle_gas` (konvice na plynu), `gas_light` (zapálení sporáku), `coal_bucket` (uhlí do kbelíku), `lift_old` (starý výtah), `keys_lock` (klíče odemykají), `lock_old` (velký klíč), `dog_door` (pes za dveřmi), `alarm_mech` (mechanický budík), `vinyl` (gramofon), `sewing` (šicí stroj)
- Rádio a úřad: `radio_tune2`, `radio_sweep`, `morse`, `calc_print` (tiskací kalkulačka), `typewriter_bell`, `factory_bell` (zvonek na směnu, škola)
- Venku: `dog_far` (hlídací pes v dálce), `dog_guard`, `church_bells`, `church_hour` (věž odbíjí), `siren` (civilní obrana), `snare` (vojenský bubínek)
- Dav: `keys_jingle`, `keys_jingle2` (listopad 1989), `applause_big` (600 lidí)

## zvuky-curtain-3 (1. 12. 2026, díl 3) – sfx/
- Od uživatele (Pixabay): `crowd_laugh` (smějící se dav, 7,8 s), `crowd_laugh2` (2,4 s), `crowd_laugh3` (2,5 s; ASR zachytilo možná „yeah“ – jen potichu). Bez řeči ověřeno ASR.
- Syntetické náhrady (skript `claude/warsaw-1975-synth-sfx.py`): `engine_start` (diesel traktoru: startér, zakašlání, volnoběh), `trumpet_crack` (trubka praskne na vysokém tónu), `tape` (lepicí páska z role + plácnutí), `applause_far` (vzdálený potlesk z applause_big). Až budou nahrávky, nahradit.
- Engine má `SFX_TRIM` pro davy (smích .6–.7, vzdálený potlesk .55), aby seděly pod hlasem.
- POZOR (8. 12.): `zvuky-curtain-3.zip` v projektu není (ani skript `warsaw-1975-synth-sfx.py`). Engine pro tyto názvy použije vestavěnou syntetiku nebo zvuk chybí.

## Dobové zvuky od uživatele (zvukHis.zip a samostatné soubory)
Názvy souborů nejsou názvy enginu, proto je při rozjezdu zkopíruj do `<projekt>/sounds` pod názvem vlevo.
| název v enginu | soubor | poznámka |
|---|---|---|
| `tank_move` | kave_msri-tank-moving-sfx-319878 | tank jede |
| `tank_tracks` | u_3rdmeaw7un-tank-track-ratteling-197409 | řinčení pásů |
| `tank_shots_far` | freesound_community-distant-tank-shots-33735 | vzdálené výstřely tanku (jen naznačit) |
| `city_street` | freesound_community-ambient-street-noise-cars-passing-45179 | ulice s auty, ne pod interiér |
| `crowd_murmur` | YouTube Audio Library - Voices Murmur.mp3 (samostatný soubor) | šum davu |
| `anthem_radio` | 02_Sbor-a-orchestr-Narodniho-divadla…ogg.ogx (samostatný soubor) | česká hymna z rádia (díl 1968) |
| – | YouTube Audio Library - Gear Shift And Motor Start | řazení a start motoru (nákladní auto) |
| – | patolenin-sounds-of-the-city-central-park… | městský park (Ekvádor, poslechnout kvůli řeči) |
| – | freesound_community-water-tank-62060 | vodní nádrž, ne tank, k vozidlům nepoužívat |

## Syntetické zvuky (claude/synth_sfx.py)
`radio_static`, `radio_tune`, `radio_off`, `planes_far`, `shots_far`, `cash_register`. Vygenerovat skriptem do `~/mt-lib/sfx`.

## Obecná knihovna studia (mt-sound-library 1–4, sdílená s Mental Tips)
- **music:** calm 1–7, dreamy 1–3, tense 1–4, upbeat 1–2, meditate 1. Pro ComradeYou se hodí hlavně calm, dreamy (vzpomínka) a tense.
- **amb (21):** birds, birds_evening, birds_morning, breathing, cafe, candle_fire, clock, crickets, fire, fireplace, meadow, night_field, ocean, office, rain, rain_fading, rain_out, room, stream, wind, winter_wind
- **sfx (67):** alarm, bag_down, bell, blanket, bleeps, boom, bowl, car_horn, car_pass, chair_slide, chime, coffee_machine, coffee_pour, crack, cup_clink, curtain, ding, dishes, door_close, door_creak, doorbell, drip, gate_creak, glass_crack, gulp, heartbeat, knock, knock_soft, lamp_click, light_switch, mug, paper, pebble, pillow, pop, pour, rain_swell, rooster, scribble, sheep_baa, sheep_boing, sigh, snore, soft_whoosh, sparkle, splash, splash_big, spring, stamp, step, step_gravel, step_metal, step_wood, sting, stone_down, tape_click, thud, thunder_far, timer_ring, trumpet_hit, typewriter, ui_pop, whoosh, whoosh_air, wind_rise, window_open, yawn
- **sonniss-doplnek1:** breath_in, breath_out, bubble_pop, rewind, riser, soft_hit, step_street, traffic (+ 20 alternativ ve složce `alternativy`). Šířit mimo projekt se nesmí.
- Pro tento kanál se nehodí moderní a komické zvuky: coffee_machine, car_horn, car_pass, traffic, bleeps, ui_pop, sparkle, sheep_*, trumpet_hit, sting.

## Co chybí
- `sonniss-doplnek2.zip` instrukce zmiňují, v projektu ale není (pro tento kanál ho nepotřebujeme).
- Vyřazené po kontrole: `military_radio` (anglické americké vojenské hlášení), `shortwave_voices` (anglický radioamatér s vulgarismem).
- Nahrávky místo syntetických náhrad: start dieselového traktoru, trubka s prasklým tónem, lepicí páska.
- Případné další díly přidávej sem i do `comradeyou/ZVUKY-ROZSIRENI.md`.

## Soubory dílů z OpenFilmu (zapisuje scripts/oflib.py)
- petrov83/sounds/m10_tape.wav: "Reel-to-reel tape running", sound/reel-to-reel-tape-running-d477e9, CC0-1.0, 18 Dec 2026
- petrov83/sounds/orbit_whoosh.wav: "Soft air whoosh reveal", sound/soft-air-whoosh-reveal-367a40, CC0-1.0, 18 Dec 2026
- petrov83/sounds/teletype.wav: "Teletype chatter", sound/teletype-chatter-5633d4, CC0-1.0, 18 Dec 2026
- petrov83/sounds/data_ticks.wav: "Cascading data ticks", sound/cascading-data-ticks-eb5319, CC0-1.0, 18 Dec 2026
- petrov83/sounds/dish_slew.wav: "Servo Dish Slew", sound/servo-dish-slew-ef0a03, CC0-1.0, 18 Dec 2026
- petrov83/sounds/paper_turn.wav: "Paper page turn", sound/paper-page-turn-345463, CC0-1.0, 18 Dec 2026
- petrov83/sounds/stamp.wav: "Double rubber stamp thud", sound/double-rubber-stamp-thud-adcf24, CC0-1.0, 18 Dec 2026
- petrov83/sounds/pencil.wav: "Pencil writing on paper", sound/pencil-writing-on-paper-043733, CC0-1.0, 18 Dec 2026
- petrov83/sounds/typewriter.wav: "Rapid typewriter strikes", sound/rapid-typewriter-strikes-019dc9, CC0-1.0, 18 Dec 2026
- petrov83/sounds/room.wav: "Quiet apartment room tone", sound/quiet-apartment-room-tone-8d9811, CC0-1.0, 18 Dec 2026
- petrov83/sounds/whoosh.wav: "Light Whoosh", sound/whoosh-light, CC0-1.0, 18 Dec 2026
- petrov83/sounds/tick.wav: "Single dry wall clock tick", sound/single-dry-wall-clock-tick-502e23, CC0-1.0, 18 Dec 2026
- petrov83/sounds/wind.wav: "High altitude wind", sound/high-altitude-wind-1c878e, CC0-1.0, 18 Dec 2026
- petrov83/sounds/eye_ping_soft.wav: "Radar sweep ping" (sound/radar-sweep-ping-9f35ac) at -8 dB, peak -8.9 dBFS, 1.08 s, CC0, 19 Dec 2026
- petrov83/sounds/office83.wav: "Dusk office ambience", sound/dusk-office-ambience-4c0056, CC0-1.0, 19 Dec 2026
- petrov83/sounds/medal_pin.wav: "Three brass pin taps", sound/three-brass-pin-taps-ec0c66, CC0-1.0, 19 Dec 2026
- petrov83/~/mt-lib/music/mystery/p83_m1.wav: "Tense drone resolve", music/tense-drone-resolve-e71906, CC0-1.0, 19 Dec 2026
- petrov83/~/mt-lib/music/mystery/p83_m2.wav: "Calm documentary score", music/calm-documentary-score-775431, CC0-1.0, 19 Dec 2026
- petrov83/~/mt-lib/music/mystery/p83_m3.wav: "Night surveillance pulse", music/night-surveillance-pulse-a76692, CC0-1.0, 19 Dec 2026
- petrov83/~/mt-lib/music/mystery/p83_m4.wav: "Steady documentary loop", music/steady-documentary-loop-3ff3d9, CC0-1.0, 19 Dec 2026
- petrov83/~/mt-lib/music/mystery/p83_m5.wav: "Elegiac piano and cello", music/elegiac-piano-and-cello-0d4e62, CC0-1.0, 19 Dec 2026
- petrov83/~/mt-lib/music/mystery/p83_m6.wav: "Gentle documentary bed", music/gentle-documentary-bed-f9987b, CC0-1.0, 19 Dec 2026
- petrov83/~/mt-lib/music/mystery/p83_m7.wav: "Lonely felt piano", music/lonely-felt-piano-0fd6a0, CC0-1.0, 19 Dec 2026
