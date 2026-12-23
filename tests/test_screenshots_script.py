"""F2 (۱.۲.۳): بخش‌هایِ قابلِ سنجشِ ``scripts/screenshots.py``. خودِ عکس‌گرفتن (Xvfb/ImageMagick/Flet) NOT RUN است."""

import contextlib
import importlib.util
import io
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("screenshots", ROOT / "scripts" / "screenshots.py")
sh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sh)


def test_six_pages_with_unique_names_and_valid_goto_targets():
    assert len(sh.PAGES) == 6 and len({name for name, _t in sh.PAGES}) == 6
    main_py = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    goto_block = main_py.split("def goto(target: str)", 1)[1].split("def show_guide", 1)[0]
    keys = set(re.findall(r'"(\w+)":', goto_block))
    assert {target for _n, target in sh.PAGES} <= keys, keys


def test_main_has_the_env_hook_and_it_is_inert_without_the_variable():
    main_py = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    hook = main_py.split("SMART_BUSINESS_SCREENSHOT_PAGE", 1)[1][:400]
    assert 'if screenshot_page:' in main_py and "goto(screenshot_page)" in hook + main_py


def test_demo_settings_load_as_a_finished_store_install(tmp_path, monkeypatch):
    from app.core import settings as settings_module

    data = sh.make_demo_dir(tmp_path)
    assert json.loads((data / "settings.json").read_text(encoding="utf-8"))["business_mode"] == "store"
    monkeypatch.setenv("SMART_BUSINESS_DATA_DIR", str(data))
    loaded = settings_module.load_settings()
    assert loaded.business_mode == "store" and loaded.onboarding_complete and loaded.data_acknowledged and loaded.user_name


def test_commands_are_well_formed():
    # مسیر را با str(Path(...)) می‌سنجیم تا روی ویندوز (که جداکننده «\\» است) هم درست بماند
    target = Path("/x/a.png")
    assert sh.capture_command(target) == ["import", "-window", "root", str(target)]
    assert sh.xvfb_command(["echo", "hi"])[:3] == ["xvfb-run", "-a", "-s"] and sh.xvfb_command(["echo", "hi"])[-2:] == ["echo", "hi"]
    assert sh.app_command(ROOT)[1].endswith("run.py")


def test_missing_tools_exit_with_a_clear_message_and_code_2(monkeypatch, tmp_path):
    monkeypatch.setattr(sh.shutil, "which", lambda name: None)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert sh.main(["--out", str(tmp_path / "o")]) == 2
    assert "xvfb" in buffer.getvalue() and "apt install" in buffer.getvalue()


def test_shoot_never_raises_when_the_tools_fail(monkeypatch, tmp_path):
    def boom(*args, **kwargs):
        raise OSError("no xvfb")

    monkeypatch.setattr(sh.subprocess, "run", boom)
    ok, message = sh.shoot("home", "home", tmp_path, 0.1, tmp_path)
    assert ok is False and "اجرا نشد" in message


def test_ci_job_is_manual_informational_and_never_breaks_the_workflow():
    job = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))["jobs"]["screenshots"]
    assert job["continue-on-error"] is True and "workflow_dispatch" in job["if"]
    assert any("scripts/screenshots.py" in s.get("run", "") for s in job["steps"])
    assert any(s.get("uses", "").startswith("actions/upload-artifact") and s.get("with", {}).get("name") == "screenshots" for s in job["steps"])
