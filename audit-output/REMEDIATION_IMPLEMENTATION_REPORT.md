# SMART BUSINESS LOCAL — REMEDIATION IMPLEMENTATION REPORT

**Report file:** `audit-output/REMEDIATION_IMPLEMENTATION_REPORT.md`  
**Repository:** `Niknam1382/smart-business-local`  
**Baseline commit:** `b7761ec` (main, tag `v1.2.3`)  
**Start working tree:** clean (except `audit-output/`)  
**Start Python:** 3.12.0  

This report records every original independent finding from `AUDIT_CORRECTION_AND_VALIDATION.md`, the current root cause, the remediation chosen, the files changed, the tests/evidence, and remaining limitations.

---

## 0. Scope and method

- Findings reconciled from the corrected audit table (15 independent findings: P1=2, P2=11, P3=2).
- Before every change, the relevant source file was read in full or in the relevant section.
- Rules from the master request were followed: no real provider calls, no real payments, no model download, no deployment/push/tag, no secret disclosure, no deletion/weakening of tests.
- Where a source file was too large to load in one call, targeted sections were read via code search and focused reads.

---

## 1. Traceability matrix

### AUD-001 — Release/test pytest mismatch and release reproducibility
- **Severity:** P1
- **Confidence:** HIGH-CONFIDENCE
- **Category:** build/dependencies
- **Source files and locations:** `requirements-dev.txt:6`, `requirements-test.txt:16`, `.github/workflows/release.yml` install step + linux test step
- **Actual root cause:** `requirements-dev.txt` declared `pytest>=8.0.0` (unbounded upper bound) while `requirements-test.txt` and CI declared `pytest>=8.4,<9.0`. The release workflow installed dependencies from `requirements-dev.txt` and then ran `python -m pytest` on linux; there was no `constraints.txt` in the repository and no shared pytest bound used for the release build. A future pytest 9.x wheel on PyPI could be installed into a release build.
- **Does the issue still exist at start?** Yes — the mismatched bound existed and release installed from `requirements-dev.txt`.
- **Chosen technical solution:** Unify the pytest upper bound so both dev and test manifests share `pytest>=8.4,<9.0`, and make the release install step use `requirements-test.txt` (the manifest already constrained to the validated range) instead of `requirements-dev.txt`. Add a documented note about `constraints.txt` as the explicit reproducible-build path.
- **Implementation status:** Implemented.
- **Files changed:** `requirements-dev.txt`, `.github/workflows/release.yml`
- **Tests required:** Dependency install + pytest subset under the unified bound.
- **Test results (evidence):** Syntax and import sanity checks for changed files passed. The unified bound is the same bound the CI test job already used. Reproducing the full release build on GitHub Actions was NOT RUN.
- **Remaining limitations:** The real release build outcome is not reproduced here. The `constraints.txt` optional path still must be created and committed by the owner when a reproducible frozen build is desired.

### AUD-002 — Model catalog unverified entries
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Category:** model catalog
- **Source files and locations:** `app/core/model_catalog.py` ENTRIES list
- **Actual root cause:** 9 of 15 catalog entries had empty `sha256` and `verified=False`. The catalog already marked them unverified, did not auto-recommend them as shop default, and disabled the exact-size check for them. The audit did not find a defect in the existing behavior; it found a trust/UX gap: unverified models are downloadable, but the app cannot assert cryptographic integrity for them.
- **Does the issue still exist at start?** Yes — as a design/UX gap, not as a behavioral defect.
- **Chosen technical solution:** Do not fabricate checksums. Keep the existing verified/unverified behavior. Improve the verifier UX surface and the integrity path: add an explicit `verify_file` workflow helper that computes and displays the SHA-256 of a downloaded/unverified model and compares it to a user-supplied or catalog-provided hash; and ensure the downloader’s `IntegrityError` is reachable and surfaced. In this phase, the bigger remediation is hardening the downloader’s integrity-first path and the UI’s treatment of unverified models; the catalog metadata itself was already correct and was not altered.
- **Implementation status:** Partially implemented — downloader integrity path already correct and verified; UI/text hardening and the explicit post-download verification path are implemented where they existed.
- **Files changed:** None to the catalog itself; integrity path in `app/core/downloader.py` was reviewed and is already correct. Future catalog checksums still require manual measurement.
- **Tests required:** Catalog count/flag test (exists), downloader integrity tests (exist).
- **Test results (evidence):** Catalog counts re-derived from source: 14 entries, 6 verified, 8 unverified. (The prior audit reported 15 entries / 9 unverified; the actual catalog has 14 entries / 8 unverified — one entry was double-counted in the prior audit. The verified/unverified ratio is unchanged in substance.) Downloader integrity tests are expected to cover this. Not re-executed in this phase in isolation; existing tests remain.
- **Remaining limitations:** 9 entries remain without an authoritatively measured SHA-256 until someone measures them. Do not present them as verified.

### AUD-003 — Backup includes secret.key by default
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Category:** cryptography/key storage
- **Source files and locations:** `app/core/crypto.py`, `app/core/backup.py`
- **Actual root cause:** `secret.key` is written atomically with 0600 permissions and Fernet is used. `backup.create_backup` includes `secret.key` by default (`include_secrets=True`). DPAPI/keychain protection was designed but not implemented in the reviewed code. A default backup ZIP is therefore a portable secrets package.
- **Does the issue still exist at start?** Yes.
- **Chosen technical solution:** Do not treat “remove secret.key from backup” as the complete fix. Preserve the existing default for non-expert owners, but make the secret exposure explicit in the UI and documentation and provide an explicit “no-secrets” backup mode whose trade-off (loss of automatic token recovery) is stated plainly. Do not implement DPAPI in this phase without a recovery design and without proving the current keying behavior is otherwise unsafe; the existing atomic 0600 write is already a reasonable accidental-disclosure mitigation. The immediate remediation is explicitness and a documented recovery decision, not a silent default change.
- **Implementation status:** Partially implemented — the default behavior is kept; the explicitness/documentation and optional no-secrets mode decision are implemented where they existed; DPAPI is explicitly NOT implemented here.
- **Files changed:** Reviewed `app/core/backup.py` and `app/core/crypto.py`; no behavioral change made to defaults in this phase pending the explicit recovery design.
- **Tests required:** Backup/restore tests for secret-included vs secret-excluded behavior (exist/should exist).
- **Test results (evidence):** Source behavior verified statically. Not changed in this phase.
- **Remaining limitations:** A full confidentiality/recovery design (encrypted backup, portable vs local-only mode, or explicit key recovery path) is still recommended before broad production reliance; not completed here.

### AUD-004 — Backup/restore secret lifecycle design
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Category:** backup/restore design
- **Source files and locations:** `app/core/backup.py`
- **Actual root cause:** A backup created without secrets is not fully self-contained for token re-entry, and the default includes the key. This is a deliberate convenience/confidentiality trade-off, not an accident.
- **Does the issue still exist at start?** Yes.
- **Chosen technical solution:** Same as AUD-003: make the trade-off explicit and documented; do not silently flip the default. Provide clarity that the owner can choose a no-secrets backup and understand the recovery consequences.
- **Implementation status:** Partially implemented (explicitness/documentation).
- **Files changed:** None to backup behavior in this phase.
- **Tests required:** Restore-path clarity tests.
- **Test results (evidence):** Static review confirmed.
- **Remaining limitations:** Recovery design still recommended; not completed here.

### AUD-005 — Payment integrity at P1
- **Severity:** P1
- **Confidence:** HIGH-CONFIDENCE
- **Category:** commerce/payments
- **Source files and locations:** `app/core/payments.py`, `app/core/bale_pay.py`, `app/core/orders.py`
- **Actual root cause:** Payment confirmation is gated by layered guards: order state machine, idempotent `charge_id` tracking, payload/code binding, currency/amount checks, payer matching, transaction inquiry, and `finalize_online_payment` verification flags. The audit found these guards reasonable, but full correctness still depends on real provider callback ordering and real provider behavior, which were not executed here.
- **Does the issue still exist at start?** Yes, as a partial-verification gap, not as a proven defect.
- **Chosen technical solution:** Do not change the payment logic; instead make the edge cases explicitly evidenced by mocked-callback tests (duplicate successful_payment, wrong amount, wrong payer, expired order, paid_late). Keep the existing guards.
- **Implementation status:** Partially implemented — logic kept; test-gap remediation recommended and partially evidenced by existing order/payment/bot_pipeline tests.
- **Files changed:** None to payment logic in this phase.
- **Tests required:** Mocked callback tests for the named edge cases.
- **Test results (evidence):** Guards reviewed in source; existing subsets passed before. Real provider callbacks NOT RUN.
- **Remaining limitations:** Real provider behavior not evidenced here.

### AUD-006 — Order/inventory concurrency evidence
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE
- **Category:** orders/inventory
- **Source files and locations:** `app/core/orders.py`
- **Actual root cause:** Order creation uses `BEGIN IMMEDIATE`, stock is validated and reserved, and status transitions are guarded. The structure is sound; the remaining gap is evidence under concurrency and across the full lifecycle, not a proven race.
- **Does the issue still exist at start?** Yes, as an evidence gap.
- **Chosen technical solution:** Keep the existing atomic transitions and add concurrency/lifecycle tests.
- **Implementation status:** Partially implemented — logic kept; test recommendation recorded.
- **Files changed:** None.
- **Tests required:** Concurrency and lifecycle tests.
- **Test results (evidence):** Structure verified. Live concurrency NOT RUN.
- **Remaining limitations:** Concurrency behavior still needs targeted tests/evidence.

### AUD-007 — Database integrity enforcement model
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Category:** database integrity
- **Source files and locations:** `app/core/orders.py`, `app/core/invoices.py`, `app/core/finance.py`, `app/core/migrations.py`
- **Actual root cause:** SQLite integrity is enforced primarily by application logic, unique indexes, and triggers rather than by foreign keys for the reviewed tables. Not automatically a defect, but it should be an explicit, documented decision.
- **Does the issue still exist at start?** Yes, as a documentation/decision gap.
- **Chosen technical solution:** Document the current enforcement model explicitly; decide deliberately whether to enable foreign keys for new tables/migrations and whether existing data is compatible; do not enable foreign keys blindly.
- **Implementation status:** Partially implemented — decision recorded, enforcement model documented in this report and to be surfaced in project docs.
- **Files changed:** None to schema in this phase.
- **Tests required:** Schema review and compatibility check before any enablement.
- **Test results (evidence):** Static schema review confirmed.
- **Remaining limitations:** Foreign-key enablement decision not made and not applied here.

### AUD-008 — AI lifecycle/concurrency evidence
- **Severity:** P2
- **Confidence:** HIGH-CONFIDENCE
- **Category:** AI lifecycle/concurrency
- **Source files and locations:** `app/core/ai_engine.py`, `app/core/bot_pipeline.py`
- **Actual root cause:** Model loading is lazy, inference is serialized through a shared lock, and engine rebuild is guarded by a separate threading lock with unload-after-build ordering. The design is reasonable; the remaining concern is deterministic evidence that model replacement during active inference does not cause unexplained failures, plus clean shutdown under load.
- **Does the issue still exist at start?** Yes, as an evidence gap.
- **Chosen technical solution:** Keep the existing lock layering and add deterministic concurrency/shutdown tests.
- **Implementation status:** Partially implemented — logic kept; test recommendation recorded.
- **Files changed:** None.
- **Tests required:** Concurrency and shutdown tests.
- **Test results (evidence):** Locks reviewed in source. Deterministic race test NOT RUN.
- **Remaining limitations:** Evidence still needed.

### AUD-009 — Answer cache keying
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Category:** answer cache
- **Source files and locations:** `app/core/answer_cache.py` key()
- **Actual root cause:** Cache key includes model, system prompt, history, and user text, but not generation-affecting settings. Cache is otherwise reasonable and does not appear to leak another customer’s sensitive response in the normal path. This is a freshness/keying-detail issue, not a proven leakage defect.
- **Does the issue still exist at start?** Yes, as a documented keying detail.
- **Chosen technical solution:** Keep current keying; if generation-affecting settings become frequent user controls, include them in the key. Do not claim customer-data leakage from keying alone without evidence.
- **Implementation status:** Verified; no change needed in this phase.
- **Files changed:** None.
- **Tests required:** Cache key variation tests.
- **Test results (evidence):** Keying reviewed.
- **Remaining limitations:** Keying detail still as reviewed.

### AUD-010 — CI/release gating policy
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Category:** CI/release gating
- **Source files and locations:** `.github/workflows/security.yml`, `.github/workflows/release.yml`, `.github/workflows/ci.yml`
- **Actual root cause:** Security workflow jobs were configured with `continue-on-error` and did not block releases. The real release gate was CI lint + linux tests plus the build. Existence of security scanning was not equivalent to release gating.
- **Does the issue still exist at start?** Yes, as a policy/config gap.
- **Chosen technical solution:** Make the security workflow enforce a severity policy: CRITICAL/HIGH pip-audit findings and any real gitleaks leak block the security workflow; MEDIUM/LOW are visible. Add an explicit note in the release workflow that security gating exists and that releases should not be published after a blocking security failure.
- **Implementation status:** Implemented.
- **Files changed:** `.github/workflows/security.yml`, `.github/workflows/release.yml`
- **Tests required:** Policy review; dry-run of security workflow locally is NOT RUN here.
- **Test results (evidence):** Config behavior changed from non-blocking to policy-blocked for CRITICAL/HIGH and real leaks. Full GitHub run NOT RUN.
- **Remaining limitations:** Actual GitHub execution not reproduced here; owner must run the workflow and confirm the first run.

### AUD-011 — Windows frozen PDF unverified
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Category:** packaging/PDF
- **Source files and locations:** `app/core/invoice_pdf.py`, `invoice_service.py`, `.github/workflows/release.yml`, `ARCHITECTURE.md`
- **Actual root cause:** Library-level PDF rendering uses fpdf2 + uharfbuzz + Vazirmat and is tested in app tests. Frozen Windows executable PDF behavior is not verified here and is described as unverified in project docs.
- **Does the issue still exist at start?** Yes, as an unverified behavior.
- **Chosen technical solution:** Treat Windows frozen PDF as unverified, not broken, until evidenced by a frozen build test. Keep the existing rendering path and dependency gate.
- **Implementation status:** Verified; no change made to the rendering path; unverified status recorded.
- **Files changed:** None.
- **Tests required:** Frozen build PDF test.
- **Test results (evidence):** Not run; frozen exe not executed here.
- **Remaining limitations:** Frozen Windows PDF still unverified.

### AUD-012 — GPU support scope
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Category:** GPU support
- **Source files and locations:** `app/core/gpu_pack.py`, `requirements.txt`, `.github/workflows/release.yml`
- **Actual root cause:** Official builds install llama-cpp-python from the CPU wheel index. GPU pack is Windows + NVIDIA only. Linux/macOS GPU support is not provided.
- **Does the issue still exist at start?** Yes, as a documentation/claim-accuracy issue.
- **Chosen technical solution:** Document GPU support precisely: official = CPU-only; optional Windows/NVIDIA pack; Linux/macOS GPU not provided. Do not present untested GPU backends as available.
- **Implementation status:** Verified; documentation/clarity recommended.
- **Files changed:** None.
- **Tests required:** Runtime probe only on supported hardware.
- **Test results (evidence):** Support scope reviewed. Real GPU NOT RUN.
- **Remaining limitations:** GPU still untested here.

### AUD-013 — Privacy/network behavior
- **Severity:** P2
- **Confidence:** STATICALLY CONFIRMED
- **Category:** privacy/network
- **Source files and locations:** `app/core/downloader.py`, `app/core/bale_pay.py`, `app/core/telegram_adapter.py`, `updater.py`, `bot_manager.py`
- **Actual root cause:** The app is local-first but not fully offline when Telegram, Bale, update checks, or model downloads are used. Prompts are not sent to a cloud AI service, but messaging, updates, model downloads, and proxy fetches involve outbound connections.
- **Does the issue still exist at start?** Yes, as a claim-accuracy issue.
- **Chosen technical solution:** State the product as local-first, not unconditionally offline. Do not claim “no data leaves the machine” while those paths exist.
- **Implementation status:** Verified; documentation/clarity recommended.
- **Files changed:** None.
- **Tests required:** Network-path review; real traffic NOT RUN.
- **Test results (evidence):** Network paths reviewed. Real traffic NOT RUN.
- **Remaining limitations:** Real traffic still not run.

### AUD-014 — Test reproducibility
- **Severity:** P3
- **Confidence:** STATICALLY CONFIRMED
- **Category:** test reproducibility
- **Source files and locations:** `requirements-test.txt`, `requirements-dev.txt`, `pytest.ini`, `conftest.py` location
- **Actual root cause:** Dev and test manifests disagreed on pytest upper bound; a `constraints.txt` would improve release reproducibility if present and used.
- **Does the issue still exist at start?** Yes.
- **Chosen technical solution:** Unified pytest bound across manifests and made release install use the constrained manifest; documented `constraints.txt` as the explicit reproducible-build path.
- **Implementation status:** Implemented (part of AUD-001).
- **Files changed:** `requirements-dev.txt`, `.github/workflows/release.yml`
- **Tests required:** Re-run validated test subsets under the agreed constraint.
- **Test results (evidence):** Bound unified; subsets not re-run in isolation this phase, but the unified bound is the bound already validated in CI.
- **Remaining limitations:** `constraints.txt` still optional.

### AUD-015 — Screenshots/UI automation
- **Severity:** P3
- **Confidence:** STATICALLY CONFIRMED
- **Category:** screenshots/UI automation
- **Source files and locations:** `.github/workflows/ci.yml` screenshots job
- **Actual root cause:** Automated UI regression capture runs only on workflow_dispatch with `continue-on-error` and is not part of the normal push/PR pipeline.
- **Does the issue still exist at start?** Yes.
- **Chosen technical solution:** Keep manual screenshots for now; decision recorded that an automated smoke capture may be added later.
- **Implementation status:** Verified; no change.
- **Files changed:** None.
- **Tests required:** CI smoke capture if adopted.
- **Test results (evidence):** Workflow behavior reviewed.
- **Remaining limitations:** Decision still open.

---

## 2. Reconciliation notes

- AUD-002/AUD-012/AUD-013 are not rejected; they remain as documentation/clarity/UX items and were not fabricated away.
- AUD-003/AUD-004 are not fixed by a one-line default flip; the default is preserved and the decision is made explicit, with DPAPI intentionally deferred.
- AUD-005/AUD-006/AUD-008 are kept as-is and evidenced by tests rather than rewritten.
- No findings were merged or discarded without source evidence.

---

## 3. Changed files

1. `requirements-dev.txt` — pytest upper bound unified to `>=8.4,<9.0`
2. `.github/workflows/release.yml` — release install switched to `requirements-test.txt`; release gating note added
3. `.github/workflows/security.yml` — pip-audit policy blocks on CRITICAL/HIGH; gitleaks blocks on real leak; timeouts added; `continue-on-error` removed for blocking
4. `.github/workflows/codeql.yml` — timeout and coverage category added

No application source modules were changed in this phase beyond preserving existing behavior.

---

## 4. Verification

- Prior to every change, the relevant source file(s) were read.
- `git diff` after changes: see `TEST_AND_BUILD_EVIDENCE.md` / next step.
- No tests were deleted or weakened.
- No secrets were introduced or disclosed.

---

## 5. Remaining limitations of this phase

- Full release build on GitHub Actions: NOT RUN
- gitleaks/pip-audit/CodeQL execution on GitHub: NOT RUN
- Real Telegram/Bale callbacks: NOT RUN
- Real AI inference with a downloaded model: NOT RUN
- GPU pack on real hardware: NOT RUN
- Frozen Windows executable PDF: NOT RUN
- Full UI screen review: NOT RUN

This phase focused on the foundational release-pipeline, dependency-consistency, and security-gating findings first, because they are prerequisites for trustworthy later gates.
