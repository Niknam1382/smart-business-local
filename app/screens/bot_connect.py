"""
صفحه‌ی «اتصال ربات‌ها» — فقط **تلگرام**: توکن، تست اتصال، پروکسی‌های اختیاری،
وضعیت زنده‌ی ربات، و دکمه‌ی روشن/خاموش/راه‌اندازی مجدد.

بله دیگر پیام‌رسانِ ربات نیست (نسخه‌ی ۱.۰.۰): فقط درگاهِ پرداختِ «بله‌پی» است و
اعتبارنامه‌هایش در کارت «تنظیمات پرداخت» (صفحه‌ی سفارش‌ها) وارد می‌شه. اگر بله‌پی
روشن باشه ولی هنوز کامل نشده باشه، همین‌جا یک راهنمایِ کوتاه نشون داده می‌شه.

اصول:
- هر تغییر (توکن، فعال/غیرفعال، پروکسی) فوراً رمزنگاری و ذخیره می‌شه. اگه
  ربات‌ها همون لحظه روشن باشن، یه هشدار + دکمه‌ی «اعمال تغییرات» نشون داده
  می‌شه؛ خودکار ری‌استارت نمی‌کنیم (وسط تایپ توکن، اتصال قطع نشه).
- کارهای شبکه‌ای (تست، روشن/خاموش) با ``page.run_thread`` انجام می‌شن، نه روی
  ترد رابط.
- وضعیت هر ربات هر ~۱.۵ ثانیه از ``manager.get_status()`` خونده می‌شه
  (LiveRefresher)؛ ترد ربات هیچ‌وقت مستقیم به کنترل‌های Flet دست نمی‌زنه.
- پیام‌های خطا از روی ``error_code`` به متن دوزبانه تبدیل می‌شن.

``build`` دو چیز برمی‌گردونه: کنترل صفحه و تابع پاک‌سازی (توقف به‌روزرسانی
زنده) که main.py هنگام ترک صفحه صدا می‌زنه.
"""

from __future__ import annotations

import asyncio
from typing import Callable

import flet as ft

from app import theme
from app.core import jalali
from app.core.adapter_common import (
    ERR_UNEXPECTED,
    STATE_CONNECTED,
    STATE_CONNECTING,
    STATE_ERROR,
    AdapterStatus,
)
from app.core import model_catalog, proxy_subscription
from app.core.bot_manager import BotManagerError
from app.core.proxy_pool import (
    ProxyFormatError,
    mask_credentials,
    normalize_proxy,
    parse_proxy_text,
    probe_bare_candidates,
    proxy_config_from_text,
)
from app.i18n import STRINGS, t
from app.screens.common import StatusChip, card, page_header, run_on_ui, section_header
from app.screens import ai_mode_banners
from app.screens.live import LiveRefresher
from app.screens.common import fit_width
import logging
from types import SimpleNamespace

logger = logging.getLogger(__name__)


PLATFORMS = ("telegram", "bale")  # قلم ۲۴: بله هم پیام‌رسانِ ربات است، هم (جدا از این) درگاهِ پرداخت
_ICONS = {"telegram": ft.Icons.SEND_ROUNDED, "bale": ft.Icons.CHAT_BUBBLE_ROUNDED}
# هر پیام‌رسان توکن/سوییچِ خودش را دارد؛ هیچ‌کدام از دیگری نتیجه نمی‌گیرد (بله‌پی در این جدول نیست)
_FIELDS = {
    "telegram": {"get": "get_telegram_token", "set": "set_telegram_token", "enabled": "telegram_enabled", "ai": "telegram_ai"},
    "bale": {"get": "get_bale_chat_token", "set": "set_bale_chat_token", "enabled": "bale_chat_enabled", "ai": "bale_chat_ai"},
}


def error_text(platform: str, status: AdapterStatus, lang: str) -> str:
    """پیام دوزبانه‌ی خطا از روی کد؛ اگه کدی نبود، متن فارسی خام هسته."""
    if status.error_code:
        for key in (f"bots.err.{status.error_code}.{platform}", f"bots.err.{status.error_code}"):
            if key in STRINGS:
                return t(key, lang)
    return status.error or ""


def _build_part1(ctx):
    lang = ctx.lang
    manager = ctx.manager
    page = ctx.page
    save_callback = ctx.save_callback
    settings = ctx.settings
    ui = {
        "busy": None,  # None | "starting" | "stopping"
        "needs_restart": False,
        "run_error": "",
        "testing": {p: False for p in PLATFORMS},
        "test": {p: None for p in PLATFORMS},  # (متن، رنگ)
    }
    ctx.ui = ui
    last = {"snap": None}
    ctx.last = last

    # ------------------------------------------------------------ توکن/پروکسی
    def get_token(platform: str = "telegram") -> str:
        return getattr(settings, _FIELDS[platform]["get"])()
    ctx.get_token = get_token

    def mark_dirty() -> None:
        if manager.is_running():
            ui["needs_restart"] = True
    ctx.mark_dirty = mark_dirty

    token_fields = {
        p: ft.TextField(
            key=f"{p}_token",
            label=t("bots.token_label", lang),
            hint_text=t("bots.token_hint", lang),
            value=get_token(p),
            password=True,
            can_reveal_password=True,
            prefix_icon=ft.Icons.VPN_KEY_ROUNDED,
            text_align=ft.TextAlign.LEFT,
            border_radius=10,
            expand=True,
        )
        for p in PLATFORMS
    }
    ctx.token_fields = token_fields
    proxy_field = ft.TextField(
        key="telegram_proxy",
        label=t("bots.proxy.label", lang),
        hint_text=t("bots.proxy.hint", lang),
        value=settings.get_telegram_proxy(),
        multiline=True,
        min_lines=2,
        max_lines=8,
        text_align=ft.TextAlign.LEFT,
        border_radius=10,
    )
    ctx.proxy_field = proxy_field
    proxy_status = ft.Text("", key="proxy_status", size=12, color=theme.text_secondary(page))
    ctx.proxy_status = proxy_status
    proxy_rank_result = ft.Text("", key="proxy_rank_result", size=12)
    ctx.proxy_rank_result = proxy_rank_result

    def refresh_proxy_status() -> None:
        """خلاصه‌ی زنده‌ی فیلد: چندتا پروکسیِ معتبر + اولین خطاها (با پیامِ فارسیِ روشن)."""
        text = proxy_field.value or ""
        parsed = parse_proxy_text(text)
        if not parsed.urls and not parsed.errors:
            proxy_status.value = ""
        else:
            count = len(parsed.urls)
            message = t("bots.proxy.summary", lang, count=count, plural="y" if count == 1 else "ies")
            if count >= 2:
                message += t("bots.proxy.summary_auto", lang)
            if parsed.errors:
                number, raw, reason = parsed.errors[0]
                detail = f"«{raw[:28]}» — {reason}"
                message += t("bots.proxy.summary_errors", lang, n=len(parsed.errors), detail=detail)
            proxy_status.value = message
            proxy_status.color = theme.DANGER if (parsed.errors and not parsed.urls) else theme.text_secondary(page)
    ctx.refresh_proxy_status = refresh_proxy_status

    refresh_proxy_status()

    # ---- اشتراکِ پروکسی (R6): لینکِ خودِ کاربر؛ هرگز لیستِ عمومیِ رایگان ----
    _SUB = {
        "title": ("اشتراکِ پروکسی (اختیاری)", "Proxy subscription (optional)"),
        "url": ("لینکِ اشتراک (فقط لینکی که خودت داری؛ هر خط یک پروکسی)", "Subscription link (your own; one proxy per line)"),
        "hours": ("به‌روزرسانیِ خودکار هر ... ساعت (۰ = فقط دستی)", "Auto-refresh every ... hours (0 = manual only)"),
        "now": ("به‌روزرسانیِ همین الان", "Refresh now"),
        "never": ("هنوز دریافت نشده", "Not fetched yet"),
        "updated": ("آخرین به‌روزرسانی: {when}", "Last refresh: {when}"),
        "error": ("آخرین خطا: {err}", "Last error: {err}"),
        "current": ("پروکسیِ فعلی: {p}", "Current proxy: {p}"),
        "direct": ("اتصالِ مستقیم/ربات خاموش", "direct / bot not running"),
        "events": ("جابه‌جایی‌های اخیر", "Recent switches"),
        "restart": ("برای اعمالِ لیستِ جدید ربات رو ری‌استارت کن.", "Restart the bot to apply the new list."),
        "bad": ("عددِ ساعت نامعتبره.", "Invalid number of hours."),
    }

    def SB(key: str, **kw) -> str:
        fa, en = _SUB[key]
        text = en if lang == "en" else fa
        return text.format(**kw) if kw else text
    ctx.SB = SB

    sub_url = ft.TextField(key="proxy_sub_url", label=SB("url"), value=settings.get_telegram_proxy_sub_url(), password=True, can_reveal_password=True,
                           text_align=ft.TextAlign.LEFT, border_radius=10)
    ctx.sub_url = sub_url
    sub_hours = ft.TextField(key="proxy_sub_hours", label=SB("hours"), value=str(settings.telegram_proxy_sub_hours), border_radius=10, width=fit_width(page, 300))
    ctx.sub_hours = sub_hours
    sub_status = ft.Text("", key="proxy_sub_status", size=12, color=theme.text_secondary(page))
    ctx.sub_status = sub_status
    proxy_info = ft.Text("", key="proxy_info", size=12, color=theme.text_secondary(page))

    def refresh_sub_status(extra: str = "") -> None:
        lines = []
        if extra:
            lines.append(extra)
        ts = int(settings.telegram_proxy_sub_updated_ts or 0)
        lines.append(SB("updated", when=jalali.format_dt(ts)) if ts else SB("never"))
        if settings.telegram_proxy_sub_error:
            lines.append(SB("error", err=settings.telegram_proxy_sub_error))
        info = manager.telegram_proxy_info() if hasattr(manager, "telegram_proxy_info") else {"current": "", "events": [], "restart_pending": False}
        lines.append(SB("current", p=info["current"] or SB("direct")))
        if info["events"]:
            import time as _time

            lines.append(SB("events") + ": " + " | ".join(f"{_time.strftime('%H:%M', _time.localtime(ts_))} {old or '·'} → {new}" for ts_, old, new, _why in info["events"][-5:]))
        if info.get("restart_pending"):
            lines.append("⚠️ " + SB("restart"))
        sub_status.value = "\n".join(lines)
        proxy_info.value = ""
    ctx.refresh_sub_status = refresh_sub_status

    def save_sub(e=None) -> None:
        url = (sub_url.value or "").strip()
        warning = ""
        if url:
            try:
                url, warning = proxy_subscription.validate_url(url)
            except proxy_subscription.SubscriptionError as exc:
                refresh_sub_status("⚠️ " + str(exc))
                page.update()
                return
        digits = (sub_hours.value or "0").strip()
        if not digits.isdigit() or int(digits) > 168:
            refresh_sub_status("⚠️ " + SB("bad"))
            page.update()
            return
        settings.set_telegram_proxy_sub_url(url)
        settings.telegram_proxy_sub_hours = int(digits)
        save_callback()
        refresh_sub_status(warning)
        page.update()

    def refresh_sub_now(e=None) -> None:
        save_sub()

        def work() -> None:
            outcome = manager.refresh_proxy_subscription_sync()
            run_on_ui(page, lambda: (refresh_sub_status(outcome), page.update()))  # نقاشی روی حلقه‌ی رابط (۱٫۲٫۲)

        page.run_thread(work)

    sub_url.on_blur = sub_hours.on_blur = save_sub
    sub_now_button = ft.OutlinedButton(key="proxy_sub_now", content=SB("now"), icon=ft.Icons.REFRESH_ROUNDED, on_click=refresh_sub_now)
    ctx.sub_now_button = sub_now_button


def _build_part2(ctx):
    get_token = ctx.get_token
    lang = ctx.lang
    mark_dirty = ctx.mark_dirty
    page = ctx.page
    proxy_field = ctx.proxy_field
    proxy_rank_result = ctx.proxy_rank_result
    refresh_proxy_status = ctx.refresh_proxy_status
    refresh_sub_status = ctx.refresh_sub_status
    save_callback = ctx.save_callback
    settings = ctx.settings
    token_fields = ctx.token_fields
    ui = ctx.ui
    refresh_sub_status()

    def save_token(platform: str) -> None:
        new = (token_fields[platform].value or "").strip()
        if new == get_token(platform):
            return
        getattr(settings, _FIELDS[platform]["set"])(new)
        save_callback()
        mark_dirty()
        ui["test"][platform] = None
        ctx.render()
    ctx.save_token = save_token

    def save_proxy() -> None:
        new = (proxy_field.value or "").strip()
        refresh_proxy_status()
        if new == settings.get_telegram_proxy():
            return
        settings.set_telegram_proxy(new)
        save_callback()
        mark_dirty()
        ui["test"]["telegram"] = None
        ctx.render()
    ctx.save_proxy = save_proxy

    for p in PLATFORMS:
        token_fields[p].on_blur = lambda e, p=p: save_token(p)
        token_fields[p].on_submit = lambda e, p=p: save_token(p)
    proxy_field.on_blur = lambda e: save_proxy()

    def on_proxy_change(e=None) -> None:
        refresh_proxy_status()
        page.update()

    proxy_field.on_change = on_proxy_change  # چندخطی: Enter خط جدیده، پس ذخیره روی blur/تست/رتبه‌بندی

    def on_rank_proxies(e=None) -> None:
        """هر پروکسی رو (از طریقِ اتصال به تلگرام) می‌آزماید و لیست رو سریع‌ترین‌ها-اول مرتب می‌کنه."""
        lines = [
            ln.strip() for ln in (proxy_field.value or "").splitlines() if ln.strip() and not ln.strip().startswith("#")
        ]
        valid = []
        for ln in lines:
            try:
                normalize_proxy(ln)
                valid.append(ln)
            except ProxyFormatError:
                pass
        if not valid:
            proxy_rank_result.value = t("bots.proxy.rank_empty", lang)
            proxy_rank_result.color = theme.DANGER
            page.update()
            return
        proxy_rank_result.value = t("bots.proxy.ranking", lang)
        proxy_rank_result.color = theme.text_secondary(page)
        rank_button.disabled = True
        page.update()

        def worker() -> None:
            try:
                results = asyncio.run(probe_bare_candidates(valid))
            except Exception:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در worker", exc_info=True)
                results = {}
            ranked = sorted(results.items(), key=lambda kv: (kv[1] is None, kv[1] if kv[1] is not None else 0.0))
            alive = sum(1 for _, ms in ranked if ms is not None)

            def paint() -> None:  # نقاشی فقط روی حلقه‌ی رابط (۱٫۲٫۲)
                if ranked:
                    proxy_field.value = "\n".join(url for url, _ in ranked)
                    save_proxy()
                if alive:
                    detail = "  ".join(
                        f"{'✓' if ms is not None else '✗'} {mask_credentials(url)}"
                        + (f" {ms:.0f}ms" if ms is not None else "")
                        for url, ms in ranked[:4]
                    )
                    proxy_rank_result.value = t("bots.proxy.rank_done", lang, ok=alive, total=len(ranked)) + "  " + detail
                    proxy_rank_result.color = theme.SUCCESS
                else:
                    proxy_rank_result.value = t("bots.proxy.rank_none", lang)
                    proxy_rank_result.color = theme.DANGER
                rank_button.disabled = False
                page.update()

            run_on_ui(page, paint)

        page.run_thread(worker)

    rank_button = ft.OutlinedButton(
        key="proxy_rank",
        content=t("bots.proxy.rank", lang),
        icon=ft.Icons.SPEED_ROUNDED,
        on_click=on_rank_proxies,
    )
    ctx.rank_button = rank_button

    # ---------------------------------------------------------- فعال/غیرفعال
    def on_enabled(platform: str, value: bool) -> None:
        setattr(settings, _FIELDS[platform]["enabled"], bool(value))
        save_callback()
        mark_dirty()
        ctx.render()

    def on_ai(platform: str, value: bool) -> None:
        """قلم ۲۴: هوش مصنوعیِ هر پیام‌رسان مستقل از پیام‌رسانِ دیگر (و مستقل از درگاه) خاموش می‌شه."""
        setattr(settings, _FIELDS[platform]["ai"], bool(value))
        save_callback()
        ctx.render()

    enabled_switches = {
        p: ft.Switch(
            key=f"{p}_enabled",
            label=t("bots.enabled", lang),
            value=bool(getattr(settings, _FIELDS[p]["enabled"])),
            active_color=theme.SUCCESS,
            on_change=lambda e, p=p: on_enabled(p, e.control.value),
        )
        for p in PLATFORMS
    }
    ctx.enabled_switches = enabled_switches
    ai_switches = {
        p: ft.Switch(
            key=f"{p}_ai",
            label=t("bots.ai", lang),
            value=bool(getattr(settings, _FIELDS[p]["ai"], True)),
            active_color=theme.PRIMARY,
            on_change=lambda e, p=p: on_ai(p, e.control.value),
        )
        for p in PLATFORMS
    }
    ctx.ai_switches = ai_switches


def _build_part3(ctx):
    lang = ctx.lang
    manager = ctx.manager
    page = ctx.page
    proxy_field = ctx.proxy_field
    save_callback = ctx.save_callback
    save_proxy = ctx.save_proxy
    save_token = ctx.save_token
    settings = ctx.settings
    token_fields = ctx.token_fields
    ui = ctx.ui

    # -------------------------------------------------------------- تست اتصال
    def on_test(platform: str) -> None:
        token = (token_fields[platform].value or "").strip()
        if not token:
            ui["test"][platform] = (t("bots.token_empty", lang), theme.DANGER)
            ctx.render()
            return
        proxy = (proxy_field.value or "").strip() if platform == "telegram" else ""
        ui["testing"][platform] = True
        ui["test"][platform] = (t("bots.testing", lang), theme.text_secondary(page))
        ctx.render()

        def worker() -> None:
            from app.core import telegram_adapter  # دیر-import: aiogram را فقط وقتی کاربر «تست» می‌زند بار می‌کنیم

            api_base = telegram_adapter.BALE_API_BASE if platform == "bale" else ""
            try:
                single, pool = proxy_config_from_text(proxy)
                extra = {"api_base": api_base} if api_base else {}  # تلگرام همان فراخوانِ قبلی می‌ماند
                if pool is not None:
                    result = asyncio.run(telegram_adapter.check_token_via_proxies(token, pool.urls, **extra))
                else:
                    result = asyncio.run(telegram_adapter.check_token(token, single, **extra))
            except Exception as exc:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در worker", exc_info=True)
                result = AdapterStatus(state=STATE_ERROR, error=str(exc)[:200], error_code=ERR_UNEXPECTED)
            def paint() -> None:  # نقاشی فقط روی حلقه‌ی رابط (۱٫۲٫۲)
                ui["testing"][platform] = False
                if result.connected:
                    # تست موفق یعنی توکن (و پروکسی) درسته → همون‌جا ذخیره می‌شه
                    if platform == "telegram":
                        save_proxy()
                    save_token(platform)
                    ui["test"][platform] = (
                        "✓ " + t("bots.test_ok", lang, username=result.username or "?"),
                        theme.SUCCESS,
                    )
                else:
                    ui["test"][platform] = ("✗ " + error_text(platform, result, lang), theme.DANGER)
                ctx.render()

            run_on_ui(page, paint)

        page.run_thread(worker)

    test_buttons = {
        p: ft.Button(
            key=f"{p}_test",
            content=t("bots.test", lang),
            icon=ft.Icons.WIFI_TETHERING_ROUNDED,
            bgcolor=theme.PRIMARY,
            color="#FFFFFF",
            on_click=lambda e, p=p: on_test(p),
        )
        for p in PLATFORMS
    }
    ctx.test_buttons = test_buttons
    test_results = {p: ft.Text("", size=13, expand=True) for p in PLATFORMS}
    ctx.test_results = test_results
    chips = {p: StatusChip(t("bots.status.stopped", lang), theme.text_secondary(page)) for p in PLATFORMS}
    ctx.chips = chips
    platform_errors = {p: ft.Text("", size=12, color=theme.DANGER, visible=False) for p in PLATFORMS}
    ctx.platform_errors = platform_errors

    # ------------------------------------------------------ روشن/خاموش‌کردن
    def on_run(e=None) -> None:
        if ui["busy"]:
            return
        running = manager.is_running()
        has_targets = bool(manager.enabled_platforms())
        if running and ui["needs_restart"] and has_targets:
            action = "restart"
        elif running:
            action = "stop"
        elif has_targets:
            action = "start"
        else:
            ui["run_error"] = t("bots.run.no_token", lang)
            ctx.render()
            return
        ui["busy"] = "stopping" if action == "stop" else "starting"
        ui["run_error"] = ""
        ctx.render()

        def worker() -> None:
            error = None
            try:
                if action == "stop":
                    manager.stop()
                elif action == "restart":
                    manager.restart()
                else:
                    manager.start()
            except BotManagerError as exc:
                error = str(exc)
            except Exception as exc:  # noqa: BLE001
                logger.debug("خطایِ نادیده‌گرفته‌شده در worker", exc_info=True)
                error = str(exc)[:200]

            def paint() -> None:  # نقاشی فقط روی حلقه‌ی رابط (۱٫۲٫۲)
                if error is None:
                    ui["needs_restart"] = False
                else:
                    ui["run_error"] = error
                ui["busy"] = None
                ctx.render()

            run_on_ui(page, paint)

        page.run_thread(worker)

    run_status_text = ft.Text("", size=14, weight=ft.FontWeight.W_500)
    ctx.run_status_text = run_status_text
    run_button = ft.Button(
        key="run_button",
        content=t("bots.run.start", lang),
        icon=ft.Icons.PLAY_ARROW_ROUNDED,
        bgcolor=theme.ACCENT_DARK,
        color="#FFFFFF",
        on_click=on_run,
    )
    ctx.run_button = run_button
    restart_note = ft.Text(
        t("bots.run.needs_restart", lang), size=12, color=theme.ACCENT_DARK, visible=False
    )
    ctx.restart_note = restart_note
    run_error_text = ft.Text("", size=12, color=theme.DANGER, visible=False)
    ctx.run_error_text = run_error_text
    # ۱٫۲٫۲: مدلِ زیرِ ۱ میلیارد پارامتر برایِ جواب‌دادن به مشتری کافی نیست؛ پیش از روشن‌کردنِ ربات صریح بگو
    _entry = model_catalog.get_entry(getattr(settings, "model_id", "") or "")
    trial_model_note = ft.Text(
        t("bots.trial_model_warning", lang), key="trial_model_warning", size=12.5, color=theme.WARNING,
        visible=model_catalog.is_trial_only(_entry) and not settings.model_file_path,
    )
    ctx.trial_model_note = trial_model_note

    def on_autostart(value: bool) -> None:
        settings.bot_autostart = bool(value)
        save_callback()

    autostart_switch = ft.Switch(
        key="autostart",
        label=t("bots.autostart", lang),
        value=bool(settings.bot_autostart),
        active_color=theme.SUCCESS,
        on_change=lambda e: on_autostart(e.control.value),
    )
    ctx.autostart_switch = autostart_switch


def _build_part4(ctx):
    SB = ctx.SB
    ai_switches = ctx.ai_switches
    chips = ctx.chips
    enabled_switches = ctx.enabled_switches
    lang = ctx.lang
    last = ctx.last
    manager = ctx.manager
    page = ctx.page
    platform_errors = ctx.platform_errors
    proxy_field = ctx.proxy_field
    proxy_rank_result = ctx.proxy_rank_result
    proxy_status = ctx.proxy_status
    rank_button = ctx.rank_button
    restart_note = ctx.restart_note
    run_button = ctx.run_button
    run_error_text = ctx.run_error_text
    run_status_text = ctx.run_status_text
    settings = ctx.settings
    sub_hours = ctx.sub_hours
    sub_now_button = ctx.sub_now_button
    sub_status = ctx.sub_status
    sub_url = ctx.sub_url
    test_buttons = ctx.test_buttons
    test_results = ctx.test_results
    token_fields = ctx.token_fields
    ui = ctx.ui

    # -------------------------------------------------------------- رندر زنده
    def snapshot() -> tuple:
        status = manager.get_status()
        return (
            status.running,
            tuple((p, s.state, s.username, s.error_code, s.error) for p, s in sorted(status.platforms.items())),
            ui["busy"],
            ui["needs_restart"],
            ui["run_error"],
            tuple(ui["testing"].values()),
            tuple(ui["test"].values()),
        )

    def render(update: bool = True) -> None:
        status = manager.get_status()
        last["snap"] = snapshot()

        running, busy = status.running, ui["busy"]
        if busy == "starting":
            run_status_text.value = t("bots.run.starting", lang)
        elif busy == "stopping":
            run_status_text.value = t("bots.run.stopping", lang)
        else:
            run_status_text.value = t("bots.run.running" if running else "bots.run.stopped", lang)
        run_status_text.color = theme.SUCCESS if running and not busy else None

        if running and ui["needs_restart"] and manager.enabled_platforms():
            run_button.content, run_button.icon = t("bots.run.restart", lang), ft.Icons.REFRESH_ROUNDED
        elif running:
            run_button.content, run_button.icon = t("bots.run.stop", lang), ft.Icons.STOP_ROUNDED
        else:
            run_button.content, run_button.icon = t("bots.run.start", lang), ft.Icons.PLAY_ARROW_ROUNDED
        run_button.bgcolor = theme.DANGER if (running and not ui["needs_restart"]) else theme.ACCENT_DARK
        run_button.disabled = bool(busy)
        restart_note.visible = bool(running and ui["needs_restart"])
        run_error_text.value = ui["run_error"]
        run_error_text.visible = bool(ui["run_error"])

        for p in PLATFORMS:
            st = status.platforms.get(p) or AdapterStatus()
            if st.state == STATE_CONNECTED:
                text = (
                    t("bots.status.connected", lang, username=st.username)
                    if st.username
                    else t("bots.status.connected_anon", lang)
                )
                chips[p].set(text, theme.SUCCESS)
            elif st.state == STATE_CONNECTING:
                chips[p].set(t("bots.status.connecting", lang), theme.ACCENT)
            elif st.state == STATE_ERROR:
                chips[p].set(t("bots.status.error", lang), theme.DANGER)
            else:
                chips[p].set(t("bots.status.stopped", lang), theme.text_secondary(page))

            shown = error_text(p, st, lang) if st.state in (STATE_CONNECTING, STATE_ERROR) else ""
            platform_errors[p].value = shown
            platform_errors[p].visible = bool(shown)
            platform_errors[p].color = theme.DANGER if st.state == STATE_ERROR else theme.ACCENT_DARK

            result = ui["test"][p]
            test_results[p].value, test_results[p].color = result if result else ("", None)
            test_buttons[p].disabled = ui["testing"][p]

        if update:
            page.update()
    ctx.render = render

    def tick() -> None:
        if snapshot() != last["snap"]:
            render()
    ctx.tick = tick

    # ------------------------------------------------------------ چیدمان صفحه
    def platform_card(platform: str) -> ft.Control:
        # بله پروکسی نمی‌خواهد (داخلِ ایران در دسترس است)؛ جای آن یک خطِ توضیح می‌آید که
        # چتِ بله هیچ ربطی به درگاهِ بله‌پی ندارد (قلم ۲۴).
        middle: list = [
            ft.ExpansionTile(
                title=ft.Text(t("bots.proxy.title", lang), size=13, weight=ft.FontWeight.W_500),
                expanded=bool(settings.get_telegram_proxy() or settings.get_telegram_proxy_sub_url()),
                controls=[
                    ft.Container(
                        padding=ft.Padding.only(left=8, right=8, bottom=12),
                        content=ft.Column(
                            spacing=8,
                            controls=[
                                proxy_field,
                                proxy_status,
                                ft.Row(spacing=12, controls=[rank_button, ft.Container(content=proxy_rank_result, expand=True)]),
                                ft.Text(t("bots.proxy.help", lang), size=12, color=theme.text_secondary(page)),
                                ft.Text(SB("title"), size=13, weight=ft.FontWeight.W_500),
                                sub_url,
                                ft.Row(spacing=12, wrap=True, controls=[sub_hours, sub_now_button]),
                                sub_status,
                            ],
                        ),
                    )
                ],
            ),
        ] if platform == "telegram" else [
            ft.Text(t("bots.bale.chat_note", lang), size=12, color=theme.text_secondary(page)),
        ]
        controls: list[ft.Control] = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[section_header(_ICONS[platform], t(f"bots.{platform}", lang)), chips[platform].control],
            ),
            ft.Row(controls=[token_fields[platform]]),
            ft.Text(t(f"bots.{platform}.howto", lang), size=12, color=theme.text_secondary(page)),
            *middle,
            ft.Row(
                spacing=12,
                controls=[enabled_switches[platform], test_buttons[platform], test_results[platform]],
            ),
            ft.Row(spacing=12, controls=[ai_switches[platform]]),
            ft.Text(t("bots.ai.note", lang), size=11.5, color=theme.text_secondary(page)),
            platform_errors[platform],
        ]
        return card(page, ft.Column(spacing=12, controls=controls))
    ctx.platform_card = platform_card

    # ------------------- بله‌پی: فقط راهنما (اعتبارنامه‌هایش صفحه‌یِ پرداخت است) ----
    bale_pay_needed = settings.bale_pay_enabled and not settings.bale_pay_configured()
    bale_pay_note = ft.Container(
        key="bots_balepay_note",
        visible=bool(bale_pay_needed),
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        border_radius=12,
        bgcolor=theme.alpha(theme.ACCENT, 0x14),
        border=ft.Border.all(1, theme.ACCENT_DARK),
        content=ft.Row(
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Icon(ft.Icons.PAYMENTS_OUTLINED, size=18, color=theme.ACCENT_DARK),
                ft.Text(t("bots.balepay.pointer", lang), size=12.5, color=theme.ACCENT_DARK, expand=True),
            ],
        ),
    )
    ctx.bale_pay_note = bale_pay_note

    # -------------------------------------------------------------- حافظه
    _HISTORY_OPTIONS = ["5", "10", "20", "40", "80"]
    ctx._HISTORY_OPTIONS = _HISTORY_OPTIONS


def _build_part5(ctx):
    _HISTORY_OPTIONS = ctx._HISTORY_OPTIONS
    autostart_switch = ctx.autostart_switch
    bale_pay_note = ctx.bale_pay_note
    lang = ctx.lang
    page = ctx.page
    platform_card = ctx.platform_card
    render = ctx.render
    restart_note = ctx.restart_note
    run_button = ctx.run_button
    run_error_text = ctx.run_error_text
    run_status_text = ctx.run_status_text
    save_callback = ctx.save_callback
    settings = ctx.settings
    tick = ctx.tick
    trial_model_note = ctx.trial_model_note
    _EXPIRE_OPTIONS = [
        ("0", "bots.memory.expire_never"),
        ("1", "bots.memory.expire_1h"),
        ("6", "bots.memory.expire_6h"),
        ("24", "bots.memory.expire_24h"),
        ("72", "bots.memory.expire_72h"),
    ]

    def on_history_change(e) -> None:
        settings.memory_history_limit = int(e.control.value)
        save_callback()

    def on_expire_change(e) -> None:
        settings.memory_expire_hours = int(e.control.value)
        save_callback()

    history_dropdown = ft.Dropdown(
        key="memory_history_limit",
        label=t("bots.memory.history_label", lang),
        value=str(settings.memory_history_limit),
        options=[
            ft.DropdownOption(key=v, text=f"{v} {t('bots.memory.messages_suffix', lang)}") for v in _HISTORY_OPTIONS
        ],
        on_select=on_history_change,
        border_radius=10,
        width=230,
    )
    expire_dropdown = ft.Dropdown(
        key="memory_expire_hours",
        label=t("bots.memory.expire_label", lang),
        value=str(settings.memory_expire_hours),
        options=[ft.DropdownOption(key=v, text=t(label_key, lang)) for v, label_key in _EXPIRE_OPTIONS],
        on_select=on_expire_change,
        border_radius=10,
        width=230,
    )
    memory_card = card(
        page,
        ft.Column(
            spacing=12,
            controls=[
                section_header(ft.Icons.MEMORY_ROUNDED, t("bots.memory.title", lang)),
                ft.Text(t("bots.memory.subtitle", lang), size=12, color=theme.text_secondary(page)),
                ft.Row(spacing=16, wrap=True, controls=[history_dropdown, expire_dropdown]),
            ],
        ),
    )

    run_card = card(
        page,
        ft.Column(
            spacing=10,
            controls=[
                section_header(ft.Icons.POWER_SETTINGS_NEW_ROUNDED, t("bots.run.title", lang)),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[run_status_text, run_button],
                ),
                restart_note,
                trial_model_note,
                run_error_text,
                ft.Text(t("bots.run.note", lang), size=12, color=theme.text_secondary(page)),
                ft.Text(t("bots.run.credit_note", lang), key="bots_credit_note", size=12, color=theme.text_secondary(page)),
                autostart_switch,
            ],
        ),
    )

    render(update=False)
    refresher = LiveRefresher(page, tick, interval=1.5)
    ctx.refresher = refresher
    refresher.start()

    simple_banner = ai_mode_banners.simple_mode_banner(page, lang, settings, save_callback, interactive=True)  # B2

    control = ft.Container(
        expand=True,
        padding=ft.Padding.symmetric(horizontal=32, vertical=24),
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=18,
            controls=[
                page_header(page, ft.Icons.LINK_ROUNDED, t("bots.title", lang), t("bots.subtitle", lang)),
                ai_mode_banners.always_on_banner(page, lang),  # B4
                *([simple_banner] if simple_banner is not None else []),
                run_card,
                *[platform_card(p) for p in PLATFORMS],
                bale_pay_note,
                memory_card,
            ],
        ),
    )
    ctx.control = control


def build(page: ft.Page, lang: str, settings, save_callback, manager) -> tuple[ft.Control, Callable[[], None]]:
    ctx = SimpleNamespace(lang=lang, manager=manager, page=page, save_callback=save_callback, settings=settings)
    _build_part1(ctx)
    _build_part2(ctx)
    _build_part3(ctx)
    _build_part4(ctx)
    _build_part5(ctx)
    control = ctx.control
    refresher = ctx.refresher
    return control, refresher.stop
