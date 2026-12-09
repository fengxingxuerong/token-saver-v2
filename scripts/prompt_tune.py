#!/usr/bin/env python3
"""prompt_tune.py — offline prompt-variant selector (DSPy idea, static edition).

DSPy 的核心思想是「程序化选择提示词、由评估集驱动」。本脚本只做**静态**版本：
按评估集里的 expect/forbid 关键词检查指令模板，叠加 token 成本打分。
不调用 LLM，不声称真实任务准确率提升；真实 DSPy 优化需要评估器与模型调用。

Usage:
  prompt_tune.py --variants <json|jsonl|text> --evals <jsonl|text>
                 [--budget N] [--threshold 0.6] [--strict] [--json-report] [--explain]
"""
import sys
import os
import re
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import load_input, count_tokens, receipt, print_receipt  # noqa: E402

SEP = "---VARIANT---"


def load_variants(path):
    txt = load_input(path)
    raw = txt.strip()
    if raw.startswith("["):
        data = json.loads(raw)
        return [(d.get("name", f"v{i}"), d.get("prompt", "")) for i, d in enumerate(data, 1)]
    if raw.startswith("{"):
        return [(d.get("name", f"v{i}"), d.get("prompt", ""))
                for i, d in enumerate(map(json.loads, raw.splitlines()), 1) if d]
    if SEP in txt:
        parts = [p.strip() for p in txt.split(SEP) if p.strip()]
        return [(f"v{i}", p) for i, p in enumerate(parts, 1)]
    return [("v1", txt)]


def load_evals(path):
    txt = load_input(path)
    cases = []
    for ln in txt.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        if ln.startswith("{"):
            d = json.loads(ln)
            cases.append({
                "input": d.get("input", ""),
                "expect": d.get("expect", []),
                "forbid": d.get("forbid", []),
            })
            continue
        bits = [x.strip() for x in ln.split("|")]
        if not bits or not bits[0]:
            continue
        cases.append({
            "input": bits[0],
            "expect": [x for x in bits[1].split(",") if x] if len(bits) > 1 else [],
            "forbid": [x for x in bits[2].split(",") if x] if len(bits) > 2 else [],
        })
    return cases


def render(prompt, case_input):
    if "{input}" in prompt or "{{input}}" in prompt:
        return prompt.replace("{{input}}", case_input).replace("{input}", case_input)
    return prompt + "\n\n输入：" + case_input


def score_variant(prompt, cases, budget=None):
    hits = forbids = total = 0
    detail = []
    for c in cases:
        text = render(prompt, c["input"])
        ex = c["expect"]
        h = sum(1 for t in ex if t.lower() in text.lower())
        f = sum(1 for t in c["forbid"] if t.lower() in text.lower())
        hits += h
        forbids += f
        total += len(ex)
        detail.append({"input": c["input"][:60], "expect_hits": h, "expect_total": len(ex), "forbid_hits": f})
    coverage = hits / total if total else 1.0
    penalty = forbids * 0.5 / max(1, len(cases))
    tok = count_tokens(prompt)[0]
    cost = tok / budget if budget else 0.0
    score = coverage - penalty - 0.25 * cost
    return {"tokens": tok, "coverage": round(coverage, 3), "forbid_hits": forbids,
            "score": round(score, 3), "detail": detail}


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    args = list(argv)
    variants_path = evals_path = None
    budget = threshold = None
    strict = as_json = explain = False
    for flag in ("--variants", "--evals", "--budget", "--threshold"):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
            if flag == "--variants":
                variants_path = v
            elif flag == "--evals":
                evals_path = v
            elif flag == "--budget":
                budget = int(v)
            elif flag == "--threshold":
                threshold = float(v)
    strict = "--strict" in args
    as_json = "--json-report" in args
    explain = "--explain" in args
    if not variants_path or not evals_path:
        print("error: --variants and --evals are required")
        return 1
    variants = load_variants(variants_path)
    cases = load_evals(evals_path)
    if not variants:
        print("error: no variants")
        return 1
    threshold = 0.6 if threshold is None else threshold
    ranked = []
    for name, prompt in variants:
        info = score_variant(prompt, cases, budget)
        info["name"] = name
        ranked.append(info)
    ranked.sort(key=lambda x: (-x["score"], x["tokens"], x["name"]))
    best = ranked[0]
    report = {
        "best": best["name"], "best_score": best["score"], "best_tokens": best["tokens"],
        "threshold": threshold, "cases": len(cases), "variants": len(variants),
        "ranked": [{k: v for k, v in r.items() if k != "detail"} for r in ranked],
        "mode": "static",
    }
    if as_json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print(f"[prompt-tune] static | cases={len(cases)} variants={len(variants)} threshold={threshold}")
        for r in ranked:
            flag = "OK" if r["score"] >= threshold else "LOW"
            print(f"  {r['name']:<12} score={r['score']:<6} cov={r['coverage']:<5} "
                  f"tok={r['tokens']:<5} forbid={r['forbid_hits']} {flag}")
        print(f"[best] {best['name']} score={best['score']}")
        if explain:
            for d in best["detail"]:
                print(f"  - {d['input']}: {d['expect_hits']}/{d['expect_total']} forbid={d['forbid_hits']}")
        print("[note] 静态关键词评分，非 LLM 实测准确率；真实 DSPy 需评估器+模型调用。")
        print_receipt({
            "original_tokens": sum(r["tokens"] for r in ranked),
            "final_tokens": best["tokens"],
            "saving_pct": round((1 - best["tokens"] / max(1, sum(r["tokens"] for r in ranked) / len(ranked))) * 100, 1),
            "mode": "static",
        })
    return 2 if (strict and best["score"] < threshold) else 0


if __name__ == "__main__":
    sys.exit(main())
