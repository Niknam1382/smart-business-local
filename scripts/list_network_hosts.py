"""فهرستِ همه‌یِ هاست‌هایِ ثابتی که برنامه می‌شناسد (D3، ۱.۲.۳) تا ادعایِ «بدونِ telemetry» قابلِ بررسی باشد.

دو منبع: (۱) هر رشته‌یِ ثابتِ ``http(s)://هاست`` در ``app/**/*.py`` (بدونِ docstring)، (۲) آدرس‌هایِ دانلودِ کاتالوگِ مدل‌ها و
بسته‌یِ GPU (که از روی تکه‌ها ساخته می‌شوند). **فقط هاست‌هایِ ثابت**؛ چیزی که کاربر خودش وارد می‌کند (پروکسی، هاستِ اضافه) نیست.

    python scripts/list_network_hosts.py          # جدول
    python scripts/list_network_hosts.py --json   # برایِ ابزار
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = re.compile(r"https?://(?:[^/@\s'\"]+@)?([A-Za-z0-9][A-Za-z0-9.\-]*[A-Za-z0-9])")  # «user:pass@» را کنار می‌گذارد


def _docstring_ids(tree) -> set:
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant):
                skip.add(id(first.value))
    return skip


def scan_source(root: Path = ROOT) -> dict:
    """هاست ← فهرستِ «فایل:خط» از رشته‌هایِ ثابتِ app/."""
    found: dict = {}
    for path in sorted((root / "app").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        skip = _docstring_ids(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip:
                for match in URL.finditer(node.value):
                    found.setdefault(match.group(1).lower(), set()).add(f"{path.relative_to(root).as_posix()}:{node.lineno}")
    return found


def scan_runtime() -> dict:
    """هاست‌هایی که فقط هنگامِ اجرا ساخته می‌شوند: دانلودِ مدل‌ها (آینه و CDN) و بسته‌یِ GPU."""
    sys.path.insert(0, str(ROOT))
    from app.core import gpu_pack, model_catalog

    found: dict = {}

    def add(host, where):
        found.setdefault(host.lower(), set()).add(where)

    for entry in model_catalog.ENTRIES:
        for url in entry.urls:
            add(URL.match(url).group(1), f"model_catalog:{entry.id}")
        for host in entry.allowed_hosts_with():
            add(host, f"model_catalog:{entry.id}:allowed")
    for host in model_catalog.SOURCE_HOSTS + model_catalog.CDN_DOMAINS:
        add(host, "model_catalog:hosts")
    for host in gpu_pack.ALLOWED_HOSTS:
        add(host, "gpu_pack:ALLOWED_HOSTS")
    add(URL.match(gpu_pack.ASSET_URL).group(1), "gpu_pack:ASSET_URL")
    return found


def collect(root: Path = ROOT) -> dict:
    merged: dict = {}
    for part in (scan_source(root), scan_runtime()):
        for host, places in part.items():
            merged.setdefault(host, set()).update(places)
    return {host: sorted(places) for host, places in sorted(merged.items())}


def main(argv=None) -> int:
    hosts = collect()
    if argv and "--json" in argv:
        print(json.dumps(hosts, ensure_ascii=False, indent=1))
        return 0
    print(f"{len(hosts)} هاستِ ثابت در برنامه:")
    for host, places in hosts.items():
        print(f"  {host:34} {', '.join(places[:2])}{' …' if len(places) > 2 else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
