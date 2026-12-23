"""Poster-Template (A1 hoch). Aufruf: uv run --with python-pptx python docs/poster/build_poster.py"""
import math
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from thm_dat_group_8.get_atlas_data import (build_kreuzungen, klassifiziere_radweg, klassifiziere_strasse,
                                            load_or_build_osm_cache)

HERE = Path(__file__).parent
IMG = HERE / "img"
OUT = HERE / "poster_template.pptx"

NAVY = RGBColor(0x1F, 0x38, 0x64)
RED = RGBColor(0xC0, 0x50, 0x4D)
LIGHT = RGBColor(0xEE, 0xF2, 0xF8)
CREAM = RGBColor(0xFD, 0xF1, 0xEE)
GREY = RGBColor(0x40, 0x40, 0x40)
PH = RGBColor(0x8A, 0x8A, 0x8A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

W, H = 23.39, 33.11
M = 0.8
CW = W - 2 * M

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
slide = prs.slides.add_slide(prs.slide_layouts[6])


def zahl(x, k=1):
    """Zahl mit Dezimalkomma für die Postertexte."""
    return f"{x:.{k}f}".replace(".", ",")


def ki(n, nenner):
    """Poisson-Rate n / nenner mit ca. 95-%-Intervall (log-Wald, n > 0)."""
    f = math.exp(1.96 / math.sqrt(n))
    return n / nenner, n / nenner / f, n / nenner * f


def rate_ratio(a1, n1, a2, n2):
    """Verhältnis der Poisson-Raten a1/n1 und a2/n2 mit ca. 95-%-Intervall (log-Wald)."""
    rr, f = a1 / n1 / (a2 / n2), math.exp(1.96 * math.sqrt(1 / a1 + 1 / a2))
    return rr, rr / f, rr * f


def rr_text(rr):
    return f"{zahl(rr[0])}-mal ({zahl(rr[1])}–{zahl(rr[2])})"


def chi2_2x2(a, n1, b, n2):
    """Chi²-Test (1 FG, ohne Stetigkeitskorrektur) für die Anteile a/n1 und b/n2. Rückgabe: p-Wert, Cramér's V."""
    n, k = n1 + n2, a + b
    chi2 = n * (a * (n2 - b) - b * (n1 - a)) ** 2 / (n1 * n2 * k * (n - k))
    return math.erfc(math.sqrt(chi2 / 2)), math.sqrt(chi2 / n)


assert abs(chi2_2x2(30, 100, 10, 100)[1] - 0.25) < 1e-9  # Selbsttest: Chi² = 12,5 bei n = 200


def p_text(p):
    return "p < 0,001" if p < 0.001 else f"p = {zahl(p, 3 if p < 0.01 else 2)}"


STUNDEN = range(6, 22)  # beide Grafiken: gleiche Achse (Stunden 6–21) und gleiche Plotfläche, damit sie sich übereinanderlegen lassen
AXES = [0.12, 0.24, 0.74, 0.56]


def stunden_achse(fig, ax):
    ax.set_xticks(range(len(STUNDEN)), [str(h) for h in STUNDEN], fontsize=10)
    ax.set_xlabel("Uhrzeit (Stunde des Unfalls)", fontsize=11)


def heatmap_wochentag_stunde():
    """Heatmap über alle Jahre 2016–2025 (stabiler als nur 2025). UWOCHENTAG: 1 = Sonntag."""
    import matplotlib.pyplot as plt
    import pandas as pd

    d = pd.read_csv(HERE.parents[1] / "data/processed/fahrradunfaelle_mannheim_2016_2025.csv", sep=";")
    tage = {2: "Mo", 3: "Di", 4: "Mi", 5: "Do", 6: "Fr", 7: "Sa", 1: "So"}
    m = pd.crosstab(d["UWOCHENTAG"], d["USTUNDE"]).reindex(index=list(tage), columns=STUNDEN, fill_value=0)
    fig = plt.figure(figsize=(8, 2.4))
    ax = fig.add_axes(AXES)
    im = ax.imshow(m.values, cmap="YlOrRd", aspect="auto")
    ax.set_yticks(range(7), tage.values(), fontsize=12)
    stunden_achse(fig, ax)
    n = f"{len(d):,}".replace(",", ".")
    ax.set_title(f"Radunfälle nach Wochentag und Uhrzeit, 2016–2025 (n = {n})", fontsize=12)
    fig.colorbar(im, cax=fig.add_axes([0.88, AXES[1], 0.02, AXES[3]])).set_label("Anzahl Unfälle", fontsize=11)
    fig.savefig(IMG / "heatmap_wochentag_stunde.png", dpi=200)
    plt.close(fig)
    return d.UWOCHENTAG.between(2, 6).mean() * 100, d.USTUNDE.between(16, 18).mean() * 100


WERKTAGE, FEIERABEND = heatmap_wochentag_stunde()  # Anteile in %: Mo–Fr (UWOCHENTAG 2–6) und 16:00–18:59 Uhr


def risiko_werktag_wochenende():
    """Unfälle je 1 Mio. gezählte Radfahrende je Stunde, 2017–2022 (Logik wie Notebook 11).
    Je Stunde ein gleitendes 3-Stunden-Fenster (Stunde ±1), sonst sind die Fallzahlen am Wochenende zu klein.
    Rückgabe: Rate Ratio werktags 15–17 Uhr gegenüber werktags 7–8 Uhr und gegenüber Sa–So 15–17 Uhr."""
    import matplotlib.pyplot as plt
    import pandas as pd

    rad = pd.read_csv(HERE.parents[1] / "cache/mannheim_radzaehler_stunde.csv", index_col=[0, 1]).iloc[:, 0].unstack()
    d = pd.read_csv(HERE.parents[1] / "data/processed/fahrradunfaelle_mannheim_2016_2025.csv", sep=";")
    d = d[(d.ISTRAD == 1) & d.UJAHR.between(2017, 2022)]
    unf = d.groupby([(d.UWOCHENTAG + 5) % 7, d.USTUNDE]).size().unstack(fill_value=0).reindex_like(rad).fillna(0)
    fig = plt.figure(figsize=(8, 2.4))
    ax = fig.add_axes(AXES)
    for tage, name, farbe in (([0, 1, 2, 3, 4], "Mo–Fr", "tab:red"), ([5, 6], "Sa–So", "tab:blue")):
        a = pd.Series({h: unf.loc[tage, [h - 1, h, h + 1]].sum().sum() for h in STUNDEN})
        n = pd.Series({h: rad.loc[tage, [h - 1, h, h + 1]].sum().sum() for h in STUNDEN})
        r, ci = a / n * 1e6, 1.96 * a**0.5 / n * 1e6
        ax.plot(range(len(STUNDEN)), r, marker="o", color=farbe, label=name)
        ax.fill_between(range(len(STUNDEN)), r - ci, r + ci, color=farbe, alpha=0.15)
    stunden_achse(fig, ax)
    ax.set_xlim(-0.5, len(STUNDEN) - 0.5)
    ax.set_ylabel("Unfälle je 1 Mio.\ngezählte Fahrten", fontsize=11)
    ax.set_ylim(bottom=0)
    ax.set_title("Unfälle je gezählter Fahrt, 2017–2022 (3 Zählstellen, 95-%-KI)", fontsize=12)
    ax.legend(fontsize=11)
    fig.savefig(IMG / "risiko_werktag_wochenende.png", dpi=200)
    plt.close(fig)

    def summe(t, tage, stunden):
        return t.loc[tage, stunden].to_numpy().sum()

    mo_fr = [0, 1, 2, 3, 4]
    nachmittag = summe(unf, mo_fr, [15, 16, 17]), summe(rad, mo_fr, [15, 16, 17])
    return (rate_ratio(*nachmittag, summe(unf, mo_fr, [7, 8]), summe(rad, mo_fr, [7, 8])),
            rate_ratio(*nachmittag, summe(unf, [5, 6], [15, 16, 17]), summe(rad, [5, 6], [15, 16, 17])))


RR_MORGEN, RR_WOCHENENDE = risiko_werktag_wochenende()


KARTE = (6.0, 7.3)  # gemeinsame Karte Hotspots + Routen (Zoll): links in Abschnitt 2
BEZIRKE_BALKEN = ((CW - 1.0) / 3, 5.6)  # Bezirks-Diagramm: ganze Spalte „Wo?“ in Abschnitt 1


def bezirke_je_einwohner():
    """Radunfälle je 10.000 Einwohner und Jahr (Tabelle aus Notebook 10), rot = Top 5 nach Anzahl."""
    import matplotlib.pyplot as plt
    import pandas as pd

    b = pd.read_csv(HERE.parents[1] / "data/processed/unfaelle_normiert_stadtbezirke.csv", sep=";", decimal=",", index_col=0)
    r = b["je_10k_einwohner"].sort_values()
    top5 = b["unfaelle"].nlargest(5).index
    fig = plt.figure(figsize=BEZIRKE_BALKEN)  # Originalgröße auf dem Poster, Schrift in pt wie gedruckt
    ax = fig.add_axes([0.42, 0.01, 0.48, 0.87])
    ax.barh(r.index, r.values, color=[f"#{RED}" if g in top5 else "lightgrey" for g in r.index])
    for i, v in enumerate(r.values):
        ax.text(v + 0.3, i, f"{v:.1f}".replace(".", ","), va="center", fontsize=12)
    ax.tick_params(axis="y", labelsize=13, length=0, pad=2)
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    fig.suptitle("Radunfälle je 10.000 Einwohner und Jahr, 2016–2025", fontsize=15)
    fig.savefig(IMG / "bezirke_je_einwohner.png", dpi=300)
    plt.close(fig)
    return b["unfaelle"][top5].sum() / b["unfaelle"].sum() * 100, b["einwohner"][top5].sum() / b["einwohner"].sum() * 100


TOP5_UNFAELLE, TOP5_EINWOHNER = bezirke_je_einwohner()  # Anteile der Top-5-Bezirke an Unfällen und Einwohnern in %

HOTSPOTS = [  # Kreuzung, Unfälle, Rang beim ADFC (Runder Tisch Radverkehr, 21.11.2025), "–" = nicht in dessen Top 10
    ("Steubenstr./Feldbergstr.", 32, "#1"),
    ("Steubenstr./Hans-Sachs-Ring", 20, "#3"),
    ("Friedrich-Ebert-/Mainstr.", 20, "#2"),
    ("Lange Rötterstr./Moselstr.", 18, "#5"),
    ("Kurpfalzbrücke Süd", 16, "#4"),
    ("Morchfeld-/Schildkrötstr.", 16, "#10"),
    ("Friedrich-Ebert-/Lange Rötterstr.", 14, "\u2013"),
    ("Friedrich-Ebert-/Eisenlohrstr.", 13, "#7"),
    ("Neckarauer Übergang", 12, "\u2013"),
    ("Kaiserring/Kunststr.", 11, "\u2013"),
]


def unfaelle_geo():
    """Radunfälle 2016–2025 als Punkte in EPSG:25832 (Index wie in der CSV)."""
    import geopandas as gpd
    import pandas as pd

    d = pd.read_csv(HERE.parents[1] / "data/processed/fahrradunfaelle_mannheim_2016_2025.csv", sep=";")
    return gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.LONGITUDE, d.LATITUDE), crs=4326).to_crs(25832)


UNF = unfaelle_geo()
TRAM, STRASSEN, BEZIRKE, _ = load_or_build_osm_cache()
KNOTEN = build_kreuzungen(STRASSEN)
GLEIS_15M = UNF.distance(TRAM.geometry.union_all()) <= 15
OHNE_GEGNER = UNF[["ISTPKW", "ISTFUSS", "ISTKRAD", "ISTGKFZ", "ISTSONSTIGE"]].fillna(0).sum(axis=1) == 0
ALLEIN = OHNE_GEGNER & UNF.UART.isin([0, 7, 8, 9])  # Sturz, Aufprall, Abkommen; andere Unfallarten ohne Gegner = Rad gegen Rad


def hotspots():
    """Top-10-Kreuzungen 2016–2025: meiste Radunfälle im 30-m-Radius. Jeder Unfall zählt nur für die stärkste
    Kreuzung, sonst erscheint eine Kreuzung mit mehreren OSM-Knoten mehrfach (Notebook 04: Hans-Sachs-Ring auf Platz 3 und 9).
    Rückgabe in Rangfolge: {Knoten-Index: Index der zugeordneten Unfälle}."""
    import geopandas as gpd

    paare = gpd.sjoin(UNF[["geometry"]].assign(score=4 - UNF.UKATEGORIE), gpd.GeoDataFrame(geometry=KNOTEN.buffer(30)),
                      predicate="within")
    top = {}
    for _ in HOTSPOTS:  # bei Gleichstand entscheidet die Schwere wie in Notebook 04 (getötet 3, schwer 2, leicht 1)
        g = paare.groupby("index_right")["score"].agg(["size", "sum"]).sort_values(["size", "sum"], ascending=False)
        top[g.index[0]] = paare.index[paare["index_right"] == g.index[0]]
        paare = paare.drop(top[g.index[0]])
    anzahl = [len(i) for i in top.values()]
    assert anzahl == [n for _, n, _ in HOTSPOTS], f"Rangfolge geändert, HOTSPOTS anpassen: {anzahl}"
    return top


TOP = hotspots()


def hotspot_karte():
    """Gemeinsame Karte für Abschnitt 2: Top-10-Hotspots (Nummern wie in der Tabelle), Bezirksgrenzen und die 11 Routen,
    gefärbt nach Radunfällen je km und Jahr (Farben wie im Routen-Diagramm), Stern an der Hochschule (Routenende)."""
    import contextily as ctx
    import geopandas as gpd
    import matplotlib.pyplot as plt
    from matplotlib import patheffects
    from shapely.geometry import box
    from shapely.ops import polylabel

    p = KNOTEN[list(TOP)]
    w, h = KARTE
    x0, y0, x1, y1 = gpd.GeoSeries([*p, *ROUTEN.geometry]).total_bounds
    hx = max((x1 - x0) / 2 + 150, ((y1 - y0) / 2 + 150) * w / h)  # alle Hotspots und Routen + mind. 150 m Rand
    hy = hx * h / w
    rahmen = box((x0 + x1) / 2 - hx, (y0 + y1) / 2 - hy, (x0 + x1) / 2 + hx, (y0 + y1) / 2 + hy)
    fig = plt.figure(figsize=KARTE)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(rahmen.bounds[0], rahmen.bounds[2]), ylim=(rahmen.bounds[1], rahmen.bounds[3]))
    ax.set_axis_off()
    ctx.set_cache_dir(HERE.parents[1] / "cache/tiles")
    ctx.add_basemap(ax, crs="EPSG:25832", source="https://tile.openstreetmap.org/{z}/{x}/{y}.png", zoom=15, alpha=0.5,
                    headers={"User-Agent": "THM-Mannheim-Radunfallanalyse/1.0"}, attribution=False)
    ax.text(0.01, 0.005, "© OpenStreetMap-Mitwirkende", transform=ax.transAxes, fontsize=6)
    halo = [patheffects.withStroke(linewidth=3, foreground="white")]
    BEZIRKE.boundary.plot(ax=ax, color=f"#{NAVY}", linewidth=1.6, path_effects=halo)
    rmax = ROUTEN_RATE.r.max()
    ROUTEN.plot(ax=ax, color=[routen_farbe(ROUTEN_RATE.r[name], rmax) for name in ROUTEN.index], linewidth=3.5, zorder=2)
    for name, g in ROUTEN.geometry.items():  # Wohnheim am Routenanfang (wie Notebook 07)
        s = g.interpolate(0)
        ax.annotate(name, (s.x, s.y), xytext=(4, 4), textcoords="offset points", fontsize=8, weight="bold",
                    color=f"#{GREY}", path_effects=halo, zorder=5)
    ziel = ROUTEN.geometry.iloc[0].interpolate(1, normalized=True)  # alle Routen enden 89 m vom Hochschul-Punkt
    ax.scatter(ziel.x, ziel.y, s=220, marker="*", color=f"#{NAVY}", edgecolor="white", zorder=2.5)
    ax.annotate("Hochschule", (ziel.x, ziel.y), xytext=(8, -12), textcoords="offset points", fontsize=9, weight="bold",
                color=f"#{NAVY}", path_effects=halo, zorder=5)
    # Bezirksnamen an die freieste Stelle: mind. 400 m vom Kartenrand (sonst abgeschnitten), 200 m von den Hotspots und
    # 100 m von den Routen, nur wenn dort mind. 0,2 km² frei sind (sonst kein Platz für den Namen)
    frei = rahmen.buffer(-400).difference(p.buffer(200).union_all()).difference(ROUTEN.buffer(100).union_all())
    for name, geom in zip(BEZIRKE["name"], BEZIRKE.geometry):
        flaeche = geom.intersection(frei)
        if flaeche.area > 2e5:
            pt = polylabel(max(getattr(flaeche, "geoms", [flaeche]), key=lambda g: g.area), 10)
            ax.annotate(name.replace("/", "/\n").replace("-", "-\n"), (pt.x, pt.y), ha="center", va="center", fontsize=8,
                        weight="bold", color=f"#{NAVY}", path_effects=halo)
    ax.scatter(p.x, p.y, s=[100 + 5 * len(i) for i in TOP.values()], color=f"#{RED}", edgecolor="white", linewidth=1, zorder=3)
    for i, (x, y) in enumerate(zip(p.x, p.y), 1):
        ax.annotate(str(i), (x, y), ha="center", va="center", color="white", fontsize=8.5, weight="bold", zorder=4)
    fig.savefig(IMG / "hotspots_karte.png", dpi=300)
    plt.close(fig)


TW = (CW - 1.0) / 3  # Spaltenbreite (Zoll) der drei Spalten in Einleitung, Abschnitt 1 und Fazit
WARUM_H = 2.75  # Höhe der Warum-Grafik (Zoll)
NETZ_TYPEN = {"trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link", "tertiary",
              "tertiary_link", "unclassified", "residential", "living_street", "cycleway"}


def strassennetz():
    """Straßen und Radwege aus OSM (ohne Fußwege, Pfade, Zufahrten), Hin- und Rückrichtung nur einmal, je Kante Gleis
    (Kantenmitte ≤ 15 m vom Gleis), Radinfrastruktur und Straßentyp. Jeder Unfall gehört zur nächsten Kante (≤ 25 m),
    so nutzen Zähler (Unfälle) und Nenner (km) dieselben Kanten."""
    import geopandas as gpd
    import numpy as np
    import pandas as pd

    s = STRASSEN.assign(highway=STRASSEN.highway.str.strip("[]'").str.split("'").str[0])  # Listen-Tags: erster Typ
    s = s[s.highway.isin(NETZ_TYPEN)]
    s = s[~pd.DataFrame({"a": np.minimum(s.u, s.v), "b": np.maximum(s.u, s.v), "k": s.key}).duplicated().to_numpy()]
    s = s.assign(gleis=s.geometry.interpolate(0.5, normalized=True).distance(TRAM.geometry.union_all()) <= 15,
                 rad=s.apply(klassifiziere_radweg, axis=1), tempo=s.apply(klassifiziere_strasse, axis=1))
    j = gpd.sjoin_nearest(UNF[["geometry"]], s[["gleis", "rad", "tempo", "geometry"]], how="left", max_distance=25)
    return s, j[~j.index.duplicated()][["gleis", "rad", "tempo"]]


NETZ, NETZ_UNF = strassennetz()  # NETZ_UNF: je Unfall die Merkmale der nächsten Kante, leer ohne Kante im Umkreis von 25 m
print(f"Straßennetz: {NETZ.length.sum() / 1000:.0f} km, Unfälle ohne Kante ≤ 25 m: {NETZ_UNF.rad.isna().sum()}")

WARUM_GRUPPEN = [  # Spalte, Wert, Beschriftung; je Merkmal zuerst der Bezug (grau) für das Verhältnis im Text
    ("gleis", False, "ohne Gleis"), ("gleis", True, "Gleis ≤ 15 m"),
    ("rad", "Mischverkehr (kein Radweg)", "kein Radweg"), ("rad", "Radfahr-/Schutzstreifen", "Rad-/Schutzstreifen"),
    ("rad", "Baulicher Radweg", "baulicher Radweg"), ("rad", "Fahrradstraße", "Fahrradstraße"),
    ("tempo", "Tempo-30 / Wohnstraße", "Tempo 30 / Wohnstraße"), ("tempo", "Hauptstraße (50 km/h)", "Hauptstraße"),
    ("tempo", "Sonstige Straße", "sonstige Straße"),
]


def warum_je_km():
    """Radunfälle je km Straße und Jahr (2016–2025) nach Umfeld der Kante, 95-%-KI (Poisson).
    Rückgabe: Rate Ratio Gleis gegenüber ohne Gleis und Rad-/Schutzstreifen gegenüber kein Radweg."""
    import matplotlib.pyplot as plt
    import pandas as pd

    w = pd.DataFrame([(sp, wert, name, (NETZ_UNF[sp] == wert).sum(), NETZ.length[NETZ[sp] == wert].sum() / 1000)
                      for sp, wert, name in WARUM_GRUPPEN], columns=["spalte", "wert", "name", "n", "km"])
    w = w.join(pd.DataFrame([ki(n, km * 10) for n, km in zip(w.n, w.km)], columns=["r", "lo", "hi"]))
    gruppe = list(dict.fromkeys(w.spalte))
    y = [-(i + gruppe.index(sp) * 0.6) for i, sp in enumerate(w.spalte)]
    fig = plt.figure(figsize=(TW, WARUM_H))
    ax = fig.add_axes([0.3, 0.09, 0.66, 0.8])
    ax.barh(y, w.r, xerr=[w.r - w.lo, w.hi - w.r], height=0.7, ecolor="black", capsize=2,
            color=["lightgrey" if bezug else f"#{NAVY}" for bezug in ~w.spalte.duplicated()])
    for yy, r, hi in zip(y, w.r, w.hi):
        ax.text(hi + 0.02, yy, zahl(r, 2), va="center", fontsize=10)
    ax.set_yticks(y, w.name, fontsize=11)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", labelsize=10)
    ax.xaxis.set_major_formatter(lambda x, _: zahl(x))
    ax.set_xlim(0, w.hi.max() * 1.15)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Radunfälle je km Straße und Jahr, 2016–2025 (95-%-KI)", fontsize=12)
    fig.savefig(IMG / "warum_je_km.png", dpi=200)
    plt.close(fig)
    print(w.round(3).to_string())

    def rr(spalte, wert):
        a, b = w[w.spalte == spalte].iloc[0], w[(w.spalte == spalte) & (w.wert == wert)].iloc[0]
        return rate_ratio(b.n, b.km, a.n, a.km)

    return rr("gleis", True), rr("rad", "Radfahr-/Schutzstreifen")


RR_GLEIS, RR_STREIFEN = warum_je_km()


def warum_tabelle():
    """Anteile in %, 2016–2025: Top 3 / Top 10 = Unfälle im 30-m-Radius der Hotspots,
    UART 5 = Zusammenstoß mit einbiegendem/kreuzendem Fahrzeug, ISTPKW = Pkw beteiligt."""
    gruppen = list(TOP.values())
    zeilen = [["", "Einbiegen/Kreuzen", "Pkw dabei"]]
    for name, idx in (("Top 3", gruppen[:3]), ("Top 10", gruppen), ("Stadt", [UNF.index])):
        u = UNF.loc[[i for g in idx for i in g]]
        zeilen.append([name, f"{(u.UART == 5).mean() * 100:.0f} %", f"{(u.ISTPKW == 1).mean() * 100:.0f} %"])
    return zeilen


def kurpfalzbruecke():
    """Kasten zum Hotspot Kurpfalzbrücke Süd: Stürze (Alleinunfälle) und Nässe/Glätte, Gegenverkehr (UART 4),
    Zählstelle Kurpfalzbrücke (100043761, Monatswerte 2017–2022)."""
    import pandas as pd

    nr = [name for name, _, _ in HOTSPOTS].index("Kurpfalzbrücke Süd")
    idx = list(TOP.values())[nr]
    u, sturz, nass = UNF.loc[idx], ALLEIN[idx], UNF.STRASSENZUSTAND.isin([1, 2])
    gv = u.UART == 4
    z = pd.read_csv(HERE.parents[1] / "cache/mannheim_radzaehler_monat.csv")
    z = z.loc[(z.site == 100043761) & (z.monat // 100).between(2017, 2022), "n"].sum()
    return nr + 1, [
        f"- {sturz.sum()} Stürze, {(sturz & nass[idx]).sum()} davon bei Nässe/Glätte (alle Stürze: {nass[ALLEIN].mean() * 100:.0f} %)",
        f"- {gv.sum()} Zusammenstöße mit Gegenverkehr (Stadt: {(UNF.UART == 4).mean() * 100:.0f} %), "
        f"{(gv & OHNE_GEGNER[idx]).sum()} davon Rad gegen Rad",
        f"- Zählstelle: {zahl(z / 6 / 1e6)} Mio. Radfahrende/Jahr, nur {zahl(u.UJAHR.between(2017, 2022).sum() / z * 1e6)} "
        "Unfälle je Mio. (2017–22)",
        "- Mögliche Ursachen: Belag bei Nässe, enge Brücke (nicht prüfbar)",
    ]


WARUM_TABELLE = warum_tabelle()
KURPFALZ_NR, KURPFALZ = kurpfalzbruecke()


def staedte_vergleich():
    """Radunfälle je 100.000 Einwohner und Jahr 2020–2025 (Tabelle aus Notebook 05, Einwohner: Destatis).
    Rückgabe: Raten der 16 Städte (aufsteigend) und Deutschland."""
    import pandas as pd

    r = pd.read_csv(HERE.parents[1] / "data/processed/staedte_radunfaelle_2020_2025.csv", sep=";", index_col=0)["rate"]
    de = r.pop("Deutschland")
    return r.sort_values(), de


STAEDTE, RATE_DE = staedte_vergleich()
RANG = list(STAEDTE[::-1].index).index("Mannheim") + 1
JE_JAHR = UNF.groupby("UJAHR").size()
assert JE_JAHR.idxmax() == 2025, "2025 ist nicht mehr das Jahr mit den meisten Radunfällen: Text in Einleitung und Kennzahlen anpassen"
PLUS_2025 = (JE_JAHR[2025] / JE_JAHR.loc[2016:2024].mean() - 1) * 100

S3 = ((CW - KARTE[0] - 0.8) / 2, 2.95)  # Grafikfelder unter der Top-10-Tabelle, rechts neben der Karte in Abschnitt 2 (Zoll)


def routen():
    """11 Fahrradrouten (openrouteservice, Dateiname = Wohnheim) und alle Paare (Unfall, Route) im 15-m-Korridor."""
    import geopandas as gpd
    import pandas as pd

    teile = [gpd.read_file(f).to_crs(25832).assign(wohnheim=f.stem.removesuffix("_route").replace("_", "-").title())
             for f in sorted((HERE.parents[1] / "data/fahrrad_routen").glob("*.geojson"))]
    r = gpd.GeoDataFrame(pd.concat(teile)[["wohnheim", "geometry"]], crs=25832).dissolve("wohnheim")
    treffer = gpd.sjoin(UNF[["geometry"]], r.reset_index(), predicate="dwithin", distance=15)
    nb07 = pd.read_csv(HERE.parents[1] / "data/processed/unfaelle_pro_wohnheim.csv", sep=";")
    assert len(treffer) == len(nb07), "Korridor weicht von Notebook 07 (unfaelle_pro_wohnheim.csv) ab"
    return r, treffer


ROUTEN, TREFFER = routen()
KORRIDOR = UNF.index.isin(TREFFER.index)
KORRIDOR_KM = ROUTEN.buffer(15).union_all().area / 30 / 1000  # Länge der Routen, gemeinsame Abschnitte nur einmal


def routen_farbe(r, rmax):
    """Farbe je Route nach Radunfällen je km und Jahr, gleich in Karte und Diagramm: orange = wenige, dunkelrot = viele."""
    from matplotlib import colormaps

    return colormaps["YlOrRd"](0.35 + 0.65 * r / rmax)


def routen_je_km():
    """Radunfälle je km Route und Jahr (2016–2025) mit 95-%-KI. Gemeinsame Abschnitte zählen für jede Route.
    Farben wie die Routen in der Karte. Rückgabe je Wohnheim: Rate r, KI lo/hi, Unfälle n, km."""
    import matplotlib.pyplot as plt
    import pandas as pd

    km = ROUTEN.length / 1000
    n = TREFFER.groupby("wohnheim").size().reindex(km.index, fill_value=0)
    w = pd.DataFrame([ki(a, k * 10) for a, k in zip(n, km)], index=km.index, columns=["r", "lo", "hi"])
    w = w.assign(n=n, km=km).sort_values("r")
    fig = plt.figure(figsize=S3)
    ax = fig.add_axes([0.2, 0.1, 0.77, 0.8])
    ax.barh(w.index, w.r, xerr=[w.r - w.lo, w.hi - w.r], height=0.7, color=[routen_farbe(r, w.r.max()) for r in w.r],
            ecolor="black", capsize=2)
    for i, (r, hi, a, k) in enumerate(zip(w.r, w.hi, w.n, w.km)):
        ax.text(hi + 0.08, i, f"{zahl(r)}  (n = {a}, {zahl(k)} km)", va="center", fontsize=10)
    ax.set_xlim(0, w.hi.max() * 1.6)
    ax.tick_params(axis="y", labelsize=11, length=0)
    ax.tick_params(axis="x", labelsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Radunfälle je km Route und Jahr, 2016–2025 (95-%-KI)", fontsize=12)
    fig.savefig(IMG / "routen_je_km.png", dpi=200)
    plt.close(fig)
    print(w.round(2).to_string())
    return w


def korridor_vs_rest():
    """Anteile der Unfälle im Korridor (≤ 15 m von einer Route) und im Rest der Stadt mit Chi²-Test (2016–2025).
    Gleis = Unfallort ≤ 15 m vom Gleis; Radweg und Straßentyp von der nächsten Kante (Unfälle ohne Kante zählen nicht)."""
    import matplotlib.pyplot as plt

    merkmale = {
        "Einbiegen/Kreuzen": UNF.UART == 5,
        "Gleis ≤ 15 m": GLEIS_15M,
        "kein Radweg": (NETZ_UNF.rad == "Mischverkehr (kein Radweg)").where(NETZ_UNF.rad.notna()),
        "Hauptstraße": (NETZ_UNF.tempo == "Hauptstraße (50 km/h)").where(NETZ_UNF.tempo.notna()),
        "Dunkelheit/Dämmerung": UNF.ULICHTVERH.isin([1, 2]),
        "schwer/tödlich": UNF.UKATEGORIE <= 2,
    }
    zeilen = []
    for name, m in merkmale.items():
        k, r = m[KORRIDOR & m.notna()].astype(bool), m[~KORRIDOR & m.notna()].astype(bool)
        zeilen.append((name, k.mean() * 100, r.mean() * 100, *chi2_2x2(k.sum(), len(k), r.sum(), len(r))))
    y = list(range(len(zeilen)))[::-1]
    fig = plt.figure(figsize=S3)
    ax = fig.add_axes([0.27, 0.09, 0.7, 0.8])
    ax.barh([i + 0.19 for i in y], [z[1] for z in zeilen], height=0.38, color=f"#{RED}", label=f"Korridor (n = {KORRIDOR.sum()})")
    ax.barh([i - 0.19 for i in y], [z[2] for z in zeilen], height=0.38, color="lightgrey",
            label=f"Rest der Stadt (n = {(~KORRIDOR).sum()})")
    for i, z in zip(y, zeilen):
        ax.text(z[1] + 1, i + 0.19, f"{z[1]:.0f} %", va="center", fontsize=9)
        ax.text(z[2] + 1, i - 0.19, f"{z[2]:.0f} %", va="center", fontsize=9)
    ax.set_yticks(y, [f"{z[0]}\n{p_text(z[3])}" for z in zeilen], fontsize=10)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", labelsize=10)
    ax.set_xlim(0, max(max(z[1], z[2]) for z in zeilen) * 1.15)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=10, loc="lower right")
    ax.set_title("Anteil der Radunfälle mit Merkmal, 2016–2025 (Chi²-Test)", fontsize=12)
    fig.savefig(IMG / "korridor_vs_rest.png", dpi=200)
    plt.close(fig)
    for z in zeilen:
        print(f"{z[0]}: Korridor {z[1]:.1f} %, Rest {z[2]:.1f} %, p = {z[3]:.2g}, V = {z[4]:.2f}")
    return zeilen


ROUTEN_RATE = routen_je_km()  # je Wohnheim: r (Unfälle je km und Jahr), lo, hi, n, km
KVR = {z[0]: z for z in korridor_vs_rest()}  # Merkmal: (Name, % Korridor, % Rest, p, V)
HOTSPOT_ROUTEN = [[w for w, g in ROUTEN.geometry.items() if g.distance(KNOTEN[k]) <= 30] for k in TOP]  # Rangfolge wie HOTSPOTS
assert [len(r) for r in HOTSPOT_ROUTEN] == [0, 1, 0, 0, 0, 0, 1, 0, 6, 1], \
    "Routen an den Hotspots geändert: Texte in Abschnitt 2 und im Fazit prüfen"
hotspot_karte()


def rect(x, y, w, h, fill=None, line=None, dash=False, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(2)
        if dash:
            s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    s.shadow.inherit = False
    return s


def text(x, y, w, h, paras, size=18, color=GREY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, italic=False):
    """Absätze mit '- ' am Anfang werden Aufzählungspunkte."""
    tf = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, p_text in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = "\u2022  " + p_text[2:] if p_text.startswith("- ") else p_text
        f = r.font
        f.size, f.name, f.bold, f.italic = Pt(size), FONT, bold, italic
        f.color.rgb = color
        p.alignment = align
        p.space_after = Pt(4)


def picture(name, x, y, w, h):
    """Bild in Box (w x h) einpassen und zentrieren."""
    iw, ih = Image.open(IMG / name).size
    s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s
    slide.shapes.add_picture(str(IMG / name), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                             Inches(pw), Inches(ph))


def section(y, nr, title, message):
    """Abschnittsband: Nummer, Titel, Kernaussage in einem Satz."""
    rect(M, y, CW, 0.8, NAVY)
    rect(M, y, 0.8, 0.8, RED)
    text(M, y, 0.8, 0.8, [str(nr)], size=32, color=WHITE, bold=True, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    text(M + 1.0, y, CW - 1.0, 0.8, [title], size=30, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(M, y + 0.85, CW, 0.55, [message], size=21, color=RED, bold=True, italic=True)
    return y + 1.45


def badge(x, y, h):
    """Hypothesen-Marke H1–H3, gleich in Einleitung, Ergebnissen und Fazit."""
    rect(x, y, 0.62, 0.42, RED, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(x, y, 0.62, 0.42, [h], size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def tile(x, y, w, title, h=None):
    """Kachel-Überschrift, optional mit Hypothesen-Marke davor."""
    if h:
        badge(x, y + 0.02, h)
        x, w = x + 0.75, w - 0.75
    text(x, y, w, 0.45, [title], size=20, color=NAVY, bold=True)
    return y + 0.5


def caption(x, y, w, h, s):
    text(x, y, w, h, [s], size=15, color=GREY)


def table(x, y, w, rows, col_w, size=14, row_h=0.36):
    tbl = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w),
                                 Inches(row_h * len(rows))).table
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.text = val
            c.margin_top = c.margin_bottom = Inches(0.02)
            c.fill.solid()
            c.fill.fore_color.rgb = NAVY if i == 0 else (LIGHT if i % 2 else WHITE)
            for p in c.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size, r.font.name, r.font.bold = Pt(size), FONT, i == 0
                    r.font.color.rgb = WHITE if i == 0 else (PH if "[" in val else GREY)


def number_card(x, y, w, h, big, label):
    rect(x, y, w, h, LIGHT)
    rect(x, y, 0.12, h, RED)
    text(x + 0.25, y + 0.1, w - 0.35, h * 0.55, [big], size=44, color=NAVY, bold=True,
         anchor=MSO_ANCHOR.MIDDLE)
    text(x + 0.25, y + h * 0.58, w - 0.35, h * 0.4, [label], size=13, color=GREY)


# ================= Kopf =================
rect(0, 0, W, 3.2, NAVY)
rect(M, 0.55, 2.1, 2.1, WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(M, 0.55, 2.1, 2.1, ["[Logo]"], size=20, color=PH, bold=True, align=PP_ALIGN.CENTER,
     anchor=MSO_ANCHOR.MIDDLE)
text(3.3, 0.35, W - 4.1, 1.7, ["Wo kracht's auf dem Weg zur Hochschule?"], size=60, color=WHITE,
     bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(3.3, 2.0, W - 4.1, 1.1, [
    "Fahrradunfälle in Mannheim: von Deutschland über die Stadtteile bis zum Weg vom Wohnheim zur Hochschule",
    "[Name 1], [Name 2], [Name 3]  |  [Hochschule, Studiengang]  |  Data Science, WiSe 2025/26",
], size=21, color=WHITE)

# Drei Spalten mit denselben x in Einleitung, Abschnitt 1 und Fazit: H1–H3 stehen untereinander
tw = TW
xs = [M + i * (tw + 0.5) for i in range(3)]
x1, x2, x3 = xs
N_UNF = f"{len(UNF):,}".replace(",", ".")
NETZ_ANTEIL = KORRIDOR_KM / (NETZ.length.sum() / 1000) * 100  # Anteil der Routen am Straßennetz in %

# ================= Einleitung =================
rect(M, 3.5, 0.12, 1.15, RED)
text(M + 0.25, 3.45, CW - 0.25, 1.25, [
    f"Mannheim liegt bei Radunfällen {'unter' if STAEDTE['Mannheim'] < RATE_DE else 'über'} dem Bundesschnitt, hatte "
    "2025 aber so viele wie nie seit 2016. Viele Studierende fahren täglich mit dem Rad vom Wohnheim zur Hochschule "
    f"\u2013 wann, wo und warum kracht es auf diesem Weg? Mit {N_UNF} polizeilich erfassten Radunfällen (Unfallatlas "
    "2016\u20132025), Zähldaten und OpenStreetMap prüfen wir drei Hypothesen:",
], size=21)
for x, h, s in zip(xs, ["H1", "H2", "H3"], [
    "Wann: Werktags nach Feierabend ist jede Fahrt riskanter als morgens.",
    "Wo: Unfälle ballen sich in wenigen Bezirken und Kreuzungen, und die Wege zur Hochschule führen hindurch.",
    "Warum: An den Hotspots kracht es vor allem beim Einbiegen und Kreuzen mit Pkw.",
]):
    rect(x, 4.85, tw, 1.3, WHITE, NAVY)
    badge(x + 0.15, 4.97, h)
    text(x + 0.85, 4.9, tw - 0.95, 1.2, [s], size=17, color=NAVY, bold=True)

# ================= Kennzahlen =================
kw = (CW - 3 * 0.4) / 4
for i, (gross, label) in enumerate([
    (N_UNF, "Radunfälle mit Personenschaden, Mannheim 2016\u20132025"),
    (f"{STAEDTE['Mannheim']:.0f} vs. {RATE_DE:.0f}",
     f"Radunfälle je 100.000 EW und Jahr 2020\u20132025: Mannheim vs. Deutschland (Rang {RANG} von {len(STAEDTE)} Vergleichsstädten)"),
    (f"+{PLUS_2025:.0f} %", f"Mannheim 2025: {JE_JAHR[2025]} Radunfälle, Höchstwert seit 2016 "
                            f"(Ø 2016\u20132024: {JE_JAHR.loc[2016:2024].mean():.0f})"),
    (str(len(ROUTEN)), "Wohnheime mit je einer Fahrradroute zur Hochschule"),
]):
    number_card(M + i * (kw + 0.4), 6.4, kw, 1.6, gross, label)
text(M, 8.05, CW, 0.45, ["Viele Unfälle \u2260 gefährlich: Ohne Radverkehrsmenge ist eine Rate kein Risiko \u2013 "
                         "deshalb rechnet H1 je gezählter Fahrt."], size=17, color=NAVY, italic=True)

# ================= 1 Ganz Mannheim =================
y = section(8.7, 1, "Ganz Mannheim: Wann, wo und warum?",
            "Nach Feierabend riskanter, in fünf Bezirken gehäuft, an Hotspots meist beim Einbiegen mit Pkw.")

# Spalte 1: Wann (H1)
yy = tile(x1, y, tw, "Wann? Wochentag und Uhrzeit", "H1")
ph = tw * 2.4 / 8  # Bildhöhe bei Breite tw; beide Grafiken direkt untereinander, Achsen fluchten
picture("heatmap_wochentag_stunde.png", x1, yy, tw, ph)
picture("risiko_werktag_wochenende.png", x1, yy + ph, tw, ph)
caption(x1, yy + 2 * ph + 0.05, tw, 1.3, f"{WERKTAGE:.0f} % der Unfälle an Werktagen, {FEIERABEND:.0f} % zwischen 16 und 19 Uhr. "
        f"Je gezählter Fahrt werktags 15–17 Uhr {rr_text(RR_MORGEN)} so viele Unfälle wie 7–8 Uhr und "
        f"{rr_text(RR_WOCHENENDE)} so viele wie am Wochenende (95-%-KI, Zeitfenster explorativ gewählt).")
rect(x1, yy + 2 * ph + 1.45, tw, 1.15, CREAM)
text(x1 + 0.1, yy + 2 * ph + 1.5, tw - 0.2, 1.05, [
    "Mögliche Ursachen: Kfz-Verkehr, Eile, Müdigkeit. Die Daten erlauben keine Aussage zur Ursache.",
], size=15, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# Spalte 2: Wo (H2); Kreuzungen und Karte stehen in Abschnitt 2
yy = tile(x2, y, tw, "Wo? Bezirke mit den meisten Radunfällen", "H2")
picture("bezirke_je_einwohner.png", x2, yy, *BEZIRKE_BALKEN)
caption(x2, yy + BEZIRKE_BALKEN[1] + 0.05, tw, 1.1, f"Top 5 (rot): {TOP5_UNFAELLE:.0f} % der Radunfälle, aber nur "
        f"{TOP5_EINWOHNER:.0f} % der Einwohner. Innenstadt/Jungbusch liegt vorn, auch je Fläche oder Straßen-km. "
        "Seit 2016 stabil. Die Kreuzungen zeigt Abschnitt 2.")

# Spalte 3: Warum (H3)
yy = tile(x3, y, tw, "Warum? Umfeld der Unfälle", "H3")
picture("warum_je_km.png", x3, yy, tw, WARUM_H)
caption(x3, yy + WARUM_H + 0.05, tw, 0.85, f"Je km: an Gleisen {rr_text(RR_GLEIS)} so viele Radunfälle wie ohne Gleis, an "
        f"Schutzstreifen {rr_text(RR_STREIFEN)} so viele wie ohne Radweg (95-%-KI). Dort fährt aber auch mehr Verkehr.")
ty = yy + WARUM_H + 0.95
table(x3, ty, tw, WARUM_TABELLE, [tw - 3.8, 2.3, 1.5], size=13, row_h=0.32)
caption(x3, ty + 1.33, tw, 0.6, "Die Hotspots sind vor allem Einbiegen-/Kreuzen-Konflikte mit Pkw.")
by = ty + 2.0
rect(x3, by, tw, 1.9, CREAM)
text(x3 + 0.1, by + 0.05, tw - 0.2, 0.4, [f"Ausnahme: Kurpfalzbrücke Süd (Nr. {KURPFALZ_NR})"], size=15, color=NAVY, bold=True)
text(x3 + 0.1, by + 0.45, tw - 0.2, 1.4, KURPFALZ, size=14)

# ================= 2 Weg zur Hochschule =================
y = section(18.45, 2, "Der Weg vom Wohnheim zur Hochschule",
            f"Die Wege sind nur {zahl(NETZ_ANTEIL)} % des Straßennetzes, aber dort passieren {KORRIDOR.mean() * 100:.0f} % "
            f"aller Radunfälle \u2013 {len(HOTSPOT_ROUTEN[8])} von {len(ROUTEN)} führen über Hotspot Nr. 9.")
picture("hotspots_karte.png", M, y, *KARTE)
caption(M, y + KARTE[1] + 0.05, KARTE[0], 0.6, f"Linien: {len(ROUTEN)} Routen (openrouteservice), Farbe = Radunfälle "
        "je km und Jahr im 15-m-Korridor. Rot: Top-10-Hotspots (Nr. wie Tabelle).")
rx, rw = M + KARTE[0] + 0.4, CW - KARTE[0] - 0.4
yy = tile(rx, y, rw, "Wo genau? Top-10-Hotspots und Wohnheim-Routen", "H2")
table(rx, yy, rw, [["Nr.", "Kreuzung", "n", "ADFC", "Routen (Wohnheim)"]]
      + [[str(i), name, str(n), adfc, ", ".join(r) or "\u2013"]
         for i, ((name, n, adfc), r) in enumerate(zip(HOTSPOTS, HOTSPOT_ROUTEN), 1)],
      [0.5, 4.3, 0.5, 0.75, rw - 6.05], size=13, row_h=0.3)
caption(rx, yy + 11 * 0.3 + 0.05, rw, 0.55, "Unfälle im 30-m-Radius, 2016\u20132025. Der ADFC (Nov. 2025) hat dieselben "
        "Top 5 und 7 unserer 10 Hotspots. Route = führt höchstens 30 m an der Kreuzung vorbei; Nr. 9 liegt direkt an der "
        "Hochschule.")
yy += 11 * 0.3 + 0.65
tile(rx, yy, S3[0], "Welche Route hat die meisten Unfälle je km?", "H2")
picture("routen_je_km.png", rx, yy + 0.5, *S3)
tile(rx + S3[0] + 0.4, yy, S3[0], "Was ist auf den Routen anders?", "H3")
picture("korridor_vs_rest.png", rx + S3[0] + 0.4, yy + 0.5, *S3)

# ================= Fazit =================
EINBIEGEN = KVR["Einbiegen/Kreuzen"]  # (Name, % Korridor, % Rest, p, V)
rect(M - 0.2, 28.0, CW + 0.4, 3.0, RED)
text(M, 28.05, CW, 0.55, ["Fazit: Wo kracht's auf dem Weg zur Hochschule?"], size=26, color=WHITE, bold=True)
text(M, 28.6, CW, 0.85, [
    f"Auf den Wegen zur Hochschule passieren {KORRIDOR.mean() * 100:.0f} % aller Radunfälle, auf nur "
    f"{zahl(NETZ_ANTEIL)} % des Straßennetzes. {len(HOTSPOT_ROUTEN[8])} von {len(ROUTEN)} Routen führen über den "
    f"Hotspot {HOTSPOTS[8][0]} direkt vor der Hochschule. Es kracht am häufigsten beim Einbiegen mit Pkw, auf den Routen oft "
    "an Gleisen, und nach Feierabend ist jede Fahrt riskanter.",
], size=19, color=WHITE)
for x, h, s in zip(xs, ["H1", "H2", "H3"], [
    f"\u2714 Je gezählter Fahrt werktags 15\u201317 Uhr {rr_text(RR_MORGEN)} so viele Unfälle wie 7\u20138 Uhr. "
    "Ursache offen.",
    f"\u2714 {TOP5_UNFAELLE:.0f} % der Unfälle in 5 Bezirken. Die Routen sind {zahl(NETZ_ANTEIL)} % des Netzes mit "
    f"{KORRIDOR.mean() * 100:.0f} % der Unfälle. Nur {sum(map(bool, HOTSPOT_ROUTEN))} der Top-10-Hotspots liegen auf "
    "einer Route.",
    f"\u2714 Top-3-Hotspots: {WARUM_TABELLE[1][1]} Einbiegen/Kreuzen (Stadt {WARUM_TABELLE[3][1]}), auf den Routen "
    f"{EINBIEGEN[1]:.0f} % (Rest {EINBIEGEN[2]:.0f} %).",
]):
    rect(x, 29.5, tw, 1.35, WHITE)
    badge(x + 0.15, 29.62, h)
    text(x + 0.85, 29.55, tw - 0.95, 1.25, [s], size=16, color=NAVY)

# ================= Grenzen =================
rect(M, 31.1, CW, 0.7, LIGHT)
text(M + 0.15, 31.1, CW - 0.3, 0.7, [
    "Grenzen: nur Hellfeld (polizeilich erfasste Unfälle mit Personenschaden) \u00b7 Fahrten nur an 3 Zählstellen "
    "gezählt (2017\u20132022), Raten je km ohne Radverkehr je Straße \u00b7 kein Tagesdatum, je Wohnheim nur eine Route",
], size=15, anchor=MSO_ANCHOR.MIDDLE)

rect(0, 31.95, W, H - 31.95, NAVY)
text(M, 31.95, CW, H - 31.95, [
    "Quellen (online abgerufen im Dezember 2026): Unfallatlas, Statistische Ämter des Bundes und der Länder; "
    "OpenStreetMap-Mitwirkende; openrouteservice; MobiData BW (Rad-Zählstellen); Destatis, GENESIS 12411-0015 und "
    "12411-0001 (Einwohner); Statistikatlas Stadt Mannheim (Stadtbezirke); ADFC Mannheim: Fahrrad-Unfallschwerpunkte "
    "in Mannheim, Runder Tisch Radverkehr, 21.11.2025",
], size=14, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)

prs.save(OUT)
print("saved", OUT)
