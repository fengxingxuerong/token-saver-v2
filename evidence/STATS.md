# token-saver A/B 统计门禁

生成时间：2026-12-08T17:04:05
方法：exact two-sided sign test on paired deltas; bootstrap median CI (stdlib only)

## 配对符号检验（original vs arm，prompt token）

| 臂 | 配对数 | 正/负/平 | 均值节省 | 中位节省 | 95% CI(中位) | p(双尾) | 显著 |
|---|---:|---|---:|---:|---|---:|---|
| fit | 79 | 79/0/0 | 1136.7 | 380.0 | [368.0, 1301.0] | 3.308722450212111e-24 | ✓ |
| minify | 73 | 73/0/0 | 1082.9 | 364.0 | [360.0, 1248.0] | 2.117582368135751e-22 | ✓ |

## 成本判定分布

- fit: 更贵=11, 省钱=68
- minify: 更贵=20, 省钱=53

## reasoning 反例（判定「更贵」）

| 用例 | 模型 | 臂 | reasoning Δ | prompt | cost |
|---|---|---|---:|---:|---:|
| code | AMD/Qwen3.8-Flash-Next | minify | 113 | 290 | 3.9890070000000004e-05 |
| deploy | AMD/Qwen3.8-Flash-Next | minify | 89 | 288 | 3.4683650000000005e-05 |
| r_aider | AMD/DeepSeek-V4.1-Flash | fit | 0 | 1550 | 0.00043568 |
| r_aider | AMD/DeepSeek-V4.1-Flash | minify | 0 | 1552 | 0.00043624 |
| r_code | AMD/DeepSeek-V4-Flash | fit | 0 | 806 | 0.00011424 |
| r_code | AMD/DeepSeek-V4-Flash | minify | 0 | 852 | 0.00012068 |
| r_code | AMD/DeepSeek-V4.1-Flash | fit | 0 | 806 | 0.00022848 |
| r_code | AMD/DeepSeek-V4.1-Flash | minify | 0 | 852 | 0.00024136 |
| r_code | AMD/Hy4-flash | fit | -13 | 805 | 0.00014854 |
| r_code | AMD/Hy4-flash | minify | -43 | 858 | 0.00014756 |
| r_llmlingua | AMD/DeepSeek-V4.1-Flash | minify | 0 | 1521 | 0.00042756 |
| r_mcp | AMD/DeepSeek-V4-Flash | fit | 0 | 751 | 0.00010626 |
| r_mcp | AMD/DeepSeek-V4-Flash | minify | 0 | 769 | 0.00010878 |
| r_mcp | AMD/DeepSeek-V4.1-Flash | minify | 0 | 769 | 0.00021756 |
| r_sqz | AMD/DeepSeek-V4.1-Flash | minify | 0 | 1368 | 0.00038584 |
| r_tokenfold | AMD/DeepSeek-V4-Flash | fit | 0 | 1455 | 0.00020538 |
| r_tokenfold | AMD/DeepSeek-V4-Flash | minify | 0 | 1498 | 0.0002114 |
| r_tokenfold | AMD/DeepSeek-V4.1-Flash | fit | 0 | 1455 | 0.00041076 |
| r_tokenfold | AMD/DeepSeek-V4.1-Flash | minify | 0 | 1498 | 0.0004228 |
| r_tokenfold | AMD/Hy4-flash | fit | -11 | 1417 | 0.0002205 |
| r_tokenfold | AMD/Hy4-flash | minify | 47 | 1477 | 0.00024514 |
| r_vercel | AMD/DeepSeek-V4-Flash | fit | 0 | 816 | 0.00011508 |
| r_vercel | AMD/DeepSeek-V4-Flash | minify | 0 | 872 | 0.00012292 |
| r_vercel | AMD/DeepSeek-V4.1-Flash | fit | 0 | 816 | 0.00023016 |
| r_vercel | AMD/DeepSeek-V4.1-Flash | minify | 0 | 872 | 0.00024584 |
| r_vercel | AMD/Hy4-flash | fit | -17 | 818 | 0.00014224 |
| r_vercel | AMD/Hy4-flash | minify | -6 | 873 | 0.00015302 |
| r_whale | AMD/DeepSeek-V4.1-Flash | minify | 0 | 1620 | 0.00045584 |
| r_whale | AMD/Hy4-flash | minify | 26 | 1596 | 0.00026852 |
| refund | AMD/Qwen3.8-Flash-Next | minify | 139 | 313 | 3.8900000000000004e-05 |
| tax | AMD/Qwen3.8-Flash-Next | minify | 125 | 313 | 3.9119990000000004e-05 |

## 边界

- 符号检验只判「方向是否一致」，不量化幅度；幅度看均值/CI。
- CI 为 prompt token 中位节省，不等于成本节省；成本以供应商 cost 字段为准。
- API 失败（correct=null）的配对不计入。
- 显著性阈值 p<0.05；样本小（n<8）时 p 难以显著，勿过度解读。
