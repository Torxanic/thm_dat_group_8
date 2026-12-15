"""Poster-Template (A1 hoch). Aufruf: uv run --with python-pptx python docs/poster/build_poster.py"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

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


def heatmap_wochentag_stunde():
    """Heatmap über alle Jahre 2016–2025 (stabiler als nur 2025). UWOCHENTAG: 1 = Sonntag."""
    import matplotlib.pyplot as plt
    import pandas as pd

    d = pd.read_csv(HERE.parents[1] / "data/processed/fahrradunfaelle_mannheim_2016_2025.csv", sep=";")
    tage = {2: "Mo", 3: "Di", 4: "Mi", 5: "Do", 6: "Fr", 7: "Sa", 1: "So"}
    m = pd.crosstab(d["UWOCHENTAG"], d["USTUNDE"]).reindex(index=list(tage), columns=range(24), fill_value=0)
    fig, ax = plt.subplots(figsize=(12, 4.2))
    im = ax.imshow(m.values, cmap="YlOrRd", aspect="auto")
    ax.set_yticks(range(7), tage.values(), fontsize=13)
    ax.set_xticks(range(0, 24, 2), [f"{h} Uhr" for h in range(0, 24, 2)], fontsize=11)
    n = f"{len(d):,}".replace(",", ".")
    ax.set_title(f"Radunfälle nach Wochentag und Uhrzeit, Mannheim 2016–2025 (n = {n})", fontsize=14)
    fig.colorbar(im, ax=ax, pad=0.01).set_label("Anzahl Unfälle", fontsize=12)
    fig.tight_layout()
    fig.savefig(IMG / "heatmap_wochentag_stunde.png", dpi=200)
    plt.close(fig)


heatmap_wochentag_stunde()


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


def placeholder(x, y, w, h, title, desc):
    rect(x, y, w, h, LIGHT, PH, dash=True)
    text(x + 0.2, y, w - 0.4, h, [f"[{title}]", desc], size=16, color=PH, bold=False,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def section(y, nr, title, message):
    """Abschnittsband: Nummer, Titel, Kernaussage in einem Satz."""
    rect(M, y, CW, 0.8, NAVY)
    rect(M, y, 0.8, 0.8, RED)
    text(M, y, 0.8, 0.8, [str(nr)], size=32, color=WHITE, bold=True, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    text(M + 1.0, y, CW - 1.0, 0.8, [title], size=30, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(M, y + 0.85, CW, 0.55, [message], size=21, color=RED, bold=True, italic=True)
    return y + 1.45


def tile(x, y, w, title):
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
    text(x + 0.25, y + h * 0.58, w - 0.35, h * 0.4, [label], size=15, color=GREY)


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

# ================= 1 Deutschland =================
y = section(3.6, 1, "Mannheim im Deutschland-Vergleich",
            "Mannheim liegt unter dem Bundesschnitt, aber die Unfallrate steigt.")
picture("nb05_staedte.png", M, y, 9.0, 3.8)
caption(M, y + 3.8, 9.0, 0.5, "Radunfälle pro 100.000 Einwohner und Jahr, 16 Städte, 2020 bis 2025")
cx = M + 9.5
cw = (CW - 9.5 - 0.4) / 2
number_card(cx, y + 0.1, cw, 2.2, "92 vs. 99", "Radunfälle pro 100.000 EW und Jahr: Mannheim vs. Deutschland (Rang 13 von 16)")
number_card(cx + cw + 0.4, y + 0.1, cw, 2.2, "+34 %", "Mannheim 2020 \u2192 2025 (80 \u2192 107), Bund +14 %. 2025 erstmals über dem Bundeswert")
text(cx, y + 2.6, CW - 9.5, 2.4, [
    "- Spitzenreiter sind Fahrradstädte: Freiburg (251), Münster (227).",
    "- Viele Unfälle \u2260 gefährlich: Der Radverkehrsanteil fehlt, die Rate ist kein Risiko.",
    "- Datenbasis: Unfallatlas, Radunfälle mit Personenschaden.",
], size=17)

# ================= 2 Mannheim allgemein =================
y = section(9.45, 2, "Mannheim: Wann, wo und warum?",
            "Unfälle ballen sich an wenigen Kreuzungen in fünf Bezirken.  [Kernaussage anpassen]")
tw = (CW - 0.5) / 2
th = 3.0
x1, x2 = M, M + tw + 0.5

yy = tile(x1, y, tw, "Wann? Wochentag und Uhrzeit")
picture("heatmap_wochentag_stunde.png", x1, yy, tw, th)
caption(x1, yy + th + 0.05, tw, 0.5, "84 % der Unfälle an Werktagen, Spitze im Feierabendverkehr: 25 % zwischen 16 und 19 Uhr")

yy = tile(x2, y, tw, "Wo? Die gefährlichsten Stadtbezirke")
picture("nb06_cell3_2.png", x2, yy, tw, th)
caption(x2, yy + th + 0.05, tw, 0.5, "Top 5 Bezirke = 66 % aller Radunfälle. Pro km Straße vorn: Innenstadt/Jungbusch (9,2)")

y2 = yy + th + 0.7
yy = tile(x1, y2, tw, "Wo genau? Top-10-Hotspots")
placeholder(x1, yy, tw * 0.58, th, "Karte: Stadtkarte Top-10-Kreuzungen (neu)",
            "nummerierte Kreise, Größe = Anzahl Unfälle")
table(x1 + tw * 0.6, yy, tw * 0.4, [
    ["Hotspot", "n", "ADFC"],
    ["Feldbergstr.", "23", "#1"],
    ["Friedrich-Ebert-Str.", "13", "#2"],
    ["Hans-Sachs-Ring", "12", "#3"],
    ["Kurpfalzbrücke", "8", "#4"],
    ["Moselstr.", "8", "#5"],
    ["[\u2026]", "", ""],
], [tw * 0.4 - 1.5, 0.7, 0.8], size=13, row_h=0.4)
caption(x1, yy + th + 0.05, tw, 0.5, "Unsere Hotspots decken sich mit der ADFC-Analyse (Nov. 2025): 3 Cluster")

yy = tile(x2, y2, tw, "Warum? Umfeld der Unfälle")
picture("nb06_cell9_0.png", x2, yy, tw * 0.68, th)
rect(x2 + tw * 0.7, yy, tw * 0.3, th, CREAM)
text(x2 + tw * 0.7 + 0.1, yy + 0.05, tw * 0.3 - 0.2, th, [
    "Zufall?", "Chi\u00b2 über Top 5 Bezirke:",
    "- Radinfra V = 0,20 ***", "- Gleis V = 0,16 ***", "- Tempo V = 0,14 ***", "- Schwere n.s.",
    "[+ Unfalltyp UTYP1]",
], size=14)
caption(x2, yy + th + 0.05, tw, 0.5, "Gleise, Radinfrastruktur und Tempo unterscheiden die Bezirke, die Schwere nicht")

# ================= 3 Weg zur Hochschule =================
y = section(19.25, 3, "Der Weg vom Wohnheim zur Hochschule",
            "13 % aller Radunfälle liegen auf den Wegen von 11 Wohnheimen zur Hochschule.  [anpassen]")
mh = 8.1
picture("nb07_karte.png", M, y, 6.0, mh)
caption(M, y + mh + 0.05, 6.0, 0.6, "11 Fahrradrouten (openrouteservice), Unfälle im 15-m-Korridor. [Karte: Routen nach Unfällen/km färben]")

rx = M + 6.4
rw = CW - 6.4
cw2 = (rw - 0.4) / 2
rh = 3.4
yy = tile(rx, y, cw2, "Gefährlichste Route: Unfälle pro km")
placeholder(rx, yy, cw2, rh, "Grafik: Balken Unfälle pro km je Route (neu)",
            "Neckarauer 36,1 (nur 0,8 km) \u00b7 Carl-Zuckmayer 23,7 \u00b7 Hans-Sachs 21,5 \u00b7 Ludwig-Frank 19,0 \u2026 Parkring 5,0")

yy = tile(rx + cw2 + 0.4, y, cw2, "Hotspots auf dem Weg")
table(rx + cw2 + 0.4, yy, cw2, [
    ["Ort", "n", "Wohnheime", "Typ", "Umfeld"],
    ["[Steubenstr./Hans-Sachs-Ring]", "[ ]", "[Hans-Sachs]", "[Einbiegen]", "[ ]"],
    ["[Kurpfalzbrücke]", "[ ]", "[ ]", "[ ]", "[ ]"],
    ["[Friedrich-Ebert-Str.]", "[ ]", "[ ]", "[ ]", "[ ]"],
    ["[Neckarauer Str.]", "[ ]", "[ ]", "[ ]", "[ ]"],
    ["[\u2026]", "", "", "", ""],
], [cw2 - 5.3, 0.6, 1.6, 1.5, 1.6], size=12, row_h=0.5)
text(rx + cw2 + 0.4, yy + 3.1, cw2, 0.5, ["[+ Fotos der Ortsbegehung]"], size=14, color=PH, italic=True)

yy2 = yy + rh + 0.3
yy = tile(rx, yy2, cw2, "Ursachen: Korridor vs. Rest der Stadt")
placeholder(rx, yy, cw2, rh, "Grafik: Anteile Korridor (n = 369) vs. Rest (n = 2.462)",
            "Unfalltyp, Gleis, Radinfra, Tempo, Licht, Schwere + Chi\u00b2")

yy = tile(rx + cw2 + 0.4, yy2, cw2, "Methode und eigene Erhebung")
text(rx + cw2 + 0.4, yy, cw2, rh, [
    "- 11 Wohnheime, Fahrradroute zur Hochschule (openrouteservice)",
    "- Unfall zählt zur Route, wenn \u2264 15 m entfernt (10 und 25 m: gleiche Spitzenreiter)",
    "- Hotspot = Kreuzung mit den meisten Unfällen im 30-m-Radius",
    "- Ortsbegehung der Top-3-Hotspots: Fotos, 30 min Konflikte zählen  [geplant]",
], size=16)

# ================= Tipps & Tricks + Grenzen =================
y = 29.5
rect(M, y, CW * 0.62, 2.3, CREAM)
rect(M, y, CW * 0.62, 0.6, RED)
text(M + 0.2, y, CW * 0.62, 0.6, ["Tipps & Tricks für den Weg zur Hochschule"], size=24, color=WHITE,
     bold=True, anchor=MSO_ANCHOR.MIDDLE)
text(M + 0.2, y + 0.65, CW * 0.62 - 0.4, 1.8, [
    "- [Einmündungen: An Stelle X nicht auf die Vorfahrt verlassen, Abbieger sehen Radfahrende oft nicht]",
    "- [Gleise im steilen Winkel queren, z. B. auf Route Y]",
    "- [Uhrzeit/Licht: Wann besonders aufpassen?]",
    "- [Route: Alternative zu Abschnitt Z]   \u2192 jeder Tipp braucht einen Befund aus dem Poster",
], size=16)

gx = M + CW * 0.62 + 0.4
gw = CW - CW * 0.62 - 0.4
rect(gx, y, gw, 2.3, LIGHT)
text(gx + 0.15, y + 0.05, gw - 0.3, 0.5, ["Grenzen"], size=20, color=NAVY, bold=True)
text(gx + 0.15, y + 0.6, gw - 0.3, 1.8, [
    "- Nur Hellfeld: polizeilich erfasste Unfälle mit Personenschaden",
    "- Keine Fahrtenzahlen: Anzahl \u2260 Risiko",
    "- Kein Tagesdatum, je Wohnheim nur eine Route",
], size=15)

rect(0, 31.95, W, H - 31.95, NAVY)
text(M, 31.95, CW, H - 31.95, [
    "Quellen: Unfallatlas, Statistische Ämter des Bundes und der Länder; OpenStreetMap-Mitwirkende; openrouteservice; "
    "ADFC Mannheim: Fahrrad-Unfallschwerpunkte in Mannheim, Runder Tisch Radverkehr, 21.11.2025; Einwohner: [Destatis]",
], size=14, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)

prs.save(OUT)
print("saved", OUT)
