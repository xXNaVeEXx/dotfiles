# Einbau rot wegen fremdem Integrationsfehler: warten, selbsttätig neu starten

Ergänzt references/claude-woche-grenze-nur-glm.md (Abschnitte zu `integ`, Wächter, Herzschlag).

- Endet ein `wpq.py integ` rot (`WPQ_EXIT=1` am Ende von `logs/bg-integ-<wp>.out`) und der rote Schritt liegt in einem
  Baustein, den das Paket nicht berührt (Bau-Fehler im gemeinsamen Testkit/Workspace, den ein anderes, schon
  eingebautes Paket des Integrationsbranches verursacht): nicht nacharbeiten, keine fremden Dateien anfassen (Konflikt mit
  dem Fix der besitzenden Spur). Queue-Zelle `geprüft ok; wartet auf Integrationsfix <baustein> (<Spur>)`, Journalzeile;
  eine bestandene Prüfung bleibt gültig und wird nicht wiederholt. Die Zelle steht nach dem Fehlschlag auf `fehler check
  rot` – per `sed -i 's#^\(| <WP> |.*| \)fehler check rot |#\1<neuer Text> |#'` ersetzen und mit `grep` gegenlesen.
- Neustart nicht von Hand abwarten, sondern ein Wächter-Skript `$C/.warte-<fix>.sh` per `bg_run` (isAgent false,
  surviveReload true, Timeout ≥ 4 h): Schleife `git show HEAD:<Pfad der Fix-Datei> | grep -q <Marker>` im
  Integrationsbranch-Checkout (alle 60 s), danach warten, bis kein `wpq.py integ` mehr läuft
  (`while pgrep -af 'wpq.py integ' | grep -v pgrep; do sleep 20; done`), dann `CLAW_MEM=… LUMI_REMOTE_JOBS=… python3 wpq.py
  integ <WP>` im Vordergrund des Wächters und als letzte Zeile `echo WPQ_EXIT=$?`. Die Abschluss-Benachrichtigung weckt den
  Orchestrator; Marker = ein eindeutiges Stück der Fix-Änderung (Feature-Name in der Cargo.toml), nicht der Commit-Betreff.
- Skript-Datei und `bg_run` NIE im selben Tool-Block: beide Aufrufe laufen parallel, die Datei fehlt noch (Exit 127
  „No such file“). Erst schreiben, im nächsten Aufruf starten, danach per `pgrep -af <skriptname>` prüfen, dass genau eine
  Instanz läuft.
- Eigene Einbauten/Endläufe überwachen: spätestens 10 min nach dem Start und danach im Takt des Herzschlags
  `tail logs/bg-integ-<wp>.out` auf `WPQ_EXIT` lesen – ein roter Einbau bleibt sonst unbemerkt liegen, weil der abgekoppelte
  `setsid nohup`-Einbau sich nicht von selbst meldet und nur der Herzschlag (Zeitablauf) kommt.
- Ein Paket mit Modell-Spalte glm, das bei geschlossenem glm-Tor mit sonnet gebaut wird, bekommt vorab
  `sed -i 's#Dein Modell: <alt>#Dein Modell: anthropic/claude-sonnet-5-5#'` im Brief und eine `.pfade`-Kopie des
  Vorgängerpakets (Handbuch/i18n), bevor `wpq.py wt` + Worker laufen.
- Prüfer-Ergebnis aus `session.jsonl` ziehen: letzte Assistant-Nachricht, deren Text `REVIEW:` enthält (Inhalt ist
  Zeichenkette oder Liste von `{text}`-Teilen), nach `spuren/<Spur>/review-<wp>.md`; P2 bei `ok` als Merkposten, danach
  Einbau.
