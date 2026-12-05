"""``constraints.txt`` را از خروجیِ ``pip freeze`` (artifactِ ``deps-freeze`` در CI) می‌سازد (G1، ۱.۲.۳).

    python scripts/make_constraints.py deps-freeze.txt            # ← constraints.txt
    python scripts/make_constraints.py freeze.txt -o out.txt

فقط خط‌هایِ ``نام==نسخه`` می‌مانند؛ بسته‌هایِ ویرایشی (``-e``)، نصبِ از مسیر/گیت (``@ …``) و ابزارهایِ نصب (pip، setuptools، wheel) نمی‌آیند.
فایلِ ساخته‌شده **خودکار پین نمی‌شود**؛ خودت دانلود، بازبینی و commit می‌کنی. ``release.yml`` و job ِ ``test`` در ``ci.yml`` اگر
``constraints.txt`` کنارِ ``requirements.txt`` باشد با ``pip install -c constraints.txt`` نصب می‌کنند، وگرنه مثلِ قبل.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKIP = {"pip", "setuptools", "wheel", "distribute"}
LINE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9.!+_-]*)\s*$")
HEADER = (
    "# پینِ نسخه‌ها (constraints) — ساخته‌شده با scripts/make_constraints.py از pip freezeِ یک اجرایِ سبزِ CI.\n"
    "# استفاده: pip install -r requirements.txt -c constraints.txt\n"
    "# اگر بسته‌یِ مخصوصِ یک سیستم‌عامل بیلد را شکست داد، همان خط را پاک کن. ارتقا فقط دستی.\n"
)


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_freeze(text: str) -> tuple:
    """``(پین‌ها: {نام: نسخه}، ردشده‌ها: [خط])``؛ نامِ تکراری ⇒ آخری می‌ماند."""
    pins: dict = {}
    skipped = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = LINE.match(line)
        if not match or normalize(match.group(1)) in SKIP:
            skipped.append(line)
            continue
        pins[normalize(match.group(1))] = match.group(2)
    return pins, skipped


def render(pins: dict) -> str:
    return HEADER + "".join(f"{name}=={version}\n" for name, version in sorted(pins.items()))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="constraints.txt از pip freeze")
    parser.add_argument("freeze", help="فایلِ خروجیِ pip freeze (artifactِ deps-freeze)")
    parser.add_argument("-o", "--out", default="constraints.txt")
    args = parser.parse_args(argv)
    source = Path(args.freeze)
    if not source.is_file():
        print(f"فایلِ freeze پیدا نشد: {source}")
        return 2
    pins, skipped = parse_freeze(source.read_text(encoding="utf-8", errors="replace"))
    if not pins:
        print("هیچ خطِ «نام==نسخه»ای پیدا نشد؛ مطمئنی خروجیِ pip freeze است؟")
        return 1
    Path(args.out).write_text(render(pins), encoding="utf-8", newline="\n")
    print(f"{len(pins)} بسته پین شد → {args.out}" + (f" ({len(skipped)} خط ردشد: -e، مسیر/گیت یا ابزارِ نصب)" if skipped else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
