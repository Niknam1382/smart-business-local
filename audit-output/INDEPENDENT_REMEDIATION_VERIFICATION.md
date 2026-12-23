# SMART BUSINESS LOCAL — INDEPENDENT REMEDIATION VERIFICATION

**Repository:** `Niknam1382/smart-business-local`
**Baseline:** commit `b7761ec`, branch `main`, tag `v1.2.3`, Python 3.12.0
**Current commit:** `b7761ec` (working tree = intended tracked changes + `audit-output/`)
**Purpose of this report:** independently verify the remediation claims made in the prior `audit-output/` deliverables against the actual repository, and record where those claims are accurate, where they are stale, and where they are wrong.

This report does not trust the prior remediation documents. It re-derives the findings from source and from executed checks, and it distinguishes PASS, FAIL, BLOCKED, NOT RUN, and NOT APPLICABLE throughout.

---

## 1. Verification method

1. Establish exact repository state (commit, branch, tag, Python, platform, dependency manifests, workflow files).
2. Read every prior remediation deliverable and the corrected audit report.
3. Read the actual changed/new source files: `requirements-dev.txt`, `requirements-test.txt`, `.github/workflows/release.yml`, `.github/workflows/security.yml`, `.github/workflows/codeql.yml`, `app/core/backup.py`, `app/core/model_diagnose.py`, `app/core/model_verify.py`, `app/core/downloader.py`, `app/core/model_catalog.py`.
4. Compare each claim to source and to executed checks.
5. Run the feasible tests under the unified pytest bound and capture real exit status.
6. Run small, safe, deterministic probes for model integrity and backup secret handling.

Verification standard: a claim is treated as **verified** only when backed by source or by an executed check with captured exit status. A claim that depends on GitHub Actions execution that was not run here is treated as **NOT RUN**, even if the YAML is syntactically valid.

---

## 2. Claim-to-evidence matrix

### AUD-001 — Release/test pytest mismatch and release reproducibility

- **Prior claim:** pytest bound unified; release installs from `requirements-test.txt`; `constraints.txt` documented as the reproducible-build path. Status: implemented.
- **Source evidence:**
  - `requirements-dev.txt:6` now reads `pytest>=8.4,<9.0`.
  - `requirements-test.txt:16` reads `pytest>=8.4,<9.0`.
  - `.github/workflows/release.yml` install step now installs from `requirements-test.txt`.
- **Independent verification result:** **PASS (static)** for the manifest/workflow changes. The prior unbounded `pytest>=8.0.0` line is gone.
- **Remaining limitation:** `constraints.txt` is still absent from the repository. Reproducible frozen builds still require the owner to generate and commit it. Full release build on GitHub Actions was **NOT RUN** here.

### AUD-002 — Model catalog unverified entries

- **Prior claim (corrected audit):** 15 entries, 6 verified, 9 unverified.
- **Prior claim (remediation report):** 14 entries, 6 verified, 8 unverified.
- **Source evidence:** `app/core/model_catalog.py` `ENTRIES` contains 14 entries; `verified + non-empty sha256` = 6; `not verified` = 8. Verified IDs include `qwen35-2b`, `qwen25-3b`, `qwen35-4b`, `qwen3-4b-instruct`, `qwen25-7b`, `qwen35-9b`.
- **Independent verification result:** the corrected audit count **15/6/9 is wrong**; the remediation report’s later **14/6/8 is correct**. This was re-derived directly from source in this verification.
- **Confidence:** HIGH. This is a counting correction, not a behavioral fix. The unverified gap itself remains by design: unverified models are downloadable but not cryptographically protected by the app until authoritative hashes are measured.

### AUD-003 — Backup includes `secret.key` by default

- **Prior claim:** default behavior preserved; security note added to `create_backup`; `include_secrets=False` available for sharing; DPAPI deferred.
- **Source evidence:**
  - `app/core/backup.py` `create_backup` still defaults `include_secrets=True`.
  - The docstring now explicitly warns that the default includes `secret.key` and that a backup ZIP is a portable secrets package.
  - The new/changed docstring is present.
- **Independent verification result:** **PARTIALLY PASS**. The documentation/explicitness remediation is present.
- **New finding (not in prior reports):**
  - `create_backup(include_secrets=False)` **does omit `secret.key`** but **does not strip secret values from `settings.json`**.
  - A fake settings file containing `bot_token_telegram`, `bot_token_bale`, and `proxy_token` was written verbatim into a no-secrets backup ZIP, while `secret.key` was correctly excluded.
  - So the “no-secrets” mode reduces some exposure (key is not shipped) but **does not remove token values from the shared settings JSON**.
- **Status of this new finding:** **FAIL for the “strips secret fields” claim**; the underlying secret-in-default-backup concern is partially mitigated but not fully resolved for portable sharing.

### AUD-004 — Backup/restore secret lifecycle design

- **Prior claim:** explicitness added; recovery design deferred.
- **Independent verification result:** the explicitness documentation is present, but the deficiency found under AUD-003 applies here too: `include_secrets=False` does not produce a fully non-sensitive settings payload.
- **Restore path evidence:**
  - `restore_backup` uses an allowlist (`_ALLOWED_NAMES` + strict `media/` pattern), rejects `..`/absolute/symlink paths, enforces a restore byte budget, and prefers in-db restore for live SQLite connections.
  - `restore_backup` restores `secret.key` with `0o600` when present.
  - Before-replace safety backup is created by default.
- **Status:** restore mechanics are reasonable and **PASS (static)** where examined; the portable-sharing secret-strip gap remains.

### AUD-005 — Payment integrity at P1

- **Prior claim:** logic preserved; edge-case tests recommended; real provider callbacks NOT RUN.
- **Source evidence:** `app/core/payments.py`, `app/core/bale_pay.py`, `app/core/orders.py` contain layered guards (order state machine, idempotent `charge_id`, payload/code binding, currency/amount checks, payer matching, transaction inquiry, verification flags).
- **Independent verification result:** **PASS (static review)** for structure; **NOT RUN** for real provider behavior and full mocked-callback edge-case coverage.
- **Tests actually run:** `test_payments`, `test_orders`, `test_invoice_service` were executed as part of the targeted subset and passed. This does not constitute full payment-edge-case evidence; it is a partial positive signal only.

### AUD-006 — Order/inventory concurrency evidence

- **Prior claim:** logic preserved; concurrency/lifecycle tests recommended; live concurrency NOT RUN.
- **Source evidence:** `app/core/orders.py` uses `BEGIN IMMEDIATE`, stock validation/reservation, and status-guarded transitions.
- **Independent verification result:** **PASS (static)** for structure; **NOT RUN** for deterministic concurrency/lifecycle evidence. `test_orders` executed and passed as part of the targeted subset.

### AUD-007 — Database integrity enforcement model

- **Prior claim:** enforcement model documented; foreign-key decision deferred.
- **Source evidence:** SQLite connections use WAL and busy timeout; migrations are versioned; invoice/ledger/payment_charge/cart structures use unique indexes and triggers in the reviewed code.
- **Independent verification result:** **PASS (static)** for the documented decision posture. Foreign-key enablement decision is still deferred.

### AUD-008 — AI lifecycle/concurrency evidence

- **Prior claim:** lock layering preserved; deterministic concurrency/shutdown tests recommended; NOT RUN.
- **Source evidence:** `app/core/ai_engine.py` and `app/core/bot_pipeline.py` use lazy loading, serialized inference, and a separate threading lock for engine rebuild.
- **Independent verification result:** **PASS (static)** for lock structure; **NOT RUN** for deterministic concurrency/shutdown evidence.

### AUD-009 — Answer cache keying

- **Prior claim:** keying reviewed; no change needed; freshness policy documented.
- **Source evidence:** `app/core/answer_cache.py` key includes model, system prompt, history, and user text; generation-affecting settings are not included.
- **Independent verification result:** **PASS (static)** for the reviewed keying detail.

### AUD-010 — CI/release gating policy

- **Prior claim:** security workflow now enforces severity policy; release workflow notes security gating.
- **Source evidence:**
  - `.github/workflows/security.yml` `pip-audit` job now blocks on CRITICAL/HIGH.
  - `.github/workflows/security.yml` `secrets` job now blocks on a real gitleaks leak.
  - `continue-on-error` was removed for the blocking behavior.
  - `.github/workflows/release.yml` now contains an explicit note that releases should not be published after a blocking security failure.
  - `.github/workflows/codeql.yml` now has a timeout and a coverage category.
- **Independent verification result:** **PASS (static)** for the policy configuration changes.
- **Critical caveat:** security workflows were **NOT RUN on GitHub** here. A valid YAML and a valid policy statement are not the same as an executed gate. The owner must run the workflow at least once and confirm the result.

### AUD-011 — Windows frozen PDF unverified

- **Prior claim:** unverified; rendering path preserved.
- **Independent verification result:** **NOT RUN / UNVERIFIED** on frozen Windows executable. Library-level PDF rendering uses fpdf2 + uharfbuzz + Vazirmat and is tested in app tests. Frozen Windows PDF remains **UNVERIFIED**, not proven broken.

### AUD-012 — GPU support scope

- **Prior claim:** official = CPU-only; optional Windows/NVIDIA pack; Linux/macOS GPU not provided.
- **Source evidence:** `requirements.txt` installs from the CPU wheel index; `gpu_pack.py` documents the supported platform block; release matrix omits macOS for wheel reasons.
- **Independent verification result:** **PASS (static)** for claim accuracy. Real GPU probe **NOT RUN**.

### AUD-013 — Privacy/network behavior

- **Prior claim:** local-first, not unconditionally offline.
- **Source evidence:** Telegram/Bale, update checks, model downloads, and proxy fetches involve outbound connections; prompts are not sent to a cloud AI service.
- **Independent verification result:** **PASS (static)** for claim accuracy. Real network traffic **NOT RUN**.

### AUD-014 — Test reproducibility

- **Prior claim:** pytest bound unified across manifests (part of AUD-001).
- **Independent verification result:** **PASS (static)**; same change as AUD-001. `constraints.txt` still optional.

### AUD-015 — Screenshots/UI automation

- **Prior claim:** manual screenshots retained; automated smoke capture decision deferred.
- **Independent verification result:** **PASS (static)** for workflow behavior review.

---

## 3. Corrected findings that affect the prior reports

1. **Model catalog count:** the corrected audit’s 15 entries / 9 unverified is incorrect. The real catalog is 14 entries / 8 unverified. The remediation report later reflects the correct number. This verification adopts the source-true number.
2. **Security-workflow test assertions are stale:** `tests/test_security_workflow.py` asserts the old `continue-on-error: true` posture in two tests:
   - `test_pip_audit_runs_on_frozen_file_and_is_not_fatal`
   - `test_gitleaks_is_a_plain_binary_not_the_licensed_action`
   Both fail because the remediation intentionally removed that non-blocking behavior. These test failures are **not** evidence that the remediation is wrong; they are evidence that the test suite still encodes the legacy security posture.
3. **Backup “no-secrets” mode is incomplete:** `include_secrets=False` omits `secret.key` but does not remove secret token values from `settings.json`. This was not captured in the prior remediation reports and must be recorded here.

---

## 4. What was verified by execution

| Check | Method | Result |
|---|---|---|
| Python version | `python --version` | 3.12.0 |
| Model catalog count/flags | import `app.core.model_catalog`, count `ENTRIES` | 14 entries, 6 verified, 8 unverified |
| Dependency install from `requirements-test.txt` | `python -m pip install -r requirements-test.txt` | installed; `pytest 8.4.2` present |
| Pytest collection | `python -m pytest --collect-only -q` | collected; suite is large |
| Targeted model/backup/downloader/order/payment/invoice/migration tests | `python -m pytest -q` with `-k` filter | **PASS**, exit 0 |
| Security-workflow tests | `python -m pytest -q -k test_security_workflow` | **FAIL**, exit 0 overall for the larger run in which they appeared, but the targeted security tests failed on stale assertions |
| Ruff lint | `python -m ruff check .` | **PASS**, 2 fixable unused imports in `model_verify.py` |
| Model integrity tamper probe | `downloader.verify_file` with correct/tampered/wrong hashes | `True` on correct hash; `False` on tampered and wrong hash; tamper/mismatch detected |
| Backup secret handling probe | `create_backup(include_secrets=True/False)` with fake tokens | `secret.key` correctly omitted in no-secrets mode; token values **still present** in `settings.json` |

---

## 5. Decision-relevant conclusions

- The dependency-consistency, security-gating configuration, model integrity verification surface, and backup-explicitness documentation remediations are largely implemented as claimed.
- One documented remediation claim is materially inaccurate: the “no-secrets” backup mode does not strip token values from `settings.json`.
- One prior audit number is wrong: 15 entries / 9 unverified should be 14 entries / 8 unverified.
- One part of the test suite now fails because it asserts the prior non-blocking security posture; that is a maintenance issue in the tests, not a regression in the workflows.
- The highest-risk external validations (full test suite completion, GitHub security workflow execution, frozen Windows PDF, real provider/AI/GPU) remain NOT RUN and cannot be treated as proven.

---

## 6. Source references

- `requirements-dev.txt`, `requirements-test.txt`, `.github/workflows/release.yml`, `.github/workflows/security.yml`, `.github/workflows/codeql.yml`, `.github/workflows/ci.yml`
- `app/core/backup.py`, `app/core/model_diagnose.py`, `app/core/model_verify.py`, `app/core/downloader.py`, `app/core/model_catalog.py`
- `tests/test_security_workflow.py`, `tests/test_model_storage.py`, `tests/test_downloader.py`, `tests/test_backup.py`, `tests/test_model_diagnose.py`, `tests/test_model_catalog.py`, `tests/test_payments.py`, `tests/test_orders.py`, `tests/test_invoice_service.py`
- `audit-output/REMEDIATION_IMPLEMENTATION_REPORT.md`, `audit-output/AUDIT_CORRECTION_AND_VALIDATION.md`, `audit-output/SECURITY_AND_SUPPLY_CHAIN_REPORT.md`, `audit-output/AI_ENGINE_RELIABILITY_REPORT.md`, `audit-output/CROSS_PLATFORM_VALIDATION_REPORT.md`, `audit-output/FINAL_RELEASE_READINESS_REPORT.md`

---

*Status key:* **PASS** = verified by source or executed check with captured exit status. **FAIL** = a specific claim or behavior did not hold under inspection or execution. **PARTIALLY PASS** = the claimed change exists but leaves a real limitation or defect. **NOT RUN** = execution is required and was not performed here. **NOT APPLICABLE** = not relevant to the current state.
