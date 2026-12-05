"""کارتِ «داده و ایمنی» توی تنظیمات: محلِ داده، پشتیبان‌گیری، بازگردانی،
فایلِ تشخیصی و بازنشانیِ کارخانه (دکمه‌ی ریست).

اصول:
- هر کارِ فایلی با ``page.run_thread`` انجام می‌شه (رابط یخ نزنه)؛ ربات‌ها قبل از بازگردانی/
  بازنشانی خاموش می‌شن، چون دیتابیس‌ها زیر دستِ ترد ربات‌ان.
- بازنشانی دو قفل داره: باید کلمه‌ی «ریست/RESET» تایپ بشه تا دکمه فعال بشه، و پیش‌فرض
  قبلش یه پشتیبانِ کامل گرفته می‌شه — پس اشتباهِ کاربر برگشت‌پذیره.
- بازگردانی همیشه قبلش از وضعیتِ فعلی یه پشتیبانِ ایمنی می‌سازه (backup.restore_backup).
- بعد از موفقیت ``on_data_changed(kind, message)`` صدا زده می‌شه: main.py تنظیمات رو از
  دیسک دوباره می‌خونه و یا به معرفی برمی‌گرده (reset) یا همین صفحه رو با پیام نشون می‌ده.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

import flet as ft

from app import theme
from app.core import backup, cloud_sync, paths
from app.core import orders as orders_module
from app.core.friendly_errors import friendly_error
from app.core import settings as settings_module
from app.core.backup import BackupError
from app.i18n import t
from app.screens import common as common_screen
from app.screens.common import card, get_or_create_file_picker, section_header
from app.version import __version__
import logging
from types import SimpleNamespace

logger = logging.getLogger(__name__)


RESET_WORDS = ("reset", "ریست")


_MODE_KEYS = {"env": "data.mode.env", "system": "data.mode.system", "install": "data.mode.install"}


def _build_part1(ctx):
    data_dir = ctx.data_dir
    lang = ctx.lang
    manager = ctx.manager
    notice = ctx.notice
    on_data_changed = ctx.on_data_changed
    page = ctx.page
    state = ctx.state
    data = Path(data_dir) if data_dir is not None else paths.get_app_data_dir()
    ctx.data = data
    mode = paths.data_dir_mode()

    result = ft.Text(notice, key="data_result", size=12.5, selectable=True, color=theme.SUCCESS if notice else None)
    ctx.result = result

    def say(message: str, ok: bool = True) -> None:
        result.value = message
        result.color = theme.SUCCESS if ok else theme.DANGER
        page.update()
    ctx.say = say

    def working() -> None:
        result.value = t("data.working", lang)
        result.color = theme.text_secondary(page)
        page.update()
    ctx.working = working

    def fail(exc: Exception) -> None:
        say(str(exc) if isinstance(exc, BackupError) else t("data.error", lang, error=friendly_error(exc, lang)), False)
    ctx.fail = fail

    def stop_bots() -> None:
        if manager is not None and manager.is_running():
            manager.stop(timeout=10)
    ctx.stop_bots = stop_bots

    def finish(kind: str, message: str) -> None:
        if on_data_changed is not None:
            on_data_changed(kind, message)
        else:
            say(message)
    ctx.finish = finish

    # ------------------------------------------------------------ محل داده
    def on_open_folder(e=None) -> None:
        if not common_screen.open_folder(data):
            say(t("data.open_folder_failed", lang), False)

    cloud = cloud_sync.detect(data)  # D1: پوشه‌یِ داده روی OneDrive/Dropbox/…؟
    cloud_warning = (
        [common_screen.info_banner(t("data.cloud.warn", lang, provider=cloud) + "\n" + t("data.cloud.how", lang, provider=cloud), "danger", key="data_cloud_warning")]
        if cloud
        else []
    )
    location = ft.Column(
        spacing=4,
        controls=[
            *cloud_warning,
            ft.Text(t("data.location", lang), size=13, color=theme.text_secondary(page)),
            ft.Text(str(data), key="data_path", size=12.5, selectable=True),
            ft.Text(t(_MODE_KEYS.get(mode, "data.mode.system"), lang), key="data_mode", size=12, color=theme.text_secondary(page)),
            ft.Text(f"{t('data.version', lang)}: {__version__}", size=12, color=theme.text_secondary(page)),
            common_screen.secondary(t("data.open_folder", lang), key="data_open_folder", icon=ft.Icons.FOLDER_OPEN_ROUNDED, size="sm", on_click=on_open_folder),
        ],
    )
    ctx.location = location

    # ------------------------------------------------------------ مسئولیتِ مالک (H3؛ مشورتِ حقوقی نیست)
    duty_card = ft.Container(
        key="data_duty",
        padding=ft.Padding.all(12),
        border_radius=10,
        border=ft.Border.all(1, theme.border_color(page)),
        content=ft.Column(
            spacing=6,
            controls=[
                ft.Text(t("data.duty.title", lang), size=13.5, weight=ft.FontWeight.W_600),
                ft.Text(t("data.duty.body", lang), key="data_duty_body", size=12, color=theme.text_secondary(page), selectable=True),
            ],
        ),
    )
    ctx.duty_card = duty_card

    # ------------------------------------------------------------ عکسِ رسیدها (D2)
    receipt_days = int(getattr(state, "receipt_image_days", 0) or 0)
    receipts_help = ft.Text(
        t("data.receipts.help", lang, days=receipt_days) if receipt_days > 0 else t("data.receipts.off", lang),
        key="data_receipts_help", size=12, color=theme.text_secondary(page),
    )
    ctx.receipts_help = receipts_help

    def on_purge_receipts(e=None) -> None:
        days = int(getattr(state, "receipt_image_days", 0) or 0)
        if days <= 0:
            say(t("data.receipts.off", lang), False)
            return
        try:
            store = orders_module.OrderStore(db_path=data / "orders.db")
            purged = store.purge_old_receipt_images(days)
        except Exception as exc:  # noqa: BLE001 — خطا به مالک با پیامِ فارسی گفته می‌شود
            logger.warning("حذفِ رسیدهایِ قدیمی با خطا تمام شد", exc_info=True)
            say(t("data.receipts.failed", lang, error=friendly_error(exc, lang)), False)
            return
        say(t("data.receipts.done", lang, n=purged) if purged else t("data.receipts.none", lang))

    receipts_button = common_screen.secondary(t("data.receipts.button", lang), key="data_purge_receipts", icon=ft.Icons.DELETE_SWEEP_ROUNDED, size="sm", on_click=on_purge_receipts)
    ctx.receipts_button = receipts_button

    # ------------------------------------------------------------ پشتیبان
    secrets_switch = ft.Switch(key="backup_secrets", label=t("data.backup.secrets", lang), value=False)  # ۱٫۲٫۲: پیش‌فرضِ امن
    ctx.secrets_switch = secrets_switch

    def on_backup(e=None) -> None:
        working()

        def work() -> None:
            try:
                path = backup.create_backup(include_secrets=bool(secrets_switch.value), data_dir=data)
            except Exception as exc:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در work", exc_info=True)
                common_screen.run_on_ui(page, lambda e=exc: fail(e))
                return
            common_screen.run_on_ui(page, lambda: (refresh_backups(), say(t("data.backup.done", lang, path=str(path)))))

        page.run_thread(work)

    backup_button = common_screen.primary(
        t("data.backup.now", lang), key="backup_now", icon=ft.Icons.SAVE_ALT_ROUNDED, size="lg", on_click=on_backup
    )
    ctx.backup_button = backup_button

    # ------------------------------------------------------------ بازگردانی
    restore_dropdown = ft.Dropdown(
        key="restore_pick",
        label=t("data.restore.pick", lang),
        options=[],
        border_radius=10,
        width=common_screen.fit_width(page, 380),
    )
    ctx.restore_dropdown = restore_dropdown

    def refresh_backups() -> None:
        files = backup.list_backups(data)
        restore_dropdown.options = [ft.DropdownOption(key=str(p), text=p.name) for p in files]
        if restore_dropdown.value not in {str(p) for p in files}:
            restore_dropdown.value = None
    ctx.refresh_backups = refresh_backups

    refresh_backups()

    def do_restore(path: Path) -> None:
        working()

        def work() -> None:
            try:
                stop_bots()
                safety = backup.restore_backup(path, data_dir=data)
                settings_module.reload_into(state)
            except Exception as exc:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در work", exc_info=True)
                common_screen.run_on_ui(page, lambda e=exc: fail(e))
                return
            common_screen.run_on_ui(page, lambda: (refresh_backups(), finish("restore", t("data.restore.done", lang, safety=str(safety) if safety else "—"))))

        page.run_thread(work)
    ctx.do_restore = do_restore

    def on_restore(e=None) -> None:
        if not restore_dropdown.value:
            say(t("data.restore.need_pick", lang), False)
            return
        do_restore(Path(restore_dropdown.value))
    ctx.on_restore = on_restore


def _build_part2(ctx):
    data = ctx.data
    do_restore = ctx.do_restore
    fail = ctx.fail
    finish = ctx.finish
    lang = ctx.lang
    on_restore = ctx.on_restore
    page = ctx.page
    refresh_backups = ctx.refresh_backups
    say = ctx.say
    state = ctx.state
    stop_bots = ctx.stop_bots
    working = ctx.working

    async def on_restore_file(e=None) -> None:
        picker = get_or_create_file_picker(page)
        try:
            picked = await picker.pick_files(
                dialog_title=t("data.restore.file", lang),
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["zip"],
                allow_multiple=False,
            )
        except ft.FletUnsupportedPlatformException:
            picked = None  # حالت وب/تست — انتخاب فایل فقط توی دسکتاپ واقعی هست
        if picked:
            do_restore(Path(picked[0].path))

    restore_button = common_screen.secondary(
        t("data.restore.btn", lang), key="restore_btn", icon=ft.Icons.SETTINGS_BACKUP_RESTORE_ROUNDED, on_click=on_restore
    )
    ctx.restore_button = restore_button
    restore_file_button = common_screen.text(
        t("data.restore.file", lang), key="restore_file", icon=ft.Icons.FOLDER_OPEN_ROUNDED, on_click=on_restore_file
    )
    ctx.restore_file_button = restore_file_button

    # ------------------------------------------------------------ تشخیص
    def on_diagnostics(e=None) -> None:
        working()

        def work() -> None:
            try:
                path = backup.export_diagnostics(data_dir=data)
            except Exception as exc:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در work", exc_info=True)
                common_screen.run_on_ui(page, lambda e=exc: fail(e))
                return
            common_screen.run_on_ui(page, lambda: say(t("data.diag.done", lang, path=str(path))))

        page.run_thread(work)

    diagnostics_button = common_screen.secondary(
        t("data.diag.btn", lang), key="diagnostics_btn", icon=ft.Icons.BUG_REPORT_OUTLINED, on_click=on_diagnostics
    )
    ctx.diagnostics_button = diagnostics_button

    # ------------------------------------------------------------ بازنشانی
    reset_backup_switch = ft.Switch(key="reset_backup", label=t("data.reset.backup", lang), value=True)
    ctx.reset_backup_switch = reset_backup_switch
    reset_models_switch = ft.Switch(key="reset_models", label=t("data.reset.models", lang), value=False)
    ctx.reset_models_switch = reset_models_switch

    def confirmed() -> bool:
        return (reset_confirm.value or "").strip().lower() in RESET_WORDS

    def on_confirm_change(e=None) -> None:
        reset_button.disabled = not confirmed()
        page.update()

    reset_confirm = ft.TextField(
        key="reset_confirm",
        label=t("data.reset.confirm_label", lang),
        border_radius=10,
        width=280,
        on_change=on_confirm_change,
    )
    ctx.reset_confirm = reset_confirm

    def on_reset(e=None) -> None:
        if not confirmed():
            return
        working()
        keep_models = not bool(reset_models_switch.value)
        make_backup = bool(reset_backup_switch.value)

        def work() -> None:
            try:
                stop_bots()
                backup_path = backup.factory_reset(data_dir=data, keep_models=keep_models, make_backup=make_backup)
                settings_module.reload_into(state)
            except Exception as exc:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در work", exc_info=True)
                common_screen.run_on_ui(page, lambda e=exc: fail(e))
                return

            def paint() -> None:
                reset_confirm.value = ""
                reset_button.disabled = True
                refresh_backups()
                finish("reset", t("data.reset.done", lang, backup=str(backup_path) if backup_path else "—"))

            common_screen.run_on_ui(page, paint)

        page.run_thread(work)

    reset_button = common_screen.primary(
        t("data.reset.btn", lang), key="reset_btn", icon=ft.Icons.DELETE_FOREVER_ROUNDED,
        bgcolor=theme.DANGER, size="lg", disabled=True, on_click=on_reset
    )
    ctx.reset_button = reset_button

    def on_shop_reset(e=None) -> None:
        if not (shop_reset_confirm.value or "").strip().lower() in RESET_WORDS:
            return
        working()
        make_backup = bool(reset_backup_switch.value)

        def work() -> None:
            try:
                stop_bots()
                backup_path = backup.shop_data_reset(data_dir=data, make_backup=make_backup)
            except Exception as exc:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در work", exc_info=True)
                common_screen.run_on_ui(page, lambda e=exc: fail(e))
                return

            def paint() -> None:
                shop_reset_confirm.value = ""
                refresh_backups()
                finish("shop_reset", t("data.shopreset.done", lang, backup=str(backup_path) if backup_path else "—"))

            common_screen.run_on_ui(page, paint)

        page.run_thread(work)

    shop_reset_confirm = ft.TextField(key="shop_reset_confirm", label=t("data.reset.confirm_label", lang), border_radius=10, width=280)
    shop_reset_button = common_screen.primary(t("data.shopreset.btn", lang), key="shop_reset_btn",
                                              icon=ft.Icons.DELETE_SWEEP_OUTLINED, bgcolor=theme.DANGER,
                                              size="md", on_click=on_shop_reset)
    shop_reset_tile = ft.ExpansionTile(
        title=ft.Text(t("data.shopreset.title", lang), size=13, weight=ft.FontWeight.W_500, color=theme.DANGER),
        controls=[
            ft.Container(
                padding=ft.Padding.only(left=8, right=8, bottom=12),
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Text(t("data.shopreset.help", lang), size=12, color=theme.text_secondary(page)),
                        ft.Row(spacing=12, wrap=True, controls=[shop_reset_confirm, shop_reset_button]),
                    ],
                ),
            )
        ],
    )
    ctx.shop_reset_tile = shop_reset_tile


def _build_part3(ctx):
    lang = ctx.lang
    page = ctx.page
    reset_backup_switch = ctx.reset_backup_switch
    reset_button = ctx.reset_button
    reset_confirm = ctx.reset_confirm
    reset_models_switch = ctx.reset_models_switch

    reset_tile = ft.ExpansionTile(
        title=ft.Text(t("data.reset.title", lang), size=13, weight=ft.FontWeight.W_500, color=theme.DANGER),
        controls=[
            ft.Container(
                padding=ft.Padding.only(left=8, right=8, bottom=12),
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Text(t("data.reset.help", lang), size=12, color=theme.text_secondary(page)),
                        reset_backup_switch,
                        reset_models_switch,
                        ft.Row(spacing=12, wrap=True, controls=[reset_confirm, reset_button]),
                    ],
                ),
            )
        ],
    )
    ctx.reset_tile = reset_tile


def build(
    page: ft.Page,
    lang: str,
    state,
    on_data_changed: Optional[Callable[[str, str], None]] = None,
    manager=None,
    data_dir: Optional[Path] = None,
    notice: str = "",
) -> ft.Control:
    ctx = SimpleNamespace(data_dir=data_dir, lang=lang, manager=manager, notice=notice, on_data_changed=on_data_changed, page=page, state=state)
    _build_part1(ctx)
    _build_part2(ctx)
    _build_part3(ctx)
    backup_button = ctx.backup_button
    diagnostics_button = ctx.diagnostics_button
    duty_card = ctx.duty_card
    location = ctx.location
    receipts_button = ctx.receipts_button
    receipts_help = ctx.receipts_help
    reset_tile = ctx.reset_tile
    restore_button = ctx.restore_button
    restore_dropdown = ctx.restore_dropdown
    restore_file_button = ctx.restore_file_button
    result = ctx.result
    secrets_switch = ctx.secrets_switch
    shop_reset_tile = ctx.shop_reset_tile
    return card(
        page,
        ft.Column(
            spacing=14,
            controls=[
                section_header(ft.Icons.SHIELD_OUTLINED, t("data.title", lang)),
                location,
                ft.Divider(height=1),
                duty_card,
                ft.Text(t("data.receipts.title", lang), size=13.5, weight=ft.FontWeight.W_600),
                receipts_help,
                ft.Row(spacing=12, wrap=True, controls=[receipts_button]),
                ft.Text(t("data.backup.title", lang), size=13.5, weight=ft.FontWeight.W_600),
                secrets_switch,
                ft.Row(spacing=12, wrap=True, controls=[backup_button]),
                ft.Text(t("data.restore.title", lang), size=13.5, weight=ft.FontWeight.W_600),
                ft.Row(
                    spacing=12,
                    wrap=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[restore_dropdown, restore_button, restore_file_button],
                ),
                ft.Text(t("data.diag.title", lang), size=13.5, weight=ft.FontWeight.W_600),
                ft.Text(t("data.diag.help", lang), size=12, color=theme.text_secondary(page)),
                ft.Row(spacing=12, wrap=True, controls=[diagnostics_button]),
                result,
                shop_reset_tile,
                reset_tile,
            ],
        ),
    )
