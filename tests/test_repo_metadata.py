"""فراداده‌یِ مخزن (۱٫۲٫۳): CITATION با نسخه می‌خواند، قالب‌هایِ issue معتبرند و چیزهایِ کهنه (زرین‌پال، OpenAI) برنگشته‌اند."""

import re
from pathlib import Path

import yaml

from app.version import __version__

ROOT = Path(__file__).resolve().parents[1]
STALE = re.compile(r"زرین‌پال|Zarinpal|OpenAI|gpt-4o|حالتِ API|API \(OpenAI")


def test_citation_matches_the_app_version_and_repo():
    data = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    assert data["version"] == __version__ and str(data["cff-version"]).startswith("1.2")
    assert data["repository-code"].endswith("/smart-business-local") and data["license"] == "MIT"


def test_issue_templates_parse_and_are_current():
    for name in ("bug_report.yml", "feature_request.yml"):
        text = (ROOT / ".github" / "ISSUE_TEMPLATE" / name).read_text(encoding="utf-8")
        data = yaml.safe_load(text)
        assert data["name"] and data["body"], name
        assert not STALE.search(text), name
        ids = [item.get("id") for item in data["body"] if item.get("id")]
        assert len(ids) == len(set(ids)), name
    bug = yaml.safe_load((ROOT / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml").read_text(encoding="utf-8"))
    assert "modelcheck" in [item.get("id") for item in bug["body"]]  # گزارشِ «بررسیِ مدل» جزوِ گزارشِ باگ است


def test_contributing_and_pr_template_are_current():
    for path in (ROOT / "CONTRIBUTING.md", ROOT / ".github" / "PULL_REQUEST_TEMPLATE.md"):
        assert not STALE.search(path.read_text(encoding="utf-8")), path.name
    assert "docs/WRITING.md" in (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")


def test_the_promised_docs_exist_and_are_not_empty():
    for name in ("LAUNCH.md", "good-first-issues.md", "WRITING.md", "RELEASE-SIMPLE.fa.md", "screenshots/README.md"):
        assert len((ROOT / "docs" / name).read_text(encoding="utf-8")) > 800, name
    assert (ROOT / "assets" / "brand" / "social-preview.png").stat().st_size > 10_000
    assert (ROOT / "assets" / "brand" / "readme-banner.png").stat().st_size > 5_000


def test_good_first_issues_lists_ten_real_files():
    text = (ROOT / "docs" / "good-first-issues.md").read_text(encoding="utf-8")
    assert len(re.findall(r"(?m)^\d+\. \*\*", text)) == 10
    for path in sorted(set(re.findall(r"`((?:app|assets|scripts|tests|docs)/[A-Za-z0-9_./-]+)`", text))):
        if path.endswith("/"):
            assert (ROOT / path).is_dir(), path
        elif "examples" not in path:  # docs/examples/products.csv هنوز ساخته نشده؛ همان کارِ شمارهٔ ۵ است
            assert (ROOT / path).exists(), path
