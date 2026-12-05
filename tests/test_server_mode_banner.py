"""B4 (۱.۲.۳): نوارِ ثابتِ «ربات فقط تا وقتی کامپیوتر روشن است» + مستندِ حالتِ سرور که چیزِ ساختگی نمی‌گوید."""

import ast
import re
from pathlib import Path

from fake_page import FakePage, collect_text, find, fire

from app import branding
from app.screens import ai_mode_banners, common

ROOT = Path(__file__).resolve().parents[1]
DOC = (ROOT / "docs" / "SERVER_MODE.fa.md").read_text(encoding="utf-8")


def test_banner_text_and_guide_button(monkeypatch):
    opened = []
    monkeypatch.setattr(common, "open_url", lambda page, url: opened.append(url))
    box = ai_mode_banners.always_on_banner(FakePage(), "fa")
    assert "کامپیوتر روشن" in collect_text(find(box, "always_on_banner")) and "حالتِ سرور" in collect_text(box)
    fire(find(box, "always_on_guide"), "on_click")
    assert opened == [branding.server_mode_doc_url()] and opened[0].endswith("/docs/SERVER_MODE.fa.md")


def test_banner_is_wired_into_home_and_bots_screens():
    for rel in ("app/screens/home.py", "app/screens/bot_connect.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        assert "always_on_banner" in {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}, rel


def test_doc_commands_exist_in_project_files():
    """هر دستورِ داخلِ `…` در مستند باید در Dockerfile/compose/run.py/headless.py دیده شود (چیزی اختراع نشده)."""
    sources = "\n".join((ROOT / name).read_text(encoding="utf-8") for name in ("Dockerfile", "docker-compose.yml", "run.py", "app/headless.py"))
    commands = [c for c in re.findall(r"`([^`]+)`", DOC) if c.startswith(("docker ", "python run.py"))]
    assert len(commands) >= 6
    for command in commands:
        if command.startswith("python run.py"):
            assert "python run.py" in sources, command
            for flag in re.findall(r"--[a-z-]+", command):
                assert flag in sources, (command, flag)
        else:
            assert command in sources, command
    for fact in ("heartbeat.json", "/data/models", "restart: unless-stopped"):
        assert fact in DOC and fact in sources, fact


def test_doc_is_honest_about_what_was_not_run():
    assert "NOT RUN" in DOC
    assert not (ROOT / "run-headless.sh").exists() and "run-headless.sh" in DOC  # نبودنش را می‌گوید
    assert "۱۲۰ ثانیه" in DOC and "HEALTH_MAX_AGE_SECONDS = 120" in (ROOT / "app/headless.py").read_text(encoding="utf-8")
