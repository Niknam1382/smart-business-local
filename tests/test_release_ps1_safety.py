"""A5 (۱.۲.۳): تستِ ایستایِ ``scripts/release.ps1``.

PowerShell در محیطِ ساخت نیست، پس اجرایِ اسکریپت NOT RUN است؛ این‌جا فقط الگوهایِ خطرناک و
کامل‌بودنِ خروجیِ ``-DryRun`` سنجیده می‌شود. اجرایِ واقعی: ``docs/RELEASE-SIMPLE.fa.md``.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = (ROOT / "scripts" / "release.ps1").read_bytes()
TEXT = RAW.decode("ascii")


def _strip_strings_and_comments(text: str) -> str:
    """رشته‌ها و کامنت‌ها را خالی می‌کند تا فقط کد بماند."""
    text = re.sub(r"<#.*?#>", "", text, flags=re.S)
    out = []
    for line in text.splitlines():
        line = re.sub(r'"(?:`.|[^"`])*"', '""', line)
        line = re.sub(r"'[^']*'", "''", line)
        line = re.sub(r"#.*$", "", line)
        out.append(line)
    return "\n".join(out)


CODE = _strip_strings_and_comments(TEXT)


def test_file_is_ascii_with_crlf():
    assert all(byte < 128 for byte in RAW)
    assert RAW.count(b"\r\n") == RAW.count(b"\n")


def test_no_dangerous_patterns():
    assert not re.search(r"Invoke-Expression|(?<![\w-])iex(?![\w-])", TEXT, re.I)
    assert "$Matches" not in TEXT  # بعدِ -notmatch مقدار ندارد؛ [regex]::Match استفاده شود
    assert "-notmatch" not in CODE
    assert "Start-Process" not in CODE  # اسکریپت چیزِ دیگری باز نمی‌کند


def test_every_exit_has_a_message_on_the_same_line():
    lines = [line for line in TEXT.splitlines() if re.search(r"(?<![\w-])exit\b", re.sub(r"#.*$", "", line))]
    assert lines
    for line in lines:
        assert re.search(r"Write-Host|Say |Ok |Warn |Fail ", line), line


def test_git_and_gh_are_only_called_through_checked_helpers():
    """هیچ ``git status`` یا ``gh run`` لختی نیست؛ همه از GitOut/GitDo/GhOut می‌گذرند که ``$LASTEXITCODE`` را می‌سنجند."""
    bare = re.findall(r"(?<![\w$-])(?:git|gh)\s+[a-z]", CODE)
    assert not bare, bare
    for helper in ("GitOut", "GitDo", "GhOut"):
        match = re.search(r"function %s \{.*?\n\}" % helper, TEXT, re.S)
        assert match, helper
        assert "$LASTEXITCODE" in match.group(0) or "$code" in match.group(0), helper
    assert TEXT.count("& git @args") == 2 and TEXT.count("& gh @args") == 1


def test_version_and_repo_are_read_with_regex_match():
    assert "[regex]::Match($versionText" in TEXT and "[regex]::Match($brandText" in TEXT
    assert ".Success" in TEXT


def test_dry_run_prints_every_step_and_changes_nothing():
    for step in (4, 5, 6):
        assert f"DRY RUN, step {step}" in TEXT
    assert "DRY RUN, step 3 finished" in TEXT
    # هر تغییرِ واقعی از Run می‌گذرد که در -DryRun فقط چاپ می‌کند
    assert re.search(r"function Run.*?if \(\$DryRun\) \{ Say", TEXT, re.S)
    for mutation in ("GitDo tag", "GitDo push", "GitDo fetch"):
        for line in TEXT.splitlines():
            if mutation in line and "function" not in line:
                assert line.lstrip().startswith("Run ") or "{ " + mutation in line, line
    assert "Start-Sleep" in TEXT.split("# ---- 4.")[1] and "Start-Sleep" not in TEXT.split("# ---- 4.")[0]


def test_missing_key_is_found_before_anything_is_tagged():
    assert TEXT.index("Private key not found") < TEXT.index("# ---- 3. tag")


def test_braces_parens_and_brackets_balance():
    for open_char, close_char in ("()", "{}", "[]"):
        assert CODE.count(open_char) == CODE.count(close_char), (open_char, CODE.count(open_char), CODE.count(close_char))


def test_all_messages_are_ascii_and_prefixed():
    for line in TEXT.splitlines():
        if line.startswith("function Say") or line.startswith("function Ok") or line.startswith("function Warn") or line.startswith("function Fail"):
            assert "[release]" in line or "[ ok ]" in line or "[warn]" in line or "[FAIL]" in line
