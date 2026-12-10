#!/usr/bin/env python3
"""gate.py — one-shot quality gate for token-saver v2.

Run:
  python tests/gate.py

Checks (each is a separate, named gate):
  G1 unittest          — all tests pass under -W error::ResourceWarning
  G2 skill budget      — SKILL.md stays under 1000 approx tokens
  G3 script coverage   — every scripts/*.py is imported by test_all.py
  G4 fact preservation — all CASES expect tokens survive fit/minify
  G5 evidence sanity   — ab_results.json has no keys, summary is self-consistent
  G6 statistical gate  — sign test significant for both arms on real evidence
  G7 no query leak     — no CASES query contains an expected answer
  G8 prose recall      — plain-prose facts survive query-guided compression
  G9 code integrity    — compressed code still parses (indentation preserved)
  G10 symbol safety    — 不支持 is never rewritten to 不✓

Exit 0 only if all gates pass. No external services contacted.
"""
import os
import sys
import re
import json
import subprocess
import argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tests"))


def gate_unittest():
    proc = subprocess.run(
        [sys.executable, "-W", "error::ResourceWarning",
         os.path.join(ROOT, "tests", "test_all.py")],
        cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    out = proc.stdout + proc.stderr
    m = re.search(r"Ran (\d+) tests", out)
    n = m.group(1) if m else "?"
    ok = proc.returncode == 0
    return ok, f"{n} tests, rc={proc.returncode}", out if not ok else ""


def gate_skill_budget():
    import selfcheck
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        selfcheck.main([ROOT])
    m = re.search(r"SKILL\.md\s+(\d+)", buf.getvalue())
    n = int(m.group(1)) if m else -1
    return n > 0 and n < 1000, f"SKILL.md={n} tokens", buf.getvalue()


def gate_script_coverage():
    import glob
    scripts = {os.path.basename(p)[:-3] for p in glob.glob(os.path.join(ROOT, "scripts", "*.py"))
               if not os.path.basename(p).startswith("_")}
    with open(os.path.join(ROOT, "tests", "test_all.py"), encoding="utf-8") as fh:
        text = fh.read()
    imported = set(re.findall(r"^import (\w+)", text, re.M))
    missing = sorted(scripts - imported)
    covered = scripts - set(missing)
    return not missing, f"{len(covered)}/{len(scripts)} imported", ",".join(missing)


def gate_fact_preservation():
    import llm_ab_regression as m
    lost = []
    for name, case in m.CASES.items():
        arms, _, _ = m.build_arms(case)
        for arm, ctx in arms.items():
            for token in case["expect"]:
                if token not in ctx:
                    lost.append(f"{name}/{arm}/{token}")
    return not lost, f"{len(m.CASES)} cases", ",".join(lost)


def gate_evidence_sanity():
    import stats_gate  # noqa: F401  (ensures module imports cleanly)
    import glob
    path = os.path.join(ROOT, "evidence", "ab_results.json")
    if not os.path.exists(path):
        return False, "missing ab_results.json", ""
    with open(path, encoding="utf-8") as fh:
        raw = fh.read()
    data = json.loads(raw)
    results = data.get("results", [])
    keys_leaked = bool(re.search(r"sk-[0-9a-f]{32,}|rc-[0-9a-f]{20,}", raw))
    summary = data.get("summary", {})
    expected_correct = sum(1 for r in results if r.get("correct") is True)
    consistent = summary.get("correct") == expected_correct and summary.get("total") == len(results)
    # Every shipped evidence file must be credential-free, not just the primary one.
    leaked_files = []
    scanned = 1
    for p in sorted(glob.glob(os.path.join(ROOT, "evidence", "*.json"))):
        if os.path.abspath(p) == os.path.abspath(path):
            continue
        scanned += 1
        try:
            body = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if re.search(r"sk-[0-9a-f]{32,}|rc-[0-9a-f]{20,}", body):
            leaked_files.append(os.path.basename(p))
    ok = (not keys_leaked and not leaked_files and consistent and len(results) > 0)
    return ok, f"{len(results)} rows, {scanned} files, keys_leaked={keys_leaked}", ",".join(leaked_files)


def gate_statistics():
    import stats_gate
    path = os.path.join(ROOT, "evidence", "ab_results.json")
    if not os.path.exists(path):
        return False, "missing evidence", ""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    stats = stats_gate.analyze(data["results"], iters=500, seed=7)
    sig = {arm: stats["arms"][arm]["sign_test"]["significant"] for arm in ("fit", "minify")}
    return all(sig.values()), f"fit={sig['fit']}, minify={sig['minify']}", json.dumps(sig)


def gate_no_query_leak():
    import llm_ab_regression as m
    leaked = m.leaked_cases()
    return not leaked, f"{len(m.CASES)} cases", ",".join(leaked)


def gate_prose_recall():
    """Prose facts carry no anchor tokens, so is_anchor_line cannot protect them.

    They survive only through query overlap, which is why the query term has to
    outweigh structural density in quality_score.
    """
    import fit
    import tokencore
    corpus = ""
    for name in ("GITHUB_FUSION.md", "techniques.md"):
        p = os.path.join(ROOT, "references", name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                corpus += fh.read() + "\n\n"
    facts = [
        ("该流程的负责人是王经理，审批走线上工单。", "这个流程的负责人是谁"),
        ("历史数据显示周三下午的响应速度最快。", "什么时候响应速度最快"),
        ("团队约定所有沟通记录必须保留三个月。", "沟通记录要保留多久"),
        ("遇到账号异常时应先联系平台客服处理。", "账号异常了怎么办"),
    ]
    ctx = corpus
    for i, (fact, _) in enumerate(facts):
        ctx += f"## 补充说明 {i}\n\n{fact}\n\n" + "本节记录常规约定，日常巡检按固定周期执行。\n\n" * 20
    budget = int(tokencore.count_tokens(ctx)[0] * 0.35)
    with_q = sum(1 for fact, q in facts
                 if fact in fit.build_output(ctx, budget=budget, query=q)[0])
    no_q = sum(1 for fact, q in facts
               if fact in fit.build_output(ctx, budget=budget, query="")[0])
    detail = f"query={with_q}/{len(facts)} no-query={no_q}/{len(facts)}"
    return with_q == len(facts), detail, ""


CODE_SAMPLE = (
    "def classify(n):\n"
    "    if n > 0:\n"
    "        return \"positive\"\n"
    "    elif n < 0:\n"
    "        return \"negative\"\n"
    "    return \"zero\"\n"
)


def gate_code_integrity():
    """Indentation is semantics.

    Found by blind test: fit.py stripped every line's leading whitespace, so a
    compressed Python body no longer parsed while the receipt still claimed a
    saving. Nothing in G1-G8 covered this, so it survived four review rounds.
    """
    import ast
    import fit
    import compress_text
    variants = {}
    for level in ("strong", "extreme"):
        variants[f"fit-{level}"] = fit.build_output(
            CODE_SAMPLE, budget=None, query="", level=level)[0]
        variants[f"text-{level}"] = compress_text.compress_text(CODE_SAMPLE, level)
    bad = []
    for name, out in variants.items():
        body = out.split("\n", 1)[1] if out.startswith("[fit]") else out
        try:
            ast.parse(body)
        except SyntaxError as exc:
            bad.append(f"{name}@L{exc.lineno}")
    fenced = fit.build_output("```python\n" + CODE_SAMPLE + "```\n",
                              budget=None, query="", level="extreme")[0]
    if "        return \"positive\"" not in fenced:
        bad.append("fit-fenced:indent-lost")
    return not bad, f"{len(variants) + 1} variants", ",".join(bad)


def gate_symbol_safety():
    """A symbol table must not rewrite a word it is embedded in.

    Found by blind test: 不支持 -> 不✓ and 错误码 -> ✗码. Both invert or garble the
    meaning, and no receipt field can reveal it.
    """
    import fit
    import compress_text
    probe = "不支持这个方案，错误码是500。"
    bad = []
    for name, out in (
        ("compress_text", compress_text.compress_text(probe, "extreme")),
        ("fit", fit.build_output(probe, budget=None, query="", level="extreme")[0]),
    ):
        if "不支持" not in out:
            bad.append(f"{name}:lost")
        if "不✓" in out or "✗码" in out:
            bad.append(f"{name}:split")
    return not bad, "2 scripts", ",".join(bad)


GATES = [
    ("G1", "unittest", gate_unittest),
    ("G2", "skill budget", gate_skill_budget),
    ("G3", "script coverage", gate_script_coverage),
    ("G4", "fact preservation", gate_fact_preservation),
    ("G5", "evidence sanity", gate_evidence_sanity),
    ("G6", "statistical gate", gate_statistics),
    ("G7", "no query leak", gate_no_query_leak),
    ("G8", "prose recall", gate_prose_recall),
    ("G9", "code integrity", gate_code_integrity),
    ("G10", "symbol safety", gate_symbol_safety),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    rows = []
    for gid, name, fn in GATES:
        try:
            ok, detail, extra = fn()
        except Exception as exc:
            ok, detail, extra = False, f"EXC {type(exc).__name__}", str(exc)
        rows.append({"id": gid, "name": name, "pass": ok, "detail": detail, "extra": extra})
    lines = [f"{r['id']} {'PASS' if r['pass'] else 'FAIL'}  {r['name']:20s} {r['detail']}"
             for r in rows]
    all_ok = all(r["pass"] for r in rows)
    lines.append(f"\nGATE: {'PASS' if all_ok else 'FAIL'} ({sum(1 for r in rows if r['pass'])}/{len(rows)})")
    if args.json:
        print(json.dumps({"pass": all_ok, "gates": rows}, ensure_ascii=False, indent=2))
    else:
        print("\n".join(lines))
        for r in rows:
            if not r["pass"] and r["extra"]:
                print(f"\n-- {r['id']} detail --\n{r['extra'][:2000]}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
