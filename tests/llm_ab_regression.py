#!/usr/bin/env python3
"""llm_ab_regression.py — reproducible multi-model evidence pack.

Runs original / fit / minify_docs arms on real LLM APIs, then writes:
  evidence/ab_results.json
  evidence/REPORT.md

API keys are read at runtime from an external file and NEVER written to output.

Usage:
  python tests/llm_ab_regression.py [--api-file PATH] [--out DIR]
                                    [--cases refund,tax] [--models 4]
                                    [--sleep 1.0] [--dry-run]
"""
import sys
import os
import re
import json
import time
import argparse
import datetime
import urllib.request
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import tokencore  # noqa: E402
import fit  # noqa: E402
import minify_docs  # noqa: E402

DEFAULT_API_FILE = os.environ.get("TOKEN_SAVER_API_FILE", "")

# Distinct filler paragraphs. Each section gets different text so that plain line
# dedup cannot solve the task — the benchmark must reward query-aware selection.
FILLER_POOL = (
    "退款流程需要客服初筛、财务复核与风控抽查，每个环节都可能产生等待时间。"
    "历史记录显示普通订单三到五个工作日完成，跨部门争议会明显延长。",
    "本节记录运行环境的常规约定。日常巡检按固定周期执行，日志保留策略由平台统一配置，"
    "跨部门协作需走工单系统。历史变更归档在共享目录，非关键字段在此不逐项展开。",
    "接口的调用方需要提前申请配额，审批通过后由平台侧下发凭证。"
    "配额按季度复核，未使用的部分不会自动结转到下一个周期。",
    "监控告警分为提示、警告、严重三档，不同档位对应不同的值班响应时限。"
    "告警静默窗口需要提前登记，临时静默最长不超过两小时。",
    "文档维护遵循谁修改谁负责的原则，评审通过后由作者合并。"
    "过期内容在季度清理时统一归档，保留索引但不进入默认搜索结果。",
    "灰度阶段按比例逐步放量，每一步都需要观察至少一个完整业务周期。"
    "观察期内出现回滚阈值的触发条件时，发布流程自动中止并通知值班人。",
    "权限模型采用角色继承，基础角色不可直接授予外部账号。"
    "临时提权需要双人审批，到期后自动回收，回收记录进入审计日志。",
    "数据保留策略按数据类型区分，核心业务数据长期保留，调试日志按月清理。"
    "导出操作需要登记用途，导出文件在交付后由接收方自行销毁。",
    "变更窗口固定在每周二和周四的夜间时段，紧急修复可以走加急流程。"
    "加急流程需要值班负责人确认，并在事后补齐完整的评审记录。",
    "依赖升级遵循最小版本原则，安全补丁优先于功能更新。"
    "升级前需要在预发环境完成一轮回归，回归用例由模块负责人维护。",
    "容量规划按历史峰值的百分位估算，留出足够的冗余应对突发流量。"
    "扩容申请需要附带压测报告，压测场景应当覆盖真实业务的比例分布。",
    "知识库条目按主题归档，同一主题下的条目保持口径一致。"
    "发现口径冲突时以最新评审结论为准，旧结论保留但标注为已废弃。",
)


def _filler(idx):
    return FILLER_POOL[idx % len(FILLER_POOL)]


def _ctx(title, sections, fact):
    """Realistic context: every distractor paragraph differs, fact sits in the middle."""
    parts = ["# " + title, _filler(0), _filler(1)]
    idx = 2
    for name in sections:
        parts += ["## " + name, _filler(idx), _filler(idx + 1), _filler(idx + 2)]
        idx += 3
    parts.append(fact)
    for name in reversed(sections):
        parts += ["## " + name + " 续", _filler(idx), _filler(idx + 1)]
        idx += 2
    parts += ["## 备注", _filler(idx), _filler(idx + 1)]
    return "\n\n".join(parts)


CASES = {
    # --- original two: kept byte-identical for comparability with v2 evidence ---
    "refund": {
        "context": "\n\n".join([
            "# 项目背景", _filler(0), _filler(1), _filler(2),
            "## 退款规则", _filler(3), _filler(4), _filler(5), _filler(6),
            "订单 ORD-7K42 的退款审核人是李工，截止日期 2026-12-31。",
            _filler(7), _filler(8), _filler(9), _filler(10),
            "## 其他说明", _filler(11), _filler(0), _filler(1),
        ]),
        "question": "订单 ORD-7K42 的退款审核人是谁？截止日期是哪天？只回答姓名和日期。",
        "query": "ORD-7K42 退款审核人 截止日期",
        "expect": ["李工", "2026-12-31"],
    },
    "tax": {
        "context": "\n\n".join([
            "# 税务模块说明", _filler(2), _filler(3), _filler(4),
            "## 变更记录", _filler(5), _filler(6), _filler(7), _filler(8),
            "函数 calc_tax 的税率常量是 0.13，生效日期 2026-07-01，复核人 陈工。",
            _filler(9), _filler(10), _filler(11), _filler(0),
            "## 部署备注", _filler(1), _filler(2), _filler(3),
        ]),
        "question": "函数 calc_tax 的税率常量、生效日期、复核人分别是什么？只回答三个值。",
        "query": "calc_tax 税率常量 生效日期 复核人",
        "expect": ["0.13", "2026-07-01", "陈工"],
    },
    # --- added 10: distinct task shapes, exact-match answers ---
    "deploy": {
        "context": _ctx("灰度发布配置", ["网络", "策略"],
                        "服务 deploy-api 的灰度端口是 8443，回滚阈值 5%，值班人 周工。"),
        "question": "服务 deploy-api 的灰度端口、回滚阈值、值班人分别是什么？只回答三个值。",
        "query": "deploy-api 灰度端口 回滚阈值 值班人",
        "expect": ["8443", "5%", "周工"],
    },
    "auth": {
        "context": _ctx("管理接口鉴权", ["请求约定", "权限"],
                        "接口 /admin/export 的鉴权头是 X-Auth-Token，角色要求 auditor，超时 30s。"),
        "question": "接口 /admin/export 的鉴权头和角色要求是什么？只回答两个值。",
        "query": "/admin/export 鉴权头 角色要求",
        "expect": ["X-Auth-Token", "auditor"],
    },
    "db": {
        "context": _ctx("数据库拓扑", ["连接", "归档"],
                        "从库 replica-02 监听端口 3307，库名 order_db，归档表 t_archive_2026。"),
        "question": "从库 replica-02 的端口、库名、归档表分别是什么？只回答三个值。",
        "query": "replica-02 监听端口 库名 归档表",
        "expect": ["3307", "order_db", "t_archive_2026"],
    },
    "neg": {
        "context": _ctx("集群伸缩策略", ["容量", "审批"],
                        "集群 cluster-n 的自动扩缩容状态为关闭，扩容需人工审批，审批人 孙工。"),
        "question": "集群 cluster-n 的自动扩缩容状态是什么？审批人是谁？只回答两个值。",
        "query": "cluster-n 自动扩缩容状态 审批人",
        "expect": ["关闭", "孙工"],
    },
    "multihop": {
        "context": _ctx("工单流转", ["分派", "人员"],
                        "工单 TK-118 的处理人是赵工。赵工的员工号是 E-7749。"),
        "question": "工单 TK-118 处理人的员工号是什么？只回答员工号。",
        "query": "TK-118 处理人 员工号",
        "expect": ["E-7749"],
    },
    "code": {
        "context": _ctx("签名实现", ["常量", "轮换"],
                        "函数 verify_sig 的盐常量 SALT 为 s3cr7，算法 HS256，密钥轮换周期 90 天。"),
        "question": "函数 verify_sig 的盐常量、算法、轮换周期分别是什么？只回答三个值。",
        "query": "verify_sig 盐常量 算法 密钥轮换周期",
        "expect": ["s3cr7", "HS256", "90"],
    },
    "timeorder": {
        "context": _ctx("窗口排期", ["第一批", "第二批"],
                        "窗口 W1 开始 2026-01-05，窗口 W2 开始 2026-03-18，窗口 W3 开始 2026-02-02。"),
        "question": "W1、W2、W3 三个窗口中最早的开始日期是什么？只回答日期。",
        "query": "W1 W2 W3 窗口 开始日期 最早",
        "expect": ["2026-01-05"],
    },
    "domains": {
        "context": _ctx("出口白名单", ["域名", "生效"],
                        "白名单包含三个域名：alpha.example.com、beta.example.com、gamma.example.com。"),
        "question": "白名单的三个域名是什么？只回答三个域名。",
        "query": "出口白名单 域名",
        "expect": ["alpha.example.com", "beta.example.com", "gamma.example.com"],
    },
    "conditional": {
        "context": _ctx("重试路由", ["返回码", "队列"],
                        "当 retry_code=429 时走退避队列 backoff-q，当 retry_code=500 时走立即重试。当前 retry_code=429。"),
        "question": "当前 retry_code 下走哪个队列？只回答队列名。",
        "query": "retry_code 429 队列 退避",
        "expect": ["backoff-q"],
    },
    "callback": {
        "context": _ctx("回调协议", ["路径", "参数"],
                        "回调 callback 的 path 是 /hook/v2/notify，参数名 event_id，签名算法 SHA-256。"),
        "question": "回调 callback 的 path、参数名、签名算法分别是什么？只回答三个值。",
        "query": "callback path 参数名 签名算法",
        "expect": ["/hook/v2/notify", "event_id", "SHA-256"],
    },
}


def is_correct(answer, case):
    """Exact substring match, with optional alternative answer forms.

    Some facts have more than one valid surface form (1k vs 1000); without
    expect_alt a semantically correct reply is scored wrong.
    """
    if all(t in answer for t in case["expect"]):
        return True
    for alt in case.get("expect_alt", []):
        if all(t in answer for t in alt):
            return True
    return False


def leaked_cases(pool=None):
    """Cases whose query already contains an expected answer.

    The query feeds query-aware scoring, so a leaked answer lets the compressor
    keep the fact for free and makes the fact-preservation gate meaningless.
    """
    out = []
    for name, case in (pool or CASES).items():
        hit = [t for t in case["expect"] if t in case["query"]]
        if hit:
            out.append(f"{name}:{','.join(hit)}")
    return out


def _doc_case(doc, question, query, expect, expect_alt=None):
    """Case built from a real document shipped with the skill, not synthetic filler."""
    with open(os.path.join(ROOT, "references", doc), encoding="utf-8") as fh:
        case = {"context": fh.read(), "question": question,
                "query": query, "expect": expect}
    if expect_alt:
        case["expect_alt"] = expect_alt
    return case


# Real-document cases: facts scattered through an actual file, so the compression
# ratio reflects real prose density instead of generated padding.
REAL_CASES = {
    "r_llmlingua": _doc_case(
        "GITHUB_FUSION.md",
        "LLMLingua 声称的最高压缩倍率是多少？只回答数字和单位。",
        "LLMLingua 压缩倍率", ["20x"]),
    "r_sqz": _doc_case(
        "GITHUB_FUSION.md",
        "sqz 的平均压缩率是多少？只回答百分比。",
        "sqz 平均压缩率", ["24.7%"]),
    "r_aider": _doc_case(
        "GITHUB_FUSION.md",
        "aider 的 repo map 默认 token 上限是多少？只回答数值。",
        "aider repo map 默认上限", ["1k"], [["1000"]]),
    "r_whale": _doc_case(
        "GITHUB_FUSION.md",
        "Whale 宣称的 prompt cache 命中率是多少？只回答百分比。",
        "Whale prompt cache 命中率", ["98%"]),
    "r_tokenfold": _doc_case(
        "GITHUB_FUSION.md",
        "tokenfold 的许可证是什么？只回答许可证名称。",
        "tokenfold 许可证", ["Apache-2.0"]),
    "r_mcp": _doc_case(
        "techniques.md",
        "每个未使用的 MCP server 每轮注入多少 token？只回答数值。",
        "未使用 MCP server 注入 token", ["18k"], [["18,000"], ["18000"]]),
    "r_vercel": _doc_case(
        "techniques.md",
        "Vercel 研究中，纳入压缩文档索引后的评估通过率是多少？只回答百分比。",
        "Vercel 评估通过率", ["100%"]),
    "r_code": _doc_case(
        "techniques.md",
        "compress_code.py 的实测压缩率是多少？只回答百分比。",
        "compress_code 实测压缩率", ["53.3%"]),
}

ALL_CASES = {**CASES, **REAL_CASES}


def load_endpoints(path):
    """Load OpenAI-compatible endpoints from a local JSON config.

    Config format (keys stay in memory, never written to evidence):
      {
        "endpoints": [
          {"name": "provider/model-label", "base": "https://.../chat/completions",
           "model": "model-id", "keys": ["sk-..."]}
        ]
      }

    Each endpoint needs base, model and at least one key. `name` is optional
    and defaults to the model id. No vendor-specific parsing is performed.
    """
    if not path or not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    # Malformed configs (null / number / string) must degrade to "no endpoints",
    # not crash with a TypeError mid-regression.
    if isinstance(cfg, dict):
        items = cfg.get("endpoints", [])
    elif isinstance(cfg, list):
        items = cfg
    else:
        items = []
    if not isinstance(items, list):
        items = []
    out = []
    for ep in items:
        if not isinstance(ep, dict):
            continue
        base = str(ep.get("base", "")).strip()
        model = str(ep.get("model", "")).strip()
        keys = ep.get("keys") or ([ep["key"]] if ep.get("key") else [])
        keys = [str(k).strip() for k in keys if str(k).strip()]
        if not (base and model and keys):
            continue
        out.append({
            "name": str(ep.get("name", model)).strip(),
            "base": base, "model": model, "key": keys[0], "keys": keys,
        })
    return out


def call_api(ep, prompt, max_tokens=512, retries=2):
    payload = {
        "model": ep["model"],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
    }
    keys = ep.get("keys") or [ep["key"]]
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            ep["base"],
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": "Bearer " + keys[attempt % len(keys)],
                     "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < retries:
                time.sleep(3 * (attempt + 1))  # 3s, 6s
                continue
            raise


OUTPUT_STYLE = "回答格式：只给结论，不要解释，不要复述问题，不加开场白和结束语。"
COMPRESS_ARMS = ("fit", "minify")
OUTPUT_ARMS = ("open", "terse")
ARMS = COMPRESS_ARMS


def open_question(q):
    """Drop the built-in length constraint.

    Every case question already ends with 只回答…, so the reply is minimal before
    any style instruction is added and output compression cannot be measured.
    """
    return re.sub(r"只回答[^。？]*[。？]?", "", q).strip()


def build_arms(case, output_arm=False, min_overlap=0.0, line_ctx=None):
    ctx = case["context"]
    base_t, _ = tokencore.count_tokens(ctx)
    budget = max(60, int(base_t * 0.35))
    fit_ctx, _, _ = fit.build_output(ctx, budget=budget, query=case["query"])
    min_ctx, _ = minify_docs.build(ctx, budget=budget, query=case["query"])
    arms = {
        "original": ctx,
        "fit": fit_ctx,
        "minify": min_ctx,
    }
    if min_overlap:
        # Same budget and query, but stop once kept content stops adding query
        # overlap. Isolates the pruning effect against the plain fit arm.
        arms["fit_pruned"] = fit.build_output(
            ctx, budget=budget, query=case["query"], min_overlap=min_overlap,
            line_ctx=line_ctx)[0]
    if output_arm:
        # open and terse share the context and the open-ended question, so the
        # completion-token delta between them isolates the style instruction.
        arms["open"] = ctx + "\n\n" + open_question(case["question"])
        arms["terse"] = arms["open"] + "\n\n" + OUTPUT_STYLE
    return arms, base_t, budget


def run(api_file, out_dir, case_names, max_models, sleep_s, dry_run=False, progress=False,
        output_arm=False, only_arms=None, min_overlap=0.0, line_ctx=None):
    endpoints = load_endpoints(api_file)[:max_models]
    arms_cache = {name: build_arms(ALL_CASES[name], output_arm, min_overlap, line_ctx)
                  for name in case_names}
    results = []
    for case_name in case_names:
        case = ALL_CASES[case_name]
        arms, base_t, budget = arms_cache[case_name]
        if only_arms:
            arms = {k: v for k, v in arms.items() if k in only_arms}
        for ep in endpoints:
            raws = {}
            for arm, ctx in arms.items():
                rec = {"case": case_name, "model": ep["name"], "arm": arm,
                       "local_approx_tokens": tokencore.count_tokens(ctx)[0]}
                if dry_run:
                    rec.update({"skipped": True})
                    results.append(rec)
                    continue
                try:
                    # open/terse already carry their own question in the arm text.
                    prompt = ctx if arm in OUTPUT_ARMS else ctx + "\n\n" + case["question"]
                    resp = call_api(ep, prompt)
                    raws[arm] = resp
                    usage = tokencore.usage_summary(resp)
                    msg = ((resp.get("choices") or [{}])[0].get("message", {}) or {})
                    full = str(msg.get("content") or "").strip().replace("\n", " ")
                    rec.update({
                        "prompt_tokens": usage["prompt_tokens"],
                        "completion_tokens": usage["completion_tokens"],
                        "reasoning_tokens": usage["reasoning_tokens"],
                        "total_tokens": usage["total_tokens"],
                        "cost": usage["cost"],
                        "cost_source": usage["cost_source"],
                        "answer": full[:120],
                        # Judge on the full reply: a verbose arm can put the fact
                        # past the 120-char storage truncation.
                        "correct": is_correct(full, case),
                    })
                except Exception as exc:
                    rec["error"] = str(exc)[:160]
                    rec["correct"] = None  # API failure is not a wrong answer
                results.append(rec)
                if progress:
                    print(f"[{case_name}/{ep['name']}/{arm}] "
                          f"{rec.get('error') or 'ok'}", file=sys.stderr, flush=True)
                time.sleep(sleep_s)
            if raws and "original" in raws:
                for arm in ARMS:
                    if arm not in raws:
                        continue
                    rc = tokencore.compare_usage(raws["original"], raws[arm])
                    for r in results:
                        if r["case"] == case_name and r["model"] == ep["name"] and r["arm"] == arm:
                            r["verdict"] = rc["verdict"]
                            r["basis"] = rc["basis"]
                            r["reasoning_delta"] = rc["reasoning_delta"]
                            r["cost_saved"] = rc["cost_saved"]
                            r["prompt_saving_pct"] = rc["prompt_saving_pct"]
                            r["total_saved"] = rc["total_saved"]
        # Checkpoint after each case: a long run that gets killed must not lose
        # every call it already paid for.
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "checkpoint.json"), "w", encoding="utf-8") as fh:
            json.dump({"cases": case_names, "models": [e["name"] for e in endpoints],
                       "results": results}, fh, ensure_ascii=False)
    return results, [ep["name"] for ep in endpoints], base_t, budget


def make_report(results, models, generated_at):
    ok = [r for r in results if r.get("correct") is True]
    cases = sorted({r["case"] for r in results})
    cost_arms = [r for r in results if r.get("basis", "").startswith("provider cost")]
    nocost_arms = [r for r in results if r.get("basis", "").startswith("total_tokens")]
    errors = [r for r in results if r.get("error")]
    answerable = [r for r in results if r.get("correct") is not None]
    err_kinds = {}
    for r in errors:
        k = r["error"][:40]
        err_kinds[k] = err_kinds.get(k, 0) + 1
    err_text = ", ".join(f"{k}×{n}" for k, n in sorted(err_kinds.items())) or "-"
    rate = round(len(ok) / len(answerable) * 100, 1) if answerable else 0.0
    out_saving = _median_output_saving(results)
    arm_names = sorted({r["arm"] for r in results})
    lines = [
        "# token-saver 自动回归证据包",
        "",
        f"生成时间：{generated_at}",
        f"模型：{', '.join(models)}",
        f"用例：{', '.join(cases)}（{len(cases)} 个）× {len(arm_names)} 臂",
        "说明：key 在运行时读取，未写入本报告；prompt / total / cost 三种口径分开统计，不可相加。",
        "",
        "## 汇总",
        "",
        f"- API 成功：{len(answerable)}/{len(results)}；失败：{len(errors)}（{err_text}）",
        f"- 成功调用中答对：{len(ok)}/{len(answerable)}（{rate}%）",
        f"- prompt 节省中位数：{_median_saving(results, 'prompt_tokens')}%",
        f"- total 节省中位数：{_median_saving(results, 'total_tokens')}%",
        (f"- 输出（completion）节省中位数：{out_saving}%（terse 臂 vs open 臂，按模型配对）"
         if out_saving is not None else
         ("- 输出（completion）节省：open/terse 臂已启用但无可用 usage 配对"
          if any(r["arm"] == "terse" for r in results) else
          "- 输出（completion）节省：未测（加 --output-arm 才跑 open/terse 臂）")),
        f"- 供应商 cost 判定（{len(cost_arms)} 条）：{_verdict_counts(results, 'provider cost')}",
        f"- 无 cost 判定（{len(nocost_arms)} 条，仅按 total token，不宣称省钱）："
        f"{_verdict_counts(results, 'total_tokens')}",
        "",
        "## 明细",
        "",
        "| 用例 | 模型 | 方式 | prompt | reasoning | total | cost | 答对 | 判定 | 依据 |",
        "|---|---|---|---:|---:|---:|---:|---|---|---|",
    ]
    for r in results:
        mark = "✓" if r.get("correct") is True else ("✗" if r.get("correct") is False else "?")
        lines.append(
            f"| {r['case']} | {r['model']} | {r['arm']} | "
            f"{r.get('prompt_tokens', '-')} | {r.get('reasoning_tokens', '-')} | "
            f"{r.get('total_tokens', '-')} | {r.get('cost', '-')} | "
            f"{mark} | {r.get('verdict', '-')} | "
            f"{r.get('basis', '-')} |"
        )
    lines += [
        "",
        "## 边界",
        "",
        "- 本地 approx 对中文重复文本高估约 2 倍，本表以 API usage 为准。",
        "- 推理模型的 reasoning token 可能反向拉高成本；有 cost 字段时以供应商 cost 为优先。",
        "- 无 cost 字段的网关只判「省 token / 更贵」（依据 total token），不宣称省钱。",
        "- 事实答对为 expect 字段逐字匹配；同义词、改写答案计为错，偏保守。",
        "- API 失败（含 429 限流）记为 correct=null、明细表显示 `?`，不计入答对分母；429 重试 2 次（3s/6s）后仍失败才落盘。",
        "- 样本为合成任务，覆盖事实抽取/多跳/数字/否定/条件分支；非真实业务分布。",
        "- 部分供应商网关因 403/429/超时未纳入本轮；换网关需重跑，不可外推。",
        "",
    ]
    return "\n".join(lines)


def _median_saving(results, field):
    """Median saving %, each arm paired against the original from the same model.

    Pairing by (case, model) matters: prompt token counts differ per model, so a
    single shared baseline would attribute another model's original to every arm.
    """
    orig = {(r["case"], r["model"]): r[field]
            for r in results if r["arm"] == "original" and r.get(field)}
    vals = []
    for r in results:
        if r["arm"] not in ARMS or not r.get(field):
            continue
        b = orig.get((r["case"], r["model"]))
        if b:
            vals.append(round((b - r[field]) / b * 100, 1))
    vals.sort()
    return vals[len(vals) // 2] if vals else 0.0


def _median_output_saving(results):
    """Median completion-token saving of terse vs open, paired by (case, model).

    Both arms share context and question, so the delta isolates the style
    instruction. Returns None when the arms were not run.
    """
    base = {(r["case"], r["model"]): r["completion_tokens"]
            for r in results if r["arm"] == "open" and r.get("completion_tokens")}
    vals = []
    for r in results:
        if r["arm"] != "terse" or not r.get("completion_tokens"):
            continue
        b = base.get((r["case"], r["model"]))
        if b:
            vals.append(round((b - r["completion_tokens"]) / b * 100, 1))
    if not vals:
        return None
    vals.sort()
    return vals[len(vals) // 2]


def _rate(num, den):
    return round(num / den * 100, 1) if den else 0.0


def _verdict_counts(results, basis=None):
    counts = {}
    for r in results:
        if basis is not None and not r.get("basis", "").startswith(basis):
            continue
        v = r.get("verdict", "-")
        counts[v] = counts.get(v, 0) + 1
    return ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "-"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--api-file", default=DEFAULT_API_FILE,
                    help="JSON config of OpenAI-compatible endpoints; "
                         "defaults to $TOKEN_SAVER_API_FILE")
    ap.add_argument("--out", default=os.path.join(ROOT, "evidence"))
    ap.add_argument("--cases", default=None)
    ap.add_argument("--real", action="store_true",
                    help="default to the real-document cases instead of the synthetic ones")
    ap.add_argument("--models", type=int, default=4)
    ap.add_argument("--sleep", type=float, default=1.0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--progress", action="store_true", help="per-call status to stderr")
    ap.add_argument("--output-arm", action="store_true",
                    help="add a terse-output arm to measure output compression")
    ap.add_argument("--arms", default=None,
                    help="only run these arms, e.g. minify (verdicts need original)")
    ap.add_argument("--min-overlap", type=float, default=0.0,
                    help="add a fit_pruned arm that stops at this query-overlap floor")
    ap.add_argument("--line-ctx", type=int, default=None,
                    help="line-level extraction for fit_pruned, neighbours kept per hit")
    args = ap.parse_args(argv)
    pool = REAL_CASES if args.real else CASES
    spec = args.cases if args.cases is not None else ",".join(pool)
    cases = [x.strip() for x in spec.split(",") if x.strip() in ALL_CASES]
    if not cases:
        print("error: no valid cases")
        return 1
    if not args.dry_run and not load_endpoints(args.api_file):
        print("error: no endpoints loaded. Pass --api-file <config.json> "
              "or set TOKEN_SAVER_API_FILE. See README 'Endpoints config'.")
        return 2
    os.makedirs(args.out, exist_ok=True)
    generated_at = datetime.datetime.now().isoformat(timespec="seconds")
    results, models, base_t, budget = run(args.api_file, args.out, cases,
                                           args.models, args.sleep, args.dry_run,
                                           args.progress, args.output_arm,
                                           set(args.arms.split(",")) if args.arms else None,
                                           args.min_overlap, args.line_ctx)
    payload = {
        "generated_at": generated_at,
        "models": models,
        "cases": cases,
        "budget_ratio": 0.35,
        "output_arm": args.output_arm,
        "results": results,
        "summary": {
            "case_count": len(cases),
            "correct": sum(1 for r in results if r.get("correct") is True),
            "answerable": sum(1 for r in results if r.get("correct") is not None),
            "api_errors": sum(1 for r in results if r.get("error")),
            "correct_rate_pct": _rate(sum(1 for r in results if r.get("correct") is True),
                                      sum(1 for r in results if r.get("correct") is not None)),
            "total": len(results),
            "median_prompt_saving_pct": _median_saving(results, "prompt_tokens"),
            "median_total_saving_pct": _median_saving(results, "total_tokens"),
            "median_output_saving_pct": _median_output_saving(results),
            "verdicts_by_cost": _verdict_counts(results, "provider cost"),
            "verdicts_by_total": _verdict_counts(results, "total_tokens"),
        },
        "caveat": "keys never stored; approx overestimates CJK; reasoning may reverse cost.",
    }
    with open(os.path.join(args.out, "ab_results.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(args.out, "REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write(make_report(results, models, generated_at))
    print(json.dumps({"results": len(results), "out": os.path.abspath(args.out),
                      "summary": payload["summary"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
