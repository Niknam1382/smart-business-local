"""I3/I4 (۱.۲.۳): هر سندِ ``docs/`` فهرست و لینک دارد؛ عکس‌هایِ لحظه‌ای برچسبِ تاریخ دارند؛ ``EDITIONS.md`` چیزی اختراع نمی‌کند."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
INDEX = (DOCS / "README.md").read_text(encoding="utf-8")
SNAPSHOTS = ("AUDIT-1.2.3.md", "TEXT-AUDIT-1.2.3.md", "TEXT-DIFF-1.2.3.md", "PROGRESS-1.2.3.md")


def test_every_doc_is_listed_in_the_index_and_every_listed_file_exists():
    files = {p.name for p in DOCS.iterdir() if p.is_file() and p.name != "README.md"}
    listed = set(re.findall(r"\]\(([^)#]+)\)", INDEX))
    assert files <= listed, f"بی‌فهرست: {sorted(files - listed)}"
    for name in listed:
        assert (DOCS / name).is_file(), name
    for folder in ("brand", "screenshots"):
        assert (DOCS / folder).is_dir() and f"`{folder}/`" in INDEX


def test_readmes_link_the_index_and_the_editions_doc():
    for readme in ("README.md", "README.fa.md"):
        text = (ROOT / readme).read_text(encoding="utf-8")
        assert "docs/README.md" in text and "docs/EDITIONS.md" in text, readme


def test_snapshot_docs_are_labelled_with_a_date():
    for name in SNAPSHOTS:
        head = "\n".join((DOCS / name).read_text(encoding="utf-8").split("\n")[:8])
        assert "عکسِ لحظه‌ای" in head and "۲۰۲۶-۱۱-۳۰" in head, name
    for name in SNAPSHOTS:
        row = next(line for line in INDEX.splitlines() if f"]({name})" in line)
        assert "عکسِ لحظه‌ای ۲۰۲۶-۱۱-۳۰" in row, name


def test_editions_doc_marks_unconfirmed_facts_and_invents_no_numbers():
    text = (DOCS / "EDITIONS.md").read_text(encoding="utf-8")
    assert text.count("[تأییدِ مالک") >= 6
    assert "پیش‌نویس" in text and "گفته‌یِ مالک" in text
    for number in ("۰٫۵", "0.5%", "0.5 %", "۰.۵", "نیم درصد"):  # مالک اجازه‌یِ نوشتنِ عددِ کارمزد در سندِ عمومی را نداده
        assert number not in text, number
    for invented in ("قیمت: ", "تومان", "SLA", "٪ از"):
        assert invented not in text, invented
    assert "docs/SERVER_MODE.fa.md" in text and (DOCS / "SERVER_MODE.fa.md").is_file()
