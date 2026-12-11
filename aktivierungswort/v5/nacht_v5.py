"""Nachtlauf "Hey Homi" v5 auf PC 1 mit Wache. Alles fortsetzbar; ein erneuter Start macht dort weiter.

1. Warten, bis keine Whisper-Messung (messe_fw) und kein anderes Training laeuft.
2. Qwen3-TTS-Erzeugung (GPU). Wache: kommt 15 min keine neue Datei, wird neu gestartet (hoechstens 4x).
   Parallel laeuft der Whisper-Filter (CPU) immer wieder ueber das bisher Erzeugte (Cache), am Ende ein letztes Mal.
3. Homis eigene Stimme (Piper e441, 1500 Saetze) als Negative.
4. WSL: Fernfeld, Merkmale, Training (40000 Schritte), Abnahme v2/v5 (v5_synth.sh). Wache: 7 h, einmal neu starten.
Fortschritt: v5/STATUS.txt und v5/nacht.log
Aufruf: python nacht_v5.py   (keine Zusatzpakete noetig)
"""
import subprocess
import sys
import threading
import time
from pathlib import Path

HIER = Path(__file__).resolve().parent
V5 = HIER / "daten_v5"
QWEN = r"F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv\Scripts\python.exe"
WHISPER = r"F:\whisper-mess\.venv\Scripts\python.exe"
LOG = HIER / "nacht.log"


def log(text):
    zeile = f"{time.strftime('%F %T')} {text}"
    print(zeile, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(zeile + "\n")
    with (HIER / "STATUS.txt").open("a", encoding="utf-8") as f:
        f.write(zeile + "\n")


def andere_last():
    befehl = ("@(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'messe_[f]w|model_[t]rain' }).Count")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", befehl], capture_output=True, text=True)
    return r.stdout.strip() not in ("", "0")


def wav_zahl():
    return sum(1 for _ in (V5 / "roh").rglob("*.wav")) if (V5 / "roh").exists() else 0


def lauf(befehl, logname, **kw):
    with open(HIER / logname, "a", encoding="utf-8") as f:
        return subprocess.Popen(befehl, stdout=f, stderr=subprocess.STDOUT, **kw)


def main():
    while andere_last():
        log("Auf PC 1 laeuft eine Messung/ein Training - warte 5 min")
        time.sleep(300)
    log("Start Nachtlauf v5")

    # 2. Erzeugung mit Wache + Filter parallel
    fertig = threading.Event()

    def filter_schleife():
        while not fertig.is_set():
            if wav_zahl() > 200:
                p = lauf([WHISPER, str(HIER / "filter_v5.py"), "--out", str(V5)], "filter.log")
                p.wait()
            fertig.wait(600)

    t = threading.Thread(target=filter_schleife, daemon=True); t.start()
    for versuch in range(5):
        p = lauf([QWEN, str(HIER / "erzeuge_v5.py"), "--out", str(V5), "--stimmen", "240", "--nachrichten", "60"],
                 "erzeugung.log")
        letzte, seit = wav_zahl(), time.time()
        while p.poll() is None:
            time.sleep(60)
            n = wav_zahl()
            if n > letzte:
                letzte, seit = n, time.time()
            elif time.time() - seit > 15 * 60:
                log(f"Wache: seit 15 min keine neue Datei ({n}) - Erzeugung wird neu gestartet")
                p.kill(); p.wait(); break
        if p.returncode == 0:
            break
        log(f"Erzeugung beendet mit Code {p.returncode}, Versuch {versuch + 1}")
    else:
        log("Erzeugung nach 5 Versuchen nicht fertig - Abbruch"); sys.exit(1)
    log(f"Erzeugung fertig: {wav_zahl()} Dateien")
    fertig.set(); t.join()
    r = lauf([WHISPER, str(HIER / "filter_v5.py"), "--out", str(V5)], "filter.log").wait()
    if r != 0:
        log(f"Filter Code {r} - Abbruch"); sys.exit(1)
    log("Filter fertig: " + (V5 / "daten" / "BERICHT_filter.md").read_text(encoding="utf-8").split("Ordner:")[1].split("\n")[0])

    # 3. Homis Stimme
    r = lauf(["uv", "run", "--quiet", "--with", "piper-tts", "--with", "soundfile", "--with", "numpy", "python",
              str(HIER.parent / "training" / "piper_homi_negativ.py"), "1500", str(V5 / "daten")], "piper.log").wait()
    if r != 0:
        log(f"Piper Code {r} - Abbruch"); sys.exit(1)
    log("Homi-Stimme fertig")

    # 4. WSL: Fernfeld, Merkmale, Training, Abnahme
    skript = "/mnt/f/EZ Tech & Solutions/homi/aktivierungswort/v5/v5_synth.sh"
    for versuch in range(2):
        p = lauf(["wsl", "-d", "Ubuntu-homi", "-u", "root", "--", "bash", skript], "wsl.log")
        try:
            r = p.wait(timeout=7 * 3600)
        except subprocess.TimeoutExpired:
            log("Wache: WSL-Teil nach 7 h nicht fertig - wird neu gestartet (setzt fort)")
            p.kill(); subprocess.run(["wsl", "-d", "Ubuntu-homi", "-u", "root", "--", "pkill", "-f", "model_train_eval"])
            continue
        if r == 0:
            log("Nachtlauf v5 FERTIG - siehe ABNAHME_v5.md und ../export_v5"); return
        log(f"WSL-Teil Code {r}, Versuch {versuch + 1}")
    log("WSL-Teil nicht fertig - Abbruch"); sys.exit(1)


if __name__ == "__main__":
    main()
