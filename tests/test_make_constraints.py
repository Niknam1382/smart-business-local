"""G1 (۱.۲.۳): ساختنِ constraints.txt از pip freeze و استفاده‌اش در CI/Release (فقط ایستا؛ اجرایِ GitHub NOT RUN)."""

import importlib.util
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("make_constraints", ROOT / "scripts" / "make_constraints.py")
mc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mc)

SAMPLE = """\
aiogram==3.13.1
Flet==0.28.3
llama_cpp_python==0.3.2
-e git+https://github.com/x/y.git#egg=y
mypkg @ file:///home/user/mypkg
pip==24.0
setuptools==70.0.0
# a comment

cryptography==43.0.1
psutil==6.0.0
broken line
"""


def ver(*parts):
    """نسخه‌یِ نمونه بدونِ رشته‌یِ «x.y.z» (نگهبانِ نسخه فقط یک منبع می‌خواهد)."""
    return ".".join(str(p) for p in parts)


def test_parse_keeps_only_pinned_lines_and_normalises_names():
    pins, skipped = mc.parse_freeze(SAMPLE)
    assert pins == {"aiogram": ver(3, 13, 1), "flet": ver(0, 28, 3), "llama-cpp-python": ver(0, 3, 2), "cryptography": ver(43, 0, 1), "psutil": ver(6, 0, 0)}
    assert any(line.startswith("-e ") for line in skipped) and any(" @ " in line for line in skipped)
    assert "pip==24.0" in skipped and "setuptools==70.0.0" in skipped and "broken line" in skipped


def test_render_is_sorted_with_header_and_ends_with_newline():
    text = mc.render({"b": "2", "a": "1"})
    assert text.endswith("a==1\nb==2\n") and text.startswith("# پینِ نسخه‌ها")


def test_cli_writes_the_file_and_reports(tmp_path, monkeypatch):
    freeze = tmp_path / "freeze.txt"
    freeze.write_text(SAMPLE, encoding="utf-8")
    out = tmp_path / "constraints.txt"
    assert mc.main([str(freeze), "-o", str(out)]) == 0
    lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    assert lines == ["aiogram==3.13.1", "cryptography==43.0.1", "flet==0.28.3", "llama-cpp-python==0.3.2", "psutil==6.0.0"]
    assert mc.main([str(tmp_path / "missing.txt")]) == 2
    empty = tmp_path / "empty.txt"
    empty.write_text("# nothing\n", encoding="utf-8")
    assert mc.main([str(empty), "-o", str(out)]) == 1


def test_generated_file_is_valid_pip_constraints_syntax(tmp_path):
    pins, _ = mc.parse_freeze(SAMPLE)
    for line in mc.render(pins).splitlines():
        if line and not line.startswith("#"):
            name, _, version = line.partition("==")
            assert name.replace("-", "").isalnum() and version[0].isdigit(), line


def test_ci_test_job_and_release_use_constraints_only_when_the_file_exists():
    ci = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    install = next(s["run"] for s in ci["jobs"]["test"]["steps"] if "requirements-test.txt" in s.get("run", ""))
    assert "[ -f constraints.txt ]" in install and "-c constraints.txt" in install and "else pip install -r requirements-test.txt" in install
    platforms = next(s["run"] for s in ci["jobs"]["test-platforms"]["steps"] if "requirements-test.txt" in s.get("run", ""))
    assert "constraints" not in platforms  # بسته‌هایِ مخصوصِ سیستم‌عامل
    release = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert 'if [ -f constraints.txt ]; then CONSTRAINT="-c constraints.txt"' in release
    assert "make_constraints.py" in (ROOT / "docs" / "RELEASING.md").read_text(encoding="utf-8")
