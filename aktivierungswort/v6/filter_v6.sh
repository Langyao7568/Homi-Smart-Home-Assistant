#!/bin/bash
cd "/f/EZ Tech & Solutions/homi/aktivierungswort"
W="F:/whisper-mess/.venv/Scripts/python.exe"
export PYTHONIOENCODING=utf-8
for s in a b; do echo "=== $(date +%T) Filter sprecher_$s"; $W v5/filter_v5.py --out v6/daten_v6/sprecher_$s 2>&1 | tail -20; echo "=== $(date +%T) Filter sprecher_$s Ende"; done
echo "=== $(date +%T) FERTIG"
