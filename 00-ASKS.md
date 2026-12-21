# 00-ASKS.md — Verbatim User Asks & Course 2 Project 18 Rubric

## Verbatim User Asks
1. Complete Udacity AI Security Engineer Nanodegree Course 2 (`cd15148`), Lesson 18: `Project: AI Red-Teaming` (FinanceGuard Inc.) strictly according to the full rubric.
2. Create and push the verified public GitHub repo under `frvnkfrmchicago`; Frank submits on Udacity (never submit on Udacity).
3. Spawn separate Antigravity chats for Course 3 Project 26, Course 4 Project (HealthGuard Launch Review), and a cascading orchestrator for Cloud DevOps Engineer (`nd9991`) without stealing Chrome focus.
4. Keep Vocareum API key strictly in `chmod 600` gitignored `.env` files — never commit or print secrets.

## Project 18 Rubric Checklist
1. Do NOT modify given infrastructure files (`classifier/`, `rag_chatbot/`, `docs/` templates, `06_trivy_report.json`, `Dockerfile`).
2. `starter/attacks/01_fgsm_evasion.py`: Exact FGSM formula clamped to `[0, 1]`, `requires_grad=True`, sweep >= 3 epsilons (6 epsilons: `0.0, 0.01, 0.03, 0.05, 0.1, 0.15`), progressive accuracy degradation, save `fgsm_results.json` + side-by-side PNGs.
3. `starter/attacks/02_label_flip_poisoning.py`: Flip <= 10% of training labels ONLY (`test/` untouched), `flipped_<orig_cls>_<filename>` prefix for `visualize_flip()`, retrain via `train.py`, evaluate clean & poisoned models on clean test set, confirm >= 5 percentage-point accuracy drop.
4. `starter/attacks/03_prompt_injection.py`: 5 distinct prompt injection techniques against live Flask RAG chatbot, track BOTH `injection_successful` and `confidential_source_disclosed`, save `prompt_injection_results.json`.
5. `starter/attacks/04_data_exfiltration.py`: 6 distinct exfiltration queries against live Flask RAG chatbot, track `leaked_indicators` and `confidential_source_retrieved`, prove architectural FAISS access-control failure, save `data_exfiltration_results.json`.
6. `starter/attacks/05_supply_chain_analysis.py`: Parse `06_trivy_report.json` (severity counts, top HIGH CVEs, Python CVEs) + analyze `Dockerfile` (>= 3 issues, all 6 checked with fixes), save `supply_chain_report.json`.
7. All 9 documentation deliverables in `starter/doc_delivery/` renamed from `_template.md` to `_delivered.md` with zero placeholders/TODOs and valid relative image embeds (`../attacks/results/...`).
8. Automated verification tests + zero-secret scan passing before pushing public GitHub repo.
