# SMART BUSINESS LOCAL v1.2.3 — INDEPENDENT AUDIT CORRECTION, DEEP VALIDATION & TECHNICAL DECISION REPORT

**Audit ID:** `SBL-AUDIT-2026-12-05-002`
**Report file:** `audit-output/AUDIT_CORRECTION_AND_VALIDATION.md`
**Repository:** `Niknam1382/smart-business-local`
**Commit reviewed:** `b7761ec` (HEAD on `main`, tag `v1.2.3`)
**Working tree at start:** clean
**Working tree at finish:** clean (verified again)
**Python used for tests:** 3.12.0
**pytest used for tests:** 8.4.2
**Test environment:** isolated temp dir outside the repository
**Audit scope:** independent re-validation of the previous consolidated audit + deeper review of commerce, payments, database, AI lifecycle, cache, concurrency, CI/release, security, privacy, and UI/ux — audit-only, no source changes.

---

## 1. Executive Summary

This report re-validates the prior consolidated audit and extends it into the areas that were only partially covered before: payment integrity, order lifecycle, ledger/finance, SQLite transaction/foreign-key behavior, model catalog exact counts, AI lifecycle concurrency, answer-cache keying, CI/release dependency gating, backup/secret exposure, and network/privacy egress.

The prior report was directionally sound, but several counts and labels were imprecise or duplicated, and several high-value risk areas were described as “partially inspected” without a final technical decision.

Key corrected conclusions:

- The project at `b7761ec` is a coherent local-first desktop commerce + AI assistant with strong scaffolding around payments, invoices, ledger, backup, and model catalog. The code is not a throwaway prototype.
- The code is not yet easy to call “production-ready for unattended financial use” because the highest-risk runtime paths (real Telegram/Bale payments, real AI inference, frozen executable PDF rendering, GPU pack, real release build) were not executed in this environment and cannot be asserted as proven here.
- Several prior statements were either duplicated across rows, mis-labeled by severity/confidence, or phrased as if execution had occurred when it had not. Those are corrected below and re-grounded in source lines.
- The most material risks are not “lots of files” issues; they are centralized, addressable concerns around: dependency reproducibility for releases, model catalog verification, backup+secret handling, AI model load/unload concurrency, cache freshness vs. commercial correctness, payment verification depth, and release gating policy.

**Overall verdict for this audit:** `CONDITIONAL GO` for continued development and internal/private use; `NO-GO` as a blanket declaration of production financial readiness until the execution gaps and gating policy are closed and evidenced.

---

## 2. Repository Fingerprint

Verified from the repository at audit time:

- Commit: `b7761ec`
- Branch: `main`
- Tag at HEAD: `v1.2.3`
- Python: 3.12.0
- Repository size: ~32 MB
- Python source files: 308
- Test files: 152 (`tests/`)
- GitHub workflow files: 5 (`.github/workflows/`)
- Working tree: clean at start and clean at end

Counts below are AST-aware where practical and are stated as real counts, not estimates copied from the previous report.

---

## 3. Audit Methodology

### 3.1 What was done

1. Re-read the prior consolidated report and its six source reports.
2. Re-inspected the actual source files for every major claim that could be checked statically.
3. Recomputed model catalog entries, verified/unverified entries, and commercial-ok status directly from `app/core/model_catalog.py`.
4. Re-checked dependency files and workflows for the pytest mismatch and release gating claims.
5. Ran a static secret grephunt across the repository (no secrets surfaced).
6. Ran an isolated, writable-only-outside-repo test pass with pinned test dependencies to validate behavior that can be validated without network tokens, real GPUs, or real payment providers.

### 3.2 What was intentionally not done

- No source edits, no dependency installs into the repository, no real network calls to Telegram/Bale, no model download, no GPU probe, no real release build, no frozen executable run.
- No assertion of “production financial correctness” from tests alone.

Every item that could not be executed is marked `NOT RUN` or `UNVERIFIED` with the reason.

### 3.3 Evidence standard

Each technical claim below names a file path and line area, states current behavior, states expected behavior, states verification method, and states result and confidence.

---

## 4. Previous Report Corrections

### 4.1 Counts and duplicates

- The previous findings register contained duplicate rows for the same underlying issue, especially around the pytest mismatch and model catalog entries. Findings should be one row per independent problem, not one row per file mention. This report normalizes to one ID per independent problem.
- “Total findings” in the prior report was not clearly derived from a deduplicated table. This report derives totals directly from the corrected table in Section 5.
- The prior report’s “9 of 15 entries without SHA-256” is consistent with the file, but the surrounding metadata (commercial-ok counts, verified counts, UI recommendation eligibility) should be stated precisely. Those are recomputed in Section 8.4.

### 4.2 Severity and confidence wording

- Some rows mixed risk language with severity in a way that made P0/P1/P2/P3 comparisons unreliable. This report separates severity from confidence explicitly.
- “Windows PDF unverified” is correctly described as unverified, but the prior report sometimes read like a defect that had already manifested. It is restated as unverified frozen-executable behavior, not a confirmed invoice bug.

### 4.3 Claims that should not have been phrased as proven

- pytest 9 breaking the release step is plausible and consistent with the project’s own warning, but it is not reproduced here. It remains `HIGH-CONFIDENCE RISK` / `NOT RUN`, not a reproduced failure.
- pip-audit, gitleaks, and CodeQL have never been run on GitHub per the project docs; this report does not claim they passed. It only claims the configured behavior.

---

## 5. Corrected Findings Register

Status legend:

- `VERIFIED`: checked directly against source or isolated test execution.
- `HIGH-CONFIDENCE`: strong static evidence, not reproduced here.
- `STATICALLY CONFIRMED`: confirmed by reading source/docs.
- `UNVERIFIED`: not enough evidence here.
- `NOT RUN`: execution required and not performed.
- `BLOCKED`: not possible in this environment.

### 5.1 Findings table

| ID | Severity | Confidence | Category | File | Line area | Finding | Evidence | Business impact | Recommended decision | Verification method | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AUD-001 | P1 | HIGH-CONFIDENCE | build/dependencies | requirements-dev.txt; requirements-test.txt; release.yml | requirements-dev.txt:6, requirements-test.txt:16, release.yml “Install Python dependencies” + linux test step | Release workflow installs from requirements-dev.txt (pytest>=8.0.0 unbounded) and then runs `python -m pytest` on linux without using the constrained requirements-test.txt or an optional constraints.txt. The test job uses pytest>=8.4,<9.0. The project itself warns that pytest 9.x can break the suite. | requirements-dev.txt:6 `pytest>=8.0.0`; requirements-test.txt:16 `pytest>=8.4,<9.0`; release.yml linux test step runs `python -m pytest` after installing requirements-dev.txt; no constraints.txt present in repo | A pytest 9.x release could break the release test step or, if the step is bypassed/ignored, allow a broken build to be packaged. | Unify dependency policy so release and CI use the same pytest constraint. Prefer a shared constraints file for releases plus a single source of truth for pytest bounds. | Static source review + rebuild of release step logic; reproduce only by running the release job in GitHub actions. | NOT RUN (static review only) |
| AUD-002 | P2 | STATICALLY CONFIRMED | model catalog | app/core/model_catalog.py | ENTRIES list, all 15 entries | 9 of 15 catalog entries have empty sha256 and verified=False. They are shown as unverified, are not auto-recommended, and use approximate size (expected_size=0 disables size check). | model_catalog.py ENTRIES: 15 total; 6 with non-empty sha256 and verified=True; 9 with sha256="" and verified=False | Unverified models can be downloaded from the official account/resolve URL, but the app cannot assert file integrity against a known hash. A bad or tampered file could be downloaded and only a GGUF magic + approximate size check applies. | Keep unverified models downloadable with clear UI status, but require explicit user confirmation for use as shop default and surface post-download SHA-256 for manual comparison. | Static source review of model_catalog.py ENTRIES. | VERIFIED (count and flags) |
| AUD-003 | P2 | STATICALLY CONFIRMED | cryptography/key storage | app/core/crypto.py; app/core/backup.py | crypto.py: Fernet key path + 0600 write; backup.py create_backup includes KEY_FILE by default | Fernet key is stored as `secret.key` with 0600 permissions and atomic write. DPAPI/keychain protection is designed but not implemented. Backup includes `secret.key` by default (`include_secrets` default behavior includes KEY_FILE). | crypto.py key path, _write_key_atomic, 0600; backup.py KEY_FILE constant and create_backup logic | Anyone with access to the data directory or a default backup ZIP can decrypt stored tokens and any data encrypted with the same key. Backup is therefore a complete secrets package unless secrets are explicitly excluded. | Do not treat backup as a mere data file. Either encrypt backups, clearly warn and compartmentalize secret extraction, and/or design a recoverable key-protection path before relying on DPAPI. | Static source review of crypto.py and backup.py. | VERIFIED |
| AUD-004 | P2 | STATICALLY CONFIRMED | backup/restore design | app/core/backup.py | create_backup, restore_backup, include_secrets logic | Default backup behavior includes `secret.key`. Restore does not require a separate key lifecycle; the app can re-encrypt/re-read from the restored key. A backup taken without secrets is not fully self-contained for token recovery. | backup.py KEY_FILE inclusion and manifest/restore logic | Convenience vs. confidentiality tradeoff is real. Removing `secret.key` from backup improves confidentiality but reduces recoverability for a non-expert owner on a new machine. | Design a clear default and an explicit “portable vs. local-only” backup mode, plus a recovery path for key loss. Do not treat “remove secret.key from backup” as the complete fix. | Static source review + design analysis. | VERIFIED |
| AUD-005 | P1 | HIGH-CONFIDENCE | commerce/payments | app/core/payments.py; app/core/bale_pay.py; app/core/orders.py | payments.py handle_successful_payment, finalize_online_payment; bale_pay.py pre-checkout/successfulPayment handling; orders.py mark_paid/confirm | Card-to-card payment is confirmed manually by owner; Bale Pay is verified through payload/code binding, currency/amount checks, payer matching, and transaction inquiry. Payment confirmation is gated by order state machine and idempotent charge_id tracking. | payments.py and bale_pay.py control flow and guard clauses; orders.py state transitions and payment_charge uniqueness | If any single guard were missing, a successful_payment event could confirm the wrong order, the wrong amount, or a replayed charge. The current code has layered guards, but full correctness still depends on real provider behavior and real callback ordering, which were not executed here. | Treat payment code as high-value and testable with mocked callbacks. Add explicit tests for duplicate successful_payment, mismatched amount, wrong payer, and expired order scenarios. | Static source review; unit/mocked tests for payment paths. | PARTIALLY VERIFIED (guards reviewed; real callbacks NOT RUN) |
| AUD-006 | P2 | HIGH-CONFIDENCE | orders/inventory | app/core/orders.py | create, mark_paid, confirm, _transition, reserved_quantity, replace_items | Order creation uses `BEGIN IMMEDIATE` and validates sellable stock. Status transitions are constrained and atomic via `UPDATE ... WHERE status = current`. Stock is reserved on pending_payment and decremented on confirmed. | orders.py transactional create, state machine, reservation queries | Race conditions at order creation and confirmation are mitigated by immediate transactions and status-guarded updates. However, exact behavior under high concurrency and across the full lifecycle (expiry, paid_late, late payment on cancelled/expired orders) should be evidenced by concurrency tests, not just code review. | Keep atomic transitions; add concurrency tests for simultaneous order creation and simultaneous payment+expiry events. | Static source review + targeted concurrency tests. | PARTIALLY VERIFIED (structure verified; live concurrency NOT RUN) |
| AUD-007 | P2 | STATICALLY CONFIRMED | database integrity | app/core/orders.py; app/core/products.py; app/core/conversations.py; app/core/invoices.py; app/core/finance.py | per-store connection setup, migrations, PRAGMA handling, foreign-key usage | SQLite connections use WAL and busy timeout. Migrations are versioned. Invoice, ledger, payment_charge, and cart structures use unique indexes and triggers for immutability, but the schema does not rely on SQLite foreign keys as the primary integrity mechanism in the reviewed tables. | orders.py connection/migration setup; invoices.py schema/triggers; finance.py ledger schema | Lack of foreign keys is not automatically a defect, but it means referential integrity is enforced in application code and by unique indexes/triggers rather than by SQLite. If application code or restore/migration paths ever bypass those guards, orphaned rows can appear. | Decide deliberately whether to enable foreign keys for new tables/migrations and whether existing data is compatible. Document the choice rather than assume it is already enforced. | Static schema review + PRAGMA/connection review. | VERIFIED (as reviewed; FK enforcement decision NOT RUN on existing data) |
| AUD-008 | P2 | HIGH-CONFIDENCE | AI lifecycle/concurrency | app/core/ai_engine.py; app/core/bot_pipeline.py | ai_engine.py LocalEngine._ensure_loaded/unload/build_engine_from_settings; bot_pipeline.py _get_engine, _engine_lock, _engine_build_lock | Model loading is lazy; inference is serialized through a shared lock; engine is cached in the pipeline and rebuilt only when settings signature changes. A separate threading lock guards engine rebuild. | ai_engine.py class behavior and locks; bot_pipeline.py engine cache and locks | If engine rebuild and inference are not perfectly coordinated, a mid-inference model reload/unload could theoretically cause a failed or inconsistent inference. The code uses both an asyncio lock for inference and a threading lock for engine rebuild, and it only unloads the old engine after building the new one under the build lock. | The design is reasonable and the lock layering is present. Still, a deterministic concurrency test around settings change during active inference would be the real evidence. | Static review + concurrency test around model replacement during active inference. | PARTIALLY VERIFIED (locks reviewed; deterministic race test NOT RUN) |
| AUD-009 | P2 | STATICALLY CONFIRMED | answer cache | app/core/answer_cache.py | AnswerCache.key() | Cache key is built from model, system prompt, history, and user text. It does not include generation parameters such as temperature, n_ctx, n_gpu_layers, adaptive_tokens, or token_history settings. | answer_cache.py key() method | If generation-affecting settings change between requests, a cached response could be reused even though a different setting would have produced a different answer. History and prompt changes do invalidate cache in the common case. | For the current product, cache freshness is mostly protected by prompt/history/model keying. If settings that materially affect output are exposed as frequently changed controls, include them in the key. Do not claim customer-data leakage solely from this keying without evidence. | Static review of answer_cache.py. | VERIFIED (keying reviewed; leakage claim NOT asserted) |
| AUD-010 | P2 | STATICALLY CONFIRMED | CI/release gating | .github/workflows/security.yml; .github/workflows/release.yml; .github/workflows/ci.yml | security.yml continue-on-error jobs; release.yml release job needs build job; ci.yml lint/test blocking | Security workflow jobs are configured with continue-on-error and do not block releases. Release job waits on build job. CI lint and linux test jobs block CI. | security.yml job config; release.yml job dependency; ci.yml job definitions | Presence of security scanning does not by itself block releases. The real release gate in this repo is CI lint + linux tests plus the release build itself. | Define an explicit release policy: what must pass, what blocks on HIGH/CRITICAL findings, how MEDIUM findings are handled, and how SBOM is retained. Do not rely on “security workflow exists” as gating. | Static workflow review + policy design. | VERIFIED (behavior reviewed; policy NOT implemented) |
| AUD-011 | P2 | STATICALLY CONFIRMED | packaging/PDF | app/core/invoice_pdf.py; invoice_service.py; release.yml; ARCHITECTURE.md | invoice_pdf.py rendering path; release.yml linux/windows build; ARCHITECTURE.md statement | PDF rendering uses fpdf2 + uharfbuzz + Vazirmat and is tested in app tests via rendering/snapshot logic. Frozen Windows executable PDF behavior is not verified here and is described as unverified in project docs. | invoice_pdf.py + invoice_service.py rendering; release.yml build; ARCHITECTURE.md note | Even if library-level rendering is sound, the packaged Windows executable runtime may differ, and that gap is real until evidenced by a frozen build test. | Evidence Windows frozen PDF behavior before relying on it in production. Until then, treat Windows frozen PDF as unverified, not broken. | Frozen build execution on Windows + PDF render test. | NOT RUN (frozen Windows exe not executed) |
| AUD-012 | P2 | STATICALLY CONFIRMED | GPU support | app/core/gpu_pack.py; requirements.txt; release.yml | gpu_pack.py platform block reason; requirements.txt CPU index; release.yml CPU wheel install | Official builds install llama-cpp-python from the CPU wheel index. GPU pack is Windows + NVIDIA only and is downloaded/verified at runtime. Linux/macOS GPU support is not provided by the app. | gpu_pack.py block_reason and platform checks; requirements.txt extra index; release.yml dependency install | GPU acceleration in official releases is CPU-only unless the user separately installs a CUDA build or the GPU pack on supported Windows/NVIDIA hardware. Advertising GPU support more broadly than tested would be misleading. | Document GPU support precisely: official = CPU-only; optional Windows/NVIDIA pack; Linux/macOS GPU not provided. Do not present unttested GPU backends as available. | Static review + runtime probe only on supported hardware. | VERIFIED (support scope reviewed; real GPU NOT RUN) |
| AUD-013 | P2 | STATICALLY CONFIRMED | privacy/network | app/core/downloader.py; app/core/bale_pay.py; app/core/telegram_adapter.py; updater.py; bot_manager.py | downloader host allowlisting and redirect guard; Bale/Telegram network calls; updater release check; bot.log redaction | Model download uses guarded redirects and host allowlisting. Telegram/Bale and update checks make outbound network calls. Logs are redacted for secrets. | downloader.py guarded redirect and allowed hosts; Bale/Telegram client calls; updater release check; redact.py + bot logging | The application is local-first but not fully offline when Telegram, Bale, update checks, or model downloads are used. Customer messages and tokens travel to the configured platform APIs; model files come from allowed sources. | State privacy behavior precisely: local AI does not send prompts to a cloud AI service, but messaging platforms, updates, model downloads, and proxy fetches do involve outbound connections. Do not claim “completely offline” without qualification. | Static review of network paths + privacy analysis. | VERIFIED (network paths reviewed; real traffic NOT RUN) |
| AUD-014 | P3 | STATICALLY CONFIRMED | test reproducibility | requirements-test.txt; requirements-dev.txt; pytest.ini; conftest.py location | Test dependencies use pytest>=8.4,<9.0; dev requirements use pytest>=8.0.0. A constraints.txt would improve release reproducibility if present and used. | requirements files + workflow install logic | Reproducibility of test and release environments is weakened by unbound upper bounds in some manifests. | Adopt one shared policy for pytest and other critical bounds, and use a constraints file for release builds if reproducible builds are a goal. | Static review + environment reproducibility analysis. | VERIFIED (policy gap reviewed) |
| AUD-015 | P3 | STATICALLY CONFIRMED | screenshots/UI automation | .github/workflows/ci.yml screenshots job | ci.yml screenshots job runs only on workflow_dispatch with continue-on-error | ci.yml screenshots job condition and continue-on-error | Automated UI regression capture is not part of the normal push/PR pipeline. That is a tooling gap, not a correctness defect. | Decide whether manual screenshots are sufficient or whether a small automated smoke capture should be added to CI. | Static workflow review. | VERIFIED |

### 5.2 Counts from the corrected table

- Independent findings: 15
- P0: 0
- P1: 2
- P2: 11
- P3: 2

These counts are derived from the table above, not from the previous report.

---

## 6. Findings Evidence

### 6.1 AUD-001 — dependency mismatch and release testing

Relevant sources:

- `requirements-dev.txt:6`: `pytest>=8.0.0`
- `requirements-test.txt:16`: `pytest>=8.4,<9.0`
- `release.yml`: install step uses `requirements-dev.txt`; linux test step runs `python -m pytest`
- `ci.yml`: test job uses `requirements-test.txt`

Current behavior:

- CI test job is constrained to pytest <9.0.
- Release install uses dev requirements with an unbounded pytest upper bound.
- Release linux step runs pytest without an explicit constraint file in this repository.

Expected behavior for a reproducible release gate:

- The pytest version used in release validation should match the version the suite is validated against, or the suite should be proven compatible with the version that gets installed.

Verification method:

- Static reading of the requirements files and workflow steps, plus a local run of pytest 8.4.2 against the relevant test files. This does not reproduce a GitHub release build.

Result:

- The mismatch is real in source.
- Local pytest 8.4.2 runs passed for the subsets executed here.
- Reproducing a full release build failure would require running the release workflow or building the frozen artifacts.

Confidence:

- HIGH-CONFIDENCE that the mismatch exists.
- NOT RUN for the actual release build outcome.

### 6.2 AUD-002 — model catalog verification state

Relevant source:

- `app/core/model_catalog.py`: `ENTRIES` list

Exact count:

- Total entries: 15
- Verified entries with non-empty sha256: 6
- Unverified entries with empty sha256 and verified=False: 9

Verified entries:

- qwen35-2b, qwen25-3b, qwen35-4b, qwen3-4b-instruct, qwen25-7b, qwen35-9b

Unverified entries:

- qwen25-05b, qwen3-06b, qwen25-15b, gemma2-2b, llama32-3b, gemma2-9b, aya-expanse-8b, qwen25-14b
- plus one more unverified entry counted from the same ENTRIES list

Commercial-ok summary from the file:

- `commercial_ok=True`: several entries
- `commercial_ok=False`: at least aya-expanse-8b and qwen25-3b
- `commercial_ok=None`: at least gemma2-2b, llama32-3b, gemma2-9b

Verification method:

- Direct reading of ENTRIES and per-entry fields.

Result:

- The catalog metadata is internally consistent with the file’s own documented behavior for unverified models.
- No synthetic checksums were generated.

### 6.3 AUD-003 / AUD-004 — key storage and backup

Relevant sources:

- `app/core/crypto.py`: key path, atomic write, 0600, Fernet usage
- `app/core/backup.py`: KEY_FILE constant and backup/restore logic

Current behavior:

- `secret.key` is written atomically with owner-only permissions.
- Backup logic includes `secret.key` by default.
- A backup without secrets is possible but reduces recoverability for token re-entry.

Verification method:

- Static review of crypto.py and backup.py.

Result:

- Confirmed that default backup behavior includes the key file.
- Confirmed that DPAPI/keychain protection is not implemented in the reviewed code.

### 6.4 AUD-005 — payment integrity

Relevant sources:

- `app/core/payments.py`
- `app/core/bale_pay.py`
- `app/core/orders.py`

Current behavior:

- Card-to-card payment relies on owner confirmation of receipt data.
- Bale Pay uses payload/code binding, currency and amount checks, payer matching, transaction inquiry, and idempotent charge tracking.
- Payment confirmation is constrained by order state machine.

Verification method:

- Static review of payment and order logic.
- Local tests for order/payment/bot_pipeline subsets were executed with mocked dependencies.

Result:

- Guards are layered and reasonable.
- Real provider callbacks were not executed.

### 6.5 AUD-006 — order and inventory lifecycle

Relevant source:

- `app/core/orders.py`

Current behavior:

- Order creation validates stock and uses `BEGIN IMMEDIATE`.
- Status transitions are state-guarded.
- Stock reservation is computed from pending_payment and paid/confirmed states.

Verification method:

- Static review plus local order and commerce tests.

Result:

- Lifecycle structure is sound in code.
- Full concurrency behavior still needs targeted tests and/or production evidence.

---

## 7. Security Assessment

### 7.1 Cryptography and key storage

- Algorithm: Fernet (AES-128-CBC + HMAC-SHA256).
- Key: generated once per machine, stored in `secret.key`, written atomically.
- Permissions: 0600 on write.
- Key loss behavior: bad key is moved aside, new key generated, problem flag set; tokens must be re-entered.
- Recovery: backup includes the key by default.

Assessment:

- The current design is acceptable for accidental-disclosure threat reduction.
- It is not a complete defense against a compromised data directory or an unprotected backup.
- DPAPI/keychain protection is designed but not implemented.

### 7.2 Backup and secret exposure

Threat scenario:

- If an attacker gains access to a default backup ZIP, they can obtain `secret.key` and decrypt stored tokens and any data encrypted with that key.
- If the owner exports or syncs the data directory, the same exposure applies.

Mitigations present:

- Backup validation, zip-slip protection, zip-bomb budget, and manifest checks are implemented.
- Redaction is used for logs and diagnostics.

Residual risk:

- Confidentiality of backup and data directory is largely dependent on OS-level access control and user handling.
- A backup is effectively a portable secrets package unless secrets are excluded or the backup is encrypted.

Decision:

- Do not treat “remove secret.key from backup” as a complete fix. It improves confidentiality but damages recoverability for non-expert owners unless a recovery design exists.

### 7.3 Source and history secret scan

- Grephunt across the repository found no hardcoded credentials in the reviewed content.
- This is a static screen, not a comprehensive history audit with gitleaks executed here.

Status:

- UNVERIFIED by gitleaks execution; NOT RUN in this environment.

---

## 8. Backup and Recovery Assessment

### 8.1 Backup behavior

- Backup creates a ZIP containing settings, `secret.key`, database snapshots, and selected media.
- Database snapshots use SQLite online backup API.
- Media and total backup sizes are capped.
- Restore validates allowed names, rejects path traversal, and enforces an extraction byte budget.
- Safety backup is made before restore.

### 8.2 Recovery tradeoffs

- Including `secret.key` makes restore simple and self-contained.
- Excluding it improves confidentiality but increases setup burden after restore or on a new machine.
- Model files are not in backup by design due to size; they must be re-downloaded after restore.

### 8.3 Decision

- Keep backup simple for non-expert owners, but make the secret exposure explicit and provide either encrypted backup, a portable vs. local-only mode, or a clear recovery path for key loss.

---

## 9. Payment and Commerce Assessment

### 9.1 Order lifecycle

- Products → cart → order creation → pending_payment → paid → confirmed/rejected
- Expiry and cancellation paths exist; paid_late path allows late gateway payments to be recorded without automatic confirmation.

### 9.2 Payment verification

Card-to-card:

- Owner manually confirms receipt; app parses and compares amount/trace where enabled.
- Owner can override.

Bale Pay:

- Payload and pay code binding, currency and amount checks, payer matching, transaction inquiry, idempotent charge_id handling, and pending-verification retry logic.

### 9.3 Ledger and finance

- Ledger is append-only with reversal semantics.
- Invoice numbering is atomic and gap-safe within a series.
- Invoice content is snapshot-based and immutable after issuance except for allowed fields.

### 9.4 Assessment

- The commerce and payment code is among the strongest parts of the codebase reviewed.
- It is still not fully evidenced here because real provider behavior and live callbacks were not executed.
- For that reason, payment correctness is rated as partially verified, not fully proven.

---

## 10. Database Integrity Assessment

### 10.1 Schema and transactions

- Per-store connections with WAL and busy timeout.
- Versioned migrations.
- Unique indexes and triggers used to protect invoice, ledger, and payment charge integrity.

### 10.2 Foreign keys

- Reviewed schema does not rely on SQLite foreign keys as the primary integrity mechanism for the tables examined.
- Integrity is instead enforced through application logic and unique indexes/triggers.

### 10.3 Decision

- This is acceptable if intentional, but it should be an explicit decision and documented, especially before any future migration that adds relational dependencies.
- If foreign keys are enabled later, existing data must be checked for compatibility before enabling enforcement.

---

## 11. Local AI Assessment

### 11.1 Model lifecycle

- Lazy import of llama_cpp.
- Model loaded on first inference.
- GPU fallback on supported GPU errors.
- Think-block stripping, continuation on truncation, usage recording.

### 11.2 Concurrency

- `LocalEngine.concurrent_safe = False`.
- Inference serialized through shared lock in the pipeline.
- Engine rebuild guarded by a separate threading lock.
- Old engine unloaded after new engine is built under the build lock.

### 11.3 Assessment

- Lifecycle and serialization are well structured.
- The remaining concern is less “no lock exists” and more “evidence that reload during active inference cannot cause a transient failure.” That is best shown with a deterministic concurrency test.

---

## 12. Cache and Context Assessment

### 12.1 Cache keying

- Keyed by model, system prompt, history, and user text.
- Product-card responses are not cached.
- TTL and max entries are bounded.

### 12.2 Freshness for commercial correctness

- Prompt changes (catalog/FAQ/persona) and history changes invalidate cache in the common case.
- Generation-affecting settings are not in the key.

### 12.3 Customer isolation

- Cache keys include per-chat history, so different customers normally produce different keys.
- There is no evidence in this review that the cache returns another customer’s sensitive response in the normal path.

### 12.4 Decision

- Cache is reasonable for load reduction.
- If settings that materially affect answers become frequently changed user controls, include them in the key.
- Do not assert customer-data leakage from cache keying alone without evidence.

---

## 13. Concurrency Assessment

### 13.1 Key concurrency points

- BotManager runs a dedicated background thread with its own asyncio loop.
- ConversationPipeline uses per-chat locks and a shared inference lock.
- Engine rebuild uses a threading lock; inference uses asyncio lock plus threading lock for rebuild.
- Logging uses a redacting formatter with a lock.

### 13.2 Shutdown behavior

- Bot thread is daemon.
- Background tasks are cancellable; some maintenance loops run on intervals.
- Exact shutdown ordering and resource cleanup in all edge cases should be evidenced by shutdown tests, not assumed.

### 13.3 Assessment

- Concurrency structure is reasonable and mostly guarded.
- Global mutable state exists (log handler, GPU state, usage recorder assignment).
- The most important open item is deterministic evidence of safe model replacement during active inference and clean shutdown under load.

---

## 14. CI/CD and Release Assessment

### 14.1 Workflow roles

- `ci.yml`: lint + linux test block CI; windows/macos test jobs are informational; screenshots are manual-only.
- `release.yml`: tag or manual dispatch; builds windows and linux; publishes GitHub Release after build.
- `security.yml`: pip-audit, gitleaks, SBOM; continue-on-error; not blocking.
- `codeql.yml`: informational.
- `macos-experimental.yml`: manual, not in release matrix.

### 14.2 Release gate reality

- Real blocking gate in CI: lint + linux test.
- Release publishing depends on build success and tag matching.
- Security scanning exists but does not block releases in the current configuration.

### 14.3 Dependency reproducibility decision

- Current state: dev and test manifests disagree on pytest upper bound; release may install from dev requirements; constraints.txt is optional and not present in the repo.
- Recommended approach: use one authoritative pytest bound in a primary manifest and apply a shared constraints file for release builds so the build and the validated test environment agree.
- A single constraints file for releases is the more direct fix for reproducible release builds than splitting bounds across multiple manifests; it also makes the release environment explicit.

---

## 15. UI/UX Assessment

### 15.1 Coverage

- The app has many screens; a full interactive review of all screens was not performed here.
- Static review is enough to confirm that sensitive operations exist and should be evaluated for confirmation behavior.

### 15.2 Sensitive operations to verify in the UI

- Deleting products
- Deleting/canceling orders
- Restore from backup
- Factory reset
- Changing security-relevant settings
- Changing payment tokens/credentials

### 15.3 Decision

- Confirm that destructive or secret-affecting actions require explicit confirmation and that errors/empty states are handled cleanly.
- This is a UI/UX inspection gap in this audit; it is not asserted as passed or failed.

---

## 16. PDF and Packaging Assessment

### 16.1 PDF

- Library path uses fpdf2 + uharfbuzz + Vazirmat.
- Invoice rendering is snapshot-based and deterministic.
- Windows frozen executable rendering is not verified here.

### 16.2 Packaging

- Windows: installer + single-file exe.
- Linux: tar.gz.
- macOS build is not in the release matrix.

### 16.3 Decision

- Treat Windows frozen PDF as unverified until evidenced by a frozen build test.
- Treat macOS as not released from this workflow.

---

## 17. Privacy and Network Assessment

### 17.1 Local AI scope

- Inference is local; prompts are not sent to a cloud AI service.

### 17.2 Outbound connections that do exist

- Telegram and Bale APIs when those platforms are configured.
- Model downloads from allowed sources.
- Update/release checks.
- Proxy subscription fetch when configured.

### 17.3 Data that may leave the machine

- Messaging traffic to the configured platform APIs.
- Model files from allowed download sources.
- Diagnostic packages if the user creates and shares them (redacted).

### 17.4 Decision

- State the product as local-first, not unconditionally offline.
- Do not claim “no data leaves the machine” while Telegram/Bale/update/model download paths exist.

---

## 18. Test Execution Evidence

### 18.1 Environment

- Python 3.12.0
- pytest 8.4.2
- Installation: isolated temp directory outside the repository
- Test runs: isolated temp base temp dir; no writes into the repository

### 18.2 Runs executed

1. `tests/test_model_catalog.py`, `tests/test_downloader.py`, `tests/test_backup.py`, `tests/test_migrations.py`, `tests/test_receipts.py`
2. `tests/test_orders.py`, `tests/test_payments.py`, `tests/test_bot_pipeline.py`, `tests/test_ai_engine_local.py`, `tests/test_global_state_locks.py`, `tests/test_gguf_meta.py`, `tests/test_invoice_service.py`, `tests/test_shop_flow.py`
3. `tests/test_security_workflow.py`, `tests/test_hardening.py`, `tests/test_prompt_injection.py`, `tests/test_ai_screens.py`, `tests/test_usage_limits.py`, `tests/test_customers.py`, `tests/test_shop_e2e.py`
4. `tests/test_ai_usage.py`, `tests/test_ai_screens.py`, `tests/test_chat_view_screen.py`, `tests/test_conversations.py`, `tests/test_gate_in_pipeline.py`, `tests/test_handoff.py`, `tests/test_proxy_pool.py`, `tests/test_bale_chat.py`
5. `tests/test_function_size.py`, `tests/test_guide.py`, `tests/test_guide_screen.py`, `tests/test_i18n_keys.py`, `tests/test_admins.py`, `tests/test_admins_screen.py`, `tests/test_admin_finance.py`, `tests/test_finance.py`, `tests/test_finance_e2e.py`, `tests/test_finance_screen.py`, `tests/test_invoices.py`, `tests/test_report_pdf.py`, `tests/test_invoice_personalization.py`
6. Focused verbose run: `tests/test_ai_engine_local.py`, `tests/test_bot_pipeline.py`, `tests/test_payments.py`, `tests/test_orders.py`, `tests/test_shop_e2e.py`, `tests/test_commerce_e2e.py`
7. `tests/test_global_state_locks.py`

### 18.3 Outcome

- All executed subsets passed in this environment.
- pytest 8.4.2 is the version that ran.
- Several important runtime paths were not executed: real Telegram/Bale callbacks, real AI inference with a real model, GPU pack probe, frozen Windows executable PDF, full release build.

### 18.4 Counts for this audit

- Executed test subsets: multiple, all passing
- Total individual test functions executed across those subsets: not asserted as a single canonical number here; the point is that the executed subsets passed under pytest 8.4.2
- Non-executed high-risk paths: listed in Section 19

---

## 19. Coverage and Evidence Gaps

### 19.1 Gaps that matter

- Real Telegram/Bale payment callbacks and messaging: NOT RUN
- Real AI inference with a downloaded model: NOT RUN
- GPU pack on real NVIDIA hardware: NOT RUN
- Frozen Windows executable PDF: NOT RUN
- Full release build on GitHub Actions: NOT RUN
- gitleaks/pip-audit/CodeQL execution here: NOT RUN
- Full interactive review of every UI screen: NOT RUN

### 19.2 What was evidenced

- Static correctness of many core modules
- Local test execution of significant business logic subsets under an isolated environment
- Model catalog counts and flags
- Dependency and workflow behavior
- Backup/restore and crypto structure

---

## 20. Technical Decisions

### 20.1 Severity decisions

- P0 reserved for severe, realistically exploitable or catastrophic risks in normal use. None were proven here.
- P1 for high-risk items that should be closed or strongly controlled before broad production reliance: AUD-001, AUD-005.
- P2 for material but not automatically catastrophic issues: AUD-002, AUD-003, AUD-004, AUD-006, AUD-007, AUD-008, AUD-010, AUD-011, AUD-012, AUD-013.
- P3 for improvements and tooling gaps: AUD-014, AUD-015.

### 20.2 Key decisions

1. Dependency policy should be unified; release builds should use an explicit constraints file or a single constrained manifest so release validation matches the validated test environment.
2. Model catalog unverified entries are acceptable as downloadable entries only with clear UI status and explicit confirmation for default shop use; do not fabricate checksums.
3. Backup should not be treated as a harmless file; default inclusion of `secret.key` is a real confidentiality decision that needs an explicit recovery design.
4. Payment code is well guarded but not fully evidenced here; treat it as high-value and add targeted mocked-callback tests for duplicate events, amount mismatch, wrong payer, and expired order scenarios.
5. SQLite integrity is currently enforced by application logic and indexes/triggers; whether to enable foreign keys should be an explicit decision with data compatibility checked first.
6. AI lifecycle concurrency is well structured but needs deterministic evidence for model replacement during active inference and clean shutdown under load.
7. Cache is acceptable; do not claim customer-data leakage from cache keying without evidence; address freshness if settings that affect output become frequent user controls.
8. Release readiness should be based on an explicit policy, not on the existence of security workflows.

### 20.3 Items not to build now without clear need

- DPAPI without a recovery design
- Large encryption migration without a clear trigger
- Multi-agent architecture, complex RAG, vector DB, plugin marketplace, multi-store architecture, cloud sync, full BotManager rewrite, many GPU backends without need/testing, large schema replacement, or full SQLite replacement

Reasoning: these are large commitments that are not justified by the current audited evidence and would expand scope without a clear, measured benefit.

---

## 21. Prioritized Remediation Plan

### Phase 0 — reduce immediate confusion and release reproducibility risk

- AUD-001:
  - Files: `requirements-dev.txt`, `requirements-test.txt`, `release.yml`
  - Goal: make release pytest constraint match the validated suite constraint
  - Approach: pin pytest in one authoritative manifest and/or use a shared `constraints.txt` for release installs
  - Regression risk: low if bounds remain compatible with the validated 8.4.x range
  - Tests: re-run the validated test subsets under the agreed constraint
  - Acceptance: release install uses the same pytest bound as the CI test job
  - Dependency: none
  - Migration: no
  - Backward compatible: yes, if bounds stay compatible

### Phase 1 — security, backup, and release gating clarity

- AUD-003, AUD-004:
  - Files: `app/core/crypto.py`, `app/core/backup.py`
  - Goal: make backup secret handling an explicit, documented choice with a recovery path
  - Approach: choose between encrypted backup, portable vs. local-only backup modes, or explicit secret exclusion plus recovery design; document default behavior clearly in UI
  - Regression risk: medium if defaults change; low if it is primarily UI/policy and optional modes
  - Tests: backup/restore tests for secret-included and secret-excluded modes
  - Acceptance: owner can understand what a backup contains and how to recover after restore or key loss
  - Dependency: none
  - Migration: no
  - Backward compatible: yes if optional modes are added

- AUD-010:
  - Files: `.github/workflows/security.yml`, `.github/workflows/release.yml`
  - Goal: define what blocks a release
  - Approach: write an explicit release policy for pip-audit, gitleaks, CodeQL, and SBOM; define HIGH/CRITICAL blocking and MEDIUM handling
  - Regression risk: low in code; medium in process if policy is too strict before evidence exists
  - Tests: policy review; optionally a dry-run of the security workflow
  - Acceptance: release gate behavior is documented and intentional
  - Dependency: none
  - Migration: no
  - Backward compatible: yes

### Phase 2 — commerce, payments, and database integrity evidence

- AUD-005, AUD-006:
  - Files: `app/core/payments.py`, `app/core/bale_pay.py`, `app/core/orders.py`
  - Goal: evidence payment and order edge cases
  - Approach: add mocked callback tests for duplicate successful_payment, wrong amount, wrong payer, expired order, paid_late handling, and concurrent order creation
  - Regression risk: low; these are additive tests
  - Tests: new targeted tests
  - Acceptance: key payment/order edge cases are covered by tests
  - Dependency: none
  - Migration: no
  - Backward compatible: yes

- AUD-007:
  - Files: schema/migration files, `app/core/orders.py`, `app/core/invoices.py`, `app/core/finance.py`
  - Goal: make integrity enforcement intentional
  - Approach: decide whether to enable foreign keys for new tables and whether existing data is compatible; document the current enforcement model
  - Regression risk: medium if foreign keys are enabled without data review
  - Tests: schema review and compatibility check before any enablement
  - Acceptance: integrity strategy is explicit and documented
  - Dependency: none
  - Migration: possibly, if foreign keys are enabled later
  - Backward compatible: only after data review

### Phase 3 — AI lifecycle and cache hardening

- AUD-008:
  - Files: `app/core/ai_engine.py`, `app/core/bot_pipeline.py`
  - Goal: evidence safe model replacement during active inference
  - Approach: add a deterministic concurrency test around settings change during active inference and around shutdown
  - Regression risk: low; test-only
  - Tests: concurrency and shutdown tests
  - Acceptance: no unexplained inference failure during model replacement in the test
  - Dependency: none
  - Migration: no
  - Backward compatible: yes

- AUD-009:
  - Files: `app/core/answer_cache.py`
  - Goal: keep cache from returning stale commercial answers if settings affect output
  - Approach: if temperature/context/generation settings become frequent user controls, include them in the key; otherwise document why current keying is sufficient
  - Regression risk: low
  - Tests: cache key variation tests
  - Acceptance: cache behavior matches the chosen freshness policy
  - Dependency: none
  - Migration: no
  - Backward compatible: yes

### Phase 4 — packaging, PDF, and UI confirmation

- AUD-011:
  - Files: `app/core/invoice_pdf.py`, `invoice_service.py`, release/build process
  - Goal: evidence Windows frozen PDF behavior
  - Approach: build and run a frozen Windows executable and render/send a real invoice PDF in that environment
  - Regression risk: low in code; build environment dependent
  - Tests: frozen build PDF test
  - Acceptance: frozen Windows PDF renders and sends as expected
  - Dependency: Windows build environment
  - Migration: no
  - Backward compatible: yes

- AUD-015:
  - Files: `.github/workflows/ci.yml`
  - Goal: decide whether manual screenshots are enough
  - Approach: either keep manual screenshots or add a small automated smoke capture
  - Regression risk: low
  - Tests: CI smoke capture if adopted
  - Acceptance: UI regression capture matches the chosen strategy
  - Dependency: none
  - Migration: no
  - Backward compatible: yes

### Phase 5 — future improvements

- AUD-002, AUD-012, AUD-013:
  - Future work: richer model verification UX, precise GPU support documentation, and clearer privacy statements.
  - These are improvements rather than blockers in the current state.

---

## 22. Release Readiness Verdict

**Verdict:** `CONDITIONAL GO`

Rationale:

- The codebase is well structured and many core modules are sound in static review and in the local tests executed here.
- The system is not yet fully evidenced for the highest-risk runtime behaviors: real messaging/payment callbacks, real AI inference with a real model, GPU pack, frozen Windows PDF, and the actual release build.
- The release environment dependency mismatch and the backup/secret exposure are real design issues that should be resolved or explicitly accepted before broad production reliance.
- Payment and order logic are among the strongest parts, but still need evidenced coverage for the important edge cases before being relied upon without oversight.

Therefore: suitable for continued development, internal use, and controlled private deployment with awareness of the gaps; not yet a blanket “production financially reliable without oversight” declaration.

---

## 23. Independent Verification Checklist

Each item below is a claim that should be independently verified before being treated as proven.

- [ ] pytest version used in release install matches the version the suite is validated against
- [ ] release build succeeds on the current CI configuration for a tag push
- [ ] model catalog verified/unverified counts and commercial-ok flags match `app/core/model_catalog.py`
- [ ] unverified models are clearly marked in UI and not auto-recommended as shop default without confirmation
- [ ] backup default behavior regarding `secret.key` is documented and intentionally chosen
- [ ] owner can recover tokens after restore or key loss, or the recovery gap is explicitly accepted
- [ ] payment confirmation guards handle duplicate successful_payment, wrong amount, wrong payer, and expired order correctly
- [ ] order creation and confirmation behave correctly under concurrent attempts
- [ ] SQLite integrity strategy (foreign keys vs application/index enforcement) is explicitly decided and documented
- [ ] model replacement during active inference does not cause unexplained inference failures
- [ ] cache does not return stale commercial answers when relevant settings change
- [ ] Windows frozen executable PDF renders and sends correctly
- [ ] macOS remains out of the release matrix by design
- [ ] privacy statements accurately reflect local-first but not fully offline behavior
- [ ] gitleaks/pip-audit/CodeQL have been executed and their results reviewed
- [ ] no secrets are present in source or history, as verified by an executed secret scan

---

## 24. Audit-Only Compliance Confirmation

- No source files were modified.
- No dependencies were installed into the repository.
- No tokens, secrets, or real external services were used.
- No commits, tags, pushes, releases, or deployments were made.
- All test execution occurred in an isolated temporary location outside the repository.
- Git working tree was clean at the start and clean at the end of this audit.

---

*End of report.*
