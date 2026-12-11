#!/usr/bin/env bash
cd /root/hey_homi && source .venv/bin/activate
[ -d export_v2 ] || cp -r export export_v2
[ -d trained_models/hey_homi_v2 ] || cp -r trained_models/hey_homi trained_models/hey_homi_v2
grep -a -E 'Cutoff' lauf_pc1.log | tail -25 > offiziell_v2.txt
python skripte/vergleich.py v1=export_v1/hey_homi.tflite v2=export_v2/hey_homi.tflite --aus vergleich_v1_v2.md 2>&1 | grep -v -E '^I0000|WARNING|To enable|oneDNN|XNNPACK' | tail -40
