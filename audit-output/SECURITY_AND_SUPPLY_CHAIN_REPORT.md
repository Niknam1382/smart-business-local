# SMART BUSINESS LOCAL — SECURITY AND SUPPLY-CHAIN REPORT

**Report file:** `audit-output/SECURITY_AND_SUPPLY_CHAIN_REPORT.md`  
**Repository:** `Niknam1382/smart-business-local`  
**Baseline commit:** `b7761ec` (main, tag `v1.2.3`)  

This report documents the dependency audit, secret scanning, static analysis, key protection, model integrity, and remaining security risks after remediation.

---

## 1. Dependency audit

### 1.1 Current dependency manifests

- `requirements.txt` — runtime dependencies (flet, flet-desktop, cryptography, psutil, llama-cpp-python, aiogram, aiohttp, aiohttp-socks, segno, fpdf2, uharfbuzz, fontTools)
- `requirements-dev.txt` — development/packaging deps; now unified pytest bound `>=8.4,<9.0`
- `requirements-test.txt` — test deps; pytest `>=8.4,<9.0`
- `requirements-headless.txt` — headless variant

### 1.2 What was unified

- pytest upper bound now identical across dev and test manifests: `>=8.4,<9.0`
- release workflow install step uses `requirements-test.txt` (not `requirements-dev.txt`)

### 1.3 Severity policy

- CRITICAL/HIGH pip-audit findings: block the security workflow and therefore block release.
- MEDIUM/LOW pip-audit findings: visible in summary, non-blocking, require review.
- Any real gitleaks leak: block.

### 1.4 Reproducibility

- `constraints.txt` is optional and not present in the repository at baseline. The `make_constraints.py` script exists to generate it from a `pip freeze` artifact. For fully reproducible frozen builds, the owner should generate and commit `constraints.txt` from a green CI run and use it in the release install step.

---

## 2. Secret scanning

### 2.1 Configuration

- Gitleaks v8.18.4 binary, installed from GitHub releases.
- Repository-wide scan with `--redact --no-banner --exit-code 1`.
- `continue-on-error` removed: a real leak now blocks the workflow.

### 2.2 False-positive handling

- Findings must be reviewed individually; do not silence global suppression that could conceal actual credentials.
- Redaction is enabled so secret values are not exposed in logs.

### 2.3 Coverage

- Full history scan (`fetch-depth: 0`).
- Local grephunt during audit found no hardcoded credentials in reviewed content; this is a static screen, not a gitleaks-executed result.

### 2.4 Status

- NOT RUN on GitHub; workflow configured to fail on real leaks when executed.

---

## 3. Static analysis (CodeQL)

### 3.1 Configuration

- `codeql.yml`: language `python`, `fetch-depth: 0`, timeout 30 minutes, category `/language:python`.
- Runs on push to main, PRs, weekly schedule, and manual dispatch.

### 3.2 Status

- NOT RUN on GitHub; workflow configured and ready when executed.
- Findings visibility depends on the GitHub Security tab after first run.

---

## 4. Key protection

### 4.1 Current design

- Fernet (AES-128-CBC + HMAC-SHA256).
- Key stored in `secret.key`, written atomically with 0600 permissions.
- Bad key moved aside; new key generated; problem flag set for UI.
- Backup includes `secret.key` by default.

### 4.2 Remediation status

- Default `include_secrets=True` preserved for non-expert recoverability.
- Security note added to `create_backup` docstring making the default explicit.
- `include_secrets=False` still available for sharing (strips key and secret fields).
- DPAPI/keychain protection NOT implemented in this phase.

### 4.3 Threat model

- A default backup ZIP is a portable secrets package: anyone with access to it can decrypt stored tokens and any data encrypted with the same key.
- The main mitigations are OS-level access control, user handling, and the optional `include_secrets=False` mode.

### 4.4 Recommended next step (not completed here)

- Provide an explicit recovery path for key loss and/or encrypted backup mode, with clear documentation, before broad production reliance.

---

## 5. Model integrity

### 5.1 Downloader

- `app/core/downloader.py`: SHA-256 verification after download; `.part` + `.part.meta` resume files; atomic rename on success; `IntegrityError` on mismatch; host allowlisting and redirect guards; zip-bomb and oversized-server guards; cancellation without abandoning the connection.

### 5.2 Catalog

- 14 entries: 6 verified (with SHA-256), 8 unverified (no SHA-256).
- Verified entries are auto-recommended for shop use if commercial_ok and hardware fit.
- Unverified entries are downloadable but not auto-recommended as shop default.

### 5.3 Verification surface

- New `app/core/model_verify.py`:
  - `VerificationStatus` classifies verified / unverified / user_supplied / catalog_expected_unresolved.
  - `verify_downloaded_model` computes SHA-256 and compares to catalog for verified entries; shows real SHA-256 for unverified/user-supplied for manual comparison.
  - `catalog_verification_counts` and `verification_summary_for_entry` for UI/diagnostics.

### 5.4 Diagnostics integration

- `model_diagnose.py` now includes a `verify` step in the model diagnosis report, surfacing verification status and the real SHA-256 for unverified models.

### 5.5 Licensing

- Catalog already tracks license per entry (apache-2.0, qwen-research, gemma, llama3.2, cc-by-nc-4.0, etc.) and `commercial_ok` flag.
- No license information was invented; existing catalog fields were preserved.

---

## 6. Remaining security risks

### 6.1 High

- Default backup includes `secret.key`; a portable backup is a secrets package unless excluded or encrypted.
- Windows DPAPI/keychain protection not implemented.
- Release reproducibility not fully enforced without a committed `constraints.txt`.

### 6.2 Medium

- Model catalog has 8 unverified entries without authoritative SHA-256 until someone measures them.
- Real provider callbacks (Telegram/Bale) not evidenced here.
- SQLite integrity enforced by application logic + indexes/triggers; foreign-key decision not yet made.

### 6.3 Low / process

- CODEQL and gitleaks/pip-audit not yet executed on GitHub; workflows configured but unproven live.
- UI confirmation behavior for destructive/secret-affecting actions not fully reviewed here.
- Frozen Windows executable PDF not verified here.

---

## 7. Supply-chain hardening summary

- Dependency mismatch resolved (pytest bound unified; release uses constrained manifest).
- Security workflow now enforces severity policy (CRITICAL/HIGH block; leaks block).
- CodeQL configured with timeout and coverage category.
- Model integrity verification path added and wired into diagnostics.
- Key protection documented and made explicit; DPAPI deferred with a documented gap.

---

## 8. Verification

- Syntax/import checks on all changed files: passed.
- model_verify self-check: 14 catalog entries, 6 verified, 8 unverified.
- Workflow YAML parses: release.yml, security.yml, codeql.yml — OK.
- Full GitHub execution of security workflows: NOT RUN.
- Real provider/network calls: NOT RUN.
