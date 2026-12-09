#!/usr/bin/env python3
"""stats_gate.py — paired statistical gate for A/B regression evidence.

Reads evidence/ab_results.json (produced by tests/llm_ab_regression.py) and
answers one question with statistics instead of intuition:
  "Is the prompt-token saving real, or could it be noise?"

Methods (stdlib only, no numpy/scipy):
  - exact two-sided sign test on paired original-vs-arm deltas
  - bootstrap 95% CI for the median saving
  - per-arm verdict distribution + reasoning-inflation counterexamples

Usage:
  python scripts/stats_gate.py [evidence/ab_results.json] [--out DIR] [--json-report]
"""
import sys
import os
import json
import math
import random
import argparse
import datetime

ARMS = ("fit", "minify")


def paired_diffs(results, arm, field="prompt_tokens"):
    """Return (before - after) for every (case, model) with both arms present."""
    by_key = {}
    for r in results:
        if r.get("error") or r.get(field) is None:
            continue
        key = (r.get("case"), r.get("model"))
        by_key.setdefault(key, {})[r.get("arm")] = r[field]
    diffs = []
    for key, arms in sorted(by_key.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        if "original" in arms and arm in arms:
            diffs.append(float(arms["original"] - arms[arm]))
    return diffs


def sign_test(diffs):
    """Exact two-sided binomial sign test. Ties are dropped."""
    pos = sum(1 for d in diffs if d > 0)
    neg = sum(1 for d in diffs if d < 0)
    ties = sum(1 for d in diffs if d == 0)
    n = pos + neg
    if n == 0:
        return {"positive": pos, "negative": neg, "ties": ties, "n": 0,
                "p_two_sided": None, "significant": False}
    k = min(pos, neg)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    p = min(1.0, 2 * tail)
    return {"positive": pos, "negative": neg, "ties": ties, "n": n,
            "p_two_sided": p, "significant": p < 0.05}


def median(values):
    s = sorted(values)
    n = len(s)
    if not n:
        return 0.0
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def bootstrap_ci(values, iters=5000, seed=7, alpha=0.05):
    """Bootstrap CI for the median with a fixed seed (reproducible)."""
    if not values:
        return {"low": 0.0, "high": 0.0, "iters": iters, "seed": seed}
    rng = random.Random(seed)
    n = len(values)
    meds = []
    for _ in range(iters):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        meds.append(median(sample))
    meds.sort()
    lo = meds[int(alpha / 2 * iters)]
    hi = meds[min(iters - 1, int((1 - alpha / 2) * iters))]
    return {"low": round(lo, 2), "high": round(hi, 2),
            "iters": iters, "seed": seed}


def verdict_counts(results, arm):
    counts = {}
    for r in results:
        if r.get("arm") != arm or not r.get("verdict"):
            continue
        v = r["verdict"]
        counts[v] = counts.get(v, 0) + 1
    return counts


def reasoning_counterexamples(results):
    """Rows where the verdict is 更贵 and reasoning went up."""
    out = []
    for r in results:
        if r.get("verdict") != "更贵":
            continue
        out.append({
            "case": r.get("case"), "model": r.get("model"), "arm": r.get("arm"),
            "reasoning_delta": r.get("reasoning_delta"),
            "prompt_tokens": r.get("prompt_tokens"), "cost": r.get("cost"),
        })
    return out


def analyze(results, iters=5000, seed=7):
    arms = {}
    for arm in ARMS:
        diffs = paired_diffs(results, arm)
        arms[arm] = {
            "n_pairs": len(diffs),
            "mean_saved": round(sum(diffs) / len(diffs), 1) if diffs else 0.0,
            "median_saved": median(diffs),
            "min_saved": min(diffs) if diffs else 0.0,
            "max_saved": max(diffs) if diffs else 0.0,
            "sign_test": sign_test(diffs),
            "bootstrap_ci_median": bootstrap_ci(diffs, iters=iters, seed=seed),
            "verdicts": verdict_counts(results, arm),
        }
    return {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "method": "exact two-sided sign test on paired deltas; bootstrap median CI (stdlib only)",
        "arms": arms,
        "reasoning_counterexamples": reasoning_counterexamples(results),
        "interpretation": (
            "sign test p<0.05 => saving is unlikely to be chance; "
            "CI is for median prompt-token saving, not for cost."
        ),
    }


def make_report(stats):
    lines = [
        "# token-saver A/B 统计门禁",
        "",
        f"生成时间：{stats['generated_at']}",
        f"方法：{stats['method']}",
        "",
        "## 配对符号检验（original vs arm，prompt token）",
        "",
        "| 臂 | 配对数 | 正/负/平 | 均值节省 | 中位节省 | 95% CI(中位) | p(双尾) | 显著 |",
        "|---|---:|---|---:|---:|---|---:|---|",
    ]
    for arm in ARMS:
        a = stats["arms"][arm]
        st = a["sign_test"]
        ci = a["bootstrap_ci_median"]
        lines.append(
            f"| {arm} | {a['n_pairs']} | {st['positive']}/{st['negative']}/{st['ties']} | "
            f"{a['mean_saved']} | {a['median_saved']} | "
            f"[{ci['low']}, {ci['high']}] | {st['p_two_sided']} | "
            f"{'✓' if st['significant'] else '✗'} |"
        )
    lines += [
        "",
        "## 成本判定分布",
        "",
    ]
    for arm in ARMS:
        vc = stats["arms"][arm]["verdicts"]
        lines.append(f"- {arm}: " + ", ".join(f"{k}={v}" for k, v in sorted(vc.items())))
    lines += [
        "",
        "## reasoning 反例（判定「更贵」）",
        "",
    ]
    ce = stats["reasoning_counterexamples"]
    if ce:
        lines.append("| 用例 | 模型 | 臂 | reasoning Δ | prompt | cost |")
        lines.append("|---|---|---|---:|---:|---:|")
        for c in ce:
            lines.append(
                f"| {c['case']} | {c['model']} | {c['arm']} | "
                f"{c['reasoning_delta']} | {c['prompt_tokens']} | {c['cost']} |"
            )
    else:
        lines.append("- 无")
    lines += [
        "",
        "## 边界",
        "",
        "- 符号检验只判「方向是否一致」，不量化幅度；幅度看均值/CI。",
        "- CI 为 prompt token 中位节省，不等于成本节省；成本以供应商 cost 字段为准。",
        "- API 失败（correct=null）的配对不计入。",
        "- 显著性阈值 p<0.05；样本小（n<8）时 p 难以显著，勿过度解读。",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("results", nargs="?",
                    default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                         "evidence", "ab_results.json"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--json-report", action="store_true")
    ap.add_argument("--iters", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args(argv)
    with open(args.results, encoding="utf-8") as fh:
        data = json.load(fh)
    stats = analyze(data["results"], iters=args.iters, seed=args.seed)
    out_dir = args.out or os.path.dirname(os.path.abspath(args.results))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "stats.json"), "w", encoding="utf-8") as fh:
        json.dump(stats, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "STATS.md"), "w", encoding="utf-8") as fh:
        fh.write(make_report(stats))
    if args.json_report:
        print(json.dumps(stats, ensure_ascii=False))
    else:
        for arm in ARMS:
            a = stats["arms"][arm]
            st = a["sign_test"]
            print(f"[{arm}] pairs={a['n_pairs']} median={a['median_saved']} "
                  f"significant={st['significant']} p={st['p_two_sided']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
