# Rundenprüfung: sechs Anzeigen, die still falsch werden

Ergänzt `statusseite.md` (Pflege der Seite) und `kontingent-hochrechnung.md`. Jede Kontrollrunde des Leitstands prüft
die Punkte 1 bis 5, bevor die Meldung an den Nutzer geht; Punkt 6 gilt, sobald ein Prüfschritt wegen fremder Dateien
rot wird. Allen gemeinsam: Die Anzeige wirkt gesund, während der Stand dahinter falsch oder stehen geblieben ist. Auch
der Auftrag „halte die Statusseite aktuell“ beginnt mit Punkt 1 und 2, nicht mit dem Neuerzeugen der Seite.

## 1. Summenzeile der Statusseite gegen eine eigene Zählung halten

1. Den Fortschritt aus der Zählung des Queue-Werkzeugs nehmen (Übersicht je Welle und Spur) und je Queue gegenzählen,
   aber nur Zellen, die GENAU das Statuswort sind:
   `awk -F'|' '/^\| <ID-Präfix>/{n++; c=$(NF-1); gsub(/^ +| +$/,"",c); if (c=="fertig") f++} END{print f"/"n}' <QUEUE.md>`.
   Nicht mit `grep -c '| fertig'` zählen. Grund: Das zählt Zellen wie „fertig gebaut, wartet auf Endlauf“ mit, und dann
   meldet der Leitstand selbst mehr Fortschritt, als es gibt; die Zahl im nächsten Bericht ausdrücklich berichtigen.
2. Dieselbe Zahl aus der erzeugten Seite lesen (Text des Platzhalters `{{queue:<Sektion>}}`).
3. Weichen sie ab, die Statuszellen suchen, die das Wort enthalten, aber nicht damit beginnen:
   `awk -F'|' '{c=$(NF-1); gsub(/^ +| +$/,"",c); if (c ~ /fertig/ && c !~ /^fertig/) print $2"|"c}' <QUEUE.md>`.
4. Ursache im Renderer beheben, nicht in den Zellen: Das ERSTE Wort der Zelle entscheidet über die Art. Nur wenn es
   kein Statuswort ist, die ganze Zelle durchsuchen, und dann zuerst nach Fehler, Abnahme, Arbeit und „offen“, erst
   zuletzt nach „fertig“. Grund: Spuren schreiben Freitext wie „prüfen: Worker fertig, Review folgt“ oder „Stufe 1
   fertig; Stufe 2 offen“; eine Teilwort-Suche über die ganze Zelle zählt solche Pakete als fertig, und die Seite
   meldet mehr Fortschritt, als es gibt.
5. Vor dem Austausch des Renderers alte und neue Einordnung über ALLE Queue-Zeilen vergleichen (beide Fassungen der
   Funktion laden, jede Statuszelle durch beide schicken, Abweichungen ausgeben). Nur die gesuchten Zellen dürfen sich
   ändern. Dann atomar ersetzen (`.new`, `python3 -m py_compile`, `mv`) und die Seite neu erzeugen.
6. Fragt der Nutzer, was noch offen ist, die Zahlen aller Wellen aus dem Queue-Werkzeug nennen (fertig, offen je
   Welle, danach folgende Phasen), nicht nur die laufende Welle.

## 2. Kopf der Übersicht: oben nur, was jetzt gilt

1. Den obersten Abschnitt („Stand in Kürze“) von oben lesen. Stehen dort Meldungen mit altem Datum vor dem heutigen
   Stand, wirkt die ganze Seite veraltet, auch wenn die Zahlen darunter live sind.
2. Oben in dieser Reihenfolge: ein Punkt „Jetzt“ nur aus Live-Platzhaltern (Zahlen und laufende Pakete je Spur), ein
   Punkt „Zuletzt (<Datum, Uhrzeit>)“ von Hand, dann Kontingent mit Live-Wert und offener Frage an den Nutzer, dann
   laufende Sonderarbeit und Störungen.
3. Erledigte Meldungen in einen eigenen Abschnitt am Dateiende verschieben („Ältere Meldungen“) und Live-Platzhalter
   aus ihnen entfernen. Grund: Ein Platzhalter in einem alten Satz zeigt den heutigen Wert unter einem alten Datum.
4. Beim Umbau den ganzen Text nach Sätzen mit festem Datum oder fester Zahl durchsehen (Wochenende, Grenzwert, „läuft
   seit …“, Rechnername, Checklisten-Haken abgeschlossener Phasen) und sie berichtigen oder zeitlos fassen. Ändert der
   Nutzer einen Grenzwert, die alte Zahl in der ganzen Datei suchen (`grep -n '<alte Zahl> %'`), nicht nur im Kopf.
5. Dem Nutzer sagen, was live ist (Zahlen, Takt des Timers) und was nur je Runde erneuert wird (der Handtext).
6. Datum und Uhrzeit für jeden Handtext, jeden Eintrag in Stand- und Entscheidungsdatei und jeden Auftrag an eine
   Spur im selben Befehl mit `date '+%d.%m %H:%M'` holen, nie aus dem Verlauf schätzen. Grund: Nach einer Faltung des
   Kontexts oder einem Wecken durch den Watchdog liegt die letzte bekannte Uhrzeit Stunden zurück; ein falsch
   datierter Eintrag verfälscht die Hochrechnung des Kontingents und die Reihenfolge im Journal.

## 3. Läuft der Einbau wirklich noch – und merkt die Spur, wenn er fertig ist?

Führt eine Spur ein Paket als „integrieren“ oder wartet sie laut Journal auf einen Einbau oder Endlauf, je Runde
belegen, dass der Prozess lebt:

- letzte Zeilen und Änderungszeit des Einbau-Logs, pid aus der pid-Datei mit `ps -p <pid>`, Statuszelle in der Queue;
- Kindprozesse der Spur-Sitzung (`ps --ppid <pi-pid>`): Wartet dort nur ein langer Warte-Wecker, obwohl kein Einbau
  läuft, steht die Spur.

Endet das Log mit einem Abbruch durch ein Signal und ist die pid weg, die Spur sofort anweisen: Einbau abgekoppelt neu
starten (`setsid nohup …`), Ursache in einer Journalzeile festhalten. Grund: Ein Einbau, der als Hintergrundauftrag der
Sitzung läuft, wird mit dessen Prozessgruppe beendet; der Warte-Wecker der Spur wartet dann bis zu seinem Höchstwert
auf nichts, und alle davon abhängigen Pakete stehen mit.

Der umgekehrte Fall: Das Log des Schlusstests trägt schon die Endmarke (Exit-Zeile mit Code 0), die Statuszelle sagt
aber noch „wartet auf Endlauf“, und die Schlusstest-Plätze sind leer. Dann schläft die Spur auf ihrem langen Wecker.
Sie sofort anstoßen (Einbau starten, den nächsten wartenden Schlusstest auf den freien Platz) und die Regel nennen:
Solange ein eigener Schlusstest oder Einbau läuft, weckt sich die Spur spätestens alle 10 min und prüft das Log auf
die Endmarke. Grund: Ein abgekoppelter Lauf meldet sein Ende nicht an die Sitzung; ohne kurzen Wecker bleiben nach
jedem Schlusstest beide knappen Plätze bis zum nächsten langen Wecker leer.

Als Endmarke zählt nur die Ergebniszeile des GANZEN Laufs (Gesamtergebnis am Dateiende oder die Exit-Zeile des
Lauf-Skripts), nie die Endmarke eines einzelnen Schritts. Vor der Meldung „Testlauf bestanden“ prüfen, ob der Prozess
des Laufs noch lebt (`ps -eo pid,etime,cmd | grep '<queue-werkzeug> check'`), oder die Schritt-Zeilen im Log gegen
die Schrittliste des Plans halten. Grund: Jeder Schritt schreibt seine eigene Endmarke mit Code 0; wer die letzte
davon liest, meldet einen noch laufenden Lauf als bestanden. Ist das passiert, im nächsten Bericht ausdrücklich
berichtigen und den Eintrag in der Stand-Datei mit „Berichtigung“ nachziehen.

Bricht ein Schritt auf dem entfernten Bau-Rechner mit dem Abbruchcode 255 ab, oder melden die Spuren mehrere solche
Abbrüche kurz nacheinander, die Deutung der Spur nicht übernehmen, sondern selbst belegen:

1. Das Ende des Schritt-Logs lesen. Steht dort, dass der Rechner nicht mehr antwortet, ist die Verbindung weg; 255 ist
   der Code des Fernzugriffs selbst, kein Testfehler und kein Zeichen für Last.
2. Die Erreichbarkeit prüfen (Status des VPN, ein kurzer Fernzugriff mit Zeitgrenze) und in der Startzeile der
   laufenden Schritte lesen, auf welchem Rechner sie jetzt bauen. Fällt der Bau-Wrapper auf einen Ausweich-Rechner
   mit nur einem Bau zugleich zurück, laufen alle Schlusstests beider Spuren hintereinander.
3. Beiden Spuren im selben Auftrag sagen: Der Rechner ist weg; ein Schritt mit diesem Code wird wiederholt, nie
   nachgearbeitet; es läuft ein Bau zugleich; die Reihenfolge für den Einzelplatz (zuerst, woran die meisten Pakete
   hängen: laufende Schlusstests, dann wartende Einbauten, dann Wiederholungen, zuletzt neue Worker-Läufe); kein
   laufender Lauf wird abgebrochen.
4. Dem Nutzer den Handgriff nennen (Rechner einschalten) und die Folge in Zahlen (wie lange ein Einbau jetzt dauert).
5. Meldet der Nutzer den Rechner zurück: Erreichbarkeit und freien Speicher dort selbst prüfen, dann beiden Spuren
   ausdrücklich sagen, welche Notregeln damit enden (ein Bau zugleich, kein zweiter schwerer Schritt) und welche
   bleiben (Obergrenze der Modell-Läufe, Zweitprüfung, Wiederholen bei Abbruchcode 255); laufende Bauten auf dem
   Ausweich-Rechner laufen dort zu Ende. Grund: Der Bau-Wrapper wechselt von selbst zurück, die Spuren halten die
   Notregeln aber weiter ein, bis sie jemand aufhebt.

Grund: Die Spuren deuten den Abbruch als Überlast durch zu viele gleichzeitige Läufe und drosseln sich selbst oder
arbeiten ein gesundes Paket nach; der Ausfall bleibt über Stunden unbemerkt, weil der Ausweich-Rechner still
weiterbaut.

Dreht ein Einbau mehrere Runden, weil sich der gemeinsame Zweig währenddessen bewegt (jede Runde ein voller
Schlusstest), die Spuren beim Einbau abwechseln lassen: Haben beide etwas einbaufertig, wartet die eine, bis das
Paket der anderen drin ist. Die Regel nur für diesen Fall fassen; hat nur eine Spur etwas bereit, baut sie sofort ein.

Ändert der Leitstand Vorgaben für laufende Schlusstests (Speicherdeckel, Job-Zahl), im selben Satz sagen, dass
laufende Läufe zu Ende laufen. Grund: Die Spur bricht sonst einen fast fertigen Lauf ab, um die neue Vorgabe zu
erfüllen.

## 4. Kontingent: alle Grenzen der Ablesung lesen

1. Die Rohablesung ansehen, nicht nur die Zeile des eigenen Tor-Skripts:
   `jq -c '.limits[] | {label, p: (.percent*100|floor), resetsAt}' <ablesung>.json`.
2. Gibt es neben der allgemeinen Wochengrenze eine eigene Grenze für ein Modell, festhalten, welche Sitzung auf diesem
   Modell läuft (Leitstand, Spuren, Worker), und beide Werte in Bericht und Statusseite nennen. Grund: Ein Tor, das nur
   die erste Grenze prüft, lässt weiterlaufen, während die Grenze des Leitstand-Modells voll läuft; dann bauen die
   Spuren ohne Aufsicht weiter.
3. Steigt der Wochenwert zwischen zwei Runden deutlich schneller als im Tagesschnitt, die Hochrechnung sofort
   berichtigen und belegen, wer verbraucht: über alle Sitzungsdateien mit Änderung seit dem letzten Messpunkt
   (Hauptsitzungen und die der Unter-Agenten) die Kosten je Antwort summieren und nach Arbeitsordner und Modell
   gruppieren (Feld `usage.cost.total` der Antwort-Zeilen, `cwd` aus dem Kopf der Datei, nur Zeilen ab dem Messpunkt).
   Im Bericht die Anteile je Projekt als grobe Werte nennen. Kommt der Anstieg überwiegend von anderen Projekten auf
   demselben Konto, sie nicht anfassen; dem Nutzer den Hebel nennen (dort bremsen oder ein günstigeres Modell wählen)
   und sagen, was ohne Antwort gilt. Grund: Ohne die Aufteilung drosselt der Leitstand die eigenen Spuren, obwohl sie
   nur einen kleinen Teil verbrauchen, und der Nutzer sucht die Ursache am falschen Ort.
4. Läuft der Leitstand auf einem Modell mit eigener, knapper Grenze: Kontrolltakt nicht verkürzen und den Kontext
   klein halten, statt die Seite öfter von Hand zu erneuern.
5. Fällt der Wochenwert ohne eigenes Zutun deutlich, frisch messen und die Rücksetzzeit vergleichen. Ist sie
   unverändert, gilt der neue Wert als Zurücksetzen durch den Nutzer: jede Bremse, die nur wegen der nahenden Grenze
   galt, bei beiden Spuren ausdrücklich aufheben (sie halten sie sonst weiter ein), Nutzer-Liste und Übersicht
   umstellen und im Bericht sagen, dass die Änderung nicht vom Leitstand kam und welches Risiko bleibt. Weiter nach
   „Nutzer sagt, das Kontingent sei wieder da“ in `kontingent-hochrechnung.md`.
6. Enden Worker kurz vor oder nach einem solchen Sprung mit einer Drosselungs-Meldung, das als Ratenlimit des
   Anbieters einordnen (Zeitraum aus dem Proxy-Protokoll nennen), nicht als Fehler des Pakets; die Spur schließt die
   gesicherte Arbeit mit einer Fortsetzung ab.
7. Die Hochrechnung im Bericht mit ihrer Messstrecke nennen (seit wann, wie viele Punkte) und bei jeder Runde aus dem
   längeren Abschnitt neu rechnen. Grund: Der Wert über eine oder zwei Stunden schwankt um ein Mehrfaches, wenn auch
   andere Projekte das Konto nutzen; eine Uhrzeit ohne diese Angabe liest der Nutzer als Zusage.
8. Meldet die Wache, dass ein Anbieter kurz vor seiner Grenze steht, während noch Läufe von ihm laufen: neue Starts
   sofort stoppen, nicht erst am Tor. Grund: Laufende Läufe halten nicht an und tragen den Wert allein über die
   Grenze. Vor der Ansage die jüngste Regel für „Tor zu“ in der Entscheidungsdatei UND den Satz dazu in der Übersicht
   lesen und die Ansage daran ausrichten; weicht sie ab, Entscheidung und Übersicht im selben Zug ändern. Grund: Über
   mehrere Sperren entstehen verschiedene Fassungen („die Pakete bleiben zurück“ gegen „der andere Anbieter baut sie
   mit“); die Spur bekommt sonst eine Regel, die dem widerspricht, was der Nutzer auf der Statusseite liest. Bewährte
   Fassung, wenn auch der andere Anbieter knapp ist: Begonnene Pakete macht der andere fertig (Nacharbeit mit seinem
   einen Modell, Prüfung des Fix-Diffs mit dem anderen), damit ihre Arbeitsordner nicht tagelang veralten; nicht
   begonnene bleiben zurück, solange der andere eigene bereite Pakete hat; Prüfungen und Nacharbeiten gehen vor neuen
   Bau-Paketen.

## 5. Wartet Arbeit, obwohl ein Platz frei ist?

1. Laufende Worker aus dem Lauf-Register zählen, nicht aus der Queue, und gegen die Obergrenze halten. Gilt die
   Obergrenze nur für den knappen Anbieter, das Modell je Lauf mit ausgeben und nur dessen Läufe zählen. Ist ein Platz
   frei und stehen in der Queue Pakete mit „prüfen“, „wartet auf Slot“ oder einer bereiten Nacharbeit, den Grund
   belegen: das Start-Werkzeug der Spur selbst fragen (`<queue-werkzeug> next <Spur>`). Es nennt das Tor, das sperrt
   (Kontingent, Arbeitsspeicher, Abhängigkeit). Als Leitstand dabei immer einen eigenen Sperr-Ordner benutzen (die
   Umgebungsvariable des Werkzeugs für den Sperr-Ordner auf einen Wegwerf-Ordner setzen, danach löschen). Grund: Die
   Abfrage ist kein reines Lesen; sie reserviert die angebotenen Pakete einige Minuten für die abgefragte Spur. Die
   andere Spur zählt diese Reservierung als belegten Platz und sieht „Anbieter voll“, obwohl ein Platz frei ist, und
   die Probe des Leitstands erzeugt genau den Stau, den sie sucht. Meldet eine Spur „voll“ bei weniger Läufen im
   Register als erlaubt, zuerst die Reservierungsdateien im Sperr-Ordner ansehen (Zeitstempel, Paketliste); eine
   Reservierung aus einer eigenen Probe atomar leeren.
2. Nennt das Start-Werkzeug eine andere Zahl laufender Läufe als das Register, oder bietet es für ein Paket ein
   anderes Modell an als dessen Modell-Spalte, zählt seine eigene Zählung falsch. Die Zeilen suchen, die es zählt,
   und gegen das Register halten. Zwei häufige Ursachen:
   - Die Zählung sucht den Modellnamen irgendwo in der Statuszelle, und die Zelle eines Laufs des anderen Anbieters
     nennt das Prüfmodell im Freitext („nacharbeit läuft (<anderes Modell> Run <kennung>; <Prüfmodell>-Prüfung Mängel
     …)“). Im Werkzeug beheben, nicht in den Zellen: Der Modellname zählt nur DIREKT hinter der Lauf-Kennung
     (`\b[0-9a-f]{8}(?:-[0-9a-f]{4,12})*\s+(<modellnamen>)\b`). Das neue Muster mit einigen echten Zellen prüfen
     (zählt / zählt nicht, auch die lange Kennung mit Bindestrichen), den Selbsttest des Werkzeugs fahren, atomar
     ersetzen, danach die Zählung des Werkzeugs gegen das Register halten und beiden Spuren das Zellenformat nennen.
   - Eine Zelle nennt einen laufenden Lauf ohne Kennung („nacharbeit läuft (<modell>-Worker, Brief …)“). Dann sieht
     die Zählung ihn nicht, und es laufen mehr Läufe des knappen Anbieters als erlaubt. Die Zelle über den
     Status-Befehl des Werkzeugs berichtigen, nichts abbrechen, beiden Spuren die Regel nennen: Zelle SOFORT beim
     Start als „läuft <Kennung> <modell>“, Freitext dahinter, und vor jedem Start das Start-Werkzeug fragen.
   Grund für beides: Zählt das Werkzeug falsch, bleiben Pakete des knappen Anbieters liegen, es weicht auf das
   falsche Modell aus, oder die Obergrenze wird überschritten.
3. Hält eine Spur Pakete zurück, weil sie einen Anbieter für gesperrt hält, ihre Annahme gegen die Messung halten
   (Zellen wie „wartet: Tor zu“ suchen, dann das Tor-Skript fragen). Ist das Tor offen, die Spur die Zellen
   berichtigen und nach der Reihenfolge des Start-Werkzeugs starten lassen. Grund: Die Spur merkt sich eine Sperre
   aus einer früheren Anweisung und prüft sie nicht neu, wenn das Kontingent zurückgesetzt wurde.
4. Sperrt das Speicher-Tor nur, solange ein Build auf demselben Rechner läuft: die Spur anweisen, das Tor in kurzen
   Abständen (etwa 10 min) neu zu prüfen, solange Prüfungen oder Nacharbeiten warten, und die Reihenfolge der
   wartenden Arbeit nennen. Grund: Die Spur prüft das Tor einmal und legt sich dann mit ihrem langen Wecker schlafen;
   der Speicher ist Minuten später wieder frei, der Platz bleibt aber bis zum Wecker leer.
5. Sind alle Plätze belegt, je Spur zählen, wer sie hält (Arbeitsordner je Lauf im Register der Spur zuordnen). Hält
   eine Spur alle und wartet bei der anderen Arbeit seit mehr als einer Runde (Zellen „wartet auf Prüfung“, „wartet
   auf Platz“; letzte Journalzeile der wartenden Spur ist Stunden alt), die Plätze teilen: Solange die andere Spur
   wartende Arbeit für den knappen Anbieter hat, hält jede Spur höchstens einen Platz. Laufende Worker laufen zu
   Ende; die abgebende Spur startet nach dem ersten fertigen Lauf keinen neuen (auch keinen Prüfer und keine
   Nacharbeit), bis auch der zweite fertig ist oder die andere Spur „keine wartende Arbeit“ meldet. Im selben Auftrag
   ausdrücklich sagen: Danach hält JEDE Spur einen Platz, nicht null; sobald ihr eigener Zähler auf null steht,
   startet auch die abgebende Spur wieder genau einen Lauf. Der wartenden Spur die Reihenfolge für den Platz nennen
   (kurze Prüfungen, die Ketten entsperren, zuerst; schwerste Funde vor leichten) und sie das Register in kurzen
   Abständen prüfen lassen. In der nächsten Runde bei BEIDEN Spuren belegen, dass je ein Lauf läuft. Grund: Jede Spur
   füllt freie Plätze sofort selbst nach; eine eingebaute Fairness-Regel des Start-Werkzeugs greift oft nur in einer
   Betriebsart und ist nach einem Umschalten außer Betrieb. Und die abgebende Spur liest „starte keinen neuen“ als
   Startverbot ohne Ende; dann steht nach der Teilung sie ohne Lauf, und ein Platz bleibt wieder leer.
   Die Startbedingung der wartenden Spur kommt NUR aus dem Register: weniger Läufe des knappen Anbieters als erlaubt
   UND eigener Zähler null. Die Abgabe nie an ein Zeichen der abgebenden Spur binden (Journalzeile „Platz frei“,
   „nach meinen zwei Prüfungen“) und ihr keinen Vorgriff auf den frei werdenden Platz einräumen. Ihre kurzen
   Prüfungen, die fertig gebaute Pakete zum Einbau freigeben, laufen auf ihrem EINEN Platz vor neuen Bau-Paketen;
   einen zweiten Lauf startet sie nicht, solange die andere Spur einen hat oder starten will. Grund: Die abgebende
   Spur findet nach jeder Prüfung die nächste dringende Prüfung oder Nacharbeit, das Zeichen kommt nie, und die
   wartende Spur steht über Stunden ohne Lauf, obwohl ihr Journal die Regel genau befolgt. Hat eine eigene Regel
   die Abgabe so gebunden, sie in der Entscheidungsdatei berichtigen und dem Nutzer den Fehler nennen.
6. Laufen nach einem Start-Rennen (beide Spuren starten in derselben Minute) mehr Läufe als erlaubt, nichts
   abbrechen, aber die Start-Sperre NICHT als bloße Schwelle für beide aussprechen („kein Start, bis höchstens ein
   Lauf übrig ist“), sondern sofort mit der Teilung aus Schritt 5: wer den nächsten freien Platz bekommt. Grund: Die
   Schwelle bindet nur die Spur, die wartet; die Spur, die die Plätze hält, füllt jeden frei werdenden Platz in
   derselben Minute nach (Prüfer nach Worker, Nacharbeit nach Prüfer), der Zähler fällt nie unter die Schwelle, und
   die andere Spur steht über Stunden.
7. Der wartenden Spur zugleich Arbeit geben, die ohne den knappen Platz geht: Nacharbeiten ohne schwerste Funde mit
   dem Modell des anderen Anbieters, danach prüft das starke Modell nur den Nacharbeit-Diff. Nacharbeiten mit
   schwersten Funden bleiben beim starken Modell.
   Dasselbe gilt für Prüfungen, sobald der andere Anbieter wieder offen ist. Stehen in einer Spur mehrere Zellen
   „Prüfer, sobald Platz frei“ hintereinander, die Prüfungen nach dem BAU-Modell verteilen: Was ein Modell des
   knappen Anbieters gebaut hat, prüft der freie Anbieter sofort; nur was dessen stärkstes Modell gebaut hat, prüft
   das zweite Modell des knappen Anbieters; der Fix-Diff einer Nacharbeit geht an den Prüfer zurück, der die Funde
   gemeldet hat. Grund: Die Spur behält die Prüfer-Zuteilung aus der Zeit, in der der andere Anbieter gesperrt war,
   und reiht alle Prüfungen hinter ihrem einen Platz auf; fertig gebaute Pakete und alles, was daran hängt, stehen
   dann stundenlang, obwohl ein Prüfer bereitsteht.
8. Meldet eine Spur „alle Plätze belegt“, die Läufe, die sie aufzählt, gegen das Register mit Modellspalte halten.
   Grund: Die Spur liest Ordnernamen aus dem Register und zählt Läufe des anderen Anbieters als belegte Plätze mit;
   der Platz bleibt dann leer, obwohl ihr eigenes Journal schlüssig klingt.
9. Sind die Plätze des Anbieters mit Abstand frei, während der andere an seiner Grenze steht und dort schon Läufe
   laufen: das nächste Paket des knappen Anbieters als Leitstand-Ausnahme mit dem günstigeren Modell des freien
   Anbieters bauen lassen und die Zweitprüfung dessen anderem Modell geben. Grund: Ein weiterer Start beim knappen
   Anbieter schießt über dessen Grenze, weil laufende Läufe nicht anhalten.
10. Sind nicht die Modell-Plätze knapp, sondern die Plätze für den Schlusstest (fertig gebaute Pakete „warten auf
    Endlauf-Platz“, während ein Modell-Platz frei ist): zählen, wie viele offene Pakete an den wartenden hängen
    (Ausgabe des Start-Werkzeugs: „wartet <Paket>: Abhängigkeiten …“ zählen und nach Vorgänger gruppieren). Hängt der
    Rest der Queue daran, die Pflicht-Zweitprüfung vorziehen: Sie startet, sobald die Abnahme bestanden ist, schon
    während des Wartens auf den Schlusstest, eine Prüfung zugleich auf dem freien Modell-Platz. Wird der Schlusstest
    danach rot und braucht einen Fix, prüft dasselbe Prüfmodell nur den Fix-Diff nach. Eingebaut wird weiter erst mit
    grünem Schlusstest UND bestandener Prüfung. Grund: Sonst liegen Prüfung und Schlusstest hintereinander in derselben
    Warteschlange, der Modell-Platz bleibt leer, und jedes Paket verliert die Dauer eines Schlusstests zweimal.
    Einen weiteren Schlusstest-Platz auf einem Rechner, den der Nutzer entlastet haben wollte, nicht von selbst
    öffnen; im Bericht als Möglichkeit nennen.
    Wurde seit Stunden nichts eingebaut, obwohl mehrere Pakete gebaut sind, zuerst die Bau-Aufrufe mit ihrer Laufzeit
    auflisten (`ps -eo pid,etime,cmd | grep <bau-wrapper>`) und in den jüngsten Schritt-Logs die Wartezeilen auf
    einen Bau-Platz lesen. Stehen Tests der Arbeiter, Schlusstests und Einbauten in derselben Schlange und bewegt
    sich jeder Schritt, ist das Andrang und kein Hänger: dem Nutzer genau so melden, mit der Zahl der fertig gebauten
    Pakete, die auf Prüfung oder Einbau warten.
11. Quittung als Journalzeile verlangen und in der nächsten Runde am gestarteten Lauf belegen. Nennt eine Zelle noch
    „läuft <Kennung>“, das Register aber den Lauf nicht mehr, den Zustand dieses einen Laufs im Register nachlesen
    (`jq '{state, error}' <lauf-ordner>/status.json`: beendet, nie gestartet oder am Zeitlimit gescheitert), bevor
    ein Hänger gemeldet wird. Ist ein Prüflauf seit mehr als ein paar Minuten beendet und die Zelle sagt weiter
    „prüfen läuft“, das Urteil selbst nachlesen und der Spur nennen. Enthält die
    Ausgabedatei des Prüfers kein Urteil, sondern nur den Text eines nachgelagerten Lernpasses, steht das Urteil im
    Mitschnitt des Laufs (`<sitzungsordner>/subagent-artifacts/<runId>_<agent>_transcript.jsonl`, nach dem
    Urteilswort suchen). Die Spur anweisen: Urteil in eine eigene Datei sichern, einbauen oder nacharbeiten, nächste
    Prüfung starten, und künftig immer den Mitschnitt lesen, wenn die Ausgabedatei kein Urteil hat. Grund: Die
    Ausgabedatei hält nur die LETZTE Antwort des Laufs; läuft danach noch ein Lernpass, überschreibt er das Urteil,
    die Spur findet nichts Auswertbares und wartet, während der Platz und alle abhängigen Pakete stehen.
    Steht im Register „gescheitert“ mit einer Zeitlimit-Meldung, die Spur sofort anweisen: Baumstand als
    Zwischen-Commit sichern, Bericht und Abnahme lesen (oft ist das Paket schon vollständig), nur für einen echten
    Rest EINE Fortsetzung starten, und das Register künftig spätestens alle 10 min gegen ihre „läuft“-Zellen halten.
    Grund: Ein Lauf, der am Zeitlimit endet, weckt die Spur nicht zuverlässig; die Zelle bleibt über Stunden auf
    „läuft“, und der Platz steht leer.
    Enden an einem Tag mehrere Läufe am Zeitlimit, die Ursache in ihren Logs suchen, bevor die Pakete als zu groß
    gelten: die Wartezeilen auf einen Bau-Platz zählen. Wartet jeder Bau lange auf einen der knappen Bau-Plätze, die
    Zeitlimits der Start-Formel im Queue-Werkzeug je Größenklasse anheben (Selbsttest, atomar ersetzen, Entscheidung
    festhalten) und beiden Spuren sagen, dass die neuen Werte für neue Starts gelten. Grund: Warten auf einen
    Bau-Platz kostet kein Kontingent; jede Fortsetzung lädt dagegen den ganzen Verlauf des Arbeiters neu und kostet
    ein Vielfaches.
12. Dem Nutzer den Engpass und den einen Handgriff nennen, der ihn löst (z. B. den ausgefallenen Build-Rechner
    einschalten), statt nur „wartet“ zu melden. Hat eine eigene Anweisung den Stau verstärkt, das im Bericht sagen.
13. Je Runde das Modell jedes laufenden Laufs (Register) gegen die Modell-Spalte seines Pakets in der Queue halten,
    vor allem nach einer Freigabe wie „der zweite Anbieter darf wieder“. Baut ein Lauf des günstigeren Anbieters ein
    Paket, das dem starken Modell zugeteilt ist: nicht abbrechen; der Spur sagen, dass vor dem Einbau das starke
    Modell prüft, dass kein davon abhängiges Paket vorher startet und dass ein Ersatzmodell nur auf Ansage des
    Leitstands gilt; die Abweichung in der Entscheidungsdatei festhalten. Die Freigabe selbst immer als „Pakete nach
    ihrer Modell-Spalte“ fassen, nie als „nehmt wieder <Anbieter>“. Grund: Die Spur liest die Freigabe als Auftrag,
    den freien Platz mit dem nächsten Paket zu füllen, gleich welches Modell es verlangt; ein großes Paket mit dem
    schwächeren Modell läuft Stunden, endet am Zeitlimit und braucht danach die teure Prüfung doch.
14. Zeigt das Register KEINEN Lauf des knappen Anbieters, obwohl Prüfungen für ihn warten, die Obergrenze je Spur
    im Start-Werkzeug lesen: Zählt sie die Läufe ALLER Anbieter, füllen die Bau-Läufe des freien Anbieters sie aus,
    und das Werkzeug meldet „voll“ mit einer Liste, in der nur Pakete des anderen Anbieters stehen. Dann die Spur
    anweisen, die wartende Prüfung sofort zusätzlich zu starten, solange der Arbeitsspeicher reicht (ein Prüfer
    baut nichts und läuft neben dem Schlusstest des Pakets), und bei jeder Freigabe eines zweiten Anbieters
    dazusagen: Der Platz des knappen Anbieters gehört Prüfungen und Nacharbeiten, auch wenn die Bau-Plätze der Spur
    belegt sind. Grund: Die Spur füllt ihre Plätze mit dem, was das Start-Werkzeug anbietet, und liest „voll“ als
    Startverbot auch für Prüfer; fertig gebaute Pakete warten dann auf ihre Zweitprüfung, während das Kontingent
    des knappen Anbieters ungenutzt bleibt und die Queue dahinter steht.

## 6. Prüfschritt, der nicht bei jedem Paket läuft

Wird ein Prüfschritt im Einbau rot, obwohl das Paket die genannten Dateien nicht angefasst hat, stehen die Fehler
schon im gemeinsamen Zweig. Dann zuerst das verursachende Paket finden (Dateipfad der Meldung gegen
`git log --first-parent --oneline -- <datei>` im gemeinsamen Zweig) und klären, warum der Schritt dort nicht lief.
Drei Formen:

**a) Bedingter Schritt löst beim Gegenstück nicht aus** (z. B. der Build für eine zweite Plattform):

1. Die Auslöse-Bedingung des Schritts im Queue-Werkzeug lesen (`grep -n -i '<plattform>' <werkzeug>`). Löst sie nur
   bei Zeilen aus, die die Plattform selbst nennen, fehlt das Gegenstück: Code, der nur für die ANDERE Plattform gilt
   (`cfg(unix)`, `cfg(not(windows))`, `target_os = "linux"`), lässt auf der geprüften Plattform unbenutzte Importe
   und Variablen zurück, ohne den Schritt je auszulösen.
2. Die Bedingung um das Gegenstück erweitern, die neue Fassung mit einer Handvoll Beispielzeilen prüfen (soll
   auslösen / soll nicht auslösen, etwa `cfg(test)` und `cfg(feature = …)`), den Test des Werkzeugs fahren, atomar
   ersetzen.

**b) Prüfung liest den ganzen Baum, läuft aber nur mit ihrem eigenen Paket** (Regel-Tests, die die Quellen aller
Pakete nach verbotenen Aufrufen durchsuchen und in EINEM Paket liegen):

1. Die Test-Auswahl des roten Schlusstests und die des verursachenden Pakets vergleichen (Startzeile im Log). Fehlt
   beim Verursacher das Paket, in dem die Regel-Tests liegen, sind sie dort nie gelaufen.
2. Im Queue-Werkzeug das Paket mit den Regel-Tests an die Test-Auswahl JEDES Schlusstests hängen (nur beim
   Testschritt, nicht bei Lint und Typprüfung), Selbsttest fahren, atomar ersetzen, Entscheidung mit dem Preis
   festhalten (wenige Minuten je Schlusstest).

**c) Baustein wird in einem Testschritt ALLEIN gebaut, im Schlusstest der meisten Pakete aber nur im Gesamtbau**
(z. B. der Läufer der Ende-zu-Ende-Tests, den nur Pakete mit diesem Schritt einzeln bauen):

1. Erkennungszeichen in der Fehlermeldung: ein nicht auflösbarer Import zusammen mit dem Hinweis, das Gesuchte liege
   hinter einem Schalter (Rust: „unresolved import“ und „gated behind the `<feature>` feature“). Dann das Manifest
   des Bausteins lesen: Nennt es den Schalter bei der Abhängigkeit nicht, fehlt er dort seit dem verursachenden
   Paket. Grund, warum dessen Schlusstest grün war: Im Gesamtbau schaltet ein anderes Paket denselben Schalter ein,
   und der Bau vereinigt die Schalter aller Pakete; erst der Einzelbau zeigt die Lücke.
2. Den Befehl des roten Schritts im Testskript lesen (baut er `-p <baustein>` allein?) und im Queue-Werkzeug einen
   kurzen Schritt ergänzen, der den Baustein einmal allein baut, sobald ein Paket ohne diesen Testschritt den
   Baustein, einen seiner direkten Abnehmer oder ein Manifest anfasst. Vor dem Austausch die Plan-Funktion mit
   einigen Beispiel-Dateilisten aufrufen (soll den Schritt enthalten / soll nicht, und kein Doppel, wenn der
   Testschritt ohnehin läuft), Selbsttest fahren, atomar ersetzen.
3. Der Fix ist eine Zeile im Manifest. Die Spur, die das verursachende Paket gebaut hat, behebt sie; die andere Spur
   fasst das Manifest nicht an, arbeitet ihr rotes Paket nicht nach und darf einen Wächter setzen, der ihren Einbau
   nach dem Fix von selbst neu startet.

Für alle Formen:

4. Die Altfehler EINMAL beheben lassen, mit Vorrang, weil jeder weitere Einbau daran scheitert: durch die Spur, die
   das verursachende Paket gebaut hat, als kleinen Integrationsfix in einem eigenen Worktree vom aktuellen Stand
   (Stellen mit Datei und Zeile nennen, „nur diese Stellen, keine Logik“), danach den gescheiterten Einbau neu
   starten. Liegt das verursachende Paket noch offen, stattdessen im Paket, das die Fehler zuerst trifft, mit
   Zusatzfreigabe der fremden Dateien.
   Im selben Auftrag die Zusatzfreigabe für die Dateien des Fix erteilen, die nicht in der Pfadliste des Pakets
   stehen, und nach dem Start des Fix-Einbaus das Log seiner Abnahme lesen. Scheitert sie an Vollständigkeits-
   Prüfungen (Handbuch- oder Tour-Eintrag fehlt, Bericht fehlt), obwohl nur der Fix geändert wurde, im Queue-Werkzeug
   beheben: Diese Prüfungen überspringen, wenn der gemeinsame Zweig schon einen Einbau-Commit dieses Pakets trägt
   (Suche nach der Einbau-Betreffzeile mit der Paket-Kennung). Die Prüfung fremder Pfade bleibt bestehen. Vor dem
   Austausch an einem eingebauten Paket (liefert nichts) und zwei offenen (melden weiter) proben, den Selbsttest über
   die Kopie fahren, atomar ersetzen. Grund: Ein Folge-Einbau enthält nur den Fix-Diff; die Abnahme erwartet aber die
   Lieferteile des ganzen Pakets, und die Spur hilft sich sonst mit Schein-Änderungen (Leerzeile im Handbuch), während
   alle wartenden Einbauten eine Schlusstest-Runde verlieren.
5. Der anderen Spur und laufenden Nacharbeitern sagen, welche Meldungen nicht ihre sind: Ein Rot NUR wegen dieser
   Stellen wird nicht nachgearbeitet, sondern nach dem Fix durch Einmischen des gemeinsamen Zweigs und einen neuen
   Schlusstest erledigt; eigene Verstöße in anderen Dateien behebt jedes Paket selbst. Grund: Sonst beheben zwei
   Pakete dieselben Zeilen, und der zweite Einbau endet im Konflikt.
   Dasselbe gilt für einen einzelnen roten Test in einem Teil des Programms, den kein laufendes Paket anfasst, wenn
   er zum ersten Mal auftritt und sein Fehlerbild zeitabhängig ist (Zähler um eins daneben, Warten auf ein
   Hintergrund-Einlesen): den Schlusstest EINMAL wiederholen lassen, als Merkposten festhalten, erst bei Wiederholung
   einen eigenen Fix beauftragen.
6. Dem Nutzer sagen, seit wann der gemeinsame Zweig rot ist, welche Fälle die Änderung am Werkzeug abdeckt und dass
   sie nicht jeden denkbaren Fall fängt (Bausteine, die nie allein gebaut werden, bleiben verdeckt); ein voller Lauf
   über alle Pakete, einmal je Baustein einzeln, gehört in die Abschlussprüfung der Welle.
