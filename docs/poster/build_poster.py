"""Erzeugt das A1-Poster als PPTX. Aufruf: uv run --with python-pptx python docs/poster/build_poster.py"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
IMG = HERE / "img"
OUT = HERE / "poster_fahrrad_hotspots_mannheim.pptx"

NAVY = RGBColor(0x1F, 0x38, 0x64)
RED = RGBColor(0xC0, 0x50, 0x4D)
LIGHT = RGBColor(0xEE, 0xF2, 0xF8)
GREY = RGBColor(0x59, 0x59, 0x59)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

W, H = 23.39, 33.11
MARGIN = 1.0
GAP = 0.8
COL_W = (W - 2 * MARGIN - GAP) / 2
X1 = MARGIN
X2 = MARGIN + COL_W + GAP

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
slide = prs.slides.add_slide(prs.slide_layouts[6])


def rect(x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
    s.shadow.inherit = False
    return s


def text(x, y, w, h, paras, size=22, color=GREY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP):
    """paras: Liste aus Strings; Strings mit '- ' am Anfang werden Aufzählungspunkte."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.1)
    tf.margin_top = tf.margin_bottom = Inches(0.05)
    for i, p_text in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        bullet = p_text.startswith("- ")
        r = p.add_run()
        r.text = ("\u2022  " + p_text[2:]) if bullet else p_text
        r.font.size = Pt(size)
        r.font.name = FONT
        r.font.bold = bold
        r.font.color.rgb = color
        p.alignment = align
        p.space_after = Pt(6)
    return tb


def heading(x, y, w, label):
    rect(x, y, w, 0.85, NAVY)
    text(x, y, w, 0.85, [label], size=32, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    return y + 0.95


def picture(path, x, y, w):
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    return y + pic.height / 914400 + 0.1


def table(x, y, w, rows, col_w, size=18, row_h=0.42, highlight_last_col=False):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w),
                                   Inches(row_h * len(rows)))
    tbl = shape.table
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.text = val
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if i == 0 else (LIGHT if i % 2 else WHITE)
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.font.name = FONT
                    r.font.bold = i == 0
                    r.font.color.rgb = WHITE if i == 0 else GREY
    return y + row_h * len(rows) + 0.15


# ---------- Kopfbereich ----------
rect(0, 0, W, 4.2, NAVY)
rect(MARGIN, 0.8, 2.6, 2.6, WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(MARGIN, 0.8, 2.6, 2.6, ["[Logo]", "Hochschule"], size=22, color=GREY, bold=True,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(4.0, 0.55, W - 5.0, 2.2,
     ["Wo kracht's auf dem Weg zur Hochschule?"], size=62, color=WHITE, bold=True,
     anchor=MSO_ANCHOR.MIDDLE)
text(4.0, 2.7, W - 5.0, 1.3,
     ["Fahrrad-Unfallhotspots in Mannheim: Wo liegen sie und was sind die Ursachen?",
      "[Name 1], [Name 2], [Name 3]  |  [Hochschule], [Studiengang]  |  Data Science, WiSe 2025/26"],
     size=26, color=WHITE)

# ---------- Linke Spalte ----------
y = 4.8
y = heading(X1, y, COL_W, "Einleitung")
text(X1, y, COL_W, 3.3, [
    "Wer in Mannheim studiert, fährt oft mit dem Rad vom Wohnheim zur Hochschule. "
    "Wo wird es auf diesem Weg gefährlich? Wir suchen Unfallhotspots, vergleichen sie mit der "
    "ADFC-Analyse (Nov. 2025) und fragen nach den Ursachen.",
    "- Wo liegen die Radunfall-Hotspots?",
    "- Decken sie sich mit der ADFC-Analyse?",
    "- Was unterscheidet die Stadtteile (Gleise, Radinfrastruktur, Tempo)?",
    "- Welche Hotspots liegen auf Wohnheim-Routen?  [in Arbeit]",
])
y = 9.1
y = heading(X1, y, COL_W, "Daten und Methode")
text(X1, y, COL_W, 4.3, [
    "- Unfallatlas (Statistische Ämter): Radunfälle mit Personenschaden, Mannheim 2016 bis 2025, n = 2.828",
    "- OpenStreetMap: je Unfall nächste Straße (ca. 25 m): Radinfrastruktur, Tempo, Gleis (15 m), Ampel, Kreuzung, Brücke",
    "- Hotspot = Kreuzung mit den meisten Unfällen im 30-m-Radius (mind. 3)",
    "- Bezirksvergleich: Unfälle pro km Straße; Chi\u00b2-Test und Cramér's V",
    "- Routen (geplant): OSM-Radnetz, 25-m-Puffer um die Strecke",
], size=21)

y = 13.3
y = heading(X1, y, COL_W, "Ergebnis 1: Fünf Bezirke tragen zwei Drittel")
y = picture(IMG / "nb06_cell3_2.png", X1, y, COL_W)
text(X1, y, COL_W, 2.3, [
    "- Die Top 5 vereinen 66 % aller Radunfälle.",
    "- Pro km Straße vorn: Innenstadt/Jungbusch (9,2), Schwetzingerstadt/Oststadt (7,0), Neckarstadt-Ost (5,6).",
    "- Kein klarer Trend über die Jahre.",
], size=21)

y = 21.0
y = heading(X1, y, COL_W, "Ergebnis 2: Das Umfeld unterscheidet die Bezirke")
y = picture(IMG / "nb06_cell9_0.png", X1, y, COL_W)
y = text(X1, y, COL_W, 1.7, [
    "- Gleise: 48 % der Unfälle in Schwetzingerstadt/Oststadt, 40 % in Neckarau, übrige Bezirke 17 %.",
    "- Innenstadt: mehr Radwege, Pkw-Anteil in Neckarau und Waldhof höher (75 / 73 %).",
], size=20) and y + 1.65
table(X1, y, COL_W, [
    ["Merkmal (Top-5-Bezirke)", "Chi\u00b2", "p", "V"],
    ["Radinfrastruktur", "218,2", "< 1e-12", "0,20"],
    ["Gleis (\u2264 15 m)", "48,4", "7,7e-10", "0,16"],
    ["Tempo", "107,5", "< 1e-12", "0,14"],
    ["Straßenzustand nass/glatt", "7,4", "0,12", "0,06 (n.s.)"],
    ["Schwere (schwer/getötet)", "4,5", "0,35", "0,05 (n.s.)"],
], [4.4, 1.5, 1.9, 2.49], size=17, row_h=0.4)

# ---------- Rechte Spalte ----------
y = 4.8
y = heading(X2, y, COL_W, "Ergebnis 3: Hotspots decken sich mit dem ADFC")
y = picture(IMG / "nb06_cell18_0.png", X2, y, COL_W)
y = table(X2, y, COL_W, [
    ["Unser Hotspot (30 m)", "n", "ADFC-Schwerpunkt (Raster)", "n"],
    ["Feldbergstr. (Neckarau)", "23", "#1 Steubenstr./Feldbergstr.", "27"],
    ["Hans-Sachs-Ring/Steubenstr.", "12 + 8", "#3 Steubenstr./Hans-Sachs-Ring", "19"],
    ["Friedrich-Ebert-Str.", "13", "#2 Mainstr./Karl-Mathy-Str.", "19"],
    ["Moselstr.", "8", "#5 Lange Rötterstr./Moselstr.", "16"],
    ["Eisenlohrstr.", "7", "#7 B38, Höhe Eisenlohrstr.", "14"],
    ["Brückenstr./Kurpfalzbrücke", "8", "#4 Kurpfalzbrücke Südseite", "18"],
    ["Möhlstr.", "6", "#9 Möhlstr./Augartenstr.", "13"],
], [4.0, 1.0, 4.3, 0.99], size=16, row_h=0.4)
y = text(X2, y, COL_W, 2.6, [
    "- Beide Ansätze finden dieselben drei Cluster: Steubenstraße/Neckarau, Friedrich-Ebert-Str./Neckarstadt-Ost, Innenstadt.",
    "- Zahlen unterschiedlich: ADFC zählt Rasterzellen (2016 bis 2024), wir Kreuzungen im 30-m-Radius (2016 bis 2025).",
    "- Steubenstraße-Cluster: 38 Unfälle, 37 mit Rad, häufigster Typ Einbiegen/Kreuzen (passt zur ADFC-These: Abbiegeunfälle durch Pkw).",
], size=20) and y + 2.7

# Platzhalter Routen
y = 19.3
y = heading(X2, y, COL_W, "Ergebnis 4: Hotspots auf dem Schulweg")
box = rect(X2, y, COL_W, 4.0, LIGHT, line=RED)
box.line.dash_style = 4
box.line.width = Pt(3)
text(X2, y, COL_W, 4.0, [
    "[PLATZHALTER: in Arbeit]",
    "Karte: Wohnheim-Routen (OSMnx) mit Hotspots und Unfallpunkten",
    "Tabelle: Unfälle pro km Route, Hotspots auf dem Weg, Ursachen je Hotspot",
    "Eigene Messfahrten: Konfliktprotokoll (Abbieger, Schienen, enge Stellen)",
], size=22, color=RED, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
y += 4.2

y = heading(X2, y, COL_W, "Fazit und Grenzen")
text(X2, y, COL_W, 3.6, [
    "- Unfälle konzentrieren sich auf wenige zentrale Kreuzungen. Die Hotspots stimmen mit der ADFC-Analyse überein.",
    "- Gleise, Radinfrastruktur und Tempo unterscheiden die Bezirke, die Unfallschwere nicht.",
    "- Grenzen: nur Hellfeld (Polizeimeldungen), keine Fahrtenzahlen, kein Tagesdatum (Wetter nur über Straßenzustand), Zuordnung auf ca. 25 m genau.",
], size=20)

y = heading(X2, y + 3.3, COL_W, "Ausblick")
text(X2, y, COL_W, 1.6, [
    "- Routen Wohnheim \u2192 Hochschule, Hotspots und Ursachen auf dem Weg, eigene Messfahrten",
    "- Gemeinsames Modell (logistische Regression), Einwohner- und Radverkehrszahlen",
], size=19)

# ---------- Fußzeile ----------
rect(0, 31.9, W, 1.21, NAVY)
text(MARGIN, 31.95, W - 2 * MARGIN, 1.1, [
    "Quellen: Unfallatlas, Statistische Ämter des Bundes und der Länder (unfallatlas.statistikportal.de); "
    "OpenStreetMap-Mitwirkende; ADFC Mannheim (A. Warnke, R. Hofmann): Fahrrad-Unfallschwerpunkte in Mannheim, "
    "Runder Tisch Radverkehr, 21.11.2025.",
], size=15, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)

prs.save(OUT)
print("saved", OUT)

