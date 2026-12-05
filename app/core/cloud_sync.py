"""تشخیصِ اینکه پوشه‌یِ داده داخلِ پوشه‌یِ همگام‌سازیِ ابری است (D1، ۱.۲.۳).

داده‌یِ مشتری‌ها، رسیدها، پایگاه‌داده‌ها و ``secret.key`` اگر در OneDrive/Dropbox/Google Drive/iCloud Drive باشد، به ابرِ آن شرکت
(و دستگاه‌هایِ دیگرِ همان حساب) همگام می‌شود. این ماژول فقط **نام‌هایِ شناخته‌شده‌یِ پوشه** و متغیرهایِ محیطیِ OneDrive را می‌سنجد؛
نتیجه یک «احتمال» است، نه اثبات. هیچ چیزی را جابه‌جا یا پاک نمی‌کند و هرگز استثنا نمی‌دهد.
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Mapping, Optional

logger = logging.getLogger(__name__)

# (نامِ نمایشی، تطابقِ دقیقِ نامِ پوشه، تطابقِ پیشوندِ نامِ پوشه) — همه با حروفِ کوچک
PROVIDERS = (
    ("OneDrive", (), ("onedrive",)),  # «OneDrive»، «OneDrive - Contoso»، «OneDrive - Personal»
    ("Dropbox", ("dropbox",), ("dropbox (",)),  # «Dropbox (Personal)»
    ("Google Drive", ("google drive", "googledrive", "my drive"), ()),
    ("iCloud Drive", ("icloud drive", "iclouddrive", "com~apple~clouddocs"), ()),
)
ONEDRIVE_ENV = ("OneDrive", "OneDriveConsumer", "OneDriveCommercial")


def _match_part(part: str) -> str:
    low = part.strip().lower()
    for name, exact, prefixes in PROVIDERS:
        if low in exact or any(low.startswith(prefix) for prefix in prefixes):
            return name
    return ""


def _parts_provider(path) -> str:
    """نامِ هر بخشِ مسیر را می‌سنجد؛ هر دو جداکننده (\\ و /) را می‌شناسد تا مسیرِ ویندوزی روی هر سیستمی درست خوانده شود."""
    for part in re.split(r"[\\/]+", str(path)):
        found = _match_part(part)
        if found:
            return found
    return ""


def detect(path, env: Optional[Mapping] = None) -> str:
    """نامِ سرویسِ همگام‌سازی اگر ``path`` داخلِ آن به‌نظر می‌رسد، وگرنه ``""``.

    ``path`` و مسیرِ بازشده‌یِ آن (symlink) هر دو سنجیده می‌شوند. ``env`` فقط برایِ تست است.
    """
    try:
        target = Path(path)
        found = _parts_provider(target)
        if found:
            return found
        environment = os.environ if env is None else env
        for key in ONEDRIVE_ENV:
            root = (environment.get(key) or "").strip()
            if root and _is_inside(target, Path(root)):
                return "OneDrive"
        try:
            resolved = target.resolve()
        except (OSError, RuntimeError):
            logger.debug("بازکردنِ مسیر ممکن نشد: %s", path, exc_info=True)
            return ""
        return _parts_provider(resolved) if resolved != target else ""
    except Exception:  # noqa: BLE001 — تشخیص فقط هشدار است؛ هرگز برنامه را نمی‌شکند
        logger.debug("تشخیصِ پوشه‌یِ ابری با خطا تمام شد", exc_info=True)
        return ""


def _is_inside(path: Path, root: Path) -> bool:
    try:
        path_key = os.path.normcase(os.path.abspath(path))
        root_key = os.path.normcase(os.path.abspath(root))
        return path_key == root_key or path_key.startswith(root_key.rstrip("\\/") + os.sep)
    except (OSError, ValueError):
        return False
