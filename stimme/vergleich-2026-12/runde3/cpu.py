"""Schmale Bindung an die öffentliche C-API aus port/src/qwen.h, ABI 6."""
from contextlib import contextmanager
import ctypes as c
import numpy as np
from basis import ROOT, alt, lesen

I, P, S, F, B = c.c_int, c.c_void_p, c.c_char_p, c.c_float, c.c_bool
Block = c.CFUNCTYPE(B, c.POINTER(F), I, P)


class Init(c.Structure):
    _fields_ = [("abi", I), ("talker", S), ("codec", S), ("fa", B), ("clamp", B),
                ("batch", I), ("chunk", F), ("device", S)]


class Ref(c.Structure):
    _fields_ = [("emb", P), ("dim", I), ("codes", P), ("frames", I), ("books", I)]


class Audio(c.Structure):
    _fields_ = [("samples", P), ("n", I), ("sr", I), ("channels", I)]


class TTS(c.Structure):
    _fields_ = [("abi", I), ("text", S), ("lang", S), ("instruct", S), ("speaker", S),
                ("ref_audio", P), ("n", I), ("ref_text", S), ("seed", c.c_int64),
                ("limit", I), ("temp", F), ("k", I), ("p", F), ("rep", F),
                ("sub_temp", F), ("sub_k", I), ("sub_p", F), ("dump", S),
                ("cancel", P), ("cancel_data", P), ("on_chunk", Block), ("user_data", P),
                ("emb", P), ("dim", I), ("codes", P), ("frames", I)]


@contextmanager
def stimme():
    lib = c.CDLL(str(ROOT/"build/qwen.dll"))
    for name, result, *args in [
        ("qt_init_default_params", None, c.POINTER(Init)), ("qt_init", P, c.POINTER(Init)),
        ("qt_tts_default_params", None, c.POINTER(TTS)), ("qt_last_error", S),
        ("qt_extract_voice_ref", I, P, P, I, c.POINTER(Ref)),
        ("qt_synthesize", I, P, c.POINTER(TTS), c.POINTER(Audio)),
        ("qt_voice_ref_free", None, c.POINTER(Ref)), ("qt_free", None, P)
    ]:
        fn = getattr(lib, name)
        fn.argtypes, fn.restype = args, result
    init, ref, p = Init(), Ref(), TTS()
    lib.qt_init_default_params(init)
    lib.qt_tts_default_params(p)
    assert init.abi == p.abi == 6 and init.batch in (0, 1)
    init.talker = b"modelle/gguf/qwen-talker-0.6b-base-Q8_0.gguf"
    init.codec = b"modelle/gguf/qwen-tokenizer-12hz-F32.gguf"
    init.device = b"CPU"
    ctx = lib.qt_init(init)
    if not ctx:
        raise RuntimeError(lib.qt_last_error())
    try:
        x, sr = lesen(alt.WAV)
        assert sr == 24000 and x.dtype == np.float32
        if lib.qt_extract_voice_ref(ctx, x.ctypes.data, len(x), ref):
            raise RuntimeError(lib.qt_last_error())
        assert ref.dim and ref.frames and ref.books == 16
        p.emb, p.dim, p.codes, p.frames = ref.emb, ref.dim, ref.codes, ref.frames
        p.ref_text, p.lang, p.seed = alt.referenz().encode(), b"german", 7

        def synthese(text, empfang):
            @Block
            def abholen(samples, n, _):
                if n > 0:
                    empfang(np.ctypeslib.as_array(samples, shape=(n,)).copy())
                return True

            p.text, p.limit, p.on_chunk = text.encode(), min(1024, max(64, 32+2*len(text))), abholen
            out = Audio()
            if lib.qt_synthesize(ctx, p, out):
                raise RuntimeError(lib.qt_last_error())
            assert not out.samples

        yield synthese
    finally:
        lib.qt_voice_ref_free(ref)
        lib.qt_free(ctx)
