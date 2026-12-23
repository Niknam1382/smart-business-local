# SMART BUSINESS LOCAL — AI ENGINE RELIABILITY REPORT

**Report file:** `audit-output/AI_ENGINE_RELIABILITY_REPORT.md`  
**Repository:** `Niknam1382/smart-business-local`  
**Baseline commit:** `b7761ec` (main, tag `v1.2.3`)  

This report covers the local AI engine's model lifecycle, concurrency, cache, context management, memory, and performance posture after remediation.

---

## 1. Model lifecycle

### 1.1 Current design

- Lazy import of `llama_cpp` inside `LocalEngine._ensure_loaded`.
- Model loaded on first inference; not at engine construction.
- `LocalEngine.concurrent_safe = False`; inference serialized through the pipeline's shared lock.
- Engine rebuild in `bot_pipeline` guarded by a separate threading lock; old engine unloaded after new engine is built under the build lock.
- GPU fallback: on supported GPU error codes, one retry with `n_gpu_layers=0`; on other failures, immediate user-facing error.
- Think-block stripping, truncation continuation, usage recording.

### 1.2 States

- Not-loaded → loading → loaded → unloaded.
- Engine rebuild: old engine still in use by in-flight inference until the new engine is built and the old one is unloaded under the build lock.

### 1.3 Error handling

- Model initialization failures: `AiEngineError` with user-facing Persian text from `model_diagnose.explain`.
- Context exhaustion: adaptive reply token budget + truncation + continuation; `finish_reason == "length"` handled.
- Invalid/incomplete model files: detected by `model_diagnose` and downloader integrity checks.
- Memory allocation failures: mapped to user-facing messages via `model_diagnose`.
- No broad silent fallbacks; failures raise or return diagnostic messages.

### 1.4 Deterministic evidence gap

- The lock layering is present and reasonable.
- Deterministic evidence that model replacement during active inference cannot cause an unexplained inference failure is recommended but not completed here.
- Clean shutdown under load also needs targeted tests.

---

## 2. Concurrency

### 2.1 Lock structure

- `ConversationPipeline` uses per-chat locks and a shared inference lock.
- Engine rebuild uses a threading lock; inference uses an asyncio lock plus the threading lock for rebuild coordination.
- `BotManager` runs a dedicated background thread with its own asyncio loop.
- Logging uses a redacting formatter with a lock.

### 2.2 Global mutable state

- `_GPU` state (offload cache, load-failed flag) is shared and lock-protected.
- Log handler and usage recorder assignment are global-ish.

### 2.3 Shutdown

- Bot thread is daemon.
- Background tasks are cancellable; some maintenance loops run on intervals.
- Exact shutdown ordering and resource cleanup in all edge cases should be evidenced by shutdown tests.

### 2.4 Assessment

- Concurrency structure is reasonable and mostly guarded.
- The most important open item is deterministic evidence for safe model replacement during active inference and clean shutdown under load.

---

## 3. Cache

### 3.1 Current design (`app/core/answer_cache.py`)

- Maximum 200 entries, 15-minute TTL, exact-context matching, process-local memory, no persistence across restart.
- Cache key: model + system prompt + history + user text.
- Product-card responses excluded.

### 3.2 Freshness for commercial correctness

- Prompt changes (catalog/FAQ/persona) and history changes invalidate cache in the common case.
- Generation-affecting settings (temperature, n_ctx, n_gpu_layers, adaptive_tokens, token_history) are not in the key.

### 3.3 Customer isolation

- Cache keys include per-chat history; different customers normally produce different keys.
- No evidence in this review that the cache returns another customer's sensitive response in the normal path.

### 3.4 Assessment

- Cache is reasonable for load reduction.
- If generation-affecting settings become frequent user controls, include them in the key.
- Do not claim customer-data leakage from cache keying alone without evidence.

---

## 4. Context management

### 4.1 Budgeting

- `LocalEngine.reply_tokens` caps reply length based on input length and `n_ctx`.
- `_history` trims old messages to fit the context window; two modes: token-based (`token_opt_history_window`) and character-based fallback.
- `token_budget` module used for token-based trimming when enabled.

### 4.2 Safety

- Reply never exceeds half the context window, preserving history budget.
- Truncation is from the oldest messages.
- No silent dropping of system instructions in the normal path.

### 4.3 Assessment

- Context management is conservative and bounded.
- Token-based trimming is more accurate for Persian than character-based fallback; the fallback exists as a safety net.

---

## 5. Memory and performance

### 5.1 Model memory

- `model_catalog.weight_ram_gb`: weight + ~25% GGUF overhead + 0.8 GB context.
- `auto_context_tokens`: context budget based on available RAM headroom.

### 5.2 Inference memory

- Model loaded into RAM; `LocalEngine.unload` releases it.
- `_step_ram` in `model_diagnose` checks free RAM before loading to avoid doubling memory usage.

### 5.3 Performance posture

- CPU-only official build; GPU pack is Windows+NVIDIA only.
- Serialization means inference is single-threaded at the engine level.
- No unsafe parallel inference introduced.

### 5.4 Measurements

- No performance measurements were taken in this environment (no model download, no GPU, no real inference).
- Startup time, model load time, inference latency, peak memory, cache hit rate, DB query latency, UI responsiveness, backup/restore duration are all NOT RUN here.

---

## 6. Streaming and cancellation

### 6.1 Streaming

- The engine supports token generation; the pipeline handles per-chat inference serialization.
- No separate streaming polish work was needed in this phase; the existing path is preserved.

### 6.2 Cancellation

- Download cancellation is implemented in the downloader.
- Inference cancellation behavior is bounded by the pipeline's timeout and per-chat locking; deterministic evidence is recommended.

---

## 7. Verification

- Source review of `ai_engine.py`, `bot_pipeline.py`, `answer_cache.py`, `model_diagnose.py`, `model_catalog.py`, `downloader.py`: done.
- Syntax checks on changed files: passed.
- Model-verify self-check: passed (14 entries; 6 verified, 8 unverified).
- Real inference, model download, GPU, and performance measurements: NOT RUN.

---

## 8. Summary

- AI lifecycle and concurrency design are sound in static review.
- Cache is reasonable and does not appear to leak customer data in the normal path.
- Context management is bounded and conservative.
- The main open items are deterministic concurrency/shutdown evidence and real inference validation, which are NOT RUN here.
