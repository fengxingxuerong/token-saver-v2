#!/usr/bin/env python3
"""ledger.py — cumulative savings report for token-saver.

Usage:
  ledger.py [report] [--json] [--days N] [--price X] [--ledger PATH] [--reset]

Every fit / minify_docs / pack_repo run appends one row to
`~/.token-saver/ledger.jsonl`. Rows hold counts only — the text that was
compressed is never stored. A single receipt scrolls away; this answers
"has it actually been saving anything this month?".

  --days N    only count rows from the last N days
  --price X   also estimate money at X 元 per 1M input tokens
  --reset     truncate the ledger (asks nothing; use deliberately)
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import ledger_path  # noqa: E402


def load(path):
    """Tolerant reader: a corrupt or hand-edited line must not kill the report."""
    rows = []
    if not os.path.isfile(path):
        return rows
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    except OSError:
        pass
    return rows


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def summarize(rows, days=None):
    if days:
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        rows = [r for r in rows if str(r.get("ts", "")) >= cutoff]
    orig = sum(_num(r.get("orig")) for r in rows)
    final = sum(_num(r.get("final")) for r in rows)
    saved = orig - final
    tools = {}
    for r in rows:
        tools[str(r.get("tool", "?"))] = tools.get(str(r.get("tool", "?")), 0) + 1
    return {
        "calls": len(rows),
        "orig": int(orig),
        "final": int(final),
        "saved": int(saved),
        "pct": round(saved / orig * 100, 1) if orig else 0.0,
        "tools": dict(sorted(tools.items(), key=lambda kv: -kv[1])),
    }


def render(s, price=None, days=None):
    if not s["calls"]:
        return "[ledger] 还没有记录。用 fit / minify_docs / pack_repo 压一次就会自动记账。"
    scope = f"最近 {days} 天" if days else "累计"
    lines = [f"[ledger] {scope} {s['calls']} 次压缩",
             f"  原始   {s['orig']:>10,} tokens",
             f"  压缩后 {s['final']:>10,} tokens",
             f"  省下   {s['saved']:>10,} tokens ({s['pct']}%)"]
    if price:
        money = s["saved"] / 1_000_000 * price
        lines.append(f"  按 ¥{price}/M 估算 ≈ ¥{money:.4f}")
    tools = " / ".join(f"{k} {v}" for k, v in s["tools"].items())
    lines.append(f"  按工具：{tools}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", default="report", choices=["report"])
    ap.add_argument("--days", type=int, default=0)
    ap.add_argument("--price", type=float, default=0.0,
                    help="元 per 1M input tokens, for a money estimate")
    ap.add_argument("--ledger", default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args(argv)

    path = args.ledger or ledger_path()
    if args.reset:
        try:
            open(path, "w", encoding="utf-8").close()
            print(f"cleared: {path}")
        except OSError as exc:
            print(f"cannot clear {path}: {exc}", file=sys.stderr)
            return 1
        return 0

    rows = load(path)
    summary = summarize(rows, args.days or None)
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(render(summary, args.price or None, args.days or None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
