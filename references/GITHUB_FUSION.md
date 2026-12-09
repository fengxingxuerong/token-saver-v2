# GitHub 融合来源与边界（2026-12-07 核验）

> 只在需要解释「为什么这么设计 / 借鉴了谁 / 能否商用」时加载。
> 数据来自 GitHub API 与各仓库 README；star 为核验当日快照，会变化。
> 本技能**不复制第三方源码**，只复现方法思路；各项目许可独立有效。

## 一、采纳清单

| 项目 | License | Stars | 公开主张（README） | 本技能借鉴 | 本地实现 |
|------|---------|-------|--------------------|-----------|----------|
| [microsoft/LLMLingua](https://github.com/microsoft/LLMLingua) | MIT | 6,969 | 小模型筛除非关键 token，最高 20x；LongLLMLingua 用 1/4 token 使 RAG +21.4%；LLMLingua-2 快 3-6x | query-aware 打分、按预算取舍、保住可行动信息、预算表达式 | `fit.py` 的 `quality_score` + `--budget N\|+100\|*0.5` + `[anchors]` 存根 |
| [snchimata/tokenfold](https://github.com/snchimata/tokenfold) | Apache-2.0 | 636 | `fit(... target_tokens=500)` 硬上限；`require_met()` 未达标报错并附 receipt；Select 做 query-aware 排序 | 硬预算 + 回执 + 未达标可失败 | `fit.py --budget --strict --json-report` |
| [ojuschugh1/sqz](https://github.com/ojuschugh1/sqz) | Apache-2.0 | 680 | 工具输出注入前压缩 + 会话去重；3,003 次压缩省 178,442 token，均值 24.7%，最高 92%；确定性离线、可 byte-exact `expand` | 重复块改短引用、可逆恢复、锚点优先、引用 token 计价 | `ref_dedup.py pack/expand` + `ref_token_cost`；`fit.py` 锚点存根 |
| [yamadashy/repomix](https://github.com/yamadashy/repomix) | MIT | 29,668 | 仓库打包成单文件；逐文件/全仓 token 计数；`--compress` 用 tree-sitter 抽关键代码 | 打包格式 + 忽略规则 + 逐文件 token 账本 + 预算超限 fail-closed | `pack_repo.py`（ast/regex 代替 tree-sitter）+ `--strict` |
| [Aider-AI/aider](https://github.com/Aider-AI/aider) | Apache-2.0 | 50,381 | repo map 含类/函数签名；依赖图排序，只送与当前对话最相关且能塞进 `--map-tokens` 的部分（默认 1k） | 符号地图 + 预算排序 + 按需展开 | `repo_map.py` |
| [usewhale/Whale](https://github.com/usewhale/Whale) | MIT | 933 | DeepSeek 原生 coding agent，宣称 ~98% prompt cache 命中 | 稳定前缀 / 动态后缀拆分，命中率优先 | `cache_plan.py` |
| [openai/tiktoken](https://github.com/openai/tiktoken) | MIT | 19,792 | 快速 BPE tokenizer | 真实 token 计数，缺依赖时回退近似 | `tokencore.count_tokens` |

## 二、只借鉴概念 / 未实现

| 项目 | License | 主张 | 状态 |
|------|---------|------|------|
| [marv1nnnnn/llm-min.txt](https://github.com/marv1nnnnn/llm-min.txt) | MIT | SKF 结构化格式，技术文档降 90-95% | 已实现 `minify_docs.py`：标题→D/G 定义、条目→`{}`、锚点→GLOSS + `[DECODE]` 解码指南；非 SKF 全格式 |
| [wilpel/caveman-compression](https://github.com/wilpel/caveman-compression) | 未声明 | NLP 离线 15-30%，LLM 40-58%；「去语法保事实」 | 无明确许可，不取代码；输出铁律与 v1 一致，非新增 |
| [stanfordnlp/dspy](https://github.com/stanfordnlp/dspy) | MIT | 编程而非提示，自动优化指令 | 已实现 `prompt_tune.py` 的**静态**版：评估集 expect/forbid + token 成本打分；不调用 LLM，不是真实 DSPy 优化 |

## 三、为什么这样融合

1. **互补而非重复**：LLMLingua/tokenfold 管「选什么」，sqz 管「别重复」，repomix/aider 管「仓库怎么送」，Whale 管「重复请求怎么便宜」，tiktoken 管「怎么证明省了」。
2. **全部可离线**：不引入模型下载、向量库、tree-sitter 编译；Python 标准库即可跑，tiktoken 为可选增强。
3. **可验证**：每次输出 `[receipt]`（或 `--json-report`），标 real/approx，预算是否达标显式给出；不报无法复现的百分比。
4. **可组合**：`pack_repo.py --symbols` 内部调用 `repo_map` 的抽取函数；`fit.py` 可再吃 `pack_repo.py` 的输出做二次预算压缩。

## 四、源码级核验（2026-12-07 补充）

上一轮只看 README，本轮通过 GitHub API 拉取关键源码片段核对：

| 项目 | 源文件 | 核实到的事实 | 本地修正 |
|------|--------|--------------|----------|
| LLMLingua | `llmlingua/prompt_compressor.py` | `import tiktoken`；`apply_context_budget()` 支持 `+100` / `*1.5` 表达式 | `fit.py --budget` 增加 `+N` / `*F` / `/F` 解析 |
| repomix | `src/core/metrics/TokenCounter.ts`、`src/cli/cliTokenBudget.ts` | 用 `gpt-tokenizer` 计数；超预算时 `validateTokenBudget()` 抛错并提示 `--compress` / `--include` / 提高预算 | `pack_repo.py` 增加 `--strict` 失败与修复提示 |
| sqz | `sqz_engine/src/cache_manager.rs`、`examples/cache_dedup.rs` | `CacheResult::Dedup { inline_ref, token_cost }`；命中时输出 inline ref + token 成本 | `ref_dedup.py` receipt 增加 `ref_token_cost` |

## 五、缓存供应商档案（2026-12-07 快照）

> **轮次标注**：下方「实测附注」是 v2.0→v2.2 的历史实验（2026-12-07 05:54–07:19），其中的模型名与用例数属于当时轮次，
> 与当前 `evidence/` 不一定一致。最终口径以 `evidence/ab_results.json` + `REPORT.md` 为准；历史条目保留是为了呈现反例与迭代过程。

`cache_plan.py --provider P` 可切换；`--discount` / `--write-mult` 覆盖档案值。

| provider | 命中折扣 | 写入倍率 | TTL | 依据 |
|---|---:|---:|---|---|
| generic | 0.10 | 1.25 | 5m | 经验默认，非报价 |
| anthropic | 0.10 | 1.25（1h 为 2.0） | 5m / 1h | Anthropic 官方：5m 写 1.25x、1h 写 2x、命中 0.1x；需 100% 相同前缀（Fable/Mythos 5.1 命中 0.025x 例外） |
| openai | 0.10 | 1.00 | 30m | OpenAI 官方 GPT-6 页：命中最高 90% 折扣、30 分钟内复用；无独立写入溢价 |
| deepseek-flash | 0.02 | 1.00 | auto | DeepSeek 官方价目：闲时命中 $0.003 / 未命中 $0.15 每百万 token |
| deepseek-pro | 0.0333 | 1.00 | auto | DeepSeek 官方价目：闲时命中 $0.022 / 未命中 $0.66 每百万 token |

DeepSeek 自动磁盘缓存，仅从第 0 token 起完全相同的前缀才命中；64 token 为一个存储单元；未使用条目数小时至数天后清除；存储免费。

来源：[Anthropic 提示缓存](https://platform.claude.com/docs/zh-CN/build-with-claude/prompt-caching)、[OpenAI](https://openai.com/zh-Hant/index/better-prompt-caching-for-gpt-6)、[DeepSeek 定价](https://api-docs.deepseek.com/quick_start/pricing/) 与 [缓存公告](https://api-docs.deepseek.com/news/news0802/)。

实测附注（2026-12-07，真实调用，不写入任何 key）：

- **缓存**：某 DeepSeek 系中转网关上，同一前缀第 1 次返回 `created_cache_tokens=256`，第 2/3 次返回 `cached_tokens=256`，自动前缀缓存确实生效；另某网关相同 prompt 两次均为 `cached_tokens=0`，说明不能假设所有供应商/网关都命中。
- **跨模型 A/B**：4 个模型 × 三臂（原始 / `fit --budget *0.35` / `minify_docs`），隐藏事实全部答对。prompt token 普遍降 57-63%。
- **成本反例**：某推理模型上 `minify_docs` 的 prompt 从 642→315，但 reasoning token 从 97 涨到 380，总费用反而从 $8.36e-6 涨到 $2.99e-5。**省输入 token ≠ 省总成本**，推理模型要把 reasoning 计入账本。
- **计数口径**：本地 `approx` 对中文重复文本高估（1536 vs API 615），对外报数用 API `usage`。
- **提示词筛选**：`prompt_tune.py` 静态判定 best=`tight`；真实 LLM 三例准确率为 tight 3/3、verbose 2/3，方向一致但需注意静态评分不等于真实准确率。
- **推理预算**：推理模型 `max_tokens=64` 时 `content` 可能为空（额度耗在 reasoning），调到 512 后正常；不是缓存或压缩故障。
- **v2.1 修正**：新增 `cost_report.py`，直接吃两次真实 API usage，输出 prompt / completion / reasoning / total / cost 的差值与「省钱/更贵/省 token/数据不足」判定；优先按供应商 cost 判定，无 cost 时按 total token 并显式标注非成本判定。普通 receipt 的 `scope` 字段标为 `prompt-only`。
- **v2.1 新一轮复测（换题 calc_tax）**：4 模型 × 3 臂 12/12 事实答对；`cost_report` 8/8 判定与账单一致（0 mismatch）。两个模型上 `fit` 分别省 61.8% / 41%，`minify` 省 16%——上一轮 `minify` 更贵是 reasoning 暴涨的条件性反例，不是必然。
- **v2.2 自动化与证据包**：新增 `session_trim.py`（只读启动文件瘦身，对标 claude-token-optimizer）与 `tests/llm_ab_regression.py`（跨模型 A/B 自动回归，输出 `evidence/ab_results.json` + `evidence/REPORT.md`，运行时读 key、报告不落 key）。一次完整回归：2 用例 × 4 模型 × 3 臂 = 24/24 事实答对，prompt token 节省中位数 58.4%。
- **v2.3 扩样本与限流口径修正**：`CASES` 从 2 扩到 12（新增 deploy / auth / db / neg / multihop / code / timeorder / domains / conditional / callback），默认跑全部；4 模型共 144 次真实调用。首轮出现 57 条 HTTP 429，旧口径把 API 失败误计为「答错」——现改为 `correct=null` 单列 API 失败，`call_api` 对 429 退避重试（3s / 6s），汇总拆成 prompt / total / cost 三口径，`cost=null` 的网关只判 total token。新增 `evidence/provenance.json` 记录 GitHub REST API 的 star/license 快照。限流诊断结论：网关级 TPM 限流换 key 无效，须换网关或降并发。早期 144 条里某一模型臂有效（35/36 成功、35/35 答对）：`fit` 11/11 按 cost 省钱，`minify` 9/12 **更贵**——原因不是 reasoning 暴涨，而是 SKF 的 GLOSS / `[DECODE]` 开销让 prompt 反超 `fit`（247–278 vs 207–237）。旧 2 用例样本里 minify 省钱属幸存者偏差。
- **v2.4 四模型干净回归（2026-12-08 11:12）**：换池后 12 用例 × 4 模型 × 3 臂 = 144 条，139 条 API 成功、138 条答对（99.3%），仅 5 条网络错误（2×429、3×timeout）；prompt 节省中位 64.1%、total 55.4%；按供应商 cost 判定 90 条中省钱 86 / 更贵 4。反例集中在推理模型，reasoning token 上涨 120–197 拉高总成本——印证「省 input token ≠ 省总成本」。最终数字以 `evidence/REPORT.md` 为准。
- **v2.5 全方面测试优化（2026-12-08 11:45）**：单测 26→57，覆盖全部 17 个脚本（此前 5 个无测试：estimate_tokens/compress_code/index_docs/prune_check/selfcheck），新增边界组（空输入/退化预算/畸形 usage/隐藏文件/事实保留）。新增 `stats_gate.py`：配对符号检验 + bootstrap 中位 CI（stdlib only，种子固定可复现）；真实证据上 fit 44/44、minify 46/46 配对全正，p≈1e-13，95% CI 分别 [507,514]、[472,480.5]。新增 `tests/gate.py` 一键 6 门：单测/SKILL 预算/脚本覆盖/事实保留/证据无 key/统计显著，当前 6/6 PASS。修 selfcheck.py 文件句柄泄漏；SKILL.md 压到 972 approx token。统计报告见 `evidence/STATS.md` + `stats.json`。

## 六、诚实边界

- 本技能**不是** LLMLingua 的 ML 压缩实现，压缩率不可与论文/仓库的 20x、90-95% 直接比较。
- sqz 的 byte-exact 依赖其专用格式；本技能 `ref_dedup.py` 只保证自身 `pack/expand` 往返一致。
- `cache_plan.py` 的档案是 2026-12-07 公开口径快照，**不是报价**；价格、TTL、模型例外都会变，使用前核对当前价目。实际命中还要求前缀逐字一致且未超 TTL。
- `prompt_tune.py` 只做静态关键词筛选，不调用模型、不测量真实任务准确率；`minify_docs.py` 为有损结构化，不可用于需逐字保留的 payload/授权文本。v2.3 的 12 用例显示其成本在 9 例上反超 `fit`，报「省 token」应优先用 `fit`，`minify` 仅在确认格式开销可接受时使用。
- 各脚本 receipt 只统计 prompt token 节省；推理模型的 reasoning token 可能反向拉高总成本，对外报「省钱」必须同时给 completion/reasoning 用量或供应商 `cost` 字段。
- 省 token 不得改变事实、数字、命令、payload、授权范围；安全/诚实优先。
- 外部仓库 star/license 的 2026-12-07 GitHub REST API 复核快照见 `evidence/provenance.json`（原样记录，star 会漂移）；供应商缓存档案本轮未逐项复核，在该文件中标为 `not_rechecked_this_run`。
