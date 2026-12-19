"""Controlled, deterministic comparison: what a new session can recover with and without Relay.

No AI agent runs here. Three conditions per scenario, all fed the SAME information by the same simulated session:
  A0  git only: commit messages + README + TODO/FIXME comments (what a developer gets for free)
  A1  hand-kept NOTES.md holding exactly the same sentences that were given to Relay, plus git
  B   Relay: `relay resume` (and `relay brief` reported separately)
Then the code changes under one recorded fact, and we check which condition still presents it as true.
"""
import json
import os
import re
import shutil
import statistics
import subprocess
import time
from pathlib import Path

BASE = Path(os.environ.get("EXP_BASE", ".")).resolve()
RELAY = os.environ.get("RELAY_BIN") or shutil.which("relay") or "relay"
DEMO = Path(__file__).resolve().parents[2] / "examples" / "demo"
TRIALS = 3


def run(cmd, cwd, env=None):
    t = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr, time.perf_counter() - t


def git(cwd, *a):
    return run(["git", "-c", "user.email=t@t", "-c", "user.name=dev", *a], cwd)


def tokens(text):
    return len(text) // 4


# ---------- scenario builders ----------------------------------------------------------------

def build_small(root: Path):
    shutil.copytree(DEMO, root)
    return {
        "commits": ["Move cart totals to integer cents", "Receipt prints totals"],
        "objective": "Cart totals now in integer cents",
        "next": "Add tax line to receipt",
        "decisions": [("Prices in cents not floats", "float rounding broke totals", "shop/cart.py:1")],
        "attempts": [("Tried Decimal for prices", "too slow in the cart loop", ["shop/cart.py"])],
        "tasks": [("Handle empty cart in receipt", "high", ["shop/receipt.py"])],
        "facts": [("total() sums prices in cents", "shop/cart.py", None, None)],
        "mutate": ("shop/cart.py", lambda s: s + "\n# tax now included\nTAX = 0.22\n"),
        "stale_fact": "total() sums prices in cents",
    }


def build_medium(root: Path, n_files=40):
    root.mkdir(parents=True)
    parts = ["api", "worker", "db", "web", "billing"]
    for i in range(n_files):
        d = root / parts[i % len(parts)]
        d.mkdir(exist_ok=True)
        (d / f"mod{i}.py").write_text(
            f'"""Module {i}."""\nfrom {parts[(i + 1) % 5]} import mod{(i + 1) % n_files}\n\n'
            f"def handler_{i}(x):\n    return x + {i}\n\n\ndef helper_{i}(y):\n    return y * {i}\n", encoding="utf-8")
    (root / "api" / "auth.py").write_text("SESSION_TTL = 3600\n\ndef login(user):\n    return token(user)\n\n"
                                         "def token(user):\n    return f'jwt-{user}'\n", encoding="utf-8")
    (root / "worker" / "queue.py").write_text("RETRIES = 3\n# TODO: dead-letter queue for poison jobs\n\n"
                                             "def run(job):\n    return job()\n", encoding="utf-8")
    (root / "db" / "schema.sql").write_text("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE);\n",
                                           encoding="utf-8")
    (root / "README.md").write_text("# Medium app\n\nAPI, worker, billing. Run `python -m api`.\n", encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "test_auth.py").write_text("from api.auth import login\n\ndef test_login():\n"
                                                 "    assert login('a').startswith('jwt')\n", encoding="utf-8")
    return {
        "commits": ["Add JWT login", "Worker retries", "Billing skeleton"],
        "objective": "JWT login works, refresh tokens half done",
        "next": "Finish refresh token rotation in api/auth.py",
        "decisions": [
            ("JWT not server sessions", "API is stateless behind two load balancers", "api/auth.py:6"),
            ("SQLite for dev Postgres in prod", "contributors need zero setup", None),
            ("Retries capped at 3", "payment provider bans after 5 failures", "worker/queue.py:1"),
            ("No ORM", "queries are few and hand-tuned", None),
        ],
        "attempts": [
            ("Tried Redis for sessions", "added an ops dependency nobody wanted", ["api/auth.py"]),
            ("Tried celery for the worker", "windows support broke", ["worker/queue.py"]),
        ],
        "tasks": [
            ("Refresh token rotation", "high", ["api/auth.py"]),
            ("Dead-letter queue for poison jobs", "medium", ["worker/queue.py"]),
            ("Unique email index migration", "medium", ["db/schema.sql"]),
            ("Billing webhook signature check", "high", ["billing/mod4.py"]),
            ("Docs for local setup", "low", ["README.md"]),
        ],
        "facts": [
            ("Session lifetime is one hour", "api/auth.py", 1, 1),
            ("Worker retries three times", "worker/queue.py", 1, 1),
            ("Email is unique in users", "db/schema.sql", 1, 1),
        ],
        "mutate": ("api/auth.py", lambda s: s.replace("SESSION_TTL = 3600", "SESSION_TTL = 900")),
        "stale_fact": "Session lifetime is one hour",
    }


def build_complex(root: Path):
    cfg = build_medium(root, n_files=120)
    for svc in ["svc_a", "svc_b", "shared"]:
        d = root / svc
        d.mkdir()
        for i in range(10):
            (d / f"m{i}.py").write_text(f"from shared import m{i}\n\ndef f{i}():\n    return {i}\n", encoding="utf-8")
    cfg["tasks"].append(("Split shared helpers into a package", "medium", ["shared/m0.py"]))
    cfg["decisions"].append(("shared is read only for svc teams", "two teams edit in parallel", None))
    cfg["parallel"] = True
    return cfg


# ---------- recording a "session 1" in each condition --------------------------------------

def record_relay(root, cfg, env):
    cmds = []
    def r(*a):
        code, out, dt = run([RELAY, *a], root, env)
        cmds.append((a[0], dt, code))
        if code not in (0,):
            print("  !", a[:2], code, out[-300:])
        return out
    for title, reason, at in cfg["decisions"]:
        r("decision", title, "--reason", reason, *(["--at", at] if at else []))
    for approach, lesson, files in cfg["attempts"]:
        r("attempt", approach, "--lesson", lesson, *sum([["--file", f] for f in files], []))
    for title, prio, files in cfg["tasks"]:
        r("task", title, "--priority", prio, *sum([["--file", f] for f in files], []))
    for stmt, f, s, e in cfg["facts"]:
        extra = (["--start", str(s), "--end", str(e)] if s else [])
        r("fact", stmt, "--file", f, *extra)
    r("save", cfg["objective"], "--next", cfg["next"])
    return cmds


def record_notes(root, cfg):
    lines = ["# NOTES", "", f"Where I stopped: {cfg['objective']}", f"Next: {cfg['next']}", "", "## Decisions"]
    lines += [f"- {t}: {r}" for t, r, _ in cfg["decisions"]]
    lines += ["", "## Tried"] + [f"- {a}: {lesson}" for a, lesson, _ in cfg["attempts"]]
    lines += ["", "## Tasks"] + [f"- [{p}] {t}" for t, p, _ in cfg["tasks"]]
    lines += ["", "## Facts"] + [f"- {s} ({f})" for s, f, *_ in cfg["facts"]]
    (root / "NOTES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------- what a new session sees --------------------------------------------------------

def baseline_git(root):
    _, log, _ = git(root, "log", "--format=%s")
    readme = (root / "README.md").read_text(encoding="utf-8") if (root / "README.md").exists() else ""
    todos = []
    for p in root.rglob("*"):
        if p.is_file() and ".git" not in p.parts and ".relay" not in p.parts and p.name != "NOTES.md":
            try:
                for line in p.read_text(encoding="utf-8").splitlines():
                    if re.search(r"TODO|FIXME", line):
                        todos.append(line.strip())
            except UnicodeDecodeError:
                pass
    return log + "\n" + readme + "\n" + "\n".join(todos)


def items(cfg):
    """Ground truth: what the next session needs, with a distinctive phrase to look for."""
    out = [("objective", cfg["objective"]), ("next step", cfg["next"])]
    out += [("decision", t) for t, *_ in cfg["decisions"]]
    out += [("decision reason", r) for _, r, _ in cfg["decisions"]]
    out += [("failed attempt", a) for a, *_ in cfg["attempts"]]
    out += [("lesson", lesson) for _, lesson, _ in cfg["attempts"]]
    out += [("open task", t) for t, *_ in cfg["tasks"]]
    out += [("fact", s) for s, *_ in cfg["facts"]]
    return out


def norm(s):
    return re.sub(r"\s+", " ", s.lower())


def coverage(text, cfg):
    t = norm(text)
    hits = {}
    for kind, phrase in items(cfg):
        hits.setdefault(kind, [0, 0])
        hits[kind][1] += 1
        if norm(phrase) in t:
            hits[kind][0] += 1
    found = sum(v[0] for v in hits.values()); total = sum(v[1] for v in hits.values())
    return found, total, hits


def stale_presented_as_valid(text, cfg):
    """'flagged' if the changed fact carries a warning on its line or just above, 'absent', else 'presented as valid'."""
    t = text.lower()
    phrase = cfg["stale_fact"].lower()
    if phrase not in t:
        return "absent"
    for line in text.splitlines():
        if phrase in line.lower():
            if re.search(r"check again|stale|changed|to check|recheck|verify|doubt", line, re.I):
                return "flagged"
    window = t[max(0, t.find(phrase) - 160): t.find(phrase)]
    if re.search(r"check again|stale|to check", window):
        return "flagged"
    return "presented as valid"


# ---------- one trial ------------------------------------------------------------------------

def trial(name, builder, work: Path, k):
    root = work / f"{name}-{k}"
    if root.exists():
        shutil.rmtree(root)
    env = dict(os.environ, RELAY_HOME=str(work / f"home-{name}-{k}"), NO_COLOR="1", PYTHONIOENCODING="utf-8")
    cfg = builder(root)
    git(root, "init", "-q"); git(root, "add", "-A"); git(root, "commit", "-qm", cfg["commits"][0])
    for c in cfg["commits"][1:]:
        git(root, "commit", "-q", "--allow-empty", "-m", c)
    res = {"scenario": name, "trial": k, "files": sum(1 for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)}

    code, out, dt = run([RELAY, "init"], root, env)
    res["init_s"] = dt
    cmds = record_relay(root, cfg, env)
    res["record_cmds"] = len(cmds)
    res["record_s"] = sum(c[1] for c in cmds)
    res["record_failed"] = sum(1 for c in cmds if c[2] != 0)
    record_notes(root, cfg)

    a0 = baseline_git(root)
    a1 = a0 + "\n" + (root / "NOTES.md").read_text(encoding="utf-8")
    _, resume, dt_r = run([RELAY, "resume"], root, env)
    _, brief, dt_b = run([RELAY, "brief"], root, env)
    res["resume_s"], res["brief_s"] = dt_r, dt_b
    for label, text in [("A0_git", a0), ("A1_notes", a1), ("B_resume", resume), ("B_brief", brief)]:
        f, tot, hits = coverage(text, cfg)
        res[f"{label}_coverage"] = f"{f}/{tot}"
        res[f"{label}_hits"] = {k2: f"{v[0]}/{v[1]}" for k2, v in hits.items()}
        res[f"{label}_tokens"] = tokens(text)
        res[f"{label}_lines"] = len([line for line in text.splitlines() if line.strip()])

    # interruption: code changes under one fact
    path, fn = cfg["mutate"]
    p = root / path
    p.write_text(fn(p.read_text(encoding="utf-8")), encoding="utf-8")
    git(root, "commit", "-qam", "change")
    _, resume2, _ = run([RELAY, "resume"], root, env)
    _, brief2, _ = run([RELAY, "brief"], root, env)
    a1b = baseline_git(root) + "\n" + (root / "NOTES.md").read_text(encoding="utf-8")
    res["after_change"] = {"A1_notes": stale_presented_as_valid(a1b, cfg),
                           "B_resume": stale_presented_as_valid(resume2, cfg),
                           "B_brief": stale_presented_as_valid(brief2, cfg)}
    _, save2, dt_s = run([RELAY, "save", "Checked after the change"], root, env)
    res["save_s"] = dt_s
    res["save_reports_stale"] = bool(re.search(r"stale|check again", save2, re.I))
    # known limitation: a save without --next hides the earlier next step
    _, resume3, _ = run([RELAY, "resume"], root, env)
    res["next_after_save_without_next"] = norm(cfg["next"]) in norm(resume3)

    # handoff to a fresh copy of the code, without .relay
    _, share, dt_h = run([RELAY, "share", "--summary", f"{name} project: {cfg['objective']}"], root, env)
    res["share_s"] = dt_h
    link = root / ".relay" / "handoff.link"
    htext = link.read_text(encoding="utf-8", errors="replace") if link.exists() else ""
    f, tot, hits = coverage(htext, cfg)
    res["handoff_coverage"] = f"{f}/{tot}"
    res["handoff_hits"] = {k2: f"{v[0]}/{v[1]}" for k2, v in hits.items()}
    res["handoff_tokens"] = tokens(htext)
    clone = work / f"{name}-{k}-recv"
    if clone.exists():
        shutil.rmtree(clone)
    shutil.copytree(root, clone, ignore=shutil.ignore_patterns(".relay", ".git"))
    env2 = dict(env, RELAY_HOME=str(work / f"home-recv-{name}-{k}"))
    c1, out1, _ = run([RELAY, "check", str(link)], clone, env2)
    res["check_same_code_exit"] = c1
    q = clone / path
    q.write_text(q.read_text(encoding="utf-8") + "\n# receiver edit\n", encoding="utf-8")
    c2, out2, _ = run([RELAY, "check", str(link)], clone, env2)
    res["check_after_receiver_edit_exit"] = c2
    res["check_after_receiver_edit_flags"] = bool(re.search(r"check again|differ", out2, re.I))
    res["_check_out"] = out1[-600:]
    res["_check_out2"] = out2[-600:]

    if cfg.get("parallel"):
        e1 = dict(env, RELAY_SESSION="s-one"); e2 = dict(env, RELAY_SESSION="s-two")
        o = []
        o.append(run([RELAY, "session", "start", "--id", "s-one", "--provider", "claude-code", "--simulated", "--task", "Refresh token rotation"], root, e1))
        o.append(run([RELAY, "session", "start", "--id", "s-two", "--provider", "codex", "--simulated", "--task", "Login tests"], root, e2))
        o.append(run([RELAY, "claim", "api/auth.py", "--session", "s-one"], root, e1))
        pf = run([RELAY, "preflight", "--session", "s-two", "--task", "Login tests", "--scope", "api/*"], root, e2)
        res["parallel_setup"] = [(x[0], x[1][-200:]) for x in o]
        res["parallel_conflict_reported"] = "CONFLICT" in pf[1]
        sess = run([RELAY, "sessions"], root, e1)
        res["sessions_lists_both"] = ("s-one" in sess[1] and "s-two" in sess[1])
        res["parallel_preflight_excerpt"] = [line for line in pf[1].splitlines() if "CONFLICT" in line][:2] or pf[1][-400:]
    res["_resume_text"] = resume
    res["_resume_after_change"] = resume2
    res["_brief_after_change"] = brief2
    return res


def main():
    work = BASE / os.environ.get("EXP_DIR", "exp")
    work.mkdir(exist_ok=True)
    results = []
    for name, builder in [("A-small", build_small), ("B-medium", build_medium), ("C-complex", build_complex)]:
        for k in range(1, TRIALS + 1):
            print(f"{name} trial {k}", flush=True)
            results.append(trial(name, builder, work, k))
    (BASE / "experiment-results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    for name in ["A-small", "B-medium", "C-complex"]:
        rs = [r for r in results if r["scenario"] == name]
        r0 = rs[0]
        print(f"\n=== {name}: {r0['files']} files")
        for key in ["A0_git_coverage", "A1_notes_coverage", "B_resume_coverage", "B_brief_coverage", "handoff_coverage"]:
            print(f"  {key}: {sorted({r[key] for r in rs})}")
        print("  tokens A0/A1/resume/brief/handoff:", r0["A0_git_tokens"], r0["A1_notes_tokens"], r0["B_resume_tokens"], r0["B_brief_tokens"], r0["handoff_tokens"])
        print("  after change:", [r["after_change"] for r in rs])
        print("  save reports stale:", {r["save_reports_stale"] for r in rs}, " next kept after save w/o --next:", {r["next_after_save_without_next"] for r in rs})
        for key in ["init_s", "record_s", "resume_s", "brief_s", "save_s", "share_s"]:
            print(f"  {key}: median {statistics.median(r[key] for r in rs):.2f}  ({', '.join(f'{r[key]:.2f}' for r in rs)})")
        print("  record cmds:", r0["record_cmds"], " failed:", {r["record_failed"] for r in rs})
        print("  check exit same code / after receiver edit / flags:", {(r["check_same_code_exit"], r["check_after_receiver_edit_exit"], r["check_after_receiver_edit_flags"]) for r in rs})
        print("  B_resume hits:", r0["B_resume_hits"])
        print("  B_brief hits:", r0["B_brief_hits"])
        print("  handoff hits:", r0["handoff_hits"])
        if "parallel_conflict_reported" in r0:
            print("  parallel:", {(r["parallel_conflict_reported"], r["sessions_lists_both"]) for r in rs}, r0["parallel_preflight_excerpt"], r0["parallel_setup"])


if __name__ == "__main__":
    main()
