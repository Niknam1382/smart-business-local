"""F3 (۱.۲.۳): نسبتِ تضادِ WCAG جفت‌رنگ‌هایِ ``app/theme.py`` (MEASURED).

رنگ عوض نشده؛ ۷ جفتِ ناموفق با تأییدِ مالک تصمیم‌گیری می‌شود. این تست نمی‌گذارد وضع بی‌صدا بدتر (یا بهتر) شود:
فهرستِ ناموفق‌ها باید دقیقاً ``KNOWN_FAILURES`` باشد؛ اگر رنگی را اصلاح کردی، اسمش را از این فهرست بردار.
"""

import contextlib
import importlib.util
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("check_contrast", ROOT / "scripts" / "check_contrast.py")
cc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cc)

# نامِ جفت ← دلیل/یادداشت (برایِ مالک)
KNOWN_FAILURES = {
    "خطا روی زمینه": "DANGER روی زمینه‌یِ روشن ۴٫۴۳:۱ (حداقل ۴٫۵)؛ کمی کم است. روی کارتِ سفید ۴٫۸۳ قبول است.",
    "مرزِ کارت روی زمینه": "مرزِ تزئینی؛ WCAG برایِ مرزِ صرفاً تزئینی تضادِ ۳:۱ نمی‌خواهد.",
    "کهربایی (ستونِ فروش) روی کارت": "ستونِ نمودارِ فروش ۲٫۱۵:۱؛ اگر ستون تنها حاملِ اطلاعات باشد ضعیف است (مقدارِ عددی کنارش هست؟ بررسیِ مالک).",
    "موفقیت روی کارت (تیره)": "متنِ سبز روی کارتِ تیره ۳٫۴۴:۱؛ حالتِ تیره رنگِ روشن‌تری می‌خواهد.",
    "خطا روی کارت (تیره)": "متنِ قرمز روی کارتِ تیره ۳٫۵۷:۱.",
    "هشدار روی کارت (تیره)": "متنِ کهربایی‌تیره روی کارتِ تیره ۳٫۴۴:۱.",
    "اطلاع روی کارت (تیره)": "متنِ آبی روی کارتِ تیره ۲٫۹۱:۱ (ضعیف‌ترین).",
}


def test_wcag_formula_against_known_values():
    assert round(cc.ratio("#000000", "#FFFFFF"), 2) == 21.0
    assert cc.ratio("#FFFFFF", "#FFFFFF") == 1.0
    assert round(cc.ratio("#777777", "#FFFFFF"), 2) == 4.48  # مثالِ شناخته‌شده: درست زیرِ ۴٫۵
    assert round(cc.ratio("#767676", "#FFFFFF"), 2) == 4.54
    assert cc.ratio("#123456", "#FEDCBA") == cc.ratio("#FEDCBA", "#123456")
    assert cc.parse_hex("#1FFFFFFF") == (255, 255, 255) and cc.parse_hex("#0F172A") == (15, 23, 42)


def test_every_pair_refers_to_a_real_theme_colour_and_pairs_cover_both_modes():
    theme = cc.load_theme()
    for name, fg, bg, kind in cc.PAIRS:
        assert kind in ("text", "ui"), name
        for const in (fg, bg):
            assert isinstance(getattr(theme, const), str) and getattr(theme, const).startswith("#"), (name, const)
    names = [p[0] for p in cc.PAIRS]
    assert len(names) == len(set(names)) and len(names) >= 25
    assert any("(تیره)" in n for n in names) and any("نیوی" in n for n in names)


def test_failing_pairs_are_exactly_the_known_list():
    failed = {r["name"] for r in cc.evaluate() if not r["ok"]}
    assert failed == set(KNOWN_FAILURES), f"تازه خراب: {sorted(failed - set(KNOWN_FAILURES))}؛ اصلاح‌شده (از فهرست بردار): {sorted(set(KNOWN_FAILURES) - failed)}"


def test_main_reports_and_strict_mode_fails_while_there_are_failures():
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert cc.main([]) == 0
        assert cc.main(["--strict"]) == 1
    out = buffer.getvalue()
    assert "FAIL" in out and "جفت قبول" in out
