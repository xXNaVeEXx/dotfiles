# Steuer-Skripte im laufenden Betrieb tauschen und Abschnitte allein testen

Gilt für Skripte, die Wächter, Schleifen oder Wachen alle paar Minuten neu aufrufen (Watchdog, Bau-Wrapper,
Speicher-Wache, Aufsicht): Sie liegen außerhalb der Versionsverwaltung und werden ständig gestartet.

## Tausch ohne Ausfall
1. Kopie mit Modus anlegen: `cp -p <alt> <neu>` (das `-p` erhält das Ausführungsrecht).
2. Nur die Kopie ändern (Edit/Python), dann `bash -n <neu>`; Python-Werkzeuge mit
   `python3 -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" <neu>` prüfen.
3. Sicherungskopie der alten Fassung in einen `bak/`-Ordner mit Zeitstempel im Namen, dann `mv -f <neu> <alt>`
   (atomar im selben Dateisystem).
4. `stat -c '%a %y' <alt>` prüfen: Modus 755/775 und neue Zeit. Laufende Instanzen behalten die alte Fassung,
   neue Aufrufe bekommen die neue.
5. Syntaxprüfung, Probelauf und Attrappen-Test erst nach der Rückmeldung des Schreib-Aufrufs starten – nie im
   selben Parallel-Block mit dem Schreiben: Parallele Aufrufe einer Nachricht haben keine Reihenfolge, der Test
   liest sonst den alten Stand oder eine halb geschriebene Datei.

Grund: Eine frisch geschriebene Datei (Schreib-Werkzeug, `write_text`) trägt Modus 0644; zwischen Tausch und
Korrektur scheitert jeder Aufruf mit `Permission denied`, und die betroffene Schleife (Spur, Wächter) verliert eine
Runde oder startet ihre Arbeit neu. Ein Direkt-Beschreiben der lebenden Datei trifft außerdem einen halb
geschriebenen Stand.

Wird die Kopie per Shell-Aufruf mit einem Heredoc-Patch geändert (`python3 - <<'EOF' … EOF`, danach Tausch in
weiteren Zeilen): Scheitert der Patch an seiner Assert, laufen die folgenden Zeilen trotzdem weiter (ein
Zeilenumbruch ist kein `&&`), und es wird eine ungeänderte oder halbe Kopie getauscht. Den Patch mit
`|| { echo …; rm -f <neu>; exit 1; }` absichern und nur tauschen, wenn die Kopie noch existiert:
`[ -f <neu> ] && mv -f <neu> <alt>`.

## Einzelnen Abschnitt testen, ohne den Rest laufen zu lassen
- Absatz (z. B. der „Ausweich-Rechner“-Zweig eines Bau-Skripts) per Python aus einer Kopie herausschneiden: von
  der Startzeile bis zur Zeile vor dem nächsten Abschnitt.
- Die Zeilen-Fortsetzung am Ende des Absatzes ersetzen: aus dem letzten `\` wird `; echo "X=[$VAR]"; break; done`,
  damit die Schleife nach einem Durchlauf mit einer druckbaren Zeile endet. Geschweifte Blöcke je Zweig schließen,
  sonst bleibt die Kopie syntaktisch offen.
- Hilfsprogramme, die der Absatz als `timeout <programm> …` oder als einfachen Befehl aufruft, durch gleichnamige
  gefakte Binärdateien in einem temporären PATH-Ordner ersetzen: `timeout` und einfache Befehlsaufrufe kennen keine
  Shell-Funktionen, ein vorangestelltes `ssh() { …; }` wird ignoriert.
- `{ A && B || C && D; }` wertet links-assoziativ aus: Zweige mit eigenen Bedingungen in geschweifte Klammern setzen.
- Fälle: Vorgabewert, abweichender Wert aus der Umgebung, leerer Wert (= aus), Regressionen bisheriger Werte. Vor
  der Änderung müssen die neuen Fälle rot sein, danach alle grün; die Testausgabe mit `| head` begrenzen.
- Text-Anker für Ersatz (Regex-Zeilen, Pfade) Zeichen für Zeichen aus der gelesenen Zeile übernehmen und
  Backslashes zählen: In einem Python-String ist `\\{` ein Backslash, und fehlt am Ende einer Regex ein `\\}`,
  bleibt die Assert bei 0 Treffern. Jeden Anker vor dem Ersetzen per `s.count(anchor) == 1` prüfen.

Grund: Sonst wäre für eine kleine Änderung an einem Bau-Skript ein echter Bau nötig (Minuten bis Stunden,
Speicher), nur um eine übergebene Umgebungsvariable zu belegen.
