---
name: token-saver-v2
description: "省token v2：5机制+4级强度+GitHub融合(LLMLingua/sqz/repomix/aider/tokenfold/Whale)。触发:省token/token-saver/精简输出/压缩回复/别啰嗦/极限省token/预算压缩/仓库打包/缓存优化。"
agent_created: true
---

# Token Saver v2

输入压缩+输出+脚本化+剪枝+缓存；离线、零重依赖、带 receipt。退出：正常/详细点。

## 四级
轻=删寒暄/中=铁律全开/强=+脚本+预算+量化/极限=+符号图+去重+缓存前缀。

## 命令（先 cd 到本文件所在目录）
| 场景 | 命令 |
|---|---|
| 预算压缩 | `python scripts/fit.py <文本\|文件> --budget N\|+100\|*0.5 --query Q [--strict]` |
| 可逆去重 | `ref_dedup.py pack/expand <文件>`（仅多行重复；单段中文反增） |
| 仓库打包 | `python scripts/pack_repo.py <目录> --budget 12000 [--query Q] [--symbols] [--strict]` |
| 符号图 | `python scripts/repo_map.py <目录> --budget 1200 --query Q` |
| 缓存规划 | `python scripts/cache_plan.py <p1> <p2> [--provider anthropic\|openai\|deepseek-*]` |
| 提示词筛选 | `python scripts/prompt_tune.py --variants v.json --evals e.jsonl [--strict]` |
| 文档结构化 | ⚠ `python scripts/minify_docs.py <文件> --budget N [--query Q]`（成本仅 −7.2%，过半配对更贵；限结构化文档） |
| 真实成本核算 | `python scripts/cost_report.py <before.json> <after.json> [--json-report]` |
| 启动瘦身 | `python scripts/session_trim.py <目录> --budget 1200`（只读） |
| 自动回归 | `python tests/llm_ab_regression.py --api-file <端点JSON> --out evidence`（格式见 README；`--output-arm` 测输出） |
| 统计/质检 | `python scripts/stats_gate.py evidence/ab_results.json`；`python tests/gate.py`（10 门） |
| 计数/文本/代码 | `estimate_tokens.py` `compress_text.py` `compress_code.py` |
| 索引/剪枝/体积 | `index_docs.py` `prune_check.py --keep a,b` `selfcheck.py` |
| 启动审计 | `context_audit.py --budget N`（只读，查谁在吃 token） |
| 自动管理 | `install_hooks.py`（装/卸 hook，非触发式；详见 README） |

## 输出铁律
结论先行；结构化>段落；删寒暄；符号(✓✗→↑↓)；无水印；代码最小；长文先概览；压缩后回 receipt（tokens→/省%）。

## 硬边界
不复制第三方源码；不做 ML 压缩；receipt 仅算 prompt；报「省钱」须用 cost_report+API usage(含reasoning)；缓存倍率非报价；删减不得改事实/数字/命令/payload/授权。
**散文无锚点，缺 --query 会整段丢**，压中文必给 query。
按需读 references/：techniques(技巧)、GITHUB_FUSION(来源/边界)。
