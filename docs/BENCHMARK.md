# Relay benchmark

- files watched: 15
- all watched files: about 17167 tokens
- handoff.link: about 345 tokens
- scan time: 0.046 s
- large file: src/relay/cli.py (about 3761 tokens)
- large file: src/relay/engine.py (about 3631 tokens)
- large file: tests/test_engine.py (about 2030 tokens)
- large file: src/relay/reports.py (about 1560 tokens)
- large file: src/relay/symbols.py (about 1286 tokens)
- Rough sizes of text (characters / 4), not a measured session.

Note: in this run the handoff held a summary and no facts, so its small size says nothing about how much an assistant would still need to read.

## With and without a handoff: one trial

One Claude Code headless session per side, on a copy of this repository (about 20 files), same question: what the project does, its main parts, what to do next.

| | without | reading only handoff.link |
|---|---|---|
| input tokens, cache included | 140,472 | 79,300 |
| output tokens | 731 | 388 |
| turns | 4 | 2 |
| seconds | 9 | 6 |
| reported cost (USD) | 0.175 | 0.099 |

Read this with care: one run per side, one small project, and one question. The handoff's facts and task were written by hand. The answer without the handoff was more detailed, because it read the status file in the repository. Both totals are mostly Claude Code's own fixed overhead. It is not a promise of savings.

## Coordination hooks in real Claude Code sessions

Claude Code 2.1.334 in headless mode (`claude -p`, model sonnet), with this repository loaded as a plugin (`--plugin-dir`), on a throwaway copy of the repository in a temporary folder. Relay was installed from this commit with install.py into a temporary environment. Tools allowed: `relay` commands, Read, Grep, Glob, Skill. These are single runs, used to find problems, not to measure a rate.

| What was checked | What happened |
|---|---|
| SessionStart, UserPromptSubmit, Stop, SessionEnd | All ran; the session was registered with Claude Code's own id and its claims were released when it ended. |
| Two sessions at once on install.py (B started 14 s after A, while A was still working) | A ran `relay preflight` and `relay claim install.py`. B's SessionStart already listed A's session and task; B's preflight reported `CONFLICT ... Both sessions claim install.py`, and B chose not to claim and told the user. |
| `/compact` in a resumed session | PreCompact saved a checkpoint; SessionStart with `source: compact` printed the recovery brief. Problem found: the brief showed only the automatic checkpoint, not the agent's own note, and listed the session as another session. Fixed; on a new run the brief showed the agent's checkpoint and its next step, and asked "where were we?" afterwards, the agent answered with that step without running a tool. |
| "riprendiamo il lavoro" / "salva tutto" | Before the fixes in this release the agent read the docs itself and saved only a checkpoint; after them it ran `relay resume` and `relay brief`, and saved a fact with `--file`. |

Reported cost per run: 0.18 to 0.40 USD. Not checked: the Notification hook (it does not fire in headless mode) and Codex.

## Coordination benchmark (simulated sessions, 2026-12-16)

Measured by `relay benchmark coordination` on this machine. Every number below was measured in this run; none is estimated. There is no overall score.

### Methodology

- A synthetic project (6 small files, a git repository when git is available) is created in a temporary folder for each case and deleted at the end. No real project is touched.
- Every step runs the real `relay` command in a new process, as Claude Code's hooks do, so times include Python start-up.
- Sessions are **simulated**: registered with `--simulated` as provider `benchmark-sim`. No coding agent runs, so this measures Relay's bookkeeping, not how well an agent follows it.

### Environment and configuration

- Relay 0.4.0, Python 3.13.17, Windows 11 AMD64, SQLite 3.50.4, git version 2.56.1.windows.1
- Agents: none: sessions are simulated (marked simulated, provider benchmark-sim)
- Trials per case: 3; concurrent writers: 4; events per writer: 10; policy: advisory, except the race test (strict)
- Total time: 214.6 s

### Conflict detection

Two simulated sessions per scenario; the expected kinds were fixed before measuring.

| Scenario | Expected | Reported | Same every trial | Correct |
|---|---|---|---|---|
| same file claimed by both | exact | exact | yes | yes |
| file inside a declared folder | directory | directory | yes | yes |
| glob covering a claimed file | scope | scope | yes | yes |
| file that imports the other | dependency | dependency | yes | yes |
| same port | shared_resource | shared_resource | yes | yes |
| different files, no import | none | none | yes | yes |
| disjoint globs | none | none | yes | yes |
| claim released before the other | none | none | yes | yes |
| first session ended | none | none | yes | yes |
| different ports | none | none | yes | yes |

Conflicts reported correctly: 5; reported where none was expected: 0; missed: 0.

### Claims at the same moment (strict policy)

4 processes claim the same file at once, 3 trials.

| Trial | Won | Refused | Other exit | Claims recorded |
|---|---|---|---|---|
| 1 | 1 | 3 | 0 | 1 |
| 2 | 1 | 3 | 0 | 1 |
| 3 | 1 | 3 | 0 | 1 |

Exactly one winner in every trial: yes.

### Event log under concurrent writers

4 processes each append 10 events at the same time: expected 40, recorded 40, failed writes 0, sequence without gaps: yes.

### Time per command

| Command | Median | Slowest | Runs |
|---|---|---|---|
| `hook session-start` | 732 ms | 738 ms | 5 |
| `hook prompt` | 656 ms | 672 ms | 5 |
| `preflight` | 866 ms | 877 ms | 5 |
| `claim` | 758 ms | 796 ms | 5 |
| `sessions` | 742 ms | 774 ms | 5 |
| `conflicts` | 767 ms | 793 ms | 5 |
| `hook stop` | 685 ms | 707 ms | 5 |
| `relay --version (start-up only)` | 638 ms | 778 ms | 5 |

`hook prompt` runs on every message in Claude Code; `hook session-start` once per session.

### Recovery and handoff

- Recovery after a checkpoint, with 2 files changed, 1 added and 1 deleted: exact match.
- Handoff with 2 facts, one source changed afterwards: stale fact flagged yes, unchanged fact flagged no.

### Limitations

- Synthetic project and simulated sessions: it says nothing about whether an agent reads and respects warnings, or about time or tokens saved in a real session.
- Small trial counts on one machine; times depend on the disk, antivirus and Python start-up.
- Conflict detection is checked only against the scenarios listed; other overlaps (for example two worktrees) are not covered here.
- Codex is not involved.
