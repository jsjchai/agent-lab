# evals · 统一评测

本目录是**评测数据与评测入口的唯一权威位置**（V2.1 §7）。项目里的评测实现逐步迁入，
迁移完成前保留原路径，但不再新增重复数据。

## 目录

| 目录 | 用途 |
|---|---|
| [datasets/](datasets/) | 评测数据集（Golden Set 等），**只在这里维护一份** |
| [benchmarks/](benchmarks/) | 统一评测入口 `run.py`；各 benchmark 的实现仍在项目内（渐进迁移） |
| [reports/](reports/) | 自动生成的评测报告（JSON + latest.md，**不提交**） |

## 现有评测资产

| 资产 | 位置 | 说明 |
|---|---|---|
| Golden Set（30 条种子） | [datasets/golden_set.jsonl](datasets/golden_set.jsonl) | 7 类：正常/缺项/非法/可答/无答案/注入/越权 |
| 兼容入口 | `projects/teaching-agent/golden_set.jsonl` | 指向 datasets 的软链接，避免旧脚本失效 |
| 评测门禁 | [m08_eval.py](../projects/teaching-agent/m08_eval.py) | 6 项指标对照门槛，确定性断言 |
| 意图/RAG 模型对比 | [m11_model_bench.py](../projects/teaching-agent/m11_model_bench.py) | 准确率/漂移/重试/延迟 + 引用/拒答 |
| 医疗评审体检 | [bench_models.py](../code/07-frameworks/medical-education/bench_models.py) | JSON 合规/指令边界/速度（需真实后端） |
| 安全测试套件 | [m07_security.py](../projects/teaching-agent/m07_security.py) | 12 项对抗用例 |

## 统一入口

```bash
python evals/benchmarks/run.py --list                  # 看有哪些 benchmark
python evals/benchmarks/run.py --bench intent --mock   # 离线：mock 基线
python evals/benchmarks/run.py --bench all             # 缺少真实后端时自动 skipped
```

报告写到 `evals/reports/`：每条记录命令、环境快照（不含密钥）、耗时、退出码、输出尾部。
**`skipped` 不等于通过**——它表示缺少真实后端、没有产生数据。

## 约定

- **业务规则 / 权限 / 数据一致性用确定性断言**；表达质量才用 LLM-as-Judge。
- 每条用例一个 JSON：`{id, category, input/draft, user, expect_*}`。
- 线上 bad case 持续回流进 Golden Set，形成回归闭环。
- 目标 ≥100 条（源文档 §12）；扩展方法见 [项目 README 第六节](../projects/teaching-agent/README.md)。
- **同一份评测数据只维护一处**（本目录）；项目内用软链接或引用，不复制。
- 指标必须带样本数与数据来源；未实际运行的数据标「未测量」，不得用估算冒充实测。
