# Audit Coverage Report

**Audit ID:** SBL-AUDIT-2026-12-05-001  
**Date:** 2026-12-05  
**Audit Type:** Forensic Engineering Audit (Audit-Only Phase)

---

## 1. Coverage Summary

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
| Telegram adapter | 1 | ~500 | FULLY INSPECTED | telegram_adapter.py complete |
| Invoice PDF | 1 | ~660 | FULLY INSPECTED | invoice_pdf.py complete |
| Tool protocol | 1 | ~220 | PARTIALLY INSPECTED | First 200 lines read |
| Bot manager | 1 | ~2000+ | PARTIALLY INSPECTED | First portion + architecture overview |
| Main application | 2 | ~400 | FULLY INSPECTED | main.py + headless.py |
| Entry point | 1 | ~80 | FULLY INSPECTED | run.py complete |
| Version | 1 | ~10 | FULLY INSPECTED | version.py complete |
| Installer | 1 | ~80 | FULLY INSPECTED | SmartBusinessLocal.iss complete |
| Docker | 2 | ~60 | FULLY INSPECTED | Dockerfile + docker-compose.yml |
| Packaging scripts | 2 | ~300 | FULLY INSPECTED | package_release.py + release.ps1 |
| Architecture docs | 3 | ~2000 | FULLY INSPECTED | ARCHITECTURE.md, KEY-PROTECTION-DESIGN.fa.md, AUDIT-1.2.3.md |
| UI screens | 32 | ~5000+ | PARTIALLY INSPECTED | Architecture overview + selected screens |
| Settings module | 1 | ~500+ | NOT INSPECTED | File too large for complete read |
| Orders module | 1 | ~500+ | NOT INSPECTED | File too large for complete read |
| Payments module | 1 | ~300+ | NOT INSPECTED | Not read in detail |
| Bale pay | 1 | ~300+ | PARTIALLY INSPECTED | Beginning read only |
| Test suite | 158 | ~25000+ | STATICALLY SCANNED | File inventory + test count; not executed |
| Other core modules | 50+ | ~20000+ | NOT INSPECTED | Not required for this audit scope |

**Total Python source inspected (fully or partially):** ~15,000 lines  
**Total Python source in repository:** ~84,200 lines  
**Inspection coverage:** ~18% fully/partially inspected, ~82% not inspected

---

## 2. Fully Inspected Modules (Complete File Read)

| Module | File | Lines | Key Findings |
|--------|------|-------|--------------|
| GitHub Actions: CI | .github/workflows/ci.yml | ~160 | pytest mismatch, screenshots workflow trigger, continue-on-error |
| GitHub Actions: Release | .github/workflows/release.yml | ~350 | Build matrix, dependency gate, Linux system packages, macOS blocked |
| GitHub Actions: Security | .github/workflows/security.yml | ~100 | pip-audit/gitleaks continue-on-error, SBOM generation |
| GitHub Actions: CodeQL | .github/workflows/codeql.yml | ~25 | Informational only |
| GitHub Actions: macOS Exp. | .github/workflows/macos-experimental.yml | ~70 | Experimental only, never released |
| Version | app/version.py | ~10 | 1.2.3, no release notes |
| Main UI entry | app/main.py | ~350 | Flet setup, window config, theme |
| Headless mode | app/headless.py | ~200 | Bot-only mode, health check, heartbeat |
| Entry point | run.py | ~80 | Args parsing, mutex, Flet run |
| Answer cache | app/core/answer_cache.py | ~100 | LRU, TTL 15min, key composition, max 200 |
| AI engine | app/core/ai_engine.py | ~600 | LocalEngine, lazy import, GPU fallback, token budget, continuation |
| Crypto | app/core/crypto.py | ~120 | Fernet, atomic key write, 0600 permissions, corrupt key handling |
| Backup | app/core/backup.py | ~530 | ZIP backup, restore, factory reset, zip-slip protection, zip-bomb protection |
| Migrations | app/core/migrations.py | ~200 | Versioned migrations, WAL mode, pre-upgrade backup, schema version check |
| Model catalog | app/core/model_catalog.py | ~420 | 15 models, 6 verified SHA-256, fit_state, recommend, hardware-based ranking |
| GPU pack | app/core/gpu_pack.py | ~920 | Windows+NVIDIA only, CUDA 12.4/13.5, probe, rollback, DLL extraction |
| Telegram adapter | app/core/telegram_adapter.py | ~500 | Custom polling loop, attachment handling, proxy support, bot profile sync |
| Invoice PDF | app/core/invoice_pdf.py | ~660 | fpdf2+uharfbuzz+Vazirmatn, RTL, customer details panel, QR verification |
| Installer | installer/SmartBusinessLocal.iss | ~80 | Inno Setup, per-user install, data folder preservation |
| Dockerfile | Dockerfile | ~46 | python:3.12-slim, libgomp1, headless, healthcheck |
| docker-compose.yml | docker-compose.yml | ~14 | Single service, volume, restart policy |
| Package release | scripts/package_release.py | ~300 | tar.gz for Linux, zip for macOS, exe for Windows, user-data check |
| Release script | scripts/release.ps1 | ~220 | Tag, CI check, wait for build, verify, sign |

---

## 3. Partially Inspected Modules

| Module | File | Lines | What Was Read | What Was Not Read |
|--------|------|-------|---------------|-------------------|
| Tool protocol | app/core/tool_protocol.py | ~220 | First 200 lines (protocol definition, text messages, parsing) | Last portion (JSON parsing helpers) |
| Bot manager | app/core/bot_manager.py | ~2000+ | First ~200 lines (imports, class definition, logging, status) + architecture overview | Middle and end (full lifecycle, maintenance loop, payment handling, all methods) |
| Bale pay | app/core/bale_pay.py | ~300+ | Beginning only (docstring, imports) | Payment client implementation, invoice link, pre-checkout, successful payment handling |
| Settings | app/core/settings.py | ~500+ | Not read | Full file |
| Orders | app/core/orders.py | ~500+ | Not read | Full file |
| Payments | app/core/payments.py | ~300+ | Not read | Full file |
| UI screens (selected) | app/screens/*.py | ~5000+ | Architecture overview, common.py (partial) | Individual screen implementations |
| Test files | tests/*.py | ~25000+ | File inventory, test count, selected test file names | Test contents (not executed) |

---

## 4. Not Inspected Modules

| Category | Count | Reason |
|----------|-------|--------|
| Remaining core modules | 50+ | Not required for audit scope (supporting modules) |
| Full UI screen implementations | 30+ | Not required; architecture overview sufficient for UI assessment |
| Test file contents | 158 | Audit-only phase; tests not executed |
| Assets (fonts, icons, images) | N/A | Binary files; verified present |
| Documentation (non-architectural) | 20+ | Read key docs; remaining are user guides |

---

## 5. What Was Verified by Execution

| Check | Method | Result |
|-------|--------|--------|
| Python syntax | `python -m py_compile` on 8 key modules | PASS |
| Git status | `git status` | CLEAN |
| Git branch | `git branch -a` | main, up-to-date |
| Git tag | `git tag -l` | v1.2.3 is latest |
| File inventory | `find` commands | 2,183 files, 308 Python files, 158 test files |
| Test function count | grep `def test_` | ~2,214 test functions |
| Secret scan (current source) | grep for secret/token/password patterns | No hardcoded credentials found |
| Secret scan (git history) | git log grep | No evidence of committed secrets |
| llama-cpp-python source dist | PyPI inspection (known fact) | Source distribution only, no wheel |
| Custom wheel index | requirements.txt inspection | `--extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu` |

---

## 6. What Could Not Be Verified

| Item | Why | Impact |
|------|-----|--------|
| Test suite execution | Audit-only phase; pytest not run | Cannot confirm current test pass status |
| GitHub Actions logs | Not supplied in audit package | Cannot confirm exact build failures |
| Windows build | Windows build environment not available | Cannot verify .exe functionality |
| Linux build | Build not attempted | Cannot verify tar.gz or startup |
| Application runtime | UI not launched | Cannot verify behavior |
| Real Telegram | No bot token | Cannot verify messaging |
| Real Bale Pay | No tokens | Cannot verify payments |
| Real AI model | No model downloaded, no hardware | Cannot verify model quality |
| GPU functionality | No GPU available | Cannot verify GPU acceleration |
| pip-audit output | security.yml never run on GitHub | Cannot confirm vulnerability status |
| gitleaks output | security.yml never run on GitHub | Cannot confirm no secrets in history |
| CodeQL output | codeql.yml never run on GitHub | Cannot confirm static analysis results |

---

## 7. Coverage Confidence Levels

| Level | Meaning | Count of Findings |
|-------|---------|-------------------|
| VERIFIED | Reproduced or directly demonstrated | 0 (no runtime reproduction) |
| STATICALLY CONFIRMED | Directly established by source/configuration inspection | 12 findings |
| HIGH-CONFIDENCE RISK | Strong evidence, runtime reproduction missing | 8 findings |
| UNVERIFIED | Requires missing environment, credential, device, or external system | 5 findings |
| NOT RUN | Not executed | N/A (audit-only) |
| BLOCKED | Execution was impossible | 3 items (macOS build, Windows exe, real Telegram) |

---

## 8. Audit Limitations

1. **Not a line-by-line audit.** Only ~18% of Python source was fully or partially inspected. Critical modules were prioritized.

2. **No runtime execution.** The audit was strictly static. No tests were run, no builds were attempted, no application was launched.

3. **No GitHub Actions logs.** The audit package did not include execution logs. Build failure forensics are based on source inspection only.

4. **No credentials.** Real Telegram, Bale Pay, payment gateway, SMTP, or customer credentials were not available. Integration testing was not possible.

5. **No GPU hardware.** GPU acceleration could not be tested. GPU pack assessment is based on source code analysis only.

6. **No real AI model.** Model quality, Persian language performance, and tool-call reliability were not evaluated with real models.

7. **English-only report.** The audit was conducted in English. Persian documentation and UI labels were translated for analysis but not natively reviewed.

---

## 9. Modules That Should Be Inspected in Next Phase

If implementation phase proceeds, these modules should receive detailed inspection:

| Priority | Module | Reason |
|----------|--------|--------|
| P0 | bot_manager.py (full) | Large, complex, global state — needs full concurrency review |
| P0 | payments.py | Payment logic — critical for money integrity |
| P1 | orders.py (full) | Order state machine — critical for inventory and money |
| P1 | settings.py (full) | Configuration — handles encrypted secrets |
| P1 | test suite (selected) | Verify tests pass with pinned pytest |
| P2 | All UI screens | Visual inspection for usability issues |
| P2 | product_import.py | Data import — potential malformed input issues |
| P2 | invoice_service.py | Invoice generation and sending logic |

---

*End of Coverage Report*
