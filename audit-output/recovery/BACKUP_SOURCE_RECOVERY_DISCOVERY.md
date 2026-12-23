# Backup Source Recovery Discovery

Read-only forensic discovery for `app/core/backup.py`.

## 1. Current evidence (preserved as-is)

- Git status: modified files include `app/core/backup.py` plus several workflow, dependency, and test files. Untracked additions include `app/core/model_verify.py`, `audit-output/`, and `installed-freeze.txt`.
- Current working file SHA-256: `c1f816f6cc619ff7f8c5ff56bc5461369232e49ad5953694b41ec3aedb151192`
- Current working file line count: `14248`
- Current syntax check: failed with `SyntaxError: expected 'except' or 'finally' block` near line 4924 (`def _media_files(data: Path) -> tuple:`)
- Full diff statistics against HEAD: `+14640 / -551` lines reported by `git diff --stat`. The working copy also has a CRLF/LF warning from Git.
- `git diff HEAD -- app/core/backup.py` for the working tree is `14726` lines.

## 2. Search results

### A. `audit-output/recovery/`

- Found only `audit-output/recovery/test_backup.py` (the preserved damaged test file from the earlier recovery session).
- No backup copy of `app/core/backup.py`, no patch, no archived snapshot of the source in that directory.

### B. Project directory

- No `backup.py.bak`, `backup.py.orig`, `backup.py.old`, or other obvious source snapshots were found.
- No editor temporary files surfaced by glob/file-name searches for `backup.py.*`.

### C. Git

- `git stash list`: empty.
- `git worktree list`: main worktree at `D:/GitHub Desktop/kkhm` (HEAD `b7761ec`) and a detached worktree at `D:/Qoder/tmp-baseline` on `e66c1f3`.
- Branches: `legacy-history` and `main`.
- Tags: `1.2.2`, `v1.0.0`, `v1.0.1`, `v1.1.0`, `v1.2.0`, `v1.2.1`, `v1.2.2`, `v1.2.3`.
- Reflog accessible: the reflog shows many remote set-head entries plus a small number of actual commits. The most recent local commits touching `app/core/backup.py` are:
  - `b7761ec update`
  - `43f6e01 feat: answer completely, export reports, talk on Bale, and close the release gaps`
  - `4f66acc feat: sell only physical goods, and let shops import their catalog from Excel`
  - `a3a6167 feat: the app — local AI, button shop, payments, shipping, finance`
  - `8e51fde v1.0.0`
- `git fsck --no-reflogs --unreachable --no-dangling` returned many unreachable objects (blobs, trees, commits, tags). Those were not parsed or rewritten; they are reported only because they can sometimes contain previous file versions.

### D. IDE/Qoder recovery

- A detached worktree exists at `D:/Qoder/tmp-baseline` checked out at `e66c1f3`. Beyond that, no IDE session checkpoints or explicit local snapshots were found in the searched paths. I did not assume they exist and reported only what was reachable.

## 3. Baseline identification

`git show HEAD:app/core/backup.py` is **not** the correct baseline here. The current HEAD commit `b7761ec` already contains the broken `app/core/backup.py` content (diff between `e66c1f3` and HEAD is only 12 lines, and that difference is just a Persian warning log line in `export_diagnostics`).

The last known-good version is the one immediately before the broken session rewrite. Based on:

- file history limited to `b7761ec`, `43f6e01`, `4f66acc`, and earlier,
- the 12-line difference between `e66c1f3` and HEAD,
- the task description saying the pre-recovery baseline had clean structure plus earlier SEC-001 changes,

the most likely pre-recovery known-good version is **`e66c1f3`**, as exposed at the `D:/Qoder/tmp-baseline` worktree and as reachable through `git show e66c1f3:app/core/backup.py`.

## 4. Candidate validation

### Candidate 1: `git show e66c1f3:app/core/backup.py`

- Path/object: Git commit `e66c1f3`, path `app/core/backup.py`
- Origin: existing local commit reachable from the `D:/Qoder/tmp-baseline` detached worktree and from `git show`
- SHA-256 of extracted content: `834cdcd5a83cf9c1c7326093336bc29d995e895a332ddbe0d695aadbff5aac5c`
- File size: `27116` bytes
- Line count: `550` lines
- Python syntax compilation: **passes** (`py_compile` exit 0)
- Expected top-level functions present: `create_backup`, `restore_backup`, `_cleanup_restoring`, `_media_files`, `factory_reset`, `shop_data_reset`, `scrub`, `export_diagnostics`, `_redacted_settings`, `_strip_secret_fields`, `_sqlite_snapshot`
- Duplicate function definitions: none detected
- SEC-001 transfer-safe behavior: `has _serialize_for_transfer=False`
- Differences from current corrupted file: large. The current file is roughly 14k+ lines and syntax-broken; this candidate is 550 lines and compiles.
- Differences from HEAD committed version: small. Only 12 lines, essentially one extra logging line in `export_diagnostics`.

### Candidate 2: `git show HEAD:app/core/backup.py`

- Path/object: Git commit `b7761ec`, path `app/core/backup.py`
- Origin: current repo HEAD
- This candidate is the *current committed* version, not the pre-recovery known-good version.
- It is still a plausible recovery target only if the user explicitly wanted the committed HEAD version rather than the pre-session version. It is not the best match for the stated “last known-good version immediately before the recovery session began.”

### Candidate 3: unreachable Git objects

- `git fsck` returned many unreachable objects.
- I did not extract or validate any of them as a specific `app/core/backup.py` version.
- They remain reported but unverified.

### Candidate ranking

1. Highest confidence for “last known-good before the recovery session”: **`git show e66c1f3:app/core/backup.py`**
2. Lower confidence, different intent: current HEAD committed file
3. Unverified: unreachable objects

## 5. Final conclusions

1. **Exact pre-recovery baseline found?**  
   Yes, most likely. The best available pre-broke candidate is `e66c1f3`’s `app/core/backup.py`.

2. **All candidate versions:**  
   - `e66c1f3` extracted file (550 lines, compiles, no duplicates, no `_serialize_for_transfer`)  
   - current HEAD committed file (small 12-line delta from `e66c1f3`, likely still the broken intermediate if HEAD itself was rewritten in-session)  
   - unreachable objects (unverified)

3. **Most likely last known-good source:**  
   `git show e66c1f3:app/core/backup.py`

4. **Evidence supporting that conclusion:**  
   - File history shows only a handful of commits touching `app/core/backup.py`; the most recent is `b7761ec`.  
   - `git diff e66c1f3 HEAD -- app/core/backup.py` is only 12 lines and is limited to one logging line.  
   - The extracted `e66c1f3` content compiles, has one definition each for the expected functions, and matches the described pre-recovery structure.

5. **Prior SEC-001 implementation preserved in that candidate?**  
   Not in the form of `_serialize_for_transfer`. The `e66c1f3` candidate does **not** contain `_serialize_for_transfer`. It is structurally sound and contains the expected functions, but it does not preserve the described “no-secrets transfer-safe payload through `_serialize_for_transfer`” implementation by that symbol.

6. **Is recovery possible without losing prior work?**  
   Recovery of a structurally correct baseline is clearly possible from `e66c1f3`. Whether the earlier SEC-001 transfer-safe design is recoverable depends on whether it was ever committed or stashed. Based on available evidence, I did not find a committed or stashed version that contains `_serialize_for_transfer`. That part of the prior work is therefore uncertain.

7. **Remaining uncertainty:**  
   - I did not verify any unreachable object as the missing `_serialize_for_transfer` implementation.  
   - I did not inspect the `D:/Qoder/tmp-baseline` worktree files directly; I only validated the Git object contents.  
   - The exact pre-session SEC-001 implementation, if it existed, is not confirmed in any reachable committed/stashed object reviewed here.

## Stop condition

Discovery only. No file was modified, restored, or rewritten.

Cohorts: `app/core/backup.py` forensic candidates = `git show e66c1f3:app/core/backup.py` (best), current HEAD, and unverified unreachable objects.
