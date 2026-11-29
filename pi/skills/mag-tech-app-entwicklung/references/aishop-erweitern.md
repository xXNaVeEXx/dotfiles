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

## 4. Fragen, die jeder solche Plan beantworten muss

- Rückfall: Was passiert bei leerem Guthaben, nicht erreichbarem Gateway oder Anbieterfehler? Gibt es einen kostenlosen lokalen Dienst, als Rückfall-Baustein vor die Fabrik setzen und den Wechsel sichtbar machen (nie still).
- Reichweite des Rückfalls prüfen: Der KI-Chat selbst braucht Guthaben. Ein Rückfall hilft bei leerem Guthaben nur Funktionen ohne Sprachmodell-Aufruf — das im Plan ausdrücklich sagen.
- Kunden ohne den lokalen Dienst: Sie gewinnen die Funktion über das Gateway, haben aber keinen Rückfall.
- Verfügbarkeit hat genau eine Entscheidungsstelle (`pruefeSprachVerfuegbarkeit` für Sprache); neue Gründe dort ergänzen, nicht daneben.
- Getrennte Einstellungen je Dienst, wenn Kennungen nicht übertragbar sind (z. B. Stimmen).
- Datenschutz und Kostenstruktur des Anbieters als Entscheidung an den Nutzer geben: Verlassen Daten Dritter das Haus, gibt es einen EU-Endpunkt, entstehen Fixkosten ohne Nutzung, welcher Aufschlag gilt.
- Erste Etappe ist immer eine Probe mit einem Testschlüssel: echte Antworten für Schema-Tests aufzeichnen, Latenz messen, klären, woher die abrechenbare Menge kommt (selbst zählen statt dem Client zu trauen).

## 5. Fallen bei der Erkundung

- Schlüsseldateien unter `~/.tmp` vor der Planung am Format prüfen, ohne den Wert auszugeben: `wc -c`, Präfix und Zeichenklasse per `grep -cE` (z. B. `sk_test_` = Zahlungsdienst-Testschlüssel). Grund: Der Dateiname sagt nicht zuverlässig, zu welchem Dienst der Schlüssel gehört; eine Abweichung als ersten Punkt melden und die wahrscheinlich gemeinte Datei nennen.
- Anbieter-Doku als Primärquelle direkt holen: Viele Doku-Seiten liefern `…/<seite>.md` und ein `llms.txt` per `curl`; mit `rg` nach Preis, Kopfzeilen und Datenhaltung filtern. Was sich so nicht belegen lässt (meist Preise), im Plan als ungeprüft kennzeichnen und Rechenbeispiele als Annahme ausweisen.
- Eine Nachricht des Nutzers, die während der Erkundung eintrifft, in denselben Plan einarbeiten und dabei die eigene Lesart eines mehrdeutigen Begriffs („lokales Modell“) gleich am Anfang nennen.
