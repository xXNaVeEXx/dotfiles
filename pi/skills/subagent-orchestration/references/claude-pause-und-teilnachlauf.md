# Wochenkontingent-Pause und Teil-Nachlauf nach mechanischem Fix

## Pause ansagen lassen (Leitstand: „PAUSE, keine Modell-Läufe mehr“)
- Ab der Ansage: kein Worker, kein Prüfer, keine Nacharbeit, kein Resume – auch nicht „nur kurz“. Laufendes nie abbrechen;
  danach nur sichern (committen, `wpq.py abnahme`, Queue-Zelle mit genauem Stand).
- Ohne Modell erlaubt: abgekoppelte Endläufe (`check`) fertig gebauter Pakete – Ergebnis in die Zelle; Einbau nur mit
  Prüfurteil `ok`.
- Vorarbeit, die keine Modell-Läufe braucht und beim Wiederanlauf Zeit spart: Prüfaufträge (`review-auftrag/<WP>.md`) für alle
  fertig gebauten Pakete schon schreiben (Akzeptanz, Verdrahtung im Livebetrieb, Sicherheit, i18n/Handbuch, Berichtsehrlichkeit,
  Ausgabeformat `[P1]/[P2]` + `REVIEW: ok|Mängel`).
- Journalzeile „Pause, Stand: …“ mit (1) was noch zu Ende läuft, (2) Wiederanlauf-Reihenfolge: zuerst Prüfer der fertig
  gebauten Pakete, dann Einbau (einzeln, abgekoppelt), erst danach neue Bau-Pakete, (3) Herzschlag-Befehl.
- Herzschlag während der Pause: den alten per `bg_kill` beenden, EIN neuer `bg_run` mit
  `warte.sh <Spur> --quota anthropic --max <Sekunden bis Wiederanlauf>` und `timeoutSeconds = max + 600`; danach `pgrep -af
  'warte.sh <Spur>'` = genau 1. Keine kürzeren Takte. Endet er früher (`WARTE-ENDE fertig <runId>` = ein Lauf wurde fertig,
  `WARTE-ENDE frei anthropic` = Tor offen), Stand lesen, sichern bzw. Wiederanlauf, denselben Herzschlag neu starten.
  Die `bg_kill`-Bestätigung des alten Herzschlags kommt nachträglich als Meldung – nur kurz quittieren.

## Check nur wegen eines mechanischen Lint-Funds rot
- Rote Schritt-Zeile lesen (`grep '^STEP' logs/bg-…out`), dann das Schritt-Log OHNE Rauschzeilen (Warnungen über gelöschte
  Inkrementaldateien auf Remote-Spiegeln): `grep -vE 'file-system error deleting' <log> | grep -E '^error|-->|could not'`.
- Besteht der Fund nur aus `clippy::collapsible_if` (Edition 2024): verschachteltes `if let … { if … { … } }` zu einer
  let-Kette `if let … && …` zusammenziehen (auch bei `else if let`); der Fix ist rein mechanisch, kein Prüf-Umlauf nötig.
  Als eigener Commit im Worktree (`fix(claw): <WP> clippy collapsible_if`), Journalzeile mit Datei:Zeile der Funde.
- Nicht den ganzen Check (nextest dauert Stunden) wiederholen: nur die betroffenen Schritte nachfahren, abgekoppelt hinter den
  laufenden Checks (`while pgrep -f '<anderes start-skript>'; do sleep 30; done`) mit
  `python3 - <<'PY'` → `import wpq; o=wpq.Out('logs/….log'); rc=wpq.run_check('<WP>', o, {'cargo-check','clippy'})`
  (`run_check(wid, out, only=set_von_Schrittnamen)`; es gibt keinen CLI-Schalter dafür). Der Einbau (`integ`) fährt ohnehin den
  vollen Endlauf; die Zelle nennt „grün bis auf <Schritt>, behoben HEAD <sha>, Nachlauf läuft“.
- Mehrere Checks derselben Spur nie parallel auf den Build-Host: ein Start-Skript je Check, jedes wartet auf das vorige
  (`TMPDIR=$C/tmpdir`, `CLAW_MEM=7G LUMI_REMOTE_JOBS=2`).
