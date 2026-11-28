"""Sagt, ob die Telegram-Brücke gerade arbeitet: die Vorfrage vor jedem Neustart des Diensts.

Drei Zeichen je Pi-Prozess des Dienstes, jedes allein reicht:
1. Eine Sitzungsdatei der Brücke wurde in den letzten Minuten geschrieben.
2. Seine Rechenzeit wächst im Beobachtungsfenster über die Ruhegrenze (gemessen an einem geladenen Pi im
   Leerlauf 0-2 Ticks je 3 s, an arbeitenden Pi-Prozessen 95-366).
3. Er hat Kindprozesse: im Leerlauf hat er keine, während eines Werkzeugaufrufs läuft eines (bash, rg, ...).

Findet das Skript den Dienst, seine Prozesse oder die Sitzungen nicht, endet es mit Exit 2. Das ist nie
"ruhig". Unmittelbar nach einem Neustart meldet es für `minuten` lang "beschäftigt", weil der frisch geladene
Pi seinen Start-Eintrag in die Sitzungsdatei schreibt.

Aufruf: python3 bot_ruhig.py [minuten=3] [fenster_sekunden=3]
Exit 0 = ruhig, 1 = beschäftigt, 2 = Prüfung nicht möglich.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

DIENST = "pi-telegram.service"
HEIM = Path(os.environ.get("PI_TELEGRAM_HOME") or "~/.config/pi-telegram").expanduser()
NICHT_MOEGLICH = 2
RUHE_TICKS_PRO_SEKUNDE = 5.0  # Leerlauf bis 0.7 je s, arbeitend ab etwa 30 je s


def haupt_pid() -> int:
    """Pid des Hauptprozesses des Dienstes; meldet einen Fehler, wenn der Dienst aus ist."""
    aufruf = subprocess.run(
        ["systemctl", "--user", "show", "-p", "MainPID", "--value", DIENST],
        check=False,
        capture_output=True,
        text=True,
    )
    if aufruf.returncode != 0:
        raise RuntimeError(f"systemctl meldet: {aufruf.stderr.strip()}")
    pid = int(aufruf.stdout.strip() or "0")
    if pid <= 0:
        raise RuntimeError(f"{DIENST} hat keinen laufenden Hauptprozess")
    return pid


def prozesse(pid: int) -> list[tuple[int, str]]:
    """(Pid, Name) aller Prozesse des Dienstes, aus der cgroup des Hauptprozesses gelesen."""
    root = Path(f"/proc/{pid}/cgroup").read_text().splitlines()[0].split(":", 2)[2]
    pids = (Path("/sys/fs/cgroup" + root) / "cgroup.procs").read_text().split()
    return [(int(p), Path(f"/proc/{p}/comm").read_text().strip()) for p in pids]


def sitzungsdateien() -> list[Path]:
    """Sitzungsdateien aller Chats und Themen laut state.json: nur, was die Brücke selbst führt."""
    zustand = json.loads((HEIM / "state.json").read_text())
    dateien: list[Path] = []
    for chat in zustand.get("chats", {}).values():
        sitzungen = (chat.get("sessions") or {}).values()
        dateien.extend(
            Path(str(sitzung["path"])) for sitzung in sitzungen if sitzung.get("path")
        )
    return dateien


def rechenzeit(pid: int) -> int:
    """Verbrauchte Rechenzeit (utime + stime) in Ticks; sie wächst nur, wenn der Prozess arbeitet."""
    felder = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return int(felder[11]) + int(felder[12])


def kinder(pid: int) -> list[str]:
    """Namen der Kindprozesse; im Leerlauf des Pi gibt es keine."""
    try:
        pids = Path(f"/proc/{pid}/task/{pid}/children").read_text().split()
    except OSError:
        return []
    namen = []
    for kind in pids:
        try:
            namen.append(Path(f"/proc/{kind}/comm").read_text().strip())
        except OSError:
            namen.append("?")  # gerade beendet
    return namen


def alter_sekunden(datei: Path) -> float | None:
    """Zeit seit der letzten Änderung in Sekunden; None, wenn die Datei noch nicht existiert."""
    try:
        return max(0.0, time.time() - datei.stat().st_mtime)
    except OSError:
        return None


def eingabe(argv: list[str]) -> tuple[float, float]:
    """(Minuten für die Sitzungsdatei, Sekunden des Beobachtungsfensters) aus den Argumenten."""
    minuten = float(argv[1]) if len(argv) > 1 else 3.0
    fenster = float(argv[2]) if len(argv) > 2 else 3.0
    return minuten, fenster


def messung(
    pi: list[int], fenster: float
) -> tuple[dict[int, int], dict[int, list[str]]]:
    """Rechenzeit-Zuwachs je Pi-Prozess im Beobachtungsfenster und seine Kindprozesse am Ende."""
    vorher = {pid: rechenzeit(pid) for pid in pi}
    time.sleep(fenster)
    ticks = {pid: rechenzeit(pid) - vorher[pid] for pid in pi}
    return ticks, {pid: kinder(pid) for pid in pi}


def gruende(
    dateien: list[Path],
    ticks: dict[int, int],
    kindnamen: dict[int, list[str]],
    altersgrenze: float,
    ticksgrenze: float,
) -> list[str]:
    """Was gegen einen Neustart spricht: frische Sitzungsdatei, Rechenzeit über der Ruhegrenze, Kindprozesse."""
    gefunden = []
    for datei in dateien:
        alter = alter_sekunden(datei)
        if alter is not None and alter < altersgrenze:
            gefunden.append(f"{datei.name} vor {alter:.0f} s geschrieben")
    for pid, zuwachs in ticks.items():
        dauer = ticksgrenze / RUHE_TICKS_PRO_SEKUNDE
        if zuwachs > ticksgrenze:
            gefunden.append(f"pi {pid} rechnet: {zuwachs} Ticks in {dauer:.0f} s")
        if kindnamen[pid]:
            gefunden.append(f"pi {pid} hat Kindprozesse: {', '.join(kindnamen[pid])}")
    return gefunden


def main(argv: list[str]) -> int:
    """Ruhe prüfen: 0 = ruhig, 1 = beschäftigt, 2 = Prüfung nicht möglich."""
    try:
        minuten, fenster = eingabe(argv)
        procs = prozesse(haupt_pid())
        pi = [pid for pid, name in procs if name == "pi"]
        dateien = sitzungsdateien()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"PRÜFUNG NICHT MÖGLICH: {exc}", flush=True)
        return NICHT_MOEGLICH
    if not pi or not dateien:
        print(
            f"PRÜFUNG NICHT MÖGLICH: {len(pi)} Pi-Prozess(e), {len(dateien)} Sitzungsdatei(en) unter {DIENST}",
            flush=True,
        )
        return NICHT_MOEGLICH
    print(
        f"{len(procs)} Prozess(e) im Dienst, davon {len(pi)} pi; {len(dateien)} Sitzungsdatei(en)",
        flush=True,
    )
    try:
        ticks, kindnamen = messung(pi, fenster)
    except OSError as exc:
        print(
            f"PRÜFUNG NICHT MÖGLICH: Pi-Prozess während der Messung beendet ({exc})",
            flush=True,
        )
        return NICHT_MOEGLICH
    je_pid = ", ".join(f"pi {pid} {ticks[pid]} Ticks in {fenster:.0f} s" for pid in pi)
    print(f"  Rechenzeit: {je_pid}", flush=True)
    gefunden = gruende(
        dateien, ticks, kindnamen, minuten * 60, RUHE_TICKS_PRO_SEKUNDE * fenster
    )
    if gefunden:
        print("ERGEBNIS: beschäftigt, kein Neustart", flush=True)
        print("\n".join(f"  {grund}" for grund in gefunden), flush=True)
        return 1
    print("ERGEBNIS: ruhig, Neustart erlaubt", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
