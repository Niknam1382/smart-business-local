#!/usr/bin/env python3
"""ساختِ لوگویِ برنامه (نسخه‌ی ۱.۲.۳) — یک منبعِ هندسی ⇒ SVG + PNG (۱۶…۱۰۲۴) + ICO + ICNS + لایه‌هایِ اندروید
+ پیش‌نمایشِ GitHub (۱۲۸۰×۶۴۰) + بنرِ README. اجرایِ دوباره همان خروجیِ قبلی را می‌دهد.

    python scripts/make_icons.py                     # خروجی: assets/icons/ و assets/brand/
    python scripts/make_icons.py --alternatives      # دو طرحِ جایگزین در docs/brand/ (برایِ انتخابِ مالک)
    python scripts/make_icons.py --out /tmp/icons

طرحِ اصلی: «حبابِ گفتگو + کیسه‌یِ خرید» — کیسه‌ی سفید (دسته‌ی کمانی) که دمِ حبابِ گفتگو دارد و درونش سه نقطه‌یِ «در حالِ
تایپ» (وسطی نارنجی). یعنی: ربات، با مشتری‌ات حرف می‌زند و می‌فروشد. روی مربعِ گردِ ایندیگوی برند (``PRIMARY`` در
app/theme.py)، بدونِ گرادیان. در اندازه‌هایِ کوچک (≤۳۲ پیکسل) نقطه‌ها حذف می‌شوند تا شکل تمیز بماند؛ سیلوئتِ
«کیسه + دسته + دم» در ۱۶ پیکسل هم خوانا است. فقط به Pillow نیاز دارد (``pip install -r requirements-dev.txt``)؛
خودِ برنامه به Pillow وابسته نیست و خروجی‌ها در مخزن commit شده‌اند.
"""

from __future__ import annotations

import argparse
import logging
import math
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "assets" / "icons"
BRAND_OUT = ROOT / "assets" / "brand"
ALT_OUT = ROOT / "docs" / "brand"
FONT_DIR = ROOT / "assets" / "fonts"

SIZE = 1024
SS = 2  # ابرنمونه‌برداری برای لبه‌هایِ نرم
PRIMARY = (79, 70, 229)  # #4F46E5 — PRIMARY در app/theme.py
PRIMARY_DARK = (49, 46, 129)  # #312E81 — زمینه‌یِ بنر
ACCENT = (245, 158, 11)  # #F59E0B — ACCENT در app/theme.py
WHITE = (255, 255, 255)
CORNER = 230  # شعاعِ گوشه‌یِ مربعِ گرد
GLYPH_SCALE = 1.12  # گلیف را بزرگ می‌کند تا در ۱۶ پیکسل هم پُر و خوانا باشد
ICON_SIZES = (1024, 512, 256, 128, 64, 48, 32, 16)
SMALL_SIZES = (16, 24, 32)  # بدونِ جزئیات (نقطه‌ها)
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


# ----------------------------------------------------------------- هندسه (نقطه‌ایِ خالص؛ برایِ SVG و Pillow یکی است)


def hex_color(rgb) -> str:
    return "#%02X%02X%02X" % tuple(rgb)


def arc_points(cx, cy, r, a0, a1, steps=48):
    """نقاطِ کمانِ دایره؛ زاویه‌ها به درجه (۰=راست، ۹۰=پایین، چون محورِ y رو به پایین است)."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]


def half_ring(cx, cy, rx_out, ry_out, thick, steps=48):
    """نیم‌حلقه‌یِ بالایِ بیضی (دسته‌ی کیسه)؛ پهن و کم‌ارتفاع تا شبیهِ «قفل» نشود."""
    outer = [(cx + rx_out * math.cos(math.radians(a)), cy + ry_out * math.sin(math.radians(a))) for a in [180 + 180 * i / steps for i in range(steps + 1)]]
    inner = [(cx + (rx_out - thick) * math.cos(math.radians(a)), cy + (ry_out - thick) * math.sin(math.radians(a))) for a in [360 - 180 * i / steps for i in range(steps + 1)]]
    return outer + inner


def rounded_polygon(points, radius, steps=10):
    """چندضلعیِ گوشه‌گرد (بدنه‌یِ ذوزنقه‌ایِ کیسه)."""
    out = []
    n = len(points)
    for i in range(n):
        p0, p1, p2 = points[i - 1], points[i], points[(i + 1) % n]
        v1 = (p0[0] - p1[0], p0[1] - p1[1])
        v2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        u1, u2 = (v1[0] / l1, v1[1] / l1), (v2[0] / l2, v2[1] / l2)
        angle = math.acos(max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1])))
        tangent = radius / math.tan(angle / 2)
        tangent = min(tangent, l1 / 2, l2 / 2)
        r_eff = tangent * math.tan(angle / 2)
        a = (p1[0] + u1[0] * tangent, p1[1] + u1[1] * tangent)
        b = (p1[0] + u2[0] * tangent, p1[1] + u2[1] * tangent)
        bis = (u1[0] + u2[0], u1[1] + u2[1])
        bl = math.hypot(*bis)
        center_dist = r_eff / math.sin(angle / 2)
        c = (p1[0] + bis[0] / bl * center_dist, p1[1] + bis[1] / bl * center_dist)
        a0 = math.atan2(a[1] - c[1], a[0] - c[0])
        a1 = math.atan2(b[1] - c[1], b[0] - c[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(steps + 1):
            t = a0 + da * k / steps
            out.append((c[0] + r_eff * math.cos(t), c[1] + r_eff * math.sin(t)))
    return out


def sparkle_points(cx, cy, radius, power=2.3, steps=96):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        pts.append((cx + radius * math.copysign(abs(c) ** power, c), cy + radius * math.copysign(abs(s) ** power, s)))
    return pts


def _scale_about_center(x, y):
    return 512 + (x - 512) * GLYPH_SCALE, 512 + (y - 512) * GLYPH_SCALE


def bag_bubble(detail: bool = True) -> list:
    """طرحِ اصلی. هر عنصر: (نوع، پارامترها…، رنگ). رنگِ None یعنی «سوراخ» (شفاف) برایِ لایه‌یِ تک‌رنگ."""
    cx, body_top, body_bottom = 512, 352, 724
    body = rounded_polygon([(290, body_top), (734, body_top), (820, body_bottom), (204, body_bottom)], 64)  # ذوزنقه: بالا باریک‌تر
    items = [
        ("poly", half_ring(cx, body_top + 8, 176, 134, 54), WHITE),  # دسته‌یِ پهن و کم‌ارتفاع (قفل نیست)
        ("poly", body, WHITE),  # بدنه‌ی کیسه = حباب
        ("poly", [(270, body_bottom - 80), (232, 880), (452, body_bottom - 30)], WHITE),  # دمِ حبابِ گفتگو
    ]
    if detail:
        y = (body_top + body_bottom) // 2 + 20
        items += [("circle", 388, y, 40, "hole:PRIMARY"), ("circle", 512, y, 40, "hole:ACCENT"), ("circle", 636, y, 40, "hole:PRIMARY")]
    return items


def design_items(name: str = "bag", detail: bool = True) -> list:
    if name == "bag":
        return bag_bubble(detail)
    if name == "letter":
        from_letter = _letter_bubble()
        return from_letter
    if name == "spark":
        items = bag_bubble(False)
        if detail:
            items.append(("poly", sparkle_points(512, 560, 124), "hole:ACCENT"))
        return items
    raise ValueError(name)


def _letter_bubble() -> list:
    """طرحِ جایگزین ب: حرفِ «ک» (از Vazirmatn) درونِ حبابِ گفتگو."""
    items = [
        ("rrect", 196, 214, 828, 724, 150, WHITE),
        ("poly", [(262, 660), (226, 860), (440, 700)], WHITE),
    ]
    for contour in _glyph_contours("ک", em_height=430, cx=512, cy=470):
        items.append(("poly", contour, "hole:PRIMARY"))
    return items


def _glyph_contours(char, em_height, cx, cy):
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont

    font = TTFont(str(FONT_DIR / "Vazirmatn-Bold.ttf"))
    glyph_set = font.getGlyphSet()
    name = font.getBestCmap()[ord(char)]
    pen = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(pen)
    contours, current = [], []
    last = (0.0, 0.0)
    for op, args in pen.value:
        if op == "moveTo":
            current, last = [args[0]], args[0]
        elif op == "lineTo":
            current.append(args[0]); last = args[0]
        elif op == "qCurveTo":
            pts = list(args)
            on = pts[-1]
            offs = pts[:-1]
            for i, off in enumerate(offs):
                nxt = on if i == len(offs) - 1 else ((off[0] + offs[i + 1][0]) / 2, (off[1] + offs[i + 1][1]) / 2)
                for k in range(1, 9):
                    t = k / 8
                    current.append(((1 - t) ** 2 * last[0] + 2 * (1 - t) * t * off[0] + t * t * nxt[0], (1 - t) ** 2 * last[1] + 2 * (1 - t) * t * off[1] + t * t * nxt[1]))
                last = nxt
        elif op == "curveTo":
            p1, p2, p3 = args
            for k in range(1, 13):
                t = k / 12
                current.append(((1 - t) ** 3 * last[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0],
                                (1 - t) ** 3 * last[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1]))
            last = p3
        elif op in ("closePath", "endPath"):
            if current:
                contours.append(current)
            current = []
    xs = [x for c in contours for x, _ in c]
    ys = [y for c in contours for _, y in c]
    scale = em_height / (max(ys) - min(ys))
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return [[(cx + (x - mx) * scale, cy - (y - my) * scale) for x, y in c] for c in contours]


def _resolve(color, hole_as):
    """رنگ یا «hole:نام»: در لایه‌ی تک‌رنگ سوراخ می‌شود، در رنگی با رنگِ نام پر می‌شود."""
    if isinstance(color, str) and color.startswith("hole:"):
        return None if hole_as == "hole" else {"PRIMARY": PRIMARY, "ACCENT": ACCENT}[color[5:]]
    return color


def _raw_placed(items: list) -> list:
    out = []
    for item in items:
        kind = item[0]
        if kind == "rrect":
            _, x0, y0, x1, y1, r, color = item
            a, b = _scale_about_center(x0, y0)
            c, d = _scale_about_center(x1, y1)
            out.append(("rrect", a, b, c, d, r * GLYPH_SCALE, color))
        elif kind == "poly":
            out.append(("poly", [_scale_about_center(x, y) for x, y in item[1]], item[2]))
        else:
            _, cx, cy, r, color = item
            x, y = _scale_about_center(cx, cy)
            out.append(("circle", x, y, r * GLYPH_SCALE, color))
    return out


def _bounds(items: list):
    xs, ys = [], []
    for item in items:
        if item[0] == "rrect":
            xs += [item[1], item[3]]; ys += [item[2], item[4]]
        elif item[0] == "poly":
            xs += [p[0] for p in item[1]]; ys += [p[1] for p in item[1]]
        else:
            xs += [item[1] - item[3], item[1] + item[3]]; ys += [item[2] - item[3], item[2] + item[3]]
    return min(xs), min(ys), max(xs), max(ys)


def placed(items: list) -> list:
    """عناصر با ``GLYPH_SCALE`` بزرگ و دقیقاً وسطِ بوم گذاشته می‌شوند؛ منبعِ مشترکِ SVG و Pillow."""
    raw = _raw_placed(items)
    left, top, right, bottom = _bounds(raw)
    dx, dy = SIZE / 2 - (left + right) / 2, SIZE / 2 - (top + bottom) / 2
    out = []
    for item in raw:
        if item[0] == "rrect":
            out.append(("rrect", item[1] + dx, item[2] + dy, item[3] + dx, item[4] + dy, item[5], item[6]))
        elif item[0] == "poly":
            out.append(("poly", [(x + dx, y + dy) for x, y in item[1]], item[2]))
        else:
            out.append(("circle", item[1] + dx, item[2] + dy, item[3], item[4]))
    return out


def glyph_bounds(name: str = "bag"):
    return _bounds(placed(design_items(name, True)))


def glyph_center(name: str = "bag"):
    left, top, right, bottom = glyph_bounds(name)
    return (left + right) / 2, (top + bottom) / 2


# ----------------------------------------------------------------- SVG


def svg_text(name: str = "bag", detail: bool = True) -> str:
    """SVGِ کامل؛ همان هندسه‌یِ PNG. نقطه‌ها (hole) با رنگِ زمینه‌یِ ایندیگو کشیده می‌شوند."""
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}" width="{SIZE}" height="{SIZE}">',
        "  <title>Smart Business Local</title>",
        f'  <rect width="{SIZE}" height="{SIZE}" rx="{CORNER}" fill="{hex_color(PRIMARY)}"/>',
    ]
    for item in placed(design_items(name, detail)):
        color = _resolve(item[-1], "paint")
        fill = hex_color(color)
        if item[0] == "rrect":
            _, x0, y0, x1, y1, r, _c = item
            parts.append(f'  <rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="{r:.1f}" fill="{fill}"/>')
        elif item[0] == "poly":
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in item[1])
            parts.append(f'  <polygon points="{pts}" fill="{fill}"/>')
        else:
            parts.append(f'  <circle cx="{item[1]:.1f}" cy="{item[2]:.1f}" r="{item[3]:.1f}" fill="{fill}"/>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


# ----------------------------------------------------------------- Pillow


def _pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("برایِ ساختِ آیکن Pillow لازم است: pip install -r requirements-dev.txt") from exc
    return Image, ImageFont, ImageDraw


def _glyph_layer(scale: int, name: str = "bag", detail: bool = True, monochrome: bool = False):
    Image, _, ImageDraw = _pillow()
    layer = Image.new("RGBA", (SIZE * scale, SIZE * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    s = scale
    hole_as = "hole" if monochrome else "paint"
    for item in placed(design_items(name, detail)):
        color = _resolve(item[-1], hole_as)
        fill = (0, 0, 0, 0) if color is None else (*color, 255)
        if item[0] == "rrect":
            d.rounded_rectangle([item[1] * s, item[2] * s, item[3] * s, item[4] * s], radius=item[5] * s, fill=fill)
        elif item[0] == "poly":
            d.polygon([(x * s, y * s) for x, y in item[1]], fill=fill)
        else:
            d.ellipse([(item[1] - item[3]) * s, (item[2] - item[3]) * s, (item[1] + item[3]) * s, (item[2] + item[3]) * s], fill=fill)
    return layer


def render_master(size: int = SIZE, name: str = "bag", detail: bool = True):
    Image, _, ImageDraw = _pillow()
    big = SIZE * SS
    base = Image.new("RGBA", (big, big), (*PRIMARY, 255))
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, big - 1, big - 1], radius=CORNER * SS, fill=255)
    base.putalpha(mask)
    base.alpha_composite(_glyph_layer(SS, name, detail))
    return base.resize((size, size), Image.LANCZOS)


def render_android_layers(canvas: int = 432, name: str = "bag"):
    """پس‌زمینه‌یِ تخت + پیش‌زمینه‌یِ شفاف (گلیف در ناحیه‌یِ امنِ ۶۶٪) + تک‌رنگ (نقطه‌ها سوراخ)."""
    Image, _, _ = _pillow()
    background = Image.new("RGBA", (canvas, canvas), (*PRIMARY, 255))
    safe = int(canvas * 0.66)

    def fit(layer):
        glyph = layer.resize((SIZE, SIZE), Image.LANCZOS)
        bbox = glyph.getbbox() or (0, 0, SIZE, SIZE)
        return glyph.crop(bbox)

    colored = fit(_glyph_layer(SS, name, True))
    mono = fit(_glyph_layer(SS, name, True, monochrome=True))
    ratio = min(safe / colored.width, safe / colored.height)
    new = (max(1, int(colored.width * ratio)), max(1, int(colored.height * ratio)))
    colored, mono = colored.resize(new, Image.LANCZOS), mono.resize(new, Image.LANCZOS)
    pos = ((canvas - new[0]) // 2, (canvas - new[1]) // 2)
    foreground = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    foreground.alpha_composite(colored, pos)
    monochrome = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    monochrome.alpha_composite(mono, pos)
    return background, foreground, monochrome


# ----------------------------------------------------------------- تصویرِ GitHub و بنر


def _has_raqm() -> bool:
    """آیا Pillow با libraqm ساخته شده؟ (شکل‌دهیِ کاملِ فارسی)

    بعضی محیط‌ها (ویندوز/محیطِ تستِ بدونِ raqm) این کتابخانه را ندارند؛ در آن حالت آیکن‌ها
    با موتورِ سادهٔ Pillow ساخته می‌شوند تا ساختِ لوگو به‌خاطرِ یک قابلیتِ اختیاری نشکند.
    """
    try:
        from PIL import features

        return bool(features.check("raqm"))
    except Exception:  # noqa: BLE001 — نبودِ Pillow.features نباید ساخت را بشکند
        logger.warning("بررسیِ پشتیبانیِ raqm ممکن نشد؛ چیدمانِ سادهٔ Pillow استفاده می‌شود", exc_info=True)
        return False


def _font(name: str, size: int):
    _, ImageFont, _ = _pillow()
    engine = ImageFont.Layout.RAQM if _has_raqm() else ImageFont.Layout.BASIC
    return ImageFont.truetype(str(FONT_DIR / name), size, layout_engine=engine)


def _fit_font(name: str, text: str, size: int, max_width: int):
    """بزرگ‌ترین اندازه ≤ size که متن در max_width جا شود (جلویِ بریدنِ متن در لبه‌ی تصویر)."""
    while size > 12:
        font = _font(name, size)
        if font.getlength(text) <= max_width:
            return font
        size -= 2
    return _font(name, 12)


def _rtl_line(draw, xy_right, text, font, fill):
    """متنِ فارسی راست‌چین؛ با raqm راست‌به‌چپِ کامل، بدونِ آن فقط راست‌چین."""
    if _has_raqm():
        draw.text(xy_right, text, font=font, fill=fill, anchor="ra", direction="rtl", language="fa")
    else:
        draw.text(xy_right, text, font=font, fill=fill, anchor="ra")


def render_social_preview(width: int = 1280, height: int = 640):
    """تصویرِ پیش‌نمایشِ GitHub (۱۲۸۰×۶۴۰): لوگو + نام + یک جمله به هر دو زبان."""
    Image, _, ImageDraw = _pillow()
    image = Image.new("RGB", (width, height), PRIMARY_DARK)
    draw = ImageDraw.Draw(image)
    # دایره‌هایِ ملایمِ پس‌زمینه (حسِ حباب)، بدونِ گرادیان
    for cx, cy, r, shade in ((1180, 90, 230, (60, 56, 150)), (1010, 560, 150, (55, 52, 140))):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=shade)
    icon = render_master(420)
    image.paste(icon, (90, (height - 420) // 2), icon)
    left, right = 90 + 420 + 70, width - 70
    column = right - left
    lines = (
        (190, "Smart Business Local", "Vazirmatn-Bold.ttf", 72, WHITE),
        (280, "Local AI sales assistant for Telegram & Bale", "Vazirmatn-Medium.ttf", 32, (199, 210, 254)),
        (332, "Runs on your own PC · No monthly fee · Your data stays yours", "Vazirmatn-Regular.ttf", 24, (165, 180, 252)),
    )
    for y, text, face, size, color in lines:
        draw.text((left, y), text, font=_fit_font(face, text, size, column), fill=color)
    for y, text, face, size, color in (
        (440, "دستیارِ فروشِ هوشمند برایِ تلگرام و بله", "Vazirmatn-Bold.ttf", 40, ACCENT),
        (498, "روی کامپیوترِ خودت اجرا می‌شود؛ بدونِ اشتراکِ ماهانه", "Vazirmatn-Regular.ttf", 30, (224, 231, 255)),
    ):
        _rtl_line(draw, (right, y), text, _fit_font(face, text, size, column), color)
    return image


def render_readme_banner(width: int = 1280, height: int = 320):
    Image, _, ImageDraw = _pillow()
    image = Image.new("RGB", (width, height), PRIMARY_DARK)
    draw = ImageDraw.Draw(image)
    draw.ellipse([1100, -120, 1400, 180], fill=(60, 56, 150))
    icon = render_master(200)
    image.paste(icon, (80, 60), icon)
    column = width - 80 - 330
    draw.text((330, 78), "Smart Business Local", font=_fit_font("Vazirmatn-Bold.ttf", "Smart Business Local", 58, column), fill=WHITE)
    sub = "Local AI sales assistant for Telegram & Bale"
    draw.text((330, 156), sub, font=_fit_font("Vazirmatn-Medium.ttf", sub, 28, column), fill=(199, 210, 254))
    fa = "دستیارِ فروشِ هوشمند · روی کامپیوترِ خودت"
    _rtl_line(draw, (width - 80, 215), fa, _fit_font("Vazirmatn-Bold.ttf", fa, 30, column), ACCENT)
    return image


# ----------------------------------------------------------------- ساخت


def build(out_dir: Path, brand_dir: Path | None = None) -> list:
    """آیکن‌ها را در ``out_dir`` و (اگر خواسته شد) تصویرِ GitHub/بنر را در ``brand_dir`` می‌نویسد."""
    Image = _pillow()[0]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    created = []
    svg = out_dir / "app-icon.svg"
    svg.write_text(svg_text(), encoding="utf-8")
    created.append(svg)
    master = render_master(SIZE)
    for size in ICON_SIZES:
        path = out_dir / f"app-icon-{size}.png"
        picture = render_master(size, detail=size > 32) if size <= 64 else (master if size == SIZE else master.resize((size, size), Image.LANCZOS))
        picture.save(path, optimize=True)
        created.append(path)
    ico = out_dir / "app.ico"
    frames = [render_master(w, detail=w > 32) for w, _h in ICO_SIZES[:-1]]  # هر اندازه با جزئیاتِ مناسبِ خودش
    big = render_master(256)
    big.save(ico, format="ICO", sizes=ICO_SIZES, append_images=frames)
    created.append(ico)
    icns = out_dir / "app.icns"
    master.save(icns, format="ICNS")
    created.append(icns)
    background, foreground, monochrome = render_android_layers()
    for label, image in (("background", background), ("foreground", foreground), ("monochrome", monochrome)):
        path = out_dir / f"android-adaptive-{label}.png"
        image.save(path, optimize=True)
        created.append(path)
    if brand_dir is not None:
        brand_dir = Path(brand_dir)
        brand_dir.mkdir(parents=True, exist_ok=True)
        for name, image in (("social-preview.png", render_social_preview()), ("readme-banner.png", render_readme_banner())):
            path = brand_dir / name
            image.save(path, optimize=True)
            created.append(path)
    return created


def build_alternatives(out_dir: Path) -> list:
    """دو طرحِ جایگزین (ب: «ک» در حباب، ج: کیسه با جرقه) برایِ انتخابِ مالک؛ اصلی در ``assets/icons`` است."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    created = []
    for label, name in (("B-letter-ka", "letter"), ("C-bag-spark", "spark")):
        svg = out_dir / f"logo-{label}.svg"
        svg.write_text(svg_text(name), encoding="utf-8")
        png = out_dir / f"logo-{label}-512.png"
        render_master(512, name).save(png, optimize=True)
        small = out_dir / f"logo-{label}-32.png"
        render_master(32, name, detail=False).save(small, optimize=True)
        created += [svg, png, small]
    return created


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--brand", type=Path, default=BRAND_OUT)
    parser.add_argument("--alternatives", action="store_true", help="طرح‌هایِ جایگزین را در docs/brand بساز")
    args = parser.parse_args(argv)
    files = build_alternatives(ALT_OUT) if args.alternatives else build(args.out, args.brand)
    for path in files:
        print(path.relative_to(ROOT) if ROOT in path.parents else path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
