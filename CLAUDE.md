# Arbeitsregeln für Claude Code in diesem Repo

Sprache: Code, Kommentare, Doku, ADRs und Issues auf Englisch. Mit Linard Deutsch.

## Fertig heisst: kommt beim Empfänger an
- Bevor du etwas als erledigt meldest, prüfe es vom Empfänger aus, nicht nur deine
  eigene Ausgabe: Zeigt der Link, den jemand bekommt, wirklich die Datei? Liegt eine
  Eingabedatei dort, wo das Skript sie sucht? Funktioniert der Weg, den Linard
  tatsächlich geht (z. B. beide STLs in den Slicer ziehen statt das 3MF öffnen)?
- Muss noch etwas passieren, damit ein Ergebnis funktioniert (mergen, herunterladen,
  neu starten, kopieren), steht das in der ersten Zeile deines Berichts. Kannst du es
  selbst erledigen, erledige es.

## Git
- Wenn Linard sagt, etwas soll ins Git bzw. auf GitHub: Es muss am Ende auf `main`
  live sein. Branch und Pull Request sind in Ordnung, aber nach grüner CI mergen,
  nicht offen liegen lassen. Danach auf GitHub prüfen, dass die Dateien auf `main`
  sichtbar sind.
- Druckdateien in `tiles/` nur nach bestandener Prüfung (`make publish`,
  `scripts/check_tiles.py`, `scripts/check_3mf.py`).

## Druckdateien
- Jede 3MF trägt den Drucker im Dateinamen: `<name>_bambu_x2d.3mf`,
  `<name>_anycubic_kobra_s1.3mf` (ADR 0012). Ein neuer Drucker kommt in `PRINTERS`
  in `scripts/make_3mf.py` und in `EXPECTED` in `scripts/check_3mf.py`.
- Platte und Linie liegen auf dem 0,2-mm-Schichtraster (ADR 0009, 0011). Jede Änderung
  an Höhen gegen die Schichthöhe prüfen.

## Bericht
- Jeder Auftrag endet mit einem Bericht an Linard. Speichere ihn zusätzlich als Datei
  im Ordner `Claude outputs/` (Name mit Datum und Thema), damit Claude im Chat ihn
  selbst lesen kann. Der Ordner wird nicht committet.
