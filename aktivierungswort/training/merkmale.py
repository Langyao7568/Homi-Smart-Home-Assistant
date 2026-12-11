"""Erzeugt augmentierte Spektrogramm-Merkmale aus den Homi-Proben (Positive und deutsche Negative).

Aufteilung nach Stimme: Stimmen aus HELDOUT.txt gehen nur in validation/testing, der Rest nur in training.
"""
import argparse
import os
import shutil
from pathlib import Path

from mmap_ninja.ragged import RaggedMmap
from microwakeword.audio.augmentation import Augmentation
from microwakeword.audio.clips import Clips
from microwakeword.audio.spectrograms import SpectrogramGeneration


def verteile(quelle: Path, ziel: Path, heldout: set[str]):
    """Legt Symlinks fuer train und test an (Ordner neu aufgebaut)."""
    for teil in ("train", "test"):
        shutil.rmtree(ziel / teil, ignore_errors=True)
        (ziel / teil).mkdir(parents=True)
    zahl = {"train": 0, "test": 0}
    for wav in sorted(quelle.glob("*.wav")):
        teil = "test" if wav.name in heldout else "train"
        (ziel / teil / wav.name).symlink_to(wav)
        zahl[teil] += 1
    return zahl


def merkmale(eingang: Path, ausgang: Path, splits, augmenter, wiederholung):
    clips = Clips(input_directory=str(eingang), file_pattern="*.wav", max_clip_duration_s=None,
                  remove_silence=False, random_split_seed=None)
    for split, slide in splits:
        ziel = ausgang / split / "wakeword_mmap"
        if (ziel / ".fertig").exists():
            print("vorhanden:", ziel)
            continue
        shutil.rmtree(ziel, ignore_errors=True)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        gen = SpectrogramGeneration(clips=clips, augmenter=augmenter, slide_frames=slide, step_ms=10)
        RaggedMmap.from_generator(out_dir=str(ziel),
                                  sample_generator=gen.spectrogram_generator(split=None, repeat=wiederholung if split == "training" else 1),
                                  batch_size=100, verbose=True)
        (ziel / ".fertig").touch()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--daten", type=Path, required=True, help="Ordner mit positive/, negative/ und HELDOUT.txt")
    p.add_argument("--arbeit", type=Path, default=Path.home() / "hey_homi")
    args = p.parse_args()
    os.chdir(args.arbeit)

    heldout = {Path(z).name for z in (args.daten / "HELDOUT.txt").read_text(encoding="utf-8").split() if z.strip()}
    augmenter = Augmentation(
        augmentation_duration_s=3.2,
        augmentation_probabilities={"SevenBandParametricEQ": 0.1, "TanhDistortion": 0.1, "PitchShift": 0.1,
                                    "BandStopFilter": 0.1, "AddColorNoise": 0.1, "AddBackgroundNoise": 0.75,
                                    "Gain": 1.0, "RIR": 0.5},
        impulse_paths=["mit_rirs"], background_paths=["fma_16k", "audioset_16k"],
        background_min_snr_db=-5, background_max_snr_db=10, min_jitter_s=0.195, max_jitter_s=0.205,
    )
    for klasse in ("positive", "negative"):
        zahl = verteile(args.daten / klasse, args.arbeit / "clips" / klasse, heldout)
        print(klasse, zahl)
        basis = args.arbeit / "features" / klasse
        merkmale(args.arbeit / "clips" / klasse / "train", basis, [("training", 10)], augmenter, 2)
        merkmale(args.arbeit / "clips" / klasse / "test", basis, [("validation", 10), ("testing", 1)], augmenter, 1)


if __name__ == "__main__":
    main()
