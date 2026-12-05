"""
ذخیره‌سازی سفارش‌ها — فقط برای حالت «فروشگاه». هر سفارش می‌تونه چند قلم
کالا داشته باشه (``order_items``)، هر قلم با اسم/قیمت لحظه‌ی سفارش ذخیره
می‌شه (نه ارجاع زنده به جدول محصولات) — چون اگه بعداً قیمت محصول عوض بشه یا
محصول غیرفعال/حذف بشه، فاکتور سفارش‌های قبلی نباید تغییر کنه.

جریان وضعیت:

    pending_payment -> paid -> confirmed   (تایید -> موجودی واقعاً کم می‌شه)
                            -> rejected    (صاحب فروشگاه رد کرد -> موجودی دست‌نخورده)
    pending_payment -> cancelled           (قبل از پرداخت لغو شد)
    pending_payment -> expired             (مهلت رزرو تموم شد، پرداخت نشد)
    expired         -> paid                (فقط پرداختِ تاییدشده‌ی درگاه که دیر رسید)

**رزرو موجودی (مهلت پیش‌فرض ۱۵ دقیقه):** از لحظه‌ی ساخته‌شدن سفارش تا
``expires_ts``، تعدادِ سفارش‌شده از «موجودیِ قابل‌فروش» کم حساب می‌شه، بدون این
که ``stock_quantity`` واقعیِ محصول دست بخوره — موجودی واقعی فقط با تایید
کم می‌شه. موجودیِ قابل‌فروش = موجودی − (سفارش‌های pending_payment که هنوز
مهلت دارن + سفارش‌های paid که منتظر تاییدِ صاحب فروشگاهن). ساختنِ سفارش با
تراکنش ``BEGIN IMMEDIATE`` انجام می‌شه تا دو مشتری هم‌زمان نتونن آخرین
قطعه رو هم‌زمان رزرو کنن.

«paid» یعنی پرداخت انجام شده (چه با تایید واقعی API بله‌پی، چه با ادعای
مشتری برای کارت‌به‌کارت) — ولی موجودی هنوز کم نمی‌شه؛ کم‌شدن موجودی فقط با
تایید صریح صاحب فروشگاه (``confirmed``) اتفاق می‌افته، دقیقاً طبق چیزی که
توی MASTER_PROMPT بود، حتی برای بله‌پیِ تایید‌شده — یه گیت دستی نهایی قبل
از کم‌شدن موجودی.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.core import discounts, finance, invoices, migrations
from app.core.paths import get_app_data_dir
from app.core.products import Product, ProductError, ProductStore
from app.core.shop_texts import t

_DB_FILE_NAME = "orders.db"

logger = logging.getLogger(__name__)

STATUS_PENDING_PAYMENT = "pending_payment"
STATUS_PAID = "paid"
STATUS_CONFIRMED = "confirmed"
STATUS_REJECTED = "rejected"
STATUS_CANCELLED = "cancelled"
STATUS_EXPIRED = "expired"
STATUS_CLOSED = "closed"  # قلم ۵: «تحویل/ارسالِ آخرین پیام تمام شد» — از لیستِ کاریِ ادمین بیرون می‌رود، داده پاک نمی‌شود

# وضعیتِ «ارسال» — عمداً جدا از وضعیتِ پول: «تأییدشده» یعنی تسویه حساب شده، نه اینکه
# کالا آماده/پست/تحویل شده باشد. خالی «''» = شروع‌نشده (سفارش‌های قدیمی هم همین را می‌گیرن).
FULFILL_PREPARING = "preparing"
FULFILL_SHIPPED = "shipped"
FULFILL_DELIVERED = "delivered"
FULFILL_STATES = ("", FULFILL_PREPARING, FULFILL_SHIPPED, FULFILL_DELIVERED)
# فقط حرکت رو به جلو؛ تنها برگشت مجاز، پاک‌کردنِ «آماده‌سازی» پیش از ارسال است (اشتباهِ مالک).
_FULFILL_FORWARD = {
    "": {FULFILL_PREPARING},
    FULFILL_PREPARING: {FULFILL_SHIPPED, ""},
    FULFILL_SHIPPED: {FULFILL_DELIVERED},
    FULFILL_DELIVERED: set(),
}
MAX_TRACKING_CODE = 64  # سقفِ کد رهگیری — همانِ کلاسِ «متنِ ناشناسِ کوتاه» در set_confirmed_by

METHOD_BALE_PAY = "bale_pay"
METHOD_CARD_TO_CARD = "card_to_card"

DEFAULT_RESERVE_MINUTES = 15


def order_total_irr(subtotal: int, discount_irr: int, shipping_irr: int) -> int:
    """ناورداییِ مبلغ: ``total = subtotal − discount + shipping``. همین‌جا و تنها همین‌جا حساب
    می‌شه — هر نقطه‌ی دیگری که مبلغِ سفارش را می‌سازد باید از همین تابع رد شود."""
    return int(subtotal) - int(discount_irr) + int(shipping_irr)

# ستون‌های اضافه‌شده بعد از فاز ۴ اول — برای دیتابیس‌هایی که قبلاً ساخته شدن (بخشی از مهاجرتِ ۱)
_V05_COLUMNS = {
    "expires_ts": "INTEGER NOT NULL DEFAULT 0",
    "customer_name": "TEXT NOT NULL DEFAULT ''",
    "customer_phone": "TEXT NOT NULL DEFAULT ''",
    "customer_address": "TEXT NOT NULL DEFAULT ''",
    "gateway_ref": "TEXT NOT NULL DEFAULT ''",
    "payment_url": "TEXT NOT NULL DEFAULT ''",
    "paid_late": "INTEGER NOT NULL DEFAULT 0",
}

# موجودیِ «نامحدود» — هرگز به مشتری نشون داده نمی‌شه
UNLIMITED = 10**9


def _m1_baseline(conn: sqlite3.Connection) -> None:
    """وضعیتِ پایه (idempotent: روی دیتابیسِ قدیمی هم بی‌خطره)."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            chat_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_payment',
            payment_method TEXT NOT NULL DEFAULT '',
            payment_reference TEXT NOT NULL DEFAULT '',
            total_irr INTEGER NOT NULL DEFAULT 0,
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    for column, ddl in _V05_COLUMNS.items():
        migrations.add_column(conn, "orders", column, ddl)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER,
            product_name TEXT NOT NULL,
            unit_price_irr INTEGER NOT NULL,
            quantity INTEGER NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_chat ON orders(platform, chat_id)")


def _m2_shop_schema(conn: sqlite3.Connection) -> None:
    """۱.۰.۰: اطلاعاتِ چک‌اوتِ قابل‌تنظیم، saga موجودی، تحویلِ دیجیتال، سبد و نشستِ چک‌اوت."""
    migrations.add_column(conn, "orders", "customer_info", "TEXT NOT NULL DEFAULT ''")
    if migrations.add_column(conn, "orders", "inventory_applied", "INTEGER NOT NULL DEFAULT 0"):
        # در ساختارِ پیشینِ ``orders`` موجودی بلافاصله بعد از تایید کم می‌شد؛ سفارش‌های تاییدشده‌ی قدیمی «اعمال‌شده» حساب می‌شن
        conn.execute("UPDATE orders SET inventory_applied=1 WHERE status='confirmed'")
    if migrations.add_column(conn, "orders", "delivered_ts", "INTEGER NOT NULL DEFAULT 0"):
        conn.execute("UPDATE orders SET delivered_ts=-1 WHERE status='confirmed'")  # سفارش‌هایِ بی‌تحویلِ قدیمی تحویل‌نشده می‌مونن
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS carts (
            platform TEXT NOT NULL,
            chat_id TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            updated_ts INTEGER NOT NULL,
            PRIMARY KEY (platform, chat_id, product_id)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS checkout_sessions (
            platform TEXT NOT NULL,
            chat_id TEXT NOT NULL,
            step TEXT NOT NULL,
            data_json TEXT NOT NULL DEFAULT '{}',
            expires_ts INTEGER NOT NULL,
            PRIMARY KEY (platform, chat_id)
        )
        """
    )


def _m3_confirmed_by(conn: sqlite3.Connection) -> None:
    """N11: چه کسی سفارش را تأیید کرد (برچسبِ ``نقش:پلتفرم:شناسه``، ``app`` یا ``auto:…``)."""
    if "confirmed_by" not in {row[1] for row in conn.execute("PRAGMA table_info(orders)").fetchall()}:
        conn.execute("ALTER TABLE orders ADD COLUMN confirmed_by TEXT NOT NULL DEFAULT ''")


def _m4_discounts(conn: sqlite3.Connection) -> None:
    """N8: کدِ تخفیف، مصرف، کدِ سبد، ضدِ brute-force، کمپین و ستون‌های مبلغِ سفارش."""
    discounts.migrate(conn)


def _m5_finance(conn: sqlite3.Connection) -> None:
    """N19: دفترِ مالیِ append-only، دسته‌ها، فاکتورها و شمارنده‌ی فاکتور."""
    finance.migrate(conn)
    invoices.migrate(conn)


def _m6_payment_claims(conn: sqlite3.Connection) -> None:
    """۱.۰.۰: «رسید/ادعایِ پرداخت»ِ کارت‌به‌کارت + یکتاییِ شناسه‌ی تراکنشِ درگاه.

    تأییدِ کارت‌به‌کارت همیشه **دستی** است؛ این جدول چیزی است که مشتری فرستاده (متنِ رسید یا
    عکسِ دانلودشده) تا مالک/مدیر با دیدنِ آن و تطبیقِ مبلغ تصمیم بگیره. ``match_state``
    نظرِ خودکارِ برنامه‌ست (کمکِ چشمی)، نه تصمیمِ نهایی.
    """
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_receipts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            kind TEXT NOT NULL DEFAULT 'text',          -- text | image
            body TEXT NOT NULL DEFAULT '',              -- متنِ رسید، دست‌نخورده
            file_path TEXT NOT NULL DEFAULT '',         -- عکسِ ذخیره‌شده در پوشه‌ی داده
            amount_irr INTEGER NOT NULL DEFAULT 0,      -- مبلغِ استخراج‌شده (۰ = پیدا نشد)
            trace_code TEXT NOT NULL DEFAULT '',
            card_last4 TEXT NOT NULL DEFAULT '',
            match_state TEXT NOT NULL DEFAULT 'none',   -- amount_ok | amount_mismatch | none
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_receipts_order ON payment_receipts(order_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_receipts_new ON payment_receipts(match_state, order_id)")
    # شناسه‌ی تراکنشِ درگاه یک‌بارمصرف است: یک پرداخت نباید دو سفارش را تأیید کند.
    # یکتایی روی جدولِ اختصاصی است، نه روی ``payment_reference`` — آن متنِ آزادِ مشتری است و
    # ممکن است یک نفر با یک واریزِ واحد دو سفارش را بفرستد؛ آنجا ردکردنِ سیستمی اشتباه است.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_charges (
            charge_id TEXT PRIMARY KEY,
            order_id INTEGER NOT NULL,
            method TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_charges_order ON payment_charges(order_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_payment_reference ON orders(payment_reference)")


def _m7_fulfillment(conn: sqlite3.Connection) -> None:
    """وضعیتِ «ارسال» و کد رهگیری — مستقل از وضعیتِ پول. بدونِ هیچ UPDATE انبوهی:
    سفارش‌های تأییدشده‌ی قدیمی با همان «''» (شروع‌نشده) می‌مونن تا مالک خودش تصمیم بگیره."""
    migrations.add_column(conn, "orders", "fulfillment", "TEXT NOT NULL DEFAULT ''")
    migrations.add_column(conn, "orders", "tracking_code", "TEXT NOT NULL DEFAULT ''")


def _m8_shipping(conn: sqlite3.Connection) -> None:
    """روش و هزینه‌ی «ارسال» به‌عنوانِ snapshot روی سفارش — مثلِ ``order_items``، مقدارِ
    لحظه‌ی سفارش منجمد می‌شه تا حذف/ویرایشِ روشِ ارسالِ مالک در آینده فاکتورِ قبلی را عوض نکند.
    سفارش‌های قدیمی «''» و ``0`` می‌مونن (بدونِ هیچ UPDATE انبوهی) تا با «پیش‌فرضِ خاموش» بودنِ
    این قابلیت، مجموعِ آن‌ها دست‌نخورده بماند."""
    migrations.add_column(conn, "orders", "shipping_method", "TEXT NOT NULL DEFAULT ''")
    migrations.add_column(conn, "orders", "shipping_irr", "INTEGER NOT NULL DEFAULT 0")


def _m9_receipt_image_purge(conn: sqlite3.Connection) -> None:
    """D2 (۱.۲.۳): نگهداریِ محدودِ *عکسِ* رسید. فقط یک ستونِ «چه زمانی عکس پاک شد» (بدونِ UPDATE انبوه)؛
    ردیف‌هایِ قدیمی با «''» (پاک‌نشده) می‌مانند و متن/مبلغ/کدِ رهگیریِ رسید دست‌نخورده است."""
    migrations.add_column(conn, "payment_receipts", "image_purged_at", "TEXT NOT NULL DEFAULT ''")


MIGRATIONS = [_m1_baseline, _m2_shop_schema, _m3_confirmed_by, _m4_discounts, _m5_finance, _m6_payment_claims, _m7_fulfillment, _m8_shipping, _m9_receipt_image_purge]

_VALID_TRANSITIONS = {
    STATUS_PENDING_PAYMENT: {STATUS_PAID, STATUS_CANCELLED, STATUS_EXPIRED},
    STATUS_PAID: {STATUS_CONFIRMED, STATUS_REJECTED},
    STATUS_CONFIRMED: {STATUS_CLOSED},
    STATUS_REJECTED: set(),
    # پولِ واقعی هیچ‌وقت نباید «گم» بشه: پرداختِ تاییدشده‌ی درگاه/کارت که بعد از
    # لغو یا انقضا می‌رسه روی سفارش ثبت می‌شه (paid_late) تا صاحب فروشگاه
    # تصمیم بگیره (تایید، یا رد + برگشتِ پول).
    STATUS_CANCELLED: {STATUS_PAID},
    STATUS_EXPIRED: {STATUS_PAID},
}


class OrderError(Exception):
    """خطای قابل‌نمایش (فارسی) — مثلاً تغییر وضعیت نامعتبر یا سفارش خالی."""


@dataclass
class OrderItem:
    product_id: Optional[int]
    product_name: str
    unit_price_irr: int
    quantity: int

    @property
    def subtotal_irr(self) -> int:
        return self.unit_price_irr * self.quantity


@dataclass

class Order:
    id: int
    platform: str
    chat_id: str
    status: str
    payment_method: str
    payment_reference: str
    total_irr: int
    note: str
    created_at: str
    updated_at: str
    items: list = field(default_factory=list)  # list[OrderItem]
    expires_ts: int = 0  # زمان یونیکسِ پایانِ رزرو؛ ۰ = بدون مهلت (سفارش‌های قدیمی)
    customer_name: str = ""
    customer_phone: str = ""
    customer_address: str = ""
    gateway_ref: str = ""  # کدِ یک‌بارمصرفِ همین دستورِ پرداخت (بله‌پی)
    payment_url: str = ""
    paid_late: bool = False
    customer_info: dict = field(default_factory=dict)  # پاسخ‌های چک‌اوتِ قابل‌تنظیم {id: مقدار}
    inventory_applied: bool = False
    subtotal_irr: int = 0  # جمعِ اقلام قبل از تخفیف (``total_irr`` = آنچه مشتری می‌پردازه)
    discount_irr: int = 0
    discount_code: str = ""
    receipts: list = field(default_factory=list)  # رسیدهایِ کارت‌به‌کارت (برایِ نمایش به مالک)
    fulfillment: str = ""  # "" | preparing | shipped | delivered — مستقل از وضعیتِ پول
    tracking_code: str = ""  # کد رهگیریِ مرسوله (اختیاری، تا MAX_TRACKING_CODE نویسه)
    shipping_method: str = ""  # نامِ روشِ ارسال در لحظه‌ی سفارش (snapshot؛ خالی = بدونِ ارسال)
    shipping_irr: int = 0  # هزینه‌ی ارسالِ منجمدشده روی همین سفارش (جزءِ total_irr)

    def seconds_left(self, now: Optional[float] = None) -> int:
        if self.status != STATUS_PENDING_PAYMENT or not self.expires_ts:
            return 0
        return max(0, int(self.expires_ts - (now if now is not None else time.time())))


def _load_info(raw: str) -> dict:
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _row_to_order(r: sqlite3.Row, items: list, receipts: Optional[list] = None) -> Order:
    return Order(
        id=r["id"],
        platform=r["platform"],
        chat_id=r["chat_id"],
        status=r["status"],
        payment_method=r["payment_method"],
        payment_reference=r["payment_reference"],
        total_irr=r["total_irr"],
        note=r["note"],
        created_at=r["created_at"],
        updated_at=r["updated_at"],
        items=items,
        expires_ts=r["expires_ts"],
        customer_name=r["customer_name"],
        customer_phone=r["customer_phone"],
        customer_address=r["customer_address"],
        gateway_ref=r["gateway_ref"],
        payment_url=r["payment_url"],
        paid_late=bool(r["paid_late"]),
        customer_info=_load_info(r["customer_info"]),
        inventory_applied=bool(r["inventory_applied"]),
        subtotal_irr=int(r["subtotal_irr"]) or int(r["total_irr"]),
        discount_irr=int(r["discount_irr"]),
        discount_code=r["discount_code"],
        fulfillment=r["fulfillment"],
        tracking_code=r["tracking_code"],
        shipping_method=r["shipping_method"],
        shipping_irr=int(r["shipping_irr"]),
            receipts=list(receipts or []),
    )


class OrderStore:
    def __init__(self, db_path: Optional[Path] = None, product_store: Optional[ProductStore] = None):
        self.db_path = db_path or (get_app_data_dir() / _DB_FILE_NAME)
        self._local = threading.local()
        self._products = product_store or ProductStore()
        self._create_lock = threading.Lock()
        self._confirm_listeners: list = []  # N19: بعد از اعمالِ موجودی (دفترِ مالی/فاکتور)؛ خطایشان تایید را خراب نمی‌کند
        self._anonymize_listeners: list = []  # N19: بعد از ناشناس‌سازیِ فاکتورها؛ ورودی = شماره‌ی فاکتورها (حذفِ PDF)

    def _connection(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(self.db_path), timeout=15)
            conn.row_factory = sqlite3.Row
            migrations.ensure_wal(conn)  # قفلِ موقتِ تردِ دیگر نباید سفارشِ مشتری را بیندازد
            migrations.prepare(conn, self.db_path, MIGRATIONS)
            self._local.conn = conn
        return conn

    def connection(self) -> sqlite3.Connection:
        """اتصالِ همین تردِ دیتابیسِ سفارش‌ها (برای ماژول‌های هم‌خانواده مثلِ سبد/چک‌اوت)."""
        return self._connection()

    # ---------------------------------------------------------------- ساخت

    # ------------------------------------------------------- موجودیِ قابل‌فروش

    def reserved_quantity(self, product_id: int, exclude_order_id: Optional[int] = None, now: Optional[float] = None) -> int:
        """مجموعِ تعدادِ رزروشده‌ی این محصول: سفارش‌های pending_payment که
        مهلتشون تموم نشده + سفارش‌های paid (پرداخت‌شده، منتظر تایید) + سفارش‌های
        confirmed که saga هنوز موجودی‌شون رو اعمال نکرده (پنجره‌ی «موجودیِ دوبرابر» بسته می‌شه).
        سفارش‌های قدیمی بدون مهلت (``expires_ts=0``) هم تا وقتی pending هستن رزرو حساب می‌شن."""
        now = time.time() if now is None else now
        row = self._connection().execute(
            """
            SELECT COALESCE(SUM(i.quantity), 0) AS q
            FROM order_items i JOIN orders o ON o.id = i.order_id
            WHERE i.product_id = ?
              AND (o.status = 'paid'
                   OR (o.status = 'confirmed' AND o.inventory_applied = 0)
                   OR (o.status = 'pending_payment' AND (o.expires_ts = 0 OR o.expires_ts > ?)))
              AND (? IS NULL OR o.id != ?)
            """,
            (product_id, now, exclude_order_id, exclude_order_id),
        ).fetchone()
        return int(row["q"])

    def reserved_quantities(self, product_ids: list, now: Optional[float] = None) -> dict:
        """رزروی همه‌ی این محصول‌ها در **یک** پرس‌وجو: ``{product_id: تعداد}``.

        صفحه‌ی کاتالوگ و پرامپتِ مدل این عدد را برای ده‌ها می‌خواهد؛ نسخه‌ی تکی
        (``reserved_quantity``) آن را N بار می‌پرسید و روی کاتالوگِ بزرگ محسوس بود."""
        ids = [int(i) for i in (product_ids or [])]
        if not ids:
            return {}
        now = time.time() if now is None else now
        marks = ",".join("?" * len(ids))
        rows = self._connection().execute(
            f"""
            SELECT i.product_id, COALESCE(SUM(i.quantity), 0) AS q
            FROM order_items i JOIN orders o ON o.id = i.order_id
            WHERE i.product_id IN ({marks})
              AND (o.status = 'paid'
                   OR (o.status = 'confirmed' AND o.inventory_applied = 0)
                   OR (o.status = 'pending_payment' AND (o.expires_ts = 0 OR o.expires_ts > ?)))
            GROUP BY i.product_id
            """,
            [*ids, now],
        ).fetchall()
        return {int(r["product_id"]): int(r["q"]) for r in rows}

    def available_quantity(self, product_id: int, now: Optional[float] = None) -> int:
        """موجودیِ واقعاً قابل‌فروش (موجودی − رزروها)؛ ۰ اگه محصول نباشه/غیرفعال."""
        product = self._products.get(product_id)
        if product is None:
            return 0
        return self._sellable(product, now=now)

    def _sellable(self, product: Product, exclude_order_id: Optional[int] = None, now: Optional[float] = None) -> int:
        """موجودیِ قابل‌فروشِ یه محصول: نامحدود = ``UNLIMITED``؛ وگرنه موجودی − رزروها."""
        if product.unlimited_stock:
            return UNLIMITED
        return max(0, product.stock_quantity - self.reserved_quantity(product.id, exclude_order_id=exclude_order_id, now=now))

    # ---------------------------------------------------------------- ساخت

    def create(
        self,
        platform: str,
        chat_id: str,
        items: list,
        payment_method: str = "",
        note: str = "",
        reserve_minutes: int = DEFAULT_RESERVE_MINUTES,
        customer_name: str = "",
        customer_phone: str = "",
        customer_address: str = "",
        customer_info: Optional[dict] = None,
        discount_code: str = "",
        auto_discounts: bool = False,
        shipping: Optional[tuple] = None,
    ) -> int:
        """``items``: لیستی از (product_id, quantity). اسم/قیمت از خودِ محصول
        در همین لحظه کپی می‌شه (snapshot) و تعداد برای ``reserve_minutes``
        دقیقه رزرو می‌شه. اگه موجودیِ قابل‌فروشِ هر قلم کافی نباشه، ``OrderError``
        (فارسی، با عددِ موجودی) می‌ده و هیچ سفارشی ساخته نمی‌شه.

        N8: ``discount_code`` (کدِ دستیِ مشتری) و/یا ``auto_discounts`` داخلِ *همین* تراکنش اعمال و مصرف می‌شن؛
        ``total_irr`` مبلغِ نهایی (بعد از تخفیف) است. خطای کد ⇒ ``DiscountError`` و هیچ سفارشی ساخته نمی‌شه.

        ``shipping``: ``(نامِ_روش، هزینه_ریال)`` از پیشِ حل‌شده توسطِ ``shop_flow`` (نه خودِ تنظیماتِ زنده) —
        همین‌جا فقط منجمد (snapshot) می‌شه. خالی/None یعنی بدونِ ارسال، دقیقاً مثلِ پیش از این قابلیت."""
        if not items:
            raise OrderError("سفارش نمی‌تونه خالی باشه.")
        # یه محصول ممکنه دو بار تو لیست بیاد — ادغامش می‌کنیم تا چکِ موجودی دقیق باشه
        merged: dict = {}
        for product_id, quantity in items:
            if quantity <= 0:
                raise OrderError("تعداد باید حداقل ۱ باشه.")
            merged[product_id] = merged.get(product_id, 0) + quantity

        conn = self._connection()
        with self._create_lock:
            conn.execute("BEGIN IMMEDIATE")  # قفلِ نوشتن: چکِ موجودی و درج، یک مرحله‌ی تفکیک‌ناپذیرن
            try:
                resolved = []
                cart_lines = []
                total = 0
                for product_id, quantity in merged.items():
                    product = self._products.get(product_id)
                    if product is None:
                        raise OrderError("یکی از محصول‌های انتخاب‌شده دیگه وجود نداره.")
                    available = self._sellable(product)
                    if quantity > available:
                        if available == 0:
                            raise OrderError(f"«{product.name}» الان موجود نیست (یا کاملاً برای مشتری‌های دیگه رزرو شده).")
                        raise OrderError(f"از «{product.name}» فقط {available} عدد قابل سفارشه.")
                    resolved.append((product.id, product.name, product.price_irr, quantity))
                    cart_lines.append(discounts.CartLine(product.id, product.name, product.category or "", product.price_irr, quantity))
                    total += product.price_irr * quantity

                subtotal = total
                resolution = None
                discount_irr = 0
                if discount_code or auto_discounts:
                    resolution = discounts.resolve(conn, platform, chat_id, cart_lines, discount_code or None, auto=auto_discounts)
                    discount_irr = resolution.discount
                shipping_name, shipping_cost = (shipping if shipping else ("", 0))
                shipping_cost = int(shipping_cost)
                total = order_total_irr(subtotal, discount_irr, shipping_cost)
                expires_ts = int(time.time() + reserve_minutes * 60) if reserve_minutes and reserve_minutes > 0 else 0
                cur = conn.execute(
                    """
                    INSERT INTO orders (platform, chat_id, status, payment_method, total_irr, note,
                                        expires_ts, customer_name, customer_phone, customer_address, customer_info,
                                        subtotal_irr, discount_irr, discount_code, shipping_method, shipping_irr)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (platform, chat_id, STATUS_PENDING_PAYMENT, payment_method, total, note,
                     expires_ts, customer_name, customer_phone, customer_address,
                     json.dumps(customer_info, ensure_ascii=False) if customer_info else "",
                     subtotal, discount_irr, resolution.codes_text if resolution else "",
                     str(shipping_name or "")[:96], shipping_cost),
                )
                order_id = cur.lastrowid
                conn.executemany(
                    """
                    INSERT INTO order_items (order_id, product_id, product_name, unit_price_irr, quantity)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [(order_id, pid, name, price, qty) for pid, name, price, qty in resolved],
                )
                if resolution is not None and resolution.applied:
                    discounts.consume(conn, order_id, platform, str(chat_id), resolution)
                conn.commit()
            except BaseException:
                conn.rollback()
                raise
        return order_id

    # -------------------------------------------------------------- خواندن

    def get(self, order_id: int) -> Optional[Order]:
        conn = self._connection()
        row = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        if row is None:
            return None
        item_rows = conn.execute(
            "SELECT product_id, product_name, unit_price_irr, quantity FROM order_items WHERE order_id=?",
            (order_id,),
        ).fetchall()
        items = [
            OrderItem(
                product_id=r["product_id"],
                product_name=r["product_name"],
                unit_price_irr=r["unit_price_irr"],
                quantity=r["quantity"],
            )
            for r in item_rows
        ]
        return _row_to_order(row, items, self._receipts_map(conn, [order_id]).get(order_id, []))

    def list(self, status: Optional[str] = None, platform: Optional[str] = None) -> list:
        query = "SELECT id FROM orders"
        clauses, params = [], []
        if status:
            clauses.append("status = ?")
            params.append(status)
        if platform:
            clauses.append("platform = ?")
            params.append(platform)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY id DESC"
        conn = self._connection()
        ids = [r["id"] for r in conn.execute(query, params).fetchall()]
        return self._hydrate(conn, ids)

    def _receipts_map(self, conn, ids: list) -> dict:
        """رسیدهایِ چند سفارش در یک پرس‌وجو: ``{order_id: [row, ...]}`` (از تازه به قدیم)."""
        if not ids:
            return {}
        marks = ",".join("?" * len(ids))
        rows = conn.execute(
            f"SELECT * FROM payment_receipts WHERE order_id IN ({marks}) ORDER BY id DESC", list(ids)
        ).fetchall()
        out: dict = {}
        for row in rows:
            out.setdefault(int(row["order_id"]), []).append(dict(row))
        return out

    def _hydrate(self, conn, ids: list) -> list:
        """چند سفارش را با دو پرس‌وجویِ دسته‌ای (اقلام + رسیدها) می‌سازد — بدونِ N+1."""
        if not ids:
            return []
        marks = ",".join("?" * len(ids))
        items_map: dict = {}
        for row in conn.execute(
            f"SELECT * FROM order_items WHERE order_id IN ({marks}) ORDER BY id", list(ids)
        ).fetchall():
            items_map.setdefault(int(row["order_id"]), []).append(
                OrderItem(row["product_id"], row["product_name"], row["unit_price_irr"], row["quantity"])
            )
        receipts_map = self._receipts_map(conn, ids)
        rows = conn.execute(f"SELECT * FROM orders WHERE id IN ({marks})", list(ids)).fetchall()
        by_id = {int(r["id"]): r for r in rows}
        return [_row_to_order(by_id[i], items_map.get(i, []), receipts_map.get(i, [])) for i in ids if i in by_id]

    def set_confirmed_by(self, order_id: int, who: str) -> None:
        conn = self._connection()
        conn.execute("UPDATE orders SET confirmed_by = ? WHERE id = ?", (str(who)[:96], int(order_id)))
        conn.commit()

    def set_fulfillment(self, order_id: int, state: str, tracking_code: str = "", by: str = "") -> Order:
        """ثبتِ وضعیتِ «ارسال» (آماده‌سازی/ارسال/تحویل) روی سفارشِ **تأییدشده**.

        پول اینجا حرفی برای گفتن ندارد — ``status`` دست نمی‌خوره؛ فقط ``fulfillment`` عوض می‌شه.
        حرکت فقط رو به جلو است (``_FULFILL_FORWARD``)؛ ثبتِ همان وضعیت دوباره مجاز است تا
        مالک بتواند کد رهگیریِ غلطِ تایپ‌شده را اصلاح کند. ``by`` فقط برایِ لاگ است (چه کسی زده)."""
        if state not in FULFILL_STATES:
            raise OrderError("چنین وضعیتی برایِ ارسال نداریم.")
        clean = (tracking_code or "").strip()[:MAX_TRACKING_CODE]
        order = self.get(order_id)
        if order is None:
            raise OrderError("این سفارش دیگه وجود نداره.")
        if order.status != STATUS_CONFIRMED:
            raise OrderError(f"وضعیتِ ارسال فقط روی سفارشِ «تأییدشده» ثبت می‌شه (وضعیت فعلی: {order.status}).")
        current = order.fulfillment or ""
        if state != current and state not in _FULFILL_FORWARD.get(current, set()):
            raise OrderError(
                f"نمی‌شه وضعیتِ ارسال رو از «{current or 'شروع‌نشده'}» به «{state or 'پاک‌شده'}» برد."
            )
        conn = self._connection()
        # WHERE روی وضعیتِ تأییدشده: ادعای هم‌زمان (مثلاً ردِ سفارشِ دیگر) نباید روی سفارشِ بسته نوشته بشه
        cur = conn.execute(
            "UPDATE orders SET fulfillment=?, tracking_code=?, updated_at=datetime('now') WHERE id=? AND status=?",
            (state, clean, order_id, STATUS_CONFIRMED),
        )
        if cur.rowcount != 1:
            conn.rollback()
            raise OrderError("این سفارش همین الان تغییر وضعیت داد؛ دوباره نگاه کن.")
        conn.commit()
        logger.info("وضعیتِ ارسالِ سفارش %s → «%s» (توسط %s)", order_id, state or "-", by[:96] or "-")
        return self.get(order_id)

    def close(self, order_id: int, by: str = "") -> None:
        """قلم ۵: بستنِ سفارشِ تأییدشده.

        فقط «تأییدشده» بسته می‌شه؛ هیچ پول و موجودیِ تازه‌ای دست نمی‌خورد (موجودی موقعِ تأیید
        کم شده) و هیچ داده‌ای پاک نمی‌شه — فقط از لیستِ کاریِ ادمین بیرون می‌رود و به
        «بسته‌شده» می‌ره، جایی که نگه‌داریِ محدود هم می‌تواند مشخصاتش را پاک کند. ``by`` فعلاً فقط برایِ لاگِ ممیزیِ پنل استفاده می‌شه (ستونِ تازه لازم ندارد)."""
        self._transition(order_id, STATUS_CLOSED)
        # ممیزیِ بدونِ ستونِ تازه (هم‌خانواده با set_fulfillment): «چه کسی بست». نسخه‌ی اسکیمای
        # میخ‌کوب‌شده در tests/test_migrations.py (۸ مهاجرت) عمداً بالا برده نمی‌شه.
        logger.info("سفارش #%s بسته شد (توسط %s)", order_id, str(by or "")[:96] or "-")

    def confirmed_by(self, order_id: int) -> str:
        row = self._connection().execute("SELECT confirmed_by FROM orders WHERE id = ?", (int(order_id),)).fetchone()
        return row["confirmed_by"] if row else ""

    def search(self, term: str, limit: int = 30) -> list:
        """سفارش‌ها با شماره، نامِ مشتری، شناسه‌ی چت، یادداشت یا نامِ کالای داخلِ سفارش.

        LIKE همیشه پارامتری است: هیچ بخشی از ورودی به متنِ SQL راه نمی‌یابد. کاراکترهایِ
        جوجه‌چینیِ خودِ LIKE (``%`` و ``_``) هم escape می‌شوند تا «۵۰٪» مثلِ متنِ واقعی جست‌وجو شود."""
        clean = (term or "").strip()
        if len(clean) < 1:
            return []
        escaped = clean.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        conn = self._connection()
        clauses = ["o.customer_name LIKE ? ESCAPE '\\'", "o.note LIKE ? ESCAPE '\\'", "o.chat_id LIKE ? ESCAPE '\\'",
                   "o.payment_reference LIKE ? ESCAPE '\\'"]
        params: list = [pattern] * len(clauses)
        if clean.lstrip("+").isdigit():
            clauses.insert(0, "o.id = ?")
            params.insert(0, int(clean.lstrip("+")))
        where = " OR ".join(clauses)
        ids = [
            int(r["id"])
            for r in conn.execute(
                f"SELECT DISTINCT o.id AS id FROM orders o LEFT JOIN order_items i ON i.order_id = o.id "
                f"WHERE ({where} OR i.product_name LIKE ? ESCAPE '\\') ORDER BY o.id DESC LIMIT ?",
                params + [pattern, int(limit)],
            ).fetchall()
        ]
        return self._hydrate(conn, ids)

    def customer_stats(self) -> dict:
        """``{(platform, chat_id): (تعدادِ سفارشِ معتبر، جمعِ مبلغ، زمانِ آخرین سفارش)}`` — فقط سفارش‌های پرداخت‌شده/تأییدشده.
        (در انتظارِ پرداخت، ردشده، لغو و منقضی جزوِ خریدِ مشتری حساب نمی‌شن.)"""
        rows = self._connection().execute(
            "SELECT platform, chat_id, COUNT(*) AS n, COALESCE(SUM(total_irr), 0) AS total, "
            "COALESCE(MAX(CAST(strftime('%s', created_at) AS INTEGER)), 0) AS last "
            "FROM orders WHERE status IN (?, ?) GROUP BY platform, chat_id",
            (STATUS_PAID, STATUS_CONFIRMED),
        ).fetchall()
        return {(r["platform"], r["chat_id"]): (int(r["n"]), int(r["total"]), int(r["last"])) for r in rows}

    def list_for_chat(self, platform: str, chat_id: str) -> list:
        conn = self._connection()
        ids = [
            r["id"]
            for r in conn.execute(
                "SELECT id FROM orders WHERE platform=? AND chat_id=? ORDER BY id DESC", (platform, chat_id)
            )
            .fetchall()
        ]
        return self._hydrate(conn, ids)

    # ------------------------------------------------------------- وضعیت

    def _transition(self, order_id: int, new_status: str, **extra_columns) -> None:
        """تغییرِ وضعیت به‌صورت **اتمیک**: ``UPDATE ... WHERE status = <وضعیت فعلی>``. اگه
        بین چک و نوشتن، کسِ دیگه‌ای (مثلاً رسیدنِ پرداخت هم‌زمان با لغوِ مشتری) وضعیت رو
        عوض کرده باشه، هیچی نوشته نمی‌شه و ``OrderError`` می‌ده — نه اینکه وضعیتِ
        تازه بی‌صدا رونویسی بشه."""
        conn = self._connection()
        row = conn.execute("SELECT status FROM orders WHERE id=?", (order_id,)).fetchone()
        if row is None:
            raise OrderError("این سفارش دیگه وجود نداره.")
        current = row["status"]
        if new_status not in _VALID_TRANSITIONS.get(current, set()):
            raise OrderError(f"نمی‌شه سفارش رو از «{current}» به «{new_status}» برد.")
        set_clause = ", ".join([*(f"{k}=?" for k in extra_columns), "status=?", "updated_at=datetime('now')"])
        cur = conn.execute(
            f"UPDATE orders SET {set_clause} WHERE id=? AND status=?",
            (*extra_columns.values(), new_status, order_id, current),
        )
        if cur.rowcount == 1:
            discounts.on_transition(conn, order_id, current, new_status)  # N8: مصرفِ کد با لغو/انقضا/رد آزاد می‌شه
        conn.commit()
        if cur.rowcount != 1:
            raise OrderError("وضعیتِ این سفارش همین الان تغییر کرد؛ دوباره نگاه کن.")

    def mark_paid(self, order_id: int, payment_method: str, payment_reference: str = "") -> None:
        """سفارش رو «پرداخت‌شده» می‌کنه. اگه سفارش قبلاً منقضی شده بود (پرداختِ
        تاییدشده‌ی درگاه که بعد از پایان مهلت رسید)، علامت ``paid_late`` هم
        می‌خوره تا صاحب فروشگاه بدونه موجودی ممکنه دیگه کافی نباشه."""
        current = self.get(order_id)
        extra = {"payment_reference": payment_reference} if payment_reference else {}
        if current is not None and current.status in (STATUS_EXPIRED, STATUS_CANCELLED):
            extra["paid_late"] = 1
        try:
            self._transition(order_id, STATUS_PAID, payment_method=payment_method, **extra)
        except sqlite3.IntegrityError as exc:
            raise OrderError("این شماره پیگیری قبلاً روی سفارش دیگری ثبت شده؛ اگر واقعاً دو واریزِ جداست، "
                             "با شماره‌ی متفاوت ثبتش کن.") from exc

    def replace_items(self, order_id: int, items: list, reserve_minutes: int = DEFAULT_RESERVE_MINUTES) -> None:
        """اقلام یه سفارشِ هنوز-پرداخت‌نشده رو (یکجا، تراکنشی) عوض می‌کنه: موجودی با
        حذفِ رزروِ خودِ همین سفارش دوباره چک می‌شه، مبلغ بازمحاسبه و مهلتِ رزرو
        از نو شروع می‌شه. روش/لینکِ پرداختِ قبلی باطل می‌شه (مبلغ عوض شده — لینکِ
        قدیمی نباید با مبلغِ قدیمی قابل‌پرداخت بمونه). اگه موجودی کافی نباشه،
        ``OrderError`` می‌ده و سفارش دست‌نخورده می‌مونه."""
        if not items:
            raise OrderError("سفارش نمی‌تونه خالی باشه.")
        merged: dict = {}
        for product_id, quantity in items:
            if quantity <= 0:
                raise OrderError("تعداد باید حداقل ۱ باشه.")
            merged[product_id] = merged.get(product_id, 0) + quantity

        conn = self._connection()
        with self._create_lock:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute("SELECT status, expires_ts, payment_url, gateway_ref FROM orders WHERE id=?", (order_id,)).fetchone()
                if row is None:
                    raise OrderError("این سفارش دیگه وجود نداره.")
                if row["status"] != STATUS_PENDING_PAYMENT or (row["expires_ts"] and row["expires_ts"] <= time.time()):
                    raise OrderError("این سفارش دیگه قابل‌ویرایش نیست (پرداخت‌شده، لغو، یا مهلتش تموم شده).")
                if (row["payment_url"] or row["gateway_ref"]):
                    raise OrderError(
                        "برای این سفارش لینک پرداخت آنلاین ساخته شده و با تغییرِ مبلغ، لینکِ قبلی همچنان "
                        "قابل‌پرداخته؛ برای تغییر، اول این سفارش رو لغو کن و سفارشِ جدید ثبت کن."
                    )
                resolved, total = [], 0
                for product_id, quantity in merged.items():
                    product = self._products.get(product_id)
                    if product is None:
                        raise OrderError("یکی از محصول‌های انتخاب‌شده دیگه وجود نداره.")
                    available = self._sellable(product, exclude_order_id=order_id)
                    if quantity > available:
                        if available == 0:
                            raise OrderError(f"«{product.name}» الان موجود نیست (یا کاملاً برای مشتری‌های دیگه رزرو شده).")
                        raise OrderError(f"از «{product.name}» فقط {available} عدد قابل سفارشه.")
                    resolved.append((product.id, product.name, product.price_irr, quantity))
                    total += product.price_irr * quantity
                expires_ts = int(time.time() + reserve_minutes * 60) if reserve_minutes and reserve_minutes > 0 else 0
                conn.execute("DELETE FROM order_items WHERE order_id=?", (order_id,))
                conn.executemany(
                    "INSERT INTO order_items (order_id, product_id, product_name, unit_price_irr, quantity) VALUES (?, ?, ?, ?, ?)",
                    [(order_id, pid, name, price, qty) for pid, name, price, qty in resolved],
                )
                discounts.release(conn, order_id)  # اقلام عوض شد؛ تخفیفِ قبلی دیگه معتبر نیست
                # ارسالِ قبلی هم با اقلامِ تازه بی‌اعتبار است (شاید دیگر کالای فیزیکی در سبد نباشد) — مثلِ
                # تخفیف/روشِ پرداخت صفر می‌شه تا مبلغ از همان ناورداییِ «total = subtotal − discount + shipping» رد بشه.
                conn.execute(
                    """UPDATE orders SET total_irr=?, subtotal_irr=?, discount_irr=0, discount_code='', shipping_method='', shipping_irr=0,
                       expires_ts=?, payment_method='',
                       gateway_ref='', payment_url='', updated_at=datetime('now') WHERE id=?""",
                    (total, total, expires_ts, order_id),
                )
                conn.commit()
            except BaseException:
                conn.rollback()
                raise

    def set_payment_info(
        self, order_id: int, payment_method: str, gateway_ref: str = "", payment_url: str = ""
    ) -> None:
        """روش پرداختِ انتخاب‌شده (و authority/لینکِ درگاه) رو روی سفارش ثبت
        می‌کنه، بدون تغییر وضعیت. فقط برای سفارش‌های هنوز-پرداخت‌نشده."""
        order = self.get(order_id)
        if order is None:
            raise OrderError("این سفارش دیگه وجود نداره.")
        if order.status != STATUS_PENDING_PAYMENT:
            raise OrderError(f"این سفارش «{order.status}» هست و دیگه روش پرداختش قابل‌تغییر نیست.")
        conn = self._connection()
        conn.execute(
            "UPDATE orders SET payment_method=?, gateway_ref=?, payment_url=?, updated_at=datetime('now') WHERE id=?",
            (payment_method, gateway_ref, payment_url, order_id),
        )
        conn.commit()

    _CLOSED = (STATUS_CONFIRMED, STATUS_CLOSED, STATUS_REJECTED, STATUS_CANCELLED, STATUS_EXPIRED)
    _PII_PRESENT = "(customer_name != '' OR customer_phone != '' OR customer_address != '' OR customer_info != '' OR note != '')"

    def anonymize_closed(self, days: int) -> int:
        """نگه‌داریِ محدود: مشخصاتِ مشتری (نام/موبایل/آدرس/اطلاعاتِ چک‌اوت/توضیحات) سفارش‌های *بسته‌شده*‌ی قدیمی‌تر از
        ``days`` روز پاک می‌شه؛ مبالغ/اقلام برای حسابداری می‌مونن. سفارش‌های باز دست‌نخورده‌ان."""
        if days <= 0:
            return 0
        marks = ", ".join("?" for _ in self._CLOSED)
        conn = self._connection()
        ids = [r["id"] for r in conn.execute(
            f"SELECT id FROM orders WHERE status IN ({marks}) AND {self._PII_PRESENT} AND updated_at < datetime('now', ?)",
            (*self._CLOSED, f"-{int(days)} day"),
        ).fetchall()]
        cur = conn.execute(
            f"UPDATE orders SET customer_name='', customer_phone='', customer_address='', customer_info='', note='' "
            f"WHERE status IN ({marks}) AND {self._PII_PRESENT} AND updated_at < datetime('now', ?)",
            (*self._CLOSED, f"-{int(days)} day"),
        )
        self._purge_receipts(conn, ids)
        conn.commit()
        self._anonymize_invoices(ids)
        return cur.rowcount

    def _purge_receipts(self, conn, order_ids: list) -> None:
        """رسیدِ کارت‌به‌کارت هم داده‌ی شخصی است: متن، شماره کارتِ آخر و فایلِ تصویر.

        بدونِ این، «فراموشم کن» فقط نام/تلفن/نشانی را می‌بُرد و رسیدِ مشتری (که اغلب شماره
        کارت و نامِ صاحب حساب دارد) در دیتابیس و در هر پشتیبانِ بعدی می‌ماند."""
        if not order_ids:
            return
        marks = ", ".join("?" for _ in order_ids)
        paths = [r["file_path"] for r in conn.execute(
            f"SELECT file_path FROM payment_receipts WHERE order_id IN ({marks})", tuple(order_ids)
        ).fetchall()]
        conn.execute(f"DELETE FROM payment_receipts WHERE order_id IN ({marks})", tuple(order_ids))
        for raw in paths:
            if not raw:
                continue
            try:
                Path(raw).unlink(missing_ok=True)
            except OSError:
                logger.warning("حذفِ فایلِ رسید ناموفق بود", exc_info=True)

    # D2: فقط سفارش‌هایِ «نهایی». pending_payment/paid/expired هرگز (پرداختِ دیررس یا بررسیِ مالک ممکن است)
    RECEIPT_IMAGE_FINAL = (STATUS_CONFIRMED, STATUS_CLOSED, STATUS_REJECTED, STATUS_CANCELLED)

    def purge_old_receipt_images(self, days: int, now: Optional[str] = None) -> int:
        """عکسِ رسیدِ سفارش‌هایِ نهاییِ قدیمی‌تر از ``days`` روز را پاک می‌کند؛ تعدادِ عکس‌هایِ پاک‌شده را برمی‌گرداند.

        متن، مبلغ، کدِ رهگیری و ۴ رقمِ آخرِ کارت می‌مانند (حسابداری و اختلاف)؛ فقط فایلِ عکس می‌رود و ردیف
        ``file_path=''`` و ``image_purged_at`` می‌گیرد. ``days <= 0`` یعنی خاموش. فایل فقط اگر داخلِ پوشه‌یِ داده باشد
        پاک می‌شود (دیتابیسِ دست‌کاری‌شده نمی‌تواند فایلِ دیگری را پاک کند). ``now`` (``YYYY-MM-DD HH:MM:SS``، UTC)
        فقط برایِ تست است."""
        if int(days or 0) <= 0:
            return 0
        marks = ", ".join("?" for _ in self.RECEIPT_IMAGE_FINAL)
        clock = now or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        conn = self._connection()
        rows = conn.execute(
            f"SELECT r.id AS rid, r.file_path AS file_path FROM payment_receipts r JOIN orders o ON o.id = r.order_id "
            f"WHERE r.kind='image' AND r.file_path != '' AND r.image_purged_at = '' AND o.status IN ({marks}) "
            f"AND o.updated_at < datetime(?, ?)",
            (*self.RECEIPT_IMAGE_FINAL, clock, f"-{int(days)} day"),
        ).fetchall()
        root = get_app_data_dir().resolve()
        purged = 0
        for row in rows:
            path = Path(row["file_path"])
            try:
                inside = path.resolve().is_relative_to(root)
            except (OSError, ValueError):
                inside = False
            if inside:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    logger.warning("حذفِ عکسِ رسید ناموفق بود؛ ردیف دست‌نخورده می‌ماند", exc_info=True)
                    continue
            else:
                logger.warning("مسیرِ عکسِ رسید بیرونِ پوشه‌یِ داده است؛ فایل پاک نشد (فقط ردیف بسته شد)")
            conn.execute("UPDATE payment_receipts SET file_path='', image_purged_at=? WHERE id=?", (clock, row["rid"]))
            purged += 1
        conn.commit()
        return purged

    def anonymize_chat(self, platform: str, chat_id: str) -> int:
        """``/forget``: مشخصاتِ شخصی + رسیدهایِ سفارش‌های *بسته‌شده*‌ی همین چت پاک می‌شه (سفارشِ باز دست‌نخورده)."""
        marks = ", ".join("?" for _ in self._CLOSED)
        conn = self._connection()
        # فاکتورها را برای *همه‌ی* سفارش‌های همین چت ناشناس می‌کنیم (فاکتور فقط برای سفارشِ تاییدشده/بسته است)
        ids = [r["id"] for r in conn.execute(
            f"SELECT id FROM orders WHERE platform=? AND chat_id=? AND status IN ({marks})", (platform, str(chat_id), *self._CLOSED)
        ).fetchall()]
        cur = conn.execute(
            f"UPDATE orders SET customer_name='', customer_phone='', customer_address='', customer_info='', note='' "
            f"WHERE platform=? AND chat_id=? AND status IN ({marks}) AND {self._PII_PRESENT}",
            (platform, str(chat_id), *self._CLOSED),
        )
        self._purge_receipts(conn, ids)
        conn.commit()
        self._anonymize_invoices(ids)
        return cur.rowcount

    def set_reference(self, order_id: int, reference: str) -> bool:
        """شماره پیگیری/۴ رقم آخرِ کارتِ واریز (متنِ مشتری؛ کوتاه و بدونِ کاراکترِ کنترلی) روی سفارشِ در انتظار/پرداخت‌شده."""
        clean = "".join(ch for ch in (reference or "") if ch >= " ").strip()[:100]
        if not clean:
            return False
        conn = self._connection()
        cur = conn.execute(
            "UPDATE orders SET payment_reference=?, updated_at=datetime('now') WHERE id=? AND status IN (?, ?, ?)",
            (clean, order_id, STATUS_PENDING_PAYMENT, STATUS_PAID, STATUS_EXPIRED),
        )
        conn.commit()
        return cur.rowcount == 1

    def add_receipt(
        self,
        order_id: int,
        kind: str = "text",
        body: str = "",
        file_path: str = "",
        amount_irr: int = 0,
        trace_code: str = "",
        card_last4: str = "",
        match_state: str = "none",
    ) -> Optional[int]:
        """رسیدِ کارت‌به‌کارت را ثبت می‌کند (متن یا عکسِ دانلودشده).

        تأییدِ پرداخت این‌جا انجام نمی‌شه — فقط «چی فرستاده» ثبت می‌شه تا مالک/مدیر ببینه.
        ``match_state`` نظرِ خودکارِ برنامه دربارهٔ مبلغ است: ``amount_ok`` (می‌خونه)،
        ``amount_mismatch`` (نمی‌خونه) یا ``none`` (مبلغی در رسید نبود)."""
        kind = kind if kind in ("text", "image") else "text"
        clean_body = "".join(ch for ch in (body or "") if ch >= " " or ch in "\n\t")[:2000]
        if kind == "text" and not clean_body.strip():
            return None
        if kind == "image" and not file_path:
            return None
        conn = self._connection()
        cur = conn.execute(
            """
            INSERT INTO payment_receipts (order_id, kind, body, file_path, amount_irr, trace_code, card_last4, match_state)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (order_id, kind, clean_body, file_path, int(amount_irr or 0), (trace_code or "")[:64], (card_last4 or "")[:8], match_state),
        )
        conn.commit()
        return int(cur.lastrowid)

    def manual_confirmations_since(self, hours: int = 24) -> list:
        """E1: سفارش‌هایِ کارت‌به‌کارتی که **آدم** (مالک/برنامه/مدیر؛ نه ``auto``) در ``hours`` ساعتِ اخیر تأیید کرده؛
        هر ردیف: id، total_irr، confirmed_by، match_state و مبلغِ آخرین رسید. زمان از ``updated_at`` (آخرین تغییرِ وضعیت) می‌آید."""
        conn = self._connection()
        rows = conn.execute(
            "SELECT o.id AS id, o.total_irr AS total_irr, o.confirmed_by AS confirmed_by, "
            "COALESCE((SELECT r.match_state FROM payment_receipts r WHERE r.order_id=o.id ORDER BY r.id DESC LIMIT 1), 'none') AS match_state, "
            "COALESCE((SELECT r.amount_irr FROM payment_receipts r WHERE r.order_id=o.id ORDER BY r.id DESC LIMIT 1), 0) AS receipt_amount "
            "FROM orders o WHERE o.status IN (?, ?) AND o.payment_method = ? AND o.confirmed_by NOT IN ('', 'auto') "
            "AND o.updated_at >= datetime('now', ?) ORDER BY o.id",
            (STATUS_CONFIRMED, STATUS_CLOSED, METHOD_CARD_TO_CARD, f"-{int(hours)} hour"),
        ).fetchall()
        return [dict(r) for r in rows]

    def receipts_for(self, order_id: int, limit: int = 10) -> list:
        """رسیدهایِ یک سفارش، از تازه به قدیم (برای صفحه‌ی سفارش‌ها و پیامِ مالک)."""
        conn = self._connection()
        rows = conn.execute(
            "SELECT * FROM payment_receipts WHERE order_id=? ORDER BY id DESC LIMIT ?", (order_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]

    def receipts_needing_attention(self, limit: int = 50) -> list:
        """رسیدهایِ سفارش‌هایی که هنوز تأییدِ دستی شدن (وضعیت «پرداخت‌شده») — صفِ «برو چک کن»."""
        conn = self._connection()
        rows = conn.execute(
            """
            SELECT r.id AS receipt_id, r.order_id, r.kind, r.body, r.file_path, r.amount_irr,
                   r.trace_code, r.card_last4, r.match_state, r.created_at,
                   o.platform, o.chat_id, o.total_irr, o.customer_name
            FROM payment_receipts r JOIN orders o ON o.id = r.order_id
            WHERE o.status = ? ORDER BY r.id DESC LIMIT ?
            """,
            (STATUS_PAID, limit),
        )
        return [dict(r) for r in rows]

    def claim_payment_charge(self, charge_id: str, order_id: int, method: str = "") -> bool:
        """شناسهٔ تراکنش را به نامِ این سفارش ثبت می‌کند. ``False`` یعنی قبلاً پرداخته شده.

        کلیدِ اصلیِ جدول، خودِ SQLite است: دو درخواستِ هم‌زمان با یک شناسه، فقط یکی را
        برنده می‌شوند — پس پرداختِ دوباره‌ی همان تراکنش (یا تقلبِ «یک رسید، دو سفارش»)
        در سطحِ دیتابیس رد می‌شود، نه در حافظه‌ی یک پردازش."""
        clean = (charge_id or "").strip()[:120]
        if not clean:
            return False
        conn = self._connection()
        try:
            conn.execute(
                "INSERT INTO payment_charges (charge_id, order_id, method) VALUES (?, ?, ?)",
                (clean, int(order_id), method[:32]),
            )
        except sqlite3.IntegrityError:
            conn.rollback()
            return False
        conn.commit()
        return True

    def charge_owner(self, charge_id: str) -> Optional[int]:
        clean = (charge_id or "").strip()[:120]
        if not clean:
            return None
        row = self._connection().execute(
            "SELECT order_id FROM payment_charges WHERE charge_id=?", (clean,)
        ).fetchone()
        return int(row["order_id"]) if row else None

    def find_paid_by_reference(self, reference: str) -> Optional[int]:
        """شمارهٔ سفارشی که همین شناسهٔ تراکنش را پرداخت کرده (جلوگیری از «یک رسید، دو سفارش»)."""
        clean = (reference or "").strip()
        if not clean:
            return None
        conn = self._connection()
        row = conn.execute(
            "SELECT id FROM orders WHERE payment_reference=? AND status IN (?, ?) LIMIT 1",
            (clean, STATUS_PAID, STATUS_CONFIRMED),
        ).fetchone()
        return int(row["id"]) if row else None

    def update_customer(self, order_id: int, name: str = "", phone: str = "", address: str = "", note: str = "") -> None:
        """مشخصاتِ تحویل (هر چی خالی نباشه جایگزین می‌شه). روی هر وضعیتی جز
        لغو/رد/منقضی مجازه — مثلاً مشتری بعد از پرداخت آدرسش رو کامل می‌کنه."""
        order = self.get(order_id)
        if order is None:
            raise OrderError("این سفارش دیگه وجود نداره.")
        if order.status in (STATUS_CANCELLED, STATUS_REJECTED, STATUS_EXPIRED):
            raise OrderError("این سفارش بسته شده و مشخصاتش قابل‌تغییر نیست.")
        fields = {"customer_name": name, "customer_phone": phone, "customer_address": address, "note": note}
        fields = {k: v.strip() for k, v in fields.items() if v and v.strip()}
        if not fields:
            return
        conn = self._connection()
        set_clause = ", ".join(f"{k}=?" for k in fields)
        conn.execute(
            f"UPDATE orders SET {set_clause}, updated_at=datetime('now') WHERE id=?", (*fields.values(), order_id)
        )
        conn.commit()

    def expire_stale(self, now: Optional[float] = None) -> list:
        """همه‌ی سفارش‌های pending_payment که مهلتشون تموم شده رو «منقضی» می‌کنه
        (رزروشون آزاد می‌شه) و لیستشون رو برمی‌گردونه تا مشتری مطلع بشه. امنِ
        صدازدنِ مکرر و از چند ترد."""
        now = time.time() if now is None else now
        rows = self._connection().execute(
            "SELECT id FROM orders WHERE status=? AND expires_ts > 0 AND expires_ts <= ?",
            (STATUS_PENDING_PAYMENT, now),
        ).fetchall()
        expired = []
        for r in rows:
            try:
                self._transition(r["id"], STATUS_EXPIRED)
            except OrderError:
                continue  # هم‌زمان پرداخت/لغو شده
            order = self.get(r["id"])
            if order is not None:
                expired.append(order)
        return expired

    def recent_activity(self, platform: str, chat_id: str, now: Optional[float] = None) -> tuple:
        """(تعداد سفارش ساخته‌شده در ۱ ساعتِ اخیر، تعداد سفارشِ بدونِ پرداختِ منقضی‌شده در ۲۴ ساعتِ
        اخیر) برای این مشتری — پایه‌ی محدودیتِ «احتکارِ موجودی» (ساختنِ پیاپیِ سفارش برای
        بلوکه‌کردنِ موجودی بدونِ هیچ قصدِ خرید)."""
        now = time.time() if now is None else now
        conn = self._connection()
        hour = conn.execute(
            "SELECT COUNT(*) AS n FROM orders WHERE platform=? AND chat_id=? AND created_at >= datetime(?, 'unixepoch')",
            (platform, chat_id, now - 3600),
        ).fetchone()["n"]
        day = conn.execute(
            """SELECT COUNT(*) AS n FROM orders WHERE platform=? AND chat_id=? AND status='expired'
               AND payment_reference='' AND created_at >= datetime(?, 'unixepoch')""",
            (platform, chat_id, now - 86400),
        ).fetchone()["n"]
        return int(hour), int(day)

    def active_for_chat(self, platform: str, chat_id: str, now: Optional[float] = None) -> list:
        """سفارش‌های «زنده»‌ی این مشتری: pending با مهلتِ باقی‌مانده + paid."""
        now = time.time() if now is None else now
        return [
            o
            for o in self.list_for_chat(platform, chat_id)
            if o.status == STATUS_PAID
            or (o.status == STATUS_PENDING_PAYMENT and (o.expires_ts == 0 or o.expires_ts > now))
        ]

    def pending_gateway_orders(self, method: str, grace_seconds: int = 3600, now: Optional[float] = None) -> list:
        """سفارش‌های درگاهیِ هنوز-پرداخت‌نشده که باید استعلام بشن: pending، و حتی اگه
        تازه منقضی یا **لغو** شده، تا ``grace_seconds`` — مشتری ممکنه دقیقه‌ی آخر (یا بعد از
        لغو، با لینکی که هنوز دستشه) پرداخت کرده باشه و پولِ واقعی نباید گم بشه."""
        now = time.time() if now is None else now
        rows = self._connection().execute(
            """
            SELECT id FROM orders
            WHERE payment_method=? AND gateway_ref != ''
              AND status IN ('pending_payment', 'expired', 'cancelled')
              AND (expires_ts = 0 OR expires_ts > ?)
            ORDER BY id
            """,
            (method, now - grace_seconds),
        ).fetchall()
        return [self.get(r["id"]) for r in rows]

    def confirm(self, order_id: int, by: str = "") -> None:
        """تایید صاحب فروشگاه — تنها جایی که موجودی واقعاً کم می‌شه. اگه موجودیِ هر قلم
        کافی نباشه، کل تایید لغو می‌شه (هیچ موجودی‌ای کم نمی‌شه، وضعیت به «پرداخت‌شده»
        برمی‌گرده) و خطا می‌ده — نه نصفه‌کاره.

        ``by``: چه کسی تأیید کرد (N11: ``owner``/``app``/``auto``/``manager:<پلتفرم>:<id>``) — **در همان ادعای اتمیکِ وضعیت**
        ثبت می‌شه؛ پس وضعیتِ «تأییدشده» بدونِ ثبتِ تأییدکننده دیده نمی‌شه (قبلاً یک پنجره‌ی کوتاه/کرشِ وسطی این را خالی می‌گذاشت).

        **اتمیک و امن در برابر تاییدِ هم‌زمان:** اول سفارش با یه ``UPDATE ... WHERE
        status='paid'`` «ادعا» می‌شه؛ فقط یکی از چند تاییدِ هم‌زمان (دابل‌کلیک، تایید
        خودکار + تایید دستی، فرمانِ مالک) برنده‌ست و بقیه خطا می‌گیرن *قبل از* اینکه به
        موجودی دست بزنن."""
        order = self.get(order_id)
        if order is None:
            raise OrderError("این سفارش دیگه وجود نداره.")
        if order.status != STATUS_PAID:
            raise OrderError(f"فقط سفارش «پرداخت‌شده» قابل تاییده (وضعیت فعلی: {order.status}).")
        conn = self._connection()
        # (الف) ادعای اتمیکِ وضعیت — فقط یکی از چند تاییدِ هم‌زمان برنده‌ست
        claim = conn.execute(
            "UPDATE orders SET status=?, inventory_applied=0, confirmed_by=CASE WHEN ?<>'' THEN ? ELSE confirmed_by END, "
            "updated_at=datetime('now') WHERE id=? AND status=?",
            (STATUS_CONFIRMED, str(by)[:96], str(by)[:96], order_id, STATUS_PAID),
        )
        conn.commit()
        if claim.rowcount != 1:
            raise OrderError("این سفارش همین الان توسط کسِ دیگه‌ای تایید یا تغییر داده شد.")
        # (ب) موجودی + دفتر (ledger) در *یک* تراکنشِ products.db — دوبار اعمال نمی‌شه (یکتا به ازای سفارش)
        try:
            self._products.apply_order_stock(order_id, self._stock_lines(order))
        except ProductError as exc:
            self._revert_to_paid(order_id)  # جبران: هیچ موجودی‌ای کم نشده (rollback)
            raise OrderError(str(exc)) from exc
        # (پ) علامت‌گذاریِ پایانِ saga. اگه اینجا کرش شه، recover_inventory() (ledger) کار رو کامل می‌کنه
        self._mark_inventory_applied(order_id)
        self._notify_confirmed(order_id)

    def add_confirm_listener(self, fn) -> None:
        """N19: ``fn(order)`` بعد از تاییدِ کاملِ سفارش (خارج از ساگا). ترمیمِ شکست‌ها با ``finance.post_missing`` است."""
        self._confirm_listeners.append(fn)

    def add_anonymize_listener(self, fn) -> None:
        self._anonymize_listeners.append(fn)

    def _notify_confirmed(self, order_id: int) -> None:
        if not self._confirm_listeners:
            return
        order = self.get(order_id)
        if order is None:
            return
        for fn in list(self._confirm_listeners):
            try:
                fn(order)
            except Exception:  # noqa: BLE001 — دفتر/فاکتور نباید تاییدِ انجام‌شده را خراب کنه
                logger.exception("شنونده‌ی تاییدِ سفارش %s", order_id)

    def _anonymize_invoices(self, order_ids: list) -> None:
        if not order_ids:
            return
        numbers = invoices.InvoiceStore(self).anonymize_orders(order_ids)
        for fn in list(self._anonymize_listeners):
            try:
                fn(numbers)
            except Exception:  # noqa: BLE001
                logger.exception("حذفِ PDFِ فاکتورهای ناشناس‌شده")

    @staticmethod
    def _stock_lines(order: Order) -> list:
        return [(i.product_id, i.quantity) for i in order.items if i.product_id is not None]

    def _mark_inventory_applied(self, order_id: int) -> None:
        conn = self._connection()
        conn.execute("UPDATE orders SET inventory_applied=1, updated_at=datetime('now') WHERE id=?", (order_id,))
        conn.commit()

    def _revert_to_paid(self, order_id: int) -> bool:
        conn = self._connection()
        cur = conn.execute(
            "UPDATE orders SET status=?, updated_at=datetime('now') WHERE id=? AND status=? AND inventory_applied=0",
            (STATUS_PAID, order_id, STATUS_CONFIRMED),
        )
        conn.commit()
        return cur.rowcount == 1

    def recover_inventory(self, min_age_seconds: int = 0) -> list:
        """سفارش‌های ``confirmed`` که saga‌شون وسطِ راه قطع شده (کرش بینِ تایید و اعمالِ موجودی) رو کامل
        می‌کنه — idempotent (دفترِ ledger). هنگامِ شروعِ برنامه و در حلقه‌ی نگهداری صدا زده می‌شه.
        ``[(order_id, outcome, detail)]`` برمی‌گردونه؛ ``outcome``: ``recovered`` | ``already`` |
        ``insufficient`` (موجودی کافی نبود → سفارش به «پرداخت‌شده» برگشت؛ مالک باید تصمیم بگیره)."""
        conn = self._connection()
        rows = conn.execute(
            "SELECT id FROM orders WHERE status=? AND inventory_applied=0 "
            "AND CAST(strftime('%s', updated_at) AS INTEGER) <= CAST(strftime('%s','now') AS INTEGER) - ? ORDER BY id",
            (STATUS_CONFIRMED, int(min_age_seconds)),
        ).fetchall()
        results: list = []
        for r in rows:
            order = self.get(r["id"])
            if order is None or order.status != STATUS_CONFIRMED or order.inventory_applied:
                continue
            try:
                applied = self._products.apply_order_stock(order.id, self._stock_lines(order))
            except ProductError as exc:
                if self._revert_to_paid(order.id):
                    results.append((order.id, "insufficient", str(exc)))
                continue
            self._mark_inventory_applied(order.id)
            self._notify_confirmed(order.id)
            results.append((order.id, "recovered" if applied else "already", ""))
        return results

    def count_by_status(self, status: str) -> int:
        """تعدادِ سفارش‌های یه وضعیت (مثلاً ``paid`` = منتظرِ تاییدِ مالک) — برای نشانگرِ «نیاز به توجه»."""
        row = self._connection().execute("SELECT COUNT(*) AS n FROM orders WHERE status=?", (status,)).fetchone()
        return int(row["n"])

    def update_customer_info(self, order_id: int, info: dict) -> None:
        """پاسخ‌های چک‌اوت رو با اطلاعاتِ قبلی ادغام می‌کنه (روی سفارش‌های بسته مجاز نیست)."""
        order = self.get(order_id)
        if order is None:
            raise OrderError("این سفارش دیگه وجود نداره.")
        if order.status in (STATUS_CANCELLED, STATUS_REJECTED, STATUS_EXPIRED):
            raise OrderError("این سفارش بسته شده و مشخصاتش قابل‌تغییر نیست.")
        merged = {**order.customer_info, **info}
        conn = self._connection()
        conn.execute(
            "UPDATE orders SET customer_info=?, updated_at=datetime('now') WHERE id=?",
            (json.dumps(merged, ensure_ascii=False), order_id),
        )
        conn.commit()

    def reject(self, order_id: int) -> None:
        self._transition(order_id, STATUS_REJECTED)

    def cancel(self, order_id: int) -> None:
        self._transition(order_id, STATUS_CANCELLED)


def build_order_summary_text(order: Order) -> str:
    """متن فارسیِ خلاصه‌ی سفارش — هم توی پیام تاییدِ خودکار به مشتری استفاده
    می‌شه، هم می‌شه برای نمایش/کپی جای دیگه به کار برد."""
    lines = [t("order.head", order_id=order.id)]
    for item in order.items:
        lines.append(t("order.item", name=item.product_name, qty=item.quantity, amount=f"{item.subtotal_irr:,}"))
    if order.discount_irr > 0:
        lines.append(t("order.subtotal", amount=f"{order.subtotal_irr:,}"))
        lines.append(t("order.discount", amount=f"{order.discount_irr:,}"))
    lines.append(t("order.total", amount=f"{order.total_irr:,}"))
    return "\n".join(lines)


def build_order_rejected_text(order: Order) -> str:
    """پیامِ خودکار وقتی صاحب فروشگاه سفارشِ *پرداخت‌شده* رو رد می‌کنه. مشتری پول داده؛ بی‌خبر
    گذاشتنش بدترین حالته، پس حتماً می‌فهمه چی شده و تکلیفِ پولش چیه."""
    return (
        t("order.rejected_head", order_id=order.id) + "\n\n" + build_order_summary_text(order) + "\n\n" + t("order.rejected_tail")
    )


def build_order_confirmed_text(order: Order) -> str:
    """پیامی که بعد از تاییدِ صاحب فروشگاه خودکار برای مشتری فرستاده می‌شه —
    صرف‌نظر از روش پرداخت (کارت‌به‌کارت یا بله‌پی)، چون این لحظه (تاییدِ
    دستی) همیشه یکیه."""
    return t("order.confirmed_head") + "\n\n" + build_order_summary_text(order) + "\n\n" + t("order.confirmed_tail")


def build_order_fulfillment_text(order: Order) -> str:
    """پیامِ وضعیتِ ارسال برای مشتری: آماده‌سازی، ارسال شد (با کد رهگیری) یا تحویل شد.
    فقط وقتی ``settings.notify_on_fulfillment`` روشن است فرستاده می‌شود."""
    if order.fulfillment == FULFILL_SHIPPED:
        text = t("order.shipped_head", order_id=order.id)
        if order.tracking_code:
            text += "\n" + t("order.shipped_tracking", code=order.tracking_code)
        return text
    if order.fulfillment == FULFILL_PREPARING:
        return t("order.preparing_head", order_id=order.id)
    if order.fulfillment == FULFILL_DELIVERED:
        return t("order.delivered_head", order_id=order.id)
    return build_order_summary_text(order)


def build_order_shipped_text(order: Order) -> str:
    """همان پیامِ وضعیت (نامِ قدیمی)."""
    return build_order_fulfillment_text(order)
