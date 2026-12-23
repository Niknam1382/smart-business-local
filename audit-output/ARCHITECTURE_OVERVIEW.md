# Architecture Overview — Smart Business Local v1.2.3

**Audit ID:** SBL-AUDIT-2026-12-05-001  
**Date:** 2026-12-05  
**Source:** ARCHITECTURE.md + full source inspection of critical modules

---

## 1. Application Type

**Single-process desktop application** with:
- Flet-based graphical UI (main thread)
- Background bot runtime (worker thread with own asyncio loop)
- Local AI inference (llama.cpp via llama-cpp-python)
- SQLite persistence (3 databases + settings file)

**No server component.** No cloud dependencies. No API keys. All data stays on the local machine.

---

## 2. Process Model

```
Main Process
    ├── Main Thread (Flet UI)
    │       ├── Page rendering
    │       ├── User interaction
    │       └── Screen management (32 screens)
    │
    ├── Worker Thread (BotManager)
    │       ├── asyncio event loop (own loop, not Flet's)
    │       ├── Telegram polling (custom loop, not aiogram start_polling)
    │       ├── Bale Pay client (payment-only)
    │       ├── ConversationPipeline (per-chat processing)
    │       ├── Maintenance loop (reservations, payments, retention)
    │       └── AI inference calls (serialized via shared lock)
    │
    └── Database Connections (per-store, thread-specific)
            ├── products.db (catalog, stock)
            ├── orders.db (orders, payments, ledger, invoices)
            └── conversations.db (chat history, customers, admins)
```

**Key design decisions:**
- Bot uses own asyncio loop (not Flet's) for stability
- Bot thread is daemon (doesn't block process exit)
- AI inference runs in worker thread (doesn't block UI or bot loop)
- Database connections are per-store, per-thread (no sharing)

---

## 3. Component Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  Flet Page (main thread)                                  │ │
│  │  ├── screens/welcome.py         → Onboarding              │ │
│  │  ├── screens/home.py            → Dashboard               │ │
│  │  ├── screens/sidebar.py         → Navigation              │ │
│  │  ├── screens/ai_select.py      → Model selection          │ │
│  │  ├── screens/ai_setup.py       → Model download/settings  │ │
│  │  ├── screens/products.py       → Product management       │ │
│  │  ├── screens/orders.py         → Order management         │ │
│  │  ├── screens/customers.py      → Customer CRM             │ │
│  │  ├── screens/finance.py        → Financial reports        │ │
│  │  ├── screens/broadcast.py      → Broadcast messages       │ │
│  │  ├── screens/settings_screen.py → All configuration       │ │
│  │  ├── screens/bot_connect.py    → Token setup              │ │
│  │  ├── screens/data_safety.py    → Backup/restore           │ │
│  │  ├── screens/guide.py          → Help articles            │ │
│  │  └── ... (19 more screens)                               │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      APPLICATION CORE                           │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  BotManager (app/core/bot_manager.py)                     │ │
│  │  ├── Lifecycle management (start/stop/restart)            │ │
│  │  ├── Adapter management (Telegram, Bale)                  │ │
│  │  ├── Maintenance loop scheduling                          │ │
│  │  ├── Status reporting (thread-safe)                       │ │
│  │  └── Log redaction (secrets masking)                      │ │
│  │                                                           │ │
│  │  ┌─────────────────────────────────────────────────────┐  │ │
│  │  │  TelegramAdapter (app/core/telegram_adapter.py)     │  │ │
│  │  │  ├── Custom polling loop (not aiogram's)            │  │ │
│  │  │  ├── Message handling (text, photo, doc, contact)   │  │ │
│  │  │  ├── Callback query handling                         │  │ │
│  │  │  ├── Attachment download (with allow-list/size cap) │  │ │
│  │  │  ├── Proxy support (socks5/socks4/http)             │  │ │
│  │  │  ├── Proxy auto-failover                             │  │ │
│  │  │  └── Bot profile sync (bio text)                     │  │ │
│  │  └─────────────────────────────────────────────────────┘  │ │
│  │                                                           │ │
│  │  ┌─────────────────────────────────────────────────────┐  │ │
│  │  │  BalePayClient (app/core/bale_pay.py)               │  │ │
│  │  │  ├── createInvoiceLink (primary payment path)        │  │ │
│  │  │  ├── sendInvoice (native Bale invoice)               │  │ │
│  │  │  ├── Pre-checkout handling                           │  │ │
│  │  │  ├── Successful payment handling                     │  │ │
│  │  │  ├── Transaction inquiry (verification)              │  │ │
│  │  │  └── Idempotency (transaction ID tracking)           │  │ │
│  │  └─────────────────────────────────────────────────────┘  │ │
│  │                                                           │ │
│  │  ┌─────────────────────────────────────────────────────┐  │ │
│  │  │  ConversationPipeline (app/core/bot_pipeline.py)    │  │ │
│  │  │  ├── Debounce (prevent rapid AI calls)               │  │ │
│  │  │  ├── Flood limit (rate limiting)                     │  │ │
│  │  │  ├── Per-chat lock (prevent message interleaving)    │  │ │
│  │  │  ├── OwnerConsole (owner commands)                   │  │ │
│  │  │  ├── ShopFlow (button-based cart/orders)             │  │ │
│  │  │  ├── QaAgent (read-only AI answers)                  │  │ │
│  │  │  ├── HandoffService (human support sessions)         │  │ │
│  │  │  └── ChannelGate (mandatory channel membership)      │  │ │
│  │  └─────────────────────────────────────────────────────┘  │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      LOCAL AI ENGINE                            │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  LocalEngine (app/core/ai_engine.py)                     │ │
│  │  ├── Lazy llama_cpp import (inside _ensure_loaded)       │ │
│  │  ├── Model loading (GGUF file → Llama object)             │ │
│  │  ├── Context management (token/char-based trimming)       │ │
│  │  ├── Token budgeting (adaptive or flat)                   │ │
│  │  ├── System prompt assembly (persona + guardrails +       │ │
│  │  │   catalog + FAQ + sanitized display name)              │ │
│  │  ├── Chat completion (create_chat_completion)             │ │
│  │  ├── Think-block stripping (remove <think>...</think>)    │ │
│  │  ├── Continuation (if truncated)                          │ │
│  │  ├── Usage recording (tokens, latency)                    │ │
│  │  └── GPU fallback (retry once with CPU if GPU fails)      │ │
│  │                                                           │ │
│  │  ┌─────────────────────────────────────────────────────┐  │ │
│  │  │  ToolProtocol (app/core/tool_protocol.py)           │  │ │
│  │  │  ├── Text-based tool calling (<tool_call> tags)      │  │ │
│  │  │  ├── Tool spec building (JSON schema → prompt)       │  │ │
│  │  │  ├── Tool turn parsing (extract tool calls)          │  │ │
│  │  │  └── ONLY suggest_products tool (read-only)          │  │ │
│  │  └─────────────────────────────────────────────────────┘  │ │
│  │                                                           │ │
│  │  ┌─────────────────────────────────────────────────────┐  │ │
│  │  │  AnswerCache (app/core/answer_cache.py)             │  │ │
│  │  │  ├── In-memory LRU (max 200 entries)                 │  │ │
│  │  │  ├── TTL (default 15 minutes, configurable)          │  │ │
│  │  │  ├── Key = model + system_prompt + history +         │  │ │
│  │  │  │   user_text (SHA-256)                              │  │ │
│  │  │  └── No product card responses cached                 │  │ │
│  │  └─────────────────────────────────────────────────────┘  │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      DATA LAYER                                │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  ProductStore (app/core/products.py)                     │ │
│  │  ├── products.db → catalog, stock, photos                 │ │
│  │  └── MIGRATIONS (v4: physical-only model, cost_irr)      │ │
│  │                                                           │ │
│  │  OrderStore (app/core/orders.py)                         │ │
│  │  ├── orders.db → orders, cart, payments, ledger,          │ │
│  │  │   invoices, shipping, delivery status                   │ │
│  │  ├── State machine: pending_payment → paid → confirmed    │ │
│  │  │   → cancelled | expired | rejected                     │ │
│  │  ├── Stock reservation (pending_payment)                  │ │
│  │  ├── Stock decrement on confirm only                      │ │
│  │  ├── Atomic state transitions (UPDATE WHERE status=current)│ │
│  │  └── MIGRATIONS (v8: ledger, invoices, shipping, etc.)   │ │
│  │                                                           │ │
│  │  ConversationStore (app/core/conversations.py)           │ │
│  │  ├── conversations.db → chat history, customers           │ │
│  │  ├── Per-message storage with platform/chat/timestamp      │ │
│  │  └── MIGRATIONS (v6: unchanged in 1.2.3)                 │ │
│  │                                                           │ │
│  │  Settings (app/core/settings.py)                         │ │
│  │  ├── settings.json → configuration + encrypted secrets    │ │
│  │  ├── Atomic writes (temp file + os.replace)               │ │
│  │  ├── Corrupt file quarantine (.bad-<timestamp>)           │ │
│  │  └── Legacy field migration (_LEGACY_IGNORED,             │ │
│  │  │   _LEGACY_RENAMES)                                     │ │
│  │                                                           │ │
│  │  Secret Storage (app/core/crypto.py)                     │ │
│  │  ├── Fernet encryption (AES-128-CBC + HMAC-SHA256)        │ │
│  │  ├── secret.key → 0600 permissions, atomic write          │ │
│  │  └── Key recovery: delete key → re-enter all tokens        │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      SUPPORT MODULES                           │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  backup.py       → Backup/restore/factory reset           │ │
│  │  migrations.py   → Versioned schema migrations            │ │
│  │  model_catalog.py → 15 GGUF models with specs             │ │
│  │  downloader.py   → Resumable GGUF download + SHA-256      │ │
│  │  model_diagnose.py → Model check report (5-step)          │ │
│  │  hardware.py     → RAM/CPU/GPU/disk detection             │ │
│  │  gpu_pack.py     → Optional NVIDIA CUDA pack (Windows)    │ │
│  │  prompt_kit.py   → System prompt assembly                  │ │
│  │  shop_flow.py    → Button-based cart/order flow           │ │
│  │  payments.py     → Payment service (card-to-card +         │ │
│  │  │   Bale Pay)                                            │ │
│  │  finance.py      → Ledger, financial reports              │ │
│  │  invoice_service.py → Invoice generation + sending        │ │
│  │  invoice_pdf.py  → Persian PDF invoices (fpdf2 +          │ │
│  │  │   uharfbuzz + Vazirmat)                               │ │
│  │  qr.py           → QR code generation (segno)             │ │
│  │  guide.py        → Help article loading + search           │ │
│  │  troubleshoot.py → Diagnostics + network probes            │ │
│  │  updater.py      → GitHub release check + verification     │ │
│  │  data_guard.py   → File access restrictions                │ │
│  │  image_guard.py  → Receipt image validation                │ │
│  │  redact.py       → Secret redaction for logs/exports       │ │
│  │  admin_panel.py  → Admin permission management             │ │
│  │  admins.py       → Admin invite system                     │ │
│  │  owner_console.py → Owner command handling                  │ │
│  │  broadcast.py    → Broadcast messaging engine              │ │
│  │  channel_gate.py → Mandatory channel membership           │ │
│  │  attention.py    → "Needs attention" inbox                 │ │
│  │  usage_limits.py → Daily AI caps + kill switch             │ │
│  │  handoff.py      → Human support session management        │ │
│  │  proxy_pool.py   → Telegram proxy management               │ │
│  │  proxy_subscription.py → Proxy subscription links          │ │
│  │  product_import.py → Excel/CSV product import              │ │
│  │  jalali.py       → Persian date handling                   │ │
│  │  token_budget.py → Token counting + history fitting        │ │
│  │  ai_usage.py     → Usage tracking (tokens, latency)        │ │
│  │  ... (30+ more support modules)                           │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4. Data Flow Diagram

### 4.1 Customer Message Flow

```
Customer sends message (Telegram/Bale)
    │
    ▼
TelegramAdapter polling loop receives update
    │
    ▼
ConversationPipeline.handle_incoming()
    │
    ├─► Check: Is this an owner command?
    │       ├─► YES → OwnerConsole.execute()
    │       │         ├─► /confirm, /reject, /orders, /reply, etc.
    │       │         └─► Respond to owner
    │       └─► NO → Continue
    │
    ├─► Check: Channel membership (if mandatory channel set)
    │       ├─► FAIL-OPEN: Allow + alert owner
    │       └─► PASS: Continue
    │
    ├─► Check: Blocked customer?
    │       ├─► YES → /forget cannot unblock
    │       └─► NO → Continue
    │
    ├─► Check: Handoff active (human support session)?
    │       ├─► YES → Messages go to owner, AI silent
    │       └─► NO → Continue
    │
    ├─► Check: Usage limit exceeded?
    │       ├─► YES → Throttled response (plain Persian)
    │       └─► NO → Continue
    │
    ├─► Mode check: advisor or shop_buttons?
    │       ├─► advisor → Plain chat (AI answers freely)
    │       └─► shop_buttons → ShopFlow (button-based)
    │
    ├─► Debounce check (prevent rapid AI calls)
    │       ├─► DUPLICATE → Drop
    │       └─► NEW → Continue
    │
    └─► AI path (if not button action)
            │
            ▼
        LocalEngine.chat() [serialized via shared lock]
            │
            ├─► _ensure_loaded() — lazy load model if needed
            ├─► Trim history to context window
            ├─► Build system prompt (persona + guardrails + catalog + FAQ)
            ├─► llama_cpp.create_chat_completion()
            ├─► Strip think blocks
            ├─► Handle truncation (continuation if needed)
            ├─► Record usage
            └─► Return response
            │
            ▼
        Deliver response to customer (TelegramAdapter.send_message)
```

### 4.2 Order Flow (Shop Buttons Mode)

```
Customer taps "Add to cart" button
    │
    ▼
ShopFlow handles callback
    │
    ├─► Validate: Product exists, in stock?
    ├─► Update cart (orders.db cart table)
    ├─► Respond with updated cart UI
    │
    ▼
Customer proceeds to checkout
    │
    ▼
ShopFlow.checkout()
    │
    ├─► Validate: Cart not empty, shipping method selected
    ├─► Calculate total: subtotal - discount + shipping
    ├─► Create order (BEGIN IMMEDIATE transaction)
    │       ├─► Insert order row (status = pending_payment)
    │       ├─► Insert cart items
    │       ├─► Reserve stock (pending_payment count)
    │       └─► Insert ledger entry
    ├─► Send payment instruction to customer
    │       ├─► Card-to-card: Card number + amount (from settings)
    │       └─► Bale Pay: createInvoiceLink or sendInvoice
    └─► Respond with order confirmation UI
```

### 4.3 Payment Confirmation Flow

**Card-to-card:**
```
Customer sends receipt (photo or text)
    │
    ▼
TelegramAdapter extracts attachment (if photo)
    │
    ▼
ConversationPipeline → ShopFlow handles receipt
    │
    ├─► Parse receipt (app/core/receipts.py)
    │       ├─► Amount, trace code, date, last-4
    │       └─► Compare with order.total_irr
    ├─► register_payment_claim()
    │       └─► Order status → paid (NOT confirmed)
    ├─► Fire alarm to owner (AttentionInbox + instant message)
    │       └─► "💸 باید چک کنی..." with amount verdict
    └─► Owner reviews in UI or via /confirm / /reject
            └─► confirm() → status → confirmed + stock decrement
```

**Bale Pay:**
```
Customer taps payment link (createInvoiceLink URL button)
    │
    ▼
Bale payment sheet opens inside Telegram
    │
    ▼
Customer completes payment
    │
    ▼
Bale sends successful_payment to bot
    │
    ▼
BalePayClient handles successful_payment
    │
    ├─► Verify: per-order random code (HMAC compare)
    ├─► Verify: payer identity matches pre-checkout payer
    ├─► Verify: currency, amount correct
    ├─► Inquire transaction at gateway (app/core/bale_pay.py)
    │       └─► If inquiry fails → payment pending verification
    ├─► Check: paid_late order? → don't auto-confirm
    ├─► Check: amount mismatch? → don't auto-confirm
    ├─► If all checks pass → auto-confirm (or owner review)
    └─► Order status → paid → confirmed
```

---

## 5. Database Schema Map

### 5.1 products.db (v4)

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| products | Catalog | id, name, price_irr, stock_quantity, cost_irr, is_physically_shipped |
| product_photos | Photo metadata | product_id, filename |
| migrations | Schema version | (PRAGMA user_version) |

### 5.2 orders.db (v8)

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| orders | Orders | id, status, total_irr, subtotal_irr, discount_irr, shipping_irr, tax_irr, customer_chat_id, pay_method, created_ts |
| order_items | Order line items | order_id, product_id, qty, unit_irr, total_irr |
| cart | Shopping cart | chat_id, product_id, qty |
| checkout_sessions | Checkout state | chat_id, cart_snapshot, shipping_method |
| payments | Payment records | order_id, method, provider_payment_charge_id, telegram_payment_charge_id, amount_irr, status |
| ledger_entries | Financial ledger | id, ref_type, ref_id, auto_key, amount_irr, category, reverses_id |
| finance_categories | Ledger categories | id, name |
| invoices | Invoices | id, number, order_id, sale_invoice_id (for credit notes), total_irr, subtotal_irr, discount_irr, shipping_irr, tax_irr, issued_ts |
| invoice_counters | Gap-free numbering | key, value |
| delivery_status | Fulfillment tracking | order_id, fulfillment, tracking_code |
| payment_claims | Card-to-card receipt claims | order_id, receipt_text, receipt_parse_result |

### 5.3 conversations.db (v6)

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| messages | Chat history | id, platform, chat_id, role, content, created_ts |
| customers | Customer profiles | chat_id, display_name, phone, language_code, created_ts, last_seen_ts |
| admin_invites | Admin invitation tokens | token_hash, platform, role, created_ts, expires_ts, used_ts, used_by |
| (various admin/owner tracking tables) | | |

---

## 6. AI Pipeline Detail

### 6.1 System Prompt Assembly

From `prompt_kit.py` (build_system_prompt):

```
1. Persona (owner-defined, configurable)
2. Guardrail Segment 1: Limits (what AI can/cannot do)
3. Guardrail Segment 2: Menu Map (button layout explanation)
4. Guardrail Segment 3: Tone (communication style)
5. Guardrail Segment 4: Privacy (data handling rules)
6. Guardrail Segment 5: Safety (problem escalation)
7. Live Catalog (up to 30 products, current prices/stock)
8. FAQ (up to 12 items)
9. Sanitized display name (marked untrusted)
```

**Total context is trimmed to fit model's context window.**

### 6.2 Tool Protocol

**Only tool available: `suggest_products`**

```
Input: search query (optional)
Output: Product cards with Details button (NO Add button)
```

**AI cannot:**
- Add to cart
- Create order
- Start payment
- Modify anything

**From tool_protocol.py build_text_protocol_prompt():**
> "هیچ ابزاری برای تغییرِ سبد، ثبتِ سفارش یا پرداخت وجود نداره؛ این‌ها فقط با دکمه‌ها انجام می‌شن."

### 6.3 Answer Cache Behavior

**Cache key:** SHA-256(model + system_prompt + history + user_text)

**Cache stores:** Only text responses without product cards

**Cache expires:** Default 15 minutes (configurable)

**Cache evicts:** LRU when >200 entries

**Cache misses when:**
- Different model selected
- System prompt changes (persona, catalog, FAQ)
- History changes (different customer, different conversation)
- User text changes
- Response contains product card (not cached)
- TTL expired

---

## 7. Security Boundary Map

```
┌─────────────────────────────────────────────────────────────────┐
│                        TRUST BOUNDARY                           │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  UNTRUSTED (external)                                    │   │
│  │  ├── Customer messages (Telegram/Bale)                   │   │
│  │  ├── Customer display names                              │   │
│  │  ├── Customer profile data                               │   │
│  │  ├── Attachment files (photos, PDFs)                     │   │
│  │  ├── Model files (GGUF, from Hugging Face)               │   │
│  │  └── Network responses (Telegram API, Bale API)          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  VALIDATION LAYER                                        │   │
│  │  ├── Display name sanitization (prompt_kit)              │   │
│  │  ├── Attachment allow-list + size cap (telegram_adapter) │   │
│  │  ├── Image guard (receipt validation)                    │   │
│  │  ├── GGUF header check (model_diagnose)                  │   │
│  │  ├── SHA-256 verification (downloader, for 6 of 15)     │   │
│  │  ├── Host allowlisting (downloader, model_catalog)       │   │
│  │  └── Redirect validation (downloader)                    │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  TRUSTED (internal)                                      │   │
│  │  ├── Product catalog (products.db)                       │   │
│  │  ├── Stock quantities (products.db)                      │   │
│  │  ├── Order state (orders.db)                             │   │
│  │  ├── Payment state (orders.db)                           │   │
│  │  ├── System prompt templates (prompt_kit)                │   │
│  │  ├── Button definitions (shop_flow)                      │   │
│  │  └── Business logic (orders, payments, inventory)        │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  KEY INVARIANTS:                                                │
│  ├── AI never receives product card data (only suggest)        │
│  ├── AI never receives payment instructions                    │
│  ├── AI never receives other customer's data                   │
│  ├── Prices/stock come from stores, not AI-generated           │
│  ├── Payment confirmation requires human or gateway            │
│  ├── Order state transitions are atomic                        │
│  └── Delivery content (keys/links) not written to chat history │
└─────────────────────────────────────────────────────────────────┘
```

---

## 8. Key Architectural Decisions

| Decision | Rationale |
|----------|-----------|
| Single process (no server) | Simplicity, no infrastructure needed, all data local |
| Flet UI (not web) | Desktop app, offline-first, no browser dependency for core use |
| Custom polling loop (not aiogram start_polling) | Avoid silent failure, proper conflict handling, signal safety |
| Bale as payment-only (not messenger) | Simplified architecture, Bale messenger features moved to shared adapter |
| llama_cpp lazy import | CI/tests without llama, smaller import footprint |
| Serialized AI inference | llama.cpp not thread-safe, simplicity over throughput |
| In-place database operations | Never delete/swap files during operation (Windows compatibility) |
| Fernet + file-permission key storage | Simple, self-contained backups, no OS keychain dependency |
| Answer cache with exact match | Safe, predictable, no stale data risk |
| Button-based commerce (not AI-driven) | Reliable, auditable, AI cannot make pricing/stock errors |
| Pre-migration automatic backup | Data safety during schema changes |
| Schema version checking | Prevent newer-database/older-app mismatch |

---

*End of Architecture Overview*
