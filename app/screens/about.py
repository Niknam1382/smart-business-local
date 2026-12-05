"""صفحه‌ی «درباره» (N15 + N14a): نسخه و بررسیِ به‌روزرسانی، سازنده، گزارشِ مشکل و فرمِ کوچکِ حمایتِ اختیاری.

فرمِ حمایت فقط همین‌جاست (نه در رباتِ مشتری): مبلغِ «تومان» و پیام رو کاربر خودش تایپ می‌کنه (بدونِ مبلغ/پیامِ آماده)،
لینکِ وب‌اینتنتِ دارمت ساخته و در مرورگر باز می‌شه؛ برنامه هیچ داده‌ای نمی‌فرسته و به هیچ سرویس بیرونی وصل نمی‌شه.
"""

from __future__ import annotations

import flet as ft

from app import branding, theme
from app.core import about_info, support_link, updater
from app.i18n import t
from app.screens import common
from app.core import update_selfcheck
from app.version import RELEASE_NOTE_EN, RELEASE_NOTE_FA, __version__
from types import SimpleNamespace


def _build_part1(ctx):
    can_install = ctx.can_install
    checker = ctx.checker
    lang = ctx.lang
    on_install = ctx.on_install
    page = ctx.page
    save = ctx.save
    state = ctx.state
    version = ctx.version
    secondary = theme.text_secondary(page)
    ctx.secondary = secondary

    # ------------------------------------------------------------ نسخه و به‌روزرسانی ----
    check_result = ft.Text("", key="about_check_result", size=12.5, color=secondary, visible=False)
    update_link = common.text(
        t("about.update_open", lang), key="about_update_link", visible=False,
        on_click=lambda e: common.open_url(page, str(update_link.data or "")),
    )

    install_btn = common.secondary(
        t("update.install", lang), key="about_update_install", visible=False,
        on_click=lambda e: on_install(install_btn.data) if on_install is not None and install_btn.data is not None else None,
    )

    def show_result(text: str, ok: bool = True) -> None:
        check_result.value = text
        check_result.color = theme.SUCCESS if ok else secondary
        check_result.visible = True

    def on_check(e=None) -> None:
        if checker is None:
            return
        show_result(t("about.checking", lang), ok=False)
        update_link.visible = False
        install_btn.visible = False
        page.update()

        def work() -> None:
            result = checker.check(force=True)

            def paint() -> None:  # نقاشی فقط روی حلقه‌ی رابط (۱٫۲٫۱)
                if result.status == updater.STATUS_UPDATE and result.info is not None:
                    show_result(t("about.update_available", lang, version=result.info.version))
                    update_link.data = result.info.html_url
                    update_link.visible = True
                    install_btn.data = result.info
                    install_btn.visible = bool(on_install is not None and can_install is not None and can_install(result.info))  # N14b
                elif result.status == updater.STATUS_CURRENT:
                    show_result(t("about.up_to_date", lang, version=version))
                else:
                    show_result(t("about.check_failed", lang), ok=False)
                page.update()

            common.run_on_ui(page, paint)

        page.run_thread(work)

    def on_auto(e) -> None:
        state.update_check_enabled = bool(auto_switch.value)
        save()

    auto_switch = ft.Switch(
        key="about_auto_check", label=t("about.auto_check", lang), value=bool(getattr(state, "update_check_enabled", True)), on_change=on_auto
    )

    version_card = common.card(
        page,
        ft.Column(
            spacing=10,
            controls=[
                ft.Row(
                    spacing=12,
                    controls=[
                        common.logo_badge(44),
                        ft.Column(
                            spacing=2,
                            tight=True,
                            controls=[
                                ft.Text(t("app.title", lang), size=17, weight=ft.FontWeight.W_700),
                                ft.Text(t("about.version", lang, version=version), key="about_version", size=13, color=secondary),
                            ],
                        ),
                    ],
                ),
                *([ft.Text(RELEASE_NOTE_EN if lang == "en" else RELEASE_NOTE_FA, key="about_release_note", size=12.5, weight=ft.FontWeight.W_600, color=theme.INFO)]
                  if (RELEASE_NOTE_EN if lang == "en" else RELEASE_NOTE_FA) else []),
                ft.Text(t("about.license", lang), size=12.5, color=secondary),
                ft.Row(
                    spacing=10,
                    wrap=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        common.secondary(t("about.check", lang), key="about_check", icon=ft.Icons.REFRESH_ROUNDED,
                                         size="sm", on_click=on_check, disabled=checker is None),
                        check_result,
                        update_link,
                        install_btn,
                    ],
                ),
                auto_switch,
                ft.Text(t("about.auto_check_hint", lang), size=11.5, color=secondary),
            ],
        ),
    )
    ctx.version_card = version_card

    # ------------------------------------------------- خودآزمونِ آپدیت: قبل/بعد (۱٫۲٫۰) ----
    def data_check_card() -> ft.Control:
        facts = update_selfcheck.collect(state)
        cmp = update_selfcheck.compare(state)
        names = {"products": t("selfcheck.products", lang), "orders": t("selfcheck.orders", lang), "settings_keys": t("selfcheck.settings", lang),
                 "backups": t("selfcheck.backups", lang), "secret_key": t("selfcheck.secret", lang), "model": t("selfcheck.model", lang)}
        lines: list[ft.Control] = [ft.Text(t("selfcheck.now", lang, version=version, products=facts["products"] if facts["products"] is not None else "—",
                                             orders=facts["orders"] if facts["orders"] is not None else "—",
                                             model=facts["model_name"] or "—"), key="selfcheck_now", size=12.5, color=secondary, selectable=True),
                                   ft.Text(t("selfcheck.dir", lang, path=facts["data_dir"]), size=11.5, color=secondary, selectable=True)]
        if cmp is None:
            lines.append(ft.Text(t("selfcheck.none", lang), key="selfcheck_none", size=12, color=secondary))
        else:
            lines.append(ft.Text(t("selfcheck.compare_title", lang, before=cmp["before_version"], now=cmp["now_version"]), size=12.5, weight=ft.FontWeight.W_600))
            for row in cmp["rows"]:
                lines.append(ft.Text(f"{'✅' if row['ok'] else '⚠️'} {names.get(row['key'], row['key'])}: {row['before']} ← {row['after']}",
                                     key=f"selfcheck_{row['key']}", size=12, color=theme.SUCCESS if row["ok"] else theme.WARNING, selectable=True))
            lines.append(ft.Text(t("selfcheck.all_ok" if cmp["all_ok"] else "selfcheck.some_bad", lang), key="selfcheck_verdict", size=12.5,
                                 weight=ft.FontWeight.W_600, color=theme.SUCCESS if cmp["all_ok"] else theme.WARNING))
        return common.card(page, ft.Column(spacing=6, controls=[common.section_header(ft.Icons.FACT_CHECK_ROUNDED, t("selfcheck.title", lang)), *lines]))
    ctx.data_check_card = data_check_card

    # ------------------------------------------------------------------- سازنده ----
    copied = ft.Text(t("about.email_copied", lang), key="about_email_copied", size=12, color=theme.SUCCESS, visible=False)
    ctx.copied = copied

    def on_copy_email(e=None) -> None:
        if common.copy_text(page, branding.CONTACT_EMAIL):
            copied.visible = True
            page.update()
    ctx.on_copy_email = on_copy_email

    creator_name = branding.CREATOR_NAME_EN if lang == "en" else branding.CREATOR_NAME_FA
    ctx.creator_name = creator_name


def _build_part2(ctx):
    copied = ctx.copied
    creator_name = ctx.creator_name
    data_check_card = ctx.data_check_card
    lang = ctx.lang
    on_copy_email = ctx.on_copy_email
    page = ctx.page
    secondary = ctx.secondary
    support_first = ctx.support_first
    version = ctx.version
    version_card = ctx.version_card
    creator_card = common.card(
        page,
        ft.Column(
            spacing=10,
            controls=[
                common.section_header(ft.Icons.PERSON_OUTLINE_ROUNDED, t("about.creator", lang)),
                ft.Text(t("about.creator_line", lang, name=creator_name), size=13.5),
                ft.Row(
                    spacing=8,
                    wrap=True,
                    controls=[
                        common.secondary(t("about.github", lang), key="about_github", icon=ft.Icons.CODE_ROUNDED, size="sm", on_click=lambda e: common.open_url(page, branding.GITHUB_PROFILE)),
                        common.secondary(t("about.instagram", lang), key="about_instagram", icon=ft.Icons.OPEN_IN_NEW_ROUNDED, size="sm", on_click=lambda e: common.open_url(page, branding.INSTAGRAM)),
                        common.secondary(t("about.email_copy", lang), key="about_email_copy", icon=ft.Icons.CONTENT_COPY_ROUNDED, size="sm", on_click=on_copy_email),
                        common.secondary(t("about.notices", lang), key="about_notices", icon=ft.Icons.GAVEL_ROUNDED, size="sm",
                                         on_click=lambda e: common.open_url(page, branding.third_party_notices_url())),
                        common.secondary(t("about.report", lang), key="about_report", icon=ft.Icons.BUG_REPORT_OUTLINED, size="sm",
                                         on_click=lambda e: common.open_url(page, about_info.issue_url(version))),
                    ],
                ),
                ft.Text(branding.CONTACT_EMAIL, key="about_email", size=12.5, color=secondary, selectable=True),
                copied,
                ft.Text(t("about.report_hint", lang), size=11.5, color=secondary),
            ],
        ),
    )

    # --------------------------------------------------------- حمایت (کوچک و اختیاری) ----
    amount = ft.TextField(key="support_amount", label=t("support.amount", lang), border_radius=10, width=220, keyboard_type=ft.KeyboardType.NUMBER)
    message = ft.TextField(key="support_message", label=t("support.message", lang), border_radius=10, expand=True)
    counter = ft.Text(support_link.message_counter(""), key="support_counter", size=11.5, color=secondary)
    error = ft.Text("", key="support_error", size=12.5, color=theme.DANGER, visible=False)
    link_ready = ft.Text(t("support.link_ready", lang), key="support_link_ready", size=12, color=theme.SUCCESS, visible=False)
    link_text = ft.Text("", key="support_link_text", size=11, color=secondary, selectable=True, visible=False)
    copy_link = common.text(t("support.copy_link", lang), key="support_copy", visible=False, on_click=lambda e: common.copy_text(page, str(link_text.value or "")))

    def on_message_change(e=None) -> None:
        counter.value = support_link.message_counter(message.value)
        counter.color = theme.DANGER if support_link.utf16_len(message.value or "") > branding.DARAMET_MESSAGE_MAX else secondary
        page.update()

    message.on_change = on_message_change

    def on_make(e=None) -> None:
        try:
            url = support_link.build_support_link(amount.value or "", message.value or "")
        except support_link.SupportLinkError as exc:
            error.value = str(exc)
            error.visible = True
            link_ready.visible = link_text.visible = copy_link.visible = False
            page.update()
            return
        error.visible = False
        link_text.value = url
        link_ready.visible = link_text.visible = copy_link.visible = True
        common.open_url(page, url)
        page.update()

    if branding.DARAMET_WEBINTENT_ENABLED:
        support_controls: list = [
            ft.Text(t("support.note", lang), key="support_note", size=12.5, color=secondary),
            ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.START, controls=[amount, message]),
            counter,
            error,
            common.primary(t("support.make", lang), key="support_make", icon=ft.Icons.FAVORITE_BORDER_ROUNDED, on_click=on_make),
            link_ready,
            link_text,
            copy_link,
        ]
    else:  # دارمت وب‌اینتنت را نپذیرفت ⇒ فقط پروفایل
        support_controls = [
            ft.Text(t("support.note", lang), key="support_note", size=12.5, color=secondary),
            common.primary(t("support.profile", lang), key="support_profile", icon=ft.Icons.OPEN_IN_NEW_ROUNDED, on_click=lambda e: common.open_url(page, branding.daramet_profile_url())),
        ]
    support_tile = common.card(
        page,
        ft.ExpansionTile(
            key="support_tile",
            expanded=support_first,  # از راهِ آیتمِ منو آمده: فرم را باز نشان بده، نه یک tile جمع‌شده
            title=ft.Text(t("support.title", lang), size=13.5, weight=ft.FontWeight.W_600),
            controls=[ft.Container(padding=ft.Padding.only(left=6, right=6, bottom=12), content=ft.Column(spacing=10, controls=support_controls))],
        ),
        padding=6,
    )

    # کارتِ حمایت فقط در صفحه‌ی «پشتیبانی/حمایت» است؛ «درباره» باید درباره‌ی خودِ برنامه باشد.
    cards = [support_tile, version_card, creator_card] if support_first else [version_card, data_check_card(), creator_card]
    ctx.cards = cards


def build(page: ft.Page, lang: str, state, save, checker=None, version: str = __version__, can_install=None, on_install=None, support_first: bool = False) -> ft.Control:
    """``support_first``: وقتی از راهِ آیتمِ «حمایت از سازنده» در منو میاد، همان کارت اول
    نمایش داده می‌شه (نه اینکه کاربر باید پایینِ صفحه‌ی «درباره» رو بگردَد)."""
    ctx = SimpleNamespace(can_install=can_install, checker=checker, lang=lang, on_install=on_install, page=page, save=save, state=state, support_first=support_first, version=version)
    _build_part1(ctx)
    _build_part2(ctx)
    cards = ctx.cards
    return common.screen_frame(
        page,
        common.page_header(page, ft.Icons.FAVORITE_ROUNDED if support_first else ft.Icons.INFO_OUTLINE_ROUNDED,
                           t("support.title", lang) if support_first else t("about.title", lang),
                           t("support.note", lang) if support_first else t("about.subtitle", lang)),
        cards,
        key="about_page",
    )
