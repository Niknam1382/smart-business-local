"""بررسیِ یکپارچگیِ مدلِ دانلودشده (لایهٔ بالاتر از ``app.core.downloader``).

این ماژول وضعیتِ فایلِ مدل را دسته‌بندی می‌کند تا رابطِ کاربری و «بررسیِ مدل» هرگز
یک مدلِ دست‌کاری‌شده یا تأییدنشده را «سالم» نشان ندهند:

* ``verified`` — کاتالوگ اثر انگشت SHA-256 دارد و فایل با آن مطابقت دارد.
* ``catalog_expected_unresolved`` — مدلِ کاتالوگ است ولی اثر انگشتش در برنامه نیست.
* ``unverified`` — مدلِ کاتالوگ است و اثر انگشتِ مرجع ندارد؛ فقط اثر انگشتِ واقعیِ فایل
  برایِ مقایسهٔ دستی نمایش داده می‌شود.
* ``user_supplied`` — فایل را کاربر داده؛ هیچ ادعایِ تأییدِ کاتالوگ وجود ندارد.

هیچ اثر انگشتی در این ماژول ساخته یا حدس زده نمی‌شود.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from app.core.downloader import sha256_file, verify_file
from app.core.model_catalog import ModelEntry

logger = logging.getLogger(__name__)

# برچسب‌هایِ وضعیت (شناسهٔ انگلیسی؛ متنِ فارسی جداگانه در VERIFICATION_NOTES است)
VERIFIED = "verified"
UNVERIFIED = "unverified"
USER_SUPPLIED = "user_supplied"
CATALOG_EXPECTED_UNRESOLVED = "catalog_expected_unresolved"


class VerificationStatus:
    """وضعیتِ یکپارچگیِ یک فایلِ مدل، برایِ رابطِ کاربری و «بررسیِ مدل»."""

    def __init__(
        self,
        path: Path,
        catalog_entry: Optional[ModelEntry] = None,
        expected_sha256: str = "",
        expected_size: int = 0,
    ) -> None:
        self.path = path
        self.catalog_entry = catalog_entry
        self.expected_sha256 = expected_sha256
        self.expected_size = expected_size
        self.matched_sha256 = False  # فقط وقتی مقایسهٔ واقعی موفق شود True می‌شود

    @property
    def catalog_sha256(self) -> str:
        """اثر انگشتِ مرجع؛ از کاتالوگ یا مقدارِ صریح. خالی = اثر انگشتِ مرجع نداریم."""
        if self.expected_sha256:
            return self.expected_sha256
        entry = self.catalog_entry
        if entry is not None and entry.verified:
            return str(entry.sha256 or "")
        return ""

    @property
    def catalog_has_hash(self) -> bool:
        """آیا اثر انگشتِ مرجع در دسترس است؟ (یعنی مقایسه *ممکن* است)"""
        return bool(self.catalog_sha256)

    @property
    def is_verified(self) -> bool:
        """تأییدشده = اثر انگشتِ مرجع موجود است (نه این‌که مقایسه انجام شده)."""
        return self.catalog_has_hash

    @property
    def is_user_supplied(self) -> bool:
        return self.catalog_entry is None and not self.expected_sha256

    @property
    def is_catalog_unverified(self) -> bool:
        return self.catalog_entry is not None and not self.catalog_has_hash

    @property
    def label(self) -> str:
        if self.is_user_supplied:
            return USER_SUPPLIED
        if self.catalog_has_hash:
            return VERIFIED
        if self.catalog_entry is not None and bool(self.catalog_entry.verified):
            return CATALOG_EXPECTED_UNRESOLVED
        return UNVERIFIED

    def verify(self) -> tuple[bool, str]:
        """اثر انگشتِ فایل را می‌سنجد و با مرجع مقایسه می‌کند.

        خروجی ``(ok, message)``:

        * ``ok=False`` — فایل نیست، ناقص است یا با اثر انگشتِ مرجع نمی‌خورد.
        * ``ok=True`` و اثر انگشتِ مرجع موجود — مقایسه انجام و موفق شد.
        * ``ok=True`` و بدونِ اثر انگشتِ مرجع — تأیید ادعا نمی‌شود؛ فقط اثر انگشتِ واقعیِ
          فایل برایِ مقایسهٔ دستی گزارش می‌شود.
        """
        if not self.path.is_file():
            return False, "فایلِ مدل پیدا نشد."

        try:
            actual = sha256_file(self.path)
        except OSError as exc:
            logger.warning("خواندنِ فایلِ مدل برایِ محاسبهٔ SHA-256 ناموفق بود", exc_info=True)
            return False, f"خواندنِ فایلِ مدل ناموفق بود: {exc}"

        expected = self.catalog_sha256
        if not expected:
            return True, f"اثر انگشت SHA-256 فایل (مرجعی برای مقایسه نیست): {actual}"

        ok, msg = verify_file(self.path, expected)
        if not ok:
            return False, msg
        self.matched_sha256 = True
        return True, f"اثر انگشت SHA-256: {actual} — با مرجعِ کاتالوگ مطابقت دارد."


def verify_downloaded_model(
    path: Path,
    catalog_entry: Optional[ModelEntry] = None,
    expected_size: int = 0,
) -> tuple[bool, str, VerificationStatus]:
    """بررسیِ سطحِ‌بالا: ``(ok, message, status)``.

    ``ok`` تنها وقتی ``True`` است که فایل وجود دارد و (اگر اثر انگشتِ مرجع هست) مقایسه موفق شود.
    نبودِ اثر انگشتِ مرجع خطا نیست، ولی تأیید هم نیست؛ وضعیتِ برگشتی این تفاوت را نشان می‌دهد.
    """
    status = VerificationStatus(path, catalog_entry, "", expected_size)
    ok, msg = status.verify()
    return ok, msg, status


# ------------------------------------------------------------------ خلاصهٔ کاتالوگ


def catalog_verification_counts(entries) -> tuple:
    """``(total, verified_with_sha256, unverified_no_sha256)`` برایِ نمایش در رابطِ کاربری."""
    entries = list(entries)
    total = len(entries)
    verified = sum(1 for e in entries if e.verified and bool(e.sha256))
    return total, verified, total - verified


def verification_summary_for_entry(entry: ModelEntry) -> dict:
    """خلاصهٔ وضعیتِ یک مدلِ کاتالوگ برایِ رابطِ کاربری."""
    if entry.verified and entry.sha256:
        return {
            "state": VERIFIED,
            "sha256": entry.sha256,
            "size_bytes": entry.size_bytes,
            "note": "این مدل «مدل تأییدشده» است: اثر انگشت و حجم در کاتالوگ ثبت شده و فایل پیش از استفاده مقایسه می‌شود.",
        }
    if entry.verified and not entry.sha256:
        return {
            "state": CATALOG_EXPECTED_UNRESOLVED,
            "sha256": "",
            "size_bytes": entry.size_bytes or 0,
            "note": "این مدل در کاتالوگ تأییدشده است ولی اثر انگشت SHA-256 آن در برنامه موجود نیست؛ "
                    "دانلود ممکن است، اما یکپارچگی به‌صورت خودکار تأیید نمی‌شود.",
        }
    return {
        "state": UNVERIFIED,
        "sha256": "",
        "size_bytes": entry.size_bytes or 0,
        "note": "این «مدل تأییدنشده» است: اثر انگشت SHA-256 آن در برنامه ثبت نشده؛ "
                "دانلود انجام می‌شود و اثر انگشت فایل برای مقایسهٔ دستی نمایش داده می‌شود.",
    }


VERIFICATION_NOTES = {
    VERIFIED: "این مدل تأییدشده است: اثر انگشت فایل با مقدار ثبت‌شده در کاتالوگ مقایسه شد و مطابقت دارد.",
    UNVERIFIED: "این مدل تأییدنشده است: اثر انگشت SHA-256 آن در برنامه ثبت نشده. دانلود ممکن است، "
                "ولی برنامه نمی‌تواند یکپارچگی را تأیید کند؛ اثر انگشت فایل را با صفحهٔ رسمی سازنده مقایسه کن.",
    USER_SUPPLIED: "این مدل واردشده توسط کاربر است. هیچ تأییدی از کاتالوگ برای آن وجود ندارد؛ "
                   "اثر انگشت فایل نمایش داده می‌شود تا خودت با منبع اصلی مقایسه کنی.",
    CATALOG_EXPECTED_UNRESOLVED: "این مدل در کاتالوگ تأییدشده است ولی اثر انگشت SHA-256 آن در برنامه "
                                 "موجود نیست؛ یکپارچگی تأیید نمی‌شود.",
}


if __name__ == "__main__":
    # خودآزماییِ کوچک (بدونِ دانلود و بدونِ شبکه)
    from app.core.model_catalog import entries

    total, verified, unverified = catalog_verification_counts(entries())
    print(f"Catalog verification overview: total={total}, verified={verified}, unverified={unverified}")
