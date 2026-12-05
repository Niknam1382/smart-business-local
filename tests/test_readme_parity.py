"""هم‌ارزیِ README انگلیسی (README.md) و فارسی (README.fa.md) — از ۱٫۲٫۳ دو فایلِ جدا با پیوندِ جابه‌جایی.

هر دو یک ساختار دارند: همان بخش‌ها، همان تعدادِ ردیفِ جدول/مورد/بلوکِ کد، همان پیوندهایِ نسبی و همان کدهایِ درون‌خطی.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EN_TEXT = (ROOT / "README.md").read_text(encoding="utf-8")
FA_TEXT = (ROOT / "README.fa.md").read_text(encoding="utf-8")

_FARSI = re.compile(r"[\u0600-\u06FF]")
_LATIN = re.compile(r"[A-Za-z]")
_ROW_SEP = re.compile(r"^\|[\s\-|:]*$")
_SWITCH = {"README.md", "README.fa.md"}  # پیوندِ جابه‌جاییِ زبان؛ در دو فایل فرق دارد


def _h2(text: str) -> list:
    out = []
    for part in re.split(r"(?m)^## ", text)[1:]:
        title, _, body = part.partition("\n")
        out.append((title.strip(), body))
    return out


EN_H2, FA_H2 = _h2(EN_TEXT), _h2(FA_TEXT)


def _rows(body):
    return [ln for ln in body.split("\n") if ln.startswith("|") and not _ROW_SEP.match(ln)]


def _bullets(body):
    return [ln for ln in body.split("\n") if re.match(r"^\s*(?:[-*]|\d+\.)\s", ln)]


def _links(text):
    out = set()
    for target in re.findall(r"(?:\]\(|src=\")([^)\s\"]+)", text):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        out.add(target.split("#")[0])
    return out - _SWITCH


def _spans(text):
    return set(re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", text, flags=re.S)))


def _prose(body):
    body = re.sub(r"```.*?```", "", body, flags=re.S)
    body = re.sub(r"`[^`\n]*`", "", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = re.sub(r"\]\([^)]*\)", "]", body)
    body = re.sub(r"\[[^\]]*\.md\]", "", body)  # متنِ پیوندی که خودش نامِ فایل است
    return re.sub(r"https?://\S+", "", body)


def test_both_files_exist_and_link_to_each_other():
    assert "(README.fa.md)" in EN_TEXT and "(README.md)" in FA_TEXT
    assert EN_TEXT.lstrip().startswith("<div align=\"center\">") and FA_TEXT.lstrip().startswith("<div align=\"center\">")


def test_same_sections_in_the_same_order():
    assert len(EN_H2) == len(FA_H2) >= 11
    assert [t for t, _ in EN_H2][-1] == "License" and [t for t, _ in FA_H2][-1] == "مجوز"


@pytest.mark.parametrize("idx", range(len(EN_H2)))
def test_each_section_pair_has_the_same_structure(idx):
    (te, be), (tf, bf) = EN_H2[idx], FA_H2[idx]
    assert len(_rows(be)) == len(_rows(bf)), (te, tf, "table rows")
    assert len(_bullets(be)) == len(_bullets(bf)), (te, tf, "bullets")
    assert be.count("```") == bf.count("```"), (te, tf, "code fences")
    assert _links(be) == _links(bf), (te, tf, "links")


def test_the_feature_tables_have_two_filled_cells_per_row():
    for title in ("Features", "امکانات"):
        body = next(b for t, b in (EN_H2 + FA_H2) if t == title)
        rows = _rows(body)
        assert len(rows) >= 10
        for r in rows:
            cells = [c.strip() for c in r.strip().strip("|").split("|")]
            assert len(cells) == 2 and all(cells), r


def test_every_relative_link_exists_and_both_languages_link_the_same_files():
    assert _links(EN_TEXT) == _links(FA_TEXT)
    assert any(link.startswith("docs/") for link in _links(EN_TEXT))
    for link in _links(EN_TEXT) | _links(FA_TEXT):
        assert (ROOT / link).exists(), link


def test_inline_code_matches_between_languages():
    assert _spans(EN_TEXT) == _spans(FA_TEXT)


@pytest.mark.parametrize("idx", range(len(FA_H2)))
def test_persian_section_is_actually_persian(idx):
    title, body = FA_H2[idx]
    prose = _prose(body)
    farsi, latin = len(_FARSI.findall(prose)), len(_LATIN.findall(prose))
    assert farsi >= 3 * latin and farsi > 0 or title == "مجوز", (title, farsi, latin)


@pytest.mark.parametrize("idx", range(len(EN_H2)))
def test_english_section_is_actually_english(idx):
    title, body = EN_H2[idx]
    assert len(_FARSI.findall(_prose(body))) <= 2, title
