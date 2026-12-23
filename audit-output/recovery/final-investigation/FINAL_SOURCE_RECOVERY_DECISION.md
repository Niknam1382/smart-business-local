# Final Source Recovery Decision

Read-only forensic conclusion for `app/core/backup.py`.

## 1. Was the exact pre-corruption file found?

No.

The most likely pre-corruption committed version is `e66c1f3:app/core/backup.py`. It is a good structural match for the known-good function layout, but it does **not** contain `_serialize_for_transfer`, which was reportedly part of the last known-good uncommitted SEC-001 implementation.

So if the true pre-corruption working copy included a `_serialize_for_transfer` change that was never committed or stashed, that exact version is not present in the accessible Git objects I inspected.

## 2. If not, why not?

Because the closest accessible candidates are:

- Current working tree: corrupted, non-compiling.
- Committed HEAD `b7761ec`: only 12 lines different from `e66c1f3`, and those 12 lines are a single Persian warning log addition in `export_diagnostics`, not the missing SEC-001 transfer helper.
- `e66c1f3` checked out in the `D:/Qoder/tmp-baseline` worktree and reachable via `git show`: structurally sound, no `_serialize_for_transfer`.
- Several unreachable commits: all contain the same `app/core/backup.py` blob (`15f58238d89cf311072a556f1a4aee07e2fe97a5`), and none of them contain `_serialize_for_transfer`.

In other words, every reachable or unreachable candidate that contains a valid `app/core/backup.py` has the same function structure, and none of them has the missing symbol. That strongly suggests the `_serialize_for_transfer` change was never stored in a reachable commit and was not recoverable from the unreachable objects I found.

## 3. Is `e66c1f3` safe to use as a recovery base?

Yes, as a structural base, with two important caveats.

Safe parts:
- Compiles cleanly.
- Contains all expected functions exactly once.
- Matches the known-good function structure described for the pre-recovery file.
- Differs from committed HEAD by only one small logging line in `export_diagnostics`.

Caveats:
- It does **not** contain the reportedly desired `_serialize_for_transfer` behavior, so it is not a complete substitute for the last known-good uncommitted version if that version really had a distinct transfer-safe serializer.
- If the intended SEC-001 design relied on `_serialize_for_transfer`, that piece must be reimplemented separately rather than assumed present.

## 4. Which SEC-001 changes can be salvaged?

From the accessible candidates, the salvageable pieces are:

- `_strip_secret_fields`: present and structurally intact.
- `_redacted_settings`: present and structurally intact.
- No-secrets backup serialization for `settings.json`: the existing `create_backup(include_secrets=False)` writes `_strip_secret_fields(raw)` instead of the raw settings, so a non-secret settings path already exists in the accessible baseline.
- Restore compatibility handling: `restore_backup` and related restore helpers are present in the accessible baseline.
- `finally` cleanup: `_sqlite_snapshot`, `_restore_db`, and related cleanup paths are structurally present.
- Factory reset guard: `factory_reset` unlink path is present.

What is **not** confirmed salvageable from evidence:
- A distinct `_serialize_for_transfer` helper and any transfer-specific payload format built around it.

## 5. What must be reimplemented instead of salvaged?

If the target state includes a dedicated `_serialize_for_transfer` path and a transfer-safe payload shape that differs from the accessible baseline, that part must be reimplemented from requirements, not extracted from existing recovered code.

In concrete terms:
- If the transfer-safe mode is simply “settings without secrets”, the accessible baseline already has that via `include_secrets=False` plus `_strip_secret_fields`.
- If the transfer-safe mode is a separate serializer with its own contract, that is missing and must be written to match the intended design.

## 6. What is the safest recovery sequence?

Recommended order, without modifying source yet:

1. Treat `e66c1f3:app/core/backup.py` as the validated structural base.
2. Decide whether the intended SEC-001 design needs only the existing `include_secrets=False` path or a new `_serialize_for_transfer` helper.
3. If a new helper is needed, specify its exact contract first: inputs, output shape, which fields are omitted or replaced, and how restore consumes it.
4. Apply the minimal required change to match that contract.
5. Validate in order:
   - `python -m py_compile`
   - targeted import/structure checks
   - any existing backup tests that must still align
   - any new SEC-001 assertions
6. Do not expand the change beyond what is required to reach the agreed contract.

Do not use the corrupted working file as the base.

## 7. Which files must remain untouched?

Until explicit authorization:

- `app/core/backup.py`
- `tests/test_backup.py`
- `tests/test_security_workflow.py`
- All other application source files
- Existing recovery evidence under `audit-output/recovery/`

No checkout, restore, revert, cherry-pick, commit, stash, prune, or garbage collection.

## Candidate ranking

| Candidate | Origin | SHA-256 | Lines | Syntax | Function structure | SEC-001 | Restore compatibility | Confidence | Risks |
|---|---|---|---|---|---|---|---|---|---|
| Current working tree | Working copy | `c1f816f6...` | 14248 | Fail | Broken/duplicated | Unknown fragments | Broken | Low | Syntax error, huge diff, not usable as base |
| Committed HEAD `b7761ec` | Git HEAD | n/a via show | ~same as e66c1f3 minus 12 lines | Pass | Good | No `_serialize_for_transfer` | Good | Medium | Only 12-line delta from e66c1f3; that delta is a logging line, not the missing helper |
| `e66c1f3` | Git commit / tmp-baseline worktree | `834cdcd5...` | 550 | Pass | Good, no duplicates | No `_serialize_for_transfer` | Good | High for structure | Missing the reportedly desired transfer helper |
| Unreachable commits | `git fsck` unreachable commits | `15f58238...` (blob) | 550 | Pass | Good, no duplicates | No `_serialize_for_transfer` | Good | Medium | Same content as e66c1f3-style baseline; no unique SEC-001 version found |
| Local editor/Qoder snapshots | Inspected paths | n/a | n/a | n/a | n/a | n/a | n/a | None confirmed | No editor/Qoder source snapshot for this file was found in the searched recovery locations |

## Confirmed facts vs hypotheses

Confirmed:
- Current file is corrupted and does not compile.
- `e66c1f3:app/core/backup.py` compiles and has the expected function structure.
- `e66c1f3` differs from HEAD by 12 lines, all in one logging line in `export_diagnostics`.
- Multiple unreachable commits expose the same `app/core/backup.py` blob.
- None of the inspected candidates contain `_serialize_for_transfer`.

Hypothesis, not confirmed:
- The exact pre-corruption working file included a `_serialize_for_transfer` implementation.
- That implementation existed only in an uncommitted local edit or a now-unrecoverable local snapshot.

If you want, I can stop here and wait for explicit authorization before any restoration step.
