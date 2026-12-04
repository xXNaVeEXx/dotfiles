# Hilfe-Bild-Specs: Serienläufe Computer + Handy reparieren

Gilt, wenn Hilfe-Seiten per Playwright fotografiert werden (Projekte `hilfe` und `hilfe-mobile` gegen dieselbe Test-Datenbank) und Specs rot sind, die „eigentlich“ richtig aussehen. Fehlerbilder und `error-context` sind nach dem nächsten Lauf weg — Ursachen aus Quelltext und Log ableiten, nicht aus dem Ordner.

## Lauf und Auswertung

- Immer über das Lauf-Skript (exportiert `DATABASE_URL`/`KI_DATABASE_URL` aus `.env.local`, `CI=1`, langer `E2E_WEBSERVER_TIMEOUT`, eigener Port-Satz) und `mt-lock e2e nix develop path:<haupt-checkout> …`: direkt gestartet trifft der Runner die Standard-Datenbank (`relation "firmen" does not exist`) oder findet den Chromium nicht.
- Ein Lauf je Spec(-Gruppe), je Lauf ein Log. Specs, die Daten eines früheren Tests brauchen (das Angebot aus dem angebot-Spec), in EINEM Aufruf mit `--workers=1` fahren: jeder Aufruf endet mit dem globalen Teardown, das die Daten des Vorgängers löscht. `describe.configure({ mode: "serial" })` vermeiden — nach dem ersten roten Test überspringt es alle Folge-Tests („did not run“); `mode: "default"` mit einem Worker hält die Reihenfolge und lässt sie laufen. Fehler je Spec aus dem Log ziehen (ANSI-Farben entfernen, den Block unter dem `failed`-Titel nehmen). „No tests found“ heißt Syntaxfehler in einer gemeinsamen Fixture, nicht „Spec leer“.
- „X skipped“ in der Fazit lesen: Tests, die Zustand aus einer Modulvariablen früherer Tests beziehen (`let editorUrl`, `staat`), laufen nach JEDEM roten Test ins Leere — Playwright ersetzt den Worker-Prozess, die Variablen sind wieder leer, die Folge-Tests überspringen oder scheitern an fehlender Voraussetzung. Voraussetzung je Test selbst anlegen (`beforeAll`) oder aus der Datenbank holen, nicht über Modulvariablen teilen.
- Eine Laufdauer von Stunden in der Fazit ist kein Hänger, sondern Rechner-Schlaf: alle Hintergrundläufe stehen still, solange der Laptop zugeklappt ist (`journalctl -b | grep -iE "suspend|slept"`). Vor langen Serien den Nutzer bitten, den Rechner wach zu lassen (Netzteil, Deckel auf); nach dem Aufwecken läuft die Kette von selbst weiter.
- Nach JEDEM grünen Lauf hochladen (`node scripts/hilfe-bilder-hochladen.mjs <app>`, Manifest bewahrt frühere Einträge) und die PNG liegen lassen: ein Aufräumen zwischen Serien kostet die Bilder von dreizehn Bereichen, wenn es vor dem Upload passiert. Ein Manifest-Commit in einer Kette wirkt nur bei getrackter Datei — eine neue Datei vorher `git add`.
- Wird eine gemeinsame Fixture per Skript editiert, danach einen Syntax-Check über jede berührte Spec/Fixture (`ts.transpileModule`) und mindestens eine Spec fahren, die sie importiert — ein eingefügter Block neben seiner alten Kopie erzeugt „Identifier has already been declared“ und legt alle Specs still, die die Fixture teilen. Patch-Skripte mit exakten Trefferzahlen absichern, sonst schreiben sie bei Mehrfach-Treffern nichts.

## Zwei Worker, eine Datenbank: Seed-Rennen

- Die Computer- und der Handy-Tests laufen als zwei Prozesse gleichzeitig (nur ein Worker hält sie zwar nacheinander, die Sperre kostet aber nichts). Jede Seed- und Aufräumfunktion (auch die kleinen je Thema) in dieselbe Transaktionssperre packen (`sql.begin` + `pg_advisory_xact_lock(<feste Zahl>)`), sonst sieht der zweite Worker „nicht vorhanden“, legt an, und der erste löscht genau das (`duplicate key … users_email_unique`, FK-Verletzungen beim Aufräumen). Fest verdrahtete Kennungen sind dabei in Ordnung.
- Aufräumen am Spec-Ende (`afterAll`) löscht, was der andere Worker gerade braucht — Reihenfolge so wählen, dass nur eigene, abgeschlossene Zeilen wegfallen; das globale Teardown muss vor den Testbenutzern die abhängigen Zeilen aller Tabellen mit Fremdschlüssel auf `users` löschen (je Thema: Dienstplan-Tage, Zeit-Einträge, Arbeitssitzungen inkl. abhängiger Intervalle ohne eigenes `user_id`, Pausen, Tagesnotizen), sonst bleibt ein Benutzer stehen und jeder spätere Lauf scheitert an seinem Anlegen.
- Partieller Eindeutig-Index (`(email, firma_id) where …`) hat kein passendes `ON CONFLICT` — Lücken aufsammeln und in der Transaktion vorher löschen oder je Entität einen eigenen eindeutigen Wert verwenden, statt vier Aufträgen denselben Kunden zu geben.
- postgres.js: `${KONSTANTE}1` wird zum Parameter `$11` (`could not determine data type of parameter $1`) — nie eine Ziffer direkt hinter einen Parameter schreiben, `${KONSTANTE + "1"}`.

## Beim ersten Laden verlorene Datenladung

- Öffnet eine Seite beim harten Laden ohne Firmen-Kennung in der Adresse, ersetzt das ClientLayout die Adresse (`router.replace`), während schon Serveraktionen laufen; die Warteschlange des Next-Routers hängt spätere Aktionen an ein veraltetes Ende und führt sie nie aus. Folge: „Keine Firma“ im Kopf, Knöpfe fehlen, Rechte wirken falsch — timing-abhängig, mal geht es. In Specs Seiten mit `?firma=` öffnen (`gotoMitFirma`); fehlt ein von Daten abhängendes Bedienelement nach kurzer Zeit, EINMAL neu laden (`sichereZiel`) — beim Neuladen läuft keine Adress-Umschreibung mehr. Derselbe Ausfall in Produktivläufen ist ein eigener Fehler im Produkt, kein Spec-Fehler: dem Nutzer als Befund mit Entscheidung (Firma serverseitig in die Adresse setzen / Update / Symptom-Fix) bringen.

## Selektoren, die im Quelltext richtig aussehen

- Offene Radix-Auswahlliste: die Seite dahinter ist `aria-hidden`, `getByRole` findet nichts — das Foto-Ziel über `id`/`data-testid` (CSS) ansprechen, nicht über die Rolle.
- Zwei Layout-Bäume (Computer `hidden md:block`, Handy `md:hidden`) führen zu strict violations bei `getByRole`/`getByTestId`: `.filter({ visible: true }).first()`; Handy-Kennungen (`#m-…`) gibt es nur im Handy-Baum.
- `filter({ has: … })` prüft nur Nachfahren: das eigene Attribut des Elements gehört in den Selektor (`[data-testid='x'][data-stand='laeuft']`), nicht in `has`.
- Knopfnamen mit gleichem Anfang exact matchen: `/^Weiter/` trifft auch „Weiteren Raum anlegen“ und öffnet den falschen Dialog — `/^Weiter$/`.
- `:near(:text(…))` sucht 50 px — bei etwas Abstand über `xpath=ancestor::*[.//*[@data-einfuehrung='…']][1]` verankern.
- Asynchron geladene Störer erst warten, bis sichtbar, dann schließen und `toBeHidden` erwarten; fester Timer nach dem Seitenaufruf ist zu früh.
- Eine native `<select>`-Optionsliste zeichnet das Betriebssystem — kein Foto möglich, nicht mit `selectOption` versuchen.
- Geänderte Oberfläche zuerst im Fehlerbild lesen (Filterleiste „… durchsuchen …“ statt Suchfeld, neuer Dialogtext, Reiter in einer Navigation statt einer Gruppe), dann das Foto-Ziel auf das Neue stellen; was der Seed nicht herstellt, weich nehmen (`[HILFE-TEILWEISE]` mit Bildname statt hartem Abbruch), damit die Folge-Tests laufen. Am Handy ohne Hover-Knopf, ohne erreichbaren Manager oder mit anderem Lesetext ebenso.

## Wenn die Ursache unklar bleibt

- Vor die scheiternde Erwartung eine Diagnose-Zeile setzen (`console.log("[HILFE-DIAG] …", await karte.innerText())`) und nur diesen Test (`-g`) fahren; die Ausgabe steht im Spec-Log, der Fehlerkontext wäre weg.
- Typprüfung strikt über E2E-Dateien: „TransactionSql is not callable“ ist Typ-Rauschen der Testfixtures, kein Befund; Maßstab sind Transpile, ESLint und die anderen Fehlercodes.
