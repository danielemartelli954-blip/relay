"""Semantic time travel: why is this line like this? Only recorded evidence, never guesses."""
from __future__ import annotations

from . import symbols
from .engine import Relay, _git, _is_secret, _read
from .models import Decision, clean, local


def parse_target(relay: Relay, target: str) -> tuple[str, int, str]:
    name, _, number = target.rpartition(":")
    name = name.replace("\\", "/").removeprefix("./")
    path = (relay.root / name).resolve()
    if not name or not number.isdigit() or not path.is_relative_to(relay.root) or _is_secret(name):
        raise ValueError("use: relay why <file>:<line>")
    text = _read(path)
    if text is None:
        raise ValueError(f"not a readable project file: {name}")
    lines = text.split("\n")
    line = int(number)
    if not 1 <= line <= len(lines):
        raise ValueError(f"{name} has {len(lines)} lines")
    return name, line, lines[line - 1]


def history(relay: Relay, name: str, line: int) -> list[dict]:
    """Commits that touched this line, oldest first."""
    out = _git(relay.root, "log", f"-L{line},{line}:{name}", "--no-patch", "--no-ext-diff",
               "--no-show-signature", "--date=short", "--pretty=%x1e%H%x1f%ad%x1f%an%x1f%s%x1f%b")
    commits = []
    for record in (out or "").split("\x1e")[1:]:
        parts = record.split("\x1f")
        if len(parts) >= 5:
            commits.append({"hash": parts[0], "date": parts[1], "author": parts[2],
                            "subject": clean(parts[3]), "body": clean(parts[4])})
    return commits[::-1]


def why(relay: Relay, target: str) -> dict:
    name, line, content = parse_target(relay, target)
    commits = history(relay, name, line)
    hashes = [c["hash"] for c in commits]
    decisions = []
    for d in relay.items("decision", Decision):
        by_commit = d.commit and any(h.startswith(d.commit) for h in hashes)
        by_line = any(r.file == name and (r.start is None or r.start <= line <= (r.end or r.start))
                      for r in d.evidence)
        if by_commit or by_line:
            decisions.append(d)
    tests = []
    if symbols.supported(name):
        sources = {n: _read(relay.root / n) or "" for n in relay.snapshot() if symbols.supported(n)}
        tests = [n for n, _ in symbols.dependents(symbols.graph(sources), name) if "test" in n.lower()]
    result = {
        "file": name, "line": line, "content": clean(content), "commits": commits, "decisions": decisions,
        "breaking": [c for c in commits if "BREAKING" in c["subject"] + c["body"]], "tests": tests,
    }
    result["confidence"], result["next"] = _assess(relay, result)
    return result


def _assess(relay: Relay, result: dict) -> tuple[str, list[str]]:
    """How much the answer rests on, and what to do about it. Rules, not a score."""
    name, line, decisions = result["file"], result["line"], result["decisions"]
    tips = []
    stale = [d for d in decisions for r in d.evidence if relay._holds(r) != "same"]
    if not decisions:
        confidence = "history only" if result["commits"] else "nothing recorded"
        tips.append(f'Record the reason: relay decision "..." --reason "..." --at {name}:{line}')
    elif stale:
        confidence = "recorded, but the code changed since"
        tips.append(f"Check that '{stale[0].title}' is still true.")
    else:
        confidence = "recorded" if any(r.file == name for d in decisions for r in d.evidence) else "linked by commit only"
    if result["breaking"]:
        tips.append("This line has a commit marked BREAKING: check its callers.")
    if result["tests"]:
        tips.append("Run these tests after changing it: " + ", ".join(result["tests"][:5]))
    return confidence, tips


def report(result: dict) -> str:
    out = [f"# Why {result['file']}:{result['line']}", "", "```", result["content"], "```", ""]
    if result["decisions"]:
        for d in result["decisions"]:
            out += [f"## Decision: {d.title}", f"Why: {d.reason}"]
            if d.alternatives:
                out.append(f"Alternatives considered: {', '.join(d.alternatives)}")
            out.append(f"Recorded {local(d.made_at):%Y-%m-%d}" + (f" by {d.author}" if d.author else ""))
    else:
        out.append("No recorded decision for this line.")
    out += ["", f"Evidence: {result['confidence']}"]
    out += ["", "## History of the line"]
    if not result["commits"]:
        out.append("No git history (not committed, or not a git project).")
    for c in result["commits"]:
        out.append(f"- {c['date']} {c['hash'][:7]} {c['author']}: {c['subject']}"
                   + (f"\n  {c['body']}" if c["body"] else ""))
    if result["breaking"]:
        out += ["", "## Marked BREAKING"] + [f"- {c['hash'][:7]} {c['subject']}" for c in result["breaking"]]
    if result["tests"]:
        out += ["", "## Tests that import this file (not run)"] + [f"- {t}" for t in result["tests"]]
    if result["next"]:
        out += ["", "## Next"] + [f"- {tip}" for tip in result["next"]]
    return "\n".join(out) + "\n"
