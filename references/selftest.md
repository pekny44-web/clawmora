# Selftest a měření skoků (1. 12. 2026, plán etapa 0)

- `python3 -m engine selftest [P] [--only walk,sit] [--thr 1.0]` – testovací projekt (výchozí `~/rm_selftest`, rozlišení 720) se scénami walk, turn, sit, stand, breath, netbag, two, chain v `berlin_kitchen`. Pro každou scénu `work/selftest/NN_jmeno.jpg`: řádky po 9 snímcích (1/30 s) kolem začátku a konce každé akce a kolem každého nalezeného skoku (červený rámeček). Zpráva `work/selftest/report.txt`. Návratový kód 1, když najde skok. Celá sada ~4 min na 2 jádrech.
- `python3 -m engine jumps <P> [--shots 3,7] [--thr 1.0]` – totéž měření na skutečném dílu, bez renderu.
- Měří se z kreslení: každé volání `kit._hand`, `kit.draw_shoe`, `kit._eye_adult` a `views._hair_back_view` zapíše bod plátna. Skok = jeden snímek s krokem > 6 px a mnohem větším než kroky kolem. Maska postavy: skok = jeden snímek, kdy se změní mnohem víc obrysu než okolo. Mrknutí ho nespustí.
- `[turn: drawing switch]` = do 3 snímků od výměny kresby (zepředu / profil / zezadu), nepočítá se jako skok.
- Cache segmentů obsahuje `ENGINE_HASH` (hash `engine/*.py` + přepínačů `RM_*`). `RM_SEG_HASH_OLD=1` = starý klíč.
- Od 14. 12. 2026 klíč segmentu obsahuje i soubory `engine/data/` (verbs, coats, faces, chars …) a všechny klíče story.json kromě těch, které mění jen zvuk nebo jméno souboru (`shots`, `cast` – ten se bere po záběrech –, `title`, `mood`, `mood_sections`, `music*`, `ambience`, `voice_fx`, `riser`). Změna `look`, `palette`, `accent`, `film_grain` a dalších tedy záběry překreslí sama; nový klíč je v klíči automaticky. `RM_SEGLOOK_OLD=1` = postaru. První render po změně jednou překreslí všechny segmenty.

## Stav
- 1. 12. noc: selftest 34 → 6 skoků (otočky opraveny, `RM_TURN_OLD=1` = postaru). v8 (1. 12. odpoledne) dává stejných 6.
- 3. 12.: 6 → 0. Opraveno: (1) ruce ~20 px na konci dosednutí a na začátku vstávání – při sedání se nohy ohýbají, ale švih paží
  z chůze se z nich počítal dál (`RM_SITSWING_OLD=1`); (2) ruka 7 px, když končil klidový „drift“ ruky k břichu – drift ztrácel
  posun ruky podle stoje (`kit._downish`, `RM_DRIFT_OLD=1`; skok se objevoval jen podle pořadí scén, protože drift jde podle
  absolutního času); (3) obrys 3 % v prvním snímku sedání – stín pod chodidly zmizel naráz, teď slábne s dosedáním
  (`RM_SITSHADOW_OLD=1`); (4) druhá ruka a sukně při dosednutí / vstávání přechází plynule (`RM_SITTWIN_OLD=1`, `RM_SITSKIRT_OLD=1`).
- Výsledek 3. 12.: selftest 0 skoků (8 scén). Posledních ~2 % obrysu na konci vstávání zmizelo s plynulou sukní.

## 24 fps (9. 12. 2026)
- `RM_FPS=24` přepne celý engine na 24 snímků/s (výchozí dál 30). Opraveno, co počítalo snímky místo času: otočka celé postavy (`charfmt.turn_at` teď dostává čas v 30fps snímcích, takže trvá stejně dlouho), minimální držení tvaru pusy (~0,1 s), délka záběru v `compose.py`, rychlost věci v `art_props.py`; cache `work/mouth.json` si pamatuje fps. `RM_FPS24FIX_OLD=1` = počítání ve snímcích jako dřív.
- Selftest při 24 fps: char_walk, char_netbag, char_chain, char_eva, char_cup, depth_set_* 0 skoků. Starý rig (walk, turn, sit, stand, mug) hlásí přepnutí kresby stejně jako při 30 fps (opuštěný rig, ne kvůli 24 fps).
- Zbývá: `char_chain` za `mug` a `char_walk` (záběr začíná v 15 s) hlásí při 24 fps změnu obrysu 7,8 % v **posledním snímku záběru** (oči a tmavý díl kabátu, otočka na konci chůze začne přesně ve střihu). Samotný záběr a 30 fps jsou čisté; divák to neuvidí, protože hned je střih. Neopraveno.
- Doporučení: dál 30 fps. 24 fps funguje, ale pohyb je zrnitější a test pokrývá jen celé postavy.
