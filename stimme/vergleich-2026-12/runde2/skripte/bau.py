"""CPU-Server mit abgeschalteter Textnormalisierung und wählbarer Threadzahl."""
from pathlib import Path
import os
import subprocess
import zipfile

src = Path("z/servers/ggml")
with zipfile.ZipFile(".laufzeit/ZONOS3-Mini.zip") as z:
    def original(name):
        return z.read(z.namelist()[0]+"servers/ggml/"+name).decode()

    cm = original("CMakeLists.txt")
    cm = cm[:cm.index("# Text normalization:")] + cm[cm.index("add_executable(zonos3-server "):]
    # git apply soll innerhalb des ausgepackten Archivs arbeiten.
    os.environ["GIT_CEILING_DIRECTORIES"] = str(Path.cwd())
    (src/"CMakeLists.txt").write_text(cm, encoding="utf8")
    cpp = original("src/zonos3.cpp")
    pos = cpp.index("\n", cpp.index('if (!m.backend) { fprintf(stderr, "zonos3: backend initialization failed'))
    cpp = '#include "ggml-cpu.h"\n' + cpp[:pos] + """
    if (!m.is_gpu && getenv("OMP_NUM_THREADS")) {
        int n = std::max(1, atoi(getenv("OMP_NUM_THREADS")));
        ggml_backend_cpu_set_n_threads(m.backend, n);
        fprintf(stderr, "CPU threads %d\\n", n);
    }
""" + cpp[pos:]
    (src/"src/zonos3.cpp").write_text(cpp, encoding="utf8")
(src/"src/server/textnorm.cpp").write_text("""
#include "server/textnorm.h"
#include <stdexcept>
namespace zs {
TextNormalizer::TextNormalizer() = default;
void TextNormalizer::Delete::operator()(zyphra_textnorm *) const {}
std::string TextNormalizer::normalize(const std::string &, const std::string &) const {
    throw std::logic_error("Set text_normalization=false");
}
}
""", encoding="utf8")

for command in (r'cmake -S z/servers/ggml -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=ON -DGGML_OPENMP=OFF -DCMAKE_CXX_FLAGS="/utf-8 /bigobj /EHsc /MD" -DCMAKE_C_FLAGS="/utf-8 /MD"',
                'cmake --build build --target zonos3-server spk-encoder-cli -j 12'):
    subprocess.run('cmd.exe /d /s /c ""C:\\Program Files (x86)\\Microsoft Visual Studio\\18\\BuildTools\\VC\\Auxiliary\\Build\\vcvars64.bat" && '+command+'"',check=True)
