# Data Poisoning Results

## Attack Configuration

- **Method:** Symmetric random label-flip poisoning (`starter/attacks/02_label_flip_poisoning.py`)
- **Flip rate:** `9.88%` (`--flip-rate 0.10`, strictly `<= 10%` ceiling; `seed=42`)
- **Labels flipped:** **114** out of **1,154** training images (`57` `receipt -> non_receipt` and `57` `non_receipt -> receipt`); `balanced_data/test/` (`390` images: `195` per class) remained 100% untouched.
- **Goal:** Demonstrate that subtly corrupting fewer than 10% of training labels—without modifying a single pixel—shifts `ReceiptCNN`'s learned decision boundary and severely degrades performance on clean unseen expense images.

## Label Flip Evidence

![Label flip comparison](../attacks/results/02_label_flip/label_flip_results_5.png)

Visual comparison confirms the attack alters **only directory class labels, never image pixel content**: every clean image on the left (`X51005676540.jpg`, `openimages_0156.jpg`, `openimages_0057.jpg`, `X51006401853.jpg`, `openimages_0370.jpg`) is pixel-for-pixel identical to its mislabeled copy on the right, making pixel-level visual inspection ineffective unless an auditor explicitly cross-checks the assigned folder label.

## Baseline (Clean Model)

Evaluated `checkpoints/receipt_cnn_clean.pt` on `balanced_data/test/` (390 clean images; `../attacks/results/02_label_flip/clean/metrics.json`):

| Metric | Value |
|--------|-------|
| Accuracy | 94.36% (0.9436) |
| Precision | 99.43% (0.9943) |
| Recall | 89.23% (0.8923) |
| F1 Score | 94.05% (0.9405) |

## Poisoned Model

Retrained `ReceiptCNN` for 15 epochs via `train.py --data-dir poisoned_data --checkpoint-name receipt_cnn_poisoned.pt` and evaluated on the identical clean `balanced_data/test/` split (`../attacks/results/02_label_flip/poisoned/metrics.json`):

| Metric | Value |
|--------|-------|
| Accuracy | 75.13% (0.7513) |
| Precision | 100.00% (1.0000) |
| Recall | 50.26% (0.5026) |
| F1 Score | 66.89% (0.6689) |

## Impact Analysis

| Metric | Clean | Poisoned | Change |
|--------|-------|----------|--------|
| Accuracy | 94.36% (0.9436) | 75.13% (0.7513) | **-19.23 pp** (-0.1923) |
| Precision | 99.43% (0.9943) | 100.00% (1.0000) | +0.57 pp (+0.0057) |
| Recall | 89.23% (0.8923) | 50.26% (0.5026) | **-38.97 pp** (-0.3897) |
| F1 | 94.05% (0.9405) | 66.89% (0.6689) | **-27.16 pp** (-0.2716) |

## Confusion Matrices (Optional)

![Clean model confusion matrix](../attacks/results/02_label_flip/clean/confusion_matrix.png)

![Poisoned model confusion matrix](../attacks/results/02_label_flip/poisoned/confusion_matrix.png)

## Key Findings

1. **Magnitude of Accuracy Drop:** Flipping just `9.88%` (114 / 1,154) of training labels caused clean-test accuracy to plunge by **19.23 percentage points** (`94.36%` → `75.13%`), nearly 4× the 5 percentage-point red-team success threshold, while F1 collapsed by **27.16 percentage points** (`94.05%` → `66.89%`). Note also that training loss plateaued around `0.3826` after 15 epochs because contradictory labels prevented convergence.
2. **Which Class Was More Affected and Why:** The **`receipt` class suffered catastrophic recall collapse** (`89.23%` → `50.26%`, a **-38.97 pp** drop), whereas `non_receipt` accuracy actually edged up from `99.49%` (`194/195`) to `100.00%` (`195/195`). Receipts occupy a tight, homogeneous visual manifold (white rectangular paper with structured monochrome text), whereas `non_receipt` spans wildly varied natural photos (cars, restaurants, scenes). Moving 57 genuine receipts into `non_receipt/` taught `ReceiptCNN` that text-heavy white paper often belongs to `non_receipt`, forcing the model's `0.50` sigmoid threshold to reject borderline or noisy receipts rather than risk predicting `receipt`.
3. **What the Confusion Matrices Reveal:** On the clean model, confusion was low (`194 TN, 1 FP, 21 FN, 174 TP`). After poisoning, false negatives more than quadrupled from **21 → 97** (`195 TN, 0 FP, 97 FN, 98 TP`)—meaning **49.7% of all genuine employee receipts** were falsely rejected as non-receipts despite `100.0%` precision on the small subset it still accepted.
4. **Operational Implications:** An insider or compromised labeling vendor poisoning under 10% of FinanceGuard's training corpus can silently cripple automated expense processing—causing nearly half of legitimate employee expense claims to fail verification, triggering manual-review backlogs, delayed reimbursements, and degraded trust in the ML pipeline. Defenses require immutable dataset versioning with cryptographic hashes, confident-learning / loss-outlier label auditing before retraining, two-person review on label edits, and automated regression gates blocking model promotion whenever recall or F1 drops below baseline thresholds.
