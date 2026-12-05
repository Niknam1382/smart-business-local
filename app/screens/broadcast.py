"""صفحه‌ی «پیامِ همگانی» (N7): نوشتنِ پیام، انتخابِ مخاطب با شمارشِ زنده، پیش‌نمایش، ارسالِ آزمایشی به خودت، شروعِ دومرحله‌ای،
و تاریخچه‌ی ارسال‌ها با پیشرفتِ زنده و توقف/ادامه/لغو.

بی‌خطر به‌صورتِ پیش‌فرض: فقط به مشتریانی که خودشان پیام داده‌اند و بلاک/لغو (/stop) نکرده‌اند؛ پانویسِ «برای توقف /stop» روشن؛ سقفِ روزانه؛
نرخِ امنِ ارسال؛ ارسالِ بعدی تا تمامِ ارسالِ قبلی ممکن نیست. ارسالِ واقعی رو موتورِ داخلِ لوپِ ربات‌ها انجام می‌ده (این صفحه فقط صف رو می‌سازد).
"""

from __future__ import annotations

import logging

import flet as ft

from app import theme
from app.core import broadcast as bc
from app.core import jalali
from app.core.bot_manager import BotManagerError
from app.screens import common
from app.screens.live import LiveRefresher
from app.screens.common import fit_width
from types import SimpleNamespace

logger = logging.getLogger(__name__)

_S = {
    "title": ("پیامِ همگانی", "Broadcast"),
    "subtitle": ("یک پیام برای همه‌ی مشتری‌هات روی تلگرام و بله (یا بخشی از آن‌ها) — با رعایتِ محدودیتِ هر پیام‌رسان و حریمِ مشتری.", "One message to your Telegram and Bale customers (or a segment) — respecting each messenger's limits and customer privacy."),
    "bots_off": ("ربات‌ها خاموشن؛ ارسال‌های در جریان تا روشن‌شدنِ ربات‌ها منتظر می‌مونن.", "The bots are off; running broadcasts wait until you turn them on."),
    "compose": ("پیامِ تازه", "New message"),
    "text": ("متنِ پیام", "Message text"),
    "text_hint": ("مثلاً: تخفیفِ ویژه‌ی آخرِ هفته! فقط تا جمعه…", "e.g. Weekend special! Only until Friday…"),
    "photo_add": ("افزودنِ عکس", "Add photo"),
    "photo_change": ("تعویضِ عکس", "Change photo"),
    "photo_remove": ("حذفِ عکس", "Remove photo"),
    "photo_none": ("بدونِ عکس", "No photo"),
    "photo_caption": ("با عکس، متن حداکثر ۱۰۰۰ نویسه می‌شه.", "With a photo the text is limited to 1000 characters."),
    "btn_label": ("عنوانِ دکمه (اختیاری)", "Button title (optional)"),
    "btn_url": ("لینکِ دکمه", "Button link"),
    "footer": ("پانویسِ «برای توقف /stop» (پیشنهادی)", "“Send /stop to unsubscribe” footer (recommended)"),
    "audience": ("مخاطب", "Audience"),
    "platform.telegram": ("تلگرام", "Telegram"),
    "platform.bale": ("بله", "Bale"),
    "platform": ("پیام‌رسان", "Messenger"),
    "platform.all": ("هر دو پیام‌رسان", "Both messengers"),
    "purchase": ("خرید", "Purchases"),
    "purchase.all": ("همه", "Everyone"),
    "purchase.buyers": ("فقط خریداران", "Buyers only"),
    "purchase.no_orders": ("هنوز خرید نکرده‌ها", "Never bought"),
    "activity": ("فعالیت", "Activity"),
    "activity.all": ("همه", "Everyone"),
    "activity.active_7d": ("فعال در ۷ روزِ اخیر", "Active in the last 7 days"),
    "activity.active_30d": ("فعال در ۳۰ روزِ اخیر", "Active in the last 30 days"),
    "activity.inactive_30d": ("غیرفعال بیش از ۳۰ روز", "Inactive for 30+ days"),
    "activity.new_7d": ("جدید (۷ روزِ اخیر)", "New (last 7 days)"),
    "language": ("زبان", "Language"),
    "language.all": ("همه", "All"),
    "language.fa": ("فارسی", "Persian"),
    "language.en": ("انگلیسی", "English"),
    "language.other": ("بقیه", "Other"),
    "tag": ("برچسب (اختیاری)", "Tag (optional)"),
    "who": ("گیرندگان: {n} نفر{detail}", "Recipients: {n}{detail}"),
    "who_none": ("با این فیلترها هیچ مشتریِ مجازی نیست.", "No eligible customers match these filters."),
    "who_note": ("فقط کسانی که پیام داده‌اند و بلاک/لغو نکرده‌اند.", "Only people who have messaged you and haven't been blocked or opted out."),
    "preview": ("پیش‌نمایش", "Preview"),
    "preview_empty": ("(متنِ پیام رو بنویس تا اینجا ببینی)", "(type your message to preview it here)"),
    "test": ("ارسالِ آزمایشی به خودم", "Send a test to myself"),
    "start": ("شروعِ ارسال…", "Start sending…"),
    "confirm_text": ("این پیام برای {n} نفر فرستاده می‌شه و برگشت‌پذیر نیست (فقط می‌تونی متوقف/لغو کنی). مطمئنی؟", "This message goes to {n} people and cannot be recalled (you can only pause/cancel). Sure?"),
    "spam_reminder": (
        "یادآوری: تلگرام و بله برای پیامِ انبوه و تبلیغاتی قاعده‌یِ ضداسپم دارن و ممکنه ربات رو محدود یا مسدود کنن. فقط به مشتری‌هایی بفرست که خودشون با ربات حرف زدن و پیامت براشون ارزش داره. سقفِ روزانه‌یِ خودت: {cap} پیامِ همگانی در روز.",
        "Reminder: Telegram and Bale have anti-spam rules for mass or promotional messages and may limit or block the bot. Only send to customers who have talked to the bot themselves and only when the message is useful to them. Your own daily limit: {cap} broadcasts per day.",
    ),
    "confirm_yes": ("بله، بفرست", "Yes, send"),
    "confirm_no": ("انصراف", "Cancel"),
    "started": ("✅ ارسالِ #{id} شروع شد. پیشرفتش رو پایین می‌بینی.", "✅ Broadcast #{id} started. Follow its progress below."),
    "started_off": ("ارسال در صف است ولی ربات‌ها خاموشن؛ با روشن‌شدنشان شروع می‌شه.", "It's queued, but the bots are off; it starts when you turn them on."),
    "test_ok": ("✅ پیامِ آزمایشی برایت فرستاده شد ({where}).", "✅ Test message sent to you ({where})."),
    "test_fail": ("❌ {where}: {detail}", "❌ {where}: {detail}"),
    "test_failed": ("پیامِ آزمایشی فرستاده نشد؛ دوباره امتحان کن.", "The test message wasn't sent; try again."),
    "history": ("ارسال‌های قبلی", "Previous broadcasts"),
    "history_empty": ("هنوز پیامِ همگانی نفرستاده‌ای.", "You haven't sent a broadcast yet."),
    "status.running": ("در حال ارسال", "Sending"),
    "status.paused": ("متوقف", "Paused"),
    "status.done": ("تمام شد", "Done"),
    "status.cancelled": ("لغو شد", "Cancelled"),
    "counts": ("رسید {sent} · دسترس‌ناپذیر {unreachable} · ناموفق {failed} · کنار گذاشته {skipped} · مانده {pending}", "Delivered {sent} · Unreachable {unreachable} · Failed {failed} · Skipped {skipped} · Left {pending}"),
    "pause": ("توقف", "Pause"),
    "resume": ("ادامه", "Resume"),
    "cancel": ("لغو", "Cancel"),
    "cancel_sure": ("مطمئنی؟ دوباره بزن", "Sure? Press again"),
    "settings": ("تنظیماتِ ارسال", "Sending settings"),
    "cap": ("سقفِ تعدادِ ارسال در ۲۴ ساعت", "Max broadcasts per 24 hours"),
    "rate_tg": ("سرعتِ تلگرام (پیام در ثانیه)", "Telegram speed (messages/second)"),
    "rate_bale": ("سرعتِ بله (پیام در ثانیه)", "Bale speed (messages/second)"),
    "footer_default": ("پانویسِ /stop به‌صورتِ پیش‌فرض روشن باشه", "Footer on by default"),
    "settings_save": ("ذخیره", "Save"),
    "saved": ("ذخیره شد.", "Saved."),
    "range": ("«{label}» باید عددی بینِ {lo} و {hi} باشه.", "“{label}” must be a number between {lo} and {hi}."),
    "settings_note": ("سرعتِ پایین‌تر امن‌تره؛ اگه پیام‌رسان «کُند کن» گفت، موتور خودش صبر می‌کنه و آهسته‌تر می‌شه — سرعتِ هر پیام‌رسان جدا تنظیم می‌شه.", "Lower speed is safer; if a messenger says “slow down” the engine waits and slows itself — each messenger has its own speed."),
    "errors_title": ("دلیلِ خطاها:", "Error reasons:"),
}


def S(key: str, lang: str, **kw) -> str:
    fa, en = _S[key]
    text = en if lang == "en" else fa
    return text.format(**kw) if kw else text


def _fmt_time(ts: int) -> str:
    try:
        return jalali.format_dt(int(ts))
    except (OverflowError, OSError, ValueError, jalali.JalaliError):
        return ""


def _build_part1(ctx):
    lang = ctx.lang
    manager = ctx.manager
    page = ctx.page
    settings = ctx.settings
    secondary = theme.text_secondary(page)
    ctx.secondary = secondary
    svc = manager.broadcasts
    ctx.svc = svc
    ui = {"photo": "", "confirm": False, "armed": None}
    ctx.ui = ui
    preview_lang = "en" if lang == "en" else "fa"

    # ----------------------------------------------------------------- کنترل‌ها ----
    notice = ft.Text("", key="bc_notice", size=12.5, visible=False, selectable=True)
    ctx.notice = notice
    text_tf = ft.TextField(
        key="bc_text", label=S("text", lang), hint_text=S("text_hint", lang), multiline=True, min_lines=4, max_lines=10,
        max_length=bc.MAX_TEXT, border_radius=10,
    )
    ctx.text_tf = text_tf
    photo_label = ft.Text(S("photo_none", lang), key="bc_photo_label", size=12.5, color=secondary)
    photo_buttons = ft.Row(spacing=8, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER)
    ctx.photo_buttons = photo_buttons
    btn_label_tf = ft.TextField(key="bc_button_label", label=S("btn_label", lang), border_radius=10, width=240, max_length=bc.MAX_BUTTON_LABEL)
    ctx.btn_label_tf = btn_label_tf
    btn_url_tf = ft.TextField(key="bc_button_url", label=S("btn_url", lang), hint_text="https://…", border_radius=10, width=fit_width(page, 360))
    ctx.btn_url_tf = btn_url_tf
    footer_sw = ft.Switch(key="bc_footer", label=S("footer", lang), value=bool(getattr(settings, "broadcast_footer_enabled", True)))
    ctx.footer_sw = footer_sw

    def dd(key: str, label: str, group: str, values: list, width: int = 190) -> ft.Dropdown:
        return ft.Dropdown(
            key=key, label=label, border_radius=10, width=width, value=values[0],
            options=[ft.DropdownOption(key=v, text=S(f"{group}.{v}", lang)) for v in values],
        )

    platform_dd = ft.Dropdown(
        key="bc_platform", label=S("platform", lang), border_radius=10, width=200, value="",
        options=[ft.DropdownOption(key="", text=S("platform.all", lang)),
                 *[ft.DropdownOption(key=p, text=S(f"platform.{p}", lang)) for p in bc.PLATFORMS]],
    )
    ctx.platform_dd = platform_dd
    purchase_dd = dd("bc_purchase", S("purchase", lang), "purchase", list(bc.PURCHASES), 190)
    ctx.purchase_dd = purchase_dd
    activity_dd = dd("bc_activity", S("activity", lang), "activity", list(bc.ACTIVITIES), 230)
    ctx.activity_dd = activity_dd
    language_dd = dd("bc_language", S("language", lang), "language", ["all", "fa", "en", "other"], 150)
    ctx.language_dd = language_dd
    tag_tf = ft.TextField(key="bc_tag", label=S("tag", lang), border_radius=10, width=180, max_length=64)
    ctx.tag_tf = tag_tf
    who_text = ft.Text("", key="bc_who", size=13.5, weight=ft.FontWeight.W_600)
    ctx.who_text = who_text
    preview_box = ft.Container(key="bc_preview", padding=ft.Padding.symmetric(horizontal=14, vertical=10), border_radius=12, bgcolor=theme.alpha(theme.PRIMARY, 0x14), width=420)
    ctx.preview_box = preview_box
    confirm_text = ft.Text("", key="bc_confirm_text", size=13, color=theme.WARNING)
    ctx.confirm_text = confirm_text
    spam_reminder = ft.Text("", key="bc_spam_reminder", size=12, color=theme.text_secondary(page), selectable=True)  # H4
    ctx.spam_reminder = spam_reminder
    confirm_row = ft.Container(key="bc_confirm_row", visible=False, padding=12, border_radius=10, bgcolor=theme.alpha(theme.WARNING, 0x14))
    ctx.confirm_row = confirm_row
    history_col = ft.Column(key="bc_history", spacing=10)
    ctx.history_col = history_col
    bots_banner = ft.Container(key="bc_bots_off", visible=False, padding=ft.Padding.symmetric(horizontal=16, vertical=10), border_radius=10, bgcolor=theme.alpha(theme.WARNING, 0x14))
    ctx.bots_banner = bots_banner

    def show(text: str, ok: bool = True) -> None:
        notice.value, notice.color, notice.visible = text, theme.SUCCESS if ok else theme.DANGER, bool(text)
    ctx.show = show

    # --------------------------------------------------------------- مقدارِ فرم ----
    def audience() -> bc.Audience:
        pick = lambda v: "" if v in (None, "all") else v  # noqa: E731
        # "" یعنی «هر دو پیام‌رسانِ فعال»؛ فهرستِ مجاز در bc.PLATFORMS است.
        return bc.Audience(
            platform=platform_dd.value or "", purchase=purchase_dd.value or bc.PURCHASE_ALL,
            activity=activity_dd.value or bc.ACTIVITY_ALL, tag=tag_tf.value or "", language=pick(language_dd.value),
        )
    ctx.audience = audience

    def content() -> bc.Content:
        return bc.Content(text_tf.value or "", ui["photo"], btn_label_tf.value or "", btn_url_tf.value or "", bool(footer_sw.value))
    ctx.content = content

    # ------------------------------------------------------------------ نمایش ----
    def refresh_who() -> None:
        try:
            s = svc.summary(audience())
        except bc.BroadcastError as exc:
            who_text.value, who_text.color = str(exc), theme.DANGER
            return
        if s.total == 0:
            who_text.value, who_text.color = S("who_none", lang), theme.DANGER
            return
        detail = " (" + " · ".join(f"{S('platform.' + p, lang)} {n}" for p, n in s.per_platform.items()) + ")" if len(s.per_platform) > 1 else ""
        who_text.value, who_text.color = S("who", lang, n=s.total, detail=detail), theme.PRIMARY
    ctx.refresh_who = refresh_who

    def refresh_preview() -> None:
        c = content()
        text = (c.text or "").strip()
        lines = []
        if ui["photo"]:
            lines.append(ft.Row(spacing=6, controls=[ft.Icon(ft.Icons.IMAGE_OUTLINED, size=16, color=secondary), ft.Text(photo_label.value, size=11.5, color=secondary)]))
        lines.append(ft.Text(bc.compose(bc.Content(text, footer=c.footer), settings, preview_lang) if text else S("preview_empty", lang), size=13, selectable=True))
        if c.button_label:
            lines.append(ft.Container(padding=ft.Padding.symmetric(horizontal=12, vertical=6), border_radius=8, bgcolor=theme.alpha(theme.PRIMARY, 0x1E), content=ft.Text(c.button_label, size=12.5, color=theme.PRIMARY)))
        preview_box.content = ft.Column(spacing=6, tight=True, controls=lines)
    ctx.refresh_preview = refresh_preview

    def refresh_photo_ui() -> None:
        photo_label.value = ui["photo"].replace("\\", "/").rsplit("/", 1)[-1] if ui["photo"] else S("photo_none", lang)
        photo_buttons.controls = [
            common.secondary(S("photo_change" if ui["photo"] else "photo_add", lang), key="bc_photo_pick", icon=ft.Icons.IMAGE_OUTLINED, size="sm", on_click=pick_photo),
            *([common.text(S("photo_remove", lang), key="bc_photo_clear", on_click=clear_photo)] if ui["photo"] else []),
            photo_label,
        ]
    ctx.refresh_photo_ui = refresh_photo_ui

    def refresh_form(_e=None) -> None:
        ui["confirm"] = False
        confirm_row.visible = False
        refresh_who()
        refresh_preview()
        page.update()
    ctx.refresh_form = refresh_form

    def refresh_banner() -> None:
        running = manager.is_running()
        bots_banner.visible = not running
        bots_banner.content = ft.Row(spacing=8, controls=[ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, color=theme.WARNING, size=18), ft.Text(S("bots_off", lang), size=13, color=theme.WARNING)])
    ctx.refresh_banner = refresh_banner

    # ------------------------------------------------------------------- عکس ----
    def set_photo(path: str) -> bool:
        try:
            stored = bc.store_photo(path)
        except bc.BroadcastError as exc:
            show(str(exc), False)
            page.update()
            return False
        bc.delete_photo(ui["photo"])  # عکسِ قبلیِ ارسال‌نشده
        ui["photo"] = stored
        show("", True)
        refresh_photo_ui()
        refresh_form()
        return True

    async def pick_photo(_e=None) -> None:
        picker = common.get_or_create_file_picker(page)
        try:
            result = await picker.pick_files(dialog_title=S("photo_add", lang), file_type=ft.FilePickerFileType.IMAGE, allow_multiple=False)
        except ft.FletUnsupportedPlatformException:
            result = None  # حالتِ وب/تست
        if result:
            set_photo(result[0].path)

    def clear_photo(_e=None) -> None:
        bc.delete_photo(ui["photo"])
        ui["photo"] = ""
        refresh_photo_ui()
        refresh_form()


def _build_part2(ctx):
    audience = ctx.audience
    btn_label_tf = ctx.btn_label_tf
    btn_url_tf = ctx.btn_url_tf
    confirm_row = ctx.confirm_row
    confirm_text = ctx.confirm_text
    content = ctx.content
    history_col = ctx.history_col
    lang = ctx.lang
    manager = ctx.manager
    page = ctx.page
    refresh_banner = ctx.refresh_banner
    refresh_photo_ui = ctx.refresh_photo_ui
    refresh_preview = ctx.refresh_preview
    refresh_who = ctx.refresh_who
    secondary = ctx.secondary
    settings = ctx.settings
    show = ctx.show
    spam_reminder = ctx.spam_reminder
    svc = ctx.svc
    text_tf = ctx.text_tf
    ui = ctx.ui

    # ----------------------------------------------------------------- اقدام‌ها ----
    def on_test(_e=None) -> None:
        try:
            c = bc.validate_content(content(), settings)
        except bc.BroadcastError as exc:
            show(str(exc), False)
            page.update()
            return

        def work() -> None:
            try:
                results = manager.broadcast_test_sync(c)
            except (bc.BroadcastError, BotManagerError) as exc:
                text, good_flag = str(exc), False
            except Exception:  # noqa: BLE001 — UI هرگز نباید بشکنه
                logger.exception("ارسالِ آزمایشیِ پیامِ همگانی ناموفق بود")
                text, good_flag = S("test_failed", lang), False
            else:
                good = [S(f"platform.{p}", lang) for p, ok, _d in results if ok]
                bad = [S("test_fail", lang, where=S(f"platform.{p}", lang), detail=d) for p, ok, d in results if not ok]
                if bad:
                    text, good_flag = "\n".join(bad), False
                else:
                    text, good_flag = S("test_ok", lang, where="، ".join(good) if lang != "en" else ", ".join(good)), True
            common.run_on_ui(page, lambda: (show(text, good_flag), page.update()))

        page.run_thread(work)
    ctx.on_test = on_test

    def on_start(_e=None) -> None:
        try:
            bc.validate_content(content(), settings)
            s = svc.summary(audience())
            if s.total == 0:
                raise bc.BroadcastError(S("who_none", lang))
        except bc.BroadcastError as exc:
            show(str(exc), False)
            page.update()
            return
        ui["confirm"] = True
        confirm_text.value = S("confirm_text", lang, n=s.total)
        spam_reminder.value = S("spam_reminder", lang, cap=svc.cap())
        confirm_row.visible = True
        show("", True)
        page.update()
    ctx.on_start = on_start

    def on_confirm(_e=None) -> None:
        try:
            bid = svc.start(content(), audience())
        except bc.BroadcastError as exc:
            ui["confirm"] = False
            confirm_row.visible = False
            show(str(exc), False)
            page.update()
            return
        ui.update(photo="", confirm=False)  # عکس حالا مالِ ارسال است (پاک نشود)
        confirm_row.visible = False
        text_tf.value = btn_label_tf.value = btn_url_tf.value = ""
        show(S("started", lang, id=bid) + ("" if manager.is_running() else " " + S("started_off", lang)), True)
        refresh_photo_ui()
        refresh_preview()
        refresh_who()
        render_history(force=True)
        page.update()
    ctx.on_confirm = on_confirm

    def on_cancel_confirm(_e=None) -> None:
        ui["confirm"] = False
        confirm_row.visible = False
        page.update()
    ctx.on_cancel_confirm = on_cancel_confirm

    # -------------------------------------------------------------- تاریخچه ----
    last = {"snap": None}

    def history_snapshot() -> tuple:
        rows = svc.history(10)
        return tuple((b.id, b.status, tuple(sorted(b.counts.items()))) for b in rows) + (manager.is_running(), ui["armed"]), rows

    def render_history(force: bool = False) -> None:
        snap, rows = history_snapshot()
        if not force and snap == last["snap"]:
            return
        last["snap"] = snap
        refresh_banner()
        if not rows:
            history_col.controls = [ft.Text(S("history_empty", lang), size=12.5, color=secondary)]
            return
        items = []
        for b in rows:
            c = {k: b.counts.get(k, 0) for k in bc.ROW_STATUSES}
            total = max(b.total, 1)
            color = {bc.STATUS_RUNNING: theme.PRIMARY, bc.STATUS_PAUSED: theme.WARNING, bc.STATUS_DONE: theme.SUCCESS, bc.STATUS_CANCELLED: secondary}.get(b.status, secondary)
            controls = []
            if b.status == bc.STATUS_RUNNING:
                controls.append(common.secondary(S("pause", lang), key=f"bc_pause_{b.id}", icon=ft.Icons.PAUSE_ROUNDED, size="sm", on_click=lambda _e, bid=b.id: act(svc.pause, bid)))
            if b.status == bc.STATUS_PAUSED:
                controls.append(common.primary(S("resume", lang), key=f"bc_resume_{b.id}", icon=ft.Icons.PLAY_ARROW_ROUNDED, size="sm", on_click=lambda _e, bid=b.id: act(svc.resume, bid)))
            if b.status in bc.ACTIVE_STATUSES:
                armed = ui["armed"] == b.id
                controls.append(common.text(S("cancel_sure" if armed else "cancel", lang), key=f"bc_cancel_{b.id}", icon=ft.Icons.CANCEL_OUTLINED, on_click=lambda _e, bid=b.id: cancel(bid)))
            errors = svc.store.errors(b.id, 3) if (c[bc.ROW_FAILED] or c[bc.ROW_UNREACHABLE]) else []
            snippet = " ".join(b.text.split())
            items.append(
                common.card(
                    page,
                    ft.Column(
                        key=f"bc_item_{b.id}",
                        spacing=6,
                        controls=[
                            ft.Row(spacing=10, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                                ft.Text(f"#{b.id}", size=13.5, weight=ft.FontWeight.W_700),
                                ft.Text(S(f"status.{b.status}", lang), size=12.5, weight=ft.FontWeight.W_600, color=color),
                                ft.Text(_fmt_time(b.started_ts), size=11.5, color=secondary),
                            ]),
                            ft.Text(snippet[:90] + ("…" if len(snippet) > 90 else ""), size=12.5, color=secondary),
                            ft.ProgressBar(value=b.processed / total, color=color, bgcolor=theme.alpha(secondary, 0x22)),
                            ft.Text(S("counts", lang, **c), size=12),
                            *([ft.Text(S("errors_title", lang), size=11.5, color=secondary), *[ft.Text(f"• {n}× {text}", size=11.5, color=theme.DANGER, selectable=True) for text, n in errors]] if errors else []),
                            ft.Row(spacing=8, controls=controls) if controls else ft.Container(),
                        ],
                    ),
                    padding=14,
                )
            )
        history_col.controls = items
    ctx.render_history = render_history

    def act(fn, bid: int) -> None:
        fn(bid)
        ui["armed"] = None
        render_history(force=True)
        page.update()

    def cancel(bid: int) -> None:
        if ui["armed"] == bid:  # تأییدِ دوکلیکیِ درجا (لغو برگشت‌ناپذیر است)
            act(svc.cancel, bid)
            return
        ui["armed"] = bid
        render_history(force=True)
        page.update()

    # --------------------------------------------------------------- تنظیمات ----
    cap_tf = ft.TextField(key="bc_cap", label=S("cap", lang), border_radius=10, width=fit_width(page, 300), value=str(svc.cap()))
    ctx.cap_tf = cap_tf
    rate_tg_tf = ft.TextField(key="bc_rate_tg", label=S("rate_tg", lang), border_radius=10, width=fit_width(page, 300), value=str(int(getattr(settings, "broadcast_rate_telegram", 20))))
    ctx.rate_tg_tf = rate_tg_tf


def _build_part3(ctx):
    activity_dd = ctx.activity_dd
    bots_banner = ctx.bots_banner
    btn_label_tf = ctx.btn_label_tf
    btn_url_tf = ctx.btn_url_tf
    cap_tf = ctx.cap_tf
    confirm_row = ctx.confirm_row
    confirm_text = ctx.confirm_text
    footer_sw = ctx.footer_sw
    history_col = ctx.history_col
    lang = ctx.lang
    language_dd = ctx.language_dd
    notice = ctx.notice
    on_cancel_confirm = ctx.on_cancel_confirm
    on_confirm = ctx.on_confirm
    on_start = ctx.on_start
    on_test = ctx.on_test
    page = ctx.page
    photo_buttons = ctx.photo_buttons
    platform_dd = ctx.platform_dd
    preview_box = ctx.preview_box
    purchase_dd = ctx.purchase_dd
    rate_tg_tf = ctx.rate_tg_tf
    refresh_form = ctx.refresh_form
    refresh_photo_ui = ctx.refresh_photo_ui
    refresh_preview = ctx.refresh_preview
    refresh_who = ctx.refresh_who
    render_history = ctx.render_history
    save_callback = ctx.save_callback
    secondary = ctx.secondary
    settings = ctx.settings
    spam_reminder = ctx.spam_reminder
    tag_tf = ctx.tag_tf
    text_tf = ctx.text_tf
    ui = ctx.ui
    who_text = ctx.who_text
    rate_bale_tf = ft.TextField(key="bc_rate_bale", label=S("rate_bale", lang), border_radius=10, width=fit_width(page, 300),
                                value=str(int(getattr(settings, "broadcast_rate_bale", bc.DEFAULT_RATES["bale"]))))
    footer_default_sw = ft.Switch(key="bc_footer_default", label=S("footer_default", lang), value=bool(getattr(settings, "broadcast_footer_enabled", True)))
    settings_note = ft.Text("", key="bc_settings_note", size=12.5, visible=False)

    def int_in(raw, rng, label) -> int:
        digits = str(raw or "").strip().translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
        lo, hi = rng
        if not digits.isdigit() or not lo <= int(digits) <= hi:
            raise ValueError(S("range", lang, label=label, lo=lo, hi=hi))
        return int(digits)

    def save_settings(_e=None) -> None:
        try:
            cap = int_in(cap_tf.value, bc.DAILY_CAP_RANGE, S("cap", lang))
            rate_tg = int_in(rate_tg_tf.value, bc.RATE_LIMITS["telegram"], S("rate_tg", lang))
            rate_bale = int_in(rate_bale_tf.value, bc.RATE_LIMITS["bale"], S("rate_bale", lang))
        except ValueError as exc:
            settings_note.value, settings_note.color, settings_note.visible = str(exc), theme.DANGER, True
            page.update()
            return
        settings.broadcast_daily_cap, settings.broadcast_rate_telegram = cap, rate_tg
        settings.broadcast_rate_bale = rate_bale
        settings.broadcast_footer_enabled = bool(footer_default_sw.value)
        save_callback()
        settings_note.value, settings_note.color, settings_note.visible = S("saved", lang), theme.SUCCESS, True
        page.update()

    settings_tile = common.card(
        page,
        ft.ExpansionTile(
            key="bc_settings",
            title=ft.Text(S("settings", lang), size=14.5, weight=ft.FontWeight.W_600),
            controls=[
                ft.Container(
                    padding=ft.Padding.only(left=6, right=6, bottom=12),
                    content=ft.Column(spacing=10, controls=[
                        ft.Text(S("settings_note", lang), size=12, color=secondary),
                        ft.Row(spacing=10, wrap=True, controls=[cap_tf, rate_tg_tf, rate_bale_tf]),
                        footer_default_sw,
                        common.primary(S("settings_save", lang), key="bc_settings_save", on_click=save_settings),
                        settings_note,
                    ]),
                )
            ],
        ),
        padding=6,
    )

    # ---------------------------------------------------------------- اتصال‌ها ----
    for ctx.control in (text_tf, btn_label_tf, btn_url_tf, tag_tf):
        ctx.control.on_change = refresh_form
    footer_sw.on_change = refresh_form
    for ctx.control in (platform_dd, purchase_dd, activity_dd, language_dd):
        ctx.control.on_select = refresh_form

    confirm_row.content = ft.Column(spacing=8, controls=[
        confirm_text,
        spam_reminder,
        ft.Row(spacing=8, controls=[
            common.primary(S("confirm_yes", lang), key="bc_confirm", icon=ft.Icons.SEND_ROUNDED, on_click=on_confirm),
            common.text(S("confirm_no", lang), key="bc_confirm_no", on_click=on_cancel_confirm),
        ]),
    ])

    compose_card = common.card(
        page,
        ft.Column(spacing=12, controls=[
            ft.Text(S("compose", lang), size=15, weight=ft.FontWeight.W_700),
            text_tf,
            photo_buttons,
            ft.Text(S("photo_caption", lang), size=11.5, color=secondary),
            ft.Row(spacing=10, wrap=True, controls=[btn_label_tf, btn_url_tf]),
            footer_sw,
            ft.Text(S("audience", lang), size=14, weight=ft.FontWeight.W_700),
            ft.Row(spacing=10, wrap=True, controls=[platform_dd, purchase_dd, activity_dd, language_dd, tag_tf]),
            who_text,
            ft.Text(S("who_note", lang), size=11.5, color=secondary),
            ft.Text(S("preview", lang), size=13.5, weight=ft.FontWeight.W_600),
            preview_box,
            ft.Row(spacing=10, wrap=True, controls=[
                common.secondary(S("test", lang), key="bc_test", icon=ft.Icons.SCIENCE_OUTLINED, on_click=on_test),
                common.primary(S("start", lang), key="bc_start", icon=ft.Icons.CAMPAIGN_ROUNDED, on_click=on_start),
            ]),
            confirm_row,
            notice,
        ]),
    )

    def tick() -> None:
        render_history()
        page.update()

    refresh_photo_ui()
    refresh_who()
    refresh_preview()
    render_history(force=True)
    refresher = LiveRefresher(page, tick, interval=2.0)
    refresher.start()

    def cleanup() -> None:
        refresher.stop()
        bc.delete_photo(ui["photo"])  # عکسِ انتخاب‌شده‌ای که هیچ‌وقت ارسال نشد
    ctx.cleanup = cleanup

    ctx.control = common.screen_frame(
        page,
        common.page_header(page, ft.Icons.CAMPAIGN_ROUNDED, S("title", lang), S("subtitle", lang)),
        [
            bots_banner,
            compose_card,
            ft.Text(S("history", lang), size=15, weight=ft.FontWeight.W_700),
            history_col,
            settings_tile,
        ],
        key="broadcast_page",
    )


def build(page: ft.Page, lang: str, settings, save_callback, manager) -> tuple:
    ctx = SimpleNamespace(lang=lang, manager=manager, page=page, save_callback=save_callback, settings=settings)
    _build_part1(ctx)
    _build_part2(ctx)
    _build_part3(ctx)
    cleanup = ctx.cleanup
    return ctx.control, cleanup
