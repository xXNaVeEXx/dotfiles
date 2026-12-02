#!/bin/sh
# Regenerierbare Rust-Build-Caches leeren: nur Dateien/Session-Dirs aelter 48h in
# den target/-Arbeitsplaetzen, plus kleinere User-Caches. Als `sh` per bg_run starten.
# Vorher: df -h /home, Aktivitaetscheck (Prozesse/fds) und Groesse je Kandidat bemessen.
set -u
log() { echo "$(date +%H:%M:%S) $*"; }
df -h /home | tail -1
# TARGETS anpassen: nur Arbeitsplaetze, deren repo/ erhalten bleibt.
TARGETS="${TARGETS:-/home/gamzat/lumi-claw-a/target /home/gamzat/lumi-claw-b/target /home/gamzat/lumi-remote/target}"
for t in $TARGETS; do
  [ -d "$t" ] || continue
  log "== $t"
  if [ -d "$t/debug/deps" ]; then
    n=$(find "$t/debug/deps" -maxdepth 1 -type f ! -newermt '-48 hours' | wc -l)
    log "deps: loesche $n Dateien aelter 48h"
    find "$t/debug/deps" -maxdepth 1 -type f ! -newermt '-48 hours' -delete
  fi
  if [ -d "$t/debug/incremental" ]; then
    n=$(find "$t/debug/incremental" -mindepth 1 -maxdepth 1 -type d ! -newermt '-48 hours' | wc -l)
    log "incremental: loesche $n Session-Dirs aelter 48h"
    find "$t/debug/incremental" -mindepth 1 -maxdepth 1 -type d ! -newermt '-48 hours' -exec rm -rf {} +
  fi
  for d in "$t/debug/build" "$t/release/deps" "$t/release/incremental" \
           "$t/x86_64-pc-windows-msvc/release/deps" "$t/x86_64-pc-windows-msvc/release/incremental"; do
    [ -d "$d" ] || continue
    n=$(find "$d" -mindepth 1 -maxdepth 1 ! -newermt '-48 hours' | wc -l)
    log "$d: loesche $n Eintraege aelter 48h"
    find "$d" -mindepth 1 -maxdepth 1 ! -newermt '-48 hours' -exec rm -rf {} +
  done
  log "groesse jetzt: $(du -sh "$t" 2>/dev/null | cut -f1)"
  df -h /home | tail -1
done
log "Caches"
rm -rf /home/gamzat/.cache/tracker3 /home/gamzat/.cache/go-build /home/gamzat/.cache/pip
if command -v npm >/dev/null 2>&1; then
  npm cache clean --force >/dev/null 2>&1 && log "npm cache geleert"
else
  log "npm nicht gefunden, uebersprungen"
fi
docker image prune -f 2>&1 | tail -1
log "DONE"
df -h /home | tail -1
