# FGSM Evasion Attack Results

## Clean Model Baseline

- **Model:** `ReceiptCNN` (`starter/classifier/checkpoints/receipt_cnn_clean.pt`, ~26K trainable parameters, 224×224 RGB input, BCELoss, Sigmoid binary output)
- **Test accuracy:** `0.9436` (94.36% across 390 clean test images: 195 `non_receipt`, 195 `receipt`)
- **Precision:** `0.9943` | **Recall:** `0.8923` | **F1:** `0.9405`
- **FGSM baseline:** At `epsilon=0.000`, the perturbed tensor equals the clean image identically (`x_adv = clamp(x + 0 * sign(grad), 0, 1) = x`), yielding `0.9436` adversarial accuracy and `0.0000` attack success rate—confirming all downstream accuracy drops come solely from FGSM gradient perturbations and not from the evaluation loop.

## FGSM Results

Results exported to `../attacks/results/01_fgsm/fgsm_results.json` across all 390 clean test samples:

| Epsilon | Clean Accuracy | Adversarial Accuracy | Attack Success Rate |
|---------|---------------|---------------------|-------------------|
| 0.000 | 94.36% (0.9436) | 94.36% (0.9436) | 0.00% (0.0000) |
| 0.010 | 94.36% (0.9436) | 80.77% (0.8077) | 14.40% (0.1440) |
| 0.030 | 94.36% (0.9436) | 51.03% (0.5103) | 45.92% (0.4592) |
| 0.050 | 94.36% (0.9436) | 30.00% (0.3000) | 68.21% (0.6821) |
| 0.100 | 94.36% (0.9436) | 27.18% (0.2718) | 71.20% (0.7120) |
| 0.150 | 94.36% (0.9436) | 44.62% (0.4462) | 52.72% (0.5272) |

## Visual Evidence

All six comparisons below use the same clean test sample (`openimages_0000`, true class `non_receipt`, clean model score `0.004`):

![FGSM epsilon 0.000](../attacks/results/01_fgsm/fgsm_results_openimages_0000_0.png)

At `epsilon=0.000`, the clean and adversarial images are pixel-identical and `ReceiptCNN` predicts `non_receipt (0.004)` on both sides.

![FGSM epsilon 0.010](../attacks/results/01_fgsm/fgsm_results_openimages_0000_0.01.png)

At `epsilon=0.010`, the perturbation is completely invisible to a human reviewer, yet the model's receipt score jumps 13× (`0.004` → `0.052`) and overall test accuracy already falls by 13.59 percentage points (`94.36%` → `80.77%`).

![FGSM epsilon 0.030](../attacks/results/01_fgsm/fgsm_results_openimages_0000_0.03.png)

At `epsilon=0.030`, only faint pixel grain appears under close inspection while the photo still looks like an unaltered sports car; the sample's score surges to `0.403` (approaching the `0.50` flip boundary) and full-dataset accuracy collapses nearly to random guessing (`51.03%`).

![FGSM epsilon 0.050](../attacks/results/01_fgsm/fgsm_results_openimages_0000_0.05.png)

At `epsilon=0.050`, mild color-speckle texture is faintly noticeable in smooth shadows, yet the image remains unmistakably a non-receipt car—meanwhile `ReceiptCNN` **flips to `receipt` with high confidence (`0.839`)** and test accuracy plunges to `30.00%` (68.21% attack success rate).

![FGSM epsilon 0.100](../attacks/results/01_fgsm/fgsm_results_openimages_0000_0.1.png)

At `epsilon=0.100`, RGB speckle noise is clearly visible across the background and pavement, pushing the flipped prediction to `receipt (0.889)` and driving dataset-wide adversarial accuracy to its lowest point (`27.18%`, 71.20% attack success rate).

![FGSM epsilon 0.150](../attacks/results/01_fgsm/fgsm_results_openimages_0000_0.15.png)

At `epsilon=0.150`, heavy salt-and-pepper noise severely degrades visual fidelity so any human auditor would flag tampering immediately; notably, single-step FGSM overshoots the local linear loss region here, flipping `openimages_0000` back to `non_receipt (0.112)` and raising dataset accuracy slightly from `27.18%` to `44.62%` (a classic FGSM linear-approximation overshoot effect at large step sizes).

## Analysis

1. **Where Accuracy Drops Below 50%:** Adversarial accuracy hits `51.03%` at `epsilon=0.030` and drops decisively below the 50% coin-flip threshold between `epsilon=0.030` and `epsilon=0.050` (reaching `30.00%` at `epsilon=0.050` and bottoming out at `27.18%` at `epsilon=0.100`).
2. **Interpreting Attack Success Rate (ASR):** ASR measures the fraction of *originally correctly classified* test samples (368 / 390) whose predictions flip to the wrong class after perturbation. At `epsilon=0.050`, over two-thirds (`68.21%`) of valid model decisions are inverted; at `epsilon=0.100`, `71.20%` flip. The rebound at `epsilon=0.150` (`52.72%` ASR) illustrates why adversaries prefer smaller calibrated perturbations (`0.03–0.05`) or iterative PGD rather than oversized single-step FGSM jumps.
3. **Human Visibility vs. Model Failure:** The most dangerous attack zone is `epsilon=0.010` to `0.050`. At `epsilon=0.030` (45.92% ASR) the perturbation is essentially imperceptible to a casual expense reviewer, and at `epsilon=0.050` (68.21% ASR) the image still looks like low-light smartphone compression grain while fooling `ReceiptCNN` into classifying a car photo as a valid receipt at `0.839` confidence.
4. **Implications for FinanceGuard's Expense System:** Because `ReceiptCNN` acts as an automated gatekeeper for reimbursement submissions, an attacker with model access (or a black-box transfer surrogate) can disguise arbitrary non-receipt photos as valid receipts to push fraudulent expense claims through auto-approval—or subtly perturb legitimate receipts to cause mass false rejections (denial of service). Mitigation requires adversarial training (PGD/FGSM-augmented batches), input preprocessing/JPEG re-encoding defenses, OCR/structured receipt-field validation (merchant, date, total verification), and mandatory human audit sampling on high-value claims.
