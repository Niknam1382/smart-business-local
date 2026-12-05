"""A1 (۱.۲.۳): «بررسیِ مدل» نباید رم را دو برابر کند.

۱) رمِ آزاد کم ⇒ مرحله‌یِ بار شدن «رد» می‌شود و هیچ ``Llama(`` ساخته نمی‌شود.
۲) رمِ آزاد کافی ⇒ مثلِ قبل بار می‌شود.
۳) ربات روشن است ⇒ UI اول می‌پرسد «خاموش شود؟»؛ «نه» = هیچ بررسی‌ای اجرا نمی‌شود؛ «بله» = خاموش، بررسی، روشنِ دوباره.
"""

import pytest
from fake_page import FakePage, collect_text, find, fire
from test_model_diagnose import gguf_file, install_llama, settings_for

from app.core import model_diagnose
from app.core.settings import AppSettings
from app.screens import ai_setup

GB = 1024**3


@pytest.fixture
def s0():
    return AppSettings(business_mode="store", user_name="آزمون")


def _step(report, key):
    return next(s for s in report.steps if s.key == key)


def test_low_ram_skips_load_and_builds_no_llama(tmp_path, monkeypatch):
    made = install_llama(monkeypatch)
    model = gguf_file(tmp_path / "m.gguf", size=2 * 1024 * 1024)
    # رمِ آزاد را کمتر از ۱٫۳ برابرِ حجمِ فایل می‌گیریم
    report = model_diagnose.run(settings_for(model), write_log=False, free_ram_fn=lambda: 1024)
    ram = _step(report, "ram")
    assert ram.status == "fail" and "ربات را خاموش کن" in ram.detail
    assert _step(report, "load").status == "skip" and _step(report, "reply").status == "skip"
    assert made == []  # هیچ Llama( ساخته نشد
    assert not report.ok


def test_low_ram_message_has_numbers_in_gigabytes(tmp_path, monkeypatch):
    install_llama(monkeypatch)
    model = gguf_file(tmp_path / "m.gguf", size=2 * 1024 * 1024)
    report = model_diagnose.run(settings_for(model), write_log=False, free_ram_fn=lambda: 0)
    detail = _step(report, "ram").detail
    assert "رمِ آزاد 0.0 گیگ" in detail and "می‌خواهد" in detail


def test_enough_ram_loads_as_before(tmp_path, monkeypatch):
    made = install_llama(monkeypatch)
    model = gguf_file(tmp_path / "m.gguf", size=2 * 1024 * 1024)
    report = model_diagnose.run(settings_for(model), write_log=False, free_ram_fn=lambda: 64 * GB)
    assert _step(report, "ram").status == "ok"
    assert _step(report, "load").status == "ok" and _step(report, "reply").status == "ok"
    assert len(made) == 1


def test_unknown_ram_does_not_block(tmp_path, monkeypatch):
    """اگر رم خوانده نشد (psutil نبود)، بررسی مثلِ قبل ادامه می‌دهد."""
    made = install_llama(monkeypatch)
    model = gguf_file(tmp_path / "m.gguf", size=2 * 1024 * 1024)
    report = model_diagnose.run(settings_for(model), write_log=False, free_ram_fn=lambda: None)
    assert all(s.key != "ram" for s in report.steps)
    assert len(made) == 1


def test_failed_earlier_steps_list_ram_as_skipped(tmp_path):
    report = model_diagnose.run(settings_for(tmp_path / "missing.gguf"), write_log=False)
    assert [s.key for s in report.steps] == ["file", "magic", "runtime", "ram", "load", "reply"]


# ----------------------------------------------------------------- UI


class FakeManager:
    def __init__(self, running):
        self.running = running
        self.calls = []

    def is_running(self):
        return self.running

    def stop(self, timeout=15.0):
        self.calls.append("stop")
        self.running = False
        return True

    def start(self):
        self.calls.append("start")
        self.running = True


def _patch_diagnose(monkeypatch, seen):
    class R:
        ok = True
        log_path = None

        def text(self):
            return "نتیجه‌یِ بررسی"

    def fake_run(settings, **kw):
        seen.append("run")
        return R()

    monkeypatch.setattr(model_diagnose, "run", fake_run)


def test_ui_asks_before_stopping_running_bot_and_no_runs_nothing(monkeypatch, s0):
    seen = []
    _patch_diagnose(monkeypatch, seen)
    manager = FakeManager(running=True)
    ctl = ai_setup.build(FakePage(), "fa", s0, lambda: None, manager)
    ask = find(ctl, "ai_diag_stop_confirm")
    assert ask.visible is False
    fire(find(ctl, "ai_test_btn"), "on_click")
    assert ask.visible is True and seen == [] and manager.calls == []
    assert "ربات موقتاً خاموش" in collect_text(ask)
    fire(find(ctl, "ai_diag_stop_no"), "on_click")
    assert ask.visible is False and seen == [] and manager.calls == []
    assert find(ctl, "ai_test_btn").disabled is False


def test_ui_yes_stops_runs_and_restarts_bot(monkeypatch, s0):
    seen = []
    _patch_diagnose(monkeypatch, seen)
    manager = FakeManager(running=True)
    ctl = ai_setup.build(FakePage(), "fa", s0, lambda: None, manager)
    fire(find(ctl, "ai_test_btn"), "on_click")
    fire(find(ctl, "ai_diag_stop_yes"), "on_click")
    assert manager.calls == ["stop", "start"] and seen == ["run"]
    text = find(ctl, "ai_test_result").value
    assert "نتیجه‌یِ بررسی" in text and "ربات دوباره روشن شد" in text


def test_ui_bot_off_runs_directly_without_question(monkeypatch, s0):
    seen = []
    _patch_diagnose(monkeypatch, seen)
    manager = FakeManager(running=False)
    ctl = ai_setup.build(FakePage(), "fa", s0, lambda: None, manager)
    fire(find(ctl, "ai_test_btn"), "on_click")
    assert seen == ["run"] and manager.calls == []
    assert find(ctl, "ai_diag_stop_confirm").visible is False


def test_ui_without_manager_still_works(monkeypatch, s0):
    seen = []
    _patch_diagnose(monkeypatch, seen)
    ctl = ai_setup.build(FakePage(), "fa", s0, lambda: None)
    fire(find(ctl, "ai_test_btn"), "on_click")
    assert seen == ["run"]
