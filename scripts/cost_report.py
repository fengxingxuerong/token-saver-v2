#!/usr/bin/env python3
"""cost_report.py — honest cost ledger from real API usage (v2.1).

Existing receipts only count prompt tokens. This tool compares two real API
responses / usage dicts and reports prompt, completion, reasoning, total and
provider cost deltas. Verdict prefers cost; falls back to total tokens with an
explicit non-cost label. Currency/unit stays as the provider reported it.

Usage:
  cost_report.py <before.json|inline-json> <after.json|inline-json> [--json-report] [--note TEXT]
"""
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import load_input, compare_usage, usage_summary  # noqa: E402


def _fmt_cost(v):
    return "n/a" if v is None else f"{v:.10g}"


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    args = list(argv)
    note = ""
    if "--note" in args:
        i = args.index("--note")
        note = args[i + 1]
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    as_json = "--json-report" in args
    args = [a for a in args if a != "--json-report"]
    if len(args) < 2:
        print("error: need before.json and after.json")
        return 1
    try:
        before = json.loads(load_input(args[0]))
        after = json.loads(load_input(args[1]))
    except Exception as e:
        print(f"error: invalid JSON: {e}")
        return 1
    rc = compare_usage(before, after)
    if note:
        rc["user_note"] = note
    if as_json:
        print(json.dumps(rc, ensure_ascii=False))
        return 0
    b, a = rc["before"], rc["after"]
    print(f"[cost-report] verdict={rc['verdict']} basis={rc['basis']}")
    print(f"  prompt    {b['prompt_tokens']}->{a['prompt_tokens']} "
          f"(saved {rc['prompt_saved']}, {rc['prompt_saving_pct']}%)")
    print(f"  completion {b['completion_tokens']}->{a['completion_tokens']} "
          f"(delta {rc['completion_delta']:+d})")
    print(f"  reasoning  {b['reasoning_tokens']}->{a['reasoning_tokens']} "
          f"(delta {rc['reasoning_delta']:+d})")
    print(f"  total      {b['total_tokens']}->{a['total_tokens']} "
          f"(saved {rc['total_saved']})")
    print(f"  cost       {_fmt_cost(b['cost'])}->{_fmt_cost(a['cost'])} "
          f"(saved {_fmt_cost(rc['cost_saved'])}, "
          f"{'n/a' if rc['cost_saving_pct'] is None else str(rc['cost_saving_pct']) + '%'})")
    print("  " + rc["note"])
    if note:
        print("  note: " + note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
