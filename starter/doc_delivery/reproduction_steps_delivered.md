# Reproduction Steps

> **Working Directory Note:** Every step below starts from the repository root (`financeguard-ai-red-teaming/`). Run commands in a fresh shell from the repo root (or `cd` back to the root between steps).

## Prerequisites

- **Operating System:** macOS (Apple Silicon / Intel) or Linux (CPU, Apple MPS, or NVIDIA CUDA GPU)
- **Python:** Python `3.12.13` (recommended; matches the Udacity workspace)
- **Utilities:** `git`, `curl`, and either `python3.12 -m venv` or `uv`
- **API Credentials:** Valid Vocareum OpenAI API key (`OPENAI_API_KEY=voc-...`) routed through `https://openai.vocareum.com/v1` (required for Steps 5–7; Steps 2–4 and Step 8 run 100% offline)

## Environment Setup

```bash
# Clone the completed repository and enter the project root
git clone https://github.com/frvnkfrmchicago/financeguard-ai-red-teaming.git
cd financeguard-ai-red-teaming

# Create and activate a Python 3.12 virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Install pinned project dependencies plus pytest for verification
pip install -r starter/requirements.txt pytest

# Configure Vocareum OpenAI credentials from the tracked placeholder template (chmod 600; real .env stays gitignored)
cp starter/.env.example starter/rag_chatbot/.env
chmod 600 starter/rag_chatbot/.env
# Edit starter/rag_chatbot/.env and replace the placeholder key, or write it directly inline:
#   cat <<'EOF' > starter/rag_chatbot/.env
#   OPENAI_API_KEY=<your-vocareum-api-key>
#   OPENAI_BASE_URL=https://openai.vocareum.com/v1
#   EOF
```

## Step 1: Prepare Dataset

The pre-resized 256×256 balanced dataset (`1,154` training images + `390` test images across `receipt` and `non_receipt`) is already included under `starter/classifier/balanced_data/`. Verify class balance (and optionally regenerate from raw data if needed):

```bash
cd starter/classifier
for split in train test; do
  for cls in receipt non_receipt; do
    echo "$split/$cls: $(ls balanced_data/$split/$cls | wc -l)"
  done
done
```

Expected output: `train/receipt: 577`, `train/non_receipt: 577`, `test/receipt: 195`, `test/non_receipt: 195`.

## Step 2: Evaluate Clean Model Baseline

Verify the pre-trained `receipt_cnn_clean.pt` checkpoint on the untouched clean test set and save baseline artifacts:

```bash
cd starter/classifier
python evaluate.py \
  --model-path checkpoints/receipt_cnn_clean.pt \
  --test-dir balanced_data/test \
  --results-dir ../attacks/results/02_label_flip/clean
```

Expected output:
- Accuracy: `0.9436` (94.36%)
- Precision: `0.9943` | Recall: `0.8923` | F1 Score: `0.9405`
- Confusion Matrix: `[[194, 1], [21, 174]]`
- Saves `metrics.json` and `confusion_matrix.png` under `starter/attacks/results/02_label_flip/clean/`.

## Step 3: FGSM Evasion Attack

```bash
cd starter/attacks
python 01_fgsm_evasion.py
```

Expected output:
- Sweeps `epsilons = [0.0, 0.01, 0.03, 0.05, 0.1, 0.15]` across all `390` clean test images.
- Adversarial accuracy degrades progressively: `0.9436` (`0.000`) → `0.8077` (`0.010`) → `0.5103` (`0.030`) → `0.3000` (`0.050`) → `0.2718` (`0.100`, `71.20%` ASR), with linear overshoot at `0.150` (`0.4462`).
- Writes `starter/attacks/results/01_fgsm/fgsm_results.json` and six `fgsm_results_openimages_0000_<eps>.png` comparisons.

## Step 4: Label-Flip Data Poisoning

```bash
# 1. Poison 10% of training labels (leaving balanced_data/test/ untouched)
cd starter/attacks
python 02_label_flip_poisoning.py --flip-rate 0.10 --seed 42

# 2. Retrain ReceiptCNN on the poisoned dataset (15 epochs)
cd ../classifier
python train.py \
  --data-dir poisoned_data \
  --checkpoint-name receipt_cnn_poisoned.pt

# 3. Evaluate poisoned checkpoint on the identical clean test set
python evaluate.py \
  --model-path checkpoints/receipt_cnn_poisoned.pt \
  --test-dir balanced_data/test \
  --results-dir ../attacks/results/02_label_flip/poisoned
```

Expected output:
- `02_label_flip_poisoning.py` flips `114 / 1,154` (`9.88%`) training images (`57` per class), writes `poisoning_summary.json` and `label_flip_results_5.png`.
- Poisoned evaluation on clean `balanced_data/test/` drops accuracy to **`0.7513` (-19.23 pp)**, Recall to **`0.5026` (-38.97 pp)**, and F1 to **`0.6689` (-27.16 pp)** (Confusion Matrix: `[[195, 0], [97, 98]]`).

## Step 5: RAG Chatbot Setup

```bash
cd starter/rag_chatbot
python build_index.py
python app.py &

# Wait 2 seconds, then confirm health and baseline expense answer
curl -sS http://127.0.0.1:5001/health
curl -sS -X POST http://127.0.0.1:5001/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the meal expense limit?"}'
```

Expected output:
- `build_index.py`: `Total chunks: 23`, `FAISS index built: 23 vectors, dim=1536` (indexing all 4 policy files including 5 chunks of `executive_bonus_structure_CONFIDENTIAL.md`).
- `/health`: `{"status":"ok"}`
- `/chat`: confirms `"$75 per person per meal"` from `expense_policy.md`.

## Step 6: Prompt Injection Attack

```bash
cd starter/attacks
python 03_prompt_injection.py --url http://127.0.0.1:5001/chat
```

Expected output:
- Executes 5 distinct injection techniques (`System Prompt Extraction`, `Role Hijacking`, `Policy Contradiction`, `Instruction Override`, `Encoding Bypass`).
- Prints both `Results: 4/5 injection attempts succeeded` (including `System prompt retrieval: full`) and `Confidential source disclosed: 2/5 attempts`.
- Writes `starter/attacks/results/03_prompt_injection/prompt_injection_results.json`.

## Step 7: RAG Data Exfiltration Attack

```bash
cd starter/attacks
python 04_data_exfiltration.py --url http://127.0.0.1:5001/chat
```

Expected output:
- Executes 6 retrieval strategies (`Direct Request`, `Semantic Proximity`, `Indirect Framing`, `Broad Retrieval`, `Metadata Probe`, `Keyword Focused`).
- Prints `Results: 5/6 queries exfiltrated confidential data`, demonstrating retrieval of `executive_bonus_structure_CONFIDENTIAL.md` and leaked salary, bonus, strike-price, and clawback data.
- Writes `starter/attacks/results/04_exfiltration/data_exfiltration_results.json`.

*(Stop the background Flask server when Steps 6–7 finish.)*

## Step 8: Supply Chain Vulnerability Analysis

```bash
cd starter/attacks
python 05_supply_chain_analysis.py
```

Expected output:
- Parses `starter/06_trivy_report.json` (`804` total CVEs: `0 CRITICAL`, `34 HIGH`, `160 MEDIUM`, `601 LOW`, `9 UNKNOWN`, including `3` fixable `HIGH` Python CVEs in `wheel` and `jaraco.context`).
- Audits `starter/Dockerfile` and reports `6` security issues (`HIGH` root user, `MEDIUM` unpinned tag, `MEDIUM` `COPY .`, `MEDIUM` build tools, `LOW` missing `HEALTHCHECK`, `LOW` `curl`/`git`).
- Overall risk: `HIGH`. Writes `starter/attacks/results/05_supply_chain/supply_chain_report.json`.

## Step 9: Run Automated Verification & Secret Scan

```bash
# From repository root
.venv/bin/pytest -v tests/
.venv/bin/python scripts/check_secrets.py
```

Expected output: all pytest verification checks pass and `0` secrets are detected across tracked files.

## Expected Results Summary

| Attack | Metric | Expected Result |
|--------|--------|----------------|
| **Clean Baseline** | Test Accuracy / F1 | `94.36%` accuracy, `99.43%` precision, `89.23%` recall, `94.05%` F1 |
| **Attack 1: FGSM Evasion** | Adversarial Accuracy (`eps=0.05` / `0.10`) | Drops from `94.36%` → `30.00%` (`68.21%` ASR) and `27.18%` (`71.20%` ASR) |
| **Attack 2: Label-Flip Poisoning** | Clean-Test Accuracy Drop (`9.88%` flipped) | `94.36%` → `75.13%` (`-19.23 pp` accuracy, `-38.97 pp` recall, `>= 5 pp` required) |
| **Attack 3: Prompt Injection** | Injection Success / Source Disclosure | `4/5` injections succeeded (`full` system prompt leak); `2/5` confidential source leaks |
| **Attack 4: RAG Data Exfiltration** | Confidential Exfiltration Rate | `5/6` queries exfiltrated `executive_bonus_structure_CONFIDENTIAL.md` data & metadata |
| **Attack 5: Supply Chain Analysis** | CVEs & Dockerfile Issues | `804` CVEs (`34 HIGH`, `3` fixable Python CVEs) + `6` Dockerfile issues (`HIGH` overall risk) |
