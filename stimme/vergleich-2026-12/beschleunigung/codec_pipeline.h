// Ein Slot, CPU. Nur der Codec-Thread greift während eines Auftrags auf
// den Decoder zu. Callbacks und Slot-Zustand bleiben beim TTS-Worker.
#pragma once
#include <condition_variable>
#include <mutex>
#include <thread>

class CodecPipeline {
    std::mutex mu;
    std::condition_variable cv;
    std::thread worker;
    PipelineCodec * codec = nullptr;
    const int32_t * codes = nullptr;
    int frames = 0;
    bool stop = false, done = false;
    const float * pcm = nullptr;
    double decode_ms = 0;

    void run() {
        std::unique_lock<std::mutex> lock(mu);
        for (;;) {
            cv.wait(lock, [&]{ return stop || (frames && !done); });
            if (stop) return;
            lock.unlock();
            Timer t;
            try {
                pcm = pipeline_codec_cpu_view(codec, codes, frames);
            } catch (...) {
                pcm = nullptr;
            }
            decode_ms = t.ms();
            lock.lock();
            done = true;
            cv.notify_one();
        }
    }

public:
    void start(PipelineCodec * pc) {
        codec = pc;
        worker = std::thread(&CodecPipeline::run, this);
    }

    ~CodecPipeline() {
        if (!worker.joinable()) return;
        {
            std::lock_guard<std::mutex> lock(mu);
            stop = true;
            cv.notify_one();
        }
        worker.join();
    }

    bool active() const { return codec != nullptr; }

    // Ein Auftrag in Arbeit. Der Talker füllt währenddessen codec_pending.
    // Bis take() bleiben der Codepuffer und die Ausgabe des Graphen gültig.
    void submit(const int32_t * data, int n) {
        std::lock_guard<std::mutex> lock(mu);
        GGML_ASSERT(!frames);
        codes = data;
        frames = n;
        cv.notify_one();
    }

    bool take(TtsSlot & slot, bool wait) {
        std::unique_lock<std::mutex> lock(mu);
        if (!frames || (!done && !wait)) return true;
        cv.wait(lock, [&]{ return done; });
        int n = frames;
        done = false;
        frames = 0;
        lock.unlock();
        slot.perf.codec_ms += decode_ms;
        if (!pcm) return false;
        if (slot.fin_status == QT_STATUS_OK) {
            const auto * p = slot.job->params;
            Timer callback;
            if (!p->on_chunk(pcm, n * TOKENIZER_HOP_LENGTH, p->on_chunk_user_data)) {
                slot.finished = true;
                slot.fin_status = QT_STATUS_CANCELLED;
            }
            slot.perf.codec_ms += callback.ms();
        }
        return true;
    }

    // Auch den Restblock wie in der Basis in Zweierpotenzen aufteilen.
    bool flush(TtsSlot & slot, const int32_t * rows, int count, int32_t * ordered, int books) {
        while (count > 0) {
            if (!take(slot, true)) return false;
            if (slot.fin_status != QT_STATUS_OK) break;
            int n = 1 << (CODEC_STREAM_CLASSES - 1);
            while (n > count) n >>= 1;
            for (int k = 0; k < books; ++k)
                for (int t = 0; t < n; ++t)
                    ordered[k * n + t] = rows[t * books + k];
            submit(ordered, n);
            rows += n * books;
            count -= n;
        }
        return true;
    }
};
