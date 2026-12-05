"""صفحه‌ی «خانه»: یک نگاهِ روزانه به وضعیتِ کسب‌وکار.

پیش از این، خانه همان صفحه‌ی «هوش مصنوعی» بود؛ مالک برای دیدنِ «چند فروش داشتم، چه چیزی
منتظرِ بررسی‌ست، ربات روشن است یا نه» باید بین چند صفحه جابه‌جا می‌شد. اینجا همان چهار چیز
روی هم نشسته است، با دکمه‌ی پرش به جایش. صفحه فقط می‌خونه؛ هیچ تصمیمی اینجا گرفته نمی‌شه.
"""

from __future__ import annotations

import time

import flet as ft

from app import theme
from app.core import jalali
from app.i18n import t
from app.screens import ai_mode_banners, common
import logging
from types import SimpleNamespace

logger = logging.getLogger(__name__)


DAY_SECONDS = 86400
MAX_ATTENTION_ROWS = 6
CHART_DAYS = 14


def _build_part1(ctx):
    lang = ctx.lang
    manager = ctx.manager
    on_goto = ctx.on_goto
    order_store = ctx.order_store
    product_store = ctx.product_store
    state = ctx.state
    from app.core import ai_engine

    store_mode = state.business_mode == "store"
    ctx.store_mode = store_mode
    now = int(time.time())
    ready, reason_key = ai_engine.engine_readiness(state)
    status = manager.get_status()
    tg = status.platforms.get("telegram")
    bot_on = bool(status.running and tg is not None and tg.connected)

    ctx.attention_items = []
    try:
        ctx.attention_items = manager.attention.list_open(limit=MAX_ATTENTION_ROWS)
    except Exception:  # noqa: BLE001 — صفحه‌ی خانه هرگز نباید به‌خاطر یک شمارش بخوابد
        logger.debug("خطایِ نادیده‌گرفته‌شده در build", exc_info=True)

    ctx.waiting: list = []
    ctx.low_stock = 0
    ctx.report = None
    ctx.customers = 0
    if store_mode:
        try:
            ctx.waiting = order_store.receipts_needing_attention(limit=MAX_ATTENTION_ROWS)
        except Exception:  # noqa: BLE001
            logger.debug("خطایِ نادیده‌گرفته‌شده در build", exc_info=True)
            ctx.waiting = []
        try:
            threshold = int(getattr(state, "low_stock_threshold", 0) or 0)
            if threshold > 0:
                ctx.low_stock = sum(
                    1
                    for p in product_store.list()
                    if not p.unlimited_stock and p.active and p.stock_quantity <= threshold
                )
        except Exception:  # noqa: BLE001
            logger.debug("خطایِ نادیده‌گرفته‌شده در build", exc_info=True)
            ctx.low_stock = 0
        try:
            ledger = manager.finance
            if ledger is not None:
                ctx.report = ledger.report(now - 7 * DAY_SECONDS, now + DAY_SECONDS)
        except Exception:  # noqa: BLE001
            logger.debug("خطایِ نادیده‌گرفته‌شده در build", exc_info=True)
            ctx.report = None
        try:
            ctx.customers = manager.customers.count()
        except Exception:  # noqa: BLE001
            logger.debug("خطایِ نادیده‌گرفته‌شده در build", exc_info=True)
            ctx.customers = 0

    def money_of(value: int) -> str:
        return jalali.fa_digits(f"{int(value or 0):,}")
    ctx.money_of = money_of

    # ------------------------------------------------------------ نوار وضعیت
    def pill(key: str, icon: str, label: str, ok: bool, target: str) -> ft.Control:
        color = theme.SUCCESS if ok else theme.WARNING
        return ft.Container(
            key=key,
            border_radius=theme.RADIUS_PILL,
            bgcolor=theme.alpha(color, 0x14),
            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
            on_click=lambda e: on_goto(target),
            ink=True,
            content=ft.Row(
                tight=True,
                spacing=7,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(icon, size=15, color=color),
                    ft.Text(label, size=12.5, color=color, weight=ft.FontWeight.W_600),
                ],
            ),
        )

    model_label = t("home.model_ready", lang) if ready else t("home.model_not_ready", lang)
    status_row = ft.Row(
        spacing=10,
        wrap=True,
        # START: در راست‌چین ردیفِ wrap‌شونده بدونِ alignment باقیمانده را به لبه‌ی چپ
        # می‌چسباند (قلم ۴: «از سمتِ چپ از کادر بیرون رفته»)؛ اینجا صریح START است.
        alignment=ft.MainAxisAlignment.START,
        vertical_alignment=ft.CrossAxisAlignment.START,
        controls=[
            pill(
                "home_pill_bot",
                ft.Icons.SMART_TOY_OUTLINED,
                t("home.bot_on", lang) if bot_on else t("home.bot_off", lang),
                bot_on,
                "bots",
            ),
            pill("home_pill_ai", ft.Icons.TUNE_ROUNDED, model_label, ready, "ai"),
            pill(
                "home_pill_attention",
                ft.Icons.NOTIFICATIONS_ACTIVE_ROUNDED,
                t("home.attention_count", lang, n=len(ctx.attention_items)) if ctx.attention_items else t("home.attention_clear", lang),
                not ctx.attention_items,
                "experience",
            ),
        ],
    )
    ctx.status_row = status_row

    # ---------------------------------------------------------------- کارت‌های KPI
    # قلم ۴: کارت‌ها عرضِ پیکسلیِ ثابت ندارند (۴×۲۱۰ + فاصله‌ها = ۸۷۶ پیکسل روی پنجره‌ی
    # ۹۶۰ از کادر بیرون می‌زد); در ردیفِ واکنش‌گرا با سهمِ درصدی می‌آیند، پس همیشه جا می‌شن.
    # رنگِ معناییِ هر کارت (۱٫۲٫۰): فروش=موفق، منتظرِ بررسی/کم‌موجودی=هشدار، مشتری/گفتگو=خنثی، بقیه=نیوی
    tones = {
        "home_kpi_sales": theme.SUCCESS,
        "home_kpi_waiting": theme.WARNING,
        "home_kpi_low": theme.WARNING,
        "home_kpi_customers": theme.INFO,
        "home_kpi_chats": theme.INFO,
    }
    ctx.tones = tones


def _build_part2(ctx):
    lang = ctx.lang
    manager = ctx.manager
    money_of = ctx.money_of
    on_goto = ctx.on_goto
    page = ctx.page
    state = ctx.state
    store_mode = ctx.store_mode
    tones = ctx.tones

    def kpi(key: str, icon: str, label: str, value: str, hint: str, target: str) -> ft.Control:
        tone = tones.get(key, theme.PRIMARY)
        return ft.Container(
            key=key,
            col={"xs": 12, "sm": 6, "md": 6, "lg": 3, "xl": 3},
            border_radius=theme.RADIUS_CARD,
            bgcolor=theme.card_bgcolor(page),
            border=ft.Border.all(1, theme.border_color(page)),
            shadow=theme.card_shadow(page),
            padding=18,
            on_click=lambda e: on_goto(target),
            ink=True,
            content=ft.Column(
                tight=True,
                spacing=6,
                controls=[
                    ft.Row(
                        tight=True,
                        spacing=7,
                        controls=[
                            ft.Container(
                                width=32,
                                height=32,
                                border_radius=10,
                                bgcolor=theme.alpha(tone, 0x1F),
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(icon, size=18, color=tone),
                            ),
                            ft.Text(label, size=11.5, color=theme.text_secondary(page)),
                        ],
                    ),
                    ft.Text(value, size=theme.FONT_DISPLAY, weight=ft.FontWeight.W_700, color=theme.text_primary(page)),
                    ft.Text(hint, size=11, color=theme.text_secondary(page)),
                ],
            ),
        )

    kpis = []
    ctx.kpis = kpis
    if store_mode and ctx.report is not None:
        kpis.append(
            kpi(
                "home_kpi_sales",
                ft.Icons.MONEY_ROUNDED,
                t("home.sales_7d", lang),
                money_of(ctx.report.sales_net),
                t("home.rial_and_orders", lang, orders=jalali.fa_digits(ctx.report.orders_count)),
                "finance",
            )
        )
        kpis.append(
            kpi(
                "home_kpi_waiting",
                ft.Icons.PENDING_ROUNDED,
                t("home.waiting_check", lang),
                jalali.fa_digits(len(ctx.waiting)),
                t("home.waiting_hint", lang),
                "orders",
            )
        )
        kpis.append(
            kpi(
                "home_kpi_low",
                ft.Icons.INVENTORY_2_OUTLINED,
                t("home.low_stock", lang),
                jalali.fa_digits(ctx.low_stock),
                t("home.low_stock_hint", lang),
                "products",
            )
        )
        kpis.append(kpi("home_kpi_customers", ft.Icons.PEOPLE_OUTLINE_ROUNDED, t("home.customers", lang),
                        jalali.fa_digits(ctx.customers), t("home.customers_hint", lang), "customers"))

    if not store_mode:
        kpis.append(
            kpi(
                "home_kpi_chats",
                ft.Icons.FORUM_OUTLINED,
                t("home.recent_chats", lang),
                jalali.fa_digits(len(manager.store.list_conversations())),
                t("home.recent_chats_hint", lang),
                "chats",
            )
        )
        kpis.append(
            kpi(
                "home_kpi_ai",
                ft.Icons.EDIT_NOTE_ROUNDED,
                t("home.prompt_ready", lang),
                t("home.prompt_yes", lang) if (getattr(state, "system_prompt", "") or "").strip() else t("home.prompt_no", lang),
                t("home.prompt_hint", lang),
                "prompt",
            )
        )

    # ------------------------------------------------------- فهرست «برو چک کن»
    rows = []
    ctx.rows = rows
    for item in ctx.attention_items:
        rows.append(
            ft.Row(
                key=f"home_at_{item.id}",
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, size=15, color=theme.WARNING),
                    ft.Text(item.detail or item.type, size=12.5, expand=True,
                            color=theme.text_primary(page), max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                    common.text(t("home.open", lang), on_click=lambda e: on_goto("experience")),
                ],
            )
        )


def _build_part3(ctx):
    kpis = ctx.kpis
    lang = ctx.lang
    money_of = ctx.money_of
    on_goto = ctx.on_goto
    page = ctx.page
    rows = ctx.rows
    state = ctx.state
    status_row = ctx.status_row
    store_mode = ctx.store_mode
    for receipt in ctx.waiting:
        if any(str(receipt.get("order_id")) in (r.detail or "") for r in ctx.attention_items):
            continue
        flag = ""
        if receipt.get("match_state") == "amount_mismatch":
            flag = f" · {t('home.amount_mismatch', lang)}"
        elif receipt.get("kind") == "image":
            flag = f" · {t('home.receipt_photo', lang)}"
        rows.append(
            ft.Row(
                key=f"home_wait_{receipt.get('order_id')}",
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.RECEIPT_LONG_ROUNDED, size=15, color=theme.PRIMARY),
                    ft.Text(
                        t("home.waiting_row", lang, order_id=jalali.fa_digits(receipt.get("order_id") or 0),
                          amount=jalali.fa_digits(f"{int(receipt.get('total_irr') or 0):,}")) + flag,
                        size=12.5, expand=True, color=theme.text_primary(page),
                        max_lines=2, overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    common.text(t("home.check", lang), on_click=lambda e: on_goto("orders")),
                ],
            )
        )

    check_card = common.card(
        page,
        ft.Column(
            spacing=10,
            controls=[
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Icon(ft.Icons.CHECKLIST_ROUNDED, size=17, color=theme.PRIMARY),
                        ft.Text(t("home.needs_check", lang), size=14, weight=ft.FontWeight.W_600),
                    ],
                ),
                *(rows or [ft.Text(t("home.all_clear", lang), size=12.5, color=theme.text_secondary(page))]),
            ],
        ),
    )

    # ------------------------------------------------------------ نمودارِ هفتگی
    chart = ft.Container(height=0)
    if store_mode and ctx.report is not None and getattr(ctx.report, "by_day", None):
        days = list(ctx.report.by_day)[-CHART_DAYS:]
        peak = max([abs(int(v or 0)) for _label, v in days] + [1])
        bars = []
        for idx, (label, value) in enumerate(days):
            height = max(4, int(74 * abs(int(value or 0)) / peak))
            bars.append(
                ft.Container(
                    # قلم ۴: ستون‌ها عرضِ ثابت (۱۴×۱۶ پیکسل) ندارند؛ با expand تقسیم
                    # می‌شن، پس هر پنجره‌ای سرِ خودش جا می‌شن و بیرون نمی‌زنن.
                    expand=True,
                    height=height,
                    border_radius=6,
                    bgcolor=(theme.ACCENT if idx == len(days) - 1 else theme.PRIMARY) if int(value or 0) > 0 else theme.CHART_BAR_EMPTY,
                    tooltip=f"{jalali.fa_digits(label)} · {money_of(int(value or 0))}",
                )
            )
        chart = common.card(
            page,
            ft.Column(
                spacing=10,
                controls=[
                    ft.Text(t("home.week_chart", lang), size=14, weight=ft.FontWeight.W_600),
                    ft.Row(spacing=6, alignment=ft.MainAxisAlignment.START, controls=bars,
                           vertical_alignment=ft.CrossAxisAlignment.END),
                    ft.Text(t("home.week_hint", lang), size=11, color=theme.text_secondary(page)),
                ],
            ),
        )

    controls = [status_row]
    ctx.controls = controls
    controls.append(ai_mode_banners.always_on_banner(page, lang))  # B4
    simple_banner = ai_mode_banners.simple_mode_banner(page, lang, state)  # B2: مدلِ کوچک ⇒ «حالتِ ساده»
    if simple_banner is not None:
        controls.append(simple_banner)
    if kpis:
        controls.append(
            ft.ResponsiveRow(
                key="home_kpi_row",
                columns=12,
                spacing=12,
                run_spacing=12,
                alignment=ft.MainAxisAlignment.START,
                controls=kpis,
            )
        )
    controls.append(check_card)
    if not isinstance(chart, ft.Container) or chart.height != 0:
        controls.append(chart)


def build(page: ft.Page, lang: str, state, manager, order_store, product_store, on_goto) -> ft.Control:
    """``on_goto(target)`` به صفحه‌ی درست می‌بَرَد (خانه هیچ کاری رو انجام نمی‌ده)."""
    ctx = SimpleNamespace(lang=lang, manager=manager, on_goto=on_goto, order_store=order_store, page=page, product_store=product_store, state=state)
    _build_part1(ctx)
    _build_part2(ctx)
    _build_part3(ctx)
    controls = ctx.controls
    return common.screen_frame(
        page,
        common.page_header(page, ft.Icons.SPACE_DASHBOARD_ROUNDED, t("home.title", lang),
                           t("home.subtitle", lang, name=state.user_name or ""), hero=True),
        controls,
        key="home_frame",
    )
