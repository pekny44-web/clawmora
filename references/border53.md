# Hranice 1953: kulisy, rekvizity a recepty (12. 12. 2026)

Doplněno podle seznamu toho, co enginu chybělo pro díl Hranice (okno 4, L1–L12). Jeho slova 13:47: „Napsala jsi že tu chybí 12 věci tak je postupně dodělej“. Všechno jsou nová jména, staré chování beze změny (proto bez `RM_*_OLD`). Všechny kulisy jsou zboku, 320 px/m, podlaha y 1050 (`engine/data/sets_scale.json`).

## Kulisy
| set | co | volby |
|---|---|---|
| `border53` (`engine/curtain_border53.py`) | hraniční pás 1952–56 z kraje českého lesa: zoraný kontrolní pás, tři ploty (blízký ostnatý, prostřední elektrický s bílými izolátory a běžícím odleskem proudu, daleký ostnatý), miny mezi ploty, dřevěná věž se světlometem, bavorský les vzadu | `time` (night výchozí, dusk, dawn, day), `edge` (kmeny kraje lesa, výchozí ano), `tower`, `beam` (výchozí v noci a za úsvitu), `sweep` (s na jeden přejezd, 9; 0 = stojí na `beam_at`), `phase`, `guard` (`watch` / `away`: postava v okně věže bez odznaků), `fence` (`live` / `down` = prosinec 1989, drát přestřižený na `cut_x` / `gone` = jen pahýly sloupků), `mines` (`hidden` / `marked` / `dug` = 1956, jámy a hlína) |
| `woods53` (`engine/curtain_village53.py`) | šumavský les 1953, střídmý (bez hub a pařezů ze sdíleného `forest`) | `time` včetně `dawn`, `road` (lesní cesta s kolejemi), `meadow` (otevřená louka, stromy jen vzadu a na okraji) |
| `village53` | ulice vesnice v hraničním pásmu 1953: bílé chalupy za zahrádkami, laťkový plot, prašná cesta, z komínů kouř | `empty` = vysídlená vesnice: zatlučená okna, rozbité sklo, plevel, bez kouře, jedny dveře se kývají ve větru (pohyb pro záběr bez postavy) |
| `lodge53` | hájovna uvnitř: roubené stěny, okénko do lesa, prkenné dveře, stůl s petrolejkou (bliká), lavice, železná kamna (žár), parohy, klobouk na věšáku | `time` (night výchozí) |

Starý `forest` (sdílený s Mental Tips) zůstává beze změny a dál nemá px/m: pro ComradeYou slouží `woods53`.

## Rekvizity (ikony)
- `spark`: jiskra z drátu na `change_at` (bílooranžový záblesk 0,35 s, jiskry padají a zhasnou do 1,2 s). `{"icon": "spark", "x": .., "y": .., "s": 1, "pop": false, "change_at": "<cue>"}`.
- `stick`: suchá hůl ~1,1 m (počátek = držený konec, míří doprava).
- `cutters`: kleště na drát s dlouhými rukojeťmi ~0,6 m (počátek = konec rukojetí).
- Obě jdou do ruky přes `holding`.

## Recepty (`engine/recipes.py`)
- `empty [pops="icon@x,y; icon@x,y"] [weather=..]`: záběr bez postavy (následky, závěrečný obraz). Rekvizita i naskočí na cue slovo i. Bez `pops` a `weather` hlásí build, že se nic nehýbe.
- `map [center=CSSR|lon,lat] [span=km] [names="country:CSSR; city:Munich; text:BAVARIA@11.6/48.9"] [zoom="FRG:600"] [move=iron_curtain|wall] [accent=] [year=] [layers=rivers,graticule] [order=names,zoom,move]`: `paper_map` z jednoho řádku (references/maps.md), jedna vrstva na jedno cue slovo. Řezy pásmem (plot 100 yardů uvnitř, šíře zakázaného pásma) nejsou zeměpis: ty jsou FILE (`file`).

## Ležení / přitisknutý k zemi (L8)
Žádná nová póza: `act <id> clip=cmu:111_03 from=2 to=2.2` (Crawling, krátký úsek) drží postavu nízko u země. Ověřeno na snímku 12. 12. (zkušební projekt /tmp/hx): čte se jako přikrčený a plazící se, ne úplně na břiše.

## Co zbývá (nedodělané)
- L6 sólo motorka: engine má jen `sidecar` (vozidla se obkreslují z referencí, references/vehicles.md). Potřeba referenční obrázek, nebo zůstane sajdkára.
- Póza `read` není v kit.POSES (build použije výchozí).

## Ověřeno
Zkušební projekt /tmp/hx (7 řádků, `build`, `plan`, `stills --rulers`): všechny nové kulisy, `empty`, `map`, měřítko 1,72 m na pravítku. Oficiální selftest: viz STAV-ENGINE.
