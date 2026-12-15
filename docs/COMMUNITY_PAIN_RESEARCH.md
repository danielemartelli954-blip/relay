# Community pain research: coordination between AI coding sessions

Collected on 2026-12-15 from the GitHub API (`gh api repos/<owner>/<repo>/issues/<n>`) and the official hook documentation. Every issue below was opened and read; status, dates, comment and reaction counts are what the API returned that day.

**What this sample is:** 10 issues named in the Relay coordination spec, plus 6 related issues found with GitHub search. 16 issues out of thousands. It shows that these problems are reported, by whom and in what words. It does **not** show how common they are among all users, and reaction counts are small for most of them.

**Labels used below**

- *Feature request*: someone asks for a capability. It does not prove the provider lacks an equivalent.
- *Reported bug*: a defect report; "reproduced" only where the tracker says so (label `has repro`).
- *Theme*: the same need appears in several independent issues of this sample.
- *Hypothesis*: Relay's own idea of how to help, not a finding.

## Sources

| # | Platform | Issue | Opened | Status (2026-12-15) | Comments / reactions |
|---|---|---|---|---|---|
| 1 | Claude Code | [#18417 Native session persistence and context continuity](https://github.com/anthropics/claude-code/issues/18417) | 2026-01-15 | closed, not planned (2026-04-19, after `stale`) | 9 / 2 |
| 2 | Claude Code | [#30962 Agent lifecycle hooks for persistent memory systems](https://github.com/anthropics/claude-code/issues/30962) | 2026-03-05 | closed, not planned (2026-04-03, after `stale`) | 5 / 0 |
| 3 | Claude Code | [#87874 Subagent orchestration has no concurrency model](https://github.com/anthropics/claude-code/issues/87874) | 2026-08-19 | open (`stale`) | 5 / 0 |
| 4 | Codex | [#67642 Cross-Session Agent Coordination](https://github.com/openai/codex/issues/67642) | 2026-12-13 | open | 4 / 0 |
| 5 | Codex | [#68104 Chats in the same project cannot read each other / shared project memory](https://github.com/openai/codex/issues/68104) | 2026-12-15 | open | 2 / 0 |
| 6 | Codex | [#56142 Context & memory editor with session recovery](https://github.com/openai/codex/issues/56142) | 2026-10-22 | open | 2 / 0 |
| 7 | Codex | [#24722 Scoped context summarization for side investigations](https://github.com/openai/codex/issues/24722) | 2026-05-27 | open | 3 / 3 |
| 8 | Codex | [#50320 Workflow-aware adaptive compaction](https://github.com/openai/codex/issues/50320) | 2026-10-02 | open | 1 / 0 |
| 9 | Codex | [#21027 Shared workspace / message bus for subagents](https://github.com/openai/codex/issues/21027) | 2026-05-04 | open | 4 / 7 |
| 10 | Codex | [#37226 Isolate and coordinate concurrent writes across chats and agents](https://github.com/openai/codex/issues/37226) | 2026-08-06 | open | 10 / 0 |
| 11 | Claude Code | [#14258 PostCompact hook and compaction content control](https://github.com/anthropics/claude-code/issues/14258) | 2025-12-17 | closed, completed (2026-08-17) | 22 / 48 |
| 12 | Claude Code | [#3537 No postCompact hook](https://github.com/anthropics/claude-code/issues/3537) | 2025-07-15 | closed, completed (2026-04-23) | 18 / 22 |
| 13 | Claude Code | [#98747 Idle compaction silently discards working context](https://github.com/anthropics/claude-code/issues/98747) | 2026-10-01 | closed, completed (2026-10-06) | 26 / 33 |
| 14 | Claude Code | [#16424 Expose agent context in hook payloads](https://github.com/anthropics/claude-code/issues/16424) | 2026-01-06 | closed, completed (2026-03-05) | 20 / 17 |
| 15 | Codex | [#2109 Event Hooks](https://github.com/openai/codex/issues/2109) | 2025-08-09 | closed, completed (2026-03-27) | 76 / 689 |
| 16 | Codex | [#2604 Subagent Support](https://github.com/openai/codex/issues/2604) | 2025-08-23 | closed, completed (2026-02-23) | 103 / 413 |

None of the ten spec URLs was missing or about a different subject.

## What the providers already offer (checked 2026-12-15)

- **Claude Code hooks** ([official reference](https://code.claude.com/docs/en/hooks)): events include `SessionStart` (sources `startup, resume, clear, compact, fork`), `SessionEnd` (reasons `clear, resume, logout, prompt_input_exit, other`), `PreCompact` and `PostCompact` (triggers `manual, auto`), `UserPromptSubmit`, `Stop`, `Notification` (types include `permission_prompt`, `idle_prompt`), `PreToolUse` (can deny with `permissionDecision: "deny"` or exit code 2), `SubagentStart/Stop`, `WorktreeCreate/Remove`. Hook input on stdin carries `session_id`, `transcript_path`, `cwd`, `hook_event_name`. Plugins ship hooks in `hooks/hooks.json`.
  Issues 11, 12 and 14 asked for parts of this and are closed as completed, so **pre- and post-compaction hooks exist today**.
- **Codex Event Hooks** (issue 15, closed as completed; docs moved to `learn.chatgpt.com/docs/hooks`): a summary of that page lists SessionStart, SessionEnd, PreToolUse, PermissionRequest, PostToolUse, PreCompact, PostCompact, UserPromptSubmit, Stop and others, configured in `hooks.json` or `config.toml`. **Relay has not verified this list against the raw page or in a live Codex session**, so the Codex adapter does not use these hooks yet.
- **Subagents** exist in both products (issue 16 for Codex). What issues 3 and 9 ask for is coordination *between* agents, not their existence.

## Problems

### P1. Each session or chat is an island
- **Platform:** Codex (4, 5, 9), Claude Code (3). **Type:** feature request; *theme* (4 of 16).
- **Description:** sessions on the same project cannot see what other sessions are doing. Issue 5 describes a chat that still believed a run was going hours after it stopped, and the user carrying the stop report across by hand.
- **Impact:** the user becomes the message bus between their agents; wrong beliefs about what is running.
- **Workarounds today:** copy-paste reports; shared markdown notes; one orchestrating session.
- **Native:** subagents talk to their parent; no documented cross-session registry in either product.
- **Third-party:** several (see the competitive analysis): guild, aisync, agent-traffic-control, mailbox-router.
- **Still hard:** a provider-neutral, local registry that tells the truth about status instead of guessing.
- **Relay hypothesis:** a session registry fed by documented hooks and explicit agent signals, with staleness instead of invented states.
- **Confidence:** medium. The need is stated clearly in 4 issues; small reaction counts.

### P2. Concurrent writes to the same checkout
- **Platform:** Codex (10, 4). **Type:** feature request with concrete failure description; *theme* (2 of 16).
- **Description:** "chat isolation is not filesystem isolation". Main chat, forks and subagents can modify the same file; one overwrites another or works on stale content. Worktrees help with source but not with shared databases, services and ports (issue 4).
- **Impact:** lost changes, merge work created by the tool.
- **Workarounds:** a worktree per writing chat; manual file ownership; manual merge order.
- **Native:** worktrees (Claude Code has `WorktreeCreate` hooks); no advisory claims.
- **Third-party:** praxis (file claims in worktrees), sea-lite (leased claims, path locks).
- **Still hard:** knowing *who* intends to touch *what* before it happens, across providers, without blocking tools that do not take part.
- **Relay hypothesis:** advisory claims with expiry, overlap detection that understands worktrees, and an optional strict mode through Claude Code's documented `PreToolUse` deny.
- **Confidence:** medium.

### P3. Work state is lost at compaction or at the end of a session
- **Platform:** Claude Code (1, 2, 13), Codex (6, 8). **Type:** feature requests plus one reported bug (13, fixed); *theme* (5 of 16).
- **Description:** decisions, rejected approaches and debugging observations live only in the conversation and disappear at compaction (issue 8 says this directly). Issue 2: sessions end unpredictably, so the agent cannot save what it learned in time.
- **Impact:** repeated exploration; repeated mistakes.
- **Native:** `PreCompact`/`PostCompact` and `SessionStart` with `source: compact` in Claude Code; equivalent events reported for Codex. Issues 1 and 2 were closed as not planned, and part of what they asked for (lifecycle events) now exists as hooks.
- **Still hard:** what to save, in a form another tool can read and check later.
- **Relay hypothesis:** structured checkpoints from project state (not transcripts), taken automatically at `PreCompact` and `SessionEnd`, and a recovery brief that compares the checkpoint with the files as they are now.
- **Confidence:** high that the need is real; the native hooks narrow the gap to "what is saved and whether it can be checked".

### P4. No shared memory across chats of one project
- **Platform:** Codex (5, 9). **Type:** feature request.
- **Native:** project instruction files (AGENTS.md, CLAUDE.md) are static text.
- **Third-party:** many memory tools (agentmemory, Trail-Code, guild, memmy, kenfold, Continuum).
- **Relay hypothesis:** Relay already has a project memory with sources and staleness; the new part is letting several live sessions read the same state and see each other's declared work.
- **Confidence:** medium. Crowded space: memory alone is not a differentiator.

### P5. Unclear concurrency semantics for agent orchestration
- **Platform:** Claude Code (3). **Type:** feature request; one author, links several other issues.
- **Relay hypothesis:** out of scope. Relay cannot change how a provider schedules subagents; it can only record declared work and status.
- **Confidence:** low for Relay's ability to help.

### P6. Context inspection and control
- **Platform:** Codex (6, 7, 8). **Type:** feature requests.
- **Relay hypothesis:** partly served already by `relay context --preview` (what the next session receives, what was left out and why). Relay cannot edit a provider's live context.
- **Confidence:** medium.

## What Relay will not claim
- That these 16 issues represent the community.
- That a closed issue means the problem is solved for everyone, or that an open one means nothing native exists.
- Any Codex hook behaviour until it is tested in a real Codex session.
