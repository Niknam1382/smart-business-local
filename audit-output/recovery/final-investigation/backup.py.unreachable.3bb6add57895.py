"""Ù¾Ø´ØªÛŒØ¨Ø§Ù†â€ŒÚ¯ÛŒØ±ÛŒØŒ Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒØŒ Ø¨Ø§Ø²Ù†Ø´Ø§Ù†ÛŒ Ú©Ø§Ø±Ø®Ø§Ù†Ù‡ Ùˆ Ø¨Ø³ØªÙ‡â€ŒÛŒ ØªØ´Ø®ÛŒØµÛŒ (diagnostics).

Ú†Ø±Ø§ Ù„Ø§Ø²Ù…Ù‡: Ù‡Ù…Ù‡â€ŒÛŒ Ø¯Ø§Ø¯Ù‡â€ŒÛŒ ØµØ§Ø­Ø¨ Ù�Ø±ÙˆØ´Ú¯Ø§Ù‡ (Ù…Ø­ØµÙˆÙ„Ø§ØªØŒ Ø³Ù�Ø§Ø±Ø´â€ŒÙ‡Ø§ØŒ Ù…Ú©Ø§Ù„Ù…Ù‡â€ŒÙ‡Ø§ØŒ ØªÙˆÚ©Ù†â€ŒÙ‡Ø§) Ø±ÙˆÛŒ ÛŒÙ‡
Ø³ÛŒØ³ØªÙ…Ù� Ø®ÙˆØ¯Ø´â€ŒÙ‡ Ùˆ Ù‡ÛŒÚ† Ø³Ø±ÙˆØ±ÛŒ Ù†Ø³Ø®Ù‡â€ŒÛŒ Ø¯ÙˆÙ…ÛŒ Ù†Ø¯Ø§Ø±Ù‡Ø› ÛŒÙ‡ Ù‡Ø§Ø±Ø¯ Ø®Ø±Ø§Ø¨ ÛŒØ§ ÛŒÙ‡ Â«Ø¨Ø§Ø²Ù†Ø´Ø§Ù†ÛŒÂ» Ø§Ø´ØªØ¨Ø§Ù‡ÛŒ
ÛŒØ¹Ù†ÛŒ Ø§Ø² Ø¯Ø³Øª Ø±Ù�ØªÙ†Ù� Ù‡Ù…Ù‡â€ŒÚ†ÛŒØ². Ø§ÛŒÙ† Ù…Ø§Ú˜ÙˆÙ„:

* ``create_backup`` â€” ÛŒÙ‡ Ø²ÛŒÙ¾Ù� Ù‚Ø§Ø¨Ù„â€ŒØ­Ù…Ù„ (settings + secret.key + Ø¯ÛŒØªØ§Ø¨ÛŒØ³â€ŒÙ‡Ø§ + manifest).
  Ø¯ÛŒØªØ§Ø¨ÛŒØ³â€ŒÙ‡Ø§ Ø¨Ø§ API Ø±Ø³Ù…ÛŒÙ� ``sqlite3.Connection.backup`` Ú©Ù¾ÛŒ Ù…ÛŒâ€ŒØ´Ù† (Ù†Ø³Ø®Ù‡â€ŒÛŒ Ø³Ø§Ø²Ú¯Ø§Ø± Ø­ØªÛŒ ÙˆÙ‚ØªÛŒ
  Ø¨Ø±Ù†Ø§Ù…Ù‡â€ŒÛŒ Ø§ØµÙ„ÛŒ Ù‡Ù…Ø²Ù…Ø§Ù† Ø±ÙˆÛŒ Ø¯ÛŒØªØ§Ø¨ÛŒØ³ Ù…ÛŒâ€ŒÙ†ÙˆÛŒØ³Ù‡Ø› Ú©Ù¾ÛŒÙ� Ø®Ø§Ù…Ù� Ù�Ø§ÛŒÙ„ Ù…ÛŒâ€ŒØªÙˆÙ†Ù‡ Ù†ØµÙ�Ù‡â€ŒÙ†ÛŒÙ…Ù‡ Ø¨Ø§Ø´Ù‡).
* ``restore_backup`` â€” Ù�Ù‚Ø· Ø§Ø³Ù…â€ŒÙ‡Ø§ÛŒ Ù…Ø¬Ø§Ø²ØŒ Ø¨Ø¯ÙˆÙ† ``..``/Ù…Ø³ÛŒØ±Ù� Ù…Ø·Ù„Ù‚ (Ø¬Ù„ÙˆÚ¯ÛŒØ±ÛŒ Ø§Ø² zip-slip)ØŒ
  Ø³Ù‚Ù�Ù� Ø­Ø¬Ù…Ù� Ø¨Ø§Ø²Ø´Ø¯Ù‡ (zip-bomb)ØŒ Ùˆ *Ù‚Ø¨Ù„ Ø§Ø² Ø¬Ø§ÛŒÚ¯Ø²ÛŒÙ†ÛŒ ÛŒÙ‡ Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Ø§ÛŒÙ…Ù†ÛŒ* Ø§Ø² ÙˆØ¶Ø¹ÛŒØªÙ� Ù�Ø¹Ù„ÛŒ.
* ``factory_reset`` â€” Ù¾Ø§Ú©â€ŒÚ©Ø±Ø¯Ù†Ù� Ø¯Ø§Ø¯Ù‡â€ŒÙ‡Ø§ (Ø¨Ù‡â€ŒØ·ÙˆØ± Ù¾ÛŒØ´â€ŒÙ�Ø±Ø¶ Ø¨Ø¹Ø¯ Ø§Ø² ÛŒÙ‡ Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Ø®ÙˆØ¯Ú©Ø§Ø±Ø› Ù¾ÙˆØ´Ù‡â€ŒÛŒ
  Ù…Ø¯Ù„â€ŒÙ‡Ø§ÛŒ Ø­Ø¬ÛŒÙ… Ùˆ Ù¾ÙˆØ´Ù‡â€ŒÛŒ backups Ø¯Ø³Øªâ€ŒÙ†Ø®ÙˆØ±Ø¯Ù‡ Ù…ÛŒâ€ŒÙ…ÙˆÙ†Ù†).

Ù†Ú©ØªÙ‡â€ŒÛŒ Ù…Ù‡Ù… Ø¯Ø±Ø¨Ø§Ø±Ù‡â€ŒÛŒ Ø¯ÛŒØªØ§Ø¨ÛŒØ³â€ŒÙ‡Ø§: Ù�Ø±ÙˆØ´Ú¯Ø§Ù‡â€ŒÙ‡Ø§ÛŒ Ø¨Ø±Ù†Ø§Ù…Ù‡ (Ù…Ø­ØµÙˆÙ„Ø§Øª/Ø³Ù�Ø§Ø±Ø´â€ŒÙ‡Ø§/Ù…Ú©Ø§Ù„Ù…Ù‡â€ŒÙ‡Ø§) Ø§ØªØµØ§Ù„Ù�
SQLite Ø±Ùˆ Ø¨Ø§Ø² Ù†Ú¯Ù‡ Ù…ÛŒâ€ŒØ¯Ø§Ø±Ù† (Ù‡Ø± ØªØ±Ø¯ ÛŒÚ©ÛŒ). **Ù�Ø§ÛŒÙ„Ù� Ø¯ÛŒØªØ§Ø¨ÛŒØ³ Ù‡ÛŒÚ†â€ŒÙˆÙ‚Øª Ø­Ø°Ù� ÛŒØ§ Ø¬Ø§ÛŒÚ¯Ø²ÛŒÙ† Ù†Ù…ÛŒâ€ŒØ´Ù‡:**
Ø±ÙˆÛŒ ÙˆÛŒÙ†Ø¯ÙˆØ² Ø­Ø°Ù�Ù� Ù�Ø§ÛŒÙ„Ù� Ø¨Ø§Ø²Ù� SQLite Ø®Ø·Ø§ Ù…ÛŒâ€ŒØ¯Ù‡ Ùˆ Ø±ÙˆÛŒ Ù„ÛŒÙ†ÙˆÚ©Ø³/Ù…Ú© Ø¨Ø±Ù†Ø§Ù…Ù‡ Ø¨Ù‡ Ù†ÙˆØ´ØªÙ† ØªÙˆÛŒ Ù�Ø§ÛŒÙ„Ù�
Ø­Ø°Ù�â€ŒØ´Ø¯Ù‡ Ø§Ø¯Ø§Ù…Ù‡ Ù…ÛŒâ€ŒØ¯Ø§Ø¯ (Ø¯Ø§Ø¯Ù‡â€ŒÛŒ Ø¨Ø¹Ø¯ Ø§Ø² Ø¨Ø§Ø²Ù†Ø´Ø§Ù†ÛŒ Ø¨Ø§ Ø±ÛŒâ€ŒØ§Ø³ØªØ§Ø±Øª Ú¯Ù… Ù…ÛŒâ€ŒØ´Ø¯). Ø¨Ù‡â€ŒØ¬Ø§Ø´ Ø¨Ø§Ø²Ù†Ø´Ø§Ù†ÛŒ =
``DELETE`` Ø±ÙˆÛŒ Ù‡Ù…Ù‡â€ŒÛŒ Ø¬Ø¯ÙˆÙ„â€ŒÙ‡Ø§ (Ø¨Ø§ ``secure_delete``) Ùˆ Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒ = API Ø±Ø³Ù…ÛŒÙ�
``sqlite3.Connection.backup`` *Ø¯Ø§Ø®Ù„Ù�* Ù‡Ù…ÙˆÙ† Ù�Ø§ÛŒÙ„Ø› Ø§ØªØµØ§Ù„â€ŒÙ‡Ø§ÛŒ Ø¨Ø§Ø² ØªØºÛŒÛŒØ± Ø±Ùˆ Ø¯Ø±Ø¬Ø§ Ù…ÛŒâ€ŒØ¨ÛŒÙ†Ù†.
* ``export_diagnostics`` â€” ÛŒÙ‡ Ø²ÛŒÙ¾Ù� Ø¨ÛŒâ€ŒØ®Ø·Ø± Ø¨Ø±Ø§ÛŒ Ø§Ø±Ø³Ø§Ù„ Ø¨Ù‡ Ù¾Ø´ØªÛŒØ¨Ø§Ù†ÛŒ/issue Ú¯ÛŒØªâ€ŒÙ‡Ø§Ø¨:
  Ø§Ø·Ù„Ø§Ø¹Ø§Øª Ø³ÛŒØ³ØªÙ…ØŒ ØªÙ†Ø¸ÛŒÙ…Ø§ØªÙ� Ø¨Ø¯ÙˆÙ†Ù� Ø§Ø³Ø±Ø§Ø± Ùˆ Ù„Ø§Ú¯Ù� Ù¾Ø§Ú©â€ŒØ³Ø§Ø²ÛŒâ€ŒØ´Ø¯Ù‡.
"""

from __future__ import annotations

import json
import logging
import os
import platform
import re
import shutil
import sqlite3
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Optional

from app.core.paths import data_dir_mode, get_app_data_dir
from app.core.redact import redact
from app.version import __version__

logger = logging.getLogger(__name__)

SETTINGS_FILE = "settings.json"
KEY_FILE = "secret.key"
DB_FILES = ("products.db", "orders.db", "conversations.db")
LOG_FILE = "bot.log"
BACKUP_DIR_NAME = "backups"
DIAGNOSTICS_DIR_NAME = "diagnostics"
MODELS_DIR_NAME = "models"
MANIFEST_NAME = "manifest.json"
MANIFEST_SCHEMA = 1
APP_ID = "smart-business-local"
MAX_RESTORE_BYTES = 1536 * 1024 * 1024  # Ø³Ù‚Ù�Ù� Ø­Ø¬Ù…Ù� Ø¨Ø§Ø²Ø´Ø¯Ù‡â€ŒÛŒ ÛŒÚ© Ù¾Ø´ØªÛŒØ¨Ø§Ù† (Ø¯ÛŒØªØ§Ø¨ÛŒØ³â€ŒÙ‡Ø§ + Ø±Ø³Ø§Ù†Ù‡)

# Ù¾ÙˆØ´Ù‡â€ŒÙ‡Ø§ÛŒÙ� Ù�Ø§ÛŒÙ„Ù� Ú©Ù†Ø§Ø±Ù� Ø¯ÛŒØªØ§Ø¨ÛŒØ³: Ø¨Ø¯ÙˆÙ†Ù� Ø§ÛŒÙ†Ù‡Ø§ Ù¾Ø´ØªÛŒØ¨Ø§Ù†ØŒ Ø¹Ú©Ø³Ù� Ù…Ø­ØµÙˆÙ„ Ùˆ Ø¹Ú©Ø³Ù� Ø±Ø³ÛŒØ¯Ù� Ù…Ø´ØªØ±ÛŒ Ø±Ø§
# Ù†Ú¯Ù‡ Ù†Ù…ÛŒâ€ŒØ¯Ø§Ø±Ø¯ Ùˆ Ø¨Ø¹Ø¯ Ø§Ø² Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒØŒ Ø±Ø¯Ù�Ù‘ Ù¾ÙˆÙ„Ù� Ù…Ø´ØªØ±ÛŒ Ø§Ø² Ø¨ÛŒÙ† Ù…ÛŒâ€ŒØ±ÙˆØ¯.
MEDIA_DIRS = ("product_photos", "receipts")
MEDIA_PREFIX = "media/"
MAX_MEDIA_BYTES = 400 * 1024 * 1024  # Ø³Ù‚Ù�Ù� Û´Û°Û° Ù…Ú¯Ø§Ø¨Ø§ÛŒØª Ù�Ø§ÛŒÙ„ Ø¯Ø± Ù‡Ø± Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ø› Ø¨ÛŒØ´ØªØ±Ø´ Ø±Ø¯ Ù…ÛŒâ€ŒØ´Ù‡ (manifest Ù…ÛŒâ€ŒÚ¯ÙˆÛŒØ¯ Ú†Ù†Ø¯ØªØ§ Ø¬Ø§ Ù…Ø§Ù†Ø¯)
_MEDIA_NAME = re.compile(r"^media/(product_photos|receipts)/([A-Za-z0-9._-]{1,120})$")

_ALLOWED_NAMES = frozenset({SETTINGS_FILE, KEY_FILE, MANIFEST_NAME, *DB_FILES})


class Budget:
    """Ø³Ù‚Ù�Ù� Ù…Ø´ØªØ±Ú©Ù� Ø¨Ø§ÛŒØª Ø¨Ø±Ø§ÛŒÙ� Ú©Ù„Ù� Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒ.

    ``inspect_backup`` Ø­Ø¬Ù…Ù� *Ø§Ø¹Ù„Ø§Ù…ÛŒÙ�* Ø¯Ø§Ø®Ù„Ù� Ø²ÛŒÙ¾ Ø±Ø§ Ù…ÛŒâ€ŒØ³Ù†Ø¬Ø¯ØŒ ÙˆÙ„ÛŒ Ø¢Ù† Ø¹Ø¯Ø¯ Ø±Ø§ Ø®ÙˆØ¯Ù� Ø²ÛŒÙ¾
    Ù…ÛŒâ€ŒÙ†ÙˆÛŒØ³Ø¯: ÛŒÚ© Ù�Ø§ÛŒÙ„Ù� Û± Ú©ÛŒÙ„ÙˆØ¨Ø§ÛŒØªÛŒÙ� Â«declaredÂ» Ù…ÛŒâ€ŒØªÙˆØ§Ù†Ø¯ Û±Û° Ú¯ÛŒÚ¯Ø§Ø¨Ø§ÛŒØª Ø¨Ø§Ø² Ø´ÙˆØ¯ (zip bomb).
    Ù¾Ø³ Ø¯Ø± Ø²Ù…Ø§Ù†Ù� Ø§Ø³ØªØ®Ø±Ø§Ø¬ Ù‡Ù… Ø´Ù…Ø§Ø±Ø´ Ù…ÛŒâ€ŒÚ©Ù†ÛŒÙ… Ùˆ Ø¨Ù‡â€ŒÙ…Ø­Ø¶Ù� Ø¹Ø¨ÙˆØ± Ø§Ø² Ø³Ù‚Ù� Ù…ÛŒâ€ŒØ§ÛŒØ³ØªÛŒÙ…."""

    def __init__(self, limit: int):
        self.limit = limit
        self.used = 0

    def write(self, src, out, chunk: int = 1 << 16) -> int:
        while True:
            data = src.read(chunk)
            if not data:
                return self.used
            self.used += len(data)
            if self.used > self.limit:
                raise BackupError("Ø­Ø¬Ù…Ù� Ø¨Ø§Ø²Ú¯Ø²ÛŒØ¯Ù‡â€ŒØ´Ø¯Ù‡ Ø§Ø² Ø³Ù‚Ù�Ù� Ù…Ø¬Ø§Ø² Ø¨ÛŒØ´ØªØ± Ø´Ø¯ (Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Ø¯Ø³Øªâ€ŒÚ©Ø§Ø±ÛŒâ€ŒØ´Ø¯Ù‡ØŸ).")
            out.write(data)


def _allowed_name(name: str) -> bool:
    """Ù‡Ø± Ù†Ø§Ù…Ù� Ø¯Ø§Ø®Ù„Ù� Ø²ÛŒÙ¾ ÛŒØ§ Ø¬Ø²ÙˆÙ� Ù�Ø§ÛŒÙ„â€ŒÙ‡Ø§ÛŒÙ� Ø´Ù†Ø§Ø®ØªÙ‡â€ŒØ´Ø¯Ù‡ Ø§Ø³Øª ÛŒØ§ ÛŒÚ© Ù�Ø§ÛŒÙ„Ù� Ø±Ø³Ø§Ù†Ù‡ Ø¨Ø§ Ø´Ú©Ù„Ù� Ø³Ø®ØªÙ� Â«media/<Ù¾ÙˆØ´Ù‡>/<Ù†Ø§Ù…Ù� Ø³Ø§Ø¯Ù‡>Â».

    Ù‡Ø± Ú†ÛŒØ²Ù� Ø¯ÛŒÚ¯Ø± (Ø§Ø² Ø¬Ù…Ù„Ù‡ ``..``ØŒ Ù…Ø³ÛŒØ±Ù� Ù…Ø·Ù„Ù‚ ÛŒØ§ Ù¾ÛŒÙˆÙ†Ø¯) Ø±Ø¯ Ù…ÛŒâ€ŒØ´Ù‡ â€” Ù‡Ù…Ø§Ù† Ú†ÛŒØ²ÛŒ Ú©Ù‡ Ø¬Ù„ÙˆÛŒ zip-slip Ø±Ø§ Ù…ÛŒâ€ŒÚ¯ÛŒØ±Ø¯."""
    if name in _ALLOWED_NAMES:
        return True
    return bool(_MEDIA_NAME.match(name))

# Ø§Ù„Ú¯ÙˆÙ‡Ø§ÛŒÛŒ Ú©Ù‡ Ø­ØªÛŒ Ø¨Ø¹Ø¯ Ø§Ø² redact Ù‡Ù… Ø¨Ø§ÛŒØ¯ Ø§Ø² Ø¨Ø³ØªÙ‡â€ŒÛŒ ØªØ´Ø®ÛŒØµÛŒ Ø¨ÛŒØ±ÙˆÙ† Ø¨Ù…ÙˆÙ†Ù†
_CARD_RE = re.compile(r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b")
# Ú©Ù„ÛŒØ¯Ù� APIÙ� Ù†Ø³Ø®Ù‡â€ŒÙ‡Ø§ÛŒÙ� Û±.x (Ø­Ø°Ù� Ø´Ø¯Ù‡â€ŒØ§Ù†Ø¯ØŒ ÙˆÙ„ÛŒ Ù„Ø§Ú¯Ù� Ù‚Ø¯ÛŒÙ…ÛŒ Ù…Ù…Ú©Ù† Ø§Ø³Øª Ù‡Ù†ÙˆØ² Ø¯Ø§Ø´ØªÙ‡ Ø¨Ø§Ø´Ø¯)
_API_KEY_RE = re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+98|0098|0)?9\d{9}(?!\d)")


class BackupError(Exception):
    """Ø®Ø·Ø§ÛŒ Ù‚Ø§Ø¨Ù„â€ŒÙ†Ù…Ø§ÛŒØ´ Ø¨Ù‡ Ú©Ø§Ø±Ø¨Ø± (Ù¾ÛŒØ§Ù… Ù�Ø§Ø±Ø³ÛŒ)."""


def _data(data_dir: Optional[Path]) -> Path:
    return Path(data_dir) if data_dir is not None else get_app_data_dir()


def _stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")


def _strip_secret_fields(raw_json: str) -> str:
    """Ù�ÛŒÙ„Ø¯Ù‡Ø§ÛŒ Ø±Ù…Ø²Ù†Ú¯Ø§Ø±ÛŒâ€ŒØ´Ø¯Ù‡ (``*_encrypted``) Ø±Ùˆ Ø®Ø§Ù„ÛŒ Ù…ÛŒâ€ŒÚ©Ù†Ù‡ â€” Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Â«Ø¨Ø¯ÙˆÙ† Ø§Ø³Ø±Ø§Ø±Â»
    Ù†Ø¨Ø§ÛŒØ¯ Ú†ÛŒØ²ÛŒ Ø¯Ø§Ø´ØªÙ‡ Ø¨Ø§Ø´Ù‡ Ú©Ù‡ Ø¨Ø¯ÙˆÙ† secret.key Ù‡Ù… Ø¨Ù‡â€ŒØ¯Ø±Ø¯ Ù†Ø®ÙˆØ±Ù‡ Ùˆ Ù‡Ù… Ú¯Ù…Ø±Ø§Ù‡â€ŒÚ©Ù†Ù†Ø¯Ù‡â€ŒØ³Øª."""
    try:
        data = json.loads(raw_json)
    except ValueError:
        return raw_json
    if isinstance(data, dict):
        for key in list(data):
            if key.endswith("_encrypted"):
                data[key] = ""
    return json.dumps(data, ensure_ascii=False, indent=2)


def _sqlite_snapshot(src: Path, dst: Path) -> None:
    """Ú©Ù¾ÛŒÙ� Ø³Ø§Ø²Ú¯Ø§Ø±Ù� ÛŒÙ‡ Ø¯ÛŒØªØ§Ø¨ÛŒØ³ SQLite (Ø­ØªÛŒ ÙˆÙ‚ØªÛŒ Ú©Ø³ Ø¯ÛŒÚ¯Ù‡â€ŒØ§ÛŒ Ù‡Ù…Ø²Ù…Ø§Ù† Ù…ÛŒâ€ŒÙ†ÙˆÛŒØ³Ù‡)."""
    source = sqlite3.connect(str(src))
    try:
        target = sqlite3.connect(str(dst))
        try:
            source.backup(target)
        finally:
            target.close()
    finally:
        source.close()


def _media_files(data: Path) -> tuple:
    """(Ù�Ø§ÛŒÙ„â€ŒÙ‡Ø§ÛŒÙ� Ù…Ø¬Ø§Ø²ØŒ Ø¨Ø§ÛŒØªÙ� Ú©Ù„ØŒ ØªØ¹Ø¯Ø§Ø¯Ù� Ø¬Ø§â€ŒØ§Ù�ØªØ§Ø¯Ù‡) â€” Ù†Ø§Ù…Ù� Ø¨ÛŒâ€ŒÙ‚Ø§Ø¹Ø¯Ù‡/Ù¾ÛŒÙˆÙ†Ø¯/Ø²ÛŒØ±Ù¾ÙˆØ´Ù‡ Ø±Ø¯ Ù…ÛŒâ€ŒØ´Ù‡."""
    out, total, skipped = [], 0, 0
    for folder in MEDIA_DIRS:
        base = data / folder
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir()):
            name = entry.name
            try:
                if entry.is_symlink() or not entry.is_file():
                    skipped += 1
                    continue
                size = entry.stat().st_size
            except OSError:
                skipped += 1
                continue
            if size <= 0 or not re.fullmatch(r"[A-Za-z0-9._-]{1,120}", name) or "." not in name:
                skipped += 1
                continue
            if total + size > MAX_MEDIA_BYTES:
                skipped += 1
                continue
            total += size
            out.append((entry, f"{MEDIA_PREFIX}{folder}/{name}"))
    return out, total, skipped


def create_backup(
    dest: Optional[Path] = None,
    *,
    include_secrets: bool = True,
    data_dir: Optional[Path] = None,
) -> Path:
    """Ø²ÛŒÙ¾Ù� Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ù…ÛŒâ€ŒØ³Ø§Ø²Ù‡ Ùˆ Ù…Ø³ÛŒØ±Ø´ Ø±Ùˆ Ø¨Ø±Ù…ÛŒâ€ŒÚ¯Ø±Ø¯ÙˆÙ†Ù‡.

    ``include_secrets=False``: Ø¨Ø¯ÙˆÙ† ``secret.key`` Ùˆ Ø¨Ø§ Ù�ÛŒÙ„Ø¯Ù‡Ø§ÛŒ Ø±Ù…Ø²Ù†Ú¯Ø§Ø±ÛŒâ€ŒØ´Ø¯Ù‡â€ŒÛŒ Ø®Ø§Ù„ÛŒ
    (ØªÙˆÚ©Ù†Ù� ØªÙ„Ú¯Ø±Ø§Ù…ØŒ Ø¢Ø¯Ø±Ø³Ù� Ù¾Ø±ÙˆÚ©Ø³ÛŒØŒ ØªÙˆÚ©Ù†â€ŒÙ‡Ø§ÛŒ Ø¨Ù„Ù‡â€ŒÙ¾ÛŒØŒ â€¦) â€” Ù…Ù†Ø§Ø³Ø¨ Ø¨Ø±Ø§ÛŒ Ø§Ø´ØªØ±Ø§Ú©â€ŒÚ¯Ø°Ø§Ø±ÛŒ. Ù¾ÛŒØ´â€ŒÙ�Ø±Ø¶ ``True`` Ú†ÙˆÙ†
    Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒ Ø±ÙˆÛŒ ÛŒÙ‡ Ø³ÛŒØ³ØªÙ…Ù� Ø¯ÛŒÚ¯Ù‡ Ù�Ù‚Ø· Ø¨Ø§ Ú©Ù„ÛŒØ¯ Ù…Ù…Ú©Ù†Ù‡Ø› Ù�Ø§ÛŒÙ„ Ø±Ùˆ Ø¬Ø§ÛŒ Ø§Ù…Ù† Ù†Ú¯Ù‡ Ø¯Ø§Ø±."""
    data = _data(data_dir)
    if dest is None:
        backups = data / BACKUP_DIR_NAME
        backups.mkdir(parents=True, exist_ok=True)
        dest = backups / f"SmartBusiness-backup-{_stamp()}.zip"
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    files: list = []
    tmp = Path(tempfile.mkdtemp(prefix="sbl-backup-"))
    try:
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
            settings_path = data / SETTINGS_FILE
            if settings_path.is_file():
                raw = settings_path.read_text(encoding="utf-8")
                zf.writestr(SETTINGS_FILE, raw if include_secrets else _strip_secret_fields(raw))
                files.append(SETTINGS_FILE)
            if include_secrets and (data / KEY_FILE).is_file():
                zf.write(data / KEY_FILE, KEY_FILE)
                files.append(KEY_FILE)
            for name in DB_FILES:
                src = data / name
                if src.is_file():
                    snap = tmp / name
                    _sqlite_snapshot(src, snap)
                    zf.write(snap, name)
                    files.append(name)
            media, media_bytes, media_skipped = _media_files(data)
            for path, arcname in media:
                zf.write(path, arcname)
            manifest = {
                "app": APP_ID,
                "schema": MANIFEST_SCHEMA,
                "app_version": __version__,
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "platform": sys.platform,
                "includes_secrets": bool(include_secrets),
                "files": files,
                "media": [arcname for _path, arcname in media],
                "media_bytes": media_bytes,
                "media_skipped": media_skipped,
            }
            zf.writestr(MANIFEST_NAME, json.dumps(manifest, ensure_ascii=False, indent=2))
    except (OSError, sqlite3.Error, zipfile.BadZipFile) as exc:
        dest.unlink(missing_ok=True)
        raise BackupError(f"Ø³Ø§Ø®Øª Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ù†Ø§Ù…ÙˆÙ�Ù‚ Ø¨ÙˆØ¯: {exc}") from exc
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return dest


def list_backups(data_dir: Optional[Path] = None) -> list:
    """Ù¾Ø´ØªÛŒØ¨Ø§Ù†â€ŒÙ‡Ø§ÛŒ Ù…ÙˆØ¬ÙˆØ¯ (Ø¬Ø¯ÛŒØ¯ØªØ±ÛŒÙ† Ø§ÙˆÙ„) Ø¨Ù‡â€ŒØ´Ú©Ù„ Ù„ÛŒØ³ØªÙ� Ù…Ø³ÛŒØ±."""
    folder = _data(data_dir) / BACKUP_DIR_NAME
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)


def inspect_backup(zip_path: Path) -> dict:
    """Ù…Ø§Ù†ÛŒÙ�Ø³ØªÙ� ÛŒÙ‡ Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ø±Ùˆ Ø§Ø¹ØªØ¨Ø§Ø±Ø³Ù†Ø¬ÛŒ Ùˆ Ø¨Ø±Ù…ÛŒâ€ŒÚ¯Ø±Ø¯ÙˆÙ†Ù‡Ø› Ø®Ø·Ø§ â†’ ``BackupError``."""
    zip_path = Path(zip_path)
    if not zip_path.is_file() or not zipfile.is_zipfile(zip_path):
        raise BackupError("Ø§ÛŒÙ† Ù�Ø§ÛŒÙ„ ÛŒÙ‡ Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Ù…Ø¹ØªØ¨Ø± (Ø²ÛŒÙ¾) Ù†ÛŒØ³Øª.")
    with zipfile.ZipFile(zip_path) as zf:
        infos = zf.infolist()
        total = 0
        for info in infos:
            name = info.filename
            if not _allowed_name(name):  # Ù…Ø³ÛŒØ±/Ø§Ø³Ù…Ù� Ù†Ø§Ø´Ù†Ø§Ø®ØªÙ‡ (Ø§Ø² Ø¬Ù…Ù„Ù‡ ../ Ùˆ Ù…Ø³ÛŒØ± Ù…Ø·Ù„Ù‚)
                raise BackupError(f"Ù�Ø§ÛŒÙ„Ù� ØºÛŒØ±Ù…Ø¬Ø§Ø² Ø¯Ø§Ø®Ù„ Ù¾Ø´ØªÛŒØ¨Ø§Ù†: Â«{name}Â»")
            total += info.file_size
        if total > MAX_RESTORE_BYTES:
            raise BackupError("Ø­Ø¬Ù…Ù� Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ø¨ÛŒØ´â€ŒØ§Ø²Ø­Ø¯ Ø¨Ø²Ø±Ú¯Ù‡ (Ø¨ÛŒØ´ØªØ± Ø§Ø² Û± Ú¯ÛŒÚ¯Ø§Ø¨Ø§ÛŒØª).")
        if MANIFEST_NAME not in {i.filename for i in infos}:
            raise BackupError("Ø§ÛŒÙ† Ø²ÛŒÙ¾ Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Â«Ú©Ø³Ø¨â€ŒÙˆÚ©Ø§Ø± Ù‡ÙˆØ´Ù…Ù†Ø¯Â» Ù†ÛŒØ³Øª (Ù…Ø§Ù†ÛŒÙ�Ø³Øª Ù†Ø¯Ø§Ø±Ø¯).")
        try:
            manifest = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
        except ValueError as exc:
            raise BackupError("Ù…Ø§Ù†ÛŒÙ�Ø³ØªÙ� Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ø®Ø±Ø§Ø¨ Ø§Ø³Øª.") from exc
    if not isinstance(manifest, dict) or manifest.get("app") != APP_ID:
        raise BackupError("Ø§ÛŒÙ† Ø²ÛŒÙ¾ Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Â«Ú©Ø³Ø¨â€ŒÙˆÚ©Ø§Ø± Ù‡ÙˆØ´Ù…Ù†Ø¯Â» Ù†ÛŒØ³Øª.")
    schema = manifest.get("schema")
    if not isinstance(schema, int) or schema > MANIFEST_SCHEMA:
        raise BackupError("Ø§ÛŒÙ† Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ø¨Ø§ Ù†Ø³Ø®Ù‡â€ŒÛŒ Ø¬Ø¯ÛŒØ¯ØªØ±ÛŒ Ø§Ø² Ø¨Ø±Ù†Ø§Ù…Ù‡ Ø³Ø§Ø®ØªÙ‡ Ø´Ø¯Ù‡Ø› Ø¨Ø±Ù†Ø§Ù…Ù‡ Ø±Ùˆ Ø¨Ù‡â€ŒØ±ÙˆØ² Ú©Ù†.")
    return manifest


def _wipe_db(data: Path, name: str) -> None:
    """Ù‡Ù…Ù‡â€ŒÛŒ Ø±Ø¯ÛŒÙ�â€ŒÙ‡Ø§ÛŒ ÛŒÙ‡ Ø¯ÛŒØªØ§Ø¨ÛŒØ³ Ø±Ùˆ Ù¾Ø§Ú© Ù…ÛŒâ€ŒÚ©Ù†Ù‡ (Ø¨Ø¯ÙˆÙ† Ø­Ø°Ù�Ù� Ù�Ø§ÛŒÙ„Ø› Ø§ØªØµØ§Ù„â€ŒÙ‡Ø§ÛŒ Ø¨Ø§Ø² Ø³Ø§Ù„Ù… Ù…ÛŒâ€ŒÙ…ÙˆÙ†Ù†)."""
    path = data / name
    if not path.is_file():
        return
    try:
        conn = sqlite3.connect(str(path), timeout=15)
    except sqlite3.Error as exc:
        raise BackupError(f"Ø¨Ø§Ø² Ú©Ø±Ø¯Ù†Ù� Â«{name}Â» Ù†Ø§Ù…ÙˆÙ�Ù‚ Ø¨ÙˆØ¯: {exc}") from exc
    try:
        conn.execute("PRAGMA secure_delete=ON")  # Ù…Ø­ØªÙˆØ§ÛŒ Ù¾Ø§Ú©â€ŒØ´Ø¯Ù‡ Ø¨Ø§ ØµÙ�Ø± Ø¨Ø§Ø²Ù†ÙˆÛŒØ³ÛŒ Ø¨Ø´Ù‡ØŒ Ù†Ù‡ Ù�Ù‚Ø· Â«Ø¢Ø²Ø§Ø¯Â»
        conn.execute("PRAGMA foreign_keys=OFF")
        tables = [
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        ]
        with conn:
            for table in tables:
                conn.execute('DELETE FROM "{}"'.format(table.replace('"', '""')))
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'").fetchone():
                conn.execute("DELETE FROM sqlite_sequence")  # Ø´Ù…Ø§Ø±Ù‡â€ŒÛŒ Ø³Ù�Ø§Ø±Ø´/Ù…Ø­ØµÙˆÙ„ Ø¯ÙˆØ¨Ø§Ø±Ù‡ Ø§Ø² Û± Ø´Ø±ÙˆØ¹ Ø¨Ø´Ù‡
        try:
            conn.execute("VACUUM")
        except sqlite3.Error:
            pass  # Ø§ØªØµØ§Ù„Ù� Ø¯ÛŒÚ¯Ù‡â€ŒØ§ÛŒ Ù‡Ù…â€ŒØ²Ù…Ø§Ù† Ø®ÙˆÙ†Ø¯Ù‡Ø› Ù…Ù‡Ù… Ù†ÛŒØ³Øª (secure_delete Ú©Ø§Ø±Ù� Ø§ØµÙ„ÛŒ Ø±Ùˆ Ú©Ø±Ø¯Ù‡)
    except sqlite3.Error as exc:
        raise BackupError(
            f"Ù¾Ø§Ú©â€ŒÚ©Ø±Ø¯Ù†Ù� Â«{name}Â» Ù†Ø§Ù…ÙˆÙ�Ù‚ Ø¨ÙˆØ¯Ø› Ø§ÙˆÙ„ Ø±Ø¨Ø§Øªâ€ŒÙ‡Ø§ Ø±Ùˆ Ù…ØªÙˆÙ‚Ù� Ú©Ù† Ùˆ Ø¯ÙˆØ¨Ø§Ø±Ù‡ Ø§Ù…ØªØ­Ø§Ù† Ú©Ù†. ({exc})"
        ) from exc
    finally:
        conn.close()


def _check_schema_not_newer(source_file: Path, name: str) -> None:
    """Ù¾Ø´ØªÛŒØ¨Ø§Ù†ÛŒ Ú©Ù‡ Ø¨Ø§ Ù†Ø³Ø®Ù‡â€ŒÛŒ *Ø¬Ø¯ÛŒØ¯ØªØ±ÛŒ* Ø§Ø² Ø¨Ø±Ù†Ø§Ù…Ù‡ Ø³Ø§Ø®ØªÙ‡ Ø´Ø¯Ù‡ Ø±Ùˆ Ù‚Ø¨Ù„ Ø§Ø² Ø¯Ø³Øªâ€ŒØ²Ø¯Ù† Ø¨Ù‡ Ø¯Ø§Ø¯Ù‡â€ŒÛŒ Ù�Ø¹Ù„ÛŒ Ø±Ø¯ Ù…ÛŒâ€ŒÚ©Ù†Ù‡."""
    from app.core import migrations  # import ØªÙ†Ø¨Ù„: Ø¬Ù„ÙˆÚ¯ÛŒØ±ÛŒ Ø§Ø² Ú†Ø±Ø®Ù‡

    try:
        found = migrations.file_version(source_file)
        known = migrations.latest_version(name)
    except (sqlite3.Error, KeyError) as exc:
        raise BackupError(f"Ù�Ø§ÛŒÙ„Ù� Â«{name}Â» Ø¯Ø§Ø®Ù„Ù� Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ø®Ø±Ø§Ø¨ ÛŒØ§ Ù†Ø§Ø´Ù†Ø§Ø®ØªÙ‡ Ø§Ø³Øª: {exc}") from exc
    if found > known:
        raise BackupError(
            f"Ø§ÛŒÙ† Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ø¨Ø§ Ù†Ø³Ø®Ù‡â€ŒÛŒ Ø¬Ø¯ÛŒØ¯ØªØ±ÛŒ Ø§Ø² Ø¨Ø±Ù†Ø§Ù…Ù‡ Ø³Ø§Ø®ØªÙ‡ Ø´Ø¯Ù‡ (Â«{name}Â»: Ù†Ø³Ø®Ù‡â€ŒÛŒ Ø§Ø³Ú©ÛŒÙ…Ø§ {found}ØŒ Ø§ÛŒÙ† Ø¨Ø±Ù†Ø§Ù…Ù‡ ØªØ§ {known}). "
            "Ø¨Ø±Ù†Ø§Ù…Ù‡ Ø±Ùˆ Ø¨Ù‡â€ŒØ±ÙˆØ² Ú©Ù† Ùˆ Ø¯ÙˆØ¨Ø§Ø±Ù‡ Ø§Ù…ØªØ­Ø§Ù† Ú©Ù†Ø› Ø¯Ø§Ø¯Ù‡â€ŒÛŒ Ù�Ø¹Ù„ÛŒ Ø¯Ø³Øªâ€ŒÙ†Ø®ÙˆØ±Ø¯Ù‡ Ù…ÙˆÙ†Ø¯."
        )


def _upgrade_restored(data: Path, name: str) -> None:
    """Ø¨Ø¹Ø¯ Ø§Ø² Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒÙ� Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� *Ù‚Ø¯ÛŒÙ…ÛŒâ€ŒØªØ±*ØŒ Ù…Ù‡Ø§Ø¬Ø±Øªâ€ŒÙ‡Ø§ Ø±Ùˆ Ø±ÙˆÛŒ Ù�Ø§ÛŒÙ„Ù� Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒâ€ŒØ´Ø¯Ù‡ Ø§Ø¬Ø±Ø§ Ù…ÛŒâ€ŒÚ©Ù†Ù‡
    (Ø§ØªØµØ§Ù„â€ŒÙ‡Ø§ÛŒ Ø¨Ø§Ø²Ù� Ù�Ø±ÙˆØ´Ú¯Ø§Ù‡â€ŒÙ‡Ø§ ØªØºÛŒÛŒØ± Ø±Ùˆ Ø®ÙˆØ¯Ø´ÙˆÙ† Ù…ÛŒâ€ŒØ¨ÛŒÙ†Ù†)."""
    from app.core import migrations  # import ØªÙ†Ø¨Ù„: Ø¬Ù„ÙˆÚ¯ÛŒØ±ÛŒ Ø§Ø² Ú†Ø±Ø®Ù‡

    try:
        migrations.ensure_schema(data / name, backup_first=False)  # Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Ø§ÛŒÙ…Ù†ÛŒ Ù‚Ø¨Ù„Ø§Ù‹ Ú¯Ø±Ù�ØªÙ‡ Ø´Ø¯Ù‡
    except migrations.MigrationError as exc:
        raise BackupError(f"Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒ Ø§Ù†Ø¬Ø§Ù… Ø´Ø¯ ÙˆÙ„ÛŒ Ø§Ø±ØªÙ‚Ø§ÛŒ Â«{name}Â» Ù†Ø§Ù…ÙˆÙ�Ù‚ Ø¨ÙˆØ¯: {exc}") from exc


def _restore_db(source_file: Path, data: Path, name: str) -> None:
    """Ù…Ø­ØªÙˆØ§ÛŒ ``source_file`` Ø±Ùˆ *Ø¯Ø§Ø®Ù„Ù�* Ø¯ÛŒØªØ§Ø¨ÛŒØ³Ù� Ø²Ù†Ø¯Ù‡ Ù…ÛŒâ€ŒØ±ÛŒØ²Ù‡ (API Ø±Ø³Ù…ÛŒÙ� backup)."""
    try:
        dest = sqlite3.connect(str(data / name), timeout=15)
        try:
            source = sqlite3.connect(str(source_file))
            try:
                source.backup(dest)
            finally:
                source.close()
        finally:
            dest.close()
    except sqlite3.Error as exc:
        raise BackupError(f"Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒÙ� Â«{name}Â» Ù†Ø§Ù…ÙˆÙ�Ù‚ Ø¨ÙˆØ¯Ø› Ø§ÙˆÙ„ Ø±Ø¨Ø§Øªâ€ŒÙ‡Ø§ Ø±Ùˆ Ù…ØªÙˆÙ‚Ù� Ú©Ù†. ({exc})") from exc


def _restore_media(zf, data: Path, manifest: dict, budget: "Budget") -> None:
    """Ù�Ø§ÛŒÙ„â€ŒÙ‡Ø§ÛŒÙ� ``media/â€¦`` Ø±Ø§ Ø¨Ø§ Ù†Ø§Ù…Ù� Ø³Ø§Ø®ØªÙ‡Ù�â€ŒØ®ÙˆØ¯Ù� Ù…Ø§ Ø¨Ø§Ø²Ù…ÛŒâ€ŒÚ¯Ø±Ø¯Ø§Ù†Ø¯ (Ù‡Ø±Ú¯Ø² Ù†Ø§Ù…/Ù…Ø³ÛŒØ±Ù� Ø¯Ø±ÙˆÙ†Ù� zip
    Ù…Ø³ØªÙ‚ÛŒÙ… Ø§Ø³ØªÙ�Ø§Ø¯Ù‡ Ù†Ù…ÛŒâ€ŒØ´Ù‡Ø› Ù¾Ø³ zip-slip ÛŒØ§ Ø¨Ø§Ø²Ù†ÙˆÛŒØ³ÛŒÙ� Ù�Ø§ÛŒÙ„Ù� Ø³ÛŒØ³ØªÙ…ÛŒ Ù…Ù…Ú©Ù† Ù†ÛŒØ³Øª)."""
    for arcname in manifest.get("media", []) or []:
        match = _MEDIA_NAME.match(str(arcname))
        if not match:
            logger.warning("Ù�Ø§ÛŒÙ„Ù� Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ø¨Ø§ Ù†Ø§Ù…Ù� ØºÛŒØ±Ù…Ø¬Ø§Ø² Ø±Ø¯ Ø´Ø¯")
            continue
        folder, name = match.group(1), match.group(2)
        target_dir = data / folder
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / name
        try:
            with zf.open(arcname) as src, open(target.with_name(name + ".restoring"), "wb") as out:
                budget.write(src, out)
            os.replace(target.with_name(name + ".restoring"), target)
        except BackupError:
            _unlink_quietly(target.with_name(name + ".restoring"))
            raise
        except (OSError, KeyError, zipfile.BadZipFile):
            logger.warning("Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒÙ� ÛŒÚ©ÛŒ Ø§Ø² Ù�Ø§ÛŒÙ„â€ŒÙ‡Ø§ Ù†Ø§Ù…ÙˆÙ�Ù‚ Ø¨ÙˆØ¯", exc_info=True)


def _unlink_quietly(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def restore_backup(
    zip_path: Path,
    *,
    data_dir: Optional[Path] = None,
    safety_backup: bool = True,
) -> Optional[Path]:
    """Ù¾Ø´ØªÛŒØ¨Ø§Ù† Ø±Ùˆ Ø¬Ø§ÛŒÚ¯Ø²ÛŒÙ†Ù� Ø¯Ø§Ø¯Ù‡â€ŒÛŒ Ù�Ø¹Ù„ÛŒ Ù…ÛŒâ€ŒÚ©Ù†Ù‡. Ù‚Ø¨Ù„Ø´ (Ù…Ú¯Ø± Ø¨Ø§ ``safety_backup=False``) ÛŒÙ‡
    Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Ø§ÛŒÙ…Ù†ÛŒ Ø§Ø² ÙˆØ¶Ø¹ÛŒØªÙ� Ù�Ø¹Ù„ÛŒ Ø³Ø§Ø®ØªÙ‡ Ù…ÛŒâ€ŒØ´Ù‡ Ùˆ Ù…Ø³ÛŒØ±Ø´ Ø¨Ø±Ù…ÛŒâ€ŒÚ¯Ø±Ø¯Ù‡.

    Ø±Ø¨Ø§Øªâ€ŒÙ‡Ø§ Ø¨Ø§ÛŒØ¯ Ù‚Ø¨Ù„ Ø§Ø² ØµØ¯Ø§ Ø²Ø¯Ù† Ù…ØªÙˆÙ‚Ù� Ø¨Ø§Ø´Ù† (UI Ø§ÛŒÙ† Ú©Ø§Ø± Ø±Ùˆ Ù…ÛŒâ€ŒÚ©Ù†Ù‡) Ùˆ Ø¨Ø¹Ø¯Ø´ Ø¨Ø±Ù†Ø§Ù…Ù‡ Ø¨Ø§ÛŒØ¯
    ØªÙ†Ø¸ÛŒÙ…Ø§Øª/Ø¯ÛŒØªØ§Ø¨ÛŒØ³â€ŒÙ‡Ø§ Ø±Ùˆ Ø¯ÙˆØ¨Ø§Ø±Ù‡ Ø¨Ø®ÙˆÙ†Ù‡."""
    manifest = inspect_backup(zip_path)
    data = _data(data_dir)
    budget = Budget(MAX_RESTORE_BYTES)  # Ø­Ø¬Ù…Ù� *ÙˆØ§Ù‚Ø¹Ø§Ù‹* Ø¨Ø§Ø²Ø´Ø¯Ù‡ØŒ Ù†Ù‡ Ú†ÛŒØ²ÛŒ Ú©Ù‡ Ø²ÛŒÙ¾ Ø§Ø¹Ù„Ø§Ù… Ú©Ø±Ø¯Ù‡
    safety: Optional[Path] = None
    if safety_backup:
        safety = create_backup(data / BACKUP_DIR_NAME / f"before-restore-{_stamp()}.zip", data_dir=data)
    try:
        with zipfile.ZipFile(zip_path) as zf:
            present = set(zf.namelist())
            for name in manifest.get("files", []):
                if name not in present or not _allowed_name(name) or name == MANIFEST_NAME:
                    continue
                staging = data / f"{name}.restoring"
                with zf.open(name) as src, open(staging, "wb") as out:
                    budget.write(src, out)
                if name in DB_FILES:
                    try:
                        _check_schema_not_newer(staging, name)
                        _restore_db(staging, data, name)
                    finally:
                        staging.unlink(missing_ok=True)
                    _upgrade_restored(data, name)
                    continue
                os.replace(staging, data / name)
                if name == KEY_FILE:
                    try:
                        (data / name).chmod(0o600)
                    except OSError:
                        pass
            _restore_media(zf, data, manifest, budget)
    except BackupError:
        _cleanup_restoring(data)
        raise
    except (OSError, zipfile.BadZipFile) as exc:
        _cleanup_restoring(data)
        raise BackupError(f"Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒ Ù†Ø§Ù…ÙˆÙ�Ù‚ Ø¨ÙˆØ¯: {exc}") from exc
    return safety


def _cleanup_restoring(data: Path) -> None:
    """Ù†ÛŒÙ…Ù‡â€ŒÚ©Ø§Ø±Ù‡â€ŒÙ‡Ø§ÛŒ ``*.restoring`` Ù†Ø¨Ø§ÛŒØ¯ Ø¨Ø¹Ø¯ Ø§Ø² Ø´Ú©Ø³Øª Ø¨Ù…Ø§Ù†Ù†Ø¯ (Ø¬Ø§ÛŒÙ� Ø´Ú©Ø³ØªÙ� Ù…ÛŒØ§Ù†ÛŒÙ� Ù‡Ù…ÛŒÙ† Ø¨Ø§Ø²Ú¯Ø±Ø¯Ø§Ù†ÛŒ)."""
    for leftover in list(data.glob("*.restoring")) + list((data / "product_photos").glob("*.restoring")) + list((data / "receipts").glob("*.restoring")):
        _unlink_quietly(leftover)


def factory_reset(
    *,
    data_dir: Optional[Path] = None,
    keep_models: bool = True,
    make_backup: bool = True,
) -> Optional[Path]:
    """Ù‡Ù…Ù‡â€ŒÛŒ Ø¯Ø§Ø¯Ù‡â€ŒÙ‡Ø§ÛŒ Ú©Ø§Ø±Ø¨Ø± (ØªÙ†Ø¸ÛŒÙ…Ø§ØªØŒ Ú©Ù„ÛŒØ¯ØŒ Ù…Ø­ØµÙˆÙ„Ø§ØªØŒ Ø³Ù�Ø§Ø±Ø´â€ŒÙ‡Ø§ØŒ Ù…Ú©Ø§Ù„Ù…Ù‡â€ŒÙ‡Ø§ØŒ Ù„Ø§Ú¯) Ø±Ùˆ Ù¾Ø§Ú©
    Ù…ÛŒâ€ŒÚ©Ù†Ù‡. Ù¾ÛŒØ´â€ŒÙ�Ø±Ø¶: Ø§ÙˆÙ„ ÛŒÙ‡ Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Ú©Ø§Ù…Ù„ (Ø¨Ø§ Ø§Ø³Ø±Ø§Ø±) Ø¯Ø§Ø®Ù„ ``backups/`` Ù…ÛŒâ€ŒØ°Ø§Ø±Ù‡ ØªØ§
    Ø§Ø´ØªØ¨Ø§Ù‡Ù� Ú©Ø§Ø±Ø¨Ø± Ø¨Ø±Ú¯Ø´Øªâ€ŒÙ¾Ø°ÛŒØ± Ø¨Ø§Ø´Ù‡ØŒ Ùˆ Ù…Ø¯Ù„â€ŒÙ‡Ø§ÛŒ Ø¯Ø§Ù†Ù„ÙˆØ¯Ø´Ø¯Ù‡ Ø±Ùˆ Ù†Ú¯Ù‡ Ù…ÛŒâ€ŒØ¯Ø§Ø±Ù‡ (Ú†Ù†Ø¯ Ú¯ÛŒÚ¯â€ŒØ§Ù†).

    Ù…Ø³ÛŒØ±Ù� Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Ø³Ø§Ø®ØªÙ‡â€ŒØ´Ø¯Ù‡ (ÛŒØ§ ``None``) Ø±Ùˆ Ø¨Ø±Ù…ÛŒâ€ŒÚ¯Ø±Ø¯ÙˆÙ†Ù‡."""
    data = _data(data_dir)
    backup_path = create_backup(data_dir=data) if make_backup else None
    for name in DB_FILES:
        _wipe_db(data, name)
    for name in (SETTINGS_FILE, KEY_FILE):
        try:
            (data / name).unlink(missing_ok=True)
        except OSError as exc:
            raise BackupError(f"Ù†ØªÙˆÙ†Ø³ØªÙ… Â«{name}Â» Ø±Ùˆ Ù¾Ø§Ú© Ú©Ù†Ù…: {exc}") from exc
    for log in data.glob(f"{LOG_FILE}*"):
        try:
            log.unlink()
        except OSError:
            pass  # Ù„Ø§Ú¯Ù� Ø¯Ø± Ø­Ø§Ù„ Ø§Ø³ØªÙ�Ø§Ø¯Ù‡ Ø±ÙˆÛŒ ÙˆÛŒÙ†Ø¯ÙˆØ²Ø› Ù…Ù‡Ù… Ù†ÛŒØ³Øª
    if not keep_models:
        shutil.rmtree(data / MODELS_DIR_NAME, ignore_errors=True)
    return backup_path


def shop_data_reset(*, data_dir: Optional[Path] = None, make_backup: bool = True) -> Optional[Path]:
    """Ø±ÛŒØ³ØªÙ� Â«Ù�Ù‚Ø· Ø¯Ø§Ø¯Ù‡â€ŒÙ‡Ø§ÛŒ Ù�Ø±ÙˆØ´Ú¯Ø§Ù‡Â» (R10-Û¶): Ù…Ø­ØµÙˆÙ„Ø§ØªØŒ Ø¹Ú©Ø³â€ŒÙ‡Ø§ÛŒ Ù…Ø­ØµÙˆÙ„ØŒ Ú©Ù„ÛŒØ¯Ù‡Ø§ÛŒ Ø¯ÛŒØ¬ÛŒØªØ§Ù„ØŒ Ø³Ù�Ø§Ø±Ø´â€ŒÙ‡Ø§ØŒ Ø³Ø¨Ø¯ Ùˆ Ù†Ø´Ø³ØªÙ� Ú†Ú©â€ŒØ§ÙˆØª
    Ù¾Ø§Ú© Ù…ÛŒâ€ŒØ´Ù‡Ø› ØªÙ†Ø¸ÛŒÙ…Ø§ØªØŒ ØªÙˆÚ©Ù†â€ŒÙ‡Ø§ØŒ Ú©Ù„ÛŒØ¯ØŒ Ù…Ú©Ø§Ù„Ù…Ù‡â€ŒÙ‡Ø§ Ùˆ Ù…Ø¯Ù„â€ŒÙ‡Ø§ Ø¯Ø³Øªâ€ŒÙ†Ø®ÙˆØ±Ø¯Ù‡ Ù…ÛŒâ€ŒÙ…ÙˆÙ†Ù†. (Ù�Ø§ÛŒÙ„â€ŒÙ‡Ø§ÛŒ ØªØ­ÙˆÛŒÙ„Ù� Ø¯ÛŒØ¬ÛŒØªØ§Ù„ÛŒ Ú©Ù‡ Ù…Ø§Ù„Ú© Ø§Ø²
    Ø¨ÛŒØ±ÙˆÙ†Ù� Ù¾ÙˆØ´Ù‡â€ŒÛŒ Ø¨Ø±Ù†Ø§Ù…Ù‡ Ù…Ø¹Ø±Ù�ÛŒ Ú©Ø±Ø¯Ù‡ Ù¾Ø§Ú© Ù†Ù…ÛŒâ€ŒØ´Ù†.) Ù…Ø³ÛŒØ±Ù� Ù¾Ø´ØªÛŒØ¨Ø§Ù†Ù� Ø³Ø§Ø®ØªÙ‡â€ŒØ´Ø¯Ù‡ (ÛŒØ§ ``None``) Ø±Ùˆ Ø¨Ø±Ù…ÛŒâ€ŒÚ¯Ø±Ø¯ÙˆÙ†Ù‡."""
    data = _data(data_dir)
    backup_path = create_backup(data_dir=data) if make_backup else None
    for name in ("products.db", "orders.db"):
        _wipe_db(data, name)
    shutil.rmtree(data / "product_photos", ignore_errors=True)
    return backup_path


# ------------------------------------------------------------------ ØªØ´Ø®ÛŒØµ ----


def scrub(text: str) -> str:
    """Ù„Ø§ÛŒÙ‡â€ŒÛŒ Ø¯ÙˆÙ…Ù� Ù¾Ø§Ú©â€ŒØ³Ø§Ø²ÛŒ Ø¨Ø±Ø§ÛŒ Ø¨Ø³ØªÙ‡â€ŒÛŒ ØªØ´Ø®ÛŒØµÛŒ: Ø¹Ù„Ø§ÙˆÙ‡ Ø¨Ø± ``redact`` (ØªÙˆÚ©Ù†/UUID/Ù¾Ø±ÙˆÚ©Ø³ÛŒ)ØŒ
    Ø´Ù…Ø§Ø±Ù‡ Ú©Ø§Ø±ØªØŒ Ú©Ù„ÛŒØ¯ ``sk-â€¦``ØŒ Ø§ÛŒÙ…ÛŒÙ„ Ùˆ Ù…ÙˆØ¨Ø§ÛŒÙ„ Ù‡Ù… ***â€ŒØ¯Ø§Ø± Ù…ÛŒâ€ŒØ´Ù†."""
    text = redact(text)
    text = _CARD_RE.sub("****-****-****-****", text)
    text = _API_KEY_RE.sub("***", text)
    text = _EMAIL_RE.sub("***@***", text)
    return _PHONE_RE.sub("09*********", text)


def _redacted_settings(data: Path) -> str:
    path = data / SETTINGS_FILE
    if not path.is_file():
        return "{}"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "{}"
    if not isinstance(raw, dict):
        return "{}"
    clean: dict = {}
    for key, value in raw.items():
        if key.endswith("_encrypted"):
            clean[key] = "set" if value else "empty"
        elif key in ("owner_chats", "user_name", "card_to_card_number", "card_to_card_holder_name", "system_prompt"):
            clean[key] = "<hidden>" if value else ""
        else:
            clean[key] = value
    return json.dumps(clean, ensure_ascii=False, indent=2)


def export_diagnostics(dest: Optional[Path] = None, *, data_dir: Optional[Path] = None) -> Path:
    """Ø²ÛŒÙ¾Ù� ØªØ´Ø®ÛŒØµÛŒ Ø¨Ø±Ø§ÛŒ Ø§Ø±Ø³Ø§Ù„ Ø¨Ù‡ Ù¾Ø´ØªÛŒØ¨Ø§Ù†ÛŒ. Ø´Ø§Ù…Ù„: info.txtØŒ settings-redacted.json Ùˆ Ù„Ø§Ú¯â€ŒÙ‡Ø§
    (Ù‡Ù…Ù‡ Ù¾Ø§Ú©â€ŒØ³Ø§Ø²ÛŒâ€ŒØ´Ø¯Ù‡). Ù‡ÛŒÚ† Ø¯ÛŒØªØ§Ø¨ÛŒØ³ÛŒ (Ù…Ú©Ø§Ù„Ù…Ù‡/Ù…Ø´ØªØ±ÛŒ/Ø³Ù�Ø§Ø±Ø´) Ø¯Ø§Ø®Ù„Ø´ Ù†ÛŒØ³Øª."""
    data = _data(data_dir)
    if dest is None:
        folder = data / DIAGNOSTICS_DIR_NAME
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / f"SmartBusiness-diagnostics-{_stamp()}.zip"
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    try:
        import flet

        flet_version = getattr(flet, "__version__", "?")
    except Exception:  # noqa: BLE001
        flet_version = "?"

    info = "\n".join(
        [
            f"app_version: {__version__}",
            f"python: {platform.python_version()}",
            f"platform: {platform.platform()}",
            f"frozen: {bool(getattr(sys, 'frozen', False))}",
            f"data_dir_mode: {data_dir_mode()}",
            f"flet: {flet_version}",
            f"created_at: {time.strftime('%Y-%m-%dT%H:%M:%S')}",
        ]
    )
    try:
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("info.txt", info)
            zf.writestr("settings-redacted.json", _redacted_settings(data))
            for log in sorted(data.glob(f"{LOG_FILE}*")):
                try:
                    zf.writestr(log.name, scrub(log.read_text(encoding="utf-8", errors="replace")))
                except OSError:
                    continue
    except OSError as exc:
        dest.unlink(missing_ok=True)
        raise BackupError(f"Ø³Ø§Ø®Øª Ø¨Ø³ØªÙ‡â€ŒÛŒ ØªØ´Ø®ÛŒØµÛŒ Ù†Ø§Ù…ÙˆÙ�Ù‚ Ø¨ÙˆØ¯: {exc}") from exc
    return dest
