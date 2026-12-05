"""نوارهایِ هشدارِ همیشگی روی صفحه‌یِ خانه و «ربات‌ها»: «حالتِ ساده» (B2) و «فقط تا وقتی کامپیوتر روشن است» (B4)."""

from __future__ import annotations

from typing import Callable, Optional

import flet as ft

from app.core import model_diagnose
from app.core.settings import save_settings
from app.i18n import t
from app.screens import common
import logging

logger = logging.getLogger(__name__)



def simple_mode_banner(page: ft.Page, lang: str, settings, save_callback: Optional[Callable] = None, interactive: bool = False) -> Optional[ft.Control]:
    """نوارِ «حالتِ ساده»؛ فقط وقتی مدل کوچک است (زیرِ ۱ میلیارد). ``interactive``: کلیدِ «به‌هرحال ابزار رو روشن کن» هم دارد.

    پیش‌فرض ساده است (``ai_force_tools`` = False). در صفحه‌یِ خانه فقط خواندنی است و به «ربات‌ها» ارجاع می‌ده.
    """
    try:
        tiny = model_diagnose.is_tiny(settings)
    except Exception:  # noqa: BLE001 — نوار هرگز صفحه را نمی‌شکند
        logger.debug("خطایِ نادیده‌گرفته‌شده در simple_mode_banner", exc_info=True)
        tiny = False
    if not tiny:
        return None
    holder = ft.Column(key="simple_mode_box", spacing=8)

    def fill() -> None:
        forced = bool(getattr(settings, "ai_force_tools", False))
        text = t("simple_mode.forced" if forced else "simple_mode.on", lang)
        if not interactive:
            text = f"{text} {t('simple_mode.home_hint', lang)}"
        holder.controls = [common.info_banner(text, "warning" if forced else "info", key="simple_mode_banner")]
        if interactive:
            holder.controls.append(switch)

    def toggled(_e=None) -> None:
        settings.ai_force_tools = bool(switch.value)
        (save_callback or (lambda: save_settings(settings)))()
        fill()
        page.update()

    switch = ft.Switch(key="simple_mode_force", label=t("simple_mode.force_label", lang), value=bool(getattr(settings, "ai_force_tools", False)), on_change=toggled)
    fill()
    return holder


def always_on_banner(page: ft.Page, lang: str) -> ft.Control:
    """B4: نوارِ ثابتِ «ربات فقط تا وقتی کامپیوتر روشن است» با لینک به راهنمایِ حالتِ سرور (docs/SERVER_MODE.fa.md)."""
    from app import branding

    return ft.Column(
        key="always_on_box",
        spacing=6,
        controls=[
            common.info_banner(t("always_on.text", lang), "info", key="always_on_banner"),
            common.secondary(t("always_on.guide", lang), key="always_on_guide", icon=ft.Icons.DNS_ROUNDED, size="sm",
                             on_click=lambda e: common.open_url(page, branding.server_mode_doc_url())),
        ],
    )
