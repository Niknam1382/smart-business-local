# Test and Build Evidence

**Audit ID:** SBL-AUDIT-2026-12-05-001  
**Date:** 2026-12-05  
**Status:** Evidence collected from static inspection; no runtime execution performed

---

## 1. Tests Executed in This Audit

**None.** This was an audit-only phase. No tests were executed.

### What Was Checked Statically

| Check | Command/Method | Result |
|-------|----------------|--------|
| Python syntax | `python -m py_compile` on key modules | PASS — all compiled successfully |
| Git status | `git status` | CLEAN — no uncommitted changes |
| Git branch | `git branch -a` | main, up-to-date with origin/main |
| Git tag | `git tag -l` | v1.2.3 is latest tag |
| Git commit | `git rev-parse HEAD` | b7761ec (2026-12-05) |
| File inventory | `find` commands | 2,183 files, 308 Python files, 158 test files |
| Test function count | grep for `def test_` | ~2,214 test functions |
| Dependency analysis | Reading requirements files | Inconsistencies found (see below) |
| Workflow analysis | Reading all .yml files | Detailed in TEST_AND_BUILD_EVIDENCE.md |
| Secret scan | grep for secrets/tokens in source | No hardcoded credentials found |
| Git history secret scan | git log grep | No evidence of committed secrets |

---

## 2. Dependency Analysis Evidence

### 2.1 pytest Version Mismatch (VERIFIED)

**Evidence from requirements files:**

```
requirements-dev.txt (line 6):
    pytest>=8.0.0

requirements-test.txt (line 16):
    pytest>=8.4,<9.0
```

**Evidence from workflows:**

```yaml
# ci.yml (test job):
# Uses requirements-test.txt → pytest>=8.4,<9.0

# release.yml (build job):
# Uses requirements-dev.txt → pytest>=8.0.0 (unbounded)
# Then runs: python -m pytest
```

**Conclusion:** The mismatch is real and verified by source inspection. The release workflow installs the dev requirements (with unbounded pytest) then runs pytest without constraints.

### 2.2 llama-cpp-python Source Distribution (VERIFIED)

**Evidence from requirements.txt:**

```txt
--extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
--prefer-binary
llama-cpp-python>=0.3.30
```

**From PyPI:** llama-cpp-python is source distribution only (no wheel on PyPI).

**From custom index:** Pre-built wheels for CPU on Windows, Linux, macOS (Intel).

**macOS Apple Silicon:** No wheel available → build fails (as documented in release.yml).

### 2.3 fpdf2 vs pyfpdf Gate (VERIFIED)

**Evidence from release.yml:**

```yaml
- name: Dependency gate (fpdf2, not pyfpdf)
  shell: python
  run: |
    # Checks fpdf2 installed
    # Checks fpdf.__version__ starts with "2."
    # Exits with error if legacy fpdf found
```

**Evidence from invoice_pdf.py:**

```python
from fpdf import FPDF  # line 314 — uses fpdf2
```

**Conclusion:** The dependency gate prevents the legacy pyfpdf from being used. This is verified by source inspection.

---

## 3. Build Workflow Evidence

### 3.1 CI Workflow (ci.yml)

**Jobs defined:**
1. lint (ruff) — ubuntu-latest, Python 3.12
2. test — ubuntu-latest, Python 3.12, uses requirements-test.txt
3. test-platforms — windows-latest, macos-latest, informational (continue-on-error)
4. screenshots — ubuntu-latest, manual only (workflow_dispatch)

**Triggers:**
- push to main
- pull_request
- workflow_dispatch

**Blocking jobs:** lint, test (must pass for green CI)

### 3.2 Release Workflow (release.yml)

**Matrix:**
- windows (windows-latest)
- linux (ubuntu-latest)

**macOS:** Not in matrix (blocked, documented in comments)

**Steps (linux):**
1. Checkout
2. Setup Python 3.12
3. Check tag matches version
4. Install Linux system packages (GTK, WebKitGTK, OpenMP)
5. Install Python dependencies from requirements-dev.txt
6. Dependency gate (fpdf2 check)
7. Run tests (python -m pytest — NO constraints)
8. Build with flet pack
9. Package release artifacts
10. Upload artifacts

**Artifacts produced:**
- Windows: SmartBusinessLocal-<v>-windows-setup.exe + SmartBusinessLocal-<v>-windows.exe
- Linux: SmartBusinessLocal-<v>-linux.tar.gz
- SHA256SUMS-<os>.txt per OS

**Release publishing:**
- Creates GitHub Release with all artifacts
- Optional Ed25519 signing if UPDATE_SIGNING_KEY secret exists
- Combined SHA256SUMS.txt

### 3.3 Security Workflow (security.yml)

**Jobs:**
1. pip-audit (continue-on-error: true)
2. gitleaks (continue-on-error: true)
3. SBOM generation (CycloneDX)

**Triggers:**
- push to main
- pull_request
- schedule (weekly)
- workflow_dispatch

**Blocking:** NO — all jobs use continue-on-error

### 3.4 CodeQL Workflow (codeql.yml)

**Job:** analyze (python)

**Triggers:**
- push to main
- pull_request
- schedule (weekly)
- workflow_dispatch

**Blocking:** NO — informational only

### 3.5 macOS Experimental Workflow (macos-experimental.yml)

**Purpose:** Test if llama-cpp-python + Flet + PyInstaller builds on macOS

**Never released:** Artifacts are experimental only

**Triggers:** workflow_dispatch only

**Status:** Never run on GitHub (per documentation)

---

## 4. Historical Test Reports

### 4.1 What the Repository Says

From AUDIT-1.2.3.md:
> "تست‌ها با یک اجراکننده‌یِ کوچکِ سازگار با pytest اجرا شدند؛ نتیجه با یک خطِ پایه از همین کدِ دست‌نخورده مقایسه شد"
> "هیچ تستی نسبت به خطِ پایه بدتر نشد"

From CHANGELOG.md (v1.2.0):
> "نسخه‌ی ۱.۲.۱ هیچ‌وقت منتشر نشد (تستِ انتشارش قرمز بود)"

From ci.yml comments:
> "چرا نسخه‌ها پین می‌شن: این مجموعه (۱۹۰۲ تست) با همین اجزا راستی‌آزمایی شده"

**Note:** The test count increased from 1,902 (in v1.2.0 era) to ~2,214 (current). Historical reports from AUDIT-1.2.3.md may not reflect current test suite.

### 4.2 Test Infrastructure

**Test dependencies (requirements-test.txt):**
- flet==1.0.1
- cryptography>=43.0.0
- psutil>=6.0.0
- aiogram==3.31.0
- aiohttp>=3.9.0
- aiohttp-socks>=0.10
- segno>=1.6.0
- pytest>=8.4,<9.0
- pytest-cov>=5.0
- Pillow>=10.0.0
- fpdf2>=2.8.5
- uharfbuzz>=0.40.0
- fontTools>=4.53.0
- pypdf>=4.0.0
- PyYAML>=6.0
- fonttools>=4.40

**Test helpers:**
- tests/fakes.py — fake data generators
- tests/fake_page.py — fake Flet page
- tests/fake_servers.py — fake Telegram/Bale servers
- tests/helpers.py — test utilities
- tests/shop_buttons.py — button definitions
- tests/shop_harness.py — shop test harness

### 4.3 Key Test Files (Selected)

| File | Purpose | Lines |
|------|---------|-------|
| test_commerce_e2e.py | End-to-end commerce flow | ~200+ |
| test_ai_engine_local.py | Local AI engine tests | ~100+ |
| test_bot_pipeline.py | Bot pipeline tests | ~150+ |
| test_payments.py | Payment logic tests | ~100+ |
| test_orders.py | Order logic tests | ~100+ |
| test_backup.py | Backup/restore tests | ~100+ |
| test_migrations.py | Migration tests | ~50+ |
| test_prompt_injection.py | Prompt injection tests | ~178 |
| test_hardening.py | Security hardening tests | ~100+ |
| test_model_catalog.py | Model catalog tests | ~100+ |
| test_package_release.py | Packaging tests | ~100+ |
| test_security_workflow.py | Security workflow tests | ~78 |
| test_global_state_locks.py | Concurrency tests | ~104 |
| test_downloader_cancel.py | Download cancel tests | ~158 |

---

## 5. Evidence Gaps

### 5.1 Missing Evidence (Could Not Be Obtained)

| Evidence | Why Missing | Impact |
|----------|-------------|--------|
| GitHub Actions execution logs | Not supplied in audit package | Cannot confirm exact build failures or test results |
| pytest run output | Not executed in this audit | Cannot confirm current test pass status |
| Windows build output | Windows build environment not available | Cannot verify .exe functionality |
| Linux build output | Build not attempted | Cannot verify tar.gz contents or startup |
| Application runtime | Not launched | Cannot verify UI, startup, or behavior |
| Real Telegram test | No bot token available | Cannot verify messaging |
| Real Bale Pay test | No tokens available | Cannot verify payments |
| Real AI inference | No model downloaded, no GPU | Cannot verify model quality or speed |
| pip-audit output | security.yml never run on GitHub | Cannot confirm vulnerability status |
| gitleaks output | security.yml never run on GitHub | Cannot confirm no secrets in history |
| CodeQL output | codeql.yml never run on GitHub | Cannot confirm static analysis results |

### 5.2 Evidence That Exists in Repository

| Evidence | Location | Reliability |
|----------|----------|-------------|
| Previous audit results | docs/AUDIT-1.2.3.md | Timestamped (2026-11-30), may be stale |
| Changelog | CHANGELOG.md | Current, reflects v1.2.3 |
| Architecture doc | docs/ARCHITECTURE.md | Current, reflects v1.2.3 |
| Workflow files | .github/workflows/*.yml | Current, reflects configured behavior |
| Requirements files | requirements*.txt | Current, reflects declared dependencies |
| Test files | tests/ | Current, but not executed in this audit |

---

## 6. Summary of Verified vs. Unverified Claims

### Verified by This Audit

1. ✓ pytest version mismatch exists (static analysis)
2. ✓ Linux artifact is tar.gz (static analysis)
3. ✓ 9 of 15 models lack SHA-256 (static analysis)
4. ✓ Security scans use continue-on-error (static analysis)
5. ✓ GPU pack is Windows + NVIDIA only (static analysis)
6. ✓ macOS build blocked (static analysis)
7. ✓ DPAPI not implemented (static analysis)
8. ✓ Windows PDF rendering unverified (documentation inspection)
9. ✓ No hardcoded secrets in current source (grep scan)
10. ✓ Git history shows no evidence of committed secrets (git log scan)
11. ✓ Python syntax is valid for key modules (py_compile)

### Not Verified (Require Execution or Missing Data)

1. ? Current test suite passes with pytest 8.4 (not executed)
2. ? Release workflow succeeds or fails (no logs supplied)
3. ? Windows exe runs correctly (not built)
4. ? Linux tar.gz extracts and runs (not built/tested)
5. ? Real Telegram messaging works (no token)
6. ? Real Bale Pay works (no tokens)
7. ? AI model produces good Persian responses (no model/hardware)
8. ? pip-audit finds no vulnerabilities (never run on GitHub)
9. ? gitleaks finds no secrets (never run on GitHub)
10. ? CodeQL finds no issues (never run on GitHub)
11. ? GPU pack works on real NVIDIA hardware (no GPU)
12. ? Windows PDF renders correctly in frozen exe (not tested)
13. ? UI renders correctly on Linux (screenshots not triggered)

---

*End of Evidence Document*
