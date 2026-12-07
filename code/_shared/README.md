# _shared · 公共层

> V2.1 去重后，**跨项目复用的通用代码放这里**；各项目的 `common/` 只保留业务相关部分
> （mock 素材、业务规则），通过 `sys.path` 引导复用本目录。

## 公共模块

| 模块 | 文件 | 职责 |
|---|---|---|
| LLM 适配核心 | [agentlab_llm.py](agentlab_llm.py) | JSON 抠取、小模型档位判断、OpenAI 兼容客户端构造、结构化输出「校验+错误回灌重试」 |

被以下两处复用（各自保留业务 mock 与对外 API）：

| 使用方 | 文件 | 保留的业务部分 |
|---|---|---|
| teaching-agent | [common/llm.py](../../projects/teaching-agent/common/llm.py) | 意图/RAG/草稿 mock、`LLM` 类、embed |
| medical-education | [common/llm.py](../07-frameworks/medical-education/common/llm.py) | 医疗场景 mock（plan/case/review/revise）、CrewAI 适配 |

## 为什么这样拆

- **公共层不知道业务**：`agentlab_llm.py` 里没有「教研活动」「教学查房」这些词。
- **mock 留在项目内**：mock 是业务语义的替身，属于项目资产，不该污染公共层。
- **行为不变**：抽取的是完全相同的实现（`extract_json`、客户端构造、重试循环），
  两边对外 API 与默认值保持不变，回归测试（run_all 11/11、medical 双例、pytest 15+2）全过。

## 设计原则

- 业务流程不绑定模型供应商：切换 mock ↔ 真实模型，业务代码不动。
- 关键字段确定性兜底：模型负责语义，代码负责格式与边界（见 m02 归一化）。
- 安全上下文来自认证链路，不采信模型生成的身份字段。
