# Camera keys, hand-held, vertigo (3. 12. 2026, P3, engine/camx.py)

Skill `kamera-strih-efekty` §5: motivated moves only; big moves (fast push, snap zoom, vertigo) only at turning points,
within the profile's limit; hand-held only in fear / chaos / POV.

```json
"cam": {
  "keys": [{"at": "+0", "zoom": 1.0, "focus": [960, 545]},
           {"at": "window", "zoom": 1.3, "focus": "anna"},
           {"at": 0.95, "zoom": 1.15, "focus": [1000, 560], "ease": "out"}],
  "handheld": 1.0,
  "vertigo": {"at": "radio", "dur": 1.5, "bg": 1.35, "who": "anna"}
}
```
- `keys`: any number; `at` like every cue (word, fraction, "+s", "-s"). Before the first key the camera holds it, after
  the last it holds the last. `ease` = how the camera arrives at that key: `inout` (default), `in`, `out`, `linear`,
  `hold` (a jump inside the shot on that word). `focus` = [x, y] or a cast id: follows that character's head (computed
  from its path, not from the last drawn frame, so stills and renders agree). Keys replace zoom / focus / move; the slow
  drift stays (`"drift": false` = off). `rot` per key is allowed but a rotated world draw is ~3x slower.
- `handheld`: number (amplitude, 1 = ~6 px at 1080) or `{"amp", "at", "until", "rot"}`. Deterministic per shot (three
  sines ~0.8 / 1.7 / 3.9 Hz + 0.3 % zoom breathing), eased in/out over 0.35 s. Works on pov shots too (on top of
  their slow breathing). `plan` warns unless the shot has `"mode": "fear" | "pov" | "chaos" | "dream"` or kind `pov`;
  story `"camera": {"handheld": false}` forbids it.
- `vertigo` (dolly zoom): the room behind the subject scales 1 -> `bg` around the subject's head over `dur` s
  (`bg` > 1 the world closes in, < 1 it falls away; 0.5-2.0), the subject keeps its size and place, the `fg` layer goes
  the other way. Works on every set shot (baked-light path: the room is warped separately; plain path: room and figures
  on two cameras). In closeups keep `bg` >= 0.8 (the blurred room is only padded so far).
- Big moves are counted in `plan`: vertigo, push_face / pull_face, key zoom change >= 25 % in < 1.5 s. Limit = story
  `"camera": {"big_moves": N}`, default 3 for `"look": "period"` (ComradeYou profile).
- Test 3. 12. (t4): keys follow a walking figure; vertigo 1.35 in a wide (figure fixed, room grows), 0.8 in a closeup
  (room falls away); hand-held on fear + pov; lint flags hand-held without mode. Without the new fields stills are
  pixel-identical to P2; selftest walk / scarf 0 jumps.

## Camera profile switches (3. 12. 2026, P6)

Project instructions v7 sec. 11: a static shot and a clean cut are the default; nothing the engine adds on its own may move the
camera. Everything sits in the story's `"camera"` object; a story without these fields renders exactly as before.

```json
"camera": {"auto_push": false, "drift": false, "whip": false, "stamp_shake": false,
           "shot_min": 1.0, "hook_min": 1.0, "shot_max": 10.5, "big_moves": 3}
```
- `"auto_push": false`: no default push-in (every shot used to zoom 1.0 -> 1.03-1.10 on its own: wide 7 %, closeup / medium /
  ots 5 %). A shot still moves when it asks for it: `"cam": {"move": ...}`, `"zoom": [a, b]`, `keys`. It also makes the static
  shot the declared default for `plan`: a shot marked `"hold": true` may sit with no action and may run past `shot_max`
  (waiting, silence); the hint "move the camera / add a slow push" is no longer offered; a locked-off `"cam": {"zoom": [1, 1]}`
  does not count as an action or as "the same camera move as the shot before".
- `"drift": false`: no slow floating drift (same as the older story-level `"drift": false`; a shot's own `"drift"` still wins).
- `"whip": false`: no automatic whip pan + whoosh on a change of place; `"whip": true` on a shot still forces one.
- `"stamp_shake": false`: a `stamp` (shot or `table` item) lands with its thud but without the 0.35 s camera shake. Per stamp:
  `"stamp": {"text": ..., "shake": false}` / `true`.
- `"shot_min"` / `"hook_min"` / `"shot_max"` (s): the limits of the `CHECK: shot N: X s` line (defaults 3.9 / 1.9 in the first
  15 s / 10.5). Inserts were never counted as shots.
- Shot `"repeat": true`: a deliberate repetition (ritual, time passing, the same composition with one change). Silences "same
  kind as the shot before", "same camera move as the shot before" and "two closeups of X in a row".
- Not switchable: a `pov` shot always breathes (zoom +3 %, a few px, +-0.25 deg).
- Test 3. 12. (t6, six shots, two sets, a stamp, a 12 s hold): without the fields `plan` text, the contact sheet and all 1035
  animatic frames are identical to P5; with the profile every shot starts and ends at zoom 1.000 on (960, 545), no drift, no
  whip, the stamp keeps its thud and has no shake; selftest 10 scenes 0 jumps.

## Gramatika záběrů - měření (11. 12. 2026, PLAN-PRACI W3.1)

Jen měří, obraz se nemění (`engine/grammar.py`, Muse: větev `muse/gramatika-zaberu-kamery` §2, §5, §7). `plan` vypíše řádky
`GRAMMAR:` a zapíše `work/grammar.json`; `report` z něj přidá řádky tabulky a varování (dnes nikdy chybu; `grammar.size_bands` a `legible_min_pct` smí blokovat od jeho slova 12. 12. 14:47, blokovat bude gcheck na postaveném story.json = Fable úkol 7, do té doby se varování GRAMMAR bere jako chyba). `RM_GRAMMAR_OLD=1` = nic.
- Hraný záběr = druh mimo FILE / CARD (seznamy v engine/report.py). Velikost: closeup -> close, medium, ots, pov, skyline -> xwide;
  ostatní z výšky hrdiny na obrazovce (chodidla - temeno = s × fig_px × zoom / 1080) v prvním z 11 bodů záběru, kde je hrdina
  v obraze (`Actor.root_x`; kdo přijde později, měří se, až přijde; kdo v obraze není vůbec = wide). Pásma gates
  `grammar.size_bands`: < 25 % xwide, ≤ 55 % wide (po zaokrouhlení na 0,1), < 75 % mlong, < 110 % medium, jinak close.
  `RM_GRAMMARIN_OLD=1` = měření při střihu i mimo obraz a wide pod 55 % (stav 5fa765a).
  Záběr bez postavy = wide. Hrdina = postava se jménem z brief.md / stav.json, jinak nejvyšší.
- Původ zoomu (poměr konec / začátek bez driftu): written (`move`, `keys`, ručně psané `cam.zoom`), build (`_depth`: jen
  zoom + stojící focus, poměr 1,04, multiplane), auto (bez `cam`, výchozí nájezd druhu), none.
- Kontroly: G1 podíl xwide + wide nad stropem formátu (`grammar.wide_share_max`), G2 běh stejné velikosti nad
  `shots.same_frame_run_max` (FILE / CARD běh ukončí), G3 sousední hrané záběry se stejnou velikostí, stranou pohledu i třetinou
  obrazu, G4 hrdina pod `legible_min_pct` v kterémkoli z 5 bodů záběru, G5 zoom bez napsané kamery, G6 nejčastější poměr zoomu
  (po 0,005) nad `uniform_zoom_share_max` %, G10 záběr bez děje a bez napsaného pohybu kamery delší než `animatic.static_max_s`
  (build / auto zoom se nepočítá). Čísla jsou Musin návrh, ne jeho rozhodnutí (`_src` "warn").
- Navíc řádek druhů a nejdelšího běhu jednoho druhu (tak počítala Muse).
- Tunel 57 (HEAD ea08030): druhy wide 47 / 51, běh jednoho druhu 9 (záběry 20-28) = Musina čísla sedí. Velikosti: wide 22, mlong 23,
  medium 4, close 2; nejdelší běh stejné velikosti 5. Jeho receptové celky mají postavu na ~59 % (mlong): story.json drží `s`
  ze starší, menší kresby (`kit.fig_px`), postavy dnes měří 1,85-1,89 m. Ověřeno na snímcích záběrů 13 (45 %) a 47 (~57 %).
  Nový build téhož shot listu (zkušební kopie) dá receptový celek na 55,0 % = wide; díl samotný se neměnil (jeho „Jj“ 16:43).
  Zoom: written 11, build 21, auto 19; x1,040 ve 22 / 51.

## Pokrytí enginu - měření (11. 12. 2026, PLAN-PRACI W3.2)

Jen měří, obraz se nemění (`engine/grammar.coverage`; jeho věta 08:35 „nebudeme využívat 80 procent enginu a budeme brečet, že se
postavy nehýbou“; Muse §9.2: řádek pokrytí patří vedle gramatiky). `plan` vypíše `GRAMMAR: coverage …` (souhrn + řádek na
kategorii, nejvýš 6 nejčastějších názvů, „never:“ u kategorií do 15 položek), celé seznamy v `work/grammar.json` → `coverage`;
`report` přidá 8 řádků tabulky (bez varování; WARN jen když coverage v grammar.json chybí). `RM_COVERAGE_OLD=1` = nic (= 118d1c1).
- Počítá se v záběrech, co story napíše (insert se počítá se svým záběrem), proti tomu, co engine má:
  kinds (`kind` / `shots.KINDS`), poses (každé `pose` v postavě, beats, from + pózy `preset` / `kit.POSES`), interactions
  (`interact` type / Shot.GAP + look), acts (`acts` do, `walk`, `pass`, `mocap` / `grammar.ACT_DOS`), held (`holding` + `prop`
  interakce / `props.ICONS`), props (`props` icon / ICONS), sets (`set` / `sets.SETS`), camera (`cam.move` preset, `keys`,
  `handheld`, `vertigo`, `zoom` = napsaný zoom, `focus` = napsaný posun ohniska / `grammar.CAM_MOVES`). Build ×1,04 a auto push
  se nepočítají (nikdo je nenapsal). Pózy, které si vezme interakce nebo akt sám, se nepočítají. Neznámý název = „unknown“.
- Tunel 57 (záběry 70): kinds 5/27, poses 12/45, interactions 0/6, acts 3/10 (walk 32, pass 6, wait 1), held 9/182,
  props 15/182, sets 10/46, camera 2/15 (zoom 11, focus 5). Ověřeno proti story.json nezávislým přepočtem.
- Fable 11. 12. 17:58 ($1,78, docs/fable/FABLE-POKRYTI-OVLADANI-2026-12-11.md) našel 4 platné chyby první verze (inserty, posun ohniska,
  `pass`, chybějící coverage bez varování); 3 jeho nálezy neplatily (zoom mimo `cam`, „look“ dvakrát, presety slow / push_soft).

## Spodní hranice pokrytí (11. 12. 2026, W7.4, Fable B, jeho „Vše“ 18:39)

Jen varování, nikdy neblokuje, obraz beze změny. gates.json `grammar.coverage` = hranice po formátech (`_src` warn, odhad z jednoho dílu,
přepočítat po dalším): C1 akty kromě walk / wait, C2 typy interakcí, C3 pózy, C4 napsané druhy kamery, C5 % hraných záběrů s akcí těla
(akt mimo walk / wait, interact, mocap, póza v beats), C6 % hraných záběrů s mocapem. Pod hranicí `plan` vypíše
`GRAMMAR: C<n> <co> <má>, floor <FORMÁT> <chce>: rows <ID> give a reason (<sloveso> -> <recept>)` nebo `: no row gives a reason`
(platná odpověď, nic se nevnucuje); `report` dá řádek WARN a operátor odpoví pod `## Verdict` (opraveno, nebo důvod).
Důvod = sloveso v buňce `act` řádku SCENE (bez cue slov `@"…"`), jehož záběr to ještě nekreslí, podle jedné tabulky `grammar.VERBS`:
předá / podá (`hands … to`, `holds out`, `takes it`) → `deal hand=`; `sits` → `sit`; argues / explains / shouts / waves / drinks /
digs / runs → `act clip=` přes `mocap-find`; objetí → `interact` ručně, až W5.1 ukáže, že objetí čte. `work/grammar.json` → `floors`.
Tunel 57 (SIX): C1 1/4 (řádky 6, 23, 48), C2 0/1 (řádek 33), C3 12/14 (žádný důvod), C5 33/50 %, C6 0/10 %; C4 2/2 splněno.
`RM_COVFLOOR_OLD=1` = bez hranic (výstup `plan` shodný s 5b147d5 ověřen).

## Gramatika do videa: políčko framing (12. 12. 2026, Fable úkol 1, jeho slovo 14:47)
Plán: docs/fable/FABLE-GRAMATIKA-DO-VIDEA-2026-12-12.md (úkoly 1–9; build nese gramatiku sám, bez ruční úpravy).
- `lint-shots` čte `framing` přísně: SCENE `velikost, strana, třetina[, push|pull]`. Velikost `xwide|wide|mlong|medium|close|ots|pov`; strana `front|3/4 L|3/4 R|profile L|profile R|behind|two` (`3/4 two` = `two`, u ots `behind <jméno>`, u pov volně); třetina `left|center|right|crosses|empty` (`left third` = `left`; `crosses` jen u xwide/wide/mlong). FILE / PHOTO / CARD: `insert|close, <co>`. Jinak ERROR. Řádek dostane `size`, `side`, `third`, `cam` (pro další úkoly).
- Hrdina záběru = koho kreslí recept (`act pavel`, `deal postman,pavel`), ne jméno v textu akce. Když text akce jmenuje hrdinu a recept ho nekreslí (nebo naopak), ERROR.
- `recipes._cues`: cue slovo v act i changes je jedno (dřív dva beaty na „spark“).
- Stejný postup jinde: shot size jako podíl postavy na výšce snímku a pozice na obrazovce (třetiny) jsou základ automatické kamery v literatuře (Ronfard, Prose Storyboard Language; Unity Cinemachine Position Composer: cílová pozice na obrazovce).
- `RM_FRAMECELL_OLD=1` = volný text a hrdina z textu akce, cue slova se neslučují.
- Sousední SCENE záběry se liší aspoň ve `grammar.neighbour_diff_min` (2) ze tří: velikost, strana, třetina; jinak ERROR v `lint-shots` (12. 12., Fable kontrola cy-grammar bod 4, jeho „Jj“ 15:27; `RM_NEIGHBOUR_OLD=1` = vypnuto). Dřív chyba jen při shodě všeho.
- `lint-shots` hlídá i skill cy-grammar: přes strop slov (`engine/gate.py` CAPS) nebo odkaz na klíč `shots.*` / `grammar.*`, který gates.json nemá = ERROR (`RM_SKILLCAP_OLD=1` = vypnuto). Kopii cy-grammar na jeho účtu porovná s repem bez uvozovek ve frontmatteru a mezer na konci (synchronizace účtu je přidává / ubírá); jiný obsah = WARN (13. 12., `RM_ACCGRAMMAR_OLD=1` = bajt po bajtu).
- Build ×1,04 a automatické najetí: cíl je vypnout (pevný záběr = stejný zoom, push jen zapsaný; jeho „Jj“ 15:27 k Fableho návrhu), udělá úkol 2. Do té doby žádný záběr z receptu není pevný.
- **Úkol 2 (12. 12., `engine/gbuild.py`, `RM_GBUILD_OLD`):** build čte políčko framing. Velikost → zoom: hrdina = cílový podíl výšky snímku (xwide 18, wide 45, mlong 65, medium 92 %), zoom nikdy pod 1,0; velikost, kterou kulisa neumí, je řádek `LACK:` (seznam chybějícího). Třetina → focus x (hrdina, dvojice svým středem, na 640 / 960 / 1280); když kameru zastaví okraj plátna, posune se postava. Strana → face (front ,15, 3/4 ,6, profile 1,0; R = +; front k středu snímku); `face=` v receptu se ignoruje. `push` / `pull` → zoom o `shots.common.push_in_pct_max` %, jinak stejné zoomy. Výška postavy z buňky scale („Pavel 1.75 m“), `m=` se ignoruje; „= px“ musí sedět na px/m kulisy ±2 %. Příběh dostane `"camera": {"auto_push": false}`; drift zůstává (není to najetí). Popředí a multiplane z `_depth` zůstávají. Ověřeno na Hranice (/tmp, stills řádků 1, 4, 9, 19, 71, 72): wide / medium / medium dvojice / mlong / wide / medium, třetiny sedí.
- **Úkol 3 (12. 12., `engine/recipes.py`, `RM_BUILDKEEP_OLD`):** `build` přestaví každý řádek s receptem při každém běhu (ruční úprava záběru z receptu nepřežije; `--force` už nic nemění). `build P --keys 1,2,71` zapíše keys.json pilotu ze stejného buildu (≤ 12 řádků s receptem, pořadí shot listu, story.json se nezapisuje, smí po G2); záběry v keys.json jsou bajt po bajtu stejné jako ty v story.json z plného buildu (ověřeno na kopii Hranice, řádky 1–5, 71–73). keys.json nese `"_built"` (sha shot listu, ID); `stills --keys` a `animatic --keys` odmítnou keys.json psaný ručně nebo starší než shotlist.md. `RM_BUILDKEEP_OLD=1` = postaru (záběr se ponechá bez `--force`, bez kontroly keys.json, `build --keys` jen po G3).
- **Úkol 4 (12. 12., `RM_HELDPOSE_OLD`):** věc v ruce. `kit.POSE_HANDS` = kam která póza dá kterou ruku (`face|up|chest|low|out`). Postava (charfmt, pohled zepředu) drží věc celý záběr v jedné ruce (`kit.hold_index`): nikdy v té, kterou některá póza záběru dá k obličeji, přednostně v té, která jedná (reach, present, point); dřív v ruce, kterou zrovna natočila k nám, a věc skákala k obličeji. Hůl a štípačky (`curtain_border53.HELD_END`) začínají v pěsti a míří, kam postava hledí. Póza oběma rukama k obličeji (`kit.FACE_BOTH`: stressed, head_in_hands, hands_hair) s věcí v ruce = `ERROR` v `build` (zapíše, skončí 1): „use flinch or holding=none“. `close` nese `holding` i do kontinuity (další záběry na téže kulise ji zdědí). Sloveso drops / buries / puts / burns s názvem věci ve sloupci act ukončí nesení po tomto řádku (`CARRY:` řádek). Ověřeno na kopii Hranice: řádek 2 s `flinch` = hůl mimo obličej v natažené ruce, řádek 71 bez štípaček.
- **Úkol 5 (12. 12., `RM_VERBS_OLD`):** slovesa = pohyb. Tabulka `engine/data/verbs.json` (třídy walk, sit, pair, clip, pose, flinch; u každé třídy recepty, které ji umí). `build` rozloží sloupec act na klauze (`,` `;` and then but), v každé najde podmět (jméno s velkým písmenem, „Pavel's hand“ = Pavel) a první sloveso z tabulky. ERROR: sloveso, které recept neumí („'stands up' is a clip verb - recipe works cannot draw it“); jednající postava, kterou recept nekreslí; clip sloveso v `act` bez `clip=` a bez prověřeného klipu v tabulce („engine cannot draw "climbs"“, LACK); póza mimo `kit.POSES` v `poses=`. Sloveso pose / flinch zapíše pózu na cue slovo své klauze, když řádek nemá `poses=` (napsané `poses=` vyhrává, rozdíl = CHECK); „reaches / touches“ = `reach_r` při pohledu doleva, `reach_l` doprava (ověřeno snímky). Slovesa mimo tabulku = jeden CHECK řádek se seznamem. Nový recept `pair <a>,<b> type=give|hands|hug|shoulder [gap=0.8] [prop=]` = situace dvou lidí (interact na 1. cue, do posledního). Klip ze slovesa: `act` bez `clip=` vezme prověřený klip z tabulky. Prověřeno 12. 12. na pásech (border53): crouches `cmu:22_14` 0,8–1,8 s, stands up `cmu:111_06` 6,5–10,5 s (z kleku), crawls `cmu:111_03` 3–12 s. Prozatímní (jeho „Jj“ 16:53, rozhodne video v úkolu 9; build hlásí CHECK): climbs `01_02` 0–12 s, digs `79_04` 0–7,6 s, falls `90_16` 0–6 s, drops down `77_09` 1,6–2,6 s; bez kandidáta: slides, presses, backs (null = ERROR). „tears“ = ruka (póza hold). Podmět „the light / the dog“ = věc, její sloveso nikoho nehýbe; „his hand slides“ = ruka, jen pose / flinch.
- **Úkol 6 (12. 12., `RM_MOCAPSEQ_OLD`):** víc sloves klipu v jednom řádku = úseky jednoho klipu za sebou (references/story-format.md, mocap). Ověřeno: Hranice řádek 22 (backs `136_11` @trees → crouches `22_14` @hums) na kopii, `jumps` 0, pás snímků: couvá, zastaví, dřepne, bez skoku na místě. crouches nově `speed 0.7` (při 1,0 skok obrysu 5 % na dně dřepu).
- **Úkol 7 (12. 12., `RM_GCHECK_OLD`, jeho „Jj“ 17:04):** `engine/gcheck.py` = strojová kontrola postaveného příběhu proti shot listu, B1–B10 (popis v hlavičce souboru): velikost, strana, třetina (nejbližší čára 640 / 960 / 1280, dvojice svým středem), sousedé a série, pohyb na slovesu, pohyb aspoň každé `shots.cue_every_s`, věc u obličeje, zoom bez push / pull, nenakreslená jednající postava a čitelnost, výška proti buňce scale. Běží na konci `build` (story.json → `work/gcheck.json`; `--keys` → `work/gcheck-keys.json`) a v `plan`. `stills`, `animatic` (i `--keys`) a `approve G3` odmítnou, když výsledek chybí, je starší než soubor nebo má ERROR. Recept `close` nově bere stranu, třídu natočení a třetinu z buňky framing (dřív `side=` a pevné ,72). Nový story.json bez story.json bere cast z keys.json. Důkaz: kopie Hranic, čistý základ 0 nálezů, deset zasetých chyb = všech deset kódů nalezeno na svých řádcích. Hranice dnes (kopie, cast doplněný kopií Pavla): 41 ERRORů (B1 17, B6 9, B7 6, B3 3, B2 2, B4 2, B9 2).

## Chybějící věci Hranic 1–6 (12. 12. 2026 večer, jeho „Oprav to“ 18:28)
- **ots / pov z receptu `close`** (`RM_OTSPOV_OLD=1` = close-up jako dřív). Buňka `ots, behind <jméno>, <třetina>[, push]`: shot `kind: "ots"`, `solo: true`, `view: "back"` – jeho záda a rameno velké na třetině (right = vpravo, hlava se dívá do obrazu), kulisa za ním méně rozmazaná; `push` / `pull` = `cam.keys` od prvního do posledního cue. Buňka `pov, …`: shot `kind: "pov"`, žádná postava, `pov_of` = čí je pohled; `looks="960,900; 1520,400"` = na každém cue slově se pohled za 0,9 s přesune na bod (bez bodu: třetina buňky, CHECK); s `camera.auto_push: false` bez pomalého zoomu. gcheck: přesun pohledu = pohyb (B6), majitel pohledu není nenakreslená postava (B9). Ověřeno: Hranice řádky 62 (záda, plot, kužel světla) a 63 (země → věž).
- **`across … ground=<y>`** (`RM_GROUND_OLD=1` = vypnuto): chodci s nohama na y, zmenšení `(y − horizon) / (1050 − horizon)` podle `horizon` kulisy v `engine/data/sets_scale.json` (border53 655 = rovina blízkého plotu, woods53 760 = kde mizí tráva louky). `hide=<id> [hx=960]`: ta postava leží v popředí (klip crawls zpomalený na 0,3, `walk: false`), jedná ve sloupci act a lint-shots ji počítá k receptu. Ověřeno: řádek 24 (hlídka těsně za ním, ground 960), 67 (hlídka dál, 905).
- **xwide na kulise s `horizon`**, kde zoom 1,0 nestačí: build postaví postavy dál na zem (výška = cíl xwide), chodec začne v obraze (480 / 1440), postava nese `ground_k`, B10 počítá s ním. Kulisa bez `horizon` = LACK jako dřív. Ověřeno: řádek 74, louka, malý Pavel jde.
- **Kontinuita věcí** (`RM_CARRYALL_OLD=1` = po kulisách): `deal … give` a drops / buries / puts / burns ukončí nesení na všech kulisách (plechovka z řádku 55 už není v řádcích 56, 74, 79).
- **`prop=icon@x,y@cue`** (`RM_PROPCUE_OLD=1` = jen `icon@x` na podlaze): rekvizita na x, y, jedná na cue slově (`change_at`); cue mimo řádek = CHECK. Ověřeno: řádek 2, jiskra na konci hole u sloupku plotu.
- **Víc rekvizit a měřítko** (13. 12., `RM_PROPLIST_OLD=1` = jedna rekvizita): `prop="sidecar@1300,1012*0.8; chair@560,1012*0.8; window_glow@670,608@still*1"` = položky oddělené `;`, `*s` = měřítko (vozidla a židle 0,8 při 320 px/m). `empty` s rekvizitou na cue slově nepotřebuje `pops=`. Nové ikony (curtain_village53): `chair` (prázdná židle, 0,45 m sedák), `window_glow` (okno chalupy village53 se rozsvítí na cue; středy oken x 57, 171, 670, 772, 1300, 1420, y 608). gcheck B6: rekvizita jednající na cue slově je pohyb (`RM_PROPACT_OLD=1` = ne). Ověřeno: Hranice řádek 82 (doma za svítání: motorka, prázdná židle, dvě okna se rozsvítí, bez matky podle briefu).
- **Pravítko na vzdálenější zemi** (13. 12., `RM_GROUND_OLD=1` = postaru): `stills --rulers` měří postavu s `ground_k` (výška v metrech na její zemi, ne 1,11 m). Ověřeno: pilot řádek 71, Pavel 1,75 m.
- **Dlouhý řádek FILE karty** (13. 12., `RM_FILEFIT_OLD=1` = postaru): řádek širší než karta se zmenší písmem, ne oříznutím. Ověřeno: pilot řádky 5 („…: a crime“) a 73 („…a football field ahead“).
- **Vlastní 480p kontrola Hranic, 13. 12.** (shared, poznámka pro Muse): `report` (stagecheck) bere jako pohyb mocap klip, interakci a pohled pov jako gcheck B6 (`RM_STAGEMOCAP_OLD=1` = ne); `plan` SCALE měří postavu na její zemi s `ground_k` a nezvedá jí nohy nad podlahu (`RM_GROUND_OLD=1`); `pair` bere velikost a třetinu z buňky framing (`RM_PAIRCAM_OLD=1` = ne); `across … vehicle=sidecar` = vozidlo projede s postavou jako řidičem (prop `driver`, `drive`), gcheck B9 bere řidiče jako nakresleného (`RM_VEHRIDE_OLD=1` = jde pěšky); courtroom 240 px/m (stůl 0,75 m = 180 px). Ověřeno: Hranice report 0 chyb, gcheck 0, stills řádků 12, 15, 37, 41, 56, 59.
- **„hands“ jako podstatné jméno** (`RM_HANDSNOUN_OLD=1` = postaru): slovo z `BODY` po přivlastnění (Pavel's, his, her, their, the) není sloveso „hands“ (podává).
- **Vleže na břiše** (12. 12. večer, jeho „Jj“ 20:40; `RM_PRONE_OLD=1` = postaru klip crawls): `across … hide=<id>` už nebere klip plížení (byl to klek, „jak kdyby ležel na nohách“; knihovna CMU nemá klip vleže na břiše, 111_06–08 leží na zádech). Postava dostane `"prone": true` a `"lift"` (cue slova řádku): engine (shots.py) položí její profilovou kresbu celou na zem kolem boků, hlavou ve směru pohledu, hrudí na zemi (`PRONE_UP` 0,07 výšky), hlava zvednutá k zemi před sebou, dýchá a na každém cue slově na 2 s zvedne hlavu výš; věc v ruce se nekreslí (leží na ní). Ověřeno: řádky 24 a 67 v plném rozlišení, jumps 0.
- **Hlídka, 13. 12. noc (jeho „komplexně pokračuj“ 01:16, k poznámce 12. 12. 19:48):** `across … dog=1` = první chodec vede na krátkém vodítku německého ovčáka (kresba `curtain_berlin2.stray_dog` v hnědé, 0,62 m v kohoutku, vodítko od ruky k obojku; `dog=<cue>` = na to slovo se pustí a běží dopředu z obrazu) (`RM_PATROLDOG_OLD`); `look_out=0.45` = chodci jdou z profilu a hlavu mají otočenou k nám (charfmt `head_out`, `RM_HEADOUT_OLD`); border53 `tower=near [tower_x=1480]` = strážní věž na pásu před živým plotem (nohy 5 m, celá v obraze, reflektor z ní; kreslená mezi živým a blízkým plotem) (`RM_NEARTOWER_OLD`). Ověřeno: řádky 24 a 67 v plném rozlišení, jumps 0.
- **`act … ground=<y>`** a buňka **`behind`** u `act` (`RM_ACTBACK_OLD`): postava stojí na vzdálenější zemi (jako u across) a je vidět zezadu. Řádek 71 (šplhá na plot): u plotu, zezadu.
- **Ruce „wring“** (`RM_WRINGBLEND_OLD`): tření rukou začne až po dojetí do pózy a náběh má 0,5 s (dřív okamžitá výměna = skok 31 % v řádku 21).
- **verbs.json:** `stands up` 111_06 od 7,0 s (od 6,5 se v 7,6 s překřížily nohy = skok 20 %), `climbs` 01_02 jen úsek šplhání 4,2–7,4 s (dřív 0–12 s, první 4 s stojí). Šplhání (01_02) blikalo (7 skoků 10–27 % obrysu). Pořadí nohou to nebylo: bližší noha je v `bvh.Motion.pose` vždy pravá noha klipu, `charfmt._draw_legs` ji kreslí pevně navrch; vypnutí zamykání nohou (`RM_BVHLOCK_OLD`), hloubky (`depth=0`), otáčení (`turn=0`), jiný kabát i vyhlazení kloubů (zkoušeno a vráceno) nepomohly. Blikalo jen, když klip začínal na slově „climbs“ 0,9 s před střihem; od slova „last“ (3,2 s, celý úsek šplhání v záběru) 0 skoků (13. 12. ráno, jeho „Ok“ 06:21). Proč pozdní start bliká, zjištěno není: u klipového slovesa dej první cue tak, aby se úsek klipu vešel do záběru.
- **`works` drží stranu** (13. 12., `RM_WORKSSIGN_OLD`): natočení na cue slovech se přičítá na stranu, kam postava kouká (face −0,15 → −0,40 / −0,05); dřív −0,15 + 0,25 = +0,10 přetočilo postavu přes čelní pohled, kresba se tam zrcadlí (Hranice řádky 8 a 23, skoky 5,8 % a 1,9 %, teď 0). Zbývá: řádky 41, 50, 60 (`deal`) mají 2–2,5 % v prvním snímku gesta z pózy dolů (reach / point). Zkoušela jsem náběh ohybu paže v `charfmt.arms` (rozložení rozdílu kostí, pomalejší odjezd z výchozí pózy): skok se jen posunul o snímek nebo přešel na jinou postavu, změny jsem vrátila. Příčina nezjištěna.
- **Kolo oprav F3 Hranic, 13. 12.** (shared, poznámka pro Muse): `prone=1` v receptu (works / act …) položí první postavu na břicho (kresba z 12. 12., hlava se zvedá na cue slovech, bez klipu), `crawl_to=x` = plazí se k x od cue 1 (`crawl_slow`, výchozí 3), `ground=y` = na vzdálenější zemi; verby crawl / slide / press pak lint nehlásí a stagecheck bere zvednutí hlavy jako pohyb (`RM_PRONEREC_OLD=1` = ne). border53 `depth=1`: živý a blízký plot jsou vrstvy v hloubce (y 800 / 900), postava za plotem je za jeho dráty (`RM_FENCEDEPTH_OLD=1`). village53: chalupy na .6 / podlaha 900 (dveře ~385 px proti Pavlovým 560 px; `RM_VILLAGESCALE_OLD=1` = .5 / 880; okna window_glow viz curtain_village53). `file … icons="clock@430,0@tool"` = kreslené ikony na listu na cue slově (`RM_FILEICONS_OLD=1` = ne; pozor: většina ikon je ve stylu Mental Tips - pes, STOP, výstražné trojúhelníky do Hranic nepatří, nechány jen hodiny, blesk, fotka). Ověřeno na stills řádků 18, 28, 31, 63–72, 75, 82, 95 a záverečného listu.
- **Medium headroom (14. 12., b59 okno 4):** `medium` dává temeno na 12 % výšky obrazu místo 7 % (čepice a vlasy nad výškou z pravítka se ořezávaly); `RM_MEDHEAD_OLD=1` = 7 %. engine/gbuild.py `camera`.

## Prázdný řádek a pov (14 Dec 2026, b59 window 7)
- An `empty` row had no camera of its own, so twelve sea62 rows were one framing (report SET+CAMERA). Now `build` frames it from the framing cell: size -> zoom (xwide 1.0 = the whole plate, no cam key; wide 1.2; mlong 1.45; medium 1.8), the subject is `focus=x,y` in the recipe (set px), else the middle of the row's cue props; the named third puts it left / right of centre; the camera stops at the plate edge (`engine/gbuild.py` `camera_empty`; `RM_EMPTYCAM_OLD=1` = the plate's camera).
- `report` SET+CAMERA and SAME FRAME: a pov shot's framing is where the eyes go, so its `looks` are part of the camera (`engine/stagecheck.py`; `RM_POVFRAME_OLD=1` = looks ignored).
- Checked: strips of b59 rows 29, 33, 43, 60, 61, 64, 84, 90, 95 (scratch copy), official selftest 29/0.

## xwide push / pull on empty rows (19 Dec 2026, petrov83 assembly, his 03:44 "první všechno oprav")
- Before: an `empty` row framed xwide (zoom 1.0, the whole plate: a full-frame diagram or insert) dropped the cell's push / pull, so every full-frame row on one plate was the same camera (report SET+CAMERA).
- Now: `xwide, <side>, <third>, push|pull` on an empty row gives `cam` zoom 1.0 -> 1.03 (push) or 1.03 -> 1.0 (pull) on the frame centre (gates shots.common.push_in_pct_max), so full-frame rows on one plate can be three framings (still, push, pull) with nothing cropped (engine/gbuild.camera_empty). gcheck B8 still refuses two moves in a row.
- `RM_XWIDEPUSH_OLD=1` = xwide stays locked, as before. A row without the token is unchanged.
