"""
موتورِ هوش مصنوعیِ **فقط محلی**.

از نسخه‌ی ۱.۰.۰ هیچ تماسی با سرویس بیرونی گرفته نمی‌شه: مدلِ GGUF روی کامپیوترِ خودِ فروشنده
اجرا می‌شه (llama-cpp-python) و هیچ پیامِ مشتری از دستگاه بیرون نمی‌ره.

`LocalEngine` عمداً llama_cpp را «تنبل» (داخلِ متد، نه بالای فایل) ایمپورت می‌کنه تا بقیه‌ی
برنامه — و تست‌های CI که llama ندارند — بدونِ این کتابخونه‌ی سنگین هم کار و تست بشن.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.core import tool_protocol

logger = logging.getLogger(__name__)

# بعضی قالب‌های گفتگو بلوکِ «تفکر» می‌سازن. مدل‌هایِ کاتالوگ ما در حالتِ بدونِ تفکر اجرا
# می‌شن، ولی این پاک‌سازیِ خروجی عمداً می‌مونه: اگر روزی قالبی بلوکِ تفکر را داخلِ content
# بریزه، هرگز توی چتِ مشتری چاپ نمی‌شه.
_THINK_OPEN = "<" + "think"
_THINK_CLOSE = "<" + "/" + "think" + ">"
_THINK_BLOCK = re.compile(re.escape(_THINK_OPEN) + r"\b[^>]*>.*?" + re.escape(_THINK_CLOSE), re.DOTALL)


class AiEngineError(Exception):
    """خطای قابل‌نمایش به کاربر (فارسی) برای هر مشکلی در اجرای مدل."""


@dataclass
class ChatMessage:
    role: str  # "user" یا "assistant"
    content: str


def _strip_think(text: str) -> str:
    """بلوکِ «تفکر» را کامل می‌بردارد، حتی اگر برچسب‌ها نصفه باشند.

    چرا این‌قدر وسوس: اگر قالبِ گفتگوی مدلی بلوکِ تفکر را داخلِ content بریزد و ما فقط
    برچسب‌ها را پاک کنیم، استدلالِ خامِ مدل برای مشتری می‌رود. پس: جفت‌هایِ کامل حذف
    می‌شن، هر برچسبِ بازِ بی‌بست هم تا پایانِ متن دور ریخته می‌شه، و برچسبِ بستِ یتیم
    پاک می‌شه تا چیزی شبیه تگ در پاسخِ مشتری نماند."""
    if _THINK_OPEN not in text and _THINK_CLOSE not in text:
        return text.strip()
    cleaned = _THINK_BLOCK.sub("", text)
    open_at = cleaned.find(_THINK_OPEN)
    if open_at != -1 and cleaned.find(_THINK_CLOSE, open_at) == -1:
        cleaned = cleaned[:open_at]  # بازِ بی‌بست: هرچه از اینجا آمد تفکرِ نیمه‌کاره بود
    cleaned = cleaned.replace(_THINK_CLOSE, "").replace(_THINK_OPEN, "")
    return cleaned.strip()


def _trim_history(
    system_prompt: str, history: list[ChatMessage], new_message: str, max_chars: int
) -> list[ChatMessage]:
    """پیام‌های قدیمی‌تر رو از ابتدا کنار می‌ذاره تا کل مکالمه از max_chars
    کاراکتر رد نشه. تخمین کاراکتر به‌جای توکن — ساده و برای این فاز کافیه."""
    budget = max_chars - len(system_prompt) - len(new_message)
    trimmed: list[ChatMessage] = []
    used = 0
    for msg in reversed(history):
        cost = len(msg.content) + 20  # کمی حاشیه برای فرمت هر پیام
        if used + cost > budget:
            break
        trimmed.insert(0, msg)
        used += cost
    return trimmed


def _tool_messages_chars(tool_messages: list) -> int:
    """حجمِ تبادل‌های ابزارِ همین نوبت (نتیجه‌ی کارِ ایجنت) — از بودجه‌ی تاریخچه کم
    می‌شه تا پرامپتِ نهایی از پنجره‌ی زمینه‌ی مدل بیرون نزنه."""
    total = 0
    for m in tool_messages:
        total += len(m.get("content") or "")
        for call in m.get("tool_calls") or []:
            total += len(call["name"]) + len(json.dumps(call["arguments"], ensure_ascii=False)) + 40
    return total


CONTINUE_PROMPT = "ادامه بده؛ دقیقاً از همان‌جا که قطع شد و چیزی را تکرار نکن."
_SENTENCE_ENDS = (".", "؟", "!", "؛", "…", "?", "\n")


def _join_continuation(first: str, more: str) -> str:
    """ادامه را به پاسخ می‌چسباند؛ اگر مدل از اول شروع کرد (تکرار)، همان تکرار را نادیده می‌گیرد."""
    more = (more or "").strip()
    head = first.strip()[:30]
    if not more or (len(head) >= 12 and more.startswith(head)):
        return first
    sep = "" if first.endswith((" ", "\n")) else " "
    return first + sep + more


def _trim_to_sentence(text: str) -> str:
    """متنِ نصفه‌مانده را تا آخرین جمله‌ی کامل کوتاه می‌کند (اگر جمله‌ی کاملی نبود، همان‌طور می‌ماند)."""
    stripped = text.rstrip()
    if stripped.endswith(_SENTENCE_ENDS):
        return stripped
    cut = max(stripped.rfind(mark) for mark in _SENTENCE_ENDS)
    return stripped[: cut + 1] if cut >= max(20, len(stripped) // 3) else stripped


class LocalEngine:
    # یه نمونه‌ی Llama نباید هم‌زمان از چند ترد صدا زده بشه (حالتِ داخلیش خراب
    # می‌شه) — پایپ‌لاین ربات تماس‌های محلی رو پشت یه قفل سریالی می‌کنه.
    concurrent_safe = False

    # سقفِ خروجیِ «کلاسیک» وقتی تنظیمِ خودکار خاموش است (رفتارِ قدیمیِ ۱.۰.۰).
    FLAT_REPLY_TOKENS = 512
    FLAT_TOOL_TOKENS = 700

    def __init__(
        self,
        model_path: Path,
        n_ctx: int = 4096,
        n_gpu_layers: int = 0,  # ۰ = خودکار؛ بیلدِ رسمیِ برنامه CPU-only است پس همان ۰ می‌ماند
        n_threads: Optional[int] = None,
        model_id: str = "",
        adaptive_tokens: bool = True,
        token_history: bool = True,
    ):
        self.model_path = Path(model_path)
        self.n_ctx = int(n_ctx)
        self.n_gpu_layers = int(n_gpu_layers)
        self.n_threads = n_threads
        self.model_id = model_id
        self.adaptive_tokens = bool(adaptive_tokens)
        self.token_history = bool(token_history)
        self._llm = None
        self.record_usage = True
        self.last_usage: dict = {}
        self.simple_mode = False  # مدلِ بسیار کوچک: بدونِ پروتکلِ ابزار (bot_pipeline._qa_enabled)
        self.fallback_note = ""  # اگر با GPU بار نشد و با CPU بالا آمد، دلیلش اینجا (برایِ «بررسیِ مدل» و لاگ)

    # ------------------------------------------------------ بودجه و تاریخچه

    def reply_tokens(self, user_message: str, tools: bool = False) -> int:
        """سقفِ پاسخ به‌تناسبِ پرسش؛ با سؤالِ کوتاه پاسخِ کوتاه، با سؤالِ بلندتر فضایِ بیشتر.

        هیچ‌وقت بیشتر از نصفِ پنجره‌ی زمینه نمی‌شه، وگرنه بودجه‌ی تاریخچه منفی می‌شه و
        مدل «بدونِ حافظه» جواب می‌ده."""
        if not self.adaptive_tokens:
            want = self.FLAT_TOOL_TOKENS if tools else self.FLAT_REPLY_TOKENS
        else:
            from app.core import token_budget

            want = token_budget.pick_max_tokens(user_message, tools=tools)
        return max(64, min(want, self.n_ctx // 2)) if self.n_ctx else want

    def _history(self, system_prompt: str, history: list, user_message: str, reply_tokens: int, tool_chars: int = 0) -> list:
        """پیام‌هایِ قدیمی را تا جا شدنِ همه‌چیز در پنجره‌ی زمینه کم می‌کنه.

        حالتِ پیش‌فرض «توکنی» است (``token_opt_history_window``): تخمینِ کاراکتریِ قدیمی روی
        فارسی خطا دارد و گاه پاسخ از وسط می‌برد."""
        if self.token_history:
            from app.core import token_budget

            return token_budget.fit_history(
                system_prompt, history, user_message, self.n_ctx,
                reply_tokens=reply_tokens, extra_tokens=int(tool_chars / 2.5) + 1,  # همان قاعده‌ی تخمینِ توکنِ فارسی
            )
        max_chars = self.n_ctx * (2 if tool_chars else 3) - tool_chars
        return _trim_history(system_prompt, history, user_message, max_chars=max(256, max_chars))

    def _complete(self, messages: list, max_tokens: int, temperature: float = 0.4, stop: Optional[list] = None) -> tuple[str, str, dict]:
        """(متن، finish_reason، usage) — ``finish_reason`` نگه داشته می‌شه تا «پاسخ نصفه ماند» دیده بشه."""
        kwargs = dict(messages=messages, temperature=temperature, max_tokens=max_tokens)
        if stop:
            kwargs["stop"] = stop
        result = self._llm.create_chat_completion(**kwargs)
        choice = result["choices"][0]
        usage = result.get("usage") if isinstance(result, dict) else None
        return _strip_think(choice["message"].get("content") or ""), (choice.get("finish_reason") or ""), dict(usage) if isinstance(usage, dict) else {}

    def _ensure_loaded(self) -> None:
        if self._llm is not None:
            return
        if not self.model_path.exists():
            raise AiEngineError("فایلِ مدل هنوز دانلود نشده. از صفحه‌ی «هوش مصنوعی» دانلودش کن.")
        try:
            from llama_cpp import Llama  # ایمپورت تنبل — عمداً همین‌جا، نه بالای فایل
        except ImportError as exc:
            raise AiEngineError("کتابخونه‌ی llama-cpp-python روی این سیستم نصب نیست.") from exc

        kwargs = dict(
            model_path=str(self.model_path),
            n_ctx=self.n_ctx,
            n_gpu_layers=self.n_gpu_layers,
            verbose=False,
        )
        if self.n_threads:
            kwargs["n_threads"] = int(self.n_threads)
        try:
            self._llm = Llama(**kwargs)
            return
        except Exception as exc:  # noqa: BLE001
            logger.warning("خطایِ نادیده‌گرفته‌شده در _ensure_loaded", exc_info=True)
            first_error = exc
        from app.core import model_diagnose

        logger.warning("بارگذاریِ مدل شکست خورد (n_gpu_layers=%s): %s: %s", self.n_gpu_layers, type(first_error).__name__, first_error, exc_info=first_error)
        info = model_diagnose.explain(first_error, self.model_path)
        # فقط خطایِ مربوط به GPU (یا نامعلوم) ارزشِ تلاشِ دوباره با CPU را دارد؛ فایلِ خراب، مدلِ ناشناخته،
        # مسیرِ نامناسب یا کمبودِ رم با CPU هم همان‌طور شکست می‌خورد، پس بی‌درنگ پیامِ فارسی می‌دهیم (A2).
        if self.n_gpu_layers != 0 and info.code in model_diagnose.GPU_FALLBACK_CODES:
            # با کارتِ گرافیک بار نشد؛ یک‌بار خودکار با پردازنده (CPU) تلاش می‌کنیم و به کاربر می‌گوییم (۱٫۲٫۳).
            if info.code in ("gpu_build", "gpu_memory"):  # فقط علتِ قطعیِ GPU، پرچمِ «تا بستنِ برنامه GPU نه» را می‌گذارد
                _GPU.mark_load_failed()
            kwargs["n_gpu_layers"] = 0
            try:
                self._llm = Llama(**kwargs)
            except Exception as exc:  # noqa: BLE001
                logger.warning("بارگذاری با CPU هم شکست خورد: %s: %s", type(exc).__name__, exc, exc_info=exc)
                raise AiEngineError(model_diagnose.explain(exc, self.model_path).text()) from exc
            self.n_gpu_layers = 0
            self.fallback_note = "با کارتِ گرافیک بار نشد؛ برنامه خودکار با پردازنده (CPU) بالا آوردش. کندتر است ولی کار می‌کند."
            logger.warning(self.fallback_note)
            return
        raise AiEngineError(model_diagnose.explain(first_error, self.model_path).text()) from first_error

    def chat(self, system_prompt: str, history: list[ChatMessage], user_message: str) -> str:
        self._ensure_loaded()
        trimmed = self._history(system_prompt, history, user_message, self.reply_tokens(user_message))
        messages = [{"role": "system", "content": system_prompt}]
        messages += [{"role": m.role, "content": m.content} for m in trimmed]
        messages.append({"role": "user", "content": user_message})

        began = time.monotonic()
        budget = self.reply_tokens(user_message)
        usage: dict = {}
        try:
            answer, reason, usage = self._complete(messages, budget)
            if reason == "length" and answer.strip():
                # پاسخ نصفه ماند (۱٫۲٫۰): به‌جای تکرارِ کاملِ درخواست با سقفِ بزرگ‌تر (که کندی را فقط چند برابر می‌کرد)،
                # یک «ادامه»ی محدود و بدون تکرار از همان‌جا که قطع شد. اگر باز هم ناتمام ماند، تا آخرین جمله‌ی کامل بریده می‌شود.
                trimmed = self._history(system_prompt, history, user_message, budget * 2)
                cont = [{"role": "system", "content": system_prompt}]
                cont += [{"role": m.role, "content": m.content} for m in trimmed]
                cont.append({"role": "user", "content": user_message})
                cont.append({"role": "assistant", "content": answer})
                cont.append({"role": "user", "content": CONTINUE_PROMPT})
                more, reason, usage = self._complete(cont, budget)
                answer = _join_continuation(answer, more)
                messages = cont
                if reason == "length":
                    answer = _trim_to_sentence(answer)
        except Exception as exc:
            self._note_failure(messages, user_message, began)
            raise AiEngineError(self._run_failure_text(exc)) from exc

        self._note_usage(usage, messages, answer, began, "chat")
        return answer

    def _note_usage(self, usage: dict, messages: list, answer: str, began: float, kind: str) -> None:
        self.last_usage = dict(usage) if "prompt_tokens" in usage else {}
        if not self.record_usage:
            return
        from app.core import ai_usage, token_budget

        ai_usage.record_call(
            provider_id="local",
            model=self.model_id or self.model_path.name,
            kind=kind,
            ok=True,
            latency_ms=int((time.monotonic() - began) * 1000),
            estimated=not self.last_usage,
            prompt_tokens=self.last_usage.get("prompt_tokens") or token_budget.messages_tokens(messages),
            completion_tokens=self.last_usage.get("completion_tokens") or token_budget.estimate_tokens(answer or ""),
        )

    def _run_failure_text(self, exc: Exception) -> str:
        """پیامِ فارسیِ ساده برایِ خطایِ حینِ پاسخ؛ متنِ فنی فقط در لاگ می‌رود (۱٫۲٫۳)."""
        from app.core import model_diagnose

        logger.warning("اجرای مدل محلی شکست خورد: %s: %s", type(exc).__name__, exc, exc_info=exc)
        return "اجرای مدل محلی شکست خورد: " + model_diagnose.explain(exc, self.model_path, stage="run").text()

    def _note_failure(self, messages: list, user_message: str, began: float) -> None:
        """ردیفِ «ناموفق» برای اینکه صفحهٔ مصرف و عیب‌یاب ببینند مدل واقعاً جواب نداده (هزینهٔ رم هم سوخته است)."""
        if not self.record_usage:
            return
        from app.core import ai_usage, token_budget

        ai_usage.record_call(
            provider_id="local", model=self.model_id or self.model_path.name, kind="chat", ok=False,
            latency_ms=int((time.monotonic() - began) * 1000), estimated=True,
            prompt_tokens=token_budget.messages_tokens(messages), completion_tokens=token_budget.estimate_tokens(user_message or ""),
        )

    def chat_tools(
        self, system_prompt: str, history: list[ChatMessage], user_message: str, tools: list, tool_messages: list
    ) -> tool_protocol.ToolTurn:
        """مدل‌هایِ محلی همیشه با پروتکلِ متنی کار می‌کنن — بدونِ وابستگی به chat_formatِ
        خاصِ llama-cpp. ``stop`` جلوی حدس‌زدنِ نتیجه‌ی ابزار رو می‌گیره (پارسر تگِ
        بسته‌نشده رو هم می‌پذیره)."""
        self._ensure_loaded()
        tool_chars = _tool_messages_chars(tool_messages)
        budget = self.reply_tokens(user_message, tools=True)
        trimmed = self._history(system_prompt, history, user_message, budget, tool_chars=tool_chars)
        messages = tool_protocol.to_text_messages(system_prompt, trimmed, user_message, tool_messages, tools)
        began = time.monotonic()
        stop = [tool_protocol.CLOSE_TAG, tool_protocol.RESULT_OPEN]
        try:
            content, reason, usage = self._complete(messages, budget, temperature=0.3, stop=stop)
            turn = tool_protocol.parse_text_turn(content)
            if not turn.tool_calls and reason == "length":
                # پاسخِ نصفه *بدونِ درخواستِ ابزار*: یک‌بار با سقفِ دوبله — وگرنه جوابِ کاملِ مشتری هرگز نمی‌رسه.
                trimmed = self._history(system_prompt, history, user_message, budget * 2, tool_chars=tool_chars)
                messages = tool_protocol.to_text_messages(system_prompt, trimmed, user_message, tool_messages, tools)
                content, reason, usage = self._complete(messages, budget * 2, temperature=0.3, stop=stop)
                turn = tool_protocol.parse_text_turn(content)
        except Exception as exc:
            self._note_failure(messages, user_message, began)
            raise AiEngineError(self._run_failure_text(exc)) from exc
        self._note_usage(usage, messages, content, began, "tools")
        return turn

    def unload(self) -> None:
        """حافظه‌ی مدل را آزاد می‌کنه (برنامه روی لپ‌تاپِ ۴ گیگ اجرا می‌شه؛ نگه‌داشتنِ مدل
        وقتی ربات خاموشه بی‌رحمانه‌ست)."""
        llm, self._llm = self._llm, None
        if llm is not None:
            try:
                llm.close()
            except Exception:  # noqa: BLE001
                logger.warning("خطایِ نادیده‌گرفته‌شده در unload", exc_info=True)
                llm = None
            del llm

    # --------------------------------------------- آزمایش (برایِ UI و عیب‌یاب)

    def self_test(self) -> tuple:
        """(ok, پیام) — یک پرسشِ ثابتِ فارسی؛ نشان می‌ده مدل واقعاً لود و پاسخ می‌ده."""
        try:
            answer = self.chat(
                "تو یک دستیار فارسی‌زبانی. فقط جوابِ کوتاهِ خواسته‌شده را بنویس.",
                [],
                "فقط این عبارت را تکرار کن: آماده‌ام",
            )
        except AiEngineError as exc:
            return False, str(exc)
        if not answer:
            return False, "مدل پاس نداد؛ ممکنه رمِ سیستم کافی نباشه."
        return True, f"✅ مدل پاسخ داد: {answer[:80]}"


def engine_readiness(settings) -> tuple:
    """(آماده است؟, کلیدِ i18nِ علت) — دروازه‌ی یکسان برایِ صفحه‌ی خانه، راهنمای شروع و عیب‌یاب."""
    from app.core import model_catalog

    if settings is None:
        return False, "ai.ready.none"
    explicit = (getattr(settings, "model_file_path", "") or "").strip()
    path = resolve_model_path(settings)
    if path is None:
        if explicit:
            # مالک مسیری داده ولی فایلِ معتبرِ GGUF نیست؛ «مدلی انتخاب نشده» گفتنِ این را گمراه‌کننده می‌کند.
            return False, "ai.ready.path_invalid"
        return False, "ai.ready.no_model_selected"
    if not path.is_file():
        return False, "ai.ready.not_downloaded"
    if not _llama_available():
        return False, "ai.ready.llama_missing"
    # اگر مسیرِ فایلِ صریحِ کاربر معتبر باشد، آن مسیر بر انتخابِ مدلِ قدیمی/غیرفعال برتری دارد.
    # فقط در حالتِ انتخابِ خودکار از کاتالوگ است که اعتبارِ سایز/فایلِ مدل باید به‌صورتِ دقیق بررسی شود.
    if explicit:
        return True, "ai.ready.ok"
    entry = model_catalog.get_entry(getattr(settings, "model_id", "") or "")
    if entry and not downloader_ok(path, entry):
        return False, "ai.ready.file_invalid"
    return True, "ai.ready.ok"


def downloader_ok(path: Path, entry) -> bool:
    from app.core import downloader

    return downloader.is_downloaded(path, entry.expected_size)


def _llama_available() -> bool:
    import importlib.util

    return importlib.util.find_spec("llama_cpp") is not None


class _GpuState:
    """وضعیتِ GPU برایِ کلِ اجرا (C4): کشِ «این بیلد GPU دارد؟» و پرچمِ «بارگذاری با GPU شکست خورد».

    چند ترد (ربات، صفحه‌یِ «بررسیِ مدل»، نصبِ بسته‌یِ GPU) می‌خوانند و می‌نویسند، پس همه‌چیز پشتِ یک قفل است.
    پرچمِ شکست یعنی «تا بستنِ برنامه یا نصبِ دوباره‌یِ موتور، دیگر GPU امتحان نشود».
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._offload: Optional[bool] = None
        self._load_failed = False

    def offload(self) -> Optional[bool]:
        with self._lock:
            return self._offload

    def set_offload(self, value: bool) -> None:
        with self._lock:
            self._offload = value

    def load_failed(self) -> bool:
        with self._lock:
            return self._load_failed

    def mark_load_failed(self) -> None:
        with self._lock:
            self._load_failed = True

    def reset(self) -> None:
        with self._lock:
            self._offload = None
            self._load_failed = False


_GPU = _GpuState()


def gpu_load_failed() -> bool:
    """آیا در همین اجرا بارگذاریِ مدل به‌خاطرِ GPU شکست خورده است؟"""
    return _GPU.load_failed()


def gpu_offload_available(force: bool = False) -> bool:
    """آیا *همین* بیلدِ llama-cpp می‌تواند لایه روی GPU بگذارد؟ حدس نه، پرس‌وجو.

    بیلدِ رسمیِ برنامه (و بسته‌هایِ آماده) از شاخه‌ی CPU installed می‌شود، پس پاسخِ این تابع
    False است و «لایه‌هایِ GPU» هیچ اثری ندارد — دقیقاً همان ابهامی که کاربر باید پیش از
    تغییرِ عدد بداند. ``app.core.gpu_pack`` همین ابهام را برطرف می‌کند: اگر بستهٔ شتاب نصب و
    راستی‌آزمایی شده باشد، مسیرِ کشفِ کتابخانه پیش از اولین import روی همان بسته می‌رود و
    پاسخِ این تابع از *بیلدِ CUDA* می‌آید. اگر llama_cpp نباشد یا تابع را نداشته باشد هم False
    برمی‌گردد. پاسخ کش می‌شود؛ بعدِ هر عوض‌شدنِ بیلد ``reset_gpu_offload_cache()`` لازم است."""
    cached = _GPU.offload()
    if cached is not None and not force:
        return cached
    supported = False
    try:
        import llama_cpp

        supported = bool(llama_cpp.llama_supports_gpu_offload())
    except Exception:  # noqa: BLE001 — نبودِ کتابخانه/سمبل = همان «CPU-only» بودن
        logger.warning("خطایِ نادیده‌گرفته‌شده در gpu_offload_available", exc_info=True)
        supported = False
    _GPU.set_offload(supported)
    return supported


def reset_gpu_offload_cache() -> None:
    """برایِ تست‌ها و بعدِ نصبِ دوباره‌ی موتور."""
    _GPU.reset()


def resolve_model_path(settings) -> Optional[Path]:
    """مسیرِ فایلِ GGUFِ انتخاب‌شده.

    اولویت با فایلِ واردشده‌ی خودِ کاربر (`model_file_path`) است؛ بعدِ مدلِ کاتالوگ در
    پوشه‌ی مدل‌ها. هیچ مسیرِ دلخواهی بدونِ بررسی پذیرفته نمی‌شه: باید یک فایلِ GGUFِ معمولی
    (نه پوشه، نه پیوندِ سمبولیک) باشه و پسوندِ .gguf داشته باشه."""
    from app.core import model_catalog

    explicit = (getattr(settings, "model_file_path", "") or "").strip()
    if explicit:
        candidate = Path(expanded_user(explicit))
        if candidate.is_file() and not candidate.is_symlink() and candidate.suffix.lower() == ".gguf":
            return candidate
        return None
    entry = model_catalog.get_entry(getattr(settings, "model_id", "") or "")
    if entry is None:
        return None
    return Path(settings.get_model_storage_dir()) / entry.filename


def expanded_user(text: str) -> str:
    from pathlib import Path as _P

    return str(_P(text).expanduser())


def gpu_layer_tier(vram_gb: float, model_size_bytes: int) -> int:
    """طبقه‌بندیِ خالصِ «چند لایه با این VRAM؟» — بدونِ پرس‌وجو از بیلد.

    از ``auto_gpu_layers`` جدا شده تا ``gpu_pack`` بتواند دقیقاً همان عددِ تولیدی را در
    آزمایشِ بارگذاریِ مدل به کار بگیرد (دو نسخه‌ی یک قاعده نداشته باشیم)."""
    vram = float(vram_gb or 0)
    if vram < 2.0:
        return 0
    model_gb = max(0.0, (model_size_bytes or 0) / (1024**3))
    if vram >= model_gb + 1.5:
        return -1
    if vram >= model_gb * 0.4:
        return -11
    return 0


def auto_gpu_layers(hw, model_size_bytes: int) -> int:
    """«چند لایه روی GPU؟» را از خودِ سیستم می‌پرسه، نه از نامِ کارت (قلم ۱۴ مستر‌پرامپت).

    پاسخِ ``gpu_offload_available`` از *بیلدِ بارگذاری‌شده* می‌آید. بیلدِ رسمیِ بسته فقط-CPU است،
    پس تا وقتی «بستهٔ شتابِ گرافیکی» (``app.core.gpu_pack``) نصب نشده این‌جا همیشه ۰ برمی‌گرده —
    یعنی هیچ عددِ ساختگیِ GPU به مدل داده نمی‌شه. بعدِ نصبِ بسته (یا با بیلدِ CUDAیِ خودِ کاربر)
    که توان تأیید شد: با VRAMِ کافی مدلِ کامل روی گرافیک (‎-۱)، و با VRAMِ نصفه‌نیمه همه‌ی لایه‌ها
    جز ده لایه‌ی آخر (‎-۱۱) تا مدل در حافظه‌ی گرافیک جا بشه.
    """
    if _GPU.load_failed() or not gpu_offload_available():
        return 0
    return gpu_layer_tier(getattr(hw, "gpu_vram_gb", 0), model_size_bytes)


def build_engine_from_settings(settings) -> LocalEngine:
    """موتور را از AppSettings می‌سازد (بارگذاریِ واقعی تنبل و در اولین تماس است)."""
    from app.core import gpu_pack, hardware, model_catalog

    # قلم ۲: اگر بستهٔ شتابِ گرافیکی نصب شده باشد، همین‌جا (پیش از اولین ``import llama_cpp``)
    # مسیرِ کشفِ کتابخانه روی آن گذاشته می‌شود. هیچ چیزِ دیگری در این تابع عوض نشده است؛
    # نبودِ بسته = رفتارِ قبلیِ دقیق.
    gpu_pack.ensure_active(settings)

    if not _llama_available():
        raise AiEngineError(
            "ماشیینِ اجرایِ مدل (llama-cpp-python) روی این سیستم نیست. اگر از فایلِ نصبی استفاده "
            "می‌کنی باید همین باشد؛ اگر از سورس اجرا می‌کنی: pip install -r requirements.txt"
        )
    path = resolve_model_path(settings)
    if path is None:
        raise AiEngineError("هیچ مدلِ هوش مصنوعی انتخاب یا دانلود نشده.")
    if not path.is_file():
        raise AiEngineError(f"فایلِ مدل پیدا نشد: {path.name}")

    hw = hardware.detect()
    entry = model_catalog.get_entry(getattr(settings, "model_id", "") or "")
    size_bytes = path.stat().st_size
    n_ctx = int(getattr(settings, "ai_context_tokens", 0) or 0)
    if n_ctx <= 0:
        if entry is not None:
            n_ctx = model_catalog.auto_context_tokens(hw, entry)
        else:
            n_ctx = 4096 if size_bytes < 3 * (1024**3) else 8192
    threads = int(getattr(settings, "ai_threads", 0) or 0) or model_catalog.auto_threads(hw)
    gpu_layers = int(getattr(settings, "ai_gpu_layers", 0) or 0)
    if gpu_layers == 0:
        gpu_layers = auto_gpu_layers(hw, size_bytes)  # ۰ = خودکار، نه «همیشه CPU»
    engine = LocalEngine(
        model_path=path,
        n_ctx=n_ctx,
        n_gpu_layers=gpu_layers,
        n_threads=threads,
        model_id=getattr(settings, "model_id", "") or path.name,
        adaptive_tokens=bool(getattr(settings, "token_opt_max_tokens", True)),
        token_history=bool(getattr(settings, "token_opt_history_window", True)),
    )
    from app.core import model_diagnose

    # «حالتِ ساده» برایِ مدل‌هایِ زیرِ ۱ میلیارد، مگر کاربر «ابزار را به‌هرحال روشن کن» را زده باشد (B2)
    engine.simple_mode = model_diagnose.is_tiny(settings) and not bool(getattr(settings, "ai_force_tools", False))
    return engine
