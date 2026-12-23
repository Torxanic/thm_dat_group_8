"""Radunfälle vor/während/nach dem Verkehrsversuch Innenstadt (März 2022 - Februar 2023)."""
import geopandas as gpd
import numpy as np
import pandas as pd

d = pd.read_csv("data/processed/fahrradunfaelle_mannheim_2016_2025.csv", sep=";", decimal=",")
pts = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.LINREFX, d.LINREFY), crs=25832)

teile = gpd.read_file("cache/mannheim_osm_cache.gpkg", layer="stadtteile").to_crs(25832)
innen = teile[teile.name == "Innenstadt"].geometry.union_all()
ring = innen.buffer(500).difference(innen)  # "umliegende Straßen"
pts["zone"] = "Rest Mannheim"
pts.loc[pts.within(ring), "zone"] = "Umfeld (500 m)"
pts.loc[pts.within(innen), "zone"] = "Innenstadt"

# Versuchsjahr: März-Februar; 2022 = Versuchsjahr 1.3.2022-28.2.2023
pts["vj"] = pts.UJAHR - (pts.UMONAT < 3)
pts = pts[pts.vj.between(2016, 2024)]  # 2015/16 und 2025/26 unvollständig
pts["phase"] = pd.cut(pts.vj, [2015, 2021, 2022, 2024], labels=["vorher", "Versuch", "nachher"])

t = pts.pivot_table(index="vj", columns="zone", values="UNFALL_ID", aggfunc="count", fill_value=0)
t["Gesamt"] = t.sum(axis=1)
print(t, "\n")
print(pts.pivot_table(index="phase", columns="zone", values="UNFALL_ID", aggfunc="count", observed=True), "\n")

# Differenz-der-Differenzen: Rate-Ratio (Phase vs. vorher, pro Jahr) der Zone relativ zu Rest Mannheim,
# Log-RR mit Poisson-Standardfehler sqrt(sum 1/n)
jahre = {"vorher": 6, "Versuch": 1, "nachher": 2}
p = pts.pivot_table(index="phase", columns="zone", values="UNFALL_ID", aggfunc="count", observed=True)
for z in ["Innenstadt", "Umfeld (500 m)"]:
    for ph in ["Versuch", "nachher"]:
        a1, a2, c1, c2 = p.loc["vorher", z], p.loc[ph, z], p.loc["vorher", "Rest Mannheim"], p.loc[ph, "Rest Mannheim"]
        rr = (a2 / jahre[ph]) / (a1 / 6) / ((c2 / jahre[ph]) / (c1 / 6))
        se = (1 / a1 + 1 / a2 + 1 / c1 + 1 / c2) ** 0.5
        print(f"{z:15} {ph:8} {a1/6:5.1f} -> {a2/jahre[ph]:5.1f}/Jahr  RR vs. Kontrolle {rr:.2f} "
              f"[95%-KI {rr*np.exp(-1.96*se):.2f}; {rr*np.exp(1.96*se):.2f}]")


# Monatsansicht: Einzelmonate haben nur 1-5 Unfälle -> Ist minus Ø desselben Kalendermonats (2016-2021), geglättet über 3 Monate
import matplotlib.pyplot as plt

pts["monat"] = pd.to_datetime(dict(year=pts.UJAHR, month=pts.UMONAT, day=1)).dt.to_period("M")
m = pts.pivot_table(index="monat", columns="zone", values="UNFALL_ID", aggfunc="count", fill_value=0)
vor = m[m.index.year <= 2021]
abw = m - vor.groupby(vor.index.month).mean().reindex(m.index.month).set_axis(m.index)
print(abw.loc["2022-03":"2023-02", ["Innenstadt", "Umfeld (500 m)"]].round(1).T.to_string())
print("Monate über Soll im Versuch:", (abw.loc["2022-03":"2023-02", ["Innenstadt", "Umfeld (500 m)"]] > 0).sum().to_dict(), "von 12")

fig, ax = plt.subplots(2, 1, sharex=True, figsize=(10, 5))
for a, z in zip(ax, ["Innenstadt", "Umfeld (500 m)"]):
    s = abw.loc["2017":, z].rolling(3, center=True).mean()
    s.index = s.index.to_timestamp()
    a.plot(s, label=z)
    a.axhline(0, c="k", lw=.5)
    a.axvspan("2022-03", "2023-02", color="orange", alpha=.3, label="Verkehrsversuch")
    a.set_ylabel("Ist - Soll / Monat")
    a.legend(loc="upper left")
fig.savefig("docs/verkehrsversuch_monatlich.png", dpi=120, bbox_inches="tight")
