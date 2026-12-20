// Isolierter Test mit künstlichen Codebüchern. Keine Modelle, Uhren oder Ports.
#include <cassert>
#include <cstdint>
#include <future>
#include <thread>
#include <vector>

#define GGML_ASSERT assert
constexpr int CODEC_STREAM_CLASSES = 4;
constexpr int TOKENIZER_HOP_LENGTH = 1;
enum { QT_STATUS_OK, QT_STATUS_CANCELLED };

struct Timer { double ms() const { return 0; } };
struct Params {
    bool (*on_chunk)(const float *, int, void *);
    void * on_chunk_user_data;
};
struct Job { Params * params; };
struct TtsSlot {
    Job * job;
    bool finished = false;
    int fin_status = QT_STATUS_OK;
    struct { double codec_ms = 0; } perf;
};

struct PipelineCodec {
    std::promise<void> entered, resume;
    std::thread::id talker = std::this_thread::get_id();
    std::thread::id decoder;
    float pcm[8];
    int calls = 0;
    bool fail = false, cancel = false;
    std::vector<int> sizes;
};

const float * pipeline_codec_cpu_view(PipelineCodec * pc, const int32_t * codes, int n) {
    if (!pc->calls++) {
        pc->decoder = std::this_thread::get_id();
        pc->entered.set_value();
        pc->resume.get_future().wait();
    }
    assert(std::this_thread::get_id() == pc->decoder && pc->decoder != pc->talker);
    if (pc->fail) return nullptr;
    for (int i = 0; i < n; ++i) {
        assert(codes[n+i] == codes[i]+100);
        pc->pcm[i] = static_cast<float>(codes[i]);
    }
    return pc->pcm;
}

#include "codec_pipeline.h"

bool receive(const float * pcm, int n, void * context) {
    auto * pc = static_cast<PipelineCodec *>(context);
    assert(std::this_thread::get_id() == pc->talker);
    int offset = 0;
    for (int size : pc->sizes) offset += size;
    for (int i = 0; i < n; ++i) assert(pcm[i] == offset+i);
    pc->sizes.push_back(n);
    return !pc->cancel;
}

int main() {
    PipelineCodec pc;
    Params params{receive, &pc};
    Job job{&params};
    TtsSlot slot{&job};
    int32_t rows[16] = {0, 100}, ordered[16];
    CodecPipeline pipe;
    assert(!pipe.active());
    pipe.start(&pc);
    assert(pipe.active());
    assert(pipe.flush(slot, rows, 1, ordered, 2));
    pc.entered.get_future().wait();
    // Während der Decoder blockiert, füllt der Talker den nächsten Block.
    for (int i = 0; i < 7; ++i) {
        rows[2*i] = i+1;
        rows[2*i+1] = i+101;
    }
    assert(pipe.take(slot, false) && pc.sizes.empty());
    pc.resume.set_value();
    assert(pipe.flush(slot, rows, 7, ordered, 2));
    assert(pipe.take(slot, true));
    assert((pc.sizes == std::vector<int>{1, 4, 2, 1}));
    assert(pipe.take(slot, true) && pc.calls == 4);

    pc.sizes.clear();
    pc.cancel = true;
    for (int i = 0; i < 7; ++i) {
        rows[2*i] = i;
        rows[2*i+1] = i+100;
    }
    assert(pipe.flush(slot, rows, 7, ordered, 2));
    assert(slot.finished && slot.fin_status == QT_STATUS_CANCELLED && pc.calls == 5);
    slot = TtsSlot{&job};
    pc.cancel = false;
    pc.fail = true;
    assert(pipe.flush(slot, rows, 1, ordered, 2));
    assert(!pipe.take(slot, true));
    pc.fail = false;
    pc.sizes.clear();
    assert(pipe.flush(slot, rows, 1, ordered, 2));
    assert(pipe.take(slot, true) && pc.calls == 7 && pc.sizes.size() == 1);
}
