"""A7 (۱.۲.۳): لایسنسِ مدل‌هایِ کاتالوگ برایِ ابزارِ تجاری.

۱) هیچ مدلِ ``commercial_ok != True`` «پیشنهادِ ما» (recommend یا نشانِ recommended) نمی‌شود (حالتِ فروشگاه)؛
۲) در حالتِ فروشگاه برچسبِ قرمزِ «برایِ فروش بررسی شود» روی آن‌ها هست و روی مدل‌هایِ آزاد نیست؛
۳) THIRD-PARTY-NOTICES.md همه‌یِ مدل‌ها و بسته‌هایِ requirements را دارد و در «درباره» لینک شده.
"""

import re
from pathlib import Path

import pytest
from fake_page import FakePage, collect_text, find
from test_ai_screens import patch_hw

from app import branding
from app.core import ai_engine, model_catalog
from app.core.hardware import HardwareInfo
from app.core.settings import AppSettings
from app.i18n import t
from app.version import __version__
from app.screens import about, ai_setup

ROOT = Path(__file__).resolve().parents[1]
NOTICES = (ROOT / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def _no_llama(monkeypatch):
    monkeypatch.setattr(ai_engine, "_llama_available", lambda: False)


def test_every_entry_has_a_license_decision_and_link():
    for entry in model_catalog.ENTRIES:
        assert entry.commercial_ok in (True, False, None), entry.id
        assert entry.license_url.startswith("https://"), entry.id
    assert {e.id for e in model_catalog.ENTRIES if e.commercial_ok is False} >= {"qwen25-3b", "aya-expanse-8b"}
    assert all(e.commercial_ok is None for e in model_catalog.ENTRIES if e.id.startswith(("gemma", "llama")))
    assert [e.sale_status for e in model_catalog.ENTRIES if e.id == "qwen25-3b"] == ["no"]


@pytest.mark.parametrize("ram", [2, 3, 4, 6, 8, 12, 16, 24, 32, 64])
def test_recommend_never_returns_a_model_without_commercial_license(ram):
    hw = HardwareInfo(ram_gb=ram, cpu_cores=8, gpu_model="", free_disk_gb=200.0)
    rec = model_catalog.recommend(hw, path_free_gb=200.0)
    assert rec is None or rec.commercial_ok is True
    for entry, state in model_catalog.ranked_for(hw, path_free_gb=200.0):
        shown = model_catalog.shop_state(entry, state)
        assert not (shown == "recommended" and entry.commercial_ok is not True)


def test_non_commercial_model_could_be_the_old_pick_without_the_rule():
    """سنجشِ خودِ قاعده: روی یک سیستمِ متوسط مدلِ qwen25-3b از نظرِ سخت‌افزار «recommended» است ولی در فروشگاه نمی‌شود."""
    entry = model_catalog.get_entry("qwen25-3b")
    hw = HardwareInfo(ram_gb=entry.good_ram_gb * 2, cpu_cores=8, gpu_model="", free_disk_gb=200.0)
    assert model_catalog.fit_state(hw, entry, 200.0) == "recommended"
    assert model_catalog.shop_state(entry, "recommended", for_sale=True) == "ok"
    assert model_catalog.shop_state(entry, "recommended", for_sale=False) == "recommended"
    legacy = model_catalog.recommend(hw, path_free_gb=200.0, for_sale=False)
    assert legacy is not None


def _screen(monkeypatch, mode):
    patch_hw(monkeypatch, ram_gb=64.0)
    return ai_setup.build(FakePage(), "fa", AppSettings(business_mode=mode, user_name="آزمون"), lambda: None)


def test_store_mode_shows_red_label_only_on_unclear_licenses(monkeypatch):
    ctl = _screen(monkeypatch, "store")
    label = t("ai.local.sale_check", "fa")
    for entry in model_catalog.ENTRIES:
        node = find(ctl, f"sale_check_{entry.id}")
        if entry.commercial_ok is True:
            assert node is None, entry.id
        else:
            assert node is not None and node.value == label, entry.id
    for entry in model_catalog.ENTRIES:
        if entry.commercial_ok is not True:
            badge = collect_text(find(ctl, f"badge_{entry.id}"))
            assert badge != t("ai.local.state_recommended", "fa"), entry.id


def test_consultant_mode_has_no_sale_labels(monkeypatch):
    ctl = _screen(monkeypatch, "consultant")
    assert all(find(ctl, f"sale_check_{e.id}") is None for e in model_catalog.ENTRIES)


def test_notices_cover_all_models_and_requirement_packages():
    for entry in model_catalog.ENTRIES:
        assert entry.repo in NOTICES and entry.license_url in NOTICES, entry.id
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    names = [m.group(1) for m in re.finditer(r"(?m)^([A-Za-z][A-Za-z0-9_.-]+)\s*(?:==|>=)", requirements)]
    assert len(names) >= 10
    lowered = NOTICES.lower()
    for name in names:
        assert name.lower() in lowered, name
    for name in ("llama.cpp", "Vazirmatn"):
        assert name in NOTICES


def test_about_screen_links_the_notices():
    root = about.build(FakePage(), "fa", AppSettings(), lambda: None, checker=None, version=__version__)
    button = find(root, "about_notices")
    assert button is not None
    assert branding.third_party_notices_url().endswith("/blob/main/THIRD-PARTY-NOTICES.md")
