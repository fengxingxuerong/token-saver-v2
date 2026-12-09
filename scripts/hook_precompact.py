#!/usr/bin/env python3
"""hook_precompact.py — WorkBuddy PreCompact hook for token-saver-v2.

Fires automatically before context compaction (trigger=auto|manual). No user
keyword needed. Reads hook JSON from stdin, writes hook JSON to stdout; the
`additionalContext` field becomes compaction guidance consumed by the agent.

Contract (WorkBuddy / Claude Code compatible):
  stdin  : {"hook_event_name":"PreCompact","trigger":"auto",
            "transcript_path":"...","cwd":"...","custom_instructions":"..."}
  stdout : {"continue":true,"hookSpecificOutput":{
              "hookEventName":"PreCompact","additionalContext":"..."}}

Design goals:
  - Zero dependency, stdlib only, deterministic.
  - Never blocks: any exception still returns continue=true.
  - Protects facts/numbers/commands/auth/payload from lossy compaction.
  - Keeps injected text short (it costs tokens on every compaction).
"""
import json
import os
import sys


GUIDANCE = (
    "COMPACTION GUIDANCE (token-saver-v2). Write a structured 9-section summary: "
    "1) user intent 2) primary request 3) technical concepts 4) files & code "
    "5) errors & fixes 6) problem-solving process 7) user's exact wording "
    "8) pending TODOs 9) next concrete step. "
    "Keep verbatim: numbers and units, file paths, shell commands, code, "
    "payloads, auth scope, API keys and decisions. Do NOT paraphrase facts. "
    "Preserve the message prefix unchanged to keep prompt-cache hits. "
    "Drop filler and repeated history only."
)


def build_context(payload):
    """Return compact guidance; append custom instructions if supplied."""
    trigger = payload.get("trigger", "")
    extra = str(payload.get("custom_instructions") or "").strip()
    parts = [GUIDANCE]
    if trigger == "manual":
        parts.append("Manual compaction requested: preserve the user's stated focus.")
    if extra:
        # Truncate: custom instructions can be long, guidance must stay cheap.
        parts.append("User focus: " + extra[:300])
    return " ".join(parts)


def main(argv=None):
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            payload = {}
        context = build_context(payload)
        out = {
            "continue": True,
            "hookSpecificOutput": {
                "hookEventName": "PreCompact",
                "additionalContext": context,
            },
        }
        json.dump(out, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0
    except Exception as exc:  # never block compaction
        json.dump({"continue": True, "systemMessage": "hook skipped: " + str(exc)[:80]},
                  sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
