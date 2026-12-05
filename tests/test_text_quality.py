"""نگهبانِ کیفیتِ متن (۱٫۲٫۳): لحنِ یکدستِ «تو» و گفتاریِ ساده، بدونِ ادعایِ پُرزرق‌وبرق، بدونِ ارجاع به دکمه‌ایِ که وجود ندارد.

قاعده‌هایِ نوشتن در docs/WRITING.md است؛ این تست همان‌ها را خودکار نگه می‌دارد.
"""

import re
from pathlib import Path

from app import i18n
from app.core import shop_texts

ROOT = Path(__file__).resolve().parents[1]

COLLOQUIAL = re.compile(r"(می‌شه|نمی‌شه|می‌ره|می‌کنه|می‌ده|می‌خوای|می‌تونی|می‌خواد|میاد|بشه|باشه|می‌گیره|می‌دونی|می‌تونه|می‌بینی)")
FORMAL = re.compile(
    r"(می‌شود|نمی‌شود|می‌رود|می‌کند|می‌دهد|می‌خواهی|می‌توانی|می‌خواهد|می‌آید|بشود|باشد|می‌گیرد|می‌داند|می‌تواند|می‌دهی|می‌خواند|می‌روند|نمی‌دهند|می‌گوید|می‌کشد|نمی‌بیند|می‌سنجد)|"
    r" را(?=[ ،.؛:!؟)»”]|$)"
)
STIFF = re.compile(r"لطفاً|بفرمایید|نمایید|مقتضی")
YOU_FORMAL = re.compile(r"(?<![\u0600-\u06FF])شما(?![\u0600-\u06FF])|[\u0600-\u06FF]+تون(?![\u0600-\u06FF])|می‌تونید|می‌کنید|بگید|بدید")
# «تو»یِ مفرد در پیامِ ربات به مشتری ممنوع است (۱٫۲٫۳: مشتری «شما» است)؛ برچسبِ دکمه‌ها (مثلِ «🔧 سبدم رو درست کن») مستثنی‌اند
YOU_TU_IN_SENTENCE = re.compile(
    r"(?<![\u0600-\u06FF])(?:برات|باهات|داری|می‌خوای|می‌تونی|کردی|نشدی|شدی|دادی|ببین|بزن|بفرست|بنویس|بگو|بده|عضو شو|امتحان کن|اضافه کن|انتخاب کن|هماهنگ کن|تو)(?![\u0600-\u06FF])|"
    r"[\u0600-\u06FF]‌ات(?![\u0600-\u06FF])"
)
HYPE_FA = re.compile(r"انقلابی|بی‌نظیر|فوق‌العاده|قدرتمند|بی‌دردسر|تحول‌آفرین|هیجان‌انگیز|نسل جدید|آخرین تکنولوژی|بی‌نقص|کامل‌ترین|بهترین")
HYPE_EN = re.compile(
    r"revolution|game-chang|seamless|powerful|cutting-edge|unleash|supercharge|effortless|next-gen|best-in-class|world-class|state-of-the-art|"
    r"unlock the power|delve|elevate your|in today's fast-paced|it's important to note|robust solution|empower",
    re.I,
)
KNOWN_TYPOS = ("پاسقت", "رسید رسید", "می‌توانیم می‌توانیم", "اشتراکِ شماره", "پرسش از AI")


def fa_texts():
    """(منبع، کلید، متنِ فارسی) برایِ هر متنِ کاربر: رابطِ برنامه + پیام‌هایِ پیش‌فرضِ ربات."""
    for key, value in i18n.STRINGS.items():
        yield "ui", key, value["fa"]
    for key in shop_texts.keys():
        yield "bot", key, shop_texts.default(key, "fa")


def en_texts():
    for key, value in i18n.STRINGS.items():
        yield "ui", key, value["en"]
    for key in shop_texts.keys():
        yield "bot", key, shop_texts.default(key, "en")


def test_no_string_mixes_spoken_and_formal_persian():
    bad = [(src, key, FORMAL.search(text).group(0)) for src, key, text in fa_texts() if COLLOQUIAL.search(text) and FORMAL.search(text)]
    assert not bad, bad


def test_no_formal_verb_forms_are_left_in_user_texts():
    bad = [(src, key, FORMAL.search(text).group(0)) for src, key, text in fa_texts() if FORMAL.search(text)]
    assert not bad, bad


def test_bot_texts_talk_to_the_customer_with_shoma_warm_and_short():
    """پیام‌هایِ ربات به مشتری «شما»ست (گرم و کوتاه)، بدونِ «لطفاً» و «تو»یِ مفرد."""
    bad = []
    for src, key, text in fa_texts():
        if src != "bot":
            continue
        m = YOU_TU_IN_SENTENCE.search(text) or STIFF.search(text)
        if m:
            bad.append((key, m.group(0)))
    assert not bad, bad


def test_ui_texts_are_not_stiff_and_address_the_owner_with_tu():
    allowed = {"customers.role.owner"}  # برچسبِ نقشِ «شما» در چت/اکسل؛ عمداً همین است
    bad = [(key, m.group(0)) for src, key, text in fa_texts() if src == "ui" and key not in allowed for m in [YOU_FORMAL.search(text) or STIFF.search(text)] if m]
    assert not bad, bad


def test_no_hype_and_no_ai_cliches_in_any_language():
    bad = [(key, HYPE_FA.search(t).group(0)) for _s, key, t in fa_texts() if HYPE_FA.search(t) and "یکپارچه" not in t]
    bad += [(key, HYPE_EN.search(t).group(0)) for _s, key, t in en_texts() if HYPE_EN.search(t)]
    assert not bad, bad


def test_known_typos_and_doubled_words_are_gone():
    bad = [(key, typo) for _s, key, text in fa_texts() for typo in KNOWN_TYPOS if typo in text]
    doubled = re.compile(r"(?<![\u0600-\u06FF])([\u0600-\u06FF]{3,}) \1(?![\u0600-\u06FF])")
    bad += [(key, m.group(0)) for _s, key, text in fa_texts() for m in [doubled.search(text)] if m]
    assert not bad, bad


def test_every_quoted_button_or_page_name_really_exists():
    """متنی که می‌گوید «از «X» بزن» نباید به دکمه/صفحه‌ای اشاره کند که در برنامه نیست (مثلِ «مشاهده تغییرات» در ۱٫۲٫۲)."""
    pool = [t for _s, _k, t in fa_texts()]
    for path in (ROOT / "app" / "screens").glob("*.py"):
        pool += re.findall(r'"([^"\n]{2,90})"', path.read_text(encoding="utf-8"))

    def norm(s):
        return re.sub(r"[ِّ‌\s…؟?:]+", "", s)

    haystack = [norm(t) for t in pool]
    external = {"بات‌فادر", "کیف‌پول/درگاهِ پرداخت", "توکنِ پرداختِ بله"}  # نامِ چیزهایِ بیرونِ برنامه (بله/تلگرام)
    missing = []
    for src, key, text in fa_texts():
        if src != "ui":
            continue
        for quoted in re.findall(r"«([^»]{2,60})»", text):
            if quoted in external:
                continue
            for part in (p.strip() for p in quoted.split("←")):
                needle = norm(part)
                if len(needle) >= 4 and not any(needle in h for h in haystack):
                    missing.append((key, part))
    assert not missing, missing


def test_placeholders_match_between_persian_and_english():
    bad = []
    for key, value in i18n.STRINGS.items():
        pf = sorted(re.findall(r"\{[a-z_0-9]*\}", value["fa"]))
        pe = sorted(x for x in re.findall(r"\{[a-z_0-9]*\}", value["en"]) if x != "{plural}")
        if pf != pe:
            bad.append(key)
    assert not bad, bad


def test_readme_release_notes_and_launch_texts_have_no_hype():
    """README (دو زبان)، یادداشتِ Release، LAUNCH و راهنمایِ انتشار: همان فهرستِ ممنوعِ docs/WRITING.md."""
    files = ["README.md", "README.fa.md", "docs/LAUNCH.md", "docs/RELEASE-SIMPLE.fa.md", "docs/good-first-issues.md", "docs/screenshots/README.md",
             ".github/workflows/release.yml"]
    bad = []
    for name in files:
        text = (ROOT / name).read_text(encoding="utf-8")
        for rx in (HYPE_FA, HYPE_EN, STIFF):
            m = rx.search(text)
            if m:
                bad.append((name, m.group(0)))
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    newest = changelog.split("\n## [")[1] if "\n## [" in changelog else ""
    for rx in (HYPE_FA, HYPE_EN):
        m = rx.search(newest)
        if m:
            bad.append(("CHANGELOG newest section", m.group(0)))
    assert not bad, bad


# ----------------------------------------------------- C3: متن‌هایِ محلیِ صفحه‌ها (app/screens/*.py)

import ast  # noqa: E402

_PERSIAN = re.compile(r"[\u0600-\u06FF]")
_LOG_METHODS = {"debug", "info", "warning", "error", "exception", "critical"}
# برچسب‌هایی که عمداً «شما» هستند (نقشِ فرستنده در چت)
LOCAL_ALLOWED_YOU = {
    "شما",
    # قالب‌هایِ پاسخِ سریع که مالک به مشتری می‌فرستد؛ صدایِ ربات به مشتری «شما»ست (مثلِ shop_texts)
    "سلام! سفارشتون در حال بررسیه.",
    "سفارشتون ارسال شد و به‌زودی به دستتون می‌رسه.",
}


def local_fa_texts():
    """(فایل، شماره‌یِ خط، متن) برایِ هر رشته‌یِ فارسیِ ثابت در ``app/screens/*.py``، بدونِ docstring و پیامِ لاگ (متنِ توسعه‌دهنده)."""
    found = []
    for path in sorted((ROOT / "app" / "screens").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        skip = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant):
                    skip.add(id(first.value))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in _LOG_METHODS:
                for arg in node.args[:1]:
                    skip.update(id(c) for c in ast.walk(arg) if isinstance(c, ast.Constant))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and _PERSIAN.search(node.value) and id(node) not in skip:
                found.append((path.name, node.lineno, node.value))
    return found


def test_local_screen_texts_are_extracted():
    texts = local_fa_texts()
    assert len(texts) > 500 and {"orders.py", "chat_view.py", "finance.py"} <= {f for f, _l, _t in texts}


def test_local_screen_texts_have_no_formal_verbs_or_mixed_voice():
    bad = [(f, n, FORMAL.search(t).group(0)) for f, n, t in local_fa_texts() if FORMAL.search(t)]
    assert not bad, bad
    mixed = [(f, n) for f, n, t in local_fa_texts() if COLLOQUIAL.search(t) and FORMAL.search(t)]
    assert not mixed, mixed


def test_local_screen_texts_address_the_owner_with_tu_and_are_not_stiff_or_hype():
    bad = []
    for f, n, t in local_fa_texts():
        if t in LOCAL_ALLOWED_YOU:
            continue
        match = YOU_FORMAL.search(t) or STIFF.search(t) or HYPE_FA.search(t)
        if match:
            bad.append((f, n, match.group(0)))
    assert not bad, bad


def test_local_screen_texts_have_no_known_typos():
    bad = [(f, n, typo) for f, n, t in local_fa_texts() for typo in KNOWN_TYPOS if typo in t]
    assert not bad, bad


def test_no_literal_markdown_asterisks_in_plain_app_texts():
    """I2 (۱.۲.۳): ``ft.Text`` مارک‌داون را رندر نمی‌کند؛ «**…**» همان‌طور با ستاره دیده می‌شد."""
    bad = [key for key, value in i18n.STRINGS.items() if "**" in value["fa"] or "**" in value["en"]]
    assert not bad, bad
