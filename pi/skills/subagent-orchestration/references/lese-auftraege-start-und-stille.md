# Aufträge direkt starten (ohne Queue-Werkzeug): Lese-Aufträge, Bau, Prüfung, Stille-Signal

Wann: Der Leitstand startet Erkunder, Arbeiter oder Prüfer selbst über `subagent`, ohne Spur- oder Queue-Werkzeug — vor einem Plan (parallele Erkundungen) oder in einem kleinen Lauf mit wenigen Paketen.

## Lese-Aufträge starten
1. Je Erkundung ein eigenständiger Brief: Repo-Pfad und Zweig, „nur lesen“, die bekannten Fakten (damit nichts doppelt gesucht wird), nummerierte Fragen, verlangte Form (Deutsch, exakte Pfade mit Zeilennummern), „nenne ausdrücklich, was du nicht gefunden hast“, „keine Geheimniswerte ausgeben“.
2. Vor dem Brief eine billige Zählung selbst fahren (`rg -il '<begriffe>'`, nach App gruppiert) und die Schwerpunkte in den Brief schreiben. Grund: Der Erkunder verbraucht sonst seine ersten Schritte für dieselbe Zählung und verwechselt ähnlich benannte Bereiche.
3. Die Aufträge in EINEM Aufrufblock starten und in derselben Zeit die eigene, unabhängige Arbeit tun.

## Startfehler eines Hintergrund-Auftrags
- Endet ein Auftrag sofort (Laufzeit im Millisekundenbereich, Exit ≠ 0), hat er nichts gelesen: einmal das Log ansehen (`bg_logs` mit kleinem `maxBytes`), dann denselben Brief über den anderen Startweg neu starten (`subagents_enable`, danach `subagent({workflow:"parallel", args:{tasks:[{agent:"scout", task}, …]}, async:true, cwd})`).
- Wurden mehrere Aufträge auf demselben Weg gestartet, den Geschwister-Auftrag gleich mit EINEM `bg_status` prüfen und mit neu starten, statt auf seine Fehlermeldung zu warten. Grund: Ein Startfehler trifft alle Aufträge desselben Wegs, und jede Minute Warten verschiebt den Plan.
- Dem Nutzer in einem Satz sagen, dass der erste Start nichts geliefert hat und was jetzt läuft; eine später eintreffende Fehlermeldung des alten Auftrags nur kurz einordnen.

## Bau- und Prüfaufträge starten
1. Auftrag als Datei schreiben (fester Vertrag, erlaubte Pfade, Testliste, Berichtspfad, Schlusszeile `ERGEBNIS: …`); der Aufgabentext des Aufrufs nennt nur die Datei, den Arbeitsordner, die erlaubten Pfade und „kein Push“.
2. In jeden Bau-Brief: „Committe früh und in Schritten“ und „Warte nie per `sleep` auf einen eigenen Lauf; starte Prüfläufe im Vordergrund mit Ausgabe in eine Datei“. Grund: Ein Zeitlimit verliert sonst uncommittete Arbeit, und ein Arbeiter, der auf einen längst fertigen Lauf schläft, verschenkt Minuten seines Limits.
3. Aufruf IMMER mit `options:{timeoutMs}` (Brief-Zeit in Minuten × 60000; bewährt: Bau 90 Minuten, Prüfung 60 Minuten). Vor dem Absenden prüfen, dass das Feld im Aufruf steht. Grund: Ohne den Wert endet der Lauf nach 30 Minuten hart („Subagent timed out after 1800000ms“), meist mitten im Bau.
4. Run-Id sofort in die Queue-Zeile der Statusseite (`läuft <runId>`, Modell in der Modell-Spalte), Schritt auf „in Arbeit“, Journalzeile.

## Lauf endete am Zeitlimit
- Erst den Stand belegen: `git status --short`, `git log origin/<basis>..HEAD`, Ende von `output-0.log` im Laufordner. Ist Arbeit da, nicht neu starten.
- `subagent({action:"resume", id:<alte Run-Id>, message, options:{timeoutMs}})`; die Nachricht nennt den letzten Stand in einem Satz, „mach genau dort weiter, fang nichts neu an“ und nummerierte Restpunkte, als ersten „jetzigen Stand committen“. Resume liefert eine NEUE Run-Id: Queue-Zeile umstellen. Weitere Regeln: `references/worker-abschluss-resume-und-plaetze.md`.
- Dem Nutzer in zwei Sätzen: Zeitlimit, nichts verloren, mit welchem Limit fortgesetzt.

## Fertigmeldung eines Arbeiters abnehmen und weiterstarten
1. Bericht-Schlusszeile lesen; `git log origin/<basis>..HEAD`, `git diff --stat origin/<basis>..HEAD` auf Fremdpfade; das Test-Log auf Exit-Zeile und übersprungene Tests prüfen; notieren, welche Pflichtprüfung NICHT lief (z. B. Stilprüfung).
2. Im selben Zug zwei Läufe starten: einen unabhängigen Prüfer mit ANDEREM Modell auf den fertigen Arbeitsordner (ändert nichts, schreibt nur sein Gutachten, erste Zeile `URTEIL: freigegeben | freigegeben mit Auflagen | nicht freigegeben`, holt die ausgelassene Pflichtprüfung nach) und den nächsten Bau-Auftrag in eigenem Arbeitsordner, sofern dessen Vertrag feststeht. Grund: Die Prüfung liest fast nur; der nächste Bau wartet sonst eine ganze Prüfdauer umsonst.
3. Pull Request erst nach dem Urteil; Funde gehen als nummerierte Liste per Resume an den Erbauer.
4. Die Queue-Zeile des geprüften Pakets beginnt mit dem Status-Wort der Abnahme (`Prüfung <runId> – …`), damit die Seite „in Abnahme“ zählt.

## Stille- und Dauer-Signale
Erst ansehen, dann entscheiden — ohne zu lenken:
`D=/tmp/pi-subagents-uid-$(id -u)/async-subagent-runs/<runId>; ls -la --time-style=+%T $D; date +%T; tail -c 600 $D/output-0.log; tail -n 3 $D/events.jsonl | cut -c1-400`
- „no observed activity for 60s“, `output-0.log` gewachsen und letztes Ereignis `message_start`/`turn_start`: Der Lauf wartet nach einem großen Leseschritt auf die Modellantwort. Nicht eingreifen. Grund: Ein Steer wird ohnehin erst nach dem laufenden Schritt gelesen und kostet nur einen Zusatz-Turn.
- „tool 'bash' open for 240s“: zusätzlich `pgrep -af 'sleep|cargo|rustc|<arbeitsordner>'` und die Zeitstempel der Log-Dateien des Arbeiters ansehen. Läuft ein Bau, ist alles normal. Läuft nur ein selbst gesetztes `sleep N; grep … <log>` und endet das Log schon mit seiner Exit-Zeile, wartet der Arbeiter unnötig, kommt aber von selbst zurück: nicht eingreifen und dem Nutzer die Uhrzeit nennen, zu der es weitergeht. Grund: Ein Steer bricht einen laufenden bash-Aufruf nicht ab.
- Nichts geschrieben seit dem Start oder ein offener Werkzeugaufruf ohne zugehörigen Prozess: Regeln aus `references/worker-wache-und-signale.md` (Abschnitt Aufmerksamkeitssignale).
