"""D5 (۱.۲.۳): فایل‌هایِ حمله به «واردکردنِ محصول» (اکسل/CSV) و «رسیدِ مشتری» (تصویر).

هر حمله باید با پیامِ فارسی (ProductImportError) یا «رد» تمام شود، سریع و بدونِ مصرفِ حافظه‌یِ غیرعادی.
"""

import io
import struct
import time
import zipfile
import zlib
from pathlib import Path

import pytest

from app.core import image_guard, product_import as pi

NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
ROOT = Path(__file__).resolve().parents[1]


def xlsx(sheet: str, extra=None) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
        for name, content in (extra or {}).items():
            archive.writestr(name, content)
    return buffer.getvalue()


def sheet(body: str) -> str:
    return f"<worksheet {NS}><sheetData>{body}</sheetData></worksheet>"


def read(tmp_path, data: bytes, suffix=".xlsx"):
    path = tmp_path / f"in{suffix}"
    path.write_bytes(data)
    began = time.monotonic()
    try:
        return pi.read_rows(path, max_rows=pi.MAX_ROWS + pi.READ_ROW_SLACK)  # سقفِ مسیرِ «واردکردنِ محصول»
    finally:
        assert time.monotonic() - began < 5.0, "بیش از ۵ ثانیه طول کشید"


def rejects(tmp_path, data, suffix=".xlsx", needle=""):
    with pytest.raises(pi.ProductImportError) as err:
        read(tmp_path, data, suffix)
    assert needle in str(err.value)
    return str(err.value)


# --------------------------------------------------------------- اکسل


def test_cell_reference_far_beyond_excel_limits_is_rejected_fast(tmp_path):
    rejects(tmp_path, xlsx(sheet('<row><c r="ZZZZZZ1"><v>1</v></c></row>')), needle="ستون")


def test_too_many_rows_stop_during_reading(tmp_path):
    body = '<row><c r="A1"><v>1</v></c></row>' * (pi.MAX_ROWS + pi.READ_ROW_SLACK + 20)
    rejects(tmp_path, xlsx(sheet(body)), needle="سطر")


def test_exactly_max_rows_plus_header_is_accepted(tmp_path):
    body = '<row><c r="A1"><v>1</v></c></row>' * (pi.MAX_ROWS + 1)
    assert len(read(tmp_path, xlsx(sheet(body)))) == pi.MAX_ROWS + 1


def test_default_reader_has_a_hard_cap_too_so_six_million_rows_cannot_exhaust_memory(tmp_path):
    path = tmp_path / "huge.xlsx"
    path.write_bytes(xlsx(sheet('<row><c r="A1"><v>1</v></c></row>' * (pi.HARD_READ_ROWS + 20))))
    began = time.monotonic()
    try:
        pi.read_rows(path)
        raise AssertionError("باید رد می‌شد")
    except pi.ProductImportError as exc:
        assert "سطر" in str(exc)
    assert time.monotonic() - began < 5.0


def test_report_sized_files_with_a_preamble_still_read_back(tmp_path):
    """گزارشِ خودِ برنامه (۵۰۰۰ ردیف + سرتیتر و یادداشت) را همین خواننده می‌خواند؛ سقفِ خواندن نباید آن را بشکند."""
    body = '<row><c r="A1"><v>1</v></c></row>' * (pi.MAX_ROWS + 3)
    path = tmp_path / "report.xlsx"
    path.write_bytes(xlsx(sheet(body)))
    assert len(pi.read_rows(path)) == pi.MAX_ROWS + 3  # خواندنِ پیش‌فرض (مثلِ report_xlsx.read_report)


def test_deeply_nested_xml_does_not_crash(tmp_path):
    depth = 100_000
    inner = "<x>" * depth + "</x>" * depth
    rows = read(tmp_path, xlsx(sheet(f'<row><c r="A1" t="inlineStr"><is>{inner}</is></c></row>')))
    assert isinstance(rows, list)


@pytest.mark.parametrize("decl", ['<!DOCTYPE x [<!ENTITY a "aaaa">]>', "<!ENTITY lol 'lol'>", "<!doctype foo>"])
def test_doctype_and_entities_are_refused(tmp_path, decl):
    rejects(tmp_path, xlsx(decl + f"<worksheet {NS}/>"), needle="خطرناک")


def test_zip_bomb_by_uncompressed_size_is_refused(tmp_path):
    blob = b"A" * (pi.MAX_UNCOMPRESSED_BYTES + 1024 * 1024)
    data = xlsx(sheet(""), {"xl/media/bomb.bin": blob})
    assert len(data) < pi.MAX_FILE_BYTES  # کوچک ولی باز‌شده‌اش غول
    rejects(tmp_path, data, needle="بزرگ")


def test_too_many_zip_entries_are_refused(tmp_path):
    extra = {f"xl/junk/{i}.xml": "<a/>" for i in range(pi.MAX_ZIP_ENTRIES + 5)}
    rejects(tmp_path, xlsx(sheet(""), extra), needle="بخشِ داخلی")


def test_file_over_the_size_cap_and_non_zip_are_refused(tmp_path):
    rejects(tmp_path, b"PK" + b"\0" * (pi.MAX_FILE_BYTES + 10), needle="مگابایت")
    rejects(tmp_path, b"hello world", needle="xlsx معتبر نیست")
    rejects(tmp_path, b"", needle="xlsx معتبر نیست")


def test_missing_sheet_and_broken_xml_are_friendly(tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("xl/other.xml", "<a/>")
    rejects(tmp_path, buffer.getvalue(), needle="برگه")
    rejects(tmp_path, xlsx("<worksheet><sheetData><row><c r="), needle="خرابه")


def test_extension_must_match_the_supported_types(tmp_path):
    rejects(tmp_path, b"MZ\x90\x00", suffix=".exe", needle="فقط")


# ---------------------------------------------------------------- CSV


def test_csv_with_a_huge_cell_gets_a_persian_message_not_a_raw_error(tmp_path):
    rejects(tmp_path, b"name,price\n" + b"a" * 200_000 + b",1\n", ".csv", needle="CSV")
    rejects(tmp_path, b"name,price\n" + b"a" * 110_000 + b",1\n", ".csv", needle="بلند")


def test_csv_row_and_column_limits(tmp_path):
    rejects(tmp_path, b"name,price\n" + b"a,1\n" * (pi.MAX_ROWS + pi.READ_ROW_SLACK + 20), ".csv", needle="سطر")
    wide = b",".join(b"c" for _ in range(pi.MAX_COLUMNS + 5)) + b"\n"
    rejects(tmp_path, wide, ".csv", needle="ستون")


def test_csv_binary_garbage_never_crashes(tmp_path):
    for blob in (bytes(range(256)) * 50, b"\x00" * 1000, b"\xff\xfe\x00\x00"):
        try:
            read(tmp_path, blob, ".csv")
        except pi.ProductImportError:
            pass


def test_normal_template_still_imports():
    rows = pi._xlsx_rows(pi.template_bytes())  # noqa: SLF001
    assert rows and len(rows[0]) <= pi.MAX_COLUMNS


# ---------------------------------------------------------------- رسید (تصویر)


def png(width, height, extra=b""):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\0")) + chunk(b"IEND", b"") + extra


def jpeg(width, height):
    sof = b"\xff\xc0" + struct.pack(">HBHHB", 17, 8, height, width, 3) + b"\x01\x11\x00\x02\x11\x00\x03\x11\x00"
    return b"\xff\xd8\xff\xe0" + struct.pack(">H", 16) + b"JFIF\0\x01\x01\0\0\x01\0\x01\0\0" + sof + b"\xff\xd9"


def webp_vp8x(width, height):
    payload = b"\0\0\0\0" + (width - 1).to_bytes(3, "little") + (height - 1).to_bytes(3, "little")
    body = b"WEBP" + b"VP8X" + struct.pack("<I", len(payload)) + payload
    return b"RIFF" + struct.pack("<I", len(body)) + body


def write(tmp_path, name, data):
    path = tmp_path / name
    path.write_bytes(data)
    return path


def test_real_small_images_and_pdf_pass(tmp_path):
    assert image_guard.check_receipt_file(write(tmp_path, "a.png", png(800, 600)), ".png") == (True, "")
    assert image_guard.check_receipt_file(write(tmp_path, "a.jpg", jpeg(1280, 960)), ".jpg") == (True, "")
    assert image_guard.check_receipt_file(write(tmp_path, "a.webp", webp_vp8x(1000, 700)), ".webp") == (True, "")
    assert image_guard.check_receipt_file(write(tmp_path, "a.pdf", b"%PDF-1.4\n%%EOF"), ".pdf") == (True, "")


@pytest.mark.parametrize("name,data", [
    ("evil.jpg", b"MZ\x90\x00this is an exe"),
    ("evil.png", b"<html><script>alert(1)</script></html>"),
    ("empty.jpg", b""),
    ("text.jpg", "سلام رسید من".encode()),
    ("zip.jpeg", b"PK\x03\x04" + b"\0" * 100),
])
def test_non_images_with_image_extensions_are_refused(tmp_path, name, data):
    ok, why = image_guard.check_receipt_file(write(tmp_path, name, data), Path(name).suffix)
    assert ok is False and why


def test_extension_that_lies_about_the_real_type_is_refused(tmp_path):
    ok, why = image_guard.check_receipt_file(write(tmp_path, "pretend.png", jpeg(100, 100)), ".png")
    assert ok is False and "نمی‌خواند" in why
    assert image_guard.check_receipt_file(write(tmp_path, "pretend.pdf", png(10, 10)), ".pdf")[0] is False


@pytest.mark.parametrize("make,ext", [(lambda: png(30_000, 30_000), ".png"), (lambda: jpeg(30_000, 30_000), ".jpg"), (lambda: webp_vp8x(30_000, 30_000), ".webp")])
def test_decompression_bomb_sized_images_are_refused_by_header_alone(tmp_path, make, ext):
    data = make()
    assert len(data) < 4096  # فایل کوچک است؛ ابعادِ اعلام‌شده غول
    ok, why = image_guard.check_receipt_file(write(tmp_path, "bomb" + ext, data), ext)
    assert ok is False and "بزرگ" in why


def test_limit_boundary_and_truncated_headers_never_raise(tmp_path):
    assert image_guard.check_receipt_file(write(tmp_path, "edge.png", png(7000, 7000)), ".png")[0] is True  # ۴۹ میلیون
    assert image_guard.check_receipt_file(write(tmp_path, "over.png", png(7100, 7100)), ".png")[0] is False
    for cut in (4, 8, 12, 20, 25):
        image_guard.check_receipt_file(write(tmp_path, f"cut{cut}.png", png(10, 10)[:cut]), ".png")
    assert image_guard.check_receipt_file(tmp_path / "missing.png", ".png")[0] is False
    assert image_guard.check_receipt_file(tmp_path, ".png")[0] is False  # پوشه


def test_telegram_adapter_runs_the_guard_before_keeping_an_attachment():
    source = (ROOT / "app/core/telegram_adapter.py").read_text(encoding="utf-8")
    after_download = source.split("download_file(remote_path", 1)[1]
    assert "image_guard.check_receipt_file" in after_download and "target.unlink" in after_download
