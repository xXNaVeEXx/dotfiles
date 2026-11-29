# aishop erweitern: neuer Anbieter, neue Dienstart, neue Abrechnungseinheit

Wann: Ein weiterer bezahlter Dienst (anderes LLM-Format, Sprache, Bilder …) soll über das KI-Gateway `apps/aishop` laufen und aus demselben Kundenguthaben bezahlt werden — oder ein Plan dafür ist gefragt.

## 1. Lesereihenfolge (nur lesen, bevor ein Plan steht)

1. `apps/aishop/README.md` — Aufbau (eigener Cargo-Workspace: `app/` Portal, `crates/kern` reine Logik, `crates/server` Gateway), Anbindung der Kunden-App, `just test` / `just test-pflicht` / `just check`.
2. `apps/aishop/docs/rules/geld-und-abrechnung.md` — verbindliche Geldregeln.
3. `docs/aishop-gateway.md` — Vertrag der Kunden-Endpunkte samt Fehlercodes.
4. `docs/rules/ki-abrechnung-ueber-aishop.md` — was die Kunden-App darf (nichts vom Guthaben speichern, nicht selbst buchen).
5. Code: `crates/server/src/gateway.rs` (Ablauf einer Anfrage), `crates/server/src/upstream.rs` (Trait `Upstream`), `crates/server/src/daten/mod.rs` (Trait `GatewayDaten`, `Freigabe`, `NeueAnfrage`), `crates/kern/src/{kosten,zweck}.rs`, `apps/aishop/migrations/`.
6. App-Seite: `packages/domain-ai/src/lib/{aishop-client,aishop-zugang,ki-abrechnung}.ts`; für Sprache `packages/domain-sprache/src/{typen,fabrik,konfig,http-sprachdienst}.ts`, `verfuegbarkeit/`, `docs/sprache.md`, `docs/ki-sprache.md`.

Vorab `rg -il '<anbietername>'` über das Monorepo: zeigt, ob der Dienst schon irgendwo eingebaut ist.

## 2. Was feststeht (nicht neu erfinden)

- Guthaben wird nie gespeichert, sondern je Kunde berechnet: Summe der Buchungen minus Summe der Anfrage-Kosten. Der Topf ist damit modellunabhängig. Ein neuer Dienst teilt ihn automatisch, sobald seine Anfragen mit Euro-Kosten in dieselbe Rechnung eingehen — keine zweite Guthaben-Art, keine Extra-Bestellung.
- Eine Geldeinheit: ganze Mikro-Euro (`i64`), Preise je 1 Mio Einheiten, Formel nur in `aishop_kern::kosten`, einmal je Anfrage aufrunden. Eine neue Mengeneinheit (Zeichen, Sekunden) so wählen, dass dieselbe Formel gilt.
- Preise sind versioniert und nie rückwirkend; Einkauf und Verkauf stehen getrennt, die Anfrage speichert beide als Tatsache.
- Guthaben wird VOR dem Anbieteraufruf geprüft, ohne Reservierung; Buchen läuft in einer eigenen Aufgabe und überlebt den Client-Abbruch; Anbieterfehler kosten 0 €.
- Anbieter-Schlüssel liegen verschlüsselt im Portal, nie im Kundencluster und nie im Repo.

## 3. Wo ein neuer Dienst wirklich Arbeit macht

- Der Trait `Upstream` kennt nur `chat_completions` im OpenAI-Format mit Bearer-Kopfzeile. Ein Anbieter mit eigener Kopfzeile oder eigenen Pfaden braucht einen eigenen Adapter und eine Anbieter-Art in der Tabelle.
- Die Anfrage-Tabelle ist auf Tokens zugeschnitten (vier Token-Spalten, `zweck` mit CHECK-Liste). Eine neue Einheit braucht eine Migration und eine Kennzeichnung der Einheit, damit Berichte nicht Zeichen als Tokens summieren.
- `GET /v1/models` speist die Modellauswahl des Chats in der Kunden-App. Modelle einer anderen Art dort NICHT ausliefern, sondern über einen eigenen Endpunkt. Grund: Ältere App-Stände kennen die Art nicht und würden sie als Chat-Modell anbieten.
- Freischaltung läuft je Kunde und Modell. Soll ein Dienst „automatisch dabei“ sein, die Freigabe für diese Art als Regel lösen (für jeden aktiven Kunden an, Aus-Schalter im Portal), nicht als Zeile je Kunde.
- Den Vertrag eines vorhandenen eigenen Dienstes wiederverwenden (z. B. die Audio-Pfade des lokalen Sprachdienstes), dann braucht die App nur einen zweiten Adapter hinter derselben Schnittstelle.
- Buchungen legt das Portal von Hand an (`crates/server/src/portal/kunden.rs`, `INSERT INTO buchungen`). Soll Guthaben automatisch entstehen (Zahlung, Gutschein), vor dem Plan klären: Gibt es eine Maschinen-Schnittstelle, und trägt die Buchung eine externe Kennung, an der eine doppelte Meldung scheitert? Bauform dafür: Abschnitt 7.

## 4. Fragen, die jeder solche Plan beantworten muss

- Rückfall: Was passiert bei leerem Guthaben, nicht erreichbarem Gateway oder Anbieterfehler? Gibt es einen kostenlosen lokalen Dienst, als Rückfall-Baustein vor die Fabrik setzen und den Wechsel sichtbar machen (nie still).
- Reichweite des Rückfalls prüfen: Der KI-Chat selbst braucht Guthaben. Ein Rückfall hilft bei leerem Guthaben nur Funktionen ohne Sprachmodell-Aufruf — das im Plan ausdrücklich sagen.
- Kunden ohne den lokalen Dienst: Sie gewinnen die Funktion über das Gateway, haben aber keinen Rückfall.
- Verfügbarkeit hat genau eine Entscheidungsstelle (`pruefeSprachVerfuegbarkeit` für Sprache); neue Gründe dort ergänzen, nicht daneben.
- Getrennte Einstellungen je Dienst, wenn Kennungen nicht übertragbar sind (z. B. Stimmen).
- Datenschutz und Kostenstruktur des Anbieters als Entscheidung an den Nutzer geben: Verlassen Daten Dritter das Haus, gibt es einen EU-Endpunkt, entstehen Fixkosten ohne Nutzung.
- Preise: Keinen festen Aufschlag einplanen oder empfehlen. Der Betreiber pflegt Einkaufs- und Verkaufspreis je Modell selbst im Portal; das Portal zeigt die Marge in Prozent und warnt, wenn nach Gebühren nichts bleibt. Ohne Verkaufspreis ist ein Modell für Kunden nicht nutzbar.
- Fertige Komplettangebote des Anbieters (z. B. Sprachagent mit eigenem Sprachmodell) gegen das eigene Gateway halten: Bringen sie ein eigenes LLM mit, umgehen sie das abgerechnete eigene — dann nicht einplanen und den Grund nennen.
- Wünscht der Nutzer eine Einstellung im Konto des Anbieters (z. B. „nur EU-Server“), zuerst in der Anbieter-Doku belegen, dass es sie in seinem Tarif gibt, bevor sein Browser angefasst wird. Grund: Solche Zusagen sind oft eine getrennte Umgebung mit eigenem Konto und Schlüssel, die nur der Vertrieb freischaltet; dann lautet die Antwort „gibt es so nicht, auf diesem Weg bekommst du es“, und ein Browser-Neustart wäre umsonst. Im Gateway ist eine solche Umgebung nur eine andere Adresse beim Anbieter.
- Kollidiert ein neuer Befund (Datenort, Kosten) mit einer Entscheidung des Nutzers, bleibt seine Entscheidung der Standard. Den Befund als eigene Entscheidung vorlegen: Abwahl-Schalter je Firma, sichtbarer Hinweis in der App, Weg zur dauerhaften Lösung. Grund: Eine Empfehlung, die die Entscheidung still zurückdreht, übergeht den Nutzer.
- Wächst der Auftrag um Geldwege (Kunde lädt selbst per Zahlung auf, Rechnung, Marge), zuerst den vorhandenen Zahlweg lesen: `rg -il 'stripe|lexware|lexoffice'` und die Treffer je App zählen (`awk -F/ '{print $1"/"$2}' | sort | uniq -c`), dann den Kauf beim Betreiber von den Zahlungen der Endkunden an den Kunden trennen. Der Plan muss sagen: wo die Verbuchung sitzt (zentral, nie im Kundencluster), wie eine Zahlung genau einmal gebucht wird, woher die Rechnung kommt und wo Einkauf gegen Verkauf als Marge ausgewiesen wird. Dazu `references/zahlweg-review.md` und Abschnitt 7.

## 5. Probe mit dem Testschlüssel (erste Etappe, vor dem Plan)

Messen statt aus der Doku schließen; echte Antworten für Schema-Tests aufheben.

1. Schlüssel nie anzeigen: `K=$(tr -d '\n\r ' < datei)` und nur in der Kopfzeile verwenden.
2. Je Modell denselben kurzen Satz in der Zielsprache senden, Streaming-Pfad: `curl -s -D kopf.txt -o aus.bin -w 'http=%{http_code} ttfb=%{time_starttransfer}s total=%{time_total}s bytes=%{size_download}\n' …`. Die Zeit bis zum ersten Byte ist die Zahl, die für den Gesprächsmodus zählt, nicht die Gesamtzeit.
3. Die abrechenbare Menge aus der Antwort lesen (Kosten-Kopfzeile, Feld mit der Audiodauer) und gegen die eigene Zählung halten. Grund: Modelle desselben Anbieters rechnen denselben Text verschieden ab (Faktor je Modell) — der Preis gehört an das Modell, und der aishop bucht die gemeldete Menge statt selbst zu schätzen.
4. Die Ausgabe einer Funktion als Eingabe der anderen nehmen (erzeugtes Audio → Erkennung): ein Aufruf prüft Qualität, Antwortfelder und Dauer zugleich.
5. Rechte des Schlüssels an der eigentlichen Funktion prüfen, nicht an Listen-Endpunkten. Grund: Eingeschränkte Schlüssel dürfen oft weder Modellliste noch Kontostand lesen, die Funktion aber ausführen; die fehlenden Rechte stehen im Fehlertext und gehören als Liste in den Bericht.
6. Die Region-Kopfzeile je Funktion ansehen und den EU-Endpunkt mit demselben Schlüssel testen. Grund: Der Datenort kann je Funktion verschieden sein, und ein EU-Endpunkt verlangt meist einen eigenen Schlüssel.
7. Ein angenommener Schalter (z. B. „nichts speichern“) beweist nicht, dass er wirkt — als ungeprüft melden.
8. Preise: Steht in der Doku nur ein Verweis, die Preisseite per `curl -sL -A 'Mozilla/5.0'` holen, Skripte und Tags entfernen und nach Währungsbeträgen filtern; die Frage-Antwort-Sätze der Seite nennen den Preis je Einheit im Klartext.
9. Dem Nutzer das Ergebnis als Tabelle (Modell, erste Bytes, abgerechnete Menge, Listenpreis) schon als Zwischenstand geben, während Leseaufträge noch laufen.

## 6. Fallen bei der Erkundung

- Schlüsseldateien unter `~/.tmp` vor der Planung am Format prüfen, ohne den Wert auszugeben: `wc -c`, Präfix und Zeichenklasse per `grep -cE` (z. B. `sk_test_` = Zahlungsdienst-Testschlüssel). Grund: Der Dateiname sagt nicht zuverlässig, zu welchem Dienst der Schlüssel gehört; eine Abweichung als ersten Punkt melden und die wahrscheinlich gemeinte Datei nennen.
- Anbieter-Doku als Primärquelle direkt holen: Viele Doku-Seiten liefern `…/<seite>.md` und ein `llms.txt` per `curl`; mit `rg` nach Preis, Kopfzeilen und Datenhaltung filtern. Was sich so nicht belegen lässt, im Plan als ungeprüft kennzeichnen und Rechenbeispiele als Annahme ausweisen.
- Eine Nachricht des Nutzers, die während der Erkundung eintrifft, in denselben Plan einarbeiten und dabei die eigene Lesart eines mehrdeutigen Begriffs („lokales Modell“) gleich am Anfang nennen.

## 7. Kunde lädt selbst auf: Zahlung, Buchung, Geld zum Anbieter

### Bauform der Aufladung
1. Die Kunden-App holt beim Gateway mit ihrem Kundenschlüssel ein kurzlebiges Auflade-Ticket für den Betrag (nur der Hash liegt in der Datenbank, Grenzen und Höchstzahl offener Tickets je Kunde).
2. Der zentrale Bezahldienst (dort, wo Zahlungsdienst, Rechnungsprogramm, Mailversand und Kundenstammdaten schon liegen) löst das Ticket über eine eigene Dienst-Schnittstelle ein und nimmt Betrag und Kunde NUR aus der Antwort des Gateways. Grund: Der Kundencluster darf weder Betrag noch Kunde bestimmen.
3. Nach bestätigter Zahlung bucht der Bezahldienst beim Gateway mit einer Fremd-Kennung der Zahlung. Einmaligkeit sichern eindeutige Indizes in der Datenbank (Kennung, Ticket), kein Lesen vor dem Schreiben; dieselbe Kennung erneut liefert dieselbe Buchung zurück.
4. Erst nach der Buchung Rechnung und Mail. Scheitert das Buchen oder geht die Zahlungs-Meldung verloren, holt ein Hintergrundlauf mit wachsendem Abstand nach; dauerhafte Ablehnungen enden in „Klärung nötig“ statt in einer Endlosschleife.
5. Dienst-Schlüssel und Kundenschlüssel streng trennen (keiner gilt auf den Routen des anderen); fehlt der Dienst-Schlüssel, bleibt nur diese Schnittstelle zu, der Rest läuft.
6. Erstattung als eigene Buchungsart, die nur den bezahlten Teil senkt, nie das Gratis-Guthaben. Jeden Bericht-Filter prüfen, der Buchungsarten per Ausschluss auswählt (`art <> …`): eine neue Art rutscht dort sonst in die falsche Gruppe.
7. Beträge netto führen (Preise des Gateways sind netto), die Umsatzsteuer kommt auf der Bezahlseite obendrauf.

### Geld vom Kunden zum Anbieter
Der Nutzer fragt das als „sonst sagt der Anbieter Limit erreicht“. Die Antwort beginnt mit seinem Handgriff, nicht mit der Buchhaltung:
- Ein Zahlungsdienst leitet Kundengeld nicht an Anbieter weiter. Router und Sprachanbieter sind Vorkasse-Konten (meist in US-Dollar) mit Kartenzahlung und automatischer Nachladung unter einer Schwelle.
- Handgriff: je Anbieter einmal ein Startguthaben als Puffer und die automatische Nachladung von der Karte des Kontos einrichten, auf das der Zahlungsdienst auszahlt. Dann fließt das Geld ohne Handarbeit Kunde → Zahlungsdienst → Konto → Anbieter. Der Kunde zahlt im Voraus, der Anbieter kostet erst bei der Nutzung; der Puffer überbrückt nur die Auszahlungstage.
- Der Kunde kauft Euro-Guthaben, kein Kontingent bei einem bestimmten Anbieter. Welcher Anbieter Geld bekommt, steht erst bei der Nutzung fest: Geld fließt nach Verbrauch, die Marge entsteht je Anfrage (Verkauf minus Einkauf), und unverbrauchtes Guthaben ist bis dahin eine Verbindlichkeit mit Einkaufsrücklage.
- Das Gateway bekommt dafür: Anbieter-Art „Pauschale“ oder „nach Verbrauch“ (echte Kosten aus der Anbieter-Antwort übernehmen, wo sie genannt werden, sonst aus der Preistabelle), eine Geldfluss-Seite (eingezahlt, verbraucht, Marge, offenes Kundenguthaben, Rücklage), Überwachung des Guthabens je Anbieter mit Mail vor dem Leerlaufen und bei gescheiterter Nachladung. Leerer Anbieter = Anbieterfehler zu 0 € und die Meldung „Modell gerade nicht verfügbar“.
- Abzüge im Plan mit Quelle ausweisen: Gebühr des Zahlungsdienstes, Aufladegebühr des Anbieters, Währungsumrechnung, Monatsdeckel der Vorkasse je Tarif.
- „Die Marge soll beim Zahlungsdienst bleiben, der Rest direkt weiter“ geht nur mit einer eigenen Zahlkarte des Zahlungsdienstes als Zahlungsmittel der Nachladung. Per Lesezugriff prüfen, ob sie im Konto eingerichtet ist; sie braucht einen Antrag des Nutzers. Als Entscheidung vorlegen und den Bau so anlegen, dass beide Wege gleich funktionieren.
