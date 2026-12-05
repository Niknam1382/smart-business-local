"""G2/G3 (۱.۲.۳): ادعایِ سندهایِ ضدویروس و ویندوزِ تمیز با پروژه می‌خواند (اجرای واقعی NOT RUN)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AV = (ROOT / "docs" / "ANTIVIRUS.fa.md").read_text(encoding="utf-8")
CLEAN = (ROOT / "docs" / "CLEAN-WINDOWS-TEST.fa.md").read_text(encoding="utf-8")


def test_antivirus_doc_uses_the_real_release_names_and_checksum_format():
    check = (ROOT / "scripts" / "check_release.py").read_text(encoding="utf-8")
    package = (ROOT / "scripts" / "package_release.py").read_text(encoding="utf-8")
    for name in ("SHA256SUMS.txt", "SHA256SUMS.txt.sig", "-windows-setup.exe", "-windows.exe"):
        assert name in AV and (name in check or name.lstrip("-") in check), name
    assert "«هش  نامِ‌فایل»" in package  # قالبِ دو‌فاصله؛ سند همان را می‌گوید
    assert "هش  نامِ‌فایل" in AV
    assert "Ed25519" in AV and "Ed25519" in (ROOT / "scripts" / "sign_release.py").read_text(encoding="utf-8")
    assert "Get-FileHash" in AV and "certutil -hashfile" in AV and "sha256sum -c" in AV


def test_antivirus_doc_makes_no_claims_about_specific_products():
    for word in ("Kaspersky", "ESET", "Avast", "Defender", "کسپرسکی", "نود", "مایکروسافت دیفندر", "ویروس‌کش"):
        assert word not in AV, word


def test_source_run_commands_in_the_doc_exist_in_the_project():
    assert "pip install -r requirements-dev.txt" in AV and (ROOT / "requirements-dev.txt").is_file()
    assert "python run.py" in AV and (ROOT / "scripts" / "run-from-source.sh").is_file()


def test_clean_windows_doc_button_names_are_real():
    from app import i18n

    texts = " ".join(v["fa"] for v in i18n.STRINGS.values())
    for name in ("به کسب‌وکار هوشمند خوش اومدی", "بررسیِ مدل", "باز کردنِ پوشه‌یِ گزارش", "بازکردنِ پوشه‌ی داده", "ساخت فایل تشخیصی", "گزارش مشکل", "محل ذخیره‌ی داده"):
        assert name.replace("ی", "ی") in texts, name
    for name in ("بررسیِ مدل", "باز کردنِ پوشه‌یِ گزارش", "ساخت فایل تشخیصی"):
        assert re.sub("[\u064b-\u0652]", "", name) in re.sub("[\u064b-\u0652]", "", CLEAN)
    assert "خلاصه‌یِ فروش و فاکتور" in CLEAN


def test_docs_link_each_other_and_exist():
    assert "ANTIVIRUS.fa.md" in CLEAN and "CLEAN-WINDOWS-TEST.fa.md" in AV
    assert "هنوز توسط هیچ‌کس اجرا نشده" in CLEAN and "تست روی آنتی‌ویروس‌هایِ واقعی نشده" in AV
