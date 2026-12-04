# Endläufe in der Warteschlange: Remote-Abbruch 255, Wartekette, Basis nachziehen

Gilt für eine Spur, deren Endläufe (`wpq.py check`) und Einbauten (`wpq.py integ`) hinter fremden Läufen anderer Spuren
anstehen und auf einem gemeinsamen Ausweich-/Build-Rechner mit Einzelplatz laufen.

## Roter Endlauf: erst Ursache trennen
- Steht im Schritt-Log nur `RB_EXIT=255` (Test-Schritt Minuten nach `Compiling …`, keine `FAIL`-/`TIMEOUT`-Zeile), ist das
  kein Testfehler: auf dem Build-Host wurde der Scope per SIGKILL beendet (Speicherdeckel, fremde Last, Verbindungsabbruch).
  Beleg: `ssh <host> journalctl --since <Zeit> --no-pager | grep -iE "oom|Killed unit"`. Nichts am Paket ändern, den
  Endlauf unverändert wiederholen (bei Speicherdeckel `CLAW_MEM=9G LUMI_REMOTE_JOBS=1`).
- Rot nur in einem Zeit-/Übergabe-Test, den das Paket nicht berührt: prüfen, ob dessen Fix in `feat` liegt, aber nicht im
  Paket-Worktree (`git merge-base --is-ancestor <fix> HEAD`). Dann `feat` in den Worktree mergen und neu fahren, nicht den
  Test anfassen.

## Wiederholung als Wartekette starten
- Startskript je Versuch neu benennen (`.start-check-<WP>-<v>.sh`) und NIE im selben Tool-Block anlegen und per
  `bg_run bash <skript>` starten (Exit 127: Datei noch nicht da).
- Wartebedingung auf eigene/echte Läufe beziehen, nicht auf Logdateien, die erst später entstehen:
  `while pgrep -f "wpq.py integ" >/dev/null || pgrep -f "wpq.py check LC-WP-<ANDERES-EIGENES>" >/dev/null; do sleep 30; done`.
  Warten zwei eigene Endläufe aufeinander, beide Skripte gegenseitig auf `pgrep -f "start-check-<anderer>"` stützen und das
  zweite mit `sleep 120–200` vorweg starten, damit der erste die Sperre zuerst bekommt. Grund: Beide Ketten starten sonst im
  selben Moment und verdrängen sich auf dem Einzelplatz; ein Wartelauf auf eine nicht existierende Logdatei läuft ewig.
- Einen veralteten Wartelauf (Bedingung zeigt auf ein überholtes Log) per `bg_kill` beenden und mit korrigiertem Skript neu
  starten; die Benachrichtigung „killed“ danach ist erwartet.
- Einzelplatz-Wartezeiten von 2–5 min je Schritt (`RB_LOKAL … Einzelplatz nach N s`) und stundenlang hängende fremde `integ`
  (`flock` im Prozessbaum, `ps -o etime`) sind Warteschlange, kein Hänger der eigenen Spur: nicht eingreifen, Blocker im
  Journal vermerken (Watchdog „kein Fortschritt“ gezielt mit Ursache beantworten).

## Einbau vorbereiten
- Ist ein Endlauf grün, das Einbau-Skript (`.start-integ-<WP>.sh`: `while pgrep -f "wpq.py integ"`, dann
  `TMPDIR=$PWD/tmpdir CLAW_MEM=7G LUMI_REMOTE_JOBS=2 python3 wpq.py integ <WP> > logs/bg-integ-<wp>.out`, danach
  `echo "WPQ_EXIT=$? …" >> …`) in einem eigenen Tool-Block anlegen, im nächsten per `bg_run timeoutSeconds:20000` starten;
  `bg_run`-Zeitlimit ≥ 20000 s, sonst beendet es Runde 3+ der Integration mitten im Lauf.
