#!/usr/bin/env bash
# "Hey Homi" v5 (synthetisch) - WSL-Teil auf PC 1: Fernfeld -> Merkmale -> Training -> Abnahme v2/v5. Fortsetzbar.
# Voraussetzung: erzeuge_v5.py, filter_v5.py und piper_homi_negativ.py sind durch (Ordner v5/daten).
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
TRAIN="$HIER/../training"
D="$HIER/daten_v5/daten"
export ARBEIT=/root/hey_homi VERSION=v5 SCHRITTE="${SCHRITTE:-40000}" NEG_GEWICHT=6.0 SPEECH_GEWICHT=10.0
W="$ARBEIT/v5s"
PY="$ARBEIT/.venv/bin/python"
schritt() { echo "=== $(date '+%F %T') v5 $1 ===" | tee -a "$ARBEIT/status.txt" "$HIER/STATUS.txt"; }
cd "$ARBEIT"

if [ ! -f "$W/.merkmale_fertig" ]; then
  schritt "Fernfeld"
  "$PY" "$HIER/fernfeld_v5.py" "$D" "$ARBEIT"
  schritt "Merkmale"
  rm -rf "$W"; mkdir -p "$W/daten/positive" "$W/daten/negative"
  cp "$D"/positiv/*.wav "$D"/positiv_fern/*.wav "$W/daten/positive/"
  cp "$D"/negativ/*.wav "$D"/negativ_homi/*.wav "$W/daten/negative/"
  # Validierung (nur Auswahl der besten Gewichte): Stimmen mit Nummer % 10 == 3; die Teststimmen (% 8 == 7) fehlen ohnehin
  ( cd "$W/daten"; ls positive negative | grep -E 'v5[sn]_[0-9]{2}3_' > HELDOUT.txt || true
    ls negative | grep -E '^homi_piper_[0-9]{3}0' >> HELDOUT.txt || true )
  echo "positive $(ls "$W/daten/positive" | wc -l), negative $(ls "$W/daten/negative" | wc -l), heldout $(wc -l < "$W/daten/HELDOUT.txt")"
  for x in mit_rirs fma_16k audioset_16k; do ln -sfn "$ARBEIT/$x" "$W/$x"; done
  nice -n 10 "$PY" "$TRAIN/merkmale.py" --daten "$W/daten" --arbeit "$W"
  touch "$W/.merkmale_fertig"
fi

if [ ! -f "export_v5/hey_homi.tflite" ]; then
  schritt "Training ($SCHRITTE Schritte)"
  export ZUSATZ_FEATURES="$W/features/positive=3.0=true;$W/features/negative=6.0=false"
  # fortsetzbar: vorhandenen Trainingsordner weiterverwenden (trainieren_v.sh bricht sonst ab)
  if [ -d trained_models/hey_homi_v5 ]; then sed 's/^if \[ -e "trained_models.*$//' "$TRAIN/trainieren_v.sh" > /tmp/trainieren_v5_weiter.sh
    nice -n 10 bash /tmp/trainieren_v5_weiter.sh; else nice -n 10 bash "$TRAIN/trainieren_v.sh"; fi
fi

schritt "Abnahme"
"$PY" "$HIER/abnahme_v5.py" --daten "$D" v2=export_v2/hey_homi.tflite v5=export_v5/hey_homi.tflite --aus "$HIER/ABNAHME_v5.md"
"$PY" "$TRAIN/vergleich.py" v2=export_v2/hey_homi.tflite v5=export_v5/hey_homi.tflite --aus "$HIER/vergleich_alt_v2_v5.md"
CUT=$(grep -o 'Gewählter Cutoff: v5 [0-9.]*' "$HIER/ABNAHME_v5.md" | awk '{print $4}')
mkdir -p "$HIER/../export_v5"
cp export_v5/hey_homi.tflite "$HIER/../export_v5/"
sed "s/\"probability_cutoff\": [0-9.]*/\"probability_cutoff\": ${CUT:-0.97}/" export_v5/hey_homi.json > "$HIER/../export_v5/hey_homi.json"
schritt "FERTIG (Cutoff ${CUT:-0.97}) -> export_v5, ABNAHME_v5.md"
