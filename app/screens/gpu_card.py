"""کارتِ «شتابِ گرافیکی» (قلم ۲ از باگ‌هایِ گزارش‌شدهٔ مالک).

یک نصبِ واحد، دو سرنوشت: رویِ ماشینِ بدونِ کارتِ NVIDIA همان CPU می‌مونه و هیچ چیزی دانلود
نمی‌شه؛ رویِ ماشینِ دارایِ کارت، برنامه خودش «بستهٔ شتاب» رو از انتشارِ رسمیِ llama.cpp دانلود،
با SHA-256 راستی‌آزمایی، جای‌گذاری و فعال می‌کنه — و اگر خودِ بیلد بعد ازِ نصب هم GPU رو نشناخت،
همان‌جا rollback می‌شه تا موتورِ خراب انتخاب‌شده نماند.

کلِ منطق در ``app/core/gpu_pack.py`` است؛ این صفحه هیچ عددی رو محاسبه نمی‌کنه و هیچ ادعایی
نمی‌سازد: وضعیت، اندازه‌ها و نتیجهٔ کار رو از همان ماژول می‌خونه. ``pack`` فقط برایِ تست
تزریق می‌شه (جایگزینِ ماژول با همان API).
"""

from __future__ import annotations

import logging

import flet as ft

from app import theme
from app.core import gpu_pack
from app.screens import common

logger = logging.getLogger(__name__)


_S = {
    "title": ("شتابِ گرافیکی (اختیاری)", "GPU acceleration (optional)"),
    "intro": (
        "برنامه یک نسخه دارد. اگر کارتِ NVIDIA داشته باشی، بستهٔ شتاب رو خودش دانلود و فعال می‌کنه "
        "تا پاسخ سریع‌تر و با فشارِ کمترِ CPU بیاید؛ اگر نداشته باشی، همان CPU می‌مونه و چیزی "
        "دانلود نمی‌شه.",
        "One build. With an NVIDIA card the app downloads and activates an acceleration pack so answers "
        "come faster with less CPU load; without one it stays on CPU and downloads nothing.",
    ),
    "cuda": ("نسخهٔ CUDA", "CUDA version"),
    "enabled": ("اگر گرافیک بود، خودکار فعال شود", "Activate automatically when a GPU exists"),
    "install": ("نصب و فعال‌سازی", "Install and enable"),
    "resume": ("ادامهٔ نصب", "Resume install"),
    "cancel": ("لغو", "Cancel"),
    "uninstall": ("برداشتنِ بسته", "Remove the pack"),
    "check": ("بررسیِ دوباره", "Check again"),
    "gpu_none": ("کارتِ NVIDIA پیدا نشد؛ این ماشین CPU است و بستهٔ شتاب لازم ندارد.",
                 "No NVIDIA card found — this machine is CPU-only and needs no pack."),
    "gpu_yes": ("کارت: {model}{vram}", "Card: {model}{vram}"),
    "sizes": ("حجمِ دانلود: {total} مگابایت — {parts}", "Download size: {total} MB — {parts}"),
    "absent": ("بستهٔ شتاب نصب نشده؛ پاسخ‌ها روی CPU ساخته می‌شوند.", "No acceleration pack; answers are built on CPU."),
    "partial": ("نصبِ نصفه: {files} فایل آماده است. «ادامهٔ نصب» از همان‌جا ادامه می‌ده.",
                "Partial install: {files} file(s) ready. “Resume install” continues from where it stopped."),
    "active": ("✅ فعال است: پاسخ‌ها روی {gpu} محاسبه می‌شوند.", "✅ Active: answers are computed on {gpu}."),
    "cpu_fallback": ("⚠️ بسته نصب است ولی خودِ موتور گرافیک رو نشناخت؛ برنامه به CPU برگشت.",
                     "⚠️ The pack is installed but the engine rejected a GPU; the app fell back to CPU."),
    "restart": ("بسته فعال شد؛ برایِ دیدنِ اثرش برنامه رو یک‌بار ببند و دوباره باز کن.",
                "The pack is active — close and reopen the app once for it to take effect."),
    "busy": ("در حالِ دانلود… اگر خواستی «لغو» رو بزن.", "Downloading… press “Cancel” if you want to stop."),
    "cancelling": ("در حالِ لغو…", "Cancelling…"),
    "checking": ("دانلود تمام شد و فایل‌ها در حالِ بررسی‌اند. این مرحله رو نمی‌شه نیمه‌کاره رها کرد؛ چند لحظه صبر کن.",
                 "The download is done and the files are being checked. This step can't be stopped halfway; wait a moment."),
    "cancelled": ("لغو شد؛ ادامه‌اش بعداً ممکن است. فایل‌هایِ دانلودشده پاک نشده‌اند.",
                  "Cancelled. You can continue later; the downloaded files were kept."),
    "removed": ("بسته برداشته شد؛ محاسبه دوباره روی CPU است.", "Pack removed; computing is back on CPU."),
    "saved": ("ذخیره شد.", "Saved."),
    "failed": ("⚠️ {detail}", "⚠️ {detail}"),
    "offer_title": ("کارتِ گرافیکِ NVIDIA پیدا شد", "An NVIDIA graphics card was found"),
    "offer_body": (
        "کارتِ «{gpu}» روی این سیستم هست. برایِ پاسخ‌هایِ سریع‌تر و فشارِ کمترِ پردازنده می‌تونیم «بسته‌یِ شتاب» رو "
        "دانلود و فعال کنیم (حدود {mb} مگابایت، از منبعِ رسمی، با بررسیِ سالم‌بودنِ فایل). بدونِ اجازه‌یِ تو چیزی دانلود "
        "نمی‌شه؛ اگر الان نخواهی، همان پردازنده کار می‌کنه و هر وقت خواستی از «تجربه‌یِ ربات» می‌تونی نصبش کنی.",
        "Your “{gpu}” card is available. For faster answers and less CPU load we can download and enable the acceleration "
        "pack (about {mb} MB, from the official llama.cpp release, verified). Nothing downloads without your permission; "
        "if you say no, the CPU keeps working and you can install it later from the bot experience page.",
    ),
    "offer_yes": ("دانلود و فعال‌سازی ({mb} MB)", "Download and enable ({mb} MB)"),
    "offer_later": ("بعداً", "Later"),
    "offer_never": ("دیگر نپرس", "Don't ask again"),
    "not_supported": ("بستهٔ شتاب فقط روی ویندوزِ دارایِ کارتِ NVIDIA معنا دارد.",
                      "The acceleration pack only makes sense on Windows with an NVIDIA card."),
}


def S(key: str, lang: str, **kw) -> str:
    fa, en = _S[key]
    text = en if lang == "en" else fa
    return text.format(**kw) if kw else text


def _status(st, lang: str, labels) -> None:
    """سطرِ وضعیت + در دسترس‌بودنِ دکمه‌ها — فقط از دادهٔ ``gpu_pack``، بدونِ حدس."""
    secondary = labels["secondary"]
    if not st.windows or not st.supported:
        st_line, color = S("not_supported", lang), secondary
    elif not st.has_nvidia:
        st_line, color = S("gpu_none", lang), secondary
    elif st.active:
        st_line, color = S("active", lang, gpu=st.gpu_model or "GPU"), theme.SUCCESS
    elif st.verified == "cpu":
        st_line, color = S("cpu_fallback", lang), theme.WARNING
    elif st.state == gpu_pack.STATE_PARTIAL:
        st_line, color = S("partial", lang, files=len(st.files)), theme.WARNING
    elif st.state == gpu_pack.STATE_INSTALLED:
        st_line, color = S("restart", lang), theme.INFO
    else:
        st_line, color = S("absent", lang), secondary
    labels["state"].value, labels["state"].color = st_line, color
    labels["gpu"].value = (
        S("gpu_yes", lang, model=st.gpu_model or "NVIDIA",
          vram=f" — {st.gpu_vram_gb:g} گیگابایت" if st.gpu_vram_gb else "") if st.has_nvidia else ""
    )
    labels["gpu"].visible = bool(st.has_nvidia)
    can_work = bool(st.windows and st.supported and st.has_nvidia)
    labels["sizes"].value = ""
    labels["sizes"].visible = False
    if can_work:
        parts = labels["sizes_data"]
        labels["sizes"].value = S("sizes", lang, total=round(sum(mb for _n, mb in parts), 1),
                                 parts=" + ".join(f"{n} ({mb})" for n, mb in parts))
        labels["sizes"].visible = True
    labels["install"].visible = can_work and not st.active
    labels["install"].content = S("resume" if st.state == gpu_pack.STATE_PARTIAL else "install", lang)
    labels["uninstall"].visible = can_work and st.installed


def build(page: ft.Page, lang: str, settings, save_callback, pack=None) -> ft.Control:
    g = pack or gpu_pack
    secondary = theme.text_secondary(page)
    state = ft.Text("", key="gpu_state", size=13, weight=ft.FontWeight.W_600)
    gpu_line = ft.Text("", key="gpu_info", size=12, color=secondary)
    sizes_line = ft.Text("", key="gpu_sizes", size=12, color=secondary)
    note = ft.Text("", key="gpu_note", size=12.5, visible=False, selectable=True)
    bar = ft.ProgressRing(key="gpu_progress", width=22, height=22, visible=False, stroke_width=3)
    ui = {"busy": False, "cancel": False, "cancelling": False}

    def lock(busy: bool) -> None:
        """در حینِ کار همه‌ی دکمه‌ها جز «لغو» قفل می‌شوند؛ پایانِ واقعیِ کار آن‌ها رو باز می‌کنه."""
        for control in (install_btn, uninstall_btn, check_btn, cuda_dd, enabled):
            control.disabled = busy
        cancel_btn.visible = busy
        cancel_btn.disabled = False

    def show(text: str, ok: bool = True) -> None:
        note.value, note.color, note.visible = text, (theme.SUCCESS if ok else theme.WARNING), bool(text)

    def refresh() -> None:
        st = g.status(settings=settings)
        _status(st, lang, labels)
        page.update()

    def on_install(_e=None) -> None:
        if ui["busy"]:
            return
        ui["busy"], ui["cancel"], ui["cancelling"] = True, False, False
        settings.gpu_pack_cuda = cuda_dd.value or settings.gpu_pack_cuda
        save_callback()
        bar.visible, bar.value, note.visible = True, 0.0, False
        lock(True)
        show(S("busy", lang), True)
        page.update()

        def finish(result, error) -> None:
            ui["busy"], ui["cancelling"] = False, False
            lock(False)
            bar.visible = False
            if error is not None:  # «نشود» صریح: علت را می‌گوییم، چیزی نیمه‌کاره نمی‌ماند
                show(error, False)
            elif result.cancelled:
                show(S("cancelled", lang), True)
            elif result.ok and result.verified == "gpu":
                show(S("restart", lang) if result.restart_needed else S("saved", lang), True)
            elif result.rolled_back:
                show(S("cpu_fallback", lang) + (f"\n{result.detail}" if result.detail else ""), False)
            else:
                show(S("failed", lang, detail=result.detail or "—"), False)
            page.update()
            refresh()

        def worker() -> None:
            result, error = None, None
            try:
                result = g.install(settings=settings, cuda=cuda_dd.value or "",
                                   progress_cb=lambda done, total, phase="download": _tick(done, total, phase),
                                   cancel_cb=lambda: ui["cancel"])
            except g.GpuPackError as exc:
                error = str(exc)
            except Exception as exc:  # noqa: BLE001 — هر خطایِ دیگر هم باید دیده شود، نه اینکه نصب بی‌صدا بمیرد
                logging.getLogger(__name__).warning("نصبِ بسته‌ی شتاب با خطایِ غیرمنتظره قطع شد", exc_info=True)
                error = str(exc) or type(exc).__name__
            common.run_on_ui(page, lambda: finish(result, error))

        page.run_thread(worker)

    def _tick(done: int, total: int, phase: str = "download") -> None:
        def paint() -> None:
            bar.value = (done / total) if total else 0.0
            bar.visible = True
            if phase in ("extract", "verify") and not ui["cancelling"]:
                cancel_btn.disabled = True  # از اینجا به بعد لغو معنا ندارد
                show(S("checking", lang), True)
            page.update()

        common.run_on_ui(page, paint)

    def on_cancel(_e=None) -> None:
        if not ui["busy"] or ui["cancelling"]:
            return
        ui["cancel"], ui["cancelling"] = True, True
        cancel_btn.disabled = True  # فوراً قفل؛ پایانِ واقعی (finish) وضعیتِ «لغو شد» را نشان می‌دهد
        show(S("cancelling", lang), True)
        page.update()

    def on_uninstall(_e=None) -> None:
        if ui["busy"]:
            return
        ok, detail = g.uninstall(cuda=cuda_dd.value or "", settings=settings)
        show(detail if not ok else S("removed", lang), ok)
        refresh()

    def on_switch(_e=None) -> None:
        settings.gpu_pack_enabled = bool(enabled.value)
        save_callback()
        show(S("saved", lang), True)

    keys = g.target_keys()
    cuda_dd = ft.Dropdown(
        key="gpu_cuda", label=S("cuda", lang), border_radius=10, width=180,
        value=settings.gpu_pack_cuda if settings.gpu_pack_cuda in keys else (keys[0] if keys else ""),
        options=[ft.DropdownOption(key=k, text=k) for k in keys],
        on_select=lambda _e: refresh(),
    )
    enabled = ft.Switch(key="gpu_enabled", label=S("enabled", lang), value=bool(settings.gpu_pack_enabled), on_change=on_switch)
    install_btn = ft.FilledButton(key="gpu_install", content=S("install", lang), icon=ft.Icons.DOWNLOAD_ROUNDED, on_click=on_install)
    cancel_btn = ft.TextButton(key="gpu_cancel", content=S("cancel", lang), on_click=on_cancel, visible=False)
    uninstall_btn = ft.TextButton(key="gpu_uninstall", content=S("uninstall", lang), icon=ft.Icons.DELETE_OUTLINE_ROUNDED, on_click=on_uninstall)
    check_btn = ft.OutlinedButton(key="gpu_check", content=S("check", lang), icon=ft.Icons.REFRESH_ROUNDED, on_click=lambda _e: refresh())

    labels = {"state": state, "gpu": gpu_line, "sizes": sizes_line, "install": install_btn,
              "uninstall": uninstall_btn, "secondary": secondary, "sizes_data": []}
    # اندازه‌ها یک‌بار از ماژول خوانده می‌شوند (عددهایِ سنجیده‌شده، نه وعده‌یِ ساختگی)
    try:
        labels["sizes_data"] = list(g.describe_sizes(settings.gpu_pack_cuda or ""))
    except Exception:  # noqa: BLE001 — نبودِ فهرست نباید صفحه را ببندد
        logger.debug("خطایِ نادیده‌گرفته‌شده در build", exc_info=True)
        labels["sizes_data"] = []

    refresh()
    return common.card(
        page,
        ft.Column(
            key="gpu_card",
            spacing=10,
            controls=[
                ft.Text(S("title", lang), size=15, weight=ft.FontWeight.W_700),
                ft.Text(S("intro", lang), size=12.5, color=secondary),
                state,
                gpu_line,
                sizes_line,
                ft.Row(spacing=10, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                       controls=[cuda_dd, enabled, bar, install_btn, cancel_btn, uninstall_btn, check_btn]),
                note,
            ],
        ),
        padding=14,
    )
