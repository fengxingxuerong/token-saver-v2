# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [2.1.0] - 2026-12-11

### Changed
- SKILL.md now requires the receipt line to be surfaced to the user
  ("压缩后回 receipt"). The scripts always printed it, but nothing told the
  agent to relay it, so an installed skill could save 80% of a document and the
  user would see nothing — indistinguishable from not working.

### Added
- `VERSION` + `install.py --version`. An install now reports
  `upgrade 2.0.x -> 2.1.0` instead of silently overwriting, so users can tell
  which build they are running and what changed.
- `install.py --uninstall [--keep-hooks]`: unhooks the skill, then removes the
  directory. It refuses any directory without a `SKILL.md`, so a mistyped
  `--target` cannot delete something that was never ours.
- `ledger.py`: cumulative savings report. Every fit / minify_docs / pack_repo
  run appends one counts-only row to `~/.token-saver/ledger.jsonl`, so the
  question "has it actually saved anything this month?" has an answer. No
  compressed text is ever stored; `TOKEN_SAVER_NO_LOG=1` disables it and
  `ledger.py --reset` clears it.
- `install.py` now ends with a live demo: it compresses its own README and
  prints the receipt, so a first-time installer sees "省 81.9%" instead of only
  a green gate.
- Skill description picks up natural triggers (压缩一下 / 太长了 / 去掉废话),
  which is what a user actually types.
- Independent re-measurement on a different gateway (AMD Token Factory,
  DeepSeek-V4-Flash + Qwen3.8-Flash-Next, 168 real calls) with the provider's
  own `cost` field. Shipped as `evidence/AB_2026-12-10.md` plus raw JSON.
  It reproduces the headline finding on fresh models — prompt −64.8% vs cost
  −28.7% on real documents — with zero accuracy loss (47/47).
- New finding: prompt caching reverses the verdict. A 3902-token document hit
  3584 cached tokens (91%) at ~1/10 unit price; the compressed version is new
  text, so its first send pays full price. That is why 5/15 real-document pairs
  got more expensive. Compress one-shot documents; do not compress a context
  that is reused across turns.
- `install.py`: one-command install. It picks the skills directory of the app
  that owns the checkout (`~/.workbuddy-ai/skills`, falling back to
  `~/.workbuddy/skills`), copies the tree, and runs the gate **from the
  installed copy** so a broken install fails at install time.
- Oversized chunks are re-split on headings → lines → sentence ends. Chinese
  Word/PDF exports carry no blank line between paragraphs, so a 6509-token
  document used to become ONE chunk and budget fitting degraded to
  all-or-nothing. Now it yields 30 chunks and a 1200-token budget is met.
  The re-split threshold follows the budget: a 1152-token document under a
  600-token budget used to stay one chunk and come back as a truncated blob;
  it now returns 12 whole lines (579 tokens).

### Fixed
- `context_audit.py` defaulted to `~/.workbuddy`, so on machines running both
  products it audited the wrong app's context. It also scanned only the config
  root, missing the user profile that WorkBuddy AI keeps under
  `user-<id>-<scope>/` — the report said "no instruction files" while four were
  injected every session. Now infers the root from its own install path and
  scans one level of profile dirs (`profile/SOUL.md`).
- `install_hooks.py` always wrote to `~/.workbuddy/settings.json`. On machines
  running both products the hooks landed in the wrong app's config and silently
  never fired. The target is now inferred from the skill's own install path.
- When no chunk fit the budget at all (one huge unbreakable line), fit returned
  an empty body. It now hard-truncates the best chunk to the budget and marks
  it `…[truncated]`.
- SKILL.md told the agent to run commands "in the skill directory" without
  saying it must `cd` there; from a user workspace every relative path failed.
  Header now says to cd to the file's own directory. Trimmed two lines to stay
  under the 1000-token gate (991).
- README install paths still pointed at `~/.workbuddy/skills`; updated to
  `~/.workbuddy-ai/skills` with an explicit fallback note.
- `fit.py` and `compress_text.py` stripped every line's leading whitespace, so
  compressed Python/YAML lost its structure: `def f():` plus its body became
  flat lines that no longer parse, while the receipt still reported a saving.
  Fenced blocks and indented lines now pass through verbatim; only unindented
  prose is deduped, stripped of fillers, symbolized and truncated.
  New gate G9 parses compressed code with `ast`; 3 new tests.
- `compress_text.py --level extreme` rewrote words it was embedded in:
  不支持 → 不✓ and 错误码 → ✗码, inverting or garbling the meaning. It now uses
  the CJK word-boundary guard that `fit.py` already had (the two scripts had
  drifted because each kept its own copy of the symbol table). New gate G10.
- Printing symbols crashed on Windows cp936 consoles: `✓` raised
  `UnicodeEncodeError` after all the work was done. Added `safe_stdout()`
  (errors=replace) and an ASCII fallback table (OK/NG/->/up/down/!) for
  consoles that cannot encode the symbols.
- `--budget` with no value raised `IndexError`; `--budget abc` raised
  `ValueError`. Both now print a usage message and exit 2. Same guard added to
  `compress_code.py --lang`.
- A negative saving was printed as `省 -300%`, which reads as a saving. Growth
  is now reported as `增 300%`.
- The `[fit]` status header was charged to the user even when nothing was
  dropped, so compressing a 6-token input produced 24 tokens. The header is now
  emitted only when chunks were actually elided.
- File loading silently misread GBK-encoded Chinese files: `load_input`
  caught UnicodeDecodeError and returned the PATH STRING as if it were the
  document, so fit compressed a filename while reporting success. Added
  `read_text_file` with utf-8-sig → gbk → latin-1 fallback (BOM stripped).
  Applied the same fallback to compress_text, estimate_tokens, index_docs,
  compress_code, pack_repo, session_trim and repo_map (pack_repo previously
  silently SKIPPED GBK files, losing them from repository packs entirely).
  Blind test confirms GBK/BOM files now yield real content everywhere.
  2 new tests lock in the behavior.
- `longest_common_prefix` used line-level comparison only, so single-line
  prompts differing in a trailing number returned an empty prefix — cache
  planning silently reported 0 savings for the most common real-world case.
  Added character-level fallback; line-level remains preferred when present.
  Blind test: "预算2000" vs "预算3000" now detects a shared prefix and ~27% savings.
- Documented `ref_dedup` boundary discovered in blind testing: it dedups by
  LINE, so a single long Chinese paragraph repeated stays one line and the
  `[REFS]` appendix inflates tokens ~101%. Use only for repeated multi-line
  tool output. 2 new tests lock in the LCP behavior.
- `load_endpoints` crashed with TypeError on malformed JSON configs (null,
  scalar, or `endpoints` of the wrong type). Now degrades to "no endpoints".
  1 new test covers null / number / string / bad-type inputs.

### Added
- Automatic, non-triggered session management via WorkBuddy hooks. Install once
  with `python scripts/install_hooks.py`; no user keyword required.
  - `hook_prompt_guard.py` (UserPromptSubmit): injects a short nudge only on
    vague revision requests, oversized prompts, or full-corpus rereads.
  - `hook_precompact.py` (PreCompact): injects compaction guidance to preserve
    facts, numbers, commands, paths, payloads, auth scope and pending TODOs.
  - `install_hooks.py`: appends hooks to `~/.workbuddy/settings.json` without
    overwriting existing hooks; supports `--uninstall` and `--dry-run`.
- 8 new unit tests covering hook contracts and non-destructive installation.
- PreCompact guidance upgraded to a 9-section structured summary skeleton
  (intent, request, concepts, files/code, errors/fixes, process, user wording,
  TODOs, next step), following Claude Code's auto-compaction practice. Also
  instructs preserving the message prefix to keep prompt-cache hits. Kept
  under 500 chars so the guidance itself does not inflate context.
- `context_audit.py`: read-only startup-context audit. Reads real local config
  (MCP tool definitions, skill descriptions, instruction files, hook count),
  counts tokens via tokencore, reports a descending cost table vs a budget.
  Never emits env values, API keys or tool schemas. 4 new unit tests.

## [2.0.0] - 2026-12-09

First public MIT-licensed release. Evolved from an internal token-saving skill
into a distributable, self-verifying toolkit for AI agents.

### Added
- 17 offline, stdlib-only scripts: `fit`, `pack_repo`, `repo_map`, `ref_dedup`,
  `minify_docs`, `cache_plan`, `cost_report`, `stats_gate`, `session_trim`,
  `prompt_tune`, `index_docs`, `prune_check`, `compress_code`, `compress_text`,
  `estimate_tokens`, `selfcheck`, `tokencore`.
- One-shot quality gate (`tests/gate.py`) with 8 checks: 57 unit tests, SKILL.md
  budget, script coverage, fact preservation, evidence key-safety, statistical
  significance, no query leak, prose recall.
- Real-API A/B evidence pack: 400 rows (20 cases x 4 models x 5 arms), with
  prompt / completion / reasoning / cost measured separately from provider usage.
- `cost_report.py`: compares two API usages, prefers provider `cost` over token
  count, never claims "cheaper" without it.
- Dual licensing: MIT by default (`LICENSE.txt`), optional commercial support
  agreement kept separately (`LICENSE-commercial.txt`).
- GitHub Actions CI: Python 3.8 / 3.12 / 3.13 matrix running the quality gate on
  push and pull request.
- `.gitignore` blocking endpoint configs, API key files, checkpoints and caches.

### Changed
- `llm_ab_regression.py` now reads OpenAI-compatible endpoints from a local JSON
  config (`--api-file` or `$TOKEN_SAVER_API_FILE`) instead of vendor-specific
  parsing. Keys stay in memory and never reach evidence files.
- `minify_docs.py` ranked item selection replaced a blind `[:12]` cap; real-doc
  accuracy went from 26/30 to 30/30. Cost benefit remains poor (-7.2%), so the
  SKILL.md now restricts it to highly structured documents.
- README documents honest results: prompt saving != cost saving; numbers do not
  transfer across corpora, models or gateways.

### Removed
- Hard-coded local paths and vendor gateway identities from distributed code.
- The obsolete evidence pack (2026-12-08T11:12): its baseline was 90.6%
  repeated filler, 11/12 queries leaked the expected answer, and the median
  used the wrong baseline. All numbers from it were invalidated.

### Known limitations
- Not an ML-based compressor (no LLMLingua torch/transformers); compression
  ratios are not comparable to paper claims of 20x or 90-95%.
- `pack_repo` trails `repomix --compress` on full-content packing (-16.2% vs
  -45.3% on the same corpus).
- Chinese prose needs `--query` in `fit`; without it recall was 0/4 in G8.
- Cache profile multipliers are snapshots, not quotes; actual hits depend on
  exact prefix reuse and the provider gateway.

[2.0.0]: https://github.com/fengxingxuerong/token-saver-v2/releases/tag/v2.0.0
