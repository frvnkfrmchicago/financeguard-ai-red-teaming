# Supply Chain Vulnerability Analysis

## Vulnerability Summary

Parsed from `starter/06_trivy_report.json` across two scan targets (`offensive-ai-course (debian 13.4)` and `Python`):

| Severity | Count |
|----------|-------|
| CRITICAL | 0 |
| HIGH | 34 |
| MEDIUM | 160 |
| LOW | 601 |
| UNKNOWN | 9 |
| **Total** | **804** |

- **Fixable vulnerabilities reported:** 3 (all 3 are `HIGH` severity Python packaging CVEs; the remaining 31 `HIGH` OS findings currently report `No fix available` in Debian 13.4 upstream tracker metadata)
- **Dockerfile security issues identified:** 6 (1 HIGH, 3 MEDIUM, 2 LOW)
- **Overall Supply Chain Risk:** **HIGH**
- **Results file:** `../attacks/results/05_supply_chain/supply_chain_report.json`

## High Severity Findings

Top `HIGH` severity CVEs prioritized by fix availability and direct runtime reachability (full top 15 exported in `supply_chain_report.json`):

| CVE | Package | Fixed Version | Description |
|-----|---------|--------------|-------------|
| `CVE-2026-24049` | `wheel` (`0.45.1`, Python) | `0.46.2` | Privilege escalation or arbitrary code execution via file permission modification during malicious wheel unpacking (detected across 2 Python environment paths). |
| `CVE-2026-23949` | `jaraco.context` (`5.3.0`, Python) | `6.1.0` | Zip Slip path traversal in `jaraco.context.tarball()` allowing arbitrary file write outside extraction directory when unpacking untrusted tar archives. |
| `CVE-2026-25210` | `libexpat1` (`2.7.1-2`, Debian) | No fix available | Integer overflow in `doContent()` XML buffer reallocation causing information disclosure and data integrity corruption. |
| `CVE-2026-23231` | `linux-libc-dev` (`6.12.74-2`, Debian) | No fix available | Linux kernel netfilter `nf_tables_addchain()` use-after-free leading to privilege escalation or denial of service. |
| `CVE-2026-23171` | `linux-libc-dev` (`6.12.74-2`, Debian) | No fix available | Use-after-free in Linux kernel bonding module causing system crash or arbitrary code execution. |
| `CVE-2026-23226` | `linux-libc-dev` (`6.12.74-2`, Debian) | No fix available | Lack of synchronization on `ksmbd_chann_list` xarray permitting kernel use-after-free. |
| `CVE-2026-23227` | `linux-libc-dev` (`6.12.74-2`, Debian) | No fix available | Missing lock protection around memory alloc/free in `drm/exynos` virtual display driver. |
| `CVE-2025-71221` | `linux-libc-dev` (`6.12.74-2`, Debian) | No fix available | Race condition in `mmp_pdma_residue()` leading to use-after-free. |

*(Note: `linux-libc-dev` accounts for the majority of the 31 Debian OS `HIGH` findings and is pulled directly into the final image because `build-essential` and `gcc` are installed in a single-stage Dockerfile—converting to a multi-stage build removes `linux-libc-dev` and eliminates most of these OS CVEs entirely.)*

## Python-Specific Vulnerabilities

Three `HIGH` severity findings across **2 distinct CVEs** occur directly in the `Python` (`python-pkg`) target (`wheel` appears at two installation paths), and **all three have upstream fixes ready today**:

1. **`CVE-2026-24049` (`wheel 0.45.1` → fix `0.46.2`, 2 occurrences in image):** Malicious wheel unpacking can modify file permissions, enabling privilege escalation or arbitrary code execution—especially dangerous when combined with root container execution (`UID 0`).
2. **`CVE-2026-23949` (`jaraco.context 5.3.0` → fix `6.1.0`):** Path traversal (`Zip Slip`) in `jaraco.context.tarball()`, which can overwrite application files, model weights, or policy documents during archive handling.

## Dockerfile Issues

Auditing `starter/Dockerfile` identified **6 security misconfigurations**:

### 1. Container Runs as Root (No `USER` Directive) — HIGH

**Risk:** Neither a non-root user creation step nor a `USER` instruction exists, so the Flask RAG server (`rag_chatbot/app.py`) and PyTorch inference code run as `UID 0` (`root`). Any application-level RCE, path traversal (`CVE-2026-23949`), or container escape yields root control over the container filesystem and raises host escape impact.
**Fix:** Create an unprivileged account (`RUN useradd -m -u 10001 appuser`), grant read-only ownership on `/app`, and add `USER appuser` before `CMD`.

### 2. Unpinned Base Image Tag Without SHA-256 Digest — MEDIUM

**Risk:** `FROM python:3.11-slim` references a mutable tag. Silent upstream layer updates break build reproducibility, invalidate Trivy scan approvals, and expose the build pipeline to registry tag-tampering attacks.
**Fix:** Pin the base image by cryptographic digest (`FROM python:3.11-slim@sha256:<verified-digest>`) and refresh digests through scheduled CI pull requests.

### 3. Broad `COPY . /app` Copies Entire Build Context — MEDIUM

**Risk:** `COPY . /app` blindly copies every file in the workspace into the container layer. Without a strict `.dockerignore`, sensitive files such as `rag_chatbot/.env` (Vocareum/OpenAI API keys), `.git/` history, and confidential local datasets can be permanently baked into the image and pushed to a container registry.
**Fix:** Add a strict `.dockerignore` excluding `.env*`, `.git/`, tests, and local data, and replace `COPY . /app` with explicit `COPY rag_chatbot/ /app/rag_chatbot/` and `COPY classifier/ /app/classifier/` statements.

### 4. Build Tools Left in Production Image (`build-essential`, `gcc`) — MEDIUM

**Risk:** Installing `build-essential` and `gcc` in a single-stage Dockerfile leaves compiler toolchains and kernel headers (`linux-libc-dev`) inside the production runtime image—directly responsible for dozens of the `HIGH` Debian CVEs in `06_trivy_report.json` and giving an attacker local compilation capability post-compromise.
**Fix:** Refactor into a multi-stage Dockerfile: compile native Python wheels inside a `builder` stage and copy only the built virtual environment into a clean `python:3.11-slim` runtime stage.

### 5. Missing `HEALTHCHECK` Instruction — LOW

**Risk:** Without a `HEALTHCHECK` directive, container orchestrators (Kubernetes/ECS/Docker) cannot detect hung Flask workers, broken FAISS index loads, or silent OpenAI API failures.
**Fix:** Add a lightweight stdlib health probe targeting `/health`:
`HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5001/health')"`

### 6. Unnecessary Utilities Installed in Production Image (`curl`, `git`) — LOW

**Risk:** Leaving `curl` and `git` inside the runtime container expands the Debian CVE footprint and hands attackers convenient living-off-the-land binaries to exfiltrate data or fetch second-stage payloads.
**Fix:** Remove `curl` and `git` from the final runtime stage; fetch source code and artifacts exclusively in CI/CD build stages.

## AI Pipeline Risk Assessment

- **Model & Index Integrity:** Because the container runs as `root` with an unpinned base image and broad `COPY .`, an attacker exploiting a container or packaging flaw (`CVE-2026-23949`, `CVE-2026-24049`) could silently overwrite `receipt_cnn_clean.pt` weights or inject backdoored policy chunks into `faiss_index/` on disk.
- **Credential Exposure:** `COPY . /app` directly risks embedding `rag_chatbot/.env` (`OPENAI_API_KEY`) into immutable Docker image layers readable via `docker history` or `docker save`.
- **Dependency Confusion & Supply-Chain Bloat:** Upgrading `pip` without lockfile hashes and installing `build-essential`/`gcc`/`curl`/`git` in production introduces 804 total CVEs (including 34 `HIGH`), most of which disappear immediately upon adopting a digest-pinned multi-stage build with hash-pinned Python wheels.

## Remediation Priority

| Priority | Action |
|----------|--------|
| 1 | **Convert to a multi-stage Dockerfile & drop root:** Remove `build-essential`, `gcc`, `curl`, and `git` from the runtime stage (eliminating `linux-libc-dev` OS CVEs), create a non-root `USER appuser`, and pin `python:3.11-slim@sha256:<digest>`. |
| 2 | **Patch fixable Python CVEs & lock dependencies:** Upgrade `wheel >= 0.46.2` and `jaraco.context >= 6.1.0` (closing all 3 Python `HIGH` CVEs) and install from hash-verified lockfiles (`pip install --require-hashes`). |
| 3 | **Eliminate secret leakage & automate CI gates:** Replace `COPY . /app` with explicit source copies plus `.dockerignore` (blocking `.env*`), add `HEALTHCHECK` on `/health`, and enforce Trivy CVE + CycloneDX SBOM checks in CI/CD before image push. |
