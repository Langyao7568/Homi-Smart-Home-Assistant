#!/usr/bin/env bash
cd /root/hey_homi && source .venv/bin/activate
cp "/mnt/f/EZ Tech & Solutions/homi/aktivierungswort/training/analyse_neg.py" skripte/
python skripte/analyse_neg.py 0.97 v1=export_v1/hey_homi.tflite v2=export_v2/hey_homi.tflite 2>&1 | grep -v -E '^I0000|WARNING|To enable|oneDNN|XNNPACK'
