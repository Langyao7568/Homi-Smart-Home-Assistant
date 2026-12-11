#!/usr/bin/env bash
cd /root/hey_homi
ls -la export_v1 export 2>&1 | head
cp "/mnt/f/EZ Tech & Solutions/homi/aktivierungswort/training/vergleich.py" skripte/
source .venv/bin/activate
python -c 'import soundfile, mmap_ninja; print("module ok")'
