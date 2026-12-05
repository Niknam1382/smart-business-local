"""خواننده‌یِ کوچکِ سرِ فایلِ GGUF (B3، ۱.۲.۳): فقط اندازه‌یِ مدل را از kv-metadata می‌خواند.

``general.parameter_count`` (عدد) و ``general.size_label`` (مثلِ «0.6B» یا «494M»). هرگز استثنا نمی‌اندازد؛ اگر فایل خراب،
کوتاه، نسخه‌یِ ناشناخته یا بدونِ این کلیدها بود ``None`` برمی‌گرداند تا کدِ بالا به حدسِ «حجمِ فایل» برگردد.

قالب (little-endian): ``GGUF`` | نسخه uint32 (۲ یا ۳) | تعدادِ تنسور uint64 | تعدادِ kv uint64 | kvها
(نام: uint64 طول + بایت‌ها، نوع uint32، مقدار). آرایه‌ها و رشته‌هایِ درشت را رد می‌کنیم و از نشانه‌یِ ``tokenizer.`` به بعد نمی‌خوانیم.
"""

from __future__ import annotations

import logging
import re
import struct
from pathlib import Path
from typing import BinaryIO, Optional

logger = logging.getLogger("app.gguf_meta")

SUPPORTED_VERSIONS = (2, 3)
MAX_KV = 4096  # سقفِ تعدادِ kv که می‌خوانیم
MAX_STRING = 1 << 20  # رشته‌یِ بلندتر از ۱ مگابایت = خراب
MAX_SKIP_STEPS = 200_000  # سقفِ گام برایِ رد کردنِ آرایه‌یِ رشته‌ای
WANTED = ("general.parameter_count", "general.size_label")

# نوع ← (قالبِ struct، اندازه)
_SCALARS = {0: ("<B", 1), 1: ("<b", 1), 2: ("<H", 2), 3: ("<h", 2), 4: ("<I", 4), 5: ("<i", 4), 6: ("<f", 4), 7: ("<?", 1), 10: ("<Q", 8), 11: ("<q", 8), 12: ("<d", 8)}
_STRING, _ARRAY = 8, 9


class _Bad(Exception):
    """فایلِ GGUF خراب یا ناشناخته (فقط داخلِ همین ماژول)."""


def _read(fh: BinaryIO, size: int) -> bytes:
    data = fh.read(size)
    if len(data) != size:
        raise _Bad("فایل کوتاه است")
    return data


def _u32(fh: BinaryIO) -> int:
    return struct.unpack("<I", _read(fh, 4))[0]


def _u64(fh: BinaryIO) -> int:
    return struct.unpack("<Q", _read(fh, 8))[0]


def _string(fh: BinaryIO) -> str:
    length = _u64(fh)
    if length > MAX_STRING:
        raise _Bad("رشته‌یِ بیش‌ازحد بلند")
    return _read(fh, length).decode("utf-8", errors="replace")


def _skip_string(fh: BinaryIO) -> None:
    length = _u64(fh)
    if length > MAX_STRING:
        raise _Bad("رشته‌یِ بیش‌ازحد بلند")
    fh.seek(length, 1)


def _value(fh: BinaryIO, kind: int, *, keep: bool):
    """مقدار را می‌خواند؛ اگر ``keep`` نباشد (آرایه‌یِ بزرگ و …) فقط رد می‌کند و ``None`` می‌دهد."""
    if kind in _SCALARS:
        fmt, size = _SCALARS[kind]
        return struct.unpack(fmt, _read(fh, size))[0]
    if kind == _STRING:
        return _string(fh) if keep else _skip_string(fh)
    if kind == _ARRAY:
        inner = _u32(fh)
        count = _u64(fh)
        if inner in _SCALARS:
            fh.seek(_SCALARS[inner][1] * count, 1)
        elif inner == _STRING:
            if count > MAX_SKIP_STEPS:
                raise _Bad("آرایه‌یِ رشته‌ایِ بسیار بزرگ")
            for _ in range(count):
                _skip_string(fh)
        else:
            raise _Bad("نوعِ آرایه ناشناخته")
        return None
    raise _Bad(f"نوعِ مقدارِ ناشناخته: {kind}")


def read_metadata(path) -> Optional[dict]:
    """``{"version": n, "kv": {نام: مقدار}}`` (فقط کلیدهایِ ``general.*``) یا ``None``."""
    try:
        with open(path, "rb") as fh:
            if _read(fh, 4) != b"GGUF":
                return None
            version = _u32(fh)
            if version not in SUPPORTED_VERSIONS:
                return None
            _u64(fh)  # تعدادِ تنسورها
            kv_count = min(_u64(fh), MAX_KV)
            found: dict = {}
            for _ in range(kv_count):
                key = _string(fh)
                if key.startswith("tokenizer."):
                    break  # general.* همیشه پیش از آن است
                kind = _u32(fh)
                value = _value(fh, kind, keep=key.startswith("general."))
                if key in WANTED and value is not None:
                    found[key] = value
                if all(name in found for name in WANTED):
                    break
            return {"version": version, "kv": found}
    except (OSError, _Bad, struct.error, ValueError, OverflowError, MemoryError):
        logger.debug("خواندنِ سرِ GGUF ممکن نشد: %s", path, exc_info=True)
        return None


_LABEL = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([KMBT])\b", re.I)
_UNIT = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}


def parse_size_label(label) -> Optional[float]:
    """«0.6B» ← 6e8، «494M» ← 4.94e8، «7B-Instruct» ← 7e9؛ ناشناخته ← None."""
    match = _LABEL.match(str(label or ""))
    if not match:
        return None
    return float(match.group(1)) * _UNIT[match.group(2).upper()]


def parameter_count(path) -> Optional[float]:
    """تعدادِ پارامترهایِ مدل از metadata، یا None اگر معلوم نیست (آن‌وقت به حجمِ فایل برگردید)."""
    meta = read_metadata(path)
    if not meta:
        return None
    kv = meta["kv"]
    count = kv.get("general.parameter_count")
    if isinstance(count, int) and not isinstance(count, bool) and count > 0:
        return float(count)
    return parse_size_label(kv.get("general.size_label"))


def params_billion(path) -> Optional[float]:
    count = parameter_count(Path(path))
    return None if count is None else count / 1e9
