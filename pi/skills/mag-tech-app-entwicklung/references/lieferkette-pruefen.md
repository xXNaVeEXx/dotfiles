# Lieferkette prüfen: „gemergt ≠ ausgeliefert“ und Beimwerk-Assets im App-Bau

Gilt, wenn etwas auf dem Test-Cluster (clusterapp) „trotz Merge“ nicht sichtbar ist oder der
`build`-Workflow auf `test` rot ist. Reihenfolge, Fehlersignaturen und die Regeln für Assets, die
Beiwerk sind (Hilfe-Bilder aus dem Objektspeicher), gelernt an MAG-1730/1731/1732 (Dezember 2026).

## 1. Nach dem Merge: den Bump suchen, nicht nur den Merge-Commit
- clusterapp zieht den Test-Bau von `test`: `chore(deploy): bump image tag [flux]` ändert
  `newTag: test-<run>-<sha>` in `apps/besichtigungs-app/k8s/overlays/clusterapp/kustomization.yaml`
  (Flux ImageUpdateAutomation `besichtigungsapp`, ~10 min nach grünem `build`). Der Rust-Bump
  (`chore(umzugsoffice-rs): bump image tag [flux]`) ist ein ANDERER Dienst — er sagt nichts über die
  App. Erst `git fetch origin test`, dann `git log origin/test --oneline` und `git show
  origin/test:<kustomization> | grep newTag`; `gh pr view --json mergeCommit` liefert den Merge-SHA.
- Läufe: `gh run list --branch test --workflow build --limit 5 --json …` (headSha = Merge-SHA,
  nicht PR-Kopf). Relevante Jobs: `build-and-push` (App-Image `besichtigungsapp:test-<run>-<sha>`;
  content-adressierte `inhalt-<key>` werden wiederverwendet — „gleicher Inhalt, kein Neubau“ ist
  normal), `testkunde-bauen` (Kunden-Image, hier läuft das Hilfe-Bild-Skript), `testkunde-freigeben`
  (setzt den `test-…`-Tag auf das Kunden-Image). Job-Logs per `curl -H "Authorization: Bearer $(gh
  auth token)" …/actions/jobs/<id>/logs` (gh api per Pipe liefert nichts), ANSI mit
  `sed 's/\x1b\[[0-9;]*m//g'` weg, Fehlerzeilen mit `grep -E "##\[error\]|FAIL|HTTP [45]"`.
- Cluster-Seite (wenn der Bump ausbleibt): `ssh gamzat-dev` mit
  `export KUBECONFIG=/home/gamzat/.config/.kube/k3s-config` (kein ~/.kube/config; Login-Shell ist
  zsh — ein Glob ohne Treffer bricht den Befehl ab, `bash -s` nehmen):
  `kubectl -n flux-system get imagepolicy -o custom-columns=NAME:.metadata.name,MSG:.status.conditions[0].message`
  („Latest image tag … resolved to test-<run>-<sha>“ = Policy hat den Tag),
  `get imageupdateautomation` („repository up-to-date“ = Bump schon geschrieben),
  `get kustomization` („Applied revision: test@sha1:…“ = der Stand, den clusterapp fährt).
- Zeitangaben: GitHub/Logs sind UTC, `git log --date=format` lokal (CET) — nicht durcheinander
  bringen, sonst wirkt ein Bump „vor“ dem Merge.

## 2. Fehlersignaturen im Screenshot (OpenUI-Beispiel)
- Blasser Inline-Code mit `root = Diagramm(…)` OHNE Code-Kopf/Knopf = ALTER Stand (Regex `^language-`
  verfehlt `hljs language-openui`). Code MIT Hinweis „konnte nicht dargestellt werden“ = NEUER Stand
  mit Fallback (dann Parser/Baustein prüfen). Hilfe-Schritt mit Platzhalter = Hilfe-Bild fehlt im
  Image (Abschnitt 3).

## 3. Beimwerk-Assets: fehlendes Bild stoppt den App-Bau nie
- Regel (`scripts/hilfe-bilder.mjs`, MAG-1732): HTTP 403/404/5xx, Netzfehler und abweichende
  Prüfsumme = Warnung mit Pfad + weiter (Exit 0); nur `--pruefen` ist streng (Exit 1);
  Programmfehler bleiben hart (Exit 2). Ein App-Image ohne eine Grafik ist besser als kein Image.
- S3-403-Mechanik: fehlendes Objekt (ohne ListBucket-Recht), kaputte Signatur und fehlendes Recht
  kommen alle als 403 — das Skript kann sie nicht unterscheiden. Ursache klären mit einem
  bekannten Schlüssel und `nix shell nixpkgs#s5cmd` (`awscli` aus nixpkgs baut aktuell nicht):
  `s5cmd --endpoint-url … ls s3://magtechintern/hilfe-bilder/**` und `s5cmd cat s3://…/<objekt> |
  wc -c`. Liefert das Bytes und das Skript 403 → Signatur. Schlüssel für `magtechintern` liegt auf
  gamzat-dev: `apps/besichtigungs-app/k8s/overlays/clusterapp/backup-secret.env` (AWS_*; auch für
  `hilfe-bilder/` lesbar). In das Skript-Format mappen:
  `HILFE_BILDER_S3_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID … HILFE_BILDER_S3_ENDPOINT_URL=$AWS_ENDPOINT_URL`.
- SigV4-Lektion: der kanonische Request ist Methode, Pfad, (leere) Query, die Header, DANN eine
  Leerzeile, die `SignedHeaders` und der Payload-Hash (`UNSIGNED-PAYLOAD`). Ohne die letzten drei
  Zeilen ist jede Signatur ungültig — egal welcher Schlüssel. Den `host`-Header setzt `fetch`
  selbst, er steht nur in der Signatur. Halte den kanonischen Request in einem Test wortgleich fest
  (exportierte `kanonischerRequest()`), sonst kommt der Fehler still zurück.
- Toleranz allein liefert KEINE Bilder: erst prüfen, dass die Objekte im Bucket liegen und das
  Skript sie mit einem gültigen Schlüssel lädt („15 geholt“), dann den Bau als repariert melden.

## 4. Muster für ein prüftaugliches Bau-Skript
- `export async function main(argv, wurzel = ROOT, log = console, { umgebung, fetchImpl } = {})`
  + Auto-Start-Guard wie `scripts/vad-assets-kopieren.mjs` (Datei-URL gegen `process.argv[1]`
  vergleichen) → der CLI-Aufruf bleibt, Tests rufen `main` mit Attrappen.
- Prüfstein `scripts/__tests__/<name>-test.mjs` mit `node:test` + `node:assert/strict`, aufgerufen
  in `.github/workflows/pr-ci.yml` im Schritt „Release-Werkzeuge testen“ (Kommentarzeilen dort
  ≤ 80 Zeichen — sonst blockt der pi-lens-Schreibhaken; `run:`-Inhalte sind von der Regel ausgenommen).
- Antwort-Attrappe: `{ ok, status, arrayBuffer: () => Uint8Array.from(Buffer.from(text, "latin1")).buffer }`
  — `Buffer.from(text).buffer.slice(0)` ist ein geteilter Pool-Puffer und liefert Müll.
- Dockerfile: Skript im `RUN --mount=type=secret,id=hilfe_s3` (Secret als `env`-Datei) — ohne
  Geheimnis läuft es still weiter, CI setzt `HILFE_S3_ENV` aus GitHub-Secrets `HILFE_BILDER_S3_*`.

## 5. Beweis gegen die echte Kette (wenn CI den E2E überspringt)
- Einmalig esbuild bündeln (react-markdown + rehype-highlight + react-dom/server), Renderer mit
  Text + `openui`-Zaun und einem `ts`-Zaun aufrufen: `hljs language-ts` für ts, der openui-Code
  darf NICHT als Text erscheinen. Skript danach löschen. Das ersetzt keinen Playwright-Lauf gegen
  den Produktionsbau, widerlegt aber einen Stub-Irrtum in Minuten.
