#!/usr/bin/env python3
"""Run delegated agent tasks in visible Herdr panes beside the orchestrator."""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Iterator

NAME_PATTERN = re.compile(r"[a-z][a-z0-9_-]{0,31}")
MIN_WIDTH = 40
MIN_HEIGHT = 10
SETTLED_STATES = {"idle", "done"}
PROMPT_START_TIMEOUT_MS = 30000

EXIT_FAILED = 1
EXIT_NOT_IN_HERDR = 3
EXIT_NEEDS_USER = 4
EXIT_NO_ROOM = 5

RESULT_CONTRACT = """

---
When the task is complete, write your complete final report as Markdown to
{result_file}
Include findings, changed files and any validation you ran. Then reply with only
that file path. Do not ask the orchestrator questions through that file. If you
need a decision, ask it here in this terminal and wait."""


class HerdrError(Exception):
    def __init__(self, code: str, message: str, payload: Any = None):
        super().__init__(message)
        self.code = code
        self.payload = payload


def emit(payload: dict[str, Any], status: int = 0) -> int:
    print(json.dumps(payload, indent=2, sort_keys=True))
    return status


def herdr(*args: str, timeout: float | None = None) -> dict[str, Any]:
    try:
        process = subprocess.run(["herdr", *args], capture_output=True, text=True,
                                 timeout=timeout, check=False)
    except FileNotFoundError as exc:
        raise HerdrError("herdr_missing", "herdr is not on PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise HerdrError("timeout", f"herdr {' '.join(args[:2])} timed out") from exc
    for stream in (process.stdout, process.stderr):
        for line in reversed(stream.strip().splitlines()):
            with contextlib.suppress(json.JSONDecodeError):
                data = json.loads(line)
                if "error" in data:
                    error = data["error"]
                    raise HerdrError(error.get("code", "herdr_error"),
                                     error.get("message", ""), data)
                if "result" in data and process.returncode == 0:
                    return data["result"]
    detail = (process.stderr or process.stdout).strip()
    raise HerdrError("herdr_failed",
                     f"herdr {' '.join(args[:2])} exited {process.returncode}: {detail}")


def caller_pane() -> str:
    if os.environ.get("HERDR_ENV") != "1" or not os.environ.get("HERDR_PANE_ID"):
        raise HerdrError("not_in_herdr",
                         "HERDR_ENV=1 and HERDR_PANE_ID are required. "
                         "This agent is not running inside a Herdr pane.")
    return os.environ["HERDR_PANE_ID"]


def state_dir() -> Path:
    socket = os.environ.get("HERDR_SOCKET_PATH", "default")
    digest = hashlib.sha256(socket.encode()).hexdigest()[:12]
    root = Path(os.environ.get("HERDR_SUBAGENTS_STATE_DIR") or
                Path(tempfile.gettempdir()) / "herdr-subagents")
    path = root / digest
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


@contextlib.contextmanager
def ledger() -> Iterator[dict[str, Any]]:
    path = state_dir() / "ledger.json"
    with open(state_dir() / "ledger.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = json.loads(path.read_text()) if path.exists() else {"tasks": {}}
        yield data
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2, sort_keys=True))
        temporary.replace(path)


def read_ledger() -> dict[str, Any]:
    path = state_dir() / "ledger.json"
    return json.loads(path.read_text()) if path.exists() else {"tasks": {}}


def screen_tail(target: str, lines: int = 40) -> str:
    for group in ("agent", "pane"):
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            process = subprocess.run(
                ["herdr", group, "read", target, "--source", "recent-unwrapped",
                 "--lines", str(lines)], capture_output=True, text=True, timeout=30,
                check=False)
            if process.returncode == 0:
                return process.stdout
    return ""


def live_pane(pane_id: str) -> dict[str, Any] | None:
    try:
        return herdr("pane", "get", pane_id).get("pane")
    except HerdrError:
        return None


def choose_split(caller: str, tasks: dict[str, Any]) -> tuple[str, str]:
    layout = herdr("pane", "layout", "--pane", caller)["layout"]
    rects = {pane["pane_id"]: pane["rect"] for pane in layout["panes"]}
    owned = [task["pane_id"] for task in tasks.values()
             if task.get("orchestrator_pane") == caller and task["pane_id"] in rects]
    candidates = owned or [caller]

    best: tuple[int, int, str, str] | None = None
    for pane_id in candidates:
        rect = rects[pane_id]
        prefer = "right" if rect["width"] > 2 * rect["height"] else "down"
        options = []
        if rect["width"] // 2 >= MIN_WIDTH:
            options.append("right")
        if rect["height"] // 2 >= MIN_HEIGHT:
            options.append("down")
        for direction in options:
            score = (rect["width"] * rect["height"], int(direction == prefer))
            if best is None or score > best[:2]:
                best = (*score, pane_id, direction)
    if best is None:
        raise HerdrError("no_room",
                         "No pane in this tab is large enough to split. Ask the "
                         "user to close finished sub-agent panes or enlarge the window.")
    return best[2], best[3]


def build_prompt(task: str, result_file: Path) -> str:
    return task.rstrip() + RESULT_CONTRACT.format(result_file=result_file)


def send_task(name: str, task: dict[str, Any]) -> dict[str, Any]:
    # Wait for the turn to start; a later `wait` would otherwise see the
    # pre-prompt idle state and return before any work happened.
    prompt = build_prompt(Path(task["task_file"]).read_text(), Path(task["result_file"]))
    result = herdr("agent", "prompt", name, prompt, "--wait", "--until", "working",
                   "--until", "blocked", "--timeout", str(PROMPT_START_TIMEOUT_MS),
                   timeout=PROMPT_START_TIMEOUT_MS / 1000 + 30)
    return result.get("agent", {})


def command_spawn(args: argparse.Namespace) -> int:
    caller = caller_pane()
    if not NAME_PATTERN.fullmatch(args.name):
        raise HerdrError("invalid_name", "name must match [a-z][a-z0-9_-]{0,31}")
    task_text = Path(args.task_file).read_text() if args.task_file else args.task
    if not task_text or not task_text.strip():
        raise HerdrError("empty_task", "provide --task or --task-file with content")
    cwd = str(Path(args.cwd or os.getcwd()).resolve())

    with ledger() as data:
        existing = data["tasks"].get(args.name)
        if existing and live_pane(existing["pane_id"]):
            raise HerdrError("name_in_use",
                             f"sub-agent {args.name} already exists in {existing['pane_id']}")
        target, direction = choose_split(caller, data["tasks"])
        split = herdr("pane", "split", target, "--direction", direction,
                      "--cwd", cwd, "--env", f"HERDR_SUBAGENT_PARENT={caller}",
                      "--no-focus")["pane"]
        pane_id = split["pane_id"]
        directory = state_dir() / args.name
        directory.mkdir(exist_ok=True, mode=0o700)
        task_file = directory / "task.md"
        result_file = directory / "result.md"
        task_file.write_text(task_text)
        with contextlib.suppress(FileNotFoundError):
            result_file.unlink()
        record = {
            "name": args.name, "kind": args.kind, "pane_id": pane_id, "cwd": cwd,
            "orchestrator_pane": caller, "task_file": str(task_file),
            "result_file": str(result_file), "status": "starting",
            "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        data["tasks"][args.name] = record

    with contextlib.suppress(HerdrError):
        herdr("pane", "rename", pane_id, args.name)
    start = ["agent", "start", args.name, "--kind", args.kind, "--pane", pane_id,
             "--timeout", str(args.start_timeout_ms)]
    if args.agent_args:
        start += ["--", *args.agent_args]
    try:
        herdr(*start)
    except HerdrError as exc:
        status = "needs_user" if exc.code == "agent_not_ready" else "start_failed"
        _set_status(args.name, status)
        return emit({"status": status, "name": args.name, "pane_id": pane_id,
                     "error": {"code": exc.code, "message": str(exc)},
                     "screen": screen_tail(pane_id)},
                    EXIT_NEEDS_USER if status == "needs_user" else EXIT_FAILED)

    return _prompt(args.name, record, {"direction": direction, "split_from": target})


def _prompt(name: str, task: dict[str, Any], extra: dict[str, Any]) -> int:
    report = {"name": name, "pane_id": task["pane_id"],
              "result_file": task["result_file"], **extra}
    try:
        agent = send_task(name, task)
    except HerdrError as exc:
        if exc.code in {"timeout", "agent_prompt_stalled"}:
            # The text was sent; the turn may have ended before Herdr saw it work.
            _set_status(name, "unconfirmed")
            return emit({**report, "status": "unconfirmed",
                         "error": {"code": exc.code, "message": str(exc)},
                         "screen": screen_tail(task["pane_id"])}, EXIT_FAILED)
        _set_status(name, "prompt_failed")
        return emit({**report, "status": "prompt_failed",
                     "error": {"code": exc.code, "message": str(exc)},
                     "screen": screen_tail(task["pane_id"])}, EXIT_FAILED)
    _set_status(name, "running")
    state = agent.get("agent_status")
    if state == "blocked":
        return emit({**report, "status": "needs_user", "agent_status": state,
                     "screen": screen_tail(name)}, EXIT_NEEDS_USER)
    return emit({**report, "status": "running", "agent_status": state})


def _set_status(name: str, status: str) -> None:
    with ledger() as data:
        if name in data["tasks"]:
            data["tasks"][name]["status"] = status


def _task(name: str) -> dict[str, Any]:
    task = read_ledger()["tasks"].get(name)
    if not task:
        raise HerdrError("unknown_task", f"no sub-agent named {name} in the ledger")
    return task


def command_resume(args: argparse.Namespace) -> int:
    caller_pane()
    task = _task(args.name)
    agent = herdr("agent", "get", args.name)["agent"]
    if agent.get("agent_status") == "blocked":
        return emit({"status": "needs_user", "name": args.name,
                     "pane_id": task["pane_id"], "screen": screen_tail(args.name)},
                    EXIT_NEEDS_USER)
    return _prompt(args.name, task, {})


def command_wait(args: argparse.Namespace) -> int:
    caller_pane()
    reports, status = [], 0
    for name in args.name:
        task = _task(name)
        try:
            agent = herdr("agent", "wait", name, "--timeout", str(args.timeout_ms),
                          timeout=args.timeout_ms / 1000 + 30)["agent"]
            state = agent.get("agent_status", "unknown")
        except HerdrError as exc:
            state, agent = exc.code, {}
        report = {"name": name, "pane_id": task["pane_id"], "agent_status": state,
                  "result_ready": Path(task["result_file"]).is_file()}
        if state == "blocked":
            report["screen"] = screen_tail(name)
            status = EXIT_NEEDS_USER
        elif state not in SETTLED_STATES:
            report["screen"] = screen_tail(task["pane_id"])
            status = status or EXIT_FAILED
        reports.append(report)
    return emit({"tasks": reports}, status)


def command_collect(args: argparse.Namespace) -> int:
    caller_pane()
    task = _task(args.name)
    result_file = Path(task["result_file"])
    if result_file.is_file():
        _set_status(args.name, "collected")
        return emit({"name": args.name, "source": "result_file",
                     "result_file": str(result_file), "report": result_file.read_text()})
    return emit({"name": args.name, "source": "screen", "result_file": str(result_file),
                 "report": screen_tail(task["pane_id"], args.lines),
                 "warning": "result file is missing; screen text can be incomplete"},
                EXIT_FAILED)


def command_list(_: argparse.Namespace) -> int:
    caller_pane()
    tasks = []
    for name, task in sorted(read_ledger()["tasks"].items()):
        pane = live_pane(task["pane_id"])
        entry = {key: task[key] for key in ("name", "kind", "pane_id", "status")}
        entry["pane_open"] = pane is not None
        entry["agent_status"] = pane.get("agent_status") if pane else None
        entry["result_ready"] = Path(task["result_file"]).is_file()
        tasks.append(entry)
    return emit({"tasks": tasks})


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    spawn = commands.add_parser("spawn", help="split a pane, start an agent, send the task")
    spawn.add_argument("--name", required=True)
    spawn.add_argument("--kind", required=True, help="herdr agent kind, such as claude or codex")
    source = spawn.add_mutually_exclusive_group(required=True)
    source.add_argument("--task")
    source.add_argument("--task-file")
    spawn.add_argument("--cwd")
    spawn.add_argument("--start-timeout-ms", type=int, default=60000)
    spawn.add_argument("agent_args", nargs=argparse.REMAINDER,
                       help="native agent arguments after --")
    spawn.set_defaults(handler=command_spawn)

    resume = commands.add_parser("resume", help="send the saved task after startup was blocked")
    resume.add_argument("--name", required=True)
    resume.set_defaults(handler=command_resume)

    wait = commands.add_parser("wait", help="wait until each named sub-agent settles")
    wait.add_argument("--name", action="append", required=True)
    wait.add_argument("--timeout-ms", type=int, default=1_800_000)
    wait.set_defaults(handler=command_wait)

    collect = commands.add_parser("collect", help="print the sub-agent report")
    collect.add_argument("--name", required=True)
    collect.add_argument("--lines", type=int, default=200)
    collect.set_defaults(handler=command_collect)

    listing = commands.add_parser("list", help="show sub-agents started from this session")
    listing.set_defaults(handler=command_list)
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if getattr(args, "agent_args", None) and args.agent_args[0] == "--":
        args.agent_args = args.agent_args[1:]
    try:
        return args.handler(args)
    except HerdrError as exc:
        codes = {"not_in_herdr": EXIT_NOT_IN_HERDR, "no_room": EXIT_NO_ROOM}
        return emit({"status": "error", "error": {"code": exc.code, "message": str(exc)}},
                    codes.get(exc.code, EXIT_FAILED))


if __name__ == "__main__":
    sys.exit(main())
