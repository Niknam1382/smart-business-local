"""صفحه‌ی «هوش مصنوعی» در نوارِ کناری — مدیریتِ کاملِ مدلِ محلی.

بدونِ API: کارتِ سخت‌افزار، فهرستِ مدل‌ها با پیشنهادِ بر پایه‌ی رم/دیسک،
دانلودِ تک‌کلیکی با پیشرفت/توقف/ادامه/حذف/راستی‌آزمایی، واردکردنِ فایلِ GGUFِ
آماده، بخشِ «پیشرفته» (پوشهٔ مدل، توکنِ زمینه، ترد، لایه‌ی GPU، کلیدِ خاموشی،
سقف‌هایِ روزانه) و دکمه‌ی «آزمایشِ مدل» که صادقانه نتیجه رو می‌گه.

کارت‌ها و مدیریتِ دانلود از `ai_select.ModelHub` می‌آیند (همان اجزای آنبوردینگ)؛
این فایل فقط پوسته + بخشِ پیشرفته + آزمایش رو اضافه می‌کنه. هیچ کاری (دانلود،
راستی‌آزمایی، آزمایشِ مدل) روی تردِ UI اجرا نمی‌شه؛ پیشرفت با `common.start_ticker`
polled می‌شه.
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path

import flet as ft

from app import theme
from app.core import ai_engine, downloader, hardware, model_catalog, model_diagnose, model_mover
from app.i18n import t
from app.screens import ai_select, common, gpu_card

logger = logging.getLogger(__name__)


def build(page: ft.Page, lang: str, settings, save_callback, manager=None) -> ft.Control:
    hub = ai_select.ModelHub(page, lang, settings, save_callback)
    hw = hub.hw()
    hw_card = ai_select.build_hardware_card(page, lang, hw, free_gb=hub.path_free_gb())
    gpu_section = gpu_card.build(page, lang, settings, save_callback)  # «شتابِ گرافیکی» همان ابتدایِ صفحه (۱٫۲٫۱)
    advanced = _AdvancedSection(page, lang, settings, save_callback, hub)
    test_card = _build_test_section(page, lang, settings, manager)

    sections = [hw_card, gpu_section, hub.control, test_card, advanced.control]
    if model_diagnose.is_tiny(settings):  # مدلِ زیرِ ۱ میلیارد: صادقانه «فقط آزمایشی» (۱٫۲٫۳)
        sections.insert(3, common.info_banner(t("ai_setup.tiny_note", lang), "warning", key="ai_tiny_banner"))
    root = common.screen_frame(
        page,
        common.page_header(page, ft.Icons.SMART_TOY_ROUNDED, t("ai_setup.title", lang), t("ai_setup.subtitle", lang)),
        sections,
        key="ai_setup_frame",
    )
    hub.control.data = {"tick": hub.tick, "hub": hub}
    common.start_ticker(page, root, hub.tick, seconds=2)
    return root


# ============================== آزمایشِ مدل ==============================


def _build_test_section(page: ft.Page, lang: str, settings, manager=None) -> ft.Control:
    """دکمه‌ی «بررسیِ مدل»: پنج مرحله رو یکی‌یکی می‌سنجه و هر مرحله رو به فارسیِ ساده می‌گه (۱٫۲٫۳)."""
    result = ft.Text("", key="ai_test_result", size=12.5, selectable=True)
    log_line = ft.Text("", key="ai_diag_log", size=11.5, color=theme.text_secondary(page), visible=False, selectable=True)
    spinner = ft.ProgressRing(width=18, height=18, visible=False)
    spinner.key = "ai_test_spinner"
    state = {"folder": None}
    ask_text = ft.Text(t("ai_setup.test.stop_ask", lang), key="ai_diag_stop_text", size=12.5)
    ask_row = ft.Column(key="ai_diag_stop_confirm", visible=False, spacing=8, controls=[ask_text])

    def handle(_e=None) -> None:
        """اگر ربات روشن است (یک نسخه از مدل در رم است)، اول می‌پرسد خاموش شود؛ وگرنه مستقیم بررسی می‌کنه."""
        if manager is not None and manager.is_running():
            ask_row.visible = True
            test_btn.disabled = True
            page.update()
            return
        start(False)

    def decline(_e=None) -> None:
        ask_row.visible = False
        test_btn.disabled = False
        page.update()

    def accept(_e=None) -> None:
        ask_row.visible = False
        start(True)

    def start(stop_bot: bool) -> None:
        result.value = t("ai_setup.test.running", lang)
        result.color = theme.text_secondary(page)
        log_line.visible = False
        open_btn.visible = False
        spinner.visible = True
        test_btn.disabled = True
        page.update()

        def worker() -> None:
            note = ""
            stopped = False
            if stop_bot and manager is not None:
                try:
                    stopped = bool(manager.stop(timeout=10)) or not manager.is_running()
                except Exception:  # noqa: BLE001
                    logger.warning("خاموش‌کردنِ موقتِ ربات برایِ «بررسیِ مدل» نشد", exc_info=True)
                    stopped = False
            if stop_bot and not stopped:
                text, ok, log_path = t("ai_setup.test.stop_failed", lang), False, None
            else:
                try:
                    report = model_diagnose.run(settings)
                    text, ok, log_path = report.text(), report.ok, report.log_path
                except Exception:  # noqa: BLE001 — خودِ بررسی هرگز صفحه را نمی‌بندد
                    logger.warning("بررسیِ مدل با خطا تمام شد", exc_info=True)
                    text, ok, log_path = t("ai_setup.test.crashed", lang), False, None
                if stop_bot:  # ربات را همان‌طور که بود برمی‌گردانیم
                    try:
                        manager.start()
                        note = t("ai_setup.test.restarted", lang)
                    except Exception:  # noqa: BLE001
                        logger.warning("روشن‌کردنِ دوباره‌یِ ربات بعد از «بررسیِ مدل» نشد", exc_info=True)
                        note = t("ai_setup.test.restart_failed", lang)
            if note:
                text = f"{text}\n\n{note}"

            def paint() -> None:  # نقاشی فقط روی حلقه‌ی رابط (۱٫۲٫۱)
                spinner.visible = False
                test_btn.disabled = False
                result.value = text
                result.color = theme.SUCCESS if ok else theme.DANGER
                if log_path is not None:
                    state["folder"] = Path(log_path).parent
                    log_line.value = t("ai_setup.test.log_hint", lang, path=str(log_path))
                    log_line.visible = open_btn.visible = True
                page.update()

            common.run_on_ui(page, paint)

        page.run_thread(worker)

    def open_folder(_e=None) -> None:
        if state["folder"] is not None:
            common.open_folder(state["folder"])

    test_btn = common.primary_button(t("ai_setup.test.btn", lang), handle, icon=ft.Icons.SCIENCE_ROUNDED)
    test_btn.key = "ai_test_btn"
    stop_yes = common.primary_button(t("ai_setup.test.stop_yes", lang), accept, icon=ft.Icons.POWER_SETTINGS_NEW_ROUNDED)
    stop_yes.key = "ai_diag_stop_yes"
    stop_no = ft.TextButton(key="ai_diag_stop_no", content=t("ai_setup.test.stop_no", lang), on_click=decline)
    ask_row.controls.append(ft.Row(spacing=10, wrap=True, controls=[stop_yes, stop_no]))
    open_btn = ft.TextButton(key="ai_diag_open", content=t("ai_setup.test.open_log", lang), icon=ft.Icons.FOLDER_OPEN_ROUNDED, on_click=open_folder, visible=False)

    return common.card(
        page,
        ft.Column(
            spacing=10,
            controls=[
                common.section_header(ft.Icons.BOLT_ROUNDED, t("ai_setup.test.title", lang)),
                ft.Text(t("ai_setup.test.desc", lang), size=12, color=theme.text_secondary(page)),
                ft.Row(spacing=10, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[test_btn, spinner]),
                ask_row,
                result,
                ft.Row(spacing=8, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[log_line, open_btn]),
            ],
        ),
        padding=16,
    )


# ============================== بخشِ پیشرفته ==============================


class _AdvancedSection:
    """کارتِ تاشو — بیرونی‌ترین ظرف تنها چیزی است که visible می‌شه (هیچ کنترلِ
    نامرئیِ تو‌در‌تو نیست تا «کادرِ خالی» بسازه)."""

    def __init__(self, page: ft.Page, lang: str, settings, save_callback, hub):
        self.page = page
        self.lang = lang
        self.settings = settings
        self.save = save_callback
        self.hub = hub
        self._open = False

        self.toggle = ft.TextButton(
            key="adv_toggle",
            content=t("ai_setup.adv_title", lang),
            icon=ft.Icons.TUNE_ROUNDED,
            on_click=lambda e: self.set_open(not self._open),
        )
        self.area = ft.Container(key="adv_area", visible=False, width=common.fit_width(page, 560))
        self.area.content = self._fields()
        self.control = ft.Column(spacing=10, controls=[self.toggle, self.area])

    def set_open(self, value: bool) -> None:
        self._open = bool(value)
        self.area.visible = self._open  # فقط ظرفِ بیرونی؛ بچه‌ها همیشه مرئی‌ان
        if self._open:
            self.refresh_storage()
        self.page.update()

    # ------------------------------------------------------------ فیلدها

    def _fields(self) -> ft.Control:
        lang = self.lang
        s = self.settings
        self.storage_path_text = ft.Text(str(s.get_model_storage_dir()), size=12.5, selectable=True, weight=ft.FontWeight.W_500)
        self.storage_path_text.key = "adv_storage_path"
        self.free_text = ft.Text("", size=12, color=theme.text_secondary(self.page))
        self.free_text.key = "adv_free"

        self.ctx_field = ft.TextField(key="adv_ctx", label=t("ai_setup.adv_ctx_label", lang), width=170, border_radius=10,
                                      value=str(s.ai_context_tokens) if s.ai_context_tokens else "",
                                      hint_text=t("ai_setup.adv_auto", lang))
        self.ctx_note = ft.Text("", size=11.5, color=theme.text_secondary(self.page))
        self.ctx_note.key = "adv_ctx_note"

        self.threads_field = ft.TextField(key="adv_threads", label=t("ai_setup.adv_threads_label", lang), width=170, border_radius=10,
                                          value=str(s.ai_threads) if s.ai_threads else "",
                                          hint_text=t("ai_setup.adv_auto", lang))
        self.threads_note = ft.Text("", size=11.5, color=theme.text_secondary(self.page))
        self.threads_note.key = "adv_threads_note"

        self.gpu_field = ft.TextField(key="adv_gpu", label=t("ai_setup.adv_gpu_label", lang), width=170, border_radius=10,
                                      value=str(s.ai_gpu_layers) if s.ai_gpu_layers else "",
                                      hint_text=t("ai_setup.adv_auto", lang))
        self.gpu_note = ft.Text(t("ai_setup.adv_gpu_hint", lang), size=11.5, color=theme.text_secondary(self.page))
        self.gpu_note.key = "adv_gpu_note"

        self.kill_switch = ft.Switch(key="adv_kill", label=t("ai_setup.adv_kill_label", lang), value=bool(s.ai_kill_switch))
        self.cap_chat_field = ft.TextField(key="adv_cap_chat", label=t("ai_setup.adv_cap_chat_label", lang), width=220, border_radius=10,
                                           value=str(s.max_ai_messages_per_chat_per_day))
        self.cap_total_field = ft.TextField(key="adv_cap_total", label=t("ai_setup.adv_cap_total_label", lang), width=220, border_radius=10,
                                            value=str(s.max_ai_messages_per_day_total))
        self.notice = ft.Text("", key="adv_notice", size=12, visible=False)

        def auto_text(value: int, auto: int) -> str:
            return t("ai_setup.adv_auto_value", lang, n=f"{auto}") if not value else t("ai_setup.adv_manual_value", lang, n=f"{value}")

        self._auto_text = auto_text
        self._refresh_autos()

        save_btn = ft.Button(
            content=ft.Text(t("ai_setup.adv_save", lang), size=14, weight=ft.FontWeight.W_600),
            bgcolor=theme.PRIMARY, color="#FFFFFF", height=42, on_click=self.on_save,
        )
        save_btn.key = "adv_save"

        return ft.Column(
            spacing=12,
            controls=[
                common.section_header(ft.Icons.FOLDER_OPEN_ROUNDED, t("ai_setup.local.storage_label", lang)),
                ft.Row(spacing=8, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    self.storage_path_text,
                    ft.TextButton(t("ai_setup.local.storage_change", lang), icon=ft.Icons.FOLDER_OPEN_ROUNDED,
                                  on_click=self.change_dir, key="adv_storage_btn"),
                ]),
                self.free_text,
                ft.Divider(height=1, color=theme.border_color(self.page)),
                common.section_header(ft.Icons.TUNE_ROUNDED, t("ai_setup.adv_engine_title", lang)),
                ft.Row(spacing=10, wrap=True, controls=[self.ctx_field, self.ctx_note]),
                ft.Row(spacing=10, wrap=True, controls=[self.threads_field, self.threads_note]),
                ft.Row(spacing=10, wrap=True, controls=[self.gpu_field, self.gpu_note]),
                ft.Divider(height=1, color=theme.border_color(self.page)),
                common.section_header(ft.Icons.SHIELD_ROUNDED, t("ai_setup.adv_limits_title", lang)),
                ft.Row(spacing=10, wrap=True, controls=[self.cap_chat_field, self.cap_total_field]),
                self.kill_switch,
                ft.Row(spacing=10, wrap=True, controls=[save_btn]),
                self.notice,
            ],
        )

    def _refresh_autos(self) -> None:
        hw = self.hub.hw()
        entry = model_catalog.get_entry(self.settings.model_id or "")
        if entry is None:
            entry = model_catalog.recommend(hw, path_free_gb=self.hub.path_free_gb(), for_sale=self.hub.for_sale)
        auto_ctx = model_catalog.auto_context_tokens(hw, entry) if entry else 4096
        auto_threads = model_catalog.auto_threads(hw)

        def as_int(raw: str) -> int:
            return int(raw) if (raw or "").strip().isdigit() else 0

        self.ctx_note.value = self._auto_text(as_int(self.ctx_field.value), auto_ctx)
        self.threads_note.value = self._auto_text(as_int(self.threads_field.value), auto_threads)
        layers = as_int(self.gpu_field.value)
        if layers and not ai_engine.gpu_offload_available():
            self.gpu_note.value = t("ai_setup.adv_gpu_no_cuda", self.lang)
        elif layers:
            self.gpu_note.value = t("ai_setup.adv_gpu_hint", self.lang)
        else:
            self.gpu_note.value = t("ai_setup.adv_gpu_auto", self.lang)

    # ------------------------------------------------------------ کارها

    def refresh_storage(self) -> None:
        self.storage_path_text.value = str(self.settings.get_model_storage_dir())
        free = hardware.free_disk_gb_at(self.settings.get_model_storage_dir())
        self.free_text.value = (t("ai_setup.local.free_space", self.lang) + f": {free:.1f} GB") if free is not None else ""

    async def change_dir(self, _e=None) -> None:
        picker = common.get_or_create_file_picker(self.page)
        try:
            selected = await picker.get_directory_path(dialog_title=t("ai_setup.local.storage_change", self.lang))
        except ft.FletUnsupportedPlatformException:
            selected = None  # وب/تست — انتخابِ پوشه فقط روی دسکتاپ
        if selected:
            old_dir = self.settings.get_model_storage_dir()
            old_setting = self.settings.model_storage_path
            self.settings.model_storage_path = str(selected)
            self.save()
            self.refresh_storage()
            self.hub.render()
            self.page.update()
            leftover = self._leftover_model(old_dir, Path(str(selected)))
            if leftover is not None:
                self._ask_move(leftover, Path(str(selected)), old_setting)

    # ---------------------------------------------- مدلِ مانده در پوشه‌ی قبلی (۱٫۲٫۰)

    def _leftover_model(self, old_dir: Path, new_dir: Path):
        """فایلِ مدلِ انتخاب‌شده که در پوشه‌ی قبلی هست ولی در پوشه‌ی تازه نیست؛ وگرنه ``None``."""
        if (getattr(self.settings, "model_file_path", "") or "").strip():
            return None  # فایلِ واردشده‌ی خودِ کاربر
        entry = model_catalog.get_entry(getattr(self.settings, "model_id", "") or "")
        if entry is None:
            return None
        old_file, new_file = Path(old_dir) / entry.filename, Path(new_dir) / entry.filename
        if downloader.is_downloaded(new_file, entry.expected_size):
            return None
        return old_file if downloader.is_downloaded(old_file, entry.expected_size) else None

    def _open_dialog(self, dialog: ft.AlertDialog) -> None:
        show = getattr(self.page, "show_dialog", None)
        if callable(show):
            try:
                show(dialog)
                return
            except Exception:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در _open_dialog", exc_info=True)
        overlay = getattr(self.page, "overlay", None)
        if isinstance(overlay, list):
            overlay.append(dialog)
            self.page.update()

    def _close_dialog(self, dialog: ft.AlertDialog) -> None:
        pop = getattr(self.page, "pop_dialog", None)
        if callable(pop):
            try:
                pop()
                return
            except Exception:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در _close_dialog", exc_info=True)
        dialog.open = False
        self.page.update()

    def _ask_move(self, old_file: Path, new_dir: Path, old_setting: str) -> None:
        lang = self.lang
        entry = model_catalog.get_entry(self.settings.model_id)
        size_text = f"{old_file.stat().st_size / (1024 ** 3):.1f} GB" if old_file.exists() else ""

        def keep(_e=None) -> None:
            self._close_dialog(dialog)
            self.settings.model_file_path = str(old_file)  # همان فایل با همان مسیر کار می‌کند؛ دانلودِ تازه به پوشه‌ی جدید
            self.save()
            self.refresh_storage()
            self.hub.render()
            self._show(t("model_move.kept", lang), True)
            self.page.update()

        def revert(_e=None) -> None:
            self._close_dialog(dialog)
            self.settings.model_storage_path = old_setting
            self.save()
            self.refresh_storage()
            self.hub.render()
            self._show(t("model_move.reverted", lang), True)
            self.page.update()

        def do_move(_e=None) -> None:
            self._close_dialog(dialog)
            self._run_move(old_file, new_dir)

        dialog = ft.AlertDialog(
            key="model_move_dialog",
            modal=True,
            title=ft.Text(t("model_move.title", lang), weight=ft.FontWeight.W_700),
            content=ft.Text(t("model_move.body", lang, name=getattr(entry, "name", old_file.name), size=size_text, old=str(old_file.parent)), size=13, selectable=True),
            actions=[
                ft.FilledButton(key="model_move_do", content=t("model_move.do_move", lang), on_click=do_move),
                ft.OutlinedButton(key="model_move_keep", content=t("model_move.keep", lang), on_click=keep),
                ft.TextButton(key="model_move_cancel", content=t("model_move.cancel", lang), on_click=revert),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self._open_dialog(dialog)

    def _run_move(self, old_file: Path, new_dir: Path) -> None:
        lang = self.lang
        if getattr(self, "_moving", False):
            return
        self._moving = True

        def progress(done: int, total: int) -> None:
            pct = int(done * 100 / total) if total else 0
            if pct != getattr(self, "_last_pct", -1):
                self._last_pct = pct

                def paint() -> None:
                    self._show(t("model_move.moving", lang, pct=pct), True)
                    self.page.update()

                common.run_on_ui(self.page, paint)  # از تردِ کپی مستقیم نقاشی نمی‌کنیم (۱٫۲٫۱)

        def work() -> None:
            failure = None
            try:
                model_mover.move_model(old_file, new_dir, progress=progress)
            except model_mover.MoveError as exc:
                key = f"model_move.err.{exc.code}"
                reason = t(key, lang) if exc.code in ("no_space", "not_writable", "cancelled") else t("model_move.err.other", lang)
                failure = t("model_move.error", lang, reason=reason)
            except Exception:  # noqa: BLE001 — خطای ناشناخته هم باید قفلِ «در حالِ انتقال» را باز کند
                logger.warning("انتقالِ مدل ناموفق بود", exc_info=True)
                failure = t("model_move.error", lang, reason=t("model_move.err.other", lang))

            def paint() -> None:
                self._moving = False
                if failure is not None:
                    self._show(failure, False)
                else:
                    self.hub.render()
                    self.refresh_storage()
                    self._show(t("model_move.done", lang), True)
                    self._ask_delete_old(old_file)
                self.page.update()

            common.run_on_ui(self.page, paint)

        threading.Thread(target=work, name="smart-business-model-move", daemon=True).start()

    def _ask_delete_old(self, old_file: Path) -> None:
        lang = self.lang
        size_text = f"{old_file.stat().st_size / (1024 ** 3):.1f} GB" if old_file.exists() else ""

        def yes(_e=None) -> None:
            self._close_dialog(dialog)
            if model_mover.delete_source(old_file):
                self._show(t("model_move.deleted", lang), True)
            self.page.update()

        def no(_e=None) -> None:
            self._close_dialog(dialog)

        dialog = ft.AlertDialog(
            key="model_delete_dialog",
            modal=True,
            title=ft.Text(t("model_move.delete_title", lang), weight=ft.FontWeight.W_700),
            content=ft.Text(t("model_move.delete_body", lang, size=size_text), size=13),
            actions=[
                ft.OutlinedButton(key="model_delete_no", content=t("model_move.delete_no", lang), on_click=no),
                ft.TextButton(key="model_delete_yes", content=t("model_move.delete_yes", lang), on_click=yes),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self._open_dialog(dialog)

    def on_save(self, _e=None) -> None:
        lang = self.lang
        spec = (
            (self.ctx_field, t("ai_setup.adv_ctx_label", lang), 0, 131072),
            (self.threads_field, t("ai_setup.adv_threads_label", lang), 0, 256),
            (self.gpu_field, t("ai_setup.adv_gpu_label", lang), 0, 999),
            (self.cap_chat_field, t("ai_setup.adv_cap_chat_label", lang), 0, 1_000_000),
            (self.cap_total_field, t("ai_setup.adv_cap_total_label", lang), 0, 10_000_000),
        )
        values = {}
        for field, label, lo, hi in spec:
            raw = (field.value or "").strip()
            if raw == "":
                values[field.key] = 0
                continue
            if not raw.isdigit() or not lo <= int(raw) <= hi:
                self._show(t("ai_setup.adv_bad", lang, label=label), False)
                self.page.update()
                return
            values[field.key] = int(raw)
        self.settings.ai_context_tokens = values["adv_ctx"]
        self.settings.ai_threads = values["adv_threads"]
        self.settings.ai_gpu_layers = values["adv_gpu"]
        self.settings.max_ai_messages_per_chat_per_day = values["adv_cap_chat"]
        self.settings.max_ai_messages_per_day_total = values["adv_cap_total"]
        self.settings.ai_kill_switch = bool(self.kill_switch.value)
        self.save()
        self._refresh_autos()
        self.hub.render()
        self._show(t("ai_setup.adv_saved", lang), True)
        self.page.update()

    def _show(self, text: str, ok: bool) -> None:
        self.notice.value = text
        self.notice.color = theme.SUCCESS if ok else theme.DANGER
        self.notice.visible = bool(text)
