"""H3 (۱.۲.۳): کارتِ «مسئولیتِ تو در برابرِ داده‌یِ مشتری‌ها» در «داده و ایمنی»: بدونِ ادعایِ حقوقی، با واقعیت‌هایِ قابلِ ردیابی به کد."""

import re
from pathlib import Path

from fake_page import FakePage, collect_text, find

from app.core.settings import AppSettings
from app.i18n import t
from app.screens import data_safety

ROOT = Path(__file__).resolve().parents[1]
LEGAL_CLAIMS = ("طبق قانون", "ماده ", "GDPR", "جریمه", "قانوناً", "الزامِ قانونی", "حکمِ قانون", "مجازات", "تضمین")


def _build(tmp_path):
    return data_safety.build(FakePage(), "fa", AppSettings(), data_dir=tmp_path)


def test_card_is_on_the_data_safety_screen_with_title_and_body(tmp_path):
    card = find(_build(tmp_path), "data_duty")
    text = collect_text(card)
    assert t("data.duty.title", "fa") in text and "/forget" in text and "پشتیبان" in text and "اجازه" in text


def test_it_says_clearly_that_it_is_not_legal_advice_and_makes_no_legal_claims():
    for lang in ("fa", "en"):
        body = t("data.duty.body", lang)
        assert ("مشورتِ حقوقی نیست" in body) if lang == "fa" else ("not legal advice" in body)
        assert not any(word in body for word in LEGAL_CLAIMS), lang


def test_every_factual_claim_is_backed_by_the_code():
    pipeline = (ROOT / "app/core/bot_pipeline.py").read_text(encoding="utf-8")
    assert '_is_command(message.text, "/forget")' in pipeline  # دستورِ /forget واقعاً هست
    invoices = (ROOT / "app/core/invoices.py").read_text(encoding="utf-8")
    assert "نام/تلفن/آدرسِ خریدار" in invoices and "مبالغ و سطرها می‌مونن" in invoices  # فقط هویت پاک می‌شود، مبلغ می‌ماند
    backup = (ROOT / "app/core/backup.py").read_text(encoding="utf-8")
    assert ".db" in backup  # فایلِ پشتیبان دیتابیس‌ها را دارد
    assert "SMART_BUSINESS" not in t("data.duty.body", "fa")


def test_voice_matches_the_tu_style_and_both_languages_have_the_same_four_points():
    fa, en = t("data.duty.body", "fa"), t("data.duty.body", "en")
    assert fa.count("•") == en.count("•") == 4
    assert not re.search("(?<![\u0600-\u06FF])شما(?![\u0600-\u06FF])", fa) and "تویی" in fa  # «شماره» شما نیست
