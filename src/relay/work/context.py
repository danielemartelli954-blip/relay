"""Context resolver: the few notes from a project's existing Relay memory that matter for one Work Package.

Deterministic and bounded. It reuses the memory Relay already keeps (facts, decisions, lessons, open tasks) instead
of a second memory engine, ranks by word overlap with the package and by the files it names, and stops at a budget.
It never sends the whole memory, and never reads memory that was not set up on this computer.
"""
from __future__ import annotations

import re
from pathlib import Path

from ..engine import Relay, foreign
from ..models import Attempt, Decision, Fact, Task, decided

STOP = set("""a an and are as at be by for from has have in is it its of on or that the this to was were will with
il lo la i gli le un una e di da in con su per tra fra che non del della dei delle al alla""".split())
BUDGET_CHARS = 2400  # about 600 tokens


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-zA-Z0-9_]{3,}", text.lower()) if w not in STOP}


def resolve(pkg, budget: int = BUDGET_CHARS) -> list[str]:
    """Bullet lines for the agent brief, best first. Empty when the project has no Relay memory here."""
    root = Path(pkg.project.root) if pkg.project.root else None
    if root is None or not root.is_dir() or foreign(root):
        return []
    relay = Relay(root)
    try:
        if not relay.initialized():
            return []
    except ValueError:
        return []
    want = _words(" ".join([pkg.intent.title, pkg.intent.goal, *pkg.acceptance_criteria,
                            *pkg.requirements.functional, *pkg.requirements.constraints]))
    files = set(pkg.context.relevant_files)
    scored: list[tuple[float, str]] = []

    def add(score: float, line: str) -> None:
        if score > 0:
            scored.append((score, line))

    for d in relay.items("decision", Decision):
        if d.superseded_by:
            continue
        touch = any(e.file in files for e in d.evidence)
        add(len(want & _words(f"{d.title} {d.reason}")) + (3 if touch else 0) + 0.5,
            f"- decision {d.id}: {decided(d)}")
    for a in relay.items("attempt", Attempt):
        if a.outcome != "failed":
            continue
        add(len(want & _words(f"{a.approach} {a.lesson}")) + (3 if files & set(a.files) else 0),
            f"- tried and failed {a.id}: {a.approach}" + (f" (lesson: {a.lesson})" if a.lesson else ""))
    for f in relay.items("fact", Fact):
        if f.retired or f.status == "invalidated":
            continue
        touch = bool(f.source and f.source.file in files)
        mark = " [CHECK AGAIN]" if f.status == "stale" else ""
        add(len(want & _words(f.statement)) + (3 if touch else 0), f"- fact {f.id}{mark}: {f.statement}")
    for t in relay.items("task", Task):
        if t.state in ("done", "abandoned"):
            continue
        add(len(want & _words(t.title)) + (2 if files & set(t.files) else 0), f"- open task {t.id}: {t.title}")

    out, used = [], 0
    for _, line in sorted(scored, key=lambda s: -s[0]):
        if used + len(line) > budget:
            break
        out.append(line)
        used += len(line)
    return out
