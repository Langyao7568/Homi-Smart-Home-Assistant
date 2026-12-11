"""Prüft Arbeitsdateien für das öffentliche Repository."""

import io
import os
import re
import stat
import subprocess
from pathlib import Path


_OKTETT = r"(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])"
_MUSTER = (
    ("Interne IPv4-Adresse", re.compile(
        rf"(?<![0-9])(?<![0-9]\.)(?:10\.{_OKTETT}|172\.(?:1[6-9]|2[0-9]|3[01])|192\.168)"
        rf"\.{_OKTETT}\.{_OKTETT}(?![0-9]|\.[0-9])"
    )),
    ("MAC-Adresse", re.compile(
        r"\b(?:[a-f0-9]{2}([:-])(?:[a-f0-9]{2}\1){4}[a-f0-9]{2}|"
        r"[a-f0-9]{4}(?:\.[a-f0-9]{4}){2})\b", re.IGNORECASE
    )),
    ("Roborock-Gerätenummer", re.compile(r"roborock_[a-z]+_[0-9]+", re.IGNORECASE)),
    ("Mobile-App-Dienst", re.compile(r"mobile_app_[a-z0-9_]+", re.IGNORECASE)),
    ("Windows-Benutzerpfad", re.compile(
        r"""(?:\b[a-z]:[\\/]+Users[\\/]+|\bUsers\\+)[^\s\\/<>:'"\x60|*?{}%$]+""", re.IGNORECASE
    )),
    ("JWT-artiger Token", re.compile(
        r"(?<![a-zA-Z0-9_-])eyJ[a-zA-Z0-9_-]{8,}\.[a-zA-Z0-9_-]{8,}\.[a-zA-Z0-9_-]{16,}"
    )),
)
_NAMENSREGEL = re.compile(
    r"s(?P<trenner>[/|#])(?P<name>[^\W\d_]+(?:[ '-][^\W\d_]+)*)"
    r"(?P=trenner)(?P<ersatz>.*)(?P=trenner)g?"
)


def finde_befunde(zeile):
    for art, muster in _MUSTER:
        for treffer in muster.finditer(zeile):
            yield art, treffer.group()


def git(ordner, *argumente, eingabe=None):
    return subprocess.check_output(
        ["git", *argumente], cwd=ordner, input=eingabe, stderr=subprocess.DEVNULL
    )


def namensfilter(repo, dateien):
    regeldatei = repo / os.fsdecode(git(repo, "rev-parse", "--git-path", "anon.sed").rstrip(b"\r\n"))
    if not regeldatei.is_file() or not dateien:
        return None, set()
    try:
        clean = git(repo, "config", "--get", "filter.anon.clean")
    except subprocess.CalledProcessError as fehler:
        if fehler.returncode != 1:
            raise
        return None, set()
    if b"anon.sed" not in clean:
        return None, set()

    # Die lokalen Suchtexte lesen, ohne die Arbeitsdateien durch sed zu schicken.
    namen = set()
    for zeile in regeldatei.read_text(encoding="utf-8-sig").splitlines():
        regel = _NAMENSREGEL.fullmatch(zeile.strip())
        if regel and regel["name"] != regel["ersatz"]:
            namen.add(regel["name"])
    if not namen:
        return None, set()

    attribute = git(repo, "check-attr", "-z", "--stdin", "filter", eingabe=b"\0".join(dateien) + b"\0")
    teile = attribute.rstrip(b"\0").split(b"\0")
    gefiltert = {pfad for pfad, _, wert in zip(teile[::3], teile[1::3], teile[2::3]) if wert == b"anon"}
    muster = re.compile("|".join(map(re.escape, sorted(namen, key=lambda name: (-len(name), name)))))
    return muster, gefiltert


def textzeilen(pfad):
    modus = pfad.lstat().st_mode
    if stat.S_ISLNK(modus):
        yield from os.readlink(pfad).splitlines()
    elif stat.S_ISREG(modus):
        with pfad.open("rb") as datei:
            anfang = datei.read(8192)
            if anfang.startswith((b"\xff\xfe\0\0", b"\0\0\xfe\xff")):
                kodierung = "utf-32"
            elif anfang.startswith((b"\xff\xfe", b"\xfe\xff")):
                kodierung = "utf-16"
            elif b"\0" in anfang:
                return
            else:
                kodierung = "utf-8-sig"
            datei.seek(0)
            with io.TextIOWrapper(datei, encoding=kodierung, errors="replace") as text:
                yield from text


def gekuerzt(wert):
    return wert[:min(4, len(wert) - 1)] + "..."


def main():
    try:
        repo = Path(os.fsdecode(git(None, "rev-parse", "--show-toplevel").rstrip(b"\r\n")))
        ausgabe = git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        dateien = sorted(set(ausgabe.split(b"\0")) - {b""})
        namen, gefiltert = namensfilter(repo, dateien)
    except (OSError, UnicodeError, subprocess.CalledProcessError):
        print("Git-Dateiliste oder Clean-Filter konnte nicht gelesen werden.")
        return 2

    befunde = 0
    lesefehler = 0
    hinweise = []
    for datei in dateien:
        pfad = os.fsdecode(datei)
        anzeige = pfad.replace("\r", r"\r").replace("\n", r"\n")
        try:
            for nummer, zeile in enumerate(textzeilen(repo / pfad), 1):
                for art, wert in finde_befunde(zeile):
                    print(f"{anzeige}:{nummer}: {art} ({gekuerzt(wert)})")
                    befunde += 1
                if datei in gefiltert:
                    for treffer in namen.finditer(zeile):
                        hinweise.append(
                            f"{anzeige}:{nummer}: Vorname ({gekuerzt(treffer.group())}) "
                            "wird beim Einchecken vom Filter ersetzt"
                        )
        except FileNotFoundError:
            continue
        except OSError:
            print(f"{anzeige}: Arbeitsdatei konnte nicht gelesen werden.")
            lesefehler += 1

    if hinweise:
        print("Vornamen-Treffer mit Clean-Filter")
        print("\n".join(hinweise))
    if befunde:
        print(f"{befunde} Befund(e).")
        return 1
    if lesefehler:
        return 2
    print("Keine Befunde.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
