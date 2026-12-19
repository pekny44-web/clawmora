# Vozidla z referencí (10. 12. 2026)

Reference: `postavy-vozidla/ref_vehicles/` (ChatGPT, 4 pohledy na list, vlastní generické tvary bez značek a nápisů). Převod: `python3 postavy-vozidla/vehicle_trace.py [jméno]` → `engine/data/vehicles.json`. Kreslí `engine/curtain_vehicles.py`.

## Rekvizity (ground props, počátek = silnice pod středem, předek = +x, 400 jednotek/m = měřítko postav)
| icon | vozidlo | délka × rozvor × výška × šířka (11. 12., podle vozu té třídy) |
|---|---|---|
| `official_car` | černý úřední sedan s chromem | 4,80 × 2,70 × 1,60 × 1,85 m (GAZ-21: 4,77–4,81 / 2,70 / 1,61–1,62 / 1,80–1,885) |
| `truck` | valník s dřevěnými bočnicemi | 5,72 × 3,30 × 2,13 × 2,28 m (GAZ-51: 5,715–5,726 / 3,29–3,30 / 2,13 / 2,28) |
| `van` | dodávka | 4,40 × 2,40 × 1,95 × 1,80 m (Barkas B 1000: 4,46–4,52 / 2,40 / 1,70–1,93; naše má kapotu – PROVIZORNÍ) |
| `sidecar` | motorka se sajdkárou | 2,50 × 1,47 × 1,08 × 1,65 m (Ural/M-72: 2,40–2,58 / 1,47 / 1,02–1,10 / 1,58–1,70) |
| `tractor` | malý traktor s kabinou | 3,20 × 1,90 × 2,30 × 1,82 m (Zetor 25A: 3,20 / 1,89 / bez kabiny 1,765; výška s kabinou PROVIZORNÍ) |
| `trolleybus` | trolejbus | 11,0 × 5,40 × střecha 3,02 × 2,50 m (Škoda 9Tr: 11,0 / 5,40 / 3,24 se staženými sběrači / 2,50) |
| `family_car` | malé rodinné auto podle reference 09 (starší `small_car` zůstává beze změny) | 3,56 × 2,02 × 1,44 × 1,51 m (Trabant 601: 3,555 / 2,02 / 1,44 / 1,505) |

Zdroje (11. 12. 2026): Wikipedia + auto-data.net (GAZ-21), Wikipedia GAZ-51, Wikipedia + museum-digital.de (Barkas B 1000), imz-ural.com + motorcycle.com (Ural), tractordata.com + auto.cz (Zetor 25), imhd.sk (Škoda 9Tr), Wikipedia Trabant 601.

```json
{"icon": "truck", "x": 960, "y": 1050, "s": .8, "pop": false, "view": "side", "color": "#5b6b4f",
 "drive": {"from": -3000, "to": 0, "dur": 4}, "road": "setts"}
```
- `view`: `side` | `front` | `rear` | `34` (3/4 zepředu, přímo podle reference). `face: -1` = jede doleva.
- `color`: barva karoserie. Odstíny z reference (světlo, stín) se zachovají relativně k ní, sklo, pneumatiky, chrom a dřevo zůstávají.
- `drive`, `road`, `suspension` jako u `small_car` a tramvaje: v pohledu zboku se kola točí podle ujeté dráhy, karoserie houpe na pérech (náklon kolem osy náprav, ×0,45 proti autu – těžší vozy). `engine` = chvění motoru, `lit` = rozsvícená světla.
- Motorka (11. 12.): kola zboku kreslí engine (pneumatika, ráfek, 18 křížených drátů, buben, matice) a točí se podle ujeté dráhy. Pohledy zepředu, zezadu a ve 3/4 jsou statické.

## Volnější překreslení (11. 12. 2026)
Uživatel: vozidla nesmí být obkreslená skoro 1:1. `engine/curtain_vehicles.py` `STYLE` proto každé vozidlo přepočítá na skutečné rozměry vozu jeho třídy (tabulka výše) a dá mu vlastní poměry karoserie: délka a rozvor zvlášť (převisy se protáhnou nebo zkrátí), výška po pásmech nad koly (kola → okenní linka → střecha), šířka pohledu zepředu a zezadu. Kola a podběhy zůstávají kulaté (pod horní hranou kol jedno měřítko). Všechny obrysy dostanou měkké rohy (max. ~2,5 cm), takže nekopírují pixely předlohy.
- Nejvíc se změnilo nákladní auto (kabina z 2,6 na 2,13 m, kratší), dodávka (nižší) a trolejbus (nižší, delší rozvor). Sedan a malé auto měly proporce už blízko skutečným vozům, liší se hlavně poměrem okna / karoserie a měkčí kresbou.
- `RM_VEHSTYLE_OLD=1` = surová obkreslená data jako 10. 12.

## Lidé ve vozidlech (11. 12. 2026)
```json
{"icon": "official_car", "view": "side", "driver": "ivan", "passengers": ["eva"], "drive": {"from": -3000, "to": 0, "dur": 4}}
```
- `driver`, `passengers` = id z castu (nebo přímo look). Kolik se vejde: family_car 4, official_car 5, truck 2, van 2, tractor 1, sidecar 2, trolleybus bez limitu.
- Kulisa `car_inside` (pohled řidiče, 10. 12., audit 4b): `"passengers": ["a", "b", "c"]` přímo v záběru. První = spolujezdec vedle řidiče: hlava a ramena z profilu u pravého okraje, dívá se dopředu, dýchá, při jízdě se lehce houpe a jednou za 9 s pootočí hlavu k řidiči. Další dva = zadní sedadlo, malí v zpětném zrcátku. Bez `passengers` se snímek nemění; `RM_CARPASS_OLD=1` = cestující se nekreslí.
- Zboku: každý v jednom bočním okně (řidič v předním), sedí v profilu, ruce dopředu na volant; zepředu / zezadu / ve 3/4 hlava a ramena v předním skle, řidič na levé straně vozu (zepředu vpravo). Kreslí se oříznutí sklem, přes ně znovu sklo (průhledné) a jeden odlesk. `look: "camera"` = zboku se otočí k divákovi.
- Sklo se pozná podle tónů z reference (`STYLE[...]['glass']`), jen v horní polovině vozu.
- Motorka zboku: jezdec sedí v sedle (nohy na stupačkách, ruce na řídítkách) a kreslí se přes motorku; spolujezdec (`passengers[0]`) sedí v sajdkáře vedle jezdce (uživatel 11. 12.: vozík je vedle řidiče, ne vepředu), o kus níž, zboku ho kryje motorka – vidět jsou hlava a ramena za řídítky. Engine dokreslí zadní část vozíku za motorkou (na referenci byl vidět jen předek za předním kolem).
- Houpání: lidé se při jízdě jemně třesou s vozem a dýchají. `RM_VEHPEOPLE_OFF=1` = bez lidí.
- **Limity:** motorka zepředu / zezadu / ve 3/4 zatím bez jezdců; zboku se v oknech nekreslí volant (ruce jsou pod okenní linkou); v trolejbusu sedí cestující v bočních oknech, řidič za čelním sklem zboku není.

## Jak to kreslí
Reference jsou kresba linkou: plochy oddělené tmavou čarou. Převod změří obrys vozidla, každou plochu mezi čarami (polygon, tón, až 2 další tóny stínování uvnitř) a kola, ve skutečných rozměrech (výška všech pohledů = výška bočního pohledu). Engine vyplní obrys barvou linky a plochy položí navrch – mezery mezi nimi jsou čáry. Čtyři pohledy se najdou na listu samy (největší 4 skvrny), takže nezáleží, jestli pohled přesahuje střed listu.
- Nové vozidlo: obrázek do `postavy-vozidla/ref_vehicles/`, řádek do `VEH` ve `vehicle_trace.py` (soubor, délka v m, rozložení pohledů TL/TR/BL/BR, kouká bok doleva?), spustit převod, přidat jméno do `NAMES` v `curtain_vehicles.py`.
- `RM_VEH_OFF=1` = vozidla se nekreslí.
