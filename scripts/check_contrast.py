"""نسبتِ تضادِ WCAG ۲٫۱ برایِ جفت‌رنگ‌هایِ ``app/theme.py`` (F3، ۱.۲.۳).

    python scripts/check_contrast.py            # جدول؛ کدِ خروج همیشه ۰
    python scripts/check_contrast.py --strict   # اگر جفتِ ناموفقی بود کدِ خروج ۱

متن باید ≥ ۴٫۵:۱ باشد (WCAG AA)؛ عنصرِ رابط/آیکنِ درشت ≥ ۳:۱. این اسکریپت **رنگ را عوض نمی‌کند**؛ فقط می‌سنجد و گزارش می‌دهد.
رنگ‌هایِ شفاف (``#1FFFFFFF``) روی پس‌زمینه‌یِ ثابتِ نیوی ترکیب می‌شوند؛ اینجا فقط جفت‌هایِ رنگ‌هایِ توپُر آمده‌اند.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_MIN = 4.5
UI_MIN = 3.0

# (نامِ جفت، نامِ ثابتِ پیش‌زمینه، نامِ ثابتِ پس‌زمینه، نوع: text|ui)
PAIRS = (
    # --- حالتِ روشن
    ("متنِ اصلی روی کارت", "TEXT_PRIMARY_LIGHT", "CARD_LIGHT", "text"),
    ("متنِ اصلی روی زمینه", "TEXT_PRIMARY_LIGHT", "SURFACE_LIGHT", "text"),
    ("متنِ فرعی روی کارت", "TEXT_SECONDARY_LIGHT", "CARD_LIGHT", "text"),
    ("متنِ فرعی روی زمینه", "TEXT_SECONDARY_LIGHT", "SURFACE_LIGHT", "text"),
    ("لینک/رنگِ اصلی روی کارت", "PRIMARY", "CARD_LIGHT", "text"),
    ("متنِ دکمه‌یِ اصلی", "ON_SOLID", "PRIMARY", "text"),
    ("متنِ دکمه‌یِ موفقیت", "ON_SOLID", "SUCCESS", "text"),
    ("متنِ دکمه‌یِ خطر", "ON_SOLID", "DANGER", "text"),
    ("متنِ دکمه‌یِ هشدار", "ON_SOLID", "WARNING", "text"),
    ("موفقیت روی کارت", "SUCCESS", "CARD_LIGHT", "text"),
    ("خطا روی کارت", "DANGER", "CARD_LIGHT", "text"),
    ("هشدار روی کارت", "WARNING", "CARD_LIGHT", "text"),
    ("اطلاع روی کارت", "INFO", "CARD_LIGHT", "text"),
    ("خطا روی زمینه", "DANGER", "SURFACE_LIGHT", "text"),
    ("هشدار روی زمینه", "WARNING", "SURFACE_LIGHT", "text"),
    ("مرزِ کارت روی زمینه", "BORDER_LIGHT", "SURFACE_LIGHT", "ui"),
    ("کهربایی (ستونِ فروش) روی کارت", "ACCENT", "CARD_LIGHT", "ui"),
    # --- حالتِ تیره
    ("متنِ اصلی روی کارت (تیره)", "TEXT_PRIMARY_DARKMODE", "CARD_DARKMODE", "text"),
    ("متنِ اصلی روی زمینه (تیره)", "TEXT_PRIMARY_DARKMODE", "SURFACE_DARKMODE", "text"),
    ("متنِ فرعی روی کارت (تیره)", "TEXT_SECONDARY_DARKMODE", "CARD_DARKMODE", "text"),
    ("متنِ فرعی روی زمینه (تیره)", "TEXT_SECONDARY_DARKMODE", "SURFACE_DARKMODE", "text"),
    ("رنگِ اصلیِ روشن روی کارت (تیره)", "PRIMARY_LIGHT", "CARD_DARKMODE", "text"),
    ("موفقیت روی کارت (تیره)", "SUCCESS", "CARD_DARKMODE", "text"),
    ("خطا روی کارت (تیره)", "DANGER", "CARD_DARKMODE", "text"),
    ("هشدار روی کارت (تیره)", "WARNING", "CARD_DARKMODE", "text"),
    ("اطلاع روی کارت (تیره)", "INFO", "CARD_DARKMODE", "text"),
    # --- نوارِ کناری (نیوی)
    ("منویِ عادی روی نیویِ ابتدا", "SIDEBAR_TEXT_DIM", "SIDEBAR_GRADIENT_START", "text"),
    ("منویِ عادی روی نیویِ انتها", "SIDEBAR_TEXT_DIM", "SIDEBAR_GRADIENT_END", "text"),
    ("سرتیتر/زیرنویسِ منو روی نیویِ ابتدا", "SIDEBAR_TEXT_FAINT", "SIDEBAR_GRADIENT_START", "text"),
    ("سرتیتر/زیرنویسِ منو روی نیویِ انتها", "SIDEBAR_TEXT_FAINT", "SIDEBAR_GRADIENT_END", "text"),
    ("نشانِ نسخه روی نیوی", "SIDEBAR_ON_DARK", "SIDEBAR_GRADIENT_START", "text"),
)


def _channel(value: int) -> float:
    s = value / 255
    return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4


def parse_hex(color: str) -> tuple:
    """«#RRGGBB» ← (r, g, b)؛ «#AARRGGBB» هم پذیرفته می‌شود (آلفا نادیده؛ برایِ شفاف‌ها این جفت‌ها نیستند)."""
    text = color.lstrip("#")
    if len(text) == 8:
        text = text[2:]
    if len(text) != 6:
        raise ValueError(f"رنگِ نامعتبر: {color}")
    return int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16)


def luminance(color: str) -> float:
    r, g, b = (_channel(v) for v in parse_hex(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(fg: str, bg: str) -> float:
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def load_theme():
    sys.path.insert(0, str(ROOT))
    from app import theme

    return theme


def evaluate(theme=None) -> list:
    """فهرستِ ``dict(name, fg, bg, fg_hex, bg_hex, kind, ratio, minimum, ok)``."""
    theme = theme or load_theme()
    out = []
    for name, fg, bg, kind in PAIRS:
        fg_hex, bg_hex = getattr(theme, fg), getattr(theme, bg)
        value = ratio(fg_hex, bg_hex)
        minimum = TEXT_MIN if kind == "text" else UI_MIN
        out.append({"name": name, "fg": fg, "bg": bg, "fg_hex": fg_hex, "bg_hex": bg_hex, "kind": kind, "ratio": round(value, 2), "minimum": minimum, "ok": value >= minimum})
    return out


def main(argv=None) -> int:
    rows = evaluate()
    failed = [r for r in rows if not r["ok"]]
    for r in rows:
        mark = "OK  " if r["ok"] else "FAIL"
        print(f"{mark} {r['ratio']:>5}:1 (حداقل {r['minimum']})  {r['fg']} {r['fg_hex']} روی {r['bg']} {r['bg_hex']}  — {r['name']}")
    print(f"\n{len(rows) - len(failed)} از {len(rows)} جفت قبول؛ {len(failed)} ناموفق.")
    return 1 if (failed and argv and "--strict" in argv) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
