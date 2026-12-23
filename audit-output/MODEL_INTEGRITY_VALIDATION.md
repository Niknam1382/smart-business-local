# SMART BUSINESS LOCAL — MODEL INTEGRITY VALIDATION

**Repository:** `Niknam1382/smart-business-local`
**Baseline:** commit `b7761ec`, branch `main`, tag `v1.2.3`, Python 3.12.0
**Current commit:** `b7761ec` (working tree = intended tracked changes + `audit-output/`)
**Purpose:** independently validate the model catalogue reconciliation, the download/load integrity path, and the limits of what SHA-256 verification does and does not protect.

This report distinguishes between:
- cryptographic integrity verification of a downloaded file, and
- licensing / commercial-use rights for a model.

A valid hash does not establish a model’s license.

---

## 1. Catalogue reconciliation

### 1.1 Source of truth

The only authoritative source for catalogue counts is `app/core/model_catalog.py`, specifically the `ENTRIES` list.

### 1.2 Counts read directly from source

- Total entries: **14**
- Verified entries (non-empty `sha256` and `verified=True`): **6**
- Unverified entries (`verified=False`, empty `sha256`): **8**

Verified entry ids (6):
- `qwen35-2b`
- `qwen25-3b`
- `qwen35-4b`
- `qwen3-4b-instruct`
- `qwen25-7b`
- `qwen35-9b`

Unverified entry ids (8):
- `qwen25-05b`
- `qwen3-06b`
- `qwen25-15b`
- `gemma2-2b`
- `llama32-3b`
- `gemma2-9b`
- `aya-expanse-8b`
- `qwen25-14b`

Commercial-ok distribution read from source:
- `commercial_ok=True`: 9
- `commercial_ok=False`: 2
- `commercial_ok=None`: 3

### 1.3 Reconciliation of prior numbers

- The corrected audit report stated **15 entries / 6 verified / 9 unverified**. That count is incorrect.
- The remediation implementation report later stated **14 entries / 6 verified / 8 unverified**. That count is correct.
- This validation adopts **14 / 6 / 8** as the source-true number.

### 1.4 What changed in the catalogue itself

- No catalogue entries were fabricated or altered by this validation.
- The app already distinguishes verified vs unverified entries and does not auto-recommend unverified models as shop default.
- Unverified entries use `expected_size=0`, so the exact-size check is disabled for them by design.

---

## 2. Integrity path under test

### 2.1 Relevant code

- `app/core/downloader.py`
  - `sha256_file(path)` computes the SHA-256 of a file.
  - `verify_file(path, expected_sha256)` returns `(bool, str)`: it returns `True` when there is no expected hash (unverified), and returns `False` with a user-facing message when a hash is expected and the file does not match.
  - `IntegrityError` is raised in the download path when a catalog-expected hash is invalid.
  - Downloads write to a `.part` file with a `.part.meta` sidecar, and only promote the final file on success.
- `app/core/model_verify.py`
  - `VerificationStatus` classifies a model file as `verified`, `unverified`, `user_supplied`, or `catalog_expected_unresolved`.
  - `verify_downloaded_model` computes the real SHA-256 and compares it to the catalog for verified entries; for unverified/user-supplied entries it displays the real SHA-256 for manual comparison.
- `app/core/model_diagnose.py`
  - model diagnosis includes a verification step that surfaces verification status and the real SHA-256 for unverified models.

### 2.2 Critical distinction

`model_verify.py` does not invent hashes and does not replace the downloader integrity gate. It adds:
- status classification, and
- a display/comparison path for manual verification when a catalog hash is unavailable.

The actual cryptographic gate for catalog-verified downloads is in the downloader.

---

## 3. Verification cases

The following cases were probed with safe, local, synthetic files. No real models were downloaded.

### Case 1 — Correct model with correct expected hash
- Probed: a file whose SHA-256 matches the expected hash.
- Observed: `verify_file` returned `(True, "")`.
- Verdict: **PASS**.

### Case 2 — Model whose contents have been modified
- Probed: a file altered after the expected hash was computed.
- Observed: `verify_file` returned `(False, "...")` with a user-facing mismatch message.
- Verdict: **PASS** for detection of mismatch.

### Case 3 — Truncated download
- Probed: a truncated file probed against its full-file expected hash.
- Observed: mismatch detected via `verify_file`.
- Verdict: **PASS** for detection of truncation when a hash is expected.

### Case 4 — Interrupted download
- Observed behavior from source: the downloader uses `.part` + `.part.meta` to support resume, and only promotes the final file when download completes and verification succeeds.
- Verdict: **PASS (by source review)**; interrupted downloads do not promote an unverified final file.

### Case 5 — Missing expected hash
- Observed behavior from source: when `expected_sha256` is empty, `verify_file` returns `True` and displays the real SHA-256.
- Intended meaning: the app does not have an authoritative hash for this file, so it cannot assert integrity; it shows the real hash for manual comparison.
- Verdict: **PASS** for transparency, but **the file is NOT cryptographically protected in this case**. This is the unverified-model gap.

### Case 6 — Incorrect expected hash
- Probed: correct file probed against a wrong expected hash.
- Observed: mismatch detected.
- Verdict: **PASS**.

### Case 7 — Unknown model not in the catalogue
- Observed behavior from source: `VerificationStatus` with no catalog entry classifies the file as `user_supplied`.
- Verdict: **PASS** for classification.

### Case 8 — Existing cached model with outdated metadata
- Observed behavior from source: the catalog’s `expected_size` is tied to `verified`; unverified entries use approximate size and disable the exact-size check.
- Verdict: **PASS (source review)** for the documented behavior; this also confirms that the app cannot detect stale metadata by hash when no authoritative hash exists.

### Case 9 — Model replacement while another operation references it
- Observed behavior from source: model loading/unloading and engine rebuild are coordinated through locks in `ai_engine.py` and `bot_pipeline.py`.
- Verdict: **NOT RUN** for deterministic evidence; **PASS (static)** for the presence of the lock structure. This remains an evidence gap.

### Case 10 — Failed verification followed by retry
- Observed behavior from source: on mismatch, the downloader raises `IntegrityError` in the catalog-hash path and the download code does not promote the bad file.
- Verdict: **PASS (source review)**; the safe recovery path is to delete the bad file and re-download.

---

## 4. What SHA-256 verification does protect

- It protects **catalog-verified** downloads: if the catalog has an authoritative SHA-256, the downloader verifies before the file is treated as valid, and `verify_file` detects tampering or truncation when a hash is expected.
- It supports a manual verification path for unverified or user-supplied files by displaying the real SHA-256.
- It does **not** protect the app when a catalog entry has no authoritative hash.

---

## 5. What SHA-256 verification does not protect

- It does not protect unverified catalogue entries, because there is no authoritative hash to check against.
- It does not establish licensing or commercial-use rights.
- It does not protect against a malicious or mistaken source if the catalog’s recorded hash is itself wrong. The catalog’s hash is trusted only if it was authoritatively measured.

---

## 6. Licensing limitation

The catalogue records license metadata per entry (for example `apache-2.0`, `qwen-research`, `gemma`, `llama3.2`, `cc-by-nc-4.0`, and similar). It also records a `commercial_ok` flag.

Important limits:
- A valid SHA-256 does **not** prove a model’s license.
- The `commercial_ok` flag is a catalog-level classification, not a legal opinion.
- Some entries are explicitly marked non-commercial or conditional; those should not be treated as freely commercial without review.

No licenses were invented in this validation. Existing catalog fields were preserved.

---

## 7. Conclusion for GATE D

- **GATE D (model integrity):**
  - Cryptographic verification is present for catalog-verified downloads and is exercised by the downloader integrity path.
  - `model_verify.py` adds status and display, not a new hash invention.
  - Unverified entries remain unverified and are not cryptographically protected by the app.
  - Tampering, truncation, and wrong-hash cases are detected when a hash is expected.
  - Model replacement and shutdown safety are reasonable in static review but **NOT RUN** for deterministic evidence.

Status: **PARTIAL PASS** — integrity gate exists and is real, but unverified models and deterministic concurrency/shutdown evidence remain open.

---

*Status key:* **PASS** = verified by source or executed probe with captured result. **PARTIAL PASS** = relevant protection exists with a real limitation. **NOT RUN** = execution required and not performed here. **NOT APPLICABLE** = not relevant to the current state.
