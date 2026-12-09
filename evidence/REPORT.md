# token-saver 自动回归证据包

生成时间：2026-12-08T16:55:46
模型：AMD/DeepSeek-V4.1-Flash, AMD/DeepSeek-V4-Flash, AMD/Hy4-flash, AMD/Qwen3.8-Flash-Next
用例：auth, callback, code, conditional, db, deploy, domains, multihop, neg, r_aider, r_code, r_llmlingua, r_mcp, r_sqz, r_tokenfold, r_vercel, r_whale, refund, tax, timeorder（20 个）× 5 臂
说明：key 在运行时读取，未写入本报告；prompt / total / cost 三种口径分开统计，不可相加。

## 汇总

- API 成功：392/400；失败：8（HTTP Error 429: Too Many Requests×2, The read operation timed out×6）
- 成功调用中答对：387/392（98.7%）
- prompt 节省中位数：60.8%
- total 节省中位数：59.2%
- 输出（completion）节省中位数：47.9%（terse 臂 vs open 臂，按模型配对）
- 供应商 cost 判定（152 条）：更贵=31, 省钱=121
- 无 cost 判定（0 条，仅按 total token，不宣称省钱）：-

## 明细

| 用例 | 模型 | 方式 | prompt | reasoning | total | cost | 答对 | 判定 | 依据 |
|---|---|---|---:|---:|---:|---:|---|---|---|
| auth | AMD/DeepSeek-V4-Flash | fit | 245 | 0 | 253 | 3.654e-05 | ✓ | 省钱 | provider cost |
| auth | AMD/DeepSeek-V4-Flash | minify | 237 | 0 | 245 | 3.542e-05 | ✓ | 省钱 | provider cost |
| auth | AMD/DeepSeek-V4-Flash | open | 594 | 0 | 734 | 8.72368e-05 | ✓ | - | - |
| auth | AMD/DeepSeek-V4-Flash | original | 599 | 0 | 607 | 8.61e-05 | ✓ | - | - |
| auth | AMD/DeepSeek-V4-Flash | terse | 616 | 0 | 633 | 5.58768e-05 | ✓ | - | - |
| auth | AMD/DeepSeek-V4.1-Flash | fit | 245 | 0 | 254 | 7.364e-05 | ✓ | 省钱 | provider cost |
| auth | AMD/DeepSeek-V4.1-Flash | minify | 237 | 0 | 246 | 7.14e-05 | ✓ | 省钱 | provider cost |
| auth | AMD/DeepSeek-V4.1-Flash | open | 594 | 0 | 629 | 0.0001156736 | ✓ | - | - |
| auth | AMD/DeepSeek-V4.1-Flash | original | 599 | 0 | 608 | 0.0001025136 | ✓ | - | - |
| auth | AMD/DeepSeek-V4.1-Flash | terse | 616 | 0 | 626 | 0.0001078336 | ✓ | - | - |
| auth | AMD/Hy4-flash | fit | 260 | 141 | 410 | 7.84e-05 | ✓ | 省钱 | provider cost |
| auth | AMD/Hy4-flash | minify | 250 | 161 | 420 | 8.26e-05 | ✓ | 省钱 | provider cost |
| auth | AMD/Hy4-flash | open | 597 | 143 | 771 | 5.32728e-05 | ✓ | - | - |
| auth | AMD/Hy4-flash | original | 602 | 156 | 767 | 0.00013048 | ✓ | - | - |
| auth | AMD/Hy4-flash | terse | 618 | 216 | 850 | 7.24528e-05 | ✓ | - | - |
| auth | AMD/Qwen3.8-Flash-Next | fit | 292 | 62 | 376 | 1.686444e-05 | ✓ | 省钱 | provider cost |
| auth | AMD/Qwen3.8-Flash-Next | minify | 283 | 142 | 503 | 2.650738e-05 | ✓ | 省钱 | provider cost |
| auth | AMD/Qwen3.8-Flash-Next | open | 638 | 52 | 775 | 3.343529e-05 | ✓ | - | - |
| auth | AMD/Qwen3.8-Flash-Next | original | 643 | 77 | 749 | 3.1345360000000004e-05 | ✓ | - | - |
| auth | AMD/Qwen3.8-Flash-Next | terse | 660 | 47 | 774 | 9.02107e-06 | ✓ | - | - |
| callback | AMD/DeepSeek-V4-Flash | fit | 214 | 0 | 229 | 3.416e-05 | ✓ | 省钱 | provider cost |
| callback | AMD/DeepSeek-V4-Flash | minify | 235 | 0 | 250 | 3.71e-05 | ✓ | 省钱 | provider cost |
| callback | AMD/DeepSeek-V4-Flash | open | 589 | 0 | 655 | 6.58168e-05 | ✓ | - | - |
| callback | AMD/DeepSeek-V4-Flash | original | 594 | 0 | 609 | 8.736e-05 | ✓ | - | - |
| callback | AMD/DeepSeek-V4-Flash | terse | 611 | 0 | 634 | 5.68568e-05 | ✓ | - | - |
| callback | AMD/DeepSeek-V4.1-Flash | fit | 214 | 0 | 229 | 6.832e-05 | ✓ | 省钱 | provider cost |
| callback | AMD/DeepSeek-V4.1-Flash | minify | 235 | 0 | 250 | 7.42e-05 | ✓ | 省钱 | provider cost |
| callback | AMD/DeepSeek-V4.1-Flash | open | 589 | 0 | 621 | 0.0001125936 | ✓ | - | - |
| callback | AMD/DeepSeek-V4.1-Flash | original | 594 | 0 | 609 | 0.0001044736 | ✓ | - | - |
| callback | AMD/DeepSeek-V4.1-Flash | terse | 611 | 0 | 634 | 0.0001137136 | ✓ | - | - |
| callback | AMD/Hy4-flash | fit | 229 | 157 | 400 | 7.994e-05 | ✓ | 省钱 | provider cost |
| callback | AMD/Hy4-flash | minify | - | - | - | - | ? | - | - |
| callback | AMD/Hy4-flash | open | 592 | 182 | 811 | 6.51728e-05 | ✓ | - | - |
| callback | AMD/Hy4-flash | original | 597 | 174 | 785 | 0.00013622 | ✓ | - | - |
| callback | AMD/Hy4-flash | terse | 613 | 155 | 790 | 5.63528e-05 | ✓ | - | - |
| callback | AMD/Qwen3.8-Flash-Next | fit | 264 | 63 | 359 | 1.6644590000000003e-05 | ✓ | 省钱 | provider cost |
| callback | AMD/Qwen3.8-Flash-Next | minify | 287 | 147 | 531 | 2.8413940000000002e-05 | ✓ | 省钱 | provider cost |
| callback | AMD/Qwen3.8-Flash-Next | open | 637 | 56 | 792 | 3.471857e-05 | ✓ | - | - |
| callback | AMD/Qwen3.8-Flash-Next | original | 642 | 78 | 761 | 3.226199e-05 | ✓ | - | - |
| callback | AMD/Qwen3.8-Flash-Next | terse | 659 | 59 | 804 | 3.479179e-05 | ✓ | - | - |
| code | AMD/DeepSeek-V4-Flash | fit | 221 | 0 | 232 | 3.402e-05 | ✓ | 省钱 | provider cost |
| code | AMD/DeepSeek-V4-Flash | minify | 239 | 0 | 251 | 3.682e-05 | ✓ | 省钱 | provider cost |
| code | AMD/DeepSeek-V4-Flash | open | 598 | 0 | 670 | 6.87568e-05 | ✓ | - | - |
| code | AMD/DeepSeek-V4-Flash | original | 603 | 0 | 614 | 8.75e-05 | ✓ | - | - |
| code | AMD/DeepSeek-V4-Flash | terse | 620 | 0 | 640 | 5.72768e-05 | ✓ | - | - |
| code | AMD/DeepSeek-V4.1-Flash | fit | 221 | 0 | 233 | 6.86e-05 | ✓ | 省钱 | provider cost |
| code | AMD/DeepSeek-V4.1-Flash | minify | 239 | 0 | 251 | 7.364e-05 | ✓ | 省钱 | provider cost |
| code | AMD/DeepSeek-V4.1-Flash | open | 598 | 0 | 646 | 0.00019432 | ✓ | - | - |
| code | AMD/DeepSeek-V4.1-Flash | original | 603 | 0 | 615 | 0.00017556 | ✓ | - | - |
| code | AMD/DeepSeek-V4.1-Flash | terse | 620 | 0 | 643 | 0.0001162336 | ✓ | - | - |
| code | AMD/Hy4-flash | fit | 228 | 156 | 396 | 7.896e-05 | ✓ | 省钱 | provider cost |
| code | AMD/Hy4-flash | minify | - | - | - | - | ? | - | - |
| code | AMD/Hy4-flash | open | 596 | 187 | 824 | 6.82528e-05 | ✓ | - | - |
| code | AMD/Hy4-flash | original | 601 | 180 | 793 | 0.0001379 | ✓ | - | - |
| code | AMD/Hy4-flash | terse | 617 | 161 | 798 | 5.80328e-05 | ✓ | - | - |
| code | AMD/Qwen3.8-Flash-Next | fit | 268 | 78 | 388 | 1.862448e-05 | ✓ | 省钱 | provider cost |
| code | AMD/Qwen3.8-Flash-Next | minify | 290 | 191 | 689 | 3.9890070000000004e-05 | ✓ | 更贵 | provider cost |
| code | AMD/Qwen3.8-Flash-Next | open | 642 | 90 | 811 | 3.592849e-05 | ✓ | - | - |
| code | AMD/Qwen3.8-Flash-Next | original | 647 | 78 | 785 | 3.383856e-05 | ✓ | - | - |
| code | AMD/Qwen3.8-Flash-Next | terse | 664 | 48 | 804 | 3.460844e-05 | ✓ | - | - |
| conditional | AMD/DeepSeek-V4-Flash | fit | 223 | 0 | 227 | 3.234e-05 | ✓ | 省钱 | provider cost |
| conditional | AMD/DeepSeek-V4-Flash | minify | 237 | 0 | 241 | 3.43e-05 | ✓ | 省钱 | provider cost |
| conditional | AMD/DeepSeek-V4-Flash | open | 598 | 0 | 670 | 6.87568e-05 | ✓ | - | - |
| conditional | AMD/DeepSeek-V4-Flash | original | 603 | 0 | 607 | 8.554e-05 | ✓ | - | - |
| conditional | AMD/DeepSeek-V4-Flash | terse | 620 | 0 | 636 | 5.61568e-05 | ✓ | - | - |
| conditional | AMD/DeepSeek-V4.1-Flash | fit | 223 | 0 | 227 | 6.468e-05 | ✓ | 省钱 | provider cost |
| conditional | AMD/DeepSeek-V4.1-Flash | minify | - | - | - | - | ? | - | - |
| conditional | AMD/DeepSeek-V4.1-Flash | open | 598 | 0 | 669 | 0.0002072 | ✓ | - | - |
| conditional | AMD/DeepSeek-V4.1-Flash | original | 603 | 0 | 607 | 0.00017108 | ✓ | - | - |
| conditional | AMD/DeepSeek-V4.1-Flash | terse | 620 | 0 | 624 | 0.0001055936 | ✓ | - | - |
| conditional | AMD/Hy4-flash | fit | 233 | 81 | 318 | 5.642e-05 | ✓ | 省钱 | provider cost |
| conditional | AMD/Hy4-flash | minify | 246 | 84 | 334 | 5.908e-05 | ✓ | 省钱 | provider cost |
| conditional | AMD/Hy4-flash | open | 596 | 121 | 737 | 4.38928e-05 | ✓ | - | - |
| conditional | AMD/Hy4-flash | original | 601 | 108 | 713 | 0.0001155 | ✓ | - | - |
| conditional | AMD/Hy4-flash | terse | 617 | 165 | 786 | 5.46728e-05 | ✓ | - | - |
| conditional | AMD/Qwen3.8-Flash-Next | fit | 272 | 80 | 390 | 1.862446e-05 | ✓ | 省钱 | provider cost |
| conditional | AMD/Qwen3.8-Flash-Next | minify | 292 | 118 | 491 | 2.5297390000000002e-05 | ✓ | 省钱 | provider cost |
| conditional | AMD/Qwen3.8-Flash-Next | open | 645 | 71 | 764 | 3.237197e-05 | ✓ | - | - |
| conditional | AMD/Qwen3.8-Flash-Next | original | 650 | 84 | 765 | 3.226195e-05 | ✓ | - | - |
| conditional | AMD/Qwen3.8-Flash-Next | terse | 667 | 53 | 787 | 3.325182e-05 | ✓ | - | - |
| db | AMD/DeepSeek-V4-Flash | fit | 244 | 0 | 257 | 3.78e-05 | ✓ | 省钱 | provider cost |
| db | AMD/DeepSeek-V4-Flash | minify | 234 | 0 | 247 | 3.64e-05 | ✓ | 省钱 | provider cost |
| db | AMD/DeepSeek-V4-Flash | open | 592 | 0 | 678 | 7.18368e-05 | ✓ | - | - |
| db | AMD/DeepSeek-V4-Flash | original | 597 | 0 | 610 | 8.722e-05 | ✓ | - | - |
| db | AMD/DeepSeek-V4-Flash | terse | 614 | 0 | 635 | 5.67168e-05 | ✓ | - | - |
| db | AMD/DeepSeek-V4.1-Flash | fit | 244 | 0 | 257 | 7.56e-05 | ✓ | 省钱 | provider cost |
| db | AMD/DeepSeek-V4.1-Flash | minify | 234 | 0 | 247 | 7.28e-05 | ✓ | 省钱 | provider cost |
| db | AMD/DeepSeek-V4.1-Flash | open | 592 | 0 | 631 | 0.0001173536 | ✓ | - | - |
| db | AMD/DeepSeek-V4.1-Flash | original | 597 | 0 | 617 | 0.00017836 | ✓ | - | - |
| db | AMD/DeepSeek-V4.1-Flash | terse | 614 | 0 | 634 | 0.0001128736 | ✓ | - | - |
| db | AMD/Hy4-flash | fit | 261 | 145 | 419 | 8.078e-05 | ✓ | 省钱 | provider cost |
| db | AMD/Hy4-flash | minify | 248 | 145 | 406 | 7.896e-05 | ✓ | 省钱 | provider cost |
| db | AMD/Hy4-flash | open | 596 | 148 | 784 | 5.70528e-05 | ✓ | - | - |
| db | AMD/Hy4-flash | original | 601 | 154 | 768 | 0.0001309 | ✓ | - | - |
| db | AMD/Hy4-flash | terse | 617 | 190 | 826 | 6.58728e-05 | ✓ | - | - |
| db | AMD/Qwen3.8-Flash-Next | fit | 299 | 75 | 427 | 2.034758e-05 | ✓ | 省钱 | provider cost |
| db | AMD/Qwen3.8-Flash-Next | minify | 292 | 146 | 546 | 2.9330540000000003e-05 | ✓ | 省钱 | provider cost |
| db | AMD/Qwen3.8-Flash-Next | open | 644 | 91 | 821 | 3.658845e-05 | ✓ | - | - |
| db | AMD/Qwen3.8-Flash-Next | original | 649 | 74 | 775 | 3.303192e-05 | ✓ | - | - |
| db | AMD/Qwen3.8-Flash-Next | terse | 666 | 25 | 749 | 3.050195e-05 | ✓ | - | - |
| deploy | AMD/DeepSeek-V4-Flash | fit | 239 | 0 | 247 | 3.57e-05 | ✓ | 省钱 | provider cost |
| deploy | AMD/DeepSeek-V4-Flash | minify | 233 | 0 | 241 | 3.486e-05 | ✓ | 省钱 | provider cost |
| deploy | AMD/DeepSeek-V4-Flash | open | 591 | 0 | 630 | 9.366e-05 | ✓ | - | - |
| deploy | AMD/DeepSeek-V4-Flash | original | 596 | 0 | 604 | 8.568e-05 | ✓ | - | - |
| deploy | AMD/DeepSeek-V4-Flash | terse | 613 | 0 | 636 | 5.71368e-05 | ✓ | - | - |
| deploy | AMD/DeepSeek-V4.1-Flash | fit | 239 | 0 | 247 | 7.14e-05 | ✓ | 省钱 | provider cost |
| deploy | AMD/DeepSeek-V4.1-Flash | minify | 233 | 0 | 241 | 6.972e-05 | ✓ | 省钱 | provider cost |
| deploy | AMD/DeepSeek-V4.1-Flash | open | 591 | 0 | 623 | 0.0001131536 | ✓ | - | - |
| deploy | AMD/DeepSeek-V4.1-Flash | original | 596 | 0 | 604 | 0.0001011136 | ✓ | - | - |
| deploy | AMD/DeepSeek-V4.1-Flash | terse | 613 | 0 | 632 | 0.0001120336 | ✓ | - | - |
| deploy | AMD/Hy4-flash | fit | 248 | 142 | 398 | 7.672e-05 | ✓ | 省钱 | provider cost |
| deploy | AMD/Hy4-flash | minify | 244 | 198 | 450 | 9.184e-05 | ✓ | 省钱 | provider cost |
| deploy | AMD/Hy4-flash | open | 593 | 144 | 769 | 5.32728e-05 | ✓ | - | - |
| deploy | AMD/Hy4-flash | original | 598 | 155 | 761 | 0.00012936 | ✓ | - | - |
| deploy | AMD/Hy4-flash | terse | 614 | 164 | 786 | 5.50928e-05 | ✓ | - | - |
| deploy | AMD/Qwen3.8-Flash-Next | fit | 294 | 73 | 415 | 1.965097e-05 | ✓ | 省钱 | provider cost |
| deploy | AMD/Qwen3.8-Flash-Next | minify | 288 | 156 | 617 | 3.4683650000000005e-05 | ✓ | 更贵 | provider cost |
| deploy | AMD/Qwen3.8-Flash-Next | open | 643 | 38 | 767 | 3.26653e-05 | ✓ | - | - |
| deploy | AMD/Qwen3.8-Flash-Next | original | 648 | 67 | 763 | 3.218863e-05 | ✓ | - | - |
| deploy | AMD/Qwen3.8-Flash-Next | terse | 665 | 42 | 782 | 3.295851e-05 | ✓ | - | - |
| domains | AMD/DeepSeek-V4-Flash | fit | 199 | 0 | 211 | 3.122e-05 | ✓ | 省钱 | provider cost |
| domains | AMD/DeepSeek-V4-Flash | minify | 219 | 0 | 231 | 3.402e-05 | ✓ | 省钱 | provider cost |
| domains | AMD/DeepSeek-V4-Flash | open | 574 | 0 | 621 | 5.83968e-05 | ✓ | - | - |
| domains | AMD/DeepSeek-V4-Flash | original | 579 | 0 | 591 | 8.442e-05 | ✓ | - | - |
| domains | AMD/DeepSeek-V4-Flash | terse | 596 | 0 | 605 | 5.08368e-05 | ✗ | - | - |
| domains | AMD/DeepSeek-V4.1-Flash | fit | 199 | 0 | 211 | 6.244e-05 | ✓ | 省钱 | provider cost |
| domains | AMD/DeepSeek-V4.1-Flash | minify | 219 | 0 | 231 | 6.804e-05 | ✓ | 省钱 | provider cost |
| domains | AMD/DeepSeek-V4.1-Flash | open | 574 | 0 | 596 | 0.00017304 | ✓ | - | - |
| domains | AMD/DeepSeek-V4.1-Flash | original | 579 | 0 | 591 | 0.00016884 | ✓ | - | - |
| domains | AMD/DeepSeek-V4.1-Flash | terse | 596 | 0 | 608 | 0.0001033536 | ✓ | - | - |
| domains | AMD/Hy4-flash | fit | 215 | 82 | 309 | 5.642e-05 | ✓ | 省钱 | provider cost |
| domains | AMD/Hy4-flash | minify | - | - | - | - | ? | - | - |
| domains | AMD/Hy4-flash | open | 578 | 97 | 696 | 4.37136e-05 | ✓ | - | - |
| domains | AMD/Hy4-flash | original | 583 | 128 | 723 | 0.00012082 | ✓ | - | - |
| domains | AMD/Hy4-flash | terse | 599 | 128 | 739 | 5.28136e-05 | ✓ | - | - |
| domains | AMD/Qwen3.8-Flash-Next | fit | 248 | 102 | 364 | 1.759796e-05 | ✓ | 省钱 | provider cost |
| domains | AMD/Qwen3.8-Flash-Next | minify | 269 | 153 | 448 | 2.298761e-05 | ✓ | 省钱 | provider cost |
| domains | AMD/Qwen3.8-Flash-Next | open | 621 | 83 | 732 | 3.0905490000000004e-05 | ✓ | - | - |
| domains | AMD/Qwen3.8-Flash-Next | original | 626 | 88 | 728 | 3.042882e-05 | ✓ | - | - |
| domains | AMD/Qwen3.8-Flash-Next | terse | 643 | 40 | 735 | 3.031874e-05 | ✓ | - | - |
| multihop | AMD/DeepSeek-V4-Flash | fit | 210 | 0 | 215 | 3.08e-05 | ✓ | 省钱 | provider cost |
| multihop | AMD/DeepSeek-V4-Flash | minify | 224 | 0 | 229 | 3.276e-05 | ✓ | 省钱 | provider cost |
| multihop | AMD/DeepSeek-V4-Flash | open | 585 | 0 | 613 | 5.46168e-05 | ✓ | - | - |
| multihop | AMD/DeepSeek-V4-Flash | original | 590 | 0 | 595 | 8.4e-05 | ✓ | - | - |
| multihop | AMD/DeepSeek-V4-Flash | terse | 607 | 0 | 612 | 5.12568e-05 | ✓ | - | - |
| multihop | AMD/DeepSeek-V4.1-Flash | fit | 210 | 0 | 215 | 6.16e-05 | ✓ | 省钱 | provider cost |
| multihop | AMD/DeepSeek-V4.1-Flash | minify | 224 | 0 | 229 | 6.552e-05 | ✓ | 省钱 | provider cost |
| multihop | AMD/DeepSeek-V4.1-Flash | open | 585 | 0 | 609 | 0.00017724 | ✓ | - | - |
| multihop | AMD/DeepSeek-V4.1-Flash | original | 590 | 0 | 595 | 0.000168 | ✓ | - | - |
| multihop | AMD/DeepSeek-V4.1-Flash | terse | 607 | 0 | 612 | 0.0001025136 | ✓ | - | - |
| multihop | AMD/Hy4-flash | fit | 226 | 80 | 311 | 5.544e-05 | ✓ | 省钱 | provider cost |
| multihop | AMD/Hy4-flash | minify | 238 | 110 | 353 | 6.552e-05 | ✓ | 省钱 | provider cost |
| multihop | AMD/Hy4-flash | open | 589 | 109 | 716 | 3.89928e-05 | ✓ | - | - |
| multihop | AMD/Hy4-flash | original | 594 | 99 | 698 | 0.00011228 | ✓ | - | - |
| multihop | AMD/Hy4-flash | terse | 610 | 103 | 718 | 3.66128e-05 | ✓ | - | - |
| multihop | AMD/Qwen3.8-Flash-Next | fit | 265 | 58 | 368 | 1.726789e-05 | ✓ | 省钱 | provider cost |
| multihop | AMD/Qwen3.8-Flash-Next | minify | 284 | 96 | 480 | 2.4784120000000004e-05 | ✓ | 省钱 | provider cost |
| multihop | AMD/Qwen3.8-Flash-Next | open | 638 | 72 | 756 | 3.2042020000000004e-05 | ✓ | - | - |
| multihop | AMD/Qwen3.8-Flash-Next | original | 643 | 57 | 739 | 3.061206e-05 | ✓ | - | - |
| multihop | AMD/Qwen3.8-Flash-Next | terse | 660 | 24 | 734 | 2.962202e-05 | ✓ | - | - |
| neg | AMD/DeepSeek-V4-Flash | fit | 232 | 0 | 237 | 3.388e-05 | ✓ | 省钱 | provider cost |
| neg | AMD/DeepSeek-V4-Flash | minify | 226 | 0 | 231 | 3.304e-05 | ✓ | 省钱 | provider cost |
| neg | AMD/DeepSeek-V4-Flash | open | 590 | 0 | 669 | 6.95968e-05 | ✓ | - | - |
| neg | AMD/DeepSeek-V4-Flash | original | 595 | 0 | 609 | 8.722e-05 | ✓ | - | - |
| neg | AMD/DeepSeek-V4-Flash | terse | 612 | 0 | 632 | 5.61568e-05 | ✓ | - | - |
| neg | AMD/DeepSeek-V4.1-Flash | fit | 232 | 0 | 237 | 6.776e-05 | ✓ | 省钱 | provider cost |
| neg | AMD/DeepSeek-V4.1-Flash | minify | 226 | 0 | 231 | 6.608e-05 | ✓ | 省钱 | provider cost |
| neg | AMD/DeepSeek-V4.1-Flash | open | 590 | 0 | 618 | 0.00018088 | ✓ | - | - |
| neg | AMD/DeepSeek-V4.1-Flash | original | 595 | 0 | 600 | 0.0001694 | ✓ | - | - |
| neg | AMD/DeepSeek-V4.1-Flash | terse | 612 | 0 | 626 | 0.0001089536 | ✓ | - | - |
| neg | AMD/Hy4-flash | fit | 242 | 155 | 402 | 7.868e-05 | ✓ | 省钱 | provider cost |
| neg | AMD/Hy4-flash | minify | 240 | 169 | 414 | 8.232e-05 | ✓ | 省钱 | provider cost |
| neg | AMD/Hy4-flash | open | 594 | 132 | 755 | 4.92128e-05 | ✓ | - | - |
| neg | AMD/Hy4-flash | original | 599 | 131 | 735 | 0.00012194 | ✓ | - | - |
| neg | AMD/Hy4-flash | terse | 615 | 225 | 845 | 7.14728e-05 | ✓ | - | - |
| neg | AMD/Qwen3.8-Flash-Next | fit | 281 | 61 | 359 | 1.6021200000000002e-05 | ✓ | 省钱 | provider cost |
| neg | AMD/Qwen3.8-Flash-Next | minify | 276 | 123 | 485 | 2.544413e-05 | ✓ | 省钱 | provider cost |
| neg | AMD/Qwen3.8-Flash-Next | open | 637 | 67 | 765 | 3.273866e-05 | ✓ | - | - |
| neg | AMD/Qwen3.8-Flash-Next | original | 642 | 60 | 738 | 3.05754e-05 | ✓ | - | - |
| neg | AMD/Qwen3.8-Flash-Next | terse | 659 | 37 | 754 | 3.112529e-05 | ✓ | - | - |
| r_aider | AMD/DeepSeek-V4-Flash | fit | 1550 | 0 | 1553 | 4.2224e-05 | ✓ | 省钱 | provider cost |
| r_aider | AMD/DeepSeek-V4-Flash | minify | 1552 | 0 | 1555 | 0.00021812 | ✓ | 省钱 | provider cost |
| r_aider | AMD/DeepSeek-V4-Flash | open | 4170 | 0 | 4337 | 0.000103712 | ✓ | - | - |
| r_aider | AMD/DeepSeek-V4-Flash | original | 4174 | 0 | 4177 | 0.0005852 | ✓ | - | - |
| r_aider | AMD/DeepSeek-V4-Flash | terse | 4192 | 0 | 4196 | 6.1152e-05 | ✓ | - | - |
| r_aider | AMD/DeepSeek-V4.1-Flash | fit | 1550 | 0 | 1553 | 0.00043568 | ✓ | 更贵 | provider cost |
| r_aider | AMD/DeepSeek-V4.1-Flash | minify | 1552 | 0 | 1555 | 0.00043624 | ✓ | 更贵 | provider cost |
| r_aider | AMD/DeepSeek-V4.1-Flash | open | 4170 | 0 | 4252 | 0.000159824 | ✓ | - | - |
| r_aider | AMD/DeepSeek-V4.1-Flash | original | 4174 | 0 | 4177 | 0.000116704 | ✓ | - | - |
| r_aider | AMD/DeepSeek-V4.1-Flash | terse | 4192 | 0 | 4195 | 0.000121744 | ✓ | - | - |
| r_aider | AMD/Hy4-flash | fit | 1519 | 130 | 1652 | 0.0002499 | ✓ | 省钱 | provider cost |
| r_aider | AMD/Hy4-flash | minify | 1534 | 154 | 1691 | 0.00025872 | ✓ | 省钱 | provider cost |
| r_aider | AMD/Hy4-flash | open | 4015 | 138 | 4214 | 7.34104e-05 | ✓ | - | - |
| r_aider | AMD/Hy4-flash | original | 4019 | 289 | 4311 | 0.00064442 | ✓ | - | - |
| r_aider | AMD/Hy4-flash | terse | 4036 | 130 | 4170 | 5.81504e-05 | ✓ | - | - |
| r_aider | AMD/Qwen3.8-Flash-Next | fit | 1687 | 62 | 1770 | 6.793181e-05 | ✓ | 省钱 | provider cost |
| r_aider | AMD/Qwen3.8-Flash-Next | minify | 1671 | 116 | 1849 | 7.43116e-05 | ✓ | 省钱 | provider cost |
| r_aider | AMD/Qwen3.8-Flash-Next | open | 4424 | 51 | 4570 | 0.00017289002 | ✓ | - | - |
| r_aider | AMD/Qwen3.8-Flash-Next | original | 4428 | 66 | 4519 | 0.00016900351 | ✓ | - | - |
| r_aider | AMD/Qwen3.8-Flash-Next | terse | 4446 | 83 | 4556 | 0.00017105666 | ✓ | - | - |
| r_code | AMD/DeepSeek-V4-Flash | fit | 806 | 0 | 811 | 0.00011424 | ✓ | 更贵 | provider cost |
| r_code | AMD/DeepSeek-V4-Flash | minify | 852 | 0 | 857 | 0.00012068 | ✓ | 更贵 | provider cost |
| r_code | AMD/DeepSeek-V4-Flash | open | 2131 | 0 | 2189 | 6.87176e-05 | ✓ | - | - |
| r_code | AMD/DeepSeek-V4-Flash | original | 2135 | 0 | 2140 | 5.44376e-05 | ✓ | - | - |
| r_code | AMD/DeepSeek-V4-Flash | terse | 2153 | 0 | 2158 | 5.69576e-05 | ✓ | - | - |
| r_code | AMD/DeepSeek-V4.1-Flash | fit | 806 | 0 | 811 | 0.00022848 | ✓ | 更贵 | provider cost |
| r_code | AMD/DeepSeek-V4.1-Flash | minify | 852 | 0 | 857 | 0.00024136 | ✓ | 更贵 | provider cost |
| r_code | AMD/DeepSeek-V4.1-Flash | open | 2131 | 0 | 2149 | 0.0001150352 | ✓ | - | - |
| r_code | AMD/DeepSeek-V4.1-Flash | original | 2135 | 0 | 2140 | 0.0001088752 | ✓ | - | - |
| r_code | AMD/DeepSeek-V4.1-Flash | terse | 2153 | 0 | 2158 | 0.0001139152 | ✓ | - | - |
| r_code | AMD/Hy4-flash | fit | 805 | 123 | 933 | 0.00014854 | ✓ | 更贵 | provider cost |
| r_code | AMD/Hy4-flash | minify | 858 | 93 | 956 | 0.00014756 | ✓ | 更贵 | provider cost |
| r_code | AMD/Hy4-flash | open | 2102 | 165 | 2308 | 7.09744e-05 | ✓ | - | - |
| r_code | AMD/Hy4-flash | original | 2106 | 136 | 2247 | 5.33344e-05 | ✓ | - | - |
| r_code | AMD/Hy4-flash | terse | 2123 | 155 | 2283 | 6.10344e-05 | ✓ | - | - |
| r_code | AMD/Qwen3.8-Flash-Next | fit | 909 | 19 | 960 | 3.706377e-05 | ✓ | 省钱 | provider cost |
| r_code | AMD/Qwen3.8-Flash-Next | minify | 960 | 68 | 1060 | 4.25266e-05 | ✓ | 省钱 | provider cost |
| r_code | AMD/Qwen3.8-Flash-Next | open | 2314 | 63 | 2466 | 9.597740000000001e-05 | ✓ | - | - |
| r_code | AMD/Qwen3.8-Flash-Next | original | 2318 | 27 | 2383 | 8.974433e-05 | ✓ | - | - |
| r_code | AMD/Qwen3.8-Flash-Next | terse | 2336 | 15 | 2376 | 8.857096e-05 | ✓ | - | - |
| r_llmlingua | AMD/DeepSeek-V4-Flash | fit | 1250 | 0 | 1253 | 0.00017584 | ✓ | 省钱 | provider cost |
| r_llmlingua | AMD/DeepSeek-V4-Flash | minify | 1521 | 0 | 1524 | 0.00021378 | ✓ | 省钱 | provider cost |
| r_llmlingua | AMD/DeepSeek-V4-Flash | open | 4169 | 0 | 4286 | 8.9572e-05 | ✓ | - | - |
| r_llmlingua | AMD/DeepSeek-V4-Flash | original | 4175 | 0 | 4178 | 0.00058534 | ✓ | - | - |
| r_llmlingua | AMD/DeepSeek-V4-Flash | terse | 4191 | 0 | 4194 | 6.0732e-05 | ✓ | - | - |
| r_llmlingua | AMD/DeepSeek-V4.1-Flash | fit | 1250 | 0 | 1253 | 7.06944e-05 | ✓ | 省钱 | provider cost |
| r_llmlingua | AMD/DeepSeek-V4.1-Flash | minify | 1521 | 0 | 1524 | 0.00042756 | ✓ | 更贵 | provider cost |
| r_llmlingua | AMD/DeepSeek-V4.1-Flash | open | 4169 | 0 | 4287 | 0.000179704 | ✓ | - | - |
| r_llmlingua | AMD/DeepSeek-V4.1-Flash | original | 4175 | 0 | 4178 | 0.000116984 | ✓ | - | - |
| r_llmlingua | AMD/DeepSeek-V4.1-Flash | terse | 4191 | 0 | 4194 | 0.000121464 | ✓ | - | - |
| r_llmlingua | AMD/Hy4-flash | fit | 1221 | 136 | 1360 | 0.00020986 | ✓ | 省钱 | provider cost |
| r_llmlingua | AMD/Hy4-flash | minify | - | - | - | - | ? | - | - |
| r_llmlingua | AMD/Hy4-flash | open | 4014 | 134 | 4186 | 6.57104e-05 | ✓ | - | - |
| r_llmlingua | AMD/Hy4-flash | original | 4020 | 134 | 4157 | 0.00060116 | ✓ | - | - |
| r_llmlingua | AMD/Hy4-flash | terse | 4035 | 99 | 4137 | 4.90504e-05 | ✓ | - | - |
| r_llmlingua | AMD/Qwen3.8-Flash-Next | fit | 1337 | 63 | 1428 | 5.568745e-05 | ✓ | 省钱 | provider cost |
| r_llmlingua | AMD/Qwen3.8-Flash-Next | minify | 1635 | 60 | 1722 | 6.631881e-05 | ✓ | 省钱 | provider cost |
| r_llmlingua | AMD/Qwen3.8-Flash-Next | open | 4424 | 79 | 4629 | 0.00017721649 | ✓ | - | - |
| r_llmlingua | AMD/Qwen3.8-Flash-Next | original | 4429 | 61 | 4518 | 0.00016889351 | ✓ | - | - |
| r_llmlingua | AMD/Qwen3.8-Flash-Next | terse | 4446 | 63 | 4522 | 0.00016856344 | ✓ | - | - |
| r_mcp | AMD/DeepSeek-V4-Flash | fit | 751 | 0 | 755 | 0.00010626 | ✓ | 更贵 | provider cost |
| r_mcp | AMD/DeepSeek-V4-Flash | minify | 769 | 0 | 773 | 0.00010878 | ✓ | 更贵 | provider cost |
| r_mcp | AMD/DeepSeek-V4-Flash | open | 2134 | 0 | 2282 | 9.43376e-05 | ✓ | - | - |
| r_mcp | AMD/DeepSeek-V4-Flash | original | 2138 | 0 | 2142 | 5.45776e-05 | ✓ | - | - |
| r_mcp | AMD/DeepSeek-V4-Flash | terse | 2156 | 0 | 2161 | 5.73776e-05 | ✓ | - | - |
| r_mcp | AMD/DeepSeek-V4.1-Flash | fit | 751 | 0 | 755 | 7.20272e-05 | ✓ | 省钱 | provider cost |
| r_mcp | AMD/DeepSeek-V4.1-Flash | minify | 769 | 0 | 773 | 0.00021756 | ✓ | 更贵 | provider cost |
| r_mcp | AMD/DeepSeek-V4.1-Flash | open | 2134 | 0 | 2175 | 0.0001287552 | ✓ | - | - |
| r_mcp | AMD/DeepSeek-V4.1-Flash | original | 2138 | 0 | 2142 | 0.0001091552 | ✓ | - | - |
| r_mcp | AMD/DeepSeek-V4.1-Flash | terse | 2156 | 0 | 2160 | 0.0001141952 | ✓ | - | - |
| r_mcp | AMD/Hy4-flash | fit | 753 | 128 | 885 | 0.00014238 | ✓ | 省钱 | provider cost |
| r_mcp | AMD/Hy4-flash | minify | 768 | 146 | 918 | 0.00014952 | ✓ | 省钱 | provider cost |
| r_mcp | AMD/Hy4-flash | open | 2104 | 153 | 2279 | 6.25744e-05 | ✓ | - | - |
| r_mcp | AMD/Hy4-flash | original | 2108 | 116 | 2228 | 0.00032872 | ✓ | - | - |
| r_mcp | AMD/Hy4-flash | terse | 2125 | 125 | 2257 | 5.34744e-05 | ✓ | - | - |
| r_mcp | AMD/Qwen3.8-Flash-Next | fit | 844 | 31 | 920 | 3.651412e-05 | ✓ | 省钱 | provider cost |
| r_mcp | AMD/Qwen3.8-Flash-Next | minify | 847 | 181 | 1111 | 5.041014e-05 | ✓ | 省钱 | provider cost |
| r_mcp | AMD/Qwen3.8-Flash-Next | open | 2316 | 31 | 2407 | 9.157759e-05 | ✓ | - | - |
| r_mcp | AMD/Qwen3.8-Flash-Next | original | 2320 | 39 | 2421 | 9.245753e-05 | ✓ | - | - |
| r_mcp | AMD/Qwen3.8-Flash-Next | terse | 2338 | 28 | 2406 | 9.069752e-05 | ✓ | - | - |
| r_sqz | AMD/DeepSeek-V4-Flash | fit | 1279 | 0 | 1284 | 3.99672e-05 | ✓ | 省钱 | provider cost |
| r_sqz | AMD/DeepSeek-V4-Flash | minify | 1368 | 0 | 1373 | 0.00019292 | ✓ | 省钱 | provider cost |
| r_sqz | AMD/DeepSeek-V4-Flash | open | 4165 | 0 | 4323 | 0.00062734 | ✓ | - | - |
| r_sqz | AMD/DeepSeek-V4-Flash | original | 4169 | 0 | 4174 | 0.00058506 | ✓ | - | - |
| r_sqz | AMD/DeepSeek-V4-Flash | terse | 4187 | 0 | 4192 | 6.0732e-05 | ✓ | - | - |
| r_sqz | AMD/DeepSeek-V4.1-Flash | fit | 1279 | 0 | 1284 | 7.99344e-05 | ✓ | 省钱 | provider cost |
| r_sqz | AMD/DeepSeek-V4.1-Flash | minify | 1368 | 0 | 1373 | 0.00038584 | ✓ | 更贵 | provider cost |
| r_sqz | AMD/DeepSeek-V4.1-Flash | open | 4165 | 0 | 4323 | 0.000200984 | ✓ | - | - |
| r_sqz | AMD/DeepSeek-V4.1-Flash | original | 4169 | 0 | 4174 | 0.000116424 | ✓ | - | - |
| r_sqz | AMD/DeepSeek-V4.1-Flash | terse | 4187 | 0 | 4205 | 0.000128744 | ✓ | - | - |
| r_sqz | AMD/Hy4-flash | fit | 1249 | 86 | 1340 | 4.22856e-05 | ✓ | 省钱 | provider cost |
| r_sqz | AMD/Hy4-flash | minify | - | - | - | - | ? | - | - |
| r_sqz | AMD/Hy4-flash | open | 4010 | 152 | 4232 | 7.91504e-05 | ✓ | - | - |
| r_sqz | AMD/Hy4-flash | original | 4014 | 100 | 4119 | 4.69504e-05 | ✓ | - | - |
| r_sqz | AMD/Hy4-flash | terse | 4031 | 110 | 4146 | 5.21304e-05 | ✓ | - | - |
| r_sqz | AMD/Qwen3.8-Flash-Next | fit | 1376 | 66 | 1483 | 5.829047e-05 | ✓ | 省钱 | provider cost |
| r_sqz | AMD/Qwen3.8-Flash-Next | minify | 1455 | 73 | 1571 | 6.184658e-05 | ✓ | 省钱 | provider cost |
| r_sqz | AMD/Qwen3.8-Flash-Next | open | 4420 | 48 | 4660 | 0.0001796364 | ✓ | - | - |
| r_sqz | AMD/Qwen3.8-Flash-Next | original | 4424 | 64 | 4527 | 0.00016973683 | ✓ | - | - |
| r_sqz | AMD/Qwen3.8-Flash-Next | terse | 4442 | 88 | 4567 | 0.00017200997 | ✓ | - | - |
| r_tokenfold | AMD/DeepSeek-V4-Flash | fit | 1455 | 0 | 1461 | 0.00020538 | ✓ | 更贵 | provider cost |
| r_tokenfold | AMD/DeepSeek-V4-Flash | minify | 1498 | 0 | 1504 | 0.0002114 | ✓ | 更贵 | provider cost |
| r_tokenfold | AMD/DeepSeek-V4-Flash | open | 4164 | 0 | 4255 | 8.1592e-05 | ✓ | - | - |
| r_tokenfold | AMD/DeepSeek-V4-Flash | original | 4169 | 0 | 4175 | 5.8492e-05 | ✓ | - | - |
| r_tokenfold | AMD/DeepSeek-V4-Flash | terse | 4186 | 0 | 4192 | 6.0872e-05 | ✓ | - | - |
| r_tokenfold | AMD/DeepSeek-V4.1-Flash | fit | 1455 | 0 | 1461 | 0.00041076 | ✓ | 更贵 | provider cost |
| r_tokenfold | AMD/DeepSeek-V4.1-Flash | minify | 1498 | 0 | 1504 | 0.0004228 | ✓ | 更贵 | provider cost |
| r_tokenfold | AMD/DeepSeek-V4.1-Flash | open | 4164 | 0 | 4214 | 0.000140224 | ✓ | - | - |
| r_tokenfold | AMD/DeepSeek-V4.1-Flash | original | 4169 | 0 | 4175 | 0.000116984 | ✓ | - | - |
| r_tokenfold | AMD/DeepSeek-V4.1-Flash | terse | 4186 | 0 | 4192 | 0.000121744 | ✓ | - | - |
| r_tokenfold | AMD/Hy4-flash | fit | 1417 | 73 | 1496 | 0.0002205 | ✓ | 更贵 | provider cost |
| r_tokenfold | AMD/Hy4-flash | minify | 1477 | 131 | 1614 | 0.00024514 | ✓ | 更贵 | provider cost |
| r_tokenfold | AMD/Hy4-flash | open | 4009 | 89 | 4132 | 5.12904e-05 | ✓ | - | - |
| r_tokenfold | AMD/Hy4-flash | original | 4014 | 84 | 4104 | 4.27504e-05 | ✓ | - | - |
| r_tokenfold | AMD/Hy4-flash | terse | 4030 | 90 | 4126 | 4.66704e-05 | ✓ | - | - |
| r_tokenfold | AMD/Qwen3.8-Flash-Next | fit | 1550 | 46 | 1612 | 6.136946e-05 | ✓ | 省钱 | provider cost |
| r_tokenfold | AMD/Qwen3.8-Flash-Next | minify | 1591 | 62 | 1676 | 6.455911e-05 | ✓ | 省钱 | provider cost |
| r_tokenfold | AMD/Qwen3.8-Flash-Next | open | 4419 | 40 | 4477 | 0.00016625368 | ✓ | - | - |
| r_tokenfold | AMD/Qwen3.8-Flash-Next | original | 4424 | 50 | 4488 | 0.00016687696 | ✓ | - | - |
| r_tokenfold | AMD/Qwen3.8-Flash-Next | terse | 4441 | 47 | 4500 | 0.00016713353 | ✓ | - | - |
| r_vercel | AMD/DeepSeek-V4-Flash | fit | 816 | 0 | 819 | 0.00011508 | ✓ | 更贵 | provider cost |
| r_vercel | AMD/DeepSeek-V4-Flash | minify | 872 | 0 | 875 | 0.00012292 | ✓ | 更贵 | provider cost |
| r_vercel | AMD/DeepSeek-V4-Flash | open | 2137 | 0 | 2190 | 6.81576e-05 | ✓ | - | - |
| r_vercel | AMD/DeepSeek-V4-Flash | original | 2141 | 0 | 2144 | 5.47176e-05 | ✓ | - | - |
| r_vercel | AMD/DeepSeek-V4-Flash | terse | 2159 | 0 | 2168 | 0.00030478 | ✓ | - | - |
| r_vercel | AMD/DeepSeek-V4.1-Flash | fit | 816 | 0 | 819 | 0.00023016 | ✓ | 更贵 | provider cost |
| r_vercel | AMD/DeepSeek-V4.1-Flash | minify | 872 | 0 | 875 | 0.00024584 | ✓ | 更贵 | provider cost |
| r_vercel | AMD/DeepSeek-V4.1-Flash | open | 2137 | 0 | 2147 | 0.0001122352 | ✓ | - | - |
| r_vercel | AMD/DeepSeek-V4.1-Flash | original | 2141 | 0 | 2144 | 0.0001094352 | ✓ | - | - |
| r_vercel | AMD/DeepSeek-V4.1-Flash | terse | 2159 | 0 | 2162 | 0.0001144752 | ✓ | - | - |
| r_vercel | AMD/Hy4-flash | fit | 818 | 96 | 917 | 0.00014224 | ✓ | 更贵 | provider cost |
| r_vercel | AMD/Hy4-flash | minify | 873 | 107 | 983 | 0.00015302 | ✓ | 更贵 | provider cost |
| r_vercel | AMD/Hy4-flash | open | 2108 | 98 | 2226 | 4.71744e-05 | ✓ | - | - |
| r_vercel | AMD/Hy4-flash | original | 2112 | 113 | 2228 | 4.71744e-05 | ✓ | - | - |
| r_vercel | AMD/Hy4-flash | terse | 2129 | 103 | 2235 | 4.67544e-05 | ✓ | - | - |
| r_vercel | AMD/Qwen3.8-Flash-Next | fit | 925 | 36 | 1018 | 4.073019e-05 | ✓ | 省钱 | provider cost |
| r_vercel | AMD/Qwen3.8-Flash-Next | minify | 965 | 63 | 1068 | 4.292989e-05 | ✓ | 省钱 | provider cost |
| r_vercel | AMD/Qwen3.8-Flash-Next | open | 2319 | 37 | 2425 | 9.278752e-05 | ✓ | - | - |
| r_vercel | AMD/Qwen3.8-Flash-Next | original | 2323 | 31 | 2404 | 9.110091e-05 | ✓ | - | - |
| r_vercel | AMD/Qwen3.8-Flash-Next | terse | 2341 | 30 | 2421 | 9.168746e-05 | ✓ | - | - |
| r_whale | AMD/DeepSeek-V4-Flash | fit | 1248 | 0 | 1251 | 0.00017556 | ✓ | 省钱 | provider cost |
| r_whale | AMD/DeepSeek-V4-Flash | minify | 1620 | 0 | 1623 | 0.00022764 | ✓ | 省钱 | provider cost |
| r_whale | AMD/DeepSeek-V4-Flash | open | 4169 | 0 | 4362 | 0.000110852 | ✓ | - | - |
| r_whale | AMD/DeepSeek-V4-Flash | original | 4173 | 0 | 4176 | 0.00058506 | ✓ | - | - |
| r_whale | AMD/DeepSeek-V4-Flash | terse | 4191 | 0 | 4195 | 6.1012e-05 | ✓ | - | - |
| r_whale | AMD/DeepSeek-V4.1-Flash | fit | 1248 | 0 | 1251 | 7.01344e-05 | ✓ | 省钱 | provider cost |
| r_whale | AMD/DeepSeek-V4.1-Flash | minify | 1620 | 0 | 1624 | 0.00045584 | ✓ | 更贵 | provider cost |
| r_whale | AMD/DeepSeek-V4.1-Flash | open | 4169 | 0 | 4259 | 0.000164024 | ✓ | - | - |
| r_whale | AMD/DeepSeek-V4.1-Flash | original | 4173 | 0 | 4176 | 0.000116424 | ✓ | - | - |
| r_whale | AMD/DeepSeek-V4.1-Flash | terse | 4191 | 0 | 4195 | 0.000122024 | ✓ | - | - |
| r_whale | AMD/Hy4-flash | fit | 1219 | 137 | 1360 | 5.20856e-05 | ✓ | 省钱 | provider cost |
| r_whale | AMD/Hy4-flash | minify | 1596 | 157 | 1757 | 0.00026852 | ✓ | 更贵 | provider cost |
| r_whale | AMD/Hy4-flash | open | 4014 | 91 | 4143 | 5.36704e-05 | ✓ | - | - |
| r_whale | AMD/Hy4-flash | original | 4018 | 131 | 4153 | 5.59104e-05 | ✓ | - | - |
| r_whale | AMD/Hy4-flash | terse | 4035 | 109 | 4149 | 5.24104e-05 | ✓ | - | - |
| r_whale | AMD/Qwen3.8-Flash-Next | fit | 1335 | 85 | 1439 | 5.656742e-05 | ✓ | 省钱 | provider cost |
| r_whale | AMD/Qwen3.8-Flash-Next | minify | 1752 | 91 | 1869 | 7.280793000000001e-05 | ✓ | 省钱 | provider cost |
| r_whale | AMD/Qwen3.8-Flash-Next | open | 4423 | 38 | 4514 | 0.00016882021 | ✓ | - | - |
| r_whale | AMD/Qwen3.8-Flash-Next | original | 4427 | 89 | 4533 | 0.0001700668 | ✓ | - | - |
| r_whale | AMD/Qwen3.8-Flash-Next | terse | 4445 | 72 | 4521 | 0.00016852678 | ✓ | - | - |
| refund | AMD/DeepSeek-V4-Flash | fit | 234 | 0 | 244 | 3.556e-05 | ✓ | 省钱 | provider cost |
| refund | AMD/DeepSeek-V4-Flash | minify | 258 | 0 | 269 | 3.92e-05 | ✓ | 省钱 | provider cost |
| refund | AMD/DeepSeek-V4-Flash | open | 579 | 0 | 717 | 8.45768e-05 | ✗ | - | - |
| refund | AMD/DeepSeek-V4-Flash | original | 585 | 0 | 596 | 4.98568e-05 | ✓ | - | - |
| refund | AMD/DeepSeek-V4-Flash | terse | 601 | 0 | 628 | 5.65768e-05 | ✗ | - | - |
| refund | AMD/DeepSeek-V4.1-Flash | fit | 234 | 0 | 244 | 7.112e-05 | ✓ | - | - |
| refund | AMD/DeepSeek-V4.1-Flash | minify | - | - | - | - | ? | - | - |
| refund | AMD/DeepSeek-V4.1-Flash | open | 579 | 0 | 606 | 0.0001069936 | ✓ | - | - |
| refund | AMD/DeepSeek-V4.1-Flash | original | - | - | - | - | ? | - | - |
| refund | AMD/DeepSeek-V4.1-Flash | terse | 601 | 0 | 611 | 0.0001036336 | ✓ | - | - |
| refund | AMD/Hy4-flash | fit | 245 | 110 | 365 | 6.79e-05 | ✓ | 省钱 | provider cost |
| refund | AMD/Hy4-flash | minify | 274 | 151 | 435 | 8.344e-05 | ✓ | 省钱 | provider cost |
| refund | AMD/Hy4-flash | open | 583 | 158 | 770 | 5.49528e-05 | ✓ | - | - |
| refund | AMD/Hy4-flash | original | 589 | 150 | 749 | 0.00012726 | ✓ | - | - |
| refund | AMD/Hy4-flash | terse | 604 | 174 | 788 | 5.70528e-05 | ✓ | - | - |
| refund | AMD/Qwen3.8-Flash-Next | fit | 284 | 68 | 402 | 1.9064380000000002e-05 | ✓ | 省钱 | provider cost |
| refund | AMD/Qwen3.8-Flash-Next | minify | 313 | 170 | 687 | 3.8900000000000004e-05 | ✓ | 更贵 | provider cost |
| refund | AMD/Qwen3.8-Flash-Next | open | 628 | 37 | 761 | 3.277537e-05 | ✓ | - | - |
| refund | AMD/Qwen3.8-Flash-Next | original | 634 | 31 | 733 | 3.050211e-05 | ✓ | - | - |
| refund | AMD/Qwen3.8-Flash-Next | terse | 650 | 25 | 729 | 2.962207e-05 | ✓ | - | - |
| tax | AMD/DeepSeek-V4-Flash | fit | 227 | 0 | 241 | 3.57e-05 | ✓ | 省钱 | provider cost |
| tax | AMD/DeepSeek-V4-Flash | minify | 257 | 0 | 273 | 4.046e-05 | ✓ | 省钱 | provider cost |
| tax | AMD/DeepSeek-V4-Flash | open | 568 | 0 | 955 | 0.0001527568 | ✗ | - | - |
| tax | AMD/DeepSeek-V4-Flash | original | 573 | 0 | 587 | 8.414e-05 | ✓ | - | - |
| tax | AMD/DeepSeek-V4-Flash | terse | 590 | 0 | 612 | 5.36368e-05 | ✗ | - | - |
| tax | AMD/DeepSeek-V4.1-Flash | fit | 227 | 0 | 241 | 7.14e-05 | ✓ | 省钱 | provider cost |
| tax | AMD/DeepSeek-V4.1-Flash | minify | 257 | 0 | 271 | 7.98e-05 | ✓ | 省钱 | provider cost |
| tax | AMD/DeepSeek-V4.1-Flash | open | 568 | 0 | 599 | 0.0001061536 | ✓ | - | - |
| tax | AMD/DeepSeek-V4.1-Flash | original | 573 | 0 | 587 | 9.80336e-05 | ✓ | - | - |
| tax | AMD/DeepSeek-V4.1-Flash | terse | 590 | 0 | 614 | 0.0001083936 | ✓ | - | - |
| tax | AMD/Hy4-flash | fit | 239 | 133 | 386 | 7.462e-05 | ✓ | 省钱 | provider cost |
| tax | AMD/Hy4-flash | minify | 272 | 187 | 473 | 9.436e-05 | ✓ | 省钱 | provider cost |
| tax | AMD/Hy4-flash | open | 569 | 126 | 735 | 5.58936e-05 | ✓ | - | - |
| tax | AMD/Hy4-flash | original | 574 | 161 | 749 | 0.00012936 | ✓ | - | - |
| tax | AMD/Hy4-flash | terse | 590 | 239 | 843 | 8.31936e-05 | ✓ | - | - |
| tax | AMD/Qwen3.8-Flash-Next | fit | 276 | 71 | 412 | 2.009104e-05 | ✓ | 省钱 | provider cost |
| tax | AMD/Qwen3.8-Flash-Next | minify | 313 | 167 | 690 | 3.9119990000000004e-05 | ✓ | 更贵 | provider cost |
| tax | AMD/Qwen3.8-Flash-Next | open | 616 | 84 | 796 | 3.578196e-05 | ✓ | - | - |
| tax | AMD/Qwen3.8-Flash-Next | original | 621 | 42 | 754 | 3.251875e-05 | ✓ | - | - |
| tax | AMD/Qwen3.8-Flash-Next | terse | 638 | 46 | 789 | 3.4461910000000004e-05 | ✓ | - | - |
| timeorder | AMD/DeepSeek-V4-Flash | fit | 254 | 0 | 261 | 3.752e-05 | ✓ | 省钱 | provider cost |
| timeorder | AMD/DeepSeek-V4-Flash | minify | 258 | 0 | 265 | 3.808e-05 | ✓ | 省钱 | provider cost |
| timeorder | AMD/DeepSeek-V4-Flash | open | 605 | 0 | 702 | 7.67368e-05 | ✓ | - | - |
| timeorder | AMD/DeepSeek-V4-Flash | original | 609 | 0 | 616 | 8.722e-05 | ✓ | - | - |
| timeorder | AMD/DeepSeek-V4-Flash | terse | 627 | 0 | 634 | 5.46168e-05 | ✓ | - | - |
| timeorder | AMD/DeepSeek-V4.1-Flash | fit | 254 | 0 | 261 | 7.504e-05 | ✓ | 省钱 | provider cost |
| timeorder | AMD/DeepSeek-V4.1-Flash | minify | 258 | 0 | 265 | 7.616e-05 | ✓ | 省钱 | provider cost |
| timeorder | AMD/DeepSeek-V4.1-Flash | open | 605 | 0 | 623 | 0.00017948 | ✓ | - | - |
| timeorder | AMD/DeepSeek-V4.1-Flash | original | 609 | 0 | 616 | 0.00017444 | ✓ | - | - |
| timeorder | AMD/DeepSeek-V4.1-Flash | terse | 627 | 0 | 634 | 0.0001092336 | ✓ | - | - |
| timeorder | AMD/Hy4-flash | fit | 269 | 102 | 378 | 6.818e-05 | ✓ | 省钱 | provider cost |
| timeorder | AMD/Hy4-flash | minify | 273 | 108 | 388 | 7.042e-05 | ✓ | 省钱 | provider cost |
| timeorder | AMD/Hy4-flash | open | 610 | 179 | 807 | 6.15328e-05 | ✓ | - | - |
| timeorder | AMD/Hy4-flash | original | 614 | 137 | 758 | 0.00012628 | ✓ | - | - |
| timeorder | AMD/Hy4-flash | terse | 631 | 127 | 765 | 4.68328e-05 | ✓ | - | - |
| timeorder | AMD/Qwen3.8-Flash-Next | fit | 316 | 63 | 418 | 1.906422e-05 | ✓ | 省钱 | provider cost |
| timeorder | AMD/Qwen3.8-Flash-Next | minify | 333 | 107 | 603 | 3.2006880000000006e-05 | ✓ | 省钱 | provider cost |
| timeorder | AMD/Qwen3.8-Flash-Next | open | 665 | 71 | 806 | 3.471843e-05 | ✓ | - | - |
| timeorder | AMD/Qwen3.8-Flash-Next | original | 669 | 56 | 795 | 3.376512e-05 | ✓ | - | - |
| timeorder | AMD/Qwen3.8-Flash-Next | terse | 687 | 73 | 849 | 3.7064880000000003e-05 | ✓ | - | - |

## 边界

- 本地 approx 对中文重复文本高估约 2 倍，本表以 API usage 为准。
- 推理模型的 reasoning token 可能反向拉高成本；有 cost 字段时以供应商 cost 为优先。
- 无 cost 字段的网关只判「省 token / 更贵」（依据 total token），不宣称省钱。
- 事实答对为 expect 字段逐字匹配；同义词、改写答案计为错，偏保守。
- API 失败（含 429 限流）记为 correct=null、明细表显示 `?`，不计入答对分母；429 重试 2 次（3s/6s）后仍失败才落盘。
- 样本为合成任务，覆盖事实抽取/多跳/数字/否定/条件分支；非真实业务分布。
- 部分供应商网关因 403/429/超时未纳入本轮；换网关需重跑，不可外推。
