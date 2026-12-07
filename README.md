# Mad Games Tycoon 2 – Savegame Tool

![Version](https://img.shields.io/badge/Version-1.0.0-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Plattform](https://img.shields.io/badge/Plattform-Windows-0078D4)
![GUI](https://img.shields.io/badge/GUI-Tkinter-informational)
![Abhängigkeiten](https://img.shields.io/badge/Externe_Pakete-keine-success)

**Deutschsprachiger Spielstandeditor für Mitarbeiterfähigkeiten, Handheld-Bildschirme und Gameplay-Features in Mad Games Tycoon 2.**

Das Tool ermöglicht gezielte Änderungen an lokalen Spielständen über eine grafische Oberfläche mit drei eigenständigen Bearbeitungsbereichen. Es benötigt ausschließlich die Python-Standardbibliothek einschließlich Tkinter und arbeitet direkt mit den vorhandenen Savegame-Dateien. Eine Internetverbindung ist für die Ausführung nicht erforderlich.

> [!IMPORTANT]
> Mad Games Tycoon 2 vor jeder Bearbeitung vollständig beenden. Verwende möglichst eine separate Kopie des Spielstands. Das Tool überschreibt die ausgewählte Datei bei Änderungen und legt vorher eine Sicherung an. Es handelt sich um ein inoffizielles Tool; eine fehlerfreie Funktion mit jeder Spiel- oder Mod-Version ist nicht garantiert.

## Inhaltsverzeichnis

- [Funktionsumfang](#funktionsumfang)
- [Systemvoraussetzungen](#systemvoraussetzungen)
- [Installation](#installation)
- [Bedienung](#bedienung)
- [Datensicherheit und Wiederherstellung](#datensicherheit-und-wiederherstellung)
- [Technische Funktionsweise](#technische-funktionsweise)
- [Kompatibilität und Einschränkungen](#kompatibilität-und-einschränkungen)
- [Tests und Qualitätssicherung](#tests-und-qualitätssicherung)
- [Fehlerbehebung](#fehlerbehebung)
- [Projektstruktur](#projektstruktur)
- [Versionsstand](#versionsstand)
- [Lizenz und rechtliche Hinweise](#lizenz-und-rechtliche-hinweise)

## Funktionsumfang

| Bearbeitungsbereich | Beschreibung |
| --- | --- |
| Mitarbeiter maximieren | Alle acht Fähigkeiten vorhandener Mitarbeiter auf mindestens den gewählten Zielwert anheben. |
| Handheld-Bildschirme | Nächste Bildschirmgeneration oder sämtliche verbleibenden Generationen freischalten. |
| Gameplay-Features | Einzelne Gameplay-Features einschließlich erforderlicher Vorstufen freischalten. |
| Savegame-Auswahl | Dateien mit dem Namen `savegame*.sav` oder `savegame*.txt` im Skriptordner erkennen und auswählen. |
| Automatische Sicherungen | Zeitgestempelte `.bak`-Dateien mit dem Originalinhalt vor tatsächlichen Änderungen erstellen. |
| Strukturprüfung | Erwartete Datenfelder, Arraylängen und ausgewählte Werte vor der Bearbeitung prüfen. |
| Kontrollierte Speicherung | Temporäre Datei erzeugen und das Original nach erneuter Prüfung mittels `os.replace` ersetzen. |

### Mitarbeiter maximieren

Die folgenden acht Fähigkeiten werden pro Mitarbeiter bearbeitet:

| | Fähigkeit | | Fähigkeit |
| --- | --- | --- | --- |
| 1 | Spieldesign | 5 | Marketing & Support |
| 2 | Programmierung | 6 | Spieletests |
| 3 | Grafikdesign | 7 | Hardware & Technik |
| 4 | Musik & Sound | 8 | Forschung |

- Standardziel: **100**.
- Automatische Erkennung höherer gespeicherter Skillwerte bei Mitarbeitern und, sofern das erwartete Format vorliegt, am Arbeitsmarkt.
- Manuelle Zieleingabe zwischen 100 und 1.000.000. Dieser Bereich ist eine Eingabegrenze des Tools, keine Bestätigung der vom Spiel oder einer Mod unterstützten Werte.
- Bereits höhere Fähigkeiten werden nicht abgesenkt.
- Anzeige der Mitarbeiter, Anzahl der Verbesserungen und individueller Änderungen.
- Die Daten der Charaktere am Arbeitsmarkt werden nicht verändert.

### Handheld-Bildschirme

- Anzeige der im Spielstand erkannten Bildschirmgenerationen, Technologiestufen, Erscheinungsdaten und Freischaltzustände.
- **NÄCHSTE STUFE FREISCHALTEN:** gibt die nächste noch nicht verfügbare Generation in der gespeicherten Reihenfolge frei.
- **ALLE STUFEN FREISCHALTEN:** gibt alle erkannten verbleibenden Generationen frei.
- Bei ausgewählten, erst in der Zukunft verfügbaren Bildschirmvarianten wird das Freigabedatum auf das früheste erkannte Bildschirm-Erscheinungsdatum vorgezogen.
- Bereits gesetzte Freischaltflags mit noch aktiver Datumssperre können dadurch korrigiert werden.
- Andere Hardwaretypen, Mitarbeiter und der aktuelle Spielzeitpunkt werden nicht geändert.

### Gameplay-Features

- Auflistung der im Spielstand enthaltenen Gameplay-Features mit Freigabedatum, Voraussetzung und Status.
- Einzelne gesperrte Features per Zeilenklick und Sicherheitsbestätigung freischalten.
- Erforderliche Vorstufen entlang der gespeicherten Abhängigkeitskette ebenfalls freigeben.
- Zukünftige Freigabedaten der betroffenen Features auf den aktuellen Spielmonat vorziehen.
- Zyklische oder nicht gültige Abhängigkeiten werden abgewiesen.
- Bestehende Spielprojekte, Engine-Features und Plattformbeschränkungen werden nicht verändert.

## Systemvoraussetzungen

| Komponente | Voraussetzung |
| --- | --- |
| Betriebssystem | Windows 10/11 (vorgesehene Zielplattform) |
| Python | Python 3.10 oder neuer, gemäß ursprünglicher Projektdokumentation |
| Grafische Oberfläche | Tkinter / ttk (Tcl/Tk) |
| Spiel | Mad Games Tycoon 2 mit einem strukturell kompatiblen lokalen Spielstand |
| Berechtigungen | Lese- und Schreibzugriff auf Spielstand und dessen Verzeichnis |
| Zusatzpakete | Keine; kein `pip install` erforderlich |

Python kann über [python.org](https://www.python.org/downloads/) bezogen werden. Bei der Windows-Installation Python zum PATH hinzufügen und die Tcl/Tk-Komponente installiert lassen.

Python und Tkinter lassen sich in der Eingabeaufforderung prüfen:

```bat
python --version
python -m tkinter
```

Der zweite Befehl sollte ein kleines Tkinter-Testfenster öffnen. Alternativ kann unter Windows `py -3` anstelle von `python` verwendet werden.

## Installation

### Variante A – ZIP-Download (empfohlen)

1. Das Projektarchiv herunterladen und vollständig in einen separaten Ordner entpacken, beispielsweise `C:\Tools\MGT2SavegameTool`.
2. Python mit Tkinter installieren, falls noch nicht vorhanden.
3. Mad Games Tycoon 2 vollständig beenden.
4. Den gewünschten Spielstand aus dem tatsächlichen Speicherverzeichnis des Spiels in den Tool-Ordner **kopieren**. Die Datei muss mit `savegame` beginnen und die Endung `.sav` oder `.txt` besitzen.
5. `START_MGT2_Tool.bat` per Doppelklick starten.
6. Nach der Bearbeitung die veränderte Kopie bei geschlossenem Spiel zurück an den ursprünglichen Speicherort kopieren. Die unveränderte Originaldatei bzw. Sicherung aufbewahren.

> Im Download ist kein echter Spielstand enthalten. Das ursprünglich hochgeladene Archiv enthielt entgegen seiner alten README keine `savegame1.sav`.

### Variante B – Direkte Verwendung im Savegame-Ordner

Der übliche Windows-Speicherort laut ursprünglicher Projektdokumentation ist:

```text
%USERPROFILE%\AppData\LocalLow\Eggcode\Mad Games Tycoon 2
```

1. Den Pfad in die Adresszeile des Windows-Explorers eingeben und den tatsächlichen Speicherort prüfen.
2. Nur `MGT2_Mitarbeiter_Maximieren.py` und `START_MGT2_Tool.bat` dorthin kopieren.
3. Einen zusätzlichen Spielstand-Backup außerhalb dieses Verzeichnisses erstellen.
4. Das Spiel vollständig beenden und die BAT-Datei starten.

Bei dieser Variante bearbeitet das Tool den Spielstand direkt am Speicherort; eine separate Rückkopie ist nicht erforderlich. Der tatsächliche Speicherort kann von Installation und Umgebung abhängen.

### Variante C – Manueller Start über Python

Nach dem Entpacken eine Eingabeaufforderung im Tool-Ordner öffnen und starten:

```bat
py -3 MGT2_Mitarbeiter_Maximieren.py
```

Alternativ:

```bat
python MGT2_Mitarbeiter_Maximieren.py
```

Der Start erfolgt aus dem Skriptordner: Ein anderer aktueller Arbeitsordner ändert das durchsuchte Savegame-Verzeichnis nicht. Die BAT-Datei versucht zuerst `py -3` und bei nicht erfolgreichem Start `python`.

## Bedienung

| Schritt | Aktion |
| --- | --- |
| 1 | Spiel schließen und Sicherung anlegen. |
| 2 | Tool starten und gewünschten Tab wählen. |
| 3 | Spielstand aus dem Auswahlfeld auswählen; bei Bedarf „Dateien aktualisieren“ verwenden. |
| 4 | Zielwert, Bildschirmstufe oder Feature auswählen. |
| 5 | Sicherheitsabfrage bestätigen und Abschlussmeldung prüfen. |
| 6 | Bei Bearbeitung einer Kopie die richtige Datei zurückkopieren. |
| 7 | Spielstand im Spiel laden und Ergebnis kontrollieren. |

### Tab „Mitarbeiter maximieren“

1. Spielstand auswählen und angezeigte Mitarbeiteranzahl prüfen.
2. Automatisch vorgeschlagenen Zielwert kontrollieren oder einen von der verwendeten Mod tatsächlich unterstützten Wert eintragen.
3. **ALLE MITARBEITER MAXIMIEREN** anklicken und bestätigen.
4. Ergebnisliste und Backup-Dateinamen überprüfen. Ein Klick auf einen Mitarbeiter zeigt die Änderungsdetails.

### Tab „Handheld-Bildschirme“

1. Spielstand auswählen und aktuelle Stufe prüfen.
2. **NÄCHSTE STUFE FREISCHALTEN** oder **ALLE STUFEN FREISCHALTEN** wählen.
3. Sicherheitsabfrage bestätigen und die aktualisierte Tabelle prüfen.
4. Nach dem Laden des bearbeiteten Spielstands im Konsolenentwicklungsfenster kontrollieren, welche Bildschirme tatsächlich verfügbar sind.

### Tab „Features“

1. Spielstand auswählen und die Feature-Liste prüfen.
2. Ein gesperrtes Gameplay-Feature einmal anklicken.
3. Die aufgelisteten erforderlichen Vorstufen in der Sicherheitsabfrage prüfen und bestätigen.
4. Freischaltstatus kontrollieren und anschließend im Spielentwicklungsfenster überprüfen.

## Datensicherheit und Wiederherstellung

### Automatische Backups

Backups liegen neben der ausgewählten Savegame-Datei und tragen einen Zeitstempel einschließlich Mikrosekunden:

```text
savegame1.sav.JJJJMMTT_HHMMSS_mmmmmm.bak
```

Die Mitarbeiter- und Bildschirmfunktionen erstellen auch bei einer ausgeführten Aktion ohne notwendige Änderungen ein Backup. Die Feature-Funktion erstellt bei bereits vollständiger Freigabe dagegen kein zusätzliches Backup.

### Speicherung

Der jeweilige Spielstand wird für jede Aktion neu eingelesen. Bei einer Änderung wird zunächst die Sicherung erstellt und danach eine temporäre Datei im selben Verzeichnis geschrieben. Vor dem Ersetzen vergleicht das Tool die aktuelle Originaldatei erneut mit den zuvor gelesenen Bytes. Bei festgestellter zwischenzeitlicher Änderung wird das Ersetzen abgebrochen. Diese Prüfung ersetzt keine exklusive Dateisperre; das Spiel muss geschlossen bleiben.

### Spielstand wiederherstellen

1. Mad Games Tycoon 2 vollständig beenden.
2. Den zu ersetzenden Spielstand separat sichern.
3. Eine passende `.bak`-Datei auswählen und kopieren.
4. Der Kopie wieder exakt den ursprünglichen Namen (z. B. `savegame1.sav`) geben; die `.bak`-Datei aufbewahren.
5. Den wiederhergestellten Spielstand am korrekten Speicherort ablegen und im Spiel laden.

Steam Cloud kann lokale Änderungen durch einen anderen synchronisierten Stand ersetzen. Synchronisationsstatus prüfen und im Konfliktfall bewusst den gewünschten Stand auswählen; keine Sicherungen löschen, bevor das Ergebnis im Spiel geprüft wurde.

## Technische Funktionsweise

Der Editor liest die benötigten Teilbereiche des Savegames auf Byte-Ebene. Er deserialisiert nicht die vollständige Datei als JSON, da Spieltexte laut Quellcode nicht standardkonforme Escape-Sequenzen enthalten können. Ausgewählte typisierte Arrays werden separat ausgewertet und nur die erforderlichen Teilbereiche ersetzt.

| Modulbereich | Geänderte Felder |
| --- | --- |
| Mitarbeiter | `characters_F` (acht Skillpositionen pro Mitarbeiter) |
| Bildschirme | `hardware_UNLOCK`, `hardware_DATE_YEAR`, `hardware_DATE_MONTH` (ausgewählte Bildschirmindizes) |
| Features | `gameplayFeatures_UNLOCK`, `gameplayFeatures_DATE_YEAR`, `gameplayFeatures_DATE_MONTH` (gewählte Features und erforderliche Vorstufen) |

Nicht bearbeitete Dateibereiche außerhalb der ersetzten Arrays bleiben unverändert. Innerhalb des Mitarbeiterarrays können bei der Rekonstruktion äußere Leerzeichen entfallen; nicht ausgewählte Skill- und sonstige Werte werden nicht gezielt verändert.

Wesentliche Python-Standardbibliotheksmodule: `tkinter`, `json`, `re`, `decimal`, `dataclasses`, `pathlib`, `tempfile`, `datetime` und `os`. Es gibt keinen externen Datenbankdienst, keinen vorberechneten Suchindex und keine Netzwerkanbindung im Programmcode.

## Kompatibilität und Einschränkungen

- Unterstützte Mitarbeiterlayouts: 24 oder 30 Float-Felder je Mitarbeiter; die acht Fähigkeiten liegen auf den Positionen 4 bis 11 (nullbasiert).
- Das Tool erkennt ausschließlich Skillobergrenzen, die in den ausgewerteten Savegame-Daten bereits als Werte vorhanden sind. Ein ausschließlich in Moddateien definiertes Limit kann nicht automatisch ermittelt werden.
- Anzahl und Inhalte der Bildschirmgenerationen und Gameplay-Features werden aus dem ausgewählten Savegame gelesen; eine feste Anzahl wird nicht vorausgesetzt.
- Das Tool prüft die für den jeweiligen Vorgang erforderlichen Datenstrukturen, nicht sämtliche Daten des Spiels.
- Plattform-, Forschungs- und sonstige spielinterne Voraussetzungen können weiterhin gelten. Die Freigabe im Savegame garantiert nicht die tatsächliche Verfügbarkeit im Spielfenster.
- Es wird keine bestimmte Spiel-Buildnummer oder Mod-Version als vollständig kompatibel zugesichert.
- Windows ist die vorgesehene Zielplattform. Ein erfolgreicher GUI-Test unter Linux ist kein Nachweis vollständiger Windows- oder Spielkompatibilität.

## Tests und Qualitätssicherung

Die zusätzlichen Tests erzeugen temporäre, rein künstliche Savegame-Strukturen; sie benötigen weder das Spiel noch einen echten Spielstand.

```bat
python -m unittest -v test_synthetic.py
```

Alle Tests einschließlich der ursprünglichen, vom Beispielspielstand abhängigen Regressionstests:

```bat
python -m unittest -v
```

| Prüfung | Ergebnis bei der Paketaufbereitung |
| --- | --- |
| Python-Syntax | Erfolgreich |
| Synthetische Tests | 7 erfolgreich (einschließlich beider Mitarbeiterlayouts) |
| Mitarbeiteränderung, Backups, wiederholte Aktion | Erfolgreich mit künstlichen Daten |
| Bildschirmfreischaltung, Datumssperren, ungültige Stufen | Erfolgreich mit künstlichen Daten |
| Feature-Abhängigkeiten, Datumssperren, Zyklen, ungültige Indizes | Erfolgreich mit künstlichen Daten |
| Tkinter-Oberfläche, drei Tabs, Savegame-Erkennung und Tabellen | Erfolgreich unter Linux mit virtuellem Display |
| Ursprüngliche Regressionstests | 7 übersprungen; `savegame1.sav` fehlt |
| Windows- und Ingame-Test | Nicht durchgeführt |

Die ursprünglichen Tests bleiben in `test_savegame.py` erhalten und werden ohne die erwartete Original-Testdatei kontrolliert übersprungen. Eine beliebige eigene `savegame1.sav` ist kein geeigneter Ersatz: Diese Tests setzen einen konkreten Ausgangszustand voraus. Die synthetischen Testdaten sind keine im Spiel ladbaren Beispielspielstände.

## Fehlerbehebung

| Problem | Lösung |
| --- | --- |
| BAT-Datei startet nicht | Python und Tkinter prüfen; Skript über die Eingabeaufforderung starten, um Fehlermeldungen zu sehen. |
| Kein Spielstand gefunden | Datei mit korrektem Namen und Endung in den Skriptordner kopieren und Dateien aktualisieren. |
| Datenformat unbekannt | Nicht erzwingen; unveränderte Sicherung behalten und Spiel-/Mod-Version sowie Dateiformat prüfen. |
| Backup oder Speichern fehlgeschlagen | Schreibrechte, Dateisperren und freien Speicherplatz prüfen. Spiel schließen. |
| Änderungen erscheinen nicht im Spiel | Richtigen Savegame-Slot, Rückkopie, Steam Cloud und spielinterne Voraussetzungen prüfen. |
| Mod-Skills werden nicht erkannt | Tatsächlich unterstützte Mod-Obergrenze prüfen und gegebenenfalls manuell eintragen. |
| Spielstand lädt nicht mehr | Bearbeitung beenden und eine unveränderte `.bak`-Sicherung wiederherstellen. |

Bei einem Fehlerbericht über GitHub Issues sind Tool-Version, Python-Version, Betriebssystem, Spiel-/Mod-Version, betroffener Tab und die genaue Fehlermeldung hilfreich. Keine privaten Spielstände, Steam-Kontoangaben oder persönlichen Dateipfade öffentlich hochladen.

## Projektstruktur

```text
MGT2SavegameTool/
├── MGT2_Mitarbeiter_Maximieren.py   # Vollständiges Hauptprogramm
├── START_MGT2_Tool.bat             # Windows-Startdatei
├── README.md                      # Aktuelle Projektdokumentation
├── GITHUB_DESCRIPTION.md          # Repository-Metadaten
├── test_savegame.py                # Ursprüngliche Regressionstests
├── test_synthetic.py               # Tests mit künstlichen Daten
├── .gitignore                     # Ausschluss lokaler Spiel-/Kontodaten
└── docs/
    └── legacy/                    # Historische Originaldokumentation
        ├── README.txt
        └── README_MGT2.txt
```

Die historischen Textdateien sind ausschließlich zur Nachvollziehbarkeit enthalten. Ihre alten Dateinamen, Beispielspielstandangaben und Startanweisungen sind nicht maßgeblich; verwende diese aktuelle README.

Die spielbezogenen Dateien `settings.txt` und `steam_autocloud.vdf` wurden nicht in das öffentliche Paket übernommen. Das Programm benötigt sie nicht; sie gehören zur jeweiligen lokalen Spielinstallation. Die Steam-Datei enthielt zudem eine Konto-ID. `.gitignore` schützt vor einem versehentlichen Hinzufügen entsprechender lokaler Dateien, ersetzt jedoch keine Prüfung bereits versionierter Daten.

## Versionsstand

**Version 1.0.0 – ursprünglicher Bereitstellungsstand: 31.10.2026** (gemäß mitgelieferter README).

- Mitarbeitermaximierung und Handheld-Bildschirmfreischaltung aus dem ursprünglichen Tool.
- Erweiterung um den Gameplay-Feature-Tab mit Berücksichtigung der Vorstufen.
- Windows-Startdatei für den Doppelklick.

**GitHub-Dokumentationsaufbereitung:** README konsolidiert, Repository-Beschreibung ergänzt, lokale Spiel- und Kontodaten ausgeschlossen, `.gitignore` hinzugefügt und reproduzierbare synthetische Tests ergänzt. Der Hauptprogrammcode und die Windows-Startdatei sind unverändert; die Programmversion bleibt 1.0.0.

## Lizenz und rechtliche Hinweise

Das ursprüngliche Archiv enthält keine ausdrückliche Softwarelizenz. Eine Lizenz wurde nicht ergänzt. Die öffentliche Bereitstellung des Codes allein räumt keine allgemeine Open-Source-Nutzungslizenz ein; die Rechteinhaber sollten vor Veröffentlichung eine geeignete Lizenz festlegen, sofern eine solche gewünscht ist.

Mad Games Tycoon 2 ist ein eigenständiges Spiel. Dieses inoffizielle Hilfsprogramm steht nicht in einer bestätigten Verbindung mit dessen Entwicklern oder Publishern. Verwendung auf eigene Verantwortung und vorzugsweise nur mit gesicherten lokalen Spielständen.
