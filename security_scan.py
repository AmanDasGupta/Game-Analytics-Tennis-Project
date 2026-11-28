"""Security Audit Scanner for Sportradar Tennis Analytics.

Scans the repository for sensitive data leaks, exposed API keys, database credentials,
and private tokens across all files (excluding .env and cache directories).
"""

from __future__ import annotations

import os
import re
from typing import List, Tuple

PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|secret|token|password|passwd|auth_token)\s*[:=]\s*['\"](?!\$|your_|<|dummy|test|placeholder|admin|localhost|tennis_analytics|127\.0\.0\.1)[^'\"]{8,}['\"]"),
    re.compile(r"(?i)postgres(?:ql)?://[^:\s]+:([^@\s]+)@"),
    re.compile(r"(?i)bearer\s+[a-zA-Z0-9_\-\.]{20,}"),
]

EXCLUDE_DIRS = {".git", ".pytest_cache", "__pycache__", ".venv", "env", "node_modules", "docs/dashboard/screenshots"}
EXCLUDE_FILES = {".env"}


def scan_workspace() -> List[Tuple[str, int, str]]:
    findings = []
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for file in files:
            if file in EXCLUDE_FILES or file.endswith((".png", ".jpg", ".ico", ".pyc")):
                continue
            filepath = os.path.join(root, file)
            try:
                with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                    for idx, line in enumerate(f, 1):
                        for pat in PATTERNS:
                            match = pat.search(line)
                            if match:
                                masked = match.group(0)[:20] + "... [MASKED]"
                                findings.append((filepath, idx, masked))
            except Exception as exc:
                print(f"Error reading {filepath}: {exc}")
    return findings


if __name__ == "__main__":
    findings = scan_workspace()
    print("=" * 60)
    print("SECURITY SCAN RESULTS")
    print("=" * 60)
    print(f"Total potential secret detections: {len(findings)}")
    for filepath, line_num, snippet in findings:
        print(f"  - {filepath}:{line_num} -> {snippet}")
    print("=" * 60)
