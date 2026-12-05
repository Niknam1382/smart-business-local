"""اسکرین‌شاتِ خودکارِ ۶ صفحه‌یِ اصلی (F2، ۱.۲.۳): برنامه را زیرِ Xvfb باز می‌کند و عکسِ صفحه می‌گیرد.

**NOT RUN / BLOCKED در محیطِ ساختِ ۱.۲.۳** (Xvfb، ImageMagick و Flet واقعی آن‌جا نبود)؛ منطقِ بقیه‌اش (ساختنِ پوشه‌یِ داده‌یِ نمایشی،
فرمانِ اجرا، نامِ فایل‌ها) با تست سنجیده شده ولی خودِ عکس‌گرفتن هرگز دیده نشده. اگر کار نکرد، خروجی را برایِ سازنده بفرست.

پیش‌نیاز (Ubuntu): ``sudo apt install xvfb imagemagick`` و ``pip install -r requirements.txt``.
اجرا:  ``python scripts/screenshots.py --out shots``      (هر صفحه ۸ ثانیه صبر می‌کند؛ با ``--wait`` عوضش کن)
روی ویندوز اجرا نمی‌شود (Xvfb لینوکسی است)؛ آن‌جا خودت ۶ اسکرین‌شات بگیر (راهنمایِ تست).

سازوکار: برایِ هر صفحه، ``run.py`` با پوشه‌یِ داده‌یِ نمایشیِ موقت (``SMART_BUSINESS_DATA_DIR``) و متغیرِ
``SMART_BUSINESS_SCREENSHOT_PAGE=<صفحه>`` اجرا می‌شود؛ ``app/main.py`` همان صفحه را باز می‌کند (بدونِ این متغیر هیچ تغییری نیست).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# (نامِ فایل، هدفِ goto در app/main.py)
PAGES = (("home", "home"), ("orders", "orders"), ("products", "products"), ("bots", "bots"), ("finance", "finance"), ("ai", "ai"))
SIZE = "1280x800x24"


def demo_settings() -> dict:
    """تنظیماتِ نمایشی: نصبِ کامل‌شده در حالتِ فروشگاه، بدونِ مدل و بدونِ توکن؛ فقط برایِ دیدنِ چینشِ صفحه‌ها."""
    return {
        "user_name": "نمونه",
        "business_mode": "store",
        "language": "fa",
        "ai_declined": True,
        "onboarding_complete": True,
        "data_acknowledged": True,
    }


def make_demo_dir(base: Path) -> Path:
    data = base / "demo-data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "settings.json").write_text(json.dumps(demo_settings(), ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def app_command(root: Path = ROOT) -> list:
    return [sys.executable, str(root / "run.py")]


def capture_command(out_file: Path) -> list:
    """گرفتنِ عکسِ کلِ صفحه‌یِ مجازی با ImageMagick."""
    return ["import", "-window", "root", str(out_file)]


def xvfb_command(inner: list, size: str = SIZE) -> list:
    return ["xvfb-run", "-a", "-s", f"-screen 0 {size}", *inner]


def missing_tools() -> list:
    return [tool for tool in ("xvfb-run", "import") if shutil.which(tool) is None]


def shoot(page_name: str, target: str, out_dir: Path, wait: float, data: Path) -> tuple:
    """یک صفحه را اجرا و عکس می‌گیرد؛ ``(موفق؟، پیام)``. هرگز استثنا نمی‌اندازد."""
    out_file = out_dir / f"{page_name}.png"
    env = {**os.environ, "SMART_BUSINESS_DATA_DIR": str(data), "SMART_BUSINESS_SCREENSHOT_PAGE": target}
    script = (
        "set -e; "
        f"{' '.join(map(_quote, app_command()))} & APP=$!; "
        f"sleep {wait}; "
        f"{' '.join(map(_quote, capture_command(out_file)))} || true; "
        "kill $APP 2>/dev/null || true; wait $APP 2>/dev/null || true"
    )
    try:
        subprocess.run(xvfb_command(["bash", "-c", script]), env=env, timeout=wait + 60, check=False, capture_output=True)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"{page_name}: اجرا نشد ({type(exc).__name__}: {exc})"
    ok = out_file.is_file() and out_file.stat().st_size > 1000
    return ok, f"{page_name}: {'ذخیره شد' if ok else 'عکسی گرفته نشد'}"


def _quote(text: str) -> str:
    import shlex

    return shlex.quote(text)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="اسکرین‌شاتِ ۶ صفحه‌یِ اصلی زیرِ Xvfb")
    parser.add_argument("--out", default="screenshots")
    parser.add_argument("--wait", type=float, default=8.0, help="ثانیه صبر پیش از عکس (پیش‌فرض ۸)")
    args = parser.parse_args(argv)
    missing = missing_tools()
    if missing:
        print("این ابزارها نصب نیستند: " + ", ".join(missing) + "\nUbuntu: sudo apt install xvfb imagemagick")
        return 2
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    failures = 0
    with tempfile.TemporaryDirectory(prefix="sbl-shots-") as tmp:
        data = make_demo_dir(Path(tmp))
        for name, target in PAGES:
            ok, message = shoot(name, target, out_dir, args.wait, data)
            print(message)
            failures += 0 if ok else 1
            time.sleep(0.5)
    print(f"{len(PAGES) - failures} از {len(PAGES)} صفحه عکس شد؛ پوشه: {out_dir}")
    return 0  # برایِ CI: شکستنِ عکس نباید job را بشکند


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
