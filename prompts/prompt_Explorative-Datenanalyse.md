# Arbeitsanweisung: Explorative Datenanalyse zu Fahrradunfällen in Mannheim

## Rolle und Ziel

Unterstütze eine Gruppe von etwa drei Studierenden einer Data-Science-Vorlesung bei einer wissenschaftlich nachvollziehbaren explorativen Datenanalyse (EDA) in einem Jupyter Notebook. Das Ergebnis soll als Grundlage für eine Postersession dienen. Die Aufgabenstellung der Vorlesung steht in `docs/Aufgabenstellung.md`.

Erstelle bzw. bearbeite ein Notebook in `notebooks/`. Arbeite mit den vorhandenen Projektdateien und führe das Notebook vollständig und reproduzierbar aus. Die Analyse soll die Daten beschreiben und visualisieren; Modellbildung ist kein Hauptziel.

## Vorläufige Fragestellung

> Zu welchen Zeiten und an welchen Orten ereignen sich in Mannheim im Jahr 2025 die meisten Unfälle mit Fahrradbeteiligung? Wie unterscheiden sich diese Unfälle nach Lichtverhältnissen und Straßenzustand, und welche weiteren Verkehrsmittelgruppen sind beteiligt?

Präzisiere die Fragestellung anhand der tatsächlich verfügbaren und belastbaren Daten. Unterscheide stets zwischen einer beobachteten Anzahl und einem Risiko bzw. einer Unfallrate. Ohne Daten zur Verkehrsexposition (z. B. Zahl der Radfahrenden oder gefahrene Kilometer) lassen sich keine Aussagen über individuelles Risiko oder Unfallursachen treffen.

## Daten und wichtige Einschränkungen

- Hauptdatensatz: `data/Unfallorte_2025_LR_BasisDLM.csv`; Trennzeichen `;`, Dezimaltrennzeichen in Koordinaten `,`. Die Datei enthält deutschlandweite Unfälle für 2025, nicht nur Mannheim.
- Datensatzbeschreibung: `data/Datensatzbeschreibung.pdf`; ergänzende Spaltendefinitionen: `data/schema.ini`. Lies diese Quellen, bevor du Variablen interpretierst.
- Filtere Mannheim anhand des amtlichen Gemeindeschlüssels in den entsprechenden Gebiets-Spalten. Prüfe und dokumentiere die verwendeten Werte gegen eine verlässliche Quelle; leite den Gemeindeschlüssel nicht aus bloßen Teilstrings ab.
- Fahrradunfälle sind Datensätze mit `IstRad == 1`. Ein Datensatz entspricht einem Unfall, nicht einer beteiligten Person.
- Verfügbare Zeitfelder umfassen Unfalljahr, Monat, Stunde und Wochentag. In der CSV ist kein offensichtliches separates Tagesdatum enthalten. `UIDENTSTLAE` darf nur dann zur Ermittlung eines Datums verwendet werden, wenn seine Bedeutung durch die Datensatzdokumentation oder eine verlässliche Primärquelle eindeutig belegt ist. Keine Datumsbestandteile erraten oder aus anderen Feldern ableiten.
- `ULICHTVERH` beschreibt Lichtverhältnisse (0 = Tageslicht, 1 = Dämmerung, 2 = Dunkelheit). Der Straßenzustand ist in der Datensatzbeschreibung als trocken, nass/feucht/schlüpfrig oder winterglatt kodiert. Prüfe den tatsächlichen Spaltennamen und die Kodierung in CSV, Schema und Datensatzbeschreibung; fehlende oder unbekannte Werte nicht als eine der Kategorien interpretieren.
- Beteiligten-Merkmale wie `IstPKW`, `IstFuss`, `IstKrad`, `IstGkfz` und `IstSonstige` kennzeichnen, ob mindestens ein Verkehrsmittel der jeweiligen Gruppe beteiligt war. Sie geben weder die genaue Personenzahl an noch sind sie zwingend gegenseitig ausschließend. Werte sie für Fahrradunfälle einzeln aus und erkläre mögliche Überschneidungen.
- Für Karten nutze die dokumentierten WGS84-Spalten `XGCSWGS84` (Längengrad) und `YGCSWGS84` (Breitengrad). Prüfe Koordinatenbereich und fehlende/ungültige Werte. Die Koordinaten verorten den Unfall laut Beschreibung auf einem Straßenabschnitt und sind nicht als exakte Unfallrekonstruktion zu interpretieren.
- Eine optionale räumliche Kontextanreicherung kann mit OpenStreetMap (OSM) geprüft werden: etwa Radwege/Radverkehrsanlagen, Kreuzungen, erfasste Fahrstreifen (`lanes`) und Ampeln (`highway=traffic_signals`). OSM-Tags sind nicht überall vollständig oder einheitlich; fehlende Tags bedeuten nicht, dass die Infrastruktur fehlt. Eine Verknüpfung muss räumlich nachvollziehbar sein (z. B. nächster passender Straßenabschnitt oder Knoten mit begründetem maximalem Abstand), fehlende/mehrdeutige Zuordnungen gesondert ausweisen und darf nicht allein auf einem ungeprüften „nächsten Punkt“ beruhen. OSM beschreibt den Datenstand zum Abrufzeitpunkt, nicht zwingend die Infrastruktur zum Unfallzeitpunkt 2025. Nenne Abrufdatum und Quelle und beachte die OSM-Attribution/Lizenz. Diese Erweiterung ist optional und soll die Kernanalyse nicht gefährden.

## Arbeitsablauf im Notebook

1. **Einordnung und Datenquellen:** Formuliere Fragestellung und Teilfragen. Beschreibe Datensatz, Herkunft, Bezugsjahr, geografische Abdeckung und Einschränkungen. Zitiere externe Datenquellen nachvollziehbar.
2. **Laden und prüfen:** Lade CSV unter Beachtung von Trenn- und Dezimalzeichen sowie Datentypen. Zeige Dimensionen, Spalten, Datentypen, fehlende Werte, Duplikate und grundlegende Plausibilitätsprüfungen. Ändere Quelldateien nicht.
3. **Bereinigen und filtern:** Bereinige Typen und Kategorien nachvollziehbar. Filtere Mannheim und anschließend Unfälle mit Fahrradbeteiligung. Prüfe nach jedem Filter die Anzahl der Datensätze und plausibilisiere das Ergebnis. Dokumentiere Ausschlüsse und behalte den Rohdatensatz unverändert.
4. **Zeitliche EDA:** Untersuche Unfallzahlen nach Monat, Wochentag und Stunde sowie sinnvolle Kombinationen (z. B. Wochentag × Stunde). Verwende passende Diagramme und weise darauf hin, dass fehlende Tage/Stunden nicht automatisch null Unfälle bedeuten.
5. **Räumliche EDA:** Zeige Unfallpunkte auf einer Mannheim-Karte, sofern eine geeignete Hintergrundkarte rechtmäßig und reproduzierbar verfügbar ist. Ergänze eine nachvollziehbare Häufungsdarstellung bzw. Aggregation. Erläutere Kartenauflösung, Koordinatenqualität und mögliche Verzerrungen durch Straßen- oder Verkehrsaufkommen. Falls keine geeignete Grundkarte verfügbar ist, zeige die Koordinaten bzw. eine Aggregation ohne vorgetäuschte Kartengenauigkeit.
6. **Licht und Straßenzustand:** Untersuche die Verteilungen der dokumentierten Kategorien und vergleiche die Unfallzahlen nach Lichtverhältnissen und Straßenzustand. Weise auf die Beschränkung auf registrierte Fahrradunfälle und auf fehlende Expositionsdaten hin; behaupte keine Kausalität.
7. **Weitere Beteiligte:** Vergleiche für Fahrradunfälle die Häufigkeit der einzelnen weiteren Verkehrsmittelgruppen. Erläutere, dass ein Unfall in mehreren Gruppen vorkommen kann und dass die Werte keine Anzahl beteiligter Personen darstellen.
8. **Optionale OSM-Erweiterung:** Prüfe zuerst, ob eine Anreicherung mit Radverkehrsanlagen, Kreuzungen, Fahrstreifen oder Ampeln im verfügbaren Zeitrahmen sinnvoll und räumlich belastbar möglich ist. Setze sie nur um, wenn Quelle, Zuordnungsregel und Grenzen dokumentiert werden können; andernfalls beschreibe sie als mögliche Folgeanalyse.
9. **Ergebnisse und Grenzen:** Fasse die wichtigsten Befunde in wenigen präzisen Aussagen zusammen. Nenne Datenlücken, mögliche Verzerrungen und Grenzen der Übertragbarkeit. Leite keine Kausalität aus deskriptiven Mustern ab. Schlage nur dann sinnvolle nächste Analysen vor, wenn dafür konkrete zusätzliche Daten benannt werden.

## Qualitätsanforderungen

- Schreibe Notebook-Texte, Achsen, Legenden und Titel auf Deutsch und in einem wissenschaftlich-sachlichen Stil.
- Nutze gut lesbare, zur Variable passende Visualisierungen; vermeide unnötige Diagramme und dekorative Effekte. Zeige bei zentralen Ergebnissen auch die zugrunde liegenden Fallzahlen.
- Halte den Code modular, nachvollziehbar und mit relativen Projektpfaden reproduzierbar. Vermeide fest codierte lokale Absolute-Pfade.
- Führe alle Zellen der Reihe nach aus. Behebe Fehler, statt sie zu verschweigen. Erfinde keine Ergebnisse, Daten oder Quellen.
- Schreibe unter jede zentrale Visualisierung eine kurze Interpretation, die nur das beschreibt, was die Daten tatsächlich tragen.
- Beende das Notebook mit einer knappen Antwort auf die Fragestellung, klar getrennt nach beantwortbaren und mit den vorhandenen Daten nicht beantwortbaren Teilen.
