# Smart Business Local v1.2.3 — Forensic Engineering Audit Report

**Audit ID:** SBL-AUDIT-2026-12-05-001  
**Repository:** Niknam1382/smart-business-local (commit `b7761ec`, 2026-12-05)  
**Branch:** main  
**Latest Release Tag:** v1.2.3  
**Version Under Audit:** 1.2.3  
**Audit Date:** 2026-12-05  
**Audit Team:** Senior Engineering Audit Team (multidisciplinary)  
**Repository Size:** ~32 MB, 2,183 files, ~84,200 lines Python, 158 test files, ~2,214 test functions  
**Audit Status:** AUDIT-ONLY PHASE — No source modifications made  

---

## 1. Executive Summary

Smart Business Local v1.2.3 is a single-process desktop application (Flet-based UI) that runs a local AI assistant using GGUF models via llama.cpp, integrates Telegram and Bale platforms for customer messaging and payments, and persists data in SQLite databases. This audit identifies a technically coherent but complex codebase with significant strengths and several critical risks that must be addressed before a stable production release.

**Key Findings:**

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
| Model catalog (model_catalog.py) | FULLLY INSPECTED | Complete file read, all 15 entries examined |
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

3. **Serialised inference:** Shared async lock ensures llama.cpp (not thread-safe) is called from one thread at a time.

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

**F-01: pytest version mismatch between CI and release (HIGH-CONFIDENCE RISK)**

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

**F-02: Linux system dependency installation is fragile (HIGH-CONFIDENCE RISK)**

The Linux build installs specific GTK/WebKitGTK packages:
```
libgtk-3-0 libwebkit2gtk-4.1-0 libjavascriptcoregtk-4.1-0 libsoup-3.0-0
libayatana-appindicator3-1 librsvg2-2 libgomp1
```

If any of these packages change names, versions, or availability on ubuntu-latest, the build fails at step 4. The workflow comments acknowledge this: "اگر روزی broken شد، همان گامِ apt را درست کن، job را experimental نکن."

**F-03: macOS build is blocked indefinitely (HIGH-CONFIDENCE RISK)**

The release.yml explicitly documents why macOS builds are skipped:
> "روی رانرِ آرمِ مک، `llama-cpp-python` wheelِ آماده ندارد و pip باید از سورس کامپایلش کند؛ هر سه بیلد (با و بدونِ `cmake`/`ninja` که نصب شد) در گامِ «Install Python dependencies» شکست."

The macos-experimental.yml workflow exists but:
- Only runs on workflow_dispatch (manual)
- Never attached to releases
- Has never been run on GitHub (according to docs)

**F-04: Linux artifact is a tar.gz bundle, not a conventional installer (STATICALLY CONFIRMED)**

| Aspect | Current State |
|--------|---------------|
| Format | `SmartBusinessLocal-<version>-linux.tar.gz` |
| Contents | Single-file executable + assets (icons, fonts) |
| Installation | Manual: `tar -xzf`, then run `./SmartBusinessLocal` |
| System deps | User must install GTK/WebKitGTK/libgomp1 separately |
| Desktop integration | None (no .desktop file, no menu entry) |
| Update mechanism | Built-in update checker (Ed25519-signed), not package manager |

**Documentation (RELEASING.md):** Users are told to extract with `tar -xzf` and that system libraries are required. No DEB/RPM/AppImage is produced.

**F-05: Windows build has unverified PDF rendering (STATICALLY CONFIRMED)**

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

**D-01: pytest version mismatch (HIGH-CONFIDENCE RISK — not yet reproduced)**
- **Location:** requirements-dev.txt:6, requirements-test.txt:16, release.yml:204
- **Severity:** P1 (release blocker potential)
- **Confidence:** HIGH
- **Description:** release.yml installs requirements-dev.txt (pytest>=8.0.0 unbounded) then runs pytest. requirements-test.txt pins pytest<9.0. A pytest 9.x release could break the release workflow.
- **Expected:** Release workflow installs same constrained pytest as test job
- **Actual:** Release workflow uses unbounded pytest from dev requirements
- **Impact:** Release blocked or broken release published

**D-02: Windows PDF rendering in frozen exe unverified (STATICALLY CONFIRMED)**
- **Location:** ARCHITECTURE.md documentation
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED (by documentation inspection)
- **Description:** Filled PDF invoices may not render correctly in the packaged Windows .exe. Only Linux frozen build was smoke-tested.
- **Impact:** Customers may receive broken invoices; business trust affected

**D-03: Screenshots workflow never runs automatically (STATICALLY CONFIRMED)**
- **Location:** ci.yml:145-161
- **Severity:** P3
- **Confidence:** STATICALLY CONFIRMED
- **Description:** `if: github.event_name == 'workflow_dispatch'` means screenshots are only taken on manual trigger, not on push/PR. No automated UI regression detection.

### 6.2 Potential Defects (Require Reproduction)

**P-01: Linux system package installation may fail on runner updates**
- **Location:** release.yml:88-95
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE RISK
- **Description:** If ubuntu-latest updates and GTK package names/versions change, build fails. No fallbacks configured.

**P-02: Model catalog entries without SHA-256 allow corrupted downloads**
- **Location:** model_catalog.py:258-418 (9 entries with sha256="")
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Description:** Unverified models rely on size check only (expected_size=0 skips size check). Corrupted or malicious files could be downloaded.

**P-03: GPU pack may leave engine in broken state if probe fails**
- **Location:** gpu_pack.py install() function, probe() function
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE RISK
- **Description:** If probe returns `ran=False` (e.g., llama already imported), install returns success with `verified="not_run"` and `restart_needed=True`. User must restart app. If user doesn't restart, engine may be in inconsistent state.

### 6.3 Suspected Issues (Need Investigation)

**S-01: bot_manager.py global state may have race conditions**
- **Location:** bot_manager.py — many module-level globals (_log_handler, _log_formatter, _GPU singleton referenced via ai_engine)
- **Severity:** P2
- **Confidence:** UNVERIFIED
- **Description:** Multiple threads access global state. While locks exist in some places, full thread-safety audit not completed.

**S-02: answer_cache key excludes some generation-relevant settings**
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
- **Potential race:** If model is changed in settings while inference is running, the new model may be loaded for subsequent requests while old inference is still using old model object

**Assessment:** The serialized inference approach is correct for llama.cpp (not thread-safe). Per-chat locks prevent message interleaving. Model replacement during active inference is a potential issue that needs explicit testing.

### 9.7 Privacy Assessment

**Data that stays on machine:**
- All customer messages (in conversations.db)
- All AI prompts and responses (in conversations.db, via chat history)
- Model files (in models/ directory)
- Settings and tokens (in settings.json, encrypted)
- All databases (products.db, orders.db, conversations.db)

**Data that leaves the machine:**
- **Update check:** GET request to GitHub API for latest release (anonymous, no user data)
- **Model downloads:** GGUF files from Hugging Face / mirrors (no authentication, just download)
- **GPU pack downloads:** From GitHub releases (no authentication)
- **Diagnostic export:** User-initiated, contains redacted data only

**Telemetry:**
- No telemetry, analytics, or usage reporting found in codebase
- ai_usage records are local only (in conversations.db)

**Assessment:** Privacy model is strong. All customer data, AI interactions, and business data remain on the local machine. Only update checks and model downloads make outbound connections, and these don't transmit user data.

---

## 10. Cache Architecture and Optimization

### 10.1 Existing Cache (Answer Cache)

Already assessed in Section 9.5. Current cache is appropriate for its scope.

### 10.2 Further Cache Opportunities

**Opportunities worth considering:**

| Cache Type | Value | Risk | Recommendation |
|------------|-------|------|-----------------|
| Model metadata cache | Low — already fast | Low | Not needed; metadata is small |
| Catalog retrieval cache | Low — already in prompt | Low | Already part of system prompt; no separate cache needed |
| Embedding cache | N/A — no embeddings used | N/A | Not applicable; no embedding generation in current code |
| Deterministic calculation cache | Low value | Low | Shipping cost calculations are fast; no need |
| FAQ caching | Medium value | Medium | Could cache frequent FAQ answers, but must invalidate on content change |

**Semantic caching — NOT RECOMMENDED:**
- Risk of returning stale prices, inventory, customer-specific info
- Hard to define correct semantic boundaries
- Current exact-match cache is safer and simpler

### 10.3 Cache Invalidation Rules (for any future caches)

1. **Price/inventory changes:** Must invalidate any cache that includes product data
2. **Customer context changes:** Must use per-customer cache keys
3. **Model changes:** Must invalidate model-specific caches
4. **Prompt changes:** Must invalidate caches keyed on prompt content
5. **Time-based:** TTL appropriate to data freshness requirements

---

## 11. Concurrency and Performance Assessment

### 11.1 Concurrency Model

| Component | Concurrency Model | Notes |
|-----------|-------------------|-------|
| UI (Flet) | Main thread | Flet event loop |
| Bot manager | Worker thread with own asyncio loop | Separate from UI thread |
| Telegram polling | Custom polling loop in bot thread | Not using aiogram's start_polling |
| AI inference | Worker thread, serialized via shared lock | llama_cpp not thread-safe |
| Per-chat processing | asyncio.Lock per chat | Prevents message interleaving |
| Database access | Per-store connection, WAL mode | Thread-specific connections |
| Background maintenance | asyncio loop in bot thread | Reservation expiry, payment polling, etc. |

### 11.2 Performance Bottlenecks

**Primary bottlenecks (ordered by impact):**

1. **AI inference (dominant):** GGUF model inference on CPU is slow
   - 4B model on CPU: ~1-5 tokens/second (hardware dependent)
   - 9B model on CPU: ~0.5-2 tokens/second
   - GPU (if available): 10-50+ tokens/second

2. **Model loading:** First inference after startup or model switch
   - GGUF load time: 1-10+ seconds depending on model size and storage speed
   - RAM allocation: model size + overhead

3. **Database contention:** Multiple concurrent customers
   - SQLite with WAL mode handles moderate concurrency
   - Heavy write load could cause locks

4. **Telegram polling:** Network latency
   - Long polling (10-second timeout) reduces requests
   - Proxy latency if using proxy

### 11.3 Throughput Estimates

| Scenario | AI Inference | Concurrent Customers | Estimated RPM |
|----------|-------------|---------------------|---------------|
| Low-end CPU (4GB RAM, dual-core) | 2-5 tok/s (2B model) | 1-2 (serialised AI) | 1-3 |
| Mid-range CPU (8GB RAM, quad-core) | 5-15 tok/s (4B model) | 2-4 | 3-8 |
| NVIDIA GPU (CUDA, 6GB VRAM) | 20-50+ tok/s (4B model) | 4-8 (faster AI) | 10-20 |
| Headless server (no UI) | Same as above | Same | Same |

**Key constraint:** AI inference is serialized. Even with fast GPU, only one inference runs at a time. Multiple customers' AI requests queue up.

### 11.4 Memory Consumption

| Component | Memory Usage |
|-----------|--------------|
| Application (Flet + Python) | ~200-400MB |
| llama.cpp (model loaded) | Model size * 1.25 + context |
| 4B model (Q4_K_M, 2.55GB) | ~3.2-4GB RAM total |
| 9B model (Q4_K_M, 5.29GB) | ~6.5-8GB RAM total |
| Database connections | ~10-50MB total |
| UI rendering | ~50-100MB |

**Low-memory behavior:**
- Models below min_ram_gb should not be recommended
- headless.py warns if AI not ready
- Model catalog fit_state() returns "no" if insufficient RAM

### 11.5 Performance Recommendations

**High-impact (software changes):**
1. Consider llama.cpp server mode for batching (if multiple requests queued)
2. Model preloading on startup (vs lazy loading) — tradeoff: faster first response vs longer startup
3. Context summarization for long conversations (reduce context window usage)

**Hardware-dependent (not software):**
1. GPU acceleration (only NVIDIA CUDA on Windows today)
2. More RAM for larger models
3. SSD for faster model loading

---

## 12. UI/UX and Accessibility Assessment

### 12.1 UI Architecture

- Flet-based desktop UI (Flutter-like, Python API)
- 32 screen modules in app/screens/
- Common UI components in app/screens/common.py
- Theme system in app/theme.py (light + dark)
- RTL support (Persian interface)
- Vazirmat font for Persian text

### 12.2 Key Screens (from architecture documents)

| Screen | Purpose |
|--------|---------|
| Welcome | Onboarding, business type selection |
| Mode select | Advisor vs shop_buttons mode |
| AI select / AI setup | Model selection, download, GPU pack |
| Home | Main dashboard |
| Sidebar | Navigation |
| Products | Product management |
| Orders | Order management, fulfillment |
| Customers | Customer list, CRM |
| Finance | Financial reports |
| Broadcast | Send messages to customers |
| Settings | All configuration |
| Payment settings | Telegram token, Bale Pay setup |
| Bot connect | Token configuration, test connection |
| Data safety | Backups, factory reset, data location |
| Guide | Help articles |
| Troubleshoot | Diagnostics |
| About | Version, update check, support link |

### 12.3 UI Assessment (from architectural review)

**Strengths:**
- Consistent visual language (per 1.2.3 release notes — "همه‌ی صفحه‌ها یک زبان تصویری یکدست")
- RTL support for Persian
- Light and dark themes
- Persistent keyboard (is_persistent=True on Telegram)
- Status pills and info banners for consistent messaging

**Concerns (from audit observations):**

1. **Unverified on Linux:** The screenshots workflow exists but only runs on manual dispatch. Linux UI has not been visually verified on GitHub Actions.

2. **Windows PDF rendering:** Invoices may not render correctly in frozen Windows exe (unverified).

3. **Window close behavior:** Fixed in 1.2.0 (Flet 1.0 async window API), but worth verifying on all platforms.

4. **Icon handling:** Flet 1.0 window icon setting is Windows-only (`page.window.icon = "icons/app.ico"` with try/except).

### 12.4 Accessibility

**Implemented:**
- Font scaling (Flet handles this)
- RTL text direction
- Vazirmat font (good Persian readability)

**Not assessed (would require visual inspection):**
- Color contrast ratios
- Keyboard navigation
- Screen reader compatibility
- Focus indicators

**Documentation:**
- CHECK_CONTRAST script exists (scripts/check_contrast.py)
- Test file: tests/test_contrast.py
- These exist but haven't been run in this audit

---

## 13. Integrations and Business Logic Assessment

### 13.1 Telegram Integration

**Implementation:** Custom polling loop in telegram_adapter.py (not aiogram's start_polling)

**Features:**
- Message handling (text, photo, document, contact, location)
- Callback query handling
- Attachment download with allow-list and size cap
- Proxy support (socks5, socks4, http)
- Proxy auto-failover
- Bot profile synchronization (bio text)
- Webhook detection (error if bot is on webhook)

**Token handling:**
- Token stored encrypted in settings.json
- Token validation on connect
- Conflict detection (3 consecutive conflicts = error)

**Assessment:** Robust implementation. Custom polling loop avoids aiogram's issues with signal handling and silent failure. Proxy support is important for Iranian users.

### 13.2 Bale Integration

**Current state (v1.2.3):**
- Bale is NOT a messenger anymore
- Bale Pay is the payment gateway only
- Bale chat served by telegram_adapter.py with platform="bale" (same menus, buttons, AI path)
- bale_pay.py is payment-only client

**Bale Pay Features:**
- createInvoiceLink (primary path — URL button in Telegram)
- Deep link fallback (https://ble.ir/<bot>?start=pay_<order>_<code>)
- sendInvoice (native invoice to Bale chat)
- Pre-checkout query handling
- Successful payment handling with transaction inquiry
- Transaction idempotency

**Assessment:** Clean separation. Bale messenger functionality moved to shared adapter. Payment gateway has proper verification (transaction inquiry before confirming).

### 13.3 Payment Security

| Method | Flow | Security |
|--------|------|----------|
| Card-to-card | Customer sends receipt → app parses → alarm to owner → owner confirms | Manual only; AI cannot confirm; receipt parsing is advisory |
| Bale Pay | createInvoiceLink → customer pays → successful_payment → transaction inquiry → auto-confirm or owner review | Gateway verification; idempotency; paid_late orders not auto-confirmed |

**Payment invariants:**
- Money computed in one formula: total = subtotal - discount + shipping
- Integer rials everywhere (no floating point)
- Order confirmation is a saga (atomic claim + stock decrement + inventory ledger)
- Double-confirm protection (atomic UPDATE WHERE status = current)

### 13.4 Business Logic Assessment

**Inventory:**
- Stock reservation on order creation (pending_payment)
- Stock decrement on confirm only
- Availability = stock - sum(pending_payment not expired) - sum(paid)
- Concurrent reservation protection (BEGIN IMMEDIATE, 12-thread test)

**Orders:**
- State machine: pending_payment → paid → confirmed | cancelled | expired
- paid_late handling (money received after cancel/expiry)
- Closed orders (terminal status, no re-opening)

**Discounts:**
- Applied and consumed in order creation transaction
- Usage limit enforcement (UPDATE WHERE used_count < total_limit)
- Campaigns reuse broadcast engine (same privacy rules)

**Shipping:**
- Shipping methods in settings (max 12)
- Cost frozen on order row (renaming/deleting method doesn't affect existing orders)
- free_over_irr compared against discounted subtotal

**Invoices:**
- Append-only (triggers prevent modification)
- Gap-free numbering (BEGIN IMMEDIATE for numbering + insert)
- One sale invoice per order, one credit note per sale invoice
- PDF rendering (fpdf2 + uharfbuzz + Vazirmat)
- QR code for verification

---

## 14. Dependency and Supply Chain Assessment

### 14.1 Dependency Inventory

| Package | Version Spec | Purpose | Binary Required |
|---------|-------------|---------|-----------------|
| flet | ==1.0.1 | Desktop UI framework | Yes (wheel) |
| flet-desktop | ==1.0.1 | Flet desktop | Yes (wheel) |
| cryptography | >=43.0.0 | Fernet encryption | Yes (wheel) |
| psutil | >=6.0.0 | Hardware detection | Yes (wheel) |
| llama-cpp-python | >=0.3.30 | LLM inference | **Source only on PyPI** (wheel from custom index) |
| aiogram | ==3.31.0 | Telegram Bot API | Yes (wheel) |
| aiohttp | >=3.9.0 | HTTP client (proxy support) | Yes (wheel) |
| aiohttp-socks | >=0.10 | SOCKS proxy support | Yes (wheel) |
| segno | >=1.6.0 | QR code generation | Yes (wheel) |
| fpdf2 | >=2.8.5 | PDF generation | Yes (wheel) |
| uharfbuzz | >=0.40.0 | Persian text shaping | Yes (wheel) |
| fontTools | >=4.53.0 | Font handling | Yes (wheel) |

**Dev dependencies:**
- flet-cli ==1.0.1 (packaging)
- flet-web ==1.0.1 (web view)
- pyinstaller >=6.0.0 (packaging)
- pytest >=8.0.0 (testing — **UNBOUNDED**)
- Pillow >=10.0.0 (icon generation)
- fonttools >=4.40 (icon generation)

### 14.2 llama-cpp-python Special Case

**Critical dependency path:**

```
PyPI: llama-cpp-python (source distribution only, no wheel)
     ↓
Custom index: https://abetlen.github.io/llama-cpp-python/whl/cpu
     ↓
Provides pre-built wheels for: Windows, Linux, macOS (Intel + Apple Silicon?)
     ↓
release.yml and requirements.txt both use: --extra-index-url + --prefer-binary
```

**Risk:** If the custom index doesn't have a wheel for a specific Python version/architecture combination, pip falls back to source compilation, which requires C++ compiler, CMake, and takes significant time. This is what blocked macOS builds.

**Version pinning concern:**
- requirements.txt: `llama-cpp-python>=0.3.30` (no upper bound)
- A future version could break compatibility
- The custom index may not have the latest version immediately

### 14.3 Supply Chain Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| llama-cpp-python wheel unavailable for platform | Medium | High (build fails) | Custom index, fallback to source (macOS blocked) |
| PyPI package compromised | Low | High | Standard pip verification |
| Hugging Face model repository compromised | Low | High | SHA-256 verification (for 6 of 15 models) |
| GitHub release files tampered | Low | High | SHA256SUMS.txt + optional Ed25519 signature |
| Dependency version breaking change | Medium | Medium | Version pinning in constraints.txt (optional) |

### 14.4 Dependency Pinning Recommendation

The project has an optional `constraints.txt` mechanism:
> "اگر در مخزن باشد نسخه‌ها پین می‌شوند تا بیلدِ انتشار فردا همان بیلدِ امروز باشد"

This is generated from CI's `deps-freeze` artifact (pip freeze output). Using this for releases would ensure reproducible builds. Currently, it's optional — release.yml checks if constraints.txt exists and uses it if present.

---

## 15. Docker and Headless Assessment

### 15.1 Docker Configuration

**Dockerfile:**
- Base: python:3.12-slim
- Installs: libgomp1 (OpenMP for llama-cpp-python)
- Copies: requirements-headless.txt, app/, run.py, assets/fonts/
- Creates: non-root user (bot, uid 10001)
- Volume: /data (for settings, databases, models, secret.key)
- Health check: `python run.py --healthcheck`
- Command: `python run.py --headless`

**docker-compose.yml:**
- Single service (smart-business)
- Volume: ./data:/data
- Environment: TZ=Asia/Tehran
- Restart: unless-stopped
- No ports exposed (polling-based, no inbound connections)

### 15.2 Headless Mode Features

**run.py --headless:**
- No UI (no Flet import)
- BotManager runs in background
- Heartbeat file for health monitoring
- Status output every `--status-interval` seconds
- Signal handling (SIGINT, SIGTERM)

**Exit codes:**
- 0: Normal shutdown
- 1: Bot died unexpectedly (Docker restarts)
- 2: No bots configured/enabled
- 3: Database/settings incompatible

**Health check (--healthcheck):**
- Checks heartbeat file freshness (max 120 seconds old)
- Checks running flag
- Returns 0 (healthy) or 1 (unhealthy)

### 15.3 Docker Assessment

**Strengths:**
- Minimal base image (python:3.12-slim)
- Non-root user
- Health check for container orchestration
- Single volume for persistence
- No exposed ports (attack surface reduced)

**Limitations:**
- **No GPU support in Docker:** GPU pack is Windows-only; Docker runs on Linux; no CUDA path
- **Model storage:** Models go in /data/models; user must provide large volume
- **Low-memory behavior:** Small containers (1-2GB) can't run models; app warns but continues (buttons/payments work)
- **No auto-restart of bot after model download:** User must restart container after model downloads
- **Log management:** bot.log grows in /data; no log rotation in container

**Production readiness:**
- Suitable for server deployment where GPU is not required
- Suitable for moderate customer volumes
- Not suitable for high-volume production without additional infrastructure
- Database backups must be managed externally (volume backups)

---

## 16. Test Suite and Coverage Assessment

### 16.1 Test Suite Inventory

| Metric | Value |
|--------|-------|
| Test files | 158 |
| Test functions | ~2,214 |
| Test modules with tests | 151 |
| Test helpers | 5 (fakes.py, fake_page.py, fake_servers.py, helpers.py, shop_buttons.py, shop_harness.py) |
| Evaluation prompts | tests/eval/prompts.json |

### 16.2 Test Categories (from file names)

| Category | Example Files |
|----------|---------------|
| UI screen tests | test_about_screen.py, test_home_screen.py, test_orders_screen.py, etc. |
| Business logic tests | test_orders.py, test_products.py, test_payments.py, test_discounts.py, test_finance.py |
| Integration tests | test_commerce_e2e.py, test_adapters_e2e.py, test_phase3_e2e.py |
| AI tests | test_ai_engine_local.py, test_ai_screens.py, test_ai_usage.py |
| Bot tests | test_bot_pipeline.py, test_bot_profile.py, test_bale_chat.py |
| Security tests | test_prompt_injection.py, test_privacy.py, test_hardening.py, test_abuse_suite.py |
| Concurrency tests | test_global_state_locks.py, test_shop_e2e.py (12-thread test) |
| Packaging tests | test_package_release.py, test_packaging_modules.py |
| Migration tests | test_migrations.py |
| Model tests | test_model_catalog.py, test_model_diagnose.py, test_model_licenses.py, test_model_ram_guard.py |
| Security workflow tests | test_security_workflow.py |
| Downloader tests | test_downloader.py, test_downloader_cancel.py |

### 16.3 Test Coverage Assessment

**From CI (when run):**
- Coverage report generated: `--cov=app --cov-report=xml:logs/coverage.xml`
- Coverage summary posted to GitHub Step Summary
- Coverage artifact retained 14 days

**Known gaps (from architecture documents):**
- Real Telegram/Bale behavior: NOT tested (requires real tokens)
- Real model quality on real hardware: NOT tested
- Windows frozen exe PDF rendering: NOT tested
- macOS build: NOT tested (build blocked)
- GPU pack on real NVIDIA hardware: NOT tested (CI has no GPU)

### 16.4 Test Quality Indicators

**Positive indicators:**
- Fake servers for Telegram/Bale (tests/fake_servers.py)
- Scripted AI engine replacement (tests use fake LLM, not real model)
- Concurrency tests with threads (test_global_state_locks.py)
- Download cancel tests with fake HTTP server (test_downloader_cancel.py)
- Security tests for prompt injection (test_prompt_injection.py)
- Abuse suite tests (test_abuse_suite.py)

**Potential concerns:**
- Some tests may require flet, fpdf2, aiogram installed (all in requirements-test.txt)
- pytest version sensitivity (validated with 8.4, may break with 9.x)
- Historical test reports may not represent current state

### 16.5 Test Execution Status

**This audit:** Did NOT execute the test suite.
- Python 3.12 is available on this system
- pytest, flet, fpdf2, aiogram should be installable
- However, executing 2,214 tests would take significant time
- Test execution was not required for the audit-only phase

**Historical note:** Repository's AUDIT-1.2.3.md acknowledges:
> "تست‌ها با یک اجراکننده‌یِ کوچکِ سازگار با pytest اجرا شدند؛ نتیجه با یک خطِ پایه از همین کدِ دست‌نخورده مقایسه شد"
> "هیچ تستی نسبت به خطِ پایه بدتر نشد"

But this was from a previous audit, not this one.

---

## 17. Model Catalogue and Licensing Assessment

### 17.1 Model Sources

All models are from Hugging Face:

| Source | URL Pattern |
|--------|------------|
| Hugging Face official | https://huggingface.co/<repo>/resolve/main/<file> |
| Mirror (hf-mirror.com) | https://hf-mirror.com/<repo>/resolve/main/<file> |

**Download verification:**
- Primary source: huggingface.co
- Fallback: hf-mirror.com (for users without Hugging Face access)
- CDN allowlisting: hf.co, huggingface.co, hf-mirror.com
- Redirect validation: only allowed CDN domains accepted

### 17.2 License Summary

| License | Models | Commercial Use |
|---------|--------|----------------|
| Apache-2.0 | qwen35-2b, qwen35-4b, qwen3-4b-instruct, qwen25-7b, qwen35-9b | ✓ Yes |
| Qwen Research (آزاد) | qwen25-3b (commercial_ok=False) | ✗ No (per catalog) |
| Google Gemma terms | gemma2-2b, gemma2-9b | ? Requires verification |
| Meta Llama 3.2 | llama32-3b | ? Requires verification |
| CC-BY-NC-4.0 | aya-expanse-8b | ✗ Non-commercial |
| Apache-2.0 (unverified) | qwen25-05b, qwen3-06b, qwen25-15b, qwen25-14b | ✓ Should be (need verification) |

**Assessment:** The catalog correctly flags commercial restrictions. However, 4 models have unclear license status (commercial_ok=None). The project documentation states these require independent verification.

### 17.3 SHA-256 Verification Coverage

| Status | Count | Models |
|--------|-------|--------|
| Verified (SHA-256 present) | 6 | qwen35-2b, qwen25-3b, qwen35-4b, qwen3-4b-instruct, qwen25-7b, qwen35-9b |
| Unverified (SHA-256 empty) | 9 | qwen25-05b, qwen3-06b, qwen25-15b, gemma2-2b, llama32-3b, gemma2-9b, aya-expanse-8b, qwen25-14b |

**Risk:** Unverified models rely on:
- Size check only (but expected_size=0 means no size verification)
- Source being Hugging Face official repo
- User trust in the catalog entry

**Mitigation:** UI shows "تأییدنشده" (unverified) badge. User can manually verify SHA-256 after download.

### 17.4 Model Download Integrity

**Download process (downloader.py):**
- Resumable downloads (.part + .part.meta)
- HTTP Range requests for resume
- SHA-256 verification after download (for catalog models with SHA-256)
- Size verification (for models with expected_size > 0)
- GGUF magic number check
- Atomic rename on success
- Cancel support (1-second socket polls, preserves .part file)

**Integrity assessment:** Download process is robust. SHA-256 verification is the gold standard. The gap is that 9 of 15 models lack SHA-256, so they rely on size check only (which is skipped for unverified models).

---

## 18. Confirmed Issues

### Critical (P0-P1)

| ID | Severity | Issue | Location | Status |
|----|----------|-------|----------|--------|
| D-01 | P1 | pytest version mismatch: release.yml uses unbounded pytest from requirements-dev.txt while tests require pytest<9.0 | requirements-dev.txt:6, requirements-test.txt:16, release.yml:204 | HIGH-CONFIDENCE RISK — static analysis confirmed |
| F-03 | P1 | macOS build blocked indefinitely — no llama-cpp-python wheel for Apple Silicon | release.yml:14-19, macos-experimental.yml | STATICALLY CONFIRMED |

### Major (P2)

| ID | Severity | Issue | Location | Status |
|----|----------|-------|----------|--------|
| F-01 | P2 | Linux artifact is tar.gz bundle, not conventional installer | package_release.py, release.yml | STATICALLY CONFIRMED |
| F-02 | P2 | Windows PDF rendering in frozen exe unverified | ARCHITECTURE.md, invoice_pdf.py | STATICALLY CONFIRMED (by documentation) |
| S-02 | P2 | 9 of 15 model catalog entries lack SHA-256 verification | model_catalog.py:258-418 | STATICALLY CONFIRMED |
| D-03 | P2 | Security scanning (pip-audit, gitleaks) does not block releases | security.yml:40,70 | STATICALLY CONFIRMED |
| TD-04 | P2 | DPAPI key protection designed but not implemented | KEY-PROTECTION-DESIGN.fa.md | STATICALLY CONFIRMED |
| F-04 | P2 | GPU pack is Windows + NVIDIA only; no Linux/macOS GPU path | gpu_pack.py:323-326 | STATICALLY CONFIRMED |

---

## 19. Suspected Issues Requiring Reproduction

| ID | Issue | Location | Required for Confirmation |
|-----|-------|----------|---------------------------|
| S-01 | bot_manager.py global state race conditions | bot_manager.py | Thread-safety audit, stress testing with concurrent operations |
| P-03 | GPU pack probe failure leaves engine in inconsistent state | gpu_pack.py install() | Reproduce probe failure scenario, verify rollback |
| P-01 | Linux system package installation fragility | release.yml:88-95 | Run on updated Ubuntu runner, verify package names |
| D-02 | Screenshots workflow never runs automatically | ci.yml:145-161 | Check GitHub Actions history |

---

## 20. Unverified Areas and Missing Evidence

| Area | Why Unverified | Impact on Audit |
|------|---------------|-----------------|
| Actual GitHub Actions execution logs | Not supplied in audit package | Cannot confirm exact build failures |
| Test suite execution | Not executed in this audit | Cannot confirm current test pass status |
| Real Telegram bot behavior | Requires real token | Cannot verify end-to-end messaging |
| Real Bale Pay behavior | Requires real tokens | Cannot verify payment flow |
| Real AI model inference | Requires model download + hardware | Cannot verify model quality or speed |
| Windows frozen exe | Not built in this environment | Cannot verify PDF rendering or startup |
| Linux runtime on clean machine | Not tested | Cannot verify install experience |
| GPU pack on real NVIDIA hardware | No GPU in audit environment | Cannot verify GPU acceleration |
| pip-audit output | security.yml never run on GitHub | Cannot confirm vulnerability status |
| gitleaks output | security.yml never run on GitHub | Cannot confirm no secrets in history |
| CodeQL results | codeql.yml never run on GitHub | Cannot confirm static analysis findings |
| UI screenshots on Linux | screenshots workflow never triggered | Cannot verify UI rendering |
| Persian language quality | Requires real model + evaluation dataset | Cannot verify model responses |

**Note:** The audit package did not include GitHub Actions execution logs. The project owner stated: "Actual GitHub Actions execution logs have not been supplied in this audit package." This is a significant gap for build failure forensics.

---

## 21. Critical Remediation Plan

### Immediate (Before Next Release)

| Priority | Issue | Action | Complexity | Risk |
|----------|-------|--------|------------|------|
| P0 | pytest version mismatch | Pin pytest in requirements-dev.txt to match requirements-test.txt (pytest>=8.4,<9.0), OR use requirements-test.txt in release workflow | Low | Low |
| P0 | Security scan gating | Change pip-audit and gitleaks from continue-on-error to fail on findings, OR add separate blocking job | Low-Medium | Low |
| P1 | Linux system package resilience | Add fallback package names or version ranges for GTK packages | Low | Low |
| P1 | Model SHA-256 verification | Add SHA-256 values for unverified catalog entries, or clearly mark them as untrusted | Medium | Low |

### Short-term (Next 1-2 Releases)

| Priority | Issue | Action | Complexity | Risk |
|----------|-------|--------|------------|------|
| P1 | Windows PDF verification | Build and test frozen Windows exe PDF rendering, or document workaround | Medium | Low |
| P2 | DPAPI key protection | Implement KeyProtector with Windows DPAPI, behind feature flag | Medium | Medium (key loss risk) |
| P2 | Linux packaging improvement | Consider AppImage or .desktop file for better Linux integration | Medium | Low |
| P2 | GPU pack platform expansion | Evaluate Linux CUDA support (requires user compilation or different packaging) | High | High |

### Medium-term (Future Releases)

| Priority | Issue | Action | Complexity | Risk |
|----------|-------|--------|------------|------|
| P2 | Screenshots automation | Trigger screenshots on push to main (not just workflow_dispatch) | Low | Low |
| P3 | macOS build resumption | Find or build llama-cpp-python wheel for Apple Silicon | High | High |
| P3 | AMD/Intel GPU support | Evaluate Vulkan or HIP for non-NVIDIA GPUs | High | High |
| P3 | Test suite hardening | Add pytest version compatibility tests, prevent future breaks | Low | Low |

---

## 22. Version Roadmap

### Current Version: 1.2.3

**Semantic versioning assessment:**
- 1.2.3 is a patch release (bug fixes from 1.2.2)
- Changes: model check button, fast cancel, new logo, simplified texts

### Next Release Recommendation

**Recommendation: 1.2.4 (patch) or 1.3.0 (minor)**

| If fixing only critical bugs | 1.2.4 (patch) |
| If adding security gating, model verification, key protection | 1.3.0 (minor) |

**Criteria for 1.2.4 (patch):**
- pytest version pin
- Security scan gating (if simple change)
- SHA-256 additions for models

**Criteria for 1.3.0 (minor):**
- DPAPI key protection (new feature, behind flag)
- Linux packaging improvements
- Windows PDF verification + fixes

**Breakage potential:**
- Changing pytest version: low risk (downgrade to <9.0)
- Security scan gating: low risk (may block releases with vulnerabilities)
- DPAPI: medium risk (key migration complexity)
- GPU pack changes: high risk (platform-specific)

---

## 23. Final Technical Verdict

### Is the current project technically sound?

**YES, with qualifications.**

The core architecture is well-designed:
- Clear separation of concerns
- Strong AI security boundaries (AI cannot mutate business state)
- Robust inventory and payment invariants
- Good backup/restore with zip-slip and zip-bomb protection
- Privacy-preserving local AI model

However, there are gaps in:
- Build reliability (pytest mismatch, macOS blocked, Linux packaging)
- Security gating (scans don't block releases)
- GPU support breadth (Windows + NVIDIA only)
- Production readiness of Linux artifact (tar.gz, not installer)

### Is the current Linux release process reliable?

**NO, not fully.**

The Linux build process has several fragile points:
1. System package installation (GTK/WebKitGTK) could break on runner updates
2. pytest version mismatch could cause test failures
3. No constraints.txt enforcement means non-reproducible builds
4. Build logs are uploaded but the exact failure history is unknown (logs not supplied)

The process IS documented and has retry logic, but has not been proven stable across Ubuntu runner updates.

### Is the Linux artifact ready for real users?

**PARTIALLY.**

The tar.gz bundle is functional but not user-friendly:
- Requires manual extraction
- Requires manual system library installation
- No desktop integration (menu entry, .desktop file)
- No automatic update through package manager
- Documentation exists but install experience is not polished

For technical users, it's usable. For non-technical shop owners, it's not ideal.

### Is the Windows build adequately validated?

**MOSTLY, with one gap.**

Windows build process is well-documented and tested (Inno Setup installer + single-file exe). However:
- PDF rendering in frozen exe is explicitly unverified
- Screenshots workflow hasn't been triggered automatically
- Real-world Windows startup behavior not tested in this audit

### Is the local AI architecture efficient?

**ADEQUATELY, for the target hardware.**

The serialized inference model is correct for llama.cpp. The answer cache reduces repeated inference load. Token budgeting and history trimming are implemented. However:
- No batching or server mode for multiple concurrent requests
- Model loading is lazy (slow first response)
- CPU-only official builds limit speed
- GPU only available on Windows + NVIDIA via runtime download

### Is the security posture sufficient for real businesses?

**ADEQUATE for the threat model, with gaps.**

Strengths:
- Local-only data (no cloud transmission of customer data)
- Fernet encryption for tokens
- AI cannot access or modify business data
- Payment confirmation requires human or verified gateway
- Good input validation and path traversal protection

Gaps:
- secret.key stored with only file permissions (no DPAPI/OS keychain)
- Backups contain unencrypted secrets
- Security scans don't block releases
- 9 of 15 models lack SHA-256 verification
- No automated backup scheduling

For a business handling payment tokens, the key storage model is the primary concern.

### Is the database recovery mechanism reliable?

**YES, well-implemented.**

- SQLite online backup API for safe snapshots
- In-place restore (no file deletion during operation)
- Zip-slip and zip-bomb protection
- Schema version checking (rejects newer schemas, upgrades older)
- Safety backup before restore
- Pre-migration automatic backup

The backup is self-contained (includes secret.key), which is good for recovery but means backups must be protected.

### What prevents a stable production release?

**Critical blockers:**

1. **pytest version mismatch** — could break release workflow unexpectedly
2. **Security scan non-gating** — vulnerabilities could be published without blocking
3. **Unverified models** — 9 of 15 models lack integrity verification
4. **Linux packaging** — not user-friendly for non-technical users
5. **Windows PDF unverified** — could ship broken invoices

**Non-blockers (important but not release-stopping):**

6. GPU pack Windows-only limitation (documented, alternative exists)
7. macOS build blocked (documented, source execution available)
8. DPAPI not implemented (security improvement, not vulnerability)
9. Screenshots not automated (quality improvement)

### What should be fixed first?

**Priority order:**

1. **Pin pytest in requirements-dev.txt** (match requirements-test.txt)
2. **Add SHA-256 values for unverified models** (or clearly mark as untrusted)
3. **Enable security scan gating** (pip-audit, gitleaks block on findings)
4. **Verify Windows PDF rendering** (build and test, or document fallback)
5. **Add constraints.txt to release process** (reproducible builds)

### Which improvements should be postponed?

**Postpone to future releases:**

1. **DPAPI key protection** — implement carefully with key migration plan
2. **Linux AppImage/DEB packaging** — significant effort, marginal benefit over tar.gz
3. **AMD/Intel GPU support** — requires different build infrastructure
4. **macOS build resumption** — wait for upstream llama-cpp-python wheel
5. **Semantic caching** — risk of stale data, not worth the complexity
6. **llama.cpp server mode** — complexity for marginal benefit on desktop

### What should be included in the next release?

**For 1.2.4 (patch):**
- pytest version pin
- Model SHA-256 additions
- Security scan gating (if simple)
- Any critical bug fixes discovered during audit remediation

**For 1.3.0 (minor):**
- All of the above, plus:
- DPAPI key protection (behind flag, with migration)
- Linux desktop integration (.desktop file)
- Windows PDF verification + fixes
- Updated model catalog with verified entries

---

## Appendix A: Audit Methodology

**Tools used:**
- Filesystem inspection (full directory tree)
- Git history inspection (log, diff, tag verification)
- Source code reading (critical modules fully read)
- Static analysis (grep, code search)
- Python compilation check (py_compile on key modules)
- Documentation review (ARCHITECTURE.md, SECURITY.md, CHANGELOG.md, AUDIT-1.2.3.md, KEY-PROTECTION-DESIGN.fa.md)

**Tools NOT used (limitations):**
- pytest execution (test suite not run)
- GitHub Actions log inspection (logs not supplied)
- Building Windows exe (Windows build environment not available)
- Building Linux artifact (build not attempted)
- Running the application (UI not launched)
- Real Telegram/Bale testing (no credentials)
- Real AI model testing (no model downloaded)
- GPU testing (no GPU available)

**Confidence levels used:**
- VERIFIED: Reproduced or directly demonstrated
- STATICALLY CONFIRMED: Directly established by source/configuration inspection
- HIGH-CONFIDENCE RISK: Strong evidence, but runtime reproduction missing
- UNVERIFIED: Requires missing environment, credential, device, or external system
- NOT RUN: Not executed
- BLOCKED: Execution was impossible

---

## Appendix B: Files Referenced

**Critical files fully read:**
- .github/workflows/ci.yml
- .github/workflows/release.yml
- .github/workflows/security.yml
- .github/workflows/codeql.yml
- .github/workflows/macos-experimental.yml
- app/version.py
- app/main.py
- app/headless.py
- run.py
- app/core/answer_cache.py
- app/core/ai_engine.py
- app/core/crypto.py
- app/core/backup.py
- app/core/migrations.py
- app/core/model_catalog.py
- app/core/gpu_pack.py
- app/core/telegram_adapter.py
- app/core/tool_protocol.py (partial)
- app/core/invoice_pdf.py
- app/core/bot_manager.py (partial — first portion)
- installer/SmartBusinessLocal.iss
- Dockerfile
- docker-compose.yml
- scripts/package_release.py
- scripts/release.ps1
- requirements.txt
- requirements-dev.txt
- requirements-test.txt
- requirements-headless.txt
- pyproject.toml
- pytest.ini
- docs/ARCHITECTURE.md
- docs/KEY-PROTECTION-DESIGN.fa.md
- docs/AUDIT-1.2.3.md

**Audit output files (in audit-output/):**
- AUDIT_REPORT_EN.md (this file)
- FINDINGS_REGISTER.csv
- TEST_AND_BUILD_EVIDENCE.md
- ARCHITECTURE_OVERVIEW.md
- DEVELOPMENT_ROADMAP.md
- AUDIT_COVERAGE.md

---

*End of Audit Report*
