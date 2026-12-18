"""Nur lokale Archivkopien, kein git clone oder FetchContent."""
from pathlib import Path
import subprocess
import zipfile


def entpacken(archiv, ordner):
    with zipfile.ZipFile(archiv) as z:
        for eintrag in z.infolist():
            if eintrag.is_dir():
                continue
            dst = ordner / eintrag.filename.partition("/")[2]
            assert dst.resolve().is_relative_to(ordner.resolve())
            dst.parent.mkdir(exist_ok=True, parents=True)
            if not dst.exists():
                dst.write_bytes(z.read(eintrag))


entpacken(".laufzeit/port.zip", Path("port"))
entpacken("../runde2/.laufzeit/ggml.zip", Path("port/ggml"))
# Der Port wählt sonst immer die halbe logische Kernzahl.
backend = Path("port/src/backend.h")
src = backend.read_text(encoding="utf8")
if "HOMI_THREADS" not in src:
    alt = "int n = (int) std::thread::hardware_concurrency() / 2;"
    assert src.count(alt) == 1
    src = src.replace(alt, 'int n = std::getenv("HOMI_THREADS") ? std::atoi(std::getenv("HOMI_THREADS")) : 8;')
    assert src.count("set_fn(cpu, n_threads);") == 1
    src = src.replace("set_fn(cpu, n_threads);", "set_fn(cpu, n_threads);\n        } else { std::abort();")
    backend.write_text(src, encoding="utf8")
vc = r'C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
for cmd in ('cmake -S port -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF '
            '-DGGML_NATIVE=ON -DGGML_OPENMP=OFF -DGGML_CCACHE=OFF -DQWEN_SHARED=ON',
            'cmake --build build --target qwen test-abi-c -j 12'):
    subprocess.run(f'cmd.exe /d /s /c ""{vc}" && {cmd}"', check=True)
