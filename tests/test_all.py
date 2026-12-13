#!/usr/bin/env python3
"""token-saver v2 self-tests (stdlib unittest). Run: python tests/test_all.py"""
import os
import sys
import io
import ast
import json
import tempfile
import subprocess
import unittest
from contextlib import redirect_stdout, redirect_stderr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, ROOT)
# Tests must never append to the user's real savings ledger.
os.environ.setdefault("TOKEN_SAVER_NO_LOG", "1")

import tokencore  # noqa: E402
import fit  # noqa: E402
import ref_dedup  # noqa: E402
import repo_map  # noqa: E402
import pack_repo  # noqa: E402
import cache_plan  # noqa: E402
import compress_text  # noqa: E402
import compress_code  # noqa: E402
import estimate_tokens  # noqa: E402
import index_docs  # noqa: E402
import prune_check  # noqa: E402
import selfcheck  # noqa: E402
import stats_gate  # noqa: E402
import prompt_tune  # noqa: E402
import minify_docs  # noqa: E402
import cost_report  # noqa: E402
import session_trim  # noqa: E402
import hook_precompact  # noqa: E402
import hook_prompt_guard  # noqa: E402
import install_hooks  # noqa: E402
import context_audit  # noqa: E402
import ledger  # noqa: E402
import install as installer  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llm_ab_regression  # noqa: E402


class TestCore(unittest.TestCase):
    def test_count_tokens_mode(self):
        n, mode = tokencore.count_tokens("token saver 中文测试 123")
        self.assertGreater(n, 0)
        self.assertIn(mode, ("real", "approx"))

    def test_query_terms(self):
        terms = tokencore.term_set("SQL 注入 payload")
        self.assertTrue(any("sql" in t for t in terms))

    def test_lcp_char_fallback_for_single_line(self):
        # Blind-test found: line-level LCP returned "" for single-line prompts
        # differing only in a trailing number, silently losing cache savings.
        a, b = "请分析退款流程，预算2000", "请分析退款流程，预算3000"
        self.assertEqual(tokencore.longest_common_prefix([a, b]), "请分析退款流程，预算")
        self.assertEqual(tokencore.longest_common_prefix(["hello world 1", "hello world 2"]), "hello world ")
        self.assertEqual(tokencore.longest_common_prefix(["abc def", "xyz uvw"]), "")
        self.assertEqual(tokencore.longest_common_prefix(["a\nb\nc", "a\nb\nd"]), "a\nb")

    def test_cache_plan_detects_single_line_prefix(self):
        prompts = ["请分析退款流程，预算2000", "请分析退款流程，预算3000"]
        _, rc = cache_plan.build(prompts, discount=0.1)
        self.assertGreater(rc["prefix_tokens"], 0)
        self.assertGreater(rc["saved_tokens"], 0)


class TestFit(unittest.TestCase):
    TEXT = """# 漏洞 A\n\nSQL 注入 payload 见 /api?id=1，返回 500 状态码，2026-12-07 复现成功。\n\n普通描述文字没有锚点也没有关键信息，可以删掉。\n\n# 漏洞 B\n\n文件上传绕过：Content-Type: image/png，路径 /upload.php，状态码 200。\n\n再写一段无关紧要的填充内容，用于测试预算裁剪是否生效。\n"""

    def test_budget_and_receipt(self):
        out, kept, dropped = fit.build_output(self.TEXT, budget=180, query="SQL 注入")
        n, _ = tokencore.count_tokens(out)
        self.assertLessEqual(n, 180)
        self.assertGreater(kept, 0)
        self.assertIn("SQL", out)

    def test_budget_expression(self):
        base, _ = tokencore.count_tokens(self.TEXT)
        self.assertEqual(fit.parse_budget(f"+{base}", self.TEXT), base * 2)
        self.assertEqual(fit.parse_budget("*0.5", self.TEXT), max(1, int(base * 0.5)))

    def test_strict_exit_code(self):
        with redirect_stdout(io.StringIO()):
            rc = fit.main([self.TEXT, "--budget", "1", "--strict", "--json-report"])
        self.assertEqual(rc, 2)

    def test_ratio_mode(self):
        out, kept, dropped = fit.build_output(self.TEXT, None, "", 0.4, "strong", None)
        self.assertIn("kept", out)
        self.assertGreater(kept, 0)


class TestRefDedup(unittest.TestCase):
    def test_roundtrip_exact(self):
        long = "GET /api/v1/endpoint?param=value HTTP/1.1 200 OK " * 3
        text = "line one\n" + long + "\nline three\n" + long + "\n"
        packed, n = ref_dedup.pack(text, min_len=60)
        self.assertEqual(n, 1)
        self.assertLess(len(packed), len(text) * 2)
        self.assertEqual(ref_dedup.expand(packed), text)

    def test_receipt_has_ref_token_cost(self):
        long = "POST /api/v2/orders with bearer token and json body " * 4
        buf = io.StringIO()
        with redirect_stdout(buf):
            ref_dedup.main(["pack", "x\n" + long + "\ny\n" + long + "\n",
                            "--min-len", "40", "--json-report"])
        import json as _json
        rc = _json.loads(buf.getvalue())
        self.assertGreaterEqual(rc["ref_token_cost"], 0)


class TestRepoMap(unittest.TestCase):
    def test_extracts_symbols_and_respects_budget(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "demo.py"), "w", encoding="utf-8") as f:
                f.write("from os import path\nclass Demo:\n    def run(self, a, b=1):\n        return a\n")
            out, kept, total = repo_map.build(d, budget=300, query="demo")
            self.assertEqual(total, 1)
            self.assertGreaterEqual(kept, 1)
            self.assertIn("Demo", out)
            self.assertIn("run", out)


class TestPackRepo(unittest.TestCase):
    def test_ignore_and_budget(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".git"))
            with open(os.path.join(d, ".git", "secret"), "w", encoding="utf-8") as f:
                f.write("SHOULD_NOT_APPEAR")
            with open(os.path.join(d, "a.md"), "w", encoding="utf-8") as f:
                f.write("# A\nhello world\n")
            with open(os.path.join(d, "b.py"), "w", encoding="utf-8") as f:
                f.write("def f():\n    return 1\n")
            out, kept, total, original = pack_repo.build(d, budget=200, query="a")
            self.assertNotIn("SHOULD_NOT_APPEAR", out)
            self.assertLessEqual(kept, total)
            self.assertIn("tree:", out)

    def test_gbk_file_is_packed_not_silently_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "legacy.md")
            with open(p, "wb") as f:
                f.write("# 旧制度\n审批人是王经理。\n".encode("gbk"))
            out = pack_repo.build(d, budget=500)[0]
            self.assertIn("王经理", out)


class TestCachePlan(unittest.TestCase):
    def test_common_prefix(self):
        sysprompt = "\n".join(f"rule {i}: keep the output deterministic and short." for i in range(20))
        p1 = sysprompt + "\nquestion one"
        p2 = sysprompt + "\nquestion two"
        out, info = cache_plan.build([p1, p2], discount=0.1, write_mult=1.25)
        self.assertGreater(info["prefix_tokens"], 0)
        self.assertGreater(info["saved_tokens"], 0)
        self.assertIn("[cache-plan]", out)

    def test_cli_does_not_treat_flags_as_prompts(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cache_plan.main(["rule 1: keep short", "rule 1: keep short\nq: sql", "--json-report"])
        info = json.loads(buf.getvalue())
        self.assertEqual(rc, 0)
        self.assertEqual(info["prompts"], 2)


class TestProviderProfiles(unittest.TestCase):
    def test_deepseek_profile_discount(self):
        sysprompt = "\n".join(f"rule {i}: keep deterministic short output." for i in range(15))
        _, info = cache_plan.build([sysprompt + "\nq1", sysprompt + "\nq2"],
                                   provider="deepseek-flash")
        self.assertAlmostEqual(info["discount"], 0.02)
        self.assertEqual(info["provider"], "deepseek-flash")

    def test_anthropic_1h_write(self):
        _, info = cache_plan.build(["a", "b"], provider="anthropic", ttl="1h")
        self.assertEqual(info["write_mult"], 2.0)
        self.assertEqual(info["ttl"], "1h")

    def test_list_profiles(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cache_plan.main(["--list-profiles"])
        self.assertEqual(rc, 0)
        self.assertIn("deepseek-flash", buf.getvalue())


class TestPackStrict(unittest.TestCase):
    def test_strict_fails_when_budget_unmet(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.md"), "w", encoding="utf-8") as f:
                f.write("# A\n" + ("long content " * 120))
            buf = io.StringIO()
            with redirect_stdout(buf), redirect_stderr(io.StringIO()):
                rc = pack_repo.main([d, "--budget", "1", "--strict", "--json-report"])
            self.assertEqual(rc, 2)


class TestPromptTune(unittest.TestCase):
    def test_selects_best_variant(self):
        with tempfile.TemporaryDirectory() as d:
            vp = os.path.join(d, "variants.json")
            ep = os.path.join(d, "evals.jsonl")
            with open(vp, "w", encoding="utf-8") as f:
                json.dump([
                    {"name": "bad", "prompt": "写一段话"},
                    {"name": "good", "prompt": "结论先行|结构化输出|删寒暄|输入：{input}"},
                ], f, ensure_ascii=False)
            with open(ep, "w", encoding="utf-8") as f:
                f.write(json.dumps({"input": "总结", "expect": ["结论先行", "结构化输出"], "forbid": []}, ensure_ascii=False) + "\n")
            with redirect_stdout(io.StringIO()):
                rc = prompt_tune.main(["--variants", vp, "--evals", ep, "--json-report"])
            self.assertEqual(rc, 0)
            buf = io.StringIO()
            with redirect_stdout(buf):
                prompt_tune.main(["--variants", vp, "--evals", ep, "--json-report"])
            info = json.loads(buf.getvalue())
            self.assertEqual(info["best"], "good")


class TestMinifyDocs(unittest.TestCase):
    def test_structured_output_and_budget(self):
        text = "# 漏洞A\n\n- payload: /api?id=1\n- 状态码 500\n\n# 漏洞B\n\n- 上传绕过 /upload.php\n"
        out, rc = minify_docs.build(text, budget=300, query="漏洞")
        self.assertIn("D001", out)
        self.assertIn("[DECODE]", out)
        self.assertLessEqual(rc["final_tokens"], 300)


class TestCostReport(unittest.TestCase):
    BEFORE = {"usage": {
        "prompt_tokens": 642, "completion_tokens": 112, "total_tokens": 754,
        "completion_tokens_details": {"reasoning_tokens": 97},
        "cost": 8.36e-6,
    }}
    AFTER = {"usage": {
        "prompt_tokens": 315, "completion_tokens": 395, "total_tokens": 710,
        "completion_tokens_details": {"reasoning_tokens": 380},
        "cost": 2.99e-5,
    }}

    def test_usage_summary_extracts_reasoning_and_cost(self):
        s = tokencore.usage_summary(self.BEFORE)
        self.assertEqual(s["reasoning_tokens"], 97)
        self.assertAlmostEqual(s["cost"], 8.36e-6)

    def test_verdict_prefers_cost(self):
        rc = tokencore.compare_usage(self.BEFORE, self.AFTER)
        self.assertEqual(rc["verdict"], "更贵")
        self.assertEqual(rc["prompt_saved"], 327)
        self.assertEqual(rc["reasoning_delta"], 283)
        self.assertLess(rc["cost_saved"], 0)

    def test_verdict_saving_case(self):
        after = {"usage": {"prompt_tokens": 228, "completion_tokens": 10,
                           "total_tokens": 238, "cost": 6.94e-5}}
        rc = tokencore.compare_usage({"usage": {"prompt_tokens": 615,
            "completion_tokens": 10, "total_tokens": 625, "cost": 1.78e-4}}, after)
        self.assertEqual(rc["verdict"], "省钱")

    def test_fallback_without_cost(self):
        rc = tokencore.compare_usage(
            {"usage": {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}},
            {"usage": {"prompt_tokens": 50, "completion_tokens": 10, "total_tokens": 60}})
        self.assertEqual(rc["verdict"], "省 token")
        self.assertIn("no cost field", rc["basis"])

    def test_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cost_report.main([json.dumps(self.BEFORE), json.dumps(self.AFTER)])
        self.assertEqual(rc, 0)
        self.assertIn("更贵", buf.getvalue())


class TestSessionTrim(unittest.TestCase):
    def test_read_only_budgeted_index(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "CLAUDE.md"), "w", encoding="utf-8") as f:
                f.write("# Rules\n\n- keep short\n- no filler\n")
            with open(os.path.join(d, "MEMORY.md"), "w", encoding="utf-8") as f:
                f.write("# Memory\n\n- project token-saver\n")
            out, rc = session_trim.build(d, budget=300)
            self.assertIn("CLAUDE.md", out)
            self.assertTrue(rc["read_only"])
            self.assertLessEqual(rc["final_tokens"], 300)
            self.assertGreaterEqual(rc["files"], 1)


class TestRegressionHarness(unittest.TestCase):
    def test_malformed_endpoint_config_degrades_to_empty(self):
        # Blind test found: a JSON null / scalar crashed load_endpoints with
        # TypeError mid-regression. Malformed config must mean "no endpoints".
        with tempfile.TemporaryDirectory() as d:
            for name, content in (("null", "null"), ("num", "123"),
                                  ("str", '"hello"'),
                                  ("badtype", '{"endpoints": "oops"}')):
                p = os.path.join(d, name + ".json")
                with open(p, "w", encoding="utf-8") as f:
                    f.write(content)
                self.assertEqual(llm_ab_regression.load_endpoints(p), [], name)

    def test_dry_run_writes_evidence_without_keys(self):
        with tempfile.TemporaryDirectory() as d:
            api = os.path.join(d, "endpoints.json")
            fake1 = "sk-" + "a" * 64
            fake2 = "rc-" + "b" * 32
            cfg = {"endpoints": [
                {"name": "vendor-a/model-x", "base": "https://a.example/v1/chat/completions",
                 "model": "model-x", "keys": [fake1]},
                {"name": "vendor-b/model-y", "base": "https://b.example/v1/chat/completions",
                 "model": "model-y", "keys": [fake2]},
            ]}
            with open(api, "w", encoding="utf-8") as f:
                json.dump(cfg, f)
            out = os.path.join(d, "evidence")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = llm_ab_regression.main(["--api-file", api, "--out", out,
                                             "--cases", "refund", "--models", "2",
                                             "--dry-run"])
            self.assertEqual(rc, 0)
            jp = os.path.join(out, "ab_results.json")
            rp = os.path.join(out, "REPORT.md")
            self.assertTrue(os.path.exists(jp) and os.path.exists(rp))
            with open(jp, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertGreater(data["summary"]["total"], 0)
            with open(rp, encoding="utf-8") as fh:
                report = fh.read()
            self.assertNotIn("sk-", report)
            self.assertNotIn("rc-", report)


class TestLegacyScript(unittest.TestCase):
    def test_compress_text(self):
        raw = "需要注意的是，这是一段测试文本。\n需要注意的是，这是一段测试文本。\n\n"
        out = compress_text.compress_text(raw, "strong")
        self.assertLess(len(out), len(raw))


class TestEstimateTokens(unittest.TestCase):
    def test_count_modes_and_empty(self):
        for text in ("", "hello", "中文测试"):
            n, mode = estimate_tokens.count_tokens(text)
            self.assertIsInstance(n, int)
            self.assertIn(mode, ("real", "approx"))
        self.assertEqual(estimate_tokens.count_tokens("")[0], 0)

    def test_load_file_vs_literal(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write("hello world")
            self.assertEqual(estimate_tokens.load(p), "hello world")
            self.assertEqual(estimate_tokens.load("no-such-file"), "no-such-file")

    def test_gbk_and_bom_are_read_as_content(self):
        # Blind test found: GBK file made load_input return the PATH STRING,
        # so fit silently compressed a filename instead of the document.
        with tempfile.TemporaryDirectory() as d:
            gbk = os.path.join(d, "gbk.txt")
            with open(gbk, "wb") as f:
                f.write("退款审批人是王经理".encode("gbk"))
            bom = os.path.join(d, "bom.txt")
            with open(bom, "wb") as f:
                f.write(b"\xef\xbb\xbf" + "审批人王经理\n".encode("utf-8"))
            for path in (gbk, bom):
                self.assertNotEqual(tokencore.load_input(path), path)
                self.assertIn("王经理", tokencore.load_input(path))
                self.assertNotIn("\ufeff", tokencore.load_input(path))
                self.assertIn("王经理", compress_text.load(path))
                self.assertIn("王经理", estimate_tokens.load(path))

    def test_cli_comparison(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            estimate_tokens.main()  # no args -> usage, no crash
        self.assertIn("用法", buf.getvalue())


class TestCompressCode(unittest.TestCase):
    def test_py_comment_not_in_string(self):
        src = 'url = "http://a#b"\n# real comment\nx = 1  # tail\n'
        out = compress_code.compress_code(src, "py")
        self.assertIn('http://a#b', out)
        self.assertNotIn('real comment', out)
        self.assertNotIn('tail', out)

    def test_js_block_and_line_comments(self):
        src = 'const s = "a//b";\n/* block\ncomment */\n// line\nlet x = 1;\n'
        out = compress_code.compress_code(src, "js")
        self.assertIn('a//b', out)
        self.assertNotIn('block', out)
        self.assertNotIn('line', out)
        self.assertIn('let x = 1;', out)

    def test_js_template_literal_and_regex_not_comments(self):
        src = ("const v = `a ${1 + 2} // keep`;\n"
               "const re = /https?:\\/\\//; // tail\n"
               "const q = a / b / c; // division\n// gone\n")
        out = compress_code.compress_code(src, "js")
        self.assertIn("// keep", out)
        self.assertIn("/https?:\\/\\//", out)
        self.assertIn("a / b / c", out)
        self.assertNotIn("tail", out)
        self.assertNotIn("gone", out)

    def test_go_raw_string_not_comment(self):
        out = compress_code.compress_code("s := `raw // keep\nline`\n// gone\n", "go")
        self.assertIn("// keep", out)
        self.assertNotIn("gone", out)

    def test_py_triple_quoted_hash_kept(self):
        src = 't = """say "hi" # not comment\nline2"""\nx = 1  # real\n'
        out = compress_code.compress_code(src, "py")
        self.assertIn("# not comment", out)
        self.assertNotIn("real", out)

    def test_blank_line_folding_and_rstrip(self):
        src = "a = 1   \n\n\n\nb = 2   \n"
        out = compress_code.compress_code(src, "py")
        self.assertIn("a = 1", out)
        self.assertIn("b = 2", out)
        self.assertNotIn("   ", out)
        self.assertLess(out.count("\n"), src.count("\n"))


class TestIndexDocs(unittest.TestCase):
    def test_index_dir_skips_hidden_and_sorts(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("b.py", "a.md", ".hidden"):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write("x")
            os.makedirs(os.path.join(d, "sub"))
            with open(os.path.join(d, "sub", "c.txt"), "w", encoding="utf-8") as f:
                f.write("x")
            idx = index_docs.index_dir(d)
            self.assertIn("{a.md,b.py}", idx)
            self.assertNotIn(".hidden", idx)
            self.assertIn("sub:", idx)

    def test_index_file_extracts_headings_and_bullets(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "doc.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write("# Title\n\nplain text\n\n- first\n* second\n3. third\n")
            idx = index_docs.index_file(p)
            self.assertEqual(idx, "Title | first | second | third")

    def test_collect_flat_list(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "z.md"), "w", encoding="utf-8") as f:
                f.write("z")
            out = []
            index_docs.collect(d, out)
            self.assertEqual(out, ["z.md"])


class TestPruneCheck(unittest.TestCase):
    def test_keep_filters_heavy_list(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            prune_check.main()  # uses sys.argv of test runner; may keep none
        self.assertIn("可关闭连接器", buf.getvalue())
        self.assertIn("预估回收", buf.getvalue())

    def test_heavy_list_has_no_duplicates(self):
        self.assertEqual(len(prune_check.HEAVY), len(set(prune_check.HEAVY)))
        self.assertGreater(prune_check.PER_SERVER, 0)


class TestSelfCheck(unittest.TestCase):
    def test_budget_flag_on_oversized_skill(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write("x " * 12000)  # >1000 tokens under both real and approx counting
            buf = io.StringIO()
            with redirect_stdout(buf):
                selfcheck.main([d])
            self.assertIn("⚠超1000", buf.getvalue())
            self.assertIn("总计", buf.getvalue())

    def test_normal_skill_no_flag(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            selfcheck.main([ROOT])
        self.assertNotIn("⚠超1000", buf.getvalue())


class TestStatsGate(unittest.TestCase):
    def test_sign_test_all_positive(self):
        r = stats_gate.sign_test([10, 20, 30])
        self.assertEqual(r["positive"], 3)
        self.assertEqual(r["negative"], 0)
        # n=3 all-positive => p=0.25; small samples must NOT be called significant.
        self.assertAlmostEqual(r["p_two_sided"], 0.25)
        self.assertFalse(r["significant"])
        big = stats_gate.sign_test([1] * 10)
        self.assertLess(big["p_two_sided"], 0.05)
        self.assertTrue(big["significant"])

    def test_sign_test_mixed_and_ties(self):
        r = stats_gate.sign_test([5, -3, 0, 7])
        self.assertEqual(r["positive"], 2)
        self.assertEqual(r["negative"], 1)
        self.assertEqual(r["ties"], 1)
        self.assertGreater(r["p_two_sided"], 0.05)

    def test_sign_test_empty(self):
        r = stats_gate.sign_test([])
        self.assertEqual(r["n"], 0)
        self.assertIsNone(r["p_two_sided"])

    def test_bootstrap_ci_reproducible(self):
        vals = [10, 20, 30, 40, 50]
        a = stats_gate.bootstrap_ci(vals, iters=500, seed=7)
        b = stats_gate.bootstrap_ci(vals, iters=500, seed=7)
        self.assertEqual(a, b)
        self.assertLessEqual(a["low"], a["high"])

    def test_paired_diffs_and_analyze(self):
        results = [
            {"case": "c1", "model": "m", "arm": "original", "prompt_tokens": 100},
            {"case": "c1", "model": "m", "arm": "fit", "prompt_tokens": 60},
            {"case": "c2", "model": "m", "arm": "original", "prompt_tokens": 200},
            {"case": "c2", "model": "m", "arm": "fit", "prompt_tokens": 150},
            {"case": "c3", "model": "m", "arm": "fit", "prompt_tokens": 30, "error": "429"},
        ]
        self.assertEqual(stats_gate.paired_diffs(results, "fit"), [40.0, 50.0])
        stats = stats_gate.analyze(results, iters=100)
        self.assertEqual(stats["arms"]["fit"]["n_pairs"], 2)
        self.assertFalse(stats["arms"]["fit"]["sign_test"]["significant"])  # n=2, p=0.5

    def test_real_evidence_significant(self):
        with open(os.path.join(ROOT, "evidence", "ab_results.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        stats = stats_gate.analyze(data["results"], iters=200)
        for arm in ("fit", "minify"):
            st = stats["arms"][arm]["sign_test"]
            self.assertGreaterEqual(st["positive"], 40)
            self.assertTrue(st["significant"])


class TestBoundaries(unittest.TestCase):
    """Edge cases: empty inputs, degenerate budgets, malformed usage, hidden files."""

    def test_fit_zero_and_huge_budget(self):
        text = "# A\n\nkey 2026-12-31 value\n"
        with redirect_stdout(io.StringIO()):
            rc = fit.main([text, "--budget", "0", "--strict", "--json-report"])
        self.assertEqual(rc, 2)
        out, kept, dropped = fit.build_output(text, budget=100000, query="key")
        self.assertIn("2026-12-31", out)

    def test_fit_negative_budget_clamps(self):
        self.assertEqual(fit.parse_budget("-5", "abc"), max(1, -5))

    def test_ref_dedup_short_text_no_collapse(self):
        text = "short\n"
        packed, n = ref_dedup.pack(text, min_len=200)
        self.assertEqual(n, 0)
        self.assertEqual(ref_dedup.expand(packed), text)

    def test_pack_repo_empty_dir(self):
        with tempfile.TemporaryDirectory() as d:
            out, kept, total, original = pack_repo.build(d, budget=100, query="")
            self.assertEqual(total, 0)
            self.assertIn("tree:", out)

    def test_minify_docs_empty(self):
        out, rc = minify_docs.build("", budget=100, query="")
        self.assertLessEqual(rc["final_tokens"], 100)

    def test_cache_plan_single_prompt(self):
        out, info = cache_plan.build(["only one prompt"], discount=0.1, write_mult=1.25)
        self.assertEqual(info["prefix_tokens"], 0)
        self.assertEqual(info["prompts"], 1)

    def test_usage_summary_malformed(self):
        for raw in (None, {}, "not a dict", {"usage": "bad"}):
            s = tokencore.usage_summary(raw)
            self.assertEqual(s["prompt_tokens"], 0)
            self.assertIsNone(s["cost"])

    def test_compare_usage_missing_usage(self):
        rc = tokencore.compare_usage({}, {})
        self.assertEqual(rc["verdict"], "数据不足")
        self.assertIn("missing", rc["basis"])

    def test_index_docs_missing_path(self):
        self.assertEqual(index_docs.index_dir("/no/such/path"), "")

    def test_compress_code_unknown_lang_keeps_hash(self):
        src = "x = 1 # note\n"
        out = compress_code.compress_code(src, "unknown")
        self.assertIn("#", out)

    def test_session_trim_empty_dir(self):
        with tempfile.TemporaryDirectory() as d:
            out, rc = session_trim.build(d, budget=100)
            self.assertEqual(rc["files"], 0)
            self.assertIn("[session-trim]", out)

    def test_ab_result_expect_survives_compression(self):
        for name, case in llm_ab_regression.CASES.items():
            arms, _, _ = llm_ab_regression.build_arms(case)
            for arm, ctx in arms.items():
                for token in case["expect"]:
                    self.assertIn(token, ctx, f"{name}/{arm} lost {token}")


class TestHooks(unittest.TestCase):
    def test_precompact_context_contains_fact_guard(self):
        ctx = hook_precompact.build_context({"trigger": "auto"})
        self.assertIn("numbers", ctx)
        self.assertIn("payload", ctx)
        self.assertLess(len(ctx), 700)

    def test_precompact_nine_sections_and_cache_hint(self):
        ctx = hook_precompact.build_context({"trigger": "auto"})
        for token in ("user intent", "primary request", "errors & fixes",
                      "pending TODOs", "next concrete step", "prompt-cache"):
            self.assertIn(token, ctx)

    def test_precompact_appends_custom_focus(self):
        ctx = hook_precompact.build_context(
            {"trigger": "manual", "custom_instructions": "keep auth scope"})
        self.assertIn("keep auth scope", ctx)
        self.assertIn("Manual compaction", ctx)

    def test_prompt_guard_detects_vague_only(self):
        self.assertIn("vague", hook_prompt_guard.build_context("再优化一下"))
        self.assertEqual(hook_prompt_guard.build_context("写个排序函数"), "")

    def test_prompt_guard_detects_reread_and_long(self):
        self.assertIn("full-corpus", hook_prompt_guard.build_context("重新读一遍所有文件"))
        self.assertIn("very long", hook_prompt_guard.build_context("x" * 5000))

    def test_prompt_guard_non_string_prompt(self):
        self.assertEqual(hook_prompt_guard.build_context(None), "")

    def test_hook_cli_contract(self):
        # malformed stdin must still return continue=true (never blocks)
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "hook_precompact.py")],
                           input="not json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        out = json.loads(r.stdout)
        self.assertTrue(out["continue"])

    def test_install_hooks_preserves_others(self):
        fake = {"hooks": {"UserPromptSubmit": [
            {"hooks": [{"type": "command", "command": "node other.js"}]}]}}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "settings.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(fake, f)
            rc = install_hooks.install(p)
            self.assertEqual(rc, 0)
            data = json.load(open(p, encoding="utf-8"))
            ups = data["hooks"]["UserPromptSubmit"]
            cmds = [e["command"] for g in ups for e in g["hooks"]]
            self.assertTrue(any("other.js" in c for c in cmds))
            self.assertTrue(any("hook_prompt_guard" in c for c in cmds))
            self.assertIn("PreCompact", data["hooks"])
            # uninstall keeps the other hook
            rc2 = install_hooks.uninstall(p)
            self.assertEqual(rc2, 0)
            data2 = json.load(open(p, encoding="utf-8"))
            cmds2 = [e["command"] for g in data2["hooks"]["UserPromptSubmit"]
                     for e in g["hooks"]]
            self.assertTrue(any("other.js" in c for c in cmds2))
            self.assertFalse(any("hook_prompt_guard" in c for c in cmds2))

    def test_install_hooks_preserves_unknown_shape(self):
        # Flat {"command": ...} entries are not our group shape; deleting
        # them would silently remove someone else's hook.
        fake = {"hooks": {"UserPromptSubmit": [{"command": "echo other"}]}}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "settings.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(fake, f)
            self.assertEqual(install_hooks.install(p), 0)
            data = json.load(open(p, encoding="utf-8"))
            self.assertIn({"command": "echo other"},
                          data["hooks"]["UserPromptSubmit"])
            self.assertEqual(install_hooks.uninstall(p), 0)
            data2 = json.load(open(p, encoding="utf-8"))
            self.assertIn({"command": "echo other"},
                          data2["hooks"]["UserPromptSubmit"])

    def test_install_hooks_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "settings.json")
            install_hooks.install(p)
            install_hooks.install(p)
            data = json.load(open(p, encoding="utf-8"))
            for event in ("UserPromptSubmit", "PreCompact"):
                cmds = [e["command"] for g in data["hooks"][event] for e in g["hooks"]]
                self.assertEqual(len(cmds), 1, f"{event} duplicated")


class TestContextAudit(unittest.TestCase):
    def test_fake_home_counts_and_ordering(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "skills", "s1"))
            open(os.path.join(d, "skills", "s1", "SKILL.md"), "w", encoding="utf-8").write(
                '---\nname: s1\ndescription: "short"\n---\n')
            open(os.path.join(d, "MEMORY.md"), "w", encoding="utf-8").write(
                "x" * 4000)
            rows, total = context_audit.build(d)
            self.assertGreater(total, 0)
            self.assertEqual(rows[0]["name"], "MEMORY.md")
            self.assertEqual(rows[0]["tokens"], max(r["tokens"] for r in rows))

    def test_audit_finds_user_profile_subdir(self):
        """WorkBuddy AI keeps SOUL/USER/IDENTITY under user-<id>-<scope>/.

        A top-level-only scan reported "no instruction files" on a machine that
        injects four of them every session.
        """
        with tempfile.TemporaryDirectory() as d:
            prof = os.path.join(d, "user-abc-personal")
            os.makedirs(prof)
            open(os.path.join(prof, "SOUL.md"), "w", encoding="utf-8").write("x" * 400)
            os.makedirs(os.path.join(d, "user-display"))
            names = [r["name"] for r in context_audit.audit_instructions(d)]
            self.assertIn("profile/SOUL.md", names)
            self.assertFalse(any(n.startswith("user-display") for n in names))

    def test_secret_values_never_emitted(self):
        import json as _json
        with tempfile.TemporaryDirectory() as d:
            secret = "sk-" + "a" * 60
            cfg = {"mcpServers": {"svc": {
                "command": "node", "args": ["x.js"],
                "env": {"API_KEY": secret, "PORT": "3000"}}}}
            _json.dump(cfg, open(os.path.join(d, "mcp.json"), "w", encoding="utf-8"))
            rows, _ = context_audit.build(d)
            text = _json.dumps(rows, ensure_ascii=False)
            self.assertNotIn(secret, text)
            self.assertNotIn("3000", text)
            self.assertTrue(any(r["name"] == "mcp:svc" for r in rows))

    def test_empty_home_ok(self):
        with tempfile.TemporaryDirectory() as d:
            rows, total = context_audit.build(d)
            self.assertEqual(rows, [])
            self.assertEqual(total, 0)
            out = context_audit.render(rows, total, 100, 5)
            self.assertIn("TOTAL", out)

    def test_json_report_is_valid(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "SOUL.md"), "w", encoding="utf-8").write("be helpful")
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "context_audit.py"),
                                "--home", d, "--json-report"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0)
            payload = json.loads(r.stdout)
            self.assertIn("total", payload)
            self.assertIn("rows", payload)
            self.assertIn("no secrets emitted", payload["note"])


class TestCodeIntegrity(unittest.TestCase):
    """Blind test found: compression flattened code and broke compound words.

    Both were invisible to the receipt and to every gate, because a token
    counter cannot tell that `def f():` + flat body is no longer Python.
    """

    SAMPLE = (
        "def classify(n):\n"
        "    if n > 0:\n"
        "        return 'positive'\n"
        "    return 'zero'\n"
    )

    def _body(self, out):
        return out.split("\n", 1)[1] if out.startswith("[fit]") else out

    def test_fit_keeps_indentation(self):
        for level in ("light", "strong", "extreme"):
            out = fit.build_output(self.SAMPLE, budget=None, query="", level=level)[0]
            ast.parse(self._body(out))  # SyntaxError if indentation was flattened

    def test_fit_keeps_fenced_block_verbatim(self):
        src = "```python\n" + self.SAMPLE + "```\n"
        out = fit.build_output(src, budget=None, query="", level="extreme")[0]
        self.assertIn("        return 'positive'", out)
        self.assertIn("    return 'zero'", out)

    def test_compress_text_keeps_indentation(self):
        for level in ("light", "strong", "extreme"):
            ast.parse(compress_text.compress_text(self.SAMPLE, level))

    def test_symbol_substitution_never_splits_compounds(self):
        out = compress_text.compress_text("不支持这个方案，错误码是500。", "extreme")
        self.assertIn("不支持", out)
        self.assertNotIn("不✓", out)
        self.assertNotIn("✗码", out)

    def test_fit_symbol_substitution_never_splits_compounds(self):
        out = fit.build_output("不支持这个方案，错误码是500。",
                               budget=None, query="", level="extreme")[0]
        self.assertIn("不支持", out)
        self.assertNotIn("不✓", out)

    def test_symbol_falls_back_to_ascii_on_gbk_console(self):
        self.assertIn("NG", compress_text.SYM_ASCII["不支持"])
        self.assertNotIn("✓", compress_text.SYM_ASCII["支持"])

    def test_receipt_reports_growth_as_growth(self):
        rc = tokencore.receipt("短", "长" * 200)
        self.assertLess(rc["saving_pct"], 0)
        buf = io.StringIO()
        tokencore.print_receipt(rc, buf)
        self.assertIn("增", buf.getvalue())
        self.assertNotIn("省 -", buf.getvalue())

    def test_fit_missing_flag_value_exits_cleanly(self):
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fit.py"),
                            "hello", "--budget"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)

    def test_fit_bad_budget_exits_cleanly(self):
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fit.py"),
                            "hello", "--budget", "abc"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)

    def test_stdout_never_raises_on_unencodable(self):
        # cp936 cannot encode ✓; safe_stdout must degrade instead of crashing.
        # The child is forced to GBK, so its output bytes are GBK regardless of
        # the parent locale: decode them as GBK explicitly. Plain text=True
        # would decode with the parent's locale (UTF-8 on Linux) and raise
        # UnicodeDecodeError in the test harness even though the child ran
        # fine. Strict GBK decoding also proves the output is valid GBK.
        r = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "compress_text.py"),
             "支持，错误，成功", "--level", "extreme"],
            capture_output=True, text=True, encoding="gbk",
            env={**os.environ, "PYTHONIOENCODING": "gbk"},
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("UnicodeEncodeError", r.stderr)
        self.assertIn("OK", r.stdout)


class TestChunking(unittest.TestCase):
    """Chinese Word/PDF exports carry no blank line between paragraphs.

    Blind test found a 6509-token document became ONE chunk, so budget fitting
    could only keep everything or drop everything.
    """

    PARA = "用户申请退款需在签收后七日内提交，超期不予受理。" * 40

    def test_blank_line_behaviour_unchanged(self):
        self.assertEqual(tokencore.split_chunks("a\n\nb\n\nc"), ["a", "b", "c"])

    def test_oversized_chunk_is_resplit(self):
        doc = "\n".join(self.PARA[:200] for _ in range(30))
        self.assertEqual(len(tokencore._split_blank(doc)), 1)
        self.assertGreater(len(tokencore.split_chunks(doc)), 10)

    def test_budget_is_met_on_dense_chinese_doc(self):
        doc = "\n".join(self.PARA[:200] for _ in range(30))
        out, kept, dropped = fit.build_output(doc, 1200, "退款 七日内", 1.0, "strong")
        self.assertLessEqual(tokencore.count_tokens(out)[0], 1200)
        self.assertIn("七日内", out)
        self.assertGreater(dropped, 0)

    def test_heading_sections_stay_together(self):
        doc = "# 标题\n正文一。正文二。\n# 第二节\n" + self.PARA[:600]
        chunks = tokencore.split_chunks(doc)
        self.assertTrue(any(c.startswith("# 标题") for c in chunks))

    def test_nothing_fits_falls_back_to_truncation(self):
        # Unbreakable runs are now hard-sliced into fitting pieces, so the
        # budget is met by selection instead of whole-blob truncation.
        big = "无标点长文本" * 3000
        out, kept, _ = fit.build_output(big, 500, "长文本", 1.0, "strong")
        self.assertLessEqual(tokencore.count_tokens(out)[0], 500)
        self.assertGreater(kept, 0)
        self.assertIn("无标点长文本", out)

    def test_long_unpunctuated_line_fits_and_keeps_fact(self):
        # Regression: ANCHOR_RE backtracked quadratically on long CJK lines
        # and split left one giant chunk; fit effectively hung.
        import time
        text = "长" * 100000 + "。关键事实：端口19110，文件 config.yaml。" + "长" * 100000
        t0 = time.time()
        out, _, _ = fit.build_output(text, 200, "端口19110", 1.0, "strong")
        self.assertLess(time.time() - t0, 20)
        self.assertLessEqual(tokencore.count_tokens(out)[0], 200)
        self.assertIn("19110", out)

    def test_anchor_re_long_ascii_token(self):
        import time
        t0 = time.time()
        tokencore.ANCHOR_RE.findall("a" * 100000)
        self.assertLess(time.time() - t0, 20)


class TestInstallPaths(unittest.TestCase):
    def test_settings_follow_install_location(self):
        """Hooks must be written to the app that loaded the skill.

        Hardcoding ~/.workbuddy put them in a different product's config on
        machines running both, so the hooks silently never fired.
        """
        old = install_hooks.HOOKS_DIR
        try:
            with tempfile.TemporaryDirectory() as d:
                os.makedirs(os.path.join(d, "skills", "token-saver-v2", "scripts"))
                install_hooks.HOOKS_DIR = os.path.join(d, "skills", "token-saver-v2", "scripts")
                self.assertEqual(install_hooks.default_settings(),
                                 os.path.join(d, "settings.json"))
        finally:
            install_hooks.HOOKS_DIR = old

    def test_installer_targets_existing_skills_dir(self):
        with tempfile.TemporaryDirectory() as d:
            skills = os.path.join(d, "skills")
            os.makedirs(skills)
            dest = installer.pick_target(skills)
            self.assertEqual(dest, os.path.join(skills, "token-saver-v2"))

    def test_version_note_reads_upgrade_path(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(installer.read_version(d))
            with open(os.path.join(d, "VERSION"), "w", encoding="utf-8") as fh:
                fh.write("2.1.0\n")
            self.assertEqual(installer.read_version(d), "2.1.0")
        self.assertEqual(installer.version_note(None, "2.1.0", False), "new install 2.1.0")
        self.assertEqual(installer.version_note(None, "2.1.0", True),
                         "upgrade (pre-2.1) -> 2.1.0")
        self.assertEqual(installer.version_note("2.0.0", "2.1.0", True),
                         "upgrade 2.0.0 -> 2.1.0")
        self.assertIn("reinstall", installer.version_note("2.1.0", "2.1.0", True))

    def test_uninstall_refuses_foreign_directory(self):
        """A mistyped --target must not rmtree something that was never ours."""
        with tempfile.TemporaryDirectory() as d:
            target = os.path.join(d, "not-ours")
            os.makedirs(target)
            with open(os.path.join(target, "keep.txt"), "w", encoding="utf-8") as fh:
                fh.write("x")
            self.assertEqual(installer.uninstall(target, keep_hooks=True), 2)
            self.assertTrue(os.path.isdir(target))

    def test_uninstall_removes_installed_copy(self):
        with tempfile.TemporaryDirectory() as d:
            target = os.path.join(d, "token-saver-v2")
            os.makedirs(target)
            with open(os.path.join(target, "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: x\n---\n")
            self.assertEqual(installer.uninstall(target, keep_hooks=True), 0)
            self.assertFalse(os.path.isdir(target))

    def test_audit_home_follows_install_location(self):
        """Auditing ~/.workbuddy reported the other product's bill."""
        with tempfile.TemporaryDirectory() as d:
            script = os.path.join(d, "skills", "token-saver-v2", "scripts", "context_audit.py")
            os.makedirs(os.path.dirname(script))
            self.assertEqual(os.path.normcase(context_audit.default_home(script)),
                             os.path.normcase(d))


class TestLedger(unittest.TestCase):
    """A single receipt scrolls away; the ledger is the only proof of effect."""

    def test_stores_counts_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.jsonl")
            rc = tokencore.receipt("原文内容" * 100, "压缩" * 50)
            tokencore.log_receipt(rc, "fit", path=p)
            with open(p, encoding="utf-8") as fh:
                body = fh.read()
            row = json.loads(body.strip())
            self.assertEqual(row["tool"], "fit")
            self.assertEqual(row["saved"], row["orig"] - row["final"])
            self.assertNotIn("原文内容", body)

    def test_summarize_and_render(self):
        rows = [
            {"ts": "2026-12-10T10:00:00", "tool": "fit", "orig": 1000, "final": 400},
            {"ts": "2026-12-10T11:00:00", "tool": "minify", "orig": 500, "final": 300},
        ]
        s = ledger.summarize(rows)
        self.assertEqual(s["calls"], 2)
        self.assertEqual(s["saved"], 800)
        self.assertEqual(s["tools"]["fit"], 1)
        out = ledger.render(s, price=1.0)
        self.assertIn("800", out)
        self.assertIn("¥", out)

    def test_corrupt_lines_are_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.jsonl")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write('{"orig":100,"final":40}\nnot json\n\n')
            self.assertEqual(len(ledger.load(p)), 1)

    def test_empty_ledger_explains_itself(self):
        with tempfile.TemporaryDirectory() as d:
            s = ledger.summarize(ledger.load(os.path.join(d, "none.jsonl")))
            self.assertEqual(s["calls"], 0)
            self.assertIn("还没有记录", ledger.render(s))

    def test_fit_writes_a_row(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.jsonl")
            env = {**os.environ, "TOKEN_SAVER_LEDGER": p}
            env.pop("TOKEN_SAVER_NO_LOG", None)
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fit.py"),
                                "用户需在七日内提交申请，逾期不予受理。", "--budget", "100"],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(ledger.load(p)), 1)

    def test_no_log_env_disables_writing(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.jsonl")
            env = {**os.environ, "TOKEN_SAVER_LEDGER": p, "TOKEN_SAVER_NO_LOG": "1"}
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fit.py"), "短文本"],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertFalse(os.path.exists(p))


if __name__ == "__main__":
    unittest.main(verbosity=2)
