#!/usr/bin/env bash
# "Hey Homi" v5 auf PC 1 (WSL Ubuntu-homi): v2-Rezept + echte Tablet-Aufnahmen + Homis Piper-Stimme als Negative.
# Erst starten, wenn echt/roh befuellt ist. Nichts davon laeuft auf PC 2.
# Aufruf (Windows):  wsl -d Ubuntu-homi -u root -- bash "/mnt/f/EZ Tech & Solutions/homi/aktivierungswort/training/v5.sh"
# Schritte: Pruefung -> Schnitt -> Merkmale -> Training (40000 Schritte, wie v2) -> Abnahme v1/v2/v5. Fortsetzbar.
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
ECHT="$HIER/../echt"
export ARBEIT=/root/hey_homi VERSION="${VERSION:-v5}" SCHRITTE="${SCHRITTE:-40000}"
export NEG_GEWICHT=6.0 SPEECH_GEWICHT=10.0           # wie v2
V5="$ARBEIT/$VERSION-daten"
PY="$ARBEIT/.venv/bin/python"
schritt() { echo "=== $(date '+%F %T') $VERSION $1 ===" | tee -a "$ARBEIT/status.txt"; }

# 0. Eine Messung/ein Training pro Rechner: nicht neben der Whisper-Messung oder einem anderen Training starten
LAEUFT=$(powershell.exe -NoProfile -Command "@(Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -match 'messe_[f]w|model_[t]rain' }).Count" 2>/dev/null | tr -d '\r')
[ "${LAEUFT:-0}" = "0" ] || { echo "Auf PC 1 laeuft eine Messung (messe_fw) - Abbruch, spaeter starten"; exit 2; }
pgrep -f model_train_eval >/dev/null && { echo "Anderes Training laeuft - Abbruch"; exit 2; }

exec >> "$ARBEIT/lauf_$VERSION.log" 2>&1
schritt "Start"

# 1. Schnitt und Pruefung der echten Aufnahmen (+ Bericht echt/BERICHT_schnitt.md)
"$PY" "$HIER/echt_schneiden.py" "$ECHT"
POS=$(ls "$ECHT/positiv" | wc -l); NEG=$(ls "$ECHT/negativ" | wc -l); HOMI=$(ls "$ECHT/negativ_homi" 2>/dev/null | wc -l)
echo "echte Positive $POS, echte Negativ-Stuecke $NEG, Homi-Stimme $HOMI"
[ "$POS" -ge 60 ] || { echo "Zu wenige echte Rufe ($POS < 60) - Abbruch"; exit 3; }
[ "$NEG" -ge 200 ] || { echo "Zu wenig Hintergrund ($NEG Stuecke < 200 = 10 min) - Abbruch"; exit 3; }
[ "$HOMI" -ge 100 ] || { echo "Homi-Stimme fehlt (piper_homi_negativ.py zuerst) - Abbruch"; exit 3; }

# 2. Daten fuer merkmale.py: positive = echte Rufe, negative = Buero/TV + Homi-Stimme
#    Zurueckgehalten: HELDOUT_echt.txt (20 % der Rufe) + jedes 10. Negativ-Stueck (nur Validierung)
schritt "Merkmale"
rm -rf "$V5"; mkdir -p "$V5/daten/positive" "$V5/daten/negative"
cp "$ECHT"/positiv/*.wav "$V5/daten/positive/"
cp "$ECHT"/negativ/*.wav "$ECHT"/negativ_homi/*.wav "$V5/daten/negative/"
{ cat "$ECHT/HELDOUT_echt.txt"; ls "$V5/daten/negative" | awk 'NR % 10 == 0'; } > "$V5/daten/HELDOUT.txt"
for d in mit_rirs fma_16k audioset_16k; do ln -sfn "$ARBEIT/$d" "$V5/$d"; done
nice -n 10 "$PY" "$HIER/merkmale.py" --daten "$V5/daten" --arbeit "$V5"

# 3. Training: v2-Rezept + echte Positive (Gewicht 3) + echte Negative (Gewicht 6, wie die harten Negative)
schritt "Training ($SCHRITTE Schritte)"
cd "$ARBEIT"
export ZUSATZ_FEATURES="$V5/features/positive=3.0=true;$V5/features/negative=6.0=false"
nice -n 10 bash "$HIER/trainieren_v.sh"
ZIEL="$HIER/../export_$VERSION"; mkdir -p "$ZIEL" && cp "export_$VERSION"/* "$ZIEL"/
schritt "FERTIG"

# 4. Abnahme: alte Testdaten (synthetisch) + echte zurueckgehaltene Daten, v1/v2/v5 nebeneinander
args=(); for v in v1 v2 "$VERSION"; do args+=("$v=export_$v/hey_homi.tflite"); done
"$PY" "$HIER/vergleich.py" "${args[@]}" --aus "vergleich_bis_$VERSION.md"
"$PY" "$HIER/abnahme_echt.py" --echt "$ECHT" "${args[@]}" --aus "$HIER/../ABNAHME_$VERSION.md"
schritt "Abnahme fertig (ABNAHME_$VERSION.md)"
