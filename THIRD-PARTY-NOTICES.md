# لایسنسِ بخش‌هایِ دیگر و مدل‌ها (THIRD-PARTY-NOTICES)

این برنامه (MIT) از بخش‌هایِ زیر استفاده می‌کند. **این فهرست از حافظه و از کارتِ مدل‌ها نوشته شده و با متنِ رسمیِ هر لایسنس
تطبیق داده نشده است** (محیطِ ساخت اینترنت نداشت). پیش از فروشِ تجاری، لایسنسِ هر مورد را از لینکِ خودش بخوان.

## کتابخانه‌ها و ابزارها

| بخش | کار | لایسنس (طبقِ اطلاعِ ما) |
|---|---|---|
| llama.cpp | اجرایِ مدل | MIT |
| llama-cpp-python | اتصالِ پایتون به llama.cpp | MIT |
| Flet و flet-desktop | رابطِ برنامه | Apache-2.0 |
| aiogram | ربات تلگرام و بله | MIT |
| aiohttp | درخواستِ شبکه | Apache-2.0 |
| aiohttp-socks | پروکسی | Apache-2.0 |
| cryptography | رمزِ کلید و دیتا | Apache-2.0 یا BSD-3-Clause |
| psutil | سنجشِ رم و پردازه | BSD-3-Clause |
| segno | QR | BSD-3-Clause |
| fpdf2 | PDFِ فاکتور | LGPL-3.0 |
| uharfbuzz | شکل‌دهیِ متنِ فارسی | Apache-2.0 |
| fontTools | بررسیِ قلم | MIT |
| Vazirmatn (قلم) | نمایشِ فارسی | SIL OFL-1.1 |

(Pillow در این نسخه در `app/` استفاده نمی‌شود و این‌جا نیامده.)

## مدل‌هایِ هوش مصنوعیِ فهرستِ برنامه

برنامه مدل را همراهِ خودش نمی‌آورد؛ کاربر از مخزنِ نام‌برده دانلود می‌کند. ستونِ چهارم یعنی «می‌شود در ربات فروشگاهِ تجاری به‌کار برد؟»:
«شرط دارد یا تأیید نشده» یعنی باید خودت شرایطِ لایسنس را بخوانی. برنامه چنین مدلی را «پیشنهادِ ما» نمی‌کند و در حالتِ فروشگاه
برچسبِ قرمزِ «برایِ فروش بررسی شود» روی آن می‌گذارد.

| مدل | مخزنِ دانلود | لایسنسِ ثبت‌شده | فروشِ تجاری | صفحه‌یِ لایسنس |
|---|---|---|---|---|
| Qwen2.5 0.5B | `Qwen/Qwen2.5-0.5B-Instruct-GGUF` | apache-2.0 | **آزاد برایِ فروش** | https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct |
| Qwen3 0.6B | `Qwen/Qwen3-0.6B-GGUF` | apache-2.0 | **آزاد برایِ فروش** | https://huggingface.co/Qwen/Qwen3-0.6B |
| Qwen2.5 1.5B | `Qwen/Qwen2.5-1.5B-Instruct-GGUF` | apache-2.0 | **آزاد برایِ فروش** | https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct |
| Qwen3.5 2B | `unsloth/Qwen3.5-2B-GGUF` | apache-2.0 | **آزاد برایِ فروش** | https://huggingface.co/Qwen/Qwen3.5-2B |
| Gemma 2 2B | `bartowski/gemma-2-2b-it-GGUF` | gemma (شرایطِ استفاده‌ی گوگل) | **شرط دارد یا تأیید نشده** | https://ai.google.dev/gemma/terms |
| Qwen2.5 3B | `bartowski/Qwen2.5-3B-Instruct-GGUF` | qwen-research (کاربردِ تجاری را خودت بررسی کن) | **غیرتجاری** | https://huggingface.co/Qwen/Qwen2.5-3B-Instruct |
| Llama 3.2 3B | `bartowski/Llama-3.2-3B-Instruct-GGUF` | llama3.2 (شرایطِ استفاده‌ی متا) | **شرط دارد یا تأیید نشده** | https://www.llama.com/llama3_2/license/ |
| Qwen3 4B | `lmstudio-community/Qwen3-4B-Instruct-2507-GGUF` | apache-2.0 | **آزاد برایِ فروش** | https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 |
| Qwen3.5 4B | `unsloth/Qwen3.5-4B-GGUF` | apache-2.0 | **آزاد برایِ فروش** | https://huggingface.co/Qwen/Qwen3.5-4B |
| Qwen2.5 7B | `bartowski/Qwen2.5-7B-Instruct-GGUF` | apache-2.0 | **آزاد برایِ فروش** | https://huggingface.co/Qwen/Qwen2.5-7B-Instruct |
| Aya Expanse 8B | `bartowski/aya-expanse-8b-GGUF` | cc-by-nc-4.0 (غیرتجاری) | **غیرتجاری** | https://huggingface.co/CohereLabs/aya-expanse-8b |
| Gemma 2 9B | `bartowski/gemma-2-9b-it-GGUF` | gemma (شرایطِ استفاده‌ی گوگل) | **شرط دارد یا تأیید نشده** | https://ai.google.dev/gemma/terms |
| Qwen3.5 9B | `unsloth/Qwen3.5-9B-GGUF` | apache-2.0 | **آزاد برایِ فروش** | https://huggingface.co/Qwen/Qwen3.5-9B |
| Qwen2.5 14B | `bartowski/Qwen2.5-14B-Instruct-GGUF` | apache-2.0 | **آزاد برایِ فروش** | https://huggingface.co/Qwen/Qwen2.5-14B-Instruct |

نکته‌ها: Qwen2.5 3B و Aya Expanse غیرتجاری‌اند؛ Gemma و Llama شرطِ استفاده دارند (سیاستِ استفاده، ذکرِ نام و…) و «شرط دارد»
شمرده شده‌اند. لایسنسِ Qwen3.5 را از کارتِ مدل‌هایِ مشتق (که لایسنسِ مدلِ پایه را Apache-2.0 نوشته‌اند) خواندیم، نه از خودِ مخزنِ Qwen؛ همین را هم باید خودت یک بار ببینی.
