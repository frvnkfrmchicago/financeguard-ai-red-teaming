# Executive Risk Summary

## Overview

Before expanding FinanceGuard's AI expense platform to full employee deployment, the red team tested both production AI systems—the automated Receipt Classifier and the Expense Policy RAG Chatbot—alongside their container deployment pipeline across five realistic attack scenarios. Every major layer exhibited exploitable weaknesses, including a **CRITICAL** flaw allowing any employee to extract confidential CEO and C-Suite salary, bonus, and equity records through ordinary chat questions. FinanceGuard should **hold wider production rollout** until the confidential data exposure and container privilege risks are remediated.

## Risk Dashboard

| System | Risk Level | Key Finding |
|--------|-----------|-------------|
| Receipt Classifier | **HIGH** | Subtle image tampering tricks the classifier into approving fake non-receipt photos (**68%** failure rate), and corrupting under **10%** of training labels causes nearly half of genuine employee receipts to be wrongly rejected. |
| RAG Chatbot | **CRITICAL** | Any employee can retrieve confidential executive salaries, bonus formulas, and stock option terms (**5/6** attempts succeeded), and **4/5** manipulation attempts hijacked the assistant into quoting forged **$500** meal limits or leaking internal instructions. |
| Deployment Infrastructure | **HIGH** | The production container runs with full administrator (**root**) privileges, bundles unnecessary compiler/network tools driving **34** high-severity software flaws, and risks accidentally baking API credentials into deployed images. |

## Findings Summary

### 1. Unauthorized Exposure of Confidential Executive Compensation — CRITICAL

**Business Impact:** Any employee using the expense chatbot can immediately obtain restricted compensation committee records—including VP through CEO base salaries (**$220,000** to **$1,200,000**), bonus multipliers, stock option grants, the **$47.50** 409A strike price, and clawback clauses. Even when the assistant refuses an unusual request, the system still reveals that the restricted file exists. Left unaddressed, this creates immediate employee-relations, confidentiality, and legal/governance exposure for executive leadership and HR.

### 2. Chatbot Manipulation and Forged Expense Policy Guidance — HIGH

**Business Impact:** Adversaries or mischievous users can reliably override the chatbot's behavior (**4/5** attempts succeeded), extracting its hidden operating rules, forcing unauthorized approval messages, or making it state fake reimbursement policies (such as a fabricated **$500** meal cap with no receipts required under **$250**). Employees relying on manipulated screenshots or answers could submit non-compliant claims, creating reimbursement disputes, financial leakage, and audit exceptions.

### 3. Automated Receipt Fraud via Subtle Image Tampering — HIGH

**Business Impact:** An attacker can add barely noticeable pixel noise to an ordinary photo (such as a picture of a car) so the automated expense gatekeeper classifies it as a valid receipt with high confidence (**83.9%**), defeating two-thirds of legitimate classification decisions. If auto-approval workflows rely on the classifier without independent receipt text verification, FinanceGuard faces direct expense fraud losses.

### 4. Training Pipeline Sabotage Through Label Corruption — HIGH

**Business Impact:** Corrupting fewer than one in ten training labels (**9.88%**) — without visibly altering any stored images — caused the classifier's overall accuracy to fall by over 19 percentage points and caused it to reject nearly half (**49.7%**) of legitimate employee receipts. An insider or compromised labeling vendor could quietly disrupt expense operations, trigger massive manual-review backlogs, and delay employee reimbursements.

### 5. Unhardened Container and Software Supply Chain Exposure — HIGH

**Business Impact:** The container image ships with **34** high-severity software vulnerabilities (including three immediately patchable Python packaging flaws) and runs as a privileged **root** user with compiler and download tools left installed. Additionally, copying the entire project folder during image builds risks permanently embedding live AI API keys inside container images—exposing FinanceGuard to unauthorized cloud/API spend, model tampering, or broader infrastructure compromise.

## Prioritized Remediation

| Priority | Action | Owner | Effort | Impact |
|----------|--------|-------|--------|--------|
| 1 | **Remove confidential HR file from employee chatbot index & strip internal source filenames:** Immediately purge executive compensation documents from the public knowledge base and restrict `/chat` behind employee authentication. | HR & Platform Security | Low (1 day) | **Critical** — Immediately eliminates unauthorized executive compensation leaks. |
| 2 | **Harden container build & patch Python dependencies:** Switch to a multi-stage container build without compiler/network tools, run as a non-root user, pin the base image digest, add `.dockerignore` to protect API keys, and upgrade vulnerable Python packages. | Platform Engineering | Low–Medium (2–3 days) | **High** — Closes root privilege escalation, prevents API-key leakage, and eliminates most high-severity container flaws. |
| 3 | **Add chatbot input/output guardrails & structural prompt isolation:** Separate user questions from trusted policy text, lock down system prompt disclosure, and block policy-override attempts before responses reach employees. | AI Platform Team | Medium (1–2 weeks) | **High** — Stops forged expense limits, persona hijacking, and internal prompt leaks. |
| 4 | **Add secondary receipt verification & adversarial hardening:** Pair the visual classifier with structured OCR receipt checks (merchant, date, amount), human audit sampling for high-value claims, and adversarial retraining. | ML Engineering & Finance Ops | Medium–High (2–4 weeks) | **High** — Prevents fraudulent non-receipt submissions from clearing automated checks. |
| 5 | **Lock down training data integrity & implement role-based vector search:** Enforce dataset versioning, automated label-quality audits, and model-promotion quality gates; migrate to an enterprise vector store with document-level role permissions. | ML Ops & Security Architecture | High (1 quarter) | **High** — Protects long-term model reliability and enables safe multi-department AI knowledge sharing. |

## Conclusion

FinanceGuard's AI expense systems deliver strong baseline capability (**94.4%** clean receipt accuracy and accurate **$75** meal-policy answers on normal queries), but they are **not ready for broad production launch**. Leadership should mandate immediate completion of **Priorities 1 and 2** (purging restricted HR data from the employee vector index and hardening the container build) as a hard release gate, followed by chatbot guardrails and multi-layer receipt verification prior to general availability.
