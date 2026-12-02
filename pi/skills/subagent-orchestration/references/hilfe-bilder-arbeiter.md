# Hilfe-Bilder-Arbeiter: Start, Läufe, Abnahme

Gilt für Wellen, in denen Arbeiter Hilfe-Seiten (Schulungen) mit Bildschirmfotos versorgen — Computer und Handy je Schritt, aus dem Objektspeicher. Kurzpakete, die nicht im Brief stehen, hier nachlesen statt neu erfinden.

## Vorbiegung: was der Leitstand vorher selbst festgezurrt haben muss

- Die Grundlage (Speicherweg, Handy-Projekt, Upload-/Download-Skript, Bau-Wächter-Erlaubnis) ist EIN eigener PR und gemergt oder mindestens als PR offen, auf den die Arbeiter aufsetzen. Arbeiter nie auf einem uncommitteten Grundlagenstand starten: fünf Worktrees mit halbfertiger Grundlage ergeben fünf verschiedene Fehlerbilder.
- Der Beweislauf für EINEN Bereich (Computer + Handy) ist durch und angesehen: Schärfe, Störer (Push-Balken, Hinweis-Karten), Lizenz-Overlay. Erst dann als Muster in den Brief.
- Jedem Arbeiter-Worktree liegt der Lizenz-Schlüssel (`apps/<app>/license-private.pem`, gitignored) UND die geladenen Bestandsbilder bereit, sonst zeigt jeder Schritt entweder „Lizenz erforderlich“ oder den Platzhalter des Vorgängers.
- Die E2E-Umgebung hat genug RAM-Sperren: Bildläufe sind E2E-Klasse (ein Slot, ≥ 6,5 GB frei). Liefern Arbeiter ihre Specs nur (ohne eigenen Lauf) und fährt der Leitstand die Läufe seriell, bleibt genau EIN Build gleichzeitig auf der Maschine — bei 30 GB und fremden Dauersitzungen sonst nicht möglich.
- Ein Worktree, aus dem heraus ein PR-Zweig gepusht wird, braucht vor jeder Typprüfung die aktuellen Pakete: ein fremder PR auf der Basis kann neue Abhängigkeiten bringen, die im Worktree fehlen — vor `tsc` einmal `pnpm install --frozen-lockfile --prefer-offline` (seriell über die RAM-Sperre), sonst jagt man Fehler, die nur dem eigenen Baum fehlendes Paket sind.

## Brief: was hineingehört

- Datei mit den Regeln für alle (Namensschema, Beispieldaten, Seed-Helfer, Speicherweg, i18n-Pflicht, Bericht) als Datei im Planordner; im Task steht nur „Lies <Pfad> und arbeite sie ab“. Je Arbeiter eine kurze Paketdatei mit seiner Bereichsliste (Bereich, Anzahl Schritte, Besonderheiten wie Erweiterungs-Schalter oder „Keine Firma“-Falle).
- Reihenfolge im Brief: Beispieldaten-Samen schreiben → Spec (ein `test()` je Abschnitt, `:visible`-Selektoren, Zeitlimits ≤ 120 s) → Seite auf `.webp` + `screenshotMobileSrc` umstellen → i18n in allen Sprachen → KI-Hilfe-Texte neu erzeugen → Jest/Tsc → Commit (Conventional Commits, Betreff ≤ 72) → Bericht.
- Was ein Arbeiter NICHT tut: hochladen (macht der Leitstand mit dem Manifest), pushen/PR öffnen, an der Grundlage drehen, fremde Bereiche anfassen.
- Zeitlimit beim Start setzen (großes Paket mit eigenem Bildlauf ≥ 3 h; ohne eigenen Lauf 90 min reichen), Modell per `model` setzen, sonst erbt der Arbeiter das Leitstand-Modell.
- Alt-Verweise auf `.png` in Seiten können auf Bilder zeigen, die es nie gab (seit jeher Platzhalter) — das im Brief sagen, damit niemand nach „verlorenen“ Dateien sucht.
- Herkunft der Quelle benennen, wenn Arbeiter von einem noch nicht gemergten Zweig übernehmen sollen („lies die Seiten aus Worktree X, Zweig Y“), nicht nur den Zweignamen: der Haupt-Checkout hat den Stand nicht.
- Rechnen mit einer Erstlauf-Fehlquote: Specs, die kein Arbeiter gefahren hat, scheitern in der ersten Serie typisch zur Hälfte — und fast immer am selben Sortiment: Klapplisten-Trigger (`role="combobox"`) nicht eindeutig, Handy-Kennungen (`#m-cust-*`) auf dem Computer gesucht, Label ohne Feld-Verknüpfung, Menü-Trigger als Direkt-Knopf angesprungen, native Klappliste (`selectOption`) gegen eine React-Auswahl, Navigation nach Speichern geht zur Liste statt zum Datensatz. Der Brief soll verlangen, dass Selektoren gegen den Quelltext beider Bäume (Computer `hidden md:block`, Handy `md:hidden`) belegt werden — und die Serie mit einem Nachfahr-Einplan pro Spec rechnen.

## Arbeiter liefert nur die Spec, der Leitstand fährt die Läufe

Vorzugsweg bei knappem RAM: der Arbeiter schreibt Spec + Seiten-Umstellung + i18n und beendet; der Leitstand startet die Läufe seriell über die RAM-Sperre. Vorteile: genau ein Build auf der Maschine, Abbruch-Reste (hängende Attrappen-Ports) landen beim Leitstand, der sie kennt.

- Lauf-Skript pro App mit eigenem Port-Satz (App-Port, ein Port je Attrappe), Port-Kollision mit fremden Läufen sonst sicher. Ports nach jedem Abbruch freimessen (`ss -ltn`), Attrappen-Prozesse gezielt per PID beenden, dann neu starten. Ein Port-Konflikt bricht den Lauf sofort, ohne dass ein Test lief.
- Bildlauf einer App: `HILFE_RUN=1 pnpm exec playwright test --project=hilfe --project=hilfe-mobile -g "<Abschnitt>"`; `DATABASE_URL` aus `.env.local` exportieren (läd der Runner nicht), `E2E_WEBSERVER_TIMEOUT` hoch, `CI=1` (sonst fotografiert man einen fremden Server auf demselben Port). Immer über das Lauf-Skript, nie den Befehl direkt — ohne den Export trifft der Runner die falsche Datenbank.
- Fehlerbilder der Läufe sind flüchtig (Playwright räumt `test-results/` je Lauf): beim Lesen eines Fehlers sofort das Fehlerbild des betroffenen Laufs sichern oder die Ursache aus Quelltext und Log ableiten — im nächsten Lauf ist der Ordner weg.
- Ein Build-Abbruch mit `signal: SIGKILL` ohne Kernel-OOM-Eintrag ist nicht belegt: nicht an Speichermangel „glauben“, sondern den Lauf nach dem Ende der Serie einmal isoliert wiederholen und erst bei Wiederholung nach der Ursache (cgroup-Grenze des Sperr-Wrappers, fremder Prozess) suchen.
- Nach dem Lauf angesehen: pro Bereich mindestens ein Desktop- und ein Handy-Bild öffnen (verkleinert auf ~1200 px bzw. ~500 px), Schärfe, Markierung sitzt, kein Störer, keine Platzhalter-Kante.
- Asynchron geladene Störer (Hinweis-Karten, die erst nach einer Server-Abfrage erscheinen) vor dem Fotografieren gezielt wegwarten und schließen — ein fester Wartegleich nach dem Seitenaufruf ist zu früh; erst warten, bis das Element sichtbar ist (mit kurzem Zeitlimit), dann den Schließ-Knopf drücken und `toBeHidden` erwarten.
- Dienste ohne Testumgebungs-Anbindung (Auslieferungshelfer, Mail, Zahlung) machen die zugehörige Startseiten-Karte zu „nicht verbunden“: für das Foto die Schnittstelle per `page.route` mit einer Antwort im Schema des Vertrags fälschen, statt den Dienst nachzubauen. Vorher das Antwort-Schema im Quelltext lesen (Pflichtfelder), sonst verschweigt die Karte den Fehler still.

## Bildläufe seriell als Leitstand

- Eine Spec-Datei je Playwright-Aufruf: ein Lauf-Skript liest eine Liste von Spec-Pfaden, ruft das Lauf-Skript je Zeile mit dem Spec-Pfad als Argument auf, schreibt das Log je Spec in einen eigenen Ordner und zählt PNGs vorher/nachher. Grund: Ein Fehler in einem Bereich reißt sonst alle mit, und nur so ist klar, welcher Bereich nachgefotografiert werden muss. Jeder Aufruf baut neu (gewollt, je ~5–10 min).
- Vor der Serie alte Beweis-PNGs im PR-Worktree löschen, sonst zählt die Bilddifferenz die Vorgänger mit. Bei knapper Maschine die Serie über die RAM-Sperre starten und warten lassen (nie RAM von fremden Sitzungen anfordern); dem Nutzer die Wartezeit als solche nennen.
- Eigene Datenbank je Worktree: `DATABASE_URL` in der kopierten `.env.local` auf einen eigenen Namen umschreiben. Die Playwright-Konfiguration legt Tabellen und Testfirma beim Start an, die Datenbank selbst muss schon existieren (sonst `relation "firmen" does not exist`).
- Schritte, die ein ehrliches Bild nicht erlauben, dreiteilen und je Gruppe anders antworten: (1) Zustand per Abfangen der Schnittstelle oder zweitem Browser-Kontext oder Firmenschalter in der Testfirma herstellbar → nachfotografieren, mit den bestehenden Specs desselben Themas als Vorlage (Chat-Tests mit abgefangener KI-Schnittstelle liefern das Antwortformat fertig); (2) nativ vom Betriebssystem gezeichnete Teile (Optionsliste eines `<select>`), Mailversand, echte Zahlung, externe Software → ohne Bild, kurzer Text; (3) Illustration nur auf ausdrücklichen Wunsch des Nutzers — ein gezeichneter „Bildschirm“ widerspricht der Regel, keine erfundenen Abbilder zu zeigen. Die Aufteilung als Vorschlag mit Anzahl je Gruppe bringen, nicht als Frage.

## Abnahme je Arbeiter

- Diff lesen: Spec existiert, Seite verweist auf `.webp` und `screenshotMobileSrc`, i18n-Schlüssel in allen Sprachen, erzeugte Hilfe-Texte aktuell.
- Liefert ein Arbeiter nur Specs ohne Commit und ohne Seiten-Umstellung (Zeitlimit, Kontextgrenze), den Rest NICHT neu vergeben: Specs und Fixture in den PR-Zweig kopieren, Verweise per Skript eintragen (Hilfe-Schlüssel je Schritt → Spec-Bildname nach Abschnitt und Schrittnummer zuordnen, Mehrdeutiges von Hand), gegenprüfen, dass jeder Verweis einen Bildnamen in einer Spec hat, als Leitstand-Commit bringen und nur ganz fehlende Bereiche als Folgearbeit vergeben. Grund: Die Zuordnung ist mechanisch, ein neuer Arbeiter liest sich stundenlang ein und erfindet Namen neu.
- „Fertig“ ohne Commit ist nicht fertig: Abschlussmeldung gegen `git status`/`git log` des Arbeiter-Worktrees halten; erst Commit, Encoding-Prüfung und Bericht gelten als fertig.
- Lauf grün, Bilder vorhanden und angesehen. Fehlende Bilder: wenn der Zustand künstlich wäre (Fehlermeldung, gebuchtes Guthaben), als Platzhalter gelten lassen und im Bericht festhalten; sonst nachfotografieren.
- Hochladen + Manifest durch den Leitstand, ein Commit je App, PR, Bau-Wächter muss grün sein (Manifest zählt zum App-Verzeichnis, löst den Neubau aus).
