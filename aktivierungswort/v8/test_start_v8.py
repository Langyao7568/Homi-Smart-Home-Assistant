"""Testet die Bash-Steuerung in einer Kopie mit Platzhaltern für WSL, Inferenz und Trainer."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

BASIS = Path(__file__).resolve().parents[1]


def skript(ziel, text):
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(text, encoding="utf-8", newline="\n")
    ziel.chmod(0o755)


def bash(ordner, *args, **env):
    umgebung = dict(os.environ, TROCKEN="0", HART_GEWICHT="", TEST_PYTHON=sys.executable)
    umgebung.update(env)
    return subprocess.run(["bash", *args], cwd=ordner, env=umgebung, capture_output=True, encoding="utf-8", timeout=30)


@pytest.fixture
def projekt(tmp_path):
    ort = tmp_path / "lokal & klein"
    (ort / "v8").mkdir(parents=True)
    for name in ("starte_v8.sh", "v8_training.sh"):
        shutil.copyfile(BASIS / "v8" / name, ort / "v8" / name)
    return ort


def test_starter_haelt_beide_sperren_und_respektiert_fremde(projekt):
    starter = (BASIS / "v6/starte_v6.sh").read_text(encoding="utf-8")
    starter = starter.replace("/f/whisper-mess/OLLAMA_BELEGT.txt", '"$HIER/../belegt"')
    starter = starter.replace("wsl.exe", 'bash "$HIER/../wsl.sh"').replace("powershell.exe", "true")
    skript(projekt / "v6/starte_v6.sh", 'cygpath() { echo "$2"; }\n' + starter)
    (projekt / "v6/wsl_prozessmuster.txt").write_text("muster")
    skript(projekt / "wsl.sh", """
case "$*" in
  *wslpath*) echo "/test/v8" ;;
  *wsl_laufordner*) echo "/test/lauf" ;;
  *wsl_phase*)
    [[ -s belegt && -s v8/training.lock ]] || exit 5
    echo "$HART_GEWICHT $HART_NEGATIV_ANTEIL $WSLENV ${!#}" >> phasen
    if [[ "$ENDE" != 0 ]]; then
      echo "SHA-256-Überschneidung"
      for i in {0..9}; do echo "Index $i"; done
    fi
    exit "$ENDE" ;;
esac
""")
    lokal = projekt / "v8/training.lock"
    belegt = projekt / "belegt"
    for sperre in (lokal, belegt):
        sperre.write_text("fremd")
        lauf = bash(projekt, "v8/starte_v8.sh")
        assert lauf.returncode != 0 and "Sperr" in lauf.stderr
        assert sperre.read_text() == "fremd" and not (projekt / "phasen").exists()
        sperre.unlink()
    for code in (7, 0):
        lauf = bash(projekt, "v8/starte_v8.sh", ENDE=str(code), HART_GEWICHT="6.5",
                    HART_NEGATIV_ANTEIL="0.25" if code else "", WSLENV="TEST/u")
        assert lauf.returncode == code, lauf.stderr
        if code:
            assert "SHA-256-Überschneidung" in lauf.stderr and "Index 9" in lauf.stderr
        assert not lokal.exists() and not belegt.exists()
    variablen = "TEST/u:HART_GEWICHT/u:HART_NEGATIV_ANTEIL/u"
    assert (projekt / "phasen").read_text().splitlines() == [
        f"6.5 0.25 {variablen} --nur-training", f"6.5 0.5 {variablen} --nur-training",
        f"6.5 0.5 {variablen} --abnahme"]


@pytest.fixture
def arbeit(projekt):
    basis = projekt / "arbeit"
    gemeinsam = (BASIS / "v6/v6_training.sh").read_text(encoding="utf-8")
    # Git Bash darf in der Sandbox die Eltern des Temp-Ordners nicht durchlaufen.
    gemeinsam = gemeinsam.replace('ZIEL="$HIER/../export_', 'ZIEL="../export_')
    skript(projekt / "v6/v6_training.sh", gemeinsam.replace("/root/hey_homi", '"$PWD/arbeit"'))
    # Nur die YAML-Erstellung und der JSON-Export verwenden echtes Python.
    skript(basis / ".venv/bin/python", """#!/usr/bin/env bash
set -eu
case "$1" in
  -) exec "$TEST_PYTHON" "$@" ;;
  */fehlstarts_v7.py|*/daten_training_v8.py)
    [[ "$CUDA_VISIBLE_DEVICES" == -1 ]]
    echo "${1##*/} $*" >> schritte ;;
  */abnahme_v8.py) echo 0.93 > "$3" ;;
  *) exit 4 ;;
esac
""")
    skript(basis / ".venv/bin/activate", """
python() {
  if [[ "$1" == - ]]; then "$TEST_PYTHON" "$@"; return; fi
  [[ "$1" == -m && "$2" == microwakeword.model_train_eval ]] || exit 9
  echo "$*" > aufruf
  mkdir -p trained_models/hey_homi_v8/tflite_stream_state_internal_quant
  echo probe > trained_models/hey_homi_v8/tflite_stream_state_internal_quant/stream_state_internal_quant.tflite
}
""")
    skript(projekt / "training/trainieren_v.sh", (BASIS / "training/trainieren_v.sh").read_text(encoding="utf-8"))
    return basis


def test_abgebrochenes_training_stoppt_vor_analyse(projekt, arbeit):
    stand = arbeit / "trained_models/hey_homi_v8"
    stand.mkdir(parents=True)
    lauf = bash(projekt, "v8/v8_training.sh", FORTSETZEN="1")
    assert lauf.returncode != 0 and "Kein Fortsetzen" in lauf.stderr
    assert not (arbeit / "schritte").exists() and not (arbeit / "aufruf").exists()


@pytest.mark.parametrize(("gewicht", "erwartet"), [("", 8.0), ("4.25", 4.25)])
def test_v8_konfiguration_und_export(projekt, arbeit, gewicht, erwartet):
    lauf = bash(projekt, "v8/v8_training.sh", HART_GEWICHT=gewicht, FORTSETZEN="1", STUFE2_SCHRITTE="300")
    assert lauf.returncode == 0, lauf.stderr
    schritte = (arbeit / "schritte").read_text().splitlines()
    assert [z.split()[0] for z in schritte] == ["fehlstarts_v7.py", "daten_training_v8.py"]
    assert "--restore_checkpoint 0" in (arbeit / "aufruf").read_text()
    config = yaml.safe_load((arbeit / "training_parameters_v8.yaml").read_text())
    assert config["training_steps"] == [40000] and config["train_dir"] == "trained_models/hey_homi_v8"
    assert [(f["features_dir"].split("arbeit/")[-1], f["sampling_weight"], f["truth"]) for f in config["features"]] == [
        ("features/positive", 2, True), ("features/negative", 6, False), ("negative_datasets/speech", 10, False),
        ("negative_datasets/dinner_party", 10, False), ("negative_datasets/no_speech", 5, False),
        ("negative_datasets/dinner_party_eval", 0, False), ("v7s/features/positive", 3, True),
        ("v7s/features/negative", 6, False), ("v8s/features/hart_v7", erwartet, False)]
    assert config["features"][-1]["truncation_strategy"] == "truncate_start"
    export = projekt / "export_v8"
    assert json.loads((export / "hey_homi.json").read_text())["micro"]["probability_cutoff"] == 0.93
    assert (export / "hey_homi.tflite").read_text().strip() == "probe"
    lauf = bash(projekt, "v8/v8_training.sh", "--nur-training")
    assert lauf.returncode == 0 and "weiter zur Abnahme" in lauf.stdout
    assert (arbeit / "schritte").read_text().splitlines() == schritte
