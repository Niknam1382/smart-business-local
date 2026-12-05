# Good first issues

Ten small tasks that are real, bounded and safe to start with. Copy one into a GitHub issue (label `good first issue`)
and add a link to the file named under *Where to look*. Each one should come with a test.

1. **Copy button for the model check report.** The *Check the model* card on the AI page shows where the report is
   saved. Add a button that copies the report text to the clipboard. Where to look: `app/screens/ai_setup.py`
   (`_build_test_section`), `app/core/model_diagnose.py` (`Report.text`).
2. **More model error messages.** `explain()` maps llama.cpp errors to plain Persian. Collect real error texts from
   users, add each as a case in the table of `tests/test_model_diagnose.py`, and extend the patterns if one is missed.
   Where to look: `app/core/model_diagnose.py`.
3. **English version of the in-app guide.** The offline guide is Persian only. Translate the five most visited
   articles. Where to look: `assets/guide/`, `app/screens/guide.py`.
4. **Data validation in the Excel product template.** Make the price and stock columns accept only numbers and the
   category column offer a drop-down. Where to look: `app/core/product_import.py`.
5. **Example CSV for product import.** Add `docs/examples/products.csv` with ten realistic rows and mention it in the
   Persian shop guide. Where to look: `docs/SHOP_SETUP.fa.md`, `app/core/product_import.py`.
6. **Linux desktop entry.** Add a `.desktop` file to the Linux tarball so the app shows up in the launcher with its
   icon. Where to look: `scripts/package_release.py`, `assets/icons/`.
7. **Verify two models and pin their hashes.** Some catalog models are marked *unverified* because their SHA-256 is
   not pinned. Download one, compute the hash and add it. Where to look: `app/core/model_catalog.py`.
8. **Show the date of the last backup.** The data safety page lists backups. Show "last backup: 3 days ago" at the
   top in Jalali. Where to look: `app/screens/data_safety.py`, `app/core/backup.py`.
9. **Dark-mode check of the new info banner.** Open each page that uses `info_banner` and `status_pill` in dark mode,
   fix any unreadable colour and attach before/after screenshots. Where to look: `app/screens/common.py`, `app/theme.py`.
10. **Test for README parity of badges.** Add a test that both README files carry the same badge list. Where to look:
    `tests/test_readme_parity.py`.

Not suitable as first issues: payment flows, the updater and its signature check, database migrations.
