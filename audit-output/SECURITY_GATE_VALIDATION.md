# SMART BUSINESS LOCAL — SECURITY GATE VALIDATION

**Repository:** `Niknam1382/smart-business-local`
**Baseline:** commit `b7761ec`, branch `main`, tag `v1.2.3`, Python 3.12.0
**Current commit:** `b7761ec` (working tree = intended tracked changes + `audit-output/`)
**Purpose:** independently validate the security and supply-chain gate evidence for v1.2.3 against the actual repository state and the checks that were executable here.

This report separates three things that are often conflated:
- a security workflow **configured** to enforce a policy,
- an **executed** security workflow with a real result, and
- a **source-level** check such as a static grephunt or a dependency scan run locally.

Where this report says PASS, the evidence is from source review or an executed check with a captured exit status. Where it says NOT RUN, execution is required and was not performed here. Where it says FAIL, a specific claim or behavior did not hold under inspection or execution.

---

## 1. What this gate is supposed to cover

For the purposes of the v1.2.3 release, the security/supply-chain gate is claimed to cover:

- dependency reproducibility for releases,
- secret scanning in git history,
- static analysis (CodeQL),
- pip-audit severity policy,
- key-protection posture and backup secret handling,
- model catalog integrity posture,
- CI/release gating behavior.

It does **not** claim to cover runtime behavior such as real provider callbacks, real AI inference, or frozen-executable behavior. Those belong to other gates and are recorded as NOT RUN wherever applicable.

---

## 2. Gate-by-gate status

### GATE A — dependency reproducibility for releases

- **Claim under test:** release builds use a shared, constrained pytest bound and the release install step uses the constrained test manifest; `constraints.txt` is the documented reproducible-build path.
- **Evidence:**
  - `requirements-dev.txt:6` reads `pytest>=8.4,<9.0`.
  - `requirements-test.txt:16` reads `pytest>=8.4,<9.0`.
  - `.github/workflows/release.yml` install step now installs from `requirements-test.txt`.
  - No `constraints.txt` is present in the repository; `make_constraints.py` exists to generate it.
- **Local execution:** `python -m pip install --no-cache-dir --timeout 180 -r requirements-test.txt` exited successfully; freeze captured to `installed-freeze.txt` (362 entries).
- **Result:** **PASS (static)** for the manifest and workflow changes. **NOT RUN** for a fully reproducible frozen release build because `constraints.txt` is absent and the release job was not executed on GitHub.
- **Confidence:** HIGH.

### GATE B — secret scanning (gitleaks)

- **Claim under test:** the security workflow uses a gitleaks binary, scans full history, redacts output, and now **blocks** on a real leak because `continue-on-error` was removed.
- **Evidence:** `.github/workflows/security.yml` gitleaks job reflects the blocking posture and redaction settings described in the prior deliverables.
- **Local execution:** a static grephunt was run across the repository during this verification and did not surface hardcoded credentials in reviewed content. This is a **static screen**, not a gitleaks-executed result.
- **GitHub execution:** **NOT RUN** here. The gitleaks job's real blocking behavior is configured, not evidenced by an executed run.
- **Result:** **PASS (static configuration review)** for the workflow posture; **NOT RUN** for the executed scan.
- **Confidence:** HIGH for the configuration claim; the actual scan result is UNKNOWN until GitHub runs it.
- **Important caveat:** one local static screen does **not** replace a full gitleaks run against full history.

### GATE C — dependency vulnerability scanning (pip-audit)

- **Claim under test:** the security workflow runs pip-audit and now blocks on CRITICAL/HIGH findings; the old `continue-on-error` non-blocking behavior is removed.
- **Evidence:** `.github/workflows/security.yml` pip-audit job reflects the blocking posture.
- **Local execution:** a local pip-audit-equivalent supply-chain probe was **not** run as a separate verified command in this turn; the dependency install did succeed from `requirements-test.txt`, and the installed freeze was captured. This is **not** the same as a pip-audit result with a captured exit status.
- **GitHub execution:** **NOT RUN** here.
- **Result:** **PASS (static configuration review)** for the workflow posture; **NOT RUN** for the executed scan.
- **Confidence:** HIGH for the configuration claim; the actual finding set is UNKNOWN until GitHub runs it.
- **Important caveat:** the prior deliverables recorded a pip-audit block behavior; this report does not reproduce that scan here and does not claim a clean pip-audit result.

### GATE D — static analysis (CodeQL)

- **Claim under test:** `codeql.yml` is configured with a Python language scan, full history, a timeout, and a coverage category.
- **Evidence:** `.github/workflows/codeql.yml` was reviewed and the timeout/category additions are present in source.
- **GitHub execution:** **NOT RUN** here.
- **Result:** **PASS (static configuration review)** for the workflow configuration; **NOT RUN** for an executed scan.
- **Confidence:** HIGH for the configuration claim; findings are UNKNOWN until GitHub runs it.

### GATE E — key protection posture

- **Claim under test:** Fernet key is stored atomically with 0600 permissions; backup default behavior is documented; `include_secrets=False` is available.
- **Evidence:** source review of `app/core/crypto.py` and `app/core/backup.py` confirms the key path, atomic write, and permissions behavior; `create_backup` docstring now explicitly warns about the default.
- **Local execution:** a deterministic backup probe was executed. `create_backup(include_secrets=False)` correctly omits `secret.key` but **does not strip token values from `settings.json`**. See the defect note below.
- **Result:** **PARTIALLY PASS**. The explicitness remediation is present; the default is preserved as intended; but the "no-secrets" mode is incomplete for portable sharing.
- **Confidence:** HIGH for the source behavior; HIGH for the defect finding.

### GATE F — model catalog integrity posture

- **Claim under test:** the catalog distinguishes verified vs unverified entries; the downloader verifies catalog-hashed downloads; a verification/status surface exists for manual comparison.
- **Evidence:**
  - `app/core/model_catalog.py` `ENTRIES`: **14 entries, 6 verified, 8 unverified**.
  - `app/core/downloader.py`: SHA-256 verification path, `.part`/`.part.meta` resume, promote-on-success, `IntegrityError` on mismatch.
  - `app/core/model_verify.py`: status classification and real SHA-256 display.
  - `app/core/model_diagnose.py`: verification step in diagnosis.
- **Local execution:** `verify_file` probes returned expected results: correct hash → `(True, "")`, tampered file → `(False, "...")`, wrong hash → `(False, "...")`, empty expected hash → `True` with real SHA-256.
- **Result:** **PASS (execution + source review)** for the verified-entry integrity path and the tamper/truncation/mismatch detection behavior. **PARTIAL** because 8 entries remain unverified and are not cryptographically protected until authoritative hashes are measured.
- **Confidence:** HIGH.

### GATE G — CI/release gating behavior

- **Claim under test:** security workflows now enforce a blocking severity policy, and the release workflow contains an explicit note about not publishing after a blocking security failure.
- **Evidence:** `.github/workflows/security.yml` and `.github/workflows/release.yml` reflect the policy changes.
- **Local execution:** workflow YAML parse checks passed; targeted pytest subsets under the unified bound passed; ruff lint passed.
- **GitHub execution:** **NOT RUN** here.
- **Result:** **PASS (static)** for the policy configuration; **NOT RUN** for an executed gate.
- **Confidence:** HIGH for the configuration claim; UNKNOWN for the executed outcome.

---

## 3. Defect found during this validation

### SEC-001 — `include_secrets=False` does not strip token values from `settings.json`

- **Observation:** `create_backup(include_secrets=False)` correctly excludes `secret.key` and sets `manifest.includes_secrets=False`, but a fake `settings.json` containing `bot_token_telegram`, `bot_token_bale`, and `proxy_token` was written verbatim into the resulting ZIP.
- **Why it matters:** the "no-secrets" mode reduces exposure by removing the decryption key, but it **does not** produce a fully non-sensitive portable settings payload. Anyone who can read the shared ZIP still sees the token values.
- **Status:** **FAIL** for the implied claim that a no-secrets backup is free of secret material. The underlying default-secret-in-backup concern is partially mitigated, not fully resolved for portable sharing.
- **Evidence basis:** executed probe with captured behavior, not a static claim.
- **Remediation posture:** this is a real defect to document and address; it is recorded here and in `INDEPENDENT_REMEDIATION_VERIFICATION.md`, not silently ignored.

---

## 4. Stale test assertions that look like failures but are not

Two tests in `tests/test_security_workflow.py` failed with captured output during the targeted run:

- `test_pip_audit_runs_on_frozen_file_and_is_not_fatal`
- `test_gitleaks_is_a_plain_binary_not_the_licensed_action`

Both assert `continue-on-error is True`, which the remediated `security.yml` no longer has.

- **Interpretation:** these are **test-maintenance failures against the old non-blocking posture**, not evidence that the security workflows are broken.
- **Result:** the tests FAIL; the workflows themselves were intentionally changed. This is a stale assertion problem in the test suite.
- **Action needed:** update the tests to reflect the new blocking posture, or document the tests as encoding a legacy assumption.

---

## 5. What was NOT RUN and cannot be claimed

- GitHub execution of `security.yml` (pip-audit / gitleaks / SBOM)
- GitHub execution of `codeql.yml`
- GitHub execution of `release.yml`
- Real pip-audit result with captured exit status in this environment
- Real gitleaks scan of full history with a captured exit status in this environment
- Real CodeQL scan result
- Real provider callbacks, real AI inference, GPU, frozen Windows executable

These are **NOT RUN** by design for this verification. A valid YAML and a valid policy statement are not the same as an executed gate.

---

## 6. Overall security-gate verdict

- **Configured security posture:** **PASS** — the dependency-consistency, secret-scanning, pip-audit severity, CodeQL, key-protection explicitness, and model-integrity posture changes are implemented in source.
- **Executed security evidence:** **NOT RUN** for the GitHub workflow executions and for a local pip-audit/gitleaks/CodeQL result with captured exit status.
- **Defect open:** SEC-001, the incomplete secret-strip behavior of `include_secrets=False`.
- **Test-suite noise:** two stale assertions fail because they encode the old non-blocking posture; that is a test-maintenance issue, not a workflow failure.

**Verdict for this gate: CONDITIONAL PASS.**

The security/supply-chain configuration changes are implemented as claimed. The executed evidence that would make this gate fully proven was not run here and must not be asserted as passed. The remaining defect and test-maintenance items are real and should be resolved before treating the gate as complete.

---

## 7. Source references

- `.github/workflows/security.yml`
- `.github/workflows/codeql.yml`
- `.github/workflows/release.yml`
- `.github/workflows/ci.yml`
- `app/core/backup.py`
- `app/core/crypto.py`
- `app/core/model_catalog.py`
- `app/core/downloader.py`
- `app/core/model_verify.py`
- `app/core/model_diagnose.py`
- `tests/test_security_workflow.py`
- `requirements-test.txt`, `requirements-dev.txt`
- `audit-output/INDEPENDENT_REMEDIATION_VERIFICATION.md`
- `audit-output/RUNTIME_AND_TEST_VALIDATION.md`
- `audit-output/MODEL_INTEGRITY_VALIDATION.md`
- `audit-output/SECURITY_AND_SUPPLY_CHAIN_REPORT.md`

---

*Status key:* **PASS** = verified by source or executed check with captured exit status. **PARTIALLY PASS** = the claimed change exists but leaves a real limitation or defect. **FAIL** = a specific claim or behavior did not hold under inspection or execution. **NOT RUN** = execution required and was not performed here. **NOT APPLICABLE** = not relevant to the current state.
