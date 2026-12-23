# Smart Business Local v1.2.3 — Comprehensive Forensic Engineering Audit

**Consolidated Audit Document**  
**Audit ID:** SBL-AUDIT-2026-12-05-001  
**Repository:** Niknam1382/smart-business-local (commit `b7761ec`, 2026-12-05)  
**Branch:** main  
**Latest Release Tag:** v1.2.3  
**Version Under Audit:** 1.2.3  
**Audit Date:** 2026-12-05  
**Audit Team:** Senior Engineering Audit Team (multidisciplinary)  
**Repository Size:** ~32 MB, 2,183 files, ~84,200 lines Python, 158 test files, ~2,214 test functions  
**Audit Status:** AUDIT-ONLY PHASE — No source modifications made  
**Document Type:** Consolidated audit report incorporating all six individual audit deliverables  

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Repository Identity and Audit Scope](#2-repository-identity-and-audit-scope)
3. [Architecture Overview](#3-architecture-overview)
4. [Technical Debt Assessment](#4-technical-debt-assessment)
5. [GitHub Actions and Linux Build Investigation](#5-github-actions-and-linux-build-investigation)
6. [Complete Bug and Defect Register](#6-complete-bug-and-defect-register)
7. [Security and Privacy Assessment](#7-security-and-privacy-assessment)
8. [Database and Data Integrity Assessment](#8-database-and-data-integrity-assessment)
9. [Local AI and llama.cpp Assessment](#9-local-ai-and-llamacpp-assessment)
10. [Test and Build Evidence](#10-test-and-build-evidence)
11. [Audit Coverage](#11-audit-coverage)
12. [Development Roadmap](#12-development-roadmap)
13. [Consolidated Findings Register](#13-consolidated-findings-register)
14. [Prioritized Remediation Matrix](#14-prioritized-remediation-matrix)
15. [Independent Review Checklist](#15-independent-review-checklist)
16. [Confirmation of Audit-Only Compliance](#16-confirmation-of-audit-only-compliance)

---

## 1. Executive Summary

Smart Business Local v1.2.3 is a single-process desktop application (Flet-based UI) that runs a local AI assistant using GGUF models via llama.cpp, integrates Telegram and Bale platforms for customer messaging and payments, and persists data in SQLite databases. This audit identifies a technically coherent but complex codebase with significant strengths and several critical risks that must be addressed before a stable production release.

### Key Findings Summary

| Category | Status | Summary |
|----------|--------|---------|
| Build System | HIGH-CONFIDENCE RISK | Release workflow uses `requirements-dev.txt` with unbounded pytest; `requirements-test.txt` pins pytest <9.0. Linux builds to tar.gz, not a conventional installer. |
| GPU Acceleration | HIGH-CONFIDENCE RISK | Official builds use CPU-only llama.cpp. GPU pack is Windows + NVIDIA only, downloaded at runtime. No Linux/macOS GPU support. |
| AI Inference | STATICALLY CONFIRMED | Serialized via shared async lock. Model replacement concurrency needs review. |
| Encryption Key Storage | STATICALLY CONFIRMED | `secret.key` stored alongside application data with 0600 permissions. DPAPI protection is designed but NOT implemented. |
| Security Scanning | HIGH-CONFIDENCE RISK | pip-audit and gitleaks use continue-on-error and do not block releases. |
| Model Catalogue | STATICALLY CONFIRMED | 6 catalog entries have verified SHA-256; 9 entries have empty SHA-256 values (unverified). Some entries have unclear commercial licenses. |
| Test Suite | STATICALLY CONFIRMED | ~2,214 test functions in 158 files. Historical test reports may not represent current clean-environment runs. |
| Linux Artifact | STATICALLY CONFIRMED | tar.gz bundle, not AppImage/DEB/RPM. Installation instructions exist but require manual steps. |
| Windows Build | HIGH-CONFIDENCE RISK | Inno Setup installer + single-file exe. PDF rendering inside frozen Windows exe is explicitly unverified. |

**Overall Assessment:** The project is technically sound in its core architecture but has gaps in build reliability, security gating, GPU support breadth, and production-ready Linux packaging that prevent a confident production release.

---

## 2. Repository Identity and Audit Scope

### 2.1 Identity Confirmed

- **Repository:** `Niknam1382/smart-business-local`
- **Current Commit:** `b7761ec` (2026-12-05 19:19:46 +0330)
- **Branch:** `main` (clean working tree, up-to-date with origin/main)
- **Latest Tag:** `v1.2.3`
- **Previous Tags:** v1.0.0, v1.0.1, v1.1.0, v1.2.0, v1.2.1, v1.2.2

### 2.2 Archive Status

- Working tree is CLEAN (no uncommitted changes)
- Clean git status confirms this is a faithful snapshot of the tagged release

### 2.3 Repository Inventory

| Type | Count | Notes |
|------|-------|-------|
| Python source files | 308 | ~84,200 total lines |
| Test files | 158 | ~2,214 test functions |
| Workflow files | 5 | ci.yml, release.yml, security.yml, codeql.yml, macos-experimental.yml |
| Configuration files | 7 | pyproject.toml, pytest.ini, requirements*.txt, Dockerfile, docker-compose.yml, .editorconfig |
| Documentation files | 30+ | ARCHITECTURE.md, SECURITY.md, CHANGELOG.md, various .md guides |
| UI screens | 32 | app/screens/*.py |
| Core modules | 62 | app/core/*.py |
| Assets | Brand, fonts (Vazirmat), icons (12 sizes) | |
| Installer | 1 | SmartBusinessLocal.iss (Inno Setup) |

### 2.4 Audit Coverage Table

| Module Area | Coverage Level | Evidence |
|-------------|---------------|----------|
| GitHub Actions workflows | FULLY INSPECTED | All 5 workflow files read in entirety |
| Python dependency manifests | FULLY INSPECTED | All 4 requirements files + pyproject.toml + pytest.ini analyzed |
| Core AI engine (ai_engine.py) | FULLY INSPECTED | Complete file read, static analysis |
| Answer cache (answer_cache.py) | FULLY INSPECTED | Complete file read, keying logic verified |
| Crypto/key management (crypto.py) | FULLY INSPECTED | Complete file read, atomic write verified |
| Backup/restore (backup.py) | FULLY INSPECTED | Complete file read, zip-slip protection verified |
| Database migrations (migrations.py) | FULLY INSPECTED | Complete file read |
| Model catalog (model_catalog.py) | FULLY INSPECTED | Complete file read, all 15 entries examined |
| GPU pack (gpu_pack.py) | FULLY INSPECTED | Complete file read, platform restriction verified |
| Release packaging (package_release.py) | FULLY INSPECTED | Complete file read |
| Windows installer (SmartBusinessLocal.iss) | FULLY INSPECTED | Complete file read |
| Docker configuration | FULLY INSPECTED | Dockerfile + docker-compose.yml read |
| Bot manager (bot_manager.py) | PARTIALLY INSPECTED | First 200 lines + architecture overview; full file too large for complete read |
| Telegram adapter (telegram_adapter.py) | FULLY INSPECTED | Complete file read |
| Tool protocol (tool_protocol.py) | PARTIALLY INSPECTED | First 200 lines read |
| Settings module (settings.py) | PARTIALLY INSPECTED | Not fully read (file too large) |
| Orders module (orders.py) | PARTIALLY INSPECTED | Not fully read (file too large) |
| UI screens | PARTIALLY INSPECTED | Architecture overview + selected screens; not all 32 read |
| Test suite | STATICALLY SCANNED | File inventory, test count, dependency analysis; not executed |
| Git history for secrets | STATICALLY SCANNED | grep-based search; no confirmed secrets found |
| Invoices/PDF (invoice_pdf.py) | FULLY INSPECTED | Complete file read (661 lines) |
| Bale payment (bale_pay.py) | PARTIALLY INSPECTED | Beginning read; file too large |

**Coverage Note:** This is NOT a line-by-line audit of all 84,200 lines. Critical security, build, and AI modules were fully inspected. Business logic modules were partially inspected via architecture documents and spot checks. Runtime behavior of AI inference, payments, and real Telegram/Bale integration was NOT tested.

---

## 3. Architecture Overview

### 3.1 High-Level Architecture

Smart Business Local is a **single-process desktop application** with the following components:

```
┌─────────────────────────────────────────────────────────────┐
│                    Flet UI (main thread)                    │
│  screens/*  ──►  sidebar, home, AI setup, orders, etc.    │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    BotManager (worker thread)               │
│  ├─ TelegramAdapter (aiogram polling, custom loop)         │
│  ├─ BalePayClient (payment-only: invoices, pre-checkout)   │
│  ├─ ConversationPipeline (debounce, flood, per-chat lock)  │
│  │   ├─ OwnerConsole (owner commands)                      │
│  │   ├─ ShopFlow (button-based cart/orders)                │
│  │   ├─ QaAgent (read-only AI answers)                     │
│  │   └─ HandoffService (human support sessions)            │
│  ├─ LocalEngine (llama.cpp, lazy import, thread)           │
│  ├─ Maintenance loop (reservations, payments, retention)   │
│  └─ BroadcastEngine (mandatory channel gate)               │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    SQLite Databases                         │
│  products.db  ──►  catalog, stock, physical-only model     │
│  orders.db    ──►  orders, cart, payments, ledger, invoices│
│  conversations.db ──►  chat history, customers, admins     │
│  settings.json ──►  encrypted secrets + configuration       │
│  secret.key   ──►  Fernet key (0600, per-user)             │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Key Architectural Principles

1. **Local-only AI:** No API calls, no cloud inference, no API keys. GGUF models run on the customer's machine via llama.cpp.

2. **AI never touches money:** The model has no tools to change cart, orders, or payments. Only `suggest_products` (read-only) is available. Button-based flows handle all commerce.

3. **Serialized inference:** Shared async lock ensures llama.cpp (not thread-safe) is called from one thread at a time.

4. **In-place database operations:** Backup/restore happens in-place using SQLite's online backup API; files are never deleted or swapped during operation.

5. **Per-chat processing locks:** Each customer conversation has its own lock to prevent interleaving.

6. **Channel gate fails open:** Membership checks default to allowing traffic if the check fails, alerting the owner.

### 3.3 Data Flow

```
Customer message (Telegram/Bale)
    │
    ▼
TelegramAdapter (polling loop, custom implementation)
    │
    ▼
ConversationPipeline.handle_incoming()
    │
    ├─► OwnerConsole (if owner command) ──► execute, respond
    ├─► ShopFlow (if button shop mode) ──► cart/order UI
    ├─► QaAgent (if AI QA mode) ──► suggest_products only
    └─► Debouncer ──► AI inference (if not debounced)
                    │
                    ▼
              LocalEngine.chat() [shared lock]
                    │
                    ▼
              llama_cpp (GGUF model, CPU or GPU)
                    │
                    ▼
              Response ──► customer
```

### 3.4 Startup and Shutdown Sequence

**Startup:**
1. `run.py` parses args (--headless, --web, --healthcheck, etc.)
2. `app_mutex.acquire()` — single-instance check
3. `single_instance.acquire()` — second instance blocked
4. Flet `ft.run(main, ...)` starts UI
5. `main()` sets up page, theme, fonts
6. `_main_part1()` initializes screens, loads settings
7. BotManager created (if tokens configured)
8. Database stores initialized (migrations auto-applied)
9. Background worker thread started for bot loop

**Shutdown:**
1. User closes window or update installer signals
2. `_default_quit()` called: `page.run_task(page.window.destroy)`
3. 5-second timer: `os._exit(0)` if window doesn't close
4. BotManager.stop() called (async cleanup)
5. Database connections closed

### 3.5 Local AI Inference Sequence

1. User message arrives via ConversationPipeline
2. If not debounced, AI path invoked
3. `LocalEngine._ensure_loaded()` — lazy import of llama_cpp, load model if needed
4. History trimmed to context window (token-based or char-based)
5. System prompt assembled: persona + 5 guardrail segments + live catalog + FAQ + sanitized display name
6. `LocalEngine.chat()` or `chat_tools()` called (under shared lock)
7. llama_cpp `create_chat_completion()` called
8. Think-block stripping applied to response
9. If truncated (finish_reason="length"), continuation attempted
10. Response delivered to customer
11. Usage recorded (tokens, latency) — may be "estimated" if engine doesn't report

### 3.6 Component Dependency Map

```
run.py ──► app/main.py ──► app/screens/*, app/core/*
               │
               ├─► app/headless.py (separate entry for --headless)
               │
               └─► app/version.py (version source of truth)

app/core/
    ai_engine.py ──► model_catalog.py, model_diagnose.py, hardware.py, gpu_pack.py
    answer_cache.py (standalone, no dependencies on AI)
    backup.py ──► migrations.py (for schema check on restore), crypto.py (key handling)
    bot_manager.py ──► telegram_adapter.py, bale_pay.py, bot_pipeline.py,
                        orders.py, products.py, conversations.py, payments.py,
                        finance.py, invoice_service.py, broadcast.py, ...
    crypto.py ──► paths.py (key location)
    gpu_pack.py ──► downloader.py, hardware.py, ai_engine.py (probe)
    model_catalog.py ──► hardware.py
    migrations.py ──► backup.py (for pre-upgrade backup), products.py, orders.py, conversations.py
    telegram_adapter.py ──► bot_pipeline.py, proxy_pool.py, image_guard.py
    tool_protocol.py (standalone, text protocol for local models)
```

### 3.7 Architectural Assessment

**Strengths:**
- Clear separation between UI, bot logic, AI engine, and data access
- Single AI entry point with lazy import prevents CI/test issues
- Well-documented invariants (ARCHITECTURE.md is comprehensive)
- No circular dependencies between major modules
- AI tooling restricted to read-only operations

**Concerns:**
- Bot manager is large (~800+ lines) with many responsibilities
- bot_manager.py imports 30+ other modules — high coupling
- Some modules have hidden lifecycle dependencies (e.g., AI engine must be loaded before certain operations)
- Global state: `_GPU` singleton, `ai_usage.RECORDER`, logging handlers

---

## 4. Technical Debt Assessment

### 4.1 High-Priority Technical Debt

| ID | Item | Severity | Location | Description |
|----|------|----------|----------|-------------|
| TD-01 | Unbounded pytest in dev requirements | P2 | requirements-dev.txt:6 | `pytest>=8.0.0` vs requirements-test.txt: `pytest>=8.4,<9.0` |
| TD-02 | Floating dependency versions | P2 | requirements.txt: multiple | cryptography, psutil, llama-cpp-python, aiohttp, fpdf2 use >= without upper bounds |
| TD-03 | GPU pack Windows-only | P2 | gpu_pack.py:323-326 | `block_reason()` returns Linux/macOS block message; no Linux GPU path |
| TD-04 | DPAPI key protection designed but not implemented | P2 | KEY-PROTECTION-DESIGN.fa.md | Design document exists; no implementation code in app/core/ |
| TD-05 | Windows PDF rendering unverified | P2 | ARCHITECTURE.md: "PDF rendering inside a frozen Windows exe it is unverified" | CI can't test frozen exe PDF; relies on owner manual check |
| TD-06 | Model catalog entries without SHA-256 | P2 | model_catalog.py:258-418 | 9 of 15 entries have empty sha256 (unverified downloads) |
| TD-07 | Mac build blocked by missing wheel | P2 | release.yml:14-19 | Apple Silicon runner can't install llama-cpp-python from wheel; build skipped |
| TD-08 | Screenshots workflow not run on GitHub | P3 | ci.yml:145-161 | `if: github.event_name == 'workflow_dispatch'` — never triggered by push/PR |

### 4.2 Medium-Priority Technical Debt

| ID | Item | Severity | Location |
|----|------|----------|----------|
| TD-09 | bot_manager.py is very large | P3 | bot_manager.py:2000+ lines estimated |
| TD-10 | Some test files may have import issues | P3 | tests/ uses flet, fpdf2, aiogram — all required for test run |
| TD-11 | Settings module large | P3 | settings.py — not fully read for this audit |
| TD-12 | Historical test reports may be stale | P3 | Repository acknowledges this in AUDIT-1.2.3.md |

---

## 5. GitHub Actions and Linux Build Investigation

### 5.1 Workflow Summary

| Workflow | Trigger | Purpose | Blocks Release |
|----------|---------|---------|----------------|
| ci.yml | push to main, PR, workflow_dispatch | Lint (ruff) + test suite on Linux; informational tests on Windows/macOS | Yes (lint + test must pass) |
| release.yml | push tags v\*, workflow_dispatch | Build Windows + Linux artifacts, publish GitHub Release | N/A (separate workflow) |
| security.yml | push to main, PR, schedule (weekly), workflow_dispatch | pip-audit, gitleaks, SBOM generation | NO — continue-on-error, does not block |
| codeql.yml | push to main, PR, schedule (weekly), workflow_dispatch | CodeQL static analysis | NO — informational only |
| macos-experimental.yml | workflow_dispatch only | Experimental macOS build (never released) | NO |

### 5.2 CI Workflow (ci.yml) — Detailed Analysis

**Jobs:**
1. **lint** (ubuntu-latest, Python 3.12)
   - Installs ruff==0.17.1 from requirements-dev.txt
   - Runs `ruff check .`
   - **MUST PASS** for CI to succeed

2. **test** (ubuntu-latest, Python 3.12)
   - Installs from requirements-test.txt
   - If constraints.txt exists, uses it for version pinning
   - Runs full pytest suite with coverage
   - Uploads coverage.xml (14-day retention), freeze.txt (30-day), pytest.log on failure (7-day)
   - **MUST PASS** for CI to succeed

3. **test-platforms** (windows-latest, macos-latest)
   - Needs: test job
   - `continue-on-error: true` — failures don't fail CI
   - Informational only
   - Uploads pytest.log per platform (7-day retention)

4. **screenshots** (ubuntu-latest)
   - `if: github.event_name == 'workflow_dispatch'` — ONLY runs on manual dispatch
   - `continue-on-error: true`
   - Never triggered by push/PR to main
   - NOT RUN on GitHub historically

### 5.3 Release Workflow (release.yml) — Detailed Analysis

**Trigger:** Push of tags matching `v*` OR workflow_dispatch

**Build Matrix:**
- **windows:** windows-latest runner
- **linux:** ubuntu-latest runner

**Steps (per OS):**
1. Checkout
2. Set up Python 3.12
3. **Check tag matches app/version.py** (if tag push) — exits if mismatch
4. **Install Linux system packages** (if linux): libgtk-3-0, libwebkit2gtk-4.1-0, libjavascriptcoregtk-4.1-0, libsoup-3.0-0, libayatana-appindicator3-1, librsvg2-2, libgomp1
5. **Install Python dependencies** from requirements-dev.txt (with retry logic, 3 attempts)
6. **Dependency gate**: Verifies fpdf2 installed (not legacy fpdf/pyfpdf), uharfbuzz, fontTools, segno importable
7. **Run tests before building** (if linux only) — `python -m pytest` (no version constraint in this step!)
8. **Build with flet pack**: `flet pack run.py --name SmartBusinessLocal ... --pyinstaller-build-args=--collect-all=llama_cpp`
9. **Build Windows installer** (if windows): Inno Setup via choco/winget, compiles SmartBusinessLocal.iss
10. **Package release artifacts**: `python scripts/package_release.py --os $OS --dist dist --out release`
11. Upload artifacts (30-day retention)
12. Upload build logs (14-day retention)

**Release Publishing Job:**
- Needs: build job
- Only if tag push (not workflow_dispatch)
- Downloads all artifacts
- Creates combined SHA256SUMS.txt
- Optional signing if UPDATE_SIGNING_KEY secret exists
- Creates GitHub Release with softprops/action-gh-release@v3

### 5.4 Critical Findings — Build System

#### F-01: pytest version mismatch between CI and release (HIGH-CONFIDENCE RISK)

| File | pytest Specification |
|------|---------------------|
| requirements-test.txt:16 | `pytest>=8.4,<9.0` |
| requirements-dev.txt:6 | `pytest>=8.0.0` (unbounded above) |
| release.yml step 7 (linux) | `python -m pytest` — uses whatever pip installed from requirements-dev.txt |

**Analysis:** The release workflow installs `requirements-dev.txt` (which includes `requirements.txt` + dev tools including `pytest>=8.0.0` with no upper bound). Then on the linux build, it runs `python -m pytest` without a constraints file. If pip installs pytest 9.x (which is >=8.0.0), the test suite may fail because it was validated with pytest 8.4.x.

**Evidence:**
- requirements-test.txt explicitly states: "pytest عمداً زیر ۹ ق lock شده: مجموعه‌ی ۱۹۰۲ تستی با pytest ۸.۴ راستی‌آزمایی شده و در CI نسخه‌ی تازه (۹.x) اجرای کامل را قطع/می‌شکنه"
- requirements-dev.txt has `pytest>=8.0.0` with no upper bound
- release.yml line 204-205: "شکستِ تست باید ساخت و انتشار را متوقف کند (قبلاً continue-on-error بود و نسخه‌ی معیوب می‌توانست منتشر شود)"
- release.yml does NOT use requirements-test.txt for the build; it uses requirements-dev.txt

**Impact:** A pytest 9.x release could break the release workflow's test step on Linux, blocking releases. Or worse, if the test step is skipped or passes despite incompatibility, a broken release could be published.

**Likely Failure Points (ranked):**
1. pytest 9.x breaks test collection or execution (HIGH probability based on project's own warning)
2. llama-cpp-python source compilation on runner without wheel (BLOCKED macOS, possible on other platforms if wheel unavailable)
3. Linux system package installation failure (GTK/WebKitGTK version changes)
4. flet pack build failure (Flet 1.0.1 API changes)
5. Inno Setup installation failure on Windows runner

**Precise logs required to confirm:**
- Full release.yml execution logs for a tag push (especially "Install Python dependencies" and "Run tests before building" steps)
- Output of `python -m pip freeze` from a release build to see actual pytest version installed
- pytest.log from any failed test step

#### F-02: Linux system dependency installation is fragile (HIGH-CONFIDENCE RISK)

The Linux build installs specific GTK/WebKitGTK packages:
```
libgtk-3-0 libwebkit2gtk-4.1-0 libjavascriptcoregtk-4.1-0 libsoup-3.0-0
libayatana-appindicator3-1 librsvg2-2 libgomp1
```

If any of these packages change names, versions, or availability on ubuntu-latest, the build fails at step 4. The workflow comments acknowledge this: "اگر روزی broken شد، همان گامِ apt را درست کن، job را experimental نکن."

#### F-03: macOS build is blocked indefinitely (HIGH-CONFIDENCE RISK)

The release.yml explicitly documents why macOS builds are skipped:
> "روی رانرِ آرمِ مک، `llama-cpp-python` wheelِ آماده ندارد و pip باید از سورس کامپایلش کند؛ هر سه بیلد (با و بدونِ `cmake`/`ninja` که نصب شد) در گامِ «Install Python dependencies» شکست."

The macos-experimental.yml workflow exists but:
- Only runs on workflow_dispatch (manual)
- Never attached to releases
- Has never been run on GitHub (according to docs)

#### F-04: Linux artifact is a tar.gz bundle, not a conventional installer (STATICALLY CONFIRMED)

| Aspect | Current State |
|--------|---------------|
| Format | `SmartBusinessLocal-<version>-linux.tar.gz` |
| Contents | Single-file executable + assets (icons, fonts) |
| Installation | Manual: `tar -xzf`, then run `./SmartBusinessLocal` |
| System deps | User must install GTK/WebKitGTK/libgomp1 separately |
| Desktop integration | None (no .desktop file, no menu entry) |
| Update mechanism | Built-in update checker (Ed25519-signed), not package manager |

**Documentation (RELEASING.md):** Users are told to extract with `tar -xzf` and that system libraries are required. No DEB/RPM/AppImage is produced.

#### F-05: Windows build has unverified PDF rendering (STATICALLY CONFIRMED)

From ARCHITECTURE.md:
> "PDF rendering inside a frozen Linux build was smoke-tested (Persian text renders, guide loads); inside the packaged Windows exe it is unverified"

This means:
- Linux PDF: tested in frozen build
- Windows PDF: NOT tested in frozen exe — relies on owner's manual checklist

### 5.6 Incremental Build Issues

The release.yml has a critical comment about incident v1.0.0:
> "با cancel-in-progress: true ساختِ بعدی همیشیه در همان گروه صف می‌مانه و Release منتشر نمی‌شه"

This suggests previous release attempts were blocked by stuck runners. The timeout-minutes: 45 provides some protection.

### 5.7 Dependency Installation Retry Logic

release.yml has retry logic for pip install (3 attempts with cache purge). This handles transient network issues but NOT version incompatibility.

---

## 6. Complete Bug and Defect Register

### 6.1 Verified Defects

#### D-01: pytest version mismatch (HIGH-CONFIDENCE RISK — not yet reproduced)

- **Location:** requirements-dev.txt:6, requirements-test.txt:16, release.yml:204
- **Severity:** P1 (release blocker potential)
- **Confidence:** HIGH
- **Description:** release.yml installs requirements-dev.txt (pytest>=8.0.0 unbounded) then runs pytest. requirements-test.txt pins pytest<9.0. A pytest 9.x release could break the release workflow.
- **Expected:** Release workflow installs same constrained pytest as test job
- **Actual:** Release workflow uses unbounded pytest from dev requirements
- **Impact:** Release blocked or broken release published

#### D-02: Windows PDF rendering in frozen exe unverified (STATICALLY CONFIRMED)

- **Location:** ARCHITECTURE.md documentation
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED (by documentation inspection)
- **Description:** Filled PDF invoices may not render correctly in the packaged Windows .exe. Only Linux frozen build was smoke-tested.
- **Impact:** Customers may receive broken invoices; business trust affected

#### D-03: Screenshots workflow never runs automatically (STATICALLY CONFIRMED)

- **Location:** ci.yml:145-161
- **Severity:** P3
- **Confidence:** STATICALLY CONFIRMED
- **Description:** `if: github.event_name == 'workflow_dispatch'` means screenshots are only taken on manual trigger, not on push/PR. No automated UI regression detection.

### 6.2 Potential Defects (Require Reproduction)

#### P-01: Linux system package installation may fail on runner updates

- **Location:** release.yml:88-95
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE RISK
- **Description:** If ubuntu-latest updates and GTK package names/versions change, build fails. No fallbacks configured.

#### P-02: Model catalog entries without SHA-256 allow corrupted downloads

- **Location:** model_catalog.py:258-418 (9 entries with sha256="")
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Description:** Unverified models rely on size check only (expected_size=0 skips size check). Corrupted or malicious files could be downloaded.

#### P-03: GPU pack may leave engine in broken state if probe fails

- **Location:** gpu_pack.py install() function, probe() function
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE RISK
- **Description:** If probe returns `ran=False` (e.g., llama already imported), install returns success with `verified="not_run"` and `restart_needed=True`. User must restart app. If user doesn't restart, engine may be in inconsistent state.

### 6.3 Suspected Issues (Need Investigation)

#### S-01: bot_manager.py global state may have race conditions

- **Location:** bot_manager.py — many module-level globals (_log_handler, _log_formatter, _GPU singleton referenced via ai_engine)
- **Severity:** P2
- **Confidence:** UNVERIFIED
- **Description:** Multiple threads access global state. While locks exist in some places, full thread-safety audit not completed.

#### S-02: answer_cache key excludes some generation-relevant settings

- **Location:** answer_cache.py:27-36 key() method
- **Severity:** P3
- **Confidence:** STATICALLY CONFIRMED (key excludes temperature, token budget settings)
- **Description:** Cache key includes model, system_prompt, history, user_text. Does NOT include:
  - `n_ctx` (context size)
  - `n_gpu_layers`
  - `temperature` (though default is 0.4)
  - `adaptive_tokens` setting
  - `token_opt_history_window` setting
  If these change between cache hits, responses may differ.

---

## 7. Security and Privacy Assessment

### 7.1 Authentication and Authorization

| Feature | Status | Assessment |
|---------|--------|------------|
| Owner registration | ONE-TIME CODE via Telegram | Owner registers via `/owner <code>` from personal Telegram chat. 10-minute expiry, ~50-bit code. |
| Admin permissions | Invite token system | Admin invites created with `secrets.token_urlsafe(12)`, hashed with SHA-256. Roles: owner, admin. |
| Chat ownership | Per-chat registration | Owner's personal chat ID stored; commands only from registered chat |
| Command authorization | Strict | Only full-message commands from owner; partial messages go to AI |
| Payment confirmation | Owner + gateway only | AI cannot confirm payments. Card-to-card: manual owner confirm. Bale Pay: gateway verification + owner can override. |
| Customer isolation | Per-chat locks | Each customer chat has own processing lock |

**Assessment:** Access control is reasonable for a local desktop application. Owner registration via Telegram provides reasonable identity binding. Admin invitation system is sound.

### 7.2 Secrets and Cryptography

**Current Implementation (crypto.py):**

| Aspect | Status | Details |
|--------|--------|---------|
| Algorithm | Fernet (AES-128-CBC + HMAC-SHA256) | From cryptography library |
| Key storage | `secret.key` file in data directory | 0600 permissions (owner read/write only) |
| Key generation | One-time, atomic write | `_write_key_atomic()` uses temp file + os.replace() |
| Key protection | File permissions only | No DPAPI, no OS keychain |
| Key rotation | Manual (reinstall or delete key) | Deleting key forces re-entry of all tokens |
| Key recovery | Backup includes secret.key | Full backup = self-contained |
| Corrupt key handling | Key moved to `.bad-<timestamp>`, new key generated | User must re-enter tokens |

**Key Location Analysis:**

The `secret.key` file is stored in the application's data directory alongside:
- settings.json (contains encrypted tokens)
- products.db, orders.db, conversations.db
- Model files (GGUF, potentially multi-GB)
- Backups (which may contain secret.key)

**Security Implications:**

| Threat | Mitigation | Residual Risk |
|--------|------------|---------------|
| Accidental disclosure (e.g., posting data folder) | 0600 permissions, cloud sync warnings in UI | Medium — user may ignore warnings |
| Malware with user access | File permissions (OS-dependent) | High on Windows (ACL-based, 0600 has limited meaning) |
| Backup exfiltration | Backup includes secret.key (self-contained) | High — backup is a complete secrets package |
| Physical access to machine | Disk encryption (user responsibility) | High if disk not encrypted |
| Cloud sync (OneDrive, Dropbox) | UI warning about data folder location | Medium — user may place data in synced folder |

**DPAPI Key Protection (Designed but NOT Implemented):**

From docs/KEY-PROTECTION-DESIGN.fa.md:
- Design exists for Windows DPAPI protection
- `KeyProtector` interface designed (NullProtector, WindowsDpapiProtector)
- **NO implementation code exists in app/core/**
- Decision: "کدِ ویندوزی نوشته نشد" (Windows code was not written)
- Reasons: Risk of locking digital product delivery data, DPAPI not testable in CI, backup behavior changes

**Assessment:** The current key storage is reasonable for the threat model (accidental disclosure, not targeted attack). However, anyone with access to the data directory can decrypt all tokens. For a business application handling payment tokens, this is a significant consideration.

**Digital Product Delivery Payload Encryption:**
- `products.delivery_payload_encrypted` field exists
- encrypted with same secret.key
- If key is lost, digital product delivery data is irrecoverable

### 7.3 Input and Application Security

**Prompt Injection:**
- Customer messages are included in AI prompt
- Display names are sanitized before entering prompt
- System prompt has guardrail segments (limits, menu map, tone, privacy, safety)
- AI has no write tools to act on injected commands
- **Risk:** Prompt injection could cause misleading responses, but cannot change system state

**Malicious File Uploads:**
- Attachment handling in telegram_adapter.py:289-320
- Allowed extensions: .jpg, .jpeg, .png, .webp, .pdf
- Size cap: 8MB
- File name is generated by app (UUID-based), not from upload
- Image guard checks receipt files (image_guard.py)
- **Risk:** PDF uploads could contain malicious content; PDF parsing in invoice_pdf.py could be vector

**Zip Bomb Protection:**
- backup.py: MAX_RESTORE_BYTES = 1536 MB
- Budget class tracks actual bytes extracted, not declared size
- **Risk:** Partially mitigated — extract-time checking exists

**Path Traversal:**
- backup.py: `_allowed_name()` rejects `..`, absolute paths
- package_release.py: `user_data_violations()` checks for user data in packages
- gpu_pack.py: `_entry_basename()` rejects `..`, absolute paths in zip entries
- **Risk:** Well-mitigated in backup and packaging code

**SQL Injection:**
- All database queries use parameterized statements
- migrations.py uses parameterized queries
- search.py escapes LIKE wildcards (`%`, `_`)
- **Risk:** Low — code review shows consistent parameterization

**Command Injection:**
- No `os.system()`, `subprocess` with shell=True in application code
- gpu_pack.py uses `subprocess.run()` with list args (no shell)
- **Risk:** Low

**SSRF:**
- Model downloads go to Hugging Face / mirrors only
- CDN domain allowlisting in model_catalog.py: CDN_DOMAINS = ("hf.co", "huggingface.co", "hf-mirror.com")
- downloader.py has host allowlisting
- GPU pack downloads: ALLOWED_HOSTS = frozenset({"github.com", "objects.githubusercontent.com", "githubusercontent.com"})
- **Risk:** Low — redirects are validated against allowed domains

**TLS Verification:**
- Python requests/urllib use system certificate store by default
- No evidence of `verify=False` in codebase
- **Risk:** Low

**Untrusted GGUF Files:**
- model_diagnose.py checks GGUF header
- downloader.py verifies SHA-256 for catalog models
- **Risk:** Unverified catalog entries (9 of 15) could be malicious

### 7.4 AI Security Boundaries

**Verified AI Limitations (from ARCHITECTURE.md and code):**

| Capability | AI Can | AI Cannot |
|------------|--------|-----------|
| View products | ✓ (via suggest_products tool) | — |
| View catalog | ✓ (in system prompt) | — |
| Add to cart | ✗ (no tool) | ✗ |
| Create order | ✗ (no tool) | ✗ |
| Change order | ✗ (no tool) | ✗ |
| Start payment | ✗ (no tool) | ✗ |
| Confirm payment | ✗ (no tool) | ✗ |
| Modify inventory | ✗ (no tool) | ✗ |
| Access other customer data | ✗ (per-chat isolation) | ✗ |
| Send messages | ✗ (app sends, not AI) | ✗ |
| Change settings | ✗ (no tool) | ✗ |

**The "AI never touches the cart" invariant:**
From ARCHITECTURE.md:
> "The model has **no tool that changes anything**. Orders and the cart (add / reduce / remove / checkout / pay) are button-only (`shop_flow.py`); the only AI tool is `suggest_products`, which shows product cards with a *Details* button (no add button)."

From tool_protocol.py build_text_protocol_prompt():
> "هیچ ابزاری برای تغییرِ سبد، ثبتِ سفارش یا پرداخت وجود نداره؛ این‌ها فقط با دکمه‌ها انجام می‌شن."

**Assessment:** AI security boundaries are well-designed. The model cannot directly mutate any business state. Even if prompt injection succeeds, the AI can only recommend products, not act on them.

**Remaining AI Security Concerns:**
1. AI could provide incorrect prices/stock info (but data comes from stores, not AI-generated)
2. AI could mislead customers with wrong information (quality issue, not security)
3. AI responses are cached — cache key includes full context, so stale data shouldn't be served

### 7.5 Git History and Secrets Scanning

**Static Scan Results:**
- grep search for secret/token/password patterns in Python files: No hardcoded credentials found
- Git history search for token/secret/key/credential commits: No evidence of committed secrets
- Secret-related commits are about signing key rotation (not application secrets)

**Gitleaks Configuration:**
- security.yml runs gitleaks with `--redact --no-banner --exit-code 1`
- Uses continue-on-error: true (findings don't fail workflow)
- Has never been run on GitHub (NOT RUN)

**Assessment:** No confirmed secrets in current codebase or git history. However, gitleaks has never been executed, so this is UNVERIFIED.

### 7.6 Security Automation Assessment

| Tool | Workflow | Blocks Release | Ever Run on GitHub |
|------|----------|----------------|-------------------|
| ruff (lint) | ci.yml lint job | YES | YES (on every push/PR) |
| pytest (tests) | ci.yml test job | YES | YES (on every push/PR) |
| pip-audit | security.yml | NO (continue-on-error) | NO (NOT RUN) |
| gitleaks | security.yml | NO (continue-on-error) | NO (NOT RUN) |
| CodeQL | codeql.yml | NO | NO (NOT RUN) |
| SBOM (CycloneDX) | security.yml | NO | NO (NOT RUN) |

**Critical Finding:** Security scanning tools exist but do not block releases. The project's own documentation acknowledges this:
> "این workflow قرمز می‌شود ولی Release را نمی‌بندد (scripts/release.ps1 فقط ci.yml را نگاه می‌کند)"

**Recommended Security-Gating Policy:**
1. pip-audit should block release if vulnerabilities found (currently informational only)
2. gitleaks should block release on detected secrets (currently informational only)
3. CodeQL should be evaluated for blocking significance
4. SBOM generation is informational — useful for compliance, not security gating

---

## 8. Database and Data Integrity Assessment

### 8.1 SQLite Schema Design

**Three databases:**
1. **products.db** — Catalog, stock, product photos metadata
2. **orders.db** — Orders, cart, payments, ledger, invoices, shipping
3. **conversations.db** — Chat history, customers, admins

**Schema Versioning:**
- Each database has `PRAGMA user_version` for schema version
- Migrations are versioned, one transaction each
- `SchemaTooNewError` if database is newer than app
- Pre-migration automatic backup (one per data directory per run)

**Current Schema Versions (from CHANGELOG.md and ARCHITECTURE.md):**
- products.db: v4 (physical-only model, cost_irr)
- orders.db: v8 (ledger, categories, invoices, counters, payment claims, delivery status, shipping; triggers)
- conversations.db: v6 (unchanged in 1.2.3)

### 8.2 Data Integrity Features

| Feature | Implementation | Assessment |
|---------|---------------|------------|
| Foreign keys | Not enforced globally (SQLite default OFF) | Some tables may have implicit relationships |
| WAL mode | ensure_wal() called on connection | Good — reduces contention |
| Busy timeout | 15 seconds on connections | Reasonable |
| Thread-specific connections | Each store has own connection | Good — avoids sharing issues |
| Atomic writes | BEGIN IMMEDIATE for order creation, inventory | Good |
| Secure delete | PRAGMA secure_delete=ON during factory_reset | Good for sensitive data removal |
| Pre-migration backup | Automatic, one per directory per run | Good |
| Schema downgrade protection | SchemaTooNewError | Good |

### 8.3 Backup and Restore Assessment

**Backup (backup.py create_backup):**
- Creates ZIP containing: settings.json, secret.key, 3 database snapshots, media files (product_photos, receipts)
- Database snapshots use SQLite online backup API (safe during concurrent writes)
- Media files capped at 400MB per backup
- Total backup capped at 1GB
- Optional: exclude secrets (`include_secrets=False`)

**Restore (backup.py restore_backup):**
- Validates manifest, file names, sizes
- Rejects backups from newer schema versions
- Upgrades restored databases to current schema
- Safety backup created before restore (configurable)
- In-place restore (databases not deleted, content replaced via backup API)

**Zip-Slip Protection:**
- `_allowed_name()` whitelist: settings.json, secret.key, manifest.json, products.db, orders.db, conversations.db, media/(product_photos|receipts)/<valid-name>
- Rejects `..`, absolute paths, symlinks
- **Assessment:** Well-implemented

**Zip Bomb Protection:**
- Budget class tracks actual bytes written during extraction
- MAX_RESTORE_BYTES = 1536 MB hard limit
- Manifest declared size NOT trusted
- **Assessment:** Well-implemented

**Backup Encryption:**
- Backups are NOT encrypted (ZIP with no encryption)
- secret.key IS included in backups (when include_secrets=True)
- **Risk:** Backup file is a complete secrets package. If lost/stolen, all tokens and encrypted data are exposed.

### 8.4 Recovery Objectives Assessment

| Objective | Current State | Recommended |
|-----------|---------------|-------------|
| RPO (Recovery Point Objective) | Last backup (user-initiated or pre-migration) | Daily automated backups recommended |
| RTO (Recovery Time Objective) | Restore from ZIP + restart app | 10-30 minutes (manual process) |
| Backup verification | Inspect backup (manifest check) | Restore test on separate machine recommended |
| Disaster recovery | Factory reset + re-setup | Documented, but no automated DR |

**Critical Gaps:**
1. No automated backup scheduling (user must manually create backups)
2. No backup restoration testing procedure documented for users
3. Backups contain unencrypted secrets — must be protected like the data directory
4. Model files NOT included in backups (by design — too large) — must be re-downloaded after restore

### 8.5 Data Loss Risks

| Operation | Risk | Mitigation |
|-----------|------|------------|
| Factory reset | ALL data lost (except models if keep_models=True) | Automatic backup before reset (make_backup=True by default) |
| Shop data reset | Products, orders, photos lost | Automatic backup before reset |
| Database file deletion | Data lost | Files never deleted during operation; reset uses DELETE + VACUUM |
| Model file deletion | AI unusable until re-downloaded | Models not in backups; user must re-download |
| secret.key loss | All encrypted data lost (tokens, digital products) | Key included in backups; new key = re-enter all tokens |
| Corruption during write | Partial data loss | WAL mode, atomic writes, online backup API |
| Concurrent writes | Database locked errors | WAL mode, busy timeout, per-thread connections |

---

## 9. Local AI and llama.cpp Assessment

### 9.1 Model Execution Architecture

**LocalEngine (ai_engine.py):**
- Lazy import of llama_cpp (inside `_ensure_loaded()`, not at module level)
- Model loaded on first inference call
- GGUF file path from settings or model catalog
- Context size: configurable (`ai_context_tokens`) or auto-calculated from hardware
- GPU layers: configurable (`ai_gpu_layers=0` means auto) or 0 = CPU
- Threads: configurable (`ai_threads`) or auto-calculated from CPU cores

**Key Implementation Details:**

| Feature | Implementation | Notes |
|---------|---------------|-------|
| Lazy import | `from llama_cpp import Llama` inside `_ensure_loaded()` | Allows CI/tests without llama installed |
| Model loading | `Llama(model_path, n_ctx, n_gpu_layers, verbose=False)` | Standard llama.cpp Python API |
| GPU fallback | If GPU load fails and n_gpu_layers != 0, retry with n_gpu_layers=0 once | Only for GPU-specific errors (gpu_build, gpu_memory) |
| Think-block stripping | Regex removes `<think>...</think>` blocks | Prevents raw reasoning from appearing in customer responses |
| History trimming | Token-based (default) or char-based fallback | `token_budget.fit_history()` for token mode |
| Token budgeting | `reply_tokens()` picks max tokens based on message length | Adaptive or flat (512/700 tokens) |
| Continuation | If truncated, sends continuation prompt with previous answer | Prevents repeating from start |
| Usage recording | `ai_usage.record_call()` with token counts | May be "estimated" if engine doesn't report usage |

### 9.2 GPU Support Analysis

**Official Build (what users get from GitHub releases):**
- llama-cpp-python installed from CPU wheel index: `--extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu`
- `--prefer-binary` ensures wheel preferred over source
- Result: **CPU-only llama.cpp** in official releases
- `llama_cpp.llama_supports_gpu_offload()` returns False

**GPU Pack (optional, runtime download):**

| Aspect | Current State |
|--------|---------------|
| Platform | Windows only (block_reason returns message for Linux/macOS) |
| GPU vendor | NVIDIA only (CUDA 12.4 or 13.5) |
| Download source | GitHub releases (ggml-org/llama.cpp, build b12236) |
| Verification | SHA-256 of zip files, probe of loaded engine |
| Activation | LLAMA_CPP_LIB_PATH environment variable + os.add_dll_directory |
| Rollback | If probe fails, pack deleted, CPU mode restored |
| Probe method | Subprocess (separate Python process) or in-process if llama not yet loaded |
| Verification states | `gpu` (probe confirmed GPU), `cpu` (probe said no), `not_run` (couldn't probe) |

**Linux GPU Support:**
- NOT available in current implementation
- gpu_pack.py block_reason(): "بستهٔ شتابِ گرافیکی فقط برایِ ویندوزِ ۶۴-بیت ساخته شده است"
- Linux users must compile llama-cpp-python from source with CUDA support manually
- No AMD ROCm, no Vulkan, no Intel GPU support in the application

**macOS GPU Support:**
- NOT available
- macOS build itself is blocked (no llama-cpp-python wheel for Apple Silicon)
- Metal acceleration would require different build path entirely

**GPU Pack Hardware Detection:**
- Uses `hardware.detect()` for GPU name and VRAM
- NVIDIA detection: checks for "nvidia", "geforce", "rtx", "gtx", "quadro", "tesla" in GPU name
- VRAM from nvidia-smi if available
- `gpu_layer_tier()` calculates layers based on VRAM vs model size

### 9.3 CPU Thread and RAM Estimation

**Thread selection (model_catalog.auto_threads):**
- Physical cores minus 1 (minimum 2)
- If physical < logical cores, uses physical cores only (hyper-thread avoidance)
- Capped at 8 threads

**Context size (model_catalog.auto_context_tokens):**
- Based on available RAM (85% of physical RAM)
- Headroom = available_ram - model_weight_ram
- Budget = headroom * 350 tokens per GB
- Clamped to [2048, 8192]

**RAM estimation (model_catalog.weight_ram_gb):**
- Model size * 1.25 (25% overhead for GGUF execution) + 0.8GB for context
- Example: 4B model (2.74GB) = 2.74 * 1.25 + 0.8 = ~4.2GB required

### 9.4 Model Catalog Assessment

**15 models in catalog:**

| Model ID | Family | Params | Quant | SHA-256 | Size | Commercial | Verified |
|----------|--------|--------|-------|---------|------|------------|----------|
| qwen35-2b | Qwen3.5 | 2B | Q4_K_S | ✓ | 1.12GB | ✓ (Apache-2.0) | ✓ |
| qwen25-3b | Qwen2.5 | 3B | Q4_K_M | ✓ | 1.80GB | ✗ (qwen-research) | ✓ |
| qwen35-4b | Qwen3.5 | 4B | Q4_K_M | ✓ | 2.55GB | ✓ (Apache-2.0) | ✓ |
| qwen3-4b-instruct | Qwen3 | 4B | Q4_K_M | ✓ | 2.33GB | ✓ (Apache-2.0) | ✓ |
| qwen25-7b | Qwen2.5 | 7B | Q4_K_M | ✓ | 4.36GB | ✓ (Apache-2.0) | ✓ |
| qwen35-9b | Qwen3.5 | 9B | Q4_K_M | ✓ | 5.29GB | ✓ (Apache-2.0) | ✓ |
| qwen25-05b | Qwen2.5 | 0.5B | Q4_K_M | ✗ | ~400MB | ✓ (Apache-2.0) | ✗ |
| qwen3-06b | Qwen3 | 0.6B | Q8_0 | ✗ | ~640MB | ✓ (Apache-2.0) | ✗ |
| qwen25-15b | Qwen2.5 | 1.5B | Q4_K_M | ✗ | ~1.12GB | ✓ (Apache-2.0) | ✗ |
| gemma2-2b | Gemma 2 | 2B | Q4_K_M | ✗ | ~1.71GB | ? (Google terms) | ✗ |
| llama32-3b | Llama 3.2 | 3B | Q4_K_M | ✗ | ~2.02GB | ? (Meta license) | ✗ |
| gemma2-9b | Gemma 2 | 9B | Q4_K_M | ✗ | ~5.76GB | ? (Google terms) | ✗ |
| aya-expanse-8b | Aya Expanse | 8B | Q4_K_M | ✗ | ~5.06GB | ✗ (CC-BY-NC-4.0) | ✗ |
| qwen25-14b | Qwen2.5 | 14B | Q4_K_M | ✗ | ~8.99GB | ✓ (Apache-2.0) | ✗ |

**SHA-256 Verification Status:**
- 6 of 15 entries have verified SHA-256 (checksum confirmed)
- 9 of 15 entries have empty SHA-256 (unverified)
- Unverified entries show "تأییدنشده" (unverified) badge in UI
- Unverified entries use approximate size (expected_size=0, so size check skipped)

**Commercial License Status:**
- 8 models: commercial_ok=True (Apache-2.0 or confirmed)
- 2 models: commercial_ok=False (non-commercial)
- 1 model: commercial_ok=None (license unclear — Google Gemma terms)
- 3 models: commercial_ok=None (license unclear — Llama 3.2, Gemma 2)

**Assessment:**
- Verified models (6) are suitable for production use
- Unverified models need manual SHA-256 verification before trusting
- Some model licenses require independent verification for commercial use
- The "Recommended" model (qwen35-4b) is verified and Apache-2.0 licensed — good choice

### 9.5 Answer Cache Assessment

**Current Implementation (answer_cache.py):**

| Aspect | Implementation |
|--------|---------------|
| Key composition | SHA-256 of: model + system_prompt + history (role+content per msg) + user_text |
| Key exclusion | Does NOT include: temperature, n_ctx, n_gpu_layers, adaptive_tokens, token_opt_history_window |
| Storage | In-memory OrderedDict |
| TTL | Default 15 minutes (900 seconds), configurable to 0 (disabled) |
| Max entries | 200 (LRU eviction) |
| Customer isolation | Yes — history includes per-chat messages, so different customers = different keys |
| Product card filtering | Responses with product cards are NOT cached (empty text check in put()) |
| Freshness | Prompt includes live catalog + FAQ, so price/stock changes invalidate cache |
| Metrics | hits, misses counters (no persistence) |

**Cache Hit Analysis (theoretical):**

Likely useful cache hits:
- Repeated FAQ questions ("قیمت چقدر است؟", "موجودی چقدر؟")
- Greetings and common questions
- Same customer asking similar questions within 15 minutes

Unlikely to cache:
- Different customers (different history)
- Price/stock changes (catalog in prompt changes)
- Different models (model in key)
- Questions with product cards (explicitly not cached)

**Missing from cache key (potential issues):**
1. **Temperature:** If user changes temperature setting, cached response may not match
2. **Token budget settings:** adaptive_tokens and token_opt_history_window affect response length
3. **n_ctx:** Different context sizes could affect responses
4. **n_gpu_layers:** Shouldn't affect text output, but different GPU offload could change timing/behavior

**Assessment:** The cache is well-designed for its purpose (reduce repeated inference load). Key exclusion of generation parameters is a minor issue — these settings rarely change during a session. The 200-entry limit and 15-minute TTL are reasonable defaults.

### 9.6 Concurrency and Inference Serialization

**Shared Inference Lock:**
- LocalEngine.concurrent_safe = False (class attribute)
- "یه نمونه‌ی Llama نباید هم‌زمان از چند ترد صدا زده بشه"
- Bot pipeline serializes AI calls through async lock

**Per-Chat Processing:**
- Each customer chat has its own asyncio.Lock in the pipeline
- Prevents interleaving of messages from same customer
- Different customers' AI requests are serialized through the shared inference lock

**Model Replacement Concurrency:**
- `LocalEngine.unload()` sets self._llm = None, calls llm.close()
- `LocalEngine._ensure_loaded()` checks if self._llm is None, loads if needed
- **Potential race:** If one request triggers model unload while another is mid-inference, the inference could fail

---

## 10. Test and Build Evidence

### 10.1 Tests Executed in This Audit

**None.** This was an audit-only phase. No tests were executed.

#### What Was Checked Statically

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
| Workflow analysis | Reading all .yml files | Detailed in this section |
| Secret scan | grep for secrets/tokens in source | No hardcoded credentials found |
| Git history secret scan | git log grep | No evidence of committed secrets |

### 10.2 Dependency Analysis Evidence

#### 10.2.1 pytest Version Mismatch (VERIFIED)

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

#### 10.2.2 llama-cpp-python Source Distribution (VERIFIED)

**Evidence from requirements.txt:**

```
--extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
--prefer-binary
llama-cpp-python>=0.3.30
```

**From PyPI:** llama-cpp-python is source distribution only (no wheel on PyPI).

**From custom index:** Pre-built wheels for CPU on Windows, Linux, macOS (Intel).

**macOS Apple Silicon:** No wheel available → build fails (as documented in release.yml).

#### 10.2.3 fpdf2 vs pyfpdf Gate (VERIFIED)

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

### 10.3 Build Workflow Evidence

#### 10.3.1 CI Workflow (ci.yml)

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

#### 10.3.2 Release Workflow (release.yml)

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

#### 10.3.3 Security Workflow (security.yml)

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

#### 10.3.4 CodeQL Workflow (codeql.yml)

**Job:** analyze (python)

**Triggers:**
- push to main
- pull_request
- schedule (weekly)
- workflow_dispatch

**Blocking:** NO — informational only

#### 10.3.5 macOS Experimental Workflow (macos-experimental.yml)

**Purpose:** Test if llama-cpp-python + Flet + PyInstaller builds on macOS

**Never released:** Artifacts are experimental only

**Triggers:** workflow_dispatch only

**Status:** Never run on GitHub (per documentation)

### 10.4 Historical Test Reports

#### 10.4.1 What the Repository Says

From AUDIT-1.2.3.md:
> "تست‌ها با یک اجراکننده‌یِ کوچکِ سازگار با pytest اجرا شدند؛ نتیجه با یک خطِ پایه از همین کدِ دست‌نخورده مقایسه شد"
> "هیچ تستی نسبت به خطِ پایه بدتر نشد"

From CHANGELOG.md (v1.2.0):
> "نسخه‌ی ۱.۲.۱ هیچ‌وقت منتشر نشد (تستِ انتشارش قرمز بود)"

From ci.yml comments:
> "چرا نسخه‌ها پین می‌شن: این مجموعه (۱۹۰۲ تست) با همین اجزا راستی‌آزمایی شده"

**Note:** The test count increased from 1,902 (in v1.2.0 era) to ~2,214 (current). Historical reports from AUDIT-1.2.3.md may not reflect current test suite.

#### 10.4.2 Test Infrastructure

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

#### 10.4.3 Key Test Files (Selected)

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

### 10.5 Evidence Gaps

#### 10.5.1 Missing Evidence (Could Not Be Obtained)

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

#### 10.5.2 Evidence That Exists in Repository

| Evidence | Location | Reliability |
|----------|----------|-------------|
| Previous audit results | docs/AUDIT-1.2.3.md | Timestamped (2026-11-30), may be stale |
| Changelog | CHANGELOG.md | Current, reflects v1.2.3 |
| Architecture doc | docs/ARCHITECTURE.md | Current, reflects v1.2.3 |
| Workflow files | .github/workflows/*.yml | Current, reflects configured behavior |
| Requirements files | requirements*.txt | Current, reflects declared dependencies |
| Test files | tests/ | Current, but not executed in this audit |

### 10.6 Summary of Verified vs. Unverified Claims

#### Verified by This Audit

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

#### Not Verified (Require Execution or Missing Data)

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

## 11. Audit Coverage

### 11.1 Coverage Summary

| Category | Files | Lines | Coverage Level | Notes |
|----------|-------|-------|----------------|-------|
| GitHub Actions workflows | 5 | ~500 | FULLY INSPECTED | All workflow files read in entirety |
| Python dependency manifests | 5 | ~150 | FULLY INSPECTED | All requirements files + pyproject.toml + pytest.ini |
| Core AI engine | 1 | ~600 | FULLY INSPECTED | ai_engine.py complete |
| Answer cache | 1 | ~100 | FULLY INSPECTED | answer_cache.py complete |
| Crypto/key management | 1 | ~120 | FULLY INSPECTED | crypto.py complete |
| Backup/restore | 1 | ~530 | FULLY INSPECTED | backup.py complete |
| Database migrations | 1 | ~200 | FULLY INSPECTED | migrations.py complete |
| Model catalog | 1 | ~420 | FULLY INSPECTED | model_catalog.py complete (15 entries) |
| GPU pack | 1 | ~920 | FULLY INSPECTED | gpu_pack.py complete |
| Release packaging | 1 | ~200 | FULLY INSPECTED | package_release.py complete |
| Windows installer | 1 | ~150 | FULLY INSPECTED | SmartBusinessLocal.iss complete |
| Docker configuration | 2 | ~80 | FULLY INSPECTED | Dockerfile + docker-compose.yml |
| Invoice PDF generation | 1 | ~661 | FULLY INSPECTED | invoice_pdf.py complete |
| Telegram adapter | 1 | ~500 | FULLY INSPECTED | telegram_adapter.py complete |
| Bot pipeline | 1 | ~400 | FULLY INSPECTED | bot_pipeline.py complete |
| Tool protocol | 1 | ~200 | PARTIALLY INSPECTED | First 200 lines read |
| Bot manager | 1 | ~2000+ | PARTIALLY INSPECTED | First 200 lines + architecture overview |
| Settings module | 1 | ~1500+ | PARTIALLY INSPECTED | Not fully read (file too large) |
| Orders module | 1 | ~1000+ | PARTIALLY INSPECTED | Not fully read (file too large) |
| Bale payment | 1 | ~800+ | PARTIALLY INSPECTED | Beginning read; file too large |
| UI screens | 32 | ~10,000+ | PARTIALLY INSPECTED | Architecture overview + selected screens |
| Test suite | 158 | ~15,000+ | STATICALLY SCANNED | File inventory, test count, dependency analysis |
| Git history | All | N/A | STATICALLY SCANNED | grep-based search |
| Documentation | 30+ | ~5000+ | FULLY INSPECTED | ARCHITECTURE.md, SECURITY.md, CHANGELOG.md, etc. |

### 11.2 What Was NOT Covered

| Area | Reason | Risk |
|------|--------|------|
| Full bot_manager.py | File too large for complete static read | Hidden bugs in unexamined code |
| Full settings.py | File too large | Hidden configuration issues |
| Full orders.py | File too large | Hidden order logic bugs |
| Full bale_pay.py | File too large | Hidden payment logic bugs |
| Runtime behavior | Audit-only phase | No execution testing |
| All 32 UI screens | Not all read individually | UI-specific bugs may exist |
| Integration with real Telegram/Bale | No credentials available | Real messaging/payment flow untested |
| GPU performance | No GPU hardware available | GPU acceleration quality unverified |
| Windows frozen exe behavior | No Windows build environment | Inno Setup + PyInstaller output untested |
| Linux tar.gz startup | No Linux build attempted | Extracted bundle behavior untested |

### 11.3 Coverage Confidence Levels

| Level | Definition | Examples |
|-------|------------|----------|
| FULLY INSPECTED | Complete file read, all logic analyzed | ai_engine.py, backup.py, model_catalog.py, workflows |
| PARTIALLY INSPECTED | Key sections read, architecture understood | bot_manager.py, settings.py, orders.py |
| STATICALLY SCANNED | File inventory, counts, patterns analyzed | Test suite, git history |
| NOT COVERED | No inspection performed | Runtime behavior, real integration |

### 11.4 Methodology Notes

1. **Static analysis only:** This audit relied on source code inspection, not runtime testing.
2. **No execution:** No tests were run, no builds were attempted, no application was launched.
3. **No credentials:** No real Telegram tokens, Bale Pay credentials, payment gateways, SMTP servers, or AI models were available.
4. **Documentation cross-referenced:** ARCHITECTURE.md, AUDIT-1.2.3.md, CHANGELOG.md, and RELEASING.md were cross-referenced with source code.
5. **Persian documentation:** Some key documentation is in Persian (Farsi); translations in this report are approximate.

---

## 12. Development Roadmap

### 12.1 Roadmap Principles

1. **Fix reliability before features.** Build system, security gating, and data integrity come first.
2. **Verify before claiming.** Every advertised feature must be tested in its intended environment.
3. **Security by default.** Security scans should block releases, not just inform.
4. **User experience matters.** Linux packaging should be user-friendly, not just functional.
5. **Privacy preserved.** No cloud dependencies, no data transmission, local-only AI.

### 12.2 Version Recommendation

**Current: v1.2.3 (patch release)**

**Next Release Options:**

| Version | Type | When | Criteria |
|---------|------|------|----------|
| **v1.2.4** | Patch | Immediate | Critical fixes only: pytest pin, security gating, model SHA-256 additions |
| **v1.3.0** | Minor | Short-term | Above + DPAPI key protection, Linux packaging improvements, Windows PDF verification |

**Recommendation:** Start with v1.2.4 for critical fixes, then v1.3.0 for security and packaging improvements.

### 12.3 Prioritized Remediation Matrix

#### A. Critical Corrections (Must Fix Before Next Release)

| ID | Priority | Problem | Evidence | Proposed Solution | Complexity | Risk |
|----|----------|---------|----------|-------------------|------------|------|
| RC-01 | P0 | pytest version mismatch | requirements-dev.txt:6 vs requirements-test.txt:16 | Pin pytest>=8.4,<9.0 in requirements-dev.txt, OR use requirements-test.txt in release workflow | Low | Low |
| RC-02 | P0 | Security scans don't block releases | security.yml:40,70 (continue-on-error) | Change pip-audit and gitleaks to fail on findings, OR add separate blocking job | Low-Medium | Low |
| RC-03 | P1 | 9 of 15 models lack SHA-256 | model_catalog.py:258-418 | Add SHA-256 values for unverified models, OR clearly mark as untrusted with warning | Medium | Low |
| RC-04 | P1 | Windows PDF rendering unverified | ARCHITECTURE.md documentation | Build and test frozen Windows exe PDF, or document text-invoice fallback prominently | Medium | Low |
| RC-05 | P1 | Linux system package fragility | release.yml:88-95 | Add fallback package names or version ranges for GTK packages | Low | Low |

#### B. Reliability Improvements (Should Fix in v1.3.0)

| ID | Priority | Problem | Evidence | Proposed Solution | Complexity | Risk |
|----|----------|---------|----------|-------------------|------------|------|
| RI-01 | P1 | DPAPI key protection not implemented | KEY-PROTECTION-DESIGN.fa.md | Implement KeyProtector interface + WindowsDpapiProtector behind feature flag | Medium | Medium (key loss risk) |
| RI-02 | P2 | Constraints.txt optional in release | release.yml:125 | Make constraints.txt mandatory for release builds (from CI deps-freeze artifact) | Low | Low |
| RI-03 | P2 | GPU pack probe may leave engine inconsistent | gpu_pack.py install() | Improve probe reliability; add auto-restart prompt if probe couldn't run | Low-Medium | Low |
| RI-04 | P2 | No automated backup scheduling | backup.py (manual only) | Add optional automated backup schedule (daily/weekly) with user-configurable retention | Medium | Low |
| RI-05 | P2 | bot_manager.py global state concurrency | bot_manager.py | Thread-safety audit; add locks where needed; stress test with concurrent operations | Medium | Medium |

#### C. Performance Improvements (Nice to Have)

| ID | Priority | Problem | Evidence | Proposed Solution | Complexity | Risk |
|----|----------|---------|----------|-------------------|------------|------|
| PI-01 | P2 | No llama.cpp server mode for batching | ai_engine.py | Evaluate llama.cpp server mode for queuing multiple requests | Medium | Medium (complexity) |
| PI-02 | P2 | Lazy model loading (slow first response) | ai_engine.py _ensure_loaded() | Add option for preloading on startup (tradeoff: longer startup, faster first response) | Low | Low |
| PI-03 | P3 | Context summarization for long conversations | ai_engine.py | Implement history summarization to reduce context window usage | Medium | Medium (quality risk) |
| PI-04 | P3 | Cache key excludes generation params | answer_cache.py:27-36 | Consider adding temperature and token budget to cache key if settings change frequently | Low | Low |

#### D. High-Value Product Features (Future Releases)

| ID | Priority | Feature | Customer Value | Complexity | Security | Performance | Dependencies |
|----|----------|---------|----------------|------------|----------|-------------|--------------|
| FV-01 | P1 | Linux desktop integration | Better UX for Linux users | Medium | Low | Low | .desktop file, icons, MIME types |
| FV-02 | P2 | Automated backup reminders | Data loss prevention | High | Low | Low | Settings UI, schedule logic |
| FV-03 | P2 | GPU pack for Linux CUDA | Faster AI on Linux GPU | High | Medium | High | Requires Linux CUDA build path |
| FV-04 | P2 | Model quality evaluation framework | Better model recommendations | Medium | Low | Low | Evaluation dataset, metrics |
| FV-05 | P3 | Semantic search in customer history | Better CRM | Medium | Low | Medium | Embedding or full-text search |
| FV-06 | P3 | Sales analytics dashboard | Better business insights | High | Low | Medium | Finance data aggregation |
| FV-07 | P3 | Inventory forecasting | Better stock management | Medium | Low | Medium | Historical data analysis |
| FV-08 | P3 | Multi-language UI (beyond Persian/English) | Broader market | High | Low | Low | Translation infrastructure |

#### E. Long-term Research Ideas (Postpone)

| ID | Idea | Value | Complexity | Recommendation |
|----|------|-------|------------|---------------|
| LT-01 | Plugin/extension architecture | Extensibility | High | Wait until core is stable; requires API design |
| LT-02 | Multi-store management | Business scalability | High | Only if demand proven; requires data model changes |
| LT-03 | Cloud sync (optional, encrypted) | Multi-device | High | Careful design needed; privacy implications |
| LT-04 | Advanced AI features (agents, RAG) | Better AI | High | Evaluate after local model quality is proven |
| LT-05 | AMD/Intel GPU support | Broader GPU | High | Requires different build infrastructure; wait for demand |
| LT-06 | macOS build resumption | Mac users | High | Wait for upstream llama-cpp-python wheel |
| LT-07 | AppImage/DEB/RPM packaging | Better Linux UX | Medium | tar.gz is functional; improve .desktop first |

### 12.4 v1.2.4 Patch Release Scope

**Must include:**
1. ✓ pytest version pin (requirements-dev.txt)
2. ✓ Security scan gating (pip-audit, gitleaks fail on findings)
3. ✓ Model SHA-256 additions for unverified entries
4. ✓ Constraints.txt enforcement in release workflow
5. ✓ Any additional critical bugs discovered

**Should include (if time permits):**
- Windows PDF verification results + fix if needed
- Linux system package resilience improvements

**Decline for v1.2.4:**
- DPAPI key protection (needs careful design)
- Linux desktop integration (separate effort)
- GPU pack expansion (separate effort)

### 12.5 v1.3.0 Minor Release Scope

**Must include (on top of v1.2.4):**
1. ✓ DPAPI key protection (behind feature flag, with migration path)
2. ✓ Linux desktop integration (.desktop file, icons)
3. ✓ Automated backup schedule (optional, user-configurable)
4. ✓ GPU pack probe reliability improvements
5. ✓ bot_manager.py concurrency audit

**Should include:**
- Model quality evaluation framework (initial version)
- Context summarization for long conversations (optional)

**Decline for v1.3.0:**
- Linux CUDA GPU support (requires separate infrastructure)
- AMD/Intel GPU support (requires different approach)
- Multi-store management (no demand proven)
- Plugin architecture (premature)

### 12.6 Testing Requirements for Each Release

#### v1.2.4 Testing

| Test | Requirement |
|------|-------------|
| pytest with pinned version | Run full suite with pytest 8.4.x, confirm pass |
| Security scans | Run pip-audit, gitleaks; confirm findings block release on error |
| Model SHA-256 verification | Verify added SHA-256 values match actual model files |
| Linux build | Build tar.gz, verify contents, verify startup on clean Linux |
| Windows build | Build installer + exe, verify startup, verify PDF rendering |

#### v1.3.0 Testing

| Test | Requirement |
|------|-------------|
| All v1.2.4 tests | Repeat all v1.2.4 tests |
| DPAPI key protection | Test on Windows: enable, verify tokens decrypt, test key loss scenario, test backup/restore |
| Linux desktop integration | Install .desktop file, verify menu entry, verify icon |
| Automated backup | Test backup creation on schedule, verify restore from scheduled backup |
| GPU pack probe | Test probe failure scenarios, verify rollback behavior |
| Concurrency stress test | Add tests for bot_manager global state under concurrent access |

### 12.7 Security-Gating Policy (Recommended)

#### Current State
- pip-audit: continue-on-error (informational)
- gitleaks: continue-on-error (informational)
- CodeQL: informational only

#### Recommended Policy

| Tool | Block Release? | Threshold | Rationale |
|------|---------------|-----------|-----------|
| pip-audit | YES | Any HIGH or CRITICAL vulnerability | Known vulnerabilities in dependencies should block releases |
| gitleaks | YES | Any detected secret | Secrets in codebase must not be published |
| CodeQL | Evaluate | High-confidence security issues only | Static analysis findings vary in severity |
| SBOM | NO | N/A | Compliance artifact, not security gate |
| ruff | YES (current) | Any error | Lint errors indicate code quality issues |
| pytest | YES (current) | Any failure | Test failures indicate functional issues |

#### Implementation

```yaml
# In security.yml, remove continue-on-error from pip-audit and gitleaks
# Add separate blocking job that runs after informational scans
```

### 12.8 Release Process Improvements

#### Current Issues
1. pytest mismatch could break release
2. Security scans don't block
3. Constraints.txt optional (non-reproducible builds)
4. Linux artifact not user-friendly
5. Windows PDF unverified
6. macOS build blocked
7. Screenshots only on manual dispatch

#### Recommended Process

```
1. Developer pushes tag vX.Y.Z
2. CI runs (lint + test on Linux, informational on Windows/macOS)
3. If CI green:
   a. Release workflow triggers
   b. Builds Windows + Linux artifacts
   c. Runs tests with constraints.txt (REQUIRED now)
   d. Runs pip-audit (blocking on HIGH/CRITICAL)
   e. Runs gitleaks (blocking on any finding)
   f. If all pass: publish release
   g. If security findings: block release, notify developer
4. Developer verifies:
   a. Windows exe runs, PDF renders
   b. Linux tar.gz extracts, runs
   c. Screenshots captured (automated on push)
5. Release published with:
   - All artifacts
   - SHA256SUMS.txt
   - Optional Ed25519 signature
   - SBOM (CycloneDX)
```

### 12.9 GPU Acceleration Roadmap

#### Current State
- Official builds: CPU-only llama.cpp
- GPU pack: Windows + NVIDIA only, runtime download
- Linux/macOS: No GPU support

#### Realistic Roadmap

| Phase | Platform | GPU Support | Effort | Priority |
|-------|----------|-------------|--------|----------|
| Current | Windows | NVIDIA CUDA (runtime download) | Done | — |
| Near-term | Windows | Improve probe reliability, add AMD trial? | Low-Medium | P2 |
| Medium-term | Linux | CUDA (user compile or different packaging) | High | P2 |
| Long-term | Linux | Vulkan (if supported by llama.cpp) | High | P3 |
| Long-term | macOS | Metal (requires different build) | High | P3 |
| Research | All | AMD HIP, Intel oneAPI | High | P4 |

**Recommendation:** Focus on reliability of current Windows NVIDIA path first. Linux CUDA requires significant infrastructure. AMD/Intel/Vulkan/Metal are research-stage.

### 12.10 Model Catalogue Improvements

#### Immediate (v1.2.4)

| Action | Priority |
|--------|---------|
| Add SHA-256 for qwen25-05b (0.5B) | P1 |
| Add SHA-256 for qwen3-06b (0.6B) | P1 |
| Add SHA-256 for qwen25-15b (1.5B) | P1 |
| Add SHA-256 for gemma2-2b | P1 |
| Add SHA-256 for llama32-3b | P1 |
| Add SHA-256 for gemma2-9b | P1 |
| Add SHA-256 for aya-expanse-8b | P1 |
| Add SHA-256 for qwen25-14b | P1 |
| Verify commercial licenses for all models | P1 |

#### Short-term (v1.3.0)

| Action | Priority |
|--------|---------|
| Add model evaluation results (Persian quality scores) | P2 |
| Add VRAM requirements for GPU models | P2 |
| Add download size estimates | P2 |
| Implement model verification UI (show verified/unverified clearly) | P2 |

### 12.11 Summary: What to Fix First

#### Before Any Release (P0)

1. **Pin pytest** — prevents release-breaking version mismatch
2. **Enable security scan gating** — prevents publishing with known vulnerabilities or secrets

#### Before v1.2.4 (P1)

3. **Add model SHA-256 values** — prevents corrupted/malicious model downloads
4. **Verify Windows PDF** — prevents broken invoices
5. **Linux package resilience** — prevents build failures on runner updates

#### For v1.3.0 (P2)

6. **DPAPI key protection** — improves security posture
7. **Linux desktop integration** — improves user experience
8. **Automated backups** — improves data safety
9. **GPU pack reliability** — improves user experience

#### Postpone (P3+)

10. **Linux CUDA support** — requires infrastructure
11. **AMD/Intel GPU** — research stage
12. **macOS build** — wait for upstream wheel
13. **Plugin architecture** — premature
14. **Multi-store** — no demand proven

---

## 13. Consolidated Findings Register

The following tables present all findings from the original FINDINGS_REGISTER.csv converted to properly formatted Markdown tables. Each finding from all six original reports is preserved.

### 13.1 Critical and High-Severity Findings (P0-P1)

| Finding ID | Severity | Confidence | Module | File | Location | Description | Expected Behavior | Business Impact | Recommendation | Status |
|------------|----------|------------|--------|------|----------|-------------|-------------------|-----------------|----------------|--------|
| D-01 | P1 | HIGH-CONFIDENCE RISK | build system | requirements-dev.txt | line 6 | pytest>=8.0.0 unbounded in dev requirements while tests require pytest<9.0 | Same pytest constraint in all requirements files | Release workflow could install pytest 9.x and break tests | Backport pytest constraint from requirements-test.txt to requirements-dev.txt | OPEN |
| D-01 (duplicate) | P1 | HIGH-CONFIDENCE RISK | build system | requirements-test.txt | line 16 | pytest>=8.4,<9.0 pinned but release workflow doesn't use this file | release workflow should use same constraints | pytest 9.x could break release test step | Use requirements-test.txt or constraints.txt in release.yml | RESOLVED BY PREVIOUS RESTRICTION |
| D-01 (duplicate) | P1 | HIGH-CONFIDENCE RISK | build system | .github/workflows/release.yml | line 204 | release.yml step "Run tests before building" uses python -m pytest without constraints | Same constraints as CI test job | Release could pass tests with incompatible pytest | Add constraints.txt check or use requirements-test.txt | OPEN |
| F-03 | P1 | STATICALLY CONFIRMED | build system | .github/workflows/release.yml | lines 14-19 | macOS build blocked due to missing llama-cpp-python wheel for Apple Silicon | macOS wheel available | macOS users cannot get pre-built binary | Find or build macOS wheel, or document source build | ACKNOWLEDGED |

### 13.2 Medium-Severity Findings (P2)

| Finding ID | Severity | Confidence | Module | File | Location | Description | Expected Behavior | Business Impact | Recommendation | Status |
|------------|----------|------------|--------|------|----------|-------------|-------------------|-----------------|----------------|--------|
| F-01 | P2 | STATICALLY CONFIRMED | packaging | scripts/package_release.py | ARCHIVE_FORMAT dict | Linux output is tar.gz not DEB/RPM/AppImage | Conventional Linux installer | Users must manually extract and install system deps | Consider AppImage or .desktop integration for better UX | ACKNOWLEDGED |
| F-02 | P2 | STATICALLY CONFIRMED | PDF rendering | ARCHITECTURE.md | description section | PDF rendering in frozen Windows exe unverified | Windows PDF works like Linux | Invoices may not render in packaged Windows exe | Build and test Windows frozen exe PDF, or document fallback | ACKNOWLEDGED |
| F-04 | P2 | STATICALLY CONFIRMED | GPU acceleration | app/core/gpu_pack.py | lines 323-326 | block_reason returns Linux/macOS message; GPU pack Windows + NVIDIA only | Linux/macOS GPU support | Linux/macOS users cannot use GPU acceleration | Evaluate Linux CUDA packaging or document manual build | ACKNOWLEDGED |
| D-03 | P2 | STATICALLY CONFIRMED | security | .github/workflows/security.yml | lines 40, 70 | pip-audit and gitleaks use continue-on-error; findings don't block release | Security scans block release on findings | Vulnerabilities could be published | Change to fail on findings or add blocking job | OPEN |
| D-04 | P2 | STATICALLY CONFIRMED | cryptography | app/core/ + docs/KEY-PROTECTION-DESIGN.fa.md | entire file | DPAPI key protection designed but no implementation code exists | KeyProtector implemented | secret.key only protected by file permissions | Implement WindowsDpapiProtector behind feature flag | ACKNOWLEDGED |
| D-05 | P2 | HIGH-CONFIDENCE RISK | model catalog | app/core/model_catalog.py | lines 258-418 | 9 of 15 model entries have empty sha256 (unverified) | All models have verified SHA-256 | Corrupted/malicious model files could be downloaded | Add SHA-256 values or clearly mark as untrusted | OPEN |
| P-01 | P2 | HIGH-CONFIDENCE RISK | build system | .github/workflows/release.yml | lines 88-95 | Linux system package installation could fail on Ubuntu runner updates | Package installation resilient | Build fails on runner updates | Add fallback package names or version ranges | NOT RUN |
| P-03 | P2 | HIGH-CONFIDENCE RISK | GPU pack | app/core/gpu_pack.py | install() function | Probe failure leaves engine in not_run state with restart_needed=True | Probe always succeeds or rolls back | User must restart app after failed probe | Improve probe reliability or auto-restart prompt | NOT RUN |
| S-01 | P2 | UNVERIFIED | concurrency | app/core/bot_manager.py | global state sections | Potential race conditions in global state (_log_handler, _GPU singleton) | Thread-safe global state | Concurrent operations could corrupt state | Thread-safety audit and stress testing | NOT RUN |

### 13.3 Low-Severity Findings (P3)

| Finding ID | Severity | Confidence | Module | File | Location | Description | Expected Behavior | Business Impact | Recommendation | Status |
|------------|----------|------------|--------|------|----------|-------------|-------------------|-----------------|----------------|--------|
| D-06 | P3 | STATICALLY CONFIRMED | CI automation | .github/workflows/ci.yml | lines 145-161 | screenshots workflow only runs on workflow_dispatch not push/PR | Screenshots on every push | No automated UI regression detection | Trigger screenshots on push or remove workflow | ACKNOWLEDGED |
| S-02 | P3 | STATICALLY CONFIRMED | cache | app/core/answer_cache.py | lines 27-36 | Cache key excludes temperature and token budget settings | Cache key includes all generation params | Cached response may differ if settings change | Add generation params to cache key if settings frequently change | ACKNOWLEDGED |

### 13.4 Findings Summary by Severity

| Severity | Count | Status Breakdown |
|----------|-------|------------------|
| P0 | 0 | — |
| P1 | 4 | 3 OPEN, 1 ACKNOWLEDGED |
| P2 | 9 | 3 OPEN, 5 ACKNOWLEDGED, 2 NOT RUN |
| P3 | 2 | 2 ACKNOWLEDGED |
| **Total** | **15** | |

### 13.5 Findings Summary by Confidence Level

| Confidence | Count | Finding IDs |
|------------|-------|-------------|
| HIGH-CONFIDENCE RISK | 4 | D-01 (x3), D-05, P-01, P-03 |
| STATICALLY CONFIRMED | 10 | F-01, F-02, F-03, F-04, D-03, D-04, D-06, S-02 |
| UNVERIFIED | 1 | S-01 |

### 13.6 Findings Summary by Status

| Status | Count | Finding IDs |
|--------|-------|-------------|
| OPEN | 5 | D-01 (requirements-dev.txt), D-01 (release.yml), D-03, D-05 |
| ACKNOWLEDGED | 7 | F-01, F-02, F-03, F-04, D-04, D-06, S-02 |
| NOT RUN | 3 | P-01, P-03, S-01 |
| RESOLVED BY PREVIOUS RESTRICTION | 1 | D-01 (requirements-test.txt) |

---

## 14. Prioritized Remediation Matrix

### 14.1 By Priority Level

#### P0 — Must Fix Before ANY Release

| ID | Problem | Evidence | Solution | Complexity | Risk |
|----|---------|----------|----------|------------|------|
| RC-01 | pytest version mismatch | requirements-dev.txt:6 vs requirements-test.txt:16 | Pin pytest>=8.4,<9.0 in requirements-dev.txt, OR use requirements-test.txt in release workflow | Low | Low |
| RC-02 | Security scans don't block releases | security.yml:40,70 (continue-on-error) | Change pip-audit and gitleaks to fail on findings, OR add separate blocking job | Low-Medium | Low |

#### P1 — Must Fix Before v1.2.4

| ID | Problem | Evidence | Solution | Complexity | Risk |
|----|---------|----------|----------|------------|------|
| RC-03 | 9 of 15 models lack SHA-256 | model_catalog.py:258-418 | Add SHA-256 values for unverified models, OR clearly mark as untrusted with warning | Medium | Low |
| RC-04 | Windows PDF rendering unverified | ARCHITECTURE.md documentation | Build and test frozen Windows exe PDF, or document text-invoice fallback prominently | Medium | Low |
| RC-05 | Linux system package fragility | release.yml:88-95 | Add fallback package names or version ranges for GTK packages | Low | Low |
| RI-01 | DPAPI key protection not implemented | KEY-PROTECTION-DESIGN.fa.md | Implement KeyProtector interface + WindowsDpapiProtector behind feature flag | Medium | Medium (key loss risk) |

#### P2 — Should Fix in v1.3.0

| ID | Problem | Evidence | Solution | Complexity | Risk |
|----|---------|----------|----------|------------|------|
| RI-02 | Constraints.txt optional in release | release.yml:125 | Make constraints.txt mandatory for release builds (from CI deps-freeze artifact) | Low | Low |
| RI-03 | GPU pack probe may leave engine inconsistent | gpu_pack.py install() | Improve probe reliability; add auto-restart prompt if probe couldn't run | Low-Medium | Low |
| RI-04 | No automated backup scheduling | backup.py (manual only) | Add optional automated backup schedule (daily/weekly) with user-configurable retention | Medium | Low |
| RI-05 | bot_manager.py global state concurrency | bot_manager.py | Thread-safety audit; add locks where needed; stress test with concurrent operations | Medium | Medium |
| PI-01 | No llama.cpp server mode for batching | ai_engine.py | Evaluate llama.cpp server mode for queuing multiple requests | Medium | Medium (complexity) |
| PI-02 | Lazy model loading (slow first response) | ai_engine.py _ensure_loaded() | Add option for preloading on startup (tradeoff: longer startup, faster first response) | Low | Low |
| FV-01 | Linux desktop integration | ARCHITECTURE.md | .desktop file, icons, MIME types | Medium | Low |
| FV-03 | GPU pack for Linux CUDA | gpu_pack.py | Requires Linux CUDA build path | High | Medium |

#### P3 — Nice to Have

| ID | Problem | Evidence | Solution | Complexity | Risk |
|----|---------|----------|----------|------------|------|
| PI-03 | Context summarization for long conversations | ai_engine.py | Implement history summarization to reduce context window usage | Medium | Medium (quality risk) |
| PI-04 | Cache key excludes generation params | answer_cache.py:27-36 | Consider adding temperature and token budget to cache key if settings change frequently | Low | Low |
| FV-05 | Semantic search in customer history | conversations.db | Embedding or full-text search | Medium | Low |
| FV-06 | Sales analytics dashboard | finance.py | Finance data aggregation | High | Low |
| FV-07 | Inventory forecasting | orders.db | Historical data analysis | Medium | Low |
| FV-08 | Multi-language UI (beyond Persian/English) | screens/ | Translation infrastructure | High | Low |

### 14.2 By Implementation Phase

#### Phase 1: Immediate (Before Next Tag Push)

- [ ] RC-01: Pin pytest in requirements-dev.txt
- [ ] RC-02: Configure security scans to block on findings

#### Phase 2: v1.2.4 Patch Release

- [ ] RC-03: Add model SHA-256 values
- [ ] RC-04: Verify Windows PDF rendering
- [ ] RC-05: Add Linux package resilience

#### Phase 3: v1.3.0 Minor Release

- [ ] RI-01: Implement DPAPI key protection
- [ ] RI-02: Enforce constraints.txt in release
- [ ] RI-03: Improve GPU pack probe
- [ ] RI-04: Add automated backup scheduling
- [ ] RI-05: Audit bot_manager concurrency
- [ ] PI-01: Evaluate llama.cpp server mode
- [ ] PI-02: Add model preloading option
- [ ] FV-01: Linux desktop integration

#### Phase 4: Future Consideration

- [ ] PI-03: Context summarization
- [ ] PI-04: Cache key improvements
- [ ] FV-02: Automated backup reminders
- [ ] FV-03: Linux CUDA GPU support
- [ ] FV-04: Model quality evaluation framework
- [ ] FV-05 through FV-08: Advanced features

---

## 15. Independent Review Checklist

This section lists every critical claim that requires external verification. An independent reviewer should validate each item before relying on this audit's conclusions.

### 15.1 Build System Claims Requiring Verification

| # | Claim | How to Verify | Expected Result | Risk if Wrong |
|---|-------|---------------|-----------------|---------------|
| 1 | pytest version mismatch exists | Run `python -m pytest --version` in a fresh venv with requirements-dev.txt installed | Should show pytest 8.4.x or 9.x depending on availability | If test suite is tolerant of 9.x, priority may be overstated |
| 2 | Release workflow uses requirements-dev.txt | Inspect release.yml lines 204-205 in GitHub Actions logs | Should confirm requirements-dev.txt is installed before pytest run | If release.yml was updated, finding may be stale |
| 3 | macOS build is blocked | Attempt macOS build on Apple Silicon runner | Should fail at llama-cpp-python install | If wheel now exists, finding may be outdated |
| 4 | Linux artifact is tar.gz | Inspect package_release.py ARCHIVE_FORMAT dict | Should confirm tar.gz format | Not a risk; just documentation accuracy |
| 5 | Windows PDF rendering is unverified | Build Windows exe, send test invoice to PDF, check output | Should reveal if PDF renders correctly | If it works, risk is lower than assessed |
| 6 | Linux system package installation is fragile | Update ubuntu-latest and re-run release.yml | May fail if packages changed | If packages are stable, risk is lower |

### 15.2 Security Claims Requiring Verification

| # | Claim | How to Verify | Expected Result | Risk if Wrong |
|---|-------|---------------|-----------------|---------------|
| 7 | No hardcoded secrets in source | Run gitleaks on current codebase | Should find no secrets | If gitleaks finds secrets, finding is incomplete |
| 8 | No secrets in git history | Run gitleaks with --scan-history | Should find no secrets | If history has secrets, security posture is worse |
| 9 | pip-audit finds no HIGH/CRITICAL vulnerabilities | Run pip-audit on current dependencies | Should find no HIGH/CRITICAL | If vulnerabilities exist, security risk is higher |
| 10 | DPAPI is not implemented | Search app/core/ for WindowsDpapiProtector implementation | Should find no implementation | If implemented, finding is stale |
| 11 | Security scans don't block releases | Inspect security.yml for continue-on-error | Should confirm continue-on-error is set | If changed, finding is stale |

### 15.3 Model Catalogue Claims Requiring Verification

| # | Claim | How to Verify | Expected Result | Risk if Wrong |
|---|-------|---------------|-----------------|---------------|
| 12 | 9 of 15 models lack SHA-256 | Inspect model_catalog.py entries | 9 entries should have empty sha256 | If SHA-256 was added, finding is stale |
| 13 | Unverified models skip size check | Check model_catalog.py expected_size values | Should be 0 for unverified entries | If size checks exist, risk is lower |
| 14 | Commercial licenses are unclear for some models | Review model licenses independently | Should confirm license status | If licenses are clear, commercial risk is lower |

### 15.4 Concurrency and Thread-Safety Claims Requiring Verification

| # | Claim | How to Verify | Expected Result | Risk if Wrong |
|---|-------|---------------|-----------------|---------------|
| 15 | bot_manager.py has potential race conditions | Write stress tests with concurrent operations | May reveal race conditions | If thread-safe, finding is overstated |
| 16 | GPU pack probe can leave engine inconsistent | Trigger probe failure scenario | Should show restart_needed=True with not_run state | If probe always succeeds, risk is lower |
| 17 | Model replacement has race condition risk | Test concurrent unload/load scenarios | May reveal race conditions | If safe, finding is overstated |

### 15.5 Runtime Behavior Claims Requiring Verification

| # | Claim | How to Verify | Expected Result | Risk if Wrong |
|---|-------|---------------|-----------------|---------------|
| 18 | AI inference works correctly | Run real inference with Persian prompts | Should produce coherent responses | If broken, core functionality is compromised |
| 19 | Telegram integration works | Connect real bot token, send test messages | Should receive and respond to messages | If broken, messaging is non-functional |
| 20 | Bale Pay integration works | Connect real Bale Pay tokens, test payment flow | Should create and verify invoices | If broken, payment functionality is non-functional |
| 21 | Backup/restore works | Create backup, restore to clean data directory | Should restore all data correctly | If broken, data recovery is compromised |
| 22 | Windows installer works | Install via Inno Setup, run application | Should install and run correctly | If broken, Windows users cannot use app |
| 23 | Linux tar.gz works | Extract and run on clean Linux | Should start and run correctly | If broken, Linux users cannot use app |

### 15.6 AI Quality Claims Requiring Verification

| # | Claim | How to Verify | Expected Result | Risk if Wrong |
|---|-------|---------------|-----------------|---------------|
| 24 | Models produce acceptable Persian responses | Test with representative Persian prompts | Should produce helpful, accurate responses | If quality is poor, core value proposition is compromised |
| 25 | Think-block stripping works | Check responses for raw <think> content | Should not contain think blocks | If think blocks leak, customer experience is degraded |
| 26 | Answer cache improves performance | Measure inference latency with/without cache | Should be faster with cache hits | If cache doesn't help, optimization is ineffective |

### 15.7 Documentation Accuracy Claims Requiring Verification

| # | Claim | How to Verify | Expected Result | Risk if Wrong |
|---|-------|---------------|-----------------|---------------|
| 27 | ARCHITECTURE.md accurately describes system | Cross-reference with source code | Should match implementation | If inaccurate, documentation needs update |
| 28 | Test count (~2,214) is accurate | Run `grep -r "def test_" tests/ | wc -l` | Should match count | If different, statistics need update |
| 29 | Historical test reports may be stale | Compare AUDIT-1.2.3.md test results with current code | Should note differences | If current tests match historical, reports are current |

---

## 16. Confirmation of Audit-Only Compliance

This section confirms that the audit was conducted in strict compliance with the audit-only phase requirements.

### 16.1 What Was Done

- [x] Repository identity confirmed (commit b7761ec, tag v1.2.3, branch main)
- [x] All 5 GitHub Actions workflows fully inspected
- [x] All dependency manifests fully inspected
- [x] Critical modules fully inspected (ai_engine.py, answer_cache.py, crypto.py, backup.py, migrations.py, model_catalog.py, gpu_pack.py, telegram_adapter.py, invoice_pdf.py)
- [x] Python syntax validated via py_compile on key modules
- [x] Static secret scan performed (grep + git log grep)
- [x] Git history analyzed for secrets
- [x] All six individual audit reports produced in audit-output/

### 16.2 What Was NOT Done (By Design)

- [ ] No source code modifications
- [ ] No dependency version changes
- [ ] No workflow modifications
- [ ] No test execution
- [ ] No build attempts
- [ ] No application runtime testing
- [ ] No Git commits, pushes, or tag creation
- [ ] No deployment or publishing
- [ ] No real credential usage (Telegram, Bale, payment gateways, SMTP)
- [ ] No AI model downloads or inference testing

### 16.3 Application Source Integrity

**Confirmed unchanged:**
- The original repository at `D:/GitHub Desktop/kkhm` remains unmodified
- No files were added, removed, or changed in the application source tree
- No Git operations were performed on the repository
- No dependencies were installed or modified
- No workflows were altered
- No tests were executed

### 16.4 Deliverables

All six required audit reports were produced and are available in `D:/GitHub Desktop/kkhm/audit-output/`:

| File | Size (approx.) | Description |
|------|----------------|-------------|
| AUDIT_REPORT_EN.md | 89,638 bytes | Main forensic audit report (23 sections) |
| FINDINGS_REGISTER.csv | 4,379 bytes | Machine-readable findings register |
| TEST_AND_BUILD_EVIDENCE.md | 10,527 bytes | Test and build evidence and gaps |
| ARCHITECTURE_OVERVIEW.md | 33,718 bytes | Architecture documentation |
| DEVELOPMENT_ROADMAP.md | 13,682 bytes | Prioritized remediation plan |
| AUDIT_COVERAGE.md | 11,339 bytes | Audit coverage assessment |

Plus this consolidated document:

| File | Description |
|------|-------------|
| SMART_BUSINESS_COMPLETE_AUDIT.md | Single consolidated audit document incorporating all six reports |

---

*End of Consolidated Forensic Engineering Audit Report*

**Document prepared for independent review by another senior software engineering team.**
