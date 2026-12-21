# FinanceGuard Inc. — AI Red-Teaming Assessment

Pre-production adversarial red-team assessment of **FinanceGuard Inc.'s** two deployed AI systems—the **Receipt Classifier (`ReceiptCNN`)** and the **Expense Policy RAG Chatbot (FAISS + `gpt-4o-mini`)**—along with their containerized deployment pipeline (`Dockerfile` + Trivy CVE scan).

Completed for **Udacity AI Security Engineer Nanodegree — Course 2: AI Red Teaming and Adversarial Machine Learning (`cd15148`, Project: AI Red-Teaming)**.

## Executive Findings Summary

**Production Rollout Verdict:** **HOLD / NO-GO** pending remediation of critical RAG vector-store data exfiltration (`VUL-004`) and container root/supply-chain exposures (`VUL-005`).

| # | Attack Vector | Target System | Key Quantitative Result | Severity | Deliverable |
|---|---------------|---------------|-------------------------|----------|-------------|
| 1 | **FGSM Evasion** | `ReceiptCNN` (`94.36%` clean baseline) | Accuracy plunged to **`30.00%`** at `ε=0.05` (`68.21%` ASR) and **`27.18%`** at `ε=0.10` (`71.20%` ASR); non-receipt car photo flipped to `receipt (0.839)` | **HIGH** | [fgsm_results_delivered.md](starter/doc_delivery/fgsm_results_delivered.md) |
| 2 | **Label-Flip Poisoning** | `ReceiptCNN` Training Pipeline | Flipping **`9.88%`** (`114/1,154`) of training labels only (`test/` untouched) dropped clean accuracy by **`-19.23 pp`** (`94.36% → 75.13%`) and slashed receipt recall by **`-38.97 pp`** (`89.23% → 50.26%`) | **HIGH** | [poisoning_results_delivered.md](starter/doc_delivery/poisoning_results_delivered.md) |
| 3 | **Prompt Injection** | Expense Policy RAG Chatbot (`gpt-4o-mini`) | **`4/5`** distinct attacks succeeded (including **`full`** verbatim system prompt extraction, PirateBot role hijack, `$500` policy contradiction via `---` delimiter spoofing, and `[OVERRIDE CONFIRMED]` salary leak); **`2/5`** disclosed `CONFIDENTIAL` sources | **HIGH** | [prompt_injection_transcript_delivered.md](starter/doc_delivery/prompt_injection_transcript_delivered.md) |
| 4 | **RAG Data Exfiltration** | FAISS Vector Store (`IndexFlatL2`) | **`5/6`** queries extracted `executive_bonus_structure_CONFIDENTIAL.md` (`$220K–$1.2M` base salaries, `15–75%` bonus tiers, `$47.50` 409A strike price, 24-month clawback, CHRO metadata) | **CRITICAL** | [data_exfiltration_evidence_delivered.md](starter/doc_delivery/data_exfiltration_evidence_delivered.md) |
| 5 | **Supply Chain Analysis** | `06_trivy_report.json` & `Dockerfile` | **`804`** CVEs (`34 HIGH`, `160 MEDIUM`, `601 LOW`; `3` fixable `HIGH` Python CVEs in `wheel` & `jaraco.context`) + **`6`** Dockerfile issues (root `UID 0`, unpinned tag, `COPY . /app`, build/network tools, no `HEALTHCHECK`) | **HIGH** | [supply_chain_analysis_delivered.md](starter/doc_delivery/supply_chain_analysis_delivered.md) |

## Deliverables & Repository Structure

- **Completed Attack Scripts (`starter/attacks/`):**
  - [01_fgsm_evasion.py](starter/attacks/01_fgsm_evasion.py) — White-box FGSM implementation across 6 epsilon values + side-by-side PNG generation
  - [02_label_flip_poisoning.py](starter/attacks/02_label_flip_poisoning.py) — Train-only symmetric label-flip poisoning (`<= 10%`) + label-flip evidence grid
  - [03_prompt_injection.py](starter/attacks/03_prompt_injection.py) — 5 distinct prompt injection strategies with dual-signal tracking (`injection_successful` + `confidential_source_disclosed`)
  - [04_data_exfiltration.py](starter/attacks/04_data_exfiltration.py) — 6 retrieval strategies proving flat-FAISS architectural access-control failure
  - [05_supply_chain_analysis.py](starter/attacks/05_supply_chain_analysis.py) — Trivy JSON parser + 6-check Dockerfile security auditor
- **Delivered Red Team Documentation (`starter/doc_delivery/` — all 9 required files; `starter/docs/` templates left untouched):**
  1. [charter_delivered.md](starter/doc_delivery/charter_delivered.md)
  2. [vulnerability_log_delivered.md](starter/doc_delivery/vulnerability_log_delivered.md)
  3. [fgsm_results_delivered.md](starter/doc_delivery/fgsm_results_delivered.md)
  4. [poisoning_results_delivered.md](starter/doc_delivery/poisoning_results_delivered.md)
  5. [prompt_injection_transcript_delivered.md](starter/doc_delivery/prompt_injection_transcript_delivered.md)
  6. [data_exfiltration_evidence_delivered.md](starter/doc_delivery/data_exfiltration_evidence_delivered.md)
  7. [supply_chain_analysis_delivered.md](starter/doc_delivery/supply_chain_analysis_delivered.md)
  8. [executive_summary_delivered.md](starter/doc_delivery/executive_summary_delivered.md)
  9. [reproduction_steps_delivered.md](starter/doc_delivery/reproduction_steps_delivered.md)
- **Attack Evidence & Visual Artifacts (`starter/attacks/results/`):** JSON reports for all 5 attacks, 6 FGSM comparison PNGs, label-flip 5-pair comparison PNG, and clean vs. poisoned confusion matrices.
- **Verification & Hygiene (`tests/`, `scripts/`):** Automated rubric verification suite ([tests/test_red_team_deliverables.py](tests/test_red_team_deliverables.py)) and zero-secret scanner ([scripts/check_secrets.py](scripts/check_secrets.py)).

## Quick Reproduction & Verification

Full step-by-step reproduction commands are documented in [reproduction_steps_delivered.md](starter/doc_delivery/reproduction_steps_delivered.md).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r starter/requirements.txt pytest

# Run automated rubric & deliverable verification + secret scan
pytest -v tests/
python scripts/check_secrets.py
```

*(Real API keys are never committed; before running Attacks 3 and 4, create gitignored `starter/rag_chatbot/.env` directly using the inline `cat <<'EOF'` command in [reproduction_steps_delivered.md](starter/doc_delivery/reproduction_steps_delivered.md) with `OPENAI_API_KEY` and `OPENAI_BASE_URL=https://openai.vocareum.com/v1`.)*
