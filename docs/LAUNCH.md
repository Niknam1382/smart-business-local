# برنامه‌یِ معرفی

برایِ مالکِ پروژه. هدف: آدم‌هایی که واقعاً فروشگاهِ تلگرامی یا بله‌ای دارن یا با مدل‌هایِ محلی کار می‌کنن، پروژه رو ببینن
و امتحانش کنن. ستاره‌ها نتیجه‌یِ جانبیِ همین هستن؛ هیچ‌کس تعدادِ ستاره رو تضمین نمی‌کنه و ما هم نمی‌کنیم.

## قاعده‌هایِ ثابت (همه‌جا)

- بنویس که تو سازنده‌ای. «من ساختمش» از «یه ابزارِ جدید» بهتر و صادقانه‌تره.
- فقط چیزی بنویس که امتحان شده. چیزی که فقط روی CI ساخته شده رو «کار می‌کنه» ننویس.
- از کسی رأی یا ستاره نخواه. توی Hacker News و Reddit خواستنِ رأی ممنوعه و نتیجه‌یِ عکس می‌ده.
- تا ۲۴ ساعت بعدِ هر پست، به همه‌یِ کامنت‌ها جواب بده، حتی انتقادها. جوابِ کوتاه و مشخص بهتر از جوابِ بلند.
- هر روز فقط یه جا پست کن، تا بتونی جوابِ آدم‌ها رو بدی.

## قبل از اولین پست (یک بار)

1. نسخه‌یِ ۱.۲.۳ منتشر و امضا شده باشه ([RELEASE-SIMPLE.fa.md](RELEASE-SIMPLE.fa.md)) و فایلِ نصب رو خودت روی یه ویندوزِ
   واقعی نصب و امتحان کرده باشی. این رو هنوز کسی تأیید نکرده؛ بدونش پست نذار.
2. اسکرین‌شات‌ها و GIF رو بگیر ([screenshots/README.md](screenshots/README.md)) و توی README بذار.
3. توی GitHub، صفحه‌یِ مخزن ← چرخ‌دنده‌یِ کنارِ About:
   - توضیحِ کوتاه: `Local AI shop assistant for Telegram and Bale. Runs on your own PC, no telemetry.`
   - Topics: `telegram-bot` `bale` `local-ai` `llama-cpp` `gguf` `e-commerce` `persian` `self-hosted` `flet` `python`
4. Settings ← General ← Social preview: فایلِ `assets/brand/social-preview.png` رو آپلود کن.
5. Settings ← General ← Features: **Discussions** رو روشن کن و دسته‌ها رو بساز: Announcements، Q&A، Ideas، Show and tell.
6. ده‌تا از کارهایِ [good-first-issues.md](good-first-issues.md) رو به‌صورتِ issue با برچسبِ `good first issue` باز کن.
7. یه issueِ پین‌شده بساز: «کدوم مدل با چه سخت‌افزاری برایِ شما کار کرد؟». جمع‌کردنِ تجربه‌ها از همین‌جا شروع می‌شه.

## زمان‌بندی (۲ هفته)

| روز | کار |
|---|---|
| ۱ (سه‌شنبه یا چهارشنبه) | پستِ فارسی: ویرگول + کانال‌هایِ تلگرامیِ فارسی (متن پایین) |
| ۲ | جوابِ کامنت‌ها، اصلاحِ README از روی سؤال‌هایی که تکرار شد |
| ۴ | r/selfhosted |
| ۶ | r/LocalLLaMA |
| ۸ (سه‌شنبه، حدودِ ساعتِ ۱۰ صبحِ شرقِ آمریکا) | Show HN |
| ۱۱ | Product Hunt (فقط اگه ویدیوِ ۹۰ ثانیه‌ای و اسکرین‌شات‌ها آماده‌ست) |
| ۱۴ | یه پستِ «چی یاد گرفتم» با خلاصه‌یِ بازخوردها و کارهایِ بعدی |

## متن‌هایِ آماده

### Show HN

عنوان: `Show HN: Smart Business Local – a shop assistant for Telegram and Bale that runs on your own PC`

```text
I built this for small online shops in Iran that sell through Telegram and Bale. A bot handles the catalog, cart,
checkout and order tracking with buttons. A small local model (llama.cpp, GGUF) answers free-text questions.
Nothing is uploaded: products, orders and chats stay on the shop owner's computer.

The part I care about most: the AI has no tool to add to a cart, create an order or confirm a payment. The app
computes prices and stock, and card-to-card payments are confirmed by a human. A language model is
probabilistic, money should not be.

What it does not do: the bot is only online while the PC is on, small models make mistakes and are slow on weak
hardware, Windows builds are unsigned, and there is no macOS binary (it runs from source).

Python, Flet for the desktop UI, SQLite. MIT licensed. Windows and Linux builds are made in GitHub CI.
Repo: https://github.com/Niknam1382/smart-business-local

I would like to hear which models work for you and what breaks.
```

### r/selfhosted

عنوان: `A Telegram/Bale shop bot that runs on your own PC with a local LLM (MIT, no cloud)`

```text
I run a small project for shop owners who sell on Telegram and Bale. It is a desktop app (Windows/Linux) that runs
the bot, the catalog, orders and invoices locally, and answers customer questions with a local GGUF model.
No account, no subscription, no telemetry (no analytics and no usage reports of any kind). The app talks to the Telegram
and Bale bot APIs, downloads the model once from Hugging Face (or its mirror), optionally downloads a GPU runtime from
GitHub, and checks GitHub for a newer version (can be turned off). Bale Pay is contacted only if you set up online payment.
You can list every fixed host in the code yourself: `python scripts/list_network_hosts.py`.

There is also a headless mode and a Docker compose file if you want it on a server (no model runtime there, the
buttons and orders still work).

Honest limits: one shop per install, Telegram and Bale only, the bot is offline when the PC is off.
Repo: https://github.com/Niknam1382/smart-business-local
Happy to answer questions about the architecture.
```

### r/LocalLLaMA

عنوان: `Using small local models (0.5B–9B GGUF) as a shop assistant: what worked and what did not`

```text
I put small GGUF models behind a Telegram/Bale shop bot and let them answer customer questions. The model is only
allowed to talk; cart, orders and payments go through buttons.

What I found so far (fill in your real numbers before posting):
- models under 1B: [your result]
- 3B–4B: [your result]
- 7B–9B: [your result]
The app reads RAM/CPU/GPU and marks each model as a good fit, borderline or too big. If a model fails to load, a
"Check the model" button tests the file, the runtime, loading and one reply, and says where it fails. On a GPU load
error it falls back to CPU automatically.

Repo (MIT): https://github.com/Niknam1382/smart-business-local
Which models would you add to the list?
```

### Product Hunt

- Tagline (حداکثر ۶۰ نویسه): `A local AI shop assistant for Telegram and Bale`
- توضیح: دو جمله، همان پاراگرافِ اولِ README. بگو سازنده‌ای و بگو چه چیزی کار نمی‌کنه.
- اولین کامنت (به‌عنوانِ سازنده): چرا ساختی، دو محدودیتِ مهم، و یه سؤالِ مشخص از کاربرها.

### ویرگول

عنوان: `من یه دستیارِ فروشِ تلگرام و بله ساختم که روی کامپیوترِ خودت اجرا می‌شه`

```text
چند وقت پیش دیدم فروشنده‌هایِ کوچیک برایِ ربات‌هایِ فروش یا سرور اجاره می‌کنن یا هر ماه اشتراک می‌دن. گفتم چرا همه‌چیز
روی کامپیوترِ خودشون نباشه؟

نتیجه «کسب‌وکار هوشمند (نسخه‌یِ محلی)» شد: یه برنامه برایِ ویندوز و لینوکس که ربات تلگرام یا بله‌ات رو اجرا می‌کنه.
مشتری با دکمه محصول می‌بینه، سبد می‌چینه و پرداخت می‌کنه. یه مدلِ هوش مصنوعیِ کوچیک هم که روی همون کامپیوتر اجرا می‌شه
به سؤال‌هایِ آزادش جواب می‌ده. محصول‌ها و سفارش‌ها هیچ‌جا آپلود نمی‌شن.

یه قانونِ مهم: هوش مصنوعی فقط حرف می‌زنه. سبد، سفارش و پرداخت رو خودِ برنامه حساب می‌کنه و تأییدِ کارت‌به‌کارت با خودته.

چیزهایی که باید بدونی: ربات فقط وقتی آنلاینه که کامپیوترت روشنه. مدل‌هایِ کوچیک گاهی اشتباه می‌کنن. نسخه‌یِ ویندوز
هنوز امضایِ دیجیتال نداره. اول با یه خریدِ واقعیِ کم‌مبلغ امتحانش کن.

کد (MIT) و فایلِ نصب: https://github.com/Niknam1382/smart-business-local
اگه فروشگاه داری و امتحانش کردی، بگو چی گیر کرد.
```

### کانال‌هایِ تلگرامیِ فارسی

```text
سلام. من یه برنامه ساختم برایِ فروشگاه‌هایی که توی تلگرام یا بله می‌فروشن: ربات، سبد، پرداخت و فاکتور، همه روی
کامپیوترِ خودت. هوش مصنوعی هم محلیه، پس نه سرور می‌خواد نه اشتراک. متن‌باز و رایگانه.
محدودیتش: ربات فقط وقتی کامپیوتر روشنه آنلاینه.
https://github.com/Niknam1382/smart-business-local
اگه امتحان کردی نظرت رو بگو.
```

قبل از فرستادن به هر کانال، از مدیرش اجازه بگیر؛ پستِ بی‌اجازه معمولاً حذف می‌شه.

## اسکریپتِ ویدیوِ ۹۰ ثانیه‌ای

| زمان | تصویر | گفتار |
|---|---|---|
| ۰:۰۰–۰:۱۰ | پنجره‌یِ خانه، ربات روشن | «این یه ربات فروشه که کاملاً روی کامپیوترِ خودم اجرا می‌شه. سروری وسط نیست.» |
| ۰:۱۰–۰:۲۵ | صفحه‌یِ هوش مصنوعی، کارتِ سخت‌افزار و فهرستِ مدل‌ها | «برنامه سخت‌افزارم رو می‌خونه و می‌گه کدوم مدل‌ها جا می‌شن. این رو انتخاب می‌کنم و دانلود می‌زنم.» |
| ۰:۲۵–۰:۴۰ | صفحه‌یِ محصولات، واردکردنِ اکسل | «محصول‌ها رو از یه فایلِ اکسل وارد می‌کنم. ردیفِ خراب با شماره‌اش گزارش می‌شه.» |
| ۰:۴۰–۱:۰۵ | تلگرامِ مشتری: سؤال، کارتِ محصول، سبد، پرداختِ کارت‌به‌کارت | «مشتری می‌پرسه قیمتِ پیراهنِ مشکی چنده؛ جواب می‌گیره. سبد می‌چینه و کارت‌به‌کارت پرداخت می‌کنه.» |
| ۱:۰۵–۱:۲۰ | صفحه‌یِ سفارش‌ها: هشدارِ رسید، دکمه‌یِ تأیید | «رسید رو می‌فرسته، برنامه مبلغ رو مقایسه می‌کنه. تأیید با منه، نه با هوش مصنوعی.» |
| ۱:۲۰–۱:۳۰ | لینکِ مخزن روی صفحه | «متن‌باز و رایگانه. ربات فقط وقتی آنلاینه که کامپیوترم روشنه. لینک زیرِ ویدیوست.» |

ضبط: ۱۰۸۰p، بدونِ موسیقیِ بلند، با زیرنویسِ فارسی. قبل از ضبط توکن، شماره‌کارت و اسمِ مشتری‌هایِ واقعی رو بپوشون.
