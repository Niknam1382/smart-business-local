"""«بررسیِ مدل» (۱٫۲٫۳): هر مرحله تستِ جدا، با llamaیِ جعلی که *هر* استثنایِ بارگذاری را می‌اندازد.

معیار: پیامِ خطا هرگز Traceback/نامِ فنی نشان نمی‌دهد و برایِ هر علت قدمِ بعدی دارد.
"""

import struct
import sys
import types

import pytest

from app.core import ai_engine, model_diagnose, paths
from app.core.settings import AppSettings

_TECH = ("traceback", "exception", "error", "llama", "ggml", "gguf_init", "0x", "runtimeerror", "valueerror", "oserror")


def gguf_file(path, version=3, size=2 * 1024 * 1024, head=None):
    data = head if head is not None else b"GGUF" + struct.pack("<I", version)
    path.write_bytes(data + b"\0" * (size - len(data)))
    return path


def settings_for(path):
    return AppSettings(model_file_path=str(path))


def install_llama(monkeypatch, load_error=None, gpu_load_error=None, run_error=None, reply="آماده‌ام"):
    """llama_cppِ جعلی؛ load_error: همیشه، gpu_load_error: فقط وقتی n_gpu_layers != 0، run_error: در create_chat_completion."""
    made = []

    class Llama:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.closed = False
            made.append(self)
            if load_error is not None:
                raise load_error
            if gpu_load_error is not None and kwargs.get("n_gpu_layers", 0) != 0:
                raise gpu_load_error

        def create_chat_completion(self, messages, **options):
            if run_error is not None:
                raise run_error
            return {"choices": [{"message": {"content": reply}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 5, "completion_tokens": 3}}

        def close(self):
            self.closed = True

    module = types.ModuleType("llama_cpp")
    module.Llama = Llama
    module.__spec__ = types.SimpleNamespace(name="llama_cpp", loader=None, submodule_search_locations=None)
    monkeypatch.setitem(sys.modules, "llama_cpp", module)
    ai_engine.reset_gpu_offload_cache()
    return made


@pytest.fixture(autouse=True)
def _reset_gpu_flag():
    ai_engine.reset_gpu_offload_cache()
    yield
    ai_engine.reset_gpu_offload_cache()


def step(report, key):
    return next(s for s in report.steps if s.key == key)


# ------------------------------------------------------------- نقشه‌یِ خطا → فارسی → قدمِ بعدی


@pytest.mark.parametrize(
    "raw, path, stage, code",
    [
        ("llama_model_load: error loading model architecture: unknown model architecture: 'qwen35'", None, "load", "arch"),
        ("key not found in model: qwen3.context_length", None, "load", "arch"),
        ("gguf_init_from_file: invalid magic characters", None, "load", "corrupt"),
        ("llama_model_load: tensor 'blk.1.ffn' data is not within the file bounds, model is corrupted or incomplete", None, "load", "corrupt"),
        ("unable to allocate 2048.00 MiB for buffer", None, "load", "memory"),
        ("std::bad_alloc", None, "load", "memory"),
        ("CUDA error: out of memory", None, "load", "gpu_memory"),
        ("cudaMalloc failed: out of memory", None, "load", "gpu_memory"),
        ("CUDA error: no kernel image is available for execution on the device", None, "load", "gpu_build"),
        ("ggml_cuda_init: failed to initialize CUDA: driver version is insufficient", None, "load", "gpu_build"),
        ("DLL load failed while importing _ctypes: The specified module could not be found", None, "load", "runtime"),
        ("Failed to load model from file: C:\\Users\\علی\\m.gguf", "C:\\Users\\علی\\m.gguf", "load", "path_ascii"),
        ("failed to open model: No such file or directory", None, "load", "open"),
        ("Failed to load model from file: /tmp/m.gguf", "/tmp/m.gguf", "load", "load"),
        ("llama_decode returned -1", None, "run", "context"),
        ("access violation 0xc0000005", None, "run", "crash"),
        ("something weird happened", None, "run", "run"),
        ("something weird happened", None, "load", "unknown"),
    ],
)
def test_error_map_gives_code_plain_persian_and_next_step(raw, path, stage, code):
    info = model_diagnose.explain(raw, path, stage)
    assert info.code == code
    assert info.message and info.next_step
    shown = info.text().lower()
    assert not any(word in shown for word in _TECH), shown
    assert any("\u0600" <= ch <= "\u06ff" for ch in info.message)  # فارسی


def test_error_map_never_echoes_the_raw_text():
    raw = "ZZ_SECRET_TOKEN_123 failed to load model"
    assert "ZZ_SECRET_TOKEN_123" not in model_diagnose.explain(raw).text()


# ------------------------------------------------------------- مرحله‌ی ۱: فایل


def test_step1_no_model_selected_skips_the_rest_and_writes_the_log():
    report = model_diagnose.run(AppSettings())
    assert step(report, "file").status == "fail" and "مدلی انتخاب نکرده" in step(report, "file").detail
    assert all(s.status == "skip" for s in report.steps[1:])
    assert report.ok is False
    log = paths.get_app_data_dir() / "logs" / model_diagnose.LOG_NAME
    assert report.log_path == log and log.read_text(encoding="utf-8").count("❌") == 1


def test_step1_missing_and_tiny_files(tmp_path):
    missing = AppSettings(model_file_path=str(tmp_path / "none.gguf"))
    assert step(model_diagnose.run(missing, write_log=False), "file").status == "fail"  # مسیرِ نامعتبر
    tiny = tmp_path / "t.gguf"
    tiny.write_bytes(b"GGUF\x03\0\0\0")
    report = model_diagnose.run(settings_for(tiny), write_log=False)
    assert step(report, "file").status == "fail" and "کامل نیست" in step(report, "file").detail


def test_step1_catalog_size_mismatch_means_incomplete_download(tmp_path, monkeypatch):
    from app.core import model_catalog

    entry = model_catalog.get_entry("qwen35-2b")
    s = AppSettings(model_id=entry.id, model_storage_path=str(tmp_path))
    gguf_file(tmp_path / entry.filename, size=3 * 1024 * 1024)  # حجمِ اشتباه
    report = model_diagnose.run(s, write_log=False)
    assert step(report, "file").status == "fail" and "ناقص" in step(report, "file").detail


# ------------------------------------------------------------- مرحله‌ی ۲: GGUF


@pytest.mark.parametrize(
    "head, word",
    [(b"<!DOCTYPE html><html>", "صفحه‌ی وب"), (b"PK\x03\x04zipzip", "فشرده"), (b"RIFFxxxxWAVE", "GGUF نیست")],
)
def test_step2_wrong_content_is_named(tmp_path, head, word):
    f = gguf_file(tmp_path / "m.gguf", head=head)
    report = model_diagnose.run(settings_for(f), write_log=False)
    assert step(report, "magic").status == "fail" and word in step(report, "magic").detail
    assert step(report, "load").status == "skip"


def test_step2_old_gguf_version_fails_and_v3_passes(tmp_path, monkeypatch):
    install_llama(monkeypatch)
    assert step(model_diagnose.run(settings_for(gguf_file(tmp_path / "a.gguf", version=1)), write_log=False), "magic").status == "fail"
    assert step(model_diagnose.run(settings_for(gguf_file(tmp_path / "b.gguf", version=3)), write_log=False), "magic").status == "ok"


# ------------------------------------------------------------- مرحله‌ی ۳: بخشِ اجرایِ مدل


def test_step3_runtime_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(ai_engine, "_llama_available", lambda: False)
    report = model_diagnose.run(settings_for(gguf_file(tmp_path / "m.gguf")), write_log=False)
    assert step(report, "runtime").status == "fail" and step(report, "load").status == "skip"


def test_step3_broken_dll_is_explained_and_technical_text_goes_only_to_the_log(tmp_path, monkeypatch):
    install_llama(monkeypatch)

    class Boom:
        def __getattr__(self, name):
            raise OSError("DLL load failed while loading llama.dll")

    # import واقعی را با ماژولی شبیه‌سازی می‌کنیم که هنگامِ import استثنا می‌دهد
    monkeypatch.setitem(sys.modules, "llama_cpp", None)  # import → ImportError
    monkeypatch.setattr(ai_engine, "_llama_available", lambda: True)
    report = model_diagnose.run(settings_for(gguf_file(tmp_path / "m.gguf")), write_log=True)
    s = step(report, "runtime")
    assert s.status == "fail" and not any(w in (s.detail + s.next_step).lower() for w in _TECH)
    assert "import llama_cpp" in report.log_path.read_text(encoding="utf-8")  # فقط در فایلِ log


# ------------------------------------------------------------- مرحله‌ی ۴: بار شدن


@pytest.mark.parametrize(
    "error, fragment",
    [
        (RuntimeError("llama_model_load: unknown model architecture: 'qwen35'"), "نسلِ تازه"),
        (RuntimeError("gguf_init_from_file: invalid magic characters"), "ناقص یا خراب"),
        (MemoryError("unable to allocate 3000 MiB"), "رمِ خالی"),
        (ValueError("Failed to load model from file: x"), "مدل بار نشد"),
        (OSError("DLL load failed while importing"), "بخشِ اجرایِ مدل"),
    ],
)
def test_step4_load_errors_become_plain_persian(tmp_path, monkeypatch, error, fragment):
    install_llama(monkeypatch, load_error=error)
    report = model_diagnose.run(settings_for(gguf_file(tmp_path / "m.gguf")), write_log=False)
    load = step(report, "load")
    assert load.status == "fail" and fragment in load.detail
    assert not any(w in (load.detail + load.next_step).lower() for w in _TECH)
    assert step(report, "reply").status == "skip"


def test_step4_a_weird_exception_from_the_factory_never_breaks_the_check(tmp_path, monkeypatch):
    install_llama(monkeypatch)

    def factory(_s):
        raise KeyError("boom")

    report = model_diagnose.run(settings_for(gguf_file(tmp_path / "m.gguf")), engine_factory=factory, write_log=False)
    assert step(report, "load").status == "fail"


def test_step4_gpu_load_failure_falls_back_to_cpu_and_says_so(tmp_path, monkeypatch):
    made = install_llama(monkeypatch, gpu_load_error=RuntimeError("CUDA error: no kernel image is available"))
    engine = ai_engine.LocalEngine(gguf_file(tmp_path / "m.gguf"), n_gpu_layers=-1)
    report = model_diagnose.run(settings_for(tmp_path / "m.gguf"), engine_factory=lambda _s: engine, write_log=False)
    assert [m.kwargs["n_gpu_layers"] for m in made] == [-1, 0]  # اول GPU، بعد خودکار CPU
    load = step(report, "load")
    assert load.status == "warn" and "پردازنده" in load.detail
    assert step(report, "reply").status == "ok" and report.ok
    assert ai_engine.gpu_load_failed() is True  # دیگر در همین اجرا GPU امتحان نمی‌شود
    assert ai_engine.auto_gpu_layers(types.SimpleNamespace(gpu_vram_gb=24), 10**9) == 0


def test_gpu_and_cpu_both_fail_gives_one_plain_message(tmp_path, monkeypatch):
    install_llama(monkeypatch, load_error=RuntimeError("unable to allocate 9000 MiB"))
    engine = ai_engine.LocalEngine(gguf_file(tmp_path / "m.gguf"), n_gpu_layers=-1)
    with pytest.raises(ai_engine.AiEngineError) as err:
        engine._ensure_loaded()  # noqa: SLF001
    assert "رمِ خالی" in str(err.value) and not any(w in str(err.value).lower() for w in _TECH)


# ------------------------------------------------------------- مرحله‌ی ۵: پاسخ


def test_step5_run_error_and_empty_reply(tmp_path, monkeypatch):
    f = gguf_file(tmp_path / "m.gguf")
    install_llama(monkeypatch, run_error=RuntimeError("llama_decode returned -1"))
    report = model_diagnose.run(settings_for(f), write_log=False)
    reply = step(report, "reply")
    assert reply.status == "fail" and "بلند" in reply.detail
    install_llama(monkeypatch, reply="")
    assert step(model_diagnose.run(settings_for(f), write_log=False), "reply").status == "fail"


def test_all_green_flow_writes_log_and_unloads_the_model(tmp_path, monkeypatch):
    made = install_llama(monkeypatch)
    report = model_diagnose.run(settings_for(gguf_file(tmp_path / "m.gguf")))
    assert report.ok and report.text().startswith("✅") and "مدل سالم است" in report.text()
    assert all(m.closed for m in made)  # رمِ مدل آزاد شد
    text = report.log_path.read_text(encoding="utf-8")
    assert "جزئیاتِ فنی" in text and "نسخه‌ی برنامه" in text


def test_tiny_model_gets_an_honest_note(tmp_path, monkeypatch):
    install_llama(monkeypatch)
    from app.core import model_catalog

    entry = model_catalog.get_entry("qwen25-05b")
    s = AppSettings(model_id=entry.id, model_storage_path=str(tmp_path))
    assert model_diagnose.is_tiny(s) is True
    assert model_diagnose.is_tiny(AppSettings(model_id="qwen35-4b")) is False
    path = ai_engine.resolve_model_path(s)
    gguf_file(path, size=entry.size_bytes if entry.expected_size else 2 * 1024 * 1024)
    report = model_diagnose.run(s, write_log=False)
    assert step(report, "tiny").status == "warn" and "فقط برایِ آزمایش" in step(report, "tiny").detail


def test_simple_mode_for_tiny_models_turns_the_tool_protocol_off(tmp_path, monkeypatch):
    """مدلِ زیرِ ۱ میلیارد «حالتِ ساده» می‌گیرد: ConversationPipeline برایش پروتکلِ ابزار (QA) را روشن نمی‌کند."""
    from app.core import bot_pipeline, model_catalog

    install_llama(monkeypatch)
    entry = model_catalog.get_entry("qwen25-05b")
    tiny = AppSettings(model_id=entry.id, model_storage_path=str(tmp_path))
    gguf_file(ai_engine.resolve_model_path(tiny), size=2 * 1024 * 1024)
    engine = ai_engine.build_engine_from_settings(tiny)
    assert engine.simple_mode is True
    big_entry = model_catalog.get_entry("qwen35-4b")
    big = AppSettings(model_id=big_entry.id, model_storage_path=str(tmp_path))
    gguf_file(ai_engine.resolve_model_path(big), size=2 * 1024 * 1024)
    big_engine = ai_engine.build_engine_from_settings(big)
    assert big_engine.simple_mode is False

    pipe = bot_pipeline.ConversationPipeline.__new__(bot_pipeline.ConversationPipeline)
    pipe._qa_agent = object()
    mode = types.SimpleNamespace(ai_qa=True)
    assert pipe._qa_enabled(engine, mode) is False  # noqa: SLF001
    assert pipe._qa_enabled(big_engine, mode) is True  # noqa: SLF001
