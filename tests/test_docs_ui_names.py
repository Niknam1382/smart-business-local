"""F4 (۱.۲.۳): «نامِ دکمه/صفحه‌ای که در مستندات و راهنما در «…» آمده واقعاً در برنامه هست».

``test_guide.py`` فقط چند مقاله را می‌سنجید؛ این نگهبان README، ``docs/*.md`` و همه‌یِ راهنمایِ داخلیِ برنامه (``assets/guide/``)
را می‌گیرد. هر «عبارتِ کوتاهِ فارسی» که شبیهِ نامِ رابط است (≤ ۵ کلمه، بدونِ نقطه‌گذاری) باید یکی از این‌ها باشد: بخشی از متنِ
برنامه (i18n، صفحه‌ها، shop_texts)، عنوانِ یک مقاله‌یِ راهنما، یا در ``ALLOWED`` با دلیل (نقلِ مثال، پیامِ ویندوز/تلگرام، حالتِ حذف‌شده).
مسیرِ «الف ← ب» جزءبه‌جزء سنجیده می‌شود. فقط نام‌هایِ فارسی؛ انگلیسی/عدد/ایموجی کنار گذاشته می‌شود.
"""

import re
from pathlib import Path

from test_no_orphan_text_assertions import _app_corpus, _plain

ROOT = Path(__file__).resolve().parents[1]
QUOTED = re.compile(r"«([^«»\n]{2,60})»")
EMOJI = re.compile("[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u2B00-\u2BFF]")
LETTERS = re.compile("[\u0621-\u064a]")
PUNCT = re.compile(r"[.؟!؛:،,]")
SLASH = re.compile(r"\s*[←/]\s*")  # «الف ← ب» و «الف/ب» جزءبه‌جزء

# (فایل، عبارت) ← دلیل. فقط چیزهایی که **نامِ رابط نیستند**.
_EX = "نقلِ مثالی از پیامِ مشتری/مالک، نه نامِ رابط"
_SYS = "پیام یا نامِ بخشی از ویندوز/تلگرام/خطایِ برنامه که راهنما نقل می‌کند"
_GONE = "حالت یا گزینه‌ای که راهنما صریحاً می‌گوید حذف شده/وجود ندارد"
_DESC = "توصیفِ حالت یا مفهوم در جمله، نه نامِ دکمه"
ALLOWED = {
    ("assets/guide/fa/ai.md", "سرعت واقعی GPU"): _DESC,
    ("assets/guide/fa/ai.md", "نگه‌داشتن پاسخ‌ها (کش)"): _GONE + " — نیازِ بازبینیِ مالک: در تنظیمات «کشِ پاسخ‌هایِ تکراری» هست؛ جمله ممکن است گیج‌کننده باشد",
    ("assets/guide/fa/ai.md", "سفارش را ثبت کن"): _EX,
    ("assets/guide/fa/bot.md", "فروشگاه نمونه"): _EX,
    ("assets/guide/fa/bot.md", "هوش مصنوعی در این پیام‌رسان"): _DESC,
    ("assets/guide/fa/faq.md", "جا شدن روی این سیستم"): _DESC,
    ("assets/guide/fa/faq.md", "جمع‌آوری سرنخ"): _GONE,
    ("assets/guide/fa/faq.md", "دو تا بخر برام"): _EX,
    ("assets/guide/fa/faq.md", "پاسخ‌گویی سؤالات متداول"): _GONE,
    ("assets/guide/fa/faq.md", "کاملا آفلاین"): _DESC,
    ("assets/guide/fa/marketing.md", "بالای ۵۰۰٬۰۰۰ تومان ۱۰٪"): _EX,
    ("assets/guide/fa/marketing.md", "بدون محدودیت"): _DESC,
    ("assets/guide/fa/orders.md", "تأیید ۱۲"): "فرمانِ نمونه‌یِ مالک در چتِ ربات (owner_console)",
    ("assets/guide/fa/orders.md", "پول رسید"): _DESC,
    ("assets/guide/fa/payments.md", "ذخیره‌ی خودکار"): _DESC,
    ("assets/guide/fa/running.md", "ناشناس‌بودن ناشر"): _SYS + " (ویژگیِ نشرِ ویندوز)",
    ("assets/guide/fa/start.md", "جمع‌آوری سرنخ"): _GONE,
    ("assets/guide/fa/start.md", "ساخته‌شده با کسب‌وکار هوشمند …"): "نقلِ ناقصِ خطِ اعتبارِ پروفایلِ ربات (branding.py)",
    ("assets/guide/fa/start.md", "سفارش با هوش مصنوعی"): _GONE,
    ("assets/guide/fa/start.md", "پاسخ‌گویی + پشتیبانی"): _GONE,
    ("assets/guide/fa/support_admins.md", "غیرقابل‌دسترس"): _SYS,
    ("assets/guide/fa/support_admins.md", "ویرایش تنظیمات عملیاتی"): "نامِ توانایی (settings.edit) در توضیح؛ نیازِ بازبینیِ مالک که با نامِ رابط یکی باشد",
    ("assets/guide/fa/troubleshooting.md", "به سقف پرسش‌وپاسخ رسیدی"): _EX,
    ("assets/guide/fa/troubleshooting.md", "تنظیم خودکار زمان"): _SYS,
    ("assets/guide/fa/troubleshooting.md", "سفارش اخیر زیاد"): _EX,
    ("assets/guide/fa/troubleshooting.md", "غیرقابل‌دسترس"): _SYS,
    ("assets/guide/fa/troubleshooting.md", "مقدار معتبر نیست"): _SYS,
}


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", EMOJI.sub("", _plain(text))).strip(" *")


def _files():
    yield ROOT / "README.md"
    yield ROOT / "README.fa.md"
    yield from sorted((ROOT / "docs").glob("*.md"))
    yield from sorted((ROOT / "assets" / "guide" / "fa").glob("*.md"))


def _guide_titles() -> str:
    titles = []
    for path in (ROOT / "assets" / "guide" / "fa").glob("*.md"):
        for line in path.read_text(encoding="utf-8").split("\n"):
            if line.startswith("# "):
                titles.append(line[2:])
            elif line.startswith("## @"):
                titles.append(line.split("|")[1] if "|" in line else line)
    return _plain("\n".join(titles))


def candidates(text: str):
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    for match in QUOTED.finditer(text):
        for part in SLASH.split(match.group(1)):
            name = _clean(part)
            if LETTERS.search(name) and not PUNCT.search(name) and len(name.split()) <= 5:
                yield match.group(1), name


def find_orphans():
    universe = _plain(_app_corpus()) + "\n" + _guide_titles()
    orphans = []
    for path in _files():
        rel = path.relative_to(ROOT).as_posix()
        for raw, name in candidates(path.read_text(encoding="utf-8")):
            if name in universe or (rel, name) in ALLOWED:
                continue
            orphans.append((rel, name))
    return sorted(set(orphans))


def test_every_quoted_ui_name_in_docs_and_guide_exists_in_the_app():
    orphans = find_orphans()
    assert not orphans, "نامی که در برنامه نیست (اصلاحش کن یا با دلیل به ALLOWED بده):\n" + "\n".join(f"  {f}: «{n}»" for f, n in orphans)


def test_allowed_entries_are_still_needed_and_have_reasons():
    universe = _plain(_app_corpus()) + "\n" + _guide_titles()
    for (rel, name), reason in ALLOWED.items():
        assert reason.strip(), (rel, name)
        assert name not in universe, f"دیگر لازم نیست (حالا در برنامه هست): {rel} «{name}»"
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert any(n == name for _raw, n in candidates(text)), f"در فایل نیست: {rel} «{name}»"


def test_extractor_splits_paths_and_ignores_sentences_code_and_english():
    text = "از «سفارش‌ها ← تأیید» برو. «این یک جمله است.» «Settings» ```«داخلِ کد»``` «یک دو سه چهار پنج شش»"
    assert [n for _r, n in candidates(text)] == ["سفارش‌ها", "تأیید"]
    assert _clean("📕 **بستنِ سفارش**") == "بستن سفارش"  # ایموجی و ستاره و کسره کنار می‌رود
