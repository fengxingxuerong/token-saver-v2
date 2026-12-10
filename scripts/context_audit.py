#!/usr/bin/env python3
"""context_audit.py — measure what eats your agent startup context.

Inspired by iops-leo/claude-slim (42 stars), which showed that MCP tool names,
skill listings and instruction files can consume >28k tokens before the first
user message. Unlike estimate-only tools, this reads the REAL local config and
counts actual bytes/tokens with tokencore (tiktoken when available).

Read-only. Zero dependency beyond the stdlib. Privacy-safe:
  - NEVER prints env values, keys, URLs with credentials, or tool schemas.
  - Only counts: names, description text, and instruction file text.
  - MCP env vars are counted as NAME only (value length is hidden).

Usage:
  python scripts/context_audit.py [--home ~/.workbuddy] [--budget 20000]
                                  [--top 8] [--json-report]

The report answers one question: "where should I optimize first?"
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import count_tokens  # noqa: E402

SECRET_KEY = re.compile(r"(key|token|secret|password|auth|credential)", re.I)


def _tokens(text):
    if not isinstance(text, str):
        return 0
    return count_tokens(text)[0]


def audit_skills(home):
    """Skill descriptions are injected into context for every enabled skill."""
    skills_dir = os.path.join(home, "skills")
    out = []
    if not os.path.isdir(skills_dir):
        return out
    for name in sorted(os.listdir(skills_dir)):
        path = os.path.join(skills_dir, name, "SKILL.md")
        if not os.path.isfile(path):
            continue
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        desc = ""
        m = re.search(r'description:\s*["\']?(.*?)["\']?\s*\n', text)
        if m:
            desc = m.group(1).strip()
        if not desc:
            # no frontmatter description: count body head as a rough proxy
            desc = text[:500]
        out.append({"name": name, "tokens": _tokens(desc), "kind": "skill description"})
    return out


def audit_instructions(home):
    """CLAUDE.md / MEMORY.md / SOUL.md / USER.md etc.

    WorkBuddy AI keeps the user profile under `user-<id>-<scope>/` rather than
    the config root, so a top-level-only scan reported "no instruction files"
    on a machine that injects four of them every session. Scan both levels.
    """
    names = ["CLAUDE.md", "AGENTS.md", "MEMORY.md", "SOUL.md", "USER.md", "IDENTITY.md"]
    roots = [home]
    try:
        for d in sorted(os.listdir(home)):
            p = os.path.join(home, d)
            # Only dirs that actually hold instruction files are profiles;
            # siblings like user-display are not and would skew the labels.
            if (d.startswith("user-") and os.path.isdir(p)
                    and any(os.path.isfile(os.path.join(p, n)) for n in names)):
                roots.append(p)
    except OSError:
        pass
    out = []
    user_dirs = [r for r in roots if r != home]
    for root in roots:
        for name in names:
            path = os.path.join(root, name)
            if not os.path.isfile(path):
                continue
            try:
                text = open(path, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if root == home:
                label = name
            elif len(user_dirs) == 1:
                label = "profile/" + name
            else:
                # Several profiles: keep just enough of the id to tell them apart.
                label = os.path.basename(root)[:12] + "/" + name
            out.append({"name": label, "tokens": _tokens(text), "kind": "instruction file"})
    return out


def audit_mcp(home):
    """MCP server names + env KEY NAMES (never values) + tool-definition size."""
    out = []
    mcp = os.path.join(home, "mcp.json")
    if os.path.isfile(mcp):
        try:
            cfg = json.load(open(mcp, encoding="utf-8"))
        except (OSError, ValueError):
            cfg = {}
        servers = cfg.get("mcpServers", {}) if isinstance(cfg, dict) else {}
        for name, spec in servers.items() if isinstance(servers, dict) else []:
            names = []
            if isinstance(spec, dict):
                env = spec.get("env", {})
                if isinstance(env, dict):
                    # Count ONLY key names; drop all values entirely.
                    names = [str(k) for k in env.keys()
                             if SECRET_KEY.search(str(k))]
            # server identity cost = name + command + secret-key NAMES only
            identity = name + " " + " ".join(names)
            out.append({"name": "mcp:" + name, "tokens": _tokens(identity),
                        "kind": "mcp server identity"})
    tools = os.path.join(home, "mcp-tool-list.json")
    if os.path.isfile(tools):
        try:
            raw = open(tools, encoding="utf-8").read()
            data = json.loads(raw)
            entries = data.get("entries", {}) if isinstance(data, dict) else {}
            # Count tool names/descriptions but never emit them in the report.
            blob = " ".join(str(e.get("name", "")) + " " + str(e.get("description", ""))
                            for e in entries.values() if isinstance(e, dict))
            if blob.strip():
                out.append({"name": "mcp tool definitions", "tokens": _tokens(blob),
                            "kind": "mcp tool schemas"})
            else:
                out.append({"name": "mcp tool definitions", "tokens": _tokens(raw),
                            "kind": "mcp tool schemas (raw)"})
        except (OSError, ValueError):
            pass
    return out


def audit_hooks(home):
    """Hook commands are NOT injected into context; count as informational."""
    settings = os.path.join(home, "settings.json")
    if not os.path.isfile(settings):
        return []
    try:
        data = json.load(open(settings, encoding="utf-8"))
    except (OSError, ValueError):
        return []
    hooks = data.get("hooks", {}) if isinstance(data, dict) else {}
    n = sum(len(g.get("hooks", [])) for groups in hooks.values()
            for g in groups if isinstance(g, dict))
    return [{"name": "registered hooks", "tokens": n * 2, "kind": "hook count (informational)"}]


def build(home):
    rows = []
    for fn in (audit_skills, audit_instructions, audit_mcp, audit_hooks):
        rows.extend(fn(home))
    rows.sort(key=lambda r: r["tokens"], reverse=True)
    total = sum(r["tokens"] for r in rows)
    return rows, total


def render(rows, total, budget, top):
    lines = ["[context-audit] startup context breakdown", ""]
    lines.append(f"{'source':38s} {'tokens':>8s}  kind")
    lines.append("-" * 68)
    for r in rows[:top]:
        lines.append(f"{r['name'][:38]:38s} {r['tokens']:>8d}  {r['kind']}")
    if len(rows) > top:
        rest = sum(r["tokens"] for r in rows[top:])
        lines.append(f"{'(others)':38s} {rest:>8d}")
    lines.append("-" * 68)
    lines.append(f"{'TOTAL':38s} {total:>8d}")
    if budget:
        pct = total / budget * 100 if budget else 0
        mark = "OVER" if total > budget else "OK"
        lines.append(f"budget {budget}: {mark} ({pct:.0f}%)")
    lines.append("")
    lines.append("Privacy: only names/descriptions counted; no keys, values or tool schemas emitted.")
    return "\n".join(lines)


def default_home(script_path=None):
    """Audit the app that actually loaded this skill.

    Defaulting to ~/.workbuddy reported the OTHER product's context bill on
    machines that run both, so the numbers pointed at files the running app
    never loads. Infer the config root from this script's own install path
    (<config>/skills/token-saver-v2/scripts/), then fall back to whichever
    directory exists.
    """
    here = os.path.dirname(os.path.abspath(script_path or __file__)).replace("\\", "/").split("/")
    if "skills" in here:
        cfg = os.path.normpath("/".join(here[:here.index("skills")]))
        if os.path.isdir(cfg):
            return cfg
    home = os.path.expanduser("~")
    for name in (".workbuddy-ai", ".workbuddy"):
        p = os.path.join(home, name)
        if os.path.isdir(p):
            return p
    return os.path.join(home, ".workbuddy-ai")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--home", default=default_home())
    ap.add_argument("--budget", type=int, default=0, help="optional context budget to compare against")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--json-report", action="store_true")
    args = ap.parse_args(argv)
    rows, total = build(args.home)
    if args.json_report:
        print(json.dumps({"total": total, "rows": rows,
                          "note": "names/descriptions only; no secrets emitted"},
                         ensure_ascii=False, indent=2))
    else:
        print(render(rows, total, args.budget, args.top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
