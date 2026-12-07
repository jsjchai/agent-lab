#!/usr/bin/env python3
"""轻量密钥/凭据扫描（离线、无依赖），作为 CI 的第一道防线。

覆盖常见形态：OpenAI/DeepSeek key、GitHub token、AWS key、Google key、Slack token、
私钥头、JEV 密钥等。仅做「疑似」提示，误报请用 `# allow-secret` 标注该行。

用法：python scripts/check_secrets.py
退出码：0 未发现；1 发现疑似密钥。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".venv", ".uv-cache", "node_modules", "out", "__pycache__", ".idea"}
SKIP_SUFFIX = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".db", ".sqlite", ".pyc", ".svg"}
ALLOW_MARK = "allow-secret"

PATTERNS = {
    "OpenAI/DeepSeek key": re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"),
    "GitHub token": re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}"),
    "GitHub fine-grained": re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}"),
    "Private key header": re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |PGP )?PRIVATE KEY-----"),
    "JEV key": re.compile(r"\bjv_live_[A-Za-z0-9]{10,}"),
}


def iter_files(root: Path):
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.suffix.lower() in SKIP_SUFFIX:
            continue
        yield p


def main() -> int:
    root = Path(".").resolve()
    findings: list[tuple[Path, int, str, str]] = []
    for path in iter_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if ALLOW_MARK in line:
                continue
            for name, pattern in PATTERNS.items():
                if pattern.search(line):
                    findings.append((path.relative_to(root), lineno, name, line.strip()[:100]))
    if findings:
        print(f"发现 {len(findings)} 处疑似密钥：")
        for path, lineno, name, snippet in findings:
            print(f"  {path}:{lineno} [{name}] {snippet}")
        return 1
    print("密钥扫描通过：未发现疑似凭据")
    return 0


if __name__ == "__main__":
    sys.exit(main())
