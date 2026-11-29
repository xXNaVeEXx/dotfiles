# Lese-Aufträge (Erkundung) starten: Startfehler und Stille-Signal

Wann: Vor einem Plan sollen zwei oder mehr unabhängige Erkundungen parallel laufen, während ich selbst weiterarbeite (z. B. eine Anbieter-Probe).

## Start
1. Je Erkundung ein eigenständiger Brief: Repo-Pfad und Zweig, „nur lesen“, die bekannten Fakten (damit nichts doppelt gesucht wird), nummerierte Fragen, verlangte Form (Deutsch, exakte Pfade mit Zeilennummern), „nenne ausdrücklich, was du nicht gefunden hast“, „keine Geheimniswerte ausgeben“.
2. Vor dem Brief eine billige Zählung selbst fahren (`rg -il '<begriffe>'`, nach App gruppiert) und die Schwerpunkte in den Brief schreiben. Grund: Der Erkunder verbraucht sonst seine ersten Schritte für dieselbe Zählung und verwechselt ähnlich benannte Bereiche.
3. Die Aufträge in EINEM Aufrufblock starten und in derselben Zeit die eigene, unabhängige Arbeit tun.

## Startfehler eines Hintergrund-Auftrags
- Endet ein Auftrag sofort (Laufzeit im Millisekundenbereich, Exit ≠ 0), hat er nichts gelesen: einmal das Log ansehen (`bg_logs` mit kleinem `maxBytes`), dann denselben Brief über den anderen Startweg neu starten (`subagents_enable`, danach `subagent({workflow:"parallel", args:{tasks:[{agent:"scout", task}, …]}, async:true, cwd})`).
- Wurden mehrere Aufträge auf demselben Weg gestartet, den Geschwister-Auftrag gleich mit EINEM `bg_status` prüfen und mit neu starten, statt auf seine Fehlermeldung zu warten. Grund: Ein Startfehler trifft alle Aufträge desselben Wegs, und jede Minute Warten verschiebt den Plan.
- Dem Nutzer in einem Satz sagen, dass der erste Start nichts geliefert hat und was jetzt läuft; eine später eintreffende Fehlermeldung des alten Auftrags nur kurz einordnen.

## Stille-Signal („no observed activity for 60s“)
Erst ansehen, dann entscheiden — ohne zu lenken:
`D=/tmp/pi-subagents-uid-$(id -u)/async-subagent-runs/<runId>; ls -la --time-style=+%T $D; date +%T; tail -c 600 $D/output-0.log; tail -n 3 $D/events.jsonl | cut -c1-400`
- `output-0.log` gewachsen und letztes Ereignis `message_start`/`turn_start`: Der Erkunder wartet nach einem großen Leseschritt auf die Modellantwort. Nicht eingreifen. Grund: Ein Steer wird ohnehin erst nach dem laufenden Schritt gelesen und kostet nur einen Zusatz-Turn.
- Nichts geschrieben seit dem Start oder ein offener Werkzeugaufruf seit Minuten: Regeln aus `references/worker-wache-und-signale.md` (Abschnitt Aufmerksamkeitssignale).
