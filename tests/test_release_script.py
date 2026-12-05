"""اسکریپتِ انتشارِ ساده (۱٫۲٫۳): چون روی لینوکس PowerShell نداریم، ساختارش را ایستا می‌سنجیم؛ اجرای واقعی با مالک است."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PS = (ROOT / "scripts" / "release.ps1").read_bytes()
TEXT = PS.decode("ascii")  # ASCII خالص: PowerShell 5.1 متنِ غیرASCII در فایلِ بدونِ BOM را خراب می‌خواند
GUIDE = (ROOT / "docs" / "RELEASE-SIMPLE.fa.md").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")


def test_script_is_pure_ascii_and_braces_balance():
    assert TEXT.count("{") == TEXT.count("}")
    code = "\n".join(line for line in TEXT.split("\n") if not line.lstrip().startswith(("#", ".", "1)", "2)", "3)", "4)", "5)", "6)", "Plain", "The file", "powershell")))
    assert code.count("(") - code.count(")") in range(-8, 9)  # متنِ راهنما پرانتزِ تکی دارد؛ ساختارِ کد را جدا می‌سنجد


def test_script_does_every_step_the_owner_asked_for():
    for needle in (
        "GitOut status --porcelain",   # ۱) پوشه تمیز
        "GitOut rev-list --left-right",# push شده
        "ci.yml",                       # ۲) CI سبز
        "GitOut ls-remote --tags origin",# ۳) تگ موجود؟
        "GitDo tag -f",                # جابه‌جاییِ تگ
        "GitDo push origin $tag --force",
        "scripts\\check_release.py",    # ۴) بررسی
        "scripts\\sign_release.py",     # ۵) امضا
        "GhOut release upload",        # آپلودِ خودکارِ .sig اگر gh هست
    ):
        assert needle in TEXT, needle
    for param in ("$Force", "$Sign", "$KeyPath", "$Passphrase", "$NoWait", "$DryRun"):
        assert param in TEXT, param


def test_script_never_moves_a_tag_or_signs_without_being_told_to():
    assert "-not $Force" in TEXT and "if ($Sign)" in TEXT
    assert "Invoke-Expression" not in TEXT and "iex " not in TEXT  # اجرای متنِ دلخواه نه
    assert "--force" in TEXT and TEXT.count("--force") <= 2  # فقط برایِ تگِ همین نسخه


def test_guide_has_five_steps_the_command_and_the_error_table():
    steps = re.findall(r"(?m)^## قدمِ [۱-۵] ", GUIDE)
    assert len(steps) == 5
    assert "scripts\\release.ps1" in GUIDE and "-Sign" in GUIDE and "-DryRun" in GUIDE
    assert "بدونِ خط‌فرمان" in GUIDE and "Draft a new release" in GUIDE  # راهِ بدونِ خط‌فرمان
    assert GUIDE.count("| `") >= 8  # جدولِ خطاها و راه‌حل


def test_ci_signing_is_optional_and_off_by_default():
    assert "secrets.UPDATE_SIGNING_KEY" in WORKFLOW
    assert 'if [ -z "$UPDATE_SIGNING_KEY" ]' in WORKFLOW and "exit 0" in WORKFLOW  # بدونِ راز: رد می‌شود
    assert "UPDATE_SIGNING_KEY" in GUIDE and "پیش‌فرض: خاموش" in GUIDE
