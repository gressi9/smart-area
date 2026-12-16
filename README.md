# Smart Area

Smart Area ist ein Python-Projekt zur räumlichen Aufbereitung und Auswertung von
Befragungs- und Geodaten im Kontext der Landschaftsplanung für Windenergie und
Photovoltaik. Die Verarbeitung ist als Pipeline organisiert und unterstützt aktuell
die Regionen Ingolstadt und Lausitz-Spreewald.

> **Hinweis zum Anwendungsbereich:** Das Programm verarbeitet Präferenzwerte,
> Landschaftsqualitäten und räumliche Restriktionen. Die erzeugten Karten und
> Vergleiche sind Analyseergebnisse; sie ersetzen weder eine rechtliche Prüfung
> noch eine fachliche Einzelfallbewertung.

## Funktionen

- Bereinigung und Umformung von Befragungsdaten sowie Kennzahlen nach Landschaft
  und Energieträger.
- Aggregation von Flächen zu Landschaftsservices (LS) und Landschaftsqualitäten
  (LQ).
- Rasterisierung von Präferenzwerten und Berechnung von Mittelwerten, auch für
  Teilgruppen.
- Auswahl und Überlagerung von Restriktionsflächen sowie Erstellung
  zusammengeführter Restriktionskarten.
- Räumlicher Vergleich klassifizierter Präferenzraster mit Restriktionsrastern.
- Statistische Auswertungen, darunter Korrelations- und nichtparametrische Tests,
  sowie Clusteranalysen.
- Erzeugung von Karten, Tabellen und Geodaten als Analyseausgaben.

## Methodischer Überblick

Der Code bildet mehrere Schritte einer räumlichen Analyse ab:

1. **Daten vorbereiten:** Befragungsdaten und Zuordnungen zu Landschaften werden
   eingelesen, bereinigt und in auswertbare Tabellen überführt.
2. **Landschaftseinheiten aufbauen:** Flächen werden zunächst zu LS und anschließend
   zu LQ aggregiert.
3. **Präferenzen räumlich abbilden:** Befragungswerte werden in Raster überführt und
   beispielsweise nach Landschaft oder Energieträger zusammengefasst.
4. **Restriktionen verarbeiten:** Restriktionsflächen werden ausgewählt,
   überlagert und für den Vergleich mit Präferenzdaten aufbereitet.
5. **Ergebnisse vergleichen und auswerten:** Das Projekt stellt Präferenz- und
   Restriktionsklassen räumlich gegenüber und ergänzt die räumlichen Analysen um
   statistische Tests, Cluster und Karten.

Eine konkrete Implementierung ist nicht automatisch eine wissenschaftliche
Begründung. Insbesondere sollten Forschungsfrage, Erhebungsdesign, Quellen und
Aktualität der Geodaten, Klassengrenzen, Gewichtungen, Testvoraussetzungen sowie
die Interpretation und Grenzen der Ergebnisse in einer begleitenden
Methodendokumentation belegt werden.

## Regionen und Koordinatenbezugssysteme

| Region            | Kurzname   | Koordinatenbezugssystem |
| ----------------- | ---------- | ----------------------- |
| Ingolstadt        | `ingo`     | EPSG:25832              |
| Lausitz-Spreewald | `lauspree` | EPSG:25833              |

Die verfügbaren Energieträger sind `wind` und `pv`. Weitere Szenarien und
regionsspezifische Eingaben sind in [`src/config/shared.py`](src/config/shared.py)
konfiguriert.

## Voraussetzungen und Installation

- Windows (die Datenwurzel ist derzeit fest auf `C:\SmartArea\python` eingestellt)
- Python 3.10 oder höher
- Geodaten und Befragungsdateien in der unten beschriebenen Verzeichnisstruktur

Das Projekt nennt Kernabhängigkeiten in [`pyproject.toml`](pyproject.toml).
Darüber hinaus importiert der Quellcode weitere Bibliotheken, darunter Rasterio,
PyProj, Shapely, SciPy, scikit-learn, Seaborn, Statsmodels, `statannotations`,
`matplotlib-scalebar`, GeoPy, `keyboard` und `openpyxl`. Diese Zusatzabhängigkeiten
sind in den Projektabhängigkeiten aufgeführt.

Ein virtuelles Environment lässt sich in PowerShell beispielsweise so anlegen:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

Die Installation stellt auch den Befehl `pipeline` bereit. Die Abhängigkeiten
sind noch nicht mit Versionsgrenzen festgeschrieben; für exakt reproduzierbare
Umgebungen sollte zusätzlich eine getestete Lockdatei erstellt werden.

## Eingabedaten und Verzeichnisse

Die Pfade werden in [`src/config/paths.py`](src/config/paths.py) verwaltet. Die
aktuelle Datenwurzel ist `C:\SmartArea\python`; sie ist nicht relativ zum
Repository. Mindestens folgende Dateien werden beim Erzeugen einer Region geprüft:

```text
C:\SmartArea\python\
├── data_source\
│   ├── ingo_complete.csv
│   ├── LQ_ingo.xlsx
│   ├── lauspree_complete.csv
│   └── LQ_lauspree.xlsx
└── gis_source\
    ├── aoi.shp
    ├── cities.shp
    └── wea.shp
```

Shapefiles benötigen außerdem ihre zugehörigen Begleitdateien. Je nach Analyse
werden weitere Vektor-, Tabellen- und Szenariodateien erwartet. Maßgeblich sind
die regionsspezifischen Pfade und Validierungen in
[`src/config/paths.py`](src/config/paths.py). Fehlende Eingaben führen bereits
beim Initialisieren der Region zu einem Fehler.

## Ausführen

Die Kommandozeile bietet eine Möglichkeit, einen Pipeline-Schritt auszuführen.
Beispiel für die Erstellung der Landschaftsqualitäten in Ingolstadt:

```text
pipeline --region ingo --step ls.create_full_lq --set save=True --set save_format=geojson
```

`--region` wählt `ingo` oder `lauspree`; `--step` benennt den auszuführenden
Schritt. `--set KEY=VALUE` kann wiederholt werden, um Schrittparameter zu
übergeben. Werte werden als Python-Literale interpretiert, wenn möglich. Der
Beispielschritt führt seine registrierten Abhängigkeiten automatisch aus und
speichert die Ergebnisse im GeoJSON-Format. Voraussetzung sind die erforderlichen
Eingabedaten und installierten Abhängigkeiten.

Die Pipeline unterstützt außerdem `overwrite` zum Erzwingen einer erneuten
Berechnung und `cascade`, um das Überschreiben auf Abhängigkeiten auszuweiten.
Diese Optionen können als `--overwrite` und `--cascade` angegeben werden.
Weitere mögliche Pipeline-Schritte und ihre Abhängigkeiten sind in
[`src/main.py`](src/main.py), [`src/pipeline/decorators.py`](src/pipeline/decorators.py)
und den jeweiligen Modulen dokumentiert.

Die CLI-Hilfe ist mit `pipeline --help` verfügbar. Zum Anzeigen der Hilfe werden
keine Eingabedaten benötigt. Bei der Ausführung eines Schritts initialisiert
`main.py` derzeit jedoch beide Regionen und prüft die Pflichtdateien beider
Regionen. Daher müssen diese Eingaben auch dann vorhanden sein, wenn nur eine
Region verarbeitet wird.

## Ergebnisse

Ausgaben werden unterhalb der konfigurierten Datenwurzel abgelegt, insbesondere
in `gis_export`, `data_export` und `plots`. Das Projekt erzeugt je nach
Pipeline-Schritt unter anderem Vektor- und Rasterdaten, Tabellen und
Visualisierungen. Die konkreten Pfade und Dateinamen werden zentral in
[`src/config/paths.py`](src/config/paths.py) festgelegt.

Für eine nachvollziehbare Auswertung sollten mindestens Region, Energieträger,
Szenario, verwendete Eingabedaten, Koordinatenbezugssystem, relevante Parameter
und Projektversion zusammen mit den Ergebnissen festgehalten werden.

## Projektstruktur

| Pfad            | Inhalt                                                                     |
| --------------- | -------------------------------------------------------------------------- |
| `src/config/`   | Regionen, gemeinsame Einstellungen und Datenpfade                          |
| `src/modules/`  | Daten-, Statistik-, Cluster-, Raster-, Restriktions- und Landschaftsmodule |
| `src/pipeline/` | Pipeline-Ausführung, Abhängigkeiten und Protokollierung                    |
| `src/plots/`    | Karten- und Plotfunktionen                                                 |
| `src/core/`     | Hilfsfunktionen, Übersetzungen und Befragungszuordnungen                   |

## Mitwirken und Lizenz

Beiträge sollten die Herkunft und Lizenz neu eingebundener Daten und Methoden
respektieren und die Dokumentation der betroffenen Verarbeitungsschritte
aktualisieren. Eine Test- und Beitragsanleitung ist im Repository derzeit nicht
hinterlegt.

Dieses Projekt steht unter der MIT-Lizenz. Siehe [`LICENSE`](LICENSE).
