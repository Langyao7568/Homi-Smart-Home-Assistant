#!/usr/bin/env bash
# Trainiert "Hey Homi" (microWakeWord, CPU) und exportiert tflite + json. FORTSETZEN=1 verwendet vorhandene Checkpoints.
set -euo pipefail
ARBEIT="${ARBEIT:-$HOME/hey_homi}"
VERSION="${VERSION:?VERSION fehlt}"
NEG_GEWICHT="${NEG_GEWICHT:-6.0}"
SPEECH_GEWICHT="${SPEECH_GEWICHT:-10.0}"
SCHRITTE="${SCHRITTE:-20000}"
restore=1
if [[ "$VERSION" == v8 ]]; then
  FORTSETZEN=0
  restore=0
fi
cd "$ARBEIT"
if [ -e "export_$VERSION" ] || { [ -e "trained_models/hey_homi_$VERSION" ] && [ "${FORTSETZEN:-0}" != 1 ]; }; then
  echo "Version $VERSION existiert schon, Abbruch"
  exit 1
fi
cd "$ARBEIT"
source .venv/bin/activate

python - "$SCHRITTE" "$VERSION" "$NEG_GEWICHT" "$SPEECH_GEWICHT" <<'PY'
import sys, yaml
schritte = int(sys.argv[1]); version = sys.argv[2]; neg_gewicht = float(sys.argv[3]); speech_gewicht = float(sys.argv[4])
neg = lambda d, w, t="random": {"features_dir": d, "sampling_weight": w, "penalty_weight": 1.0, "truth": False,
                                 "truncation_strategy": t, "type": "mmap"}
config = {
    "window_step_ms": 10,
    "train_dir": f"trained_models/hey_homi_{version}",
    "features": [
        {"features_dir": "features/positive", "sampling_weight": 2.0, "penalty_weight": 1.0, "truth": True,
         "truncation_strategy": "truncate_start", "type": "mmap"},
        neg("features/negative", neg_gewicht, "truncate_start"),   # deutsche harte Negative ("Hey Romi" usw.)
        neg("negative_datasets/speech", speech_gewicht),
        neg("negative_datasets/dinner_party", 10.0),
        neg("negative_datasets/no_speech", 5.0),
        neg("negative_datasets/dinner_party_eval", 0.0, "split"),
    ],
    "training_steps": [schritte],
    "positive_class_weight": [1],
    "negative_class_weight": [20],
    "learning_rates": [0.001],
    "batch_size": 128,
    "time_mask_max_size": [0], "time_mask_count": [0], "freq_mask_max_size": [0], "freq_mask_count": [0],
    "eval_step_interval": 500,
    "clip_duration_ms": 1500,
    "target_minimization": 0.9,
    "minimization_metric": None,
    "maximization_metric": "average_viable_recall",
}
import os
# v5: zusaetzliche Merkmal-Ordner, Format "ordner=gewicht=true|false[;...]" (true = Positive)
for eintrag in filter(None, os.environ.get("ZUSATZ_FEATURES", "").split(";")):
    ordner, gewicht, wahr = eintrag.split("=")
    config["features"].append({"features_dir": ordner, "sampling_weight": float(gewicht), "penalty_weight": 1.0,
                               "truth": wahr == "true", "truncation_strategy": "truncate_start", "type": "mmap"})
    print("Zusatz-Merkmale:", ordner, gewicht, wahr)
stufe2 = int(os.environ.get("STUFE2_SCHRITTE", "0"))
if stufe2:  # zweite Phase mit kleinerer Lernrate (Feinschliff); alle Phasen-Listen verlaengern
    config["training_steps"].append(stufe2)
    config["learning_rates"].append(float(os.environ.get("STUFE2_LR", "0.0002")))
    for k in ("positive_class_weight", "negative_class_weight", "time_mask_max_size", "time_mask_count",
              "freq_mask_max_size", "freq_mask_count"):
        config[k].append(config[k][0])
yaml.safe_dump(config, open(f"training_parameters_{version}.yaml", "w"))
print("Konfiguration geschrieben,", schritte, "Schritte")
PY

python -m microwakeword.model_train_eval \
  --training_config=training_parameters_$VERSION.yaml \
  --train 1 --restore_checkpoint "$restore" \
  --test_tf_nonstreaming 0 --test_tflite_nonstreaming 0 --test_tflite_nonstreaming_quantized 0 \
  --test_tflite_streaming 0 --test_tflite_streaming_quantized 1 \
  --use_weights best_weights \
  mixednet --pointwise_filters "64,64,64,64" --repeat_in_block "1, 1, 1, 1" \
  --mixconv_kernel_sizes '[5], [7,11], [9,15], [23]' --residual_connection "0,0,0,0" \
  --first_conv_filters 32 --first_conv_kernel_size 5 --stride 3

[ -e "export_$VERSION" ] && { echo "export_$VERSION existiert schon"; exit 1; }
mkdir -p "export_$VERSION"
cp trained_models/hey_homi_$VERSION/tflite_stream_state_internal_quant/stream_state_internal_quant.tflite "export_$VERSION"/hey_homi.tflite
cat > "export_$VERSION"/hey_homi.json <<'JSON'
{
  "type": "micro",
  "wake_word": "Hey Homi",
  "author": "Homi",
  "website": "",
  "model": "hey_homi.tflite",
  "trained_languages": ["de"],
  "version": 2,
  "micro": {
    "probability_cutoff": 0.97,
    "sliding_window_size": 5,
    "feature_step_size": 10,
    "tensor_arena_size": 30000,
    "minimum_esphome_version": "2024.7.0"
  }
}
JSON
echo "Export fertig: $ARBEIT/export_$VERSION"
