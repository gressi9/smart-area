# SmartArea

SmartArea ist eine Python-Pipeline zur räumlichen Analyse von
Befragungspräferenzen, Landschaftsqualitäten und planungsbezogenen Restriktionen für Windenergie und Freiflächen-Photovoltaik. Das Projekt unterstützt derzeit die Regionen Ingolstadt und Lausitz-Spreewald.

Die erzeugten Karten, Kennzahlen und räumlichen Vergleiche sind
Analyseergebnisse; sie ersetzen weder eine rechtliche Prüfung noch eine
fachliche Einzelfallbewertung.

## Funktionen

- Bereinigung und Umformung von Befragungsdaten sowie Kennzahlen nach Landschaft und Energieträger.
- Aggregation von Flächen zu Landschaftsservices (LS) und Landschaftsqualitäten (LQ).
- Rasterisierung von Präferenzwerten und Berechnung von Mittelwerten, auch für Teilgruppen.
- Auswahl und Überlagerung von Restriktionsflächen sowie Erstellung zusammengeführter Restriktionskarten.
- Räumlicher Vergleich klassifizierter Präferenzraster mit Restriktionsrastern.
- Statistische Auswertungen, darunter Korrelations- und nichtparametrische Tests, sowie Clusteranalysen.
- Erzeugung von Karten, Tabellen und Geodaten als Analyseausgaben.

## Methodischer Überblick

Der Code bildet mehrere Schritte einer räumlichen Analyse ab:

1. **Daten vorbereiten:** Befragungsdaten und Zuordnungen zu Landschaften werden eingelesen, bereinigt und in auswertbare Tabellen überführt.
2. **Landschaftseinheiten aufbauen:** Flächen werden zunächst zu LS und anschließend zu LQ aggregiert.
3. **Präferenzen räumlich abbilden:** Befragungswerte werden in Raster überführt und beispielsweise nach Landschaft oder Energieträger zusammengefasst.
4. **Restriktionen verarbeiten:** Restriktionsflächen werden ausgewählt überlagert und für den Vergleich mit Präferenzdaten aufbereitet.
5. **Ergebnisse vergleichen und auswerten:** Das Projekt stellt Präferenz- und Restriktionsklassen räumlich gegenüber und ergänzt die räumlichen Analysen um statistische Tests, Cluster und Karten.

Die Ergebnisse hängen unter anderem von Forschungsfrage, Erhebungsdesign,
Quellen und Aktualität der Geodaten, Klassengrenzen, Gewichtungen sowie den
Voraussetzungen der statistischen Tests ab. Diese Annahmen und die Grenzen der
Interpretation sind bei der Nutzung der Ergebnisse zu berücksichtigen.

## Regionen und Koordinatenbezugssysteme

| Region            | Kurzname   | Koordinatenbezugssystem |
| ----------------- | ---------- | ----------------------- |
| Ingolstadt        | `ingo`     | EPSG:25832              |
| Lausitz-Spreewald | `lauspree` | EPSG:25833              |

Die verfügbaren Energieträger sind `wind` und `pv`. Weitere Szenarien und
regionsspezifische Eingaben sind in [`src/config/shared.py`](src/config/shared.py) konfiguriert.

## Voraussetzungen und Installation

- Windows (Daten- und Ausgabepfade verwenden derzeit die feste Wurzel `C:\SmartArea\python`)
- Python 3.10 oder höher
- Die erforderlichen Befragungs- und Geodaten (siehe [Eingabedaten](#eingabedaten))

Die Abhängigkeiten sind in [`pyproject.toml`](pyproject.toml) aufgeführt.
Installation und CLI-Einstiegspunkt lassen sich in PowerShell wie folgt
einrichten:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

Die Installation stellt den Befehl `pipeline` bereit. Die Abhängigkeiten sind
nicht auf konkrete Paketversionen festgelegt; dadurch können sich Laufzeitumgebungen zwischen Installationen unterscheiden.

## Eingabedaten

Die Eingabedaten sind nicht Bestandteil dieses Repositorys und müssen separat
bereitgestellt werden. Die Pfade sind derzeit fest auf `C:\SmartArea\python`
gesetzt. Beim Start werden mindestens folgende Dateien für beide Regionen
erwartet:

```text
C:\SmartArea\python\
├── data_source\
│   ├── ingo_complete.csv
│   ├── LQ_ingo.xlsx
│   ├── lauspree_complete.csv
│   └── LQ_lauspree.xlsx
└── gis_source\
    ├── ingo\
    │   ├── aoi.shp
    │   ├── cities.shp
    │   └── wea.shp
    └── lauspree\
        ├── aoi.shp
        ├── cities.shp
        └── wea.shp
```

Shapefiles benötigen ihre zugehörigen Begleitdateien. Je nach Analyseschritt
werden zusätzliche Vektor-, Tabellen- und Szenariodateien benötigt. Die
regionsspezifischen Pfade sind in [`src/config/paths.py`](src/config/paths.py)
definiert. Fehlende Pflichtdateien führen beim Programmstart zu einem Fehler.
Da der CLI-Einstiegspunkt derzeit beide Regionen initialisiert, müssen die
Pflichtdateien beider Regionen vorhanden sein, auch wenn nur eine Region
ausgewählt wird.

## Ausführen

Ein Pipeline-Schritt lässt sich über die Kommandozeile ausführen. Das folgende
Beispiel erstellt die Landschaftsqualitäten für Ingolstadt:

```powershell
pipeline --region ingo --step ls.create_full_lq --set save=True --set save_format=geojson
```

`--region` wählt `ingo` oder `lauspree`; `--step` bezeichnet den auszuführenden
Schritt. Mit `--set KEY=VALUE` lassen sich Schrittparameter übergeben; die
Option kann mehrfach verwendet werden. Werte werden, sofern möglich, als
Python-Literale interpretiert. Der angegebene Schritt führt registrierte
Abhängigkeiten automatisch aus und speichert das Ergebnis im GeoJSON-Format.

Mit `--overwrite` wird eine erneute Berechnung erzwungen; `--cascade` erweitert
das Überschreiben auf Abhängigkeiten. Weitere Pipeline-Schritte und deren
Abhängigkeiten sind in [`src/main.py`](src/main.py),
[`src/pipeline/decorators.py`](src/pipeline/decorators.py) und den jeweiligen
Modulen definiert.

Die CLI-Hilfe ist mit `pipeline --help` verfügbar.

## Ergebnisse

Ausgaben werden unterhalb von `C:\SmartArea\python` abgelegt, insbesondere in
`gis_export`, `data_export` und `plots`. Je nach Pipeline-Schritt entstehen
Vektor- und Rasterdaten, Tabellen und Visualisierungen. Die konkreten Pfade und Dateinamen sind in [`src/config/paths.py`](src/config/paths.py) festgelegt.

Für die Nachvollziehbarkeit einer Auswertung sind Region, Energieträger,
Szenario, verwendete Eingabedaten und deren Versionen, Koordinatenbezugssystem, relevante Parameter sowie die Version von SmartArea maßgeblich.

## Veröffentlichung auf Zenodo

Die Datei [`.zenodo.json`](.zenodo.json) enthält Metadaten für den
Software-Record; [`CITATION.cff`](CITATION.cff) stellt Zitierangaben für das
Projekt bereit. Für eine Veröffentlichung auf Zenodo wird pro Release ein
versionsspezifischer DOI vergeben. Bei der Nutzung eines separat veröffentlichten Datensatzes sollte zusätzlich dessen DOI zitiert werden.

Die Eingabedaten werden getrennt vom Quellcode bereitgestellt. Für Umfrage- und Geodaten gelten eigene Lizenz-, Datenschutz- und Nutzungsbedingungen; die
Lizenz des Codes erstreckt sich nicht automatisch auf diese Daten. Maßgebliche
Herkunfts- und Nutzungsangaben sind der jeweiligen Datenveröffentlichung zu
entnehmen.

## Projektstruktur

| Pfad            | Inhalt                                                                     |
| --------------- | -------------------------------------------------------------------------- |
| `src/config/`   | Regionen, gemeinsame Einstellungen und Datenpfade                          |
| `src/modules/`  | Daten-, Statistik-, Cluster-, Raster-, Restriktions- und Landschaftsmodule |
| `src/pipeline/` | Pipeline-Ausführung, Abhängigkeiten und Protokollierung                    |
| `src/plots/`    | Karten- und Plotfunktionen                                                 |
| `src/core/`     | Hilfsfunktionen, Übersetzungen und Befragungszuordnungen                   |

## Mitwirken und Lizenz

Fehlerberichte und Vorschläge zur Weiterentwicklung können über das
[GitHub-Repository](https://github.com/gressi9/smart-area) eingebracht werden.
Änderungen an Verarbeitungsschritten sollten die zugehörige Dokumentation
aktualisieren und die Herkunft sowie Lizenz neu eingebundener Daten und Methoden berücksichtigen.

Der ursprüngliche Code und die übrigen Originalmaterialien dieses Repositories
stehen unter der Creative-Commons-Lizenz
[Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/),
sofern nicht anders angegeben. Diese Lizenz gilt nicht automatisch für
Drittmaterialien oder Forschungsdaten. Siehe [`LICENSE`](LICENSE).
