#!/usr/bin/env python3
"""hook_prompt_guard.py — WorkBuddy UserPromptSubmit hook for token-saver-v2.

Fires automatically on EVERY prompt submission. No user keyword needed.
Reads hook JSON from stdin, writes hook JSON to stdout. Injects a short nudge
ONLY when the prompt matches a known token-wasting pattern; otherwise outputs
an empty additionalContext so it costs almost nothing.

Patterns caught (cheap, high-signal, no model call):
  - vague revision requests ("再优化一下", "完善一下", "改改", "再看看")
  - very long single prompt (likely unstructured dump)
  - explicit full-reread requests ("重新读一遍所有文件")

Never blocks, never grows context when not needed.
"""
import json
import re
import sys

VAGUE = re.compile(
    r"再优化一下|再完善一下|优化一下|完善一下|改一改|改改|再看看|再调整调整"
    r"|make it better|improve it again|tweak it",
    re.IGNORECASE,
)
REREAD = re.compile(
    r"重新读(一遍|取)?(所有|全部)文件|reread all files|read everything again",
    re.IGNORECASE,
)
LONG_PROMPT = 4000  # chars; beyond this, structure usually saves more than it costs

NUDGE_VAGUE = (
    "token-saver tip: vague revision prompts cause repeated agent probing. "
    "Specify the exact section, the change, and the acceptance check."
)
NUDGE_LONG = (
    "token-saver tip: very long prompt detected. Put stable rules in a file and "
    "reference it; state the goal, constraints and expected output up front."
)
NUDGE_REREAD = (
    "token-saver tip: full-corpus rereads are expensive. Reuse prior results or "
    "read only the files relevant to this step."
)


def build_context(prompt):
    if not isinstance(prompt, str):
        return ""
    if REREAD.search(prompt):
        return NUDGE_REREAD
    if VAGUE.search(prompt):
        return NUDGE_VAGUE
    if len(prompt) > LONG_PROMPT:
        return NUDGE_LONG
    return ""


def main(argv=None):
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            payload = {}
        ctx = build_context(payload.get("prompt", ""))
        out = {
            "continue": True,
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": ctx,
            },
        }
        json.dump(out, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0
    except Exception as exc:
        json.dump({"continue": True, "systemMessage": "hook skipped: " + str(exc)[:80]},
                  sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
