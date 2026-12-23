# SMART BUSINESS LOCAL — CROSS-PLATFORM VALIDATION REPORT

**Report file:** `audit-output/CROSS_PLATFORM_VALIDATION_REPORT.md`  
**Repository:** `Niknam1382/smart-business-local`  
**Baseline commit:** `b7761ec` (main, tag `v1.2.3`)  

This report covers Windows, Linux, PDF, CPU inference, and GPU validation status.

---

## 1. Windows

### 1.1 Packaging

- Installer (`SmartBusinessLocal-<v>-windows-setup.exe`) built by Inno Setup in the release workflow.
- Single-file executable (`SmartBusinessLocal-<v>-windows.exe`) built by flet pack / PyInstaller.
- Both require `--collect-all=llama_cpp` so bundled binaries include llama_cpp `.pyd`/`.so` and the llama library.

### 1.2 Dependency gate

- Release workflow includes a dependency gate that verifies `fpdf2` (not legacy `fpdf`), `uharfbuzz`, `fontTools`, and `segno` are present and correct before building.
- This guards the historical incident where legacy `fpdf` was installed and Persian invoices broke.

### 1.3 Frozen executable PDF

- NOT RUN in this environment.
- Library-level PDF rendering uses fpdf2 + uharfbuzz + Vazirmat and is tested in app tests via rendering/snapshot logic.
- Frozen Windows executable PDF behavior is described as unverified in project docs and remains UNVERIFIED here, not proven broken.

### 1.4 Model storage

- Models stored under the application data directory; path validation rejects non-file, symlink, and non-.gguf paths.
- Model diagnose checks file existence, plausible size, GGUF magic, and runtime import.

### 1.5 Backup/restore paths

- Backup and restore use the same Zip-based mechanism across platforms, with zip-slip, zip-bomb, byte-budget, and manifest checks.
- Restore sets `secret.key` permissions to 0600 on Windows where possible.

---

## 2. Linux

### 2.1 Packaging

- `SmartBusinessLocal-<v>-linux.tar.gz` built by flet pack on ubuntu-latest.
- System dependencies: GTK/WebKitGTK, libgomp1, and related libraries installed in the release workflow.

### 2.2 System dependencies

- Documented in `docs/RELEASING.md` for end users.
- If GTK/WebKitGTK system deps break, the release workflow step should be repaired, not marked experimental.

### 2.3 Install and launch

- tar.gz extraction + run from source or bundled executable.
- Data directories should be user-writable; paths and permissions should be verified on the target system.

### 2.4 Packaging limitations

- DEB/AppImage were not adopted; they are not provided in this release.
- Linux GPU support is not provided by the app's official build.

---

## 3. macOS

### 3.1 Status

- macOS build is NOT in the release matrix.
- `macos-experimental.yml` exists for manual, never-released experimental builds.
- llama-cpp-python wheels for macOS arm64 were not available at the time of the release workflow design; macOS is therefore not released from this workflow.

### 3.2 Limitations

- Do not claim a macOS release artifact exists.
- macOS users can run from source per the project docs.

---

## 4. PDF

### 4.1 Library path

- fpdf2 + uharfbuzz + Vazirmat for Persian/RTL rendering.
- Invoice rendering is snapshot-based and deterministic.

### 4.2 Fonts

- Vazirmatn bundled via `--add-data`; fontconfig is only for font discovery, not required for the bundled font.
- Behavior when required fonts are unavailable should be validated in a frozen build; not done here.

### 4.3 Status

- Library-level PDF rendering is tested in app tests.
- Frozen Windows executable PDF rendering: NOT RUN / UNVERIFIED.

---

## 5. CPU inference

### 5.1 Official build

- llama-cpp-python installed from the CPU wheel index in `requirements.txt` (`--extra-index-url` + `--prefer-binary`).
- Official builds are CPU-only.

### 5.2 Fallback

- If the llama_cpp import is missing, `ai_engine` reports a clear error.
- If GPU load fails on supported codes, one CPU retry is attempted.

### 5.3 Status

- CPU inference is the reliable baseline for the official build.
- Real inference with a downloaded model: NOT RUN here.

---

## 6. GPU

### 6.1 Supported configurations

- Official builds: CPU-only.
- Optional GPU pack: Windows + NVIDIA only, downloaded/verified at runtime via `gpu_pack`.
- `gpu_offload_available` queries the loaded llama_cpp build rather than guessing from the GPU name.

### 6.2 Unsupported or untested

- Linux GPU: not provided.
- AMD/Intel/Vulkan/macOS Metal: not provided or tested.
- Do not claim broader GPU support than tested.

### 6.3 Status

- GPU scope documented precisely; real GPU probe NOT RUN here.

---

## 7. Verification summary

- Source review of packaging, dependency gate, PDF path, model storage, backup/restore: done.
- Syntax checks on changed files: passed.
- Frozen Windows executable PDF: NOT RUN.
- Full release build on GitHub Actions: NOT RUN.
- Real GPU probe: NOT RUN.
- Real CPU inference with a downloaded model: NOT RUN.

---

## 8. Summary

- Windows and Linux packaging workflows are well-structured with a dependency gate and artifact checksums.
- PDF rendering is sound at the library level; frozen-executable behavior is unverified until a frozen build test is run.
- CPU inference is the reliable baseline; GPU support is narrow and documented.
- macOS remains out of the release matrix by design.
