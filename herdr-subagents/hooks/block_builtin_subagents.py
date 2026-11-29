#!/usr/bin/env python3
"""PreToolUse hook: inside Herdr, send delegated tasks to visible panes.

The hook does nothing outside a Herdr-managed pane (HERDR_ENV is not "1"), so
plain terminals such as Ghostty keep the built-in sub-agent tools. Agents that
this skill started in a pane also keep them.
"""

import json
import os
import sys

SUBAGENT_TOOLS = {"Agent", "Task"}
# web-fetch stands in for a page-fetch tool rather than delegating work.
EXEMPT_TYPES = {"web-fetch"}
SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))),
                      "scripts", "herdr_subagent.py")

REASON = (
    "This session runs inside Herdr, so delegated tasks must run in visible Herdr "
    "panes. Do not retry this tool. Use the herdr-subagents skill instead: "
    f"python3 {SCRIPT} spawn --name <name> --kind <your own agent kind> "
    "--task-file <self-contained task file>. If the user explicitly wants a built-in "
    "sub-agent, tell them to restart the agent with HERDR_SUBAGENTS_ALLOW_BUILTIN=1."
)


def main() -> int:
    if os.environ.get("HERDR_ENV") != "1":
        return 0
    if os.environ.get("HERDR_SUBAGENTS_ALLOW_BUILTIN") == "1":
        return 0
    # A pane sub-agent is already visible; its own helpers may stay built in.
    if os.environ.get("HERDR_SUBAGENT_PARENT"):
        return 0
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if event.get("tool_name") not in SUBAGENT_TOOLS:
        return 0
    tool_input = event.get("tool_input") or {}
    if tool_input.get("subagent_type") in EXEMPT_TYPES:
        return 0
    json.dump({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": REASON,
    }}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
