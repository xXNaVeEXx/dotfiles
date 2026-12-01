# Kundenordner einer laufenden Installation umbenennen

Wann: Der Ordner `apps/<app>/customers/<alt>/` soll anders heißen (z. B. nach dem Kunden statt nach der Anwendung), und die Installation läuft schon.

Grundsatz: Der Ordnername bestimmt Harbor-Projekt und Kanal (`kunde-<ordner>`). Was an der laufenden Installation hängt, darf nicht mitwandern. Dem Nutzer vorab sagen, wie Projekt und Kanal danach wirklich heißen (`kunde-<neu>`, nicht der nackte Name).

## 1. Vor dem Umbenennen: Was leitet der Installer aus dem Kürzel ab?

1. Alle Stellen lesen: `grep -n 'CUSTOMER' apps/<app>/k8s/customer-vm/install-customer-cluster.sh`. Jede Stelle einordnen:
   - wandert mit: Projekt und Kanal `kunde-$CUSTOMER`;
   - hängt an den Daten: Speicher-Ordner im S3-Bucket (`S3_BASE_PREFIX`, daraus Medien, Datenbank-Sicherungen, Longhorn-Sicherungen), Lizenz-Kennung (`LICENSE_INSTANCE_ID`, Hash über `customer:<kürzel>`, steht in jeder ausgestellten Lizenz), Eintrag des Lizenz-Schlüssels beim Broker;
   - hängt am Server: Namespace, Flux-Quelle, Pull-Secret (`APP_NAMESPACE`), Keycloak-Client.
2. Die Daten-Werte über den `cluster.conf`-Schlüssel `INSTANCE_SLUG="<alt>"` festhalten (Logik `lib/instanz-kuerzel.sh`; vorher mit `grep -n INSTANCE_SLUG` prüfen, dass der Installer der App ihn kennt). Grund: Ohne ihn stellt der nächste Installer-Lauf Speicherpfad und Lizenz-Kennung auf den neuen Namen um; Bilder und Dokumente sind dann nicht mehr zu sehen, die Lizenzen ungültig.
3. Ein neuer `cluster.conf`-Schlüssel gehört auch in die Neuschreibung der Datei im Installer. Grund: Der Installer schreibt `cluster.conf` bei jedem Lauf aus seiner Schablone neu und löscht Schlüssel außerhalb davon still. Als Test verankern (grep-Bedingung im Lib-Test), und den Lib-Test in den Bau des Hauptzweigs und den Release-Bau einhängen. Das Sammel-Rezept `just test-deploy-scripts` vorher einmal laufen lassen: Bricht es schon auf dem Basiszweig ab, die Lib-Tests einzeln fahren und den Altbestand im PR-Text als offen nennen, statt ihn nebenbei zu reparieren.
4. `DEPLOY_TAG` und `DEPLOY_PROJECT` stehen fest in `cluster.conf` und werden von Hand auf `kunde-<neu>` gesetzt.
5. Kunden-Migrationen byte-gleich umziehen (`git mv`; `git status` muss für die SQL-Dateien reines `R` zeigen). Grund: Der Migrator merkt sich angewandte Dateien am Inhalt, nicht am Pfad; geänderter Inhalt liefe erneut.

## 2. Änderung im Repo

1. `git mv` des Ordners, dann den alten Namen suchen: `rg 'kunde-<alt>|customers/<alt>'` über ts, tsx, sh, yml, json, justfile, py und Markdown. Historie bleibt stehen (CHANGELOG-Abschnitte alter Fassungen, datierte Status- und Abgleich-Berichte); in laufender Doku den alten Namen einmal als „hieß bis … so“ nennen.
2. Auslieferungshelfer: feste Werte der Anwendung (Projekt, Kanal) in `apps/auslieferungshelfer/src/ablage.ts` samt Tests anpassen.
3. Prüfen: Lib-Tests des Installers, `.github/ci/__tests__/zentrio-kunden-fassungen-test.sh`, `.github/ci/__tests__/github-bau-pruefen-test.sh`, Tests und Typprüfung von App und Helfer. Tests, die Kunden-Migrationen aus dem Ordner lesen, zusätzlich gegen eine echte Postgres fahren.
4. Es braucht zwei neue Fassungen: die App und den Helfer. Nummern beim Nutzer erfragen, bevor markiert wird.
5. Ungetrackte Kundendateien im Haupt-Checkout (`cluster.conf`, `cluster-secrets.env`, Lizenz-Schlüssel, `s3.env`) erst umziehen, wenn der Zweig dort angekommen ist. Grund: Vorher kollidiert der neue Ordner mit dem getrackten beim Pull. Beim Umzug `DEPLOY_TAG`/`DEPLOY_PROJECT` auf `kunde-<neu>` setzen und `INSTANCE_SLUG="<alt>"` eintragen; das als offenen Punkt führen, bis es erledigt ist, weil der nächste Installer-Lauf sonst Speicherpfad und Lizenz-Kennung umstellt.

## 3. Umstellung der Installation vorbereiten (vor dem Plan lesen und zählen)

Die Wartezeiten der Bauten nutzen: Alles hier ist lesend oder additiv und kann laufen, während Freigabe- und Release-Bau noch prüfen.

- Reihenfolge: Der Helfer liefert nur aus, wenn der Kanal im Eintrag seinem festen Wert entspricht (Riegel „kein eigener Kanal“ in `src/freigabe.ts`). Der Eintrag wird deshalb direkt NACH der Auslieferung der neuen Helfer-Fassung umgestellt, die App-Fassung erst danach geliefert. Dazwischen sperrt der Helfer die Anwendung; das dem Nutzer vorher als erwartet ankündigen.
- Helfer-Datenbank: Vor einem Wechsel des Kürzels die Zeilen je Kind-Tabelle zählen (`kunden_zugaenge`, `release_notes`, `geplante_auslieferungen` mit Fremdschlüssel und Löschen-Kaskade; `ereignisse`, `skript_laeufe`, `bug_meldungen` ohne; `skript_laeufe` hat keine Spalte `anwendung`). Den Wechsel als SQL-Datei in EINER Transaktion schreiben: neue Zeile in `kunden` per `insert … select` aus der alten, Kind-Zeilen umhängen, alte Zeile löschen. Grund: Löscht man zuerst, nimmt die Kaskade den Anbindungs-Schlüssel der App mit; ein einfaches UPDATE des Kürzels scheitert am Fremdschlüssel. Das Portal kann den Eintrag eines Plattform-Dienstes nicht umbenennen.
- Die SQL-Datei sichert sich selbst: `\set ON_ERROR_STOP on` am Anfang und vor dem `commit` ein `do $$ … raise exception … $$`-Block, der die Zahlen prüft (genau eine neue Zeile, keine alte, Kind-Zeilen am neuen Kürzel, kein Rest am alten). Vorab als Probe fahren: dieselbe Datei mit `rollback` statt `commit` durch `kubectl exec -i <db-pod> -- psql … -f -` schicken und die Zeilenzahlen je Anweisung gegen die Zählung halten. Der echte Lauf folgt erst, wenn die neue Helfer-Fassung läuft.
- Harbor: Das neue Projekt gibt es erst nach dem Bau des Hauptzweigs (vorher 404). Zwei Konten brauchen dort Rechte: das Konto des Helfers (Kanal bewegen) und das Lese-Konto der Installation (`robot$<namespace>`, zieht die Abbilder). Konten und ihre Projekte per `GET /api/v2.0/robots?page_size=100` lesen. Die Rechte sind additiv und dürfen schon während des Release-Baus gesetzt werden; vorher und nachher je einen Abzug des Kontos ablegen.
- Nach dem Release-Bau das Liefer-Paket der neuen Fassung lesen: App und Migrator kommen nur aus dem neuen Projekt, der alte Name hat null Treffer. Der Kanal-Tag fehlt im neuen Projekt noch; ihn legt der Helfer beim ersten Ausliefern an.
- Trägt ein anderer Dienst desselben Kunden schon denselben Kanalnamen in einem anderen Projekt, stört das nicht: Der Kanal ist je Repository eindeutig.
- Das alte Projekt bleibt als Rückweg stehen, bis die neue Quelle bestätigt ist; entfernt wird es erst mit dem Ja des Nutzers.

## 4. Umstellung ausführen (sobald die neue Helfer-Fassung läuft)

Start erst, wenn belegt ist, dass der Helfer auf der neuen Fassung läuft (`/api/version`, Abbild des Pods, Zeile in `ereignisse`). Dann in dieser Reihenfolge, ohne Pause dazwischen:

1. Datensicherung der Anwendung: `kubectl -n <ns> create job --from=cronjob/pg-backup <name>`, auf `complete` warten und im Job-Log die Upload-Zeile lesen.
2. Die betroffenen Zeilen der Helfer-Datenbank als Textabzug ablegen (Eintrag, Zugänge, Ereignisse), dann die SQL-Datei echt laufen lassen. Die Zeilenzahlen müssen denen der Probe gleichen; danach die Tabelle `kunden` einmal ganz lesen.
3. Leseprobe mit den Konten des Servers: Benutzer und Passwort aus BEIDEN Pull-Secrets holen (Flux-Quelle im Namespace `flux-system`, Abbild-Secret im Namespace der Anwendung) und damit die Manifeste abfragen (`curl -u … https://<registry>/v2/<projekt>/<repo>/manifests/<fassung>` mit OCI-Accept-Kopfzeile): Liefer-Paket, App, Migrator und Seed der neuen Fassung je 200. Der Kanal-Tag liefert noch 404; das ist erwartet.
4. Abzug der Flux-Quelle auf dem Server ablegen (`kubectl -n flux-system get ocirepository <name> -o yaml > /root/…`), dann `spec.url` und `spec.ref.tag` per `kubectl patch --type=merge` auf das neue Projekt und den neuen Kanal stellen.
5. Den Zwischenzustand prüfen und dem Nutzer als erwartet nennen: Die Quelle meldet `Ready=False` mit „artifact … not found“, hält aber das alte Paket (`ArtifactInStorage=True`); die Kustomization bleibt `True` auf der alten Revision, der App-Pod läuft ohne Neustart weiter, `/api/version` zeigt die alte Fassung. Grund: Flux behält das zuletzt geholte Paket, solange die neue Quelle nichts liefert; die Installation läuft deshalb unverändert, bis der Helfer den Kanal anlegt.
6. Probe aus dem Helfer-Pod mit seinem Konto: Die Liste des neuen Repositorys zeigt die neue Fassung, die Tag-Abfrage nach dem Kanal liefert 200 mit leerer Liste. Dann legt der Helfer den Kanal beim Ausliefern an.
7. Einen Wächter als Hintergrund-Aufgabe starten, der selbst nichts ausliefert: Er stößt jede Minute die Quelle an (`kubectl annotate --overwrite ocirepository <name> reconcile.fluxcd.io/requestedAt=$(date +%s)`), bis `status.artifact.revision` mit dem neuen Kanal beginnt, stößt dann die Kustomization an und endet, wenn `/api/version` die neue Fassung zeigt und die Kustomization `True` auf der neuen Revision ist. Eigene Exit-Codes für „Kanal nie gesetzt“ und „nach dem Kanal nicht fertig geworden“, Zeitlimit über mehrere Stunden. Grund: Wann der Nutzer den Knopf drückt, ist offen; ohne Anstoßen wartet die Quelle bis zum nächsten Intervall.
8. Dem Nutzer melden: Umstellung erledigt, was noch von ihm kommt (Knopf für die App-Fassung) und unter welchem Namen der Eintrag jetzt im Helfer steht. Die Statusseite im selben Zug umstellen.

Rückweg bis zur Lieferung: den Abzug der Quelle wieder einspielen; der alte Kanal im alten Projekt steht noch.

## 5. Kontrolle nach der Lieferung

Fassung (`/api/version`), Log des Init-Containers `migrate`, 0 Neustarts, Bilder und Dokumente sichtbar, Lizenz gültig, Seiten der Kunden-Erweiterung erreichbar. Danach die ungetrackten Kundendateien umziehen (Abschnitt 2, Punkt 5) und das alte Projekt nach dem Ja des Nutzers entfernen.
