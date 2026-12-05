# ادعاها ← کد و تست (CLAIMS)

**عکسِ لحظه‌ای ۲۰۲۶-۱۱-۳۰ (نسخه‌یِ ۱.۲.۳).** هر ادعایِ README (انگلیسی و فارسی) باید به یک فایلِ کد و یک تست برسد.
ستونِ «تستِ ایستا» را `tests/test_claims_table.py` می‌سنجد: فایلِ کد و تست باید باشند و نامِ تستِ ذکرشده در فایلِ تست دیده شود.
اگر ادعایی ردیابی نشد، **نرم یا حذف شد** (ستونِ وضعیت). «NOT RUN» یعنی تست یا کد هست ولی رویِ سیستمِ واقعی (ویندوز، تلگرامِ واقعی، Docker) دیده نشده.

| # | ادعا (README) | وضعیت | کد | تست | نامِ تست |
|---|---|---|---|---|---|
| 1 | هوش مصنوعی هیچ ابزارِ سبد/سفارش/پرداخت/تأیید ندارد | تأییدشده | app/core/qa_agent.py | tests/test_prompt_injection.py | test_obedient_model_cannot_run_cart_order_or_payment_tools |
| 2 | نامِ مشتری و پیام «اعتمادناپذیر» علامت می‌خورد و قانون‌هایِ ثابت حذف‌شدنی نیستند | تأییدشده | app/core/prompt_kit.py | tests/test_prompt_injection.py | test_fixed_rules_always_present_and_after_owner_text |
| 3 | توکن‌ها روی دیسک رمز می‌شوند (فایلِ تنظیمات متنِ ساده ندارد) | تأییدشده (تستِ تازه) | app/core/settings.py | tests/test_claims_table.py | test_tokens_are_not_stored_in_plaintext_in_settings_json |
| 4 | توکن‌ها از لاگ حذف می‌شوند | تأییدشده | app/core/redact.py | tests/test_redact.py | test_redacts_token_inside_url_even_without_being_told |
| 5 | تأییدِ پرداختِ **درگاه** فقط با استعلامِ موفق خودکار می‌شود (کارت‌به‌کارت دستی است) | تأییدشده؛ جمله‌یِ «همیشه تصمیمِ توست» به «برایِ کارت‌به‌کارت» محدود شد | app/core/bale_pay.py | tests/test_payments.py | test_uncertain_inquiry_never_auto_confirms |
| 6 | هر مشتری با `/forget` اسم/شماره/آدرسش را پاک می‌کند (مبلغِ سفارش می‌ماند) | تأییدشده | app/core/bot_pipeline.py | tests/test_customers.py | test_forget_removes_the_whole_customer_row_but_keeps_the_block |
| 7 | `/stop` همیشه کار می‌کند (حتی با سقفِ سیلِ پیام) | تأییدشده | app/core/bot_pipeline.py | tests/test_gate_in_pipeline.py | test_stop_works_even_when_the_flood_limit_is_exhausted |
| 8 | نصبِ نسخه‌یِ تازه فقط با امضایِ معتبر | تأییدشده | app/core/update_install.py | tests/test_update_install.py | sig_key |
| 9 | اگر نسخه‌یِ تازه بالا نیاید برمی‌گردد | تأییدشده (روی فایل‌هایِ ساختگی؛ ویندوزِ واقعی NOT RUN) | app/core/update_apply.py | tests/test_update_apply.py | test_unhealthy_new_version_rolls_back_and_reopens_the_old_one |
| 10 | پیش از هر به‌روزرسانی پشتیبان گرفته می‌شود | تأییدشده | app/core/update_install.py | tests/test_update_install.py | backup |
| 11 | خریدِ دوباره‌یِ موجودی تا پایانِ پرداخت رزرو می‌ماند | تأییدشده | app/core/orders.py | tests/test_orders.py | رزرو |
| 12 | واردکردنِ اکسل/CSV با شماره‌یِ سطرِ خطا؛ فایلِ حمله پیامِ فارسی می‌گیرد | تأییدشده | app/core/product_import.py | tests/test_attack_files.py | test_cell_reference_far_beyond_excel_limits_is_rejected_fast |
| 13 | مدل‌هایِ زیرِ ۱ میلیارد «فقط امتحان» حساب می‌شوند | تأییدشده | app/core/model_catalog.py | tests/test_gguf_meta.py | test_is_tiny_prefers_metadata_over_file_size |
| 14 | «بررسیِ مدل» فایل، قالب، اجرا، رم، بار شدن و پاسخ را می‌سنجد (شش مرحله) | تأییدشده (با مدلِ جعلی؛ مدلِ واقعی NOT RUN) | app/core/model_diagnose.py | tests/test_model_ram_guard.py | test_failed_earlier_steps_list_ram_as_skipped |
| 15 | بررسیِ خودکارِ نسخه‌یِ تازه در GitHub، قابلِ خاموش‌کردن | تأییدشده | app/core/settings.py | tests/test_updater.py | update_check_enabled |
| 16 | «بدونِ telemetry»: فقط تلگرام/بله، دانلودِ مدل، بسته‌یِ GPU و بررسیِ GitHub | **نرم‌شد** («هیچ‌چیز آپلود نمی‌شود» حذف شد؛ پیام‌ها از تلگرام/بله می‌گذرند). فقط هاست‌هایِ **ثابتِ** کد سنجیده می‌شود، نه آن‌چه کاربر وارد کرده (پروکسی) | scripts/list_network_hosts.py | tests/test_network_hosts.py | test_every_hardcoded_host_is_explicitly_allowed |
| 17 | حالتِ سرور با Docker compose | NOT RUN (Docker اینجا نبود)؛ فقط سازگاریِ مستند با فایل‌ها سنجیده شد | docker-compose.yml | tests/test_server_mode_banner.py | test_doc_commands_exist_in_project_files |

## جمله‌هایِ نرم‌شده یا حذف‌شده

- «نیازی به سرور نیست و **هیچ‌چیز آپلود نمی‌شود**» ← «تحلیل یا گزارشِ مصرفی فرستاده نمی‌شود؛ پیام‌ها فقط از تلگرام یا بله می‌گذرند» (ردیف ۱۶).
- «تأییدِ پرداختِ کارت‌به‌کارت همیشه تصمیمِ توست» ← همان جمله با «کارت‌به‌کارت»، چون تأییدِ **درگاه** خودکار است (ردیف ۵). برای کارت‌به‌کارت تستِ مستقیمِ «هرگز خودکار نمی‌شود» ندارم؛ تستِ ردیف ۵ فقط درگاه را پوشش می‌دهد.
- «تا جایی که تست شده»: ردیف‌هایِ ۹، ۱۴، ۱۷ فقط با فایل‌ها و مدلِ ساختگی دیده شده‌اند؛ رویِ ویندوزِ واقعی، مدلِ واقعی و Docker اجرا نشده‌اند.
