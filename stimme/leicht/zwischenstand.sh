#!/usr/bin/env bash
# Misst den aktuellen Piper-Zwischenstand (last.ckpt) und hängt eine Zeile an zwischenstaende.md.
# Läuft auf der CPU, das Training auf der GPU bleibt ungestört (bis auf etwas CPU-Last).
set -euo pipefail
L="/f/EZ Tech & Solutions/homi/stimme/leicht"
T=/f/piper-train
PIPER=$T/.venv/Scripts/python.exe
WHISPER="/f/EZ Tech & Solutions/virtueller-prototyp/voice/.venv/Scripts/python.exe"
PRAAT=/f/Wuxia/neues-spiel-konzepte/audio/stimmen-lokal/.venv/Scripts/python.exe
CKPT=${CKPT:-$(ls -td $T/lauf1/lightning_logs/version_*/checkpoints/last.ckpt | head -1)}
Z="$L/zwischenstaende"
mkdir -p "$Z"

cp "$CKPT" "$Z/aktuell.ckpt"
EPOCH=$(HIP_VISIBLE_DEVICES= CUDA_VISIBLE_DEVICES= $PIPER -c "import torch,sys; print(torch.load(sys.argv[1], map_location='cpu', weights_only=False)['epoch'])" "$Z/aktuell.ckpt")
K=$(printf "e%03d" "$EPOCH")
if [ -f "$Z/$K-ton.tsv" ]; then rm -f "$Z/aktuell.ckpt"; echo "$K schon gemessen"; exit 0; fi
HIP_VISIBLE_DEVICES= CUDA_VISIBLE_DEVICES= $PIPER $T/export_alt.py --checkpoint "$Z/aktuell.ckpt" --output-file "$Z/$K.onnx" > /dev/null 2>&1
cp $T/lauf1/homi-g3.onnx.json "$Z/$K.onnx.json"
rm -f "$Z/aktuell.ckpt"

cd "$L"
$PIPER -B piper_mess.py "$Z/$K.onnx" 8 "$Z" "$K" > "$Z/$K-zeit.txt" 2>&1
"$WHISPER" -B zwischen_bewerten.py whisper "$Z" "$K"
$PRAAT -B zwischen_bewerten.py ton "$Z" "$K"
$PIPER -B zwischen_tabelle.py
echo "$K fertig"
