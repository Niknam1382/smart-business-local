"""بنرِ غیرمزاحمِ «نسخه‌ی تازه منتشر شده» (N14a) + نصبِ یک‌کلیکی (N14b).

نوارِ باریکِ بالای صفحه؛ «بعداً» تا نسخه‌ی بعدی پنهانش می‌کنه. اگه نصبِ خودکار ممکن باشه («نصبِ به‌روزرسانی»)،
همین نوار مراحل رو نشون می‌ده (تأیید ← پیشرفت ← بازراه‌اندازی) بدونِ پنجره‌ی جداگانه:

    idle ──نصب──▶ confirm ──بله──▶ working ──▶ restarting (برنامه بسته می‌شه)
                     │                 ├──▶ downloaded (فقط macOS/لینوکس: فایلِ تأییدشده در Downloads)
                     └─انصراف─▶ idle    └──▶ error (دوباره / دانلودِ دستی / بستن)

بدونِ ``installer`` (یا وقتی حالت «دستی» است) دقیقاً همان بنرِ N14a نشون داده می‌شه: «تغییرات و دانلود» + «بعداً».
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

import flet as ft

from app import theme
from app.core import update_install
from app.core.updater import UpdateInfo
from app.i18n import STRINGS, t
from app.screens import common
import logging

logger = logging.getLogger(__name__)


_RETRYABLE = {"network", "size_mismatch", "disk", "busy", "launch", "backup", "unexpected"}


def _bar(key: str, color: str, content: ft.Control) -> ft.Container:
    return ft.Container(
        key=key,
        padding=ft.Padding.symmetric(horizontal=18, vertical=6),
        bgcolor=theme.alpha(color, 0x22),
        border=ft.Border(bottom=ft.BorderSide(1, theme.alpha(color, 0x66))),
        content=content,
    )


def _line(icon: str, icon_color: str, message: str, buttons: list) -> ft.Row:
    return ft.Row(
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(icon, size=18, color=icon_color),
            ft.Text(message, size=12.5, weight=ft.FontWeight.W_600, expand=True),
            *buttons,
        ],
    )


def build(
    page: ft.Page,
    lang: str,
    info: UpdateInfo,
    on_later: Callable[[str], None],
    *,
    installer=None,
    on_restart: Optional[Callable[[], None]] = None,
    before_handoff: Optional[Callable[[], None]] = None,
    on_resume: Optional[Callable[[], None]] = None,
    start_in_confirm: bool = False,
) -> ft.Control:
    availability = installer.availability(info) if installer is not None else None
    can_install = availability is not None and availability.mode in (update_install.MODE_AUTO, update_install.MODE_DOWNLOAD)
    download_only = availability is not None and availability.mode == update_install.MODE_DOWNLOAD
    state = {"step": "confirm" if (start_in_confirm and can_install) else "idle", "phase": "", "fraction": None, "error": "", "path": ""}
    holder = _bar("update_banner", theme.INFO, ft.Container())

    def refresh() -> None:
        try:
            page.update()
        except Exception:  # noqa: BLE001 — پیشرفتِ بنر هرگز نباید برنامه را بشکند
            logger.debug("خطایِ نادیده‌گرفته‌شده در refresh", exc_info=True)

    def goto(step: str, **extra) -> None:
        state.update(step=step, **extra)
        render()

    # ---- کنش‌ها
    def on_install(_e=None) -> None:
        if can_install and state["step"] == "idle":
            goto("confirm")

    def on_back(_e=None) -> None:
        goto("idle", error="")

    def on_cancel(_e=None) -> None:
        if installer is not None:
            installer.cancel()

    def on_confirm(_e=None) -> None:
        if installer is None or state["step"] == "working" or installer.busy:
            return  # قفل در برابرِ دوکلیک
        goto("working", phase=update_install.PHASE_SIGNATURE, fraction=None, error="")
        page.run_thread(worker)

    def resume() -> None:
        if on_resume is not None:
            try:
                on_resume()
            except Exception:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در resume", exc_info=True)

    def worker() -> None:
        def progress(phase: str, fraction: Optional[float]) -> None:
            state.update(phase=phase, fraction=fraction)
            common.run_on_ui(page, render)  # از تردِ نصب مستقیم نقاشی نمی‌کنیم (RuntimeError در Flet 1.0)

        try:
            result = installer.install(info, progress, before_handoff=before_handoff)
        except update_install.InstallError as exc:
            resume()
            code = exc.code  # exc پس از بلوکِ except پاک می‌شود؛ پس مقدارش را جدا نگه می‌داریم
            if code == "cancelled":
                common.run_on_ui(page, lambda: goto("idle", error=""))
            else:
                common.run_on_ui(page, lambda: goto("error", error=code))
            return
        except Exception:  # noqa: BLE001 — هیچ خطایی بنر را در حالتِ «در حال نصب» گیر نمی‌اندازه
            logger.debug("خطایِ نادیده‌گرفته‌شده در worker", exc_info=True)
            resume()
            common.run_on_ui(page, lambda: goto("error", error="unexpected"))
            return
        if result.status == "restart":
            common.run_on_ui(page, lambda: goto("restarting"))
            if on_restart is not None:
                on_restart()
        else:
            common.run_on_ui(page, lambda: goto("downloaded", path=result.path))

    def on_reveal(_e=None) -> None:
        common.open_folder(Path(state["path"]).parent)

    # ---- ساختِ ظاهر
    def phase_text() -> str:
        phase, fraction = state["phase"], state["fraction"]
        if phase == update_install.PHASE_DOWNLOAD and fraction is not None:
            return t("update.phase.download_pct", lang, percent=int(max(0.0, min(1.0, fraction)) * 100))
        return t(f"update.phase.{phase}", lang)

    def body() -> ft.Control:
        step = state["step"]
        later = common.text(t("update.later", lang), key="update_later", on_click=lambda e: on_later(info.version))
        changes = common.text(t("update.changes", lang), key="update_changes", on_click=lambda e: common.open_url(page, info.html_url))
        if step == "confirm":
            message = t("update.confirm_download" if download_only else "update.confirm", lang, version=info.version)
            return _line(
                ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED, theme.INFO, message,
                [
                    common.primary(t("update.confirm_yes", lang), key="update_confirm_yes", size="sm", on_click=on_confirm),
                    common.text(t("update.confirm_no", lang), key="update_confirm_no", on_click=on_back),
                ],
            )
        if step == "working":
            line = _line(ft.Icons.DOWNLOAD_ROUNDED, theme.INFO, phase_text(),
                         [common.text(t("update.cancel", lang), key="update_cancel", on_click=on_cancel)])
            bar = ft.ProgressBar(key="update_progress", value=state["fraction"], bar_height=4, color=theme.INFO, bgcolor=theme.alpha(theme.INFO, 0x33))
            return ft.Column(spacing=4, controls=[line, bar])
        if step == "restarting":
            return _line(ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED, theme.INFO, t("update.phase.handoff", lang), [])
        if step == "downloaded":
            return _line(
                ft.Icons.CHECK_CIRCLE_ROUNDED, theme.SUCCESS, t("update.downloaded", lang, path=state["path"]),
                [
                    common.secondary(t("update.reveal", lang), key="update_reveal", icon=ft.Icons.FOLDER_OPEN_ROUNDED, size="sm", on_click=on_reveal),
                    common.text(t("update.close", lang), key="update_back", on_click=on_back),
                ],
            )
        if step == "error":
            code = state["error"] if f"update.error.{state['error']}" in STRINGS else "unexpected"
            buttons: list = []
            if code in _RETRYABLE:
                buttons.append(common.secondary(t("update.retry", lang), key="update_retry", size="sm", on_click=on_confirm))
            buttons.append(common.text(t("update.manual", lang), key="update_manual", on_click=lambda e: common.open_url(page, info.html_url)))
            buttons.append(common.text(t("update.close", lang), key="update_back", on_click=on_back))
            return _line(ft.Icons.WARNING_AMBER_ROUNDED, theme.DANGER, t(f"update.error.{code}", lang), buttons)
        # idle — همان بنرِ N14a (+ دکمه‌ی نصب وقتی ممکنه)
        buttons = [changes]
        if can_install:
            label = "update.download_verified" if download_only else "update.install"
            buttons.append(common.primary(t(label, lang), key="update_install", size="sm", on_click=on_install))
        buttons.append(later)
        message = t("update.banner", lang, version=info.version)
        if availability is not None and availability.mode == update_install.MODE_MANUAL:
            # ۱٫۲٫۲: چرا نصبِ خودکار نیست؟ به زبانِ ساده، به‌جای اینکه فقط دکمه‌ی «مشاهده» بیاید
            reason_key = f"update.manual_reason.{availability.reason}"
            if reason_key in STRINGS:
                message = f"{message}\n{t(reason_key, lang)}"
        return _line(ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED, theme.INFO, message, buttons)

    def render() -> None:
        holder.content = body()
        refresh()

    holder.content = body()
    return holder


def build_notice(page: ft.Page, lang: str, result: dict, on_dismiss: Callable[[], None]) -> ft.Control:
    """پیامِ یک‌باره‌ی نتیجه‌ی آخرین به‌روزرسانی (انجام شد / برگشت داده شد)."""
    status = result.get("status", "failed")
    ok = status == "ok"
    color = theme.SUCCESS if ok else theme.DANGER
    key = f"update.result.{status}" if f"update.result.{status}" in STRINGS else "update.result.failed"
    return _bar(
        "update_notice",
        color,
        _line(
            ft.Icons.CHECK_CIRCLE_ROUNDED if ok else ft.Icons.WARNING_AMBER_ROUNDED,
            color,
            t(key, lang, version=result.get("to", "")),
            [common.text(t("update.result.dismiss", lang), key="update_notice_dismiss", on_click=lambda e: on_dismiss())],
        ),
    )
