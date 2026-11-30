# Fix-Prüfung nach Nacharbeit und der eine Claude-Platz je Spur

## Claude-Platz-Regel
- Weist der Leitstand „je Spur EIN anthropic-Platz“ zu, heißt das genau einen, nicht null: Steht dein Zähler auf 0 (`claude-laeufe.py`), starte sofort einen Lauf – zuerst wartende Prüfung/Nacharbeit (Fix-Diff-Prüfung), erst danach ein neues Bau-Paket nach `wpq.py next`. Zeigt `next` nur wartende Pakete (Abhängigkeiten offen), ist die Fix-Prüfung der einzige sinnvolle Lauf. Quittung als Journalzeile mit Run-Id, danach keinen zweiten Lauf.

## Fix-Diff-Prüfung (Prüfer ≠ Bauer)
1. Auftragsdatei `review-auftrag/<WP>-fix.md` nach Muster der vorherigen: Worktree, Diff-Spanne, Bericht, Pfad der ersten Prüfung, JEDEN früheren P1 einzeln mit Datei:Zeile als „behoben / nur dokumentiert / offen“ abfragen, letzte Zeile `REVIEW: ok|Mängel`.
2. Reviewer-Agenten haben kein bash/git: Eine `git diff A..B`-Spanne kann er nicht abrufen. Er prüft den Dateistand und schließt Herkunft aus Code + Bericht – im Auftrag nicht auf git-Befehle bauen, sondern Dateien/Funktionen nennen.
3. Antwort aus `<run>/run-0/session.jsonl` ziehen (vorletzte Assistenten-Textnachricht; die letzte ist nur der Lernpass-Satz), als `review-<wp>-fix.md` ablegen.
4. `REVIEW: ok` mit P2 → P2 als Abschnitt „Fix-Prüfung – verbleibende P2 (Anschluss, nicht blockierend)“ in den Paketbericht schreiben (vor die `ERGEBNIS:`-Zeile), committen, `wpq.py abnahme` neu fahren; Endlauf ist nur nötig, wenn Code geändert wurde.
5. Mängel, die klein sind (Validierung, Reihenfolge, Zeitfenster-Dokumentation), selbst beheben statt Nacharbeit-Worker (z. B. wenn der Worker am Anbieter-Limit endete) – mit Test, der den Fehlerfall abdeckt, und Bericht-Abschnitt „Nacharbeit N“ inkl. bekannter Grenzen. Danach laufenden Endlauf auf altem HEAD per PID-Liste (`pgrep -af`, `kill <pids>`) beenden – `pkill -f` mit dem Muster in der eigenen Befehlszeile tötet die eigene Shell (Exit 143) – und Endlauf neu starten.
