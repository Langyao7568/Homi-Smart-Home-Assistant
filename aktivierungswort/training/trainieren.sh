#!/usr/bin/env bash
# Trainiert "Hey Homi" (microWakeWord, CPU) und exportiert tflite + json. Fortsetzbar.
set -euo pipefail
ARBEIT="${ARBEIT:-$HOME/hey_homi}"
SCHRITTE="${SCHRITTE:-20000}"
cd "$ARBEIT"
source .venv/bin/activate

python - "$SCHRITTE" <<'PY'
import sys, yaml
schritte = int(sys.argv[1])
neg = lambda d, w, t="random": {"features_dir": d, "sampling_weight": w, "penalty_weight": 1.0, "truth": False,
                                 "truncation_strategy": t, "type": "mmap"}
config = {
    "window_step_ms": 10,
    "train_dir": "trained_models/hey_homi",
    "features": [
        {"features_dir": "features/positive", "sampling_weight": 2.0, "penalty_weight": 1.0, "truth": True,
         "truncation_strategy": "truncate_start", "type": "mmap"},
        neg("features/negative", 6.0, "truncate_start"),   # deutsche harte Negative ("Hey Romi" usw.)
        neg("negative_datasets/speech", 10.0),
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
yaml.safe_dump(config, open("training_parameters.yaml", "w"))
print("Konfiguration geschrieben,", schritte, "Schritte")
PY

python -m microwakeword.model_train_eval \
  --training_config=training_parameters.yaml \
  --train 1 --restore_checkpoint 1 \
  --test_tf_nonstreaming 0 --test_tflite_nonstreaming 0 --test_tflite_nonstreaming_quantized 0 \
  --test_tflite_streaming 0 --test_tflite_streaming_quantized 1 \
  --use_weights best_weights \
  mixednet --pointwise_filters "64,64,64,64" --repeat_in_block "1, 1, 1, 1" \
  --mixconv_kernel_sizes '[5], [7,11], [9,15], [23]' --residual_connection "0,0,0,0" \
  --first_conv_filters 32 --first_conv_kernel_size 5 --stride 3

mkdir -p export
cp trained_models/hey_homi/tflite_stream_state_internal_quant/stream_state_internal_quant.tflite export/hey_homi.tflite
cat > export/hey_homi.json <<'JSON'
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
echo "Export fertig: $ARBEIT/export"
