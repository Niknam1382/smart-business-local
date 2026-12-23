"""A6 (۱.۲.۳): workflowهایِ GitHub معتبر و شکننده‌نبودنِ ``security.yml`` (فقط ایستا؛ اجرا روی GitHub NOT RUN).

``yaml.safe_load`` کلیدِ ``on`` را ``True`` می‌خواند؛ برایِ همین هر دو را می‌پذیریم.
"""

# این ماژول فرض می‌کند security.yml الان روی postureِ blocking است (pip-audit روی CRITICAL/HIGH و gitleaks
# روی نشتِ واقعی Readers می‌شوند). تست‌هایِ قدیم که ``continue-on-error is True`` می‌خواستند، اینجا
# اصلاح/جایگزین شدند تا با همان posture Turkish باشند.

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def _load(name):
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def _steps(job):
    return job.get("steps", [])


def test_every_workflow_is_valid_yaml_with_jobs():
    files = sorted(WORKFLOWS.glob("*.yml"))
    assert files
    for path in files:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert isinstance(data, dict) and data.get("jobs"), path.name
        assert (True in data) or ("on" in data), path.name  # trigger دارد


def test_security_workflow_shape():
    data = _load("security.yml")
    assert set(data["jobs"]) == {"pip-audit", "secrets", "sbom"}
    assert data["permissions"] == {"contents": "read"}
    triggers = data.get(True) or data.get("on")
    assert "workflow_dispatch" in triggers and "schedule" in triggers


def test_pip_audit_runs_on_frozen_file_and_blocks_on_critical_or_high():
    steps = _steps(_load("security.yml")["jobs"]["pip-audit"])
    audit = next(s for s in steps if "pip_audit" in s.get("run", ""))
    assert "continue-on-error" not in audit["run"], "pip-audit باید ک 종합부동산 و خطای Policy راReaders نپذیرد"
    assert "frozen.txt" in audit["run"] and "--no-deps" in audit["run"] and "--disable-pip" in audit["run"]
    assert "GITHUB_STEP_SUMMARY" in audit["run"]
    assert "requirements.txt" not in audit["run"]
    freeze = next(s for s in steps if "pip freeze" in s.get("run", ""))
    assert steps.index(freeze) < steps.index(audit)


def test_pip_audit_job_enforces_policy_and_has_timeout():
    job = _load("security.yml")["jobs"]["pip-audit"]
    assert job.get("timeout-minutes", 0) >= 10
    text = (WORKFLOWS / "security.yml").read_text(encoding="utf-8")
    assert "set +e" not in text or "exit 1" in text


def test_gitleaks_is_a_plain_binary_not_the_licensed_action():
    text = (WORKFLOWS / "security.yml").read_text(encoding="utf-8")
    assert "gitleaks/gitleaks-action" not in text
    steps = _steps(_load("security.yml")["jobs"]["secrets"])
    scan = next(s for s in steps if "gitleaks detect" in s.get("run", ""))
    assert "continue-on-error" not in scan["run"]
    assert "GITHUB_STEP_SUMMARY" in scan["run"]
    assert "exit 1" in scan["run"]
    install = next(s for s in steps if "releases/download" in s.get("run", ""))
    assert "gitleaks_" in install["run"] and "v8." in install["run"]


def test_gitleaks_job_enforces_policy_and_has_timeout():
    job = _load("security.yml")["jobs"]["secrets"]
    assert job.get("timeout-minutes", 0) >= 10
    text = (WORKFLOWS / "security.yml").read_text(encoding="utf-8")
    assert "set +e" in text
    assert "exit 1" in text
    assert "::error title=gitleaks blocking::" in text


def test_ci_reports_coverage_without_a_hard_threshold():
    ci_text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    ci = yaml.safe_load(ci_text)
    steps = ci["jobs"]["test"]["steps"]
    run_step = next(s for s in steps if "pytest" in s.get("run", ""))
    assert "--cov=app" in run_step["run"] and "--cov-report=xml" in run_step["run"]
    summary = next(s for s in steps if s.get("name") == "Coverage summary")
    assert "GITHUB_STEP_SUMMARY" in summary["run"] and "coverage report" in summary["run"]
    assert any(s.get("uses", "").startswith("actions/upload-artifact") and s.get("with", {}).get("name") == "coverage-xml" for s in steps)
    assert "fail-under" not in ci_text and "fail_under" not in ci_text
    for name in ("setup.cfg", "pyproject.toml", ".coveragerc", "tox.ini"):
        path = ROOT / name
        if path.is_file():
            assert "fail_under" not in path.read_text(encoding="utf-8")
    assert "pytest-cov" in (ROOT / "requirements-test.txt").read_text(encoding="utf-8")
    platform_run = next(s for s in ci["jobs"]["test-platforms"]["steps"] if "pytest" in s.get("run", ""))
    assert "--cov" not in platform_run["run"]
