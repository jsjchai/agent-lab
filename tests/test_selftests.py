"""聚合所有离线 demo 的 selftest —— V2.1 阶段一：把「一次性演示」变成「可回归的测试」。

覆盖：code/02-prompt-context（6）、code/05-planning（1）、code/11-harness-experiments（7）。
这些 demo 不依赖第三方库、不联网，可在 CI 快速任务中运行。
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DEMO_DIRS = [
    ROOT / "code" / "02-prompt-context",
    ROOT / "code" / "05-planning",
    ROOT / "code" / "11-harness-experiments",
]


def _discover() -> list[Path]:
    files: list[Path] = []
    for d in DEMO_DIRS:
        files.extend(sorted(p for p in d.glob("*.py") if p.name != "__init__.py"))
    return files


def _load(path: Path):
    """按文件路径加载模块，并注册进 sys.modules（dataclass 需要）。"""
    name = f"_demo_{path.parent.name}_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader, f"无法加载 {path}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize(
    "demo_path",
    _discover(),
    ids=lambda p: f"{p.parent.name}/{p.stem}",
)
def test_demo_selftest(demo_path: Path) -> None:
    mod = _load(demo_path)
    selftest = getattr(mod, "selftest", None)
    assert callable(selftest), f"{demo_path.name} 缺少 selftest()"
    selftest()


def test_demo_count() -> None:
    """防止 demo 被误删/漏挂：数量变化时应显式更新本断言。"""
    assert len(_discover()) == 14
