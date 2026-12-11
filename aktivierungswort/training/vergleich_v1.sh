#!/usr/bin/env bash
cd /root/hey_homi && source .venv/bin/activate
nice -n 15 python skripte/vergleich.py v1=export_v1/hey_homi.tflite --aus vergleich_v1.md 2>&1 | grep -v -E 'Warning|warn' | tail -30
