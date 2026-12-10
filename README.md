# Token Saver v2 — 使用说明

离线、零重依赖的省 token 工具箱：输入压缩 + 输出压缩 + 脚本化 + 剪枝 + 缓存规划。  
带真实 API usage 账本与可复验证据包。

**许可：默认 MIT 开源，可免费使用 / 修改 / 商用 / 分发（见 `LICENSE.txt`）。**
如需商业支持与定制，可另行洽谈双轨授权（见 `LICENSE-commercial.txt`，不影响 MIT 授权效力）。

---

## 1. 它是什么

它不是一个"万能省 token 插件"，而是一组可以被 AI 助手按需调用的工具：

- 压缩长文本、长文档，按预算保留关键事实（带 `--query` 时按你的问题定向保留）
- 中文文档没有空行也能切分：超长块会按标题 → 行 → 句号三级再切，不会退化成「全要或全不要」
- 给仓库打包、生成符号索引，控制送进模型的上下文体积
- 测量真实 token / 成本，对不同压缩方案做 A/B 对比
- 规划提示缓存前缀，估算缓存收益

AI 助手会读 `SKILL.md` 判断何时用哪个脚本，你不需要记住全部命令——直接说"帮我压缩这段、预算 2000 token"即可。

## 2. 安装

### 方式 A：一条命令（推荐）

解压后在该目录执行：

```bash
python install.py
```

它会自动选对技能目录（优先 `~/.workbuddy-ai/skills/`，没有则回退 `~/.workbuddy/skills/`），复制文件，
从**安装后的副本**跑一遍门禁——装坏了当场就知道；最后自动压一段示例并打印回执，你立刻能看到它省了多少：

```
试跑一次（把本说明压到 800 token）...
[receipt] tokens 4352->788 (real) | 省 81.9% | 预算 800 OK | kept=26 | dropped=47
```

| 参数 | 作用 |
|---|---|
| `--dry-run` | 只打印目标路径，不写任何文件 |
| `--target DIR` | 指定技能根目录 |
| `--hooks` | 同时注册自动 hooks（会改 `settings.json`，写前备份） |
| `--version` | 打印当前版本（读 `VERSION`） |
| `--uninstall` | 卸载：先摘 hooks，再删目录；目录里没有 `SKILL.md` 会拒绝执行 |

升级就是重跑 `python install.py`，它会打印 `upgrade 2.0.x -> 2.1.0` 再覆盖。

装好后**重开会话**即可用。下文用 `~/.workbuddy-ai/skills/token-saver-v2` 表示技能目录；
若你的技能装在 `~/.workbuddy/skills/`，把路径里的 `.workbuddy-ai` 换成 `.workbuddy` 即可。

### 方式 B：让 AI 安装

1. 解压本压缩包到一个固定目录（例如 `~/skills/token-saver-v2/`）。
2. 打开 WorkBuddy，对它说：
   > 把 `~/skills/token-saver-v2` 这个技能安装到用户技能目录。
3. AI 会把整个目录复制到技能目录，安装即完成。

### 方式 C：手动安装

把整个 `token-saver-v2` 目录复制到 `~/.workbuddy-ai/skills/` 下即可。  
Windows 路径为 `C:\Users\<用户名>\.workbuddy-ai\skills\`。

### 自动生效（无需主动触发，WorkBuddy 推荐）

skill 靠触发词加载，必须你说"省token"才生效。想要**装上就自动管住会话**，装一次 hooks：

```bash
python ~/.workbuddy-ai/skills/token-saver-v2/scripts/install_hooks.py
```

安装器会：
- 在 `~/.workbuddy-ai/settings.json` 里**追加**两个 hook，**保留你已有的其他 hook**（如 hindsight）；
- 写入前自动备份 settings.json；
- 幂等——重复安装不会产生重复条目。

装好后自动运行，不需要说任何触发词：

| 事件 | 脚本 | 自动做什么 |
|---|---|---|
| `UserPromptSubmit`（每次提交） | `hook_prompt_guard.py` | 只在检测到"再优化一下"这类模糊指令、超长 prompt、全量重读时给一句提醒；平时零注入 |
| `PreCompact`（上下文压缩前） | `hook_precompact.py` | 注入保留指导：事实/数字/命令/路径/payload/授权/待办逐字保留，只删填充和重复历史 |

卸载：`python .../install_hooks.py --uninstall`（只移除本技能的 hook，不碰其他）。
预览：`--dry-run`。

> 这些 hook 是纯本地 Python，不联网、不读你的 key、不改对话内容——只在 `additionalContext` 里注入几句指导。

### 启动上下文体检（先测量，再优化）

```bash
python ~/.workbuddy-ai/skills/token-saver-v2/scripts/context_audit.py --budget 20000
```

只读扫描当前产品的配置目录（`~/.workbuddy-ai/`，旧产品回退 `~/.workbuddy/`）：MCP 工具定义、skill 描述、指令文件（MEMORY.md / SOUL.md 等）、hook 数量，
按 token 降序给出"谁在吃上下文"的账单，并对比预算。

**隐私**：只统计名字和描述文本，不输出 env 值、API key、工具 schema 内容（有专门测试守着）。

这一步回答的是"该先压哪里"——实测里 MEMORY.md 和 MCP 工具定义常常是大头，压 skill 描述往往是浪费。

### 其他 AI 智能体

本产品的本质是 `SKILL.md`（给 AI 读的指令）+ `scripts/`（给 AI 调的脚本），不绑定特定平台：

| 智能体类型 | 用法 |
|---|---|
| Claude Code 等支持 skill 目录的 | 把整个目录放到对应 skills 路径（如 `~/.claude/skills/`），自动加载 |
| 能读文件 + 执行命令的通用 agent | 先让它读 `SKILL.md`，再按其中命令表调用脚本（命令中的路径写全，或先 `cd` 到技能目录） |
| 纯对话 API（无文件/命令执行） | 只能用到"输出铁律"文字规则，脚本和 hook 均不可用 |

脚本层是纯 Python 标准库，任何能跑 Python 3.8+ 的环境都能执行。

### 环境要求

- Python 3.8+（开发验证用 3.12），标准库即可运行。
- 可选：`pip install tiktoken` 启用精确计数；不装则用近似估算（中文可能高估约 2 倍）。
- **核心压缩脚本不联网、不需要任何 API key。**

## 3. 快速上手

| 你想要什么      | 直接对 AI 说                    | 对应命令                                       |
| ---------- | --------------------------- | ------------------------------------------ |
| 压缩长文本到指定预算 | "把这段压到 2000 token，重点保留退款规则" | `fit.py <文件> --budget 2000 --query "退款规则"` |
| 打包整个仓库     | "把这个仓库打包，预算 12000 token"    | `pack_repo.py <目录> --budget 12000`         |
| 生成仓库符号图    | "给我这个项目的符号索引"               | `repo_map.py <目录>`                         |
| 对比压缩前后真实成本 | "这两份 usage 哪个更省钱"           | `cost_report.py before.json after.json`    |
| 可逆去重       | "把重复的**多行工具输出**压成引用"      | `ref_dedup.py pack <文件>`（仅多行重复有效；中文单段连成一行时会膨胀约 100%，勿用） |
| 缓存规划       | "帮我规划缓存前缀"                  | `cache_plan.py <p1> <p2>`                  |
| 查谁在吃启动 token | "审计一下启动上下文"                  | `context_audit.py --budget 20000`          |
| 看累计省了多少    | "这个月省了多少 token"               | `ledger.py report --price 0.14`            |
| 检查能否省成本    | "跑一下质量门禁"                   | `python tests/gate.py`                     |

**压缩中文必须带 `--query`**。散文段落没有锚点，缺 query 时按分数丢块，实测召回 0/4；带 query 时 4/4。

### 效果怎么看

每次 `fit` / `minify_docs` / `pack_repo` 都会往 `~/.token-saver/ledger.jsonl` 追加一行**只含数字**的记录，
命令结束时会打印一行回执：

```
[receipt] tokens 4352->788 (real) | 省 81.9% | 预算 800 OK | kept=26 | dropped=47
```

想看累计效果就 `python scripts/ledger.py report --price 0.14`（单价填你自己模型的元/百万 token）：

```
[ledger] 累计 3 次压缩
  原始       12,709 tokens
  压缩后      3,150 tokens
  省下        9,559 tokens (75.2%)
  按 ¥0.14/M 估算 ≈ ¥0.0013
  按工具：fit 2 / minify 1
```

账本不记录被压缩的文本，只记次数与 token 数；`TOKEN_SAVER_NO_LOG=1` 可关闭记账，`ledger.py --reset` 清空。

## 4. 端点配置（仅 A/B 回归用，日常不需要）

`tests/llm_ab_regression.py` 用真实 API 做 A/B 测试。它从一个本地 JSON 读取端点，key 只在运行时读入内存，从不写入证据文件。

建一个 `endpoints.json`（**不要提交、不要分享这个文件**）：

```json
{
  "endpoints": [
    {
      "name": "provider-a/model-x",
      "base": "https://your-gateway.example/v1/chat/completions",
      "model": "model-x",
      "keys": ["sk-你的key"]
    }
  ]
}
```

字段说明：

- `base`：OpenAI 兼容的 chat/completions 完整地址
- `model`：请求体里的模型 ID
- `keys`：一个或多个 key（429 时轮换重试）
- `name`：证据里显示的名字，可省略（默认用 model）

运行方式二选一：

```bash
python tests/llm_ab_regression.py --api-file endpoints.json --out evidence
# 或先设置环境变量，之后不用每次传 --api-file
export TOKEN_SAVER_API_FILE=/绝对路径/endpoints.json
python tests/llm_ab_regression.py --out evidence --output-arm
```

安全提醒：端点配置含 API key，请放在项目目录外或加入 `.gitignore`。

## 5. 实际效果（诚实口径）

来自 `evidence/` 的真实 API 测量（400 行：20 用例 × 4 模型 × 5 臂）：

- API 成功 392/400，答对 387/392（98.7%）
- prompt 节省中位 60.8%，total 节省中位 59.2%，输出节省中位 47.9%
- 供应商 cost 判定（152 条）：省钱 121，更贵 31

**必须知道的三点：**

1. **prompt 省 ≠ 成本省**。真实文档上 prompt 省 66%，成本只省 34.6%，因为 completion/reasoning 不随输入变短。
2. **`minify_docs` 在真实文档上省成本仅 7.2%，过半配对更贵**，只在高度结构化文档上用。
3. **换语料/模型/网关要重跑**，数字不可外推。报"省钱"必须用 `cost_report.py` 吃真实 usage（含 reasoning 与 cost 字段）。
4. **上面这组数字产出于「保留代码缩进」修复之前**。当时的实测语料以散文与锚点文档为主，代码块占比很低；但对**代码密集**的语料，旧版有一小部分节省来自删掉缩进（实测全保留时报告 4.3% 节省，实际只是把代码压平），新版不再如此。代码类输入请用 `compress_code.py`，并自己重跑一次基线。

### 2026-12-10 独立复测（换了供应商与模型，带 cost 字段）

用 AMD Token Factory + `DeepSeek-V4-Flash` / `Qwen3.8-Flash-Next` 重跑，168 次真实调用：

| 组 | n | prompt 省 | 账单省 | 答对 | 更贵 |
|---|---|---|---|---|---|
| fit · 合成 | 22 | 59.5% | **55.5%** | 22/22 | 0 |
| fit · 真实文档 | 15 | 64.8% | **28.7%** | 15/15 | 5 |
| minify · 真实文档 | 16 | 64.8% | 23.4% | 16/16 | 6 |

主证据的「prompt 省 66%、成本只省 35%」在新供应商上复现为 64.8% / 28.7%。**准确率零损失**（真实文档 47/47）。

**新发现：提示缓存会反转结论。** 真实文档上「压完更贵」的 5 组是缓存造成的——原文 3902 token 命中 3584 缓存，单价降到全价 1/10；压缩产生的新文本首次必然未命中，按全价计费。所以一次性长文档压缩稳赚，**多轮复用的同一上下文不要压**。

完整数据与复现方法见 `evidence/AB_2026-12-10.md`。

完整证据与失败案例见 `evidence/COMPARISON.md`。

## 6. 质量自检

```bash
python tests/gate.py
```

10 个门禁：单测 / SKILL 预算 / 脚本覆盖 / 事实保留 / 证据无 key / 统计显著 / 无 query 泄漏 / 散文召回 / 代码可解析 / 符号不裂词。  
交付时状态：10/10 PASS（103 个单测）。

## 7. 目录结构

```
token-saver-v2/
├── SKILL.md              AI 助手读取的技能入口（控制在 1000 token 内）
├── README.md             本文件
├── LICENSE.txt           MIT 开源许可（默认）
├── LICENSE-commercial.txt 可选商业授权协议（双轨，不影响 MIT）
├── scripts/               22 个可执行脚本（18 核心 + 3 hook + 1 账本）
├── tests/                单测 + 门禁 + A/B 回归
├── evidence/             真实 API 证据包与统计报告
└── references/           技术来源与技巧库（按需加载）
```

## 8. 常见问题

**Q：证据里的 `AMD/模型名` 是什么意思？**  
A：这是历史测量时供应商的代号标签，属于证据原始数据，未做篡改。它与本产品的运行无任何绑定关系——本产品通过 `endpoints.json` 适配任意 OpenAI 兼容端点。

**Q：安装后 AI 没反应？**  
A：确认目录在 `~/.workbuddy-ai/skills/token-saver-v2/`，且 `SKILL.md` 完整。重新打开会话后再试。

**Q：能离线用吗？**  
A：核心压缩脚本全部离线。只有 A/B 回归会调用你配置的 API。

**Q：MIT 和商业授权是什么关系？**  
A：默认 MIT，永久免费、可商用、可分发，只要保留 LICENSE.txt 的版权声明。LICENSE-commercial.txt 是给需要"带支持的正式授权"的客户准备的可选文件，两者互不冲突。

**Q：我的 API key 会泄漏吗？**  
A：不会。端点配置只在本地读取，key 不写入证据包、不写入任何报告（门禁 G5 专门检查这一点）。请按你所在组织的安全规定保管配置文件。
