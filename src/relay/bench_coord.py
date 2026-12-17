"""`relay benchmark coordination`: measurements of Relay's coordination layer, taken on this machine.

Everything runs the real `relay` command line (a new process per call, as hooks do) on a synthetic project in a
temporary folder that is deleted afterwards. Sessions are simulated: they are registered with the provider name
"benchmark-sim" and no coding agent is involved. Nothing here estimates agent behaviour, and there is no overall score.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import __version__

PROVIDER = "benchmark-sim"
FILES = {
    "app/cart.py": "from app.prices import price\n\n\ndef total(items):\n    return sum(price(i) for i in items)\n",
    "app/prices.py": "PRICES = {'apple': 50}\n\n\ndef price(name):\n    return PRICES[name]\n",
    "app/receipt.py": "def render(total):\n    return f'Total: {total}'\n",
    "docs/guide.md": "# Guide\n\nRun the shop.\n",
    "docs/api.md": "# API\n",
    "tests/test_cart.py": "from app.cart import total\n\n\ndef test_total():\n    assert total(['apple']) == 50\n",
}

# (name, steps of session A, steps of session B, the conflict kinds Relay should report). Fixed before measuring.
# A step is ("scope", path-or-glob), ("claim", type, resource), ("release",) or ("end",).
SCENARIOS: list[tuple] = [
    ("same file claimed by both", [("claim", "file", "app/cart.py")], [("claim", "file", "app/cart.py")], {"exact"}),
    ("file inside a declared folder", [("scope", "app")], [("claim", "file", "app/cart.py")], {"directory"}),
    ("glob covering a claimed file", [("scope", "docs/**")], [("claim", "file", "docs/guide.md")], {"scope"}),
    ("file that imports the other", [("claim", "file", "app/prices.py")], [("claim", "file", "app/cart.py")], {"dependency"}),
    ("same port", [("claim", "port", "8787")], [("claim", "port", "8787")], {"shared_resource"}),
    ("different files, no import", [("claim", "file", "app/receipt.py")], [("claim", "file", "docs/api.md")], set()),
    ("disjoint globs", [("scope", "app/**")], [("scope", "docs/**")], set()),
    ("claim released before the other", [("claim", "file", "app/cart.py"), ("release",)],
     [("claim", "file", "app/cart.py")], set()),
    ("first session ended", [("claim", "file", "app/cart.py"), ("end",)], [("claim", "file", "app/cart.py")], set()),
    ("different ports", [("claim", "port", "8787")], [("claim", "port", "8788")], set()),
]


class Bench:
    def __init__(self, base: Path):
        self.base = base
        self.env = {k: v for k, v in os.environ.items() if k != "RELAY_SESSION"}
        self.env.update(RELAY_HOME=str(base / "home"), PYTHONIOENCODING="utf-8")
        # the processes must run this same copy of Relay, not another one installed elsewhere
        here = str(Path(__file__).resolve().parents[1])
        self.env["PYTHONPATH"] = os.pathsep.join(p for p in (here, os.environ.get("PYTHONPATH", "")) if p)

    def relay(self, cwd: Path, *args: str, stdin: str | None = None) -> tuple[int, str, float]:
        began = time.perf_counter()
        done = subprocess.run([sys.executable, "-m", "relay.cli", *args], cwd=cwd, env=self.env, input=stdin or "",
                              capture_output=True, text=True, encoding="utf-8", timeout=120)
        return done.returncode, done.stdout + done.stderr, time.perf_counter() - began

    def project(self, name: str) -> Path:
        root = self.base / name
        for path, text in FILES.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding="utf-8")
        if shutil.which("git"):
            for args in (["init", "-q"], ["add", "."], ["-c", "user.name=bench", "-c", "user.email=bench@example.invalid",
                                                       "commit", "-q", "-m", "synthetic project"]):
                subprocess.run(["git", *args], cwd=root, capture_output=True)
        code, out, _ = self.relay(root, "init")
        if code:
            raise RuntimeError(f"relay init failed in the synthetic project: {out[-400:]}")
        return root

    def session(self, root: Path, task: str) -> str:
        code, out, _ = self.relay(root, "session", "start", "--provider", PROVIDER, "--task", task, "--simulated", "--json")
        if code:
            raise RuntimeError(out[-400:])
        return json.loads(out)["session_id"]

    def json(self, root: Path, *args: str):
        code, out, _ = self.relay(root, *args, "--json")
        if code:
            raise RuntimeError(f"relay {' '.join(args)} failed: {out[-400:]}")
        return json.loads(out)

    def events(self, root: Path, *args: str) -> list[dict]:
        """`relay event log --json` prints one JSON object per line."""
        code, out, _ = self.relay(root, "event", "log", *args, "--json")
        if code:
            raise RuntimeError(f"relay event log failed: {out[-400:]}")
        return [json.loads(line) for line in out.splitlines() if line.strip().startswith("{")]


def _ms(values: list[float]) -> dict:
    ordered = sorted(values)
    return {"median_ms": round(statistics.median(ordered) * 1000), "max_ms": round(ordered[-1] * 1000),
            "runs": len(ordered)}


def detection(bench: Bench, trials: int) -> dict:
    rows, tp, fp, fn = [], 0, 0, 0
    for index, (name, steps_a, steps_b, expected) in enumerate(SCENARIOS):
        found_kinds: list[set] = []
        for trial in range(trials):
            root = bench.project(f"detect-{index}-{trial}")
            ids = [bench.session(root, "A"), bench.session(root, "B")]
            for sid, steps in zip(ids, (steps_a, steps_b), strict=True):
                claim_id = None
                for step in steps:
                    if step[0] == "scope":
                        bench.relay(root, "preflight", "--session", sid, "--task", "work", "--scope", step[1])
                    elif step[0] == "claim":
                        code, out, _ = bench.relay(root, "claim", step[2], "--type", step[1], "--session", sid, "--json")
                        claim_id = _claim_id(out) if code == 0 else None
                    elif step[0] == "release" and claim_id:
                        bench.relay(root, "release", claim_id, "--session", sid)
                    elif step[0] == "end":
                        bench.relay(root, "session", "end", sid, "--completed")
            found_kinds.append({c["kind"] for c in bench.json(root, "conflicts")})
        stable = all(k == found_kinds[0] for k in found_kinds)
        got = found_kinds[0]
        tp += len(got & expected)
        fp += len(got - expected)
        fn += len(expected - got)
        rows.append({"scenario": name, "expected": sorted(expected) or ["none"], "reported": sorted(got) or ["none"],
                     "same_every_trial": stable, "correct": got == expected and stable})
    return {"scenarios": rows, "true_positives": tp, "false_positives": fp, "missed": fn}


def _claim_id(out: str) -> str | None:
    data = json.loads(out)
    return (data.get("claim") or data).get("claim_id")


def strict_race(bench: Bench, trials: int, writers: int) -> dict:
    """Several processes claim one file at the same moment under the strict policy: only one should win."""
    results = []
    for trial in range(trials):
        root = bench.project(f"race-{trial}")
        bench.relay(root, "coordination", "policy", "strict")
        ids = [bench.session(root, f"writer {i}") for i in range(writers)]
        with ThreadPoolExecutor(writers) as pool:
            codes = list(pool.map(lambda sid, here=root: bench.relay(here, "claim", "app/cart.py", "--session", sid)[0], ids))
        active = [c for c in bench.json(root, "claims") if c["resource"] == "app/cart.py"]
        results.append({"won": codes.count(0), "refused": codes.count(3),
                        "other_exit": len(codes) - codes.count(0) - codes.count(3), "claims_recorded": len(active)})
    return {"writers": writers, "trials": results,
            "exactly_one_winner_every_trial": all(r["won"] == 1 and r["claims_recorded"] == 1 for r in results)}


def event_log(bench: Bench, writers: int, each: int) -> dict:
    """Concurrent processes append events; the log should keep all of them, numbered without gaps."""
    root = bench.project("events")
    ids = [bench.session(root, f"writer {i}") for i in range(writers)]
    start = max([e["seq"] for e in bench.events(root)] or [0])

    def write(sid: str) -> int:
        failures = 0
        for n in range(each):
            code, _, _ = bench.relay(root, "event", "emit", "session_heartbeat", "--session", sid, "--payload",
                                     json.dumps({"n": n}), "--source", PROVIDER)
            failures += code != 0
        return failures

    with ThreadPoolExecutor(writers) as pool:
        failures = sum(pool.map(write, ids))
    events = bench.events(root, "--since", str(start))
    beats = [e for e in events if e["type"] == "session_heartbeat"]
    seqs = [e["seq"] for e in events]
    return {"writers": writers, "events_each": each, "expected": writers * each, "recorded": len(beats),
            "failed_writes": failures, "sequence_without_gaps": bool(seqs) and seqs == list(range(start + 1, start + 1 + len(seqs)))}


def latency(bench: Bench, trials: int) -> dict:
    root = bench.project("latency")
    other = bench.session(root, "other work")
    bench.relay(root, "claim", "app/receipt.py", "--session", other)
    commands = ("hook session-start", "hook prompt", "preflight", "claim", "sessions", "conflicts", "hook stop")
    timings: dict[str, list[float]] = {k: [] for k in commands}
    for trial in range(trials):
        sid = f"bench-hook-{trial}"
        hook_input = json.dumps({"session_id": sid, "source": "startup", "cwd": str(root)})
        steps = (("hook", "session-start"), ("hook", "prompt"),
                 ("preflight", "--session", sid, "--task", "t", "--scope", "app/cart.py"),
                 ("claim", "app/cart.py", "--session", sid), ("sessions",), ("conflicts",), ("hook", "stop"))
        for label, args in zip(commands, steps, strict=True):
            code, text, seconds = bench.relay(root, *args, stdin=hook_input if args[0] == "hook" else None)
            if code not in (0, 1):
                raise RuntimeError(f"relay {' '.join(args)} failed: {text[-300:]}")
            timings[label].append(seconds)
        bench.relay(root, "hook", "session-end", stdin=hook_input)
    out = {label: _ms(values) for label, values in timings.items()}
    out["relay --version (start-up only)"] = _ms([bench.relay(root, "--version")[2] for _ in range(trials)])
    return out


def recovery(bench: Bench) -> dict:
    root = bench.project("recovery")
    bench.relay(root, "checkpoint", "before the change")
    (root / "app/cart.py").write_text(FILES["app/cart.py"] + "\n# changed\n", encoding="utf-8")
    (root / "docs/guide.md").write_text("# Guide\n\nChanged.\n", encoding="utf-8")
    (root / "app/discounts.py").write_text("RATE = 0.1\n", encoding="utf-8")
    (root / "docs/api.md").unlink()
    truth = {"changed": ["app/cart.py", "docs/guide.md"], "added": ["app/discounts.py"], "deleted": ["docs/api.md"]}
    report = bench.json(root, "recover")
    got = {k: sorted(report.get(k, [])) for k in truth}
    return {"expected": truth, "reported": got, "exact_match": got == truth}


def handoff(bench: Bench) -> dict:
    root = bench.project("handoff")
    bench.relay(root, "fact", "Prices are looked up by name", "--file", "app/prices.py")
    bench.relay(root, "fact", "Receipts are plain text", "--file", "app/receipt.py")
    bench.relay(root, "share", "--summary", "synthetic shop")
    (root / "app/prices.py").write_text("PRICES = {'apple': 55}\n\n\ndef price(name):\n    return PRICES.get(name, 0)\n",
                                        encoding="utf-8")
    code, out, _ = bench.relay(root, "check", str(root / ".relay" / "handoff.link"))
    flagged = [line for line in out.splitlines() if line.startswith("CHECK AGAIN")]
    stale = any("prices" in line.lower() for line in flagged)
    false_alarm = any("receipt" in line.lower() for line in flagged)
    return {"facts": 2, "changed_sources": 1, "stale_fact_flagged": stale, "unchanged_fact_flagged": false_alarm,
            "correct": stale and not false_alarm}


def run(trials: int = 3, writers: int = 4, events_each: int = 10) -> dict:
    began = time.perf_counter()
    base = Path(tempfile.mkdtemp(prefix="relay-bench-"))
    try:
        bench = Bench(base)
        result = {
            "environment": {"relay": __version__, "python": platform.python_version(),
                            "system": f"{platform.system()} {platform.release()} {platform.machine()}",
                            "sqlite": sqlite3.sqlite_version, "git": _version(["git", "--version"]),
                            "agents": "none: sessions are simulated (marked simulated, provider benchmark-sim)"},
            "configuration": {"trials": trials, "concurrent_writers": writers, "events_per_writer": events_each,
                              "policy": "advisory, except the race test (strict)"},
            "detection": detection(bench, trials),
            "strict_race": strict_race(bench, trials, writers),
            "event_log": event_log(bench, writers, events_each),
            "latency": latency(bench, max(trials, 5)),
            "recovery": recovery(bench),
            "handoff": handoff(bench),
        }
    finally:
        shutil.rmtree(base, ignore_errors=True)
    result["seconds"] = round(time.perf_counter() - began, 1)
    return result


def _version(command: list[str]) -> str:
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=10).stdout.strip() or "not found"
    except OSError:
        return "not found"


def markdown(r: dict) -> str:
    env, conf, det = r["environment"], r["configuration"], r["detection"]
    lines = ["# Relay coordination benchmark", "",
             "Measured by `relay benchmark coordination` on this machine. Every number below was measured in this run; "
             "none is estimated. There is no overall score.", "",
             "## Methodology", "",
             "- A synthetic project (6 small files, a git repository when git is available) is created in a temporary folder "
             "for each case and deleted at the end. No real project is touched.",
             "- Every step runs the real `relay` command in a new process, as Claude Code's hooks do, so times include "
             "Python start-up.",
             "- Sessions are **simulated**: registered with `--simulated` as provider `benchmark-sim`. No coding agent runs, so this measures "
             "Relay's bookkeeping, not how well an agent follows it.", "",
             "## Environment and configuration", "",
             f"- Relay {env['relay']}, Python {env['python']}, {env['system']}, SQLite {env['sqlite']}, {env['git']}",
             f"- Agents: {env['agents']}",
             f"- Trials per case: {conf['trials']}; concurrent writers: {conf['concurrent_writers']}; "
             f"events per writer: {conf['events_per_writer']}; policy: {conf['policy']}",
             f"- Total time: {r['seconds']} s", "",
             "## Conflict detection", "",
             "Two simulated sessions per scenario; the expected kinds were fixed before measuring.", "",
             "| Scenario | Expected | Reported | Same every trial | Correct |", "|---|---|---|---|---|"]
    lines += [f"| {s['scenario']} | {', '.join(s['expected'])} | {', '.join(s['reported'])} | "
              f"{'yes' if s['same_every_trial'] else 'no'} | {'yes' if s['correct'] else 'NO'} |" for s in det["scenarios"]]
    lines += ["", f"Conflicts reported correctly: {det['true_positives']}; reported where none was expected: "
              f"{det['false_positives']}; missed: {det['missed']}.", ""]
    race = r["strict_race"]
    lines += ["## Claims at the same moment (strict policy)", "",
              f"{race['writers']} processes claim the same file at once, {len(race['trials'])} trials.", "",
              "| Trial | Won | Refused | Other exit | Claims recorded |", "|---|---|---|---|---|"]
    lines += [f"| {i + 1} | {t['won']} | {t['refused']} | {t['other_exit']} | {t['claims_recorded']} |"
              for i, t in enumerate(race["trials"])]
    lines += ["", f"Exactly one winner in every trial: {'yes' if race['exactly_one_winner_every_trial'] else 'NO'}.", ""]
    ev = r["event_log"]
    lines += ["## Event log under concurrent writers", "",
              f"{ev['writers']} processes each append {ev['events_each']} events at the same time: expected "
              f"{ev['expected']}, recorded {ev['recorded']}, failed writes {ev['failed_writes']}, "
              f"sequence without gaps: {'yes' if ev['sequence_without_gaps'] else 'NO'}.", "",
              "## Time per command", "",
              "| Command | Median | Slowest | Runs |", "|---|---|---|---|"]
    lines += [f"| `{k}` | {v['median_ms']} ms | {v['max_ms']} ms | {v['runs']} |" for k, v in r["latency"].items()]
    lines += ["", "`hook prompt` runs on every message in Claude Code; `hook session-start` once per session.", ""]
    rec, ho = r["recovery"], r["handoff"]
    lines += ["## Recovery and handoff", "",
              "- Recovery after a checkpoint, with 2 files changed, 1 added and 1 deleted: "
              + ("exact match" if rec["exact_match"] else "MISMATCH " + json.dumps(rec["reported"])) + ".",
              f"- Handoff with 2 facts, one source changed afterwards: stale fact flagged "
              f"{'yes' if ho['stale_fact_flagged'] else 'NO'}, unchanged fact flagged {'YES' if ho['unchanged_fact_flagged'] else 'no'}.", "",
              "## Limitations", "",
              "- Synthetic project and simulated sessions: it says nothing about whether an agent reads and respects "
              "warnings, or about time or tokens saved in a real session.",
              "- Small trial counts on one machine; times depend on the disk, antivirus and Python start-up.",
              "- Conflict detection is checked only against the scenarios listed; other overlaps (for example two "
              "worktrees) are not covered here.",
              "- Codex is not involved."]
    return "\n".join(lines) + "\n"
