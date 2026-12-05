"""B3 (۱.۲.۳): خواندنِ اندازه‌یِ مدل از سرِ GGUF؛ ورودیِ خراب هرگز استثنا نمی‌دهد."""

import struct

import pytest

from app.core import gguf_meta, model_diagnose
from app.core.settings import AppSettings


def _s(text: str) -> bytes:
    raw = text.encode("utf-8")
    return struct.pack("<Q", len(raw)) + raw


def kv(key: str, kind: int, payload: bytes) -> bytes:
    return _s(key) + struct.pack("<I", kind) + payload


def u32(key, n):
    return kv(key, 4, struct.pack("<I", n))


def u64(key, n):
    return kv(key, 10, struct.pack("<Q", n))


def text(key, value):
    return kv(key, 8, _s(value))


def arr_scalar(key, inner, fmt, values):
    return kv(key, 9, struct.pack("<IQ", inner, len(values)) + b"".join(struct.pack(fmt, v) for v in values))


def arr_strings(key, values):
    return kv(key, 9, struct.pack("<IQ", 8, len(values)) + b"".join(_s(v) for v in values))


def gguf(entries, version=3, pad=2 * 1024 * 1024, tensors=0, declared=None):
    body = b"".join(entries)
    head = b"GGUF" + struct.pack("<I", version) + struct.pack("<QQ", tensors, len(entries) if declared is None else declared)
    data = head + body
    return data + b"\0" * max(0, pad - len(data))


def write(tmp_path, data, name="m.gguf"):
    path = tmp_path / name
    path.write_bytes(data)
    return path


@pytest.mark.parametrize("version", [2, 3])
def test_reads_parameter_count_in_v2_and_v3(tmp_path, version):
    data = gguf([text("general.architecture", "qwen2"), u64("general.parameter_count", 494_032_768)], version=version)
    path = write(tmp_path, data)
    assert gguf_meta.read_metadata(path)["version"] == version
    assert gguf_meta.parameter_count(path) == 494_032_768.0
    assert round(gguf_meta.params_billion(path), 3) == 0.494


def test_size_label_when_no_parameter_count(tmp_path):
    for label, expected in (("0.6B", 0.6), ("494M", 0.494), ("7B-Instruct", 7.0), ("1.5B", 1.5)):
        path = write(tmp_path, gguf([text("general.size_label", label)]))
        assert gguf_meta.params_billion(path) == pytest.approx(expected)


def test_parameter_count_beats_size_label_and_all_value_types_are_skipped(tmp_path):
    entries = [
        kv("general.a_u8", 0, struct.pack("<B", 1)), kv("general.a_i8", 1, struct.pack("<b", -1)),
        kv("general.a_u16", 2, struct.pack("<H", 2)), kv("general.a_i16", 3, struct.pack("<h", -2)),
        u32("general.a_u32", 3), kv("general.a_i32", 5, struct.pack("<i", -3)),
        kv("general.a_f32", 6, struct.pack("<f", 1.5)), kv("general.a_bool", 7, struct.pack("<?", True)),
        kv("general.a_i64", 11, struct.pack("<q", -9)), kv("general.a_f64", 12, struct.pack("<d", 2.5)),
        arr_scalar("general.tags_i", 4, "<I", [1, 2, 3]), arr_strings("general.tags", ["الف", "b"]),
        text("general.size_label", "7B"), u64("general.parameter_count", 600_000_000),
    ]
    assert gguf_meta.params_billion(write(tmp_path, gguf(entries))) == pytest.approx(0.6)


def test_stops_at_tokenizer_and_never_reads_the_big_arrays(tmp_path):
    entries = [text("general.architecture", "x"), arr_strings("tokenizer.ggml.tokens", ["a"] * 10), u64("general.parameter_count", 5)]
    path = write(tmp_path, gguf(entries))
    assert gguf_meta.parameter_count(path) is None  # بعد از tokenizer. نمی‌خوانیم


def test_missing_keys_return_none_and_is_tiny_falls_back_to_file_size(tmp_path):
    path = write(tmp_path, gguf([text("general.architecture", "qwen2")], pad=2 * 1024 * 1024))
    assert gguf_meta.params_billion(path) is None
    assert model_diagnose.is_tiny(AppSettings(model_file_path=str(path))) is True  # ۲ مگابایت < ۷۰۰ مگابایت


def test_is_tiny_prefers_metadata_over_file_size(tmp_path):
    small_file_big_model = write(tmp_path, gguf([u64("general.parameter_count", 7_000_000_000)]), "a.gguf")
    assert model_diagnose.is_tiny(AppSettings(model_file_path=str(small_file_big_model))) is False
    tiny = write(tmp_path, gguf([text("general.size_label", "0.5B")]), "b.gguf")
    assert model_diagnose.is_tiny(AppSettings(model_file_path=str(tiny))) is True
    edge = write(tmp_path, gguf([text("general.size_label", "1B")]), "c.gguf")
    assert model_diagnose.is_tiny(AppSettings(model_file_path=str(edge))) is False


CORRUPT = {
    "empty": b"",
    "magic only": b"GGUF",
    "bad magic": b"GGML" + b"\0" * 64,
    "version 1": b"GGUF" + struct.pack("<I", 1) + b"\0" * 64,
    "version 4": b"GGUF" + struct.pack("<I", 4) + b"\0" * 64,
    "truncated header": b"GGUF" + struct.pack("<I", 3) + b"\0" * 5,
    "huge kv count": b"GGUF" + struct.pack("<IQQ", 3, 0, 2**63),
    "truncated key": gguf([text("general.size_label", "7B")], pad=0)[:40],
    "huge string length": b"GGUF" + struct.pack("<IQQ", 3, 0, 1) + struct.pack("<Q", 2**62),
    "unknown value type": gguf([kv("general.x", 99, b"\0" * 8)], pad=0),
    "unknown array type": gguf([kv("general.x", 9, struct.pack("<IQ", 77, 3))], pad=0),
    "huge scalar array": gguf([kv("general.x", 9, struct.pack("<IQ", 4, 2**62)), u64("general.parameter_count", 9)], pad=0),
    "huge string array": gguf([kv("general.x", 9, struct.pack("<IQ", 8, 2**40))], pad=0),
    "bad utf8": gguf([_s("general.size_label") + struct.pack("<I", 8) + struct.pack("<Q", 2) + b"\xff\xfe"], pad=0),
    "random bytes": bytes(range(256)) * 8,
}


@pytest.mark.parametrize("name", sorted(CORRUPT))
def test_corrupt_input_never_raises(tmp_path, name):
    path = write(tmp_path, CORRUPT[name])
    gguf_meta.read_metadata(path)
    assert gguf_meta.parameter_count(path) in (None, 9.0) or name == "bad utf8"
    model_diagnose.is_tiny(AppSettings(model_file_path=str(path)))  # هیچ استثنایی


def test_missing_file_and_directory(tmp_path):
    assert gguf_meta.read_metadata(tmp_path / "nope.gguf") is None
    assert gguf_meta.read_metadata(tmp_path) is None
    assert gguf_meta.params_billion(tmp_path / "nope.gguf") is None


def test_parse_size_label_edge_cases():
    assert gguf_meta.parse_size_label(None) is None and gguf_meta.parse_size_label("big") is None
    assert gguf_meta.parse_size_label(" 3 B ") == 3e9
    assert gguf_meta.parse_size_label("1.2t") == pytest.approx(1.2e12)
