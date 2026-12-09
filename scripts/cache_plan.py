#!/usr/bin/env python3
"""cache_plan.py — stable-prefix cache planning (Whale idea + official provider profiles).

Profiles are documented snapshots, NOT a price quote. Override with --discount /
--write-mult and re-check the provider's current rate card before quoting savings.

Usage:
  cache_plan.py <prompt> [<prompt> ...] [--provider P] [--ttl T]
                [--discount D] [--write-mult M] [--calls N]
                [--split-marker '---'] [--prefix-lines N] [--json-report]
  cache_plan.py --list-profiles

Profiles (checked 2026-12-07):
  generic        d=0.10  write=1.25  ttl=5m    fallback heuristic
  anthropic      d=0.10  write=1.25  ttl=5m    1h write=2.0; exact prefix
  openai         d=0.10  write=1.00  ttl=30m   GPT-6: up to 90% off cached input
  deepseek-flash d=0.02  write=1.00  ttl=auto  prefix from token 0; 64t unit
  deepseek-pro   d=0.033 write=1.00  ttl=auto  same caching, different rate
"""
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import (  # noqa: E402
    load_input, count_tokens, longest_common_prefix, print_receipt,
)

PROFILES = {
    "generic": {
        "discount": 0.10, "write_mult": 1.25, "write_1h": 1.25, "ttl": "5m",
        "note": "经验默认值，非任何供应商报价。",
    },
    "anthropic": {
        "discount": 0.10, "write_mult": 1.25, "write_1h": 2.0, "ttl": "5m",
        "note": "官方：5m 写入 1.25x / 1h 写入 2x / 命中 0.1x；需 100% 相同前缀。",
    },
    "openai": {
        "discount": 0.10, "write_mult": 1.00, "write_1h": 1.00, "ttl": "30m",
        "note": "GPT-6 官方：命中最高 90% 折扣、30 分钟内复用；无独立写入溢价。",
    },
    "deepseek-flash": {
        "discount": 0.02, "write_mult": 1.00, "write_1h": 1.00, "ttl": "auto",
        "note": "官方价目：命中 $0.003 / 未命中 $0.15（闲时）；自动磁盘缓存。",
    },
    "deepseek-pro": {
        "discount": 0.0333, "write_mult": 1.00, "write_1h": 1.00, "ttl": "auto",
        "note": "官方价目：命中 $0.022 / 未命中 $0.66（闲时）；自动磁盘缓存。",
    },
}


def resolve(provider="generic", ttl=None, discount=None, write_mult=None):
    if provider not in PROFILES:
        raise ValueError(f"unknown provider: {provider}")
    p = PROFILES[provider]
    use_ttl = ttl or p["ttl"]
    d = p["discount"] if discount is None else discount
    w = p["write_1h"] if (use_ttl == "1h" and provider == "anthropic" and write_mult is None) else p["write_mult"]
    if write_mult is not None:
        w = write_mult
    return d, w, use_ttl, p["note"]


def split_one(text, marker=None, prefix_lines=None):
    if prefix_lines:
        lines = text.splitlines()
        return "\n".join(lines[:prefix_lines]), "\n".join(lines[prefix_lines:])
    if marker and marker in text:
        a, b = text.split(marker, 1)
        return a, b
    return "", text


def build(prompts, discount=None, write_mult=None, calls=None,
          marker=None, prefix_lines=None, provider="generic", ttl=None):
    if not prompts:
        raise ValueError("no prompts")
    d, w, use_ttl, note = resolve(provider, ttl, discount, write_mult)
    if len(prompts) > 1:
        stable = longest_common_prefix(prompts)
        dynamics = [p[len(stable):] if p.startswith(stable) else p for p in prompts]
    else:
        stable, dynamics = split_one(prompts[0], marker, prefix_lines)
    n = calls or len(dynamics)
    p_tokens = count_tokens(stable)[0]
    d_tokens = [count_tokens(x)[0] for x in dynamics]
    d_avg = sum(d_tokens) / max(1, len(d_tokens))
    cycles = max(1, (n + len(d_tokens) - 1) // len(d_tokens))
    uncached = sum(p_tokens + x for x in (d_tokens * cycles)[:n])
    cached = p_tokens * w + d_tokens[0]
    for i in range(1, n):
        cached += p_tokens * d + d_tokens[i % len(d_tokens)]
    saved = uncached - cached
    lines = [
        f"[cache-plan] provider={provider} ttl={use_ttl} prompts={len(prompts)} calls={n} "
        f"stable_prefix_tokens={p_tokens} dynamic_avg={d_avg:.0f} "
        f"discount={d} write_mult={w}",
        "[stable-prefix] " + (stable.strip()[:300] if stable.strip() else "(none)"),
    ]
    for i, x in enumerate(dynamics[:4], 1):
        lines.append(f"[dynamic-{i}] {x.strip()[:180]}")
    lines.append(
        f"[estimate] uncached≈{uncached:.0f}t cached≈{cached:.0f}t saved≈{saved:.0f}t "
        f"({saved / uncached * 100:.1f}%)" if uncached else "[estimate] n/a"
    )
    lines.append("[note] " + note + " 前缀需逐字一致；参数可覆盖，报价前核对当前价目。")
    return "\n".join(lines), {
        "prompts": len(prompts), "calls": n, "prefix_tokens": p_tokens,
        "dynamic_tokens": [round(x) for x in d_tokens],
        "uncached_tokens": round(uncached), "cached_tokens": round(cached),
        "saved_tokens": round(saved), "discount": d, "write_mult": w,
        "provider": provider, "ttl": use_ttl, "profile_note": note,
    }


def profile_table():
    rows = ["| profile | discount | write | ttl | note |", "|---|---:|---:|---|---|"]
    for k, p in PROFILES.items():
        rows.append(f"| {k} | {p['discount']} | {p['write_mult']} | {p['ttl']} | {p['note']} |")
    return "\n".join(rows)


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    if "--list-profiles" in argv:
        print(profile_table())
        return 0
    args = list(argv)
    discount = write_mult = None
    calls = None
    marker = prefix_lines = None
    provider, ttl = "generic", None
    for flag in ("--provider", "--ttl", "--discount", "--write-mult", "--calls",
                 "--split-marker", "--prefix-lines"):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
            if flag == "--provider":
                provider = v
            elif flag == "--ttl":
                ttl = v
            elif flag == "--discount":
                discount = float(v)
            elif flag == "--write-mult":
                write_mult = float(v)
            elif flag == "--calls":
                calls = int(v)
            elif flag == "--split-marker":
                marker = v
            elif flag == "--prefix-lines":
                prefix_lines = int(v)
    prompts = [load_input(a) for a in args if not a.startswith("--")]
    try:
        out, info = build(prompts, discount, write_mult, calls, marker, prefix_lines,
                          provider, ttl)
    except ValueError as e:
        print(f"error: {e}")
        return 1
    info["mode"] = "estimate"
    if "--json-report" in args:
        print(json.dumps(info, ensure_ascii=False))
    else:
        print(out)
        print()
        print_receipt({
            "original_tokens": info["uncached_tokens"],
            "final_tokens": info["cached_tokens"],
            "saving_pct": round(info["saved_tokens"] / info["uncached_tokens"] * 100, 1)
            if info["uncached_tokens"] else 0.0,
            "mode": "estimate",
            "prefix_tokens": info["prefix_tokens"],
        })
    return 0


if __name__ == "__main__":
    sys.exit(main())
