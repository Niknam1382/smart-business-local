"""C4 (۱.۲.۳): وضعیتِ سراسریِ چندنخی پشتِ قفل است.

GPU (``ai_engine._GpuState``) پیش‌تر در A2 بود؛ این‌جا hardware (کشِ سخت‌افزار)، crypto (``_problem``)،
gpu_pack (``_activated_dir``) و لاگِ فایلیِ bot_manager. تک‌نمونه‌هایِ زمانِ راه‌اندازی (providerها و listenerها) عمداً بی‌قفل‌اند.
"""

import logging
import threading
import time

from cryptography.fernet import Fernet

from app.core import bot_manager, crypto, gpu_pack, hardware


def _run_threads(target, count=8):
    errors = []
    barrier = threading.Barrier(count)

    def wrapper():
        try:
            barrier.wait(timeout=5)
            target()
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=wrapper) for _ in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert not errors, errors


def test_locks_exist():
    assert hasattr(hardware, "_detect_lock") and hasattr(crypto, "_problem_lock")
    assert hasattr(gpu_pack, "_activated_lock") and hasattr(bot_manager, "_log_lock")


def test_hardware_detect_runs_once_under_concurrency(monkeypatch):
    calls = []

    def slow_ram():
        calls.append(1)
        time.sleep(0.05)
        return 16.0

    monkeypatch.setattr(hardware, "_cached", None)
    monkeypatch.setattr(hardware, "_detect_ram_gb", slow_ram)
    monkeypatch.setattr(hardware, "_detect_cpu_model", lambda: "cpu")
    monkeypatch.setattr(hardware, "_detect_gpu", lambda: ("", None))
    monkeypatch.setattr(hardware, "_detect_free_disk_gb", lambda path=None: 100.0)
    results = []
    _run_threads(lambda: results.append(hardware.detect()))
    assert len(calls) == 1 and len({id(r) for r in results}) == 1  # همه همان نمونه
    assert hardware.detect(force=True) is not results[0] and len(calls) == 2


def test_crypto_problem_is_set_once_and_logged_once(monkeypatch, tmp_path):
    monkeypatch.setenv("SMART_BUSINESS_DATA_DIR", str(tmp_path))
    (tmp_path / "secret.key").write_bytes(Fernet.generate_key())
    other = Fernet(Fernet.generate_key()).encrypt(b"x").decode()  # با کلیدِ دیگر رمز شده ⇒ InvalidToken
    crypto.clear_problem()
    records = []

    class Catch(logging.Handler):
        def emit(self, record):
            records.append(record)

    handler = Catch(level=logging.ERROR)
    crypto.logger.addHandler(handler)
    try:
        _run_threads(lambda: crypto.decrypt(other))
    finally:
        crypto.logger.removeHandler(handler)
    assert crypto.problem() == crypto.PROBLEM_UNREADABLE
    assert sum(1 for r in records if r.levelno == logging.ERROR) == 1
    crypto.clear_problem()
    assert crypto.problem() == ""


def test_gpu_pack_activate_state_is_consistent(monkeypatch, tmp_path):
    monkeypatch.setattr(gpu_pack, "_activated_dir", "")
    monkeypatch.setattr(gpu_pack, "status", lambda cuda="": type("S", (), {"installed": True})())
    monkeypatch.setattr(gpu_pack, "get_target", lambda cuda="": type("T", (), {"key": "k"})())
    monkeypatch.setattr(gpu_pack, "pack_dir", lambda key: tmp_path)
    monkeypatch.setattr(gpu_pack, "_llama_imported", lambda: False)
    added = []
    monkeypatch.setattr(gpu_pack, "_add_dll_dir", lambda d: added.append(str(d)))
    _run_threads(lambda: gpu_pack.activate())
    assert added == [str(tmp_path)] and gpu_pack._activated_dir == str(tmp_path)  # noqa: SLF001 — فقط یک‌بار اضافه شد
    gpu_pack.deactivate()
    assert gpu_pack._activated_dir == ""  # noqa: SLF001


def test_log_handler_is_created_once_under_concurrency(tmp_path):
    bot_manager.shutdown_logging()
    try:
        _run_threads(lambda: bot_manager.configure_logging(["secret-token"], log_dir=tmp_path))
        handlers = [h for h in logging.getLogger("app").handlers if h is bot_manager._log_handler]  # noqa: SLF001
        assert len(handlers) == 1
    finally:
        bot_manager.shutdown_logging()
    assert bot_manager._log_handler is None  # noqa: SLF001
