# Codebook: Fahrradunfälle in Mannheim

Dokumentiert Daten, Transformationen und KI-Einsatz hinter dem Poster ([poster_template.pptx](./poster/poster_template.pptx), erzeugt mit [build_poster.py](./poster/build_poster.py)). Leitfrage ist der Titel „Wo kracht's auf dem Weg zur Hochschule?“. Geprüft werden H1 Wann (nach Feierabend ist jede Fahrt riskanter), H2 Wo (Unfälle ballen sich in wenigen Bezirken und Kreuzungen, durch die die Wege zur Hochschule führen) und H3 Warum (an den Hotspots vor allem Einbiegen/Kreuzen mit Pkw). Die Teile dieses Codebooks gehören so zum Poster: Teil 1 Deutschland-Vergleich = Kennzahlen unter der Einleitung, Teil 2 Mannheim (Wann, wo, warum) = Abschnitt 1, Teil 3 Weg vom Wohnheim zur Hochschule = Abschnitt 2 mit gemeinsamer Karte. Das Fazit hakt H1–H3 ab.

Alle Zahlen und Grafiken des Posters berechnet `build_poster.py` beim Bauen aus den unten genannten Dateien. Von Hand eingetragen sind nur Straßennamen und ADFC-Rang der Hotspots (`HOTSPOTS`) sowie zwei Aussagen dazu: Nr. 9 liegt „direkt vor/an der Hochschule“, und der ADFC hat „dieselben Top 5 und 7 unserer 10 Hotspots“. Der Build bricht ab, wenn die Hotspot-Rangfolge, der Wohnheim-Korridor (Abgleich mit Notebook 07), die Routen je Hotspot oder „2025 = Höchstwert“ nicht mehr stimmen.

Status: **Entwurf**. Mit `[ ]` markierte Stellen müssen die Autoren noch ausfüllen oder prüfen.

## 1. Datenquellen

| Quelle | Inhalt | Verwendet in | Ablage |
|---|---|---|---|
| Unfallatlas, Statistische Ämter des Bundes und der Länder (`csv2016` … `csv2025`) | Polizeilich erfasste Unfälle mit Personenschaden, Deutschland | alle Teile; Teil 1 über die Zählung je Kreis und Jahr | `data/raw/` (unverändert), Kreiszählung `cache/radunfaelle_kreise_2016_2025.csv` (Notebook 05 erzeugt sie bei Bedarf neu) |
| Destatis, GENESIS 12411-0015 (Kreise) und 12411-0001 (Deutschland), abgerufen 22.12.2026 | Einwohner am 31.12., 2020–2025, ab 2022 auf Zensus-2022-Basis | Teil 1 | `data/extern/einwohner_destatis.csv` |
| OpenStreetMap (osmnx, Abruf 09.12.2026) | Straßennetz, Radinfrastruktur, Straßenbahngleise, Ampeln, Bezirks-/Stadtteilgrenzen (`admin_level` 9/10) | Teil 2 und 3 | `cache/mannheim_osm_cache.gpkg` (baut sich bei Bedarf neu) |
| Statistikatlas Mannheim | Einwohner, Haushaltsgröße, Privat-Pkw je 1.000 Haushalte, Bevölkerungsdichte je Bezirk/Stadtteil | Wo | `data/extern/atlas_data.js` |
| MobiData BW (Eco-Counter) | Rad-Zählstände 2017–2022, stündlich und monatlich je Zählstelle | Wann, Kurpfalzbrücke-Kasten | `cache/mannheim_radzaehler_stunde.csv`, `cache/mannheim_radzaehler_monat.csv` |
| Open-Data-Portal Stadt Mannheim (Eco-Counter) | Rad-Zählstände 2023–2025, monatlich | Notebook 09 (nicht auf dem Poster) | `cache/mannheim_radzaehler_monat.csv` |
| openrouteservice | Fahrradroute je Wohnheim zur Hochschule, `[Profil und Abrufdatum eintragen]` | Teil 3 | `data/fahrrad_routen/*.geojson` |
| ADFC Mannheim, Runder Tisch Radverkehr (21.11.2025) | Rangliste Unfallschwerpunkte | Wo genau (Spalte „ADFC“) | manuell in `HOTSPOTS` |

Die 3 Dauerzählstellen (Renzstraße `100013246`, Kurpfalzbrücke `100043761`, Jungbuschbrücke `100026599`) sind die einzigen mit lückenlosen Daten ab 2017.

## 2. Aufbereitung der Unfalldaten (Rohdaten → Analysedatensatz)

Notebook [01_data_preprocessing](../notebooks/01_data_preprocessing.ipynb) → `data/processed/unfaelle_mannheim_2016_2025.csv` (9.013 Unfälle); Notebook [02_data_validation](../notebooks/02_data_validation.ipynb) → `data/processed/fahrradunfaelle_mannheim_2016_2025.csv` (**2.831 Radunfälle, Analysebasis**).

| Schritt | Regel |
|---|---|
| Filter Mannheim | `ULAND = 8`, `UREGBEZ = 2`, `UKREIS = 22`, `UGEMEINDE = 0` (AGS 08222000) |
| Filter Rad | `ISTRAD = 1` (ein Datensatz = ein Unfall, nicht eine Person) |
| Spalten harmonisieren | `ISTSTRASSE`, `STRZUSTAND`, `ISTSTRASSENZUSTAND` → `STRASSENZUSTAND`; `LICHT` → `ULICHTVERH`; `ISTSONSTIG` → `ISTSONSTIGE`; `XGCSWGS84` → `LONGITUDE`; `YGCSWGS84` → `LATITUDE` |
| Entfernt | technische IDs `FID`, `OBJECTID`, `OBJECTID_1`, `OID_` |
| Dezimaltrenner | Koordinaten auf Punkt vereinheitlicht |
| Neu | `UNFALL_ID`: fortlaufende, eindeutige interne ID |
| Fehlende Werte | bewusst erhalten (strukturell: `ISTGKFZ` 2017 fehlt, `PLST` vor 2023 fehlt) |
| Validierung | keine Duplikate (ohne `UNFALL_ID`), alle Werte in den dokumentierten Kodierungen |

### Verwendete Variablen aus dem Unfallatlas

| Variable | Typ | Kodierung / Bedeutung | Transformation für Teil 2 |
|---|---|---|---|
| `UJAHR` | numerisch | 2016–2025 | Zeitraum-Filter (Wann-Risiko: 2017–2022) |
| `UMONAT` | numerisch | 1–12 | nicht verwendet |
| `USTUNDE` | numerisch | 0–23 | Poster-Achse nur Stunden 6–21 |
| `UWOCHENTAG` | kategorial | 1 = Sonntag … 7 = Samstag | Heatmap: Reihenfolge Mo–So. Zählerdaten: `(UWOCHENTAG + 5) % 7` → 0 = Mo … 6 = So |
| `UKATEGORIE` | kategorial | 1 getötet, 2 schwer, 3 leicht verletzt | Hotspot-Gleichstand: `score = 4 − UKATEGORIE` (3/2/1); Teil 3: schwer/tödlich = 1 oder 2 |
| `UART` | kategorial | Unfallart (0–9); 4 = Zusammenstoß mit entgegenkommendem Fahrzeug, 5 = mit einbiegendem/kreuzendem Fahrzeug | „Einbiegen/Kreuzen“ = 5 (nicht `UTYP1` 3: Stadt 38 % statt 47 %); Gegenverkehr = 4; Alleinunfall (Sturz) = 0, 7, 8 oder 9 ohne weiteren Beteiligten |
| `ISTPKW` | binär | 1 = Pkw beteiligt (nicht exklusiv zu anderen `Ist*`) | Warum-Tabelle „Pkw dabei“ |
| `ISTFUSS`, `ISTKRAD`, `ISTGKFZ`, `ISTSONSTIGE` | binär | weitere Beteiligte | ohne Beteiligte (alle `Ist*` außer `ISTRAD` = 0, fehlendes `ISTGKFZ` 2017 als 0): Alleinunfall bzw. Rad gegen Rad |
| `ULICHTVERH` | kategorial | 0 Tageslicht, 1 Dämmerung, 2 Dunkelheit | Teil 3: Dunkelheit/Dämmerung = 1 oder 2 |
| `STRASSENZUSTAND` | kategorial | 0 trocken, 1 nass/feucht/schlüpfrig, 2 winterglatt | Kurpfalzbrücke: „nass oder glatt“ = 1 oder 2 |
| `LONGITUDE`, `LATITUDE` | numerisch | WGS84 | → Punktgeometrie, EPSG:4326 → 25832 |
| `LINREFX`, `LINREFY` | numerisch | ETRS89/UTM 32N | Punktgeometrie in Notebook 10 (EPSG:25832) |

## 3. Abgeleitete Variablen

### 3.1 Teil 1: Deutschland-Vergleich (Notebook [05](../notebooks/05_einordnung_mannheim_deutschland.ipynb), Funktion `staedte_vergleich`)

| Variable | Typ | Berechnung |
|---|---|---|
| `unfaelle` | numerisch | Radunfälle (`IstRad = 1`) je Kreis und Jahr aus allen Rohdaten; Städte über den Kreisschlüssel (Land, Regierungsbezirk, Kreis) |
| Zeitraum | – | 2020–2025, weil im Unfallatlas vorher Bundesländer fehlen (NRW und Thüringen bis 2018, Mecklenburg-Vorpommern bis 2019) |
| `einwohner` | numerisch | Destatis, Stand 31.12. je Jahr; die Tabelle zeigt das Mittel 2020–2025 |
| `rate` | numerisch | Unfälle 2020–2025 / Summe der jährlichen Einwohner × 100.000 = je 100.000 Einwohner und Jahr. Notebook 05 schreibt die Tabelle nach `data/processed/staedte_radunfaelle_2020_2025.csv` |
| Rang | ordinal | absteigend nach `rate` unter den 16 Städten |
| Höchstwert 2025 | numerisch | Radunfälle in Mannheim je `UJAHR`: 2025 = 338 gegenüber Ø 2016–2024 = 277 (+22 %) |

Ergebnis: Mannheim 92 je 100.000 Einwohner und Jahr (Rang 13 von 16), Deutschland 100. Auf dem Poster stehen diese Werte als Kennzahlen unter der Einleitung, die Städte-Grafik entfällt.

Korrektur am 22.12.: Vorher standen im Notebook gerundete Einwohnerzahlen ohne Quelle (Heidelberg +4,1 %, Münster +3,5 %, Stuttgart +2,5 %, Frankfurt +2,2 %, Deutschland 84,4 statt Ø 83,3 Mio.). Die frühere Posteraussage „+34 %, 2025 erstmals über dem Bundeswert“ hing daran: Mit Destatis-Zahlen liegt Mannheim 2025 bei 105,8 und Deutschland bei 107,3. Auf dem Poster steht jetzt der Höchstwert 2025 als Anzahl.

Grenzen: Zensus-Bruch 2022 (Köln −5 %, Münster −4 % Einwohner von 2021 auf 2022, die Raten steigen dort entsprechend). Der Radverkehrsanteil fehlt, die Rate ist also kein Risiko. Die Auswahl der Vergleichsstädte ist subjektiv.

### 3.2 Teil 2 Wann (Notebooks [09](../notebooks/09_radverkehr_vs_unfaelle.ipynb), [11](../notebooks/11_radverkehr_stunde_vs_unfaelle.ipynb), Funktionen `heatmap_wochentag_stunde`, `risiko_werktag_wochenende`)

| Variable | Typ | Berechnung |
|---|---|---|
| `tag` (0–6) | kategorial | `(UWOCHENTAG + 5) % 7`; Zähler: `iso_timestamp` → `dayofweek` |
| `stunde` (0–23) | numerisch | Zähler: Stunde der Ortszeit (`iso_timestamp[:19]`), damit vergleichbar mit `USTUNDE` |
| `zaehlstand` | numerisch | Summe der Zählwerte der 3 Zählstellen je (`tag`, `stunde`), 2017–2022 |
| `unfaelle` | numerisch | Anzahl Radunfälle je (`tag`, `stunde`), 2017–2022 |
| Risiko je Fahrt | numerisch | `unfaelle / zaehlstand × 1.000.000`, je Stunde über gleitendes 3-Stunden-Fenster (h−1, h, h+1), getrennt für Mo–Fr und Sa–So |
| Konfidenzband | numerisch | `± 1,96 · √unfaelle / zaehlstand × 10⁶` (Poisson, ca. 95 %) |
| Anteil Werktage | numerisch | Unfälle mit `UWOCHENTAG` 2–6 / alle = 83,9 % (Poster: 84 %) |
| Anteil Feierabend | numerisch | `USTUNDE` 16–18 (also 16:00–18:59) / alle = 25,3 % (Poster: „16 und 19 Uhr“: 25 %) |
| Rate Ratio | numerisch | Unfälle je Zählstand werktags (Mo–Fr) 15–17 Uhr geteilt durch werktags 7–8 Uhr bzw. Sa–So 15–17 Uhr; 95-%-KI `RR · exp(±1,96 · √(1/a₁ + 1/a₂))` mit a = Unfallzahlen: 1,49 (1,24–1,78) bzw. 1,88 (1,40–2,52) |

Grenzen: 3 Zählstellen stehen nicht zwingend repräsentativ für die Stadt; Fenster „15–17 Uhr“ und „7–8 Uhr“ wurden nach Blick auf die Heatmap gewählt (post hoc, auf dem Poster als explorativ gekennzeichnet). Am Wochenende fahren vermutlich mehr Menschen andere Strecken als an den Pendler-Zählstellen, das Verhältnis zum Wochenende kann dadurch verzerrt sein.

### 3.3 Teil 2 Wo (Notebook [10](../notebooks/10_unfaelle_normiert.ipynb), Funktionen `bezirke_je_einwohner`, `hotspots`, `hotspot_karte`)

| Variable | Typ | Berechnung |
|---|---|---|
| `stadtbezirk`, `stadtteil` | kategorial | Räumlicher Join (`within`) der Unfallpunkte auf OSM-Polygone `admin_level` 9 (17 Bezirke) bzw. 10 (38 Stadtteile). Ohne Treffer: „Unbekannt / Randbereich“ (3 Unfälle) |
| `einwohner` | numerisch | Mittel 2016–2025 aus dem Statistikatlas |
| `flaeche_km2` | numerisch | `Einwohner 2025 / Bevölkerungsdichte 2025` |
| `privat_pkw` | numerisch | `Pkw je 1.000 Haushalte / 1000 × Einwohner / Ø Haushaltsgröße` (nur private Pkw) |
| `hauptstrassen_km` | numerisch | OSM-Straßen mit `highway` = motorway, trunk, primary, secondary, tertiary (inkl. `_link`), am Bezirk beschnitten |
| `je_10k_einwohner` | numerisch | `Unfälle 2016–2025 / Summe der jährlichen Einwohner × 10.000` = Unfälle je 10.000 Einwohner **und Jahr** |
| `je_1k_pkw`, `je_km2`, `je_10km_hauptstrasse` | numerisch | analog; Hauptstraßen-km als Proxy für Kfz-Verkehr |
| Top 5 | kategorial | die 5 Bezirke mit den meisten Unfällen: Innenstadt/Jungbusch, Schwetzingerstadt/Oststadt, Neckarau, Neckarstadt-Ost, Waldhof |
| Anteil Top 5 | numerisch | 66,3 % der Unfälle bei 44,5 % der Einwohner (Poster: 66 % / 45 %) |
| Kreuzung | geometrisch | OSM-Straßenknoten, an dem ≥ 3 verschiedene Segmente enden (`build_kreuzungen`, Hin-/Rückrichtung einmal gezählt) |
| Hotspot-Unfälle `n` | numerisch | Unfälle im 30-m-Radius um die Kreuzung, 2016–2025. Jeder Unfall zählt nur für die Kreuzung mit den meisten Treffern (sonst taucht eine Kreuzung mit mehreren Knoten mehrfach auf). Gleichstand: höhere Schwere (`score`) |
| Rang ADFC | kategorial | von Hand aus der ADFC-Liste übernommen, „–“ = nicht in dessen Top 10 |

`build_poster.py` bricht ab, wenn sich die Hotspot-Rangfolge ändert (`assert`), damit Tabelle und Karte konsistent bleiben. Auf dem Poster stehen Top-10-Tabelle und Karte in Abschnitt 2 (Weg zur Hochschule, s. 3.5), das Bezirks-Diagramm in Abschnitt 1.

### 3.4 Teil 2 Warum (Funktionen in [get_atlas_data.py](../src/thm_dat_group_8/get_atlas_data.py) und `build_poster.py`, Notebook [06](../notebooks/06_vertiefung_top5_bezirke.ipynb))

| Variable | Typ | Berechnung |
|---|---|---|
| `distanz_gleis_m` | numerisch | Abstand zur nächsten OSM-Straßenbahnlinie (`railway=tram`), 0,1 m gerundet |
| `gleis_in_15m` | binär | `distanz_gleis_m ≤ 15` |
| `gleis_kategorie` | kategorial | ≤ 5 m „Direkt am Gleis“, 5–15 m „Gleis-Umfeld“, > 15 m „Kein Gleis“ |
| `distanz_strasse_m` | numerisch | Abstand zur nächsten OSM-Straßenkante (`sjoin_nearest`, max. 25 m; sonst leer) |
| `rad_infrastruktur` | kategorial | `bicycle_road=yes` → „Fahrradstraße“; `highway=cycleway` oder `cycleway*` enthält `track`/`separate` → „Baulicher Radweg“; enthält `lane` → „Radfahr-/Schutzstreifen“; sonst „Mischverkehr (kein Radweg)“ |
| `strassentyp_tempo` | kategorial | `maxspeed` 20/30 oder `highway` living_street/residential → „Tempo-30 / Wohnstraße“; `highway` primary/secondary/tertiary/trunk oder `maxspeed` 50 → „Hauptstraße (50 km/h)“; sonst „Sonstige Straße“ |
| `distanz_zentrum_km` | numerisch | Abstand zum Wasserturm (8,4756 / 49,4841), km, 2 Nachkommastellen |
| `distanz_zur_hochschule_km` | numerisch | Abstand zur THM `[Hochschule Mannheim]` (8,4824 / 49,4694) |
| `stadtteil_sektor` | kategorial | Gruppierung der Bezirke nach Namensbestandteilen in 5 Sektoren + „Sonstige / Randbereich“ |
| `distanz_bruecke_m`, `bruecken_naehe` | numerisch / binär | Abstand zu 6 festen Brückenpunkten; `bruecken_naehe` = ≤ 300 m |
| `distanz_ampel_m`, `ampel_in_30m` | numerisch / binär | Abstand zur nächsten OSM-Ampel (`highway=traffic_signals`), ≤ 30 m |
| `distanz_kreuzung_m`, `kreuzung_in_30m` | numerisch / binär | Abstand zum nächsten Kreuzungsknoten (s. 3.2), ≤ 30 m |

OSM-Grenzen: Tags fehlen teils, „kein Radweg“ heißt „nicht getaggt“, nicht „nicht vorhanden“. OSM zeigt den Stand zum Abruf, nicht zum Unfallzeitpunkt.

#### Radunfälle je km Straße (Funktionen `strassennetz`, `warum_je_km`)

| Variable | Typ | Berechnung |
|---|---|---|
| Straßennetz | geometrisch | OSM-Kanten mit `highway` = trunk, primary, secondary, tertiary (jeweils inkl. `_link`), unclassified, residential, living_street oder cycleway; bei Listen-Tags zählt der erste Typ; Hin- und Rückrichtung einer Kante nur einmal; 991 km |
| `gleis` (Kante) | binär | Kantenmitte ≤ 15 m von einer Straßenbahnlinie |
| `rad`, `tempo` (Kante) | kategorial | dieselben Regeln wie `rad_infrastruktur` und `strassentyp_tempo` oben (`klassifiziere_radweg`, `klassifiziere_strasse`), angewendet auf die Kante |
| Zuordnung | – | Jeder Unfall gehört zur nächsten Kante (≤ 25 m). 93 Unfälle (3,3 %) haben keine Kante in diesem Umkreis (z. B. Fußgängerzone, Wege) und zählen nicht |
| Unfälle je km und Jahr | numerisch | Unfälle an Kanten der Kategorie / km der Kategorie / 10 Jahre; 95-%-KI Poisson (log-Wald) |

| Kategorie | Unfälle | km | je km und Jahr (95-%-KI) |
|---|---|---|---|
| ohne Gleis | 1.945 | 889 | 0,22 (0,21–0,23) |
| Gleis ≤ 15 m | 793 | 102 | 0,78 (0,72–0,83) |
| kein Radweg | 1.962 | 861 | 0,23 (0,22–0,24) |
| Rad-/Schutzstreifen | 303 | 30 | 1,01 (0,90–1,13) |
| baulicher Radweg | 370 | 87 | 0,43 (0,39–0,47) |
| Fahrradstraße | 103 | 13 | 0,79 (0,65–0,96) |
| Tempo 30 / Wohnstraße | 1.545 | 568 | 0,27 (0,26–0,29) |
| Hauptstraße | 1.125 | 341 | 0,33 (0,31–0,35) |
| sonstige Straße | 68 | 83 | 0,08 (0,07–0,10) |

Auf dem Poster: Gleis gegenüber ohne Gleis 3,5-mal (3,3–3,8), Rad-/Schutzstreifen gegenüber kein Radweg 4,4-mal (3,9–5,0). Das ist ein Zusammenhang, keine Ursache: Straßen mit Gleis oder Schutzstreifen sind meist Hauptachsen mit viel Rad- und Kfz-Verkehr, und Radverkehrsmengen je Straße gibt es nicht. Fahrbahnbegleitende Radwege (`cycleway=separate`) zählen als Straße mit Radweg und zusätzlich als eigene cycleway-Kante, ihre Länge ist also teils doppelt erfasst.

#### Warum-Tabelle und Kurpfalzbrücke (Funktionen `warum_tabelle`, `kurpfalzbruecke`)

- Top 3 / Top 10 = Unfälle im 30-m-Radius der Hotspots (Zuordnung wie auf der Karte), „Einbiegen/Kreuzen“ = `UART` 5, „Pkw dabei“ = `ISTPKW` 1.
- Sturz = Alleinunfall (Definition in Abschnitt 2): stadtweit 377 Unfälle (13,3 %), davon 25 % bei Nässe oder Glätte (`STRASSENZUSTAND` 1 oder 2). Ohne Beteiligte, aber mit anderer Unfallart = Rad gegen Rad (154).
- Gegenverkehr = `UART` 4 (Stadt 6 %).
- Zählstelle Kurpfalzbrücke (100043761): Monatssummen 2017–2022, im Mittel 1,86 Mio. je Jahr; 8 Hotspot-Unfälle 2017–2022 ergeben 0,72 je Mio.
- Alle Werte, die vorher fest im Skript standen (auch 84 %, 25 %, 66 % / 45 %), wurden am 22.12. mit diesen Definitionen exakt reproduziert.

Die Chi²-Tests zwischen den Top-5-Bezirken (Cramér's V 0,14 bis 0,20 für Gleis, Radinfrastruktur, Tempo) stehen weiter in Notebook 06. Auf dem Poster ersetzen die Raten je km die Bezirks-Heatmap.

### 3.5 Teil 3: Weg vom Wohnheim zur Hochschule (Notebook [07](../notebooks/07_Studentenwohnheime.ipynb), Funktionen `routen`, `routen_je_km`, `korridor_vs_rest`, `hotspot_karte`)

| Variable | Typ | Berechnung |
|---|---|---|
| `wohnheim` | kategorial | 11 Wohnheime (Adressen in Notebook 07), Name aus `data/fahrrad_routen/<name>_route.geojson` |
| Route | geometrisch | eine Fahrradroute je Wohnheim zur Hochschule (openrouteservice) |
| Korridor | binär | Unfall ≤ 15 m von mindestens einer Route: 369 Unfälle (13,0 %), Rest 2.462. Dieselben Paare (Unfall, Route) wie `data/processed/unfaelle_pro_wohnheim.csv`, der Build prüft das |
| Länge | numerisch | km je Route (EPSG:25832); Korridor ohne Doppelzählung gemeinsamer Abschnitte = Fläche des 15-m-Puffers / 30 m = 20,6 km = 2,1 % des Straßennetzes (991 km, s. 3.4) |
| Unfälle je km Route und Jahr | numerisch | Unfälle im Korridor der Route / km / 10 Jahre, 95-%-KI Poisson; gemeinsame Abschnitte zählen für jede beteiligte Route |
| Merkmale Korridor vs. Rest | binär | Einbiegen/Kreuzen (`UART` 5), Gleis ≤ 15 m (Unfallort), kein Radweg und Hauptstraße (nächste Kante, Unfälle ohne Kante zählen nicht), Dunkelheit/Dämmerung, schwer/tödlich; je Merkmal Chi²-Test 2×2 (1 FG, ohne Stetigkeitskorrektur) und Cramér's V |
| Routen je Hotspot (`HOTSPOT_ROUTEN`) | kategorial | Wohnheime, deren Route höchstens 30 m am Hotspot-Knoten vorbeiführt; Spalte „Routen“ der Top-10-Tabelle neben der gemeinsamen Karte in Abschnitt 2 |
| Routenfarbe | – | `routen_farbe`: Farbskala YlOrRd nach Unfällen je km und Jahr, gleich in Karte (`hotspot_karte`) und Diagramm (`routen_je_km`) |

| Route | Unfälle | km | je km und Jahr (95-%-KI) |
|---|---|---|---|
| Neckarauer | 30 | 0,83 | 3,63 (2,54–5,19) |
| Carl-Zuckmayer | 136 | 5,75 | 2,36 (2,00–2,80) |
| Hans-Sachs | 46 | 2,14 | 2,15 (1,61–2,87) |
| Ludwig-Frank | 100 | 5,27 | 1,90 (1,56–2,31) |
| G7 | 64 | 3,68 | 1,74 (1,36–2,22) |
| B7 | 56 | 3,39 | 1,65 (1,27–2,15) |
| N6 | 38 | 2,36 | 1,61 (1,17–2,21) |
| L8 | 32 | 2,03 | 1,57 (1,11–2,22) |
| Eastsite | 31 | 2,75 | 1,13 (0,79–1,60) |
| Speyerer | 4 | 0,49 | 0,82 (0,31–2,19) |
| Parkring | 15 | 3,02 | 0,50 (0,30–0,82) |

| Merkmal | Korridor | Rest | p | V |
|---|---|---|---|---|
| Einbiegen/Kreuzen | 56,1 % | 46,1 % | 0,0003 | 0,07 |
| Gleis ≤ 15 m | 58,5 % | 25,3 % | < 0,001 | 0,25 |
| kein Radweg | 56,8 % | 74,0 % | < 0,001 | 0,13 |
| Hauptstraße | 59,2 % | 38,3 % | < 0,001 | 0,15 |
| Dunkelheit/Dämmerung | 22,8 % | 19,5 % | 0,14 | 0,03 |
| schwer/tödlich | 13,3 % | 13,0 % | 0,86 | 0,00 |

4 der Top-10-Hotspots liegen auf einer Route (Nr. 2, 7, 9, 10). An Nr. 9 (Neckarauer Übergang, direkt an der Hochschule) führen 6 der 11 Routen vorbei. Robustheit: Bei 10 und 25 m statt 15 m bleibt die Neckarauer Route je km vorn, die drei Routen mit den meisten Unfällen bleiben Carl-Zuckmayer, Ludwig-Frank und G7.

Grenzen: Eine berechnete Route je Wohnheim, echte Wege können abweichen. Die Routen laufen über Hauptachsen mit viel Verkehr, deshalb ist der hohe Unfallanteil je km kein Risiko je Fahrt. Sechs Tests ohne Mehrfachkorrektur; die vier mit p < 0,001 bleiben auch nach Bonferroni (0,05 / 6) signifikant.

## 4. Grenzen der Daten

- Nur Hellfeld: polizeilich erfasste Unfälle mit Personenschaden, keine Dunkelziffer, keine Unfallursache.
- Koordinaten verorten einen Straßenabschnitt, keine exakte Unfallstelle. Der Unfallatlas enthält kein Tagesdatum, daher keine Wetterzuordnung.
- Zählstellen: 3 Stellen, nur Zählwerte 2017–2022 stündlich.
- Einwohner-Normierung verzerrt die Innenstadt (Pendler und Besucher fehlen im Nenner).
- Beobachtete Muster erlauben keine Aussage zur Ursache (z. B. „Müdigkeit“ ist eine Hypothese der Autoren).
- Teil 1: Zensus-Bruch 2022 bei den Einwohnerzahlen.
- Raten je km (Teil 2 Warum, Teil 3): OSM-Stand vom Abruf, keine Radverkehrsmengen je Straße.
- Teil 3: eine berechnete Route je Wohnheim, echte Wege können abweichen.

## 5. KI-Protokoll

Eingesetzt: GitHub Copilot (Agent-Modus in VS Code) mit den Modellen `claude-sonnet-5.5` und `claude-opus-5.5` (laut lokaler Sitzungshistorie), 19 Sitzungen vom 09.12. bis 22.12.2026 auf Timons Rechner. KI-Einsatz von Aaron und Luka auf ihren Rechnern: `[ergänzen, z. B. Prompt in prompts/prompt_Explorative-Datenanalyse.md vom 08.12.]`. Alle Ergebnisse stammen aus Code, der im Repo ausgeführt wurde. Die Spalte „Eigene Prüfung“ müssen die Autoren selbst ausfüllen: Das Protokoll weiß nicht, was jemand tatsächlich nachgerechnet hat.

### 5.1 Aufgabenverteilung

| Bereich | Autoren | KI |
|---|---|---|
| Fragestellung / Hypothesen | Idee „Feierabend → Müdigkeit → mehr Unfälle“ aus eigener Erfahrung, Auswahl der Hotspots für „Warum“, Entscheidung gegen eigene Umfrage, Festlegung was aufs Poster kommt | Vorschlag der Normierung auf Radverkehr und der Störfaktoren (Verkehrsmenge, Kfz-Anteil, Licht) |
| Daten | Auswahl Unfallatlas, Gemeindeschlüssel-Recherche (Notebook 01), Notebooks 01–03 und 07 sowie Wohnheim-Routen (Luka, KI-Einsatz `[ ]`) | Notebooks 04–06 und erstes `build_poster.py` (09.12.), Notebooks 08–11 (17.12.), Code für Zähldaten-Download, Normierung, OSM-Anreicherung, Karten, Destatis-Abruf (22.12.) |
| Auswertung | Kritisches Nachfragen (z. B. „ist nachmittags wirklich mehr Verkehr?“), Verwerfen nicht belegter Aussagen | Berechnung der Raten, Intervalle, Notebooks 09–11, Hotspot-Analyse |
| Poster | Layout-Vorgaben, Textkürzungen, Zeitintervalle von Heatmap und Risikografik angeglichen | Poster-Text, `build_poster.py`, Grafiken |

### 5.2 Protokoll der KI-gestützten Schritte (Sitzungen auf Timons Rechner)

| Datum | Thema | Prompt (Kurzfassung) | KI-Beitrag | Eigene Prüfung / Entscheidung |
|---|---|---|---|---|
| 09.12. | Setup / Pfade | „warum?“ mit Fehlermeldung beim Laden der Daten; Wunsch: keine festen Pfade, damit es auf allen Rechnern läuft | Relativer Projektpfad statt `os.chdir("../..")`, Notebooks 04–06 (Zwischenstand, Deutschland-Vergleich, Top-5-Bezirke) | `[ ]` |
| 09.12. | ADFC-Analyse | ADFC-Unfallschwerpunkte (Runder Tisch 21.11.2025): „Hat da schon jemand eine Analyse gemacht?“, SimRa noch nicht eingebunden | Abgrenzung zum ADFC („Ursachen testen statt nur zählen“), erstes `build_poster.py` | `[ ]` |
| 17.12. | Bezirke / Neckarstadt-West | Entwicklung der Radunfälle nach Bezirk, Veränderung in Neckarstadt-West | Auswertung und Karten 2016–2020 vs. 2021–2025, Prüfung auf bauliche Ursachen (Verkehrsversuch Innenstadt) | `[ ]` |
| 17.12. | Verkehrsversuch Innenstadt | Monatliche Unfälle im Zeitraum des Verkehrsversuchs (März 2022–2023), Trend | Notebook 08 | `[ ]` |
| 17.12. | Radverkehr vs. Unfälle | Vergleich mit Zähldaten, Zählstellen zusammenführen | Notebook 09: Download MobiData/Open Data, Unfälle je 1 Mio. Radfahrende | `[ ]` |
| 17.12. | Normierung | Unfälle je Einwohner, Kfz, Fläche für Bezirke/Stadtteile | Notebook 10, Statistikatlas-Daten eingebunden | `[ ]` |
| 17.12. | Hotspots | Top-10-Kreuzungen/Straßen in Heatmap, Unfälle je km, Markierung | Hotspot-Berechnung, Kartendarstellung | `[ ]` |
| 17.12. | Wann: Feierabend-Effekt | Ist „müde nach der Arbeit“ eine Ursache? Prüfe mit Zähldaten | Notebook 11, Risiko je Fahrt (Werktag/Wochenende, Mo–Fr), Poisson-Intervalle. **KI-Fehler:** Behauptung „nachmittags viel mehr Verkehr“ war ungeprüft; die Zähldaten zeigen nur einen leichten Unterschied | Autoren haben die Behauptung angezweifelt und die Formulierung auf „mögliche Ursachen“ geändert `[prüfen]` |
| 17.12. | Samstagnacht | Auffälliger Bereich Samstagnacht, Nachtleben? | Zusatzanalyse; kein belastbarer Effekt | Verworfen, nicht aufs Poster |
| 17.12. | Poster Wann / Wo | Zusammenfassen, kürzen, Intervalle angleichen | Text, gleiche Stundenachse 6–21 für beide Grafiken | Text vereinfacht |
| 18.12. | Karte Wo | Karte größer, Bezirksgrenzen sichtbarer | `hotspot_karte` | `[ ]` |
| 22.12. | Warum: Hotspots | Top-3-Hotspots und Ursachen, Steubenstr./Feldbergstr., Muster der Top 10, Alleinunfälle, Zählstelle Steubenstraße | Unfalltypen-Vergleich Hotspots vs. Stadt (Tabelle), Kurpfalzbrücke als Ausnahme. Recherche zu Presseberichten: `[Ergebnis/Quellen eintragen]` | `[ ]` |
| 22.12. | Codebook | Codebook für Teil 2 inklusive KI-Protokoll anlegen | Erster Entwurf dieses Codebooks | `[ ]` |
| 22.12. | Bewertung und Korrekturen | Arbeit nach den Bewertungskriterien bewerten, danach alle machbaren Korrekturen umsetzen | Einwohner aus Destatis (Notebook 05 neu ausgeführt, Aussage „2025 über Bundeswert“ korrigiert), Raten je km Straße (Warum), Abschnitt 3 (Routen je km, Korridor vs. Rest mit Chi², Hotspots auf dem Weg), alle Posterwerte im Skript berechnet, Pfad- und `.gitignore`-Korrekturen, Codebook Teil 1 und 3. **KI-Fehler in derselben Sitzung:** zuerst fälschlich „überlappende Routen zählen doppelt“ behauptet (pro Route ist das korrekt, der Korridor zählt jeden Unfall einmal); beim Rendern wurde die offene PowerPoint-Instanz geschlossen | `[ ]` |
| 22.12. | Roter Faden | Bewertungspunkt „kein roter Faden“: Leitfrage, Einleitung mit Hypothesen, Fazit-Box, Deutschland-Vergleich (bisher Abschnitt 1) als Kennzahlen | Brainstorming mit Varianten für Erzähllinie, Hypothesen H1–H3, Fazit und Layout; Prüfung Routen je Hotspot (4 der Top 10, 6 Routen an Nr. 9); Spec, Umsetzungsplan und Umsetzung in `build_poster.py`. **KI-Fehler:** Fazit-Satz „die gefährlichste Kreuzung ist die letzte“ vorgeschlagen und vor der Übernahme selbst korrigiert (auf der Ludwig-Frank-Route hat Nr. 7 mehr Unfälle als Nr. 9) | Autoren wählten: Trichter zum Hochschulweg, H1–H3, Fazit ohne Tipps, keine Ortsbegehung, gemeinsame Karte (Idee der Autoren), Korridor vs. Rest behalten |

### 5.3 Qualitätssicherung

- Alle Zahlen auf dem Poster berechnet `build_poster.py` beim Bauen. Die vorher fest eingetragenen Werte (Warum-Tabelle, Kurpfalzbrücke, 84 % Werktage, 25 % Feierabend, 66 % / 45 % Top 5) wurden am 22.12. exakt reproduziert.
- Der Build prüft mit `assert`: Hotspot-Rangfolge, Korridor-Paare wie Notebook 07, Routen je Hotspot, 2025 als Höchstwert, Chi²-Funktion gegen ein Rechenbeispiel.
- Nicht belegte oder nicht prüfbare Aussagen (z. B. Ursachen wie Müdigkeit, enge Brücke) sind im Poster als „mögliche Ursachen“ gekennzeichnet.
- `[ ]` Notebooks 09–11 von mindestens einem Autor neu ausgeführt, Ergebnisse stichprobenartig von Hand nachgerechnet.
- `[ ]` Quellen aus KI-Vorschlägen (Polizei, SimRa, GIDAS) wurden **nicht** geprüft und sind nicht verwendet.
- `[ ]` Erklärung zur KI-Nutzung nach Vorgabe der Hochschule ergänzen.
