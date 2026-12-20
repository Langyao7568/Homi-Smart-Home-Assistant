"""Gezielte Änderungen an der lokalen Port-Kopie. Quelle ist immer Runde 3."""
from pathlib import Path


def aendern(datei, stellen):
    original = Path("../runde3/port") / datei
    text = original.read_text("utf8")
    for alt, neu in stellen:
        assert text.count(alt) == 1, (datei, alt)
        text = text.replace(alt, neu)
    path = Path("port") / datei
    if text != path.read_text("utf8"):
        path.write_text(text, encoding="utf8")


def anwenden():
    # Ein Pool pro Backend. Bei der Pipeline teilen sich beide das Budget.
    pipeline()
    faltung()
    aendern("ggml/src/ggml-cpu/ggml-cpu.cpp", [
        ("#include <cctype>", "#include <cctype>\n#include <cstdlib>"),
        ("ggml_threadpool_t   threadpool;", "ggml_threadpool_t   threadpool;\n    ggml_threadpool_t owned = nullptr;"),
        ("    delete cpu_ctx;", """    if (cpu_ctx->owned) ggml_threadpool_free(cpu_ctx->owned);
    delete cpu_ctx;"""),
        ("    ctx->n_threads = n_threads;", """    ctx->n_threads = n_threads;
    if (std::getenv("HOMI_POOL") && !ctx->threadpool) {
        auto pp = ggml_threadpool_params_default(n_threads);
        pp.poll = 15;
        ctx->owned = ggml_threadpool_new(&pp);
        GGML_ASSERT(ctx->owned);
        ctx->threadpool = ctx->owned;
    }"""),
    ])
    # Der Worker besitzt die KV-Sets bis qt_free. Bei einem Slot kann kein anderer
    # Request die unveränderten Zeilen durch Slot-Kompaktierung überschreiben.
    aendern("src/pipeline-tts.cpp", [
        ("struct TtsEngine {", """#include "codec_pipeline.h"

struct TtsEngine {
    std::vector<float> last_prompt;
    int ramp_count = 0;"""),
        ("    e->codec_target    = 1;\n    e->codec_pending_n = 0;\n    return true;",
         """    e->codec_target    = 1;
    e->ramp_count = 0;
    e->codec_pending_n = 0;
    return true;"""),
        ("                    e->codec_target <<= 1;", """                    // Normal 1,2,4,8. Kurz 1,1,1,2,2,4,4,...
                    if (!std::getenv("HOMI_KURZ") || (++e->ramp_count >= 3 && e->ramp_count % 2 == 1
                                                      && e->codec_target < 4)) {
                        e->codec_target <<= 1;
                    }"""),
        ("        s->perf.codec_ms += t_seed.ms();", """        const double seed_ms = t_seed.ms();
        s->perf.codec_ms += seed_ms;
        qt_log(QT_LOG_INFO, "[Homi] Seed %.3f", seed_ms);"""),
        ("""    if (!talker_forward_prefill(&pt->talker, &pt->talker_kv, slot_idx, pt->sched, &pt->talker_arena, pt->hidden_bridge,
                                s.prompt.input_embed.data(), s.prompt.T_ctx, pt->use_flash_attn, pt->clamp_fp16,
                                params->dump_dir, &fw)) {""",
         """    const bool reuse = pt->max_batch == 1 && !params->dump_dir && std::getenv("HOMI_KV");
    const auto & input = s.prompt.input_embed;
    const size_t width = s.prompt.hidden;
    int past = 0;
    if (reuse && s.prompt.T_ctx <= pt->talker_kv.max_seq_len) {
        // Mindestens die letzte Zeile rechnen (Logits und Hidden Bridge).
        while (past + 1 < s.prompt.T_ctx && (past+1)*width <= e->last_prompt.size() &&
               std::memcmp(&input[past*width], &e->last_prompt[past*width], width*sizeof(float)) == 0) {
            ++past;
        }
    }
    const bool prefill_ok = past ?
        talker_forward_core(&pt->talker, &pt->talker_kv, slot_idx, pt->sched, &pt->talker_arena,
                            pt->hidden_bridge, &input[past*width], s.prompt.T_ctx-past, past,
                            pt->use_flash_attn, pt->clamp_fp16, false, nullptr, &fw) :
        talker_forward_prefill(&pt->talker, &pt->talker_kv, slot_idx, pt->sched, &pt->talker_arena, pt->hidden_bridge,
                               input.data(), s.prompt.T_ctx, pt->use_flash_attn, pt->clamp_fp16, params->dump_dir, &fw);
    if (prefill_ok && reuse) e->last_prompt = input;
    else e->last_prompt.clear();
    qt_log(QT_LOG_INFO, "[Homi] Prefix %d", past);
    if (!prefill_ok) {"""),
        ("    e->slots.reserve(maxM);", """    e->slots.reserve(maxM);
    if (pt->codec_bp.backend) e->pipe.start(&pt->codec);"""),
        ("codec_outs;       // per lane out or NULL", """codec_outs;       // per lane out or NULL
    CodecPipeline pipe;"""),
        ("    Timer         t_codec;\n    while (e->codec_pending_n > 0) {",
         """    if (e->pipe.active()) {
        const int n = e->codec_pending_n;
        e->codec_pending_n = 0;
        return e->pipe.flush(e->slots[0], e->codec_pending.data(), n, e->codec_codes.data(), K);
    }
    Timer         t_codec;
    while (e->codec_pending_n > 0) {"""),
        ("        bool      any_finish = false;", """        bool ok = !e->pipe.active() || e->pipe.take(e->slots[0], false);
        bool      any_finish = false;"""),
        ("        bool ok = true;\n        if (any_finish && e->codec_pending_n > 0) {",
         "        if (ok && any_finish && e->codec_pending_n > 0) {"),
        ("""        if (!ok) {
            qt_set_error("tts_engine_step: streaming codec decode failed");""",
         """        // Before retiring the job, drain even if EOS arrived exactly on a block boundary.
        if (e->pipe.active() && e->slots[0].finished) ok = e->pipe.take(e->slots[0], true) && ok;
        if (!ok) {
            e->codec_pending_n = 0;
            qt_set_error("tts_engine_step: streaming codec decode failed");"""),
        ("pipeline_codec_load(&pt->codec, codec_gguf_path, bp)",
         "pipeline_codec_load(&pt->codec, codec_gguf_path, pt->codec_bp.backend ? pt->codec_bp : bp)"),
    ])


def pipeline():
    header = Path(__file__).with_name("codec_pipeline.h").read_text("utf8")
    ziel = Path("port/src/codec_pipeline.h")
    if not ziel.exists() or ziel.read_text("utf8") != header:
        ziel.write_text(header, encoding="utf8")
    aendern("src/backend.h", [
        ("backend_init(const char * label, const char * device)",
         "backend_init(const char * label, const char * device, int threads = 0)"),
        ("int  n_threads   = backend_cpu_n_threads();",
         "int  n_threads   = threads ? threads : backend_cpu_n_threads();"),
    ])
    aendern("src/pipeline-tts.h", [
        ("struct PipelineTTS {", "struct PipelineTTS {\n    BackendPair codec_bp = {};"),
    ])
    aendern("src/qwen.cpp", [
        ('        q->bp = backend_init("Talker", params->abi_version >= 6 ? params->device : nullptr);',
         """        const auto * device = params->abi_version >= 6 ? params->device : nullptr;
        const int total = backend_cpu_n_threads();
        const bool split = std::getenv("HOMI_PIPELINE") && max_batch == 1 && total >= 2 &&
                           device && std::strcmp(device, "CPU") == 0;
        const int dec = split ? total / 2 : 0;
        q->bp = backend_init("Talker", device, total - dec);
        if (split) {
            q->pt.codec_bp = backend_init("Codec", device, dec);
            if (!q->pt.codec_bp.backend) qt_throw("qt_init: codec backend failed");
            qt_log(QT_LOG_INFO, "[Homi] Pipeline %d+%d", total - dec, dec);
        }"""),
        ("            while (!q->ref_queue.empty()) {",
         """            // An extraction must not race the private decoder.
            while (!q->ref_queue.empty() && (!q->pt.codec_bp.backend || !tts_engine_active(e))) {"""),
        ("    backend_release(q->bp.backend, q->bp.cpu_backend);",
         """    backend_release(q->pt.codec_bp.backend, q->pt.codec_bp.cpu_backend);
    backend_release(q->bp.backend, q->bp.cpu_backend);"""),
    ])
    anchor = "bool pipeline_codec_decode_stream_batch("
    view = "const float * pipeline_codec_cpu_view(PipelineCodec * pc, const int32_t * codes, int T)"
    aendern("src/pipeline-codec.h", [(anchor, view + ";\n" + anchor)])
    aendern("src/pipeline-codec.cpp", [(anchor, view + """ {
    // CPU only, one lane. The callback consumes the graph output before its next replay.
    if (pc->bp.has_gpu || pc->stream_sets != 2 || T < 1) return nullptr;
    int cls = 0;
    while (cls < CODEC_STREAM_CLASSES && (1 << cls) < T) ++cls;
    if (cls == CODEC_STREAM_CLASSES || (1 << cls) != T) return nullptr;
    auto * sg = codec_stream_graph_ensure(pc, cls, 1, false);
    if (!sg || !ggml_is_contiguous(sg->out) || sg->out->type != GGML_TYPE_F32 ||
        !codec_stream_run(pc, sg, codes, T, 1, 0, nullptr)) return nullptr;
    return static_cast<const float *>(sg->out->data);
}

""" + anchor)])


def faltung():
    # Kennzeichen nur an den pad-freien 1D-Graphen setzen. Der normale
    # 2D-Pfad und jede der bisherigen Varianten bleiben unverändert.
    anchor = "    return ggml_reshape_3d(ctx, y, y->ne[0], y->ne[2], y->ne[3]);"
    aendern("src/causal-trans-conv.h", [(anchor, """    if (std::getenv("HOMI_FALTUNG") && w->type == GGML_TYPE_F16 && w->ne[0] == 7 &&
        s == 1 && d >= 1 && d <= 9 && x->ne[2] == 1 && ggml_is_contiguous(x)) {
        y->op_params[6] = 1;
    }
""" + anchor)])
    anchor = "        //im2col for a patch\n        for (int64_t p = patch_start; p < patch_end; ++p) {"
    aendern("ggml/src/ggml-cpu/ops.cpp", [(anchor, """        // F16, K=7, stride=1, no padding, one row and lane. Reuse the
        // six overlapping taps. Preserve the exact layout and conversion.
        if (dst->op_params[6] == 1 && knl_w == 7 && knl_h == 1 && src_h == 1 && src->ne[3] == 1 &&
            kernel_type == GGML_TYPE_F16 && stride_x == 1 && !pad_x && !pad_y && dilation_x > 0 &&
            dilation_x <= 9 && ggml_is_contiguous(src) && patch_end - patch_start > dilation_x) {
            constexpr int tile = 256;
            ggml_fp16_t half[tile + 6 * 9];
            for (int64_t first = patch_start; first < patch_end; first += tile) {
                const int64_t n = std::min<int64_t>(tile, patch_end - first);
                for (int64_t ic = 0; ic < c_in; ++ic) {
                    const float * in = src_data + ic * src_w + first;
                    auto * out = static_cast<ggml_fp16_t *>(tmp) + (first - patch_start_batch) * knl_n + ic * 7;
                    if (n <= dilation_x) {
                        for (int64_t j = 0; j < n; ++j)
                            for (int k = 0; k < 7; ++k)
                                out[j * knl_n + k] = GGML_CPU_FP32_TO_FP16(in[j + k * dilation_x]);
                        continue;
                    }
                    for (int64_t j = 0; j < n + 6 * dilation_x; ++j)
                        half[j] = GGML_CPU_FP32_TO_FP16(in[j]);
                    for (int64_t j = 0; j < n; ++j)
                        for (int k = 0; k < 7; ++k)
                            out[j * knl_n + k] = half[j + k * dilation_x];
                }
            }
        } else
""" + anchor)])
