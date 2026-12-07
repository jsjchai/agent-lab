"""Agent Lab 公共 LLM 适配核心（V2.1 去重）。

被两处复用，避免各自复制一份：
- `projects/teaching-agent/common/llm.py`
- `code/07-frameworks/medical-education/common/llm.py`

只放「与业务无关」的通用能力：
- JSON 抠取（兼容 ```json 围栏 / 前后缀说明）
- 小模型档位判断（AGENT_PROFILE / 模型名启发式）
- OpenAI 兼容客户端构造（超时 / 重试）
- 结构化输出的「校验 + 错误回灌重试」循环

业务相关的 mock 素材（意图、RAG、医疗场景）仍留在各自项目里——
公共层不应该知道「教研活动」或「教学查房」是什么。
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Callable

DEFAULT_MODEL = "gpt-4o-mini"

__all__ = [
    "DEFAULT_MODEL",
    "extract_json",
    "is_small_model",
    "small_only",
    "make_openai_client",
    "structured_retry",
    "new_stats",
]


# --------------------------------------------------------------------------- 文本工具
def extract_json(text: str, fallback: dict[str, Any] | None = None) -> dict[str, Any]:
    """从模型输出里抠出 JSON，兼容代码围栏与前后缀说明。

    解析失败返回 `fallback`（默认 `{"_parse_error": True, "raw": text}`），
    由调用方决定如何兜底，而不是在这里抛异常。
    """
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.S)
    if fence:
        cleaned = fence.group(1).strip()
    for candidate in (cleaned, cleaned[cleaned.find("{") : cleaned.rfind("}") + 1]):
        try:
            return json.loads(candidate)
        except (json.JSONDecodeError, ValueError):
            continue
    return dict(fallback) if fallback is not None else {"_parse_error": True, "raw": text}


# --------------------------------------------------------------------------- 小模型档位
_SMALL_PARAM_RE = re.compile(r"(?:^|[^0-9])(?:[1-9]|1[0-4])b(?:[^0-9]|$)")
_SMALL_TAGS = ("mini", "tiny", "small", "flash", "lite")


def is_small_model(
    model: str | None = None,
    *,
    profile_env: str = "AGENT_PROFILE",
    model_env: str = "AGENT_MODEL",
) -> bool:
    """判断当前是否「小模型档位」。

    可用 `AGENT_PROFILE=small|large` 强制指定；否则按模型名里的参数规模/后缀猜。
    小模型在长指令和格式稳定性上更差，需要更硬的约束。
    """
    forced = os.getenv(profile_env, "auto").strip().lower()
    if forced in {"small", "large"}:
        return forced == "small"
    base = model if model is not None else (os.getenv(model_env) or DEFAULT_MODEL)
    name = base.lower()
    if _SMALL_PARAM_RE.search(name):
        return True
    return any(tag in name for tag in _SMALL_TAGS)


def small_only(rule: str, *, model: str | None = None, **kwargs: Any) -> str:
    """只在小模型档位追加的硬约束（大模型加了反而啰嗦）。"""
    return f"\n\n硬约束：{rule}" if is_small_model(model, **kwargs) else ""


# --------------------------------------------------------------------------- 客户端
def make_openai_client(
    api_key: str | None,
    base_url: str | None,
    *,
    timeout: float = 120.0,
    max_retries: int = 2,
) -> Any:
    """构造 OpenAI 兼容客户端（延迟导入，mock 模式不需要安装 openai）。"""
    if not api_key:
        raise RuntimeError("openai 模式但未设置 OPENAI_API_KEY；离线请用 mock")
    from openai import OpenAI

    return OpenAI(api_key=api_key, base_url=base_url or None, timeout=timeout, max_retries=max_retries)


def new_stats() -> dict[str, int]:
    return {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "errors": 0}


# --------------------------------------------------------------------------- 结构化输出
def structured_retry(
    attempt: Callable[[int, str], str],
    validate: Callable[[dict[str, Any]], str | None],
    retries: int = 2,
) -> dict[str, Any]:
    """「调用 → 解析 → 校验 → 把错误回灌重试」的通用循环。

    `attempt(index, reason)` 负责第 index 次调用（reason 是上次不合格原因，首次为空），
    返回原始文本。`validate(data)` 返回 None 表示通过，返回字符串表示不合格原因。
    重试仍失败时返回 `{"_error": reason, "_raw": raw}`，由调用方兜底。
    """
    reason = ""
    raw = ""
    for index in range(retries + 1):
        raw = attempt(index, reason)
        data = extract_json(raw)
        reason = validate(data) or ""
        if not reason:
            return data
    return {"_error": reason, "_raw": raw}
