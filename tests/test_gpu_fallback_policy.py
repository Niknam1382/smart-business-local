"""A2 (۱.۲.۳): بازگشت به CPU فقط برایِ خطایِ مربوط به GPU (یا نامعلوم).

برایِ هر «کدِ» خطا می‌سنجد چند بار ``Llama(`` ساخته می‌شود (۱ یا ۲) و پرچمِ «GPU شکست خورد» چه می‌شود.
"""

import pytest
from test_model_diagnose import gguf_file, install_llama

from app.core import ai_engine, model_diagnose


@pytest.fixture(autouse=True)
def _reset_flag():
    ai_engine.reset_gpu_offload_cache()
    yield
    ai_engine.reset_gpu_offload_cache()


# (متنِ خطایِ GPU، کدِ مورد‌انتظار، تعدادِ ساختنِ Llama، پرچمِ سراسری بعد از شکست)
CASES = [
    ("CUDA error: no kernel image is available", "gpu_build", 2, True),
    ("CUDA error: out of memory", "gpu_memory", 2, True),
    ("something strange happened", "unknown", 2, False),
    ("llama_model_load: error loading model", "load", 2, False),
    ("unknown model architecture: 'foo'", "arch", 1, False),
    ("invalid magic characters in file", "corrupt", 1, False),
    ("failed to open model: No such file", "open", 1, False),
    ("unable to allocate 9000 MiB", "memory", 1, False),
]


@pytest.mark.parametrize("raw,code,builds,flag", CASES)
def test_policy_per_error_code(tmp_path, monkeypatch, raw, code, builds, flag):
    assert model_diagnose.explain(raw).code == code  # خودِ جدولِ نگاشت
    made = install_llama(monkeypatch, gpu_load_error=RuntimeError(raw))
    engine = ai_engine.LocalEngine(gguf_file(tmp_path / "m.gguf"), n_gpu_layers=-1)
    if builds == 2:
        engine._ensure_loaded()  # noqa: SLF001 — با CPU بالا می‌آید
        assert engine.fallback_note and engine.n_gpu_layers == 0
        assert [m.kwargs["n_gpu_layers"] for m in made] == [-1, 0]
    else:
        with pytest.raises(ai_engine.AiEngineError) as err:
            engine._ensure_loaded()  # noqa: SLF001 — بی‌درنگ پیامِ فارسی
        assert len(made) == 1 and made[0].kwargs["n_gpu_layers"] == -1
        assert not engine.fallback_note
        assert not any(w in str(err.value).lower() for w in ("traceback", "llama", "ggml", "0x"))
    assert ai_engine.gpu_load_failed() is flag


def test_path_ascii_error_does_not_retry_on_cpu(tmp_path, monkeypatch):
    folder = tmp_path / "پوشه"
    folder.mkdir()
    made = install_llama(monkeypatch, gpu_load_error=RuntimeError("failed to load model from file"))
    engine = ai_engine.LocalEngine(gguf_file(folder / "m.gguf"), n_gpu_layers=-1)
    with pytest.raises(ai_engine.AiEngineError) as err:
        engine._ensure_loaded()  # noqa: SLF001
    assert len(made) == 1 and "حرفِ فارسی" in str(err.value)
    assert ai_engine.gpu_load_failed() is False


def test_cpu_engine_never_retries(tmp_path, monkeypatch):
    """با n_gpu_layers=0 هیچ تلاشِ دومی نیست، حتی برایِ خطایِ نامعلوم."""
    made = install_llama(monkeypatch, load_error=RuntimeError("something strange happened"))
    engine = ai_engine.LocalEngine(gguf_file(tmp_path / "m.gguf"), n_gpu_layers=0)
    with pytest.raises(ai_engine.AiEngineError):
        engine._ensure_loaded()  # noqa: SLF001
    assert len(made) == 1 and ai_engine.gpu_load_failed() is False


def test_flag_is_reset_by_reset_helper_and_guards_auto_layers(tmp_path, monkeypatch):
    install_llama(monkeypatch, gpu_load_error=RuntimeError("CUDA error: no kernel image is available"))
    engine = ai_engine.LocalEngine(gguf_file(tmp_path / "m.gguf"), n_gpu_layers=-1)
    engine._ensure_loaded()  # noqa: SLF001
    assert ai_engine.gpu_load_failed() is True
    ai_engine.reset_gpu_offload_cache()
    assert ai_engine.gpu_load_failed() is False


def test_gpu_state_is_lock_guarded_object():
    state = ai_engine._GpuState()  # noqa: SLF001
    assert state.offload() is None and state.load_failed() is False
    state.set_offload(True)
    state.mark_load_failed()
    assert state.offload() is True and state.load_failed() is True
    state.reset()
    assert state.offload() is None and state.load_failed() is False
    assert hasattr(state, "_lock")
