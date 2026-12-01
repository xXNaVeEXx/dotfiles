# Hilfe-Bilder-Arbeiter: Start, Läufe, Abnahme

Gilt für Wellen, in denen Arbeiter Hilfe-Seiten (Schulungen) mit Bildschirmfotos versorgen — Computer und Handy je Schritt, aus dem Objektspeicher. Kurzpakete, die nicht im Brief stehen, hier nachlesen statt neu erfinden.

## Vorbiegung: was der Leitstand vorher selbst festgezurrt haben muss

- Die Grundlage (Speicherweg, Handy-Projekt, Upload-/Download-Skript, Bau-Wächter-Erlaubnis) ist EIN eigener PR und gemergt oder mindestens als PR offen, auf den die Arbeiter aufsetzen. Arbeiter nie auf einem uncommitteten Grundlagenstand starten: fünf Worktrees mit halbfertiger Grundlage ergeben fünf verschiedene Fehlerbilder.
- Der Beweislauf für EINEN Bereich (Computer + Handy) ist durch und angesehen: Schärfe, Störer (Push-Balken, Hinweis-Karten), Lizenz-Overlay. Erst dann als Muster in den Brief.
- Jedem Arbeiter-Worktree liegt der Lizenz-Schlüssel (`apps/<app>/license-private.pem`, gitignored) UND die geladenen Bestandsbilder bereit, sonst zeigt jeder Schritt entweder „Lizenz erforderlich“ oder den Platzhalter des Vorgängers.
- Die E2E-Umgebung hat genug RAM-Sperren: Bildläufe sind E2E-Klasse (ein Slot, ≥ 6,5 GB frei). Liefern Arbeiter ihre Specs nur (ohne eigenen Lauf) und fährt der Leitstand die Läufe seriell, bleibt genau EIN Build gleichzeitig auf der Maschine — bei 30 GB und fremden Dauersitzungen sonst nicht möglich.

## Brief: was hineingehört

- Datei mit den Regeln für alle (Namensschema, Beispieldaten, Seed-Helfer, Speicherweg, i18n-Pflicht, Bericht) als Datei im Planordner; im Task steht nur „Lies <Pfad> und arbeite sie ab“. Je Arbeiter eine kurze Paketdatei mit seiner Bereichsliste (Bereich, Anzahl Schritte, Besonderheiten wie Erweiterungs-Schalter oder „Keine Firma“-Falle).
- Reihenfolge im Brief: Beispieldaten-Samen schreiben → Spec (ein `test()` je Abschnitt, `:visible`-Selektoren, Zeitlimits ≤ 120 s) → Seite auf `.webp` + `screenshotMobileSrc` umstellen → i18n in allen Sprachen → KI-Hilfe-Texte neu erzeugen → Jest/Tsc → Commit (Conventional Commits, Betreff ≤ 72) → Bericht.
- Was ein Arbeiter NICHT tut: hochladen (macht der Leitstand mit dem Manifest), pushen/PR öffnen, an der Grundlage drehen, fremde Bereiche anfassen.
- Zeitlimit beim Start setzen (großes Paket mit eigenem Bildlauf ≥ 3 h; ohne eigenen Lauf 90 min reichen), Modell per `model` setzen, sonst erbt der Arbeiter das Leitstand-Modell.
- Alt-Verweise auf `.png` in Seiten können auf Bilder zeigen, die es nie gab (seit jeher Platzhalter) — das im Brief sagen, damit niemand nach „verlorenen“ Dateien sucht.

## Arbeiter liefert nur die Spec, der Leitstand fährt die Läufe

Vorzugsweg bei knappem RAM: der Arbeiter schreibt Spec + Seiten-Umstellung + i18n und beendet; der Leitstand startet die Läufe seriell über die RAM-Sperre. Vorteile: genau ein Build auf der Maschine, Abbruch-Reste (hängende Attrappen-Ports) landen beim Leitstand, der sie kennt.

- Lauf-Skript pro App mit eigenem Port-Satz (App-Port, ein Port je Attrappe), Port-Kollision mit fremden Läufen sonst sicher. Ports nach jedem Abbruch freimessen (`ss -ltnp`), Attrappen-Prozesse gezielt per PID beenden, dann neu starten. Ein Port-Konflikt bricht den Lauf sofort, ohne dass ein Test lief.
- Bildlauf einer App: `HILFE_RUN=1 pnpm exec playwright test --project=hilfe --project=hilfe-mobile -g "<Abschnitt>"`; `DATABASE_URL` aus `.env.local` exportieren (läd der Runner nicht), `E2E_WEBSERVER_TIMEOUT` hoch, `CI=1` (sonst fotografiert man einen fremden Server auf demselben Port).
- Nach dem Lauf angesehen: pro Bereich mindestens ein Desktop- und ein Handy-Bild öffnen (verkleinert auf ~1200 px bzw. ~500 px), Schärfe, Markierung sitzt, kein Störer, keine Platzhalter-Kante.

## Abnahme je Arbeiter

- Diff lesen: Spec existiert, Seite verweist auf `.webp` und `screenshotMobileSrc`, i18n-Schlüssel in allen Sprachen, erzeugte Hilfe-Texte aktuell.
- Lauf grün, Bilder vorhanden und angesehen. Fehlende Bilder: wenn der Zustand künstlich wäre (Fehlermeldung, gebuchtes Guthaben), als Platzhalter gelten lassen und im Bericht festhalten; sonst nachfotografieren.
- Hochladen + Manifest durch den Leitstand, ein Commit je App, PR, Bau-Wächter muss grün sein (Manifest zählt zum App-Verzeichnis, löst den Neubau aus).
