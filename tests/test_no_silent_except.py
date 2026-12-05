"""C2 (۱.۲.۳): هیچ ``except Exception`` (یا bare ``except``) بی‌صدا نیست.

هر handlerِ گسترده باید یکی از این‌ها را داشته باشد: فراخوانیِ logger (``logger.warning(..., exc_info=True)`` یا debug)،
یا ``raise``. اگر واقعاً عمدی ساکت است، همان خطِ ``except`` کامنتِ ``# noqa-intentional`` و دلیل را داشته باشد.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_METHODS = {"debug", "info", "warning", "error", "exception", "critical", "warn", "log"}
LOG_OWNERS = {"logger", "logging", "log", "_log", "_logger"}
INTENTIONAL = "noqa-intentional"


def _is_broad(handler) -> bool:
    if handler.type is None:
        return True
    nodes = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    names = [n.id if isinstance(n, ast.Name) else getattr(n, "attr", "") for n in nodes]
    return any(name in ("Exception", "BaseException") for name in names)


def _speaks(handler) -> bool:
    for node in ast.walk(handler):
        if isinstance(node, ast.Raise):
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            owner = node.func.value
            if node.func.attr in LOG_METHODS and isinstance(owner, ast.Name) and owner.id in LOG_OWNERS:
                return True
            if isinstance(owner, ast.Name) and owner.id in LOG_OWNERS:
                return True
    return False


def silent_handlers(source: str, name: str = "<src>"):
    lines = source.split("\n")
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ExceptHandler) and _is_broad(node) and not _speaks(node):
            if INTENTIONAL in lines[node.lineno - 1]:
                continue
            found.append((name, node.lineno, lines[node.lineno - 1].strip()))
    return found


def _project_files():
    yield from sorted((ROOT / "app").rglob("*.py"))
    yield from sorted((ROOT / "scripts").glob("*.py"))


def test_no_silent_broad_except_in_app_and_scripts():
    found = []
    for path in _project_files():
        found += silent_handlers(path.read_text(encoding="utf-8"), path.relative_to(ROOT).as_posix())
    assert not found, "except Exception بی‌صدا (logger.warning(..., exc_info=True) بگذار):\n" + "\n".join(f"  {f}:{n}  {line}" for f, n, line in found)


def test_detector_flags_silent_and_accepts_logged_raised_and_intentional():
    silent = "try:\n    x()\nexcept Exception:\n    pass\n"
    one_liner = "try:\n    x()\nexcept Exception: pass\n"
    bare = "try:\n    x()\nexcept:\n    return None\n"
    narrow = "try:\n    x()\nexcept OSError:\n    pass\n"  # فقط گسترده‌ها
    logged = "try:\n    x()\nexcept Exception:\n    logger.warning('x', exc_info=True)\n"
    raised = "try:\n    x()\nexcept Exception as exc:\n    raise RuntimeError('y') from exc\n"
    intentional = "try:\n    x()\nexcept Exception:  # noqa-intentional: chmod روی ویندوز\n    pass\n"
    assert len(silent_handlers(silent)) == 1 and len(silent_handlers(one_liner)) == 1 and len(silent_handlers(bare)) == 1
    assert not silent_handlers(narrow) and not silent_handlers(logged) and not silent_handlers(raised) and not silent_handlers(intentional)
