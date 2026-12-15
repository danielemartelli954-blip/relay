"""A minimal Relay adapter: how any tool can join the coordination layer through the CLI.

It registers a session, declares its work, claims a file, records an event, and releases and
ends cleanly. It talks to Relay only through `relay` commands and their --json output, so it
needs no import of Relay's code and works from any language that can run a process.

    python examples/adapters/minimal_adapter.py --provider my-tool --file src/app.py

Run it inside a project. Exit code 3 from `relay claim` means the coordination policy refused
the claim because it overlaps another session's work.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

RELAY = [sys.executable, "-m", "relay.cli"]


def relay(*args: str, allow: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
    done = subprocess.run([*RELAY, *args], capture_output=True, text=True, encoding="utf-8")
    if done.returncode not in allow:
        raise SystemExit(f"relay {' '.join(args)} failed ({done.returncode}): {done.stderr.strip()}")
    return done


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default="example-adapter")
    parser.add_argument("--file", required=True, help="the file this tool is about to change")
    parser.add_argument("--task", default="Example change")
    opts = parser.parse_args()

    session = json.loads(relay("session", "start", "--provider", opts.provider, "--task", opts.task,
                               "--scope", opts.file, "--json").stdout)
    sid = session["session_id"]
    print(f"registered {sid}")

    claimed = relay("claim", opts.file, "--session", sid, "--reason", opts.task, "--json", allow=(0, 3))
    if claimed.returncode == 3:
        print("the policy refused the claim: another session is working there", file=sys.stderr)
        relay("session", "end", sid)
        return 3
    result = json.loads(claimed.stdout)
    for conflict in result["conflicts"]:
        print(f"warning [{conflict['severity']}]: {conflict['explanation']}")

    # ... the tool does its work here, sending a heartbeat now and then ...
    relay("session", "status", sid, "active")
    relay("event", "emit", "task_started", "--session", sid, "--source", opts.provider,
          "--payload", json.dumps({"task": opts.task}), "--idempotency-key", f"{sid}:task-started")

    relay("release", result["claim"]["claim_id"], "--session", sid)
    relay("session", "end", sid, "--completed")
    print(f"released and ended {sid}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
