# Einbau rot wegen fremdem Integrationsfehler: warten, selbsttätig neu starten

Ergänzt references/claude-woche-grenze-nur-glm.md (Abschnitte zu `integ`, Wächter, Herzschlag).

- Endet ein `wpq.py integ` rot (`WPQ_EXIT=1` am Ende von `logs/bg-integ-<wp>.out`) und der rote Schritt liegt in einem
  Baustein, den das Paket nicht berührt (Bau-Fehler im gemeinsamen Testkit/Workspace, den ein anderes, schon
  eingebautes Paket des Integrationsbranches verursacht): nicht nacharbeiten, keine fremden Dateien anfassen (Konflikt mit
  dem Fix der besitzenden Spur). Queue-Zelle `geprüft ok; wartet auf Integrationsfix <baustein> (<Spur>)`, Journalzeile;
  eine bestandene Prüfung bleibt gültig und wird nicht wiederholt. Die Zelle steht nach dem Fehlschlag auf `fehler check
  rot` – per `sed -i 's#^\(| <WP> |.*| \)fehler check rot |#\1<neuer Text> |#'` ersetzen und mit `grep` gegenlesen.
  Die Zelle ändert sich auch selbst (`integrieren`, wenn der nächste Lauf startet) – das sed-Ziel vorher mit `grep` lesen.
- Neustart nicht von Hand abwarten, sondern ein Wächter-Skript `$C/.warte-<fix>.sh` per `bg_run` (isAgent false,
  surviveReload true): Schleife `git show HEAD:<Pfad der Fix-Datei> | grep -q <Marker>` im
  Integrationsbranch-Checkout (alle 60 s), danach warten, bis kein `wpq.py integ` mehr läuft
  (`while pgrep -af 'wpq.py integ' | grep -v pgrep; do sleep 20; done`), dann den Einbau **abgekoppelt** starten
  (`setsid nohup bash $C/.start-<wp>-integ.sh > logs/bg-integ-<wp>.out 2>&1 < /dev/null &`) und das Wächter-Skript
  endet. NIE den Einbau im Vordergrund des Wächters laufen lassen: das bg_run-Zeitlimit (z. B. 4 h) tötet sonst den
  laufenden Einbau mitten im Endlauf (Exit 143, Merge-Stand bleibt) – das Limit gilt nur dem Warten. Die
  Abschluss-Benachrichtigung des Wächters weckt den Orchestrator; Marker = ein eindeutiges Stück der Fix-Änderung
  (Feature-Name in der Cargo.toml), nicht der Commit-Betreff.
  Der Wächter kann den Einbau starten, ohne dass die Benachrichtigung schon kam: bei jedem Herzschlag-Ende `wpq.py stand`
  lesen (`integ läuft (N min)`) und den Fix mit `git fetch` + `git show origin/<branch>:<datei> | grep -c <Marker>` prüfen.
- Skript-Datei und `bg_run` NIE im selben Tool-Block: beide Aufrufe laufen parallel, die Datei fehlt noch (Exit 127
  „No such file“). Erst schreiben, im nächsten Aufruf starten, danach per `pgrep -af <skriptname>` prüfen, dass genau eine
  Instanz läuft.
- Eigene Einbauten/Endläufe überwachen: spätestens 10 min nach dem Start und danach im Takt des Herzschlags
  `tail logs/bg-integ-<wp>.out` auf `WPQ_EXIT` lesen – ein roter Einbau bleibt sonst unbemerkt liegen, weil der abgekoppelte
  `setsid nohup`-Einbau sich nicht von selbst meldet und nur der Herzschlag (Zeitablauf) kommt. Vorsicht: die Datei kann
  vom ALTEN Lauf stammen (Zeitstempel/`WPQ_INTEG … pid=` prüfen), solange der neue Lauf noch in einem anderen Log schreibt.
  Bei rotem Ausgang IMMER erst den roten Schritt lesen (`grep -nE '^STEP .*EXIT=[1-9]' logs/wpq-check-<wp>.log`):
  `EXIT=255` (nextest/clippy/ui) ohne Testnamen = Verbindungsverlust des Bauhosts oder Speicher-Notbremse der Wache, kein
  Testfehler → Einbau abgekoppelt neu starten (mit `TMPDIR` auf Platte), nichts nacharbeiten; `EXIT=100` mit
  `FAIL`-Zeilen = echter Fehler.
- Wiederholte 255-Läufe (Speicherdruck anderer Projekte) nicht von Hand nachstarten, sondern EIN Schleifen-Skript
  `$C/.start-<wp>-loop.sh` (abgekoppelt, `setsid nohup`): bis zu 4 Durchgänge; je Durchgang warten, bis kein `wpq.py
  integ` mehr läuft (auch fremde Spur – Einbau-Wechselregel), ab Durchgang 2 `TMPDIR=… wpq.py integ <WP>` mit Ausgabe nach
  `logs/bg-integ-<wp>.out` + `WPQ_EXIT=$?` anhängen; Ende bei `WPQ_EXIT=0` oder sobald im `STEP … EXIT=`-Log ein Schritt
  mit Code ≠ 255 rot ist (echter Fehler → Skript meldet, der Orchestrator entscheidet); je Durchgang eine Zeile nach
  `logs/<wp>-loop.log`. Hat der Leitstand die Wiederholungen begrenzt („nur einmal“) und später aufgehoben, die
  aktuelle Weisung im Journal quittieren. Ein „Speicher-Tor: warte“ im Bau-Log ist ein Warten auf Swap, kein Hänger.
- Ein freier Claude-Platz der eigenen Spur wird trotz Einbau-/Check-Stau genutzt (Leitstand-Weisung): Worker bauen Code,
  ihre Tests reihen sich am Einzelplatz selbst ein. Ablauf: `wpq.py next` → `wpq.py wt <WP>` (eigener Tool-Block) →
  Worker per `subagent` (Modell `…:high`, `options.timeoutMs`) → sofort `wpq.py status <WP> "läuft <Kennung> opus"` →
  Journalzeile. Die von `next` genannte `acp_delegate`-Formel ist nur die Vorlage für Auftragstext, Modell und cwd.
- Ein Paket mit Modell-Spalte glm, das bei geschlossenem glm-Tor mit sonnet gebaut wird, bekommt vorab
  `sed -i 's#Dein Modell: <alt>#Dein Modell: anthropic/claude-sonnet-5-5#'` im Brief und eine `.pfade`-Kopie des
  Vorgängerpakets (Handbuch/i18n), bevor `wpq.py wt` + Worker laufen.
- Prüfer-Ergebnis aus `session.jsonl` ziehen: letzte Assistant-Nachricht, deren Text `REVIEW:` enthält (Inhalt ist
  Zeichenkette oder Liste von `{text}`-Teilen), nach `spuren/<Spur>/review-<wp>.md`; P2 bei `ok` als Merkposten, danach
  Einbau.
- Fehlt einem Paket der Anschluss an einen geteilten Hotspot (z. B. `mod.rs` einer CLI-Bereichsgruppe, in die jedes
  Paket seine Gruppe einhängt): Supervisor-Anfrage des Workers mit Option A beantworten (Zusatzfreigabe), sobald der
  Besitzer-Check zeigt, dass kein anderes OFFENES Paket die Datei anfasst: `.pfade` um die Datei + Ordner ergänzen,
  nur die Anschlusszeile im Muster der Nachbargruppe (`#[path = "<gruppe>/mod.rs"] pub mod <gruppe>;`), Folgepakete der
  Gruppe hängen ihre Module in `<gruppe>/mod.rs` ein, nicht im Hotspot (Merkposten); Journalzeile „Eigenentscheidung, an
  L0 zur Kenntnis“. Die Antwort per `subagent_supervisor reply` – spätere „wartet auf Supervisor“-Meldungen sind dann
  überholt und brauchen kein Steer.
- Ist ein Remote-Bauhost offline (nextest `EXIT=255`, „server … not responding“): das ist Verbindungsverlust, kein
  Testfehler und keine Hostlast – nie nacharbeiten, den Schritt nach Rückkehr bzw. auf dem Ausweichrechner wiederholen.
  Dort läuft nur EIN Bau zugleich (`rb.sh` wartet selbst); keine weiteren vollen Endläufe dazustellen, solange eigene
  warten, Einbauten und Endläufe der Reihe nach, keinen laufenden abbrechen. Worker bauen/prüfen trotzdem weiter
  (Claude-Plätze unberührt).
- RAM-Notbremse (Swap ≥ 85 %, `/tmp` ist tmpfs und > 90 % voll): `df /tmp` + `free -m` vor jedem schweren Start lesen;
  solange `/tmp` > 90 % steht, keinen zweiten schweren Schritt neben einen laufenden Bau stellen (auch keinen Check, der
  nur auf den Bauplatz wartet – er belegt Speicher und wird von der Wache mitgezählt), nichts Großes nach `/tmp`
  (`TMPDIR=$C/tmpdir` auf Platte). Ein eigenes, nur wartendes Skript beenden: erst `pstree -p <pid>` lesen, dann gezielt
  `kill <pid>` auf die Prozesskette; `pkill -f <muster>` NIE mit dem Muster in der eigenen Befehlszeile (tötet den
  eigenen Tool-Aufruf, Exit 143, und die Folgezeilen laufen nicht – Journalzeile danach prüfen).
- Worker läuft ins Zeitlimit (`Subagent timed out after 14400000ms`), Arbeit aber committed: Worktree-Stand lesen
  (`git status -sb`, `git log`, Bericht-Schlusszeile `ERGEBNIS:`), `wpq.py abnahme <WP>`, Queue-Zelle `teilweise/…`,
  danach die Checks abgekoppelt und der Reihe nach (Skript mit `check A; check B`), nicht als eigener Worker-Neustart.
  Ein alter roter Check-Log bezieht sich auf den Stand VOR den späteren Commits (`WPQ_HEAD` im Log mit `git log` vergleichen).
- Watchdog „90 min kein Fortschritt“: zuerst belegen statt eingreifen (`pgrep -af 'wpq.py (integ|check)'`, `ps -o etime`,
  Log-Zeitstempel, Journal der anderen Spur) – oft nur lange Endläufe mehrerer Spuren hintereinander; Blocker + nächster
  Schritt als eine Journalzeile, sonst nichts.
