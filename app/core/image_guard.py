"""بررسیِ فایلِ رسیدِ مشتری پیش از نگه‌داشتن و نمایش (D5، ۱.۲.۳).

پسوندِ فایل را مشتری تعیین می‌کند؛ پس **محتوا** را می‌سنجیم: امضایِ فایل (magic bytes) باید با پسوند بخواند و ابعادِ تصویر
(از سرِ فایل، بدونِ رمزگشاییِ کامل) نباید غول‌آسا باشد، چون نمایشِ یک PNGِ ۳۰۰۰۰×۳۰۰۰۰ حافظه‌یِ رابط را می‌بلعد.
هیچ کتابخانه‌یِ تصویری لازم نیست؛ فقط ۶۴ کیلوبایتِ اولِ فایل خوانده می‌شود. هرگز استثنا نمی‌دهد.
"""

from __future__ import annotations

import logging
import struct
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

MAX_PIXELS = 50_000_000  # ≈ ۷۰۰۰×۷۰۰۰؛ عکسِ دوربینِ گوشی (۱۲ تا ۱۰۸ مگاپیکسل) معمولاً پیش از ارسال کوچک می‌شود
HEAD_BYTES = 64 * 1024
_EXT_KIND = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp", ".pdf": "pdf"}


def sniff(head: bytes) -> str:
    """نوعِ واقعیِ فایل از امضا: jpeg | png | webp | pdf | ''."""
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head.startswith(b"%PDF-"):
        return "pdf"
    return ""


def _png_size(head: bytes) -> Optional[tuple]:
    if len(head) >= 24 and head[12:16] == b"IHDR":
        return struct.unpack(">II", head[16:24])
    return None


def _jpeg_size(head: bytes) -> Optional[tuple]:
    pos = 2
    size = len(head)
    while pos + 9 < size:
        if head[pos] != 0xFF:
            pos += 1
            continue
        marker = head[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if marker == 0xFF:
            pos += 1
            continue
        length = struct.unpack(">H", head[pos + 2 : pos + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            height, width = struct.unpack(">HH", head[pos + 5 : pos + 9])
            return width, height
        if length < 2:
            return None
        pos += 2 + length
    return None


def _webp_size(head: bytes) -> Optional[tuple]:
    chunk = head[12:16]
    if chunk == b"VP8X" and len(head) >= 30:
        return int.from_bytes(head[24:27], "little") + 1, int.from_bytes(head[27:30], "little") + 1
    if chunk == b"VP8 " and len(head) >= 30:
        return struct.unpack("<HH", head[26:30])[0] & 0x3FFF, struct.unpack("<HH", head[26:30])[1] & 0x3FFF
    if chunk == b"VP8L" and len(head) >= 25:
        bits = int.from_bytes(head[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    return None


def dimensions(head: bytes, kind: str) -> Optional[tuple]:
    try:
        return {"png": _png_size, "jpeg": _jpeg_size, "webp": _webp_size}.get(kind, lambda _h: None)(head)
    except (struct.error, IndexError, ValueError):
        logger.debug("خواندنِ ابعادِ تصویر ممکن نشد", exc_info=True)
        return None


def check_receipt_file(path, ext: str = "") -> tuple:
    """``(درست؟، دلیلِ ردّ)``. پسوند باید با محتوا بخواند و تصویر نباید بیش از ``MAX_PIXELS`` پیکسل باشد."""
    try:
        target = Path(path)
        expected = _EXT_KIND.get((ext or target.suffix).lower(), "")
        with open(target, "rb") as handle:
            head = handle.read(HEAD_BYTES)
        actual = sniff(head)
        if not actual:
            return False, "محتوایِ فایل تصویر یا PDF نیست"
        if expected and actual != expected:
            return False, "پسوندِ فایل با محتوایش نمی‌خواند"
        if actual != "pdf":
            size = dimensions(head, actual)
            if size is None:
                return False, "ابعادِ تصویر خوانده نشد"
            width, height = size
            if width <= 0 or height <= 0 or width * height > MAX_PIXELS:
                return False, f"تصویر بیش از حد بزرگ است ({width}×{height})"
        return True, ""
    except Exception:  # noqa: BLE001 — بررسی فقط محافظ است؛ خطا یعنی «نامعتبر»
        logger.debug("بررسیِ فایلِ رسید با خطا تمام شد", exc_info=True)
        return False, "فایل خوانده نشد"
