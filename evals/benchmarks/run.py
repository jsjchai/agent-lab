#!/usr/bin/env python3
"""统一评测入口（V2.1 §7：evals/ 统一评测数据与脚本）。

现状：两个 benchmark 的实现还在各自项目里（渐进迁移，不一次性搬动）：
- `intent`  ：projects/teaching-agent/m11_model_bench.py（意图/槽位/RAG 跨模型对比）
- `medical` ：code/07-frameworks/medical-education/bench_models.py（评审 JSON 合规/指令边界/速度）

本脚本把它们收敛成**一个命令 + 统一报告**：
- 统一记录：命令、环境快照（不含密钥）、耗时、退出码、输出尾部
- 报告写入 evals/reports/<bench>-<时间戳>.json 与 latest.md
- `medical` 需要真实后端（Ollama/API），未配置时**明确标记 skipped**，不伪造结果

用法：
    python evals/benchmarks/run.py --list
    python evals/benchmarks/run.py --bench intent --mock      # 离线可跑
    python evals/benchmarks/run.py --bench all                # 需要环境变量时自动跳过
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "evals" / "reports"

BENCHMARKS: dict[str, dict[str, Any]] = {
    "intent": {
        "desc": "teaching：意图/槽位/RAG 跨模型对比（mock 基线可离线）",
        "cwd": ROOT / "projects" / "teaching-agent",
        "script": "m11_model_bench.py",
        "mock_args": ["--models", "mock"],
        "real_args": [],
        "requires_backend": False,
    },
    "medical": {
        "desc": "medical：评审 JSON 合规 / 指令边界 / 速度（需真实后端）",
        "cwd": ROOT / "code" / "07-frameworks" / "medical-education",
        "script": "bench_models.py",
        "mock_args": None,
        "real_args": ["--models", os.getenv("AGENT_MODEL", "qwen2.5:7b"), "--runs", "1"],
        "requires_backend": True,
    },
}


def env_snapshot() -> dict[str, str]:
    """只记录与评测相关、且不含密钥的变量。"""
    keys = ["TEACHING_LLM", "TEACHING_MODEL", "AGENT_LLM", "AGENT_MODEL", "OPENAI_BASE_URL"]
    return {k: os.getenv(k, "") for k in keys if os.getenv(k)}


def run_one(name: str, mock: bool) -> dict:
    spec = BENCHMARKS[name]
    backend = bool(os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_BASE_URL"))
    if spec["requires_backend"] and not backend:
        return {
            "bench": name,
            "status": "skipped",
            "reason": "需要真实后端：设置 OPENAI_API_KEY / OPENAI_BASE_URL（如 Ollama）后重跑",
        }
    raw_args = spec["mock_args"] if (mock and spec["mock_args"]) else spec["real_args"]
    args: list[str] = list(raw_args or [])
    cmd = [sys.executable, spec["script"], *args]
    started = time.perf_counter()
    proc = subprocess.run(cmd, cwd=spec["cwd"], capture_output=True, text=True, timeout=1800)
    duration = round(time.perf_counter() - started, 2)
    out = (proc.stdout or "") + (proc.stderr or "")
    return {
        "bench": name,
        "status": "passed" if proc.returncode == 0 else "failed",
        "duration_s": duration,
        "exit_code": proc.returncode,
        "command": " ".join(cmd),
        "cwd": str(spec["cwd"].relative_to(ROOT)),
        "env": env_snapshot(),
        "output_tail": out[-2000:],
    }


def write_reports(results: list[dict]) -> Path:
    REPORTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    payload = {"generated_at": stamp, "results": results}
    (REPORTS / f"bench-{stamp}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [f"# 评测报告 {stamp}", "", "| bench | 状态 | 耗时(s) | 备注 |", "|---|---|---|---|"]
    for r in results:
        note = r.get("reason", "") or r.get("command", "")
        lines.append(f"| {r['bench']} | {r['status']} | {r.get('duration_s', '-')} | {note} |")
    lines += ["", "> 原始输出见同目录 JSON；`skipped` 表示缺少真实后端，未产生数据。"]
    (REPORTS / "latest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return REPORTS / "latest.md"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="列出可用 benchmark")
    parser.add_argument("--bench", default="intent", choices=[*BENCHMARKS, "all"])
    parser.add_argument("--mock", action="store_true", help="使用 mock 基线（仅 intent 支持）")
    args = parser.parse_args()

    if args.list:
        for name, spec in BENCHMARKS.items():
            print(f"{name:8s} {spec['desc']}  [requires_backend={spec['requires_backend']}]")
        return 0

    names = list(BENCHMARKS) if args.bench == "all" else [args.bench]
    results = [run_one(n, args.mock) for n in names]
    for r in results:
        print(f"[{r['status']:7s}] {r['bench']}  {r.get('reason', '') or r.get('duration_s', '')}")
    report = write_reports(results)
    print(f"报告：{report.relative_to(ROOT)}")
    return 1 if any(r["status"] == "failed" for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
