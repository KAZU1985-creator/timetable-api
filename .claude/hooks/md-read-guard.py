#!/usr/bin/env python3
"""PreToolUse hook: stop whole-file reads of large Markdown files.

When Read targets a .md/.mdx file over MAX_LINES lines without offset/limit,
the read is blocked and Claude gets the heading outline (with line numbers)
instead, so it can read only the section it needs.
"""
import json, os, sys

MAX_LINES = int(os.environ.get("MD_READ_MAX_LINES", "200"))

data = json.load(sys.stdin)
ti = data.get("tool_input", {})
path = ti.get("file_path", "")
if not path.lower().endswith((".md", ".mdx", ".markdown")):
    sys.exit(0)
if ti.get("offset") or ti.get("limit"):
    sys.exit(0)
try:
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
except OSError:
    sys.exit(0)
if len(lines) <= MAX_LINES:
    sys.exit(0)

outline, in_code = [], False
for i, line in enumerate(lines, 1):
    s = line.lstrip()
    if s.startswith(("```", "~~~")):
        in_code = not in_code
    elif not in_code and s.startswith("#"):
        outline.append(f"{i}: {line.rstrip()}")

msg = [f"{path} は {len(lines)} 行あります（上限 {MAX_LINES} 行）。全体は読まず、"
       "下の見出し一覧から必要な節だけを Read の offset/limit で読んでください。"
       "本当に全体が必要なときは limit を指定して読んでください。", "", "見出し一覧:"]
msg += outline[:150] or ["（見出しなし。Grep で該当箇所を探してから読んでください）"]
if len(outline) > 150:
    msg.append(f"... ほか {len(outline) - 150} 件")
print("\n".join(msg), file=sys.stderr)
sys.exit(2)
