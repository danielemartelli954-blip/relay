"""Relay Coordination Protocol, version 1.0: the records sessions exchange through Relay.

Provider-neutral and versioned. docs/RELAY_COORDINATION_PROTOCOL.md explains them;
docs/protocol/*.schema.json are generated from these models (relay protocol schemas).
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from .models import Text, now

PROTOCOL_VERSION = "1.0"

# Statuses a participant may report. "stale" and "unknown" are never reported: Relay derives them
# from silence (see observed_status in coord.py).
Reported = Literal["starting", "active", "idle", "waiting_for_approval", "paused", "completed", "stopped"]
Observed = Literal["starting", "active", "idle", "waiting_for_approval", "paused", "completed", "stopped",
                   "stale", "unknown"]
# Where a status came from. A status is only as good as its source.
StatusSource = Literal["provider_event", "agent_signal", "heartbeat", "user", "relay"]

ClaimType = Literal["file", "directory", "glob", "module", "api", "migration", "config", "service", "port",
                    "environment"]
PATH_CLAIMS = ("file", "directory", "glob")
# Compared across worktrees too: they are shared even when the checkouts are not.
SHARED_INFRA = ("service", "port", "environment", "migration")

EVENT_TYPES = (
    "session_started", "session_heartbeat", "session_idle", "session_resumed", "session_waiting",
    "session_stopped", "work_intent_declared", "resource_claim_acquired", "resource_claim_released",
    "resource_conflict_detected", "task_started", "task_completed", "checkpoint_created", "handoff_created",
    "handoff_received", "verification_completed", "project_state_updated",
)
EventName = Literal[EVENT_TYPES]  # type: ignore[valid-type]

_ID = re.compile(r"^[A-Za-z0-9._:@-]{1,128}$")
_NAME = re.compile(r"^[A-Za-z0-9._:/@+-]{1,200}$")


def _ident(value: str) -> str:
    if not _ID.match(value):
        raise ValueError("ids use letters, digits and . _ : @ - (at most 128)")
    return value


def _resource_name(value: str) -> str:
    if not _NAME.match(value):
        raise ValueError("resource names use letters, digits and . _ : / @ + - (at most 200)")
    return value


Ident = Annotated[str, AfterValidator(_ident)]


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


class Session(BaseModel):
    """One agent session, IDE or person taking part in coordination."""

    schema_version: str = PROTOCOL_VERSION
    session_id: Ident
    provider: Ident  # e.g. claude-code, codex, human, or simulated-... in the demo
    simulated: bool = False
    project_id: str
    working_directory: str
    worktree: str  # top folder of the checkout this session works in
    git_branch: str | None = None
    status: Reported = "active"
    status_source: StatusSource = "agent_signal"
    current_task: Text | None = None
    declared_scope: list[str] = Field(default_factory=list)  # project-relative paths or globs
    started_at: datetime = Field(default_factory=now)
    last_seen_at: datetime = Field(default_factory=now)
    last_event: str | None = None
    ended_at: datetime | None = None
    capabilities: list[str] = Field(default_factory=list)
    integration_version: str = PROTOCOL_VERSION


class Claim(BaseModel):
    """An advisory lease on a resource. It warns others; it does not lock files."""

    schema_version: str = PROTOCOL_VERSION
    claim_id: str
    session_id: Ident
    project_id: str
    worktree: str
    type: ClaimType
    resource: str
    reason: Text = ""
    priority: Literal["low", "normal", "high"] = "normal"
    status: Literal["active", "released", "expired", "overridden"] = "active"
    created_at: datetime = Field(default_factory=now)
    expires_at: datetime
    released_at: datetime | None = None
    released_by: str | None = None


class Conflict(BaseModel):
    """Why two sessions may get in each other's way, with the evidence."""

    conflict_id: str
    kind: Literal["exact", "directory", "scope", "shared_resource", "dependency"]
    severity: Literal["high", "medium", "low"]
    confidence: Literal["high", "medium", "low"]
    sessions: list[str]
    resources: list[str]
    same_worktree: bool
    explanation: str
    evidence: list[str]
    suggestion: str
    resolved: bool = False


class CoordEvent(BaseModel):
    """A durable coordination event. idempotency_key makes a repeated send harmless."""

    schema_version: str = PROTOCOL_VERSION
    event_id: str = Field(default_factory=lambda: new_id("ev"))
    seq: int | None = None  # order in this project's log, assigned by Relay
    type: EventName
    timestamp: datetime = Field(default_factory=now)
    source: Ident  # the adapter that sent it: relay-cli, claude-code-hooks, an SDK client...
    project_id: str
    session_id: Ident | None = None
    idempotency_key: str = Field(default_factory=lambda: uuid.uuid4().hex, max_length=200)
    payload: dict = Field(default_factory=dict)
    evidence: list[str] = Field(default_factory=list)


def schemas() -> dict[str, dict]:
    """JSON Schemas of the protocol records, keyed by file name."""
    return {f"{model.__name__.lower()}.schema.json": model.model_json_schema()
            for model in (Session, Claim, Conflict, CoordEvent)}


__all__ = ["PROTOCOL_VERSION", "EVENT_TYPES", "PATH_CLAIMS", "SHARED_INFRA", "Session", "Claim", "Conflict",
           "CoordEvent", "schemas", "new_id", "_resource_name", "datetime"]
