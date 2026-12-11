#!/bin/bash
# Erzeugung v6 nacheinander (sprecher_a, dann sprecher_b), danach Filter. Harte Grenze 23:45.
cd "/f/EZ Tech & Solutions/homi/aktivierungswort"
Q="F:/Wuxia/neues-spiel-konzepte/audio/stimmen-lokal/.venv/Scripts/python.exe"
W="F:/whisper-mess/.venv/Scripts/python.exe"
export PYTHONIOENCODING=utf-8
rest() { echo $(( $(date -d 23:45 +%s) - $(date +%s) )); }
for s in a b; do
  t=VORLESETEXT.md; [ $s = b ] && t=VORLESETEXT-2.md
  [ "$(rest)" -lt 600 ] && { echo "$(date +%T) ABBRUCH: zu spät für sprecher_$s"; exit 2; }
  echo "=== $(date +%T) Erzeugung sprecher_$s"
  timeout "$(rest)" $Q v6/erzeuge_v6.py --out v6/daten_v6 --sprecher sprecher_$s --vorlesetext aufnahmen/$t
  rc=$?; echo "=== $(date +%T) Erzeugung sprecher_$s Ende (Code $rc)"
  [ $rc = 124 ] && { echo "ABBRUCH: Zeitgrenze 23:45 erreicht"; exit 3; }
done
for s in a b; do
  echo "=== $(date +%T) Filter sprecher_$s"
  $W v5/filter_v5.py --out v6/daten_v6/sprecher_$s 2>&1 | tail -15
done
echo "=== $(date +%T) FERTIG"
