#!/usr/bin/env python3
"""检查仓库内 Markdown 的相对链接是否有效（离线、无依赖）。

用法：python scripts/check_links.py [路径...]
退出码：0 全部有效；1 存在坏链。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

SKIP_DIRS = {".git", ".venv", ".uv-cache", "node_modules", "out", "__pycache__", "templates"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FENCE_RE = re.compile(r"```.*?```", re.S)
INLINE_CODE_RE = re.compile(r"`[^`]*`")


def iter_markdown(roots: list[Path]):
    for root in roots:
        if root.is_file() and root.suffix == ".md":
            yield root
            continue
        for p in root.rglob("*.md"):
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            yield p


def broken_links(md: Path) -> list[str]:
    text = FENCE_RE.sub("", md.read_text(encoding="utf-8", errors="ignore"))
    text = INLINE_CODE_RE.sub("", text)
    problems: list[str] = []
    for m in LINK_RE.finditer(text):
        target = m.group(1)
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        path_part = unquote(target.split("#")[0])
        if not path_part:
            continue
        if not (md.parent / path_part).resolve().exists():
            problems.append(target)
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=["."], help="待检查目录（默认当前目录）")
    args = parser.parse_args()
    roots = [Path(p) for p in args.paths]
    total = 0
    bad: list[tuple[Path, str]] = []
    for md in iter_markdown(roots):
        total += 1
        for target in broken_links(md):
            bad.append((md, target))
    if bad:
        print(f"发现 {len(bad)} 个坏链（共检查 {total} 个 md）：")
        for md, target in bad:
            print(f"  {md}: {target}")
        return 1
    print(f"链接检查通过：{total} 个 md，0 个坏链")
    return 0


if __name__ == "__main__":
    sys.exit(main())
