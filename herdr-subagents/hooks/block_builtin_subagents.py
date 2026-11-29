#!/usr/bin/env python3
"""PreToolUse hook: inside Herdr, confirm built-in sub-agents with the user.

Inside Herdr, delegated tasks normally run in visible panes through the
herdr-subagents skill. A built-in sub-agent call asks the user instead of
running silently: approve it for a one-off, or reject it to use a pane.

The hook does nothing outside a Herdr-managed pane (HERDR_ENV is not "1"), so
plain terminals such as Ghostty keep the built-in sub-agent tools. Agents that
this skill started in a pane also keep them.

The file name is kept from the earlier deny-only version so that reverting
the change does not require a settings update.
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
    "Built-in sub-agent inside Herdr. It will not get a visible pane. Approve for "
    "a one-off task, or reject to run it in a Herdr pane through herdr-subagents "
    f"({SCRIPT})."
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
        "permissionDecision": "ask",
        "permissionDecisionReason": REASON,
    }}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
