# Competitive gap analysis

Collected 2026-12-15 with GitHub repository search (`gh api search/repositories`). For third-party tools, what is written here comes from each repository's **own description** and star count that day. None of them was installed or tested, so their capabilities are claims, not findings.

## What already exists

| Kind | Examples (stars on 2026-12-15) | Their own description, shortened |
|---|---|---|
| Native lifecycle hooks | Claude Code hooks; Codex Event Hooks | SessionStart/End, PreCompact/PostCompact, PreToolUse deny, Notification (permission prompt, idle) |
| Memory for coding agents | rohitg00/agentmemory (30.9k), trailhq/Trail-Code (11.8k), MemTensor/memmy-agent (2.4k), jeonjw85/kenfold (65), redstone-md/Continuum (44) | persistent or shared memory across agents, often through MCP or a server |
| Shared context + task coordination | mathomhaus/guild (300) | "Shared context, memory, and task coordination across AI coding agents. Single Go binary, local SQLite" |
| Claims and locks between agents | Calvin-Corbett/praxis (1), isokron-ai/sea-lite (0) | file claims in Git worktrees; leased claims with path-scoped locking |
| Coordination for parallel sessions | wan-huiyan/agent-traffic-control (5), MaxonT/aisync (53), smilezheng/gojaja (41), wallyliu0108-dev/mailbox-router (1) | claim protocols, worktree discipline, file-based mailboxes, hash-chained logs |
| Handoff between sessions | alexknowshtml/claude-auto-handoff (135), obie/auto-handoff (107), REMvisual/claude-handoff (92), yuzushi-dev/session-handoff (67) | handoff documents before compaction or between Claude Code and Codex |
| Large harnesses / orchestrators | affaan-m/ECC (323k), ruvnet/ruflo (84k), Enderfga/claw-orchestrator (665) | swarms, multi-runtime orchestration |

## What this means for Relay

- **Not new:** a session registry, file claims, memory shared between agents, handoff documents and coordination across Claude Code and Codex all exist in at least one other open-source project. Relay must not call any of them first or unique.
- **Where Relay can still add something real**, based on what it already has:
  1. **Evidence behind warnings.** Relay's memory already tracks where each fact comes from and notices when that source changes. Conflict warnings can cite that evidence: an import edge from the symbol index, a declared scope, a claim with its expiry. They do not have to rely on file names alone.
  2. **Truthful status.** Statuses come only from documented provider events (for example `Notification` with `permission_prompt` gives "waiting for approval") or from explicit signals. Silence becomes *stale*, never *stopped*.
  3. **Worktree awareness.** File overlaps in separate worktrees are kept apart from overlaps in one checkout. Shared infrastructure (port, service, database migration, environment) is compared across worktrees.
  4. **One local state, one CLI, provider-neutral JSON.** Nothing runs in the background, there is no server and no AI API.
- **What users still configure by hand elsewhere** (per those descriptions): MCP servers, separate databases per tool, prompts that ask agents to follow a protocol. Relay keeps the existing plugin hooks for Claude Code and a CLI that any agent can call.

## Decision
Build coordination on top of Relay's existing memory and CLI: no separate memory database, no server. Present it as an interoperability proposal and a working local implementation, not as a standard.
