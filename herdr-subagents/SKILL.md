---
name: herdr-subagents
description: Run delegated sub-agent tasks in visible Herdr panes beside the orchestrator when HERDR_ENV=1. Use whenever an agent inside Herdr would start a sub-agent, background agent or parallel helper, or the user rejected a built-in sub-agent call. Outside Herdr, do not use.
---

# Herdr Sub-agents

Inside Herdr, every delegated task runs as a separate agent in its own pane in
the orchestrator's tab, so the user can watch each one. The built-in sub-agent
tool runs inside the orchestrator process and cannot appear in a pane, so do not
use it while this skill applies.

## Check the environment

Run `test "${HERDR_ENV:-}" = 1`. If it fails, this skill does not apply: use the
normal sub-agent tools and say nothing about Herdr. Plain terminals such as
Ghostty without Herdr fall here.

If `HERDR_SUBAGENT_PARENT` is set, you are a pane sub-agent. Do the task
yourself and use normal tools. Do not spawn more panes unless the task says so.

## Choose the agent kind

Use your own kind: `claude` when you are Claude Code, `codex` when you are
Codex. Use another kind only when the user asks for it. Run `herdr agent` to see
the installed kinds.

## Write a self-contained task

The sub-agent starts with no conversation context. Write the task to a file in
your scratch or temporary directory and state:

- the goal and the expected deliverable;
- the repository, paths, branch and constraints it needs;
- whether it may edit files, and which ones;
- the skills it should load, such as `code-review`.

Do not paste secrets or credentials into the task. The task text appears in the
visible pane.

For parallel tasks that edit code in the same checkout, give each task disjoint
files. If that is not possible, ask the user before you create a Git worktree,
then pass its path with `--cwd`.

## Spawn, wait and collect

Resolve `<skill-dir>` to this skill's directory. Names must match
`[a-z][a-z0-9_-]{0,31}` and be unique, for example `review-auth`.

```sh
python3 <skill-dir>/scripts/herdr_subagent.py spawn --name review-auth --kind claude --task-file /path/to/task.md
python3 <skill-dir>/scripts/herdr_subagent.py wait --name review-auth
python3 <skill-dir>/scripts/herdr_subagent.py collect --name review-auth
python3 <skill-dir>/scripts/herdr_subagent.py list
```

`spawn` splits a pane next to the orchestrator without moving focus, labels it,
starts the agent, and sends the task with a result-file contract. The first
sub-agent splits the orchestrator pane; later ones split the largest existing
sub-agent pane, so the orchestrator keeps its size. Pass native agent arguments
after `--`. `spawn` returns at once, so start several tasks before you wait.

`wait` accepts `--name` more than once and blocks until each agent settles. In
Claude Code, run it as a background command so you are notified when it ends.
`collect` prints the report from the result file. Treat the report as the
sub-agent's claim and verify important results before you rely on them.

All commands print JSON. Exit codes:

| Code | Meaning | Action |
| --- | --- | --- |
| 0 | Success | Continue. |
| 3 | Not inside Herdr | Stop using this skill. |
| 4 | `needs_user`: the agent shows an approval, trust or question prompt | Tell the user which pane needs them and show the `screen` text. Wait for them. If startup was blocked, run `resume --name <name>` after they answer. |
| 5 | `no_room`: no pane can be split | Ask the user to close finished panes or enlarge the window. |
| 1 | `unconfirmed`: the task was sent, but Herdr did not see the turn start | Read `screen`. The turn possibly ended at once, for example with an agent error. Do not send the task again before you check. |
| 1 | Other failure | Read `error` and `screen`, then report it. |

If `collect` finds no result file, it returns the screen text with a warning.
Ask the agent in its pane to write the report, or tell the user.

## Boundaries

- Never answer a sub-agent's approval, permission or trust prompt yourself. The
  user decides in the pane.
- Keep sub-agent panes open after collection. Close a pane only when the user
  asks, and only panes this skill created.
- Do not create workspaces or tabs, move focus, or run `herdr server stop`.
- Use only the IDs and names returned by the helper. Do not guess pane IDs.
- If the helper fails for a reason you cannot fix, tell the user. Do not fall
  back to the built-in sub-agent tool without their approval.
- Use the built-in sub-agent tool inside Herdr only when the user asks for a
  one-off built-in sub-agent. If the user rejects a built-in sub-agent call, run
  the task in a pane with this skill.

## Confirmation hook

`hooks/block_builtin_subagents.py` is a Claude Code `PreToolUse` hook for the
`Agent|Task` matcher. Inside Herdr it returns `ask` for built-in sub-agents
(except `web-fetch`, which only reads pages), so the user approves a one-off or
rejects it in favour of a pane. Outside Herdr, and inside pane sub-agents, it
allows everything. Starting an agent with `HERDR_SUBAGENTS_ALLOW_BUILTIN=1`
disables it for that session.
