"""Build engine/data/geo_coldwar.json from public sources (run once; needs `pip install shapely`).

3. 12. 2026 (P4, paper maps). Sources - both free for commercial use, no attribution required:
- Natural Earth 1:10m v5 (public domain, naturalearthdata.com; GitHub nvkelso/natural-earth-vector, folder geojson/):
  ne_10m_admin_0_countries, ne_10m_admin_1_states_provinces, ne_10m_lakes,
  ne_10m_rivers_lake_centerlines, ne_10m_populated_places_simple.
- The Berlin Wall 1989: Senate of Berlin, "Verlauf der Berliner Mauer 1989" (Geoportal Berlin; data of the Land Berlin
  are under Datenlizenz Deutschland - Zero 2.0; the copy used is the npm package berlin-wall-shape 1.0.1, index.geo.json,
  digitised from aerial photographs of 25 April 1989 at 1:5000 / 1:10000; not exact to the plot).

Cold War borders (1949-1990) are built from today's successor states. Known simplifications (all below map scale
except where noted): GDR = the six eastern Laender incl. all of Berlin (Amt Neuhaus, GDR until 1993, now sits in
Niedersachsen; the 1990 Laender differ from the 15 GDR Bezirke only in small strips); Czechoslovakia = CZE + SVK;
USSR = the 15 republics; Yugoslavia = SVN HRV BIH SRB MNE MKD KOS. Poland, Hungary, Romania, Bulgaria, Albania and
Austria have today's borders (= 1949-1990 borders). The Iron Curtain line = the land border between the Warsaw Pact
members (USSR POL GDR CSSR HUN ROU BGR) and non-members west of 41 E (Barents Sea to Black Sea); Albania (left 1968)
and Yugoslavia are not part of it.

usage: python3 scripts/build_geo.py <folder with the Natural Earth geojson files> <berlin-wall index.geo.json>
"""
import json
import os
import sys

from shapely.geometry import shape, mapping, box, MultiLineString, LineString, Polygon
from shapely.validation import make_valid
import math
from shapely.ops import unary_union, linemerge, polylabel

NE, WALL = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine", "data", "geo_coldwar.json")
BBOX = box(-25, 33, 62, 72)          # Europe, Asia Minor, the European USSR (coarse level)
FINE = box(-11, 35, 42, 71)          # the fine level: the bloc and its neighbours
TOL = dict(coarse=.05, fine=.012)     # degrees (~5 km / ~1.2 km)
ND = 3                                # decimals kept (~100 m); the Berlin layers keep 4 (~10 m)
MIN_AREA = dict(coarse=.02, fine=.0015)  # islands smaller than this (deg^2) are dropped at that level


def load(n): return json.load(open(os.path.join(NE, n + ".geojson")))["features"]


def rnd(g, nd=ND):
    def r(c):
        if isinstance(c[0], (int, float)): return [round(c[0], nd), round(c[1], nd)]
        return [r(x) for x in c]
    m = mapping(g); return {"type": m["type"], "coordinates": r(m["coordinates"])}


def lods(g, nd=ND):
    out = {}
    for lv, tol in TOL.items():
        h = g.intersection(BBOX if lv == "coarse" else FINE)
        if h.geom_type in ("Polygon", "MultiPolygon"):
            ps = [q for q in getattr(h, "geoms", [h]) if q.area >= MIN_AREA[lv]]
            h = unary_union(ps) if ps else h.__class__()
        elif h.geom_type == "MultiLineString": h = linemerge(h)  # whole lines, not 2-point pieces
        h = h.simplify(tol, preserve_topology=True)
        if not h.is_empty: out[lv] = rnd(h, nd)
    return out


A0 = {f["properties"]["ADM0_A3"]: f for f in load("ne_10m_admin_0_countries")}
A1 = [f for f in load("ne_10m_admin_1_states_provinces") if f["properties"]["adm0_a3"] == "DEU"]
GDR_L = {"DE-MV", "DE-BB", "DE-BE", "DE-SN", "DE-ST", "DE-TH"}
gdr = unary_union([shape(f["geometry"]) for f in A1 if f["properties"]["iso_3166_2"] in GDR_L])
frg = unary_union([shape(f["geometry"]) for f in A1 if f["properties"]["iso_3166_2"] not in GDR_L])
berlin = [shape(f["geometry"]) for f in A1 if f["properties"]["iso_3166_2"] == "DE-BE"][0]

USSR = ["RUS", "UKR", "BLR", "MDA", "EST", "LVA", "LTU", "GEO", "ARM", "AZE", "KAZ", "UZB", "TKM", "KGZ", "TJK"]
YUG = ["SVN", "HRV", "BIH", "SRB", "MNE", "MKD", "KOS"]
COMPOSITE = {
    "USSR": ("Soviet Union", USSR), "YUG": ("Yugoslavia", YUG), "CSSR": ("Czechoslovakia", ["CZE", "SVK"]),
}
PACT = ["USSR", "POL", "GDR", "CSSR", "HUN", "ROU", "BGR"]

countries = {}
used = set(sum((v[1] for v in COMPOSITE.values()), [])) | {"DEU"}
for cid, (name, parts) in COMPOSITE.items():
    countries[cid] = (name, unary_union([shape(A0[p]["geometry"]) for p in parts]))
countries["GDR"] = ("East Germany", gdr); countries["FRG"] = ("West Germany", frg)
for a3, f in A0.items():
    if a3 in used: continue
    g = shape(f["geometry"])
    if not g.intersects(BBOX): continue
    countries[a3] = (f["properties"]["NAME_EN"], g)

# the Iron Curtain: land border between the pact and the rest
pact = unary_union([countries[c][1] for c in PACT]); rest = unary_union([g for c, (n, g) in countries.items() if c not in PACT and c not in ("ALB", "YUG")])
ic = pact.boundary.intersection(rest.buffer(.002)).intersection(box(-25, 33, 41, 72))  # Europe: the Barents Sea to the Black Sea (no Caucasus / Iran)
ic = linemerge([l for l in getattr(ic, "geoms", [ic]) if l.geom_type == "LineString"]) if ic.geom_type != "LineString" else ic

# land borders between countries (dash-dot on the map) = all country outlines minus the coast
allc = unary_union([g for (n, g) in countries.values()])
borders = linemerge(unary_union([g.boundary for (n, g) in countries.values()]).difference(allc.boundary.buffer(.003)))
lakes = unary_union([shape(f["geometry"]) for f in load("ne_10m_lakes") if f["properties"]["scalerank"] <= 4 and shape(f["geometry"]).intersects(BBOX)])
RIV = {"Danube", "Donau", "Elbe", "Oder", "Vistula", "Rhine", "Vltava", "Volga", "Neva", "Dnepr", "Dnieper", "Don", "Tisza", "Morava", "Neisse", "Sava", "Drava", "Dniester", "Dnestr", "Western Dvina", "Daugava", "Neman", "Bug"}
rivers = {}
for f in load("ne_10m_rivers_lake_centerlines"):
    n = f["properties"]["name"]
    if n in RIV and f["geometry"]:
        g = shape(f["geometry"])
        if g.intersects(BBOX): rivers.setdefault("Danube" if n == "Donau" else n, []).append(g)
rivers = {n: unary_union(v) for n, v in rivers.items()}

def wall_ring(w):
    """the 1989 wall as one closed ring round West Berlin (+ the short branches left over): pieces joined end to end
    when their ends are < 0.8 km apart (river crossings), longest piece first."""
    ps = [list(g.coords) for g in getattr(w, "geoms", [w])]; ps.sort(key=lambda c: -LineString(c).length)
    d = lambda a, b: math.hypot((a[0] - b[0]) * 67.8, (a[1] - b[1]) * 111.3)
    chain = ps.pop(0); gaps = []
    while True:
        best = None
        for i, c in enumerate(ps):
            for rev in (False, True):
                dd = d(chain[-1], c[-1] if rev else c[0])
                if dd < .8 and (best is None or dd < best[0]): best = (dd, i, rev)
        if best is None: break
        dd, i, rev = best; c = ps.pop(i); chain += c[::-1] if rev else c; gaps.append(dd)
    gaps.append(d(chain[-1], chain[0])); return chain, ps, gaps


ring, rest, gaps = wall_ring(linemerge(shape(json.load(open(WALL)))))
if max(gaps) > .8: print("WARNING: the wall ring has a gap of", round(max(gaps), 2), "km")
rot = min(range(len(ring)), key=lambda i: -ring[i][1]); ring = ring[rot:] + ring[:rot]  # drawn from the northernmost point
wall = MultiLineString([ring + [ring[0]]] + [c for c in rest if LineString(c).length * 90 > .5]).simplify(.0003)
wb = make_valid(Polygon(ring)); wb = max([q for g in getattr(wb, "geoms", [wb]) for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon"], key=lambda q: q.area)
wb_km2 = Polygon([(x * 67.8, y * 111.3) for x, y in wb.exterior.coords]).area
print(f"West Berlin from the wall ring: {wb_km2:.0f} km2 (official 480 km2), largest join gap {max(gaps):.2f} km")
countries["WB"] = ("West Berlin", wb)

# cities: English names, + the name in force in a given year (verified renamings; ranges inclusive of the year of change)
CITIES = ["Prague", "Brno", "Bratislava", "Ostrava", "Plzen", "Zlin", "Karlovy Vary", "Ceske Budejovice", "Kosice", "Berlin", "Leipzig", "Dresden",
          "Chemnitz", "Rostock", "Magdeburg", "Bonn", "Hamburg", "Munich", "Frankfurt", "Nuremberg", "Vienna", "Warsaw", "Krakow", "Gdansk",
          "Szczecin", "Poznan", "Wroclaw", "Lodz", "Radom", "Katowice", "Budapest", "Bucharest", "Brasov", "Sofia", "Varna", "Belgrade", "Zagreb",
          "Ljubljana", "Tirana", "Moscow", "St. Petersburg", "Kiev", "Minsk", "Vilnius", "Riga", "Tallinn", "Volgograd", "Kaliningrad",
          "Helsinki", "Stockholm", "Copenhagen", "Paris", "London", "Rome", "Trieste", "Athens", "Istanbul", "Ankara", "Brussels", "Amsterdam"]
ALIAS = {"Plzen": ["Pizen", "Plzen", "Pilsen"], "Copenhagen": ["Kobenhavn", "København"], "Zlin": ["Zlin"], "Ceske Budejovice": ["Ceske Budejovice"], "Kosice": ["Kosice"], "Krakow": ["Krakow", "Kraków"],
         "Gdansk": ["Gdansk", "Gdańsk"], "Poznan": ["Poznan", "Poznań"], "Wroclaw": ["Wroclaw", "Wrocław"], "Lodz": ["Lodz", "Łódź"],
         "Kiev": ["Kiev", "Kyiv"], "Brasov": ["Brasov"], "Munich": ["Munich", "Munchen"], "Frankfurt": ["Frankfurt"], "Nuremberg": ["Nuremberg", "Nurnberg"],
         "Bucharest": ["Bucharest"], "Belgrade": ["Belgrade"], "Rome": ["Rome"], "Athens": ["Athens"], "Vienna": ["Vienna"],
         "Warsaw": ["Warsaw"], "Moscow": ["Moscow"], "Prague": ["Prague"], "St. Petersburg": ["St. Petersburg", "Saint Petersburg"]}
ERA = {  # name in a year range (inclusive); sources in references/maps.md
    "Chemnitz": [[1953, 1990, "Karl-Marx-Stadt"]], "Zlin": [[1949, 1989, "Gottwaldov"]], "St. Petersburg": [[1924, 1991, "Leningrad"]],
    "Volgograd": [[1925, 1961, "Stalingrad"]], "Katowice": [[1953, 1956, "Stalinogród"]], "Varna": [[1949, 1956, "Stalin"]],
    "Brasov": [[1950, 1960, "Orașul Stalin"]],
}
MANUAL = {"Karlovy Vary": (12.8711, 50.2306, "CZE"), "Radom": (21.1471, 51.4027, "POL")}  # not in NE 10m: town-centre coordinates (GeoNames)
PP = load("ne_10m_populated_places_simple"); cities = {}
for c in CITIES:
    if c in MANUAL: cities[c] = dict(lon=MANUAL[c][0], lat=MANUAL[c][1], country=MANUAL[c][2], cap=False, era=ERA.get(c, [])); continue
    keys = ALIAS.get(c, [c]); best = None
    for f in PP:
        p = f["properties"]
        if p["name"] in keys or p["nameascii"] in keys:
            if best is None or p["pop_max"] > best["pop_max"]: best = p
    if best is None: print("city not found:", c); continue
    cities[c] = dict(lon=round(best["longitude"], 4), lat=round(best["latitude"], 4), country=best["adm0_a3"], cap=bool(best["adm0cap"]), era=ERA.get(c, []))

def label_pt(g):
    """where the name goes: the pole of inaccessibility of the largest part (inside the shape, away from its borders)."""
    big = max(getattr(g, "geoms", [g]), key=lambda q: q.area).intersection(BBOX)
    if big.is_empty: return None
    big = max(getattr(big, "geoms", [big]), key=lambda q: q.area); p = polylabel(big, .01); return [round(p.x, 3), round(p.y, 3)]


out = dict(
    about=__doc__.split("\n\n")[1].strip(),
    countries={c: dict(name=n, pact=c in PACT, label=label_pt(g), geo=lods(g) if c != "WB" else {"coarse": rnd(g.simplify(.002), 4), "fine": rnd(g.simplify(.0003), 4)})
               for c, (n, g) in countries.items()},
    lakes=lods(lakes), rivers={n: lods(g) for n, g in rivers.items()},
    iron_curtain=lods(ic), borders=lods(borders), berlin=rnd(berlin.simplify(.0004), 4), berlin_wall=rnd(wall, 4), cities=cities,
)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w"), separators=(",", ":"), ensure_ascii=False)
print(OUT, f"{os.path.getsize(OUT) / 1e6:.2f} MB,", len(countries), "countries,", len(cities), "cities,", len(rivers), "rivers")
