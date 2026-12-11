import sys, json, wave, re, difflib, numpy as np
from faster_whisper import WhisperModel
D = sys.argv[1]; meta = json.load(open(f"{D}/meta.json", encoding="utf-8"))
m = WhisperModel(r'F:/EZ Tech & Solutions/virtueller-prototyp/voice/models/faster-whisper-small', device='cpu', compute_type='int8')
norm = lambda s: re.sub(r"[^\wäöüß ]", " ", s.lower()).split()
for e in meta:
    with wave.open(f"{D}/g3-{e['i']:02d}.wav") as w:
        sr = w.getframerate(); y = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
    y = np.interp(np.arange(0, len(y), sr / 16000), np.arange(len(y)), y).astype(np.float32)
    segs, _ = m.transcribe(y, language='de')
    e["whisper"] = " ".join(s.text.strip() for s in segs)
    e["treffer"] = round(max(difflib.SequenceMatcher(None, norm(e["original"]), norm(e["whisper"])).ratio(),
                             difflib.SequenceMatcher(None, norm(e["text"]), norm(e["whisper"])).ratio()), 3)
json.dump(meta, open(f"{D}/meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
