"""Tests for the herdr-subagents helper and hook against a fake herdr binary."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

SKILL = Path(__file__).resolve().parents[2] / "herdr-subagents"
HELPER = SKILL / "scripts" / "herdr_subagent.py"
HOOK = SKILL / "hooks" / "block_builtin_subagents.py"

FAKE_HERDR = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, sys
    state_path = os.environ["FAKE_HERDR_STATE"]
    state = json.load(open(state_path))
    args = sys.argv[1:]
    state["calls"].append(args)

    def out(result):
        json.dump(state, open(state_path, "w"))
        print(json.dumps({"id": "fake", "result": result}))
        sys.exit(0)

    def fail(code, message="failed"):
        json.dump(state, open(state_path, "w"))
        print(json.dumps({"id": "fake", "error": {"code": code, "message": message}}),
              file=sys.stderr)
        sys.exit(1)

    group, command = args[0], args[1]
    panes = state["panes"]
    if (group, command) == ("pane", "layout"):
        out({"layout": {"panes": [{"pane_id": k, "rect": v} for k, v in panes.items()]}})
    if (group, command) == ("pane", "split"):
        source = args[2]
        direction = args[args.index("--direction") + 1]
        rect = dict(panes[source])
        key = "width" if direction == "right" else "height"
        rect[key] //= 2
        panes[source] = dict(rect)
        state["next"] += 1
        pane_id = "w1:p%d" % state["next"]
        panes[pane_id] = rect
        out({"pane": {"pane_id": pane_id, "agent_status": "unknown"}})
    if (group, command) == ("pane", "get"):
        if args[2] in panes:
            out({"pane": {"pane_id": args[2], "agent_status": state["status"]}})
        fail("pane_not_found")
    if (group, command) == ("pane", "rename"):
        out({"type": "ok"})
    if (group, command) == ("agent", "start"):
        if state.get("start_error"):
            fail(state["start_error"])
        out({"agent": {"agent_status": "idle"}})
    if (group, command) == ("agent", "prompt"):
        assert args[4:9] == ["--wait", "--until", "working", "--until", "blocked"], args
        state["prompts"].append(args[3])
        if state.get("prompt_error"):
            fail(state["prompt_error"])
        out({"agent": {"agent_status": state.get("prompt_status", "working")}})
    if (group, command) in {("agent", "wait"), ("agent", "get")}:
        out({"agent": {"agent_status": state["status"]}})
    if command == "read":
        json.dump(state, open(state_path, "w"))
        print("SCREEN TEXT")
        sys.exit(0)
    fail("unexpected", " ".join(args))
''')


class HelperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        (root / "bin").mkdir()
        fake = root / "bin" / "herdr"
        fake.write_text(FAKE_HERDR)
        fake.chmod(0o755)
        self.state_path = root / "state.json"
        self.write_state({"calls": [], "prompts": [], "next": 1, "status": "idle",
                          "panes": {"w1:p1": {"width": 200, "height": 50}}})
        self.env = {**os.environ, "PATH": f"{root / 'bin'}:{os.environ['PATH']}",
                    "FAKE_HERDR_STATE": str(self.state_path), "HERDR_ENV": "1",
                    "HERDR_PANE_ID": "w1:p1", "HERDR_SOCKET_PATH": "/fake.sock",
                    "HERDR_SUBAGENTS_STATE_DIR": str(root / "state")}
        self.env.pop("HERDR_SUBAGENT_PARENT", None)

    def tearDown(self):
        self.temp.cleanup()

    def write_state(self, state):
        self.state_path.write_text(json.dumps(state))

    def state(self):
        return json.loads(self.state_path.read_text())

    def run_helper(self, *args, env=None):
        process = subprocess.run([sys.executable, str(HELPER), *args], text=True,
                                 capture_output=True, env=env or self.env)
        return process.returncode, json.loads(process.stdout)

    def test_refuses_outside_herdr(self):
        env = {**self.env, "HERDR_ENV": ""}
        code, payload = self.run_helper("list", env=env)
        self.assertEqual(code, 3)
        self.assertEqual(payload["error"]["code"], "not_in_herdr")

    def test_spawn_splits_starts_and_prompts_with_contract(self):
        code, payload = self.run_helper("spawn", "--name", "review", "--kind", "claude",
                                        "--task", "Review the diff.")
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["pane_id"], "w1:p2")
        self.assertEqual(payload["status"], "running")
        self.assertEqual(payload["direction"], "right")
        state = self.state()
        split = next(call for call in state["calls"] if call[:2] == ["pane", "split"])
        self.assertIn("--no-focus", split)
        self.assertIn("HERDR_SUBAGENT_PARENT=w1:p1", split)
        self.assertIn(["agent", "start", "review", "--kind", "claude", "--pane", "w1:p2",
                       "--timeout", "60000"], state["calls"])
        self.assertTrue(state["prompts"][0].startswith("Review the diff."))
        self.assertIn(payload["result_file"], state["prompts"][0])

    def test_later_spawns_split_subagent_panes_not_orchestrator(self):
        self.run_helper("spawn", "--name", "one", "--kind", "codex", "--task", "a")
        code, payload = self.run_helper("spawn", "--name", "two", "--kind", "codex",
                                        "--task", "b")
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["split_from"], "w1:p2")
        self.assertEqual(payload["direction"], "down")
        self.assertEqual(self.state()["panes"]["w1:p1"]["width"], 100)

    def test_spawn_reports_blocked_after_prompt(self):
        state = self.state()
        state["prompt_status"] = "blocked"
        self.write_state(state)
        code, payload = self.run_helper("spawn", "--name", "one", "--kind", "claude",
                                        "--task", "a")
        self.assertEqual(code, 4)
        self.assertEqual(payload["status"], "needs_user")

    def test_spawn_reports_unconfirmed_when_turn_start_is_not_seen(self):
        state = self.state()
        state["prompt_error"] = "timeout"
        self.write_state(state)
        code, payload = self.run_helper("spawn", "--name", "one", "--kind", "codex",
                                        "--task", "a")
        self.assertEqual(code, 1)
        self.assertEqual(payload["status"], "unconfirmed")
        self.assertEqual(len(self.state()["prompts"]), 1)

    def test_rejects_duplicate_live_name(self):
        self.run_helper("spawn", "--name", "one", "--kind", "claude", "--task", "a")
        code, payload = self.run_helper("spawn", "--name", "one", "--kind", "claude",
                                        "--task", "b")
        self.assertEqual(code, 1)
        self.assertEqual(payload["error"]["code"], "name_in_use")

    def test_no_room_when_panes_are_small(self):
        state = self.state()
        state["panes"]["w1:p1"] = {"width": 60, "height": 15}
        self.write_state(state)
        code, payload = self.run_helper("spawn", "--name", "one", "--kind", "claude",
                                        "--task", "a")
        self.assertEqual(code, 5)
        self.assertEqual(payload["error"]["code"], "no_room")

    def test_blocked_startup_needs_user_then_resume_sends_task(self):
        state = self.state()
        state["start_error"] = "agent_not_ready"
        self.write_state(state)
        code, payload = self.run_helper("spawn", "--name", "one", "--kind", "claude",
                                        "--task", "do it")
        self.assertEqual(code, 4)
        self.assertEqual(payload["status"], "needs_user")
        self.assertEqual(payload["screen"], "SCREEN TEXT\n")
        self.assertEqual(self.state()["prompts"], [])

        state = self.state()
        state["status"] = "blocked"
        self.write_state(state)
        code, _ = self.run_helper("resume", "--name", "one")
        self.assertEqual(code, 4)
        self.assertEqual(self.state()["prompts"], [])

        state = self.state()
        state["status"] = "idle"
        self.write_state(state)
        code, payload = self.run_helper("resume", "--name", "one")
        self.assertEqual(code, 0, payload)
        self.assertTrue(self.state()["prompts"][0].startswith("do it"))

    def test_wait_reports_blocked_and_collect_reads_result(self):
        _, spawned = self.run_helper("spawn", "--name", "one", "--kind", "claude",
                                     "--task", "a")
        state = self.state()
        state["status"] = "blocked"
        self.write_state(state)
        code, payload = self.run_helper("wait", "--name", "one")
        self.assertEqual(code, 4)
        self.assertEqual(payload["tasks"][0]["agent_status"], "blocked")

        code, payload = self.run_helper("collect", "--name", "one")
        self.assertEqual(code, 1)
        self.assertEqual(payload["source"], "screen")

        Path(spawned["result_file"]).write_text("# Report\n")
        code, payload = self.run_helper("collect", "--name", "one")
        self.assertEqual(code, 0)
        self.assertEqual(payload["report"], "# Report\n")


class HookTests(unittest.TestCase):
    def run_hook(self, event, **env):
        base = {k: v for k, v in os.environ.items()
                if not k.startswith(("HERDR_ENV", "HERDR_SUBAGENT"))}
        process = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event),
                                 text=True, capture_output=True, env={**base, **env})
        self.assertEqual(process.returncode, 0)
        return json.loads(process.stdout) if process.stdout else None

    def test_outside_herdr_allows(self):
        self.assertIsNone(self.run_hook({"tool_name": "Agent", "tool_input": {}}))

    def test_inside_herdr_asks_before_builtin_agent(self):
        result = self.run_hook({"tool_name": "Agent", "tool_input": {}}, HERDR_ENV="1")
        self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "ask")
        self.assertIn("herdr_subagent.py", result["hookSpecificOutput"]
                      ["permissionDecisionReason"])

    def test_inside_herdr_allows_exemptions(self):
        self.assertIsNone(self.run_hook(
            {"tool_name": "Agent", "tool_input": {"subagent_type": "web-fetch"}},
            HERDR_ENV="1"))
        self.assertIsNone(self.run_hook({"tool_name": "Bash", "tool_input": {}},
                                        HERDR_ENV="1"))
        self.assertIsNone(self.run_hook({"tool_name": "Agent", "tool_input": {}},
                                        HERDR_ENV="1", HERDR_SUBAGENT_PARENT="w1:p1"))
        self.assertIsNone(self.run_hook({"tool_name": "Agent", "tool_input": {}},
                                        HERDR_ENV="1", HERDR_SUBAGENTS_ALLOW_BUILTIN="1"))


if __name__ == "__main__":
    unittest.main()
