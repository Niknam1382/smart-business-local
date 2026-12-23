"""Preflight check for the local Windows run (scripts/run_local.ps1).

Prints the state of the local data folder and the bot configuration. It never
prints a token, a proxy address, or any other secret: only "set / not set".

    python scripts/local_preflight.py [--data-dir DIR]

Exit codes:
    0  a Telegram bot is configured and enabled (safe to start --headless)
    1  configuration is missing (the reason is printed)
    2  the data folder or the settings file cannot be read
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def _yes(flag: bool) -> str:
    return "yes" if flag else "no"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check the local bot configuration without printing secrets.")
    parser.add_argument("--data-dir", default="", help="data folder (default: SMART_BUSINESS_DATA_DIR or the OS default)")
    args = parser.parse_args(argv)
    if args.data_dir:
        os.environ["SMART_BUSINESS_DATA_DIR"] = args.data_dir

    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    try:
        from app.core import paths
        from app.core.settings import load_settings

        data_dir = Path(paths.get_app_data_dir())
        mode = paths.data_dir_mode()
        settings = load_settings()
    except Exception as exc:  # noqa: BLE001 - any import/read failure is a real preflight failure
        print(f"FAIL cannot read the data folder or settings: {type(exc).__name__}: {exc}")
        return 2

    token_set = bool(settings.get_telegram_token())
    enabled = bool(getattr(settings, "telegram_enabled", False))
    bale_set = bool(settings.bale_chat_configured())

    print(f"data folder      : {data_dir}")
    print(f"data folder mode : {mode}  (env = SMART_BUSINESS_DATA_DIR)")
    print(f"settings.json    : {_yes((data_dir / 'settings.json').is_file())}")
    print(f"secret.key       : {_yes((data_dir / 'secret.key').is_file())}")
    print(f"telegram token   : {'set' if token_set else 'NOT set'}")
    print(f"telegram enabled : {_yes(enabled)}")
    print(f"telegram proxy   : {_yes(bool(settings.get_telegram_proxy() or settings.get_telegram_proxy_sub_url()))}")
    print(f"bale chat token  : {'set' if bale_set else 'not set'}")

    if not token_set:
        print("\nRESULT: no Telegram token in this data folder.")
        print("Do this: run  powershell -ExecutionPolicy Bypass -File scripts\\run_local.ps1 -Setup")
        print("Then enter the bot token on the Bots page and close the window.")
        return 1
    if not enabled:
        print("\nRESULT: a token is saved but the Telegram bot is turned off.")
        print("Do this: open the app with  scripts\\run_local.ps1 -Setup  and turn the bot on.")
        return 1
    print("\nRESULT: Telegram bot is configured and enabled.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
