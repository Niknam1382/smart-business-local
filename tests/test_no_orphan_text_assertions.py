"""نگهبانِ «عبارتِ یتیم» (A4، ۱.۲.۳).

هر عبارتِ فارسیِ داخلِ ``assert "…" in …`` (و ``startswith/endswith``) در تست‌ها باید یکی از این‌ها باشد:
۱) تکه‌ای از متن‌هایِ برنامه (هر رشته‌یِ ثابتِ داخلِ ``app/``، شاملِ i18n و shop_texts و صفحه‌ها)؛
۲) دیتایِ خودِ تست (رشته‌ای در همان فایل یا در کمک‌فایل‌هایِ ``tests/`` که خودِ این عبارتِ assert نیست)؛
۳) در فهرستِ صریحِ ``ALLOWED_ORPHANS`` با دلیل.

وقتی متنی در برنامه عوض می‌شود و تستی هنوز متنِ قدیمی را انتظار دارد، همین‌جا «یتیم» می‌شود، حتی اگر آن تست در
محیطِ ساخت اجرا نشود (مثلاً چون aiogram نیست). تکه‌ها را با شکستنِ عبارت روی عددها، حروفِ لاتین و ایموجی می‌گیریم.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"

# (نامِ فایلِ تست، تکه) ← دلیل. فقط وقتی تکه واقعاً از جایی غیرِ رشته‌یِ ثابت می‌آید.
ALLOWED_ORPHANS: dict = {
    ("test_discounts_screen.py", "دقیقه دیگر"): "متن از چند تکه ساخته می‌شود: عدد + «دقیقه» + «دیگر»",
    ("test_invoice_service.py", "فروشگاه نمونه"): "نامِ فروشنده داده‌یِ خودِ تست است (invoice_seller_name در test_invoices.py)؛ خروجیِ PDF می‌شود",
    ("test_payment_settings_screen.py", "فقط با کارت‌به‌کارت"): "جایگزینِ {method} در «✅ مشتری‌ها فقط با {method} می‌تونن پرداخت کنن.» (i18n)",
    ("test_payment_settings_screen.py", "فقط با بله‌پی"): "جایگزینِ {method} در «✅ مشتری‌ها فقط با {method} می‌تونن پرداخت کنن.» (i18n)",
}

_LETTER = "\u0621-\u063a\u0641-\u064a\u067e\u0686\u0698\u06a9\u06af\u06cc"  # حروف؛ بدونِ رقم و نشانه‌گذاریِ فارسی
_CHUNK = re.compile(rf"[{_LETTER}\u200c][{_LETTER}\u200c \u064b-\u0652]*")
_MIN_LETTERS = 4
_LEFT_METHODS = {"startswith", "endswith"}


def _strings(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node


def _read(path):
    return path.read_text(encoding="utf-8")


def _app_corpus() -> str:
    parts = []
    for path in (ROOT / "app").rglob("*"):
        if path.suffix == ".py":
            parts.extend(n.value for n in _strings(ast.parse(_read(path))))
        elif path.suffix in (".json", ".md", ".txt"):
            parts.append(_read(path))
    # تست‌هایِ مستندات و اسکریپت‌ها عبارت‌هایی از همین فایل‌ها می‌سنجند
    for sub in ("docs", "scripts", ".github", "installer"):
        for path in (ROOT / sub).rglob("*"):
            if path.is_file() and path.suffix in (".md", ".txt", ".ps1", ".py", ".yml", ".yaml", ".iss", ".sh", ".cmd", ".bat"):
                try:
                    parts.append(_read(path))
                except (OSError, UnicodeDecodeError):
                    continue
    for name in ("README.md", "README.fa.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md"):
        if (ROOT / name).is_file():
            parts.append(_read(ROOT / name))
    return "\n".join(parts)


def _assert_phrases(tree):
    """(شماره‌یِ خط، گره‌یِ رشته) برایِ هر رشته‌یِ فارسی که با in / startswith / endswith سنجیده می‌شود."""
    found = []
    for node in ast.walk(tree):
        left_nodes = []
        if isinstance(node, ast.Compare) and any(isinstance(op, ast.In) for op in node.ops):  # «not in» یعنی «این متن نباید باشد»؛ یتیم نیست
            left_nodes.append(node.left)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in _LEFT_METHODS and node.args:
            left_nodes.append(node.args[0])
        for left in left_nodes:
            for const in _strings(left):
                found.append(const)
    return found


_MARKS = re.compile("[\u064b-\u0652]")


def _plain(text: str) -> str:
    """نشانه‌یِ کسره/تشدید را برمی‌دارد: متنِ برنامه «فروشگاهِ نمونه» دارد ولی خروجیِ PDF و تست‌ها نه."""
    return _MARKS.sub("", text)


def _chunks(text: str):
    for match in _CHUNK.finditer(_plain(text)):
        chunk = match.group(0).strip()
        if len(re.findall(rf"[{_LETTER}]", chunk)) >= _MIN_LETTERS:
            yield chunk


def _helper_text() -> str:
    parts = []
    for path in TESTS.glob("*.py"):
        if not path.name.startswith("test_"):
            parts.extend(n.value for n in _strings(ast.parse(_read(path))))
    return "\n".join(parts)


def find_orphans(tests_dir: Path = TESTS):
    corpus = _plain(_app_corpus() + "\n" + _helper_text())
    orphans = []
    for path in sorted(tests_dir.glob("test_*.py")):
        tree = ast.parse(_read(path))
        phrases = _assert_phrases(tree)
        phrase_ids = {id(node) for node in phrases}
        local = _plain("\n".join(n.value for n in _strings(tree) if id(n) not in phrase_ids))
        for node in phrases:
            for chunk in _chunks(node.value):
                if chunk in corpus or chunk in local:
                    continue
                if (path.name, chunk) in ALLOWED_ORPHANS:
                    continue
                orphans.append((path.name, node.lineno, chunk))
    return orphans


def test_no_orphan_persian_phrase_in_test_assertions():
    orphans = find_orphans()
    assert not orphans, "عبارتِ یتیم (متنی که در برنامه نیست):\n" + "\n".join(f"  {f}:{n}  «{c}»" for f, n, c in orphans)


def test_allowed_orphans_have_reasons():
    assert all(isinstance(reason, str) and reason.strip() for reason in ALLOWED_ORPHANS.values())


def test_guard_catches_a_stale_phrase_and_ignores_good_ones(tmp_path):
    """خودآزمایی: متنِ قدیمی «یتیم» می‌شود؛ متنِ زنده، «not in»، دیتایِ همان تست و رقم‌ها نه."""
    (tmp_path / "test_fake.py").write_text(
        "def test_x(out):\n"
        '    assert "ثبتِ سفارشِ قدیمیِ حذف‌شده" in out\n'  # در برنامه نیست ⇒ یتیم
        '    assert "رسید ثبت شد" in out\n'  # متنِ زنده (pay.receipt_saved)
        '    assert "پاراگرافِ قدیمیِ دیگر" not in out\n'  # «نباید باشد» یتیم نیست
        '    assert out.startswith("سلامِ آزمایشیِ داده‌یِ تست")\n'
        '    data = "سلامِ آزمایشیِ داده‌یِ تست"\n'  # دیتایِ همان تست
        '    assert "۱۲ ۳۴ 56 😀" in out\n',  # فقط رقم و ایموجی
        encoding="utf-8",
    )
    found = [chunk for _f, _n, chunk in find_orphans(tmp_path)]
    assert found == ["ثبت سفارش قدیمی حذف‌شده"], found
    assert list(_chunks("abc 123 😀")) == []
