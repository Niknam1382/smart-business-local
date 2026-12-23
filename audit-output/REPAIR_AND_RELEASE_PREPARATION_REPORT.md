# Smart Business Local — Repair & Release Preparation Report (v1.2.4)

**Date:** 2026-12-11
**Workspace:** `D:/GitHub Desktop/kkhm` (branch `main`, HEAD `b7761eca9e0ad8d5177210a90ff4f146e3543021`, tag `v1.2.3` at HEAD)
**Goal:** recover the working tree, fix verified defects, repair the release pipeline, prepare v1.2.4. No push, no tag, no release.

Status labels used below: **FIXED AND VERIFIED**, **FIXED, NOT FULLY VERIFIED**, **KNOWN LIMITATION**, **NOT RUN**, **OWNER ACTION REQUIRED**.

---

## 1. Initial repository state

`git status --porcelain=v1 -uall` before any change (56 entries), including the pre-existing modifications:

```
 M .github/workflows/codeql.yml
 M .github/workflows/release.yml
 M .github/workflows/security.yml
 M app/core/backup.py
 M app/core/model_diagnose.py
 M requirements-dev.txt
 M tests/test_backup.py
 M tests/test_security_workflow.py
?? app/core/model_verify.py
?? audit-output/... (audit + recovery evidence)
?? installed-freeze.txt  ?? now.txt
```

* Branch `main`, remote `origin` = `github.com/Niknam1382/smart-business-local`.
* `git tag --points-at HEAD` → `v1.2.3`; HEAD `b7761ec`.
* All user modifications and untracked files were kept. No `reset --hard`, `clean`, `checkout -- .`, stash, commit, tag, push or workflow dispatch was used.

## 2. Backup (verified, outside the project)

| Item | Value |
|---|---|
| Location | `D:/SBL-Backups/kkhm-20261211-013150/` |
| Method | `cp -a` of the whole tree (no mirror/delete), then manifest |
| Project copy | `…/project/` — 2,284 files, 30,016,754 bytes |
| Manifest | `…/BACKUP-MANIFEST.sha256` (2,284 SHA-256 lines, sorted) |
| Manifest SHA-256 | `105943981a12c679060107b03aaa5d06687110cedfa4b3c977ea2433e5c0c8ee` |
| Whole backup size | 30,289,381 bytes |
| Verification | file count == source count; `git status --porcelain` output identical in source and copy (`STATUS_MATCH`); `git rev-parse HEAD` in the copy = `b7761ec…`; `.git` copied intact |

The backup includes `.git`, all dirty files, `audit-output/`, `now.txt`, `installed-freeze.txt`, docs, scripts and tests. It is outside the repository, so it cannot enter a package.

**Status: FIXED AND VERIFIED.**

## 3. Files changed

Modified (all pre-existing modifications kept, plus this session's edits):

| File | Change |
|---|---|
| `app/core/backup.py` | restored from `HEAD`; SEC-001 reimplemented (`_strip_secret_fields`, new `_serialize_for_transfer`) |
| `app/core/model_verify.py` | rewritten: real SHA-256 result decides; Persian text fixed |
| `app/core/model_diagnose.py` | uses `v_ok`; step title «یکپارچگی فایل»; broken Persian label fixed |
| `app/screens/gpu_offer.py` | overlay fallback sets `dialog.open = True` |
| `scripts/make_icons.py` | Raqm detection with BASIC fallback + logging |
| `.github/workflows/release.yml` | new required `gate` job; `requirements-release.txt`; per-build test step removed |
| `requirements-release.txt` | **new** release manifest (runtime + Flet/PyInstaller + test tools) |
| `app/version.py`, `CHANGELOG.md`, `README.md`, `README.fa.md`, `CITATION.cff`, `SECURITY.md`, `docs/RELEASING.md`, `docs/PUBLISHING.md`, `docs/RELEASE-SIMPLE.fa.md`, `docs/ARCHITECTURE.md`, `installer/SmartBusinessLocal.iss`, `.github/ISSUE_TEMPLATE/*` | version 1.2.4 + SEC-001 policy + release-manifest docs |
| `tests/test_backup.py` | SEC-001 contract tests |
| `tests/test_model_verify.py` | **new**: integrity + Persian quality tests |
| `tests/test_bot_connect_screen.py`, `tests/test_order_confirm_notify.py`, `tests/test_owner_console.py`, `tests/test_screenshots_script.py` | stale/POSIX-only assertions fixed |
| `audit-output/recovery/v124-evidence/backup.py.corrupted.c1f816f6cc61.py` | forensic copy of the corrupted module |

## 4. Corrupted `app/core/backup.py` — recovery method

* Evidence first: the corrupted file was copied to `audit-output/recovery/v124-evidence/backup.py.corrupted.c1f816f6cc61.py`, SHA-256 `c1f816f6cc619ff7f8c5ff56bc5461369232e49ad5953694b41ec3aedb151192` (14,248 lines, did **not** compile).
* Compared candidates:
  * `git show HEAD:app/core/backup.py` → 551 lines, SHA-256 `af5316e4a88a161c57a95cca298f839dc29f86d040db016b16204621cb0d1eec`, compiles.
  * `audit-output/recovery/final-investigation/backup.py.candidate.e66c1f3.py` → SHA-256 `834cdcd5…`, compiles; `diff` against HEAD shows **one deleted line only** (a `logger.warning` in `export_diagnostics`).
* Base chosen: **HEAD** (same structure as the candidate, keeps the release logging behaviour).
* The corrupted `_serialize_for_transfer` body was unrecoverable (only `path = data / SETTINGS_FILE` survived), so it was reimplemented from the contract, not copied.
* No large-scale regex repair of the 14k-line file was attempted.

**Status: FIXED AND VERIFIED** (`python -m py_compile app/core/backup.py` exit 0; `python -m compileall -q app tests` exit 0).

## 5. SEC-001 behaviour (backup secrets)

Two contracts, both tested:

**A. Full owner backup (`include_secrets=True`, default)** — `settings.json` copied byte-for-byte and `secret.key` included; restores credentials. Manifest `includes_secrets: true`.

**B. Shareable backup (`include_secrets=False`)** — `secret.key` absent and `settings.json` rewritten by `_serialize_for_transfer` → `_strip_secret_fields`, which:
* sets every key ending in `_encrypted` to `""` (Telegram bot token, Bale chat token, Bale Pay bot token, `bale_pay_provider_token`, Telegram proxy URL/user/password, proxy subscription URL and cache, API key);
* sets `card_to_card_number`, `card_to_card_holder_name`, `owner_chats` to `""` (payment/personal data);
* keeps ordinary settings (name, language, model settings, reservation minutes, …);
* returns `{}` when `settings.json` is unreadable, so unparsable content can never leak.

An empty string (not the word `set`/`empty`) is written, so a restore leaves the field **unconfigured** instead of a value that could be read as ciphertext. Restore, SQLite snapshot, zip-slip, zip-bomb, schema checks and factory reset are unchanged from the released implementation.

Tests (`tests/test_backup.py`, 23 tests, all pass) cover: roundtrip, key included in full backup, key excluded from shareable backup, no raw token/proxy/subscription/API values, no `gAAAA` ciphertext, card/holder/owner-chat redaction, ordinary settings kept, restore leaves `""`, legacy full backup restores credentials, snapshot with an open connection, cleanup after a failed restore, malicious zip, zip bomb, archive integrity, media restore.

**Status: FIXED AND VERIFIED** (tests run in this session).

## 6. Model integrity fixes

* `VerificationStatus` now distinguishes: reference hash available (`catalog_has_hash`), hash actually matched (`matched_sha256`), user-supplied, catalog-unverified, catalog-verified-but-no-hash.
* `verify()` returns `False` on a mismatch; `True` without a reference hash but **never** claims verification in that case.
* `model_diagnose.run()` now branches on `v_ok`, not `v_status.is_verified`:
  * mismatch / missing file → step `verify` = **fail** (title «یکپارچگی فایل») with a next step;
  * matched hash → **ok**;
  * unverified/user-supplied → **warn** with `VERIFICATION_NOTES`.
* No model hash was invented; unverified entries stay unverified.

Tests (`tests/test_model_verify.py`, 13 tests): match, mismatch on a “verified” catalog entry, unverified entry, user-supplied model, missing file, verified-without-hash, counts, and three end-to-end `model_diagnose` step checks.

**Status: FIXED AND VERIFIED.**

## 7. Persian localization fixes

* `model_verify.py` user-facing strings were rewritten; the previous text contained CJK/Arabic-script garbage. Terminology: «یکپارچگی فایل», «اثر انگشت SHA-256», «مدل تأییدشده», «مدل تأییدنشده», «مدل واردشده توسط کاربر».
* `model_diagnose.py`: «ارتباطندگی فایل» → «یکپارچگی فایل», «بخشِExecutingِ مدل» → «بخشِ اجرای مدل».
* Regression guards: a CJK/Hangul/Thai/Bengali scan test for both modules, plus a repo-wide scan of `app/**.py` that now reports **0** mixed-script lines (run in this session).

**Status: FIXED AND VERIFIED (static scan + tests; no visual rendering — see §12).**

## 8. v1.2.3 GitHub Actions failure investigation

* Run `47538624658`, job `145731608879`, tag `v1.2.3`, commit `b7761ec`.
* `gh` is **not installed** on this machine (`gh: command not found`).
* The (public) logs endpoint was tried without auth: `GET https://api.github.com/repos/Niknam1382/smart-business-local/actions/runs/47538624658/logs` → **HTTP 403** (logs require authentication).
* **The exact CI log was NOT recovered. This is a KNOWN LIMITATION.** The root cause below is a local reproduction of the failed test gate at the same commit, not a recovered log.

### 9. Root cause (local evidence)

`release.yml` ran `python -m pytest` on the Linux runner **against commit `b7761ec`**. Running the same suite locally at that commit state reproduced three **platform-independent** failures caused by stale assertions that were not updated when the 1.2.3 texts were rewritten:

| Test | Cause |
|---|---|
| `tests/test_bot_connect_screen.py::test_connect_screen_explains_the_small_credit_line_in_the_bio` | asserts the old phrase «خطِ کوچکِ اعتبار»; the UI text is now «آدرسِ مخزنِ پروژه (فقط یک لینک)» |
| `tests/test_order_confirm_notify.py::test_reject_tells_the_customer_what_happened_and_about_the_money` | asserts «تایید نشد»; the customer text ships «تأیید نکرد» (hamza) |
| `tests/test_owner_console.py::test_reject_notifies_customer_with_refund_note`, `…::test_owner_reject_from_chat_tells_the_customer` | same «تایید» vs «تأیید» mismatch in the customer message |

Additional defect found at HEAD and fixed: `gpu_offer` appended the dialog to `page.overlay` without `dialog.open = True`, so the fallback host showed nothing (its test also failed).

The failures are not Windows-only, so they are the most probable reason the Linux-only gate stopped before building. **This claim is based on local reproduction; it is not a recovered CI log.**

**Status: root cause identified by local reproduction — FIXED AND VERIFIED locally; CI evidence NOT RECOVERED.**

## 10. Release dependency changes

* Added `requirements-release.txt`: `-r requirements-dev.txt` (runtime + `flet-cli` + `flet-web` + `pyinstaller` + `pytest>=8.4,<9.0` + Pillow + fontTools) plus `pytest-cov`, `pypdf`, `PyYAML`.
* The old `release.yml` installed only `requirements-test.txt` (no Flet CLI / PyInstaller) and then ran `flet pack` — a real pipeline defect.
* Resolution validated in this session: a clean venv install of `requirements-release.txt` succeeded (`PIP_EXIT=0`) and resolved `pytest 8.4.2`, `flet 1.0.1`, `flet-cli 1.0.1`, `flet-web 1.0.1`, `flet-desktop 1.0.1`, `pyinstaller 6.22.3`, `llama-cpp-python 0.3.38`, `fpdf2 2.9.0`, `uharfbuzz 0.57.0`.
* `ci.yml` keeps using the lighter `requirements-test.txt` (no packaging tools) — unchanged.

**Status: FIXED AND VERIFIED (resolution + install).**

## 11. Release workflow architecture

`release.yml` now has three jobs:

1. `gate` (ubuntu, required): install `requirements-release.txt` (honours optional `constraints.txt`), `python -m compileall -q app tests run.py`, full `python -m pytest -ra --tb=short`, logs saved and uploaded.
2. `build` (`needs: gate`, matrix windows/linux): system deps (Linux), dependency install from the same manifest, PDF dependency gate, `flet pack`, Inno Setup (Windows), `scripts/package_release.py`, artifact upload (`if-no-files-found: error`).
3. `release` (`needs: build`, tags only): combined `SHA256SUMS.txt`, optional signing, release creation.

If the gate fails, no artifact is built and nothing is published. Matrix, icons, timeouts (45/15 min), `cancel-in-progress: true`, RTL body and prerelease rule were preserved. All four workflows parse with `yaml.safe_load` (exit 0) and the workflow tests pass.

**Status: FIXED, NOT FULLY VERIFIED** (YAML + static tests only; no GitHub run — OWNER ACTION REQUIRED to validate on CI).

## 12. UI/UX

* Design tokens already exist and are used (`app/theme.py`: palette, spacing, radii, button heights, content max width, RTL helpers). No redesign was started.
* Fixed: GPU-offer dialog was appended to `overlay` without `open = True` (dead dialog on hosts without `show_dialog`); buttons now respond.
* Static sweep: 0 mixed-script strings in `app/**.py`; Persian text regression tests included in `tests/test_model_verify.py`.
* Screens reviewed: only by static reading and tests (`test_ui_tokens`, screen tests). **Graphical review at 1280×720 / 1366×768 / 1600×900 / 1920×1080 and Windows scaling was NOT RUN** — no GUI session or screenshot tooling was executed here (the project's screenshot script needs Xvfb/ImageMagick on Linux). No before/after screenshots exist.
* **Status: FIXED, NOT FULLY VERIFIED** (one behaviour fix) / **NOT RUN** (visual review).

## 13–18. Tests

All commands were executed in this session on Windows, Python 3.12.0.

| Command | Exit | Result |
|---|---|---|
| `python -m py_compile app/core/backup.py` | 0 | compiles |
| `python -m compileall -q app tests` | 0 | whole source compiles |
| `python -m pytest tests/test_backup.py tests/test_model_verify.py tests/test_model_diagnose.py -q` | 0 | 77 passed |
| `python -m pytest tests/test_owner_console.py tests/test_order_confirm_notify.py tests/test_bot_connect_screen.py tests/test_gpu_offer.py tests/test_icons.py tests/test_screenshots_script.py tests/test_no_silent_except.py tests/test_version_consistency.py tests/test_repo_metadata.py -q` | 0 | 101 passed |
| `ruff check app tests` | 0 | All checks passed |
| YAML parse of 4 workflows | 0 | jobs: `gate, build, release` / `lint, test, test-platforms, screenshots` / `pip-audit, secrets, sbom` / `analyze` |
| `python -m pytest -q` (full suite, run 1) | 0 | 2,819 tests collected; finished with exit 0, no failure lines (`audit-output/v124/pytest-full-final.log`) |
| `python -m pytest -q` (full suite, run 2 on the **final** tree) | 0 | finished with exit 0, no failure lines (`audit-output/v124/pytest-full-confirm.log`) |
| `bash` (within pytest) | — | 2,819 collected = sum of per-file counts from `pytest --collect-only -q` |

Not run: any GitHub Actions execution, Linux test run, installer execution, GUI/screenshot review, real app smoke test, `pip-audit`/`gitleaks` (network/secret-dependent).

## 19–20. Build outputs (real, produced in this session)

Build command (clean venv created from `requirements-release.txt`, to avoid a broken global NumPy/matplotlib pairing):

```
flet pack run.py --name SmartBusinessLocal --add-data "assets;assets" --icon "assets/icons/app.ico" \
  --product-name "Smart Business Local" --file-description "…" \
  --pyinstaller-build-args=--collect-all=llama_cpp -y
ISCC /DAppVersion=1.2.4 installer\SmartBusinessLocal.iss
python scripts/package_release.py --os windows --dist dist --out release --sums-name SHA256SUMS-windows.txt
```

| Step | Exit | Result |
|---|---|---|
| `flet pack` (global Python) | 1 | failed: PyInstaller `hook-matplotlib` → `numpy.core.multiarray failed to import` (NumPy 2.5.4 vs a NumPy-1.x-built matplotlib in the user's global env; the project does not use matplotlib) |
| clean venv + `pip install -r requirements-release.txt` | 0 | resolved and installed the full release set |
| `flet pack` in that venv | 0 | `dist/SmartBusinessLocal.exe` |
| Inno Setup 6.7.3 (installed via winget, user scope) | 0 | `release/SmartBusinessLocal-1.2.4-windows-setup.exe` |
| `scripts/package_release.py --os windows` | 0 | both assets + `SHA256SUMS-windows.txt`; the script's user-data guard passed |

Artifacts and SHA-256:

```
db22c35c5ad3d175d9c4092fe6957bcdaa6788f1fadc01298a47b8cc11c10072  SmartBusinessLocal-1.2.4-windows-setup.exe   (99,923,280 bytes)
233324381dafd913191b85aa46180508d0bc1e562d035c8ea73960007f93cbdf  SmartBusinessLocal-1.2.4-windows.exe         (98,450,778 bytes)
```

`release/SHA256SUMS.txt` (combined, locally) was written from those two files and verified: `sha256sum -c SHA256SUMS.txt` → both `OK`. `release/SHA256SUMS-windows.txt` from `package_release.py` is identical in content.

Contents check (from the PyInstaller archive index of the exe):

* Vazirmatn font entries: **3 found**.
* `.gguf`, `settings.json`, `secret.key`, `products.db`: **0 found** (no user data or model in the bundle).
* `llama_cpp` / `libllama` entries: **42 found** (`--collect-all=llama_cpp` worked).

Not done: the exe and installer were **not executed** (GUI, no headless path; would open a window on the owner's desktop). Install/uninstall on a fresh profile, PDF generation and startup/shutdown are **NOT RUN**.
Linux artifact: **NOT BUILT** (no Linux runner used); the workflow is prepared.

## 21. Remaining known limitations

* CI logs for run `47538624658` were not accessible (no `gh`, API 403 unauthenticated) — root cause is a local reproduction.
* Linux artifact was not built: no Linux runner or Docker build was used in this session. The workflow is prepared for it.
* macOS remains unsupported by design (no wheel); matrix unchanged.
* The Windows artifacts are built but **not executed**; installer install/uninstall and PDF output are NOT RUN.
* The first build attempt failed only because of the user's global Python (NumPy/matplotlib conflict); the clean-venv build succeeded.
* Graphical UI validation is NOT RUN.
* No Linux artifact exists yet (awaiting a real Linux runner).

## 22. Next release version

`1.2.4` (patch). `app/version.py`, `CHANGELOG.md` (new first heading `## [1.2.4]`), README badges, `CITATION.cff`, release docs and filenames all agree. The `v1.2.3` tag and commit were not touched.

## 23. Owner actions before publishing

1. Review the diff; commit the working tree (no commit was made here).
2. `git push origin main`, then `git tag -a v1.2.4 -m "v1.2.4"` and `git push origin v1.2.4` (only when ready).
3. Watch the `gate` job; if it fails, fix before tagging — nothing is published on failure.
4. Optionally install Inno Setup locally and compile `installer/SmartBusinessLocal.iss` to reproduce the setup.exe.
5. Validate the Linux artifact on a Linux runner; do not claim Linux support from the Windows build.
6. Run the app once and look at the GPU-offer dialog and the «بررسیِ مدل» step for a model with a wrong hash.

---

## Final verdict

**B. `CONDITIONALLY READY — OWNER/CI VALIDATION REQUIRED`**

Why not A: the workflow has never run on GitHub, the Linux artifact was not built, the Windows exe/installer were not executed, and no graphical UI review was done. Why not C: no technical blocker remains in the source — the whole source compiles, the full test suite passes locally (2,819 tests, exit 0), the corrupted module is restored and re-tested, the release dependency manifest and gate are fixed, and real Windows artifacts exist with verified checksums.

No secret or customer data was read, printed, bundled or committed. `dist/` and `release/` are git-ignored (`git check-ignore` confirms). No push, tag, release or workflow dispatch happened.
