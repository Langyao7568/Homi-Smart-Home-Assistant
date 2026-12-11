#!/usr/bin/env bash
# Laedt Augmentierungs- und Negativdaten (wie im OHF-Notebook). Fortsetzbar.
set -euo pipefail
ARBEIT="${ARBEIT:-$HOME/hey_homi}"
cd "$ARBEIT"
source .venv/bin/activate

python - <<'PY'
import os, numpy as np, scipy.io.wavfile, datasets
from pathlib import Path
from tqdm import tqdm

if not Path("mit_rirs/.fertig").exists():
    os.makedirs("mit_rirs", exist_ok=True)
    ds = datasets.load_dataset("davidscripka/MIT_environmental_impulse_responses", split="train", streaming=True)
    for row in tqdm(ds, desc="RIR"):
        name = row["audio"]["path"].split("/")[-1]
        scipy.io.wavfile.write(os.path.join("mit_rirs", name), 16000, (row["audio"]["array"] * 32767).astype(np.int16))
    Path("mit_rirs/.fertig").touch()
PY

if [ ! -f audioset_16k/.fertig ]; then
  mkdir -p audioset audioset_16k
  # AudioSet liegt seit 2026 als Parquet vor (data/bal_train/NN.parquet, Spalte audio = {bytes, path}).
  [ -f audioset/09.parquet ] || wget -q -c -O audioset/09.parquet https://huggingface.co/datasets/agkphysics/AudioSet/resolve/main/data/bal_train/09.parquet \
    || { echo "FEHLER: AudioSet-Download fehlgeschlagen"; rm -f audioset/09.parquet; exit 1; }
  python - <<'PY'
import os, pyarrow.parquet as pq
os.makedirs("audioset/audio", exist_ok=True)
t = pq.read_table("audioset/09.parquet", columns=["video_id", "audio"])
for vid, audio in zip(t.column("video_id").to_pylist(), t.column("audio").to_pylist()):
    ext = os.path.splitext(audio.get("path") or "")[1] or ".flac"
    with open(f"audioset/audio/{vid}{ext}", "wb") as f:
        f.write(audio["bytes"])
print("AudioSet-Clips:", t.num_rows)
PY
  find audioset/audio -type f -print0 | xargs -0 -P 16 -I{} sh -c 'f="$1"; b="${f##*/}"; ffmpeg -loglevel error -y -i "$f" -ar 16000 -ac 1 -sample_fmt s16 "audioset_16k/${b%.*}.wav" || true' _ {}
  touch audioset_16k/.fertig
fi

if [ ! -f fma_16k/.fertig ]; then
  mkdir -p fma fma_16k
  [ -f fma/fma_xs.zip ] || wget -q -c -O fma/fma_xs.zip https://huggingface.co/datasets/mchl914/fma_xsmall/resolve/main/fma_xs.zip
  (cd fma && unzip -q -o fma_xs.zip)
  find fma -name '*.mp3' -print0 | xargs -0 -P 16 -I{} sh -c 'ffmpeg -loglevel error -y -i "$1" -ar 16000 -ac 1 -sample_fmt s16 "fma_16k/$(basename "$1" .mp3).wav"' _ {}
  touch fma_16k/.fertig
fi

mkdir -p negative_datasets
for f in dinner_party dinner_party_eval no_speech speech; do
  if [ ! -d "negative_datasets/$f" ]; then
    wget -q -c -O "negative_datasets/$f.zip" "https://huggingface.co/datasets/kahrendt/microwakeword/resolve/main/$f.zip" \
      || { echo "FEHLER: Download $f fehlgeschlagen"; exit 1; }
    unzip -q -o "negative_datasets/$f.zip" -d negative_datasets
    rm -f "negative_datasets/$f.zip"
  fi
done
echo "RIR: $(ls mit_rirs | wc -l), AudioSet: $(ls audioset_16k | wc -l), FMA: $(ls fma_16k | wc -l), Negativ-Sets: $(ls negative_datasets)"
