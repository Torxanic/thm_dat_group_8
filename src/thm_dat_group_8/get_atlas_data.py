import pandas as pd
from zipfile import ZipFile
import os
import geopandas as gpd
import osmnx as ox
from shapely.geometry import Point

DATA_DIR = "data"
CACHE_DIR = "cache"

ZIP_DIR = os.path.join(DATA_DIR, "zip-files")
CSV_DIR = os.path.join(DATA_DIR, "csv-files")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")

OSM_CACHE_GPKG = os.path.join(CACHE_DIR, "mannheim_osm_cache.gpkg")

def load_or_build_osm_cache() -> tuple[
    gpd.GeoDataFrame,
    gpd.GeoDataFrame,
    gpd.GeoDataFrame,
    gpd.GeoDataFrame,
]:
    os.makedirs(CACHE_DIR, exist_ok=True)

    if os.path.exists(OSM_CACHE_GPKG):
        layer_names = set(gpd.list_layers(OSM_CACHE_GPKG)["name"])
        required_layers = {"tram", "streets", "stadtbezirke", "stadtteile"}
        if required_layers.issubset(layer_names):
            print("Lade OSM-Layer aus zentralem GeoPackage-Cache...")
            tram_lines = gpd.read_file(OSM_CACHE_GPKG, layer="tram")
            edges_clean = gpd.read_file(OSM_CACHE_GPKG, layer="streets")
            stadtbezirke = gpd.read_file(OSM_CACHE_GPKG, layer="stadtbezirke")
            stadtteile = gpd.read_file(OSM_CACHE_GPKG, layer="stadtteile")
            if len(stadtbezirke) == 17 and len(stadtteile) == 38:
                return tram_lines, edges_clean, stadtbezirke, stadtteile
            print("Veraltete Verwaltungsgrenzen im Cache; aktualisiere...")
        else:
            print("Ergänze den bestehenden OSM-Cache um Stadtteilgrenzen...")
            tram_lines = gpd.read_file(OSM_CACHE_GPKG, layer="tram")
            edges_clean = gpd.read_file(OSM_CACHE_GPKG, layer="streets")
    else:
        print("Erstelle zentralen OSM-Cache (einmaliger Download)...")

        # --- Layer 1: Straßenbahngleise ---
        tram_raw = ox.features_from_place("Mannheim, Germany", tags={"railway": "tram"})
        tram_lines = tram_raw[
            tram_raw.geometry.type.isin(["LineString", "MultiLineString"])
        ][["geometry"]].to_crs("EPSG:25832")
        tram_lines.to_file(OSM_CACHE_GPKG, layer="tram", driver="GPKG")

        # --- Layer 2: Straßennetz & Radinfrastruktur ---
        zusatz_tags = [
            "bicycle_road",
            "cycleway",
            "cycleway:left",
            "cycleway:right",
            "cycleway:both",
            "bicycle",
        ]
        for tag in zusatz_tags:
            if tag not in ox.settings.useful_tags_way:
                ox.settings.useful_tags_way.append(tag)

        G = ox.graph_from_place("Mannheim, Germany", network_type="all")
        edges = ox.graph_to_gdfs(G, nodes=False).to_crs("EPSG:25832")

        relevante_spalten = [
            "highway",
            "maxspeed",
            "bicycle_road",
            "cycleway",
            "cycleway:left",
            "cycleway:right",
            "cycleway:both",
            "bicycle",
            "geometry",
        ]
        vorhandene = [c for c in relevante_spalten if c in edges.columns]
        edges_clean = edges[vorhandene].copy()

        for col in edges_clean.columns:
            if col != "geometry":
                edges_clean[col] = edges_clean[col].astype(str)

        edges_clean.to_file(OSM_CACHE_GPKG, layer="streets", driver="GPKG")

    # --- Layer 3: Stadtbezirke und Stadtteile ---
    boundaries = ox.features_from_place(
        "Mannheim, Germany",
        tags={"boundary": "administrative", "admin_level": ["9", "10"]},
    )
    boundary_polygons = boundaries[
        boundaries.geometry.type.isin(["Polygon", "MultiPolygon"])
        & boundaries["admin_level"].astype("string").isin(["9", "10"])
    ][["name", "admin_level", "geometry"]].to_crs("EPSG:25832")

    city_boundary = ox.geocode_to_gdf("Mannheim, Germany").to_crs("EPSG:25832")
    city_geometry = city_boundary.geometry.union_all()
    within_mannheim = boundary_polygons.geometry.representative_point().within(
        city_geometry
    )
    boundary_polygons = boundary_polygons[within_mannheim].dropna(subset=["name"])

    stadtbezirke = (
        boundary_polygons[boundary_polygons["admin_level"].astype("string") == "9"]
        .drop_duplicates(subset=["name"])[["name", "geometry"]]
    )
    stadtteile = (
        boundary_polygons[boundary_polygons["admin_level"].astype("string") == "10"]
        .drop_duplicates(subset=["name"])[["name", "geometry"]]
    )
    if len(stadtbezirke) != 17 or len(stadtteile) != 38:
        raise ValueError(
            "Unerwartete Anzahl Mannheimer Grenzpolygone: "
            f"{len(stadtbezirke)} Stadtbezirke und {len(stadtteile)} Stadtteile "
            "(erwartet: 17 und 38)."
        )

    stadtbezirke.to_file(
        OSM_CACHE_GPKG, layer="stadtbezirke", driver="GPKG"
    )
    stadtteile.to_file(OSM_CACHE_GPKG, layer="stadtteile", driver="GPKG")

    return tram_lines, edges_clean, stadtbezirke, stadtteile

def ExtractZipFiles():
    dir_list = os.listdir(ZIP_DIR)
    for filename in dir_list:
        if filename.lower().endswith(".zip"):
            with ZipFile(os.path.join(ZIP_DIR, filename)) as zip_file:
                zip_file.extractall(CSV_DIR)


def GetData() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(CSV_DIR, "csv\\Unfallorte_2025_LR_BasisDLM.csv"), delimiter=";", decimal=",")
    filtered_df = df[
        (df["IstRad"] == 1)
        & (df["ULAND"] == 8)
        & (df["UREGBEZ"] == 2)
        & (df["UKREIS"] == 22)
    ].copy()
    return filtered_df

def GetProcessedData() -> pd.DataFrame:
    return pd.read_csv(os.path.join(PROCESSED_DIR, "fahrradunfaelle_mannheim_2016_2025.csv"), delimiter=";", decimal=",")

def enrich_distance_data(data: pd.DataFrame) -> pd.DataFrame:
    gdf = gpd.GeoDataFrame(data, geometry="geometry", crs="EPSG:25832")
    wasserturm = (
        gpd.GeoSeries([Point(8.4756, 49.4841)], crs="EPSG:4326")
        .to_crs("EPSG:25832")
        .iloc[0]
    )

    th_mannheim = (
        gpd.GeoSeries([Point(8.4824, 49.4694)], crs="EPSG:4326")
        .to_crs("EPSG:25832")
        .iloc[0]
    )

    gdf["distanz_zentrum_km"] = (
        gdf.geometry.distance(wasserturm) / 1000.0
    ).round(2)

    gdf["distanz_zur_hochschule_km"] = (
        gdf.geometry.distance(th_mannheim) / 1000.0
    ).round(2)

    return pd.DataFrame(gdf)


def Enrich_Gleis_Data(data:pd.DataFrame, tram_lines) -> pd.DataFrame:
    gdf_unfaelle = gpd.GeoDataFrame(
        data,
        geometry=gpd.points_from_xy(data["XGCSWGS84"], data["YGCSWGS84"]),
        crs="EPSG:4326",
        ).to_crs(
        "EPSG:25832"
    )

    alle_gleise = tram_lines.geometry.union_all()

    gdf_unfaelle["distanz_gleis_m"] = gdf_unfaelle.geometry.distance(alle_gleise).round(1)
    gdf_unfaelle["gleis_in_15m"] = gdf_unfaelle["distanz_gleis_m"] <= 15.0

    # Optionale feinere Abstufung (super für Boxplots / Kreuztabellen)
    gdf_unfaelle["gleis_kategorie"] = pd.cut(
        gdf_unfaelle["distanz_gleis_m"],
        bins=[-1, 5, 15, float("inf")],
        labels=[
            "Direkt am Gleis (<=5m)",
            "Gleis-Umfeld (5-15m)",
            "Kein Gleis (>15m)",
        ],
    )

    return pd.DataFrame(gdf_unfaelle)



def Enrich_Street_Data(data: pd.DataFrame, edges_clean) -> pd.DataFrame:
    data = gpd.GeoDataFrame(data, geometry="geometry", crs="EPSG:25832")

    # Spatial Join
    gdf_unfaelle = gpd.sjoin_nearest(
        data,
        edges_clean,
        how="left",
        max_distance=25,
        distance_col="distanz_strasse_m",
    )
    gdf_unfaelle = gdf_unfaelle[~gdf_unfaelle.index.duplicated(keep="first")].copy()

    def klassifiziere_radweg(row):
        cw_str = " ".join(
            str(row.get(c, "")).lower()
            for c in ["cycleway", "cycleway:left", "cycleway:right", "cycleway:both"]
        )
        hw = str(row.get("highway", "")).lower()
        b_road = str(row.get("bicycle_road", "")).lower()

        if "yes" in b_road:
            return "Fahrradstraße"
        elif hw == "cycleway" or "track" in cw_str or "separate" in cw_str:
            return "Baulicher Radweg"
        elif "lane" in cw_str:
            return "Radfahr-/Schutzstreifen"
        else:
            return "Mischverkehr (kein Radweg)"

    def klassifiziere_strasse(row):
        hw = str(row.get("highway", "")).lower()
        speed = str(row.get("maxspeed", "")).lower()

        if "30" in speed or "20" in speed or hw in ["living_street", "residential"]:
            return "Tempo-30 / Wohnstraße"
        elif hw in ["primary", "secondary", "tertiary", "trunk"] or "50" in speed:
            return "Hauptstraße (50 km/h)"
        else:
            return "Sonstige Straße"

    gdf_unfaelle["rad_infrastruktur"] = gdf_unfaelle.apply(klassifiziere_radweg, axis=1)
    gdf_unfaelle["strassentyp_tempo"] = gdf_unfaelle.apply(klassifiziere_strasse, axis=1)
    gdf_unfaelle = gdf_unfaelle.drop(columns=["index_right"], errors="ignore")
    return pd.DataFrame(gdf_unfaelle)

def Enrich_Stadtteil_Data(
    data: pd.DataFrame,
    stadtbezirke: gpd.GeoDataFrame,
    stadtteile: gpd.GeoDataFrame,
) -> pd.DataFrame:
    data = data.drop(columns=["index_right"], errors="ignore")
    gdf_unfaelle = gpd.GeoDataFrame(data, geometry="geometry", crs="EPSG:25832")

    gdf_joined = gdf_unfaelle.copy()
    for column, boundaries in (
        ("stadtbezirk", stadtbezirke),
        ("stadtteil", stadtteile),
    ):
        joined = gpd.sjoin(
            gdf_unfaelle[["geometry"]],
            boundaries[["name", "geometry"]],
            how="left",
            predicate="within",
        )
        joined = joined[~joined.index.duplicated(keep="first")]
        gdf_joined[column] = joined["name"].reindex(gdf_unfaelle.index).fillna(
            "Unbekannt / Randbereich"
        )

    # 3. Kompakte Sektoren für saubere Charts & Chi-Quadrat-Tests bilden
    def map_sektor(st: str) -> str:
        st_low = st.lower()
        if any(k in st_low for k in ["innenstadt", "jungbusch", "quadrate"]):
            return "Innenstadt / Jungbusch"
        elif any(k in st_low for k in ["oststadt", "schwetzinger", "neuostheim", "neuhermsheim"]):
            return "Oststadt / Schwetzingerstadt"
        elif any(k in st_low for k in ["lindenhof", "neckarau", "rheinau", "almenhof", "niederfeld"]):
            return "Süd (Lindenhof / Neckarau / Rheinau)"
        elif any(k in st_low for k in ["neckarstadt", "käfertal", "vogelstang", "waldhof", "sandhofen", "schönau", "gartenstadt"]):
            return "Nord (Neckarstadt / Käfertal / Waldhof)"
        elif any(k in st_low for k in ["feudenheim", "wallstadt", "seckenheim", "friedrichsfeld"]):
            return "Ost (Feudenheim / Seckenheim)"
        else:
            return "Sonstige / Randbereich"

    gdf_joined["stadtteil_sektor"] = gdf_joined["stadtbezirk"].apply(map_sektor)

    # Index-Spalte aus sjoin entfernen, falls vorhanden
    if "index_right" in gdf_joined.columns:
        gdf_joined = gdf_joined.drop(columns=["index_right"])

    return pd.DataFrame(gdf_joined)

def Enrich_Bruecken_Data(data: pd.DataFrame) -> pd.DataFrame:
    gdf_unfaelle = gpd.GeoDataFrame(data, geometry="geometry", crs="EPSG:25832")

    # Zentrale Koordinaten (Brückenmitte / Hauptzufahrten) der großen Rhein- & Neckarbrücken in Mannheim
    bruecken_punkte = [
        Point(8.4682, 49.4932),  # Kurpfalzbrücke (Neckar)
        Point(8.4586, 49.4925),  # Jungbuschbrücke (Neckar)
        Point(8.4842, 49.4947),  # Friedrich-Ebert-Brücke (Neckar)
        Point(8.4975, 49.4852),  # Riedbahnbrücke / Collini-Steg Umfeld (Neckar)
        Point(8.4573, 49.4842),  # Konrad-Adenauer-Brücke (Rhein -> LU)
        Point(8.4452, 49.4912),  # Kurt-Schumacher-Brücke (Rhein -> LU)
    ]

    bruecken_geoseries = gpd.GeoSeries(bruecken_punkte, crs="EPSG:4326").to_crs("EPSG:25832")
    alle_bruecken = bruecken_geoseries.union_all()

    # 1. Numerische Distanz zur nächsten großen Brücke in Metern
    gdf_unfaelle["distanz_bruecke_m"] = gdf_unfaelle.geometry.distance(alle_bruecken).round(1)

    # 2. Kategoriale Variable: Unmittelbarer Brücken- & Rampenbereich (<= 200m vom Brückenmittelpunkt)
    # (200m deckt sowohl die Brücke selbst als auch die kritischen Auf-/Abfahrtsrampen ab)
    gdf_unfaelle["bruecken_naehe"] = gdf_unfaelle["distanz_bruecke_m"] <= 300.0

    return pd.DataFrame(gdf_unfaelle)


def get_atalas_data(is_processed: bool = False) -> pd.DataFrame:
    if is_processed:
        filtered_df = GetProcessedData()
    else:    
        ExtractZipFiles()
        filtered_df = GetData()

    tram_lines, edges_clean, stadtbezirke, stadtteile = load_or_build_osm_cache()

    enriched_df = Enrich_Gleis_Data(filtered_df, tram_lines)
    enriched_df = Enrich_Street_Data(enriched_df, edges_clean)
    enriched_df = enrich_distance_data(enriched_df)
    enriched_df = Enrich_Stadtteil_Data(enriched_df, stadtbezirke, stadtteile)
    enriched_df = Enrich_Bruecken_Data(enriched_df)

    return enriched_df

ExtractZipFiles()
filtered_df = GetData()

tram_lines, edges_clean, stadtbezirke, stadtteile = load_or_build_osm_cache()

enriched_df = Enrich_Gleis_Data(filtered_df, tram_lines)
enriched_df = Enrich_Street_Data(enriched_df, edges_clean)
enriched_df = enrich_distance_data(enriched_df)
enriched_df = Enrich_Stadtteil_Data(enriched_df, stadtbezirke, stadtteile)
enriched_df = Enrich_Bruecken_Data(enriched_df)


print("\n--- Verteilung Gleisnähe ---")
print(enriched_df["gleis_kategorie"].value_counts())

# Kreuztabelle: Gleisnähe vs. Unfallart (UART: 0 = Alleinunfall / Sonstiges ohne Gegner!)
print("\n--- Kreuztabelle: Gleis in 15m vs. Unfallart (UART) ---")
print(
    pd.crosstab(
        enriched_df["gleis_in_15m"], enriched_df["UART"], normalize="index"
    ).round(3)
    * 100
)


print("\n--- Verteilung Radinfrastruktur ---")
print(enriched_df["rad_infrastruktur"].value_counts())

print("\n--- Verteilung Straßentyp / Tempo ---")
print(enriched_df["strassentyp_tempo"].value_counts())

print("\n--- Zusammenfassung der Distanzen (in km) ---")
print(enriched_df[["distanz_zentrum_km", "distanz_zur_hochschule_km"]].describe().round(2))




print("\n--- Verteilung Stadtbezirke (Top 10) ---")
print(enriched_df["stadtbezirk"].value_counts().head(10))

print("\n--- Verteilung Stadtteile (Top 10) ---")
print(enriched_df["stadtteil"].value_counts().head(10))

print("\n--- Verteilung Stadtteil-Sektoren ---")
print(enriched_df["stadtteil_sektor"].value_counts())

print("\n--- Verteilung Brückennähe (<= 200m) ---")
print(enriched_df["bruecken_naehe"].value_counts())

print("\n--- Unfallschwere (UKATEGORIE) im Brückenbereich vs. Rest ---")
print(
    pd.crosstab(
        enriched_df["bruecken_naehe"], enriched_df["UKATEGORIE"], normalize="index"
    ).round(3) * 100
)

print([data for data in enriched_df.columns])
#Straßenzustand, Unfallkombinationenen, Besonderheiten bei der Straße (Gleiß in der Nähe, Kreuzung, Ampel, Fahrradweg, etc.)