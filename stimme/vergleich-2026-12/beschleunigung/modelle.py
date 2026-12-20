"""Original-Konverter aus Runde 3 mit kleinem lokalem GGUF-v3-Schreiber für F32."""
import hashlib
import json
import os
import struct
import subprocess
import sys
import types
from pathlib import Path

import numpy as np

R3 = Path("../runde3")
ZIEL = Path("modelle")
CODEC = R3/"modelle/gguf/qwen-tokenizer-12hz-F32.gguf"


def string(value):
    data = value.encode("utf8")
    return struct.pack("<Q", len(data)) + data


class F32Writer:
    """Nur die vom Base-Konverter verwendeten Metadaten und F32-Tensoren."""
    def __init__(self, path, arch):
        self.items, self.tensors = {}, {}
        self.file = Path(path).open("wb")
        self.add_string("general.architecture", arch)

    def put(self, key, kind, value):
        assert key not in self.items
        self.items[key] = string(key) + struct.pack("<I", kind) + value

    def add_string(self, key, value):
        self.put(key, 8, string(value))

    def add_uint32(self, key, value):
        self.put(key, 4, struct.pack("<I", value))

    def add_float32(self, key, value):
        self.put(key, 6, struct.pack("<f", value))

    def add_bool(self, key, value):
        self.put(key, 7, struct.pack("<?", value))

    def add_array(self, key, values):
        if isinstance(values[0], str):
            data, kind = b"".join(map(string, values)), 8
        else:
            data, kind = np.array(values, dtype="<i4").tobytes(), 5
        self.put(key, 9, struct.pack("<IQ", kind, len(values)) + data)

    def add_tensor(self, key, array):
        assert array.dtype == np.float32 and key not in self.tensors
        self.tensors[key] = np.ascontiguousarray(array)

    def write_header_to_file(self):
        self.file.write(struct.pack("<4sIQQ", b"GGUF", 3, len(self.tensors), len(self.items)))

    def write_kv_data_to_file(self):
        self.file.writelines(self.items.values())

    def write_tensors_to_file(self):
        pos = 0
        for key, x in self.tensors.items():
            self.file.write(string(key) + struct.pack(f"<I{x.ndim}QIQ", x.ndim, *x.shape[::-1], 0, pos))
            pos += x.nbytes + (-x.nbytes % 32)
        self.file.write(bytes(-self.file.tell() % 32))
        for x in self.tensors.values():
            self.file.write(memoryview(x).cast("B"))
            self.file.write(bytes(-x.nbytes % 32))

    def close(self):
        self.file.close()


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def konvertieren():
    os.environ["OMP_NUM_THREADS"] = "4"
    sys.modules["gguf"] = types.SimpleNamespace(GGUFWriter=F32Writer)
    sys.path.insert(0, str(R3/"port"))
    from convert import convert_talker_base

    assert sha(R3/"modelle/base/model.safetensors") == "180b3b10eb1c9f1b4db7806d5475bae3071c0243c299d49926bab1da3b6946f6"
    assert sha(CODEC) == "b16b95557c7c7340a121757bd6855b9609e1cf4ad3fad0778b89393293ae5f3d"
    ZIEL.mkdir(exist_ok=True)
    full = ZIEL/"talker-F32.gguf"
    tmp = ZIEL/"temp.gguf"
    if not full.exists():
        if convert_talker_base(R3/"modelle/base", tmp, "0.6B"):
            raise RuntimeError("Talker")
        tmp.replace(full)
    for source, variant in [(full, k) for k in ("Q4_K_M", "Q5_K_M", "Q6_K", "Q8_0")] + [(CODEC, "Q8_0")]:
        out = ZIEL / (("talker-" if source == full else "codec-") + variant + ".gguf")
        if not out.exists():
            subprocess.run([Path("bau-nativ/quantize.exe").resolve(), source, tmp, variant], check=True)
            tmp.replace(out)
    info = {p.name: dict(bytes=p.stat().st_size, sha256=sha(p)) for p in sorted(ZIEL.glob("*.gguf"))}
    assert info["talker-Q8_0.gguf"]["sha256"] == "d54dbaf10591421fa764ed630d764efa717ae40cd959bd48c66d4eb1af226426"
    Path("gewichte.json").write_text(json.dumps(info, indent=2), encoding="utf8")


if __name__ == "__main__":
    konvertieren()
