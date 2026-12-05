"""D3 (۱.۲.۳): «بدونِ telemetry» قابلِ بررسی است.

``scripts/list_network_hosts.py`` همه‌یِ هاست‌هایِ ثابتِ برنامه را درمی‌آورد؛ این تست با فهرستِ مجازِ **صریحِ** زیر
مقایسه می‌کند. هاستِ تازه یعنی تستِ شکست‌خورده: یا فهرست را با دلیل به‌روز کن، یا آن هاست را حذف کن.
نوع: api = برنامه درخواست می‌فرستد؛ download = فقط دانلودِ فایل؛ link = فقط در مرورگرِ کاربر باز می‌شود؛ example = متنِ راهنما.
"""

import contextlib
import importlib.util
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("list_network_hosts", ROOT / "scripts" / "list_network_hosts.py")
lh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lh)

ALLOWED = {
    "api.telegram.org": ("api", "ربات تلگرام و بررسیِ پروکسی"),
    "tapi.bale.ai": ("api", "ربات بله و بله‌پی"),
    "api.github.com": ("api", "بررسیِ نسخه‌یِ تازه (قابلِ خاموش‌کردن)"),
    "github.com": ("download", "انتشارها، بسته‌یِ GPUِ llama.cpp، لینکِ مخزن"),
    "objects.githubusercontent.com": ("download", "CDNِ GitHub برایِ دانلودِ انتشار"),
    "githubusercontent.com": ("download", "CDNِ GitHub"),
    "huggingface.co": ("download", "دانلودِ مدل‌ها"),
    "hf-mirror.com": ("download", "آینه‌یِ دانلودِ مدل‌ها"),
    "hf.co": ("download", "CDNِ دانلودِ مدل‌ها (ریدایرکت)"),
    "t.me": ("link", "لینکِ دعوتِ تلگرام"),
    "ble.ir": ("link", "لینکِ بله"),
    "daramet.com": ("link", "سایتِ سازنده در «درباره»"),
    "www.instagram.com": ("link", "صفحه‌یِ سازنده در «درباره»"),
    "ai.google.dev": ("link", "صفحه‌یِ لایسنسِ Gemma"),
    "www.llama.com": ("link", "صفحه‌یِ لایسنسِ Llama"),
    "127.0.0.1": ("example", "آدرسِ محلی (loopback) و نمونه‌یِ پروکسی"),
    "host": ("example", "جانگهدارِ «http://user:pass@host:8080» در راهنمایِ پروکسی"),
    "example.com": ("example", "نمونه در متنِ راهنما"),
    "schemas.openxmlformats.org": ("example", "فضایِ‌نامِ XMLِ اکسل؛ درخواستی در کار نیست"),
}
KINDS = {"api", "download", "link", "example"}


def test_allowlist_is_well_formed():
    assert all(kind in KINDS and reason.strip() for kind, reason in ALLOWED.values())


def test_every_hardcoded_host_is_explicitly_allowed():
    found = lh.collect()
    unknown = {host: places[:2] for host, places in found.items() if host not in ALLOWED}
    assert not unknown, f"هاستِ تازه (به ALLOWED با دلیل اضافه کن یا حذفش کن): {unknown}"


def test_allowlist_has_no_stale_entries():
    found = lh.collect()
    stale = sorted(set(ALLOWED) - set(found))
    assert not stale, f"در فهرستِ مجاز هست ولی دیگر در کد نیست: {stale}"


def test_telemetry_claim_in_launch_doc_matches_the_list():
    text = (ROOT / "docs" / "LAUNCH.md").read_text(encoding="utf-8")
    claim = text[text.index("No account, no subscription"):][:900]
    assert "no telemetry" in claim and "scripts/list_network_hosts.py" in claim
    for name in ("Telegram", "Bale", "Hugging Face", "GitHub"):
        assert name in claim, name
    apis = {host for host, (kind, _r) in ALLOWED.items() if kind == "api"}
    assert apis == {"api.telegram.org", "tapi.bale.ai", "api.github.com"}  # ادعا فقط همین سه خدمت را «درخواست‌فرستنده» می‌داند


def _run(args):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = lh.main(args)
    return code, buffer.getvalue()


def test_cli_prints_the_table_and_json():
    code, out = _run([])
    assert code == 0 and "هاستِ ثابت" in out and "api.telegram.org" in out
    code, out = _run(["--json"])
    assert code == 0 and '"api.telegram.org"' in out
