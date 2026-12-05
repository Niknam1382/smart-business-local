"""H2 (۱.۲.۳): پیام‌هایِ «تست اتصال» برایِ هر خطا: فارسیِ ساده + «قدمِ بعد» + نامِ دکمه‌یِ واقعی.

بخشِ اول با کدهایِ خطایِ واقعیِ ``adapter_common`` و ``bot_connect.error_text`` می‌سنجد (بدونِ aiogram).
بخشِ دوم با ``FakeBotApiServer`` (``tests/fake_servers.py``) و آداپترِ واقعی است؛ در محیطی که aiogram ندارد (محیطِ ساخت) skip
می‌شود و روی ماشینِ تو اجرا می‌شود (NOT RUN در محیطِ ساخت).
"""

import asyncio
import itertools
import re

import pytest

from app.core.adapter_common import (
    ERR_BAD_PROXY,
    ERR_CONFLICT,
    ERR_INVALID_TOKEN,
    ERR_NO_CONNECTION,
    ERR_UNEXPECTED,
    ERR_WEBHOOK,
    STATE_ERROR,
    AdapterStatus,
)
from app.i18n import STRINGS, t
from app.screens import bot_connect

NEXT_STEP = ("قدمِ بعد", "راهِ تغییر", "Next step")
CODES = (ERR_INVALID_TOKEN, ERR_NO_CONNECTION, ERR_CONFLICT, ERR_WEBHOOK, ERR_BAD_PROXY, ERR_UNEXPECTED)
# جمله‌هایِ فنی/ترسناک که نباید در پیامِ کاربر باشند
JARGON = ("Traceback", "Exception", "aiogram", "TelegramUnauthorized", "ClientConnector", "errno", "stack")


def message(code, platform, lang="fa"):
    return bot_connect.error_text(platform, AdapterStatus(state=STATE_ERROR, error_code=code, error="RAW"), lang)


@pytest.mark.parametrize("code,platform", list(itertools.product(CODES, ["telegram", "bale"])))
def test_every_error_has_a_plain_persian_and_english_message_with_a_next_step(code, platform):
    fa, en = message(code, platform, "fa"), message(code, platform, "en")
    assert fa and en and fa != "RAW" and en != "RAW"  # کد شناخته شد، متنِ خامِ خطا نیامد
    assert re.search(r"[\u0600-\u06FF]", fa) and not re.search(r"[\u0600-\u06FF]", en)
    for text in (fa, en):
        assert not any(word in text for word in JARGON), text
    if code in (ERR_INVALID_TOKEN, ERR_NO_CONNECTION, ERR_CONFLICT):
        assert any(marker in fa for marker in NEXT_STEP[:2]) and "Next step" in en, code


def test_invalid_token_message_names_the_real_steps_and_buttons():
    fa = message(ERR_INVALID_TOKEN, "telegram")
    assert "@BotFather" in fa and "/mybots" in fa and "API Token" in fa and "فاصله" in fa
    assert "@botfather" in message(ERR_INVALID_TOKEN, "bale") and "«بات‌فادر»" in message(ERR_INVALID_TOKEN, "bale")


def test_filter_or_offline_message_tells_them_how_to_tell_the_difference_and_names_the_proxy_card():
    fa = message(ERR_NO_CONNECTION, "telegram")
    assert "اینترنتت قطعه" in fa and "فیلتره" in fa and "VPN" in fa
    assert t("bots.proxy.title", "fa").split(" (")[0] in fa  # «پروکسی‌هایِ تلگرام» کارتی است که واقعاً هست
    assert "«تست اتصال»" in fa and t("bots.test", "fa") == "تست اتصال"


def test_conflict_message_says_where_else_it_might_be_running():
    fa = message(ERR_CONFLICT, "telegram")
    assert "دوبار باز" in fa and "سرورِ دیگه" in fa


def test_token_howto_card_has_five_short_telegram_steps_with_real_label_names():
    fa = t("bots.telegram.howto", "fa")
    steps = re.findall(r"[۱-۵]\)", fa)
    assert steps == ["۱)", "۲)", "۳)", "۴)", "۵)"] and len(fa) < 420
    assert "/newbot" in fa and "«bot»" in fa and "«توکن ربات»" in fa and "«تست اتصال»" in fa
    assert t("bots.token_label", "fa") == "توکن ربات"
    bale = t("bots.bale.howto", "fa")
    assert re.findall(r"[۱-۴]\)", bale) == ["۱)", "۲)", "۳)", "۴)"] and "«توکن ربات»" in bale and "«تست اتصال»" in bale


def test_english_howto_matches_the_persian_step_count():
    en = t("bots.telegram.howto", "en")
    assert re.findall(r"\b[1-5]\)", en) == ["1)", "2)", "3)", "4)", "5)"] and "/newbot" in en and "Test connection" in en


def test_all_bots_err_keys_are_bilingual():
    for key, value in STRINGS.items():
        if key.startswith("bots.err.") or key.endswith(".howto"):
            assert value["fa"].strip() and value["en"].strip(), key


# --------------------------------------- سرورِ جعلیِ واقعی (نیازمندِ aiogram؛ NOT RUN در محیطِ ساخت)


def _adapter():
    try:
        from importlib.metadata import version

        version("aiogram")  # نصبِ واقعی (نه آن ساختگیِ فقط-import در ابزارِ سنجش)
        from app.core import telegram_adapter
    except Exception:  # noqa: BLE001 — aiogram نصب نیست
        pytest.skip("aiogram نصب نیست")
        return None
    return telegram_adapter


def test_real_adapter_against_fake_server_maps_each_failure_to_a_message():
    adapter = _adapter()
    if adapter is None:  # aiogram نیست: این تست فقط روی ماشینِ دارایِ aiogram اجرا می‌شود
        return
    from fake_servers import FakeBotApiServer, free_port

    srv = FakeBotApiServer()
    srv.start() if hasattr(srv, "start") else None
    base = f"http://127.0.0.1:{srv.port}"
    try:
        srv.mode = "unauthorized"
        status = asyncio.run(adapter.check_token("123:bad", "", api_base=base))
        assert status.error_code == ERR_INVALID_TOKEN
        assert "BotFather" in bot_connect.error_text("telegram", status, "fa")
    finally:
        srv.stop() if hasattr(srv, "stop") else None
    dead = f"http://127.0.0.1:{free_port()}"  # پورتی که کسی گوش نمی‌دهد = اینترنت/فیلتر
    status = asyncio.run(adapter.check_token("123:abc", "", api_base=dead))
    assert status.error_code == ERR_NO_CONNECTION
    assert "فیلتره" in bot_connect.error_text("telegram", status, "fa")
