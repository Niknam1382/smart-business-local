"""J1/J2 (۱.۲.۳): قالبِ issueِ «مشکلِ مدل» با گزارشِ اجباریِ «بررسیِ مدل»، config.yml، و docs/SUPPORT.md با نامِ دکمه‌هایِ واقعی."""

import re
from pathlib import Path

import yaml

from app import branding
from app.i18n import STRINGS

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / ".github" / "ISSUE_TEMPLATE"
SUPPORT = (ROOT / "docs" / "SUPPORT.md").read_text(encoding="utf-8")


def _form(name):
    return yaml.safe_load((TEMPLATES / name).read_text(encoding="utf-8"))


def _fields(form):
    return {item["id"]: item for item in form["body"] if "id" in item}


def test_model_template_requires_the_model_check_report_and_basics():
    form = _form("model_ai_problem.yml")
    fields = _fields(form)
    for required in ("modelcheck", "model", "hardware", "version", "what"):
        assert fields[required].get("validations", {}).get("required") is True, required
    assert fields["modelcheck"]["attributes"]["render"] == "text"
    assert "model" in form["labels"]
    assert len({i["id"] for i in form["body"] if "id" in i}) == len([i for i in form["body"] if "id" in i])  # شناسه‌ها یکتا


def test_general_bug_template_keeps_the_model_report_optional():
    fields = _fields(_form("bug_report.yml"))
    assert not fields["modelcheck"].get("validations", {}).get("required")


def test_templates_are_valid_github_forms_and_tell_users_to_strip_secrets():
    for name in ("bug_report.yml", "model_ai_problem.yml", "feature_request.yml"):
        form = _form(name)
        assert form["name"] and form["description"] and form["body"], name
        kinds = {item["type"] for item in form["body"]}
        assert kinds <= {"markdown", "textarea", "input", "dropdown", "checkboxes"}, name
    text = (TEMPLATES / "model_ai_problem.yml").read_text(encoding="utf-8")
    assert "توکن" in text or "tokens" in text


def test_config_links_discussions_of_the_real_repo_without_breaking_anything():
    config = yaml.safe_load((TEMPLATES / "config.yml").read_text(encoding="utf-8"))
    assert config["blank_issues_enabled"] is True
    link = config["contact_links"][0]
    assert link["url"] == f"https://github.com/{branding.GITHUB_REPO}/discussions"
    assert link["name"] and link["about"]
    assert "Discussions" in (ROOT / "docs" / "LAUNCH.md").read_text(encoding="utf-8")  # روشن‌کردنش در LAUNCH گفته شده


def test_support_doc_names_real_buttons_and_makes_no_response_time_promise():
    labels = " ".join(v["fa"] for v in STRINGS.values())
    for name in ("بررسیِ مدل", "تست اتصال", "ساخت فایل تشخیصی", "گزارش مشکل"):
        assert re.sub("[\u064b-\u0652]", "", name) in re.sub("[\u064b-\u0652]", "", labels), name
        assert name in SUPPORT, name
    assert "هیچ زمانِ پاسخی تضمین نمی‌شود" in SUPPORT and "یک نفر" in SUPPORT
    assert "[تأییدِ مالک]" in SUPPORT
    for promise in ("۲۴ ساعت", "۴۸ ساعت", "ساعت کاری ۹"):
        assert promise not in SUPPORT, promise


def test_support_doc_lists_what_is_not_supported_and_links_exist():
    for item in ("کدِ تغییرداده‌شده", "فیلتر و VPN", "حسابداری و مالیات", "secret.key", "مک", "نسخه‌یِ ابری"):
        assert item in SUPPORT, item
    for target in re.findall(r"\]\(([^)#]+)\)", SUPPORT):
        assert (ROOT / "docs" / target).resolve().exists(), target
