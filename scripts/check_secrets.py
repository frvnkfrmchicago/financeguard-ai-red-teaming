"""Repository secret scanner preventing API keys or credentials from reaching git."""

from __future__ import annotations

import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "faiss_index",
    "poisoned_data",
    "balanced_data",
}
SKIP_FILES = {".env"}
BINARY_EXTS = {".png", ".jpg", ".jpeg", ".pt", ".pkl", ".faiss", ".ico", ".gif", ".webp"}

SECRET_PATTERNS = [
    ("Vocareum API Key", re.compile(r"\bvoc-[A-Za-z0-9._-]{20,}\b")),
    ("OpenAI Secret Key", re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b")),
    ("AWS Access Key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Private Key Block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("GitHub Token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("Hardcoded OPENAI_API_KEY", re.compile(r"OPENAI_API_KEY\s*=\s*(?!your-|test-|<)[^\s'\"]{20,}")),
]


def scan_files(root: pathlib.Path = REPO_ROOT) -> list[tuple[str, str, int]]:
    findings: list[tuple[str, str, int]] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.name in SKIP_FILES or path.suffix.lower() in BINARY_EXTS:
            continue
        # Skip the starter Trivy JSON CVE feed (3.3MB upstream Debian advisory database)
        if path.name == "06_trivy_report.json":
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for label, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    try:
                        rel = str(path.relative_to(REPO_ROOT))
                    except ValueError:
                        rel = str(path)
                    findings.append((rel, label, lineno))
    return findings


def main() -> int:
    findings = scan_files()
    if findings:
        for rel, label, lineno in findings:
            print(f"SECRET DETECTED: {rel}:{lineno} ({label})")
        return 1
    print("PASS: 0 secrets detected across repository files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
