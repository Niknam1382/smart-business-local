"""C1 (۱.۲.۳): هیچ تابعی در ``app/`` بیش از ۲۰۰ خط نیست.

تابع‌هایِ غول‌پیکرِ صفحه‌ها (``build`` با ۲۲۰ تا ۸۸۰ خط) با ابزارِ تبدیلِ AST به «بخش»هایِ ``_build_partN(ctx)`` شکسته شدند؛
هر بخش تا ≈۱۳۰ خط است و حالتِ مشترک را با ``ctx`` (SimpleNamespace) می‌برد. رفتار با تست‌هایِ هر صفحه و برابریِ مجموعه‌یِ ``key``ها سنجیده شد.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 200


def long_functions(limit=LIMIT):
    found = []
    for path in sorted((ROOT / "app").rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                length = node.end_lineno - node.lineno + 1
                if length > limit:
                    found.append((length, path.relative_to(ROOT).as_posix(), node.name))
    return sorted(found, reverse=True)


def test_no_function_in_app_is_longer_than_200_lines():
    assert not long_functions(), long_functions()


def test_the_checker_itself_sees_long_functions():
    assert long_functions(limit=40), "با حدِ ۴۰ خط باید چیزی پیدا شود (خودآزمایی)"


def test_split_screens_keep_a_small_build_and_numbered_parts():
    screens = ROOT / "app" / "screens"
    for name in ("orders", "chat_view", "products", "finance", "broadcast", "bot_connect"):
        tree = ast.parse((screens / f"{name}.py").read_text(encoding="utf-8"))
        names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
        parts = [n for n in names if n.startswith("_build_part")]
        assert "build" in names and len(parts) >= 2, name
        assert parts == sorted(parts, key=lambda s: int(s.removeprefix("_build_part"))), name
