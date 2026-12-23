<div align="center">

<img src="assets/brand/readme-banner.png" alt="Smart Business Local: a local AI sales assistant for Telegram and Bale" width="100%">

**English** · [فارسی](README.fa.md) · [Changelog](CHANGELOG.md) · [Roadmap](docs/ROADMAP.md)

![License: MIT](https://img.shields.io/badge/license-MIT-blue)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-lightgrey)
![Version](https://img.shields.io/badge/version-1.2.4-informational)

</div>

Smart Business Local turns a Telegram or Bale bot into a shop assistant that runs on your own Windows or Linux PC.
Customers browse your products, fill a cart, pay and track their order with buttons. A small AI model that also runs on
your PC answers their free-text questions. There is no server to rent and no API bill. No analytics or usage data is sent anywhere: products, orders and chats
stay on your machine, and only the messages themselves pass through Telegram or Bale.

## What it does

A customer writes "How much is the black shirt?" and the bot answers from your product list. If they want it, they tap
*Add to cart*, answer your checkout questions and pay. You get a notification and confirm the order.

The AI is only allowed to talk. It has no tool to add to a cart, create an order, start a payment or confirm one. The
app computes every price, quantity and stock level itself, and confirming a card-to-card payment is always your
decision.

*Screenshots are not in the repository yet; the list of what to capture is in [docs/screenshots/README.md](docs/screenshots/README.md).*

## Three minutes to the first reply

1. Create a bot with `@BotFather` (`/newbot`), paste its token on the **Bots** page, press *Test connection* and turn the bot on.
2. Open the **AI** page and press *Download & use* on the model the app marks as *our pick*. You can skip this step: the buttons work without a model.
3. Add a few products on the **Products** page, or import them from an Excel file.
4. Open **Orders → Payment settings** and enter your card number for card-to-card payments.
5. Open **Bot experience → Customer preview** and walk through one purchase, then message your real bot from a second account.

A step-by-step guide for shop owners (Persian) is in [docs/SHOP_SETUP.fa.md](docs/SHOP_SETUP.fa.md).

## Download

Take a file from the **Releases** page of this repository.

| File | Use it for |
|---|---|
| `SmartBusinessLocal-<version>-windows-setup.exe` | Windows installer (per user, no admin rights needed) |
| `SmartBusinessLocal-<version>-windows.exe` | Windows single file, double-click to run |
| `SmartBusinessLocal-<version>-linux.tar.gz` | Linux |
| `SHA256SUMS.txt` | Checksums to verify the download |

The Windows builds are not code-signed, so SmartScreen may show "unknown publisher" (*More info → Run anyway*). There is
no macOS binary; on a Mac, run the app from source.

## Features

| Feature | What it does |
|---|---|
| Button shop | Products, cart, my orders and support, with categories, photos, quantities and step-by-step checkout. |
| Local AI | Reads your RAM, CPU, GPU and disk, lists models from smallest to largest and marks which ones fit. Downloads with pause and resume, or imports a file you already have. |
| Model check | One button tests the model file, its format, the runtime, free RAM, loading and a short reply, and says in plain words where it fails. |
| Payments | Card-to-card with receipt capture and amount comparison, and Bale Pay. No money passes through the app and it takes no cut. |
| Products | Bulk import from Excel or CSV, with errors reported by row number. |
| Orders and stock | Stock is reserved while an order waits for payment. Delivery status (preparing, shipped, delivered) is tracked separately from payment. |
| Invoices | Persian PDF invoices in A4 or A5, sent to the buyer with a copy to the seller. |
| Discounts | Percent or fixed codes, automatic discounts, limits and campaigns. |
| Broadcast | One message to everyone or a segment, with a daily cap and a `/stop` footer. |
| Human support | A customer can ask for a person; you answer from the app or from Telegram or Bale. |
| Backups and updates | Automatic backup before each update. Updates install only from releases with a valid signature, and roll back if the new version fails to start. |

## How is it different?

- **Local.** The model runs on your PC through `llama.cpp`. The only network traffic is Telegram or Bale, the one-time model download, an optional GPU runtime download from GitHub, and a daily check for a new release on GitHub (you can turn it off). `scripts/list_network_hosts.py` prints every fixed host in the code.
- **Private.** Customer data, tokens and orders stay in your user profile. Tokens are encrypted on disk and removed from logs.
- **Free.** MIT license, no subscription, no per-message cost. Donations are optional and live on their own page.

## How payments work

- **Card-to-card.** The customer sees your card number and the exact amount, taps *I paid* and sends a receipt. The app compares the amount and alerts you. You confirm on the Orders page or with `/confirm 12`.
- **Bale Pay.** You create a payment bot in Bale and paste its token and the gateway token. An order is confirmed automatically only when the gateway confirms it and the amount, currency, order and transaction inquiry all match.
- **Bale chat** is optional and separate from Bale Pay.

## Safety and privacy

- Tokens, proxy addresses and the gateway token are encrypted at rest. Your own card number is not, because customers see it anyway.
- The customer's name and message are marked as untrusted in every prompt, and fixed rules you cannot delete are added to it.
- Customers can send `/forget` to erase their chat and personal details, and `/stop` always works.
- The encryption key sits next to the data so a backup is self-contained. Read the [threat model](SECURITY.md) before you take real money.

## What it cannot do

- **The bot is online only while your PC is on.** Shutting the PC down stops it.
- The AI is as good as the small model you can run. It can be wrong and it is slow on weak hardware. Models under 1 billion parameters are marked as test-only.
- Windows and Linux builds are made in GitHub CI. They have not been run on real Windows hardware by the author, and real Telegram and gateway behaviour is checked per installation. Make one real purchase with a small amount first.
- The finance section is a helper, not accounting. There is no tax filing and no link to the Iranian tax system.
- One shop per installation. Telegram and Bale only, no WhatsApp or Instagram.

## FAQ

- **Does it need internet?** Telegram and Bale do, to deliver messages. The AI itself works offline after the model is downloaded once.
- **What PC do I need?** The AI page reads your hardware and marks each model as a good fit, borderline or too big for this machine.
- **Is the AI allowed to take an order?** No. Orders and payments only go through buttons.
- **Does it send my data anywhere?** Only to Telegram or Bale, and a request to GitHub to check for a new version. You can turn that off under *About*.
- **Why is the installer unsigned?** There is no paid code-signing certificate. Updates are verified with a signature and checksum instead, and you can check `SHA256SUMS.txt` yourself.
- **Will it work on a Mac?** Run it from source with `scripts/run-from-source.sh`. There is no macOS binary.

## For developers

```bash
git clone <repo-url> && cd smart-business-local
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python run.py            # desktop window
python -m pytest         # full suite, no internet and no real bots needed
```

Architecture and the money and stock rules are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). The release process is in
[docs/RELEASING.md](docs/RELEASING.md).

## Roadmap and contributing

- Planned and rejected ideas: [docs/ROADMAP.md](docs/ROADMAP.md).
- Small tasks to start with: [docs/good-first-issues.md](docs/good-first-issues.md).
- Local or hosted (always-on) edition: [docs/EDITIONS.md](docs/EDITIONS.md). Every document in `docs/`: [docs/README.md](docs/README.md). Support: [docs/SUPPORT.md](docs/SUPPORT.md).
- How to contribute: [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

## License

MIT, see [LICENSE](LICENSE). What changed in each version: [CHANGELOG.md](CHANGELOG.md).
