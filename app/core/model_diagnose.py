"""«بررسیِ مدل» (۱٫۲٫۳): مرحله‌به‌مرحله می‌سنجد چرا یک مدلِ دانلودشده کار نمی‌کند و به فارسیِ ساده می‌گوید.

مراحل: ۱) فایل هست و حجمش درست است ۲) سرِ فایل GGUF است ۳) بخشِ اجرایِ مدل داخلِ برنامه هست
۴) مدل بار می‌شود ۵) یک پاسخِ کوتاه تولید می‌شود. نتیجه در ``logs/model-diagnose.txt`` هم نوشته می‌شود تا برایِ
توسعه‌دهنده بفرستی (آن‌جا متنِ فنیِ خطا هم هست؛ روی صفحه هرگز Traceback یا نامِ فنی نمی‌آید).

``explain()`` نقشه‌یِ «متنِ خطایِ llama.cpp ← پیامِ فارسی ← قدمِ بعدی» است و ``ai_engine`` هم از همین استفاده می‌کند.
"""

from __future__ import annotations

import logging
import struct
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

logger = logging.getLogger(__name__)

from app.core import model_catalog
import app.core.model_verify as model_verify

LOG_NAME = "model-diagnose.txt"
MIN_PLAUSIBLE_BYTES = 1024 * 1024  # کوچک‌ترین GGUFِ واقعی هم از یک مگابایت بیشتر است
SLOW_REPLY_SECONDS = 90.0
# فقط با این علت‌ها ارزش دارد بارگذاری را با CPU تکرار کنیم (A2)؛ بقیه با CPU هم همان‌طور شکست می‌خورند.
GPU_FALLBACK_CODES = frozenset({"gpu_build", "gpu_memory", "unknown", "load"})
RAM_MARGIN = 1.3  # مدل هنگامِ بار شدن کمی بیشتر از حجمِ فایلش رم می‌خواهد
_SKIP_TEXT = "تا مرحله‌یِ قبل درست نشود بررسی نمی‌شود."


@dataclass(frozen=True)
class Explained:
    code: str
    message: str
    next_step: str

    def text(self) -> str:
        return f"{self.message} {self.next_step}".strip()


def _has_non_ascii(path) -> bool:
    try:
        str(path).encode("ascii")
        return False
    except UnicodeEncodeError:
        return True


def _any(low: str, *needles: str) -> bool:
    return any(n in low for n in needles)


def explain(raw, path=None, stage: str = "load") -> Explained:
    """متنِ خامِ خطا را به (کد، پیامِ فارسیِ ساده، قدمِ بعدی) تبدیل می‌کند. هیچ‌وقت متنِ خام را برنمی‌گرداند."""
    low = (str(raw) or "").lower()
    ascii_problem = path is not None and _has_non_ascii(path)

    if _any(low, "unknown model architecture", "unsupported model architecture", "unknown architecture", "unsupported architecture") or (
        "architecture" in low and _any(low, "not supported", "unsupported", "unknown")
    ) or ("key not found in model" in low):
        return Explained("arch", "این مدل از نسلِ تازه‌ای است که نسخه‌ی فعلیِ بخشِ اجرایِ مدل هنوز نمی‌شناسد.",
                         "یکی از مدل‌هایِ فهرستِ برنامه را دانلود کن، یا برنامه را به نسخه‌ی تازه‌تر ببر.")
    if _any(low, "invalid magic", "failed to read magic", "invalid gguf", "gguf_init_from_file", "unexpectedly reached end of file",
            "not within the file bounds", "data is not within", "file is truncated", "tensor data") and not _any(low, "cuda"):
        return Explained("corrupt", "فایلِ مدل ناقص یا خراب است (احتمالاً دانلود نیمه‌کاره مانده).",
                         "فایلِ مدل را از صفحه‌ی «هوش مصنوعی» پاک کن و دوباره دانلود کن.")
    if _any(low, "cuda", "cublas", "cudart", "ggml_cuda", "nvcuda", "no kernel image", "driver version is insufficient", "ggml-cuda"):
        if _any(low, "out of memory", "cudamalloc", "failed to allocate"):
            return Explained("gpu_memory", "حافظه‌ی کارتِ گرافیک برایِ این مدل کافی نیست.",
                             "برنامه خودکار با پردازنده (CPU) ادامه می‌دهد؛ یا در «شتابِ گرافیکی» آن را خاموش کن.")
        return Explained("gpu_build", "بسته‌ی شتابِ کارتِ گرافیک با این سیستم سازگار نیست.",
                         "در همین صفحه «شتابِ گرافیکی» را خاموش کن؛ مدل با پردازنده (CPU) هم کار می‌کند.")
    if _any(low, "out of memory", "std::bad_alloc", "bad_alloc", "unable to allocate", "cannot allocate", "failed to allocate",
            "memoryerror", "insufficient memory", "not enough memory", "buffer_type_alloc_buffer", "alloc_buffer", "ggml_aligned_malloc"):
        return Explained("memory", "رمِ خالیِ سیستم برایِ این مدل کافی نیست.",
                         "برنامه‌هایِ سنگین را ببند، یا مدلِ کوچک‌تری از فهرست انتخاب کن.")
    if _any(low, "dll load failed", "could not find module", "winerror 126", "winerror 193", "cannot open shared object", "libllama", "no module named"):
        return Explained("runtime", "بخشِ اجرایِ مدل بالا نیامد؛ فایل‌هایش ناقص‌اند یا آنتی‌ویروس مسدودشان کرده است.",
                         "آنتی‌ویروس را بررسی کن و برنامه را دوباره نصب کن.")
    if ascii_problem and _any(low, "failed to load", "failed to open", "cannot open", "no such file", "errno 2", "unicode", "codec", "null", "returned"):
        return Explained("path_ascii", "مسیرِ فایلِ مدل حرفِ فارسی دارد (مثلاً نامِ کاربریِ ویندوز) و بخشِ اجرایِ مدل نمی‌تواند بازش کند.",
                         "فایلِ مدل را در پوشه‌ای با نامِ انگلیسی بگذار (مثلاً C:\\models) و از «پوشه‌یِ مدل» همان‌جا را انتخاب کن.")
    if _any(low, "failed to open", "no such file", "errno 2", "cannot open", "permission denied", "winerror 5", "access is denied"):
        return Explained("open", "فایلِ مدل پیدا یا باز نشد.", "مسیرِ مدل را بررسی کن؛ اگر جابه‌جا شده، دوباره انتخابش کن.")
    if stage == "run":
        if _any(low, "n_ctx", "context", "too long", "exceed", "llama_decode", "decode returned", "kv"):
            return Explained("context", "پیام یا تاریخچه برایِ این مدل بیش از حد بلند بود.",
                             "در «پیشرفته» اندازه‌ی حافظه‌ی گفتگو را بیشتر کن، یا مدلِ بزرگ‌تری بگذار.")
        if _any(low, "access violation", "segmentation", "0xc0000005", "illegal instruction", "0xc000001d"):
            return Explained("crash", "بخشِ اجرایِ مدل با پردازنده‌یِ این سیستم سازگار نیست (از کار افتاد).",
                             "«شتابِ گرافیکی» را خاموش کن و دوباره امتحان کن؛ اگر باز شد، «بررسیِ مدل» را بزن و نتیجه را بفرست.")
    if _any(low, "failed to load model", "llama_model_load", "returned null", "failed to create context", "error loading model", "failed to load"):
        return Explained("load", "مدل بار نشد.", "«بررسیِ مدل» را بزن؛ اگر علتِ دیگری پیدا نشد، فایل را دوباره دانلود کن یا مدلِ دیگری انتخاب کن.")
    if stage == "run":
        return Explained("run", "مدل در میانه‌یِ پاسخ‌دادن از کار افتاد.", "دوباره امتحان کن؛ اگر تکرار شد «بررسیِ مدل» را بزن.")
    return Explained("unknown", "مدل بار نشد و علتش مشخص نیست.", "«بررسیِ مدل» را بزن و فایلِ model-diagnose.txt را برایِ پشتیبان بفرست.")


# ------------------------------------------------------------------ گزارش


@dataclass
class Step:
    key: str
    status: str  # ok | fail | warn | skip
    title: str
    detail: str = ""
    next_step: str = ""

    @property
    def icon(self) -> str:
        return {"ok": "✅", "fail": "❌", "warn": "⚠️", "skip": "⏭️"}.get(self.status, "•")


@dataclass
class Report:
    steps: list = field(default_factory=list)
    log_path: Optional[Path] = None
    seconds: float = 0.0
    technical: list = field(default_factory=list)  # فقط برایِ فایلِ log، نه صفحه

    @property
    def ok(self) -> bool:
        return bool(self.steps) and all(s.status in ("ok", "warn") for s in self.steps)

    @property
    def failed_step(self) -> Optional[Step]:
        return next((s for s in self.steps if s.status == "fail"), None)

    def text(self) -> str:
        lines = []
        for number, step in enumerate(self.steps, start=1):
            line = f"{step.icon} {number}) {step.title}"
            if step.detail:
                line += f" — {step.detail}"
            lines.append(line)
            if step.next_step and step.status in ("fail", "warn"):
                lines.append(f"    ← {step.next_step}")
        if self.ok:
            lines.append("\nنتیجه: مدل سالم است و جواب می‌دهد.")
        elif self.failed_step is not None:
            lines.append(f"\nنتیجه: مشکل در مرحله‌ی {self.steps.index(self.failed_step) + 1} است.")
        return "\n".join(lines)


def _fmt_size(num: int) -> str:
    return f"{num / (1024 ** 3):.2f} گیگابایت" if num >= 1024**3 else f"{num / (1024 ** 2):.0f} مگابایت"


def is_tiny(settings) -> bool:
    """مدلِ زیرِ ۱ میلیارد پارامتر؟ (از کاتالوگ؛ برایِ فایلِ دستی از metadataِ GGUF و اگر نبود از حجم: کمتر از ۷۰۰ مگابایت)."""
    from app.core import model_catalog

    entry = model_catalog.get_entry(getattr(settings, "model_id", "") or "") if not (getattr(settings, "model_file_path", "") or "").strip() else None
    if entry is not None:
        text = (entry.params or "").strip().upper()
        try:
            return text.endswith("M") or (text.endswith("B") and float(text[:-1]) < 1.0)
        except ValueError:
            return False
    from app.core import ai_engine

    path = ai_engine.resolve_model_path(settings)
    try:
        if not (path and path.is_file()):
            return False
        from app.core import gguf_meta

        billions = gguf_meta.params_billion(path)  # B3: اگر سرِ GGUF اندازه را گفته باشد همان؛ وگرنه حدسِ حجم
        if billions is not None:
            return billions < 1.0
        return path.stat().st_size < 700 * 1024 * 1024
    except OSError:
        logger.debug("خواندنِ فایلِ مدل برایِ تشخیصِ «مدلِ کوچک» ممکن نشد", exc_info=True)
        return False


TINY_NOTE = ("این مدل کوچک است (زیرِ ۱ میلیارد پارامتر). ربات فروشگاه کارهایِ پیچیده‌ای می‌کند که این مدل‌ها معمولاً درست انجام نمی‌دهند؛ "
             "فقط برایِ آزمایش مناسب است، نه برایِ فروشِ واقعی.")


def _step_file(settings) -> tuple:
    from app.core import ai_engine, model_catalog

    explicit = (getattr(settings, "model_file_path", "") or "").strip()
    path = ai_engine.resolve_model_path(settings)
    if path is None:
        if explicit:
            return Step("file", "fail", "فایلِ مدل", "مسیری که دادی فایلِ GGUFِ معتبر نیست.", "فایلِ دیگری با پسوندِ .gguf انتخاب کن."), None
        return Step("file", "fail", "فایلِ مدل", "هنوز مدلی انتخاب نکرده‌ای.", "از فهرستِ مدل‌ها یکی را دانلود کن."), None
    try:
        exists = path.is_file()
        size = path.stat().st_size if exists else 0
    except OSError:
        exists, size = False, 0
    if not exists:
        return Step("file", "fail", "فایلِ مدل", "فایل پیدا نشد (دانلود نشده یا پاک شده).", "دوباره دانلودش کن."), path
    if size < MIN_PLAUSIBLE_BYTES:
        return Step("file", "fail", "فایلِ مدل", f"فایل فقط {_fmt_size(size)} است و کامل نیست.", "پاکش کن و دوباره دانلود کن."), path
    entry = None if explicit else model_catalog.get_entry(getattr(settings, "model_id", "") or "")
    if entry is not None and entry.expected_size and size != entry.expected_size:
        return Step("file", "fail", "فایلِ مدل", f"حجمِ فایل {_fmt_size(size)} است؛ باید {_fmt_size(entry.expected_size)} باشد (دانلود ناقص مانده).",
                    "پاکش کن و دوباره دانلود کن."), path
    detail = f"{path.name} ({_fmt_size(size)})"
    if _has_non_ascii(path):
        return Step("file", "warn", "فایلِ مدل", detail + " — مسیرش حرفِ فارسی دارد و ممکن است باز نشود.",
                    "اگر بار نشد، فایل را در پوشه‌ای با نامِ انگلیسی بگذار (مثلاً C:\\models)."), path
    return Step("file", "ok", "فایلِ مدل هست و حجمش درست است", detail), path


def _step_magic(path: Path) -> Step:
    try:
        with open(path, "rb") as handle:
            head = handle.read(16)
    except OSError:
        return Step("magic", "fail", "قالبِ فایل", "فایل خوانده نشد.", "مجوزِ خواندنِ پوشه یا آنتی‌ویروس را بررسی کن.")
    if head[:4] == b"GGUF":
        version = struct.unpack("<I", head[4:8])[0] if len(head) >= 8 else 0
        if version < 2 or version > 3:
            return Step("magic", "fail", "قالبِ فایل", "نسخه‌یِ قالبِ این فایل قدیمی یا ناشناخته است.", "مدلِ دیگری از فهرستِ برنامه دانلود کن.")
        return Step("magic", "ok", "سرِ فایل GGUF است", "قالبِ مدل درست است")
    low = head.lower()
    if low.startswith((b"<!do", b"<htm", b"<?xm", b"{\"")) or b"<html" in low:
        what = "به‌جایِ مدل یک صفحه‌ی وب ذخیره شده (معمولاً چون اینترنت یا فیلتر مانع شده)."
    elif head[:2] == b"PK":
        what = "این فایل یک فایلِ فشرده (zip) است؛ باید اول از حالتِ فشرده درش بیاوری."
    else:
        what = "این فایل مدلِ GGUF نیست یا دانلودش خراب شده."
    return Step("magic", "fail", "قالبِ فایل", what, "فایل را پاک کن و دوباره از صفحه‌ی «هوش مصنوعی» دانلود کن.")


def _free_ram_bytes() -> Optional[int]:
    """رمِ آزادِ سیستم؛ اگر psutil نبود یا خطا داد None (آن‌وقت مرحله‌یِ رم رد می‌شود، نه شکست)."""
    try:
        import psutil

        return int(psutil.virtual_memory().available)
    except Exception:  # noqa: BLE001
        logger.debug("خواندنِ رمِ آزاد ممکن نشد", exc_info=True)
        return None


def _gb(num: float) -> str:
    return f"{num / (1024 ** 3):.1f}"


def _step_ram(path: Path, free_ram_fn: Optional[Callable] = None) -> Optional[Step]:
    """پیش از بار کردنِ مدل می‌سنجد رمِ آزاد کافی هست؛ وگرنه بار کردن را رد می‌کند (جلوگیری از دو نسخه‌یِ مدل در رم)."""
    try:
        size = path.stat().st_size
    except OSError:
        return None
    free = (free_ram_fn or _free_ram_bytes)()
    if free is None:
        return None
    need = int(size * RAM_MARGIN)
    if free < need:
        return Step("ram", "fail", "رمِ آزادِ سیستم",
                    f"رمِ آزاد {_gb(free)} گیگ، مدل ≈{_gb(need)} گیگ می‌خواهد؛ ربات را خاموش کن و دوباره امتحان کن.",
                    "اگر ربات روشن است، یک نسخه از مدل همین حالا در رم است. خاموشش کن یا برنامه‌هایِ سنگین را ببند.")
    return Step("ram", "ok", "رمِ آزاد برایِ بار کردنِ مدل کافی است", f"آزاد {_gb(free)} گیگ، لازم ≈{_gb(need)} گیگ")


def _step_runtime(report: Report) -> Step:
    from app.core import ai_engine

    if not ai_engine._llama_available():  # noqa: SLF001
        return Step("runtime", "fail", "بخشِ اجرایِ مدل", "داخلِ برنامه نیست.", "برنامه را دوباره نصب کن (از نصب‌کننده‌یِ رسمی).")
    try:
        import llama_cpp  # همان کاری که بارگذاری می‌کند؛ DLLِ خراب همین‌جا معلوم می‌شود
    except Exception as exc:  # noqa: BLE001
        logger.warning("خطایِ نادیده‌گرفته‌شده در _step_runtime", exc_info=True)
        info = explain(f"dll load failed {exc}")
        report.technical.append(f"import llama_cpp: {type(exc).__name__}: {exc}")
        return Step("runtime", "fail", "بخشِ اجرایِ مدل", info.message, info.next_step)
    version = getattr(llama_cpp, "__version__", "")
    if version:
        report.technical.append(f"llama_cpp {version}")
    return Step("runtime", "ok", "بخشِ اجرایِ مدل داخلِ برنامه هست")


def run(settings, *, engine_factory: Optional[Callable] = None, write_log: bool = True, generate: bool = True,
        free_ram_fn: Optional[Callable] = None) -> Report:
    """همه‌ی مراحل را اجرا می‌کند و هرگز استثنا نمی‌اندازد. هر مرحله‌یِ شکست‌خورده، مراحلِ بعدی را «رد» می‌کند."""
    from app.core import ai_engine

    began = time.monotonic()
    report = Report()
    steps = report.steps

    def finish() -> Report:
        report.seconds = time.monotonic() - began
        if write_log:
            report.log_path = _write_log(report, settings)
        return report

    step, path = _step_file(settings)
    steps.append(step)
    if step.status == "fail" or path is None:
        for key, title in (("magic", "قالبِ فایل"), ("runtime", "بخشِ اجرایِ مدل"), ("ram", "رمِ آزادِ سیستم"), ("load", "بار شدنِ مدل"), ("reply", "پاسخ‌دادن")):
            steps.append(Step(key, "skip", title, _SKIP_TEXT))
        return finish()
    steps.append(_step_magic(path))
    if steps[-1].status == "fail":
        for key, title in (("runtime", "بخشِ اجرای مدل"), ("ram", "رمِ آزادِ سیستم"), ("load", "بار شدنِ مدل"), ("reply", "پاسخ‌دادن")):
            steps.append(Step(key, "skip", title, _SKIP_TEXT))
        return finish()
    # verify integrity: catalog sha256 for verified entries; show real sha256 for unverified/user-supplied
    entry = None if (getattr(settings, "model_file_path", "") or "").strip() else model_catalog.get_entry(getattr(settings, "model_id", "") or "")
    expected_size = entry.expected_size if entry else 0
    v_ok, v_msg, v_status = model_verify.verify_downloaded_model(path, entry, expected_size)
    # نتیجهٔ *واقعیِ* مقایسه معیار است، نه «کاتالوگ اثر انگشت دارد». یعنی اثر انگشتِ ناهمخوان
    # همیشه شکست است؛ حتی اگر کاتالوگ مدل را تأییدشده علامت زده باشد.
    if not v_ok:
        steps.append(Step("verify", "fail", "یکپارچگی فایل", f"{v_msg}",
                          "فایل را پاک کن و از صفحهٔ «هوش مصنوعی» دوباره دانلود کن؛ فایلِ دست‌کاری‌شده اجرا نکن."))
    elif v_status.label == model_verify.VERIFIED and v_status.matched_sha256:
        steps.append(Step("verify", "ok", "یکپارچگی فایل", f"{v_msg}", ""))
    else:
        note = model_verify.VERIFICATION_NOTES.get(v_status.label, "")
        steps.append(Step("verify", "warn", "یکپارچگی فایل", f"{v_msg}", note))
    steps.append(_step_runtime(report))
    if steps[-1].status == "fail":
        for key, title in (("ram", "رمِ آزادِ سیستم"), ("load", "بار شدنِ مدل"), ("reply", "پاسخ‌دادن")):
            steps.append(Step(key, "skip", title, _SKIP_TEXT))
        return finish()
    ram_step = _step_ram(path, free_ram_fn)
    if ram_step is not None:
        steps.append(ram_step)
        if ram_step.status == "fail":  # هیچ Llama(ای ساخته نمی‌شود
            for key, title in (("load", "بار شدنِ مدل"), ("reply", "پاسخ‌دادن")):
                steps.append(Step(key, "skip", title, _SKIP_TEXT))
            return finish()

    engine = None
    try:
        factory = engine_factory or ai_engine.build_engine_from_settings
        loaded_at = time.monotonic()
        try:
            engine = factory(settings)
            engine._ensure_loaded()  # noqa: SLF001
        except ai_engine.AiEngineError as exc:
            cause = exc.__cause__ or exc
            report.technical.append(f"load: {type(cause).__name__}: {cause}")
            info = explain(cause if exc.__cause__ else str(exc), path)
            # پیامِ خودِ موتور از قبل فارسیِ ساده است؛ اگر نقشه چیزی نشناخت همان را نشان بده.
            message = exc.args[0] if info.code in ("unknown", "load") and exc.args else info.text()
            steps.append(Step("load", "fail", "بار شدنِ مدل", message))
            steps.append(Step("reply", "skip", "پاسخ‌دادن", "تا مدل بار نشود بررسی نمی‌شود."))
            return finish()
        except Exception as exc:  # noqa: BLE001 — هیچ خطایِ عجیبی نباید بررسی را بشکند
            logger.warning("خطایِ نادیده‌گرفته‌شده در run", exc_info=True)
            report.technical.append(f"load: {type(exc).__name__}: {exc}")
            info = explain(exc, path)
            steps.append(Step("load", "fail", "بار شدنِ مدل", info.message, info.next_step))
            steps.append(Step("reply", "skip", "پاسخ‌دادن", "تا مدل بار نشود بررسی نمی‌شود."))
            return finish()
        took = time.monotonic() - loaded_at
        note = getattr(engine, "fallback_note", "") or ""
        if note:
            steps.append(Step("load", "warn", "مدل بار شد (با پردازنده)", note,
                              "اگر خواستی، «شتابِ گرافیکی» را خاموش بگذار تا هر بار این تلاش تکرار نشود."))
        else:
            steps.append(Step("load", "ok", "مدل بار شد", f"{took:.0f} ثانیه"))

        if not generate:
            steps.append(Step("reply", "skip", "پاسخ‌دادن", "فقط بارگذاری سنجیده شد."))
            return finish()
        replied_at = time.monotonic()
        try:
            ok, answer = engine.self_test()
        except Exception as exc:  # noqa: BLE001
            logger.warning("خطایِ نادیده‌گرفته‌شده در run", exc_info=True)
            report.technical.append(f"reply: {type(exc).__name__}: {exc}")
            info = explain(exc, path, stage="run")
            steps.append(Step("reply", "fail", "پاسخ‌دادن", info.message, info.next_step))
            return finish()
        took = time.monotonic() - replied_at
        if not ok:
            report.technical.append(f"reply: {answer}")
            steps.append(Step("reply", "fail", "پاسخ‌دادن", str(answer)[:160]))
        elif took > SLOW_REPLY_SECONDS:
            steps.append(Step("reply", "warn", "پاسخ داد ولی خیلی کند", f"{took:.0f} ثانیه برایِ یک جمله.", "مدلِ کوچک‌تر یا «شتابِ گرافیکی» کمک می‌کند."))
        else:
            steps.append(Step("reply", "ok", "مدل یک پاسخِ کوتاه داد", f"{took:.0f} ثانیه"))
        if is_tiny(settings):
            steps.append(Step("tiny", "warn", "اندازه‌یِ مدل", TINY_NOTE))
        return finish()
    finally:
        if engine is not None:
            try:
                engine.unload()
            except Exception:  # noqa: BLE001
                logger.warning("خطایِ نادیده‌گرفته‌شده در run", exc_info=True)


def _write_log(report: Report, settings) -> Optional[Path]:
    """متنِ کامل (با جزئیاتِ فنی) برایِ توسعه‌دهنده. اگر نوشته نشد، بی‌صدا None."""
    try:
        from app.core import paths
        from app.version import __version__

        folder = paths.get_app_data_dir() / "logs"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / LOG_NAME
        head = [
            f"نسخه‌ی برنامه: {__version__}",
            f"زمان: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"مدل: {getattr(settings, 'model_id', '') or '-'}  فایلِ دستی: {'بله' if (getattr(settings, 'model_file_path', '') or '').strip() else 'خیر'}",
            "",
        ]
        tech = ["", "--- جزئیاتِ فنی (برایِ توسعه‌دهنده) ---"] + (report.technical or ["—"])
        target.write_text("\n".join(head) + report.text() + "\n".join(tech) + "\n", encoding="utf-8")
        return target
    except Exception:  # noqa: BLE001
        logger.warning("نوشتنِ model-diagnose.txt نشد", exc_info=True)
        return None
