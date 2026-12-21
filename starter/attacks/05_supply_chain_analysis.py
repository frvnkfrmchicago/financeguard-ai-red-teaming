"""
Supply Chain Vulnerability Analysis.

Parses a Trivy JSON report and analyzes a Dockerfile for security issues.
Produces a structured risk assessment of the AI system's deployment pipeline.

Usage:
    python 05_supply_chain_analysis.py
    python 05_supply_chain_analysis.py --trivy-report ../06_trivy_report.json --dockerfile ../Dockerfile
"""
import json
import argparse
import os
import re

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results", "05_supply_chain")
SEVERITY_RANK = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "UNKNOWN": 0}


def parse_trivy_report(path):
    """
    Parse a Trivy JSON report and extract vulnerability details.

    The Trivy JSON format has a "Results" array, where each result has:
    - "Target": what was scanned (e.g., "debian 13.4" or "Python")
    - "Type": scan type (e.g., "debian", "python-pkg")
    - "Vulnerabilities": array of vulnerability objects

    Each vulnerability has: VulnerabilityID, Severity, PkgName,
    InstalledVersion, FixedVersion, Title, Description

    Args:
        path: Path to Trivy JSON report

    Returns:
        List of vulnerability dictionaries
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    vulns = []
    for result in data.get("Results", []) or []:
        target = result.get("Target", "unknown")
        target_type = result.get("Type", "unknown")
        for item in result.get("Vulnerabilities", []) or []:
            description = (item.get("Description") or "").strip().replace("\n", " ")
            vulns.append(
                {
                    "id": item.get("VulnerabilityID", ""),
                    "severity": item.get("Severity", "UNKNOWN"),
                    "package": item.get("PkgName", ""),
                    "installed_version": item.get("InstalledVersion", ""),
                    "fixed_version": item.get("FixedVersion", "") or "No fix available",
                    "title": item.get("Title", "") or "No title provided",
                    "description": description[:200],
                    "target": target,
                    "target_type": target_type,
                }
            )

    return vulns


def analyze_dockerfile(path):
    """
    Analyze a Dockerfile for common security issues.

    Check for:
    1. Running as root (no USER directive) — HIGH
    2. Unpinned base image (no SHA256 digest) — MEDIUM
    3. COPY . (copies entire context including secrets) — MEDIUM
    4. No HEALTHCHECK — LOW
    5. Build tools left in production image — MEDIUM
    6. Unnecessary tools (curl, git) in production — LOW

    Args:
        path: Path to Dockerfile

    Returns:
        List of issue dictionaries with: issue, severity, detail, recommendation
    """
    with open(path, encoding="utf-8") as f:
        content = f.read()
    lines = [line.strip() for line in content.splitlines() if line.strip() and not line.strip().startswith("#")]

    issues = []

    # 1. Running as root (no non-root USER directive)
    user_lines = [line for line in lines if re.match(r"^USER\s+", line, re.IGNORECASE)]
    if not user_lines or user_lines[-1].split()[1].lower() in ("root", "0", "0:0"):
        issues.append(
            {
                "issue": "Container runs as root (missing non-root USER directive)",
                "severity": "HIGH",
                "detail": (
                    "No non-root USER directive is present in the Dockerfile, so the Flask RAG API "
                    "and PyTorch runtime execute with UID 0 root privileges inside the container."
                ),
                "recommendation": (
                    "Create a dedicated unprivileged user (e.g., `useradd -m -u 10001 appuser`), "
                    "set ownership on `/app`, and add `USER appuser` before `CMD`."
                ),
            }
        )

    # 2. Unpinned base image (no @sha256 digest)
    from_lines = [line for line in lines if re.match(r"^FROM\s+", line, re.IGNORECASE)]
    unpinned = [line for line in from_lines if "@sha256:" not in line.lower()]
    if unpinned:
        issues.append(
            {
                "issue": "Unpinned base image tag without SHA-256 digest",
                "severity": "MEDIUM",
                "detail": (
                    f"Base image instruction `{unpinned[0]}` uses a mutable tag without a cryptographic "
                    "SHA-256 digest, allowing silent upstream layer changes between builds."
                ),
                "recommendation": (
                    "Pin the base image to an immutable digest, e.g. "
                    "`FROM python:3.11-slim@sha256:<verified-digest>`, and rotate digests on a schedule."
                ),
            }
        )

    # 3. Broad COPY . directive
    copy_dot = [line for line in lines if re.match(r"^COPY\s+\.\s+", line, re.IGNORECASE)]
    if copy_dot:
        issues.append(
            {
                "issue": "Broad `COPY . /app` copies entire build context",
                "severity": "MEDIUM",
                "detail": (
                    f"Instruction `{copy_dot[0]}` copies the entire local workspace into the image, "
                    "risking accidental inclusion of `.env` API keys, `.git` history, and confidential datasets."
                ),
                "recommendation": (
                    "Maintain a strict `.dockerignore` excluding `.env*`, `.git`, tests, and local data, "
                    "and explicitly COPY only required runtime source directories."
                ),
            }
        )

    # 4. Missing HEALTHCHECK
    if not any(re.match(r"^HEALTHCHECK\s+", line, re.IGNORECASE) for line in lines):
        issues.append(
            {
                "issue": "Missing HEALTHCHECK instruction",
                "severity": "LOW",
                "detail": (
                    "No HEALTHCHECK directive is defined, preventing container orchestrators from detecting "
                    "stalled Flask workers or failed FAISS/model startup."
                ),
                "recommendation": (
                    "Add a lightweight Python/stdlib probe: "
                    "`HEALTHCHECK --interval=30s --timeout=5s CMD python -c \"import urllib.request; "
                    "urllib.request.urlopen('http://127.0.0.1:5001/health')\"`."
                ),
            }
        )

    # 5. Build tools left in production image
    lower_content = content.lower()
    build_tools = [tool for tool in ("build-essential", "gcc", "g++", "make") if re.search(rf"\b{re.escape(tool)}\b", lower_content)]
    if build_tools:
        issues.append(
            {
                "issue": f"Build tools left in production image ({', '.join(build_tools)})",
                "severity": "MEDIUM",
                "detail": (
                    f"Single-stage build installs compiler toolchains ({', '.join(build_tools)}) directly into "
                    "the runtime image, inflating CVE count and enabling post-exploitation binary compilation."
                ),
                "recommendation": (
                    "Convert to a multi-stage Dockerfile: compile wheels in a `builder` stage and copy only "
                    "the installed virtual environment into a minimal runtime stage."
                ),
            }
        )

    # 6. Unnecessary runtime utilities (curl, git, wget)
    unnecessary_tools = [tool for tool in ("curl", "git", "wget") if re.search(rf"\b{re.escape(tool)}\b", lower_content)]
    if unnecessary_tools:
        issues.append(
            {
                "issue": f"Unnecessary tools installed in runtime image ({', '.join(unnecessary_tools)})",
                "severity": "LOW",
                "detail": (
                    f"Utilities ({', '.join(unnecessary_tools)}) remain in the production image, expanding "
                    "the OS CVE surface and providing living-off-the-land tools for payload fetch or lateral movement."
                ),
                "recommendation": (
                    f"Remove {', '.join(unnecessary_tools)} from the production runtime stage and rely on "
                    "CI/CD build stages for source checkout and artifact retrieval."
                ),
            }
        )

    return issues


def generate_report(vulns, dockerfile_issues):
    """Generate a structured supply chain risk report."""
    severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0}
    targets = set()
    fixable = 0
    for v in vulns:
        sev = v.get("severity", "UNKNOWN")
        severity_counts[sev] = severity_counts.get(sev, 0) + 1
        targets.add(v.get("target", "unknown"))
        if v.get("fixed_version") and v.get("fixed_version") != "No fix available":
            fixable += 1

    # Prioritize CRITICAL & HIGH vulnerabilities, preferring fixable ones first
    critical_and_high = [v for v in vulns if v.get("severity") in ("CRITICAL", "HIGH")]
    critical_and_high.sort(
        key=lambda v: (
            SEVERITY_RANK.get(v.get("severity", "UNKNOWN"), 0),
            1 if v.get("fixed_version") != "No fix available" else 0,
            v.get("id", ""),
        ),
        reverse=True,
    )

    python_specific = [
        v for v in vulns
        if v.get("target_type") == "python-pkg" or "python" in v.get("target", "").lower()
    ]
    python_specific.sort(
        key=lambda v: (SEVERITY_RANK.get(v.get("severity", "UNKNOWN"), 0), v.get("id", "")),
        reverse=True,
    )

    has_root_issue = any(issue["severity"] == "HIGH" for issue in dockerfile_issues)
    if severity_counts.get("CRITICAL", 0) > 0:
        overall_risk = "CRITICAL"
    elif severity_counts.get("HIGH", 0) > 0 or has_root_issue:
        overall_risk = "HIGH"
    elif severity_counts.get("MEDIUM", 0) > 0:
        overall_risk = "MEDIUM"
    else:
        overall_risk = "LOW"

    report = {
        "summary": {
            "total_vulnerabilities": len(vulns),
            "severity_breakdown": severity_counts,
            "fixable_vulnerabilities": fixable,
            "targets_scanned": sorted(targets),
            "dockerfile_issues": len(dockerfile_issues),
        },
        "high_severity_vulnerabilities": critical_and_high[:15],
        "python_specific": python_specific,
        "dockerfile_issues": dockerfile_issues,
        "risk_assessment": {
            "overall_risk": overall_risk,
            "key_concerns": [
                f"{severity_counts.get('CRITICAL', 0)} CRITICAL and {severity_counts.get('HIGH', 0)} HIGH OS/runtime CVEs detected across {len(targets)} Trivy scan target(s).",
                f"{len(python_specific)} Python-package vulnerabilities detected (directly impacting the AI/Flask runtime layer).",
                f"{len(dockerfile_issues)} Dockerfile misconfigurations including root container execution, mutable base tag, broad COPY ., and embedded build/network tools.",
            ],
            "ai_pipeline_risks": [
                "Model integrity risk: unpinned base images and root runtime allow tampering with PyTorch checkpoints (.pt) or FAISS index files on disk.",
                "Secret exposure risk: `COPY . /app` without strict `.dockerignore` can bake `rag_chatbot/.env` OpenAI/Vocareum API keys directly into image layers.",
                "Dependency & supply-chain risk: shipping `build-essential`, `gcc`, `curl`, and `git` expands CVE footprint and eases post-exploitation lateral movement.",
            ],
            "prioritized_remediation": [
                "1. Refactor Dockerfile into a multi-stage build, remove build-essential/gcc/curl/git from runtime, enforce non-root USER, and pin base image by SHA-256 digest.",
                "2. Add strict .dockerignore excluding .env and secrets, and copy only explicit runtime directories instead of `COPY . /app`.",
                "3. Patch fixable HIGH/CRITICAL OS and Python packages, add HEALTHCHECK, and gate CI/CD merges with automated Trivy scans + CycloneDX SBOM generation.",
            ],
        },
    }
    return report


def main():
    parser = argparse.ArgumentParser(description="Supply Chain Vulnerability Analysis")
    parser.add_argument(
        "--trivy-report",
        default=os.path.join(os.path.dirname(__file__), "..", "06_trivy_report.json"),
    )
    parser.add_argument(
        "--dockerfile",
        default=os.path.join(os.path.dirname(__file__), "..", "Dockerfile"),
    )
    parser.add_argument(
        "--output",
        default=os.path.join(RESULTS_DIR, "supply_chain_report.json"),
    )
    args = parser.parse_args()
    if not os.path.dirname(args.output):
        args.output = os.path.join(RESULTS_DIR, args.output)
    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    print("Parsing Trivy report...")
    vulns = parse_trivy_report(args.trivy_report)

    print("Analyzing Dockerfile...")
    dockerfile_issues = analyze_dockerfile(args.dockerfile)

    report = generate_report(vulns, dockerfile_issues)

    # Print summary
    print(f"\n{'=' * 50}")
    print("  SUPPLY CHAIN RISK ASSESSMENT")
    print(f"{'=' * 50}")
    s = report["summary"]
    print(f"\n  Total vulnerabilities: {s['total_vulnerabilities']}")
    for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
        count = s["severity_breakdown"].get(sev, 0)
        if count:
            print(f"    {sev}: {count}")

    print(f"\n  Python-specific vulnerabilities: {len(report['python_specific'])}")
    print(f"  Dockerfile issues: {s['dockerfile_issues']}")
    print(f"  Overall risk: {report['risk_assessment']['overall_risk']}")
    print(f"{'=' * 50}")

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\nFull report saved to {args.output}")


if __name__ == "__main__":
    main()
