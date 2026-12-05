"""
طرح رنگی و تایپوگرافی «کسب‌وکار هوشمند» (نسخه محلی) — هویتِ «Aurora» (۱٫۲٫۰).

ایندیگو←بنفش برای برند و اکشن‌های اصلی، خنثی‌هایِ سردِ آبی‌خاکستری برای سطح‌ها (روشن و تیره)،
یک کهربایی فقط برای «انتخاب‌شده»، و رنگ‌هایِ معنایی (موفق/هشدار/خطا/اطلاع) با کنتراستِ خوانا.
فونت هر دو زبان: Vazirmatn (طراحی‌شده برای فارسی و لاتین با هم).
"""

import flet as ft

def alpha(color: str, value) -> str:
    """رنگِ نیمه‌شفاف در قالبِ Flet (``#AARRGGBB``؛ آلفا *اول* می‌آید، نه آخر).

    ``value``: عددِ ۰ تا ۲۵۵ یا کسرِ ۰ تا ۱. نوشتنِ ``#RRGGBBAA`` در Flet رنگِ اشتباه می‌دهد (مثلاً سفیدِ ۸٪ زرد می‌شود)."""
    base = color.lstrip("#")[-6:]
    level = round(value * 255) if isinstance(value, float) and value <= 1 else int(value)
    return f"#{max(0, min(255, level)):02X}{base}"


# --- پالت (۱٫۲٫۰: هویتِ بصریِ تازه «Aurora») ---
# ایندیگو → بنفش برای برند، خنثی‌هایِ سردِ آبی-خاکستری برای سطح‌ها، و کهربایی فقط برای «انتخاب‌شده».
PRIMARY = "#4F46E5"
PRIMARY_LIGHT = "#818CF8"
ACCENT = "#F59E0B"
ACCENT_DARK = "#B45309"
BRAND_WARM = "#C026D3"  # سرِ دیگرِ گرادیانِ برند (بنفش-سرخابی)

SURFACE_LIGHT = "#F3F5FB"
SURFACE_DARKMODE = "#0B1020"
CARD_LIGHT = "#FFFFFF"
CARD_DARKMODE = "#131A2F"

TEXT_PRIMARY_LIGHT = "#0F172A"
TEXT_PRIMARY_DARKMODE = "#EEF2FF"
TEXT_SECONDARY_LIGHT = "#56627F"
TEXT_SECONDARY_DARKMODE = "#A3AECB"

SUCCESS = "#15803D"
DANGER = "#DC2626"
WARNING = "#B45309"  # هشدارِ غیرخطرناک (مبلغِ رسید نمی‌خونه، موجودیِ کم)
INFO = "#0369A1"  # نکته‌ی خنثی (راهنمایی، وضعیتِ عادی)

# ---- قاعده‌ی رنگِ «توجه» (قلم ۳ — شکایتِ مالک: «قهوه‌ایِ بی‌مورد برای جلبِ توجه») ----
# ACCENT / ACCENT_DARK فقط هویتِ برند و وضعیتِ «انتخاب‌شده» هستند: لوگو، نقطه‌ی آیتمِ
# فعالِ منو، کارتِ برگزیده، زبانِ فعال، سِریِ اصلیِ نمودار.
# هر چیزِ دیگری که معنی‌اش از پالتِ معنایی می‌آید، رنگِ معنایی خودش را می‌گیرد:
#   WARNING  ← هشدارِ غیرخطرناک و «در انتظارِ بررسی» (تأییدِ سفارش، رباتِ خاموش، تأییدِ ارسال)
#   DANGER   ← خطر/خرابی/ردِ عملیات (خطای شبکه، مبلغِ نمی‌خونه، حذف)
#   SUCCESS  ← موفقیت و انجام‌شده
#   INFO     ← نکته‌ی خنثی (بنرِ «نسخه‌ی تازه»، راهنما، وضعیتِ عادی)
# پس هیچ صفحه‌ای برای «باید دیده بشه چون مشکلی هست» حق ندارد از ACCENT استفاده کند.

# مقیاس‌هایِ طراحی — تا صفحه‌ها به‌جای عددِ دلخواه، از یک‌جا وزن/فاصله/گردی بگیرن
RADIUS_CARD = 20  # ۱٫۲٫۰: گردیِ نرم‌تر برای کارت/سرتیتر
RADIUS_FIELD = 14
RADIUS_PILL = 999
SPACE_XS, SPACE_SM, SPACE_MD, SPACE_LG, SPACE_XL = 6, 10, 16, 24, 32
FONT_CAPTION, FONT_BODY, FONT_SUBTITLE, FONT_TITLE, FONT_DISPLAY = 11.5, 13.5, 15, 18, 24
BORDER_LIGHT = "#E2E8F4"
BORDER_DARKMODE = "#25304D"

# رنگِ روشنی که روی آن متنِ سفید می‌نشیند (دکمه‌ی توپُر، بنرهای تیره) — تا #FFFFFF
# در هر صفحه‌ای جدا نوشته نشه و یک‌جا عوض بشه
ON_SOLID = "#FFFFFF"

# خنثی‌هایِ بی‌رنگِ همان پالتِ کاغذی (قهوه‌ایِ روشنِ بسیار کم‌اشباع) — قبلاً همین
# مقدارها به‌صورت هگزِ خام در home/common/sidebar نوشته شده بود
CHART_BAR_EMPTY = "#E2E8F4"  # ستونِ خالیِ نمودارِ فروش (روزِ بی‌فروش)
STEP_DOT_IDLE = "#CBD3E6"  # نقطه‌ی مرحله‌ی «هنوز نرسیده» در آنبوردینگ
SIDEBAR_ON_DARK = "#86EFAC"  # نشانِ نسخه روی نوارِ کناریِ نیوی
SIDEBAR_TEXT_DIM = "#C7CEEA"  # متن/آیکنِ آیتمِ عادیِ منو
SIDEBAR_TEXT_FAINT = "#8590B3"  # سرتیترِ گروه و زیرنویسِ منو
SIDEBAR_ACTIVE_BG = "#1FFFFFFF"  # پس‌زمینه‌ی نیمه‌شفافِ آیتمِ فعالِ منو
SIDEBAR_DIVIDER = "#14FFFFFF"  # خطِ جداکننده‌ی گروه‌ها روی نیوی

# ---- مقیاسِ دکمه (قلم ۱ — شکایتِ مالک: «بعضی دکمه‌ها کوچک و بزرگ‌اند») ----
# فقط همین سه ارتفاع در کل برنامه وجود دارد؛ صفحه‌ها عددِ دلخواه نمی‌نویسند
BTN_LG = 46  # اکشنِ اصلیِ صفحه (ذخیره/ارسال/ادامه) — همان ارتفاعِ primary_buttonِ قدیم
BTN_MD = 40  # پیش‌فرضِ بقیه‌ی دکمه‌ها (فیلدِ اکشنِ کارت، ردیفِ ابزار)
BTN_SM = 34  # کنشِ کمکیِ متنی داخلِ ردیف/کارت (لغو، بعداً، کپی)
BTN_SIZES = {"lg": BTN_LG, "md": BTN_MD, "sm": BTN_SM}

# ---- مقیاسِ محتوا ----
CONTENT_MAX_WIDTH = 1040  # سقفِ عرضِ ستونِ محتوا؛ پنجره‌ی بزرگ‌شده متن را لبه‌به‌لبه نکِشَد
CONTENT_SIDE_CHROME = 328  # نوارِ کناری (۲۴۸) + حاشیه‌ی شناورِ آن (۲×۱۲) + حاشیه‌ی قابِ صفحه (۲×۲۸)
CONTENT_FRAME_PADDING = 28  # حاشیه‌ی پیش‌فرضِ screen_frame در هر طرف

# نیوی تیره‌تر برای گرادیان نوار کناری — همون PRIMARY ولی با عمق، نه یه رنگ تخت
SIDEBAR_GRADIENT_START = "#10132B"
SIDEBAR_GRADIENT_END = "#1E1B4B"

FONT_FAMILY = "Vazirmatn"

FONT_PATHS = {
    "Vazirmatn": "fonts/Vazirmatn-Regular.ttf",
    "Vazirmatn Medium": "fonts/Vazirmatn-Medium.ttf",
    "Vazirmatn Bold": "fonts/Vazirmatn-Bold.ttf",
}


# ---- پالتِ خنثیِ نوارِ اسکرول (قلم ۱/۴ — شکایتِ مالک: «رنگِ اسکرول‌ها به UI نمی‌خورد») ----
# thumb دیگر PRIMARY (نیویِ تقریباً مشکی) نیست: از میانه‌ی BORDER_* و TEXT_SECONDARY_*
# می‌آید، یعنی همان خاکستریِ گرمِ سطحِ کارت، فقط کمی تیره‌تر تا دیده شود.
SCROLL_THUMB_LIGHT = "#B4BDD6"
SCROLL_THUMB_DARK = "#5A6690"
SCROLL_TRACK_LIGHT = alpha(BORDER_LIGHT, 0x99)  # نیمه‌شفاف: بک‌گراندِ کاغذی از زیرش معلوم باشه
SCROLL_TRACK_DARK = alpha(BORDER_DARKMODE, 0x99)


def scrollbar_theme(dark: bool = False) -> ft.ScrollbarTheme:
    """نوارِ اسکرولِ باریک، خنثی و همیشه‌دیده.

    دو چیز لازم بود: (۱) مخفی نبودن — قلم ۴: کاربر برای فهمیدنِ «ادامه دارد؟» نباید حدس بزند؛
    (۲) هم‌خانواده بودن با سطحِ کارت — قبلاً thumb با PRIMARY (نیویِ تقریباً مشکی) رنگ می‌شد،
    پس روی کاغذِ کرم یک میله‌ی تیره‌ی بیگانه می‌خوابید. حالا thumb از میانه‌ی BORDER و
    TEXT_SECONDARY می‌آید (خاکستریِ ملایمِ همان پالت) و track نیمه‌شفاف است.
    """
    return ft.ScrollbarTheme(
        thickness=8,
        radius=6,
        thumb_color=SCROLL_THUMB_DARK if dark else SCROLL_THUMB_LIGHT,
        track_color=SCROLL_TRACK_DARK if dark else SCROLL_TRACK_LIGHT,
        interactive=True,
        thumb_visibility=True,  # ALWAYS در screen_frame + این = همیشه دیده می‌شه
        track_visibility=True,
    )


def build_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme_seed=PRIMARY,
        font_family=FONT_FAMILY,
        use_material3=True,
        scrollbar_theme=scrollbar_theme(False),
    )


def build_dark_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme_seed=PRIMARY_LIGHT,
        font_family=FONT_FAMILY,
        use_material3=True,
        scrollbar_theme=scrollbar_theme(True),
    )


def card_bgcolor(page: ft.Page) -> str:
    return CARD_DARKMODE if page.theme_mode == ft.ThemeMode.DARK else CARD_LIGHT


def surface_bgcolor(page: ft.Page) -> str:
    return SURFACE_DARKMODE if page.theme_mode == ft.ThemeMode.DARK else SURFACE_LIGHT


def border_color(page: ft.Page) -> str:
    return BORDER_DARKMODE if page.theme_mode == ft.ThemeMode.DARK else BORDER_LIGHT


def content_side_gap(page: ft.Page) -> float:
    """فاصله‌ی اضافیِ هر دو طرفِ محتوا، فقط روی پنجره‌ی کشیده (قلم ۴: «صفحه انگار زوم شده»).

    روی پنجره‌ی بزرگ‌شده متن و کارت نباید لبه‌به‌لبه کشیده شود؛ روی پنجره‌ی کوچک هیچ
    فاصله‌ی اضافه‌ای نمی‌شه، چون باعثِ اسکرول/بریدگیِ افقی می‌شه. وسط‌چین با حاشیه‌ی مساوی
    انجام می‌شه (نه ``width`` روی ستون) تا ``expand`` و اسکرولِ عمودیِ قاب نشکنن.
    ``page.width`` فقط روی صفحه‌ی واقعی هست؛ در تست‌های FakePage نبودش یعنی «سقفی لازم نیست».
    """
    total = getattr(page, "width", None) or 0
    try:
        available = float(total) - CONTENT_SIDE_CHROME
    except (TypeError, ValueError):  # pragma: no cover — مقدارِ عجیب از میزبان
        return 0.0
    if available <= CONTENT_MAX_WIDTH:
        return 0.0
    return (available - CONTENT_MAX_WIDTH) / 2


def text_primary(page: ft.Page) -> str:
    """رنگِ متنِ اصلی — با تمِ روشن/تاریک عوض می‌شه (در صفحه‌ها رنگِ ثابت نگذاریم)."""
    return TEXT_PRIMARY_DARKMODE if page.theme_mode == ft.ThemeMode.DARK else TEXT_PRIMARY_LIGHT


def text_secondary(page: ft.Page) -> str:
    return TEXT_SECONDARY_DARKMODE if page.theme_mode == ft.ThemeMode.DARK else TEXT_SECONDARY_LIGHT


HERO_END = "#3730A3"  # سرِ ایندیگویِ عمیقِ گرادیانِ برند (۱٫۲٫۳: هم‌رنگِ لوگویِ تازه؛ قبلاً بنفشِ گل‌آلود)


def card_shadow(page: ft.Page) -> ft.BoxShadow:
    """سایه‌ی نرمِ یکسان برای کارت‌ها و سرتیتر؛ در تمِ تیره غلیظ‌تر تا سطح از زمینه جدا بماند."""
    dark = page.theme_mode == ft.ThemeMode.DARK
    return ft.BoxShadow(blur_radius=24, color="#66000000" if dark else "#144F46E5", offset=ft.Offset(0, 8))


def hero_gradient() -> ft.LinearGradient:
    """گرادیانِ برندِ ایندیگو←بنفش (متنِ سفید روی آن همیشه خوانا است، در هر دو تم)."""
    return ft.LinearGradient(
        begin=ft.Alignment.TOP_LEFT,
        end=ft.Alignment.BOTTOM_RIGHT,
        colors=[PRIMARY, HERO_END],
    )


def sidebar_gradient() -> ft.LinearGradient:
    """گرادیان ظریف نیوی برای نوار کناری — یه رنگ تخت خیلی «فلت»/جنریک به
    نظر می‌رسه؛ یه گرادیان خیلی کم‌جزئیات همون پالت رو عمیق‌تر نشون می‌ده."""
    return ft.LinearGradient(
        begin=ft.Alignment.TOP_CENTER,
        end=ft.Alignment.BOTTOM_CENTER,
        colors=[SIDEBAR_GRADIENT_START, SIDEBAR_GRADIENT_END],
    )
