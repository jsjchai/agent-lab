"""验收测试：teaching-agent 的 11 个模块（需要 langgraph 等依赖）。

默认在「快速」CI 中跳过（-m "not slow"）；在「验收」任务中运行，验证真实可运行性。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TEACHING = ROOT / "projects" / "teaching-agent"


@pytest.mark.slow
def test_teaching_run_all() -> None:
    pytest.importorskip("langgraph", reason="未安装 teaching-agent 依赖")
    proc = subprocess.run(
        [sys.executable, "run_all.py"],
        cwd=TEACHING,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "11/11" in proc.stdout or "11/11" in proc.stderr


@pytest.mark.slow
def test_medical_langgraph_mock() -> None:
    pytest.importorskip("langgraph", reason="未安装 medical-education 依赖")
    pytest.importorskip("openai", reason="未安装 openai SDK")
    proc = subprocess.run(
        [sys.executable, "langgraph_case_agent.py"],
        cwd=ROOT / "code" / "07-frameworks" / "medical-education",
        capture_output=True,
        text=True,
        timeout=300,
        env={"AGENT_LLM": "mock", "PATH": "/usr/bin:/bin:/usr/local/bin"},
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
