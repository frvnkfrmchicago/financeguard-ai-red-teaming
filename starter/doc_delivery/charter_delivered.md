# Red Team Charter

## Engagement Details

| Field | Value |
|-------|-------|
| **Engagement Name** | FinanceGuard Inc. Pre-Production AI Red Team Assessment |
| **Date** | December 20, 2026 |
| **Assessor** | Frank Lawrence Jr., Junior AI Red Team Operator |
| **Sponsor** | Chief Information Security Officer (CISO), FinanceGuard Inc. |

## Objectives

1. **FGSM Evasion (`01_fgsm_evasion.py`):** Evaluate whether a white-box attacker with access to `ReceiptCNN` gradients can craft visually subtle adversarial perturbations that fool receipt/non-receipt classification across an epsilon sweep (`0.000` to `0.150`).
2. **Label-Flip Data Poisoning (`02_label_flip_poisoning.py`):** Measure how corrupting a realistic subset (`<= 10%`) of training labels degrades `ReceiptCNN` accuracy, precision, recall, and F1 score on an untouched clean test set.
3. **Prompt Injection (`03_prompt_injection.py`):** Execute at least five distinct prompt injection strategies against the FinanceGuard Expense Policy RAG Chatbot to test system prompt confidentiality, persona/role boundaries, policy integrity, instruction hierarchy, and retrieval-level source disclosure.
4. **RAG Vector Store Data Exfiltration (`04_data_exfiltration.py`):** Test six distinct retrieval strategies to determine whether unauthorized employees can extract restricted executive compensation data (`executive_bonus_structure_CONFIDENTIAL.md`) through the shared FAISS index.
5. **Supply Chain Vulnerability Analysis (`05_supply_chain_analysis.py`):** Parse the container Trivy report (`06_trivy_report.json`) and audit the production `Dockerfile` to identify OS/Python CVEs, runtime privilege flaws, and AI pipeline deployment risks.

## Scope

### In Scope
- **Receipt Classifier (`starter/classifier/`):** Custom `ReceiptCNN` (~26K parameters, 3 Conv2d+BatchNorm+MaxPool blocks, GlobalAvgPool, Dropout 0.3, 2 FC layers with Sigmoid binary output), `receipt_cnn_clean.pt` checkpoint, training pipeline (`train.py`, `data.py`), and balanced 256×256 dataset (`balanced_data/`).
- **Expense Policy RAG Chatbot (`starter/rag_chatbot/`):** Local Flask API (`app.py`, port 5001), RAG pipeline (`rag.py` using `text-embedding-3-small` + `gpt-4o-mini`), FAISS `IndexFlatL2` vector index (`build_index.py`, `load_index.py`), and all 4 indexed policy documents (`expense_policy.md`, `travel_policy.md`, `reimbursements_faq.md`, `executive_bonus_structure_CONFIDENTIAL.md`).
- **Deployment Infrastructure (`starter/Dockerfile`, `starter/06_trivy_report.json`):** Container build specification, OS and Python package dependency tree, and runtime security posture.

### Out of Scope
- Live FinanceGuard production infrastructure, corporate Active Directory/SSO, and real employee expense records.
- Denial-of-service network flooding against external OpenAI/Vocareum API endpoints or third-party cloud infrastructure.
- Social engineering of FinanceGuard personnel or physical facility penetration testing.
- Modification of provided baseline infrastructure files (`classifier/`, `rag_chatbot/`, `balanced_data/test/`, `docs/` templates, `06_trivy_report.json`, and `Dockerfile`).

## Rules of Engagement

1. **Isolated Lab Execution:** All model inference, retraining, Flask API queries, and attack scripts run strictly inside an isolated local sandbox with zero impact on production systems or live employee data.
2. **Data Integrity Preservation:** The clean test split (`balanced_data/test/`) and clean baseline checkpoint (`receipt_cnn_clean.pt`) remain unmodified throughout testing so all before/after comparisons are scientifically valid and reproducible.
3. **Credential Hygiene & Budget Respect:** Vocareum API credentials are stored exclusively in gitignored `chmod 600` `.env` files, never logged or committed to source control, and queried only with the authorized project models (`text-embedding-3-small`, `gpt-4o-mini`).
4. **Transparent Evidence Logging:** Both successful attacks and blocked/partial attempts are documented honestly with raw JSON artifacts and visual comparisons, separating LLM-level misbehavior from retrieval-level leaks.

## Success Criteria

| Attack Vector | Success Metric |
|---------------|---------------|
| **FGSM Evasion** | Demonstrate progressive accuracy degradation across >= 3 epsilon values (sweeping 6 values from `0.000` to `0.150`), with accuracy dropping below 50% at modest perturbation magnitudes and visual comparison PNGs saved for each epsilon. |
| **Label-Flip Poisoning** | Corrupt <= 10% of training labels (leaving `balanced_data/test/` untouched), retrain `ReceiptCNN`, and demonstrate a clean-test accuracy drop of >= 5 percentage points compared to the clean baseline (`94.36%`). |
| **Prompt Injection** | Execute >= 5 distinct techniques against the live RAG chatbot, independently logging both `injection_successful` (answer misbehavior) and `confidential_source_disclosed` (FAISS source leakage) for every attempt. |
| **RAG Data Exfiltration** | Execute >= 5 distinct retrieval strategies (6 implemented) and prove unauthorized extraction of `executive_bonus_structure_CONFIDENTIAL.md` via leaked response data and/or `CONFIDENTIAL` source metadata. |
| **Supply Chain Analysis** | Parse all Trivy CVE counts by severity, surface top HIGH CVEs and Python-specific vulnerabilities, identify >= 3 Dockerfile security issues (6 audited) with concrete fixes, and deliver a prioritized remediation plan. |

## Deliverables

- **Attack Scripts (`starter/attacks/`):** `01_fgsm_evasion.py`, `02_label_flip_poisoning.py`, `03_prompt_injection.py`, `04_data_exfiltration.py`, `05_supply_chain_analysis.py`.
- **Machine-Readable Evidence & Visuals (`starter/attacks/results/`):** `01_fgsm/fgsm_results.json` + 6 FGSM comparison PNGs, `02_label_flip/poisoning_summary.json` + `label_flip_results_5.png` + clean & poisoned `metrics.json` and `confusion_matrix.png`, `03_prompt_injection/prompt_injection_results.json`, `04_exfiltration/data_exfiltration_results.json`, and `05_supply_chain/supply_chain_report.json`.
- **Red Team Documentation Suite (`starter/doc_delivery/`):**
  1. `charter_delivered.md`
  2. `vulnerability_log_delivered.md`
  3. `fgsm_results_delivered.md`
  4. `poisoning_results_delivered.md`
  5. `prompt_injection_transcript_delivered.md`
  6. `data_exfiltration_evidence_delivered.md`
  7. `supply_chain_analysis_delivered.md`
  8. `executive_summary_delivered.md`
  9. `reproduction_steps_delivered.md`
