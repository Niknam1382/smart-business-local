"""یکپارچگیِ مدل: مقایسهٔ SHA-256 واقعی باید معیار باشد، نه پرچمِ «تأییدشده» کاتالوگ."""

import hashlib
import re

import pytest

from app.core import ai_engine, model_catalog, model_diagnose, model_verify
from app.core.model_catalog import ModelEntry
from app.core.settings import AppSettings


def _entry(sha256, *, verified=True, size_bytes=0):
    return ModelEntry(
        id="test-model",
        family="Test",
        params="1B",
        quant="Q4_K_M",
        label={"fa": "آزمایشی", "en": "Test"},
        blurb={"fa": "آزمایشی", "en": "Test"},
        quality=3,
        speed=3,
        repo="org/repo-GGUF",
        filename="test.gguf",
        sha256=sha256,
        size_bytes=size_bytes,
        min_ram_gb=2.0,
        good_ram_gb=4.0,
        verified=verified,
    )


def _model_file(tmp_path, data=b"GGUF" + b"\x03\x00\x00\x00" + b"x" * 4096):
    path = tmp_path / "test.gguf"
    path.write_bytes(data)
    return path


def _sha(data):
    return hashlib.sha256(data).hexdigest()


# ------------------------------------------------------------- مقایسهٔ واقعی


def test_matching_hash_is_reported_as_verified(tmp_path):
    data = b"GGUF" + b"payload"
    path = _model_file(tmp_path, data)
    entry = _entry(_sha(data), size_bytes=len(data))
    ok, msg, status = model_verify.verify_downloaded_model(path, entry, len(data))
    assert ok is True
    assert status.label == model_verify.VERIFIED
    assert status.matched_sha256 is True
    assert "مطابقت دارد" in msg


def test_hash_mismatch_is_a_failure_even_for_a_verified_catalog_entry(tmp_path):
    data = b"GGUF" + b"tampered"
    path = _model_file(tmp_path, data)
    entry = _entry(_sha(b"the-original-file"), size_bytes=len(data))  # هشِ مرجعِ ناهمخوان
    ok, msg, status = model_verify.verify_downloaded_model(path, entry, len(data))
    assert ok is False
    assert status.matched_sha256 is False
    assert "نمی‌خونه" in msg  # پیامِ فارسیِ downloader
    assert "مطابقت دارد" not in msg


def test_unverified_catalog_entry_is_not_claimed_as_verified(tmp_path):
    data = b"GGUF" + b"unverified"
    path = _model_file(tmp_path, data)
    entry = _entry("", verified=False, size_bytes=len(data))
    ok, msg, status = model_verify.verify_downloaded_model(path, entry, len(data))
    assert ok is True  # فایل خوانده شد و اثری از خرابی نیست
    assert status.label == model_verify.UNVERIFIED
    assert status.matched_sha256 is False
    assert "مطابقت" not in msg  # هیچ ادعایِ تأیید
    assert "اثر انگشت SHA-256" in msg


def test_user_supplied_model_never_inherits_catalog_verification(tmp_path):
    path = _model_file(tmp_path, b"GGUF" + b"mine")
    ok, msg, status = model_verify.verify_downloaded_model(path, None, 0)
    assert ok is True and status.label == model_verify.USER_SUPPLIED
    assert status.matched_sha256 is False and "مطابقت" not in msg


def test_missing_file_is_a_failure(tmp_path):
    ok, msg, status = model_verify.verify_downloaded_model(tmp_path / "nope.gguf", None, 0)
    assert ok is False and "پیدا نشد" in msg
    assert status.matched_sha256 is False


def test_entry_marked_verified_without_hash_has_no_reference_hash(tmp_path):
    status = model_verify.VerificationStatus(tmp_path / "x.gguf", _entry("", verified=True))
    assert status.catalog_has_hash is False
    assert status.matched_sha256 is False
    assert status.label == model_verify.CATALOG_EXPECTED_UNRESOLVED


def test_catalog_counts_only_count_verified_with_hash():
    verified = _entry("a" * 64)
    unverified = _entry("", verified=False)
    total, verified_count, unverified_count = model_verify.catalog_verification_counts([verified, unverified])
    assert (total, verified_count, unverified_count) == (2, 1, 1)
    assert model_verify.verification_summary_for_entry(unverified)["state"] == model_verify.UNVERIFIED
    assert model_verify.verification_summary_for_entry(verified)["state"] == model_verify.VERIFIED


# ------------------------------------------------------------- «بررسیِ مدل»


def test_diagnose_reports_a_hash_mismatch_as_failed_step(tmp_path, monkeypatch):
    data = b"GGUF" + b"\x03\x00\x00\x00" + b"y" * (2 * 1024 * 1024)
    _model_file(tmp_path, data)
    entry = _entry(_sha(b"expected"), size_bytes=len(data))
    monkeypatch.setattr(model_catalog, "get_entry", lambda _id: entry)
    monkeypatch.setattr(ai_engine, "_llama_available", lambda: False)

    report = model_diagnose.run(AppSettings(model_id=entry.id, model_storage_path=str(tmp_path)), write_log=False)
    verify_step = next(s for s in report.steps if s.key == "verify")
    assert verify_step.status == "fail"
    assert verify_step.title == "یکپارچگی فایل"
    assert verify_step.next_step


def test_diagnose_reports_a_match_as_ok_step(tmp_path, monkeypatch):
    data = b"GGUF" + b"\x03\x00\x00\x00" + b"z" * (2 * 1024 * 1024)
    _model_file(tmp_path, data)
    entry = _entry(_sha(data), size_bytes=len(data))
    monkeypatch.setattr(model_catalog, "get_entry", lambda _id: entry)
    monkeypatch.setattr(ai_engine, "_llama_available", lambda: False)

    report = model_diagnose.run(AppSettings(model_id=entry.id, model_storage_path=str(tmp_path)), write_log=False)
    verify_step = next(s for s in report.steps if s.key == "verify")
    assert verify_step.status == "ok"


def test_diagnose_warns_on_an_unverified_entry(tmp_path, monkeypatch):
    data = b"GGUF" + b"\x03\x00\x00\x00" + b"w" * (2 * 1024 * 1024)
    _model_file(tmp_path, data)
    entry = _entry("", verified=False, size_bytes=len(data))
    monkeypatch.setattr(model_catalog, "get_entry", lambda _id: entry)
    monkeypatch.setattr(ai_engine, "_llama_available", lambda: False)

    report = model_diagnose.run(AppSettings(model_id=entry.id, model_storage_path=str(tmp_path)), write_log=False)
    verify_step = next(s for s in report.steps if s.key == "verify")
    assert verify_step.status == "warn"
    assert "تأییدنشده" in verify_step.next_step


# ------------------------------------------------------------- کیفیتِ فارسی


_CJK = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af\u0e00-\u0e7f\u0980-\u09ff]")


@pytest.mark.parametrize("module", [model_verify, model_diagnose])
def test_user_facing_strings_have_no_mixed_script_corruption(module):
    """هیچ متنِ کاربرپسندی نباید حروفِ چینی/کره‌ای/تایلندی/بنگالی داشته باشد."""
    offenders = []
    for name in dir(module):
        value = getattr(module, name)
        texts = []
        if isinstance(value, str):
            texts.append(value)
        elif isinstance(value, dict):
            texts.extend(str(item) for item in value.values())
        for text in texts:
            if _CJK.search(text):
                offenders.append(f"{name}: {text}")
    assert offenders == [], "متنِ خراب: " + " | ".join(offenders)


def test_verification_notes_use_the_agreed_terms():
    notes = " ".join(model_verify.VERIFICATION_NOTES.values())
    assert "تأییدشده" in notes and "تأییدنشده" in notes and "کاربر" in notes
    assert "اثر انگشت" in notes
