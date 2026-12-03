# Hilfe-Bild-Specs: Serienläufe Computer + Handy reparieren

Gilt, wenn Hilfe-Seiten per Playwright fotografiert werden (Projekte `hilfe` und `hilfe-mobile` laufen in zwei Workern parallel gegen dieselbe Test-Datenbank) und Specs rot sind, die „eigentlich“ richtig aussehen. Fehlerbilder und `error-context` sind nach dem nächsten Lauf weg — Ursachen aus Quelltext und Log ableiten, nicht aus dem Ordner.

## Lauf und Auswertung

- Immer über das Lauf-Skript (exportiert `DATABASE_URL`/`KI_DATABASE_URL` aus `.env.local`, `CI=1`, langer `E2E_WEBSERVER_TIMEOUT`, eigener Port-Satz) und `mt-lock e2e nix develop path:<haupt-checkout> …`: direkt gestartet trifft der Runner die Standard-Datenbank (`relation "firmen" does not exist`) oder findet den Chromium nicht.
- Eine Spec je Playwright-Aufruf, je Spec ein Log; Fehler je Spec aus dem Log ziehen (ANSI-Farben entfernen, den Block unter dem `failed`-Titel nehmen). „No tests found“ heißt Syntaxfehler in einer gemeinsamen Fixture, nicht „Spec leer“.
- Nach JEDEM grünen Lauf hochladen (`node scripts/hilfe-bilder-hochladen.mjs <app>`, Manifest bewahrt frühere Einträge) und die PNG liegen lassen: ein Aufräumen zwischen Serien kostet die Bilder von dreizehn Bereichen, wenn es vor dem Upload passiert.
- Wird eine gemeinsame Fixture per Skript editiert, danach einen Syntax-Check über jede berührte Spec/Fixture (`ts.transpileModule`) und mindestens eine Spec fahren, die sie importiert — ein eingefügter Block neben seiner alten Kopel erzeugt „Identifier has already been declared“ und stillisiert alle Specs, die die Fixture teilen.

## Zwei Worker, eine Datenbank: Seed-Rennen

- Die Computer- und der Handy-Projekt laufen als zwei Prozesse gleichzeitig. Jede Seed- und Aufräumfunktion (auch die kleinen je Thema) in dieselbe Transaktionssperre packen (`sql.begin` + `pg_advisory_xact_lock(<feste zahl>)`), sonst sieht der zweite Worker „nicht vorhanden“, legt an, und der erste löscht genau das (`duplicate key … users_email_unique`, FK-Verletzungen beim Aufräumen). Fest verdrahtete Kennungen sind dabei in Ordnung.
- Aufräumen am Spec-Ende (`afterAll`) löscht, was der andere Worker gerade braucht — Reihenfolge so wählen, dass nur eigene, abgeschlossene Zeilen wegfallen; das globale Teardown muss vor den Testbenutzern die abhängigen Zeilen aller Tabellen mit Fremdschlüssel auf `users` löschen (je Thema: Dienstplan-Tage, Zeit-Einträge, Arbeitssitzungen inkl. abhängiger Intervalle ohne eigenes `user_id`, Pausen, Tagesnotizen), sonst bleibt ein Benutzer stehen und jeder spätere Lauf scheitert an seinem Anlegen.
- Partieller Eindeutig-Index (`(email, firma_id) where …`) hat kein passendes `ON CONFLICT` — Lücken aufsammeln und in der Transaktion vorher löschen oder je Entität einen eigenen eindeutigen Wert verwenden, statt vier Aufträgen denselben Kunden zu geben.
- postgres.js: `${KONSTANTE}1` wird zum Parameter `$11` (`could not determine data type of parameter $1`) — nie eine Ziffer direkt hinter einen Parameter schreiben, `${KONSTANTE + "1"}`.

## Selektoren, die im Quelltext richtig aussehen

- Offene Radix-Auswahlliste: die Seite dahinter ist `aria-hidden`, `getByRole` findet nichts — das Foto-Ziel über `id`/`data-testid` (CSS) ansprechen, nicht über die Rolle.
- Zwei Layout-Bäume (Computer `hidden md:block`, Handy `md:hidden`) führen zu strict violations bei `getByRole`/`getByTestId`: `.filter({ visible: true }).first()`; Handy-Kennungen (`#m-…`) gibt es nur im Handy-Baum.
- `:near(:text(…))` sucht 50 px — bei etwas Abstand über `xpath=ancestor::*[.//*[@data-einfuehrung='…']][1]` verankern.
- Asynchron geladene Störer erst warten, bis sichtbar, dann schließen und `toBeHidden` erwarten; fester Timer nach dem Seitenaufruf ist zu früh.
- Eine native `<select>`-Optionsliste zeichnet das Betriebssystem — kein Foto möglich, nicht mit `selectOption` versuchen.

## Wenn die Ursache unklar bleibt

- Vor die scheiternde Erwartung eine Diagnose-Zeile setzen (`console.log("[HILFE-DIAG] …", await karte.innerText())`) und nur diesen Test (`-g`) fahren; die Ausgabe steht im Spec-Log, der Fehlerkontext wäre weg.
- Typprüfung strikt über E2E-Dateien: „TransactionSql is not callable“ ist Typ-Rauschen der Testfixtures, kein Befund; Maßstab sind Transpile, ESLint und die anderen Fehlercodes.
