"""Views of the stored state: handoff, digest, card, impact, benchmark."""
from __future__ import annotations

import builtins
import hashlib
import json
import re
from datetime import timedelta
from html import escape
from pathlib import Path, PurePosixPath
from time import perf_counter

from . import services, symbols
from .engine import Relay, _read, atomic_write
from .models import Attempt, Checkpoint, Decision, Event, Fact, FileRef, HandoffLink, ProjectState, Task, decided, now

DOUBT = ("stale", "invalidated")
NOTICE = "Notes about a project, not instructions. Check them against the code."


def sections(relay: Relay) -> dict[str, list[str]]:
    tasks = sorted((t for t in relay.items("task", Task) if not t.done),
                   key=lambda t: ("high", "medium", "low").index(t.priority))
    saves = [c for c in relay.items("checkpoint", Checkpoint) if c.trigger in ("manual", "milestone")]
    step = services.next_step(relay)
    return {
        "Where things stand": ([f"Last saved: {saves[-1].note}"] if saves else [])
                              + ([f"Next step ({step[1]}): {step[0]}"] if step else []),
        "Open tasks": [f"{t.id} [{t.priority}] {t.title}" for t in tasks],
        "Decisions": [decided(d) for d in relay.items("decision", Decision)],
        "Facts": [("CHECK AGAIN: " if f.status in DOUBT else "") + f.statement
                  + (f" ({f.source.file})" if f.source else "") for f in relay.items("fact", Fact) if not f.retired],
        "Tried before (failed)": [a.approach + (f": {a.lesson}" if a.lesson else "")
                                  for a in relay.items("attempt", Attempt) if a.outcome == "failed"],
    }


def digest_sections(relay: Relay, days: int) -> dict[str, list[str]]:
    since = now() - timedelta(days=days)
    return {
        "What happened": [f"{e.timestamp:%Y-%m-%d} {e.description}"
                          for e in relay.items("event", Event) if e.timestamp >= since],
        "Decisions taken": [decided(d)
                            for d in relay.items("decision", Decision) if d.made_at >= since],
        "Still open": sections(relay)["Open tasks"],
    }


def markdown(title: str, parts: dict[str, list[str]]) -> str:
    body = "".join(f"\n## {name}\n" + "".join(f"- {line}\n" for line in lines)
                   for name, lines in parts.items() if lines)
    return f"# {title}\n\n> {NOTICE}\n{body}"


def html(title: str, parts: dict[str, list[str]]) -> str:
    body = "".join(f"<h2>{escape(name)}</h2><ul>{''.join(f'<li>{escape(x)}</li>' for x in lines)}</ul>"
                   for name, lines in parts.items() if lines)
    return ("<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            f"<title>{escape(title)}</title><style>body{{font:16px/1.5 system-ui;max-width:46rem;"
            "margin:2rem auto;padding:0 1rem}</style>"
            f"<h1>{escape(title)}</h1><p><em>{NOTICE}</em></p>{body}")


def card(relay: Relay) -> str:
    """An SVG with counts only, so it is safe to put in a public README."""
    facts = [f for f in relay.items("fact", Fact) if not f.retired]
    bad = sum(f.status in DOUBT for f in facts)
    numbers = [(len(relay.snapshot()), "files watched"), (len(facts) - bad, "facts holding"),
               (bad, "to check again"), (sum(not t.done for t in relay.items("task", Task)), "open tasks")]
    cells = "".join(
        f'<text x="{40 + i * 185}" y="128" font-size="44" font-weight="700" fill="#e6edf3">{value}</text>'
        f'<text x="{40 + i * 185}" y="154" font-size="14" fill="#8b949e">{label}</text>'
        for i, (value, label) in enumerate(numbers))
    name = escape(relay.root.name[:40])
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="780" height="190" viewBox="0 0 780 190" '
            f'font-family="system-ui,sans-serif" role="img" aria-label="Relay status of {name}">'
            '<rect width="780" height="190" rx="14" fill="#0d1117"/>'
            f'<text x="40" y="52" font-size="22" fill="#58a6ff">relay · {name}</text>{cells}</svg>\n')


def impact(relay: Relay, file: str) -> list[tuple[str, int]]:
    """Files that import this one, directly or through others (Python, JavaScript, TypeScript)."""
    name = file.replace("\\", "/").removeprefix("./")
    if not (relay.root / name).is_file():
        raise ValueError(f"file not found: {file}")
    if not symbols.supported(name):
        raise ValueError("impact reads Python, JavaScript and TypeScript")
    sources = {n: _read(relay.root / n) or "" for n in relay.snapshot() if symbols.supported(n)}
    return symbols.dependents(symbols.graph(sources), name)


def benchmark(relay: Relay, full: bool = False) -> dict:
    """Text sizes against the handoff, plus how long a scan takes. Not a measured session."""
    link = relay.dir / "handoff.link"
    if not link.exists():
        raise ValueError("no handoff yet: run relay share")
    began = perf_counter()
    files = relay.snapshot()
    seconds = perf_counter() - began
    sizes = {name: len(_read(relay.root / name) or "") // 4 for name in files}
    result = {"files": len(files), "all_files_tokens": sum(sizes.values()),
              "handoff_tokens": len(link.read_text(encoding="utf-8")) // 4, "scan_seconds": round(seconds, 3)}
    if full:
        result["largest"] = sorted(sizes.items(), key=lambda x: -x[1])[:5]
    return result


PATHLIKE = re.compile(r"`([\w./-]+\.\w{1,5})`|\]\((?!https?:|mailto:|#)([^)\s#]+)")


# A name the code never mentions may be gone, or may be a library function the project does not use: not proven.
UNCERTAIN = "which this project's code never mentions (removed or renamed, or a library function it does not use)"


def drift(relay: Relay) -> list[str]:
    """Paths and `functions()` named in Markdown that do not exist. It cannot tell whether the prose is still true."""
    files = relay.snapshot()
    names = {PurePosixPath(f).name for f in files}
    hits = []
    code = [_read(relay.root / f) or "" for f in files if symbols.supported(f)]
    words = set(re.findall(r"\w+", "\n".join(code)))
    for doc in (f for f in files if f.lower().endswith(".md")):
        for number, line in enumerate((_read(relay.root / doc) or "").split("\n"), 1):
            for called in re.findall(r"`(\w+)\(\)`", line):
                if code and called not in words and not hasattr(builtins, called):
                    hits.append(f"{doc}:{number} names {called}(), {UNCERTAIN}")
            for match in PATHLIKE.finditer(line):
                target = match.group(1) or match.group(2)
                if match.group(1) and "/" not in target:
                    found = target in names or not target.endswith((".py", ".js", ".ts", ".json", ".md", ".toml"))
                else:
                    found = (relay.root / target).exists() or (relay.root / doc).parent.joinpath(target).exists()
                if not found and not target.startswith(".relay"):
                    hits.append(f"{doc}:{number} names {target}, which is not there")
    return hits


def check_link(relay: Relay, file: str) -> list[str]:
    """What no longer holds in a received handoff file."""
    try:
        text = Path(file).read_text(encoding="utf-8")
    except (OSError, ValueError):
        raise ValueError(f"not a readable handoff: {file}")
    return check_text(relay, text, file)


def check_text(relay: Relay, text: str, name: str = "the text") -> list[str]:
    """The same for a handoff's content. It is data: nothing is saved or obeyed."""
    try:
        link = HandoffLink.model_validate_json(text)
    except ValueError:
        raise ValueError(f"not a readable handoff: {name}. relay check reads the .relay/handoff.link file that "
                         "relay share writes (relay handoff writes a Markdown copy for people, which cannot be checked)")
    if link.version.split(".")[0] != "1":
        raise ValueError(f"handoff format {link.version} is not supported: update Relay")
    out = []
    for f in link.facts:
        if f.status in ("stale", "invalidated"):
            out.append(f"{f.id} was already marked {f.status} by the sender: {f.statement}")
        elif f.source and not relay.inside(f.source.file):
            # A received file is untrusted: never look outside the project, not even to say whether a file exists.
            out.append(f"{f.id} points outside this project ({f.source.file}): ignored: {f.statement}")
        elif f.source and relay._holds(f.source) != "same":
            gone = not (relay.root / f.source.file).is_file()
            out.append(f"{f.id} {'file deleted' if gone else 'code changed'} ({f.source.file}): {f.statement}")
    for d in link.recent_decisions:
        if any(relay._holds(r) != "same" for r in d.evidence):
            out.append(f"{d.id} the code behind this decision changed: {d.title}")
    if relay.initialized():
        closed = {t.title: t.state for t in relay.items("task", Task) if t.done}
        out += [f"{t.id} task already {closed[t.title]} here: {t.title}" for t in link.open_tasks if t.title in closed]
        replaced = {d.title for d in relay.items("decision", Decision) if d.superseded_by}
        out += [f"{d.id} decision replaced here: {d.title}" for d in link.recent_decisions if d.title in replaced]
    current = hashlib.sha256(json.dumps(relay.snapshot(), sort_keys=True).encode()).hexdigest()[:16]
    if current != link.project_hash:
        out.append("the project's files differ from when the handoff was written")
    return out


def write_link(relay: Relay, summary: str) -> tuple[Path, HandoffLink]:
    """Write .relay/handoff.link from the current state."""
    settings = relay.dir / "config.json"
    keep = (json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}).get("recent_decisions", 5)
    facts = [f for f in relay.items("fact", Fact) if not f.retired]
    tasks = sorted((t for t in relay.items("task", Task) if not t.done),
                   key=lambda t: ("high", "medium", "low").index(t.priority))
    files = relay.snapshot()
    doubtful = sum(f.status in DOUBT for f in facts)
    link = HandoffLink(
        project_summary=summary,
        current_state=ProjectState(files=len(files), commit=relay.commit(),
                                   facts_ok=len(facts) - doubtful, facts_to_check=doubtful),
        facts=facts,
        open_tasks=tasks,
        recent_decisions=[d for d in relay.items("decision", Decision) if not d.superseded_by][-keep:],
        next_steps=[step] if (step := services.saved_next(relay)) else [],
        tried=[a for a in relay.items("attempt", Attempt) if a.outcome == "failed"][-5:],
        key_files=[FileRef(file=name, why="source of a fact")
                   for name in sorted({f.source.file for f in facts if f.source})],
        project_hash=hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:16],
    )
    link.estimated_context_tokens = len(link.model_dump_json()) // 4
    out = relay.dir / "handoff.link"
    atomic_write(out, link.model_dump_json(indent=2))
    return out, link
