#!/usr/bin/env bash
# Nachtwache Piper-Training auf PC 1: alle 30 min messen, bei Hänger/Absturz ab last.ckpt neu starten,
# am Ende letzten Stand plus beste val_mel-Checkpoints messen. Nur PC 1.
L="/f/EZ Tech & Solutions/homi/stimme/leicht"
T=/f/piper-train
Z="$L/zwischenstaende"
LOGW="$Z/wache.log"
LOG=$T/lauf1/training2.log
NEU=0; MAXNEU=5
log() { echo "$(date '+%d.%m. %H:%M') $*" >> "$LOGW"; }
laeuft() { powershell -NoProfile -Command "if (Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { \$_.CommandLine -match 'train_ohne_mos' }) { exit 0 } else { exit 1 }"; }
fertig() { tr '\r' '\n' < "$LOG" | grep -q "max_epochs=600"; }
beenden() { powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { \$_.CommandLine -match 'train_ohne_mos' } | % { taskkill /PID \$_.ProcessId /T /F }" >> "$LOGW" 2>&1; }
starten() {
  NEU=$((NEU+1)); local ck; ck=$(ls -t $T/lauf1/lightning_logs/version_*/checkpoints/last.ckpt | head -1)
  cp "$ck" $T/lauf1/fortsetzen-neu$NEU.ckpt
  LOG=$T/lauf1/training$((NEU+2)).log
  log "Neustart $NEU ab $ck -> $LOG"
  (cd $T && MIOPEN_FIND_MODE=FAST MIOPEN_LOG_LEVEL=3 nohup .venv/Scripts/python.exe train_ohne_mos.py fit --model.mos_metric none --data.voice_name homi-g3 --data.csv_path "F:/EZ Tech & Solutions/homi/stimme/leicht/piper-daten/metadata.csv" --data.audio_dir "F:/EZ Tech & Solutions/homi/stimme/leicht/piper-daten/wav" --model.sample_rate 22050 --data.espeak_voice de --data.cache_dir lauf1/cache --data.config_path lauf1/homi-g3.onnx.json --data.batch_size 24 --data.validation_split 0.02 --model.warmstart_ckpt vorlage/thorsten-medium.ckpt --trainer.max_epochs 600 --trainer.default_root_dir lauf1 --ckpt_path lauf1/fortsetzen-neu$NEU.ckpt > "$LOG" 2>&1 &)
}
log "Wache gestartet, Log $LOG"
while true; do
  sleep 1800
  if fertig; then log "Training fertig (max_epochs erreicht)"; break; fi
  alter=$(( $(date +%s) - $(stat -c %Y "$LOG") ))
  if ! laeuft; then
    log "Trainingsprozess fehlt ohne Abschluss"; tr '\r' '\n' < "$LOG" | grep -E "Error|Traceback" | tail -3 >> "$LOGW"
    [ $NEU -ge $MAXNEU ] && { log "Zu viele Neustarts, gebe auf"; break; }; starten; continue
  elif [ $alter -gt 1200 ]; then
    log "Hänger: Log seit $((alter/60)) min unverändert"
    [ $NEU -ge $MAXNEU ] && { log "Zu viele Neustarts, gebe auf"; beenden; break; }; beenden; sleep 10; starten; continue
  fi
  bash "$L/zwischenstand.sh" 2>&1 | grep -E "fertig|gemessen|Error|Traceback" >> "$Z/schleife.log"
done
# Endmessung: letzter Stand plus die zwei besten val_mel-Checkpoints über alle Versionen
bash "$L/zwischenstand.sh" >> "$Z/schleife.log" 2>&1
for ck in $(ls $T/lauf1/lightning_logs/version_*/checkpoints/epoch=*.ckpt | awk -F'val_mel=' '{print $2" "$0}' | sort -n | head -2 | cut -d' ' -f2); do
  CKPT="$ck" bash "$L/zwischenstand.sh" >> "$Z/schleife.log" 2>&1
done
log "Wache beendet, Neustarts: $NEU"
echo "Wache beendet, Neustarts: $NEU"
