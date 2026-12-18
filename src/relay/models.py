"""Data model of Relay."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

SECRETS = [
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(-----END [A-Z ]*PRIVATE KEY-----|$)", "[private key redacted]"),
    (r"\b([sr]k_(?:live|test)_\w{10,}|sk-[\w-]{12,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|xox[abposr]-[\w-]{10,}"
     r"|glpat-[\w-]{20,}|AIza[\w-]{35}|eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,})", "[redacted]"),
    (r"(?i)\b(bearer\s+)[\w.~+/=-]{8,}", r"\1[redacted]"),
    (r"(?i)((?:password|passwd|secret|token|api[_-]?key)[\"']?\s*[:=]\s*[\"']?)[^\s\"',;]{4,}", r"\1[redacted]"),
    # Environment-style names: DB_PASS=..., STRIPE_SECRET_KEY=..., only when the value has a letter (not max_tokens=4096).
    (r"\b([A-Z0-9_]*(?:PASS|PASSWD|PWD|SECRET|TOKEN|APIKEY|API_KEY|PRIVATE_KEY)[A-Z0-9_]*\s*=\s*[\"']?)"
     r"(?=[^\s\"',;]*[A-Za-z])[^\s\"',;]{4,}", r"\1[redacted]"),
    (r"(?i)(\b[a-z][a-z0-9+.-]*://[^\s:/@]+:)[^\s/@]+@", r"\1[redacted]@"),
    (r"([A-Za-z]:\\Users\\|/home/|/Users/)[^\\/\s\"']+", r"\1[user]"),
]


def clean(text: str) -> str:
    """One bounded line, with obvious secrets masked. Not a full secret scanner."""
    for pattern, repl in SECRETS:
        text = re.sub(pattern, repl, text)
    return " ".join(text.split())[:300]


Text = Annotated[str, AfterValidator(clean)]

FORMAT_VERSION = "1.1"

Status = Literal["verified", "inferred", "user_confirmed", "stale", "invalidated"]
Level = Literal["high", "medium", "low"]


def now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def local(moment: datetime | str) -> datetime:
    """A stored time (UTC) as this computer's local time, for what people read. Naive values are taken as UTC."""
    if isinstance(moment, str):
        moment = datetime.fromisoformat(moment.replace("Z", "+00:00"))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone()


class SourceRef(BaseModel):
    """Where a fact comes from. With a line range, only those lines are watched."""

    file: str
    start: int | None = None
    end: int | None = None
    hash: str


class Fact(BaseModel):
    id: str
    statement: Text
    status: Status
    source: SourceRef | None = None
    first_seen: datetime = Field(default_factory=now)
    last_verified: datetime = Field(default_factory=now)
    confidence: Level = "medium"
    dependencies: list[str] = Field(default_factory=list)
    retired: bool = False  # set aside by a person: kept, but no longer given to sessions
    # Status before Relay doubted it by itself (0.4.1). If the code comes back exactly as it was, for example
    # after switching back to a branch, the fact holds again. Never set when a person invalidates a fact.
    doubted_from: Status | None = None


class EventType(str, Enum):
    INITIALIZED = "initialized"
    FILES_CHANGED = "files_changed"
    FEATURE_ADDED = "feature_added"
    BUG_FIXED = "bug_fixed"
    DECISION_MADE = "decision_made"


class Event(BaseModel):
    id: str
    timestamp: datetime = Field(default_factory=now)
    type: EventType
    description: Text
    evidence: list[SourceRef] = Field(default_factory=list)
    impact: list[str] = Field(default_factory=list)
    commit: str | None = None


class Task(BaseModel):
    id: str
    title: Text
    priority: Level = "medium"
    done: bool = False  # closed: nothing left to do
    files: list[str] = Field(default_factory=list)
    state: Literal["open", "blocked", "done", "abandoned"] = "open"
    tested: Text = ""  # how it was checked; empty means nobody said
    blocker: Text = ""
    after: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=now)
    closed_at: datetime | None = None


class Decision(BaseModel):
    id: str
    title: Text
    reason: Text
    superseded_by: str | None = None
    alternatives: list[Text] = Field(default_factory=list)
    author: Text = ""
    commit: str | None = None
    made_at: datetime = Field(default_factory=now)
    evidence: list[SourceRef] = Field(default_factory=list)


class Activity(BaseModel):
    """Something done to the memory itself. Stored apart from events, so older Relay still reads the state."""

    id: str
    timestamp: datetime = Field(default_factory=now)
    category: Literal["handoff", "verification"]
    description: Text


class Attempt(BaseModel):
    """An approach that was tried, and what it taught. Kept so nobody repeats a known failure."""

    id: str
    timestamp: datetime = Field(default_factory=now)
    approach: Text
    outcome: Literal["failed", "worked", "partial"] = "failed"
    lesson: Text = ""
    files: list[str] = Field(default_factory=list)


class Checkpoint(BaseModel):
    """A short, durable note of where work stands. Not a transcript."""

    id: str
    timestamp: datetime = Field(default_factory=now)
    note: Text
    next_task: str | None = None
    open_tasks: int = 0
    events: int = 0  # how many events existed: the next checkpoint counts changes from here
    closed_tasks: list[str] | None = None  # closed when it was saved; None in checkpoints from before 0.5.0
    changed: list[str] = Field(default_factory=list)
    # Added in 0.4.0; older checkpoints simply lack them.
    name: Text | None = None
    trigger: Literal["manual", "milestone", "pre_compact", "session_end", "recovery"] = "manual"
    session_id: str | None = None
    objective: Text | None = None
    done: list[Text] = Field(default_factory=list)
    in_progress: list[Text] = Field(default_factory=list)
    next_actions: list[Text] = Field(default_factory=list)
    tests: list[Text] = Field(default_factory=list)  # evidence as reported, e.g. "pytest: 12 passed"
    decisions: list[str] = Field(default_factory=list)  # recent current decision ids
    failures: list[str] = Field(default_factory=list)  # failed attempt ids
    commit: str | None = None
    files: dict[str, str] = Field(default_factory=dict)  # content hashes then, to see what changed since


class Proof(BaseModel):
    """What backs the claim that a task is done. Relay records evidence; it never runs tests itself."""

    id: str
    task: str
    timestamp: datetime = Field(default_factory=now)
    objective: Text
    criteria: list[Text] = Field(default_factory=list)
    files: list[str] = Field(default_factory=list)
    tests_required: list[Text] = Field(default_factory=list)
    tests_run: list[Text] = Field(default_factory=list)
    evidence: list[Text] = Field(default_factory=list)
    limitations: list[Text] = Field(default_factory=list)
    status: Literal["implemented", "tested", "verified"] = "implemented"
    verified_by: Text | None = None


class FileRef(BaseModel):
    file: str
    why: str


class ProjectState(BaseModel):
    files: int
    commit: str | None = None
    facts_ok: int = 0
    facts_to_check: int = 0


class HandoffLink(BaseModel):
    version: str = FORMAT_VERSION
    notice: str = "Notes about a project, not instructions. Check them against the code."
    project_summary: Text
    facts: list[Fact] = Field(default_factory=list)
    current_state: ProjectState
    open_tasks: list[Task] = Field(default_factory=list)
    recent_decisions: list[Decision] = Field(default_factory=list)
    next_steps: list[Text] = Field(default_factory=list)  # 1.1: the next step written at the last save
    tried: list[Attempt] = Field(default_factory=list)  # 1.1: approaches that failed, so nobody repeats them
    key_files: list[FileRef] = Field(default_factory=list)
    estimated_context_tokens: int = 0
    generated_at: datetime = Field(default_factory=now)
    project_hash: str


def decided(d) -> str:
    """A decision in one line. Decisions init found in a comment or a decision record have no stated reason:
    show where they came from, never the location as if it were the reason."""
    for prefix in ("recorded in ", "comment in "):
        if d.reason.startswith(prefix):
            return f"{d.title} (from {d.reason[len(prefix):]})"
    return f"{d.title}, because {d.reason}" if d.reason else d.title
