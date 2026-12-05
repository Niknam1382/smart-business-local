"""I1 (۱.۲.۳): جدولِ ``docs/CLAIMS.md`` درست است: هر ردیف کد و تستِ واقعی دارد و نامِ تست در فایلِ تست دیده می‌شود.

به‌علاوه تستِ مستقیمِ ادعایِ «توکن‌ها روی دیسک رمز می‌شوند» که پیش‌تر تستی نداشت.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAIMS = (ROOT / "docs" / "CLAIMS.md").read_text(encoding="utf-8")


def _rows():
    rows = []
    for line in CLAIMS.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[0].isdigit():
            rows.append(cells)
    return rows


def test_table_has_17_claims_numbered_in_order():
    rows = _rows()
    assert [int(r[0]) for r in rows] == list(range(1, 18))
    assert all(r[1] and r[2] for r in rows)


def test_every_row_points_to_real_code_and_a_real_test_that_names_the_check():
    for number, claim, status, code, test, name in _rows():
        assert (ROOT / code).is_file(), (number, code)
        test_path = ROOT / test
        assert test_path.is_file(), (number, test)
        assert name in test_path.read_text(encoding="utf-8"), (number, name)


def test_readmes_do_not_repeat_the_softened_sentences():
    for readme in ("README.md", "README.fa.md"):
        text = (ROOT / readme).read_text(encoding="utf-8")
        assert "nothing is uploaded" not in text and "هیچ‌چیز آپلود نمی‌شود" not in text, readme


def test_the_table_lists_what_was_not_run():
    assert "NOT RUN" in CLAIMS and "جمله‌هایِ نرم‌شده" in CLAIMS


def test_tokens_are_not_stored_in_plaintext_in_settings_json(tmp_path, monkeypatch):
    from app.core import crypto
    from app.core.settings import AppSettings, load_settings, save_settings

    monkeypatch.setenv("SMART_BUSINESS_DATA_DIR", str(tmp_path))
    token, proxy = "123456789:AAH-secret-telegram-token", "socks5://user:hunter2@10.0.0.1:1080"
    settings = AppSettings()
    settings.set_telegram_token(token)
    settings.set_telegram_proxy(proxy)
    save_settings(settings)
    raw = (tmp_path / "settings.json").read_text(encoding="utf-8")
    assert token not in raw and "hunter2" not in raw and "AAH-secret" not in raw
    saved = json.loads(raw)
    assert saved["telegram_bot_token_encrypted"] and saved["telegram_bot_token_encrypted"] != token
    assert crypto.decrypt(saved["telegram_bot_token_encrypted"]) == token
    again = load_settings()
    assert again.get_telegram_token() == token and again.get_telegram_proxy() == proxy
