# Datenanalyse<!-- omit from toc -->

## Kurzfassung

## Inhalt

- [Kurzfassung](#kurzfassung)
- [Inhalt](#inhalt)
- [Aufgabenstellung](#aufgabenstellung)
- [Vorgehensweise](#vorgehensweise)

## Aufgabenstellung

## Vorgehensweise

1. Fragestellung überlegen
   1. Wo, Wann und bei welchem Wetter entstehen die meisten Fahrradunfälle in Mannheim?
2. Grundlagen Recherche
    - [bussgeldkataloge](https://www.bussgeldkataloge.de/fahrradunfall/)
    - [kfzversicherung](https://kfzversicherungsvergleich1.de/glossar/die-haeufigsten-ursachen-fuer-einen-fahrradunfall/)
    - [destatis](https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Verkehrsunfaelle/_inhalt.html)
3. Datensatz runterladen: [statistikportal.de](https://unfallatlas.statistikportal.de/)
4. Arbeitsanweisung erstellen lassen: [Explorative Datenanalyse](./prompts/prompt_Explorative-Datenanalyse.md)
Da der Datensatz kein genaues Unfalldatum enthält, lassen sich Wetterbedingungen einzelnen Unfällen nicht zuverlässig zuordnen und allenfalls näherungsweise auf Gruppenebene untersuchen. Auf eine solche Wetteranalyse wird daher verzichtet.
https://unfallatlas.statistikportal.de/

[ID,UJAHR,UMONAT,USTUNDE,UWOCHENTAG,UKATEGORIE,UART,UTYP1,ULICHTVERH,IstPKW,IstFuss,IstKrad,IstGkfz/IstSonstige,USTRZUSTAND,XGCSWGS84,YGCSWGS84, ]

Enrich: stadtbezirk, stadtteil, distanz_zentrum_km, distanz_zur_hochschule_km, gleis_kategorie, rad_infrastruktur,

Die 2025-Unfallpunkte werden räumlich OSM-Grenzen zugeordnet: admin_level 9 für Stadtbezirke und 10 für Stadtteile.

#['UIDENTSTLAE', 'ULAND', 'UREGBEZ', 'UKREIS', 'UGEMEINDE', 'UJAHR', 'UMONAT', 'USTUNDE', 'UWOCHENTAG', 'UKATEGORIE', 'UART', 'UTYP1', 'ULICHTVERH', 'IstStrassenzustand', 'IstRad', 'IstPKW', 'IstFuss', 'IstKrad', 'IstGkfz', 'IstSonstige', 'LINREFX', 'LINREFY', 'XGCSWGS84', 'YGCSWGS84', 'PLST', 'geometry', 'distanz_gleis_m', 'gleis_in_15m', 'gleis_kategorie', 'u', 'v', 'key', 'highway', 'maxspeed', 'bicycle_road', 'cycleway', 'cycleway:left', 'cycleway:right', 'cycleway:both', 'bicycle', 'distanz_strasse_m', 'rad_infrastruktur', 'strassentyp_tempo', 'distanz_zentrum_km', 'stadtbezirk', 'stadtteil', 'stadtteil_sektor', 'distanz_bruecke_m', 'bruecken_naehe']
