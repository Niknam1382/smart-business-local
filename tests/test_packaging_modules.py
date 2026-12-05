"""G4 (۱.۲.۳): بسته‌یِ PyInstaller/``flet pack`` همه‌یِ ماژول‌هایِ برنامه (از جمله تازه‌ها) را می‌بیند. تستِ ایستا؛ ساختِ واقعی NOT RUN.

PyInstaller فقط ماژولی را در بسته می‌گذارد که با ``import`` **ایستا** از ``run.py`` به آن برسد (importِ داخلِ تابع هم به حساب می‌آید).
پس: (۱) هر ماژولِ ``app/`` باید از ``run.py`` قابلِ دسترس باشد؛ (۲) نباید ماژولی با ``import_module``/``__import__`` پویا بار شود؛
(۳) ``assets`` در ``--add-data`` هست و برنامه در زمانِ اجرا فایلی از ``docs/`` یا ``scripts/`` نمی‌خواند (آن‌ها در بسته نیستند).
"""

import ast
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
NEW_IN_123 = (
    "app.core.model_diagnose", "app.core.gguf_meta", "app.core.image_guard", "app.core.cloud_sync", "app.core.manual_digest",
    "app.screens.ai_mode_banners",
)


def _modules():
    mods = {}
    for path in (ROOT / "app").rglob("*.py"):
        name = ".".join(path.relative_to(ROOT).with_suffix("").parts)
        mods[name[: -len(".__init__")] if name.endswith(".__init__") else name] = path
    return mods


def _imports(path: Path, package: str) -> set:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = package.split(".") if package else []
                parts = parts[: len(parts) - (node.level - 1)]
                base = ".".join(parts + ([node.module] if node.module else []))
            found.add(base)
            found.update(f"{base}.{alias.name}" for alias in node.names)
    return found


def reachable_modules():
    mods = _modules()
    stack = [m for m in _imports(ROOT / "run.py", "") if m in mods]
    seen = set()
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        parts = name.split(".")
        stack += [".".join(parts[:i]) for i in range(1, len(parts)) if ".".join(parts[:i]) in mods]
        package = name if mods[name].name == "__init__.py" else ".".join(parts[:-1])
        stack += [m for m in _imports(mods[name], package) if m in mods and m not in seen]
    return mods, seen


def test_every_app_module_is_statically_reachable_from_run_py():
    mods, seen = reachable_modules()
    missing = sorted(set(mods) - seen)
    assert len(mods) > 100 and not missing, f"از run.py با importِ ایستا به این‌ها نمی‌رسیم (PyInstaller نمی‌گذاردشان): {missing}"


def test_new_123_modules_exist_and_are_reachable():
    mods, seen = reachable_modules()
    for name in NEW_IN_123:
        assert name in mods and name in seen, name


def test_no_dynamic_import_of_app_modules():
    for path in (ROOT / "app").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"(?:import_module|__import__)\(([^)]*)\)", text):
            assert "app" not in match.group(1), f"{path.relative_to(ROOT)}: {match.group(0)}"


def test_reachability_walker_finds_a_hidden_module(tmp_path, monkeypatch):
    """خودآزمایی: ماژولی که هیچ‌کس ایمپورت نمی‌کند باید «غیرقابلِ دسترس» دیده شود."""
    import sys

    sys.path.insert(0, str(ROOT / "tests"))
    pkg = tmp_path / "app"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "used.py").write_text("X = 1\n", encoding="utf-8")
    (pkg / "orphan.py").write_text("Y = 2\n", encoding="utf-8")
    (tmp_path / "run.py").write_text("from app import used\n", encoding="utf-8")
    monkeypatch.setitem(globals(), "ROOT", tmp_path)
    mods, seen = reachable_modules()
    assert "app.orphan" in set(mods) - seen and "app.used" in seen


def test_release_bundles_assets_and_collects_llama_cpp():
    release = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    matrix = yaml.safe_load(release)["jobs"]
    include = next(j for j in matrix.values() if "strategy" in j)["strategy"]["matrix"]["include"]
    assert {row["os_name"] for row in include} >= {"windows", "linux"}
    assert all(row["add_data"].startswith("assets") and row["add_data"].endswith("assets") for row in include)
    assert "--pyinstaller-build-args=--collect-all=llama_cpp" in release
    assert (ROOT / "assets" / "guide" / "fa").is_dir() and (ROOT / "assets" / "fonts").is_dir()


def test_app_never_reads_docs_or_scripts_folders_at_runtime():
    """docs/ و scripts/ در بسته نیستند؛ اگر برنامه‌یِ بسته‌شده از آن‌ها بخواند می‌شکند (لینک‌ها به GitHub می‌روند)."""
    for path in (ROOT / "app").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and re.fullmatch(r"(docs|scripts)([\\/].*)?", node.value):
                raise AssertionError(f"{path.relative_to(ROOT)}:{node.lineno} مسیرِ {node.value!r}")
