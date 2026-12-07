Mad Games Tycoon 2 – Mitarbeiter maximieren + Handheld-Bildschirme
==================================================================

INHALT
  MGT2_Mitarbeiter_Maximieren.py   – komplettes Python-Tool (Standardbibliothek)
  MGT2_Mitarbeiter_Maximieren.bat  – Windows-Starter
  savegame1.sav                    – unveraenderte Kopie des beigefuegten Saves
  test_savegame.py                 – automatische Savegame-Pruefungen

START UNTER WINDOWS
  1. ZIP-Datei vollstaendig in einen Ordner entpacken.
  2. Python 3 mit Tkinter installieren, falls nicht vorhanden.
  3. Spiel vollstaendig beenden.
  4. MGT2_Mitarbeiter_Maximieren.bat doppelklicken.
  5. Das neue Tab "Handheld-Bildschirme" aufrufen.
  6. Spielstand auswaehlen und eine der zwei Aktionen verwenden:
     - NAECHSTE STUFE FREISCHALTEN: genau ein weiterer Bildschirm-Button
       in der Konsolenentwicklung je Klick.
     - ALLE STUFEN FREISCHALTEN: alle verbleibenden Bildschirm-Buttons
       der Konsolenentwicklung auf einmal.

Die Stufen werden in der Reihenfolge der im Savegame gespeicherten
Bildschirmgenerationen freigeschaltet. Bei jedem Speichervorgang erstellt
das Tool ein eigenes Backup namens savegame*.sav.<Zeitstempel>.bak.
Wenn die Savegame-Datei nur eine Kopie ist, muss die bearbeitete Datei
anschliessend bei geschlossenem Spiel zurueck an den verwendeten
Spielstand-Speicherort kopiert werden. Sonst laedt das Spiel alte Daten.

ANALYSE DES BEIGEFUEGTEN SPIELSTANDS
  13 verschiedene Handheld-Bildschirme vorhanden.
  Anfangszustand: Stufe 1 von 13 freigeschaltet.
  Stufe 10: Super AMOLED, 7,0 Zoll – Technologiestufe 10.
  Stufe 13: OLED, 8,0 Zoll – Technologiestufe 11 (hoechste Variante).

DATENSICHERHEIT
  Beim Bildschirm-Freischalten werden ausschliesslich die Bildschirmflags im
  Array hardware_UNLOCK und bei kuenftig datierten Bildschirmvarianten deren
  hardware_DATE_YEAR und hardware_DATE_MONTH angepasst. Die Datumsgrenze
  wird fuer ausgewaehlte Bildschirmgenerationen auf das Datum der ersten
  Generation vorgezogen, damit der Konsolenentwicklungs-Button nicht mehr
  durch einen spaeteren Erscheinungsmonat oder ein spaeteres Jahr gesperrt ist.
  Mitarbeiterdaten (inklusive characters_F), andere Hardwareeintraege,
  Forschungswerte und alle anderen Daten bleiben Byte fuer Byte unveraendert.
  Die vorhandene Mitarbeiterbearbeitung arbeitet weiter wie zuvor in ihrem
  eigenen Tab. Der beigefuegte Spielstand wurde nicht bearbeitet.

HINWEIS
  Die Savegame-Flags und Freigabedaten sind technisch verifizierbar.
  Ob der Spielcode weitere Voraussetzungen prueft, kann ohne Ingame-Test
  nicht abschliessend ausgeschlossen werden. Der Spielzeitpunkt bleibt
  unangetastet. Falls bisher bereits ein Flag gesetzt war, aber der Button
  aufgrund seines Datums nicht erschien, kann das neue Tool ihn reparieren.

OPTIONALER TEST
  Im entpackten Ordner ausfuehren: python -m unittest test_savegame.py

