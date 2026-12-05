"""D1 (۱.۲.۳): هشدارِ «پوشه‌یِ داده روی OneDrive/Dropbox/Google Drive است» با مسیرهایِ جعلی."""

import pytest
from fake_page import FakePage, collect_text, find

from app.core import cloud_sync, paths
from app.screens import data_safety, welcome
from app.core.settings import AppSettings


@pytest.mark.parametrize(
    "path,expected",
    [
        (r"C:\Users\Ali\OneDrive\SmartBusinessLocal", "OneDrive"),
        (r"C:\Users\Ali\OneDrive - Contoso Ltd\Documents\data", "OneDrive"),
        (r"C:\Users\Ali\Dropbox\data", "Dropbox"),
        (r"C:\Users\Ali\Dropbox (Personal)\data", "Dropbox"),
        (r"G:\My Drive\shop", "Google Drive"),
        (r"C:\Users\Ali\Google Drive\shop", "Google Drive"),
        ("/Users/ali/Library/Mobile Documents/com~apple~CloudDocs/shop", "iCloud Drive"),
        ("/home/ali/Dropbox/shop", "Dropbox"),
    ],
)
def test_known_cloud_folders_are_detected(path, expected):
    assert cloud_sync.detect(path, env={}) == expected


@pytest.mark.parametrize("path", [r"C:\SmartBusinessLocal", r"D:\data\shop", "/home/ali/.local/share/smart", "/srv/data", ""])
def test_normal_folders_are_not_flagged(path):
    assert cloud_sync.detect(path, env={}) == ""


def test_onedrive_environment_variable_catches_a_renamed_root(tmp_path):
    root = tmp_path / "Cloud-Root"
    inside = root / "app-data"
    inside.mkdir(parents=True)
    assert cloud_sync.detect(inside, env={"OneDrive": str(root)}) == "OneDrive"
    assert cloud_sync.detect(inside, env={"OneDriveCommercial": str(root)}) == "OneDrive"
    assert cloud_sync.detect(tmp_path / "other", env={"OneDrive": str(root)}) == ""
    # پوشه‌یِ هم‌پیشوند ولی بیرونِ ریشه (Cloud-Root2) داخل حساب نمی‌شود
    assert cloud_sync.detect(tmp_path / "Cloud-Root2" / "x", env={"OneDrive": str(root)}) == ""


def test_symlink_into_a_cloud_folder_is_detected(tmp_path):
    cloud = tmp_path / "Dropbox" / "shop"
    cloud.mkdir(parents=True)
    link = tmp_path / "data"
    try:
        link.symlink_to(cloud, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink روی این سیستم ممکن نیست")
    assert cloud_sync.detect(link, env={}) == "Dropbox"


def test_detect_never_raises_on_weird_input():
    for weird in (None, 123, "\x00bad", "a" * 5000):
        assert cloud_sync.detect(weird, env={}) in ("", "OneDrive", "Dropbox", "Google Drive", "iCloud Drive")


def test_data_safety_shows_a_danger_banner_only_inside_a_cloud_folder(tmp_path):
    cloud_dir = tmp_path / "OneDrive" / "data"
    cloud_dir.mkdir(parents=True)
    banner = find(data_safety.build(FakePage(), "fa", AppSettings(), data_dir=cloud_dir), "data_cloud_warning")
    text = collect_text(banner)
    assert "OneDrive" in text and "secret.key" in text and "SMART_BUSINESS_DATA_DIR" in text
    normal = tmp_path / "plain"
    normal.mkdir()
    assert find(data_safety.build(FakePage(), "fa", AppSettings(), data_dir=normal), "data_cloud_warning") is None


def test_welcome_screen_warns_on_first_run_when_data_is_in_the_cloud(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "resolve_data_dir", lambda: (tmp_path / "Dropbox" / "shop", "system"))
    shown = collect_text(find(welcome.build(FakePage(), "fa", "", lambda name: None), "welcome_cloud_warning"))
    assert "Dropbox" in shown and "همگام" in shown
    monkeypatch.setattr(paths, "resolve_data_dir", lambda: (tmp_path / "plain", "system"))
    assert find(welcome.build(FakePage(), "fa", "", lambda name: None), "welcome_cloud_warning") is None
