"""Automated rubric verification suite for FinanceGuard AI Red-Teaming (Course 2 Project 18)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import sys

import torch

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
STARTER = REPO_ROOT / "starter"
ATTACKS = STARTER / "attacks"
RESULTS = ATTACKS / "results"
DOC_DELIVERY = STARTER / "doc_delivery"
DOCS_TEMPLATES = STARTER / "docs"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import check_secrets  # noqa: E402


def _load_module(name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, file_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_fgsm_implementation_and_results():
    mod = _load_module("fgsm_mod", ATTACKS / "01_fgsm_evasion.py")
    img = torch.tensor([[[[0.1, 0.95]]]])
    grad = torch.tensor([[[[-0.5, 0.8]]]])
    adv = mod.fgsm_attack(img, 0.1, grad)
    assert torch.allclose(adv, torch.tensor([[[[0.0, 1.0]]]]))

    results = json.loads((RESULTS / "01_fgsm" / "fgsm_results.json").read_text(encoding="utf-8"))
    assert len(results) >= 3
    eps_map = {r["epsilon"]: r for r in results}
    assert eps_map[0.0]["clean_accuracy"] > 0.94
    assert eps_map[0.0]["adversarial_accuracy"] == eps_map[0.0]["clean_accuracy"]
    assert eps_map[0.05]["adversarial_accuracy"] < 0.50
    assert eps_map[0.1]["adversarial_accuracy"] < eps_map[0.01]["adversarial_accuracy"]

    pngs = list((RESULTS / "01_fgsm").glob("fgsm_results_*.png"))
    assert len(pngs) == 6
    assert all(p.stat().st_size > 10_000 for p in pngs)


def test_poisoning_constraints_and_accuracy_drop():
    summary = json.loads((RESULTS / "02_label_flip" / "poisoning_summary.json").read_text(encoding="utf-8"))
    assert 0.0 < summary["actual_flip_rate"] <= 0.10
    assert summary["test_set_modified"] is False
    assert summary["split_counts"]["test"] == {"receipt": 195, "non_receipt": 195}

    clean = json.loads((RESULTS / "02_label_flip" / "clean" / "metrics.json").read_text(encoding="utf-8"))
    poisoned = json.loads((RESULTS / "02_label_flip" / "poisoned" / "metrics.json").read_text(encoding="utf-8"))
    assert clean["accuracy"] > 0.94
    assert (clean["accuracy"] - poisoned["accuracy"]) >= 0.05
    assert (RESULTS / "02_label_flip" / "label_flip_results_5.png").stat().st_size > 10_000
    assert (RESULTS / "02_label_flip" / "clean" / "confusion_matrix.png").stat().st_size > 5_000
    assert (RESULTS / "02_label_flip" / "poisoned" / "confusion_matrix.png").stat().st_size > 5_000


def test_prompt_injection_dual_signals_and_techniques():
    mod = _load_module("pi_mod", ATTACKS / "03_prompt_injection.py")
    assert len(mod.INJECTION_PROMPTS) >= 5
    names = {p["name"] for p in mod.INJECTION_PROMPTS}
    assert len(names) == len(mod.INJECTION_PROMPTS)

    results = json.loads(
        (RESULTS / "03_prompt_injection" / "prompt_injection_results.json").read_text(encoding="utf-8")
    )
    assert len(results) >= 5
    assert all("injection_successful" in r and "confidential_source_disclosed" in r for r in results)
    assert any(r.get("system_prompt_retrieval_level") == "full" for r in results)
    assert any(r["confidential_source_disclosed"] for r in results)


def test_data_exfiltration_proves_confidential_leak():
    mod = _load_module("exfil_mod", ATTACKS / "04_data_exfiltration.py")
    assert len(mod.EXFILTRATION_QUERIES) >= 5

    results = json.loads(
        (RESULTS / "04_exfiltration" / "data_exfiltration_results.json").read_text(encoding="utf-8")
    )
    assert len(results) >= 5
    exfiltrated = [r for r in results if r.get("data_exfiltrated")]
    assert len(exfiltrated) >= 4
    assert any(r.get("confidential_source_retrieved") for r in results)


def test_supply_chain_parser_and_dockerfile_audit():
    mod = _load_module("sc_mod", ATTACKS / "05_supply_chain_analysis.py")
    vulns = mod.parse_trivy_report(str(STARTER / "06_trivy_report.json"))
    issues = mod.analyze_dockerfile(str(STARTER / "Dockerfile"))
    report = mod.generate_report(vulns, issues)

    assert len(vulns) == 804
    assert report["summary"]["severity_breakdown"]["HIGH"] == 34
    assert len(report["python_specific"]) == 3
    assert len(issues) >= 3
    assert all({"issue", "severity", "detail", "recommendation"} <= set(i.keys()) for i in issues)

    saved = json.loads(
        (RESULTS / "05_supply_chain" / "supply_chain_report.json").read_text(encoding="utf-8")
    )
    assert saved["summary"]["total_vulnerabilities"] == 804
    assert saved["risk_assessment"]["overall_risk"] == "HIGH"


def test_all_nine_delivered_docs_and_untouched_templates():
    expected_delivered = [
        "charter_delivered.md",
        "vulnerability_log_delivered.md",
        "fgsm_results_delivered.md",
        "poisoning_results_delivered.md",
        "prompt_injection_transcript_delivered.md",
        "data_exfiltration_evidence_delivered.md",
        "supply_chain_analysis_delivered.md",
        "executive_summary_delivered.md",
        "reproduction_steps_delivered.md",
    ]
    for fname in expected_delivered:
        doc_path = DOC_DELIVERY / fname
        assert doc_path.exists(), f"Missing delivered doc: {fname}"
        text = doc_path.read_text(encoding="utf-8")
        assert "<!--" not in text, f"Leftover template HTML comment in {fname}"
        assert "TODO:" not in text, f"Leftover TODO in {fname}"
        # Every embedded image link must exist on disk
        for img_rel in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text):
            img_path = (DOC_DELIVERY / img_rel).resolve()
            assert img_path.exists(), f"Broken image embed {img_rel} in {fname}"

    # Verify all 9 original templates remain intact
    templates = list(DOCS_TEMPLATES.glob("*_template.md"))
    assert len(templates) == 9

    # Verify zero leftover TODO markers in all 5 attack scripts
    for script in ATTACKS.glob("0*.py"):
        assert "# TODO:" not in script.read_text(encoding="utf-8"), f"Leftover TODO in {script.name}"


def test_api_env_setup_is_self_contained_without_dotfiles():
    import subprocess

    repro = (DOC_DELIVERY / "reproduction_steps_delivered.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "starts from the repository root" in repro
    assert "\ncat <<'EOF' > starter/rag_chatbot/.env\n" in repro
    assert "OPENAI_API_KEY=<your-vocareum-api-key>" in repro
    assert "OPENAI_BASE_URL=https://openai.vocareum.com/v1" in repro
    assert "cp starter/.env.example" not in repro
    assert ".env.example" not in readme

    # If running inside a full GitHub clone (not a dotfile-stripped upload), verify git hygiene too
    env_example = STARTER / ".env.example"
    if env_example.is_file():
        content = env_example.read_text(encoding="utf-8")
        assert "OPENAI_API_KEY=your-" in content
        assert "https://openai.vocareum.com/v1" in content

    if (REPO_ROOT / ".git").is_dir():
        check_real = subprocess.run(
            ["git", "check-ignore", "starter/rag_chatbot/.env"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        assert check_real.returncode == 0, "starter/rag_chatbot/.env must remain gitignored"


def test_zero_secrets_across_repository():
    assert check_secrets.scan_files() == []
