---
name: ci-flake-triage
description: Einzeln rote CI-Tests (main rot, gleicher Stand im PR grün, sporadisch oder „flaky“) systematisch triagieren und ursächlich beheben — Baum-Gleichstand prüfen, Fehlhistorie der letzten roten Läufe per gh run view --log-failed durchsuchen, Job-Rerun nur als Bestätigung, Timeout-Stellen auf verlorene Signale (tokio watch send ohne Empfänger, notify ohne Wartenden) prüfen und einen deterministischen Regressionstest rot/grün beweisen. Use when a CI test fails intermittently, main CI turns red after a merge whose PR was green, or a test times out waiting for an event that should already have happened.
---

# ci-flake-triage

# CI-Flake-Triage

Ziel: Einen einzeln roten Test nicht nur neu anstoßen. Belegen, ob es Last oder ein echter Race ist, und Races ursächlich beheben.

## Ablauf
1. **Gleichstand prüfen:** `git diff --quiet <pr-head> <main-sha>`. Gleicher Baum, PR grün, main rot ⇒ nicht-deterministisch.
2. **Fehlerstelle holen:** `gh run view <id> --log-failed > f.log`. Farbcodes stehen dort als Literaltext (`^[[31;1m`), nicht als ESC-Zeichen. Vor dem grep `sed -E 's/\^\[\[[0-9;]*m//g'` anwenden, sonst findet `FAIL \[` nichts. Panik-Zeile und Laufzeit notieren: Laufzeit ≈ ein Timeout im Test ⇒ es wurde auf ein Ereignis gewartet, das nie kam.
3. **Historie:** `gh run list --workflow <wf> --status failure --limit 20 --json databaseId,createdAt,event,headBranch`. Je Lauf `--log-failed` (Codes entfernt) nach `  FAIL [` bzw. `##[group]❌` durchsuchen. War der Test nie dabei, ist es ein neuer oder seltener Race, kein „bekannter Flake“.
4. **Bestätigen und main entsperren:** `gh run rerun <id> --failed`, per Hintergrund-Wache abwarten. Grün bestätigt nur die Nicht-Determinismus-These und ersetzt keine Ursachenanalyse.
5. **Code an der Timeout-Stelle lesen:** Wer setzt das erwartete Signal, und lebt in dem Moment schon ein Empfänger? Typische Races:
   - `tokio::sync::watch::Sender::send` speichert den Wert NICHT, wenn kein Receiver lebt. `let (tx, _) = watch::channel(..)` verwirft den Receiver sofort. Ein späteres `subscribe()` + `wait_for` sieht dann den alten Wert und läuft ins Timeout. Fix: `send_replace`. Im Repo nach Geschwister-Stellen greppen (`.send(` auf watch-Sendern); oft wurde nur ein Pfad repariert.
   - `Notify::notify_waiters` ohne wartenden Task hinterlegt kein Permit. Fix: `notify_one`, oder einen Zustand plus Notify verwenden.
   - Bei `broadcast` kommen nur Nachrichten nach dem Abo an. Fix: erst abonnieren, dann auslösen.
   - Web-Client mit Live-Ereignissen (SSE/WebSocket → TanStack Query `invalidateQueries`): Trifft das Ereignis die ERSTE Ladung einer Abfrage (`fetchStatus === "fetching"`, `data === undefined`), hängt v5 die Invalidierung an den laufenden Abruf (`query-core` `Query.fetch` bricht nur ab, wenn schon Daten da sind). Hat dieser die DB vor dem Einfügen gelesen, fehlt die neue Zeile, und nach seinem Erfolg gilt die Abfrage nicht mehr als ungültig; im E2E fehlt die Nachricht bis zum Timeout, und zwar nur in einer von mehreren Wiederholungen. Fix: kleiner Helfer, der in diesem Zustand erst `cancelQueries` und dann `invalidateQueries` ruft, sonst nur invalidiert; Unit-Test mit echtem `QueryClient`, Ereignis während der Erstladung, rot gegen den alten Weg.
6. **Deterministischer Regressionstest:** Die Reihenfolge erzwingen, statt auf Last zu hoffen. Beispiel: erst warten, bis der Zustand „fertig“ ist (Status-Poll mit `wait_until`), DANN die wartende API mit kurzem Timeout aufrufen. Den Test VOR dem Fix laufen lassen: Er muss rot sein. Mit Fix muss er grün sein.
7. **Verifikation:**
   - Testdatei, den betroffenen Flake-Test 10× in einer Schleife, die Crate-Suite (nextest) und clippy `-D warnings` laufen lassen. Builds nur über das Remote-Skript des Projekts.
   - Ein eigener kleiner PR, die Ursache steht im Body.
   - Nach dem Merge die main-CI abwarten, auch die Jobs, die nur auf main laufen (z. B. Windows).

## Variante: roter PR-Job (Jest/Monorepo, gleiche Triage in Kurzform)
- Job-Log in eine Datei holen (`gh run view <run> --job <jobid> --log > /tmp/x.log`) und dort gezielt suchen: `grep -n "FAIL "`, `grep -n "^.*Failed:"` (Turbo nennt das rote Paket), `grep -n "Exceeded timeout"`. Nie das rohe Log in den Kontext lesen.
- Prüfen, ob die rote Suite im eigenen Diff liegt (`git diff --stat origin/<basis>...HEAD -- <datei>`; Historie mit `git log origin/<basis> -- <datei>`). Liegt sie nicht im Diff, die Gesamtlaufzeit der Paket-Suite im Log notieren: Eine ungewöhnlich lange Suite (z. B. >800 s) mit einem 5-s-Timeout-Riss ist Lastflake auf dem Runner. Dann `gh run rerun <run> --failed` (nur der rote Job; die übrigen Pflicht-Checks bleiben grün) und per Wache auf alle Pflicht-Checks warten; den Test nicht im eigenen PR anfassen (fremder Code, eigener Fix-PR).
- Melden mehrere Apps im selben Job denselben roten Test, und stehen im Fehltext `npm warn exec … will be installed`, `TAR_ENTRY_ERROR … _npx/<hash>` oder `spawn sh ENOENT`, ist das ein Wettlauf zweier paralleler `npx <werkzeug>`-Aufrufe im gemeinsamen npx-Cache. Ursache: Das Werkzeug ist nicht als Projekt-Abhängigkeit auflösbar, darum lädt npx es frisch herunter. Erst `gh run rerun <run> --failed`. Tritt es wieder auf, im Test das lokal installierte Binary aufrufen (`node_modules/.bin/<werkzeug>` bzw. `pnpm exec`) statt `npx`, als eigener Fix-PR.

## Variante: Suite mit schwerem Aufbau (eigene Datenbank je Suite, Migrationen im `beforeAll`)
1. **Erkennen:** Alle Tests einer Suite sind rot, der erste Fehler ist `Exceeded timeout of 5000 ms for a hook`, dahinter ein Folgefehler im `afterAll` (Zugriff auf ein nie gesetztes Objekt). Das ist der Aufbau, nicht die Fachlogik.
2. **Trennen:** Dieselbe Suite allein fahren und die Last der Maschine notieren (`uptime`). Allein grün und unter Last rot ⇒ Zeitlimit des Aufbaus, kein Produktfehler.
3. **Breite messen:** Zählen, wie viele Suiten denselben Aufbau-Helfer nutzen und wie viele davon ein eigenes Zeitlimit am Hook haben (`grep -l <helfer>` gegen `grep -n '}, [0-9_]*);'`), und ob die Jest-Konfiguration ein `testTimeout` setzt. Grund: Meist hat genau eine Suite das Limit bekommen, als sie zum ersten Mal riss; alle anderen reißen beim nächsten langsamen Runner.
4. **Beheben (drei Teile, zusammen):** Zeitlimit für den Aufbau an EINER Stelle setzen (im Helfer bzw. `testTimeout` der Konfiguration, nicht je Suite); der Helfer räumt auch auf, wenn der Aufbau mittendrin scheitert; `afterAll` verträgt ein fehlendes Objekt. Grund: Reißt der Aufbau, läuft der Abbau nie, und jede gerissene Suite lässt ihre Datenbank liegen.
5. **Reste zählen und räumen:** Nach jedem Lauf die Zahl der Test-Datenbanken mit dem Namensmuster des Helfers lesen (`select count(*) from pg_database where datname like '<muster>%'`); sie muss 0 sein. Vor dem Löschen belegen, dass keine Verbindung darauf offen ist (`pg_stat_activity`) und kein Testprozess des eigenen Arbeitsbereichs läuft (cwd aus `/proc/<pid>/cwd`), dann nur Namen löschen, die das volle Muster treffen (`datname ~ '^<muster>_[0-9]+_[0-9]+$'`, `DROP DATABASE … WITH (FORCE)`). Zeitstempel im Container sind UTC.
6. **Vor dem Einhängen in die CI:** Werden solche Suiten neu in einen CI-Schritt aufgenommen, sie vorher einmal unter Last fahren (parallel zu anderen schweren Läufen), nicht nur allein. Grund: Allein laufen sie knapp unter dem Limit und sind grün; der Runner ist langsamer als der Entwicklerrechner, und der Schritt wird zufällig rot.

## Variante: Browser-Test (Playwright) nur im vollen parallelen Lauf rot, allein grün
1. **Trennen:** Die rote Datei allein mehrfach fahren (`--repeat-each` oder Schleife, `--retries=0`). Immer grün ⇒ kein App-Fehler, sondern ein anderer Test stört. Die Arbeiter-Einstellung lesen (`fullyParallel`, `workers` in `playwright.config.ts`).
2. **Störer finden:** Im Zeilen-Protokoll des roten Laufs die Fälle lesen, die direkt vor der Fehlermeldung gestartet sind; das sind die Kandidaten, die gleichzeitig liefen. Dann das Fehlerbild aus `test-results/` ANSEHEN: Es zeigt meist den fremden Zustand (ein Schalter steht anders, als der rote Test ihn gesetzt hat). Grund: Die Fehlermeldung nennt nur das fehlende Element, das Bild nennt die Ursache.
3. **Gemeinsamen Zustand benennen:** Welche Zeile derselben Test-Firma ändern beide Tests (Firmen-Schalter, Einstellung), und über welche Server-Abfrage hängt das fehlende Element daran? Im Repo nach einer schon vorhandenen Sperre für diesen Zustand suchen (Datei-Sperre in `e2e/fixtures/`) und prüfen, welche Tests sie nehmen und welcher nicht.
4. **Beheben:** Den Störer unter dieselbe Sperre stellen: `test.skip` VOR dem Nehmen (ein übersprungener Fall hält sonst die Sperre), Test-Zeitlimit um die Wartezeit der Sperre anheben, Freigabe im `finally` nach dem Zurückstellen. Nicht die Wartezeit im roten Test hochdrehen und keine Erwartung lockern.
5. **Zähler an Attrappen:** Liest ein Test „den letzten Aufruf“ oder eine Gesamtzahl an einer gemeinsamen Attrappe, zählen Abrufe fremder offener Seiten mit (z. B. kostenlose Katalog-Abrufe einer Einstellungsseite). Im Test auf die Aufruf-Art filtern, die er prüft; die erwarteten Zahlen bleiben gleich.
6. **Beleg:** Störer und Betroffene ZUSAMMEN mindestens dreimal hintereinander fahren, danach den vollen Lauf. Grund: Der Beleg-Lauf deckt oft einen zweiten Wettlauf derselben Art auf, den der erste verdeckt hat.
7. Hat das Projekt eine Schwester-App mit denselben Testdateien, dort gleich nachziehen.

## Variante: Test mit Zeitfrist reißt nur unter Last (unbelastet < 1 s, belastet Minuten)
1. **Messen statt raten:** PASS-Zeiten aus unbelasteten Läufen gegen die FAIL-Zeit des roten Laufs halten. Liegen mehr als ~zwei Größenordnungen dazwischen, ist jede Einzelfrist in Sekunden eine Wette auf die Auslastung.
2. **Kein Lastfaktor/Frist-Hochdrehen:** Ein Multiplikator (z. B. Umgebungsvariable × 20 s) fängt nur Faktor 2–3 und scheitert beim nächsten Swap-Lauf wieder. Grund: Die Verzögerung ist nicht proportional, sondern springt (Swap, Scheduler-Hunger).
3. **Auf Ereignisse statt auf die Uhr warten:** Keine Einzelfrist; rot nur (a) sofort, wenn der Gegenspieler nachweislich endet (Kindprozess beendet, `agent_end` vor dem erwarteten Ereignis, Wirt meldet Fehler) und (b) nach einer großen Sammelfrist (z. B. 10 min) gegen echtes Hängen. Wartet ein Test auf ein Ereignis, das legitim NACH `agent_end` eintreffen kann (Absturz-Pfad), diese Abkürzung dort abschalten.
4. **Fehlermeldung mit Zeitleiste:** Im Fehlerfall je Ereignis `+<ms> <Art>` ausgeben; der Normalfall bleibt stumm. Grund: Ohne Zeitpunkte lässt sich Last-Hänger nicht von echtem Deadlock trennen.
5. **Belege:** Gegenprobe-Tests mit verkürzter Sammelfrist (Frist wird wirklich erst am Ende rot, vorzeitiges Ende sofort rot) plus 3× grün allein und einmal neben fremder Last.

## Stolperfallen
- Ein grüner Rerun ist kein Fix. Ohne Ursache kommt der Flake bei späteren main-Pushes wieder.
- Test-Timeouts nur hochsetzen, wenn der Code nachweislich kein verlorenes Signal hat. Sonst verdeckt das einen Produktfehler, z. B. ein Werkzeug, das „läuft noch“ meldet, obwohl die Arbeit fertig ist. Ausnahme ist ein Hook mit nachweislich schwerem Aufbau (siehe Variante oben): dort ist das Limit die Ursache.
- Meldet ein Worker „alle Tests grün“, im eigenen Abnahme-Lauf zusätzlich die Zahl liegen gebliebener Test-Ressourcen davor und danach vergleichen. Grund: Ein gerissener Aufbau in einem früheren Lauf des Workers taucht in seiner letzten grünen Zahl nicht auf, die Reste verraten ihn.
- Solange ein Remote- oder rsync-Build läuft, keine Quelldateien ändern. Den Fix erst nach dem Rot-Lauf einsetzen.
