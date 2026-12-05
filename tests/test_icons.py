"""N9: آیکنِ برنامه — اسکریپتِ ساخت، فایل‌های commit‌شده، و اتصال به UI/installer/CI."""

import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "assets" / "icons"


@pytest.fixture(scope="module")
def maker():
    spec = importlib.util.spec_from_file_location("make_icons", ROOT / "scripts" / "make_icons.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def built(maker, tmp_path_factory):
    out = tmp_path_factory.mktemp("icons")
    return out, maker.build(out)


def test_build_creates_every_expected_file(built):
    out, created = built
    names = {p.name for p in created}
    expected = {"app-icon.svg", "app.ico", "app.icns", "android-adaptive-foreground.png", "android-adaptive-background.png", "android-adaptive-monochrome.png"}
    expected |= {f"app-icon-{s}.png" for s in (1024, 512, 256, 128, 64, 48, 32, 16)}
    assert expected <= names
    for p in created:
        assert p.stat().st_size > 100


@pytest.mark.parametrize("size", [1024, 512, 256, 128, 64, 48, 32, 16])
def test_png_sizes_and_rounded_transparent_corners(built, size):
    out, _ = built
    image = Image.open(out / f"app-icon-{size}.png").convert("RGBA")
    assert image.size == (size, size)
    assert image.getpixel((0, 0))[3] == 0  # گوشه‌ی گرد = شفاف
    assert image.getpixel((size // 2, size // 8))[3] == 255  # بدنه کاملاً مات


def _close(pixel, target, tol=6):
    return all(abs(p - q) <= tol for p, q in zip(pixel[:3], target))


def test_icon_is_a_flat_indigo_tile_with_a_white_chat_bubble_bag_and_an_amber_dot(built, maker):
    """۱٫۲٫۳: لوگویِ تازه — «کیسه‌یِ خرید با دمِ حبابِ گفتگو»، ایندیگویِ تختِ برند (بدونِ گرادیان) و نقطه‌یِ نارنجی."""
    out, _ = built
    image = Image.open(out / "app-icon-512.png").convert("RGB")
    assert _close(image.getpixel((70, 70)), maker.PRIMARY) and _close(image.getpixel((440, 70)), maker.PRIMARY)
    assert _close(image.getpixel((70, 440)), maker.PRIMARY)  # گوشه‌هایِ دور از گلیف: همان ایندیگو، یعنی گرادیان نیست
    colors = {image.getpixel((x, y)) for x in range(0, 512, 2) for y in range(0, 512, 2)}
    assert any(r > 245 and g > 245 and b > 245 for r, g, b in colors)  # بدنه‌یِ سفید
    assert any(_close(c, maker.ACCENT, 8) for c in colors)  # نقطه‌یِ نارنجیِ وسط
    left, top, right, bottom = maker.glyph_bounds()
    assert 0 < left < right < maker.SIZE and 0 < top < bottom < maker.SIZE
    cx, cy = maker.glyph_center()
    assert abs(cx - maker.SIZE / 2) < 2 and abs(cy - maker.SIZE / 2) < 2  # گلیف دقیقاً وسطِ بوم
    assert (bottom - top) / maker.SIZE < 0.8  # حاشیه‌یِ کافی، نه چسبیده به لبه


def test_small_sizes_drop_the_dots_but_keep_the_silhouette(built, maker):
    """در ۱۶/۳۲ پیکسل نقطه‌ها فقط لکه می‌شوند؛ حذف می‌شوند، ولی سیلوئتِ سفید می‌ماند."""
    out, _ = built
    for size in (16, 32):
        image = Image.open(out / f"app-icon-{size}.png").convert("RGB")
        colors = {image.getpixel((x, y)) for x in range(size) for y in range(size)}
        assert not any(_close(c, maker.ACCENT, 25) for c in colors), size  # بدونِ نارنجی
        white = sum(1 for x in range(size) for y in range(size) if min(image.getpixel((x, y))) > 235)
        assert white >= size * size * 0.18, (size, white)  # سیلوئتِ سفید هنوز پُر است
    big = Image.open(out / "app-icon-64.png").convert("RGB")
    assert any(_close(big.getpixel((x, y)), maker.ACCENT, 25) for x in range(64) for y in range(64))  # از ۴۸ به بالا نقطه‌ها هستند


def test_github_preview_and_readme_banner_are_built(tmp_path, maker):
    created = maker.build(tmp_path / "icons", tmp_path / "brand")
    names = {p.name: p for p in created}
    assert Image.open(names["social-preview.png"]).size == (1280, 640)
    assert Image.open(names["readme-banner.png"]).size == (1280, 320)


def test_alternatives_are_built_for_the_owner_to_choose(tmp_path, maker):
    pytest.importorskip("fontTools")  # فقط برایِ طرحِ «ک»
    created = maker.build_alternatives(tmp_path)
    assert {p.name for p in created} >= {"logo-B-letter-ka.svg", "logo-C-bag-spark-512.png", "logo-B-letter-ka-32.png"}
    for p in created:
        assert p.stat().st_size > 200


def test_ico_has_all_windows_sizes_and_icns_opens(built, maker):
    out, _ = built
    ico = Image.open(out / "app.ico")
    assert {(16, 16), (32, 32), (48, 48), (256, 256)} <= set(ico.info["sizes"])
    icns = Image.open(out / "app.icns")
    assert icns.format == "ICNS" and max(icns.size) >= 256


def test_android_adaptive_layers_follow_the_safe_zone_rule(built):
    out, _ = built
    fg = Image.open(out / "android-adaptive-foreground.png")
    bg = Image.open(out / "android-adaptive-background.png")
    mono = Image.open(out / "android-adaptive-monochrome.png")
    assert fg.size == bg.size == mono.size == (432, 432)
    assert bg.convert("RGBA").getextrema()[3] == (255, 255)  # پس‌زمینه کاملاً مات
    assert fg.getpixel((0, 0))[3] == 0 and fg.getpixel((431, 431))[3] == 0
    left, top, right, bottom = fg.getbbox()
    assert left >= 432 * 0.15 and right <= 432 * 0.85 and top >= 432 * 0.15 and bottom <= 432 * 0.85  # ناحیه‌ی امنِ ۶۶٪ + حاشیه
    raw = mono.convert("RGBA").tobytes()
    pixels = [raw[i : i + 4] for i in range(0, len(raw), 4) if raw[i + 3] > 0]
    assert pixels and all(tuple(p[:3]) == (255, 255, 255) for p in pixels)  # تک‌رنگ = فقط سفید


def test_svg_is_valid_xml_and_matches_the_png_geometry(built, maker):
    out, _ = built
    root = ET.fromstring((out / "app-icon.svg").read_text(encoding="utf-8"))
    assert root.tag.endswith("svg") and root.attrib["viewBox"] == "0 0 1024 1024"
    text = (out / "app-icon.svg").read_text(encoding="utf-8")
    assert f'rx="{maker.CORNER}"' in text and "<circle" in text and "<polygon" in text
    assert "linearGradient" not in text  # بدونِ گرادیان


def test_build_is_deterministic_for_geometry_and_svg(maker, tmp_path):
    a = maker.svg_text()
    assert a == maker.svg_text()
    assert maker.glyph_bounds()[0] < maker.glyph_center()[0] < maker.glyph_bounds()[2]
    assert maker.svg_text("letter") != a and maker.svg_text(detail=False) != a


def test_committed_icons_exist_and_have_the_right_sizes():
    assert (ICONS / "app-icon.svg").is_file() and (ICONS / "app.ico").is_file() and (ICONS / "app.icns").is_file()
    for size in (1024, 512, 256, 128, 64, 48, 32, 16):
        assert Image.open(ICONS / f"app-icon-{size}.png").size == (size, size)
    for layer in ("foreground", "background", "monochrome"):
        assert Image.open(ICONS / f"android-adaptive-{layer}.png").size == (432, 432)


def test_icon_is_wired_into_ui_installer_and_release_workflow():
    from app.screens import common

    badge = common.logo_badge(44)
    assert badge.key == "app_logo" and badge.content.src == common.APP_ICON_ASSET
    assert (ROOT / "assets" / common.APP_ICON_ASSET).is_file()
    assert common.logo_badge(44, icon="x").key != "app_logo"  # مسیرِ قدیمیِ نشانِ آیکنی هنوز هست
    iss = (ROOT / "installer" / "SmartBusinessLocal.iss").read_text(encoding="utf-8")
    assert "SetupIconFile=..\\assets\\icons\\app.ico" in iss
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert '--icon "${{ matrix.icon }}"' in workflow and "app.ico" in workflow
    # بیلدِ macOS عمداً در matrix نیست (llama-cpp-python روی رانرِ آرمِ مک کامپایل نمی‌شه)، پس
    # آیکنِ .icns در خطِ انتشار نباید باشه — این assert روزی که کسی بی‌ملاحظه برگردنش، می‌شکنه.
    assert "app.icns" not in workflow and "macos-latest" not in workflow
    assert "app-icon-256.png" in workflow  # آیکنِ لینوکس هنوز به وردکوصل است
    assert "Pillow" in (ROOT / "requirements-dev.txt").read_text(encoding="utf-8")


def test_app_does_not_depend_on_pillow_at_runtime():
    runtime = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    assert "pillow" not in runtime
