---
name: worktree-task-isolation
description: "Stehende Konvention: jede neue Codier-Aufgabe startet in einem eigenen git-Worktree über worktrunk (wt switch -c) statt im Haupt-Checkout, damit parallele Agenten sich nicht in die Quere kommen; inkl. Merge/Aufräumen mit wt. Use when a new coding task, feature, fix, refactor, or experiment begins in a git repo, or when finishing/cleaning up worktree-based work."
---

# worktree-task-isolation

# Neue Aufgaben IMMER im eigenen Worktree (worktrunk / wt)

Stehende Nutzer-Konvention: Jede neue Codier-Aufgabe (Feature, Fix, Refactor, Experiment) startet in einem EIGENEN git-Worktree — nie im Haupt-Checkout. Der Nutzer will das nicht mehr erinnern müssen. Werkzeug dafür: worktrunk (`wt`, installiert unter ~/.local/bin/wt, aarch64-musl-Binary, Repo: github.com/max-sixty/worktrunk, Doku: worktrunk.dev).

## Wann dieses Skill
- Beginn JEDER neuen Codier-Aufgabe in einem git-Repo (auch „kurze" Fixes)
- Aufräumen/Zusammenführen nach Abschluss

## Verfahren (Agent-Fluss, KEINE Shell-Integration nötig)
```bash
cd <repo> && wt switch -c <kurzer-kebab-name>     # Branch + Worktree anlegen
# Output enthält: "✓ Created branch <name> from <base> and worktree @ <PFAD>"
# Pfad aus der Output-Zeile parsen; Default-Template: ../<repo>.<branch> (Sibling)
cd <pfad>                                          # dort arbeiten, committen
wt list                                            # Übersicht; @ = aktuell, + = andere
wt merge <name>                                    # am Ende: squash/rebase/merge in Ziel-Branch
wt remove <name>                                   # Worktree + Branch aufräumen (nach Merge)
```
- Vor dem Anlegen `git fetch` und den Stand vergleichen (`git rev-parse <ziel> origin/<ziel>`). Liegt der lokale Zielbranch hinter dem Remote, mit `wt switch -c <name> --base origin/<ziel>` vom Remote-Stand abzweigen. Grund: Ohne `--base` startet der Worktree vom ausgecheckten lokalen Stand; fehlende Merges zeigen sich dann erst als Konflikt oder rote Prüfung am PR, und Projektregeln (AGENTS.md, Regel-Dokus) werden in veralteter Fassung gelesen. Den Haupt-Checkout dafür nicht pullen, dort können fremde Änderungen liegen.
- `wt switch -c` im Haupt-Checkout ausführen; danach alle Arbeit im Worktree-Pfad (auch Sub-Agents: deren `cwd` auf den Worktree-Pfad setzen — ein Writer pro Worktree).
- Branch-Namen: kurz, kebab-case, aufgabenbezogen (kein Ticket-Geraffel im Namen).
- `wt switch pr:123` checkt einen PR-Branch direkt in einen Worktree aus.
- `wt -C <pfad> …` wenn man nicht cd-en will.

## Ausnahmen (kein eigener Worktree nötig)
- Rein lesende Inspektion (read/grep/diff/status) im Haupt-Checkout.
- Aufgabe betrifft ausdrücklich den aktuell ausgecheckten Branch UND der Haupt-Checkout ist sauber.
- Nutzer ordnet etwas anderes an; Home bleibt grundsätzlich repo-frei.

## Stolperfallen
- Ohne Shell-Integration druckt `wt switch` nur „Cannot change directory" — der Worktree-Pfad steht trotzdem in der ✓-Zeile; diesen parsen, nicht die Warnung.
- Der Worktree ist ein neuer Pfad: vor dem ersten `edit` die Datei DORT mit dem read-Werkzeug lesen – das Lese-Erfordernis gilt pro Pfad, die bereits gelesene Kopie im Haupt-Checkout zählt nicht („Edit without read“). `wt list`/`wt remove` im Repo-Ordner aufrufen; außerhalb meldet wt nur „git rev-parse failed“.
- Parallel-Agenten im selben Repo: NIE zwei Writer in denselben Worktree-Pfad; Haupt-Checkout bleibt frei (deshalb existiert diese Konvention).
- Ein frischer Worktree hat keine ignorierten, lokalen Dateien: `apps/besichtigungs-app/.env.local` (ohne sie startet die App mit „MissingSecret“, die Anmeldung zeigt nur „Server error“, und der E2E-Aufbau scheitert für jede Rolle mit 1 min Wartezeit), Lizenz-Schlüssel der App, `.tmp`-Sicherungskopien und Symlinks (u. a. der Stripe-Testschlüssel, sonst überspringt die Sandbox-Suite still), Laufskripte und Logs fehlen. Vor Läufen, die sie brauchen (E2E mit Lizenz, Ketten-Skripte), aus dem Vor-Worktree kopieren — mit vertretenem Pfad des Vor-Worktrees im Inhalt, per `sed` auf den neuen Pfad umschreiben — und mit `git check-ignore -q <pfad>` sicherstellen, dass die Kopie nie in einen Commit gerät. Abhängigkeiten nach dem Repo-Verfahren installieren (`pnpm install --frozen-lockfile --prefer-offline` unter der Repo-Sperre) und das Install-Log unter `.tmp/` ablegen — in der Worktree-Wurzel ist es unversioniert und nicht ignoriert und taucht in `git status` auf.
- Gestapelt auf einen noch offenen PR-Zweig arbeiten (`--base <pr-zweig>`, wenn das eigene Paket ein Modul braucht, das nur dort existiert): sobald der Basis-PR gemergt ist, vor dem Push auf den Zielzweig umsetzen (`git fetch origin && git rebase origin/<ziel>`) und mit `git diff <geprüfter-kopf> HEAD --stat` belegen, dass der geprüfte Baum vom neuen Kopf nur in Dateien abweicht, die keine Prüfung liest — sonst die Läufe auf dem neuen Kopf wiederholen. Zeigt der Upstream des Zweigs auf den Basis-Zweig, explizit pushen: `git push -u origin <zweig>:<zweig>`.
- Ein Laufskript per `sed` aus dem Vor-Worktree ableiten: einen Delimiter wählen, der im Ersatztext nicht vorkommt (`|` statt `#`, wenn der Ersatztext `#` enthält). Ein fehlschlagender `-e`-Teilausdruck lässt den ganzen Befehl ohne Ausgabe enden, die Zieldatei ist dann leer — nach dem Ableiten `wc -l` und `grep -c <alter-name>` prüfen, bevor das Skript startet.
- Build-Ordner (target/, node_modules/) liegen je Worktree frisch leer — bei teuren Builds `wt step --copy-ignored` nutzen (CoW auf btrfs, billig). Für einen kurzen Typecheck oder Test in einem JS-Monorepo reichen Symlinks auf den Haupt-Checkout: `ln -sfn ../<repo>/node_modules node_modules`, je Paket mit eigenen `node_modules` dasselbe mit relativem Pfad. Voraussetzung ist ein unverändertes Lockfile gegenüber dem Haupt-Checkout. Die Symlinks nie stagen, also gezielt Pfade `git add`. LSP- und pi-lens-Funde, die vor dem Verlinken entstanden sind („Cannot find module“), sind Altlasten. Gültig ist erst ein Lauf von `tsc --noEmit` danach.
- Viele parallele Worktrees = viele Builds = RAM beachten (Skill ram-audit); lieber sequenziell mergen als alles gleichzeitig bauen.
- `wt remove` löscht den Branch nur, wenn gemerged — ungemergte Arbeit vorher committen/mergen oder explizit entscheiden.
- wt liegt in ~/.local/bin — auf Maschinen ohne das im PATH Binary-Pfad direkt angeben oder nachinstallieren (Prebuilt: GitHub Releases *-aarch64-unknown-linux-musl.tar.xz, sha256 prüfen).
