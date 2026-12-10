# token-saver v2 同类项目对比（2026-12-08 重测，可复验）

> **旧版证据包（64.1% prompt 节省 / 86 条省钱）已作废**，原因见文末「旧数字为何作废」。
> 本文所有 token / 成本数字来自 `evidence/ab_results.json`（400 行，20 用例 × 4 模型 × 5 臂）。

## 一、本技能自己测了吗

测了，四层，全部可复现：

| 层 | 命令 | 结果 |
|---|---|---|
| 单元/边界 | `python tests/test_all.py` | 57 tests OK |
| 一键门禁 | `python tests/gate.py` | 10/10 PASS（单测/SKILL预算/脚本覆盖/事实保留/证据无key/统计显著/query无泄漏/散文召回/代码可解析/符号不裂词） |
| 真实 API A/B | `python tests/llm_ab_regression.py --api-file <清单> --out evidence --output-arm` | 400 行，392 成功、387 答对（98.7%） |
| 统计显著性 | `python scripts/stats_gate.py evidence/ab_results.json` | fit 79 对、minify 73 对，p≈1e-22 |

关键：A/B 用真实 API usage（prompt/reasoning/cost），不是本地 approx 自证；key 运行时读、报告不落盘。

## 二、真实文档 vs 合成语料（本次最重要的发现）

同一套压缩器在两类语料上表现差很多，**不能互相外推**：

| 语料 | 臂 | prompt | completion | reasoning | 成本 | 正确 | 省钱占比 |
|---|---|---:|---:|---:|---:|---:|---:|
| 合成 12 例 | original | 基准 | 3450 | 2525 | 基准 | 47/47 | — |
| | fit | −58.9% | 3142 | 2338 | **−48.6%** | 48/48 | 47/47 = 100% |
| | minify | −61.4% | 4854 | 3029 | −50.6% | 43/43 | 39/43 = 91% |
| 真实文档 8 例 | original | 基准 | 1900 | 1530 | 基准 | 32/32 | — |
| | fit | −66.1% | 1673 | 1317 | **−34.6%** | 32/32 | 21/32 = 66% |
| | minify | −65.4% | 1928 | 1502 | −7.2% | 30/30 | 14/30 = 47% |

三条结论：

1. **合成语料把收益夸大了约 14 个百分点**（成本 −48.6% vs −34.6%），并且完全掩盖了「真实文档上 34% 的配对反而更贵」这一事实（合成语料 100% 省钱）。
2. **`minify_docs` 在真实文档上几乎不省钱**：成本 −7.2%，53% 的配对反而更贵。准确率已修复到 30/30（见下），但成本效益依然最差。
3. **prompt 节省 ≠ 成本节省**。fit 的 prompt 省 66%，成本只省 35%，因为 completion/reasoning 几乎不随输入变短。

### minify_docs 的 `[:12]` 硬上限（已修）

旧实现每个 section blind 取前 12 条，与预算无关。`r_code` 用例里 `实测 53.3%` 位于 18 条 section 的第 12 条、以及 21 条 section 的第 13 条，正好被切掉，模型只能编出 37.9% 或返回空——真实文档准确率因此只有 26/30。

修法：保留上限（防止单 section 吃光预算），改为按 query 相关性 + 锚点排序后再取（新增 `rank_items()`）。

| | 修前 | 修后 |
|---|---:|---:|
| `r_code` 真实 API 正确 | 0/4 | **4/4** |
| 真实文档 minify 准确率 | 26/30 = 87% | **30/30 = 100%** |
| 合成 12 例 | 48/48 | 43/43（5 次 API 失败，非答错） |

## 三、输出压缩（首次测量）

此前三个臂只改输入、问题文本完全相同，输出压缩**从未被测量**。本次新增 `open`（开放式提问）与 `terse`（加风格指令）两臂，共享 context 与问题，差值隔离风格指令：

| 语料 | completion（open→terse） | 成本（open→terse） | 正确 |
|---|---:|---:|---|
| 真实文档 | 3985 → 1680 = **−57.8%** | −21.3% | 32/32 → 32/32 |
| 合成 | 5432 → 3942 = −27.4% | −19.6% | 46/48 → 45/48 |

**输出风格指令是成本效益最高的杠杆**：真实文档上 completion 砍掉近六成、准确率零损失。

注意：原用例问题全部带「只回答 X」约束，回复本来就只有 3 token，风格指令在这种问题上只会多花 22 个 prompt token 而省不下任何输出。必须用开放式基线臂才量得出。

## 四、仓库打包：本技能 vs repomix（2026-12-08 真实语料实测）

语料：本技能自身 23 个文件（真实 Python + Markdown），原始拼接 49,185 cl100k token。
环境：repomix 1.19.0（`npx repomix --compress`）、Python 3.12 + tiktoken cl100k_base。
口径：压缩率与标识符保留率同时看——只比压缩率会得出错误结论。

| 方案 | cl100k token | 相对原始 | 标识符保留 |
|---|---:|---:|---:|
| 原始拼接 | 49,185 | — | 127/127 |
| repomix 默认（不压缩） | 49,938 | +1.5% | — |
| **repomix `--compress`** | **26,897** | **−45.3%** | **126/127 = 99.2%** |
| pack_repo 默认（8000 单文件上限） | 41,224 | −16.2% | 123/127 = 96.9% |
| pack_repo 放开单文件上限 | 49,668 | +1.0% | 127/127 = 100% |
| pack_repo + fit | 20,509 | −58.3% | 91/127 = **71.7%** |
| pack_repo `--symbols` | 1,884 | −96.2% | 94/127 = 74.0% |
| repo_map（符号图） | 1,454 | −97.0% | 98/127 = 77.2% |

**结论：全内容打包这一项 repomix 明确更强，本技能不构成竞争。**

- repomix `--compress` 用 tree-sitter 抽代码签名、文档保持完整，−45.3% 且保留 99.2%。
- `pack_repo` 用 ast/regex，默认配置下把 `llm_ab_regression.py`（7,763 token）截断，丢 4 个标识符；放开 `max_file_tokens` 后保留 100% 但压缩率变成 +1.0%（框架开销抵消）。
- `pack_repo + fit` 压缩率最高（−58.3%）但**丢掉 28% 标识符**——`fit` 无 query 时按分数丢整块，不能当打包方案用。
- `repo_map` / `pack_repo --symbols` 是 1–2k token 的**符号索引**（对标 aider 的 repo map），与 repomix 的全内容打包不是同一类，保留率低是设计使然，不应直接横比。

要追平需要 tree-sitter（与「零重依赖」冲突），或把 `pack_repo` 的签名抽取从 ast/regex 升级到能丢函数体的程度。

## 五、公开主张 vs 本技能（非同条件，仅作定位参考）

| 项目 | star | 公开主张（README） | 本地是否复现 | 与本技能关系 |
|---|---:|---|---|---|
| microsoft/LLMLingua | 7k | 最高 20x；LongLLMLingua RAG +21.4% | ❌ 无 torch/transformers | 方法级借鉴 query-aware，非 ML 实现 |
| yamadashy/repomix | 30k | tree-sitter `--compress` 抽关键代码 | ✅ **已真实语料实测 −45.3% / 保留 99.2%** | 本技能 pack_repo 明确落后，见第四节 |
| Aider-AI/aider | 50k | repo map 默认 1k map tokens | ❌ 重依赖 | 借鉴符号图思路 |
| stanfordnlp/dspy | 39k | 自动优化指令 | ❌ | prompt_tune 仅静态筛选，非真实 DSPy |
| openai/tiktoken | 20k | BPE tokenizer | ❌ 本机未装 | 缺依赖时回退近似（中文高估约 2.4–2.5x） |
| usewhale/Whale | 934 | ~98% prompt cache 命中 | ❌ | 借鉴稳定前缀拆分 |
| ojuschugh1/sqz | 681 | 均值 24.7%，最高 92% | ❌ 需 cargo/Rust | 借鉴可逆去重 |
| snchimata/tokenfold | 665 | 硬预算 + `require_met()` 回执 | ❌ | 已实现 `--budget --strict --json-report` |

star 为 2026-12-08 经 shields.io 重新拉取的快照。

**不可比声明**：上表公开数字大多在论文/专用 benchmark 上取得（长文档、RAG、工具输出）。本技能 A/B 是 20 个短任务，60.7% 的 prompt 节省不能与「20x」「90-95%」直接比较——口径不同、语料不同、判定方式不同。

## 六、差距与下一步（按 ROI）

1. **`minify_docs` 在真实文档上成本效益最差**：成本仅 −7.2%，53% 的配对反而更贵（准确率已修到 100%）。建议默认不推荐，或在 SKILL.md 标注「仅适用高度结构化文档」。
2. **pack_repo 在全内容打包上落后 repomix 29 个百分点**（−16.2% vs −45.3%，真实语料实测）：需 tree-sitter 或能丢函数体的签名抽取，与「零重依赖」冲突。
3. **sqz 的 verifier confidence 机制**：ref_dedup 只保证往返一致，无内容保真打分。
4. **本技能独有、同类大多没有**：真实 API usage 成本账本、跨模型 A/B + 符号检验、一键 10 门质检、外部来源 provenance。

## 七、旧数字为何作废

旧证据包（2026-12-08T11:12 生成，144 行）存在三个缺陷，数字不可引用：

1. **基线 90.6% 是同一句话重复 14 遍**。测试 context 由 `GEN_FILLER * N` 拼成，12 个用例合计 13931 字符中 12628 字符是重复填充。真实语料重复行占比仅 8.2%。压缩「删掉人造填充」的难度远低于压缩真实文档。
2. **11/12 的 query 直接泄漏了期望答案**。query 喂给 query-aware 打分器，等于把答案抄在考卷上；G4 事实保留门禁用的就是同一套用例，因此也无法发现丢事实。
3. **`_median_saving` 用 `base[0]` 当全部模型的基线**（`llm_ab_regression.py`），prompt token 各模型不同。按 `(case, model)` 正确配对后，旧数据的真实值是 65.0% / 59.9%，而非公布的 64.1% / 55.4%。

修法：填充改为 12 段互不相同的真实感段落（重复行占比降至 9.8%）；query 全部重写并新增 `leaked_cases()` + G7 门禁防回归；`_median_saving` 改为按 `(case, model)` 配对。

另有两个测量缺陷在本次一并修掉：正确性原先在**截断 120 字后**的答案上判定（啰嗦臂的事实若在 120 字外会被误判为错）；`expect` 逐字匹配无法接受 `1k` / `1000` 这类等价形态，已加 `expect_alt`。

## 八、复现命令汇总

```
python tests/gate.py
python tests/llm_ab_regression.py --api-file <你的端点配置.json> --out evidence --models 4 --sleep 0.4 --output-arm
python scripts/stats_gate.py evidence/ab_results.json --out evidence
# repomix 对比（仓库外安装，避免污染本仓库）：
#   mkdir /tmp/repomix-probe && cd /tmp/repomix-probe && npm i repomix
#   npx repomix <corpus> --output out.txt --compress --style plain
```

边界：所有数字绑定上述环境/语料/模型；换语料、换 tokenizer、换模型后需重跑，不可外推。单批超过约 80 次调用会撞后台时限，harness 每个用例结束会写 `checkpoint.json` 以免被杀时全丢。
