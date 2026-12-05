"""E1 (۱.۲.۳): تأییدِ دستیِ کارت‌به‌کارت: هشدارِ دو‌مرحله‌ایِ ناهماهنگیِ مبلغ + خلاصه‌یِ روزانه برایِ مالک.

یادداشت: مستر پرامپت «گزارشِ شبانه‌یِ موجود» را فرض کرده بود؛ در کد چنین چیزی نبود، پس خلاصه‌یِ روزانه تازه ساخته شد.
"""

import asyncio
from types import SimpleNamespace

import pytest
from fake_page import FakePage, find, fire

from app.core import manual_digest
from app.core.bot_manager import BotManager
from app.core.orders import METHOD_BALE_PAY, METHOD_CARD_TO_CARD, OrderStore
from app.core.products import ProductStore
from app.core.settings import AppSettings
from app.screens import orders as orders_screen


@pytest.fixture
def rig(tmp_path, monkeypatch):
    monkeypatch.setenv("SMART_BUSINESS_DATA_DIR", str(tmp_path))
    products = ProductStore(db_path=tmp_path / "p.db")
    return SimpleNamespace(products=products, store=OrderStore(db_path=tmp_path / "o.db", product_store=products), dir=tmp_path)


def paid_order(rig, method=METHOD_CARD_TO_CARD, receipt_state=None, amount=0, price=1000):
    pid = rig.products.add("محصول", price, 50)
    oid = rig.store.create("telegram", "1", [(pid, 1)])
    rig.store.mark_paid(oid, method, payment_reference="r")
    if receipt_state:
        rig.store.add_receipt(oid, kind="text", body="رسید", amount_irr=amount, match_state=receipt_state)
    return oid


def age(rig, oid, hours):
    conn = rig.store._connection()  # noqa: SLF001
    conn.execute("UPDATE orders SET updated_at = datetime('now', ?) WHERE id=?", (f"-{hours} hour", oid))
    conn.commit()


# ------------------------------------------------------------- هشدارِ دکمه‌یِ تأیید


def test_mismatch_needs_a_second_click_and_shows_a_red_warning(rig):
    oid = paid_order(rig, receipt_state="amount_mismatch", amount=500)
    control = orders_screen.build(FakePage(), "fa", rig.store)
    fire(find(control, f"confirm_{oid}"), "on_click")
    assert rig.store.get(oid).status == "paid"  # کلیکِ اول فقط هشدار
    box = find(control, "orders_error")
    assert box.visible and "نمی‌خونه" in box.value and "500" in box.value and "1,000" in box.value
    fire(find(control, f"confirm_{oid}"), "on_click")
    assert rig.store.get(oid).status == "confirmed"


def test_matching_or_missing_receipt_confirms_on_the_first_click(rig):
    ok = paid_order(rig, receipt_state="amount_ok", amount=1000)
    none = paid_order(rig)
    control = orders_screen.build(FakePage(), "fa", rig.store)
    fire(find(control, f"confirm_{ok}"), "on_click")
    fire(find(control, f"confirm_{none}"), "on_click")
    assert rig.store.get(ok).status == "confirmed" and rig.store.get(none).status == "confirmed"


def test_acknowledging_one_order_does_not_arm_another(rig):
    first = paid_order(rig, receipt_state="amount_mismatch", amount=5)
    second = paid_order(rig, receipt_state="amount_mismatch", amount=6)
    control = orders_screen.build(FakePage(), "fa", rig.store)
    fire(find(control, f"confirm_{first}"), "on_click")
    fire(find(control, f"confirm_{second}"), "on_click")  # برایِ دومی کلیکِ اول است
    assert rig.store.get(first).status == "paid" and rig.store.get(second).status == "paid"


# --------------------------------------------------------------- پرس‌وجو و متن


def test_query_counts_only_recent_human_card_confirmations(rig):
    by_owner = paid_order(rig, receipt_state="amount_mismatch", amount=5)
    by_manager = paid_order(rig)
    by_auto = paid_order(rig)
    gateway = paid_order(rig, METHOD_BALE_PAY)
    old = paid_order(rig)
    still_paid = paid_order(rig)
    rig.store.confirm(by_owner, by="owner")
    rig.store.confirm(by_manager, by="manager:telegram:77")
    rig.store.confirm(by_auto, by="auto")
    rig.store.confirm(gateway, by="owner")
    rig.store.confirm(old, by="owner")
    age(rig, old, 30)
    rows = rig.store.manual_confirmations_since(24)
    assert [r["id"] for r in rows] == [by_owner, by_manager]
    assert rows[0]["match_state"] == "amount_mismatch" and rows[0]["receipt_amount"] == 5 and rows[1]["match_state"] == "none"
    assert still_paid not in [r["id"] for r in rows]


def test_digest_text_lists_who_totals_and_mismatches():
    assert manual_digest.build_digest([]) is None
    rows = [
        {"id": 3, "total_irr": 1000, "confirmed_by": "owner", "match_state": "amount_ok", "receipt_amount": 1000},
        {"id": 4, "total_irr": 2500000, "confirmed_by": "manager:telegram:77", "match_state": "amount_mismatch", "receipt_amount": 250000},
        {"id": 5, "total_irr": 800, "confirmed_by": "app", "match_state": "none", "receipt_amount": 0},
    ]
    text = manual_digest.build_digest(rows)
    assert "3 سفارش" in text and "2,501,800" in text
    assert "خودت (برنامه) (2)" in text and "مدیر 77 (1)" in text
    assert "سفارش #4: رسید 250,000 در برابرِ سفارش 2,500,000" in text and "#5" in text
    assert "رمزِ حسابِ ربات" in text


# ------------------------------------------------------- زمان‌بندی (یک‌بار در روز)


class Clock:
    def __init__(self, hour, day=29):
        self.hour, self.day = hour, day

    def now(self):
        from datetime import datetime

        return datetime(2026, 11, self.day, self.hour, 5)


def make_manager(rig, enabled=True):
    sent = []

    async def notify(text):
        sent.append(text)

    stub = SimpleNamespace(_settings=AppSettings(manual_confirm_digest=enabled), _order_store=rig.store, _notify_owner_text=notify)
    return stub, sent


def send(stub, clock):
    return asyncio.run(BotManager._send_manual_digest(stub, now=clock.now()))  # noqa: SLF001


def test_digest_is_sent_once_per_day_after_21(rig):
    oid = paid_order(rig, receipt_state="amount_mismatch", amount=5)
    rig.store.confirm(oid, by="owner")
    stub, sent = make_manager(rig)
    assert send(stub, Clock(20)) is False and sent == []  # زود است
    assert send(stub, Clock(21)) is True and len(sent) == 1
    assert send(stub, Clock(22)) is False and len(sent) == 1  # همان روز دوباره نه
    assert send(stub, Clock(21, day=30)) is True and len(sent) == 2  # روزِ بعد دوباره (ردیف هنوز در پنجره‌یِ ۲۴ ساعته است)
    assert (rig.dir / "manual_digest_day.txt").read_text(encoding="utf-8") == "2026-11-30"


def test_no_confirmations_means_no_message_but_the_day_is_marked(rig):
    stub, sent = make_manager(rig)
    assert send(stub, Clock(23)) is False and sent == []
    assert (rig.dir / "manual_digest_day.txt").read_text(encoding="utf-8") == "2026-11-29"


def test_setting_can_turn_the_digest_off(rig):
    oid = paid_order(rig)
    rig.store.confirm(oid, by="owner")
    stub, sent = make_manager(rig, enabled=False)
    assert send(stub, Clock(23)) is False and sent == [] and not (rig.dir / "manual_digest_day.txt").exists()


def test_setting_defaults_on_and_has_a_field():
    from app.core.settings_fields import _PAY_FIELDS

    assert AppSettings().manual_confirm_digest is True
    assert any(getattr(f, "key", getattr(f, "name", "")) == "manual_confirm_digest" for f in _PAY_FIELDS)
