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
- Kündigt der Leitstand die Grenze vorher an („Claude-Woche 76 %, Grenze zwischen 01:45 und 03:30“): kein neues Claude-BAU-Paket
  mehr starten (es fiele mitten im Lauf in die Pause); der Claude-Platz gehört den Prüfungen (zuerst Fix-Diff-Prüfung mit allen
  P1 einzeln, dann Prüfung fertig gebauter glm-Pakete).
- Hebt der Leitstand diese Ansage später auf (Verbrauch stieg kaum): leerer Claude-Platz und keine Prüfung startbereit →
  EIN Claude-Bau-Paket; fällige Prüfungen starten ZUSÄTZLICH (höchstens 2 anthropic-Läufe über alle Spuren, RAM avail > 6 GB),
  Prüfungen vor einem zweiten Bau. `wpq.py next` bietet das nächste Paket unabhängig vom Modell-Platz an (oft glm) – für den
  leeren Claude-Platz das erste offene Paket der Spalte sonnet/opus ohne offene Abhängigkeit selbst wählen, `wpq.py wt <WP>`
  anlegen, Worker mit dem Spalten-Modell starten, Zelle sofort „läuft <Kennung> <modell>“, Journalquittung.
- Zahlen für Berichte und Quittungen aus `wpq.py stand` und den Queue-Zellen nehmen, nicht aus dem Gedächtnis hochzählen
  (der Leitstand prüft gegen die Queue; ein eben eingebautes Paket erscheint dort erst nach dem Endlauf).

## Check nur wegen eines mechanischen Lint-Funds rot
- Rote Schritt-Zeile lesen (`grep '^STEP' logs/bg-…out`), dann das Schritt-Log OHNE Rauschzeilen (Warnungen über gelöschte
  Inkrementaldateien auf Remote-Spiegeln): `grep -vE 'file-system error deleting' <log> | grep -E '^error|-->|could not'`.
- Besteht der Fund nur aus `clippy::collapsible_if` (Edition 2024): verschachteltes `if let … { if … { … } }` zu einer
  let-Kette `if let … && …` zusammenziehen (auch bei `else if let`); der Fix ist rein mechanisch, kein Prüf-Umlauf nötig.
  Als eigener Commit im Worktree (`fix(claw): <WP> clippy collapsible_if`), Journalzeile mit Datei:Zeile der Funde.
- Nur der Windows-Schritt rot mit „unused import“: Test-Modul hat unix-only-Tests (`#[cfg(unix)]`), der Import wird nur dort
  genutzt → `#[cfg(unix)]` auch an den Import. Unix-only-Testdatei ganz hinter `#[cfg(all(test, unix))] mod …;` hängen.
- Genau ein nextest-Test rot, Panik „left: "" right: <Meldung>“ in einem Test des EIGENEN Pakets, der ein Ereignis direkt nach
  einem Endsignal liest: Rennen zwischen zwei Kanälen (Endsignal kann vor der Nachricht eintreffen). Im Test auf die Meldung
  warten (Polling-Helfer mit Frist) statt sofort zu lesen, im Bericht als beobachtetes Rennen vermerken; Nachlauf nur
  `{'nextest','windows'}`.
- Nicht den ganzen Check (nextest dauert Stunden) wiederholen: nur die betroffenen Schritte nachfahren, abgekoppelt hinter den
  laufenden Checks (`while pgrep -f '<anderes start-skript>'; do sleep 30; done`) mit
  `python3 - <<'PY'` → `import wpq, pathlib; o=wpq.Out(pathlib.Path('logs/….log')); rc=wpq.run_check('<WP>', o, {'cargo-check','clippy'})`
  (`run_check(wid, out, only=set_von_Schrittnamen)`; es gibt keinen CLI-Schalter dafür; `Out` verlangt ein `Path`, keinen
  String). Der Einbau (`integ`) fährt ohnehin den vollen Endlauf; die Zelle nennt „grün bis auf <Schritt>, behoben HEAD
  <sha>, Nachlauf läuft“. Einbau-Skript davor mit Marker-Prüfung (`grep -q 'WPQ_CHECK_…_EXIT=0' <log> || exit 9`), damit kein
  Einbau bei rotem Nachlauf startet. Hat ein Teil-Check dabei ein einzelnes UI-/Vitest-Zeitlimit oder einen Zeit-/Index-Test
  in einer FREMDEN Datei (nicht im Diff des Pakets), ist es Lastflake: nur die betroffenen Schritte (`{'ui'}` bzw.
  `{'nextest','clippy'}`) wiederholen, nicht neu bauen.
- Rot im Einbau-Endlauf (`integ`: „Runde 1: Endlauf voll … ROT“) heißt: Merge ist schon im Integrationszweig-Arbeitsstand, der
  Fehler gehört dem Paket. Schritt-Log lesen, im Paket-Worktree beheben, `abnahme`, Einbau-Skript neu starten (wartet auf das
  vorige Skript per `pgrep`).
- `RB_WAIT Slot … belegt` im Schritt-Log gefolgt von `EXIT=143` nach ~30 min = Wartegrenze auf einen freien Bau-Platz,
  kein Codefehler (wie 255 bei Verbindungsverlust): das Start-Skript unverändert neu starten (`sed` auf neuen Log-Namen).
- Mehrere Checks derselben Spur nie parallel auf den Build-Host: ein Start-Skript je Check, jedes wartet auf das vorige
  (`TMPDIR=$C/tmpdir`, `CLAW_MEM=7G LUMI_REMOTE_JOBS=2`).
- `wpq.py check|integ <WP> --help` führt den Befehl AUS (Hilfe wird nicht ausgewertet) – nie `--help` an wpq-Unterbefehle hängen.
- Start-Skript und `bg_run` darauf nie im selben Tool-Block anlegen/starten (Exit 127: Datei existiert beim Start noch nicht);
  ebenso Prüfauftrag-Datei und `cat >`-Heredoc nicht im selben Block mit einem davon abhängigen Aufruf in falschem Verzeichnis
  (relativen Pfad prüfen: `spuren/<Spur>/review-auftrag/…`, nicht `review-auftrag/…`).
- Queue-Zelle mit `sed '<Nr>s…'` setzen ist fragil (Zeilennummern wandern): per python über die Zeile `| <WP-ID> |` ersetzen.

## Prüfer-Ergebnis lesen und Nacharbeit einleiten
- Der Prüfer-Lauf meldet im Benachrichtigungstext oft nur die letzte Zeile (z. B. eine Gedächtnis-Floskel „Nothing to save.“),
  nicht seinen Befund. Volltext aus der Session-Datei holen:
  `jq -r 'select(.type=="message" and .message.role=="assistant") | .message.content[]? | select(.type=="text") | .text' <…/<runId>/run-0/session.jsonl> | grep -nE 'REVIEW:|\[P[12]\]'`
  (Pfad steht in der Meldung; ohne jq: python3 über die JSONL-Zeilen, letzte Assistenten-Nachricht mit `REVIEW:`; den Anfang
  ab dem ersten `[P1]` ebenfalls lesen, nicht nur das Ende). Erst danach Urteil `ok|Mängel` in Queue/Journal tragen.
- `REVIEW: Mängel` mit P1 (Sicherheit) → Nacharbeit-Brief `nacharbeit/<WP>.md` (P1 zuerst mit kleinstem sicheren Weg und
  Begründungspflicht, P2 danach, Bericht/Status ehrlich anpassen, Schlusszeile `ERGEBNIS: fertig|teilweise`, Check bis grün,
  `abnahme`), Worker mit demselben Modell wie der Bau; Zelle „REVIEW: Mängel (…); läuft <Kennung> <modell>“.
  Danach Nachprüfung nur des Fix-Diffs (Prüfauftrag `<WP>-fix.md`, Diff `alterHEAD..neuerHEAD`, jeden P1 einzeln belegen
  lassen) durch ein Claude-Modell (andere Familie als der Bauer); Einbau erst bei Prüfurteil `ok` UND grünem Endlauf – beides
  getrennt in der Zelle führen.
- Sind die Mängel klein und rein dokumentarisch/mechanisch (cfg-Gate, ehrlicher Bericht, Testaufbau≠Bestand benennen), selbst
  beheben (ein Commit, `abnahme`) statt Worker zu starten; Fix-Diff-Prüfer danach trotzdem, seine P2 ebenfalls selbst beheben.
- Der Prüfer zählt nicht als Worker und darf schon PARALLEL zum laufenden/wartenden Endlauf starten, sobald `abnahme` OK und
  der Claude-Platz frei ist. Ergibt er `Mängel`, das Endlauf-Skript sofort per `bg_kill` stoppen (alter HEAD, nach der
  Nacharbeit wertlos; wartende Skripte, die per `pgrep` darauf warten, laufen dann weiter) und Prüfung+Check nach dem Fix neu.
  Sind schon 2 Worker aktiv, wartet die Nacharbeit auf einen freien Platz (Brief vorher schreiben; Zelle „Start wartet auf
  Worker-Platz“).
- Ein Nacharbeit-Worker, der am Commit-Hook scheitert („Commit subject ≤72 Zeichen“, „Conventional Commits“), korrigiert das
  selbst; nicht eingreifen.
- Typische P1-Funde bei glm-gebauten Paketen (als Prüffragen in Aufträge übernehmen): ungeprüfte Dauer-/Zeitarithmetik auf
  RPC-Eingaben (`checked_mul`/`checked_add`), eingecheckte ts-rs-Typen ≠ Rust-DTOs (Export neu fahren und einchecken),
  Hintergrundschleife startet erst beim ersten RPC statt beim Gateway-Start, Standardaktion ohne Produktionsaufrufer
  (Erfolg ohne Agent-Turn), `sh -c` mit Nutzerstring ohne Längendeckel/Freigabe, Test oder Modul nicht in den `mod`-Baum
  eingehängt (toter Code als Beleg zitiert), unix-only-Testcode ohne `cfg(unix)`, Bericht gibt Testaufbau (Fake-Uhr,
  nachgebaute Zustände) als Bestandsverhalten aus.
- Merge-Konflikt beim Einbau in einer GENERIERTEN Datei (z. B. `docs/manual/handbuch.html`): nie von Hand mischen, den
  Generator (`node tools/manual-gen.mjs`) auf dem gemergten Stand neu laufen lassen, `--check` prüfen, Merge-Commit, Einbau
  neu abgekoppelt starten.
- Prüfer-Befunde, die kein Blocker sind (P2), sofort mit Datei:Zeile in den Merkposten-Sammler schreiben, nicht in Nacharbeit.
- Fragt ein Worker per Supervisor-Anfrage nach Zusatzpfad (erzeugte Datei wie `docs/manual/handbuch.html`, die ui-Tests
  verlangen): wenn die Entscheidungsliste es für Pakete mit Handbuch-Fragment ohnehin erlaubt, `vorgaben/<WP>.pfade` nach
  dem Muster eines früheren Pakets anlegen, per `subagent_supervisor reply` antworten (Diff nur eigenes Fragment, Abweichung
  im Bericht) und eine Journalzeile schreiben.
- Einbau (`wpq.py integ`) lehnt einen Bericht mit Schlusszeile `ERGEBNIS: teilweise` ab (Meldung „MANGEL Bericht“; Prüfung
  an `startswith("ERGEBNIS: fertig")`). Ist das Paket selbst vollständig und fehlt nur ein Anschluss an Dateien eines anderen
  Pakets, Schlusszeile auf `ERGEBNIS: fertig – … offen: <Anschluss>` setzen (ehrlich, im Bericht benannt), den Anschluss als
  Pflichtpunkt in den Brief des Pakets schreiben, das diese Dateien besitzt (+ Merkposten, Journal, Leitstand zur Kenntnis),
  dann `abnahme` und den Einbau neu abgekoppelt starten. Ist wirklich Funktion des eigenen Pakets offen, bleibt `teilweise`
  und es gibt Nacharbeit statt Einbau.
- Läuft ein Worker ins Zeitlimit, trotzdem Stand sichern: Worktree-Status/Log lesen, fehlende ERGEBNIS-Zeile im Bericht
  selbst nachtragen erst nach grünem Check, dann `abnahme`.
- Standard-Worker-Limit bei `subagent` ist 30 min – bei Nacharbeit/großen Paketen gleich `options:{timeoutMs:7200000}` mitgeben;
  ist ein Lauf mit uncommittetem Baum „timed out“, nicht neu starten, sondern `subagent({action:"resume", async:true, id,
  message, options:{timeoutMs:…}})` (`async` top-level, `timeoutMs` in options). `subagents_enable` einmal vor dem ersten
  `subagent`-Aufruf der Sitzung.
- Das Modell der Queue-Spalte ist verbindlich: Pakete nur damit starten, auch wenn `wpq.py next` ein Ersatzmodell anbietet
  (Ausnahme nur auf Leitstand-Ansage); ein mit abweichendem Modell gebautes Paket bekommt vor dem Einbau Pflicht-Prüfung durch
  das Spalten-Modell. Die „240 s bash offen“-Meldungen der Worker sind harmlos und werden nur quittiert.
