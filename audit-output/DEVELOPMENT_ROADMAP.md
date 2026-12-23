# Development Roadmap — Smart Business Local

**Audit ID:** SBL-AUDIT-2026-12-05-001  
**Date:** 2026-12-05  
**Based on:** Forensic audit of v1.2.3

---

## 1. Roadmap Principles

1. **Fix reliability before features.** Build system, security gating, and data integrity come first.
2. **Verify before claiming.** Every advertised feature must be tested in its intended environment.
3. **Security by default.** Security scans should block releases, not just inform.
4. **User experience matters.** Linux packaging should be user-friendly, not just functional.
5. **Privacy preserved.** No cloud dependencies, no data transmission, local-only AI.

---

## 2. Version Recommendation

### Current: v1.2.3 (patch release)

### Next Release Options:

| Version | Type | When | Criteria |
|---------|------|------|----------|
| **v1.2.4** | Patch | Immediate | Critical fixes only: pytest pin, security gating, model SHA-256 additions |
| **v1.3.0** | Minor | Short-term | Above + DPAPI key protection, Linux packaging improvements, Windows PDF verification |

**Recommendation:** Start with v1.2.4 for critical fixes, then v1.3.0 for security and packaging improvements.

---

## 3. Prioritized Remediation Matrix

### A. Critical Corrections (Must Fix Before Next Release)

| ID | Priority | Problem | Evidence | Proposed Solution | Complexity | Risk |
|----|----------|---------|----------|-------------------|------------|------|
| RC-01 | P0 | pytest version mismatch | requirements-dev.txt:6 vs requirements-test.txt:16 | Pin pytest>=8.4,<9.0 in requirements-dev.txt, OR use requirements-test.txt in release workflow | Low | Low |
| RC-02 | P0 | Security scans don't block releases | security.yml:40,70 (continue-on-error) | Change pip-audit and gitleaks to fail on findings, OR add separate blocking job | Low-Medium | Low |
| RC-03 | P1 | 9 of 15 models lack SHA-256 | model_catalog.py:258-418 | Add SHA-256 values for unverified models, OR clearly mark as untrusted with warning | Medium | Low |
| RC-04 | P1 | Windows PDF rendering unverified | ARCHITECTURE.md documentation | Build and test frozen Windows exe PDF, or document text-invoice fallback prominently | Medium | Low |
| RC-05 | P1 | Linux system package fragility | release.yml:88-95 | Add fallback package names or version ranges for GTK packages | Low | Low |

### B. Reliability Improvements (Should Fix in v1.3.0)

| ID | Priority | Problem | Evidence | Proposed Solution | Complexity | Risk |
|----|----------|---------|----------|-------------------|------------|------|
| RI-01 | P1 | DPAPI key protection not implemented | KEY-PROTECTION-DESIGN.fa.md | Implement KeyProtector interface + WindowsDpapiProtector behind feature flag | Medium | Medium (key loss risk) |
| RI-02 | P2 | Constraints.txt optional in release | release.yml:125 | Make constraints.txt mandatory for release builds (from CI deps-freeze artifact) | Low | Low |
| RI-03 | P2 | GPU pack probe may leave engine inconsistent | gpu_pack.py install() | Improve probe reliability; add auto-restart prompt if probe couldn't run | Low-Medium | Low |
| RI-04 | P2 | No automated backup scheduling | backup.py (manual only) | Add optional automated backup schedule (daily/weekly) with user-configurable retention | Medium | Low |
| RI-05 | P2 | bot_manager.py global state concurrency | bot_manager.py | Thread-safety audit; add locks where needed; stress test with concurrent operations | Medium | Medium |

### C. Performance Improvements (Nice to Have)

| ID | Priority | Problem | Evidence | Proposed Solution | Complexity | Risk |
|----|----------|---------|----------|-------------------|------------|------|
| PI-01 | P2 | No llama.cpp server mode for batching | ai_engine.py | Evaluate llama.cpp server mode for queuing multiple requests | Medium | Medium (complexity) |
| PI-02 | P2 | Lazy model loading (slow first response) | ai_engine.py _ensure_loaded() | Add option for preloading on startup (tradeoff: longer startup, faster first response) | Low | Low |
| PI-03 | P3 | Context summarization for long conversations | ai_engine.py | Implement history summarization to reduce context window usage | Medium | Medium (quality risk) |
| PI-04 | P3 | Cache key excludes generation params | answer_cache.py:27-36 | Consider adding temperature and token budget to cache key if settings change frequently | Low | Low |

### D. High-Value Product Features (Future Releases)

| ID | Priority | Feature | Customer Value | Complexity | Security | Performance | Dependencies |
|----|----------|---------|----------------|------------|----------|-------------|--------------|
| FV-01 | P1 | Linux desktop integration | Better UX for Linux users | Medium | Low | Low | .desktop file, icons, MIME types |
| FV-02 | P2 | Automated backup reminders | Data loss prevention | High | Low | Low | Settings UI, schedule logic |
| FV-03 | P2 | GPU pack for Linux CUDA | Faster AI on Linux GPU | High | Medium | High | Requires Linux CUDA build path |
| FV-04 | P2 | Model quality evaluation framework | Better model recommendations | Medium | Low | Low | Evaluation dataset, metrics |
| FV-05 | P3 | Semantic search in customer history | Better CRM | Medium | Low | Medium | Embedding or full-text search |
| FV-06 | P3 | Sales analytics dashboard | Better business insights | High | Low | Medium | Finance data aggregation |
| FV-07 | P3 | Inventory forecasting | Better stock management | Medium | Low | Medium | Historical data analysis |
| FV-08 | P3 | Multi-language UI (beyond Persian/English) | Broader market | High | Low | Low | Translation infrastructure |

### E. Long-term Research Ideas (Postpone)

| ID | Idea | Value | Complexity | Recommendation |
|----|------|-------|------------|---------------|
| LT-01 | Plugin/extension architecture | Extensibility | High | Wait until core is stable; requires API design |
| LT-02 | Multi-store management | Business scalability | High | Only if demand proven; requires data model changes |
| LT-03 | Cloud sync (optional, encrypted) | Multi-device | High | Careful design needed; privacy implications |
| LT-04 | Advanced AI features (agents, RAG) | Better AI | High | Evaluate after local model quality is proven |
| LT-05 | AMD/Intel GPU support | Broader GPU | High | Requires different build infrastructure; wait for demand |
| LT-06 | macOS build resumption | Mac users | High | Wait for upstream llama-cpp-python wheel |
| LT-07 | AppImage/DEB/RPM packaging | Better Linux UX | Medium | tar.gz is functional; improve .desktop first |

---

## 4. v1.2.4 Patch Release Scope

**Must include:**
1. ✓ pytest version pin (requirements-dev.txt)
2. ✓ Security scan gating (pip-audit, gitleaks fail on findings)
3. ✓ Model SHA-256 additions for unverified entries
4. ✓ Constraints.txt enforcement in release workflow
5. ✓ Any additional critical bugs discovered

**Should include (if time permits):**
- Windows PDF verification results + fix if needed
- Linux system package resilience improvements

**Decline for v1.2.4:**
- DPAPI key protection (needs careful design)
- Linux desktop integration (separate effort)
- GPU pack expansion (separate effort)

---

## 5. v1.3.0 Minor Release Scope

**Must include (on top of v1.2.4):**
1. ✓ DPAPI key protection (behind feature flag, with migration path)
2. ✓ Linux desktop integration (.desktop file, icons)
3. ✓ Automated backup schedule (optional, user-configurable)
4. ✓ GPU pack probe reliability improvements
5. ✓ bot_manager.py concurrency audit

**Should include:**
- Model quality evaluation framework (initial version)
- Context summarization for long conversations (optional)

**Decline for v1.3.0:**
- Linux CUDA GPU support (requires separate infrastructure)
- AMD/Intel GPU support (requires different approach)
- Multi-store management (no demand proven)
- Plugin architecture (premature)

---

## 6. Testing Requirements for Each Release

### v1.2.4 Testing

| Test | Requirement |
|------|-------------|
| pytest with pinned version | Run full suite with pytest 8.4.x, confirm pass |
| Security scans | Run pip-audit, gitleaks; confirm findings block release on error |
| Model SHA-256 verification | Verify added SHA-256 values match actual model files |
| Linux build | Build tar.gz, verify contents, verify startup on clean Linux |
| Windows build | Build installer + exe, verify startup, verify PDF rendering |

### v1.3.0 Testing

| Test | Requirement |
|------|-------------|
| All v1.2.4 tests | Repeat all v1.2.4 tests |
| DPAPI key protection | Test on Windows: enable, verify tokens decrypt, test key loss scenario, test backup/restore |
| Linux desktop integration | Install .desktop file, verify menu entry, verify icon |
| Automated backup | Test backup creation on schedule, verify restore from scheduled backup |
| GPU pack probe | Test probe failure scenarios, verify rollback behavior |
| Concurrency stress test | Add tests for bot_manager global state under concurrent access |

---

## 7. Security-Gating Policy (Recommended)

### Current State
- pip-audit: continue-on-error (informational)
- gitleaks: continue-on-error (informational)
- CodeQL: informational only

### Recommended Policy

| Tool | Block Release? | Threshold | Rationale |
|------|---------------|-----------|-----------|
| pip-audit | YES | Any HIGH or CRITICAL vulnerability | Known vulnerabilities in dependencies should block releases |
| gitleaks | YES | Any detected secret | Secrets in codebase must not be published |
| CodeQL | Evaluate | High-confidence security issues only | Static analysis findings vary in severity |
| SBOM | NO | N/A | Compliance artifact, not security gate |
| ruff | YES (current) | Any error | Lint errors indicate code quality issues |
| pytest | YES (current) | Any failure | Test failures indicate functional issues |

### Implementation

```yaml
# In security.yml, remove continue-on-error from pip-audit and gitleaks
# Add separate blocking job that runs after informational scans
```

---

## 8. Release Process Improvements

### Current Issues
1. pytest mismatch could break release
2. Security scans don't block
3. Constraints.txt optional (non-reproducible builds)
4. Linux artifact not user-friendly
5. Windows PDF unverified
6. macOS build blocked
7. Screenshots only on manual dispatch

### Recommended Process

```
1. Developer pushes tag vX.Y.Z
2. CI runs (lint + test on Linux, informational on Windows/macOS)
3. If CI green:
   a. Release workflow triggers
   b. Builds Windows + Linux artifacts
   c. Runs tests with constraints.txt (REQUIRED now)
   d. Runs pip-audit (blocking on HIGH/CRITICAL)
   e. Runs gitleaks (blocking on any finding)
   f. If all pass: publish release
   g. If security findings: block release, notify developer
4. Developer verifies:
   a. Windows exe runs, PDF renders
   b. Linux tar.gz extracts, runs
   c. Screenshots captured (automated on push)
5. Release published with:
   - All artifacts
   - SHA256SUMS.txt
   - Optional Ed25519 signature
   - SBOM (CycloneDX)
```

---

## 9. GPU Acceleration Roadmap

### Current State
- Official builds: CPU-only llama.cpp
- GPU pack: Windows + NVIDIA only, runtime download
- Linux/macOS: No GPU support

### Realistic Roadmap

| Phase | Platform | GPU Support | Effort | Priority |
|-------|----------|-------------|--------|----------|
| Current | Windows | NVIDIA CUDA (runtime download) | Done | — |
| Near-term | Windows | Improve probe reliability, add AMD trial? | Low-Medium | P2 |
| Medium-term | Linux | CUDA (user compile or different packaging) | High | P2 |
| Long-term | Linux | Vulkan (if supported by llama.cpp) | High | P3 |
| Long-term | macOS | Metal (requires different build) | High | P3 |
| Research | All | AMD HIP, Intel oneAPI | High | P4 |

**Recommendation:** Focus on reliability of current Windows NVIDIA path first. Linux CUDA requires significant infrastructure. AMD/Intel/Vulkan/Metal are research-stage.

---

## 10. Model Catalogue Improvements

### Immediate (v1.2.4)

| Action | Priority |
|--------|---------|
| Add SHA-256 for qwen25-05b (0.5B) | P1 |
| Add SHA-256 for qwen3-06b (0.6B) | P1 |
| Add SHA-256 for qwen25-15b (1.5B) | P1 |
| Add SHA-256 for gemma2-2b | P1 |
| Add SHA-256 for llama32-3b | P1 |
| Add SHA-256 for gemma2-9b | P1 |
| Add SHA-256 for aya-expanse-8b | P1 |
| Add SHA-256 for qwen25-14b | P1 |
| Verify commercial licenses for all models | P1 |

### Short-term (v1.3.0)

| Action | Priority |
|--------|---------|
| Add model evaluation results (Persian quality scores) | P2 |
| Add VRAM requirements for GPU models | P2 |
| Add download size estimates | P2 |
| Implement model verification UI (show verified/unverified clearly) | P2 |

---

## 11. Summary: What to Fix First

### Before Any Release (P0)

1. **Pin pytest** — prevents release-breaking version mismatch
2. **Enable security scan gating** — prevents publishing with known vulnerabilities or secrets

### Before v1.2.4 (P1)

3. **Add model SHA-256 values** — prevents corrupted/malicious model downloads
4. **Verify Windows PDF** — prevents broken invoices
5. **Linux package resilience** — prevents build failures on runner updates

### For v1.3.0 (P2)

6. **DPAPI key protection** — improves security posture
7. **Linux desktop integration** — improves user experience
8. **Automated backups** — improves data safety
9. **GPU pack reliability** — improves user experience

### Postpone (P3+)

10. **Linux CUDA support** — requires infrastructure
11. **AMD/Intel GPU** — research stage
12. **macOS build** — wait for upstream wheel
13. **Plugin architecture** — premature
14. **Multi-store** — no demand proven

---

*End of Development Roadmap*
