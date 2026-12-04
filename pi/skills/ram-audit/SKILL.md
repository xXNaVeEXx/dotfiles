---
name: ram-audit
description: "RAM-/Swap-Audit und Prozess-Aufräumen auf dem Linux-Desktop des Nutzers: Top-Verbraucher aggregiert identifizieren, killbare Prozesse sicher klassifizieren (Pi-Sessions/Proxys, Docker, Desktop), Swap-Altlasten behandeln. Use when the user asks what consumes the most RAM/memory, wants to free memory, asks which processes/programs to close or stop, mentions swap usage, or available RAM collapses while own build/test workers run in parallel (pause with SIGSTOP instead of kill, auto-resume, emergency brake, lock thresholds)."
---

# ram-audit

# RAM-Audit auf dem Linux-Desktop (dieser Nutzer)

Klasse: Analyse von RAM-/Swap-Verbrauch und sichere Empfehlung, was beendet werden kann.

## Procedure (in dieser Reihenfolge)

1. **Überblick:** `free -h` (verfügbar zählt, nicht frei) + `ps aux --sort=-%mem | head -25`.
2. **Aggregieren** (viele kleine Kindprozesse einzeln sind Rauschen):
   ```
   ps -eo rss,comm --no-headers | awk '{sum[$2]+=$1; n[$2]++} END {for (c in sum) printf "%8.0f MB %3d procs %s\n", sum[c]/1024, n[c], c}' | sort -rn | head -20
   ```
3. **Swap-Verbraucher pro Prozess** (RSS allein lügt bei Swap-Last):
   ```
   for f in /proc/[0-9]*/status; do pid=${f#/proc/}; pid=${pid%/status}; s=$(grep -m1 ^VmSwap: $f | awk '{print $2}'); [ "${s:-0}" -gt 51200 ] && echo "$((s/1024)) MB PID $pid $(grep -m1 ^Name: $f | awk '{print $2}')"; done | sort -rn
   ```
4. **Prozessbäume & Ports klären**, bevor irgendetwas als "überflüssig" gilt: `ps -o pid=,ppid=,etime=,rss= -p <pids>` und `ss -tlnp | grep <port>`. Kinder (Proxys, Webhelper) gehören zu einer Session — nie einzeln als Waisen deklarieren, solange der Parent lebt. Auch ein Proxy mit totem Parent (umgehängt an systemd) kann noch eine lebende Session bedienen: vorher `ss -tnp | grep :<port>` prüfen, welcher Prozess eine Verbindung hält.
5. **Empfehlung als Tabelle** mit RAM+Swap-Summe, Risiko und Restart-Kommando. Immer anbieten, es direkt auszuführen (Nutzer will proaktive Execution).

## Nach einem Absturz

- Wer wurde beendet und warum: `journalctl -b --since -2h | grep -iE 'oomd|oom killer|out of memory'` (bei Bedarf
  `--user`). systemd-oomd beendet bei hoher Swap-Belegung die ganze cgroup mit dem meisten Swap, z. B. einen
  tmux-Scope samt aller Kindprozesse; der Kernel-OOM-Killer beendet dagegen einzelne Prozesse.
- Danach die Verbraucher wie oben aggregieren und dem Nutzer nennen, welche Programme den Druck erzeugt haben.

## Kill-Regeln (mit Begründung)

- Desktop (plasmashell, kwin_wayland, Xwayland): nie killen — killt die Session.
- Docker: `docker stop <name>` statt kill — Daten bleiben, Restart per `docker start` trivial.
- Pi-Sessions des Nutzers: ohne ausdrücklichen Auftrag **nachfragen, welche aktiv sind** — der Nutzer arbeitet tagelang in Sessions. Bittet er selbst, nicht mehr benötigte Sitzungen zu schließen, selbst klassifizieren statt fragen:
  1. Zuordnung: `HERDR_PANE_ID` aus `/proc/<pid>/environ` je `pgrep -x pi`, dazu RSS + VmSwap; `PI_ACP_DELEGATE_DEPTH>0` = Worker einer Sitzung, gehört zu deren Pane.
  2. Je Pane `herdr agent get <pane>` (Status, Sitzungsdatei): Stunden seit letzter Änderung der Sitzungs-JSONL und letzte Assistant-Nachricht. Beendbar ist, was fertig berichtet hat und lange still ist; behalten, was auf eine Entscheidung des Nutzers wartet, einen Herzschlag/Worker hat oder von einem aktiven Watchdog-Timer betreut wird (`systemctl --user list-timers` + deren `watchdog.env` mit `PANE=`). Ein Watchdog, der fehlende Panes neu startet, würde die Sitzung sonst wiederbeleben.
  3. Vor dem Schließen Pane, cwd und Sitzungsdatei in eine Liste schreiben (Wiederaufnahme `cd <cwd> && pi --session <datei>`), dann `herdr agent prompt <pane> "/quit"`; eigene Orchestrator-Tabs danach mit `herdr tab close <tab>` schließen, Tabs des Nutzers stehen lassen.
- `/tmp` ist ein tmpfs und zählt als RAM; bei Speicherdruck wird sein Inhalt ausgelagert und füllt den Swap, ohne dass ein Prozess ihn zeigt. Ablauf siehe „Swap hoch, aber kein Prozess erklärt es“. Alte Delegate-Logs in `/tmp/acp-delegate` (`-mmin +4320`) löschen, fremde Arbeitsordner stehen lassen.
- Eigene Hintergrund-Tasks mit `bg_kill <taskId>` oder per PID aus der Task-Datei beenden, nie `pkill -f <skriptname>`: Das Muster trifft die eigene Shell, sobald der Name irgendwo in derselben Befehlszeile steht (auch als Pfad-Argument von sed/grep), und der Klammer-Trick `[x]yz` schützt nur, wenn der Klartext sonst nicht in der Zeile vorkommt. Beim Aufräumen Pi-Prozess UND seinen billion-context-Proxy zusammen killen (eigener Port 1878x; meist PPID-Kind, aber Proxys werden umgehängt oder geteilt → Zuordnung über `ss -tnp` und `BILI_PARENT_PID` in `/proc/<pid>/environ`). Apps, die pi-Pakete laden (Extension-Hosts), starten eigene Proxys — die gehören zur App, nicht zum pi des Nutzers.
- Sicher killbar: Steam, spectacle, Browser-Tabs, alte Dev-Server — alles, was on-demand neu startet.
- Swap bleibt nach Kills voller Altlasten (Kernel schreibt nicht zurück): aufräumen per Reboot oder `sudo swapoff -a && sudo swapon -a` (nur bei genug freiem RAM).

## Swap hoch, aber kein Prozess erklärt es (tmpfs als Verursacher)

1. Lücke messen: belegten Swap aus `free -m` gegen die Summe aller Prozesse halten
   (`awk '/^VmSwap/{s+=$2} END{printf "%d MB", s/1024}' /proc/[0-9]*/status`). Fehlen mehrere GB, liegt der Rest in
   ausgelagerten tmpfs-Dateien. `Shmem` in `/proc/meminfo` zeigt nur den Teil, der noch im RAM liegt, und wirkt darum
   harmlos klein.
2. tmpfs-Belegung: `df -h /tmp /dev/shm /run/user/$(id -u)`, dann `du -xsm /tmp/* | sort -rn | head -20` und nach
   Namensmuster gruppieren (Anzahl und MB je Muster wie `nix-shell.*`, `pi-*`). Viele kleine Ordner desselben Musters
   fallen in der Top-Liste nicht auf, summieren sich aber auf GB.
3. Vor dem Löschen einer Gruppe drei Dinge belegen: Altersverteilung (`find /tmp -maxdepth 1 -name '<muster>' -mmin +1440 | wc -l`),
   Inhalt (Stichprobe eines großen und eines neuen Ordners; typisch sind Test- und Compile-Caches wie `jest_rt`,
   `node-compile-cache`) und lebende Verweise: Ordnernamen aus `/proc/[0-9]*/environ` (TMPDIR der laufenden Shells) und
   aus `ls -l /proc/[0-9]*/cwd` sammeln, dazu `readlink /proc/<pid>/{exe,root}` und `/proc/<pid>/fd/*` (offene Dateien im Ordner). Die ganze Sammel-Gruppe in `{ … } 2>/dev/null` einschließen: Ein `2>/dev/null` an den einzelnen Befehlen reicht nicht, weil die Shell den Fehler einer unlesbaren Datei selbst meldet — sonst fluten hunderte „Permission denied“-Zeilen die Ausgabe und den Kontext.
4. Löschen: nur eigene Ordner (`-user`), älter als ein Tag, nicht in der Liste der lebenden Verweise, und in der
   Schleife per `case` auf das genaue Namensmuster prüfen, bevor `rm -rf -- "/tmp/$d"` läuft. Zusätzlich je Ordner `find "$d" -newermt '-1 day' -print -quit` leer verlangen: Der Änderungszeitpunkt des Ordners wandert nicht mit, wenn tiefer liegende Dateien geschrieben werden. Die Altersgrenze von einem
   Tag statt weniger Stunden schützt lange Builds und Testläufe anderer Sitzungen, deren Shell noch offen ist. Für wiederkehrende Testrunden in Nix-Schalen (Chrom-/Node-Zwischenspeicher unter `nix-shell.*`, je 5 bis 190 MB) genügt eine halbe Stunde, wenn kein Prozess den Ordner referenziert: Abgebrochene Runden räumen nicht auf, in einer Nacht füllen hunderte Ordner das tmpfs, und Bauten kleben am Speicherdeckel.
5. Wirkung messen (`df -h /tmp`, `free -m`): Der Swap fällt sofort um die gelöschte Menge, anders als nach dem Beenden
   von Prozessen.
6. Dem Nutzer berichten, auch wenn die Aufräumung nur Nebenschritt einer anderen Aufgabe war: was gelöscht wurde (Muster,
   Anzahl, GB, aus welchen Projekten der Inhalt stammte), was blieb, dass es nicht rückholbar ist, und die Messwerte davor
   und danach. Bei wiederkehrenden Runden (Orchestrator, Wächter) `df -h /tmp` in die Rundenprüfung aufnehmen, weil sich
   die Ordner innerhalb von Stunden wieder ansammeln. Deshalb das Aufräumen als transienten Zeitgeber fest einrichten
   (`systemd-run --user --on-calendar='*:2/15' <skript>`, nach einem Neustart des Benutzer-Dienstes neu anlegen); die
   Liste der Löschungen nur bei echten Löschungen ablegen, sonst erzeugt jeder leerlauf eine Datei.

## Akuter Engpass durch laufende Builds/Tests eigener Worker

Bei wenig verfügbarem RAM (unter ~2 GB) mit hoher Swap-Belegung ist sofortiges Handeln nötig, sonst beendet
systemd-oomd ganze Sitzungsbereiche (siehe „Nach einem Absturz“).
1. Verursacher zuordnen: `ps -eo pid,rss,etimes,args --sort=-rss | head` und je PID `readlink /proc/<pid>/cwd`. Daraus
   ergeben sich Spur bzw. Worktree. Typische Spitzen sind `next build` mit Worker-Prozessen und turbo-Läufe, die mehrere
   `tsc` parallel starten.
2. Anhalten statt abbrechen: Nur die schweren Kindprozesse (`tsc`, `next`) per `kill -STOP` anhalten, nicht den
   Sperr-Wrapper darüber. Grund: Der Wrapper druckt weiter seinen Herzschlag, deshalb beendet der Leerlauf-Wächter den
   Worker nicht, und nach `kill -CONT` läuft der Prozess ohne Verlust weiter. Angehaltene Prozesse wachsen nicht mehr,
   und ihre Seiten lagert der Kernel bevorzugt aus.
3. Automatisch fortsetzen: Ein bg_run-Job wartet, bis `MemAvailable` über einer Schwelle liegt (z. B. 6 GB), höchstens
   ~20 min, und schickt dann `kill -CONT`. Für die nächste halbe Stunde zusätzlich eine Notbremse als bg_run: Fällt der
   freie RAM unter ~700 MB, wird der größte Node-Prozess mit cwd im Worktree-Ordner angehalten; ab ~4 GB läuft er weiter.
4. Ursache beheben: RAM-Schwellen im Sperr-Wrapper gelten nur beim Start eines Laufs, Spitzen verschiedener Klassen
   (schwer/E2E plus mittel) überlagern sich danach. Deshalb die Start-Schwellen über die gemessenen Spitzen heben
   (z. B. schwer/E2E ≥ 6,5 GB, mittel ≥ 4 GB) und das Skript atomar ersetzen (`.new` schreiben, `bash -n`, `mv`).

## Speicher-Wache neben einem eigenen schweren Lauf

Für lange Bau- oder Testläufe, die in einem eigenen systemd-Scope mit `MemoryMax` laufen, eine Wache als zweiten
Hintergrund-Task starten, die unter der Schwelle von systemd-oomd (meist 90 % Swap) eingreift.
1. Vorher messen, wer den Swap hält: `memory.swap.current` je cgroup unter
   `/sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service/app.slice/*/`. Der eigene Lauf ist oft nur
   ein kleiner Teil; den größten Anteil hält der Terminal-Scope mit allen Agenten-Sitzungen, und genau den beendet
   oomd. Das dem Nutzer mit Zahlen sagen, denn nur er kann Sitzungen und Programme schließen.
2. Stufen mit Abstand zur oomd-Schwelle: ab etwa 82 % den Bau-Scope einfrieren (`systemctl --user freeze <scope>`,
   auftauen unter etwa 76 %), ab etwa 87 % den Scope beenden (`systemctl --user kill --signal=KILL <scope>`) und mit
   eigenem Exit-Code enden. Takt 5 s: Bei 15 s springt der Wert zwischen zwei Messungen über beide Stufen.
3. Die Wache erkennt „Lauf lebt noch“ nie mit bloßem `pgrep -f <muster>`, wenn das Muster als Argument in ihrer
   eigenen Befehlszeile steht: Sie trifft sich selbst, endet nie mit dem Lauf und beendet bei der Notbremse nur sich.
   Eigene Zeile ausfiltern (`pgrep -af "$m" | grep -v '<name der wache>' | awk '{print $1}'`) oder auf eine PID-Datei
   bzw. den Scope-Zustand prüfen. Nach dem Schreiben einmal mit einem Muster ohne Treffer proben: Die Wache muss
   sofort mit ihrer Ende-Zeile aufhören.
4. Nach einer Notbremse prüfen, was wirklich endete (Steuerprozess, verwaiste Kinder, entfernte Teilläufe), verwaiste
   Reste per PID beenden und nur die noch fehlenden Schritte einzeln nachfahren statt den ganzen Lauf zu wiederholen.
   Schlägt die Wache an, obwohl kein eigener Lauf aktiv ist, nichts Fremdes beenden: Verbraucher mit Zahlen melden und
   bis zur Entspannung keinen schweren Schritt starten.
5. Laufen Tests oder Builds im Bau-Scope um Größenordnungen zu langsam oder reißt dort eine zeitliche Frist: `memory.events`
   (`max`, `pgscan_direct`) und `memory.pressure` des Scopes lesen. Viele `max`-Treffer mit direkter Rückgewinnung heißen: Der Scope
   klebt am Speicherdeckel und jeder Schritt wartet auf freie Seiten – Deckel oder Parallelität senken statt Fristen erhöhen. Die Zähler
   gelten nur für den laufenden Scope (mit `--collect` angelegte Units beginnen neu), deshalb während eines verdächtigen Laufs mitloggen;
   nachträglich sind sie kein Beleg.

## Sessions entschlammen ohne Verlust

Langlaufende pi-Sessions blähen sich per Kontext auf. Pi-Sessions sind persistent: beenden und `pi --continue` (oder `pi --resume <id>`) — Verlauf liegt in `~/.pi/agent/sessions`, RSS fällt auf einen Bruchteil, Arbeit bleibt vollständig erhalten.
