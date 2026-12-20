"""Nur Kopien aus Runde 3. Im Arbeitsordner mit dem dortigen Python ausführen."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from port_patch import anwenden

PORT = Path("port")


def msvc(cmd):
    vc = Path(os.environ["ProgramFiles(x86)"])/"Microsoft Visual Studio/18/BuildTools/VC/Auxiliary/Build/vcvars64.bat"
    assert vc.is_file()
    subprocess.run(f'cmd.exe /d /s /c ""{vc}" && {cmd}"', check=True)


def pipeline_test():
    exe = Path(".laufzeit/test_pipeline.exe")
    if not exe.exists() or any(Path(p).stat().st_mtime_ns > exe.stat().st_mtime_ns
                               for p in ("codec_pipeline.h", "test_pipeline.cpp")):
        msvc("cl /nologo /std:c++17 /EHsc /utf-8 /Fo.laufzeit/test_pipeline.obj "
             "/Fe.laufzeit/test_pipeline.exe test_pipeline.cpp")
    subprocess.run([exe.resolve()], check=True, timeout=30)


def bauen(art):
    assert art in ("nativ", "avx2", "omp", "simd")
    if not PORT.exists():
        shutil.copytree("../runde3/port", PORT, ignore=shutil.ignore_patterns("__pycache__", ".git"))
    anwenden()
    ziel = "bau-" + art
    flags = "-DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_AVX512=OFF -DGGML_AVX_VNNI=OFF" if art == "avx2" else "-DGGML_NATIVE=ON"
    flags += " -DGGML_OPENMP=" + ("ON" if art == "omp" else "OFF")
    if art in ("simd", "avx2"):
        flags += " -DGGML_LLAMAFILE=ON"
    if art == "simd":
        flags += " -DGGML_AVX512_VNNI=ON"
    for cmd in (f"cmake -S port -B {ziel} -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF "
                f"-DGGML_CCACHE=OFF -DQWEN_SHARED=ON {flags}",
                f"cmake --build {ziel} --target qwen quantize test-abi-c -j 4"):
        msvc(cmd)
    subprocess.run([(Path(ziel)/"test-abi-c.exe").resolve()], check=True)
    ninja = (Path(ziel)/"build.ninja").read_text(encoding="utf8")
    assert ("/arch:AVX512" in ninja) == (art != "avx2")
    if art == "avx2":
        assert "/arch:AVX2" in ninja
    assert ("GGML_USE_OPENMP" in ninja) == (art == "omp")


if __name__ == "__main__":
    for kind in sys.argv[1:]:
        bauen(kind)
