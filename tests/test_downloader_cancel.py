"""C5 (۱.۲.۳): لغوِ دانلودر باید سریع باشد، حتی پشتِ سرورِ ساکت؛ و اگر تنظیمِ timeout شدنی نبود بی‌صدا رد نشود.

۱) سرورِ واقعیِ ساکت (هدر + چند بایت، بعد هیچ) ⇒ لغو < ۳ ثانیه. اگر ``response.fp.raw._sock`` در این پایتون نبود،
   ``_short_read_timeout`` ``False`` می‌دهد و تستِ ۱ شکست می‌خورد (به‌جایِ بازگشتِ بی‌صدا به ۳۰ ثانیه).
۲) ناموفق‌بودنِ تنظیم ⇒ هشدار.
۳) تردِ رهاشده (اتصالِ بی‌پاسخ) ⇒ ثبتِ debug.
۴) کارِ CI: تست‌ها در job ویندوزی هم اجرا می‌شوند (فایلِ workflow خوانده می‌شود).
"""

import logging
import socket
import threading
import time
from pathlib import Path

import pytest
import yaml

from app.core import downloader as dl

ROOT = Path(__file__).resolve().parents[1]


class SilentServer:
    """سرورِ TCPِ ساده. ``mode='stall'``: هدر + ۱۰۰ بایت و سپس سکوت. ``mode='mute'``: درخواست را می‌خواند و هیچ نمی‌فرستد."""

    def __init__(self, mode):
        self.mode = mode
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.release = threading.Event()
        self.conns = []
        threading.Thread(target=self._loop, daemon=True).start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.sock.getsockname()[1]}/m.gguf"

    def _loop(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            self.conns.append(conn)
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn):
        try:
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                data += chunk
            if self.mode == "stall":
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 10000000\r\nContent-Type: application/octet-stream\r\n\r\n" + b"x" * 100)
            self.release.wait(20)
        except OSError:
            return

    def close(self):
        self.release.set()
        self.sock.close()
        for conn in self.conns:
            try:
                conn.close()
            except OSError:
                pass


@pytest.fixture
def server():
    made = []

    def make(mode):
        made.append(SilentServer(mode))
        return made[-1]

    yield make
    for srv in made:
        srv.close()


class Catch(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


def _capture():
    handler = Catch()
    old = dl.logger.level
    dl.logger.setLevel(logging.DEBUG)
    dl.logger.addHandler(handler)

    def done():
        dl.logger.removeHandler(handler)
        dl.logger.setLevel(old)

    return handler, done


def test_read_timeout_can_be_set_on_a_real_response(server):
    """اگر ویژگیِ داخلیِ http.client در این پایتون نباشد، همین‌جا شکست می‌خورد (نه سکوت)."""
    srv = server("stall")
    response = dl._open(srv.url, 0, 5.0, None)  # noqa: SLF001
    try:
        assert dl._short_read_timeout(response, 0.5) is True  # noqa: SLF001
    finally:
        response.close()


def test_cancel_behind_a_stalled_server_takes_under_three_seconds(tmp_path, server):
    srv = server("stall")
    began = time.monotonic()
    with pytest.raises(dl.DownloadCancelled):
        dl.download([srv.url], tmp_path / "m.gguf", expected_size=10_000_000, should_cancel=lambda: time.monotonic() - began > 0.5, timeout=30.0)
    assert time.monotonic() - began < 3.0


def test_failure_to_set_the_timeout_is_a_warning_not_silence():
    handler, done = _capture()
    try:
        assert dl._short_read_timeout(object(), 1.0) is False  # noqa: SLF001
    finally:
        done()
    warnings = [r for r in handler.records if r.levelno == logging.WARNING]
    assert warnings and "لغو" in warnings[0].getMessage() and warnings[0].exc_info


def test_abandoned_connect_thread_is_logged_at_debug(server):
    srv = server("mute")  # اتصال برقرار می‌شود ولی پاسخی نمی‌آید
    handler, done = _capture()
    began = time.monotonic()
    try:
        with pytest.raises(dl.DownloadCancelled):
            dl._open_cancellable(srv.url, 0, 30.0, None, lambda: time.monotonic() - began > 0.4)  # noqa: SLF001
    finally:
        done()
    assert time.monotonic() - began < 3.0
    assert any(r.levelno == logging.DEBUG and "رها شد" in r.getMessage() for r in handler.records)


def test_ci_runs_the_whole_suite_on_windows_too():
    """تستِ لغو در job ویندوزی هم اجرا می‌شود: همان pytestِ بدونِ فیلتر (-k/-m/--deselect/مسیرِ مشخص)."""
    ci = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    job = ci["jobs"]["test-platforms"]
    assert "windows-latest" in job["strategy"]["matrix"]["os"]
    commands = "\n".join(step.get("run", "") for step in job["steps"])
    assert "pytest" in commands
    after = commands.split("pytest", 1)[1].split("\n")[0]  # آرگومان‌هایِ خودِ pytest (نه «python -m»)
    for flag in (" -k ", " -m ", "--deselect", "--ignore", "tests/test_"):
        assert flag not in after + " ", flag
