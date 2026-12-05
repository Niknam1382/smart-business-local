"""D2 (۱.۲.۳): نگهداریِ محدودِ *عکسِ* رسید (پیش‌فرض ۹۰ روز) با ساعتِ جعلی و سفارش‌هایِ مختلف."""

import asyncio
import sqlite3
from types import SimpleNamespace

import pytest
from fake_page import FakePage, find, fire

from app.core import migrations
from app.core.bot_manager import BotManager
from app.core.orders import MIGRATIONS, OrderStore
from app.core.products import ProductStore
from app.core.settings import AppSettings
from app.screens import data_safety

NOW = "2026-11-30 12:00:00"
OLD = "2026-06-01 10:00:00"  # ۱۸۲ روز قبل
RECENT = "2026-11-20 10:00:00"  # ۱۰ روز قبل
FINAL = ("confirmed", "closed", "rejected", "cancelled")
IN_FLIGHT = ("pending_payment", "paid", "expired")


@pytest.fixture
def rig(tmp_path, monkeypatch):
    monkeypatch.setenv("SMART_BUSINESS_DATA_DIR", str(tmp_path))
    store = OrderStore(tmp_path / "orders.db", product_store=ProductStore(tmp_path / "products.db"))
    return SimpleNamespace(store=store, dir=tmp_path, n=0)


def make_order(rig, status, updated=OLD):
    conn = rig.store._connection()  # noqa: SLF001
    cur = conn.execute("INSERT INTO orders (platform, chat_id, status, updated_at) VALUES ('telegram', 'c', ?, ?)", (status, updated))
    conn.commit()
    return int(cur.lastrowid)


def add_image(rig, order_id, name=None, kind="image", body=""):
    rig.n += 1
    path = rig.dir / "receipts" / (name or f"r{rig.n}.jpg")
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(b"\xff\xd8fake-jpg")
    rid = rig.store.add_receipt(order_id, kind=kind, body=body, file_path=str(path) if kind == "image" else "", amount_irr=1200000, trace_code="TR123456", card_last4="1234", match_state="amount_ok")
    return rid, path


def row(rig, rid):
    conn = rig.store._connection()  # noqa: SLF001
    conn.row_factory = sqlite3.Row
    return conn.execute("SELECT * FROM payment_receipts WHERE id=?", (rid,)).fetchone()


def test_default_is_ninety_days_and_a_privacy_field_exists():
    from app.core.settings_fields import _PRIVACY_FIELDS

    assert AppSettings().receipt_image_days == 90
    assert any(getattr(f, "key", getattr(f, "name", "")) == "receipt_image_days" for f in _PRIVACY_FIELDS)


def test_old_images_of_final_orders_are_deleted_and_the_rest_is_untouched(rig):
    gone = {s: add_image(rig, make_order(rig, s)) for s in FINAL}
    kept_inflight = {s: add_image(rig, make_order(rig, s)) for s in IN_FLIGHT}
    kept_recent = {s: add_image(rig, make_order(rig, s, RECENT)) for s in FINAL}
    text_rid, _ = add_image(rig, make_order(rig, "confirmed"), kind="text", body="رسید متنی")
    assert rig.store.purge_old_receipt_images(90, now=NOW) == 4
    for rid, path in gone.values():
        assert not path.exists() and row(rig, rid)["file_path"] == "" and row(rig, rid)["image_purged_at"] == NOW
        assert row(rig, rid)["trace_code"] == "TR123456" and row(rig, rid)["amount_irr"] == 1200000  # متن/مبلغ می‌ماند
    for rid, path in [*kept_inflight.values(), *kept_recent.values()]:
        assert path.exists() and row(rig, rid)["file_path"] == str(path) and row(rig, rid)["image_purged_at"] == ""
    assert row(rig, text_rid)["body"] == "رسید متنی" and row(rig, text_rid)["image_purged_at"] == ""


def test_boundary_is_by_days_and_rerun_is_a_noop(rig):
    rid, path = add_image(rig, make_order(rig, "confirmed", "2026-09-01 12:00:00"))  # دقیقاً ۸۹ روز
    assert rig.store.purge_old_receipt_images(90, now=NOW) == 0 and path.exists()
    assert rig.store.purge_old_receipt_images(88, now=NOW) == 1 and not path.exists()
    assert rig.store.purge_old_receipt_images(88, now=NOW) == 0


@pytest.mark.parametrize("days", [0, -5, None])
def test_zero_or_negative_days_means_off(rig, days):
    _, path = add_image(rig, make_order(rig, "confirmed"))
    assert rig.store.purge_old_receipt_images(days, now=NOW) == 0 and path.exists()


def test_missing_file_is_fine_and_foreign_paths_are_never_deleted(rig, tmp_path_factory):
    rid_missing, path = add_image(rig, make_order(rig, "closed"))
    path.unlink()
    foreign = tmp_path_factory.mktemp("elsewhere") / "important.txt"
    foreign.write_text("do not delete", encoding="utf-8")
    rid_foreign = rig.store.add_receipt(make_order(rig, "closed"), kind="image", file_path=str(foreign))
    assert rig.store.purge_old_receipt_images(90, now=NOW) == 2
    assert foreign.exists() and row(rig, rid_foreign)["file_path"] == "" and row(rig, rid_missing)["image_purged_at"] == NOW


def test_migration_v8_to_v9_keeps_existing_receipts(tmp_path, monkeypatch):
    monkeypatch.setenv("SMART_BUSINESS_DATA_DIR", str(tmp_path))
    db = tmp_path / "orders.db"
    conn = sqlite3.connect(db)
    assert migrations.apply_migrations(conn, MIGRATIONS[:8], name="orders.db") == 8
    conn.execute("INSERT INTO orders (platform, chat_id, status) VALUES ('telegram','c','confirmed')")
    conn.execute("INSERT INTO payment_receipts (order_id, kind, body, file_path) VALUES (1, 'image', 'x', '/a/b.jpg')")
    conn.commit()
    assert "image_purged_at" not in migrations.table_columns(conn, "payment_receipts")
    conn.close()
    store = OrderStore(db, product_store=ProductStore(tmp_path / "products.db"))
    conn = store._connection()  # noqa: SLF001
    assert "image_purged_at" in migrations.table_columns(conn, "payment_receipts")
    assert conn.execute("SELECT file_path, image_purged_at FROM payment_receipts").fetchone()[:] == ("/a/b.jpg", "")
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 9 == migrations.latest_version("orders.db")


def test_hourly_retention_job_purges_receipts_even_when_chat_retention_is_off(rig):
    _, path = add_image(rig, make_order(rig, "confirmed"))
    stub = SimpleNamespace(_settings=AppSettings(receipt_image_days=90, retention_days=0), _order_store=rig.store, _store=None)
    asyncio.run(BotManager._apply_retention(stub))  # noqa: SLF001
    assert not path.exists()
    _, other = add_image(rig, make_order(rig, "confirmed"))
    stub._settings = AppSettings(receipt_image_days=0, retention_days=0)  # noqa: SLF001
    asyncio.run(BotManager._apply_retention(stub))  # noqa: SLF001
    assert other.exists()


def _screen(rig, days):
    return data_safety.build(FakePage(), "fa", AppSettings(receipt_image_days=days), data_dir=rig.dir)


def test_button_reports_the_number_deleted_and_respects_the_off_switch(rig):
    _, path = add_image(rig, make_order(rig, "confirmed"))
    ctl = _screen(rig, 90)
    assert "90 روز" in find(ctl, "data_receipts_help").value
    fire(find(ctl, "data_purge_receipts"), "on_click")
    assert find(ctl, "data_result").value == "عکسِ 1 رسیدِ قدیمی پاک شد." and not path.exists()
    fire(find(ctl, "data_purge_receipts"), "on_click")
    assert find(ctl, "data_result").value == "رسیدِ قدیمی‌ای برایِ پاک‌کردن نبود."
    off = _screen(rig, 0)
    assert "خاموشه" in find(off, "data_receipts_help").value
    fire(find(off, "data_purge_receipts"), "on_click")
    assert "خاموشه" in find(off, "data_result").value


def test_orders_screen_has_a_note_for_purged_images():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "app/screens/orders.py").read_text(encoding="utf-8")
    assert "orders.receipt.image_purged" in source and "image_purged_at" in source
