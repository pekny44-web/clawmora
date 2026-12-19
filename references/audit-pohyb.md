# Audit základů pohybu a kreslení postav (`engine/shots.py` – `Actor`, `engine/views.py`, `engine/selftest.py`)

## 1. Verdikt

Základy pohybu zdravé nejsou. Pohyb postavy není čistá funkce času. `Actor._draw` (ř. 440–1048) v jednom průchodu počítá plán akcí, lokomoci, posturu, sekundární pohyb i kreslení. Výsledek předává do `kit`/`views` přes zhruba 20 globálních proměnných a za běhu přepisuje sdílenou tabulku `ARM`. Stav se drží mezi snímky (`_spr`, `_ARM_ST`, `_exert`, `cur_x`), takže výstup závisí na pořadí vykreslení. To se týká segmentů, `--jobs`, `--shots` i samotných selftest pásů.

Otočka je jen výměna tří kreseb (front/profil/záda) se škálováním v ose x. Pás `00_walk.jpg` ukazuje tvrdý skok v jednom snímku. Selftest ho ale záměrně nepočítá jako chybu.

Selftest navíc nedoběhne (exit −15), takže v současné podobě nic neověřuje.

---

## 2. Hlavní problémy (podle dopadu)

### P1 – Pohyb není funkcí času: skrytý stav mezi snímky
- **Důkaz:**
  - Pružina vlasů `self._spr` se resetuje, pokud předchozí snímek nebyl o 0–0,07 s dřív (shots.py:731–737).
  - Vyhlazování paží `_ARM_ST` je klíčované na „předchozí vykreslený snímek“ (views.py:638–648).
  - `self._exert = t` se nastavuje jako vedlejší efekt kreslení chůze a schodů (shots.py:519, 551). Na něm pak závisí fáze dechu (398) i zadýchání (469).
  - Zrak a náklon hlavy čtou `cur_x` ostatních postav z jejich posledního vykreslení (574, 709). Výsledek tedy závisí na pořadí podle `a.y` v `draw_layer` (1362).
  - Během kreslení se mutují `self.look` a `self.d` (445).
- **Kořenová příčina:** chybí oddělení „vypočti pózu(t)“ od „nakresli pózu“. Sekundární pohyb se simuluje implicitně, podle toho, které snímky se náhodou kreslily.
- **Dopad na video:** jiný výsledek při renderu od půlky záběru (resumable segmenty, `--shots`, paralelní workery). Na hranicích segmentů hrozí skok vlasů nebo paží a jiný dech. Selftest pásy (`strip_sheet` kreslí snímky po řádcích, mimo pořadí) neukazují to, co bude ve videu.
- **Návrh opravy:**
  - Zavést `Actor.pose(t) -> PoseState` jako čistou funkci.
  - Sekundární pohyb (pružiny, paže, řetězy) počítat deterministicky: buď analyticky jako tlumené odezvy od známých událostí (to už se dělá u `_ARMSW`, ř. 747), nebo simulací s pevným `dt` od `shot.t0` s cache po snímcích.
  - `_exert` odvodit z plánu akcí (čas konce chůze nebo schodů), ne z kreslení.
- **Riziko:** střední. Změní se vzhled všech hotových epizod, i když jen málo.
- **Ověření:** nový test „pořadí“ v selftestu: snímek f vykreslený samostatně (čerstvý `Actor`) vs. sekvenčně musí dát shodnou masku (XOR ≈ 0).
- **Rozsah:** L. **Jistota:** POTVRZENO (z kódu).

### P2 – Globální boční kanály mezi `shots.py` a `kit`/`views` a mutace tabulky `ARM`
- **Důkaz:**
  - Do globálů se zapisuje v shots.py:765–777 a 1052–1053 (`_V._LEAN`, `_SITB`, `_CURVE`, `_FOOTX`, `_SWING`, `_ARM_T`, `_STANCE`, `_SIDE`, `_FOOT_DY`, `_HEMX`, `_KF._FACE`, `_HAND_DOWN`, `_ARMSW`, `_KT._RIM`, `_HXC`, `_HK`, `_CH._CUR`, `_CH._M`).
  - Ruční reset stejné sady je zkopírovaný dvakrát (864, 868) a chybí v něm `try/finally`.
  - Tabulka pozic `kit.ARM` se přepisuje za běhu: `_drift%d` (583–584), `'_sit_tr'` (658), `_mb_<id>` (298), `a+"_nh"` (797).
  - `turn_layers.th` slouží jako globální návratová hodnota (98, 100, 726, 841).
- **Kořenová příčina:** `draw_char`/`draw_view` nemá datovou strukturu pro pózu. Každá rychlá oprava přidala globál místo parametru.
- **Dopad na video:**
  - Výjimka uprostřed kreslení nechá stav „viset“ na další postavě nebo záběru (např. `_ARMSW` z ř. 747 se maže až na ř. 869).
  - Klíče `_drift%d` se sčítají přes `id(self)%100000` a mohou kolidovat.
  - `ARM` roste bez omezení.
  - Paralelní kreslení ve vláknech není možné.
- **Návrh opravy:** `PoseState` (dataclass) předávat do `draw_view(c, pose, look)` jako jediný vstup. Paže zadávat přímo jako `(elbow, hand, show)`, ne jako jméno v globální tabulce. `turn_layers` ať vrací `th` v n-tici.
- **Riziko:** střední. Mechanický, ale rozsáhlý refaktor `views`/`kit` (kit.py nebyl k dispozici).
- **Ověření:** selftest masky před a po refaktoru musí být bitově shodné (nejdřív dočasně zmrazit P1).
- **Rozsah:** L. **Jistota:** POTVRZENO.

### P3 – Otočka = výměna kresby v jednom snímku; selftest ji schovává
- **Důkaz:**
  - V obrázku `00_walk.jpg`, řádek „JUMP anna: outline (frame 27)“: −1 = front se 3/4 hlavou, +0 = plný profil s nohama v kroku. Řádek „frame 147“: profil → úzký front a pak rozšiřování.
  - Kód: `turn_layers` (90–127) zná jen úhly 0/90/180 a dvě výměny (60°/120°). Front se při 60° stáhne na `w≈0,69`, profil se roztáhne `w/.54≈1,27`.
  - Ř. 828–834 (mimo `RM_TURN_OLD`) vybere jedinou vrstvu, tedy tvrdý přepínač.
  - Selftest `find_jumps` (selftest.py:205–210) zahodí skoky kloubů v okně ±3 snímky kolem změny pohledu. Obrysový skok jen označí „[turn: drawing switch]“ a do `bad` ho nezapočítá (303). Výsledek je „0 jump(s), 2 drawing switch(es)“.
- **Kořenová příčina:** rig nemá mezikresbu 3/4 těla ani úhlově řízenou geometrii. Otočka se maskuje mrknutím a škálováním. Test byl upraven tak, aby tento stav prošel.
- **Dopad na video:** viditelné „cvaknutí“ postavy při každém rozejití a zastavení, přesně v nejsledovanějších momentech.
- **Návrh opravy:**
  - Přidat 3/4 pohled těla (torzo, nohy, paže), aby swapy byly 0→45→90→135→180 s menší změnou obrysu.
  - Lepší varianta: parametrizovat torzo a nohy úhlem (šířka, posun ramen/boků, pořadí blízké a vzdálené končetiny), aby se kreslily spojitě.
  - V selftestu měřit „switch“ zvlášť s vlastním prahem (např. obrys < 15 % plochy) a překročení počítat jako chybu.
- **Riziko:** vysoké (výtvarná práce, nové kresby).
- **Ověření:** pás walk. Řádky 27 a 147 nesmí mít červený rámeček a metrika switch musí být pod prahem.
- **Rozsah:** L. **Jistota:** POTVRZENO (obrázek i kód).

### P4 – Čtyři paralelní mechanismy chůze, duplikované a rozbíhající se, s konkrétními chybami
- **Důkaz:**
  - Chůze je řešena čtyřikrát: `acts`, `walk`, `enter`/`exit`, `moves` (_draw 475–529). `_chain_body` (330–360) je ručně opisuje.
  - `_chain_body` počítá rychlost vstupu bez `walk_slow` a bez `G_["speed"]` (348 vs. 494–496). Řetězy (šála, síťovka) tak dostávají jinou trajektorii, než jaká se kreslí.
  - **Chyba (VYSOKA):** dospělý s `moves` (interakce „approach“) a bez `walk`/`enter`/`acts` dojde při `walking=True` na ř. 521 k `abs(x - wx0)`, ale `wx0` se nastavuje jen na ř. 497–510. Výsledek je `UnboundLocalError`. (Ř. 751 už používá `locals().get('wx0', x)`, což naznačuje, že to tu někdo obcházel.)
  - **Chyba (VYSOKA):** u `exit:"right"` je směr obličeje `.7` jen pro `K(t, t1-1.1, 1) > 0` (526). Délka odchodu dospělého je ale `dur` (509), obvykle > 1,1 s. Postava tedy jde první část odchodu pozpátku v profilu a pak se v jednom snímku otočí.
  - `t0` se pro `moves` přepisuje (477) a dál ovlivňuje `tb > t0` (635, 665, 667, 668).
- **Kořenová příčina:** chybí jediný zdroj lokomoce (root x(t), směr(t), fáze kroku(t)).
- **Dopad na video:** pád renderu u interakcí, moonwalk na odchodu, rozjeté šály a síťovky, kroky ve zvuku (`sfx_events` → `_MOT.step_times`) mimo obraz.
- **Návrh opravy:** modul `locomotion` – při stavbě záběru převést všechny čtyři zápisy na seznam segmentů `Segment(t0, t1, x0, x1, profile)`. Odtud brát `x(t)`, `facing(t)`, `phase(t)`, `amp(t)` pro kreslení, řetězy i zvuk.
- **Riziko:** střední.
- **Ověření:** přidat do selftestu scény `approach` (interakce) a `exit_right`. Jumps = 0, `x(t)` z `_chain_body` musí být rovno x z kreslení.
- **Rozsah:** M. **Jistota:** obě chyby VYSOKA (čtení kódu, nespuštěno), duplikace POTVRZENO.

### P5 – Dopředná kinematika je zkopírovaná na 4+ místech a není konzistentní
- **Důkaz:**
  - `hand_world` (38–55), `hand_world_front` (58–66), `elbow_world_front` (69–75), `arm_target_front` (78–87) opisují mapování z `views.draw_view` (632–633: `fd`, `fu`, `.85`, `SH2`, `LL`, `wk`).
  - `elbow_world_front` a `arm_target_front` ignorují dětské `height`/`width` (srv. 64–65 vs. 74, 83).
  - `su` se uplatňuje různě (`*.6` vs. `*1`).
  - `_hsq`, lean, `_CURVE`, `_SIDE` posun x (776) ani vyhlazení paží (`_ARM_ST`) se do `hand_world*` nepromítají.
- **Kořenová příčina:** neexistuje jediná FK, která by z pózy vracela světové souřadnice kloubů.
- **Dopad na video:** držené předměty (dopis, hůl, svačina, krabice) „plavou“ vedle ruky, zvlášť u dětí, při kontrapostu a během vyhlazení paže. Uživatelské stížnosti v komentářích (782, 784, 788) jsou tento symptom.
- **Návrh opravy:** `rig/fk.py: joints(pose, look) -> {hand_l, hand_r, elbow_*, head, feet}` ve světových souřadnicích. Kreslení i rekvizity čtou totéž. Inverzní `arm_target_front` postavit nad stejnou FK.
- **Riziko:** nízké až střední.
- **Ověření:** selftest probe porovná zaznamenanou pozici `_hand` s `fk.joints` (tolerance 1 px).
- **Rozsah:** M. **Jistota:** POTVRZENO.

### P6 – `_draw` jako 609řádkový monolit: `locals()`, mrtvý kód, záplava `RM_*_OLD` přepínačů
- **Důkaz:**
  - `locals().get(...)` na ř. 695, 697, 702, 740, 751, 770, 960 kvůli podmíněně definovaným proměnným (`full_`, `amp`, `wx0`, `ph`).
  - `turn` je vždy `None` (715), takže ř. 898 je mrtvý kód.
  - Přepínač `xf_`/`_xfade` (824, 861) se nikde nenastavuje (mrtvá větev, jistota VYSOKA).
  - `face0` se čte (227), ale nikde nezapisuje.
  - Nejméně 12 env přepínačů čtených za každý snímek, často uvnitř smyček (`RM_TURN_OLD` 7×, `RM_STAIRS_OLD`, `RM_SETTLE_OLD`, `RM_SKIRT_OLD`, `RM_SIT*_OLD`, `RM_HANDS_OLD`, `RM_BREATH_OLD`, `RM_TALK_BOB_OLD`).
  - `t` se kvantuje na dvojky (451) až po výpočtu `act_state` (443), takže pozice běží plynule, ale póza „na dvojky“.
- **Kořenová příčina:** každá oprava přidala vrstvu přímo do kreslicí funkce a starou cestu ponechala za přepínačem.
- **Dopad na video:** nepřímý, ale zásadní. Každá další oprava rozbije jinou větev. Počet kombinací přepínačů nelze otestovat.
- **Návrh opravy:**
  - Rozdělit na vrstvy (viz bod 4), každá jako čistá funkce `(plan, t) -> příspěvek k PoseState`.
  - Staré cesty `RM_*_OLD` po ověření selftestem smazat.
  - `t` transformovat (slowmo, twos) jednou, na vstupu `pose(t)`.
- **Riziko:** střední.
- **Ověření:** selftest na každém kroku, masky shodné.
- **Rozsah:** L. **Jistota:** POTVRZENO.

### P7 – Selftest: nedobíhá, nic neukládá průběžně a měří jinak, než se renderuje
- **Důkaz:**
  - `report.txt` se zapíše až na konci (selftest.py:306). Po zabití nezůstane nic kromě JPG.
  - `strip_sheet` vykreslí pro každý řádek 9 plných snímků přes `R.draw_frame`, bez cache. Překrývající se řádky (141 a 147) se kreslí znovu.
  - `measure_shot` kreslí každý snímek s nahráváním do `PictureRecorder` a rastruje masku přes `toarray()` pro každou postavu.
  - `FPS_ = 30` je napevno (28) a `t = f / FPS_` (144) nezávisí na FPS enginu.
  - `Probe` monkeypatchuje moduly natrvalo (nikdy se nevrací).
  - Výjimka při kreslení se jen vypíše (147) a test pokračuje, takže pád v kreslení se nepočítá jako chyba.
- **Kořenová příčina:** test byl dopsán jako nástroj na obrázky, ne jako rychlá a spolehlivá brána.
- **Dopad:** nulová ochrana proti regresím (viz bod 3).
- **Návrh opravy:**
  - Průběžný zápis reportu po scénách.
  - Časový rozpočet na scénu.
  - Cache renderovaných snímků v `strip_sheet`.
  - Výjimka = chyba.
  - Rychlý režim (měření bez pásů, pásy jen u nálezů).
  - Volitelně scény paralelně v procesech.
- **Riziko:** nízké.
- **Ověření:** `selftest` doběhne pod stanovený limit a vrátí 0 nebo 1, nikdy −15.
- **Rozsah:** S–M. **Jistota:** POTVRZENO.

### P8 – Řetězy (šála, síťovka, šátek) – možná kvadratická cena
- **Důkaz:** `_CH.Chain(k_, body_fn, self.sh.t0)` a `.at(t)` (809–810). Body funkce `_chain_body` při každém volání spouští celé `act_state`.
- **Kořenová příčina:** nejistá. `chain.py` jsem neviděl. Pokud `at(t)` simuluje od `t0` při každém volání nebo při skoku zpět v čase, je cena O(n²) a strip render mimo pořadí ji násobí.
- **Dopad:** pomalé scény `netbag`, `scarf`, `headscarf`, `chain`, a pravděpodobně i příspěvek k timeoutu.
- **Návrh opravy:** cache stavů řetězu po snímcích (pevné `dt`), `at(t)` = lookup.
- **Ověření:** profilovat scénu `scarf` (cProfile).
- **Rozsah:** S. **Jistota:** NEJISTE.

---

## 3. Proč selftest končí s exit −15

- Python sám ukončuje přes `sys.exit(0/1)` (`__main__.py`:46). Neodchycená výjimka by dala kód 1 a traceback, OOM killer by poslal SIGKILL (−9). **−15 = SIGTERM zvenčí.** Po 37 s ho téměř jistě poslal časový limit nadřazeného běhu (`timeout` nebo CI/agent wrapper, výchozí signál `timeout` je právě TERM). Samotný wrapper v podkladech není. Jistota, že jde o vnější limit: VYSOKA. Kdo přesně ho poslal: NEJISTE.
- **Proč se limit vyčerpá:** za 37 s doběhla jen první scéna (`walk`, 7 s záběru, cca 210 snímků) z 10. Řádek pro druhou scénu `turn` se už nevypsal. Cena jedné scény:
  1. **Měření:** cca 210 snímků, každý se kreslí do `PictureRecorder`, přehraje do masky 960×540, `makeImageSnapshot().toarray()` a XOR.
  2. **Pásy:** 5 řádků × 9 = 45 plných renderů 720p (`R.draw_frame` s pozadím, světlem, gradingem), bez cache a s duplicitami.
  3. Úvodní `R.setup` a `prepare()` (pozadí, světelné mapy, `prepare_far`, `depth_bg` s `gaussian_filter` na celém plátně).
- Fontconfig warning jen ukazuje, kde proces právě byl (inicializace fontu v `strip_sheet` nebo v další scéně). Není to příčina.
- Report se zapisuje až na konci, takže přerušení zničí celý výsledek.
- **Oprava:** viz P7. Po jedné scéně zapisovat a flushovat, cache snímků v pásech, rychlý režim bez pásů, rozpočet na scénu, případně `--jobs`. Přepínač `--only walk` funguje už teď a hodí se jako dočasný obchvat.

---

## 4. Cílová architektura (stručně)

```
story spec ──► ActPlan (build 1×/záběr)            motion/plan.py
                 segmenty: walk/turn/sit/stand/coat_off/… s t0,t1, parametry
                 + beats (emoce, póza, pohled) normalizované na časovou osu
      │
      ▼  pro snímek t (po slowmo/twos – jediná transformace času)
Locomotion(plan, t)  ► root x, y, facing, view_angle, phase, amp   motion/locomotion.py
PoseLayers(plan, t)  ► postura, dech, idle, gesta, pohled, follow-through  motion/layers/*.py
                       (každá vrstva čistá funkce → aditivní příspěvek)
Secondary(cache)     ► vlasy, švih paží, řetězy: deterministická simulace
                       s pevným dt od t0, cache po snímcích    motion/secondary.py
      │
      ▼
PoseState (dataclass, neměnný)                      rig/pose.py
      │
      ├─► FK: joints(pose, look) → svět. souřadnice   rig/fk.py
      │        (rekvizity, interakce, selftest, kamera)
      └─► Renderer: draw_figure(c, pose, look)        render/figure.py
               – žádné globály; pohled = úhel (0–180), 5 kreseb nebo parametrický torzo
               – rekvizity přes attach(fk.joint, prop)      render/props_attach.py
```

Pravidla:
- `pose(t)` nesmí záviset na předchozím vykreslení.
- Interakce mezi postavami čtou `other.pose(t)`, ne `cur_x`.
- Selftest testuje `PoseState`/FK přímo (rychle, bez rastru) a masku jen jako druhý detektor.

---

## 5. Doporučené pořadí oprav (každý krok samostatně ověřitelný)

1. **Selftest jako spolehlivá brána (P7, S–M).**
   - Co: průběžný report, rozpočet na scénu, cache snímků v pásech, výjimka = chyba, `FPS_` z enginu, samostatná metrika „switch“ s prahem.
   - Ověření: celý selftest doběhne, exit 0/1. Walk hlásí 2 switch nad prahem (očekávaná chyba, odpovídá obrázku).
2. **Test determinismu (S).**
   - Co: přidat kontrolu „snímek f samostatně vs. sekvenčně“.
   - Ověření: dnes musí selhat na scénách s chůzí (`_spr`, `_ARM_ST`, `_exert`). Tím se potvrdí P1.
3. **Okamžité chyby (P4, S).**
   - Co: `wx0` u `moves`, směr u `exit:"right"`, `t0` shadowing.
   - Ověření: nové scény `approach` a `exit_right` v selftestu bez pádu a bez skoku.
4. **Jediná lokomoce (P4, M).**
   - Co: `locomotion.py`, napojit `_draw`, `_chain_body` a `sfx_events`.
   - Ověření: selftest masky shodné na walk/turn/sit/stand. Kontrola `x_chain(t) == x_draw(t)`.
5. **Odstranit skrytý stav (P1, M–L).**
   - Co: pružiny a vyhlazení paží jako deterministická simulace s cache. `_exert` z plánu.
   - Ověření: test z kroku 2 projde, jumps stále 0.
6. **`PoseState` + konec globálů a mutací `ARM` (P2, L).**
   - Ověření: masky bitově shodné s krokem 5.
7. **Jediná FK (P5, M).**
   - Ověření: probe `_hand` vs. `fk.joints` ≤ 1 px. Rekvizity v selftestu (přidat scénu s dopisem a hůlkou) bez odchylky.
8. **Rozdělit `_draw` na vrstvy a smazat `RM_*_OLD` (P6, L).**
   - Ověření: po smazání každého přepínače selftest beze změny.
9. **Otočka (P3, L).**
   - Co: 3/4 kresby nebo parametrický úhel.
   - Ověření: pás walk/turn. Metrika switch pod prahem, žádný červený rámeček na framech 27/147.
10. **Výkon řetězů (P8, S)** po profilování. Lze kdykoli dřív, pokud krok 1 ukáže, že brzdí.

Kroky 1–3 jsou levné a hned zvyšují bezpečnost.

---

## Stav kroku 4 – jediná lokomoce (7. 12. 2026, hotovo)
- `engine/locomotion.py`: `at(actor, t, A, emotion)` = jediný zdroj kořenové dráhy (x, chůze ano/ne, začátek chůze `wx0`, směr) pro všechny čtyři zápisy: `acts`, `walk`, `enter` / `exit`, `moves`. Tělo funkce je kód, který dřív ležel v `_draw` (stejné pořadí, stejná čísla).
- Čtou ji: `_draw` (kreslení), `_chain_body` (šála, síťovka, šátek, sledování kamerou, pružina vlasů a lemu), `_walking_at` (zadýchání), `sfx_events` (kroky jen tam, kde tělo opravdu je). `hip_reach()` = posun boků k židli při sedání a vstávání (stejný vzorec jako v `_draw`).
- `_chain_body` nově bere i `slowmo`, `walk_slow`, rychlost chůze postavy (`gait`), schody a `moves`.
- Vypínač `RM_LOCO_OLD=1` vrátí staré oddělené kopie (kreslení se nemění ani s ním).
- **Ověřeno:**
  - Pásy selftestu `walk`, `turn`, `sit`, `breath`, `netbag`, `two`, `scarf`, `headscarf`, `approach`, `exit_right` jsou bajtově shodné s kódem před změnou.
  - `stand` a `chain` se liší o 31 a 38 px celého archu: lem a ruka se teď zpozdí za boky při vstávání (pružina dostává skutečnou dráhu).
  - Nová kontrola selftestu `LOCO`: v každém snímku je kotva řetězu a kamery ≤ 0,5 px od nakreslené postavy. Se starým kódem hlásila odchylku až 273 px (`enter_old`: stará žena přichází zleva) a 20,6 px (`chain`: sedání a vstávání); s novým 0.
  - Nové scény `enter_old` a `walk_field`.
  - Celkem 14 scén, 0 skoků (kromě známého falešného poplachu `exit_right`), 0 rozdílů pořadí, 0 LOCO. Zbývající hlášení jsou přepnutí kresby při otočce (P3).
- **Zbývá:**
  - `_walking_at` a `sfx_events` berou emoci ze story, ne z herecké vrstvy, takže při změně emoce uprostřed chůze se rychlost může nepatrně lišit.
  - Schody se do kotvy řetězu promítají jen v ose x, výška ne.

## Stav kroku 5 – skrytý stav mezi snímky (7. 12. 2026, hotovo)
- Už dřív 7. 12.: pružina těla `_spring_at` (pevná mřížka 1/120 s od začátku záběru, `RM_SPRING_OLD=1`), námaha `_exert_at` z plánu chůze (`RM_EXERT_OLD=1`), vyhlazování paží `_ARM_ST` vypnuté (`RM_ARMSMOOTH_OLD=1` ho vrátí), propad hlavy `_hsq` se nuluje každý snímek.
- Nově:
  - **Pohled na druhou postavu** (oči + náklon hlavy) četl `cur_x` druhé postavy = její poslední nakreslený snímek (jiný snímek, nebo výchozí x, když se snímek kreslil sám). Teď `Actor.root_x(t)` = kořenová dráha z `locomotion` přes `_chain_body` (LOCO ≤ 0,5 px). Kdo jede na vozidle (`ride`), čte dál `cur_x` (nastavuje se v témže snímku). Vypínač `RM_GAZE_OLD=1`.
  - **Hrnek odložený na stůl** (`pose: cup` + `stand`) se pamatoval jen ze snímků, kdy postava stála na místě; snímek kreslený samostatně po odchodu hrnek ztratil. Teď `Actor._mug_at_t(t, A)`, čistá funkce času, stejné pravidlo. Vypínač `RM_MUG_OLD=1`.
  - **Usrknutí před odložením hrnku:** když odložení začalo uprostřed usrknutí, ruka skočila o 120 px v jednom snímku (dřív to schovával vyhlazovač paží). Rozpitý doušek se teď během 0,6 s před odložením plynule spustí dolů. Vypínač `RM_SIPPUT_OLD=1`.
- Nové scény selftestu: `pass` (muž projde kolem ženy, ta se dívá), `mug` (vstane od hrnku a odejde).
- **Ověřeno (PYTHONHASHSEED=0):**
  - Starý kód na nových scénách: `pass` 4 rozdíly pořadí, `mug` 2 rozdíly pořadí + skok ruky 120 px. Nový kód: 0 / 0 / 0.
  - 14 starých pásů selftestu bajtově shodných s kódem před změnou; `stills` examples/test bajtově shodné.
  - Celkem 16 scén: 0 skoků (kromě známého `exit_right`), 0 rozdílů pořadí, 0 LOCO; zbývá 33 přepnutí kresby při otočce (P3).
  - Prohlédnuto: pás `mug` – hrnek zůstane na stole i po odchodu.
- **Zbývá / nalezeno:**
  - Konec sedání závisí na zarovnání mřížky snímků s absolutním časem: `selftest --only stand,chain` (záběr začíná v 7,5 s) hlásí v `chain` skok obrysu 4,4 % v jednom snímku na konci sedání (`_sit_tr` → sedící póza), v plném běhu ne. Je to i ve starém kódu. Patří ke kroku 6 (tabulka `ARM["_sit_tr"]` se přepisuje za běhu).
  - Postranní kanály uvnitř jednoho snímku (`_stance`, `_sit_dy`, `_lean`, `_paper` … přes `__dict__.pop`) a globály `kit`/`views` zůstávají – krok 6 (`PoseState`).
