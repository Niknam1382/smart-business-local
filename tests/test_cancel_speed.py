"""«لغو» باید روی اینترنتِ کند/متوقف هم در چند ثانیه برگردد (۱٫۲٫۳).

علتِ باگِ قبلی: خواندنِ سوکت تا ۳۰ ثانیه بلاک می‌ماند و بینِ قطعه‌ها فقط چک می‌شد. این تست‌ها با
سرورِ واقعیِ *متوقف* (سوکتِ واقعی، نه mock) ثابت می‌کنند لغو زیرِ ۳ ثانیه برمی‌گردد.
"""

import socket
import threading
import time

import pytest

from app.core import downloader


class _StallServer:
    """سرورِ TCPِ ساده. mode=silent: وصل می‌شود و هرگز جواب نمی‌دهد؛ mode=stall: هدرها و یک تکه می‌فرستد و می‌ایستد."""

    def __init__(self, mode: str):
        self.mode = mode
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.port = self.sock.getsockname()[1]
        self._stop = threading.Event()
        self._clients: list = []
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        self.sock.settimeout(0.2)
        while not self._stop.is_set():
            try:
                client, _ = self.sock.accept()
            except OSError:
                continue
            self._clients.append(client)
            if self.mode == "stall":
                try:
                    client.settimeout(2)
                    client.recv(4096)
                    client.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 50000000\r\nContent-Type: application/octet-stream\r\n\r\n" + b"x" * 1000)
                except OSError:
                    pass

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/model.gguf"

    def close(self) -> None:
        self._stop.set()
        for c in self._clients:
            try:
                c.close()
            except OSError:
                pass
        self.sock.close()


def _cancel_after(delay: float):
    start = time.monotonic()
    return lambda: time.monotonic() - start >= delay


def test_cancel_while_server_stalls_mid_download(tmp_path):
    server = _StallServer("stall")
    try:
        dest = tmp_path / "m.gguf"
        began = time.monotonic()
        with pytest.raises(downloader.DownloadCancelled):
            downloader.download([server.url], dest, should_cancel=_cancel_after(0.5), timeout=30.0)
        assert time.monotonic() - began < 3.0
        part = tmp_path / "m.gguf.part"
        assert part.exists()  # فایلِ نیمه‌دانلود حفظ می‌شود
        assert downloader.partial_bytes(dest) > 0
    finally:
        server.close()


def test_cancel_while_server_never_answers(tmp_path):
    server = _StallServer("silent")
    try:
        began = time.monotonic()
        with pytest.raises(downloader.DownloadCancelled):
            downloader.download([server.url], tmp_path / "m.gguf", should_cancel=_cancel_after(0.4), timeout=30.0)
        assert time.monotonic() - began < 3.0
    finally:
        server.close()


def test_stalled_download_resumes_after_cancel(tmp_path):
    """بعد از لغو، ادامه از همان‌جا ممکن است (متا نوشته می‌شود)."""
    server = _StallServer("stall")
    try:
        dest = tmp_path / "m.gguf"
        with pytest.raises(downloader.DownloadCancelled):
            downloader.download([server.url], dest, should_cancel=_cancel_after(0.5), timeout=30.0)
        part, meta = downloader._part_paths(dest)
        assert meta.exists()
        info = downloader._read_meta(part)
        assert info is not None and info.url == server.url
    finally:
        server.close()


def test_stall_without_cancel_gives_up_after_limit(tmp_path):
    """بدونِ لغو هم نباید تا ابد بماند: بعد از «مهلتِ بی‌خبری» منبع شکست می‌خورد."""
    server = _StallServer("stall")
    try:
        began = time.monotonic()
        with pytest.raises(downloader.DownloadError):
            downloader.download([server.url], tmp_path / "m.gguf", should_cancel=lambda: False, timeout=2.0)
        assert time.monotonic() - began < 10.0
    finally:
        server.close()


class _FakeProc:
    """Popenِ جعلی با *همان شکلِ* Popenِ واقعی: poll/terminate/kill/wait/stdout/returncode."""

    def __init__(self):
        self.terminated = False
        self.killed = False
        self.returncode = None
        self.stdout = None

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = -15

    def kill(self):
        self.killed = True
        self.returncode = -9

    def wait(self, timeout=None):
        return self.returncode


def test_curl_path_cancel_terminates_process_quickly(tmp_path, monkeypatch):
    proc = _FakeProc()
    monkeypatch.setattr(downloader.subprocess, "Popen", lambda *a, **k: proc)
    dest = tmp_path / "pack.zip"
    part, _ = downloader._part_paths(dest)
    part.write_bytes(b"abc")
    began = time.monotonic()
    with pytest.raises(downloader.DownloadCancelled):
        downloader._download_with_curl(
            "curl", "https://example.com/pack.zip", dest, part, "a" * 64, 1000,
            on_progress=lambda *_a: None, should_cancel=_cancel_after(0.3), timeout=30.0,
        )
    assert time.monotonic() - began < 3.0
    assert proc.terminated
    assert part.exists()  # برای ادامه می‌ماند
    assert downloader._read_meta(part) is not None


def test_cancel_callback_is_asked_with_zero_arguments():
    """قراردادِ واقعیِ صدازننده: downloader بدونِ آرگومان should_cancel() را صدا می‌زند (همان‌طور که gpu_pack می‌دهد)."""
    calls = []
    server = _StallServer("silent")
    try:
        def cb():
            calls.append(1)
            return True

        with pytest.raises(downloader.DownloadCancelled):
            downloader.download([server.url], __import__("pathlib").Path("/tmp/_x_cancel_test.gguf"), should_cancel=cb, timeout=30.0)
        assert calls
    finally:
        server.close()
