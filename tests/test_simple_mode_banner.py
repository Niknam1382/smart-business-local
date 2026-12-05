"""B2 (۱.۲.۳): «حالتِ ساده» برایِ مدلِ کوچک: نوار + کلیدِ «به‌هرحال ابزار رو روشن کن» + رفتارِ پایپ‌لاین.

صفحه‌یِ کاملِ «ربات‌ها» در این محیط اجرا نمی‌شود (به aiogram نیاز دارد: NOT RUN)؛ نوار جدا و اتصالش ایستا سنجیده می‌شود.
"""

import ast
from pathlib import Path
from types import SimpleNamespace

from fake_page import FakePage, collect_text, find, fire
from test_model_diagnose import gguf_file

from app.core import ai_engine, model_diagnose
from app.core.bot_pipeline import ConversationPipeline
from app.core.settings import AppSettings
from app.screens import ai_mode_banners

ROOT = Path(__file__).resolve().parents[1]


def _tiny(**kw):
    return AppSettings(business_mode="store", model_id="qwen25-05b", **kw)


def _big():
    return AppSettings(business_mode="store", model_id="qwen25-7b")


def test_banner_only_for_tiny_models():
    assert model_diagnose.is_tiny(_tiny())
    assert ai_mode_banners.simple_mode_banner(FakePage(), "fa", _big()) is None
    box = ai_mode_banners.simple_mode_banner(FakePage(), "fa", _tiny())
    assert "جواب نمی‌ده" in collect_text(box) and "حالتِ ساده" in collect_text(box)


def test_home_variant_is_read_only_and_points_to_bots():
    box = ai_mode_banners.simple_mode_banner(FakePage(), "fa", _tiny(), interactive=False)
    assert find(box, "simple_mode_force") is None and "ربات‌ها" in collect_text(box)


def test_switch_defaults_off_and_toggle_saves_and_changes_banner():
    settings, saves = _tiny(), []
    box = ai_mode_banners.simple_mode_banner(FakePage(), "fa", settings, lambda: saves.append(1), interactive=True)
    switch = find(box, "simple_mode_force")
    assert switch.value is False and settings.ai_force_tools is False
    switch.value = True
    fire(switch, "on_change")
    assert settings.ai_force_tools is True and saves == [1]
    assert "اشتباه" in collect_text(find(box, "simple_mode_box"))
    switch.value = False
    fire(switch, "on_change")
    assert settings.ai_force_tools is False and len(saves) == 2 and "جواب نمی‌ده" in collect_text(find(box, "simple_mode_box"))


def test_engine_is_simple_by_default_and_tools_when_forced(tmp_path, monkeypatch):
    monkeypatch.setattr(ai_engine, "_llama_available", lambda: True)
    model = gguf_file(tmp_path / "tiny.gguf")
    assert ai_engine.build_engine_from_settings(AppSettings(model_file_path=str(model))).simple_mode is True
    forced = ai_engine.build_engine_from_settings(AppSettings(model_file_path=str(model), ai_force_tools=True))
    assert forced.simple_mode is False


def test_pipeline_qa_follows_simple_mode_and_signature_changes():
    stub = SimpleNamespace(_qa_agent=object())
    mode = SimpleNamespace(ai_qa=True)
    simple = SimpleNamespace(simple_mode=True, chat_tools=lambda *a: None)
    tools = SimpleNamespace(simple_mode=False, chat_tools=lambda *a: None)
    assert ConversationPipeline._qa_enabled(stub, simple, mode) is False
    assert ConversationPipeline._qa_enabled(stub, tools, mode) is True
    sig = lambda s: ConversationPipeline._settings_signature(SimpleNamespace(_settings=s))  # noqa: E731
    assert sig(_tiny()) != sig(_tiny(ai_force_tools=True))


def test_banner_is_wired_into_home_and_bots_screens():
    for rel, call in (("app/screens/home.py", "simple_mode_banner"), ("app/screens/bot_connect.py", "simple_mode_banner")):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert call in names, rel
    assert "interactive=True" in (ROOT / "app/screens/bot_connect.py").read_text(encoding="utf-8")
