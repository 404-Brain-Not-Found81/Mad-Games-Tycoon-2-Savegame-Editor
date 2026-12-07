MAD GAMES TYCOON 2 - MITARBEITER MAXIMIEREN
===========================================

Voraussetzungen:
- Windows 10/11
- Python 3 mit Tkinter (Standardinstallation von python.org)
- Keine weiteren Python-Pakete erforderlich

Installation:
1. Das ZIP-Archiv entpacken.
2. Beide Dateien MGT2_Mitarbeiter_Maximieren.py und
   MGT2_Mitarbeiter_Maximieren.bat direkt in den Savegame-Ordner kopieren.
   Ueblicher Pfad:
   %USERPROFILE%\AppData\LocalLow\Eggcode\Mad Games Tycoon 2
3. Mad Games Tycoon 2 vollstaendig beenden.
4. MGT2_Mitarbeiter_Maximieren.bat doppelklicken.

Bedienung:
1. savegame*.sav oder savegame*.txt im Auswahlfeld waehlen.
2. Mitarbeiterzahl und automatisch erkannten Zielwert pruefen.
3. "ALLE MITARBEITER MAXIMIEREN" klicken und die Rueckfrage bestaetigen.
4. Die Tabelle zeigt jeden Mitarbeiter und alle verbesserten Skillwerte.
5. Das Original wird bei Aenderungen ueberschrieben. Davor wird immer ein
   Backup mit Datums-/Zeitstempel erstellt (Dateiendung .bak).
6. War schon alles maximal, bleibt das Original unveraendert; Backup wird
   trotzdem erstellt.

WICHTIGE HINWEISE:
- Das Tool veraendert nur die acht Faehigkeiten in "characters_F";
  Motivation, Alter, Namen, andere Attribute und Spielinhalte bleiben gleich.
- Mitarbeiter werden ueber "anzCharacter" und "characters_S" gezaehlt;
  die Charaktere am Arbeitsmarkt ("arbeitsmarkt_*") werden NICHT veraendert.
- Standardziel 100. Sind bei Mitarbeitern oder am Arbeitsmarkt bereits
  Skillwerte >100 gespeichert, wird automatisch deren Hoechstwert verwendet.
- Eine Mod kann ein hoeheres Limit vorgeben, das in der Save-Datei selbst
  NICHT gespeichert ist. Dieses Limit ist allein aus der Save-Datei NICHT
  automatisch erkennbar. In diesem Fall Zielwert ggf. manuell anpassen;
  vorher die von der Mod unterstuetzten Werte pruefen.
- Unterstuetzte Formate: 24 oder 30 Floatwerte pro Mitarbeiter (bekannte
  Layouts). Bei unbekanntem Layout wird sicher abgebrochen.
- Der Ueberschreibvorgang erfolgt sicher ueber eine temporaere Datei.
- Bei Steam-Cloud-Synchronisation kann ein Cloud-Stand spaeter wiederhergestellt
  werden. Nach dem Bearbeiten den lokalen Spielstand im Spiel pruefen.
- Bei Bedarf eine .bak-Datei zurueckbenennen bzw. ihren Inhalt als urspruengliche
  savegame*.sav/.txt wiederherstellen, waehrend das Spiel geschlossen ist.
